#!/usr/bin/env python3
"""Check Medic Badge on the real trainer-victory reward path."""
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
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def word(n, v): game.memory[addr(n):addr(n)+2] = [v >> 8, v & 255]
        def read(n): return int.from_bytes(bytes(game.memory[addr(n):addr(n)+2]), 'big')
        def call(n):
            bank, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = bank or 1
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
            call('ExtraInitialize'); call('AbilityResetBattle')
            put('wPartyCount', 6); put('wPlayerMonNumber', 2)
            put('wIsInBattle', 2); put('wLinkState', 0); put('wd72d', 0)
            cases = ((50, 100, True, 60), (0, 100, True, 0), (99, 100, True, 100),
                     (4, 9, True, 5), (40, 100, False, 40), (65000, 65535, True, 65535))
            for i, (hp, maximum, has_item, _) in enumerate(cases):
                word(f'wPartyMon{i+1}HP', hp); word(f'wPartyMon{i+1}MaxHP', maximum)
                held(i, items['MEDIC_BADGE'] if has_item else 0)
            word('wBattleMonHP', 99)
            call('PrintEndBattleText')
            for i, (_, _, _, expected) in enumerate(cases):
                assert read(f'wPartyMon{i+1}HP') == expected, (version, i, read(f'wPartyMon{i+1}HP'), expected)
            assert read('wBattleMonHP') == 100
            # Wild and link contexts must not receive trainer-victory healing.
            for battle, link in ((1, 0), (2, 4)):
                put('wIsInBattle', battle); put('wLinkState', link)
                word('wPartyMon1HP', 50); call('HeldItemMedicBadge'); assert read('wPartyMon1HP') == 50
            print(f'{version} {"CGB" if cgb else "DMG"}: Medic Badge trainer victory and HP boundaries passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
