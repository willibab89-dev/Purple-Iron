#!/usr/bin/env python3
"""Tests for the in-progress extension-record lifecycle."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants

SIZE = 40


def exercise(version):
    syms = symbols(ROOT / (version + '.sym'))
    directory = TemporaryDirectory()
    rom = Path(directory.name) / (version + '.gbc')
    shutil.copyfile(ROOT / (version + '.gbc'), rom)
    game = PyBoy(str(rom), window='null', sound_emulated=False)
    game.set_emulation_speed(0)
    game.tick(90, False)

    def put(label, value):
        game.memory[syms[label][1]] = value

    def call(label, interrupts=False):
        bank, target = syms[label]
        game.memory[0x2000] = game.memory[0xffb8] = bank or 1
        game.memory[0, 0x100:0x108] = [0xfb if interrupts else 0xf3, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0]
        game.memory[0xffff] = 1 if interrupts else 0
        game.memory[0xff0f] = 0
        game.memory[0xdf68:0xdf78] = [0xa5] * 16
        game.register_file.SP = 0xdffe
        game.register_file.PC = 0x100
        for _ in range(120):
            game.tick(1, False)
            if game.register_file.PC in (0x104, 0x105, 0x106):
                assert bytes(game.memory[0xdf68:0xdf78]) == bytes([0xa5] * 16), (version, label, 'stack guard')
                return
        raise AssertionError((version, label, hex(game.register_file.PC)))

    def location(label, index=0):
        bank, address = syms[label]
        game.memory[0] = 10
        game.memory[0x4000] = bank
        return address + index * SIZE

    def write(label, index, data):
        address = location(label, index)
        game.memory[address:address + SIZE] = list(data)

    def read(label, index):
        address = location(label, index)
        return bytes(game.memory[address:address + SIZE])

    def initial_moves(label):
        result = bytearray(SIZE)
        start = syms[label][1]
        for move in game.memory[start:start + 4]:
            if 1 <= move <= 246:
                result[(move - 1) // 8] |= 1 << ((move - 1) % 8)
        return bytes(result)

    patterns = [bytes((i * 37 + j * 3) & 255 for j in range(SIZE)) for i in range(1, 25)]
    zero = bytes(SIZE)
    ids = constants(ROOT / 'constants/pokemon_constants.asm')
    try:
        for i in range(6):
            write('sExtraParty', i, patterns[i])
        put('wCurrentMenuItem', 4)
        put('wMenuItemToSwap', 1)
        call('ExtraSwapPartyMons')
        assert read('sExtraParty', 1) == patterns[4]
        assert read('sExtraParty', 4) == patterns[1]
        put('wMonDataLocation', 0)
        put('wPartyCount', 6)
        call('ExtraNewPartyMon')
        assert read('sExtraParty', 5) == zero
        put('wMonDataLocation', 1)
        write('sExtraParty', 5, patterns[5])
        call('ExtraNewPartyMon')
        assert read('sExtraParty', 5) == patterns[5]
        for i in range(20):
            write('sExtraActiveBox', i, patterns[i])
        put('wNumInBox', 20)
        call('ExtraNewBoxMon')
        assert read('sExtraActiveBox', 0) == zero
        for i in range(1, 20):
            assert read('sExtraActiveBox', i) == patterns[i - 1], (version, 'insert', i)
        put('wWhichPokemon', 8)
        put('wRemoveMonFromBox', 1)
        call('ExtraRemoveMon')
        for i in range(8, 19):
            assert read('sExtraActiveBox', i) == patterns[i], (version, 'remove', i)
        assert read('sExtraActiveBox', 19) == zero
        # Destination count has already been incremented by MoveMon.
        put('wMoveMonType', 1)
        put('wWhichPokemon', 4)
        put('wNumInBox', 20)
        call('ExtraTransferMon')
        assert read('sExtraActiveBox', 19) == patterns[1]
        put('wMoveMonType', 3)
        call('ExtraTransferMon')
        assert read('sExtraDayCare', 0) == patterns[1]
        put('wMoveMonType', 2)
        put('wPartyCount', 6)
        call('ExtraTransferMon')
        assert read('sExtraParty', 5) == patterns[1]
        assert read('sExtraDayCare', 0) == zero
        # A box change commits the old active cache and loads the new one.
        for i in range(20):
            write('sExtraActiveBox', i, patterns[i])
            write('sExtraBoxes2', i, patterns[20 + i % 4])
        put('wCurrentBoxNum', 0x80)
        put('wCurrentMenuItem', 6)
        call('ExtraChangeBox')
        for i in range(20):
            assert read('sExtraBoxes1', i) == patterns[i], (version, 'box store', i)
            assert read('sExtraActiveBox', i) == patterns[20 + i % 4], (version, 'box load', i)
            assert read('sExtraBoxes2', i) == zero, (version, 'active box duplicate', i)
        def unique(box, slot):
            value = box * 20 + slot + 1
            return bytes([value & 255, value >> 8] + [(value * 17 + i * 13) & 255 for i in range(SIZE - 2)])
        for box in range(12):
            label = 'sExtraBoxes1' if box < 6 else 'sExtraBoxes2'
            for slot in range(20):
                write(label, (box % 6) * 20 + slot, unique(box, slot))
        for slot in range(20):
            write('sExtraActiveBox', slot, unique(0, slot))
        previous = 0
        for target in list(range(1, 12)) + [0]:
            put('wCurrentBoxNum', previous | 0x80)
            put('wCurrentMenuItem', target)
            call('ExtraChangeBox')
            for slot in range(20):
                assert read('sExtraActiveBox', slot) == unique(target, slot), (version, 'full box load', target, slot)
                oldlabel = 'sExtraBoxes1' if previous < 6 else 'sExtraBoxes2'
                assert read(oldlabel, (previous % 6) * 20 + slot) == unique(previous, slot), (version, 'full box store', previous, slot)
            previous = target
        # Fill every stored slot, take a snapshot, destroy the working copy,
        # and prove that all 40 bytes return after a verified load.
        for label in ('sExtraBoxes1', 'sExtraBoxes2'):
            for i in range(120):
                write(label, i, patterns[(i + (label == 'sExtraBoxes2')) % len(patterns)])
        scratch = syms['wSwitchPartyMonTempBuffer'][1]
        sentinel = bytes(range(0x90, 0x99))
        game.memory[scratch:scratch + 9] = list(sentinel)
        call('ExtraSave', interrupts=True)
        assert bytes(game.memory[scratch:scratch + 9]) == sentinel
        for label in ('sExtraBoxes1', 'sExtraBoxes2'):
            for i in range(120):
                write(label, i, zero)
        write('sExtraParty', 0, zero)
        call('ExtraLoad', interrupts=True)
        assert not (game.register_file.F & 0x10), (version, 'snapshot rejected')
        assert bytes(game.memory[scratch:scratch + 9]) == sentinel
        for label in ('sExtraBoxes1', 'sExtraBoxes2'):
            for i in range(120):
                assert read(label, i) == patterns[(i + (label == 'sExtraBoxes2')) % len(patterns)], (version, label, i)
        assert read('sExtraParty', 0) == patterns[0]
        saved = location('sSavedExtraBoxes1')
        game.memory[saved] ^= 1
        call('ExtraLoad')
        assert game.register_file.F & 0x10, (version, 'corrupt snapshot accepted')
        assert bytes(game.memory[scratch:scratch + 9]) == sentinel
        game.memory[0] = 10
        game.memory[0x4000] = 8
        game.memory[saved] ^= 1
        game.memory[0x4000] = 2
        game.memory[0xa000] ^= 1
        call('ExtraLoad')
        assert game.register_file.F & 0x10, (version, 'mismatched original box accepted')
        game.memory[0] = 10
        game.memory[0x4000] = 2
        game.memory[0xa000] ^= 1
        call('ExtraInvalidateSave')
        call('ExtraLoad')
        assert game.register_file.F & 0x10, (version, 'interrupted snapshot accepted')
        call('ExtraInitialize')
        for label, count in (('sExtraParty', 6), ('sExtraActiveBox', 20), ('sExtraDayCare', 1),
                             ('sExtraBoxes1', 120), ('sExtraBoxes2', 120)):
            for i in range(count):
                assert read(label, i) == zero, (version, 'new game', label, i)
        write('sExtraParty', 0, patterns[1])
        write('sExtraDayCare', 0, patterns[2])
        write('sExtraActiveBox', 0, patterns[3])
        write('sExtraBoxes2', 119, patterns[4])
        call('ExtraInitializeNewGamePlus')
        assert read('sExtraParty', 0) == zero and read('sExtraDayCare', 0) == zero
        assert read('sExtraActiveBox', 0) == patterns[3]
        assert read('sExtraBoxes2', 119) == patterns[4]
        # Exercise the real party/PC/daycare entry points with the record hooks.
        put('wPartyCount', 0)
        put('wMonDataLocation', 0x80)
        put('wIsInBattle', 0)
        put('wCurEnemyLVL', 20)
        put('wcf91', ids['BULBASAUR'])
        call('AddPartyMon')
        write('sExtraParty', 0, patterns[5])
        put('wNumInBox', 0)
        put('wWhichPokemon', 0)
        put('wMoveMonType', 1)
        call('MoveMon')
        assert read('sExtraActiveBox', 0) == patterns[5]
        put('wRemoveMonFromBox', 0)
        call('RemovePokemon')
        assert read('sExtraParty', 0) == zero
        put('wMoveMonType', 0)
        put('wcf91', ids['BULBASAUR'])
        call('MoveMon')
        assert read('sExtraParty', 0) == patterns[5]
        put('wRemoveMonFromBox', 1)
        call('RemovePokemon')
        assert read('sExtraActiveBox', 0) == zero
        put('wMoveMonType', 3)
        call('MoveMon')
        assert read('sExtraDayCare', 0) == patterns[5]
        put('wRemoveMonFromBox', 0)
        call('RemovePokemon')
        put('wMoveMonType', 2)
        call('MoveMon')
        assert read('sExtraParty', 0) == patterns[5]
        assert read('sExtraDayCare', 0) == zero
        # Actual swap path uses a one-based first selection.
        put('wMonDataLocation', 0x80)
        put('wcf91', ids['BULBASAUR'])
        call('AddPartyMon')
        write('sExtraParty', 1, patterns[6])
        put('wMenuItemToSwap', 0)
        put('wWhichPokemon', 0)
        call('SwitchPartyMon_InitVarOrSwapData')
        put('wCurrentMenuItem', 1)
        call('SwitchPartyMon_InitVarOrSwapData')
        assert read('sExtraParty', 0) == patterns[6]
        assert read('sExtraParty', 1) == patterns[5]
        hp = syms['wPartyMon1HP'][1]
        game.memory[hp:hp + 2] = [0, 0]
        call('HealParty')
        assert read('sExtraParty', 0) == patterns[6]
        assert read('sExtraParty', 1) == patterns[5]
        # Removal clears the old record; a same-species gift cannot inherit it.
        put('wWhichPokemon', 1)
        put('wRemoveMonFromBox', 0)
        call('RemovePokemon')
        assert read('sExtraParty', 1) == zero
        put('wMonDataLocation', 0x80)
        put('wcf91', ids['BULBASAUR'])
        call('AddPartyMon')
        assert read('sExtraParty', 1) == initial_moves('wPartyMon2Moves')
        write('sExtraParty', 1, patterns[5])
        # The real direct-to-box capture path inserts at the front.
        bank, address = syms['AskName']
        game.memory[bank, address] = 0xc9  # skip the interactive naming screen
        put('wNumInBox', 2)
        put('wBoxSpecies', ids['BULBASAUR'])
        game.memory[syms['wBoxSpecies'][1] + 1] = ids['BULBASAUR']
        game.memory[syms['wBoxSpecies'][1] + 2] = 0xff
        write('sExtraActiveBox', 0, patterns[7])
        write('sExtraActiveBox', 1, patterns[8])
        put('wcf91', ids['BULBASAUR'])
        put('wCurEnemyLVL', 5)
        put('wEnemyMonLevel', 5)
        call('SendNewMonToBox')
        assert read('sExtraActiveBox', 0) == initial_moves('wBoxMon1Moves')
        assert read('sExtraActiveBox', 1) == patterns[7]
        assert read('sExtraActiveBox', 2) == patterns[8]
        call('SaveSAVtoSRAM')
        write('sExtraParty', 0, zero)
        for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
            call(name)
            assert not (game.register_file.F & 0x10), (version, name)
        assert read('sExtraParty', 0) == patterns[6]
        game.stop(save=True)
        game = PyBoy(str(rom), window='null', sound_emulated=False)
        game.set_emulation_speed(0)
        game.tick(90, False)
        for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
            call(name)
            assert not (game.register_file.F & 0x10), (version, 'restart', name)
        assert read('sExtraParty', 0) == patterns[6]
        assert read('sExtraParty', 1) == patterns[5]
        write('sExtraParty', 0, patterns[9])
        call('SaveSAVtoSRAM')
        write('sExtraParty', 0, zero)
        for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
            call(name)
            assert not (game.register_file.F & 0x10), (version, 'second save', name)
        assert read('sExtraParty', 0) == patterns[9]
        print(version + ': working record insert, remove, swap and transfer helpers passed')
    finally:
        game.stop(save=False)
        directory.cleanup()


def exercise_box_change(version):
    syms = symbols(ROOT / (version + '.sym'))
    game = PyBoy(str(ROOT / (version + '.gbc')), window='null', sound_emulated=False)
    game.set_emulation_speed(0)
    game.tick(90, False)

    def patch(label, code):
        bank, address = syms[label]
        game.memory[bank, address:address + len(code)] = code

    def sram(bank):
        game.memory[0] = 10
        game.memory[0x4000] = bank

    try:
        # Suppress menu/graphics/audio, while retaining the real box transfer
        # and automatic save. Choose box 7 from the current box 1.
        for label in ('PrintText', 'DisplayChangeBoxMenu', 'UpdateSprites',
                      'RestoreMapTextPointer', 'SetMapTextPointer', 'PlaySoundWaitForCurrent',
                      'WaitForSoundToFinish'):
            patch(label, [0xc9])
        menu = syms['wCurrentMenuItem'][1]
        patch('YesNoChoice', [0xaf, 0xea, menu & 255, menu >> 8, 0xc9])
        patch('HandleMenuInput', [0x3e, 6, 0xea, menu & 255, menu >> 8, 0xaf, 0xc9])
        size = syms['wBoxDataEnd'][1] - syms['wBoxDataStart'][1]
        old = bytearray((i * 13 + 17) & 255 for i in range(size))
        new = bytearray((i * 11 + 31) & 255 for i in range(size))
        for data in (old, new):
            data[0] = 20
            data[1:21] = bytes([0x99] * 20)
            data[21] = 0xff
        start = syms['wBoxDataStart'][1]
        game.memory[start:start + size] = list(old)
        sram(3)
        box7 = syms['sBox7'][1]
        game.memory[box7:box7 + size] = list(new)
        old_records = bytes((i * 7 + 9) & 255 for i in range(20 * SIZE))
        new_records = bytes((i * 5 + 15) & 255 for i in range(20 * SIZE))
        sram(4)
        active = syms['sExtraActiveBox'][1]
        game.memory[active:active + len(old_records)] = list(old_records)
        sram(6)
        stored = syms['sExtraBoxes2'][1]
        game.memory[stored:stored + len(new_records)] = list(new_records)
        def invoke(label):
            bank, target = syms[label]
            game.memory[0x2000] = game.memory[0xffb8] = bank
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe
            game.register_file.PC = 0x100
            for _ in range(400):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106):
                    return
            raise AssertionError((version, label, hex(game.register_file.PC)))
        # Cancelling the first box selection must not erase the prior save's
        # stored boxes or make their extension checksum inconsistent.
        game.memory[syms['wCurrentBoxNum'][1]] = 0
        sram(2)
        game.memory[0xa000] = 0x6a
        invoke('GetMonCountsForAllBoxes')
        counts = syms['wBoxMonCounts'][1]
        assert bytes(game.memory[counts:counts + 12]) == bytes([20] + [0] * 11)
        patch('HandleMenuInput', [0x3e, 2, 0xc9])
        invoke('ChangeBox')
        sram(2)
        assert game.memory[0xa000] == 0x6a, (version, 'cancel erased box')
        game.memory[syms['wCurrentBoxNum'][1]] = 0x80
        patch('HandleMenuInput', [0x3e, 6, 0xea, menu & 255, menu >> 8, 0xaf, 0xc9])
        invoke('ChangeBox')
        assert bytes(game.memory[start:start + size]) == new
        sram(2)
        box1 = syms['sBox1'][1]
        assert bytes(game.memory[box1:box1 + size]) == old
        sram(4)
        assert bytes(game.memory[active:active + len(new_records)]) == new_records
        sram(5)
        assert bytes(game.memory[0xa000:0xa000 + len(old_records)]) == old_records
        sram(6)
        assert bytes(game.memory[stored:stored + len(new_records)]) == bytes(len(new_records))
        print(version + ': real full-box change and automatic save passed')
    finally:
        game.stop(save=False)


if __name__ == '__main__':
    exercise('pokered')
    exercise('pokeblue')
    exercise_box_change('pokered')
    exercise_box_change('pokeblue')
