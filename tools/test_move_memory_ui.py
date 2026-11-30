#!/usr/bin/env python3
"""Exercise move memory menus with real PyBoy joypad input."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    ids = constants(ROOT / 'constants/pokemon_constants.asm')
    with TemporaryDirectory() as directory:
        rom = Path(directory) / (version + '.gbc')
        shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0)
        game.tick(100, False)
        def addr(name): return syms[name][1]
        def put(name, value): game.memory[addr(name)] = value
        def call(name):
            bank, target = syms[name]
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe
            game.register_file.PC = 0x100
            for _ in range(200):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, name, hex(game.register_file.PC)))
        events = []
        for name in ('DisplayPCMainMenu', 'MoveMemoryManagePC', 'HandlePartyMenuInput', 'MoveMemoryManagePC.chooseSlot',
                     'MoveMemoryManagePC.noMoves', 'DisplayListMenuIDLoop', 'MoveMemoryManagePC.showMoveInfo',
                     'YesNoChoice', 'MoveMemoryStatusWait', 'MoveMemoryStatusWait.choose'):
            bank, address = syms[name]
            game.hook_register(bank, address, lambda label: events.append(label), name)
        def wait(name, old=0):
            for _ in range(300):
                if events.count(name) > old: return
                game.tick(1, False)
            raise AssertionError((version, 'waiting', name, events[-12:], hex(game.register_file.PC), hex(game.memory[0xffb8]), hex(game.register_file.SP), bytes(game.memory[game.register_file.SP:game.register_file.SP+24]).hex(), hex(game.memory[0xff40]), hex(game.memory[0xff0f]), hex(game.memory[0xffff])))
        def press(button):
            game.button_press(button)
            game.tick(6, False)
            game.button_release(button)
            game.tick(14, False)
        def launch(label):
            bank, target = syms[label]
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xfb, 0xcd, target & 255, target >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = 1
            game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe
            game.register_file.PC = 0x100
        try:
            call('ExtraInitialize')
            put('wPartyCount', 0)
            put('wMonDataLocation', 0x80)
            put('wIsInBattle', 0)
            put('wCurEnemyLVL', 5)
            put('wcf91', ids['BULBASAUR'])
            call('AddPartyMon')
            put('wMonDataLocation', 0x80)
            put('wcf91', ids['BULBASAUR'])
            call('AddPartyMon')
            put('wWhichPokemon', 1)
            put('wPartyMon2Moves', 15)  # CUT, for an HM replacement test
            put('wMoveNum', 15)
            call('MoveMemoryLearned')
            for move in range(51, 111):
                put('wMoveNum', move)
                call('MoveMemoryLearned')
            put('wJoyIgnore', 0)
            put('wPartyAndBillsPCSavedMenuItem', 0)
            put('wForcePlayerToChooseMon', 0)
            put('wNumHoFTeams', 0)
            game.memory[addr('wEventFlags') + 0x25 // 8] &= ~(1 << (0x25 % 8))
            game.memory[0xfff9] = 0
            for address in (0xffc1, 0xffc6, 0xffcb):
                game.memory[address] = 0
            game.memory[addr('wFlags_0xcd60')] |= 1 << 5
            game.memory[0xff40] = 0xe3
            original_first = bytes(game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves') + 4])
            original = bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4])
            game.memory[0] = 10
            game.memory[0x4000] = 4
            history_start = addr('sExtraParty') + 40
            history = bytes(game.memory[history_start:history_start + 31])
            known = [move for move in range(1, 247) if history[(move - 1) // 8] & (1 << ((move - 1) % 8))]
            expected_list = bytes(move for move in known if move not in original)
            scratch = addr('wMoveBuffer') + 45
            game.memory[scratch:scratch + 2] = [0xa3, 0x5c]
            launch('PCMainMenu')
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('DisplayPCMainMenu')
            game.tick(60, False)
            assert game.memory[addr('wMaxMenuItem')] == 3
            manage_label = bytes(0x7f if char == ' ' else 0x80 + ord(char) - ord('A') for char in 'MANAGE MOVES')
            menu_row = addr('wTileMap') + 6 * 20 + 2
            assert bytes(game.memory[menu_row:menu_row + len(manage_label)]) == manage_label
            press('down')
            press('down')
            press('a')
            wait('MoveMemoryManagePC')
            wait('HandlePartyMenuInput')
            game.tick(90, False)
            press('down')
            press('a')
            wait('MoveMemoryManagePC.chooseSlot')
            game.tick(45, False)
            # Move down to the first empty slot, then choose it.
            press('down')
            press('down')
            cursor_addr = addr('wMenuCursorLocation')
            cursor = game.memory[cursor_addr] | (game.memory[cursor_addr + 1] << 8)
            assert cursor == addr('wTileMap') + 7 * 20 + 1, (version, 'slot cursor', hex(cursor), game.memory[addr('wCurrentMenuItem')], game.memory[addr('wMaxMenuItem')], game.memory[0xfff6])
            sprite_backup = bytes(game.memory[addr('wSpriteStateData1'):addr('wSpriteStateData1') + 256])
            press('a')
            wait('DisplayListMenuIDLoop')
            game.tick(30, False)
            listing = addr('wSpriteStateData1')
            assert game.memory[listing] == len(expected_list), (version, 'remembered list count', game.memory[listing], known, original, game.memory[addr('wMoveBuffer') + 45], bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4]))
            assert bytes(game.memory[listing + 1:listing + 1 + len(expected_list)]) == expected_list
            # Scroll through remembered moves and inspect the highlighted one.
            for _ in range(49):
                press('down')
            press('a')
            wait('MoveMemoryManagePC.showMoveInfo')
            assert bytes(game.memory[addr('wSpriteStateData1'):addr('wSpriteStateData1') + 256]) == sprite_backup
            selected = game.memory[addr('wMoveNum')]
            game.tick(60, False)
            tilemap = addr('wTileMap')
            for row, label in ((5, 'TYPE'), (7, 'PWR'), (9, 'PP'), (11, 'ACC')):
                expected = bytes(0x80 + ord(char) - ord('A') for char in label)
                assert bytes(game.memory[tilemap + row * 20 + 1:tilemap + row * 20 + 1 + len(expected)]) == expected
            move_bank, move_table = syms['Moves']
            rom_data = rom.read_bytes()
            move_offset = move_bank * 0x4000 + move_table - 0x4000 + (selected - 1) * 6
            move_data = rom_data[move_offset:move_offset + 6]
            def number_tiles(value, width):
                return bytes(0x7f if char == ' ' else 0xf6 + int(char) for char in str(value).rjust(width))
            power_tiles = b'\xe3\xe3' if move_data[2] < 2 else number_tiles(move_data[2], 3)
            assert bytes(game.memory[tilemap + 7 * 20 + 7:tilemap + 7 * 20 + 7 + len(power_tiles)]) == power_tiles
            assert bytes(game.memory[tilemap + 9 * 20 + 7:tilemap + 9 * 20 + 9]) == number_tiles(move_data[5], 2)
            assert game.memory[addr('wPlayerMoveType')] == move_data[3]
            if move_data[4]:
                assert game.memory[addr('wcd6d')] == (move_data[4] * 100 + 127) // 255
                accuracy_tiles = number_tiles((move_data[4] * 100 + 127) // 255, 3)
                assert bytes(game.memory[tilemap + 11 * 20 + 7:tilemap + 11 * 20 + 10]) == accuracy_tiles
            press('a')  # confirm
            wait('MoveMemoryManagePC.chooseSlot', old=1)
            current = bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4])
            assert selected in current and selected not in original, (version, selected, original, current)
            assert original[2] == 0 and current[2] == selected
            assert bytes(game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves') + 4]) == original_first
            game.tick(45, False)
            # A replacement with PP Ups must warn; choosing No preserves it.
            game.memory[addr('wPartyMon2PP')] = 0x85
            list_count = events.count('DisplayListMenuIDLoop')
            press('a')
            wait('DisplayListMenuIDLoop', old=list_count)
            game.tick(25, False)
            info_count = events.count('MoveMemoryManagePC.showMoveInfo')
            press('a')
            wait('MoveMemoryManagePC.showMoveInfo', old=info_count)
            game.tick(45, False)
            yes_count = events.count('YesNoChoice')
            press('a')
            wait('YesNoChoice', old=yes_count)
            game.tick(45, False)
            slots_count = events.count('MoveMemoryManagePC.chooseSlot')
            press('down')
            press('a')
            wait('MoveMemoryManagePC.chooseSlot', old=slots_count)
            assert bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4]) == current
            assert game.memory[addr('wPartyMon2PP')] == 0x85
            # Cancelling the list also returns without changing moves.
            game.tick(40, False)
            list_count = events.count('DisplayListMenuIDLoop')
            press('a')
            wait('DisplayListMenuIDLoop', old=list_count)
            game.tick(25, False)
            slots_count = events.count('MoveMemoryManagePC.chooseSlot')
            press('b')
            wait('MoveMemoryManagePC.chooseSlot', old=slots_count)
            assert bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4]) == current
            game.tick(45, False)
            # Confirm the same warning: the HM is replaceable and its PP Ups
            # are removed, while the recalled move receives full base PP.
            list_count = events.count('DisplayListMenuIDLoop')
            press('a')
            wait('DisplayListMenuIDLoop', old=list_count)
            game.tick(25, False)
            info_count = events.count('MoveMemoryManagePC.showMoveInfo')
            press('a')
            wait('MoveMemoryManagePC.showMoveInfo', old=info_count)
            replacement = game.memory[addr('wMoveNum')]
            game.tick(45, False)
            yes_count = events.count('YesNoChoice')
            press('a')
            wait('YesNoChoice', old=yes_count)
            game.tick(45, False)
            slots_count = events.count('MoveMemoryManagePC.chooseSlot')
            press('a')
            wait('MoveMemoryManagePC.chooseSlot', old=slots_count)
            assert game.memory[addr('wPartyMon2Moves')] == replacement and replacement != 15
            move_bank, move_table = syms['Moves']
            rom_data = rom.read_bytes()
            base_pp = rom_data[move_bank * 0x4000 + move_table - 0x4000 + (replacement - 1) * 6 + 5]
            assert game.memory[addr('wPartyMon2PP')] == base_pp
            game.tick(45, False)
            press('b')
            wait('DisplayPCMainMenu', old=1)
            game.tick(60, False)
            press('b')
            wait('returned')
            assert game.memory[addr('wUpdateSpritesEnabled')] == 1
            assert bytes(game.memory[scratch:scratch + 2]) == bytes([0xa3, 0x5c])
            game.hook_deregister(0, 0x104)
            put('wWhichPokemon', 1)
            put('wMonDataLocation', 0)
            put('wIsInBattle', 0)
            pp_addr = addr('wPartyMon2PP')
            game.memory[pp_addr:pp_addr + 4] = [0x84, 0x45, 0x06, 0]
            call('LoadMonData')
            before_moves = bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4])
            before_pp = bytes(game.memory[pp_addr:pp_addr + 4])
            events.clear()
            launch('StatusScreen2')
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('MoveMemoryStatusWait')
            game.tick(30, False)
            press('select')
            wait('MoveMemoryStatusWait.choose')
            game.tick(20, False)
            press('a')
            wait('MoveMemoryStatusWait.choose', old=1)
            game.tick(20, False)
            press('b')
            wait('MoveMemoryStatusWait', old=1)
            assert bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4]) == before_moves
            assert bytes(game.memory[pp_addr:pp_addr + 4]) == before_pp
            game.tick(30, False)
            press('select')
            wait('MoveMemoryStatusWait.choose', old=2)
            game.tick(20, False)
            press('a')
            wait('MoveMemoryStatusWait.choose', old=3)
            game.tick(20, False)
            press('down')
            cursor = game.memory[cursor_addr] | (game.memory[cursor_addr + 1] << 8)
            assert cursor == addr('wTileMap') + 11 * 20 + 1, (version, 'status cursor', hex(cursor))
            press('a')
            wait('MoveMemoryStatusWait', old=2)
            after_moves = bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4])
            after_pp = bytes(game.memory[pp_addr:pp_addr + 4])
            assert after_moves == bytes([before_moves[1], before_moves[0], before_moves[2], before_moves[3]])
            assert after_pp == bytes([before_pp[1], before_pp[0], before_pp[2], before_pp[3]])
            game.tick(30, False)
            press('b')
            wait('returned')
            game.hook_deregister(0, 0x104)
            put('wPartyAndBillsPCSavedMenuItem', 0)
            events.clear()
            launch('PCMainMenu')
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('DisplayPCMainMenu')
            game.tick(60, False)
            press('down')
            press('down')
            press('a')
            wait('HandlePartyMenuInput')
            game.tick(90, False)
            press('a')
            wait('MoveMemoryManagePC.chooseSlot')
            game.tick(45, False)
            press('a')
            wait('MoveMemoryManagePC.noMoves')
            game.tick(45, False)
            slots_count = events.count('MoveMemoryManagePC.chooseSlot')
            press('a')
            wait('MoveMemoryManagePC.chooseSlot', old=slots_count)
            game.tick(45, False)
            press('b')
            wait('DisplayPCMainMenu', old=1)
            game.tick(60, False)
            press('b')
            wait('returned')
            game.hook_deregister(0, 0x104)
            game.memory[scratch:scratch + 2] = [0xa3, 0x5c]
            events.clear()
            launch('PCMainMenu')
            game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
            wait('DisplayPCMainMenu')
            game.tick(60, False)
            press('down')
            press('down')
            press('a')
            wait('HandlePartyMenuInput')
            game.tick(90, False)
            press('b')
            wait('DisplayPCMainMenu', old=1)
            assert bytes(game.memory[scratch:scratch + 2]) == bytes([0xa3, 0x5c])
            game.tick(60, False)
            press('b')
            wait('returned')
            for league, max_item, row in ((0, 4, 8), (1, 5, 10)):
                game.hook_deregister(0, 0x104)
                game.memory[addr('wEventFlags') + 0x25 // 8] |= 1 << (0x25 % 8)
                put('wNumHoFTeams', league)
                events.clear()
                launch('DisplayPCMainMenu')
                game.hook_register(0, 0x104, lambda _: events.append('returned'), None)
                wait('returned')
                assert game.memory[addr('wMaxMenuItem')] == max_item
                menu_row = addr('wTileMap') + row * 20 + 2
                assert bytes(game.memory[menu_row:menu_row + len(manage_label)]) == manage_label
            game.hook_deregister(0, 0x104)
            saved_moves = bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4])
            saved_pp = bytes(game.memory[addr('wPartyMon2PP'):addr('wPartyMon2PP') + 4])
            game.memory[0] = 10
            game.memory[0x4000] = 4
            second_history = addr('sExtraParty') + 40
            saved_history = bytes(game.memory[second_history:second_history + 40])
            assert saved_history[(15 - 1) // 8] & (1 << ((15 - 1) % 8))
            game.memory[0] = 0
            call('SaveSAVtoSRAM')
            game.stop(save=True)
            game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
            game.set_emulation_speed(0)
            game.tick(100, False)
            for name in ('LoadSAV0', 'LoadSAV1', 'LoadSAV2', 'ExtraLoad'):
                call(name)
                assert not (game.register_file.F & 0x10), (version, 'restart', name)
            assert bytes(game.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves') + 4]) == saved_moves
            assert bytes(game.memory[addr('wPartyMon2PP'):addr('wPartyMon2PP') + 4]) == saved_pp
            game.memory[0] = 10
            game.memory[0x4000] = 4
            assert bytes(game.memory[second_history:second_history + 40]) == saved_history
            print(version + (' CGB' if cgb else ' DMG') + ': actual PC recall and status move-swap inputs passed')
        finally:
            game.stop(save=False)


if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True):
            validate(version, cgb)
