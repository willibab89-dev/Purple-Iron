#!/usr/bin/env python3
"""Load every rival team for each starter path and verify the journey roster."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_reviewed_trainers import TRAINERS
from test_move_patch_3 import constants


def validate(version, cgb):
    syms=symbols(ROOT/(version+'.sym'));mons=constants(ROOT/'constants/pokemon_constants.asm')
    reviewed={(r['trainer'],r['number']):r['after'] for r in json.loads((ROOT/'data/rival_team_review.json').read_text())['records']}
    assert len(reviewed)==18
    with TemporaryDirectory() as tmp:
        rom=Path(tmp)/(version+'.gbc');shutil.copyfile(ROOT/(version+'.gbc'),rom)
        game=PyBoy(str(rom),window='null',sound_emulated=False,cgb=cgb);game.set_emulation_speed(0);game.tick(90,False)
        def addr(n):return syms[n][1]
        def put(n,v):game.memory[addr(n)]=v
        def call(label):
            b,a=syms[label];game.memory[0x2000]=game.memory[0xffb8]=b or 1
            game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
            game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100
            for _ in range(600):
                game.tick(1,False)
                if game.register_file.PC in (0x104,0x105,0x106):return
            raise AssertionError((version,label,hex(game.register_file.PC)))
        try:
            expected_starters=(('SQUIRTLE','SQUIRTLE','SQUIRTLE','WARTORTLE','WARTORTLE','UNIQUE_BLASTOISE_UNIQUE','UNIQUE_BLASTOISE_UNIQUE','UNIQUE_BLASTOISE_UNIQUE','UNIQUE_BLASTOISE_UNIQUE'),('BULBASAUR','BULBASAUR','BULBASAUR','IVYSAUR','IVYSAUR','VENUSAUR','VENUSAUR','VENUSAUR','VENUSAUR'),('CHARMANDER','CHARMANDER','CHARMANDER','CHARMELEON','CHARMELEON','CHARIZARD','CHARIZARD','CHARIZARD','CHARIZARD'))
            put('wLinkState',0);put('wIsInBattle',2);put('wPartyCount',0)
            for branch in range(3):
                teams=[]
                keys=[('SONY1',1+branch),('SONY1',4+branch),('SONY1',7+branch),('SONY2',1+branch),('SONY2',4+branch),('SONY2',7+branch),('SONY2',10+branch),('SONY3',1+branch),('SONY3',4+branch)]
                for step,(klass,number) in enumerate(keys):
                    put('wTrainerClass',TRAINERS[klass]);put('wTrainerNo',number)
                    game.memory[addr('wTrainerBaseMoney'):addr('wTrainerBaseMoney')+3]=[0,0,0x50]
                    call('ReadTrainer');count=game.memory[addr('wEnemyPartyCount')]
                    roster=[(game.memory[addr(f'wEnemyMon{i}')],game.memory[addr(f'wEnemyMon{i}Level')]) for i in range(1,count+1)]
                    assert roster[-1][0]==mons[expected_starters[branch][step]],(version,branch,klass,number,roster)
                    assert len(set(spec for spec,_ in roster))==len(roster),(klass,number,roster)
                    if (klass,number) in reviewed:
                        assert roster==[(mons[name],level) for name,level in reviewed[klass,number]]
                    for i in range(1,count+1):
                        moves=list(game.memory[addr(f'wEnemyMon{i}Moves'):addr(f'wEnemyMon{i}Moves')+4])
                        pp=list(game.memory[addr(f'wEnemyMon{i}PP'):addr(f'wEnemyMon{i}PP')+4])
                        assert any(moves) and all(not move or power for move,power in zip(moves,pp)),(klass,number,i,moves,pp)
                    teams.append(tuple(spec for spec,_ in roster))
                # Every journey encounter experiments with at least one different non-starter.
                for prior,current in zip(teams[1:6],teams[2:7]):
                    assert set(prior[:-1])!=set(current[:-1]),(branch,prior,current)
                # Champion's repeat retains the curated team for postgame rematches.
                assert teams[-2]==teams[-1],(branch,teams[-2:])
            print(f'{version} {"CGB" if cgb else "DMG"}: rival branches, lineups, levels and PP passed')
        finally:game.stop(save=False)

if __name__=='__main__':
    for version in ('pokered','pokeblue'):
        for cgb in (False,True):validate(version,cgb)
