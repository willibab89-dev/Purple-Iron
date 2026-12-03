#!/usr/bin/env python3
"""Trainer portraits resolve per encounter, including link/default fallbacks."""
import re
from pathlib import Path
from PIL import Image
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS
from test_move_patch_3 import constants

SOURCE = ROOT / 'engine/battle/new_trainer_portraits.asm'
ROWS = re.findall(r'^ db (\w+), (\w+), (\d+)\n dw NewTrainer_(\w+)$', SOURCE.read_text(), re.M)
MAPS = {name: int(value, 16) for name, value in re.findall(r'^\s*mapconst\s+(\w+),[^\n]*; \$([0-9A-Fa-f]+)', (ROOT/'constants/map_constants.asm').read_text(), re.M)}

def object_file(name):
    special = {'VIRIDIAN_SCHOOL':'school', 'PEWTER_HOUSE_2':'pewterhouse2', 'VERMILION_HOUSE_2':'vermilionhouse2', 'FIGHTING_DOJO':'fightingdojo', 'ROCKET_HIDEOUT_1':'rockethideout1', 'ROCKET_HIDEOUT_3':'rockethideout3', 'SILPH_CO_2F':'silphco2', 'SILPH_CO_3F':'silphco3', 'VICTORY_ROAD_1':'victoryroad1', 'VICTORY_ROAD_3':'victoryroad3', 'SS_ANNE_8':'ssanne8'}
    return ROOT/'data/mapObjects'/f'{special.get(name, name.replace("_", "").lower())}.asm'

