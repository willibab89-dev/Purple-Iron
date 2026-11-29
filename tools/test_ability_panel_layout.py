#!/usr/bin/env python3
"""Verify every ability description remains inside the visible ability panel."""
from pyboy import PyBoy
from test_unique_species import ROOT, symbols

def validate(version):
    syms=symbols(ROOT/(version+'.sym'))
    game=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False)
    game.set_emulation_speed(0);game.tick(90,False)
    def addr(name):return syms[name][1]
    def call(name,a):
        bank,target=syms[name];game.memory[0x2000]=game.memory[0xffb8]=bank or 1
        game.memory[0,0x100:0x108]=[0xf3,0xcd,target&255,target>>8,0xc3,4,1,0]
        game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100;game.register_file.A=a
        for _ in range(150):
            game.tick(1,False)
            if game.register_file.PC in (0x104,0x105,0x106):return
        raise AssertionError((version,name,hex(game.register_file.PC)))
    try:
        game.memory[0xff40]=0 # no presentation delays while exercising text placement
        start=addr('wTileMap'); flag=0xfff6
        for ability in list(range(1,252))+list(range(256,389)):
            game.memory[start:start+20*18]=[0x7f]*(20*18)
            for y in range(18):
                for x in (0,1,18,19):game.memory[start+y*20+x]=0x60
            for x in range(20):game.memory[start+14*20+x]=0x61
            game.memory[flag]=0x81
            game.memory[addr('wAbilityResolvedExtended')]=ability-255 if ability>=256 else 0
            call('AbilityDrawDescription',255 if ability>=256 else ability)
            assert game.memory[flag]==0x81,(version,ability,'text flags restored')
            for y in list(range(14))+list(range(15,18)):
                for x in (0,1,18,19):assert game.memory[start+y*20+x]==0x60,(version,ability,'side border',x,y)
            assert bytes(game.memory[start+14*20:start+15*20])==bytes([0x61]*20),(version,ability,'help area')
            for y in range(4,14):
                assert all(tile not in (0x25,0x2b,0x3e) for tile in game.memory[start+y*20+2:start+y*20+18]),(version,ability,'unsupported glyph',y)
        print(f'{version}: all 384 ability descriptions fit the panel and restore text flags')
    finally:game.stop(save=False)

if __name__=='__main__':
    for version in ('pokered','pokeblue'):validate(version)
