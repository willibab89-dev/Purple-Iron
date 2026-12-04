#!/usr/bin/env python3
"""Validate new cave warps, encounters and traversability in both ROMs."""
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants

BLOCKS=(ROOT/'gfx/blocksets/cavern.bst').read_bytes()
WALK=set((ROOT/'gfx/tilesets/cavern.tilecoll').read_bytes().split(b'\xff')[0])
PAIRS={(0x20,0x05),(0x41,0x05),(0x2a,0x05),(0x05,0x21)}

def tile(data,w,x,y):
    return BLOCKS[data[(y//2)*w+x//2]*16+(y%2*2+1)*4+x%2*2]

def reachable(filename,w,h,start,goals,rocks=(),strength=False,blocked=()):
    data=(ROOT/'maps'/filename).read_bytes(); assert len(data)==w*h
    initial=tuple(sorted(rocks)); q=deque([(start,initial)]); seen=set(q); found=set()
    while q:
        (x,y),rs=q.popleft()
        if (x,y) in goals:
            found.add((x,y))
            if found == goals: return found
            continue # stepping onto a ladder immediately leaves the map
        for dx,dy in ((0,1),(0,-1),(1,0),(-1,0)):
            X,Y=x+dx,y+dy
            if not (0<=X<2*w and 0<=Y<2*h) or (X,Y) in blocked: continue
            t,T=tile(data,w,x,y),tile(data,w,X,Y)
            if T not in WALK or (t,T) in PAIRS or (T,t) in PAIRS: continue
            new=rs
            if (X,Y) in rs:
                if not strength: continue
                U,V=X+dx,Y+dy
                if not (0<=U<2*w and 0<=V<2*h) or (U,V) in rs: continue
                u=tile(data,w,U,V)
                if u not in WALK or u==0x15 or (t,u) in PAIRS or (u,t) in PAIRS: continue
                new=tuple(sorted((set(rs)-{(X,Y)})|{(U,V)}))
            state=((X,Y),new)
            if state not in seen:seen.add(state);q.append(state)
    return found

def paths():
    main={(5,5),(37,31),(15,27),(23,29)}
    for start in main: assert reachable('diglettscave.blk',20,18,start,main-{start})==main-{start}
    assert reachable('diglettscave.blk',20,18,(5,5),{(37,31)},blocked={(15,27),(23,29)})=={(37,31)}
    side={(3,3),(17,13),(5,3)}
    for start in side: assert reachable('diglettstunnels.blk',10,8,start,side-{start})==side-{start}
    exits={(3,11),(25,11),(13,3),(13,21)}
    rocks={(8,10),(8,11),(20,10),(20,11),(12,6),(13,6),(12,16),(13,16)}
    for start in exits:
        assert not reachable('diglettsdeep.blk',14,12,start,exits-{start},rocks)
        for target in exits-{start}:
            assert target in reachable('diglettsdeep.blk',14,12,start,{target},rocks,True)
    assert reachable('mtmoon1.blk',20,18,(14,35),{(7,33)})=={(7,33)}
    assert reachable('rocktunnel1.blk',20,18,(15,3),{(17,5)})=={(17,5)}
    # The candy lies in a rock that can be examined from adjacent floor.
    assert (8,7) in reachable('diglettscolony.blk',10,8,(3,3),{(8,7)})

MAPS={
 0xc5:(18,20,[(5,5,2,0x2e),(37,31,2,0x55),(15,27,0,0x69),(23,29,1,0x69)]),
 0x69:(8,10,[(3,3,2,0xc5),(17,13,3,0xc5),(5,3,0,0x6a)]),
 0x6a:(12,14,[(3,11,2,0x69),(25,11,5,0x3b),(13,3,8,0x52),(13,21,0,0x6b)]),
 0x6b:(8,10,[(3,3,3,0x6a)]),
}

def validate(version,cgb):
    syms=symbols(ROOT/(version+'.sym')); species=constants(ROOT/'constants/pokemon_constants.asm')
    with TemporaryDirectory() as tmp:
        rom=Path(tmp)/(version+'.gbc');shutil.copyfile(ROOT/(version+'.gbc'),rom)
        g=PyBoy(str(rom),window='null',sound_emulated=False,cgb=cgb);g.set_emulation_speed(0);g.tick(90,False)
        def addr(n):return syms[n][1]
        def put(n,v):g.memory[addr(n)]=v
        def get(n):return g.memory[addr(n)]
        def call(n):
            bank,a=syms[n];g.memory[0x2000]=g.memory[0xffb8]=bank or 1
            g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0
            g.register_file.SP=0xdffe;g.register_file.PC=0x100
            for _ in range(600):
                g.tick(1,False)
                if g.register_file.PC in (0x104,0x105,0x106):return
            raise AssertionError((version,n,hex(g.register_file.PC)))
        try:
            for mid,(height,width,warps) in MAPS.items():
                put('wCurMap',mid);put('wCurMapTileset',0);call('LoadMapHeader')
                assert (get('wCurMapHeight'),get('wCurMapWidth'),get('wNumberOfWarps'))==(height,width,len(warps))
                entries=list(g.memory[addr('wWarpEntries'):addr('wWarpEntries')+len(warps)*4])
                assert entries==[v for x,y,dest,dm in warps for v in (y,x,dest,dm)],(mid,entries)
                if mid==0x6a: assert get('wNumSprites')==8
            for mid,expected in ((0x69,'DIGLETT'),(0x6a,'ONIX'),(0x6b,'SABLEYE')):
                put('wCurMap',mid);call('LoadWildData'); assert get('wGrassRate')>0
                assert species[expected] in list(g.memory[addr('wGrassMons'):addr('wGrassMons')+20])
            # Town Map uses sorted upper bounds; adjacent existing maps must stay unchanged.
            for mid,name,coord in ((0x68,'SSAnneName',0xa9),(0x69,'DiglettsCaveName',0x43),
                                   (0x6a,'DiglettsCaveName',0x43),(0x6b,'DiglettsCaveName',0x43),
                                   (0x6c,'VictoryRoadName',0x40)):
                g.register_file.A=mid;g.register_file.D=addr('wcd6d') >> 8;g.register_file.E=addr('wcd6d') & 255;call('LoadTownMapEntry')
                assert get('wcd6d')==coord and g.register_file.HL==addr(name),(mid,hex(g.register_file.HL))
            # The two -1 exits must return to their normal exterior even when reached underground.
            for n in ('EnableAutoTextBoxDrawing','ExecuteCurMapScriptInTable'):
                bank,a=syms[n];g.memory[bank,a]=0xc9
            for label,route in (('MtMoon1Script',0x0f),('RockTunnel1Script',0x15)):
                put('wWarpedFromWhichMap',0x6a);put('wLastMap',0xff);call(label);assert get('wLastMap')==route
                if label=='RockTunnel1Script':
                    assert get('wMapPalOffset')==6
                    put('wMapPalOffset',0);call(label);assert get('wMapPalOffset')==0
                put('wWarpedFromWhichMap',0x50);put('wLastMap',0x33);call(label);assert get('wLastMap')==0x33
            put('wWarpedFromWhichMap',0x52);put('wMapPalOffset',6)
            call('DiglettsDeepTunnelsScript');assert get('wMapPalOffset')==0
            # The hidden-item lookup has its own slot, appended without moving prior items.
            put('wCurMap',0x6b);put('wHiddenObjectY',7);put('wHiddenObjectX',7)
            g.register_file.HL=addr('HiddenItemCoords');call('FindHiddenItemOrCoinsIndex');assert g.register_file.A==58
            print(version,'CGB' if cgb else 'DMG',': map headers, exits, encounters and hidden item passed')
        finally:g.stop(save=False)

if __name__=='__main__':
    paths()
    for version in ('pokered','pokeblue'):
        for cgb in (False,True):validate(version,cgb)
