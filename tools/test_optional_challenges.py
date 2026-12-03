#!/usr/bin/env python3
"""Check optional battles, rod gating, and the hidden bookcase item."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS
from test_move_patch_3 import constants

CASES = (
    ('Pewter', 0x37, 2, 'HIKER', 1, 0x930, 'wPewterChallengeCurScript', ('GEODUDE', 'MACHOP', 'ONIX')),
    ('Fishing', 0xbd, 1, 'FISHER', 11, 0x931, 'wFishingChallengeCurScript', ('GYARADOS', 'POLIWAG', 'OMANYTE', 'KABUTO')),
)

def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    species = constants(ROOT / 'constants/pokemon_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc')
        shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n,v): game.memory[addr(n)] = v
        def get(n): return game.memory[addr(n)]
        def event(i): return bool(game.memory[addr('wEventFlags')+i//8] & (1 << (i%8)))
        def patch(n):
            bank,a=syms[n]; game.memory[bank,a]=0xc9
        choices=[]; shown=[]
        def choice(_): put('wCurrentMenuItem', choices.pop(0))
        def text(_): shown.append(game.register_file.HL)
        for label,hook in (('YesNoChoice',choice),('PrintText',text)):
            patch(label); b,a=syms[label]; game.hook_register(b,a,hook,None)
        for label in ('TextScriptEnd','PlayTrainerMusic'): patch(label)
        def call(label, offset=0):
            b,a=syms[label]; a+=offset; game.memory[0x2000]=game.memory[0xffb8]=b or 1
            game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
            game.memory[0xffff]=game.memory[0xff0f]=0; game.register_file.SP=0xdffe; game.register_file.PC=0x100
            for _ in range(600):
                game.tick(1,False)
                if game.register_file.PC in (0x104,0x105,0x106): return
            raise AssertionError((label,hex(game.register_file.PC)))
        try:
            game.memory[addr('wEventFlags'):addr('wEventFlags')+320]=[0]*320
            # The fisherman must still offer the rod before he offers a battle.
            put('wCurMap',0xbd); put('wSpriteIndex',1); put('wd728',0)
            choices[:]=[1]; shown.clear(); call('Route12HouseText1',1)
            assert not choices and addr('Route12HouseText_564c0') in shown
            assert addr('FishingChallengeOffer') not in shown and not event(0x931)
            for prefix,mapid,sprite,klass,number,flag,scriptvar,mons in CASES:
                for n,v in (('wCurMap',mapid),('wSpriteIndex',sprite),('wCurMapScript',0),(scriptvar,0),('wFlags_D733',0),('wFlags_0xcd60',0),('wLinkState',0)): put(n,v)
                extra=addr('wMapSpriteExtraData')+(sprite-1)*2
                game.memory[extra:extra+2]=[200+TRAINERS[klass],number]
                label=prefix+'ChallengeConversation'
                choices[:]=[1]; call(label); assert not choices and not event(flag) and get('wCurMapScript')==0
                choices[:]=[0]; call(label); assert get('wCurOpponent')==200+TRAINERS[klass] and get('wTrainerNo')==number and get('wCurMapScript')==2
                put('wTrainerClass',TRAINERS[klass]); put('wPartyCount',0)
                game.memory[addr('wTrainerBaseMoney'):addr('wTrainerBaseMoney')+3]=[0,0,0x50]
                call('ReadTrainer')
                assert get('wEnemyPartyCount')==len(mons)
                assert [get('wEnemyMon'+str(i+1)) for i in range(len(mons))]==[species[m] for m in mons]
                script='PewterHouse1Script' if prefix=='Pewter' else 'Route12HouseScript'
                put('wIsInBattle',0xff); put('wd730',0); call(script); assert not event(flag)
                put('wCurMapScript',0); put('wFlags_D733',0); put('wFlags_0xcd60',0)
                choices[:]=[0]; call(label); assert get('wCurMapScript')==2
                put('wIsInBattle',2); put('wd730',0); call(script); assert event(flag) and get(scriptvar)==0
                choices.clear(); shown.clear(); call(label); assert not choices and addr(prefix+'ChallengeAfter') in shown
            call('SaveSAVtoSRAM0')
            for case in CASES:
                flag=case[5]; game.memory[addr('wEventFlags')+flag//8] &= ~(1 << (flag%8))
            call('LoadSAV0'); assert all(event(case[5]) for case in CASES)
            # Hidden item matching must find the newly appended bookcase, with its own flag index.
            put('wCurMap',0x27); put('wHiddenObjectY',1); put('wHiddenObjectX',7)
            bank,a=syms['HiddenItemCoords']; game.memory[0x2000]=game.memory[0xffb8]=bank
            game.register_file.HL=a
            call('FindHiddenItemOrCoinsIndex')
            assert game.register_file.A==57, game.register_file.A
            print(version, 'CGB' if cgb else 'DMG', 'optional battles and bookcase passed')
        finally: game.stop(save=False)

if __name__=='__main__':
    for version in ('pokered','pokeblue'):
        for cgb in (False, True): validate(version,cgb)
