#!/usr/bin/env python3
"""Wild species IDs above the original trainer-ID boundary start wild battles."""
from pyboy import PyBoy
from test_unique_species import ROOT,symbols
from test_move_patch_3 import constants

def validate(version):
 s=symbols(ROOT/(version+'.sym'));ids=constants(ROOT/'constants/pokemon_constants.asm')
 g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);g.set_emulation_speed(0);g.tick(90,False)
 def addr(n):return s[n][1]
 def patch(n,code):
  b,a=s[n];g.memory[b,a:a+len(code)]=code
 def call(n):
  b,a=s[n];g.memory[0x2000]=g.memory[0xffb8]=b or 1;g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
  for _ in range(150):
   g.tick(1,False)
   if g.register_file.PC in (0x104,0x105,0x106):return
  raise AssertionError((version,n,hex(g.register_file.PC),hex(g.register_file.SP)))
 try:
  patch('StorePKMNLevels',[0xc9]);patch('InitBattleVariables',[0xc9])
  # Return through the two saved option words after recording which path ran.
  marker=addr('wCustomRandomValue')
  patch('InitWildBattle',[0x3e,1,0xea,marker&255,marker>>8,0xf1,0xf1,0xc9])
  patch('GetTrainerInformation',[0x3e,2,0xea,marker&255,marker>>8,0xf1,0xf1,0xf1,0xc9])
  for name in ('JUMPLUFF','MAREEP','FLAAFFY','AMPHAROS','GARMIC','FANGRIR','UMBREON'):
   g.memory[addr('wCurOpponent')]=0;g.memory[addr('wEnemyMonSpecies2')]=ids[name];g.memory[marker]=0;call('InitBattleCommon')
   assert g.memory[marker]==1,(version,name,'random wild dispatch',g.memory[marker])
  for opponent,expected in ((25,1),(201,2),(215,2)):
   g.memory[addr('wCurOpponent')]=opponent;g.memory[addr('wEnemyMonSpecies2')]=opponent;g.memory[marker]=0;call('InitBattleCommon')
   assert g.memory[marker]==expected,(version,opponent,'scripted dispatch',g.memory[marker])
  print(f'{version}: high-ID random encounters enter wild battles; scripted wild and trainers retain their paths')
 finally:g.stop(save=False)

if __name__=='__main__':
 for version in ('pokered','pokeblue'):validate(version)
