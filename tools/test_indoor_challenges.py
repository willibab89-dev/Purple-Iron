#!/usr/bin/env python3
"""Exercise indoor choices, one-time battles, prizes and caught-Dex gates."""
import re
from itertools import product
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS

DEX={name:i for i,name in enumerate(re.findall(r'^\s*const DEX_(\w+)',(ROOT/'constants/pokedex_constants.asm').read_text(),re.M),1)}

def validate_hints():
 source=(ROOT/'data/unique_encounters.asm').read_text()
 clues=(('ROUTE_2','MAREEP'),('ROUTE_3','EMBEAR'),('ROUTE_5','HOPPIP'),('ROUTE_6','HOPPIP'),('ROUTE_9','PHANPY'),('ROUTE_10','TYKER'),('SEAFOAM_ISLANDS_2','GARMIC'))
 for version in ('_RED','_BLUE'):
  data=source.split('IF DEF('+version+')',1)[1].split('ENDC',1)[0]
  for area,mon in clues:
   entry=re.search(r'\bdb '+area+r', 0, (\d+)\n((?:\s*db [^\n]+\n)+)',data)
   assert entry and re.search(r'\b'+mon+r'\b',entry[2]),(version,area,mon,'hint no longer matches encounters')

def validate(version):
 s=symbols(ROOT/(version+'.sym'));g=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False);g.set_emulation_speed(0);g.tick(90,False)
 def addr(n):return s[n][1]
 def patch(n,code):
  b,a=s[n];g.memory[b,a:a+len(code)]=code
 def event(n):return bool(g.memory[addr('wEventFlags')+n//8] & 1<<(n%8))
 def setevent(n):g.memory[addr('wEventFlags')+n//8] |= 1<<(n%8)
 def clear():
  g.memory[addr('wEventFlags'):addr('wEventFlags')+320]=[0]*320
  g.memory[addr('wPokedexOwned'):addr('wPokedexOwnedEnd')]=[0]*(addr('wPokedexOwnedEnd')-addr('wPokedexOwned'))
 def owned(name):
  n=DEX[name]-1;g.memory[addr('wPokedexOwned')+n//8] |= 1<<(n%8)
 def call(n,offset=0,selected_bank=None,**regs):
  b,a=s[n];a+=offset;g.memory[0x2000]=g.memory[0xffb8]=selected_bank or b or 1;g.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0];g.memory[0xffff]=g.memory[0xff0f]=0;g.register_file.SP=0xdffe;g.register_file.PC=0x100
  for reg,value in regs.items():setattr(g.register_file,reg,value)
  for _ in range(300):
   g.tick(1,False)
   if g.register_file.PC in (0x104,0x105,0x106):return bool(g.register_file.F&0x10)
  raise AssertionError((version,n,hex(g.register_file.PC)))
 state={'choices':[],'random':0,'bag':True,'items':[],'texts':[]}
 def hook(n,callback):
  patch(n,[0xc9]);b,a=s[n];g.hook_register(b,a,callback,None)
 def choice(_):
  assert state['choices'],(version,'unexpected prompt');g.memory[addr('wCurrentMenuItem')]=state['choices'].pop(0)
 def random(_):g.register_file.A=state['random']
 def give(_):
  state['items'].append((g.register_file.B,g.register_file.C));g.register_file.F=0x10 if state['bag'] else 0
 def text_hook(_):state['texts'].append(g.register_file.HL)
 give_bank,give_addr=s['GiveItem'];give_original=g.memory[give_bank,give_addr]
 hook('YesNoChoice',choice);hook('Random',random);hook('GiveItem',give);hook('PrintText',text_hook)
 def run(label,choices=(),random_value=0,bag=True):
  state.update(choices=list(choices),random=random_value,bag=bag,items=[],texts=[])
  answer=call(label);assert not state['choices'],(version,label,'unused choices',state['choices']);return answer
 try:
  # Both ridiculous claims pass; the plausible confession starts a battle.
  for choices,expected in [([0],False),([1,0],True),([1,1,0],False),([1,1,1],True)]:
   clear();assert run('IndoorRocketConversation',choices)==expected,(version,'rocket',choices)
  # All nine rock/paper/scissors outcomes, including a tie, are checked.
  moves=[[0,0],[0,1,0],[0,1,1]]
  for player,opponent in product(range(3),repeat=2):
   clear();battle=run('IndoorGamblerConversation',moves[player],opponent)
   result=(player-opponent)%3
   assert battle==(result==2),(version,'janken',player,opponent,battle)
   assert event(0x924)==(result==2),(version,'battle consumed',player,opponent)
   assert event(0x920)==(result==1),(version,'prize',player,opponent)
   assert len(state['items'])==(result==1),(version,'reward quantity',state['items'])
  # A first loss can never trigger another battle; winning afterward still pays.
  clear();assert run('IndoorGamblerConversation',moves[0],1)
  assert not run('IndoorGamblerConversation',moves[0],1) and event(0x924)
  assert not run('IndoorGamblerConversation',moves[0],2) and event(0x920) and len(state['items'])==1
  assert not run('IndoorGamblerConversation',moves[0],2) and len(state['items'])==0
  clear();assert not run('IndoorGamblerConversation',moves[0],2,bag=False) and not event(0x920)
  assert not run('IndoorGamblerConversation',moves[0],2) and event(0x920)
  # Soldier answer sequence yes/no/yes, wrong answers, retry and full bag.
  for answers in product(range(2),repeat=3):
   clear();asked=[0]
   for a in answers:
    asked.append(a)
    if (len(asked)==2 and a!=0) or (len(asked)==3 and a!=1):break
   correct=answers==(0,1,0)
   battle=run('IndoorSoldierConversation',asked)
   assert battle==(not correct),(version,'soldier',answers,battle)
   assert event(0x925)==(not correct) and event(0x921)==correct
  clear();assert run('IndoorSoldierConversation',[0,1]);assert not run('IndoorSoldierConversation',[0,1])
  assert not run('IndoorSoldierConversation',[0,0,1,0]) and event(0x921)
  clear();assert not run('IndoorSoldierConversation',[0,0,1,0],bag=False) and not event(0x921)
  assert not run('IndoorSoldierConversation',[0,0,1,0]) and event(0x921)
  assert not run('IndoorSoldierConversation',[1])
  # Pokedex-caught flags, including the expanded dex, not current party slots.
  for name,mons,flag in [('IndoorNerdEarlyConversation',('MAREEP','EMBEAR','HOPPIP'),0x923),('IndoorNerdLateConversation',('PHANPY','TYKER','GARMIC'),0x92b)]:
   for mask in range(8):
    clear()
    for i,mon in enumerate(mons):
     if mask&(1<<i):owned(mon)
    assert run(name,[0] if mask==7 else [])==(mask==7),(version,name,mask)
   assert not run(name,[1]);setevent(flag);assert not run(name,[])
  # Execute each real map's TX_ASM entry, bank switch and trainer setup, then
  # run that map's normal post-battle script and verify the correct event.
  patch('PlayTrainerMusic',[0xc9])
  cases=[
   ('CeladonDinerText4','CeladonDinerScript',4,'GAMBLER',1,[0,0],1,0x91c,()),
   ('PewterHouse2Text3','PewterHouse2Script',3,'SUPER_NERD',1,[0],0,0x923,('MAREEP','EMBEAR','HOPPIP')),
   ('VermilionHouse2Text2','VermilionHouse2Script',2,'SAILOR',1,[0,1],0,0x922,()),
   ('VermilionHouse2Text3','VermilionHouse2Script',3,'SUPER_NERD',2,[0],0,0x92b,('PHANPY','TYKER','GARMIC')),
   ('RocketHideout3Text1','RocketHideout3Script',1,'ROCKET',14,[1,0],0,0x691,()),
  ]
  for label,script,sprite,trainer,number,choices,rv,flag,mons in cases:
   clear()
   for mon in mons:owned(mon)
   state.update(choices=list(choices),random=rv,items=[],texts=[])
   for n,v in [('wSpriteIndex',sprite),('wCurMapScript',0),('wFlags_D733',0),('wFlags_0xcd60',0),('wLinkState',0)]:g.memory[addr(n)]=v
   pos=addr('wMapSpriteExtraData')+(sprite-1)*2;g.memory[pos:pos+2]=[TRAINERS[trainer]+200,number]
   call(label,1)
   assert not state['choices'] and g.memory[addr('wCurOpponent')]==TRAINERS[trainer]+200 and g.memory[addr('wTrainerNo')]==number and g.memory[addr('wCurMapScript')]==2,(version,label,'battle setup')
   assert not event(flag),(version,label,'premature defeat flag')
   g.memory[addr('wIsInBattle')]=2;g.memory[addr('wd730')]=0
   call(script)
   assert event(flag) and g.memory[addr('wCurMapScript')]==0,(version,label,'battle completion')
   if label=='VermilionHouse2Text2':assert not event(0x92b),(version,'soldier set collector flag')
   if label=='VermilionHouse2Text3':assert not event(0x922) and not event(0x923),(version,'collector set wrong flag')
  # The outrageous Rocket response returns to the map without a battle.
  clear();state.update(choices=[0],random=0,items=[],texts=[])
  for n,v in [('wSpriteIndex',1),('wCurMapScript',0),('wCurOpponent',0),('wFlags_D733',0),('wFlags_0xcd60',0)]:g.memory[addr(n)]=v
  call('RocketHideout3Text1',1)
  assert not state['choices'] and not g.memory[addr('wCurOpponent')] and not event(0x691),(version,'rocket peaceful path')
  # Test both rewards through the real bag code, including a full inventory.
  g.hook_deregister(give_bank,give_addr);g.memory[give_bank,give_addr]=give_original
  for label,answers,rv,flag,item in [('IndoorGamblerConversation',moves[0],2,0x920,0x50),('IndoorSoldierConversation',[0,0,1,0],0,0x921,0x13)]:
   clear();g.memory[addr('wNumBagItems')]=0;g.memory[addr('wBagItems')]=255
   assert not run(label,answers,rv) and event(flag)
   assert list(g.memory[addr('wBagItems'):addr('wBagItems')+3])==[item,1,255],(version,label,'real item')
   clear();g.memory[addr('wNumBagItems')]=20;g.memory[addr('wBagItems'):addr('wBagItems')+41]=[0x14,99]*20+[255]
   assert not run(label,answers,rv) and not event(flag),(version,label,'full bag')
  # Adding two trainers must not replace the fisherman's original Old Rod gift.
  clear();g.memory[addr('wd728')]=0;g.memory[addr('wNumBagItems')]=0;g.memory[addr('wBagItems')]=255
  state.update(choices=[0],random=0,items=[],texts=[])
  call('VermilionHouse2Text1',1)
  assert not state['choices'] and list(g.memory[addr('wBagItems'):addr('wBagItems')+3])==[0x4c,1,255] and g.memory[addr('wd728')]&8,(version,'old rod gift')
  # Rewards, one-time battle state, collector wins and expanded caught flags
  # must all survive the game's real main-save round trip.
  clear()
  for flag in (0x91c,0x920,0x921,0x922,0x923,0x924,0x925,0x92b):setevent(flag)
  for mon in ('MAREEP','EMBEAR','HOPPIP','PHANPY','TYKER','GARMIC'):owned(mon)
  call('SaveSAVtoSRAM0');clear();call('LoadSAV0')
  assert all(event(flag) for flag in (0x91c,0x920,0x921,0x922,0x923,0x924,0x925,0x92b)),(version,'saved challenge flags')
  for mon in ('MAREEP','EMBEAR','HOPPIP','PHANPY','TYKER','GARMIC'):
   n=DEX[mon]-1;assert g.memory[addr('wPokedexOwned')+n//8] & (1<<(n%8)),(version,'saved dex',mon)
  # Render every new conversation with the real text engine; only input and
  # frame delays are stubbed so malformed text cannot hang or read past it.
  for name in ('ManualTextScroll','ProtectedDelay3','PrintLetterDelay','DelayFrame'):
   patch(name,[0xc9])
  g.memory[0xff40]=0
  source=(ROOT/'engine/overworld/indoor_challenges.asm').read_text()
  map_sources='\n'.join((ROOT/'scripts'/name).read_text() for name in ('celadondiner.asm','pewterhouse2.asm','vermilionhouse2.asm'))
  labels=re.findall(r'(?m)^((?:Indoor|CeladonDiner|PewterHouse2|VermilionHouse2)\w+):\n\s*text ',source+'\n'+map_sources)
  for label in labels:
   g.memory[addr('wTileMap'):addr('wTileMap')+360]=[0x7f]*360
   call('PrintText_NoCreatingTextBox',selected_bank=s[label][0],HL=addr(label))
  # Any new text must fit the standard 18-character text box.
  for line in re.findall(r'\b(?:text|line|para|cont) "([^"]*)"',source+'\n'+map_sources):assert len(line)<=18,(version,'text too long',line)
  print(f'{version}: rocket choices, all janken outcomes, once-only battles, retryable bag-safe rewards, soldier questions and both three-species capture gates passed')
 finally:g.stop(save=False)

if __name__=='__main__':
 validate_hints()
 for v in ('pokered','pokeblue'):validate(v)
