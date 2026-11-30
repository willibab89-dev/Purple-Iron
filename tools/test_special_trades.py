#!/usr/bin/env python3
"""Run the real in-game trade engine, including gates and fixed abilities."""
import re
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants

CASES=[(10,'SPEAROW','MAREEP',3),(11,'PIKACHU','TYKER',5),(12,'DROWZEE','SABLEYE',5)]
DEX={name:i for i,name in enumerate(re.findall(r'^\s*const DEX_(\w+)',(ROOT/'constants/pokedex_constants.asm').read_text(),re.M),1)}

def validate(version):
 s=symbols(ROOT/(version+'.sym'));ids=constants(ROOT/'constants/pokemon_constants.asm');g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);g.set_emulation_speed(0);g.tick(90,False)
 def addr(n):return s[n][1]
 def put(n,v):g.memory[addr(n)]=v
 def get(n):return g.memory[addr(n)]
 def patch(n,code):
  b,a=s[n];g.memory[b,a:a+len(code)]=code
 def call(n,offset=0,**regs):
  b,a=s[n];a+=offset;g.memory[0x2000]=g.memory[0xffb8]=b or 1;g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
  for k,v in regs.items():setattr(g.register_file,k,v)
  for _ in range(500):
   g.tick(1,False)
   if g.register_file.PC in (0x104,0x105,0x106):return
  raise AssertionError((version,n,hex(g.register_file.PC),hex(g.register_file.SP)))
 def flag(n):return bool(g.memory[addr('wCompletedInGameTradeFlags')+n//8] & 1<<(n%8))
 state={'choose':0,'selected':0,'species':0,'menus':0,'cancel':False}
 def menu(_):
  state['menus']+=1;put('wWhichPokemon',state['selected']);put('wcf91',state['species']);g.register_file.F=0x10 if state['cancel'] else 0
 def yes(_):put('wCurrentMenuItem',state['choose'])
 def hook(n,fn):
  patch(n,[0xc9]);b,a=s[n];g.hook_register(b,a,fn,None)
 for name in ('PrintText','InGameTrade_RestoreScreen','LoadHpBarAndStatusTilePatterns','InternalClockTradeAnim','ClearScreen','RedrawMapView','SaveScreenTilesToBuffer2'):
  patch(name,[0xc9])
 hook('DisplayPartyMenu',menu);hook('YesNoChoice',yes)
 def party(mon,level=17):
  put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0);put('wCurEnemyLVL',level);put('wcf91',ids[mon]);call('AddPartyMon')
  assert get('wPartyCount')==1 and get('wPartyMon1Species')==ids[mon]
  state.update(choose=0,selected=0,species=ids[mon],menus=0,cancel=False)
 def trade(n):
  g.memory[0xdf68:0xdf78]=[0xa5]*16
  put('wWhichTrade',n);call('DoInGameTradeDialogue')
  assert bytes(g.memory[0xdf68:0xdf78])==bytes([0xa5]*16),(version,n,'stack guard')
 try:
  # All existing trade IDs retain their original completion flag bits.
  g.memory[addr('wCompletedInGameTradeFlags'):addr('wCompletedInGameTradeFlags')+2]=[0,0]
  for tid,given,received,slot in CASES:
   party(given);trade(tid)
   assert flag(tid) and get('wPartyCount')==1 and get('wPartyMon1Species')==ids[received],(version,tid,'exchange',get('wPartyMon1Species'))
   assert get('wPartyMon1Level')==17,(version,tid,'level')
   assert get('wPartyMon1Type1')>>5==slot,(version,tid,'ability slot',get('wPartyMon1Type1'))
   assert get('wPartyMon1Type2')&0xe0==0xc0,(version,tid,'nature metadata')
   nick=bytes(0x80+ord(c)-ord('A') for c in received)+b'\x50'
   assert bytes(g.memory[addr('wPartyMonNicks'):addr('wPartyMonNicks')+len(nick)])==nick,(version,tid,'nickname')
   dex=DEX[received]-1
   assert g.memory[addr('wPokedexOwned')+dex//8] & 1<<(dex%8),(version,tid,'captured dex flag')
   put('wPlayerMonNumber',0);put('wWhichPokemon',0);put('wBattleMonSpecies2',ids[received]);put('wLinkState',0);call('AbilityLoadPlayer')
   expected={'MAREEP':'SHED_WOOL','TYKER':'SAVAGE_JAWS','SABLEYE':'SHADOW_AMBUSH'}[received]
   ab={name:int(value) for name,value in re.findall(r'^AB_(\w+) EQU (\d+)',(ROOT/'constants/ability_constants.asm').read_text(),re.M)}
   assert get('wActiveAbilities')==255 and get('wActiveAbilityExtended')==ab[expected]-255,(version,tid,expected,get('wActiveAbilityExtended'))
   before=bytes(g.memory[addr('wPartyMon1'):addr('wPartyMon1')+44]);state['menus']=0;trade(tid)
   assert state['menus']==0 and bytes(g.memory[addr('wPartyMon1'):addr('wPartyMon1')+44])==before,(version,tid,'repeat')
  # Declining and offering the wrong species must not consume the trade.
  for invalid in ('decline','wrong','cancel'):
   g.memory[addr('wCompletedInGameTradeFlags'):addr('wCompletedInGameTradeFlags')+2]=[0,0]
   party('SPEAROW' if invalid=='decline' else 'PIDGEY');state['choose']=1 if invalid=='decline' else 0
   state['cancel']=invalid=='cancel'
   before=get('wPartyMon1Species');trade(10)
   assert not flag(10) and get('wPartyMon1Species')==before,(version,invalid)
  # Replacing either party position must apply the slot to the received mon,
  # while the other member remains intact.
  for selected in (0,1):
   g.memory[addr('wCompletedInGameTradeFlags'):addr('wCompletedInGameTradeFlags')+2]=[0,0]
   party('SPEAROW' if selected==0 else 'PIDGEY')
   put('wMonDataLocation',0x80);put('wCurEnemyLVL',17);put('wcf91',ids['PIDGEY' if selected==0 else 'SPEAROW']);call('AddPartyMon')
   records=[bytes((17*i+j)&255 for j in range(40)) for i in (1,2)]
   g.memory[0]=0x0a;g.memory[0x4000]=4;extra=addr('sExtraParty')
   g.memory[extra:extra+80]=list(records[0]+records[1])
   state.update(choose=0,selected=selected,species=ids['SPEAROW'],menus=0,cancel=False);trade(10)
   assert get('wPartyCount')==2 and get('wPartyMon1Species')==ids['PIDGEY'] and get('wPartyMon2Species')==ids['MAREEP'] and get('wPartyMon2Type1')>>5==3,(version,'party slot',selected)
   g.memory[0]=0x0a;g.memory[0x4000]=4
   assert bytes(g.memory[extra:extra+40])==records[1-selected],(version,'untraded record',selected)
   expected=bytearray(40)
   for move in g.memory[addr('wPartyMon2Moves'):addr('wPartyMon2Moves')+4]:
    if 1<=move<=246:expected[(move-1)//8] |= 1<<((move-1)%8)
   assert bytes(g.memory[extra+40:extra+80])==bytes(expected),(version,'new trade record',selected)
  # The relocated engine still executes an original trade, with no forced slot.
  g.memory[addr('wCompletedInGameTradeFlags'):addr('wCompletedInGameTradeFlags')+2]=[0,0]
  party('ABRA');trade(1)
  assert flag(1) and get('wPartyMon1Species')==ids['MR_MIME'] and 1<=get('wPartyMon1Type1')>>5<=5,(version,'original trade')
  # Save/load preserves new and old trade completion bits and received ability.
  party('DROWZEE');trade(12);g.memory[addr('wCompletedInGameTradeFlags')] |= 1
  call('SaveSAVtoSRAM0');call('SaveSAVtoSRAM2');put('wPartyMon1Species',0);g.memory[addr('wCompletedInGameTradeFlags'):addr('wCompletedInGameTradeFlags')+2]=[0,0]
  call('LoadSAV0');call('LoadSAV2')
  assert flag(0) and flag(12) and get('wPartyMon1Species')==ids['SABLEYE'] and get('wPartyMon1Type1')>>5==5,(version,'save/load')
  print(f'{version}: real trades, fixed abilities, declines, wrong species, completion and save/load passed')
 finally:g.stop(save=False)

if __name__=='__main__':
 for version in ('pokered','pokeblue'):validate(version)

def validate_gates(version):
 s=symbols(ROOT/(version+'.sym'));g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);g.set_emulation_speed(0);g.tick(90,False)
 def addr(n):return s[n][1]
 def patch(n,code):
  b,a=s[n];g.memory[b,a:a+len(code)]=code
 def call(n,offset=0,selected_bank=None,**regs):
  b,a=s[n];a+=offset;g.memory[0x2000]=g.memory[0xffb8]=selected_bank or b or 1;g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
  for k,v in regs.items():setattr(g.register_file,k,v)
  for _ in range(200):
   g.tick(1,False)
   if g.register_file.PC in (0x104,0x105,0x106):return
  raise AssertionError((version,n,hex(g.register_file.PC)))
 seen=[]
 def offer(_):seen.append(g.memory[addr('wWhichTrade')])
 try:
  patch('PrintText',[0xc9]);patch('DoInGameTradeDialogue',[0xc9]);b,a=s['DoInGameTradeDialogue'];g.hook_register(b,a,offer,None)
  for label,event,trade in [('Route2HouseText3',0x077,10),('VermilionHouse1Text4',0x6a7,11),('SaffronHouse2Text2',0x78f,12)]:
   for unlocked in (False,True):
    g.memory[addr('wEventFlags'):addr('wEventFlags')+320]=[0]*320;seen.clear()
    if unlocked:g.memory[addr('wEventFlags')+event//8] |= 1<<(event%8)
    call(label,1)
    assert seen==([trade] if unlocked else []),(version,label,unlocked,seen)
  seen.clear();call('Route2HouseText2',1)
  assert seen==[1],(version,'existing Route 2 trade')
  # Render every new explanation with the actual text processor.
  for name in ('ManualTextScroll','ProtectedDelay3','PrintLetterDelay','DelayFrame'):patch(name,[0xc9])
  g.memory[0xff40]=0
  for label in ('Route2SpecialTradeLocked','Route2SpecialTradeOffer','VermilionSpecialTradeLocked','VermilionSpecialTradeOffer','SaffronSpecialTradeLocked','SaffronSpecialTradeOffer'):
   call('PrintText_NoCreatingTextBox',selected_bank=s[label][0],HL=addr(label))
  print(f'{version}: all three map NPCs enforce their correct milestone before offering trades')
 finally:g.stop(save=False)

if __name__=='__main__':
 for version in ('pokered','pokeblue'):validate_gates(version)
