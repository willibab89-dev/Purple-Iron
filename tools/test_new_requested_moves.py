#!/usr/bin/env python3
"""Exercise new move effects and machine mappings on both battle sides."""
from pyboy import PyBoy
from test_unique_species import ROOT,symbols
from test_move_patch_3 import MOVES, constants

def validate(version):
    syms=symbols(ROOT/(version+'.sym'));game=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False)
    game.set_emulation_speed(0);game.tick(90,False)
    def addr(n):return syms[n][1]
    def put(n,v):game.memory[addr(n)]=v
    def get(n):return game.memory[addr(n)]
    def word(n,v):game.memory[addr(n):addr(n)+2]=[v>>8,v&255]
    def readword(n):return get(n)*256+game.memory[addr(n)+1]
    saved={};state={'values':[0],'index':0};applied=[]
    def patch(n,code):
        b,a=syms[n];saved.setdefault(n,list(game.memory[b,a:a+len(code)]));game.memory[b,a:a+len(code)]=code
    def restore(n):
        b,a=syms[n];c=saved.pop(n);game.memory[b,a:a+len(c)]=c
    def call(n,**regs):
        b,a=syms[n];game.memory[0x2000]=game.memory[0xffb8]=b or 1
        game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
        game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100
        for k,v in regs.items():
            if k in ('BC','DE'):
                setattr(game.register_file,k[0],v>>8);setattr(game.register_file,k[1],v&255)
            else:setattr(game.register_file,k,v)
        for _ in range(120):
            game.tick(1,False)
            if game.register_file.PC in (0x104,0x105,0x106):return
        raise AssertionError((version,n,hex(game.register_file.PC),game.memory[0xffb8]))
    def rng(*v):state.update(values=list(v),index=0)
    def on_rng(s):
        i=s['index'];game.register_file.A=s['values'][min(i,len(s['values'])-1)];s['index']+=1
    def init(move,turn=0):
        game.memory[0xfff3]=turn
        for n in ('wFlags_D733','wMoveMissed','wCriticalHitOrOHKO','wObtainedBadges','wOptions','wUnusedC000','wPlayerMonNumber','wEnemyMonPartyPos','wPlayerMoveListIndex','wCustomTargetHadSub','wActionResultOrTookBattleTurn','wPlayerDisabledMoveNumber','wEnemyDisabledMoveNumber','wPlayerDisabledMove','wEnemyDisabledMove'):
            put(n,0)
        put('wIsInBattle',2);put('wLinkState',0);put('wCurMap',0)
        call('ClearCounterRecord')
        for side,prefix,party in (('Player','wBattleMon','wPartyMon1'),('Enemy','wEnemyMon','wEnemyMon1')):
            for i in (1,2,3):put(f'w{side}BattleStatus{i}',0)
            put(f'w{side}NumAttacksLeft',0);put(f'w{side}NumHits',0);put(f'w{side}SelectedMove',MOVES['TACKLE']);put(f'w{side}MoveNum',MOVES['TACKLE']);put(f'w{side}MovePower',40);put(f'w{side}MoveType',0)
            word(f'w{side}BideAccumulatedDamage',0)
            game.memory[addr(f'w{side}MonStatMods'):addr(f'w{side}MonStatMods')+6]=[7]*6
            for i,stat in enumerate(('Attack','Defense','Speed','Special')):
                word(prefix+stat,100);word(party+stat,100)
                game.memory[addr(f'w{side}MonUnmodifiedAttack')+i*2:addr(f'w{side}MonUnmodifiedAttack')+i*2+2]=[0,100]
            word(prefix+'HP',200);word(prefix+'MaxHP',200);put(prefix+'Status',0);put(prefix+'Level',50);put(prefix+'Species',153)
            game.memory[addr(prefix+'Type'):addr(prefix+'Type')+2]=[22,22]
        actor='Enemy' if turn else 'Player';target='Player' if turn else 'Enemy'
        put(f'w{actor}SelectedMove',MOVES[move]);call('GetCurrentMove')
        put('wBattleMonPP',20);put('wPartyMon1PP',20);rng(0);applied.clear()
        return actor,target,('wEnemyMon' if turn else 'wBattleMon'),('wBattleMon' if turn else 'wEnemyMon')
    def execute(turn):call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove')
    try:
        for n in ('PrintText','PrintButItFailedText_','PrintMonName1Text','PlayMoveAnimation','PlayCurrentMoveAnimation',
                  'PlayCurrentMoveAnimation2','PrintCriticalOHKOText','DisplayEffectiveness','CriticalHitTest','RandomizeDamage',
                  'DelayFrames','Delay3','Func_78e98','DrawHUDsAndHPBars','DrawPlayerHUDAndHPBar','DrawEnemyHUDAndHPBar','UpdateHPBar2',
                  'MoveAnimation','HideSubstituteShowMonAnim','ReshowSubstituteAnim','SaveScreenTilesToBuffer1'):
            patch(n,[0xc9])
        patch('BattleRandom',[0xc9]);b,a=syms['BattleRandom'];game.hook_register(b,a,on_rng,state)
        for label in ('ApplyAttackToPlayerPokemon','ApplyAttackToEnemyPokemon'):
            b,a=syms[label];game.hook_register(b,a,lambda label:applied.append(label),label)
        for turn in (0,1):
            actor,target,ap,tp=init('HEAD_SMASH',turn)
            for damage in (1,2,3,100,255,600):
                word(ap+'HP',1000);word(ap+'MaxHP',1000);word('wDamage',damage)
                call('RecoilEffect_')
                assert readword(ap+'HP')==1000-max(1,damage//3),(turn,damage,readword(ap+'HP'))
            if turn == 0:
                from test_move_patch_3 import constants as item_constants
                item_ids = item_constants(ROOT / 'constants/item_constants.asm')
                game.memory[0] = 10; game.memory[0x4000] = 4
                game.memory[addr('sExtraParty') + 31] = item_ids['SAFETY_HELM']
                game.memory[0x4000] = 0; game.memory[0] = 0
                put('wPartyCount', 1); put('wPlayerMonNumber', 0)
                for damage in (1, 3, 12, 100, 600):
                    word(ap+'HP', 1000); word('wDamage', damage); call('RecoilEffect_')
                    assert readword(ap+'HP') == 1000-max(1,(damage//3)//2), ('safety helm', damage, readword(ap+'HP'))
                game.memory[0] = 10; game.memory[0x4000] = 4
                game.memory[addr('sExtraParty') + 31] = 0
                game.memory[0x4000] = 0; game.memory[0] = 0
            for stage in (7,11,12):
                actor,target,ap,tp=init('COTTON_GUARD',turn)
                put(f'w{actor}MonDefenseMod',stage);call('StatModifierUpEffect')
                assert get(f'w{actor}MonDefenseMod')==min(13,stage+3),(turn,stage,get(f'w{actor}MonDefenseMod'))
            actor,target,ap,tp=init('COTTON_SPORE',turn)
            call('StatModifierDownEffect')
            assert get(f'w{target}MonSpeedMod')==5,(turn,'cotton spore',get(f'w{target}MonSpeedMod'))
            actor,target,ap,tp=init('MAGICAL_LEAF',turn)
            put(f'w{actor}MonAccuracyMod',1);put(f'w{target}MonEvasionMod',13);rng(255)
            call('MoveHitTest');assert get('wMoveMissed')==0,(turn,'magical leaf')
            put(f'w{target}BattleStatus1',64);call('MoveHitTest');assert get('wMoveMissed')==1,(turn,'magical leaf vs Fly')
            actor,target,ap,tp=init('MEAN_LOOK',turn)
            call('ResidualClearAll');rng(0);call('JumpMoveEffect')
            assert get(f'w{target}MonSpeedMod')==6,(turn,'mean look speed')
            assert get('wPlayerResidual' if turn else 'wEnemyResidual') & 16,(turn,'mean look trap')
            if turn:
                put('wIsInBattle',1);put('wBattleType',0);put('wLinkState',0)
                call('TryRunningFromBattle');assert get('wActionResultOrTookBattleTurn')==1,(turn,'escape blocked')
            call('ResidualPlayerSwitchBlocked' if turn else 'ResidualEnemySwitchBlocked')
            assert not (game.register_file.F & 0x80),(turn,'mean look prevents switching')
            call('ResidualClearPlayer' if turn == 0 else 'ResidualClearEnemy')
            assert not (get('wPlayerResidual' if turn else 'wEnemyResidual') & 16),(turn,'trap clears')
            actor,target,ap,tp=init('LAST_STING',turn)
            execute(turn)
            assert readword(ap+'HP')==0 and readword(tp+'HP')<200,(turn,'last sting',readword(ap+'HP'),readword(tp+'HP'))
        for attack,boost_stat in (('SWORDS_DANCE','Attack'),('FORTIFY','Defense')):
            for stage,want in ((12,0),(13,1)):
                init(attack,1);put('wEnemyMon'+boost_stat+'Mod',stage);call('CustomAIStatusScore')
                assert get('wCustomRandomValue')==want,(attack,stage,'AI setup choice')
        for turn in (0,1):
            actor='Enemy' if turn else 'Player';target='Player' if turn else 'Enemy'
            for defense in (1,7,12,13):
                for special in (1,7,13):
                    init('BARRIER',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0
                    put('w'+actor+'MonDefenseMod',defense);put('w'+actor+'MonSpecialMod',special)
                    call('JumpMoveEffect')
                    assert get('w'+actor+'MonDefenseMod')==min(13,defense+2),(turn,defense,special,'Barrier defense')
                    assert get('w'+actor+'MonSpecialMod')==max(1,special-1),(turn,defense,special,'Barrier special')
                    assert get('w'+target+'MonSpecialMod')==7,(turn,'Barrier affects user')
            init('BARRIER',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0;execute(turn)
            assert get('w'+actor+'MonDefenseMod')==9 and get('w'+actor+'MonSpecialMod')==6,(turn,'live Barrier')
            if turn==0:assert get('wBattleMonPP')==19 and get('wPartyMon1PP')==19,(turn,'Barrier PP')
        for stage,want in ((12,0),(13,1)):
            init('BARRIER',1);put('wEnemyMonDefenseMod',stage);call('CustomAIStatusScore')
            assert get('wCustomRandomValue')==want,(stage,'AI Barrier choice')
        for turn in (0,1):
            actor='Enemy' if turn else 'Player';target='Player' if turn else 'Enemy'
            for attack in (1,7,12,13):
                for defense in (1,7,13):
                    init('SWORDS_DANCE',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0
                    put('w'+actor+'MonAttackMod',attack);put('w'+actor+'MonDefenseMod',defense)
                    call('JumpMoveEffect')
                    assert get('w'+actor+'MonAttackMod')==min(13,attack+2),(turn,attack,defense,'Swords Dance attack')
                    assert get('w'+actor+'MonDefenseMod')==max(1,defense-1),(turn,attack,defense,'Swords Dance defense')
                    assert get('w'+target+'MonDefenseMod')==7,(turn,'Swords Dance affects user')
            init('SWORDS_DANCE',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0;execute(turn)
            assert get('w'+actor+'MonAttackMod')==9 and get('w'+actor+'MonDefenseMod')==6,(turn,'live Swords Dance')
            if turn==0:assert get('wBattleMonPP')==19 and get('wPartyMon1PP')==19,(turn,'Swords Dance PP')
        for turn in (0,1):
            actor='Enemy' if turn else 'Player'
            for defense in (1,7,12,13):
                for speed in (1,7,13):
                    init('FORTIFY',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0
                    put('w'+actor+'MonDefenseMod',defense);put('w'+actor+'MonSpeedMod',speed)
                    call('JumpMoveEffect')
                    assert get('w'+actor+'MonDefenseMod')==min(13,defense+2),(turn,defense,speed,'Fortify defense')
                    assert get('w'+actor+'MonSpeedMod')==max(1,speed-1),(turn,defense,speed,'Fortify speed')
            init('FORTIFY',turn);put('wActiveAbilities',0);game.memory[addr('wActiveAbilities')+1]=0;execute(turn)
            assert get('w'+actor+'MonDefenseMod')==9 and get('w'+actor+'MonSpeedMod')==6,(turn,'live Fortify')
            if turn==0:assert get('wBattleMonPP')==19 and get('wPartyMon1PP')==19,(turn,'Fortify PP')
        for turn in (0,1):
            mine='wEnemyProtect' if turn else 'wPlayerProtect'
            foe='wPlayerProtect' if turn else 'wEnemyProtect'
            for attempts,threshold in ((0,200),(1,160),(2,120),(3,80),(4,40),(5,0)):
                for roll in (0,39,40,79,80,119,120,159,160,199):
                    init('PROTECT',turn);put(mine,attempts);rng(roll);call('JumpMoveEffect')
                    actual=get(mine);expected=min(5,attempts+1)
                    assert (actual&127)==expected and bool(actual&128)==(roll<threshold),(turn,attempts,roll,actual)
            init('PROTECT',turn);put(mine,0);rng(0);execute(turn)
            assert get(mine)&128,(turn,'Protect activated')
            if turn==0:assert get('wBattleMonPP')==19 and get('wPartyMon1PP')==19,(turn,'Protect PP')
            actor,target,ap,tp=init('TACKLE',1-turn);rng(0);execute(1-turn)
            assert readword(tp+'HP')==200 and get('wMoveMissed'),(turn,'Protect blocks damage',readword(tp+'HP'))
            actor,target,ap,tp=init('THUNDER_WAVE',1-turn);rng(0);execute(1-turn)
            assert get(tp+'Status')==0,(turn,'Protect blocks status')
            put('wPlayerSelectedMove',MOVES['PROTECT'] if turn==0 else MOVES['TACKLE'])
            put('wEnemySelectedMove',MOVES['PROTECT'] if turn else MOVES['TACKLE'])
            call('ProtectPriority');assert get('wAbilityCheckResult')==turn+1,(turn,'priority')
            init('TACKLE',turn);put(mine,5);call('ProtectObserveMove');assert get(mine)==0,(turn,'different move resets')
            init('FLY',turn);put(mine,5);rng(0);execute(turn);assert get(mine)==0,(turn,'charging move resets')
            put(mine,0x83);call('SequenceNewRound');assert get(mine)==3,(turn,'round expiration')
            call('ResidualClearEnemy' if turn else 'ResidualClearPlayer');assert get(mine)==0,(turn,'switch reset')
        # Protect also stops wild Roar/Whirlwind from ending the battle.
        for turn in (0,1):
            for attack in ('ROAR','WHIRLWIND'):
                for protected in (False,True):
                    init(attack,turn);put('wIsInBattle',1);put('wCurEnemyLVL',100);put('wBattleMonLevel',100)
                    put('wPlayerProtect',128 if turn and protected else 0);put('wEnemyProtect',128 if not turn and protected else 0)
                    put('wEscapedFromBattle',0);rng(0);execute(turn)
                    assert get('wEscapedFromBattle')==int(not protected),(turn,attack,protected,'wild phazing vs Protect')
        # Newly created Pokémon receive Fortify at the planned level, with PP.
        for species,level in ((68,30),(140,41),(146,46)):
            for current in (level-1,level):
                put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0)
                put('wCurEnemyLVL',current);put('wcf91',species);call('AddPartyMon')
                moves=list(game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves')+4])
                assert (MOVES['FORTIFY'] in moves)==(current==level),(species,current,moves)
                if current==level:
                    assert game.memory[addr('wPartyMon1PP')+moves.index(MOVES['FORTIFY'])]==10,(species,'Fortify generated PP')
        # The item IDs are separate from the earlier contiguous TM block.
        for item,internal,move in ((114,69,'HEAD_SMASH'),(115,70,'MAGICAL_LEAF'),(116,71,'MEAN_LOOK'),(117,72,'ICE_PUNCH'),(118,73,'PROTECT')):
            put('wcf91',item);call('DecodeMachineItem');assert get('wd11e')==internal
            call('TMToMove');assert get('wd11e')==MOVES[move]
        for mon,move,expected in ((177,'PROTECT',True),(205,'PROTECT',False),(194,'PROTECT',True),(206,'PROTECT',False),(205,'ICE_PUNCH',True),(204,'ICE_PUNCH',False),(206,'MEAN_LOOK',True),(34,'HEAD_SMASH',True),(194,'HEAD_SMASH',True),(193,'HEAD_SMASH',False),(153,'MAGICAL_LEAF',True),(198,'MAGICAL_LEAF',True),(199,'MAGICAL_LEAF',True),(200,'MAGICAL_LEAF',True),(36,'HEAD_SMASH',False)):
            put('wcf91',mon);put('wMoveNum',MOVES[move]);call('CanLearnTM');assert bool(game.register_file.C)==expected,(mon,move)
        # The type item must affect actual player attacks once, including a
        # fixed-damage move, without leaking to the enemy's move.
        item_ids = constants(ROOT/'constants/item_constants.asm')
        call('ExtraInitialize'); put('wPartyCount', 1)
        def held_item(item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        def dealt(move, item):
            init(move, 0); put('wPartyCount', 1); held_item(item)
            call('AbilityResetBattle')
            before = readword('wEnemyMonHP'); execute(0)
            return before - readword('wEnemyMonHP')
        normal = dealt('EMBER', 0)
        boosted = dealt('EMBER', item_ids['CHARCOAL'])
        penalized = dealt('EMBER', item_ids['MYSTIC_WATER'])
        assert 0 < penalized < normal < boosted, (version, 'type item actual attack', penalized, normal, boosted)
        normal_psychic = dealt('CONFUSION', 0)
        boosted_psychic = dealt('CONFUSION', item_ids['TWISTED_SPOON'])
        penalized_psychic = dealt('CONFUSION', item_ids['BLACK_BELT'])
        assert 0 < penalized_psychic < normal_psychic < boosted_psychic, (version, 'Psychic items', penalized_psychic, normal_psychic, boosted_psychic)
        normal_normal = dealt('TACKLE', 0)
        boosted_normal = dealt('TACKLE', item_ids['SILK_SCARF'])
        penalized_normal = dealt('TACKLE', item_ids['SPELL_TAG'])
        assert 0 < penalized_normal < normal_normal < boosted_normal, (version, 'Normal items', penalized_normal, normal_normal, boosted_normal)
        assert dealt('SONICBOOM', 0) == 20
        assert dealt('SONICBOOM', item_ids['CHARCOAL']) == 18
        init('TACKLE', 0); put('wPartyCount', 1); held_item(item_ids['CHARCOAL'])
        call('AbilityResetBattle'); put('wEnemyMonType1', 8); put('wEnemyMonType2', 8)
        before = readword('wEnemyMonHP'); execute(0)
        assert readword('wEnemyMonHP') == before, (version, 'type immunity')
        # Compare real incoming Electric and non-Electric attacks.
        def incoming(move, item):
            init(move, 1); put('wPartyCount', 1); held_item(item); call('AbilityResetBattle')
            before = readword('wBattleMonHP'); execute(1)
            return before - readword('wBattleMonHP')
        ordinary = incoming('THUNDERBOLT', 0)
        protected = incoming('THUNDERBOLT', item_ids['RUBBER_BOOTS'])
        assert protected == max(1, ordinary // 2), (version, 'Rubber Boots live', ordinary, protected)
        assert incoming('EMBER', 0) == incoming('EMBER', item_ids['RUBBER_BOOTS'])
        # Fixed-damage attacks exercise both items through the real battle pipeline.
        init('SONICBOOM', 1); put('wPartyCount', 1); held_item(item_ids['MIRACLE_SEED'])
        call('HeldItemResetResidual'); call('AbilityResetBattle')
        word('wBattleMonMaxHP', 10); word('wBattleMonHP', 10); word('wPartyMon1HP', 10)
        execute(1); assert readword('wBattleMonHP') == 1 and get('wHeldItemBattleUsed') & 1, (version, 'Miracle Seed live', readword('wBattleMonHP'))
        init('SONICBOOM', 0); put('wIsInBattle', 1); put('wPartyCount', 1); held_item(item_ids['GENTLE_GLOVE'])
        call('AbilityResetBattle'); word('wEnemyMonHP', 10); execute(0)
        assert readword('wEnemyMonHP') == 1, (version, 'Gentle Glove live', readword('wEnemyMonHP'))
        init('SONICBOOM', 0); put('wIsInBattle', 2); put('wPartyCount', 1); held_item(item_ids['GENTLE_GLOVE'])
        call('AbilityResetBattle'); word('wEnemyMonHP', 10); execute(0)
        assert readword('wEnemyMonHP') == 0, (version, 'Gentle Glove trainer', readword('wEnemyMonHP'))
        # Real enemy actions trigger berries at the point of damage/status.
        init('SONICBOOM', 1); put('wPartyCount', 1); put('wBattleType', 0)
        held_item(item_ids['ORAN_BERRY']); call('HeldItemResetResidual'); call('AbilityResetBattle')
        word('wBattleMonHP', 100); word('wBattleMonMaxHP', 200); word('wPartyMon1HP', 100)
        execute(1)
        assert readword('wBattleMonHP') == 130 and readword('wPartyMon1HP') == 130, (version, 'real Oran hit', readword('wBattleMonHP'))
        init('THUNDER_WAVE', 1); put('wPartyCount', 1); put('wBattleType', 0)
        held_item(item_ids['LUM_BERRY']); call('HeldItemResetResidual'); call('AbilityResetBattle')
        rng(0); execute(1)
        assert get('wBattleMonStatus') == 0 and get('wHeldItemBattleUsed') & 1, (version, 'real Lum status', get('wBattleMonStatus'), get('wHeldItemBattleUsed'))
        print(f'{version}: new move effects, recoil, accuracy, stat caps and TM mappings passed')
    finally:game.stop(save=False)

if __name__=='__main__':
    for name in ('pokered','pokeblue'):validate(name)
