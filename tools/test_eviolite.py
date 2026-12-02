#!/usr/bin/env python3
"""Exercise Eviolite stat recalculation and evolution prevention."""
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import re
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def check_eligible_table():
    source = (ROOT / 'data/evos_moves.asm').read_text()
    table = source.split('EvosMovesPointerTable:', 1)[1].split('\n\n', 1)[0]
    pointers = re.findall(r'^\s*dw (\w+)', table, re.M)
    species = re.findall(r'^\s*const (\w+)', (ROOT / 'constants/pokemon_constants.asm').read_text(), re.M)
    expected = set()
    for i, name in enumerate(pointers):
        body = source.split('\n' + name + ':', 1)[1]
        body = re.split(r'^\w+:', body, maxsplit=1, flags=re.M)[0]
        first = re.search(r'^\s*db\s+([^;\n]+)', body, re.M)
        if first and first.group(1).strip().startswith('EV_'):
            expected.add(species[i])
    unique = {
        'UNIQUE_BULBASAUR_UNIQUE': 'BULBASAUR',
        'UNIQUE_CHARMANDER_UNIQUE': 'CHARMANDER',
        'UNIQUE_GEODUDE_FIGHTING': 'GEODUDE',
        'UNIQUE_GOLDEEN_FIGHTING': 'GOLDEEN',
        'UNIQUE_GRIMER_POISON': 'GRIMER',
        'UNIQUE_IVYSAUR_ERIKA': 'IVYSAUR',
        'UNIQUE_KAKUNA_ROCK_TYPE': 'KAKUNA',
        'UNIQUE_NIDORANM_UNIQUE': 'NIDORAN_M',
        'UNIQUE_OMANYTE_UNIQUE': 'OMANYTE',
        'UNIQUE_SQUIRTLE_UNIQUE': 'SQUIRTLE',
        'UNIQUE_TENTACOOL_BIG': 'TENTACOOL',
    }
    expected.update(name for name, original in unique.items() if original in expected)
    actual = set(re.findall(r'^\s*db (\w+)', (ROOT / 'data/eviolite_eligible.asm').read_text(), re.M))
    assert actual == expected, ('Eviolite eligibility table out of sync', expected - actual, actual - expected)


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    mons = constants(ROOT / 'constants/pokemon_constants.asm')
    items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def call(n, offset=0):
            bank, a = syms[n]; a += offset; game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(600):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def held(index, value):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + index * 40 + 31] = value
            game.memory[0x4000] = 0; game.memory[0] = 0
        def stats(index):
            base = addr(f'wPartyMon{index + 1}MaxHP')
            raw = bytes(game.memory[base:base+10])
            return [int.from_bytes(raw[i:i+2], 'big') for i in range(0, 10, 2)]
        def recalc(index): put('wNatureIndex', index); call('HeldItemRecalculateParty')
        try:
            # Exercise the real museum gift script, including a full Bag and
            # the one-time event flag. Only presentation is stubbed.
            game.memory[0, addr('PrintText')] = 0xc9
            flag = addr('wEventFlags') + 0x926 // 8
            game.memory[flag] &= ~(1 << (0x926 % 8))
            bag = addr('wNumBagItems'); game.memory[bag] = 20
            for i in range(20):
                game.memory[bag + 1 + 2*i] = i + 1
                game.memory[bag + 2 + 2*i] = 99
            game.memory[bag + 41] = 255
            call('Museum2FText3', 1)
            assert not game.memory[flag] & (1 << 6) and game.memory[bag] == 20
            game.memory[bag:bag+2] = [0, 255]
            call('Museum2FText3', 1)
            assert game.memory[flag] & (1 << 6)
            assert bytes(game.memory[bag:bag+4]) == bytes([1, items['EVIOLITE'], 1, 255])
            call('Museum2FText3', 1)
            assert bytes(game.memory[bag:bag+4]) == bytes([1, items['EVIOLITE'], 1, 255])
            call('ExtraInitialize'); put('wPartyCount', 0); put('wMonDataLocation', 0x80)
            put('wIsInBattle', 0); put('wCurEnemyLVL', 20)
            for name in ('BULBASAUR', 'UNIQUE_BULBASAUR_UNIQUE', 'BLASTOISE', 'UNIQUE_ONIX_BROCK'):
                put('wcf91', mons[name]); call('AddPartyMon')
            # Training Weight applies and removes its Speed penalty to any species.
            for i in range(4):
                original = stats(i); held(i, items['TRAINING_WEIGHT'])
                put('wNatureIndex', i); call('HeldItemRecalculatePartyAny')
                expected = original[:]; expected[3] = max(1, original[3]*4//5)
                assert stats(i) == expected, (version, i, original, stats(i), expected)
                call('HeldItemRecalculatePartyAny'); assert stats(i) == expected
                held(i, 0); call('HeldItemRecalculatePartyAny'); assert stats(i) == original
            for i, eligible in enumerate((True, True, False, False)):
                original = stats(i)
                assert all(original), (version, i, original)
                held(i, items['EVIOLITE']); recalc(i)
                result = stats(i)
                expected = [original[0]] + [min(999, v + v // 10) if eligible else v for v in original[1:]]
                assert result == expected, (version, i, original, result, expected)
                recalc(i); assert stats(i) == expected, (version, i, 'stacked')
                held(i, 0); recalc(i); assert stats(i) == original, (version, i, 'removal', stats(i), original)
            # Giving/taking never changes current or maximum HP, even for a
            # fainted or badly injured member.
            hp_addr = addr('wPartyMon1HP')
            max_addr = addr('wPartyMon1MaxHP')
            original_max = bytes(game.memory[max_addr:max_addr+2])
            for hp in (0, 1, 10):
                game.memory[hp_addr:hp_addr+2] = [hp >> 8, hp & 255]
                held(0, items['EVIOLITE']); recalc(0)
                assert bytes(game.memory[hp_addr:hp_addr+2]) == bytes([hp >> 8, hp & 255])
                assert bytes(game.memory[max_addr:max_addr+2]) == original_max
                held(0, 0); recalc(0)
                assert bytes(game.memory[hp_addr:hp_addr+2]) == bytes([hp >> 8, hp & 255])
                assert bytes(game.memory[max_addr:max_addr+2]) == original_max
            game.memory[hp_addr:hp_addr+2] = list(original_max)
            held(0, items['EVIOLITE']); recalc(0); put('wWhichPokemon', 0)
            call('HeldItemBlocksEvolution'); assert game.register_file.F & 16
            held(0, 0); call('HeldItemBlocksEvolution'); assert not game.register_file.F & 16
            # Real PC and daycare transfer paths must rebuild the same stats
            # from the moved record instead of losing or compounding the boost.
            held(0, items['EVIOLITE']); recalc(0); boosted = stats(0)
            put('wNumInBox', 0); put('wWhichPokemon', 0); put('wMoveMonType', 1)
            call('MoveMon'); put('wRemoveMonFromBox', 0); call('RemovePokemon')
            put('wMoveMonType', 0); put('wWhichPokemon', 0); put('wcf91', mons['BULBASAUR'])
            call('MoveMon'); put('wRemoveMonFromBox', 1); call('RemovePokemon')
            assert stats(3) == boosted, (version, 'PC transfer', boosted, stats(3))
            put('wWhichPokemon', 3); put('wMoveMonType', 3); call('MoveMon')
            put('wRemoveMonFromBox', 0); call('RemovePokemon')
            put('wMoveMonType', 2); put('wcf91', mons['BULBASAUR']); call('MoveMon')
            assert stats(3) == boosted, (version, 'daycare transfer', boosted, stats(3))
            # Recalculation at a new level retains the item bonus without
            # changing the species' ordinary max-HP calculation.
            put('wPartyMon4Level', 21); recalc(3); at_new_level = stats(3)
            held(3, 0); recalc(3); base_new_level = stats(3)
            assert at_new_level == [base_new_level[0]] + [min(999, v + v // 10) for v in base_new_level[1:]]
            held(3, items['EVIOLITE']); recalc(3); assert stats(3) == at_new_level
            call('SaveSAVtoSRAM'); game.stop(save=True)
            game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
            game.set_emulation_speed(0); game.tick(90, False)
            for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
                call(name); assert not game.register_file.F & 16, (version, 'restart', name)
            assert stats(3) == at_new_level
            game.memory[0] = 10; game.memory[0x4000] = 4
            assert game.memory[addr('sExtraParty') + 3 * 40 + 31] == items['EVIOLITE']
            game.memory[0x4000] = 0; game.memory[0] = 0
            print(f'{version} {"CGB" if cgb else "DMG"}: Eviolite eligibility, stats and removal passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    check_eligible_table()
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
