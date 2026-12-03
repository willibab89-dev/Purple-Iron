#!/usr/bin/env python3
"""Exercise reusable berries and seeds, thresholds and per-battle state."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym')); items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def get(n): return game.memory[addr(n)]
        def word(n, v): game.memory[addr(n):addr(n)+2] = [v >> 8, v & 255]
        def read(n): return int.from_bytes(bytes(game.memory[addr(n):addr(n)+2]), 'big')
        def patch(n):
            b, a = syms[n]; game.memory[b, a] = 0xc9
        def call(n):
            b, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = b or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(300):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def held(i, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + i*40 + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        try:
            call('ExtraInitialize'); call('AbilityResetBattle')
            for n in ('PrintText', 'CustomPrintStatName'): patch(n)
            put('wPartyCount', 2); put('wPlayerMonNumber', 0)
            put('wIsInBattle', 2); put('wBattleType', 0); put('wLinkState', 0)
            put('wObtainedBadges', 0); put('wHeldItemBattleUsed', 0)
            game.memory[0xfff3] = 1
            game.memory[addr('wPlayerMonStatMods'):addr('wPlayerMonStatMods')+8] = [7]*8
            for stat in ('Attack', 'Defense', 'Speed', 'Special'):
                word('wPlayerMonUnmodified'+stat, 100); word('wBattleMon'+stat, 100)
            word('wBattleMonMaxHP', 100); word('wPartyMon1MaxHP', 100)
            held(0, items['ORAN_BERRY'])
            for hp, expected in ((100, 100), (50, 50), (49, 74)):
                word('wBattleMonHP', hp); word('wPartyMon1HP', hp)
                call('HeldItemCheckBerry'); assert read('wBattleMonHP') == expected, (version, 'oran', hp, read('wBattleMonHP'))
                assert read('wPartyMon1HP') == expected
            word('wBattleMonHP', 20); call('HeldItemCheckBerry'); assert read('wBattleMonHP') == 20
            call('HeldItemResetResidual'); call('HeldItemCheckBerry'); assert read('wBattleMonHP') == 45
            # No revival; odd maximum HP still uses a strict half threshold.
            put('wHeldItemBattleUsed', 0); word('wBattleMonHP', 0); call('HeldItemCheckBerry')
            assert read('wBattleMonHP') == 0 and get('wHeldItemBattleUsed') == 0
            word('wBattleMonMaxHP', 99); word('wBattleMonHP', 49); call('HeldItemCheckBerry')
            assert read('wBattleMonHP') == 73
            word('wBattleMonMaxHP', 100)
            # Every seed activates below, but not at, one quarter HP.
            for item, stat in (('POWER_SEED', 'Attack'), ('MYSTIC_SEED', 'Special'), ('SWIFT_SEED', 'Speed')):
                put('wHeldItemBattleUsed', 0); held(0, items[item])
                put('wPlayerMon'+stat+'Mod', 7); word('wBattleMonHP', 25)
                call('HeldItemCheckBerry'); assert get('wPlayerMon'+stat+'Mod') == 7
                word('wBattleMonHP', 24); call('HeldItemCheckBerry')
                assert get('wPlayerMon'+stat+'Mod') == 8, (version, item, get('wPlayerMon'+stat+'Mod'))
                call('HeldItemCheckBerry'); assert get('wPlayerMon'+stat+'Mod') == 8
                # A capped stat does not waste the trigger.
                put('wHeldItemBattleUsed', 0); put('wPlayerMon'+stat+'Mod', 13)
                call('HeldItemCheckBerry'); assert get('wHeldItemBattleUsed') == 0
                put('wPlayerMon'+stat+'Mod', 12); call('HeldItemCheckBerry')
                assert get('wPlayerMon'+stat+'Mod') == 13 and get('wHeldItemBattleUsed') == 1
            # Lum cures major status and confusion, synchronizes the party,
            # and does not trigger again until the next battle.
            put('wHeldItemBattleUsed', 0); held(0, items['LUM_BERRY'])
            put('wBattleMonStatus', 8); put('wPlayerBattleStatus1', 128); put('wPlayerBattleStatus3', 1)
            word('wBattleMonHP', 50); call('HeldItemCheckBerry')
            assert get('wBattleMonStatus') == get('wPartyMon1Status') == 0
            assert not get('wPlayerBattleStatus1') & 128 and not get('wPlayerBattleStatus3') & 1
            put('wBattleMonStatus', 8); call('HeldItemCheckBerry'); assert get('wBattleMonStatus') == 8
            # Each major status and confusion alone can trigger Lum; a healthy holder cannot.
            for status, confusion in ((1, 0), (8, 0), (16, 0), (32, 0), (64, 0), (0, 128)):
                put('wHeldItemBattleUsed', 0); put('wBattleMonStatus', status)
                put('wPlayerBattleStatus1', confusion); call('HeldItemCheckBerry')
                assert get('wHeldItemBattleUsed') == 1 and get('wBattleMonStatus') == 0
                assert not get('wPlayerBattleStatus1') & 128
            put('wHeldItemBattleUsed', 0); call('HeldItemCheckBerry')
            assert get('wHeldItemBattleUsed') == 0
            # Battle list initialization must not overwrite the per-party flags.
            put('wHeldItemBattleUsed', 0x25); put('wInitListType', 0); call('InitList')
            assert get('wHeldItemBattleUsed') == 0x25
            # Party rearrangement must move the used bit with the individual.
            put('wHeldItemBattleUsed', 1); put('wMenuItemToSwap', 0); put('wCurrentMenuItem', 1)
            call('ExtraSwapPartyMons'); assert get('wHeldItemBattleUsed') == 2
            # A second holder has an independent once-per-battle trigger.
            put('wHeldItemBattleUsed', 0); held(0, items['ORAN_BERRY']); held(1, items['ORAN_BERRY'])
            put('wPlayerMonNumber', 0); word('wBattleMonHP', 40); call('HeldItemCheckBerry')
            assert read('wBattleMonHP') == 65 and get('wHeldItemBattleUsed') == 1
            put('wPlayerMonNumber', 1); word('wBattleMonHP', 40); call('HeldItemCheckBerry')
            assert read('wBattleMonHP') == 65 and read('wPartyMon2HP') == 65 and get('wHeldItemBattleUsed') == 3
            put('wPlayerMonNumber', 0); word('wBattleMonHP', 40); call('HeldItemCheckBerry')
            assert read('wBattleMonHP') == 40
            # Switching party positions swaps used and unused flags in either direction.
            for bits, expected in ((0, 0), (1, 2), (2, 1), (3, 3)):
                put('wHeldItemBattleUsed', bits); put('wMenuItemToSwap', 0); put('wCurrentMenuItem', 1)
                call('ExtraSwapPartyMons'); assert get('wHeldItemBattleUsed') == expected
            # Survival seed only prevents a lethal direct hit at full HP once.
            put('wPlayerMonNumber', 0); put('wIsInBattle', 2); held(0, items['MIRACLE_SEED'])
            game.memory[0xfff3] = 1; put('wMoveMissed', 0); put('wCustomTargetHadSub', 0)
            put('wAbilityHit', 32); put('wHeldItemBattleUsed', 0)
            word('wBattleMonMaxHP', 100); word('wBattleMonHP', 100); word('wDamage', 100)
            call('HeldItemMiracleSeed'); assert read('wDamage') == 99 and get('wHeldItemBattleUsed') == 1
            word('wDamage', 100); call('HeldItemMiracleSeed'); assert read('wDamage') == 100
            for hp, damage, sub, direct in ((99, 100, 0, 32), (100, 99, 0, 32), (100, 100, 1, 32)):
                put('wHeldItemBattleUsed', 0); put('wCustomTargetHadSub', sub); put('wAbilityHit', direct)
                word('wBattleMonHP', hp); word('wDamage', damage); call('HeldItemMiracleSeed')
                assert read('wDamage') == damage and get('wHeldItemBattleUsed') == 0
            # Gentle Glove caps lethal damage only to wild Pokemon, never a substitute.
            held(0, items['GENTLE_GLOVE']); game.memory[0xfff3] = 0
            for battle, sub, direct, hp, damage, expected in ((1,0,32,10,10,9), (1,0,32,10,20,9), (1,0,32,1,5,0), (1,0,32,10,9,9), (2,0,32,10,20,20), (1,1,32,10,20,20)):
                put('wIsInBattle', battle); put('wCustomTargetHadSub', sub); put('wAbilityHit', direct)
                word('wEnemyMonHP', hp); word('wDamage', damage); call('HeldItemGentleGlove')
                assert read('wDamage') == expected, (battle, sub, direct, hp, damage, read('wDamage'))
            # Wild Charm chooses each of the six battle stages and only once.
            put('wPlayerMonNumber', 0); put('wIsInBattle', 2); put('wBattleType', 0)
            held(0, items['WILD_CHARM']); word('wBattleMonHP', 100)
            random_bank, random_addr = syms['BattleRandom']
            for stat in range(6):
                game.memory[random_bank, random_addr:random_addr+3] = [0x3e, stat, 0xc9]
                game.memory[addr('wPlayerMonStatMods'):addr('wPlayerMonStatMods')+6] = [7]*6
                put('wHeldItemBattleUsed', 0); call('HeldItemWildCharm')
                stages = list(game.memory[addr('wPlayerMonStatMods'):addr('wPlayerMonStatMods')+6])
                assert stages == [8 if i == stat else 7 for i in range(6)], (version, stat, stages)
                assert get('wHeldItemBattleUsed') == 1
                call('HeldItemWildCharm')
                assert list(game.memory[addr('wPlayerMonStatMods'):addr('wPlayerMonStatMods')+6]) == stages
            # The entry hook fires for the player, not for the opponent.
            patch('AbilityEntrySpeed'); put('wHeldItemBattleUsed', 0)
            game.memory[addr('wPlayerMonStatMods'):addr('wPlayerMonStatMods')+6] = [7]*6
            put('wAbilitySide', 1); call('HeldItemEntrySpeed')
            assert get('wHeldItemBattleUsed') == 0
            put('wAbilitySide', 0); call('HeldItemEntrySpeed')
            assert get('wHeldItemBattleUsed') == 1 and game.memory[addr('wPlayerMonStatMods')+5] == 8
            # No holder means no trigger.
            game.memory[random_bank, random_addr:random_addr+3] = [0x3e, 5, 0xc9]
            held(0, 0); put('wHeldItemBattleUsed', 0); call('HeldItemWildCharm')
            assert get('wHeldItemBattleUsed') == 0
            # Regen Stone heals each living holder on every tenth overworld step.
            put('wPartyCount', 6); put('wRegenStoneSteps', 0)
            for i, (hp, maximum, item) in enumerate(((4, 10, 1), (10, 10, 1), (0, 10, 1), (255, 300, 1), (4, 10, 0), (998, 999, 1)), 1):
                word(f'wPartyMon{i}HP', hp); word(f'wPartyMon{i}MaxHP', maximum)
                held(i-1, items['REGEN_STONE'] if item else 0)
            for step in range(9): call('HeldItemRegenStep')
            assert read('wPartyMon1HP') == 4 and get('wRegenStoneSteps') == 9
            call('HeldItemRegenStep')
            assert [read(f'wPartyMon{i}HP') for i in range(1, 7)] == [5,10,0,256,4,999]
            assert get('wRegenStoneSteps') == 0
            for step in range(10): call('HeldItemRegenStep')
            assert [read(f'wPartyMon{i}HP') for i in range(1, 7)] == [6,10,0,257,4,999]
            # Test the overworld step hook itself, including simulated-step exclusion.
            patch('IncrementDayCareMonExp'); put('wRegenStoneSteps', 9); put('wStepCounter', 1)
            put('wd730', 0); call('ApplyOutOfBattlePoisonDamage')
            assert read('wPartyMon1HP') == 7 and get('wRegenStoneSteps') == 0
            put('wRegenStoneSteps', 9); put('wd730', 128); call('ApplyOutOfBattlePoisonDamage')
            assert read('wPartyMon1HP') == 7 and get('wRegenStoneSteps') == 9
            # Nature Stone uses the lead's nature without changing the ability slot.
            random_bank, random_addr = syms['Random']
            game.memory[random_bank, random_addr:random_addr+3] = [0x3e, 0, 0xc9]
            put('wPartyCount', 1); put('wIsInBattle', 1); word('wPartyMon1HP', 10)
            put('wPartyMon1Type2', 0xc0); put('wPartyMon1CatchRate', 55)
            held(0, items['NATURE_STONE']); put('wNatureID', 2); put('wNatureSlot', 3)
            call('HeldItemNatureStone'); assert get('wNatureID') == 55 and get('wNatureSlot') == 3
            put('wIsInBattle', 2); put('wNatureID', 2); call('HeldItemNatureStone')
            assert get('wNatureID') == 2
            print(f'{version} {"CGB" if cgb else "DMG"}: reusable berries and seeds passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
