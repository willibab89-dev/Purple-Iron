#!/usr/bin/env python3
"""The level-up panel captures and shows each selected Pokémon's old/new stats."""
from pyboy import PyBoy
from test_unique_species import ROOT,symbols
from test_move_patch_3 import constants

def validate(version):
 syms=symbols(ROOT/(version+'.sym'));ids=constants(ROOT/'constants/pokemon_constants.asm');g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);g.set_emulation_speed(0);g.tick(90,False)
 def addr(n):return syms[n][1]
 def put(n,v):g.memory[addr(n)]=v
 def words(n,vals):g.memory[addr(n):addr(n)+2*len(vals)]=[b for x in vals for b in (x>>8,x&255)]
 def read(n,c):return bytes(g.memory[addr(n):addr(n)+c])
 def call(n,**regs):
  b,a=syms[n];g.memory[0x2000]=g.memory[0xffb8]=b or 1;g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
  for k,v in regs.items():setattr(g.register_file,k,v)
  for _ in range(300):
   g.tick(1,False)
   if g.register_file.PC in (0x104,0x105,0x106):return
  raise AssertionError((version,n,hex(g.register_file.PC)))
 def text(x,y,count):
  a=addr('wTileMap')+20*y+x;raw=g.memory[a:a+count]
  return ''.join(str(c-0xf6) if c>=0xf6 else ' ' if c==0x7f else chr(c-0x80+65) if 0x80<=c<=0x99 else '-' if c==0xe3 else '>' if c==0xec else '?' for c in raw)
 def patch(n,code=[0xc9]):
  b,a=syms[n];g.memory[b,a:a+len(code)]=code
 try:
  # Different party slots and full range of three-digit numbers.
  for slot in (0,1,5):
   old=[20+slot,99,100,250,999];new=[21+slot,100,101,251,999]
   words('wPartyMon'+str(slot+1)+'MaxHP',old);put('wWhichPokemon',slot);call('CaptureLevelUpStats')
   assert read('wLevelUpOldStats',10)==bytes(b for x in old for b in (x>>8,x&255)),(version,slot,'capture')
   words('wLoadedMonMaxHP',new);g.memory[0xff40]=0;call('PrintLevelUpStats')
   for y,label,previous,current in zip((3,5,7,9,11),('HP','ATK','DEF','SPD','SPC'),old,new):
    assert text(1,y,len(label))==label,(version,slot,y,'label')
    assert text(5,y,3).strip()==str(previous) and text(12,y,3).strip()==str(current),(version,slot,y,text(1,y,15))
    assert text(9,y,2)=='->',(version,slot,y,'arrow')
  # Medicine restores the previous wWhichPokemon before recalculating stats.
  # Its separately saved selection must determine which old values are shown.
  words('wPartyMon2MaxHP',[11,22,33,44,55]);words('wPartyMon1MaxHP',[91,92,93,94,95])
  put('wWhichPokemon',0);put('wUsedItemOnWhichPokemon',1);call('CaptureItemLevelUpStats')
  assert read('wLevelUpOldStats',10)==bytes([0,11,0,22,0,33,0,44,0,55]),(version,'item selection')
  print(f'{version}: level-up old/new HP, Attack, Defense, Speed and Special display and party-slot capture passed')
 finally:g.stop(save=False)

if __name__=='__main__':
 for version in ('pokered','pokeblue'):validate(version)
