#!/usr/bin/env python3
"""Unique variants use the same visible species names as their originals."""
from pyboy import PyBoy
from test_unique_species import ROOT,symbols
from test_move_patch_3 import constants

PAIRS=[('UNIQUE_BLASTOISE_UNIQUE','BLASTOISE'),('UNIQUE_BULBASAUR_UNIQUE','BULBASAUR'),('UNIQUE_CHANSEY_UNIQUE','CHANSEY'),('UNIQUE_CHARMANDER_UNIQUE','CHARMANDER'),('UNIQUE_DITTO_HAPPY','DITTO'),('UNIQUE_GEODUDE_FIGHTING','GEODUDE'),('UNIQUE_GOLDEEN_FIGHTING','GOLDEEN'),('UNIQUE_GRIMER_POISON','GRIMER'),('UNIQUE_IVYSAUR_ERIKA','IVYSAUR'),('UNIQUE_KAKUNA_ROCK_TYPE','KAKUNA'),('UNIQUE_MAROWAK_UNIQUE','MAROWAK'),('UNIQUE_NIDOKING_UNIQUE','NIDOKING'),('UNIQUE_NIDOKING_UNIQUE2','NIDOKING'),('UNIQUE_NIDORANM_UNIQUE','NIDORAN_M'),('UNIQUE_OMANYTE_UNIQUE','OMANYTE'),('UNIQUE_ONIX_BROCK','ONIX'),('UNIQUE_RAICHU_UNIQUE','RAICHU'),('UNIQUE_SQUIRTLE_UNIQUE','SQUIRTLE'),('UNIQUE_TANGELA_ERIKA','TANGELA'),('UNIQUE_TENTACOOL_BIG','TENTACOOL'),('UNIQUE_VENUSAUR_ERIKA','VENUSAUR')]

def validate(version):
 syms=symbols(ROOT/(version+'.sym'));ids=constants(ROOT/'constants/pokemon_constants.asm');game=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);game.set_emulation_speed(0);game.tick(90,False)
 def addr(n):return syms[n][1]
 def call(n):
  b,a=syms[n];game.memory[0x2000]=game.memory[0xffb8]=b or 1;game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100
  for _ in range(180):
   game.tick(1,False)
   if game.register_file.PC in (0x104,0x105,0x106):return
  raise AssertionError((version,n,hex(game.register_file.PC)))
 try:
  bank,start=syms['MonsterNames']
  for unique,base in PAIRS:
   actual=bytes(game.memory[bank,start+(ids[unique]-1)*10:start+ids[unique]*10]);expected=bytes(game.memory[bank,start+(ids[base]-1)*10:start+ids[base]*10]);assert actual==expected,(version,unique,base,actual,expected)
   game.memory[addr('wd11e')]=ids[unique];call('GetMonName')
   name=bytes(game.memory[addr('wcd6d'):addr('wcd6d')+10]);assert name==expected,(version,unique,'name lookup',name,expected)
  print(f'{version}: all {len(PAIRS)} unique variants use original species names and name lookup')
 finally:game.stop(save=False)

if __name__=='__main__':
 for version in ('pokered','pokeblue'):validate(version)
