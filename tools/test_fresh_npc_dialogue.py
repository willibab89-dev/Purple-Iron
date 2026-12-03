#!/usr/bin/env python3
"""Verify both choices of the revised informational NPCs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def patch(n):
            bank, a = syms[n]; game.memory[bank, a] = 0xc9
        seen, selection = [], [0]
        def text_hook(_): seen.append(game.register_file.HL)
        def choice_hook(_): game.memory[addr('wCurrentMenuItem')] = selection[0]
        for label, hook in (('PrintText', text_hook), ('YesNoChoice', choice_hook)):
            patch(label); bank, a = syms[label]; game.hook_register(bank, a, hook, None)
        patch('TextScriptEnd')
        def call(label):
            bank, a = syms[label]; a += 1  # TX_ASM byte
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(300):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, label, hex(game.register_file.PC)))
        try:
            for npc in ('SchoolText1', 'SchoolText2', 'PewterHouse1Text3', 'PewterHouse2Text1', 'PewterHouse2Text2'):
                for choice in (0, 1):
                    seen.clear(); selection[0] = choice; call(npc)
                    expected = [addr(npc+'Question'), addr(npc+('Answer' if choice == 0 else 'Decline'))]
                    assert seen == expected, (version, npc, choice, seen, expected)
            print(f'{version} {"CGB" if cgb else "DMG"}: NPC dialogue choices passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
