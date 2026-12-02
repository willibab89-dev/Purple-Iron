#!/usr/bin/env python3
"""Check Gravity Charm against actual wild Teleport behavior."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants, MOVES


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def patch(n, code):
            b, a = syms[n]; game.memory[b, a:a+len(code)] = code
        def call(n):
            b, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = b or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(200):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def held(i, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + i * 40 + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        try:
            call('ExtraInitialize')
            for n in ('PrintText', 'DelayFrames', 'PlayBattleAnimation', 'ReadPlayerMonCurHPAndStatus'):
                patch(n, [0xc9])
            put('wPartyCount', 2); put('wPlayerMonNumber', 0); put('wLinkState', 0)
            put('wIsInBattle', 1); put('wBattleMonLevel', 30); put('wCurEnemyLVL', 50)
            put('wEnemyMoveNum', MOVES['TELEPORT']); put('wPlayerMoveNum', MOVES['TELEPORT'])
            for active, other, turn, expected in ((True, False, 1, 0), (False, True, 1, 1), (False, False, 1, 1), (True, False, 0, 1)):
                held(0, items['GRAVITY_CHARM'] if active else 0)
                held(1, items['GRAVITY_CHARM'] if other else 0)
                game.memory[0xfff3] = turn; put('wEscapedFromBattle', 0)
                if turn == 0: put('wBattleMonLevel', 50); put('wCurEnemyLVL', 30)
                else: put('wBattleMonLevel', 30); put('wCurEnemyLVL', 50)
                call('SwitchAndTeleportEffect')
                assert game.memory[addr('wEscapedFromBattle')] == expected, (version, active, other, turn)
            # Non-Teleport enemy actions and trainer battles remain untouched.
            held(0, items['GRAVITY_CHARM']); game.memory[0xfff3] = 1
            put('wEnemyMoveNum', MOVES['TACKLE']); put('wIsInBattle', 1)
            call('HeldItemEntryTryPhaze'); assert game.register_file.F & 128
            put('wEnemyMoveNum', MOVES['TELEPORT']); put('wIsInBattle', 2)
            call('HeldItemEntryTryPhaze'); assert game.register_file.F & 128
            # Exercise the Safari flee branch itself. At level 128 the wild
            # mon normally flees immediately; a holder in any party slot
            # returns to the Safari menu instead.
            patch('PrintSafariZoneBattleText', [0xc9])
            code = rom.read_bytes()
            sbank, _ = syms['StartBattle']
            hbank, helper = syms['HeldItemSafariFleeCheck']
            _, bankswitch = syms['Bankswitch']
            pattern = bytes([0x21, helper & 255, helper >> 8, 0x06, hbank, 0xcd,
                             bankswitch & 255, bankswitch >> 8, 0x38])
            segment = code[sbank * 0x4000:(sbank + 1) * 0x4000]
            offset = segment.index(pattern)
            disp = segment[offset + len(pattern)]
            if disp >= 128: disp -= 256
            branch_target = 0x4000 + offset + len(pattern) + 1 + disp
            entry = 0x4000 + offset
            outcomes = []
            def stop(label):
                outcomes.append(label)
                game.register_file.PC = 0x104
            game.hook_register(sbank, branch_target, stop, 'stayed')
            flee_bank, flee_addr = syms['EnemyRan']
            game.hook_register(flee_bank, flee_addr, stop, 'fled')
            put('wEnemyMonLevel', 128); put('wPartyCount', 2)
            for present, expected in ((False, 'fled'), (True, 'stayed')):
                held(0, 0); held(1, items['GRAVITY_CHARM'] if present else 0)
                outcomes.clear()
                game.memory[0x2000] = game.memory[0xffb8] = sbank
                game.memory[0, 0x100:0x108] = [0xf3, 0, 0, 0, 0xc3, 4, 1, 0]
                game.memory[0xffff] = game.memory[0xff0f] = 0
                game.register_file.SP = 0xdffe; game.register_file.PC = entry
                for _ in range(100):
                    game.tick(1, False)
                    if outcomes: break
                assert outcomes == [expected], (version, 'Safari', present, outcomes)
            print(f'{version} {"CGB" if cgb else "DMG"}: Gravity Charm, wild Teleport and Safari flee passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
