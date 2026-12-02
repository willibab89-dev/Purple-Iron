#!/usr/bin/env python3
"""Test Leftovers' end-of-round healing and party HP synchronization."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc')
        shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def word(n, v): game.memory[addr(n):addr(n)+2] = [v >> 8, v & 255]
        def read(n): return int.from_bytes(bytes(game.memory[addr(n):addr(n)+2]), 'big')
        def call(n):
            bank, a = syms[n]
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(200):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC), hex(game.memory[0xffb8]), hex(game.register_file.SP), bytes(game.memory[game.register_file.SP:game.register_file.SP+24]).hex()))
        def held(i, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + 40 * i + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        try:
            call('ExtraInitialize')
            put('wPartyCount', 2); put('wPlayerMonNumber', 1)
            put('wIsInBattle', 2); put('wResidualRoundDone', 0)
            held(0, 0); held(1, items['LEFTOVERS'])
            for current, maximum, expected in ((0, 160, 0), (1, 2, 2), (40, 160, 50), (159, 160, 160), (160, 160, 160), (90, 159, 99)):
                word('wBattleMonHP', current); word('wPartyMon2HP', current); word('wBattleMonMaxHP', maximum)
                call('HeldItemResidualHealing')
                assert read('wBattleMonHP') == expected, (version, current, maximum, read('wBattleMonHP'))
                assert read('wPartyMon2HP') == expected
            # Dream Dust only heals a sleeping holder, using 1/8 max HP.
            held(1, items['DREAM_DUST'])
            for status, current, maximum, expected in ((0, 40, 160, 40), (8, 40, 160, 40), (1, 40, 160, 60), (7, 1, 2, 2), (1, 159, 160, 160), (1, 0, 160, 0)):
                put('wBattleMonStatus', status)
                word('wBattleMonHP', current); word('wPartyMon2HP', current); word('wBattleMonMaxHP', maximum)
                call('HeldItemResidualHealing')
                assert read('wBattleMonHP') == expected, (version, 'Dream Dust', status, current, maximum, read('wBattleMonHP'))
                assert read('wPartyMon2HP') == expected
            # The item on a different party member must not affect the active one.
            put('wBattleMonStatus', 1)
            word('wBattleMonHP', 40); word('wPartyMon2HP', 40); word('wBattleMonMaxHP', 160)
            put('wPlayerMonNumber', 0)
            call('HeldItemResidualHealing'); assert read('wBattleMonHP') == 40
            # The real residual dispatcher runs the effect only once even
            # when its completion path is invoked repeatedly in the round.
            held(1, items['LEFTOVERS']); put('wBattleMonStatus', 0)
            put('wPlayerMonNumber', 1); put('wResidualRoundDone', 0)
            for name in ('ResidualTickSide', 'ResidualClearFainted', 'DrawHUDsAndHPBars'):
                bank, position = syms[name]; game.memory[bank, position] = 0xc9
            call('ResidualEndRound'); assert read('wBattleMonHP') == 50
            call('ResidualEndRound'); assert read('wBattleMonHP') == 50
            print(f'{version} {"CGB" if cgb else "DMG"}: Leftovers and Dream Dust healing and party sync passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