def validate_data():
    assert len(ROWS)==45 and len({(m,c,n) for m,c,n,p in ROWS})==45
    assert {p for m,c,n,p in ROWS} == {p.stem for p in (ROOT/'pic/new_trainers').glob('*.png')}
    for m,c,n,p in ROWS:
        assert m in MAPS and c in TRAINERS, (m,c,n,p)
        assert re.search(rf'\bOPP_{c},\s*{n}(?:\s|$|;)', object_file(m).read_text()), (m,c,n,p)
    # Verify every input pixel survives conversion to the game's 2bpp format.
    shades = {255:0, 170:1, 90:2, 0:3}
    for p in sorted((ROOT/'pic/new_trainers').glob('*.png')):
        im=Image.open(p).convert('RGB'); assert im.size==(56,56)
        raw=p.with_suffix('.2bpp').read_bytes(); assert len(raw)==56*56//4
        for y in range(56):
            for x in range(56):
                i=((y//8)*7+x//8)*16+(y%8)*2; bit=7-x%8
                pix=((raw[i]>>bit)&1)|(((raw[i+1]>>bit)&1)<<1)
                rgb=im.getpixel((x,y)); assert rgb[0]==rgb[1]==rgb[2] and pix==shades[rgb[0]], (p.name,x,y,rgb,pix)

def validate(version):
    syms=symbols(ROOT/(version+'.sym')); g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False); g.set_emulation_speed(0); g.tick(90,False)
    def addr(n): return syms[n][1]
    def put(n,v): g.memory[addr(n)]=v
    def patch(n,code):
        b,a=syms[n];g.memory[b,a:a+len(code)]=code
    def call(n, selected_bank=None, **registers):
        b,a=syms[n];g.memory[0x2000]=g.memory[0xffb8]=selected_bank or b or 1
        g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
        g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
        for reg,value in registers.items(): setattr(g.register_file,reg,value)
        for _ in range(200):
            g.tick(1,False)
            if g.register_file.PC in (0x104,0x105,0x106): return
        raise AssertionError((version,n,hex(g.register_file.PC)))
    try:
        # Capture the exact bank/address sent to the decompressor by the real loader.
        captures=[]
        unpack_bank, unpack_addr=syms['UncompressSpriteFromDE']
        load_bank, load_addr=syms['LoadUncompressedSpriteData']
        unpack_original=g.memory[unpack_bank,unpack_addr]
        load_original=g.memory[load_bank,load_addr]
        patch('UncompressSpriteFromDE',[0xc9]); patch('LoadUncompressedSpriteData',[0xc9])
        b,a=syms['UncompressSpriteFromDE']
        g.hook_register(b,a,lambda _: captures.append((g.register_file.A,g.register_file.D*256+g.register_file.E)),None)
        put('wLinkState',0);g.memory[addr('wTrainerPicPointer'):addr('wTrainerPicPointer')+2]=[0x12,0x55]
        for m,c,n,p in ROWS:
            put('wCurMap',MAPS[m]);put('wTrainerClass',TRAINERS[c]);put('wTrainerNo',int(n));captures.clear();call('_LoadTrainerPic')
            assert captures==[syms['NewTrainer_'+p]], (version,m,c,n,p,captures,syms['NewTrainer_'+p])
        # Trainer identity includes its location: a shared class/team elsewhere keeps its original.
        put('wCurMap',MAPS['ROUTE_1']);put('wTrainerClass',TRAINERS['YOUNGSTER']);put('wTrainerNo',2);captures.clear();call('_LoadTrainerPic')
        assert captures==[(syms['TrainerPics'][0],0x5512)],(version,'default',captures)
        # Link opponents must retain the link portrait, even on a matching map.
        put('wCurMap',MAPS['ROUTE_3']);put('wTrainerNo',2);put('wLinkState',1);captures.clear();call('_LoadTrainerPic')
        assert captures==[(syms['RedPicFront'][0],0x5512)],(version,'link',captures)
        # The optional school student uses an existing level-six team but a fitting title.
        put('wLinkState',0);put('wCurMap',MAPS['VIRIDIAN_SCHOOL']);put('wTrainerClass',TRAINERS['BUG_CATCHER']);put('wTrainerNo',1);call('GetTrainerName_')
        encoded=bytes(0x80+ord(c)-ord('A') for c in 'SCHOOLBOY')+b'\x50'
        assert bytes(g.memory[addr('wTrainerName'):addr('wTrainerName')+len(encoded)])==encoded,(version,'school name')
        put('wCurMap',MAPS['VERMILION_HOUSE_2']);put('wTrainerClass',TRAINERS['SAILOR']);put('wTrainerNo',1);call('GetTrainerName_')
        encoded=bytes(0x80+ord(c)-ord('A') for c in 'SOLDIER')+b'\x50'
        assert bytes(g.memory[addr('wTrainerName'):addr('wTrainerName')+len(encoded)])==encoded,(version,'soldier name')
        # Talk to the third school object, then execute the actual post-battle
        # map script and verify its event and script reset.
        flagaddr=addr('wEventFlags')+0x91b//8
        g.memory[flagaddr]=0
        patch('PrintText',[0xc9]);patch('PlayTrainerMusic',[0xc9])
        put('wSpriteIndex',3);put('wCurMapScript',0);put('wSchoolCurScript',0);put('wFlags_D733',0);put('wFlags_0xcd60',0)
        g.memory[addr('wMapSpriteExtraData')+4:addr('wMapSpriteExtraData')+6]=[202,1]
        header=addr('SchoolTrainerHeader')
        call('TalkToTrainer',selected_bank=syms['SchoolTrainerHeader'][0],HL=header)
        assert g.memory[addr('wCurOpponent')]==202 and g.memory[addr('wTrainerNo')]==1 and g.memory[addr('wCurMapScript')]==2,(version,'school challenge')
        assert not(g.memory[flagaddr]&8),(version,'school flag before battle')
        put('wTrainerClass',TRAINERS['BUG_CATCHER']);put('wIsInBattle',2);put('wPartyCount',0)
        g.memory[addr('wTrainerBaseMoney'):addr('wTrainerBaseMoney')+3]=[0,0,0x50]
        call('ReadTrainer')
        species=constants(ROOT/'constants/pokemon_constants.asm')
        assert g.memory[addr('wEnemyPartyCount')]==2 and [g.memory[addr('wEnemyMon1')],g.memory[addr('wEnemyMon2')]]==[species['WEEDLE'],species['CATERPIE']],(version,'school roster')
        assert [g.memory[addr('wEnemyMon1Level')],g.memory[addr('wEnemyMon2Level')]]==[6,6],(version,'school levels')
        put('wd730',0)
        call('SchoolScript')
        assert g.memory[flagaddr]&8 and g.memory[addr('wSchoolCurScript')]==0,(version,'school completion')
        # The teacher uses a separate early-game team and the teacher title.
        put('wCurMap',MAPS['VIRIDIAN_SCHOOL']);put('wTrainerClass',TRAINERS['JR_TRAINER_F']);put('wTrainerNo',24)
        call('GetTrainerName_')
        encoded=bytes(0x80+ord(c)-ord('A') for c in 'TEACHER')+b'\x50'
        assert bytes(g.memory[addr('wTrainerName'):addr('wTrainerName')+len(encoded)])==encoded
        put('wPartyCount',0);put('wIsInBattle',2);call('ReadTrainer')
        assert g.memory[addr('wEnemyPartyCount')]==2
        assert [g.memory[addr('wEnemyMon1')],g.memory[addr('wEnemyMon2')]]==[species['ODDISH'],species['POLIWAG']]
        assert [g.memory[addr('wEnemyMon1Level')],g.memory[addr('wEnemyMon2Level')]]==[7,7]
        put('wCurMap',MAPS['PEWTER_HOUSE_2']);put('wTrainerClass',TRAINERS['SCIENTIST']);put('wTrainerNo',14)
        call('GetTrainerName_')
        assert bytes(g.memory[addr('wTrainerName'):addr('wTrainerName')+len(encoded)])==encoded
        put('wPartyCount',0);put('wIsInBattle',2);call('ReadTrainer')
        assert g.memory[addr('wEnemyPartyCount')]==2
        assert [g.memory[addr('wEnemyMon1')],g.memory[addr('wEnemyMon2')]]==[species['PIDGEY'],species['GEODUDE']]
        assert [g.memory[addr('wEnemyMon1Level')],g.memory[addr('wEnemyMon2Level')]]==[9,9]
        # Decompress real portraits through the game's own loader. Stub only
        # the VBlank transfer; the resulting SRAM sprite buffer is inspected.
        g.hook_deregister(unpack_bank,unpack_addr)
        g.memory[unpack_bank,unpack_addr]=unpack_original
        g.memory[load_bank,load_addr]=load_original
        patch('CopyVideoData',[0xc9]);put('wSpriteFlipped',0);put('wLinkState',0)
        for m,c,n,p in ROWS:
            put('wCurMap',MAPS[m]);put('wTrainerClass',TRAINERS[c]);put('wTrainerNo',int(n));call('_LoadTrainerPic')
            raw=(ROOT/'pic/new_trainers'/f'{p}.2bpp').read_bytes()
            column_major=b''.join(raw[(y*7+x)*16:(y*7+x+1)*16] for x in range(7) for y in range(7))
            actual=bytes(g.memory[0xa188:0xa188+784])
            assert actual==column_major,(version,p,'decompressed sprite does not match source')
        print(f'{version}: all {len(ROWS)} portrait assignments, fallback/link handling and school title passed')
    finally:g.stop(save=False)

if __name__=='__main__':
    validate_data()
    for version in ('pokered','pokeblue'):validate(version)
