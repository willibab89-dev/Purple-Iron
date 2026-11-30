#!/usr/bin/env python3
"""Tests for permanent move history and replacement behavior."""
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import MOVES, constants


def validate(version):
    syms = symbols(ROOT / (version + '.sym'))
    ids = constants(ROOT / 'constants/pokemon_constants.asm')
    game = PyBoy(str(ROOT / (version + '.gbc')), window='null', sound_emulated=False)
    game.set_emulation_speed(0)
    game.tick(90, False)

    def addr(name): return syms[name][1]
    def put(name, value): game.memory[addr(name)] = value
    def patch(name, code):
        bank, target = syms[name]
        game.memory[bank, target:target + len(code)] = code
    def call(name, interrupts=False, offset=0, **registers):
        bank, target = syms[name]
        target += offset
        game.memory[0x2000] = game.memory[0xffb8] = bank or 1
        game.memory[0, 0x100:0x109] = ([0xfb, 0xcd, target & 255, target >> 8, 0xf3, 0xc3, 5, 1, 0] if interrupts else [0xf3, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0, 0])
        game.memory[0xffff] = 1 if interrupts else 0
        game.memory[0xff0f] = 0
        game.register_file.SP = 0xdffe
        game.register_file.PC = 0x100
        for name, value in registers.items(): setattr(game.register_file, name, value)
        for _ in range(200):
            game.tick(1, False)
            if game.register_file.PC in ((0x105, 0x106, 0x107) if interrupts else (0x104, 0x105, 0x106)): return
        raise AssertionError((version, name, hex(game.register_file.PC)))

    def record(slot=0):
        game.memory[0] = 0x0a
        game.memory[0x4000] = 4
        start = addr('sExtraParty') + slot * 40
        return bytes(game.memory[start:start + 40])

    def has(data, move):
        return bool(data[(move - 1) // 8] & (1 << ((move - 1) % 8)))

    try:
        call('ExtraInitialize')
        put('wPartyCount', 0)
        put('wMonDataLocation', 0x80)
        put('wIsInBattle', 0)
        put('wCurEnemyLVL', 5)
        put('wcf91', ids['BULBASAUR'])
        call('AddPartyMon')
        moves = bytes(game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves') + 4])
        initial = record()
        assert any(moves)
        for move in moves:
            if move: assert has(initial, move), (version, 'starting move', move)
        assert initial[31:] == bytes(9)
        put('wWhichPokemon', 0)
        for name in ('SaveScreenTilesToBuffer1', 'PrintText'):
            patch(name, [0xc9])
        put('wMoveNum', 120)
        call('LearnMove')
        assert has(record(), 120), (version, 'actual learn move')
        put('wMoveNum', 246)
        call('MoveMemoryLearned')
        assert has(record(), 246)
        before = record()
        for invalid in (0, MOVES['STRUGGLE'], 247, 248, 249, 255):
            put('wMoveNum', invalid)
            call('MoveMemoryLearned')
            assert record() == before, (version, 'invalid move', invalid)
        for move, remembered in ((120, True), (246, True), (245, False), (0, False), (MOVES['STRUGGLE'], False), (247, False), (248, False), (249, False), (255, False)):
            put('wMoveNum', move)
            call('MoveMemoryKnows')
            assert bool(game.register_file.F & 0x10) == remembered, (version, 'lookup', move)
        call('MoveMemoryBuildList', interrupts=True)
        game.memory[0] = 10
        game.memory[0x4000] = 10
        listing = addr('sMoveMemoryList')
        active_moves = bytes(game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves') + 4])
        expected = bytes(move for move in range(1, 247) if has(before, move) and move not in active_moves)
        assert game.memory[listing] == len(expected), (version, 'sparse list with interrupts', game.memory[listing], list(expected))
        assert bytes(game.memory[listing + 1:listing + 1 + len(expected)]) == expected
        # The replacement primitive rejects duplicates and unremembered IDs,
        # reports PP Ups, and restores the selected remembered move's base PP.
        put('wCurrentMenuItem', 3)
        pp = addr('wPartyMon1PP') + 3
        game.memory[pp] = 0xc1
        call('MoveMemorySelectedHasPPUps')
        assert game.register_file.F & 0x10
        moves_addr = addr('wPartyMon1Moves')
        old = bytes(game.memory[moves_addr:moves_addr + 4])
        for invalid in (120, 245, 247):
            put('wMoveNum', invalid)
            call('MoveMemoryReplace')
            assert not (game.register_file.F & 0x10), (version, 'invalid replacement', invalid)
            assert bytes(game.memory[moves_addr:moves_addr + 4]) == old
            assert game.memory[pp] == 0xc1
        put('wMoveNum', 246)
        call('MoveMemoryReplace')
        assert game.register_file.F & 0x10
        bank, address = syms['Moves']
        rom = (ROOT / (version + '.gbc')).read_bytes()
        expected_pp = rom[bank * 0x4000 + address - 0x4000 + (246 - 1) * 6 + 5]
        assert game.memory[moves_addr + 3] == 246
        assert game.memory[pp] == expected_pp
        call('MoveMemorySelectedHasPPUps')
        assert not (game.register_file.F & 0x10)
        first_pp = addr('wPartyMon1PP')
        game.memory[first_pp] = 0x85
        before_moves = bytes(game.memory[moves_addr:moves_addr + 4])
        before_pp = bytes(game.memory[first_pp:first_pp + 4])
        put('wMenuItemToSwap', 1)
        call('MoveMemorySwapPartyMoves')
        assert game.register_file.F & 0x10
        after_moves = bytes(game.memory[moves_addr:moves_addr + 4])
        after_pp = bytes(game.memory[first_pp:first_pp + 4])
        assert after_moves == bytes([before_moves[3], before_moves[1], before_moves[2], before_moves[0]])
        assert after_pp == bytes([before_pp[3], before_pp[1], before_pp[2], before_pp[0]])
        put('wIsInBattle', 1)
        put('wPlayerMonNumber', 0)
        put('wPlayerBattleStatus3', 0x08)  # transformed: swapping is blocked
        call('MoveMemorySwapPartyMoves')
        assert not (game.register_file.F & 0x10)
        assert bytes(game.memory[moves_addr:moves_addr + 4]) == after_moves
        put('wPlayerBattleStatus3', 0)
        game.memory[addr('wBattleMonMoves'):addr('wBattleMonMoves') + 4] = list(after_moves)
        game.memory[addr('wBattleMonPP'):addr('wBattleMonPP') + 4] = list(after_pp)
        put('wPlayerDisabledMove', 0x13)
        call('MoveMemorySwapPartyMoves')
        assert game.register_file.F & 0x10
        assert bytes(game.memory[addr('wBattleMonMoves'):addr('wBattleMonMoves') + 4]) == before_moves
        assert bytes(game.memory[addr('wBattleMonPP'):addr('wBattleMonPP') + 4]) == before_pp
        assert game.memory[addr('wPlayerDisabledMove')] == 0x43
        put('wIsInBattle', 0)
        # Exercise every representable move ID in a separate record, including
        # byte boundaries, while checking the held-item and reserved bytes.
        put('wWhichPokemon', 1)
        game.memory[0] = 0x0a
        game.memory[0x4000] = 4
        second = addr('sExtraParty') + 40
        game.memory[second:second + 40] = [0] * 31 + [0xa5] * 9
        for move in range(1, 247):
            put('wMoveNum', move)
            call('MoveMemoryLearned')
            call('MoveMemoryKnows')
            assert bool(game.register_file.F & 0x10) == (move != MOVES['STRUGGLE']), (version, 'all IDs', move)
        all_bits = bytearray([255] * 30 + [63])
        all_bits[(MOVES['STRUGGLE'] - 1) // 8] &= ~(1 << ((MOVES['STRUGGLE'] - 1) % 8))
        assert record(1) == bytes(all_bits + bytearray([0xa5] * 9))
        put('wPartyCount', 2)
        other_moves = addr('wPartyMon2Moves')
        active = (1, 10, 165, 246)
        game.memory[other_moves:other_moves + 4] = list(active)
        put('wMoveNum', 37)
        call('MoveMemoryBuildList', interrupts=True)
        assert game.memory[addr('wMoveNum')] == 37
        game.memory[0] = 0x0a
        game.memory[0x4000] = 10
        start = addr('sMoveMemoryList')
        expected = bytes(move for move in range(1, 247) if move not in active)
        assert game.memory[start] == len(expected)
        assert bytes(game.memory[start + 1:start + 1 + len(expected)]) == expected
        assert game.memory[start + 1 + len(expected)] == 0xff
        assert record(1)[31:] == bytes([0xa5] * 9)
        put('wPartyCount', 0)
        call('MoveMemoryBuildList')
        game.memory[0] = 0x0a
        game.memory[0x4000] = 10
        assert game.memory[start] == 0 and game.memory[start + 1] == 0xff
        put('wPartyCount', 1)
        put('wWhichPokemon', 0)
        put('wPartyCount', 1)
        put('wMoveNum', 200)
        call('MoveMemoryDaycareLearned')
        assert has(record(), 200)
        predef_bank, predef_addr = syms['GetPredefRegisters']
        original_predef = game.memory[predef_bank, predef_addr]
        patch('GetPredefRegisters', [0xc9])
        put('wcf91', ids['BULBASAUR'])
        put('wCurEnemyLVL', 45)
        put('wDayCareStartLevel', 5)
        put('wLearningMovesFromDayCare', 1)
        moves_address = addr('wPartyMon1Moves')
        call('WriteMonMoves', D=moves_address >> 8, E=moves_address & 255)
        data = record()
        for name in ('LEECH_SEED', 'VINE_WHIP', 'POISONPOWDER', 'RAZOR_LEAF',
                     'GROWTH', 'SLEEP_POWDER', 'SYNTHESIS', 'SOLARBEAM'):
            assert has(data, MOVES[name]), (version, 'daycare', name)
        assert data[31:] == bytes(9)
        game.memory[predef_bank, predef_addr] = original_predef
        put('wWhichPokemon', 0)
        put('wNumInBox', 0)
        put('wMoveMonType', 1)
        call('MoveMon')
        game.memory[0] = 0x0a
        game.memory[0x4000] = 4
        box = addr('sExtraActiveBox')
        assert bytes(game.memory[box:box + 40]) == data
        put('wRemoveMonFromBox', 0)
        call('RemovePokemon')
        put('wMoveMonType', 0)
        put('wcf91', ids['BULBASAUR'])
        call('MoveMon')
        put('wRemoveMonFromBox', 1)
        call('RemovePokemon')
        assert record() == data
        call('SaveSAVtoSRAM')
        game.memory[0] = 0x0a
        game.memory[0x4000] = 4
        start = addr('sExtraParty')
        game.memory[start:start + 40] = [0] * 40
        call('ExtraLoad')
        assert not (game.register_file.F & 0x10)
        assert record() == data
        # Execute the existing paid relearner script, stubbing presentation
        # and selection only; its actual learn-move path records the move.
        for name in ('PrintText', 'SaveScreenTilesToBuffer1', 'SaveScreenTilesToBuffer2',
                     'GBPalWhiteOutWithDelay3', 'RestoreScreenTilesAndReloadTilePatterns',
                     'LoadGBPal'):
            patch(name, [0xc9])
        for name in ('YesNoChoice', 'HasEnoughMoney', 'DisplayPartyMenu'):
            patch(name, [0xaf, 0xc9])
        choose_addr = addr('wcf91')
        patch('DisplayListMenuID', [0x3e, MOVES['LEECH_SEED'], 0xea,
                                    choose_addr & 255, choose_addr >> 8, 0xaf, 0xc9])
        put('wPartyCount', 1)
        put('wPartySpecies', ids['BULBASAUR'])
        put('wWhichPokemon', 0)
        put('wCurrentMenuItem', 0)
        put('wPartyMon1Level', 45)
        game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves') + 4] = [MOVES['TACKLE'], 0, 0, 0]
        game.memory[0] = 10
        game.memory[0x4000] = 4
        seed_bit = MOVES['LEECH_SEED'] - 1
        history_address = addr('sExtraParty') + seed_bit // 8
        game.memory[history_address] &= ~(1 << (seed_bit % 8))
        game.memory[0] = 0
        call('MoveRelearnerText1', offset=1)
        assert game.memory[addr('wPartyMon1Moves') + 1] == MOVES['LEECH_SEED']
        assert has(record(), MOVES['LEECH_SEED']), (version, 'existing relearner history')
        print(version + ': initial and learned moves, invalid IDs and actual daycare learning passed')
    finally:
        game.stop(save=False)


if __name__ == '__main__':
    validate('pokered')
    validate('pokeblue')
