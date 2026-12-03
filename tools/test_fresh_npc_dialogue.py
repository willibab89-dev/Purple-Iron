#!/usr/bin/env python3
"""Verify both choices of the revised informational NPCs."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def patch(n):
            bank, a = syms[n]; game.memory[bank, a] = 0xc9
        seen, selection = [], []
        def text_hook(_): seen.append(game.register_file.HL)
        def choice_hook(_): game.memory[addr('wCurrentMenuItem')] = selection.pop(0)
        for label, hook in (('PrintText', text_hook), ('YesNoChoice', choice_hook)):
            patch(label); bank, a = syms[label]; game.hook_register(bank, a, hook, None)
        patch('TextScriptEnd')
        def call(label, offset=1):
            bank, a = syms[label]; a += offset  # Skip TX_ASM for text entries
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
                    seen.clear(); selection[:] = [choice] + ([1] if npc in ('SchoolText2', 'PewterHouse2Text1') else []); call(npc)
                    expected = [addr(npc+'Question'), addr(npc+('Answer' if choice == 0 else 'Decline'))]
                    if npc == 'SchoolText2': expected += [addr('SchoolTeacherOffer'), addr('SchoolTeacherDeclined')]
                    if npc == 'PewterHouse2Text1': expected += [addr('PewterTeacherOffer'), addr('PewterTeacherDeclined')]
                    assert seen == expected and not selection, (version, npc, choice, seen, expected)
            # Accepting the teacher's challenge starts the correct trainer and
            # defeat flags remain separate from the existing schoolboy.
            flag = addr('wEventFlags') + 0x91d // 8
            game.memory[flag] = 8  # schoolboy defeated; teacher not defeated
            for n, value in (('wCurMap', 0x2b), ('wSpriteIndex', 2), ('wCurMapScript', 0),
                             ('wSchoolCurScript', 0), ('wFlags_D733', 0), ('wFlags_0xcd60', 0), ('wLinkState', 0)):
                game.memory[addr(n)] = value
            game.memory[addr('wMapSpriteExtraData')+2:addr('wMapSpriteExtraData')+4] = [200 + TRAINERS['JR_TRAINER_F'], 24]
            patch('PlayTrainerMusic'); selection[:] = [0, 1]; seen.clear(); call('SchoolText2')
            assert game.memory[addr('wCurMapScript')] == 0 and game.memory[flag] == 8
            selection[:] = [0, 0]; seen.clear(); call('SchoolText2')
            assert game.memory[addr('wCurOpponent')] == 200 + TRAINERS['JR_TRAINER_F']
            assert game.memory[addr('wTrainerNo')] == 24 and game.memory[addr('wCurMapScript')] == 2
            assert game.memory[flag] == 8  # not defeated before battle
            game.memory[addr('wIsInBattle')] = 0xff; game.memory[addr('wd730')] = 0
            call('SchoolScript', 0); assert game.memory[flag] == 8
            game.memory[addr('wCurMapScript')] = 0; game.memory[addr('wFlags_D733')] = 0
            game.memory[addr('wFlags_0xcd60')] = 0; selection[:] = [0, 0]; seen.clear(); call('SchoolText2')
            assert game.memory[addr('wCurMapScript')] == 2
            game.memory[addr('wIsInBattle')] = 2; game.memory[addr('wd730')] = 0
            call('SchoolScript', 0)
            assert game.memory[flag] & 0x28 == 0x28 and game.memory[addr('wSchoolCurScript')] == 0
            selection[:] = [1]; seen.clear(); call('SchoolText2')
            assert not selection and addr('SchoolTeacherOffer') not in seen
            # The Pewter teacher is independent of the collector and school trainers.
            game.memory[flag] = 0x28  # schoolboy and school teacher defeated
            pewter_flag = addr('wEventFlags') + 0x927 // 8
            game.memory[pewter_flag] = 8  # collector defeated; teacher available
            for n, value in (('wCurMap', 0x39), ('wSpriteIndex', 1), ('wCurMapScript', 0),
                             ('wPewterHouse2CurScript', 0), ('wFlags_D733', 0), ('wFlags_0xcd60', 0)):
                game.memory[addr(n)] = value
            game.memory[addr('wMapSpriteExtraData'):addr('wMapSpriteExtraData')+2] = [200 + TRAINERS['SCIENTIST'], 14]
            selection[:] = [0, 1]; seen.clear(); call('PewterHouse2Text1')
            assert game.memory[addr('wCurMapScript')] == 0 and game.memory[pewter_flag] == 8 and game.memory[flag] == 0x28
            selection[:] = [0, 0]; seen.clear(); call('PewterHouse2Text1')
            assert game.memory[addr('wCurOpponent')] == 200 + TRAINERS['SCIENTIST']
            assert game.memory[addr('wTrainerNo')] == 14 and game.memory[addr('wCurMapScript')] == 2
            assert game.memory[pewter_flag] == 8 and game.memory[flag] == 0x28
            game.memory[addr('wIsInBattle')] = 0xff; game.memory[addr('wd730')] = 0
            call('PewterHouse2Script', 0); assert game.memory[pewter_flag] == 8
            game.memory[addr('wCurMapScript')] = 0; game.memory[addr('wFlags_D733')] = 0
            game.memory[addr('wFlags_0xcd60')] = 0; selection[:] = [0, 0]; seen.clear(); call('PewterHouse2Text1')
            assert game.memory[addr('wCurMapScript')] == 2
            game.memory[addr('wIsInBattle')] = 2; game.memory[addr('wd730')] = 0
            call('PewterHouse2Script', 0)
            assert game.memory[pewter_flag] & 0x88 == 0x88 and game.memory[flag] == 0x28
            assert game.memory[addr('wPewterHouse2CurScript')] == 0
            selection[:] = [1]; seen.clear(); call('PewterHouse2Text1')
            assert not selection and addr('PewterTeacherOffer') not in seen
            print(f'{version} {"CGB" if cgb else "DMG"}: NPC dialogue choices passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
