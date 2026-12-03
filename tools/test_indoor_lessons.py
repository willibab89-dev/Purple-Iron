#!/usr/bin/env python3
"""Exercise optional teacher offers, teams and independent story flags."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS
from test_move_patch_3 import constants, MOVES

CASES = (
    ('CeruleanHouse1', 'CERULEAN_HOUSE_1', 0x3f, 1, 'JR_TRAINER_F', 25, 0x92c, 'wCeruleanLessonCurScript', ('BUTTERFREE','PARAS'), 'STUN_SPORE'),
    ('VermilionHouse1', 'VERMILION_HOUSE_1', 0x5d, 1, 'SCIENTIST', 15, 0x92d, 'wVermilionLessonCurScript', ('DODUO','PIKACHU'), 'QUICK_ATTACK'),
    ('LavenderHouse2', 'LAVENDER_HOUSE_2', 0x97, 2, 'JR_TRAINER_F', 26, 0x92e, 'wLavenderLessonCurScript', ('GASTLY','HAUNTER'), 'NIGHT_SHADE'),
    ('FuchsiaHouse1', 'FUCHSIA_HOUSE_1', 0x99, 2, 'SCIENTIST', 16, 0x92f, 'wFuchsiaLessonCurScript', ('TANGELA','PARASECT'), 'INGRAIN'),
)

def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym')); species = constants(ROOT / 'constants/pokemon_constants.asm')
    events = constants(ROOT / 'constants/event_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n,v): game.memory[addr(n)] = v
        def get(n): return game.memory[addr(n)]
        def event(index): return bool(game.memory[addr('wEventFlags')+index//8] & (1 << (index%8)))
        def setevent(index): game.memory[addr('wEventFlags')+index//8] |= 1 << (index%8)
        def patch(n):
            bank,a = syms[n]; game.memory[bank,a] = 0xc9
        selection, shown = [], []
        def choice(_): game.memory[addr('wCurrentMenuItem')] = selection.pop(0)
        def text(_): shown.append(game.register_file.HL)
        for label, hook in (('YesNoChoice', choice), ('PrintText', text)):
            patch(label); b,a = syms[label]; game.hook_register(b,a,hook,None)
        for label in ('TextScriptEnd', 'PlayTrainerMusic'): patch(label)
        def call(label, offset=0):
            b,a=syms[label];a+=offset;game.memory[0x2000]=game.memory[0xffb8]=b or 1
            game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
            game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100
            for _ in range(600):
                game.tick(1,False)
                if game.register_file.PC in (0x104,0x105,0x106):return
            raise AssertionError((version,label,hex(game.register_file.PC)))
        try:
            game.memory[addr('wEventFlags'):addr('wEventFlags')+320]=[0]*320
            # The Lavender story dialogue remains available before Fuji is rescued.
            put('wCurMap',0x97); put('wSpriteIndex',2); selection.clear();shown.clear()
            call('LavenderHouse2Text2',1)
            assert not selection and addr('LavenderHouse2LessonOffer') not in shown
            setevent(events['EVENT_RESCUED_MR_FUJI'])
            for prefix, mapname, mapid, sprite, klass, number, flag, scriptvar, mons, expected_move in CASES:
                for n,v in (('wCurMap',mapid),('wSpriteIndex',sprite),('wCurMapScript',0),(scriptvar,0),('wFlags_D733',0),('wFlags_0xcd60',0),('wLinkState',0)):
                    put(n,v)
                extra=addr('wMapSpriteExtraData')+(sprite-1)*2
                game.memory[extra:extra+2]=[200+TRAINERS[klass],number]
                label=prefix+'Text'+str(sprite)
                selection[:]=[1];shown.clear();call(label,1)
                assert not selection and not event(flag) and get('wCurMapScript') == 0
                assert addr(prefix+'LessonDeclined') in shown
                selection[:]=[0];shown.clear();call(label,1)
                assert not selection and get('wCurOpponent')==200+TRAINERS[klass] and get('wTrainerNo')==number
                assert get('wCurMapScript')==2 and not event(flag)
                put('wTrainerClass',TRAINERS[klass]);put('wPartyCount',0);put('wIsInBattle',2)
                call('GetTrainerName_')
                teacher=bytes(0x80+ord(c)-ord('A') for c in 'TEACHER')+b'\x50'
                assert bytes(game.memory[addr('wTrainerName'):addr('wTrainerName')+len(teacher)])==teacher
                game.memory[addr('wTrainerBaseMoney'):addr('wTrainerBaseMoney')+3]=[0,0,0x50]
                call('ReadTrainer')
                assert get('wEnemyPartyCount')==2 and [get('wEnemyMon1'),get('wEnemyMon2')]==[species[m] for m in mons]
                move_bytes=list(game.memory[addr('wEnemyMon1Moves'):addr('wEnemyMon1Moves')+4])+list(game.memory[addr('wEnemyMon2Moves'):addr('wEnemyMon2Moves')+4])
                assert MOVES[expected_move] in move_bytes,(prefix,expected_move,move_bytes)
                put('wIsInBattle',0xff);put('wd730',0);call(prefix+'Script')
                assert not event(flag)
                put('wCurMapScript',0);put('wFlags_D733',0);put('wFlags_0xcd60',0)
                selection[:]=[0];shown.clear();call(label,1);assert get('wCurMapScript')==2
                put('wIsInBattle',2);put('wd730',0);call(prefix+'Script')
                assert event(flag) and get(scriptvar)==0,(prefix,hex(flag))
                selection.clear();shown.clear();call(label,1)
                assert not selection and addr(prefix+'LessonAfter') in shown
                for other in CASES:
                    if other[6] > flag: assert not event(other[6]), (prefix,other[0],'shared defeat flag')
            # Defeat flags survive the ordinary main-save round trip.
            call('SaveSAVtoSRAM0')
            for _,_,_,_,_,_,flag,_,_,_ in CASES:
                game.memory[addr('wEventFlags')+flag//8] &= ~(1 << (flag%8))
            call('LoadSAV0')
            assert all(event(case[6]) for case in CASES)
            print(f'{version} {"CGB" if cgb else "DMG"}: four optional indoor lessons passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered','pokeblue'):
        for cgb in (False,True): validate(version,cgb)
