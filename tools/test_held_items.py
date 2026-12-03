#!/usr/bin/env python3
"""Exercise held-item controls, effects and persistence on both ROMs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb, item_name):
    syms = symbols(ROOT / (version + '.sym'))
    mons = constants(ROOT / 'constants/pokemon_constants.asm')
    items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc')
        shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0)
        game.tick(90, False)
        addr = lambda name: syms[name][1]
        def put(name, value): game.memory[addr(name)] = value
        def get(name): return game.memory[addr(name)]
        def patch(name, code):
            bank, address = syms[name]
            game.memory[bank, address:address + len(code)] = code
        def start(name, interrupts=False):
            bank, target = syms[name]
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xfb if interrupts else 0xf3, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = 1 if interrupts else 0
            game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe
            game.register_file.PC = 0x100
        def done(): return game.register_file.PC in (0x104, 0x105, 0x106)
        def call(name):
            start(name)
            for _ in range(300):
                game.tick(1, False)
                if done(): return
            raise AssertionError((version, name, hex(game.register_file.PC)))
        def record(index):
            game.memory[0] = 10
            game.memory[0x4000] = 4
            return addr('sExtraParty') + index * 40
        events = []
        for name in ('HandlePartyMenuInput', 'HeldItemTakePC', 'DisplayPCMainMenu', 'HeldItemPartyAddress', 'RemoveUsedItem', 'RemoveItemFromInventory_', 'PrintText'):
            bank, address = syms[name]
            game.hook_register(bank, address, lambda label: events.append(label), name)
        def wait(name, count=0):
            for _ in range(300):
                if events.count(name) > count: return
                game.tick(1, False)
            raise AssertionError((version, name, events[-10:], hex(game.register_file.PC)))
        def press(key):
            game.button_press(key); game.tick(6, False)
            game.button_release(key); game.tick(14, False)
        def wait_done():
            for _ in range(300):
                if done() or 'returned' in events:
                    events[:] = [event for event in events if event != 'returned']
                    return
                game.tick(1, False)
            raise AssertionError((version, 'return', hex(game.register_file.PC), hex(game.memory[0xffb8]), hex(game.register_file.SP), events, get('wWhichPokemon'), game.memory[0xff40], bytes(game.memory[game.register_file.SP:game.register_file.SP+24]).hex(),game.memory[record(1)+31],game.memory[bag+2]))
        try:
            call('ExtraInitialize')
            put('wPartyCount', 0); put('wMonDataLocation', 0x80); put('wIsInBattle', 0)
            put('wCurEnemyLVL', 25)
            for _ in range(2):
                put('wcf91', mons['EEVEE']); call('AddPartyMon')
            if item_name in ('EVIOLITE', 'TRAINING_WEIGHT'):
                def item_stats():
                    base = addr('wPartyMon2MaxHP')
                    raw = bytes(game.memory[base:base+10])
                    return [int.from_bytes(raw[i:i+2], 'big') for i in range(0, 10, 2)]
                unboosted = item_stats()
            # Stub presentation only; menu inputs and inventory operations are real.
            patch('PrintText', [0xc9])
            put('wNumBagItems', 1)
            bag = addr('wNumBagItems')
            game.memory[bag + 1:bag + 4] = [items[item_name], 2, 0xff]
            put('wcf91', items[item_name]); put('wWhichPokemon', 0)
            for n in ('wJoyIgnore', 'wPartyAndBillsPCSavedMenuItem', 'wForcePlayerToChooseMon', 'wMenuItemToSwap'):
                put(n, 0)
            game.memory[0xfff9] = 0
            for address in (0xffc1, 0xffc6, 0xffcb): game.memory[address] = 0
            game.memory[addr('wFlags_0xcd60')] |= 1 << 5
            game.memory[0xff40] = 0xe3
            start('UseItem_', True)
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('HandlePartyMenuInput')
            game.tick(90, False); press('down'); game.tick(60, False); press('a'); wait_done()
            game.hook_deregister(0, 0x104)
            assert game.memory[record(0) + 31] == 0
            assert game.memory[record(1) + 31] == items[item_name]
            assert game.memory[bag + 2] == 1
            if item_name == 'EVIOLITE':
                assert item_stats() == [unboosted[0]] + [v + v // 10 for v in unboosted[1:]]
            if item_name == 'TRAINING_WEIGHT':
                expected = unboosted[:]; expected[3] = max(1, expected[3]*4//5)
                assert item_stats() == expected, (item_stats(), expected)
            # Cannot overwrite another item or consume it on a failed give.
            put('wcf91', items[item_name]); put('wWhichPokemon', 0)
            count = events.count('HandlePartyMenuInput')
            start('UseItem_', True)
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('HandlePartyMenuInput', count)
            game.tick(90, False); press('a'); wait_done()
            game.hook_deregister(0, 0x104)
            assert game.memory[record(1) + 31] == items[item_name] and game.memory[bag + 2] == 1
            # A full bag must not destroy the held item.
            saved_bag = bytes(game.memory[bag:bag + 42])
            game.memory[bag] = 20
            for index in range(20):
                game.memory[bag + 1 + index * 2] = index + 1
                game.memory[bag + 2 + index * 2] = 1
            game.memory[bag + 41] = 0xff
            events.clear()
            start('HeldItemTakePC', True)
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('HandlePartyMenuInput'); game.tick(90, False); press('a'); wait_done()
            game.hook_deregister(0, 0x104)
            assert game.memory[record(1) + 31] == items[item_name]
            assert game.memory[bag] == 20
            game.memory[bag:bag + 42] = list(saved_bag)
            # Use the actual PC menu and party selector to retrieve the item.
            put('wNumHoFTeams', 0)
            game.memory[addr('wEventFlags') + 0x25 // 8] &= ~(1 << (0x25 % 8))
            put('wJoyIgnore', 0)
            events.clear()
            start('PCMainMenu', True)
            wait('DisplayPCMainMenu')
            game.tick(60, False)
            for _ in range(3): press('down')
            press('a'); wait('HeldItemTakePC'); wait('HandlePartyMenuInput')
            game.tick(90, False); press('a')
            wait('DisplayPCMainMenu', 1)
            assert game.memory[record(1) + 31] == 0
            assert game.memory[bag + 2] == 2
            if item_name in ('EVIOLITE', 'TRAINING_WEIGHT'): assert item_stats() == unboosted
            if item_name in ('DREAM_DUST', 'MEDIC_BADGE', 'REPELLENT_TAG', 'HUNTER_WHISTLE', 'GRAVITY_CHARM', 'CHARCOAL', 'MYSTIC_WATER', 'MIRACLE_LEAF', 'MAGNET', 'NEVER_MELT_ICE', 'TWISTED_SPOON', 'BLACK_BELT', 'POISON_BARB', 'SOFT_SAND', 'HARD_STONE', 'SHARP_BEAK', 'SILVER_POWDER', 'SPELL_TAG', 'DRAGON_FANG', 'SILK_SCARF', 'ORAN_BERRY', 'LUM_BERRY', 'POWER_SEED', 'MYSTIC_SEED', 'SWIFT_SEED', 'RUBBER_BOOTS', 'SAFETY_HELM', 'MIRACLE_SEED', 'GENTLE_GLOVE', 'WILD_CHARM', 'REGEN_STONE', 'LUCKY_RIBBON', 'TRAINING_WEIGHT', 'NATURE_STONE'):
                print(f'{version} {"CGB" if cgb else "DMG"}: {item_name} giving and retrieval passed')
                return
            # Restore it for effect and persistence checks.
            game.memory[record(1) + 31] = items[item_name]
            # The item blocks a real stone evolution and is preserved on failure.
            for n in ('PlaySound','PrintText_NoCreatingTextBox','DelayFrames','ClearScreenArea','ClearSprites','PlaySoundWaitForCurrent','WaitForSoundToFinish','ClearScreen','RenameEvolvedMon','GBPalWhiteOutWithDelay3','LoadScreenTilesFromBuffer1'):
                patch(n, [0xc9])
            patch('EvolveMon', [0xaf, 0xc9])
            put('wWhichPokemon', 1); put('wForceEvolution', 1); put('wcf91', 10); call('TryEvolvingMon')
            assert get('wPartyMon2Species') == mons['EEVEE'] and not get('wEvolutionOccurred')
            put('wWhichPokemon', 0); put('wForceEvolution', 1); put('wcf91', 10); call('TryEvolvingMon')
            assert get('wPartyMon1Species') == mons['UMBREON'] and get('wEvolutionOccurred')
            # Smoke Ball guarantees wild escape even under Mean Look, but never trainer escape.
            game.memory[record(0) + 31] = items['SMOKE_BALL']
            for n in ('SaveScreenTilesToBuffer1','LoadScreenTilesFromBuffer1'):
                patch(n, [0xc9])
            put('wPlayerMonNumber', 0); put('wLinkState', 0); put('wBattleType', 0)
            put('wEnemyMonSpecies', mons['PIDGEY']); put('wPlayerResidual', 16)
            for battle, expected in ((1, True), (2, False)):
                put('wIsInBattle', battle); call('TryRunningFromBattle')
                assert bool(game.register_file.F & 16) == expected, (version, 'escape', battle)
            put('wIsInBattle', 0)
            # Save and reload retain both individual items.
            call('SaveSAVtoSRAM')
            game.memory[record(0) + 31] = 0; game.memory[record(1) + 31] = 0
            call('LoadSAV0'); call('LoadSAV2'); call('ExtraLoad')
            assert [game.memory[record(i) + 31] for i in range(2)] == [items['SMOKE_BALL'], items[item_name]]
            game.stop(save=True)
            game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
            game.set_emulation_speed(0); game.tick(90, False)
            for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
                call(name)
                assert not game.register_file.F & 16, (version, 'restart', name)
            assert [game.memory[record(i) + 31] for i in range(2)] == [items['SMOKE_BALL'], items[item_name]]
            print(f'{version} {"CGB" if cgb else "DMG"}: {item_name} giving, retrieval, full bag, evolution, escape, save/load and restart passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True):
            for item_name in ('EVERSTONE', 'EVIOLITE', 'DREAM_DUST', 'MEDIC_BADGE', 'REPELLENT_TAG', 'HUNTER_WHISTLE', 'GRAVITY_CHARM', 'CHARCOAL', 'MYSTIC_WATER', 'MIRACLE_LEAF', 'MAGNET', 'NEVER_MELT_ICE', 'TWISTED_SPOON', 'BLACK_BELT', 'POISON_BARB', 'SOFT_SAND', 'HARD_STONE', 'SHARP_BEAK', 'SILVER_POWDER', 'SPELL_TAG', 'DRAGON_FANG', 'SILK_SCARF', 'ORAN_BERRY', 'LUM_BERRY', 'POWER_SEED', 'MYSTIC_SEED', 'SWIFT_SEED', 'RUBBER_BOOTS', 'SAFETY_HELM', 'MIRACLE_SEED', 'GENTLE_GLOVE', 'WILD_CHARM', 'REGEN_STONE', 'LUCKY_RIBBON', 'TRAINING_WEIGHT', 'NATURE_STONE'): validate(version, cgb, item_name)
