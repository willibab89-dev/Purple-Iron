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
    ('Retreat', 0xbc, 1, 'BIRD_KEEPER', 1, 0x932, 'wRetreatChallengeCurScript', ('PIDGEOTTO', 'FEAROW', 'DODUO')),
    ('Cave', 0x30, 1, 'JR_TRAINER_F', 2, 0x933, 'wRoute2ChallengeCurScript', ('RATTATA', 'PIKACHU', 'MEOWTH')),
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
            # The retreat first gives FLY; the challenge appears on a later visit.
            events=constants(ROOT/'constants/event_constants.asm'); hm=events['EVENT_GOT_HM02']
            put('wCurMap',0xbc); put('wSpriteIndex',1); put('wNumBagItems',20)
            game.memory[addr('wBagItems'):addr('wBagItems')+41]=[0x14,99]*20+[255]
            shown.clear(); choices.clear(); call('Route16HouseText1',1)
            assert not event(hm) and addr('HM02NoRoomText') in shown and not choices
            put('wNumBagItems',0); put('wBagItems',255); shown.clear(); call('Route16HouseText1',1)
            assert event(hm) and addr('ReceivedHM02Text') in shown and not choices
            choices[:]=[1]; shown.clear(); call('Route16HouseText1',1)
            assert not choices and addr('RetreatChallengeOffer') in shown
            put('wCurMap',0x30); put('wSpriteIndex',1); choices[:]=[1]; shown.clear()
            call('Route2HouseText1',1)
            assert not choices and addr('Route2HouseOriginalText1') in shown and addr('CaveChallengeOffer') in shown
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
                script={'Pewter':'PewterHouse1Script','Fishing':'Route12HouseScript','Retreat':'Route16HouseScript','Cave':'Route2HouseScript'}[prefix]
                put('wIsInBattle',0xff); put('wd730',0); call(script); assert not event(flag)
                put('wCurMapScript',0); put('wFlags_D733',0); put('wFlags_0xcd60',0)
                choices[:]=[0]; call(label); assert get('wCurMapScript')==2
                put('wIsInBattle',2); put('wd730',0); call(script); assert event(flag) and get(scriptvar)==0
                choices.clear(); shown.clear()
                if prefix in ('Retreat', 'Cave'):
                    reward_flag, item = (0x934, 0x4f) if prefix == 'Retreat' else (0x935, 0x13)
                    put('wNumBagItems',20); game.memory[addr('wBagItems'):addr('wBagItems')+41]=[0x14,99]*20+[255]
                    call(label); assert not event(reward_flag) and addr(prefix+'ChallengeFull') in shown
                    put('wNumBagItems',0); put('wBagItems',255); shown.clear(); call(label)
                    assert event(reward_flag) and list(game.memory[addr('wBagItems'):addr('wBagItems')+3])==[item,1,255]
                    shown.clear()
                call(label); assert not choices and addr(prefix+'ChallengeAfter') in shown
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
