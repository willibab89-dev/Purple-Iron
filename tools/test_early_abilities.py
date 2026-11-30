#!/usr/bin/env python3
"""Starter ability engine, persistence, both battle sides and inspection panel."""
from collections import Counter
import os
from pyboy import PyBoy
from test_unique_species import ROOT,symbols,TYPES
from test_move_patch_3 import MOVES,constants


def validate(version):
    syms=symbols(ROOT/(version+'.sym'));ids=constants(ROOT/'constants/pokemon_constants.asm')
    game=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False)
    game.set_emulation_speed(0);game.tick(90,False)
    def addr(n):return syms[n][1] if n!='turn' else 0xfff3
    def put(n,v):game.memory[addr(n)]=v
    def get(n):return game.memory[addr(n)]
    def word(n,v):game.memory[addr(n):addr(n)+2]=[v>>8,v&255]
    def readword(n):return get(n)*256+game.memory[addr(n)+1]
    def patch(n,code):
        b,a=syms[n];game.memory[b,a:a+len(code)]=code
    def call(n,**regs):
        b,a=syms[n];game.memory[0x2000]=game.memory[0xffb8]=b or 1
        game.memory[0,0x100:0x108]=[0xf3,0xcd,a&255,a>>8,0xc3,4,1,0]
        game.memory[0xffff]=game.memory[0xff0f]=0
        game.memory[0xdf68:0xdf78]=[0xa5]*16
        game.register_file.SP=0xdffe;game.register_file.PC=0x100
        for k,v in regs.items():
            if k in ('BC','DE'):
                setattr(game.register_file,k[0],v>>8);setattr(game.register_file,k[1],v&255)
            else:setattr(game.register_file,k,v)
        for _ in range(150):
            game.tick(1,False)
            if game.register_file.PC in (0x104,0x105,0x106):
                assert bytes(game.memory[0xdf68:0xdf78])==bytes([0xa5]*16),('stack guard',n)
                return
        raise AssertionError((version,n,hex(game.register_file.PC),hex(game.register_file.SP)))
    state={'values':[0],'index':0}
    def rng(*v):state.update(values=list(v),index=0)
    def on_rng(s):
        i=s['index'];game.register_file.A=s['values'][min(i,len(s['values'])-1)];s['index']+=1
    for n in ('Random','BattleRandom'):
        patch(n,[0xc9]);b,a=syms[n];game.hook_register(b,a,on_rng,state)
    for n in ('PrintText','CustomPrintStatName','DrawHUDsAndHPBars'):
        patch(n,[0xc9])
    def init(turn=0):
        call('AbilityResetBattle');put('turn',turn);put('wLinkState',0);put('wIsInBattle',2)
        put('wPlayerMonNumber',0);put('wWhichPokemon',0);put('wEnemyMonPartyPos',0)
        put('wUnusedC000',0);put('wActionResultOrTookBattleTurn',0);put('wCustomTargetHadSub',0);put('wCriticalHitOrOHKO',0)
        put('wOptions',0);put('wObtainedBadges',0);put('wFirstMonsNotOutYet',0);put('wResidualRoundDone',0)
        put('wBattleMonSpecies',ids['PIDGEY']);put('wEnemyMonSpecies',ids['PIDGEY'])
        for side,prefix,party in (('Player','wBattleMon','wPartyMon1'),('Enemy','wEnemyMon','wEnemyMon1')):
            for n in ('HP','MaxHP','Attack','Defense','Speed','Special'):
                word(prefix+n,160 if n in ('HP','MaxHP') else 100);word(party+n,160 if n in ('HP','MaxHP') else 100)
            for i in (1,2,3):put('w'+side+'BattleStatus'+str(i),0)
            for n in ('Status',):put(prefix+n,0);put(party+n,0)
            for i in range(6):game.memory[addr('w'+side+'MonStatMods')+i]=7
            for i in range(4):game.memory[addr('w'+side+'MonUnmodifiedAttack')+2*i:addr('w'+side+'MonUnmodifiedAttack')+2*i+2]=[0,100]
            put('w'+side+'MovePower',40);put('w'+side+'MoveType',TYPES['NORMAL']);put('w'+side+'MoveNum',MOVES['TACKLE'])
        put('wBattleMonType1',0);put('wBattleMonType2',0);put('wEnemyMonType1',0);put('wEnemyMonType2',0)
        word('wDamage',40);put('wDamageMultipliers',10);put('wMoveMissed',0);rng(0)
        return ('wEnemyMon','wBattleMon') if turn else ('wBattleMon','wEnemyMon')
    def ability(side,id):
        game.memory[addr('wActiveAbilities')+side]=255 if id>=256 else id
        game.memory[addr('wActiveAbilityExtended')+side]=id-255 if id>=256 else 0
    import re
    from generate_ability_moves import render,CONTACT,SOUND,POWDER,PUNCH
    ab={n:int(v) for n,v in re.findall(r'^AB_(\w+) EQU (\d+)',(ROOT/'constants/ability_constants.asm').read_text(),re.M)}
    def aid(side,name):ability(side,ab[name] if name else 0)
    def move(side,name):
        b,a=syms['Moves'];m=MOVES[name];record=bytes(game.memory[b,a+(m-1)*6:a+m*6]);prefix='wEnemy' if side else 'wPlayer'
        put(prefix+'MoveNum',m);put(prefix+'SelectedMove',m)
        for n,v in zip(('Effect','Power','Type','Accuracy'),record[1:5]):put(prefix+'Move'+n,v)
        put(prefix+'MoveListIndex',0)
    def source(root):word('wNatureInputHL',addr(root))
    def metadata(root,species,slot,nature=0):
        put(root+'Species',ids[species]);put(root+'Type1',slot<<5);put(root+'Type2',192);put(root+'CatchRate',nature)
    try:
        assert (ROOT/'data/ability_move_metadata.asm').read_text()==render()
        for name in SOUND:
            call('AbilityMoveFlags',A=MOVES[name]);assert game.register_file.A&16,name
        for name in ('TACKLE','SONICBOOM','METRONOME'):
            call('AbilityMoveFlags',A=MOVES[name]);assert not(game.register_file.A&16),name
        for name in POWDER:
            call('AbilityMoveFlags',A=MOVES[name]);assert game.register_file.A&32,name
        for name in ('TACKLE','SING','POISON_GAS'):
            call('AbilityMoveFlags',A=MOVES[name]);assert not(game.register_file.A&32),name
        for name in PUNCH:
            call('AbilityMoveFlags',A=MOVES[name]);assert game.register_file.A&128,name
        for name in ('TACKLE','KARATE_CHOP','BRICK_BREAK'):
            call('AbilityMoveFlags',A=MOVES[name]);assert not(game.register_file.A&128),name
        # Omanyte: accuracy, Ghost immunity and one-time four-stat boost.
        # Temporary Transform and Mimic moves must never enter permanent
        # player move history.
        game.memory[0]=10;game.memory[0x4000]=4
        history_start=addr('sExtraParty')
        history_before=bytes(game.memory[history_start:history_start+31])
        game.memory[0]=0
        presentation=('DelayFrames','MoveHitTest','PlayCurrentMoveAnimation')
        originals=[(syms[n],game.memory[syms[n][0],syms[n][1]]) for n in presentation]
        for n in presentation:patch(n,[0xc9])
        ap,tp=init(0);move(0,'TRANSFORM');aid(0,None)
        game.memory[addr(tp+'Moves'):addr(tp+'Moves')+4]=[MOVES['TACKLE'],0,0,0]
        call('TransformEffect_')
        game.memory[0]=10;game.memory[0x4000]=4
        assert bytes(game.memory[history_start:history_start+31])==history_before,(version,'transform memory')
        game.memory[0]=0
        init(1);aid(0,None);aid(1,None);put('wLinkState',0);put('wMoveMissed',0)
        game.memory[addr('wBattleMonMoves'):addr('wBattleMonMoves')+4]=[MOVES['TACKLE'],0,0,0]
        put('wEnemyMoveListIndex',0);rng(0);call('MimicEffect')
        assert get('wEnemyMonMoves')==MOVES['TACKLE']
        init(0);aid(0,None);aid(1,None);put('wLinkState',4);put('wMoveMissed',0)
        game.memory[addr('wEnemyMonMoves'):addr('wEnemyMonMoves')+4]=[MOVES['TACKLE'],0,0,0]
        put('wPlayerMoveListIndex',0);rng(0);call('MimicEffect')
        assert get('wBattleMonMoves')==MOVES['TACKLE']
        put('wLinkState',0)
        game.memory[0]=10;game.memory[0x4000]=4
        assert bytes(game.memory[history_start:history_start+31])==history_before,(version,'mimic memory')
        game.memory[0]=0
        for (bank,address),value in originals:game.memory[bank,address]=value
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player'); target='w'+('Player' if turn else 'Enemy')
            for evasion in (1,7,13):
                init(turn);aid(turn,'MINDS_EYE');put(actor+'MonAccuracyMod',5);put(target+'MonEvasionMod',evasion);put(actor+'MoveAccuracy',180);call('CalcHitChance')
                actual=get(actor+'MoveAccuracy');init(turn);put(actor+'MonAccuracyMod',5);put(target+'MonEvasionMod',7);put(actor+'MoveAccuracy',180);call('CalcHitChance');assert actual==get(actor+'MoveAccuracy'),(turn,evasion,actual,get(actor+'MoveAccuracy'))
            for attack in ('NORMAL','FIGHTING'):
                ap,tp=init(turn);aid(turn,'MINDS_EYE');put(ap+'Type1',TYPES['FIRE']);put(ap+'Type2',TYPES['FIRE']);put(tp+'Type1',TYPES['GHOST']);put(tp+'Type2',TYPES['GHOST']);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==100,(turn,attack,readword('wDamage'))
            for value,sub,want in ((19,0,8),(20,0,7),(19,1,8)):
                init(turn);aid(turn,'ANCIENT_POWER');put('wCustomTargetHadSub',sub);rng(value);call('AbilityAfterHit')
                assert [get(actor+'Mon'+n+'Mod') for n in ('Attack','Defense','Speed','Special')]==[want]*4,(turn,value,sub)
                put('wAbilityHit',0);rng(0);call('AbilityAfterHit');assert get(actor+'MonAttackMod')==(8 if want==7 else want),(turn,'once')
            init(turn);aid(turn,'ANCIENT_POWER');aid(1-turn,'NEUTRALIZING_GAS');rng(0);call('AbilityAfterHit');assert get(actor+'MonAttackMod')==7
        # Unique species: effects trigger on both sides and respect one-use flags.
        for turn in (0, 1):
            actor = 'w' + ('Enemy' if turn else 'Player')
            target = 'w' + ('Player' if turn else 'Enemy')
            ap, tp = init(turn); aid(turn, 'HAPPY_RETURN'); word(ap+'HP', 80)
            call('AbilityDittoAfterTransform'); assert readword(ap+'HP') == 120
            call('AbilityDittoAfterTransform'); assert readword(ap+'HP') == 120
            ap, tp = init(turn); aid(turn, 'HAPPY_RETURN'); call('AbilityDittoAfterTransform')
            word(ap+'HP', 80); call('AbilityDittoAfterTransform'); assert readword(ap+'HP') == 120
            ap, tp = init(turn); aid(turn, 'CAREGIVER'); word(ap+'HP', 80)
            party = 'wEnemyMon' if turn else 'wPartyMon'
            put('wEnemyPartyCount' if turn else 'wPartyCount', 3)
            word(party+'2HP', 100); word(party+'2MaxHP', 160)
            word(party+'3HP', 0); word(party+'3MaxHP', 160)
            call('AbilityCaregiverAfterHealBell')
            assert (readword(ap+'HP'),readword(party+'2HP'),readword(party+'3HP')) == (100,120,0)
            call('AbilityCaregiverAfterHealBell'); assert readword(party+'2HP') == 120
            init(turn); aid(turn, 'DUELIST'); move(turn, 'KARATE_CHOP'); call('AbilityAfterHit')
            assert get(actor+'MonDefenseMod') == 8
            call('AbilityAfterHit'); assert get(actor+'MonDefenseMod') == 8
            init(turn); aid(1-turn, 'SHELL_REFLEX'); move(turn, 'TACKLE'); call('AbilityAfterHit')
            assert get(target+'MonSpeedMod') == 8
            call('AbilityAfterHit'); assert get(target+'MonSpeedMod') == 8
            init(turn); aid(turn, 'KINDLING'); move(turn, 'TACKLE'); put('wAbilityHit',8); call('AbilitySandAfterAction')
            move(turn, 'EMBER'); word('wDamage',100); call('AbilityAddedSpeciesDamage'); assert readword('wDamage') == 130
            call('AbilitySandAfterAction'); word('wDamage',100); call('AbilityAddedSpeciesDamage'); assert readword('wDamage') == 100
            for attack in ('HORN_ATTACK','PIERCE','HORN_DRILL'):
                for defense, expected in (('NORMAL',150),('ROCK',75),('GHOST',0)):
                    ap,tp=init(turn); aid(turn,'HORN_SPECIALIST'); move(turn,attack)
                    put(ap+'Type1',TYPES['FIGHTING']); put(ap+'Type2',TYPES['FIGHTING'])
                    put(tp+'Type1',TYPES[defense]); put(tp+'Type2',TYPES[defense]); word('wDamage',100)
                    call('AdjustDamageForMoveType'); assert readword('wDamage')==expected,(turn,attack,defense,readword('wDamage'))
            init(turn); aid(turn, 'BORROWED_STRENGTH'); move(turn, 'DUPLICATE'); call('AbilityBorrowedRecord')
            move(turn, 'TACKLE'); call('AbilityAfterHit'); assert get(actor+'NumAttacksLeft') == 2
            put(actor+'NumAttacksLeft', 1); word('wDamage', 100); call('AbilityParentalOverride'); assert readword('wDamage') == 20
            init(turn); aid(turn, 'BORROWED_STRENGTH'); move(turn, 'TACKLE'); call('AbilityAfterHit'); assert get(actor+'NumAttacksLeft') != 2
            for attack, roll, saves in (('TACKLE',39,True),('TACKLE',40,False),('GROWL',0,False),('BIDE',0,True)):
                init(turn); aid(turn,'EFFICIENT'); move(turn,attack); rng(roll); call('AbilityConservativeMaybe')
                assert bool(get('wParentalState') & 16) == saves,(turn,attack,roll)
            init(turn); aid(turn, 'TOXIC_PURSUIT'); move(turn, 'TACKLE'); put(tp+'Status',8); put('wAbilitySide',turn); call('AbilityPriorityOne'); assert game.register_file.A == 1
            move(turn, 'GROWL'); put('wAbilitySide',turn); call('AbilityPriorityOne'); assert game.register_file.A == 0, (turn,game.register_file.A,get('wAbilityCheckResult'))
            init(turn); aid(turn, 'ANCIENT_MALICE'); move(turn, 'TACKLE'); rng(0); call('AbilityAfterHit')
            assert get(target+'BattleStatus1') & (1 << 7)
        # All five evolution slots, including noncontiguous ability IDs.
        pools={'BULBASAUR':['POISON_LEAF','CHLOROPHYLL','OVERGROWTH','PHOTOSYNTHESIS','VINE_GUARD'],
               'CHARMANDER':['BLAZE','COMBUSTION','WILDFIRE','HOT_TEMPER','CONFIDENT'],
               'SQUIRTLE':['WATER_PRESSURE','SHELL_GUARD','ANCIENT','WATER_VEIL','SHELL_ARMOR'],
               'CATERPIE':['RUN_AWAY','REPULSIVE','SURVIVAL_INSTINCTS','QUICK_REFLEXES','SHIELD_DUST'],
               'METAPOD':['HARD_SHELL','FORTIFY','REGENERATION','QUICK_REFLEXES','BATTLE_ARMOR'],
               'BUTTERFREE':['COMPOUND_EYES','PSIONIC','DUST_CLOUD','QUICK_REFLEXES','WONDER_SKIN'],
               'WEEDLE':['POISON_POINT','REPULSIVE','VENOMOUS','PIERCING_STING','SHIELD_DUST'],
               'KAKUNA':['HARD_SHELL','FORTIFY','TOXIC_SHELL','PIERCING_STING','BATTLE_ARMOR'],
               'BEEDRILL':['RUTHLESS','FRENZY','VENOMOUS','PIERCING_STING','QUICK_REFLEXES'],
               'PIDGEY':['TAILWIND','PREDATOR','KEEN_EYE','PIERCING_BEAK','GALE_WINGS'],
               'RATTATA':['SCAVENGER','STRONG_JAW','CORNERED','HUSTLE','POISON_HEAL'],
               'SPEAROW':['RUTHLESS','SHORT_TEMPER','RELENTLESS','PIERCING_BEAK','SNIPER'],
               'EKANS':['INTIMIDATE','SHED_SKIN','VENOMOUS','PREDATOR','CORROSIVE_VENOM'],
               'PIKACHU':['STATIC','VOLTAGE','OVERCHARGE','QUICK_REFLEXES','QUICK_FEET'],
               'SANDSHREW':['ROLLING_DEFENSE','SAND_ARMOR','BURROWER','SHARP_CLAWS','SAND_VEIL'],
               'SANDSLASH':['SPINY_ARMOR','SAND_ARMOR','BURROWER','SHARP_CLAWS','SAND_VEIL'],
               'NIDORAN_F':['PHYSICAL_POISON_POINT','MEASURED','THICK_HIDE','PROTECTIVE_INSTINCT','IRON_WILL'],
               'NIDORAN_M':['PHYSICAL_POISON_POINT','PIERCING_HORN','SHEER_FORCE','BLOODLUST','RAMPAGE'],
               'CLEFAIRY':['LUCKY_STAR','MAGIC_GUARD','MOON_CHILD','UNPREDICTABLE','WONDER_SKIN'],
               'VULPIX':['AFTERMATH','FOXFIRE','NINE_LIVES','FOXS_CUNNING','ILLUSION'],
               'JIGGLYPUFF':['INFLATABLE','PERFORMER','RUBBER_SKIN','SOOTHING_VOICE','THICK_FAT'],
               'ZUBAT':['ECHOLOCATION','BLOODSUCKER','GALE_WINGS','INFILTRATOR','PREDATOR'],
               'ODDISH':['PERFUME','ABSORPTION','POLLEN','EFFECT_SPORE','PHOTOSYNTHESIS'],
               'GLOOM':['STENCH','ABSORPTION','POLLEN','EFFECT_SPORE','TOXIC_WASTE'],
               'PARAS':['EFFECT_SPORE','LEECHING','PARASITE','MYCELIUM','REGROWTH'],
               'PARASECT':['EFFECT_SPORE','LEECHING','PARASITE','MYCELIUM','DEATH_SPORE'],
               'VENONAT':['SHIELD_DUST','TOXIC_SCALES','TINTED_LENS','POISON_ABSORB','VENOMOUS'],
               'DIGLETT':['AMBUSH','SUBTERRANEAN','ELUSIVE','AFTERSHOCK','SAND_RUSH'],
               'MEOWTH':['OPPORTUNIST','GREEDY','RESOURCEFUL','QUICK_REFLEXES','TECHNICIAN'],
               'PSYDUCK':['HEADACHE','PSIONIC','DAMP','CONFOUNDING','UNSTABLE'],
               'GOLDUCK':['CLOUD_NINE','SWIFT_SWIM','DAMP','MIND_READER','WATER_VEIL'],
               'MANKEY':['DEFIANT','SHORT_TEMPER','SCRAPPY','UNSOPHISTICATED','BLOODLUST'],
               'GROWLITHE':['LOYALTY','MOMENTUM','STEADFAST','GROWL_INTIMIDATE','ELEGANT_MANE'],
               'ARCANINE':['LEGENDARY','MOMENTUM','STEADFAST','GROWL_INTIMIDATE','ELEGANT_MANE'],
               'POLIWAG':['HYPNOTIC','SLIPPERY','SWIFT_SWIM','HYDRATION','WATER_VEIL'],
               'POLIWRATH':['WRESTLER','SLIPPERY','SWIFT_SWIM','POWER_SWIM','IRON_FIST'],
               'ABRA':['RUN_AWAY','MENTAL_SHIELD','TELEPATHY','GENIUS','MAGIC_BOUNCE'],
               'KADABRA':['SPOON_BENDER','MAGIC_GUARD','MIND_READER','GENIUS','MAGIC_BOUNCE'],
               'MACHOP':['NO_GUARD','GUTS','IRON_GRIP','GRAPPLER','BODYBUILDER'],
               'MACHAMP':['NO_GUARD','GUTS','FOUR_ARMS','GRAPPLER','BODYBUILDER'],
               'BELLSPROUT':['ACIDIC','CARNIVOROUS','STICKY_TRAP','CHLOROPHYLL','DIGESTIVE_ACID'],
               'TENTACOOL':['CLEAR_BODY','LIQUID_OOZE','STINGING_SKIN','JELLY_BODY','VENOMOUS'],
               'GEODUDE':['LEVITATE','IMMUNITY','STURDY','ROLLOUT','HEAVYWEIGHT'],
               'GRAVELER':['DIGGER','IMMUNITY','STURDY','ROLLOUT','HEAVYWEIGHT'],
               'PONYTA':['FLAME_BODY','COMPETITIVE','BLAZING_TRAIL','WILD_CHARGE','STAMINA'],
               'SLOWPOKE':['SHELL_ARMOR','OBLIVIOUS','UNAWARE','PATIENT','SIMPLE'],
               'MAGNEMITE':['LEVITATE','BATTERY','OVERLOAD','CHAIN_REACTION','MAGNETIC_FIELD'],
               'FARFETCHD':['UNDERDOG','UNYIELDING','TASTY_LEEK','PRECISION','RAZOR_EDGE'],
               'DODUO':['TWIN_BEAKS','STAMPEDE','QUICK_FEET','BIRD_RELENTLESS','HEADSTRONG'],
               'DODRIO':['TRIPLE_THREAT','STAMPEDE','QUICK_FEET','BIRD_RELENTLESS','HEADSTRONG'],
               'SEEL':['BLUBBER','HYDRATION','REFRIGERATE','ICEBREAKER','SNOW_VEIL'],
               'GRIMER':['CONTAMINATION','GRIMER_TOXIC_WASTE','STICKY_BODY','LIQUID_OOZE','SOFT_BODY'],
               'SHELLDER':['SHELL_ARMOR','SKILL_LINK','SPIKED_SHELL','DEEPSEA_PEARL','LIQUIDATE'],
               'GASTLY':['LEVITATE','GAS_BODY','PRANKSTER','NOCTURNAL','MIND_GAMES'],
               'HAUNTER':['LEVITATE','CURSED_TOUCH','PRANKSTER','CURSED_BODY','MIND_GAMES'],
               'ONIX':['CRUSHING_WEIGHT','COLOSSAL_SIZE','ONIX_STURDY','EARTHSHAKER','EARTH_EATER'],
               'DROWZEE':['NIGHTMARE','SANDMAN','DEEP_SLEEP','DREAMCATCHER','MENTAL_SHIELD'],
               'KRABBY':['CRUSHING_CLAWS','SHELL_ARMOR','BRUTE_FORCE','WATER_PRESSURE','HYPER_CUTTER'],
               'VOLTORB':['HIGH_VOLTAGE','SHORT_CIRCUIT','VOLATILE','UNSTABLE','VOLTORB_CHAIN'],
               'EXEGGCUTE':['COLLECTIVE_MIND','EXECUTIONER','HARVEST','IMMUNITY','SOLAR_POWER'],
               'EXEGGUTOR':['COLLECTIVE_MIND','THICK_TRUNK','HARVEST','IMMUNITY','SOLAR_POWER'],
               'CUBONE':['LONELY','THICK_SKULL','ROCK_HEAD','UNDERDOG','BONE_BREAKER'],
               'MAROWAK':['VENGEFUL','THICK_SKULL','ROCK_HEAD','BONE_COLLECTOR','BONE_BREAKER'],
               'HITMONLEE':['RECKLESS','RESILIENCE','FOOTWORK','LONG_LEGS','LIMBER'],
               'HITMONCHAN':['IRON_FIST','SECOND_WIND','COMBOS','COUNTERPUNCH','GUARD_UP'],
               'LICKITUNG':['GLUTTONY','POISON_HEAL','THICK_TONGUE','SLOBBER','BOTTOMLESS_STOMACH'],
               'KOFFING':['LEVITATE','TOXIC_FUMES','GAS_LEAK','CHEMICAL_REACTION','NEUTRALIZING_GAS'],
               'RHYHORN':['CHARGE','ARMORED','SOLID_ROCK','ROCK_HEAD','HORN_BREAKER'],
               'CHANSEY':['NATURAL_CURE','SERENE_GRACE','TRIAGE','HEALER','LUCKY'],
               'TANGELA':['ENTANGLE','REGROWTH','VINE_GUARD','THICK_VINES','DAMP'],
               'KANGASKHAN':['PARENTAL_BOND','SCRAPPY','HEAVY_HITTER','EARLY_BIRD','MATERNAL_RAGE'],
               'HORSEA':['SNIPER','INK_CLOUD','WATER_JET','FOCUSED','TOXIC_SPINES'],
               'GOLDEEN':['ROYAL_HORN','SWIFT_SWIM','WATER_VEIL','HORN_BREAKER','LIGHTNING_ROD'],
               'STARYU':['REGENERATOR','COSMIC_CORE','ILLUMINATE','NATURAL_CURE','EQUALIZER'],
               'MR_MIME':['COPYCAT','PRANKSTER','MAGIC_BOUNCE','STRONGMAN','MIRROR_ARMOR'],
               'SCYTHER':['TECHNICIAN','SHARP_BLADES','VANGUARD','EXECUTIONER','DOUBLE_SCYTHES'],
               'JYNX':['DANCER','COLD_TOUCH','ENCHANTRESS','ICE_QUEEN','SNOW_VEIL'],
               'ELECTABUZZ':['POWER_SURGE','ENERGY_DRAIN','THUNDERSTRUCK','LIVE_WIRE','GALVANIZE'],
               'MAGMAR':['MAGMAR_FLAME_BODY','HOT_TEMPER','MAGMA_ARMOR','VITAL_HEAT','BURNING_RAGE'],
               'PINSIR':['MOXIE','HYPER_CUTTER','ARMOR_CRUSHER','CRUSHING_GRIP','HARD_SHELL'],
               'TAUROS':['STAMPEDE','RAMPAGE','UNSTOPPABLE','ANGER_POINT','SAP_SIPPER'],
               'MAGIKARP':['PATHETIC','SPLASHING','DETERMINATION','SWIFT_SWIM','DESPERATION'],
               'GYARADOS':['OVERWHELMING','GROWL_INTIMIDATE','WRATH','MOXIE','SAVAGE_JAWS'],
               'LAPRAS':['ANCIENT_SHELL','ICEBREAKER','SAP_SIPPER','GENTLE_GIANT','SHELL_ARMOR'],
               'DITTO':['PERFECT_COPY','UNSTABLE_DNA','SHAPESHIFTER','COPY_MASTER','SOFT_BODY'],
               'EEVEE':['VERSATILITY','ADAPTABLE','FLEXIBLE','QUICK_LEARNER','PROTEAN'],
               'VAPOREON':['LIQUID_BODY','WATER_VEIL','REGENERATION','WATER_ABSORB','DEEP_SEA_PRESSURE'],
               'JOLTEON':['GALVANIZE','QUICK_FEET','SPIKY_FUR','VOLT_ABSORB','HIGH_VOLTAGE'],
               'FLAREON':['HEAT_WAVE','MAGMA_COAT','COMBUSTION','FLUFFY','FLAME_BODY'],
               'PORYGON':['CONSERVATIVE','TRACE','ANTIVIRUS','OVERCLOCK','DOWNLOAD'],
               'OMANYTE':['ANCIENT_POWER','MINDS_EYE','PATIENT','CRUSHING_GRIP','SHELL_ARMOR'],
               'KABUTO':['KABUTO_EXECUTIONER','ANCIENT_POWER','BATTLE_ARMOR','LEECHING','SHARP_BLADES'],
               'AERODACTYL':['PREDATOR','ROCK_HEAD','RELENTLESS','SAVAGE_JAWS','TERRIFYING'],
               'SNORLAX':['HEAVY_SLEEPER','THICK_FAT','GLUTTONY','SLEEPWALKER','IMMUNITY'],
               'ARTICUNO':['ABSOLUTE_ZERO']*5,
               'ZAPDOS':['LIGHTNING_SPEED']*5,
               'MOLTRES':['INTENSE_FLAMES']*5,
               'DRATINI':['SHED_SKIN','MYSTIC_SCALES','SERPENT_GRACE','MARVEL_SCALE','WATER_VEIL'],
               'DRAGONITE':['MULTISCALE','MYSTIC_SCALES','INNER_FOCUS','MARVEL_SCALE','WATER_VEIL'],
               'MEWTWO':['DOMINANCE']*5,
               'MEW':['ANCESTOR']*5,
               'MAREANIE':['REGENERATOR','MERCILESS','CORROSIVE_VENOM','SNIPER','BARBED_SHELL'],
               'MILTANK':['THICK_FAT','SAP_SIPPER','ROLLOUT','SCRAPPY','SERENE_GRACE'],
               'UMBREON':['AFTERMATH','INFILTRATOR','PRESSURE','SYNCHRONIZE','SHADOW_TOUCH'],
               'GARMIC':['BLUFF','RUN_AWAY','SNOW_VEIL','PREPARED','HUGE_POWER'],
               'FANGRIR':['WOLF_TERRIFYING','BIRD_RELENTLESS','REFRIGERATE','PREPARED','MOLD_BREAKER'],
               'MAREEP':['CONTACT_STATIC','WOOL_COAT','SHED_WOOL','OVERCHARGE','CHARGE_UP'],
               'FLAAFFY':['CONTACT_STATIC','WOOL_COAT','SHED_WOOL','OVERCHARGE','CHARGE_UP'],
               'AMPHAROS':['CONTACT_STATIC','AMPHAROS_WOOL','SHED_WOOL','OVERCHARGE','CHARGE_UP'],
               'HOPPIP':['POLLEN','SHIELD_DUST','SPORE_SCATTER','RUN_AWAY','LIGHTWEIGHT'],
               'SKIPLOOM':['POLLEN','SHIELD_DUST','SPORE_SCATTER','RUN_AWAY','LIGHTWEIGHT'],
               'JUMPLUFF':['POLLEN','SHIELD_DUST','SPORE_SCATTER','RUN_AWAY','LIGHTWEIGHT'],
               'EMBEAR':['BEAR_RAGE','BEAR_BLAZE','BEAR_FLAME_BODY','FURNACE','HEAVY_SLEEPER'],
               'URSEAR':['BEAR_RAGE','BEAR_BLAZE','BEAR_FLAME_BODY','FURNACE','HEAVY_SLEEPER'],
               'VOLKUMA':['BEAR_RAGE','BEAR_BLAZE','BEAR_FLAME_BODY','FURNACE','HEAVY_SLEEPER'],
               'PHANPY':['STURDY','ROLLOUT','EARTHSHAKER','HEAVYWEIGHT','MOMENTUM'],
               'DONPHAN':['STURDY','ROLLOUT','EARTHSHAKER','HEAVYWEIGHT','MOMENTUM'],
               'TYKER':['STAMINA','THICK_FAT','STATIC','SCRAPPY','SAVAGE_JAWS'],
               'STRAIGAR':['STAMINA','THICK_FAT','STATIC','SCRAPPY','SAVAGE_JAWS'],
               'LARVITAR':['EARTH_EATER','BATTLE_ARMOR','AFTERSHOCK','SHORT_TEMPER','UNDERDOG'],
               'PUPITAR':['EARTH_EATER','SHELL_ARMOR','EARTHSHAKER','DEFIANT','CONTACT_SPIKED_SHELL'],
               'UNIQUE_BLASTOISE_UNIQUE':['WATER_PRESSURE']*5,
               'UNIQUE_IVYSAUR_ERIKA':['VINE_GUARD']*5,
               'SABLEYE':['PRANKSTER','MIRROR_ARMOR','TRICKSTER','CURSED_BODY','SHADOW_AMBUSH'],
               'BALTOY':['LEVITATE','CURSED_BODY','MINDS_EYE','IMMUNITY','CLAY_ARMOR'],
               'TYRANITAR':['EARTH_EATER','BATTLE_ARMOR','TECTONIC_WRATH','RAMPAGE','TYRANITAR_TERRIFYING'],
               'UNIQUE_KAKUNA_ROCK_TYPE':['CONTACT_SPIKED_SHELL','SHED_SKIN','HEAVYWEIGHT','ONIX_STURDY','ROCK_POISON_POINT'],
               'UNIQUE_GEODUDE_FIGHTING':['SHADOW_BOXING']*5,
               'UNIQUE_TENTACOOL_BIG':['GIGANTISM']*5,
               'UNIQUE_ONIX_BROCK':['INDOMITABLE']*5,
               'UNIQUE_NIDOKING_UNIQUE':['SINISTER']*5,
               'UNIQUE_GRIMER_POISON':['RECOVERY']*5,
               'UNIQUE_TANGELA_ERIKA':['SHARP_VINES']*5,
               'UNIQUE_VENUSAUR_ERIKA':['BIG_BLOOM']*5,
               'UNIQUE_RAICHU_UNIQUE':['DISCIPLINE']*5,
               'UNIQUE_BULBASAUR_UNIQUE':['BIG_BLOOM']*5,
               'UNIQUE_DITTO_HAPPY':['HAPPY_RETURN']*5,
               'UNIQUE_MAROWAK_UNIQUE':['DUELIST']*5,
               'UNIQUE_SQUIRTLE_UNIQUE':['SHELL_REFLEX']*5,
               'UNIQUE_NIDORANM_UNIQUE':['EFFICIENT']*5,
               'UNIQUE_CHARMANDER_UNIQUE':['KINDLING']*5,
               'UNIQUE_OMANYTE_UNIQUE':['ANCIENT_MALICE']*5,
               'UNIQUE_NIDOKING_UNIQUE2':['TOXIC_PURSUIT']*5,
               'UNIQUE_CHANSEY_UNIQUE':['CAREGIVER']*5,
               'DITTWO':['BORROWED_STRENGTH']*5,
               'UNIQUE_GOLDEEN_FIGHTING':['HORN_SPECIALIST']*5,
               }
        for stages,root in [(('IVYSAUR','VENUSAUR'),'BULBASAUR'),(('CHARMELEON','CHARIZARD'),'CHARMANDER'),(('WARTORTLE','BLASTOISE'),'SQUIRTLE'),(('PIDGEOTTO','PIDGEOT'),'PIDGEY'),(('RATICATE',),'RATTATA'),(('FEAROW',),'SPEAROW'),(('ARBOK',),'EKANS'),(('RAICHU',),'PIKACHU'),(('NIDORINA','NIDOQUEEN'),'NIDORAN_F'),(('NIDORINO','NIDOKING'),'NIDORAN_M'),(('CLEFABLE',),'CLEFAIRY'),(('NINETALES',),'VULPIX'),(('WIGGLYTUFF',),'JIGGLYPUFF'),(('GOLBAT','CROBAT'),'ZUBAT'),(('VILEPLUME',),'ODDISH'),(('VENOMOTH',),'VENONAT'),(('DUGTRIO',),'DIGLETT'),(('PERSIAN',),'MEOWTH'),(('PRIMEAPE',),'MANKEY'),(('POLIWHIRL',),'POLIWAG'),(('ALAKAZAM',),'KADABRA'),(('MACHOKE',),'MACHOP'),(('WEEPINBELL','VICTREEBEL'),'BELLSPROUT'),(('TENTACRUEL',),'TENTACOOL'),(('GOLEM',),'GRAVELER'),(('RAPIDASH',),'PONYTA'),(('SLOWBRO',),'SLOWPOKE'),(('MAGNETON',),'MAGNEMITE'),(('DEWGONG',),'SEEL'),(('MUK',),'GRIMER'),(('CLOYSTER',),'SHELLDER'),(('GENGAR',),'HAUNTER'),(('HYPNO',),'DROWZEE'),(('KINGLER',),'KRABBY'),(('ELECTRODE',),'VOLTORB'),(('WEEZING',),'KOFFING'),(('RHYDON',),'RHYHORN'),(('SEADRA',),'HORSEA'),(('SEAKING',),'GOLDEEN'),(('STARMIE',),'STARYU'),(('OMASTAR',),'OMANYTE'),(('KABUTOPS',),'KABUTO'),(('DRAGONAIR',),'DRATINI'),(('TOXAPEX',),'MAREANIE'),(('CLAYDOL',),'BALTOY')]:
            for s in stages:pools[s]=pools[root]
        for species,pool in pools.items():
            for slot,name in enumerate(pool,1):
                metadata('wPartyMon1',species,slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'))
                expected=ab[name] if name else 0;assert game.register_file.A==(255 if expected>=256 else expected),(species,slot,name,game.register_file.A);assert get('wAbilityResolvedExtended')==(expected-255 if expected>=256 else 0)
                assert get('wPartyMon1CatchRate')==17
                put('wEnemyMonSpecies2',ids[species]);put('wNatureEnemySlot',slot);game.memory[addr('wNatureIDs')+1]=17
                call('AbilityLoadEnemy');assert game.memory[addr('wActiveAbilities')+1]==(255 if expected>=256 else expected);assert game.memory[addr('wActiveAbilityExtended')+1]==(expected-255 if expected>=256 else 0)
        # Extended IDs retain the saved slot and resolve independently for both sides.
        metadata('wPartyMon1','TANGELA',4,17);put('wWhichPokemon',0);put('wBattleMonSpecies2',ids['TANGELA']);call('AbilityLoadPlayer')
        assert get('wActiveAbilities')==255 and get('wActiveAbilityExtended')==1 and get('wPartyMon1Type1')>>5==4
        call('AbilityGet',A=0);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        game.memory[addr('wActiveAbilities')+1]=255;game.memory[addr('wActiveAbilityExtended')+1]=255
        call('AbilityGet',A=1);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==255
        call('AbilityGet',A=0);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        aid(1,'NEUTRALIZING_GAS');word('wEnemyMonHP',160);call('AbilityGet',A=0);assert game.register_file.A==0 and get('wAbilityResolvedExtended')==0 and get('wActiveAbilityExtended')==1
        word('wEnemyMonHP',0);call('AbilityGet',A=0);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        init();aid(0,'THICK_VINES');aid(1,'PARASITE');move(0,'TACKLE');call('AbilityAfterHit');assert get('wActiveAbilities')==ab['PARASITE'];call('AbilityGet',A=0);assert game.register_file.A==ab['PARASITE'] and get('wAbilityResolvedExtended')==0
        # An extended ID keeps its distinct description in both UI paths.
        metadata('wPartyMon1','TANGELA',4,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);name='THICK VINES';expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected
        init();metadata('wPartyMon1','TANGELA',4,17);put('wWhichPokemon',0);put('wBattleMonSpecies2',ids['TANGELA']);call('LoadBattleMonFromParty');call('AbilityGet',A=0);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        call('AbilityDrawDescription',A=255);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected
        # Ability Capsule and reload use the same saved slot; no save-format migration.
        init();metadata('wPartyMon1','TANGELA',1,17);word('wNatureMonPtr',addr('wPartyMon1'));rng(3);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==4
        call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255 and get('wAbilityResolvedExtended')==1
        put('wWhichPokemon',0);put('wBattleMonSpecies2',ids['TANGELA']);call('AbilityLoadPlayer');assert get('wActiveAbilities')==255 and get('wActiveAbilityExtended')==1
        # The extension byte spans its full intended range without colliding with legacy IDs.
        bank,table=syms['AbilityExtendedPoolIds'];original=game.memory[bank,table+2];game.memory[bank,table+2]=255
        call('AbilityResolvePoolId',BC=(4<<8)|70);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==255
        game.memory[bank,table+2]=original
        assert addr('wActiveAbilityExtended')==0xdf52 and addr('wAbilityResolvedExtended')==0xdf54 and addr('wStack')==0xdfff
        # Existing pool 55 and its final slot are beyond byte 255.
        call('AbilityResolvePoolId',BC=(5<<8)|55);assert game.register_file.A==ab['MIND_GAMES'],(version,'extended pool')
        # Load a real party member and ensure entry occurs after stage reset.
        init();metadata('wPartyMon1','PIDGEY',1,0);put('wBattleMonSpecies2',ids['PIDGEY'])
        call('LoadBattleMonFromParty')
        assert get('wActiveAbilities')==ab['TAILWIND'] and get('wPlayerMonSpeedMod')==8,(get('wActiveAbilities'),get('wPlayerMonSpeedMod'))
        init();metadata('wPartyMon1','PIKACHU',5,0);put('wPartyMon1Status',64);put('wBattleMonSpecies2',ids['PIKACHU'])
        call('LoadBattleMonFromParty')
        assert get('wActiveAbilities')==ab['QUICK_FEET'] and get('wPlayerMonSpeedMod')==8 and readword('wBattleMonSpeed')==75
        init();put('wEnemyMonSpecies2',ids['PIDGEY']);put('wCurEnemyLVL',20);put('wIsInBattle',1)
        put('wNatureMode',2);put('wNatureEnemySlot',1);game.memory[addr('wNatureIDs')+1]=0
        game.memory[addr('wNatureStatSources')+1]=0;rng(0);call('LoadEnemyMonData')
        assert game.memory[addr('wActiveAbilities')+1]==ab['TAILWIND'] and get('wEnemyMonSpeedMod')==8
        # At battle start the enemy loads first; its effect waits for the player.
        init();aid(0,'INTIMIDATE');aid(1,'INTIMIDATE');put('wFirstMonsNotOutYet',1)
        put('wAbilitySide',1);call('AbilityEntrySpeed')
        assert get('wPlayerMonSpeedMod')==7 and get('wEnemyMonSpeedMod')==7
        put('wAbilitySide',0);call('AbilityEntrySpeed')
        assert get('wPlayerMonSpeedMod')==6 and get('wEnemyMonSpeedMod')==6
        # Wild foes load before StartBattle even sets the first-mon flag.
        init();aid(1,'INTIMIDATE');put('wBattleMonSpecies',0);put('wAbilitySide',1)
        call('AbilityEntrySpeed');assert get('wPlayerMonSpeedMod')==7 and not(game.memory[addr('wAbilityFlags')+6]&64)
        put('wBattleMonSpecies',ids['PIDGEY']);put('wFirstMonsNotOutYet',1);put('wAbilitySide',0);call('AbilityEntrySpeed')
        assert get('wPlayerMonSpeedMod')==6
        # Exercise the real wild-enemy then first-player load ordering.
        init();put('wBattleMonSpecies',0);put('wEnemyMonSpecies2',ids['EKANS']);put('wCurEnemyLVL',20)
        put('wIsInBattle',1);put('wEnemyMonPartyPos',255);put('wNatureMode',2);put('wNatureEnemySlot',1)
        game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0)
        call('LoadEnemyMonData');assert game.memory[addr('wActiveAbilities')+1]==ab['INTIMIDATE']
        assert not(game.memory[addr('wAbilityFlags')+6]&64)
        metadata('wPartyMon1','BULBASAUR',1,0);put('wBattleMonSpecies2',ids['BULBASAUR']);put('wFirstMonsNotOutYet',1)
        call('LoadBattleMonFromParty');assert get('wPlayerMonSpeedMod')==6
        for turn in (0,1):
            # Nidoran's Poison Point reacts to physical rather than contact moves.
            for attack,roll,sub,holder_hp,actor_type,want in [('TACKLE',0,0,160,'NORMAL',8),('EARTHQUAKE',49,0,160,'NORMAL',8),('TACKLE',50,0,160,'NORMAL',0),('EMBER',0,0,160,'NORMAL',0),('TACKLE',0,1,160,'NORMAL',0),('TACKLE',0,0,0,'NORMAL',8),('TACKLE',0,0,160,'POISON',0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'PHYSICAL_POISON_POINT');put('wCustomTargetHadSub',sub);word(tp+'HP',holder_hp)
                put(ap+'Type1',TYPES[actor_type]);put(ap+'Type2',TYPES[actor_type]);rng(roll);call('AbilityAfterHit')
                assert get(ap+'Status')==want,(turn,attack,roll,sub,holder_hp,actor_type,get(ap+'Status'))
            # Existing Weedle Poison Point retains its contact-only behavior.
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(1-turn,'POISON_POINT');rng(0);call('AbilityAfterHit');assert get(ap+'Status')==0
            # Damage reductions apply independently and stack, with a 1 HP floor.
            for actor,target,typ,damage,want in [('MEASURED',None,'NORMAL',100,80),('MEASURED',None,'FIRE',100,80),('MEASURED',None,'NORMAL',1,1),(None,'THICK_HIDE','NORMAL',100,85),(None,'THICK_HIDE','FIRE',100,100),('MEASURED','THICK_HIDE','NORMAL',100,68)]:
                init(turn);aid(turn,actor);aid(1-turn,target);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);word('wDamage',damage)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,actor,target,typ,damage,readword('wDamage'))
            init(turn);move(turn,'BIDE');aid(turn,'MEASURED');aid(1-turn,'THICK_HIDE');word('wDamage',20)
            call('AbilityFixedDamageModifiers');assert readword('wDamage')==13
            for actor,target,typ,damage,want in [('MEASURED',None,'NORMAL',100,80),(None,'THICK_HIDE','NORMAL',100,85),('MEASURED','THICK_HIDE','NORMAL',100,68),('MEASURED','THICK_HIDE','NORMAL',1,1),('MEASURED','THICK_HIDE','NORMAL',0,0),(None,'THICK_HIDE','FIRE',100,100)]:
                init(turn);aid(turn,actor);aid(1-turn,target);put('wUnusedC000',16);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);word('wDamage',damage)
                call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,actor,target,typ,damage,readword('wDamage'))
            # Protective Instinct is strict below half and once per Pokémon/battle.
            for hp,want in [(81,7),(80,7),(79,8),(0,7)]:
                ap,tp=init(turn);aid(turn,'PROTECTIVE_INSTINCT');word(ap+'HP',hp);call('AbilityLowHPBoth')
                mod='w'+('Enemy' if turn else 'Player')+'MonDefenseMod';assert get(mod)==want,(turn,hp,get(mod))
                call('AbilityLowHPBoth');put('wAbilitySide',turn);call('AbilityEntry');call('AbilityLowHPBoth');assert get(mod)==want
            # One RNG draw is reused; halving it doubles any secondary gate,
            # including guaranteeing an original 50% chance.
            for value in range(256):
                init(turn);aid(turn,'MEASURED');rng(value);call('MeasuredEffectRandom')
                assert game.register_file.A==value//2 and state['index']==1
            for value in (0,51,52,127,128,254,255):
                init(turn);rng(value);call('MeasuredEffectRandom');assert game.register_file.A==value
            init(turn);move(turn,'TACKLE');aid(turn,'MEASURED');accuracy='w'+('Enemy' if turn else 'Player')+'MoveAccuracy'
            before=get(accuracy);call('CalcHitChance');assert get(accuracy)==before
            # Custom attack secondary and utility status secondary hit exact boundaries.
            for attack,entry,roll,changed in [('CRUNCH','CustomAttackEffect',101,True),('CRUNCH','CustomAttackEffect',102,False),('SCALD','UtilityHitEffect',153,True),('SCALD','UtilityHitEffect',154,False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'MEASURED');rng(roll);call(entry)
                if attack=='CRUNCH':assert (get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==6)==changed,(turn,attack,roll)
                else:assert bool(get(tp+'Status')&16)==changed,(turn,attack,roll)
            ap,tp=init(turn);move(turn,'FLASH');aid(turn,'MEASURED');rng(255);call('CustomAttackEffect')
            assert get('w'+('Player' if turn else 'Enemy')+'MonAccuracyMod')==6
            ap,tp=init(turn);move(turn,'TRI_ATTACK');aid(turn,'MEASURED');rng(101,254);call('UtilityHitEffect')
            assert get(tp+'Status')==64 and state['index']==2 # the three-way selection is not modified
            # Test the actual legacy secondary-effect handlers at their boundaries.
            saved=[]
            for label in ('PlayBattleAnimation','PlayBattleAnimation2','UpdateLoweredStatDone'):
                bank,address=syms[label];saved.append((bank,address,game.memory[bank,address]));patch(label,[0xc9])
            for attack,entry,roll,changed in [('POISON_STING','PoisonEffect',103,True),('POISON_STING','PoisonEffect',104,False),('EMBER','FreezeBurnParalyzeEffect',51,True),('EMBER','FreezeBurnParalyzeEffect',52,False),('BITE','FlinchSideEffect',51,True),('BITE','FlinchSideEffect',52,False),('HORN_ATTACK','StatModifierDownEffect',169,True),('HORN_ATTACK','StatModifierDownEffect',170,False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'MEASURED');rng(roll);call(entry)
                if attack=='POISON_STING':actual=bool(get(tp+'Status')&8)
                elif attack=='EMBER':actual=bool(get(tp+'Status')&16)
                elif attack=='BITE':actual=bool(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&8)
                else:actual=get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==6
                assert actual==changed,(turn,attack,roll,actual)
            for bank,address,value in saved:game.memory[bank,address]=value
            # Normal and Ground triggers require an executed move and fire once.
            for name,attack,stat in [('ROLLING_DEFENSE','GROWL','Defense'),('SAND_VEIL','EARTHQUAKE','Evasion')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,name);mod='w'+('Enemy' if turn else 'Player')+'Mon'+stat+'Mod'
                call('AbilityAfterAction');assert get(mod)==7
                call('AbilityAttempt');put('wMoveMissed',1);call('AbilityAfterAction');assert get(mod)==8
                call('AbilityAfterAction');put('wAbilitySide',turn);call('AbilityEntry');call('AbilityAfterAction');assert get(mod)==8
            for name,attack,stat in [('ROLLING_DEFENSE','EARTHQUAKE','Defense'),('SAND_VEIL','TACKLE','Evasion')]:
                init(turn);move(turn,attack);aid(turn,name);call('AbilityAttempt');call('AbilityAfterAction')
                assert get('w'+('Enemy' if turn else 'Player')+'Mon'+stat+'Mod')==7
            # Burrower heals living users for 1/8, capped, only on Ground moves.
            for attack,hp,used,want in [('EARTHQUAKE',80,True,100),('EARTHQUAKE',150,True,160),('EARTHQUAKE',0,True,0),('EARTHQUAKE',80,False,80),('TACKLE',80,True,80)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BURROWER');word(ap+'HP',hp)
                if used:call('AbilityAttempt')
                call('AbilityAfterAction');assert readword(ap+'HP')==want,(turn,attack,hp,used,readword(ap+'HP'))
                if used and hp and attack=='EARTHQUAKE':
                    party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==want
            init(turn);aid(turn,'PERFUME');put('wAbilitySide',turn);call('AbilityEntrySpeed')
            assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8
            for targethp,targetstatus,hp,want in [(160,8,80,90),(160,0,80,80),(0,8,80,80),(160,8,0,0),(160,8,155,160)]:
                ap,tp=init(turn);aid(turn,'TOXIC_WASTE');word(ap+'HP',hp);word(tp+'HP',targethp);put(tp+'Status',targetstatus);put('wResidualRoundDone',0)
                call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,targethp,targetstatus,hp,readword(ap+'HP'))
            for attack,attacker_status,want in [('TACKLE',8,75),('TACKLE',0,100),('EMBER',8,75)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STENCH');put(ap+'Status',attacker_status);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,attack,attacker_status,readword('wDamage'))
            ap,tp=init(turn);move(turn,'SEISMIC_TOSS');aid(1-turn,'STENCH');put(ap+'Status',8);put('wUnusedC000',16);word('wDamage',100)
            call('AbilityFixedDamageModifiers');assert readword('wDamage')==75
            for choice,status in [(0,8),(1,64),(2,2)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'EFFECT_SPORE');rng(0,choice,2);call('AbilityAfterHit')
                assert get(ap+'Status')==status,(turn,choice,get(ap+'Status'))
                party='wEnemyMon1' if turn else 'wPartyMon1';assert get(party+'Status')==status
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(1-turn,'EFFECT_SPORE');rng(0,0);call('AbilityAfterHit');assert get(ap+'Status')==8
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'EFFECT_SPORE');rng(0,3,2,1,7);call('AbilityAfterHit');assert get(ap+'Status')==7
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(1-turn,'EFFECT_SPORE')
            actorname='Enemy' if turn else 'Player';put('w'+actorname+'BattleStatus1',4);put('w'+actorname+'NumAttacksLeft',3);rng(0,2,2)
            call('AbilityAfterHit');assert get(ap+'Status')==2 and get('w'+actorname+'NumAttacksLeft')==1
            for attack,sub,actorhp,oldstatus in [('EMBER',0,160,0),('TACKLE',1,160,0),('TACKLE',0,0,0),('TACKLE',0,160,16)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'EFFECT_SPORE');put('wCustomTargetHadSub',sub);word(ap+'HP',actorhp);put(ap+'Status',oldstatus);rng(0,0,2)
                call('AbilityAfterHit');assert get(ap+'Status')==oldstatus,(turn,attack,sub,actorhp,get(ap+'Status'))
            for choice,immune_type in [(0,'POISON'),(1,'ELECTRIC')]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'EFFECT_SPORE');put(ap+'Type1',TYPES[immune_type]);rng(0,choice,2)
                call('AbilityAfterHit');assert get(ap+'Status')==0,(turn,choice,immune_type)
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'EFFECT_SPORE');success=0
            for value in range(200):
                put(ap+'Status',0);put('wAbilityHit',0);word('wDamage',40);rng(value,0,2);call('AbilityAfterHit');success+=bool(get(ap+'Status'))
            assert success==40,(turn,success)
            for hp,want in [(0,0),(1,11),(80,90),(159,160),(160,160)]:
                ap,tp=init(turn);aid(turn,'REGROWTH');word(ap+'HP',hp);put('wResidualRoundDone',0)
                call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,hp,readword(ap+'HP'))
            for attack,damage,hp,want in [('TACKLE',40,80,84),('EARTHQUAKE',5,80,81),('EMBER',40,80,80),('TACKLE',40,159,160),('TACKLE',40,0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'LEECHING');word(ap+'HP',hp);word('wDamage',damage)
                call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,attack,damage,hp,readword(ap+'HP'))
            for damage,subhp,want in [(80,25,82),(8,25,81),(300,25,82)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'LEECHING');word(ap+'HP',80);put('wCustomTargetHadSub',1)
                put('w'+('Player' if turn else 'Enemy')+'SubstituteHP',subhp);call('AbilityCaptureRampageSubHP');word('wDamage',damage)
                call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,damage,subhp,readword(ap+'HP'))
            for attack,sub,should in [('TACKLE',0,True),('WATERFALL',0,True),('EARTHQUAKE',0,False),('TACKLE',1,False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BLAZE');aid(1-turn,'PARASITE');put('wCustomTargetHadSub',sub)
                before=bytes(game.memory[addr('wPartyMon1'):addr('wPartyMon1')+44]);call('AbilityAfterHit')
                assert game.memory[addr('wActiveAbilities')+turn]==ab['PARASITE' if should else 'BLAZE'],(turn,attack,sub)
                assert bytes(game.memory[addr('wPartyMon1'):addr('wPartyMon1')+44])==before
            # Infection is temporary: reloading the original party slot restores it.
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'PARASITE')
            if turn:
                put('wEnemyMonSpecies2',ids['CHARMANDER']);put('wNatureEnemySlot',1);call('AbilityLoadEnemy')
            else:
                metadata('wPartyMon1','CHARMANDER',1);put('wWhichPokemon',0);call('AbilityLoadPlayer')
            assert game.memory[addr('wActiveAbilities')+turn]==ab['BLAZE']
            call('AbilityAfterHit');assert game.memory[addr('wActiveAbilities')+turn]==ab['PARASITE']
            call('AbilityLoadEnemy' if turn else 'AbilityLoadPlayer');assert game.memory[addr('wActiveAbilities')+turn]==ab['BLAZE']
            ap,tp=init(turn);move(turn,'SING');aid(turn,'MYCELIUM');put('w'+('Player' if turn else 'Enemy')+'BattleStatus1',64)
            call('MoveHitTest');assert get('wMoveMissed')==1
            for targethp,targetstatus,hp,want in [(160,8,80,100),(160,0,80,80),(0,8,80,80),(160,8,0,0),(160,8,1,21),(160,8,155,160)]:
                ap,tp=init(turn);aid(turn,'POISON_ABSORB');word(ap+'HP',hp);word(tp+'HP',targethp);put(tp+'Status',targetstatus);put('wResidualRoundDone',0)
                call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,targethp,targetstatus,hp,readword(ap+'HP'))
                if hp and targethp and targetstatus:
                    party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==want
            for multiplier,want in [(0,100),(2,200),(5,200),(10,100),(20,100),(40,100),(130,200),(133,200),(138,100)]:
                init(turn);move(turn,'TACKLE');aid(turn,'TINTED_LENS');word('wDamage',100);put('wDamageMultipliers',multiplier)
                call('AbilityDamageBoost');assert readword('wDamage')==want and get('wDamageMultipliers')==multiplier,(turn,multiplier,readword('wDamage'))
            init(turn);aid(turn,'TINTED_LENS');put('wDamageMultipliers',5);word('wDamage',0);call('AbilityDamageBoost');assert readword('wDamage')==0
            for actor,target,status,want in [('VENOMOUS',None,8,125),('VENOMOUS',None,0,100),('VENOMOUS','THICK_HIDE',8,106)]:
                ap,tp=init(turn);move(turn,'SEISMIC_TOSS');aid(turn,actor);aid(1-turn,target);put(tp+'Status',status);put('wUnusedC000',16);word('wDamage',100)
                call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,actor,target,status,readword('wDamage'))
            for attack,sub,targethp,oldstatus,targetability in [('EMBER',0,160,0,None),('TACKLE',1,160,0,None),('TACKLE',0,0,0,None),('TACKLE',0,160,16,None),('TACKLE',0,160,0,'SHIELD_DUST')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'TOXIC_SCALES');aid(1-turn,targetability);put('wCustomTargetHadSub',sub);word(tp+'HP',targethp);put(tp+'Status',oldstatus);rng(0)
                call('AbilityAfterHit');assert get(tp+'Status')==oldstatus,(turn,attack,sub,targethp,oldstatus,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'TOXIC_SCALES');rng(0);call('AbilityAfterHit');assert get(tp+'Status')==8
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'TOXIC_SCALES');put(tp+'Type1',TYPES['POISON']);rng(0);call('AbilityAfterHit');assert get(tp+'Status')==0
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(turn,'TOXIC_SCALES');rng(100,0)
            call('AbilityAfterHit');assert get(tp+'Status')==0
            call('AbilityAfterHit');assert get(tp+'Status')==8
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'TOXIC_SCALES');success=0
            for value in range(200):
                put(tp+'Status',0);put('wAbilityHit',0);word('wDamage',40);rng(value);call('AbilityAfterHit');success+=bool(get(tp+'Status'))
            assert success==60,(turn,success)
            # A status move does not spend Ambush; all hits of the first attack benefit.
            ap,tp=init(turn);aid(turn,'AMBUSH');move(turn,'GROWL');call('AbilityAttempt')
            call('AbilityBeforeAction');move(turn,'TACKLE');call('AbilityAttempt');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==125
            word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==125
            call('AbilityBeforeAction');move(turn,'TACKLE');call('AbilityAttempt');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==100
            # Metronome cannot revive a spent Ambush; switching in resets it.
            call('AbilityBeforeAction');move(turn,'METRONOME');call('AbilityAttempt');move(turn,'TACKLE');call('AbilityAttempt');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==100
            put('wAbilitySide',turn);call('AbilityEntry');call('AbilityBeforeAction');move(turn,'SEISMIC_TOSS');call('AbilityAttempt');put('wUnusedC000',16);word('wDamage',100)
            call('AbilityFixedDamageModifiers');assert readword('wDamage')==125
            ap,tp=init(turn);aid(turn,'AMBUSH');move(turn,'BIDE');put('w'+('Enemy' if turn else 'Player')+'MovePower',1);put('wAbilityHit',32);word('wDamage',40)
            call('AbilityFixedDamageModifiers');assert readword('wDamage')==50 and get('wAbilityHit')&8
            for multiplier,damage,want in [(0,100,100),(5,100,100),(10,100,100),(20,100,75),(40,100,75),(148,100,75),(20,1,1)]:
                init(turn);aid(1-turn,'SUBTERRANEAN');put('wDamageMultipliers',multiplier);word('wDamage',damage)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,multiplier,damage,readword('wDamage'))
            # Elusive persists through status moves, and expires after a missed attack.
            ap,tp=init(turn);aid(1-turn,'ELUSIVE');put('wAbilitySide',1-turn);call('AbilityEntry');call('AbilityEntrySpeed')
            mod='w'+('Player' if turn else 'Enemy')+'MonEvasionMod';assert get(mod)==8
            move(turn,'GROWL');call('AbilityAttempt');call('AbilityAfterAction');assert get(mod)==8
            call('AbilityBeforeAction');move(turn,'TACKLE');call('AbilityAttempt');put('wMoveMissed',1);word('wDamage',0);call('AbilityAfterAction');assert get(mod)==7
            call('AbilityAfterAction');assert get(mod)==7
            put('wAbilitySide',1-turn);call('AbilityEntry');call('AbilityEntrySpeed');assert get(mod)==8
            # Starting to store Bide is not an incoming attack, even with stale damage.
            call('AbilityBeforeAction');move(turn,'BIDE');call('AbilityAttempt');put('w'+('Enemy' if turn else 'Player')+'BattleStatus1',1);word('wDamage',40);call('AbilityAfterAction');assert get(mod)==8
            for attack,sub,targethp,oldstatus,targetability in [('TACKLE',0,160,0,None),('EARTHQUAKE',1,160,0,None),('EARTHQUAKE',0,0,0,None),('EARTHQUAKE',0,160,8,None),('EARTHQUAKE',0,160,0,'SHIELD_DUST')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'AFTERSHOCK');aid(1-turn,targetability);put('wCustomTargetHadSub',sub);word(tp+'HP',targethp);put(tp+'Status',oldstatus);rng(0)
                call('AbilityAfterHit');assert get(tp+'Status')==oldstatus,(turn,attack,sub,targethp,oldstatus,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'AFTERSHOCK');put(tp+'Type1',TYPES['ELECTRIC']);rng(0);call('AbilityAfterHit');assert get(tp+'Status')==0
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'AFTERSHOCK');success=0
            for value in range(200):
                put(tp+'Status',0);put('wAbilityHit',0);word('wDamage',40);rng(value);call('AbilityAfterHit');success+=bool(get(tp+'Status'))
            assert success==40,(turn,success)
            for attack,want in [('EARTHQUAKE',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'SAND_RUSH');call('AbilityAttempt');put('wMoveMissed',1);call('AbilityAfterAction')
                mod='w'+('Enemy' if turn else 'Player')+'MonSpeedMod';assert get(mod)==want
                call('AbilityAfterAction');put('wAbilitySide',turn);call('AbilityEntry');call('AbilityAfterAction');assert get(mod)==want
            for index in range(6):
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'OPPORTUNIST');game.memory[addr('w'+('Player' if turn else 'Enemy')+'MonStatMods')+index]=6;word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==120,(turn,index,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'OPPORTUNIST');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==100
            ap,tp=init(turn);move(turn,'SEISMIC_TOSS');aid(turn,'OPPORTUNIST');game.memory[addr('w'+('Player' if turn else 'Enemy')+'MonStatMods')]=6;put('wUnusedC000',16);word('wDamage',100)
            call('AbilityFixedDamageModifiers');assert readword('wDamage')==120
            for attack,want in [('TACKLE',150),('MEGA_DRAIN',150),('EARTHQUAKE',100),('GROWL',100)]:
                init(turn);move(turn,attack);aid(turn,'TECHNICIAN');word('wDamage',100);call('AbilityDamageBoost')
                assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            # Sound heals after an executed move, including misses, but not before use.
            for attack,hp,used,want in [('SING',80,True,100),('SNARL',80,True,100),('HEAL_BELL',150,True,160),('SING',0,True,0),('SING',80,False,80),('TACKLE',80,True,80)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SOOTHING_VOICE');word(ap+'HP',hp)
                if used:call('AbilityAttempt')
                put('wMoveMissed',1);call('AbilitySoothingVoice');assert readword(ap+'HP')==want,(turn,attack,hp,readword(ap+'HP'))
            # Spiny Armor damages every physical hit, including ranged and KO hits.
            for attack,sub,holder_hp,actor_hp,maxhp,want in [('TACKLE',0,160,80,160,70),('EARTHQUAKE',0,160,80,160,70),('EMBER',0,160,80,160,80),('TACKLE',1,160,80,160,80),('TACKLE',0,0,80,160,70),('TACKLE',0,160,5,160,0),('TACKLE',0,160,5,10,4)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'SPINY_ARMOR');word(ap+'HP',actor_hp);word(ap+'MaxHP',maxhp);word(tp+'HP',holder_hp);put('wCustomTargetHadSub',sub)
                before=readword('wDamage');call('AbilityAfterHit');assert readword(ap+'HP')==want and readword('wDamage')==before,(turn,attack,sub,holder_hp,actor_hp,maxhp,readword(ap+'HP'))
                if want!=actor_hp:
                    party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==want
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'SPINY_ARMOR');word(ap+'HP',80)
            call('AbilityAfterHit');call('AbilityAfterHit');assert readword(ap+'HP')==60
            # Static responds to physical attacks, not just contact, and rolls once.
            for attack,roll,sub,holder_hp,actor_type,want in [
                ('TACKLE',0,0,160,'NORMAL',64),('EARTHQUAKE',39,0,160,'NORMAL',64),
                ('TACKLE',40,0,160,'NORMAL',0),('EMBER',0,0,160,'NORMAL',0),
                ('TACKLE',0,1,160,'NORMAL',0),('TACKLE',0,0,0,'NORMAL',64),
                ('TACKLE',0,0,160,'ELECTRIC',0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STATIC');put('wCustomTargetHadSub',sub);word(tp+'HP',holder_hp)
                put(ap+'Type1',TYPES[actor_type]);put(ap+'Type2',TYPES[actor_type]);rng(roll);call('AbilityAfterHit')
                assert get(ap+'Status')==want,(turn,attack,roll,sub,holder_hp,actor_type,get(ap+'Status'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'STATIC');rng(199,0)
            call('AbilityAfterHit');call('AbilityAfterHit');assert get(ap+'Status')==0 and state['index']==1
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'STATIC');put(ap+'Status',8);rng(0)
            call('AbilityAfterHit');assert get(ap+'Status')==8
            # Overcharge requires a critical hit, triggers on a Substitute, and persists across entry.
            for crit,damage,sub,want in [(1,40,0,8),(1,40,1,8),(0,40,0,7),(2,40,0,7),(1,0,0,7)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'OVERCHARGE');put('wCriticalHitOrOHKO',crit);put('wCustomTargetHadSub',sub);word('wDamage',damage)
                call('AbilityAfterHit');mod='w'+('Enemy' if turn else 'Player')+'MonSpecialMod';assert get(mod)==want,(turn,crit,damage,sub)
                if want==8:
                    call('AbilityAfterHit');put('wAbilitySide',turn);call('AbilityEntry');call('AbilityAfterHit');assert get(mod)==8
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'OVERCHARGE');put('wCriticalHitOrOHKO',1);word(tp+'HP',0)
            call('AbilityAfterHit');assert get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==8
            # Quick Feet raises Speed once per status episode and reapplies on entry.
            for status in (1,8,16,32,64):
                ap,tp=init(turn);aid(turn,'QUICK_FEET');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityEntrySpeed')
                mod='w'+('Enemy' if turn else 'Player')+'MonSpeedMod';assert get(mod)==8,(turn,status)
                call('AbilityQuickFeetBoth');assert get(mod)==8
                put(ap+'Status',0);call('AbilityQuickFeetBoth');put(ap+'Status',status);call('AbilityQuickFeetBoth');assert get(mod)==9
                put(mod,7);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(mod)==8
            ap,tp=init(turn);aid(turn,'QUICK_FEET');put(ap+'Status',8);call('AbilityAfterAction')
            assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8
            # A normal move inflicts paralysis; Quick Feet applies its stage
            # afterwards while retaining this game's paralysis Speed penalty.
            ap,tp=init(turn);aid(1-turn,'QUICK_FEET');put('wCustomSide',1-turn);put('wCustomDelta',64)
            call('UtilityInflictStatus');assert get(tp+'Status')==64 and readword(tp+'Speed')==50
            call('AbilityAfterAction');assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==8 and readword(tp+'Speed')==75
            # Static on a defender can activate the attacker's Quick Feet.
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'QUICK_FEET');aid(1-turn,'STATIC');rng(0)
            call('AbilityAfterHit');assert get(ap+'Status')==64
            call('AbilityAfterAction');assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8 and readword(ap+'Speed')==75
            # Intimidate fires once per holder and does not stack on a target.
            ap,tp=init(turn);aid(turn,'INTIMIDATE');put('wAbilitySide',turn);call('AbilityEntrySpeed')
            mod='w'+('Player' if turn else 'Enemy')+'MonSpeedMod';assert get(mod)==6
            put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(mod)==6
            put('wEnemyMonPartyPos' if turn else 'wPlayerMonNumber',1);put('wAbilitySide',turn)
            call('AbilityEntrySpeed');assert get(mod)==6
            # Shed Skin uses exact 30% rolls, clears major status/Toxic and syncs party.
            for status,roll,cured in [(8,0,True),(8,59,True),(8,60,False),(16,0,True),(32,0,True),(64,0,True),(1,0,True)]:
                ap,tp=init(turn);aid(turn,'SHED_SKIN');put(ap+'Status',status)
                party='wEnemyMon1' if turn else 'wPartyMon1';put(party+'Status',status)
                battle3='w'+('Enemy' if turn else 'Player')+'BattleStatus3';counter='w'+('Enemy' if turn else 'Player')+'ToxicCounter'
                put(battle3,1);put(counter,3);put('wAbilitySide',turn);rng(roll);call('AbilityShedSkin')
                assert get(ap+'Status')==(0 if cured else status),(turn,status,roll)
                assert get(party+'Status')==(0 if cured else status)
                assert bool(get(battle3)&1)!=cured and get(counter)==(0 if cured else 3)
            ap,tp=init(turn);aid(turn,'SHED_SKIN');put(ap+'Status',8);word(ap+'HP',0);put('wAbilitySide',turn);rng(0);call('AbilityShedSkin');assert get(ap+'Status')==8
            for status,stat in [(16,'Attack'),(64,'Speed'),(8,'Special')]:
                ap,tp=init(turn);aid(turn,'SHED_SKIN');put(ap+'Status',status);word(ap+stat,50)
                put('wAbilitySide',turn);rng(0);call('AbilityShedSkin');assert readword(ap+stat)==100,(turn,status,stat,readword(ap+stat))
            ap,tp=init(turn);aid(turn,'SHED_SKIN');put(ap+'Status',8);rng(0);call('AbilityEndRound');assert get(ap+'Status')==0
            ap,tp=init(turn);aid(turn,'SHED_SKIN');put(ap+'Status',8);put('wResidualRoundDone',1);rng(0);call('AbilityEndRound');assert get(ap+'Status')==8
            # Corrosive Venom changes only Poison vs Rock, including AI scoring.
            for attack,t1,t2,enabled,want in [('POISON','ROCK','ROCK',True,20),('POISON','ROCK','GROUND',True,10),('POISON','ROCK','GRASS',True,40),('POISON','POISON','ROCK',True,10),('POISON','ROCK','ROCK',False,5),('FIRE','ROCK','ROCK',True,5)]:
                ap,tp=init(turn);aid(turn,'CORROSIVE_VENOM' if enabled else None);put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2])
                put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType')
                assert readword('wDamage')==want*10 and get('wDamageMultipliers')==want,(turn,attack,t1,t2,enabled,readword('wDamage'),get('wDamageMultipliers'))
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,attack,t1,t2,enabled,get('wTypeEffectiveness'))
            ap,tp=init(turn);aid(turn,'CORROSIVE_VENOM');put(ap+'Type1',TYPES['POISON']);put(ap+'Type2',TYPES['POISON'])
            put(tp+'Type1',TYPES['ROCK']);put(tp+'Type2',TYPES['ROCK']);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES['POISON'])
            word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==300 and get('wDamageMultipliers')==0x94
            # Scrappy removes only Ghost immunity; retain the other type's multiplier and AI assessment.
            for attack,t1,t2,enabled,want in [('NORMAL','GHOST','GHOST',True,10),('FIGHTING','GHOST','GHOST',True,10),('NORMAL','GHOST','ROCK',True,5),('FIGHTING','GHOST','ROCK',True,20),('NORMAL','GHOST','GHOST',False,0),('FIGHTING','GHOST','GHOST',False,0),('NORMAL','ROCK','ROCK',True,5)]:
                ap,tp=init(turn);put(ap+'Type1',TYPES['FIRE']);put(ap+'Type2',TYPES['FIRE']);aid(turn,'SCRAPPY' if enabled else None);put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[attack]);word('wDamage',100)
                call('AdjustDamageForMoveType');assert readword('wDamage')==want*10 and get('wDamageMultipliers')==want,(turn,attack,t1,t2,enabled,readword('wDamage'),get('wDamageMultipliers'))
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,'scrappy AI',attack,t1,t2,want,get('wTypeEffectiveness'))
            # Defiant suppresses only the stat penalties, not the conditions.
            for status,stat,routine in [(16,'Attack','StatusHalveAttackDueToBurn'),(64,'Speed','HalveSpeedDueToParalysis'),(8,'Special','PoisonSpecialPenalty')]:
                for active in (False,True):
                    ap,tp=init(turn);aid(1-turn,'DEFIANT' if active else None);put(tp+'Status',status);word(tp+stat,100);call(routine)
                    assert readword(tp+stat)==(100 if active else 25 if status==8 else 50),(turn,status,active,readword(tp+stat))
                    assert get(tp+'Status')==status
            # The base move table, not its current accuracy, controls the bonus.
            for attack,want in [('POUND',125),('TACKLE',100),('FIRE_BLAST',100)]:
                init(turn);move(turn,attack);aid(turn,'UNSOPHISTICATED');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            for attack,want in [('POUND',230),('TACKLE',242),('FIRE_BLAST',229)]:
                init(turn);move(turn,attack);aid(turn,'UNSOPHISTICATED');call('AbilityHustleAccuracy');assert get('w'+('Enemy' if turn else 'Player')+'MoveAccuracy')==want,(turn,attack)
            init(turn);move(turn,'SEISMIC_TOSS');aid(turn,'UNSOPHISTICATED');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==125
            # Short Temper responds to misses, including status moves, but not immunities.
            for attack,miss,multiplier,hp,want in [('TACKLE',1,10,160,8),('GROWL',1,10,160,8),('TACKLE',0,10,160,7),('TACKLE',1,0,160,7),('TACKLE',1,10,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SHORT_TEMPER');put('wMoveMissed',miss);put('wDamageMultipliers',multiplier);word(ap+'HP',hp)
                call('AbilityAfterAction');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==want,(turn,attack,miss,multiplier,hp)
            init(turn);move(turn,'TACKLE');aid(turn,'SHORT_TEMPER');put('wMoveMissed',1)
            call('AbilityAfterAction');call('AbilityAfterAction')
            assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==9
            # Relentless grows once per successful strike, including Substitute,
            # caps at 30%, and clears on status moves or either side switching.
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'RELENTLESS')
            for hit,expected in enumerate((100,110,120,130,130)):
                word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==expected,(turn,hit,readword('wDamage'))
                put('wCustomTargetHadSub',int(hit==1));call('AbilityAfterHit')
            move(turn,'GROWL');call('AbilityAttempt');move(turn,'TACKLE');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==100
            call('AbilityAfterHit');put('wAbilitySide',1-turn);call('AbilityEntry');word('wDamage',100);call('AbilityDamageBoost');assert readword('wDamage')==100
            # Tailwind applies after stat setup; other species are unaffected.
            init(turn);aid(turn,'TAILWIND');put('wAbilitySide',turn);call('AbilityEntrySpeed')
            assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8
            init(turn);put('wAbilitySide',turn);call('AbilityEntrySpeed')
            assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==7
            # Full-HP Flying moves gain priority; status moves count too.
            for attack,hp,want in [('WING_ATTACK',160,True),('WHIRLWIND',160,True),('WING_ATTACK',159,False),('TACKLE',160,False)]:
                ap,tp=init(turn);move(turn,attack);move(1-turn,'TACKLE');aid(turn,'GALE_WINGS');word(ap+'HP',hp)
                put('wAbilitySide',turn);call('AbilityPriorityOne')
                assert bool(game.register_file.A)==want,(turn,attack,hp,game.register_file.A)
            # Apply the defense reduction before Gen 1 stat scaling.
            for typ,defense,want in [('FLYING',100,75),('FLYING',3,3),('NORMAL',100,100)]:
                init(turn);aid(turn,'PIERCING_BEAK');put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ])
                call('AdjustPiercingBeakDefense',BC=defense)
                got=game.register_file.B*256+game.register_file.C
                assert got==want,(turn,typ,defense,got)
            for typ,defense,want in [('NORMAL',100,80),('NORMAL',99,80),('NORMAL',3,3),('FIRE',100,100)]:
                init(turn);aid(turn,'PIERCING_HORN');put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ])
                call('AdjustPiercingBeakDefense',BC=defense)
                assert game.register_file.B*256+game.register_file.C==want,(turn,typ,defense,game.register_file.B,game.register_file.C)
            for attack in ('TACKLE','EARTHQUAKE'):
                init(turn);move(turn,attack);aid(turn,'PIERCING_HORN')
                call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack')
                assert game.memory[0xff98]==80,(turn,attack,game.memory[0xff98])
            for ability_name,attack,hp,want in [('BLOODLUST','TACKLE',79,125),('BLOODLUST','TACKLE',80,100),('BLOODLUST','EMBER',79,100),('RAMPAGE','TACKLE',160,125),('RAMPAGE','EMBER',160,100),('SHEER_FORCE','SLUDGE',160,120),('SHEER_FORCE','TWINEEDLE',160,120),('SHEER_FORCE','TACKLE',160,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,ability_name);word(tp+'HP',hp);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,ability_name,attack,hp,readword('wDamage'))
            for roll,want in [(0,150),(19,150),(20,100),(199,100)]:
                init(turn);move(turn,'TACKLE');aid(turn,'LUCKY_STAR');word('wDamage',100);rng(roll)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,roll,readword('wDamage'))
            init(turn);move(turn,'METRONOME');aid(turn,'UNPREDICTABLE');call('AbilityAttempt');move(turn,'TACKLE');word('wDamage',100)
            call('AbilityDamageBoost');assert readword('wDamage')==130,(turn,readword('wDamage'))
            init(turn);move(turn,'TACKLE');aid(turn,'UNPREDICTABLE');word('wDamage',100)
            call('AbilityDamageBoost');assert readword('wDamage')==100
            # Direct, fixed, exact lethal and already-at-1 HP; then spent.
            for hp,damage,want in [(300,299,299),(300,300,299),(160,500,159),(1,10,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'NINE_LIVES');word(tp+'HP',hp);word('wDamage',damage)
                call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,hp,damage,readword('wDamage'))
                if damage>=hp:
                    word('wDamage',damage);call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==damage
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'NINE_LIVES');put('wCustomTargetHadSub',1);word(tp+'HP',1);word('wDamage',40)
            call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==40
            put('wCustomTargetHadSub',0);call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==0
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'ILLUSION');put('wCustomTargetHadSub',1);word('wDamage',100)
            call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==100
            put('wCustomTargetHadSub',0);word('wDamage',100)
            call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==50
            word('wDamage',100);call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==50
            put('wAbilityHit',0);word('wDamage',100);call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==100
            put('wAbilitySide',1-turn);call('AbilityEntry');put('wAbilityHit',0);word('wDamage',100);call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==50
            ap,tp=init(turn);move(turn,'FISSURE');aid(1-turn,'ILLUSION');word(tp+'HP',160);word('wDamage',65535);put('wCriticalHitOrOHKO',2)
            call('AbilityMarkDirectHit');call('AbilityFixedDamageModifiers');assert readword('wDamage')==80 and get('wCriticalHitOrOHKO')==0
            for attack,want in [('EMBER',50),('ICE_BEAM',50),('WATER_GUN',100),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(1-turn,'THICK_FAT');word('wDamage',100);call('AbilityDamageBoost')
                assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            for attack in ('WING_ATTACK','AERIAL_ACE'):
                init(turn);move(turn,attack);aid(turn,'PIERCING_BEAK')
                call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack')
                assert game.memory[0xff98]==75,(turn,attack,game.memory[0xff98])
            for attack,defend,typ,status,pp,want in [
                ('WATER_PRESSURE',None,'WATER',0,0,100),('WATER_PRESSURE',None,'WATER',0,15,130),('WATER_PRESSURE',None,'WATER',0,40,150),
                ('PSIONIC',None,'PSYCHIC',0,5,120),('VENOMOUS',None,'NORMAL',8,5,125),('VENOMOUS',None,'NORMAL',0,5,100),
                (None,'VINE_GUARD','FLYING',0,5,50),(None,'VINE_GUARD','NORMAL',0,5,100),
                (None,'WATER_VEIL','FIRE',0,5,50),(None,'HARD_SHELL','NORMAL',0,5,75),(None,'HARD_SHELL','FIRE',0,5,100)]:
                ap,tp=init(turn);aid(turn,attack);aid(1-turn,defend);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);put(tp+'Status',status);put('wAbilityPPLeft',pp);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,attack,defend,readword('wDamage'))
            # Unassigned mechanics for the next species pools, on either side.
            for name,typ,status,critical,want in [
                ('STRONG_JAW','NORMAL',0,0,115),('STRONG_JAW','FIRE',0,0,100),('HUSTLE','NORMAL',0,0,125),('HUSTLE','FIRE',0,0,100),
                ('VOLTAGE','ELECTRIC',64,0,120),('VOLTAGE','ELECTRIC',0,0,100),
                ('VOLTAGE','NORMAL',64,0,100),('SNIPER','NORMAL',0,1,150),
                ('SNIPER','NORMAL',0,0,100)]:
                ap,tp=init(turn);aid(turn,name);put(tp+'Status',status);put('wCriticalHitOrOHKO',critical)
                put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,name,typ,status,critical,readword('wDamage'))
            for multiplier,want in [(5,100),(10,100),(20,75)]:
                init(turn);aid(1-turn,'SAND_ARMOR');put('wDamageMultipliers',multiplier);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,multiplier,readword('wDamage'))
            for actor_speed,target_speed,typ,want in [(101,100,'NORMAL',120),(100,100,'NORMAL',100),(99,100,'NORMAL',100),(101,100,'FIRE',100)]:
                ap,tp=init(turn);aid(turn,'PREDATOR');word(ap+'Speed',actor_speed);word(tp+'Speed',target_speed)
                put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);word('wDamage',100)
                call('AbilityDamageBoost');assert readword('wDamage')==want,(turn,actor_speed,target_speed,typ,readword('wDamage'))
            # Poison/Bug override is a single extra type-chart factor.
            ap,tp=init(turn);aid(turn,'PIERCING_STING');put(tp+'Type1',TYPES['BUG']);put(tp+'Type2',TYPES['GRASS']);put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES['POISON']);word('wDamage',100)
            call('AbilityDamageBoost');assert readword('wDamage')==200 and get('wDamageMultipliers')==20
            # Crit blockers run before guaranteed crit checks; Ruthless doubles final odds.
            for name in ('SHELL_ARMOR','BATTLE_ARMOR','IRON_WILL'):
                init(turn);aid(1-turn,name);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==0
            ap,tp=init(turn);aid(turn,'RUTHLESS');put(tp+'Status',8);put('wNatureResult',150);call('AbilityRuthless');assert get('wNatureResult')==255
            for typ,base,want in [('NORMAL',100,150),('NORMAL',200,255),('FIRE',100,100)]:
                init(turn);aid(turn,'SHARP_CLAWS');put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES[typ]);put('wNatureResult',base)
                call('AbilityRuthless');assert get('wNatureResult')==want,(turn,typ,base,get('wNatureResult'))
            for attack,status in [('SHOCK_WAVE',64),('POISON_TAIL',8)]:
                ap,tp=init(turn);move(turn,attack);put(tp+'Status',status);rng(199);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==1
                for armor in ('SHELL_ARMOR','BATTLE_ARMOR','IRON_WILL'):
                    aid(1-turn,armor);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==0
            # Contact reactions distinguish Tackle from Earthquake; once per move.
            for name in ('POISON_POINT','TOXIC_SHELL'):
                for attack,want in [('TACKLE',8),('EARTHQUAKE',0)]:
                    ap,tp=init(turn);move(turn,attack);aid(1-turn,name);rng(0);call('AbilityAfterHit');assert get(ap+'Status')==want,(name,attack,get(ap+'Status'))
                    if want:assert not(get('w'+('Enemy' if turn else 'Player')+'BattleStatus3')&1)
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'DUST_CLOUD');rng(0);call('AbilityAfterHit')
            mod='w'+('Enemy' if turn else 'Player')+'MonAccuracyMod';assert get(mod)==6
            call('AbilityAfterHit');assert get(mod)==6
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'POISON_POINT');put(ap+'Status',8)
            actor_flags='w'+('Enemy' if turn else 'Player')+'BattleStatus3';put(actor_flags,1);call('AbilityAfterHit');assert get(actor_flags)&1
            # Low-HP stage triggers and switch persistence, strict one-third boundary.
            for name,stat in [('FORTIFY','Defense'),('SURVIVAL_INSTINCTS','Speed'),('CORNERED','Attack')]:
                ap,tp=init(turn);aid(turn,name);word(ap+'HP',54);call('AbilityLowHPBoth');mod='w'+('Enemy' if turn else 'Player')+'Mon'+stat+'Mod';assert get(mod)==7
                word(ap+'HP',53);call('AbilityLowHPBoth');assert get(mod)==8
                call('AbilityLowHPBoth');assert get(mod)==8
                put('wAbilitySide',turn);call('AbilityEntry');assert get(mod)==8
            # Direct KO healing only, capped and synchronized with the party.
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'SCAVENGER');word(ap+'HP',80);word(tp+'HP',0)
            call('AbilityAfterHit');call('AbilityAfterAction');assert readword(ap+'HP')==120
            party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==120
            ap,tp=init(turn);aid(turn,'SCAVENGER');word(ap+'HP',80);word(tp+'HP',0);call('AbilityAfterAction');assert readword(ap+'HP')==80
            # Actual poison-tick routine heals instead of inflicting poison damage.
            for hp,want in [(80,100),(150,160),(0,0)]:
                ap,tp=init(turn);aid(turn,'POISON_HEAL');word(ap+'HP',hp);put(ap+'Status',8)
                if hp: call('HandlePoisonBurnLeechSeed');assert readword(ap+'HP')==want,(turn,hp,readword(ap+'HP'))
                else: call('AbilityPoisonHeal');assert readword(ap+'HP')==0
                assert get(ap+'Status')==8
            ap,tp=init(turn);aid(turn,'POISON_HEAL');word(ap+'HP',80);put(ap+'Status',16);call('AbilityPoisonHeal');assert get('wAbilityCheckResult')==0 and readword(ap+'HP')==80
            for attack,penalty in [('TACKLE',38),('EMBER',0),('GROWL',0)]:
                init(turn);move(turn,attack);aid(turn,'HUSTLE');accuracy='w'+('Enemy' if turn else 'Player')+'MoveAccuracy'
                expected=get(accuracy)-penalty;call('CalcHitChance')
                assert get(accuracy)==expected,(turn,attack,get(accuracy),expected)
            ap,tp=init(turn);aid(turn,'POISON_HEAL');word(ap+'HP',80);put(ap+'Status',8)
            put('w'+('Enemy' if turn else 'Player')+'BattleStatus3',1)
            counter='w'+('Enemy' if turn else 'Player')+'ToxicCounter';put(counter,3)
            call('HandlePoisonBurnLeechSeed');assert readword(ap+'HP')==100 and get(counter)==3
            # Regeneration works below half HP, never revives, caps at maximum.
            ap,tp=init(turn);aid(turn,'REGENERATION');put('wResidualRoundDone',0)
            for hp,want in [(0,0),(1,11),(80,90),(159,160),(160,160)]:
                word(ap+'HP',hp);call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,'regen',hp,readword(ap+'HP'))
            # Shell Guard procs once for one critical multi-hit action.
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'SHELL_GUARD');put('wCriticalHitOrOHKO',1);call('AbilityAfterHit')
            mod='w'+('Player' if turn else 'Enemy')+'MonDefenseMod';assert get(mod)==8
            call('AbilityAfterHit');assert get(mod)==9
            # Frenzy counts a direct KO but not residual fainting or an existing faint.
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'FRENZY');word(tp+'HP',0);call('AbilityAfterHit');call('AbilityAfterAction')
            mod='w'+('Enemy' if turn else 'Player')+'MonAttackMod';assert get(mod)==8
            ap,tp=init(turn);aid(turn,'FRENZY');word(tp+'HP',0);call('AbilityAfterAction');assert get(mod)==7
            # Secondary-effect gates keep primary/multi-hit/draining mechanics.
            for attack,blocked in [('SLUDGE',True),('VINE_WHIP',True),('FLASH',True),('SCALD',True),('TWINEEDLE',False),('DOUBLESLAP',False),('DRAIN_PUNCH',False),('BRICK_BREAK',False),('TOXIC',False)]:
                init(turn);move(turn,attack);aid(1-turn,'SHIELD_DUST');call('AbilityEffectGate');assert bool(get('wAbilityCheckResult'))==blocked,(attack,get('wAbilityCheckResult'))
            for attack,blocked in [('SLUDGE',True),('FLASH',True),('SCALD',True),('TWINEEDLE',False),('DOUBLESLAP',False),('DRAIN_PUNCH',False),('TOXIC',False)]:
                init(turn);move(turn,attack);aid(turn,'SHEER_FORCE');call('AbilityEffectGate');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack,get('wAbilityCheckResult'))
            # Recoil uses actual damage to a substitute, including on its breaking hit.
            for damage,subhp,want in [(80,25,158),(8,25,159),(300,25,158)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'RAMPAGE');put('wCustomTargetHadSub',1)
                put('w'+('Player' if turn else 'Enemy')+'SubstituteHP',subhp);call('AbilityCaptureRampageSubHP');word('wDamage',damage)
                call('AbilityRampage');assert readword(ap+'HP')==want,(turn,damage,subhp,readword(ap+'HP'))
            # Shield Dust also blocks ability-granted added poison/burn/flinch.
            ap,tp=init(turn);move(turn,'VINE_WHIP');aid(turn,'POISON_LEAF');aid(1-turn,'SHIELD_DUST');rng(0);call('AbilityAfterHit');assert get(tp+'Status')==0
            # Direct and secondary burns are blocked by the Water Veil status gate.
            ap,tp=init(turn);aid(1-turn,'WATER_VEIL');put('wCustomSide',1-turn);put('wCustomDelta',16);call('UtilityInflictStatus');assert get(tp+'Status')==0
            # Accuracy effects, including simultaneous Compound Eyes / Wonder Skin.
            for stat,delta,blocked in [(4,255,True),(4,1,False),(1,255,False)]:
                init(turn);aid(1-turn,'KEEN_EYE');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',delta)
                call('AbilityKeenEyeCustom');assert bool(get('wAbilityCheckResult'))==blocked,(turn,stat,delta)
            init(turn);aid(1-turn,'KEEN_EYE');put('wCustomStat',4);call('AbilityKeenEyeTarget');assert get('wAbilityCheckResult')==1
            # Exercise the actual legacy accuracy-drop routine as well.
            bank,address=syms['MoveHitTest'];original=game.memory[bank,address]
            patch('MoveHitTest',[0xc9])
            delay_bank,delay_address=syms['DelayFrames'];original_delay=game.memory[delay_bank,delay_address]
            patch('DelayFrames',[0xc9])
            frame_bank,frame_address=syms['DelayFrame'];original_frame=game.memory[frame_bank,frame_address]
            patch('DelayFrame',[0xc9])
            done_bank,done_address=syms['UpdateLoweredStatDone'];original_done=game.memory[done_bank,done_address]
            patch('UpdateLoweredStatDone',[0xc9])
            for target_ability,attack,stat,want in [('KEEN_EYE','SMOKESCREEN','Accuracy',7),(None,'SMOKESCREEN','Accuracy',6),('MIND_READER','SMOKESCREEN','Accuracy',7),('CLOUD_NINE','SMOKESCREEN','Accuracy',7),('CLOUD_NINE','GROWL','Attack',7),('CLEAR_BODY','GROWL','Attack',7),('MIND_READER','GROWL','Attack',6)]:
                init(turn);move(turn,attack);aid(1-turn,target_ability)
                call('StatModifierDownEffect')
                assert get('w'+('Player' if turn else 'Enemy')+'Mon'+stat+'Mod')==want,(turn,target_ability,attack)
            game.memory[bank,address]=original
            game.memory[delay_bank,delay_address]=original_delay
            game.memory[frame_bank,frame_address]=original_frame
            game.memory[done_bank,done_address]=original_done
            for actor,target,attack,want in [('MYCELIUM',None,'SING',255),('MYCELIUM','WONDER_SKIN','SING',255),('MYCELIUM',None,'TACKLE',100),('POLLEN',None,'SLEEP_POWDER',151),('POLLEN','WONDER_SKIN','SPORE',75),('POLLEN',None,'POISON_GAS',100),('ECHOLOCATION',None,'SING',151),('ECHOLOCATION','WONDER_SKIN','SING',75),('ECHOLOCATION',None,'TACKLE',151),('PERFORMER',None,'SING',120),('PERFORMER','WONDER_SKIN','SING',60),('PERFORMER',None,'SNARL',120),('PERFORMER',None,'TACKLE',100),('COMPOUND_EYES',None,'SLEEP_POWDER',130),(None,'WONDER_SKIN','SLEEP_POWDER',50),('COMPOUND_EYES','WONDER_SKIN','SLEEP_POWDER',65),(None,'WONDER_SKIN','TACKLE',100)]:
                init(turn);move(turn,attack);aid(turn,actor);aid(1-turn,target);game.memory[0xff97:0xff99]=[0,100]
                call('AbilityAccuracy');assert bytes(game.memory[0xff97:0xff99])==bytes([0,want]),(actor,target,attack,bytes(game.memory[0xff97:0xff99]))
        # Psyduck and Golduck: damage, reactive boosts, stat protection and confusion.
        for turn in (0,1):
            for attack,want in [('FLAMETHROWER',20),('TACKLE',40)]:
                init(turn);move(turn,attack);aid(1-turn,'DAMP');call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            for attack,blocked in [('EXPLOSION',True),('SELFDESTRUCT',True),('TACKLE',False)]:
                init(turn);move(turn,attack);aid(1-turn,'DAMP');call('AbilityDampCheck');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack)
            for attack,blocked in [('EXPLOSION',True),('SELFDESTRUCT',True),('TACKLE',False)]:
                init(turn);move(turn,attack);aid(1-turn,'DAMP');rng(0);call('MoveHitTest');assert bool(get('wMoveMissed'))==blocked,(turn,attack,'actual hit check')
            for attack,want in [('PSYCHIC_M',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(1-turn,'HEADACHE');call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonSpecialMod')==want,(turn,attack,'headache')
                call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonSpecialMod')==want
            for attack,want in [('WATER_GUN',9),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(1-turn,'SWIFT_SWIM');call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==want,(turn,attack,'swift swim')
            for stat in range(6):
                init(turn);aid(1-turn,'CLOUD_NINE');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==1,(turn,stat)
                put('wCustomSide',turn);aid(turn,'CLOUD_NINE');call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==0,(turn,'self',stat)
                put('wCustomStat',stat);call('AbilityKeenEyeTarget');assert get('wAbilityCheckResult')==1,(turn,'legacy',stat)
            for stat in (0,4):
                init(turn);aid(1-turn,'MIND_READER');put('wCustomStat',stat);call('AbilityKeenEyeTarget');assert bool(get('wAbilityCheckResult'))==(stat==4)
            for target_ability,attack,roll,want in [(None,'PSYCHIC_M',0,True),(None,'PSYCHIC_M',40,False),('SHIELD_DUST','PSYCHIC_M',0,False),(None,'TACKLE',0,False)]:
                init(turn);move(turn,attack);aid(turn,'CONFOUNDING');aid(1-turn,target_ability);rng(roll,0);call('AbilityAfterHit')
                assert bool(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)==want,(turn,target_ability,attack,roll)
            for chosen in range(6):
                init(turn);aid(turn,'UNSTABLE');word(('wEnemyMon' if turn else 'wBattleMon')+'HP',79);put('wAbilitySide',turn);rng(chosen);call('AbilityLowHP')
                assert game.memory[addr('w'+('Enemy' if turn else 'Player')+'MonStatMods')+chosen]==8,(turn,chosen,'unstable')
                call('AbilityLowHP');assert game.memory[addr('w'+('Enemy' if turn else 'Player')+'MonStatMods')+chosen]==8
        # Growlithe/Arcanine abilities on both sides, including PP-Up boundaries.
        for turn in (0,1):
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'LOYALTY');word(ap+'HP',80);word(tp+'HP',0);call('AbilityAfterHit');call('AbilityAfterAction');assert readword(ap+'HP')==112,(turn,'loyalty',readword(ap+'HP'))
            party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==112
            ap,tp=init(turn);aid(turn,'LOYALTY');word(ap+'HP',80);word(tp+'HP',0);call('AbilityAfterAction');assert readword(ap+'HP')==80
            for hp,want in [(1,33),(150,160),(0,0)]:
                ap,tp=init(turn);aid(turn,'LOYALTY');put('wAbilitySide',turn);word(ap+'HP',hp)
                if hp:call('AbilityHealFifth');assert readword(ap+'HP')==want,(turn,hp,readword(ap+'HP'))
            for attack,ups,want in [('DOUBLE_EDGE',0,125),('DOUBLE_EDGE',1,100),('FIRE_BLAST',3,125),('FLAMETHROWER',0,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'LEGENDARY');put(ap+'PP',(ups<<6)|1);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,ups,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'LEGENDARY');put('w'+('Enemy' if turn else 'Player')+'BattleStatus3',8);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==125
            for attack,want in [('DOUBLE_EDGE',8),('TACKLE',7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'MOMENTUM');put('wAbilityHit',8);call('AbilitySandAfterAction');mod='w'+('Enemy' if turn else 'Player')+'MonSpeedMod';assert get(mod)==want,(turn,attack,get(mod));call('AbilitySandAfterAction');assert get(mod)==want
            ap,tp=init(turn);aid(turn,'LOYALTY');put('wAbilitySide',turn);word(ap+'HP',80);word(ap+'MaxHP',157);call('AbilityHealFifth');assert readword(ap+'HP')==111
            for attack,want in [('FLAMETHROWER',80),('TACKLE',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'ELEGANT_MANE');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            ap,tp=init(turn);move(turn,'PSYCHIC_M');aid(1-turn,'ELEGANT_MANE');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==80
            for attack,blocked in [('CONFUSE_RAY',True),('SUPERSONIC',True),('GROWL',False)]:
                init(turn);move(turn,attack);aid(1-turn,'STEADFAST');rng(0);call('MoveHitTest');assert bool(get('wMoveMissed'))==blocked,(turn,attack,'steadfast')
            for attack,blocked in [('PSYBEAM',True),('BITE',True),('FLAMETHROWER',False)]:
                init(turn);move(turn,attack);aid(1-turn,'STEADFAST');call('AbilityEffectGate');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack,'secondary')
            init(turn);aid(turn,'STEADFAST');n='w'+('Enemy' if turn else 'Player')+'BattleStatus1';put(n,136);call('AbilityBeforeAction');assert get(n)&136==0
            init(turn);aid(1-turn,'STEADFAST');put('wCustomSide',1-turn);call('CustomConfuse');assert not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)
            init(turn);move(turn,'PSYCHIC_M');aid(turn,'CONFOUNDING');aid(1-turn,'STEADFAST');rng(0);call('AbilityAfterHit');assert not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)
            # The canine Intimidate can affect a target already intimidated, once per holder.
            init(turn);aid(turn,'GROWL_INTIMIDATE');put('wAbilitySide',turn);game.memory[addr('wAbilityFlags')+(0 if turn else 6)]|=128;call('AbilityIntimidate');mod='w'+('Player' if turn else 'Enemy')+'MonSpeedMod';assert get(mod)==6,(turn,'intimidate',get(mod));put('wAbilitySide',turn);call('AbilityIntimidate');assert get(mod)==6
        # Poliwag family: sleep accuracy, reactive evasion, Water triggers, paralysis and punches.
        for turn in (0,1):
            for attack,want in [('SING',138),('HYPNOSIS',138),('SLEEP_POWDER',138),('SPORE',138),('TACKLE',100),('REST',100)]:
                init(turn);move(turn,attack);aid(turn,'HYPNOTIC');game.memory[0xff97:0xff99]=[0,100];call('AbilityAccuracy');assert bytes(game.memory[0xff97:0xff99])==bytes([0,want]),(turn,attack,'hypnotic')
            for attack,want in [('TACKLE',8),('FLAMETHROWER',7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'SLIPPERY');call('AbilityAfterHit');mod='w'+('Player' if turn else 'Enemy')+'MonEvasionMod';assert get(mod)==want,(turn,attack,'slippery',get(mod));call('AbilityAfterHit');assert get(mod)==want
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'SLIPPERY');put('wCustomTargetHadSub',1);call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==7
            for attack,hp,want in [('WATER_GUN',80,100),('WATER_GUN',150,160),('TACKLE',80,80)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HYDRATION');word(ap+'HP',hp);put('wAbilityHit',8);call('AbilitySandAfterAction');assert readword(ap+'HP')==want,(turn,attack,'hydration',readword(ap+'HP'))
                party='wEnemyMon1' if turn else 'wPartyMon1'
                if want!=hp:assert readword(party+'HP')==want
            for attack,want in [('WATER_GUN',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'POWER_SWIM');put('wAbilityHit',8);call('AbilitySandAfterAction');mod='w'+('Enemy' if turn else 'Player')+'MonAttackMod';assert get(mod)==want;(call('AbilitySandAfterAction'));assert get(mod)==want
            for attack,roll,target_ability,sub,want in [('MEGA_PUNCH',0,None,0,64),('MEGA_PUNCH',39,None,0,64),('MEGA_PUNCH',40,None,0,0),('TACKLE',0,None,0,0),('MEGA_PUNCH',0,'SHIELD_DUST',0,0),('MEGA_PUNCH',0,None,1,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'WRESTLER');aid(1-turn,target_ability);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,roll,target_ability,sub,get(tp+'Status'))
            for attack,want in [('MEGA_PUNCH',125),('FIRE_PUNCH',125),('DRAIN_PUNCH',125),('KARATE_CHOP',100),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(turn,'IRON_FIST');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'iron fist',readword('wDamage'))
        # Abra family: special protection, Psychic move trigger, status accuracy and defense bypass.
        bounce_patches={}
        for n in ('PlayCurrentMoveAnimation','PlayCurrentMoveAnimation2','DelayFrames'):
            b,a=syms[n];bounce_patches[n]=game.memory[b,a];patch(n,[0xc9])
        for turn in (0,1):
            for attack,want in [('FLAMETHROWER',80),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(1-turn,'MENTAL_SHIELD');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'mental shield')
            init(turn);move(turn,'FLAMETHROWER');aid(1-turn,'MENTAL_SHIELD');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==80
            for attack,want in [('PSYCHIC_M',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'TELEPATHY');put('wAbilityHit',8);call('AbilitySandAfterAction');mod='w'+('Enemy' if turn else 'Player')+'MonEvasionMod';assert get(mod)==want;(call('AbilitySandAfterAction'));assert get(mod)==want
            for attack,want in [('SING',138),('SWORDS_DANCE',138),('PSYCHIC_M',100),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(turn,'GENIUS');game.memory[0xff97:0xff99]=[0,100];call('AbilityAccuracy');assert bytes(game.memory[0xff97:0xff99])==bytes([0,want]),(turn,attack,'genius')
            for attack,want in [('PSYCHIC_M',80),('TACKLE',100),('CONFUSION',80)]:
                init(turn);move(turn,attack);aid(turn,'SPOON_BENDER');call('AdjustPiercingBeakDefense',BC=100);assert game.register_file.B*256+game.register_file.C==want,(turn,attack,'spoon')
            # Actual effect dispatch reflects target status and stat drops exactly once.
            for attack in ('SING','POISONPOWDER','THUNDER_WAVE','WILL_O_WISP'):
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'MAGIC_BOUNCE');rng(0,2);before=bytes(game.memory[addr('w'+('Player' if turn else 'Enemy')+'MoveNum'):addr('w'+('Player' if turn else 'Enemy')+'MoveNum')+6]);call('_JumpMoveEffect')
                assert get(ap+'Status')!=0 and get(tp+'Status')==0,(turn,attack,'bounce',get(ap+'Status'),get(tp+'Status'))
                assert get('turn')==turn and bytes(game.memory[addr('w'+('Player' if turn else 'Enemy')+'MoveNum'):addr('w'+('Player' if turn else 'Enemy')+'MoveNum')+6])==before,(turn,attack,'restore')
            ap,tp=init(turn);move(turn,'GROWL');aid(1-turn,'MAGIC_BOUNCE');rng(0);call('_JumpMoveEffect');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==6 and get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7,(turn,'growl')
            ap,tp=init(turn);move(turn,'LEECH_SEED');aid(1-turn,'MAGIC_BOUNCE');rng(0);call('_JumpMoveEffect');assert get('w'+('Enemy' if turn else 'Player')+'BattleStatus2')&128 and not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus2')&128),(turn,'leech seed')
            ap,tp=init(turn);move(turn,'DISABLE');aid(1-turn,'MAGIC_BOUNCE');put(ap+'Moves',MOVES['TACKLE']);put(ap+'PP',20);put('wPlayerDisabledMove',0);put('wEnemyDisabledMove',0);rng(0);call('_JumpMoveEffect');assert get('w'+('Enemy' if turn else 'Player')+'DisabledMove')!=0 and get('w'+('Player' if turn else 'Enemy')+'DisabledMove')==0,(turn,'disable')
            for attack in ('KINESIS','SPLASH'):
                init(turn);move(turn,attack);aid(1-turn,'MAGIC_BOUNCE');rng(0);call('_JumpMoveEffect');assert get('w'+('Enemy' if turn else 'Player')+'MonAccuracyMod')==6,(turn,attack,'bounce custom')
            init(turn);move(turn,'SWORDS_DANCE');aid(1-turn,'MAGIC_BOUNCE');rng(0);call('_JumpMoveEffect');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==9
            ap,tp=init(turn);move(turn,'POISONPOWDER');aid(turn,'MAGIC_BOUNCE');aid(1-turn,'MAGIC_BOUNCE');rng(0);call('_JumpMoveEffect');assert get(ap+'Status')==8 and get(tp+'Status')==0,(turn,'double bounce')
        for n,original in bounce_patches.items():
            b,a=syms[n];game.memory[b,a]=original
        # Machop family: sure hits, status-dependent Attack, damage and hit count.
        for turn in (0,1):
            for no_guard_side in (turn,1-turn):
                for airborne in (False,True):
                    ap,tp=init(turn);move(turn,'TACKLE');aid(no_guard_side,'NO_GUARD');put('w'+('Player' if turn else 'Enemy')+'BattleStatus1',64 if airborne else 0);rng(255);call('MoveHitTest');assert get('wMoveMissed')==0,(turn,no_guard_side,airborne)
            init(turn);move(turn,'TACKLE');aid(turn,'NO_GUARD');put('wMoveMissed',1);rng(255);call('MoveHitTest');assert get('wMoveMissed')==1,(turn,'immunity preserved')
            for status in (8,16,32,64,1):
                ap,tp=init(turn);aid(turn,'GUTS');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityGuts');mod='w'+('Enemy' if turn else 'Player')+'MonAttackMod';assert get(mod)==8,(turn,status,'guts');call('AbilityGuts');assert get(mod)==8;put(ap+'Status',0);call('AbilityGuts');assert get(mod)==7,(turn,status,'guts cure')
            ap,tp=init(turn);aid(turn,'GUTS');put(ap+'Status',16);put('wAbilitySide',turn);call('AbilityGuts')
            animation_bank,animation_address=syms['PlayCurrentMoveAnimation'];animation_original=game.memory[animation_bank,animation_address];patch('PlayCurrentMoveAnimation',[0xc9])
            call('HazeEffect_');call('AbilityQuickFeetBoth');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==7,(turn,'guts haze')
            ap,tp=init(turn);aid(turn,'MARVEL_SCALE');put(ap+'Status',8);put('wAbilitySide',turn);call('AbilityGuts');aid(1-turn,'NEUTRALIZING_GAS');call('HazeEffect_');aid(1-turn,None);call('AbilityQuickFeetBoth');assert get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==7,(turn,'marvel haze while suppressed')
            game.memory[animation_bank,animation_address]=animation_original
            for attack,offense,defense,want in [('TACKLE',100,101,120),('TACKLE',101,101,100),('TACKLE',256,255,100),('FLAMETHROWER',100,200,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'IRON_GRIP');word(ap+'Attack',offense);word(tp+'Defense',defense);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,offense,defense,readword('wDamage'))
            for attack,ability_name,roll,want in [('BARRAGE','FOUR_ARMS',0,5),('BARRAGE',None,0,2),('DOUBLESLAP','FOUR_ARMS',0,2),('TRIPLE_KICK','FOUR_ARMS',0,3)]:
                init(turn);move(turn,attack);aid(turn,ability_name);rng(roll);call('TwoToFiveAttacksEffect');assert get('w'+('Enemy' if turn else 'Player')+'NumHits')==want,(turn,attack,ability_name,get('w'+('Enemy' if turn else 'Player')+'NumHits'))
            for active,want in [(True,0),(False,1)]:
                init(turn);move(turn,'TRIPLE_KICK');aid(turn,'FOUR_ARMS' if active else None);rng(255);call('SequenceTripleAccuracy');assert get('wMoveMissed')==want,(turn,'triple kick',active)
            for attack,roll,target,sub,want in [('TACKLE',0,None,0,6),('TACKLE',19,None,0,6),('TACKLE',20,None,0,7),('FLAMETHROWER',0,None,0,7),('TACKLE',0,'SHIELD_DUST',0,7),('TACKLE',0,None,1,7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'GRAPPLER');aid(1-turn,target);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');mod='w'+('Player' if turn else 'Enemy')+'MonDefenseMod';assert get(mod)==want,(turn,attack,roll,target,sub,get(mod))
            for attack,want in [('LOW_KICK',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'BODYBUILDER');put('wAbilityHit',8);call('AbilitySandAfterAction');mod='w'+('Enemy' if turn else 'Player')+'MonDefenseMod';assert get(mod)==want;call('AbilitySandAfterAction');assert get(mod)==want
        # Bellsprout family: Poison attacks, knockouts, contact reactions and stat comparison.
        for turn in (0,1):
            for attack,roll,target,sub,want in [('POISON_STING',0,None,0,6),('POISON_STING',49,None,0,6),('POISON_STING',50,None,0,7),('TACKLE',0,None,0,7),('POISON_STING',0,'SHIELD_DUST',0,7),('POISON_STING',0,None,1,7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'ACIDIC');aid(1-turn,target);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');mod='w'+('Player' if turn else 'Enemy')+'MonDefenseMod';assert get(mod)==want,(turn,attack,roll,target,sub,'acidic',get(mod))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'CARNIVOROUS');word(ap+'HP',80);word(tp+'HP',0);call('AbilityAfterHit');call('AbilityAfterAction');assert readword(ap+'HP')==112,(turn,'carnivorous',readword(ap+'HP'))
            party='wEnemyMon1' if turn else 'wPartyMon1';assert readword(party+'HP')==112
            ap,tp=init(turn);aid(turn,'CARNIVOROUS');word(ap+'HP',80);word(tp+'HP',0);call('AbilityAfterAction');assert readword(ap+'HP')==80
            for attack,roll,sub,holder_hp,want in [('TACKLE',0,0,160,6),('TACKLE',39,0,160,6),('TACKLE',40,0,160,7),('FLAMETHROWER',0,0,160,7),('TACKLE',0,1,160,7),('TACKLE',0,0,0,6)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STICKY_TRAP');put('wCustomTargetHadSub',sub);word(tp+'HP',holder_hp);rng(roll);call('AbilityAfterHit');mod='w'+('Enemy' if turn else 'Player')+'MonSpeedMod';assert get(mod)==want,(turn,attack,roll,sub,holder_hp,'sticky trap',get(mod))
            for attack,defense,special,want in [('POISON_STING',101,100,125),('POISON_STING',100,100,100),('POISON_STING',255,256,100),('POISON_STING',256,255,125),('TACKLE',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'DIGESTIVE_ACID');word(tp+'Defense',defense);word(tp+'Special',special);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,defense,special,readword('wDamage'))
        # Tentacool family: stat protection, reactive poison, physical defense and draining moves.
        for turn in (0,1):
            for stat in range(6):
                init(turn);aid(1-turn,'CLEAR_BODY');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==1,(turn,stat,'clear body')
                call('AbilityKeenEyeTarget');assert get('wAbilityCheckResult')==1
            init(turn);aid(turn,'CLEAR_BODY');put('wCustomSide',turn);put('wCustomStat',0);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==0
            init(turn);aid(turn,'INTIMIDATE');aid(1-turn,'CLEAR_BODY');put('wAbilitySide',turn);call('AbilityIntimidate');assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==7,(turn,'intimidate')
            for reactive in ('STICKY_TRAP','DUST_CLOUD'):
                init(turn);move(turn,'TACKLE');aid(turn,'CLEAR_BODY');aid(1-turn,reactive);rng(0);call('AbilityAfterHit');assert get('w'+('Enemy' if turn else 'Player')+'Mon'+('Speed' if reactive=='STICKY_TRAP' else 'Accuracy')+'Mod')==7,(turn,reactive,'clear body')
            for attack,roll,sub,want in [('TACKLE',0,0,8),('TACKLE',39,0,8),('TACKLE',40,0,0),('EARTHQUAKE',0,0,8),('FLAMETHROWER',0,0,0),('TACKLE',0,1,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STINGING_SKIN');put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,sub,'stinging skin',get(ap+'Status'))
            for attack,want in [('TACKLE',80),('FLAMETHROWER',100)]:
                init(turn);move(turn,attack);aid(1-turn,'JELLY_BODY');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'jelly body')
            init(turn);move(turn,'TACKLE');aid(1-turn,'JELLY_BODY');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==80
            for attack in ('ABSORB','MEGA_DRAIN','DRAIN_PUNCH','DREAM_EATER','SHADOW_LEECH'):
                for source,expected in [(None,60),('MAGIC_GUARD',80)]:
                    ap,tp=init(turn);move(turn,attack);aid(turn,source);aid(1-turn,'LIQUID_OOZE');word(ap+'HP',80);word('wDamage',40);call('DrainHPEffect_');assert readword(ap+'HP')==expected,(turn,attack,source,'ooze drain',readword(ap+'HP'))
            ap,tp=init(turn);move(turn,'ABSORB');aid(1-turn,'LIQUID_OOZE');word(ap+'HP',300);word(ap+'MaxHP',400);word('wDamage',400);call('DrainHPEffect_');assert readword(ap+'HP')==100,(turn,'16-bit ooze',readword(ap+'HP'))
            # Leech Seed damages the seeder by the amount it would have healed.
            anim_patches={}
            for n in ('PlayMoveAnimation','UpdateCurMonHPBar'):
                bank,address=syms[n];anim_patches[n]=game.memory[bank,address];patch(n,[0xc9])
            for holder_ability,seeder_ability,seeder_hp,expected in [('LIQUID_OOZE',None,80,70),('LIQUID_OOZE','MAGIC_GUARD',80,80),('LIQUID_OOZE',None,5,0),(None,None,80,90)]:
                holder,seeder=init(turn);aid(turn,holder_ability);aid(1-turn,seeder_ability);word(seeder+'HP',seeder_hp);put('w'+('Enemy' if turn else 'Player')+'BattleStatus2',128);call('HandlePoisonBurnLeechSeed');assert readword(holder+'HP')==150 and readword(seeder+'HP')==expected,(turn,holder_ability,seeder_ability,seeder_hp,readword(holder+'HP'),readword(seeder+'HP'))
            for n,original in anim_patches.items():
                bank,address=syms[n];game.memory[bank,address]=original
        # Geodude family: ground and poison immunity, full-HP survival and streaks.
        for turn in (0,1):
            for attack,blocked in [('EARTHQUAKE',True),('BONE_CLUB',True),('TACKLE',False)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'LEVITATE');rng(0);call('MoveHitTest');assert bool(get('wMoveMissed'))==blocked,(turn,attack,'levitate')
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert bool(get('wTypeEffectiveness')==0)==blocked,(turn,attack,'levitate AI')
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'NO_GUARD');aid(1-turn,'LEVITATE');rng(0);call('MoveHitTest');assert get('wMoveMissed')==1
            for attack in ('POISONPOWDER','TOXIC','POISON_STING'):
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'IMMUNITY');call('AbilityDustOnly');assert get('wAbilityCheckResult')==1,(turn,attack,'immunity legacy')
            for entry in ('AbilityInflictOrdinaryStatus','UtilityInflictStatus'):
                ap,tp=init(turn);aid(1-turn,'IMMUNITY');put('wCustomSide',1-turn);put('wCustomDelta',8);call(entry);assert get(tp+'Status')==0,(turn,entry,'immunity')
            for status,want in [(8,0),(16,16)]:
                ap,tp=init(turn);aid(turn,'IMMUNITY');put(ap+'Status',status);put('wAbilitySide',turn);put('w'+('Enemy' if turn else 'Player')+'BattleStatus3',1);put('w'+('Enemy' if turn else 'Player')+'ToxicCounter',4);call('AbilityEntrySpeed');assert get(ap+'Status')==want,(turn,status,'immunity entry')
                if status==8:assert not(get('w'+('Enemy' if turn else 'Player')+'BattleStatus3')&1) and get('w'+('Enemy' if turn else 'Player')+'ToxicCounter')==0
            for status,want in [(8,0),(16,16)]:
                init();metadata('wPartyMon1','GEODUDE',1);put('wPartyMon1Status',status);word('wNatureMonPtr',addr('wPartyMon1'));rng(1);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==2 and get('wPartyMon1Status')==want,(turn,status,'immunity capsule')
            for hp,maxhp,damage,ohko,sub,want in [(160,160,160,0,0,159),(160,160,400,0,0,159),(159,160,160,0,0,160),(160,160,159,0,0,159),(1,1,10,0,0,0),(160,160,65535,2,0,159),(160,160,160,0,1,160)]:
                ap,tp=init(turn);aid(1-turn,'STURDY');word(tp+'HP',hp);word(tp+'MaxHP',maxhp);word('wDamage',damage);put('wCriticalHitOrOHKO',ohko);put('wCustomTargetHadSub',sub);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==want,(turn,hp,maxhp,damage,ohko,sub,readword('wDamage'))
                if ohko and not sub:assert get('wCriticalHitOrOHKO')==0
            for attack,t1,t2,want in [('TACKLE','GROUND','ROCK',125),('FLAMETHROWER','GROUND','GROUND',125),('TACKLE','ROCK','ROCK',100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'DIGGER');put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,t1,t2,'digger')
            for attack,own,foe,want in [('ROCK_THROW',101,100,120),('ROCK_THROW',100,100,100),('ROCK_THROW',255,256,100),('ROCK_THROW',256,255,120),('TACKLE',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HEAVYWEIGHT');word(ap+'Defense',own);word(tp+'Defense',foe);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,own,foe,'heavyweight')
            init(turn);aid(turn,'ROLLOUT');move(turn,'EARTHQUAKE');slot=addr('wRolloutStacks')+turn
            for count in range(4):
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100+count*10,(turn,count,'rollout',readword('wDamage'));put('wAbilityHit',8);call('AbilityRolloutAfterAction');assert game.memory[slot]==count+1
            move(turn,'ROCK_THROW');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==140
            put('wAbilityHit',8);put('wMoveMissed',1);call('AbilityRolloutAfterAction');assert game.memory[slot]==0
            game.memory[slot]=3;move(turn,'TACKLE');put('wMoveMissed',0);put('wAbilityHit',8);call('AbilityRolloutAfterAction');assert game.memory[slot]==0
            game.memory[slot]=200;move(turn,'EARTHQUAKE');word('wDamage',999);call('AbilityModifyDamage');assert readword('wDamage')==20979,(turn,'rollout 16bit',readword('wDamage'))
            game.memory[slot]=10;word('wDamage',50000);call('AbilityModifyDamage');assert readword('wDamage')==65535,(turn,'rollout cap')
            game.memory[slot]=4;put('wAbilitySide',turn);call('AbilityEntry');assert game.memory[slot]==0
        # Fire-bear abilities: threshold boundaries, repeated physical reactions,
        # contact rather than physical type, and exact low-HP Fire damage.
        for turn in (0,1):
            for hp,want in [(81,7),(80,8),(79,8),(0,7)]:
                ap,tp=init(turn);aid(turn,'BEAR_RAGE');word(ap+'HP',hp);put('wAbilitySide',turn);call('AbilityLowHP')
                mod='w'+('Enemy' if turn else 'Player')+'MonAttackMod'
                assert get(mod)==want,(turn,hp,'bear rage',get(mod));call('AbilityLowHP');assert get(mod)==want
            for attack,want in [('TACKLE',8),('EARTHQUAKE',8),('EMBER',7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'FURNACE');rng(255);call('AbilityAfterHit')
                mod='w'+('Player' if turn else 'Enemy')+'MonSpecialMod';assert get(mod)==want,(turn,attack,'furnace',get(mod))
            for attack,roll,want in [('TACKLE',0,16),('TACKLE',39,16),('TACKLE',40,0),('EARTHQUAKE',0,0),('FIRE_PUNCH',0,16),('EMBER',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'BEAR_FLAME_BODY');rng(roll);call('AbilityAfterHit')
                assert get(ap+'Status')==want,(turn,attack,roll,'bear flame body',get(ap+'Status'))
            for hp,attack,want in [(0,'EMBER',100),(51,'EMBER',150),(50,'EMBER',150),(49,'EMBER',150),(52,'EMBER',150),(54,'EMBER',100),(50,'TACKLE',100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BEAR_BLAZE');word(ap+'MaxHP',159);word(ap+'HP',hp);word('wDamage',100);call('AbilityModifyDamage')
                assert readword('wDamage')==want,(turn,hp,attack,'bear blaze',readword('wDamage'))
        for turn in (0,1):
            for status in (1,3,8,16,32,64):
                ap,tp=init(turn);aid(1-turn,'SPORE_SCATTER');put(tp+'Status',status);put('wAbilityOldStatus',0);call('AbilitySporeScatter')
                assert get(ap+'Status')==status,(turn,status,'spore scatter',get(ap+'Status'))
            for status,old,existing,protection,typ in [(8,8,0,None,None),(8,0,16,None,None),(8,0,0,'IMMUNITY',None),(16,0,0,'WATER_VEIL',None),(8,0,0,'DISCIPLINE',None),(16,0,0,None,'FIRE'),(32,0,0,None,'ICE'),(64,0,0,None,'ELECTRIC')]:
                ap,tp=init(turn);aid(1-turn,'SPORE_SCATTER');aid(turn,protection);put(tp+'Status',status);put('wAbilityOldStatus',old);put(ap+'Status',existing)
                if typ:put(ap+'Type1',TYPES[typ]);put(ap+'Type2',TYPES[typ])
                call('AbilitySporeScatter');assert get(ap+'Status')==existing,(turn,status,old,existing,protection,typ,'spore scatter immunity',get(ap+'Status'))
            for attack,want in [('TACKLE',8),('EMBER',7),('EARTHQUAKE',8)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'LIGHTWEIGHT');call('AbilityAfterHit');mod='w'+('Player' if turn else 'Enemy')+'MonEvasionMod';assert get(mod)==want,(turn,attack,'lightweight',get(mod));put('wAbilityHit',0);call('AbilityAfterHit');assert get(mod)==want
        for turn in (0,1):
            for ability_name,attack,expected in [('WOOL_COAT','TACKLE',80),('WOOL_COAT','EMBER',100),('AMPHAROS_WOOL','TACKLE',75),('AMPHAROS_WOOL','EMBER',150),('AMPHAROS_WOOL','WATER_GUN',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,ability_name);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==expected,(turn,ability_name,attack,readword('wDamage'))
                word('wDamage',0);call('AbilityModifyDamage');assert readword('wDamage')==0
            for hp,want in [(81,81),(80,112),(79,111),(0,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'SHED_WOOL');word(tp+'HP',hp);call('AbilityAfterHit');assert readword(tp+'HP')==want,(turn,hp,'shed wool',readword(tp+'HP'))
                call('AbilityAfterHit');assert readword(tp+'HP')==want
            ap,tp=init(turn);aid(turn,'SHED_WOOL');word(ap+'HP',80);call('AbilityEndRound');assert readword(ap+'HP')==112,(turn,'shed wool residual threshold')
            call('AbilityEndRound');assert readword(ap+'HP')==112,(turn,'shed wool once')
            for attack,roll,want in [('TACKLE',0,64),('TACKLE',39,64),('TACKLE',40,0),('EARTHQUAKE',0,0),('FIRE_PUNCH',0,64)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'CONTACT_STATIC');rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,'contact static',get(ap+'Status'))
            for target_hp,sub,want in [(0,0,64),(0,1,0),(160,1,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'CONTACT_STATIC');word(tp+'HP',target_hp);put('wCustomTargetHadSub',sub);rng(0);call('AbilityAfterHit')
                assert get(ap+'Status')==want,(turn,target_hp,sub,'static on knockout',get(ap+'Status'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'CHARGE_UP');call('AbilityAfterHit')
            game.memory[addr('turn')]=1-turn;move(1-turn,'THUNDERSHOCK');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==130,(turn,'charge up boost',readword('wDamage'))
            put('wAbilityHit',8);call('AbilityNewAfterAction');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'charge up consumed')
        for turn in (0,1):
            for atk,roll,want in [('BLUFF',0,6),('BLUFF',127,6),('BLUFF',128,7),('WOLF_TERRIFYING',255,6)]:
                ap,tp=init(turn);aid(turn,atk);put('wAbilitySide',turn);rng(roll);call('AbilityWolfEntry');mod='w'+('Player' if turn else 'Enemy')+'MonAttackMod';assert get(mod)==want,(turn,atk,roll,get(mod))
            for attack,actor_ability,want in [('QUICK_ATTACK',None,1),('AQUA_JET',None,1),('TACKLE',None,0),('TACKLE','QUICK_REFLEXES',1),('COUNTER',None,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,actor_ability);aid(1-turn,'PREPARED');rng(0);call('MoveHitTest');assert bool(get('wMoveMissed'))==bool(want),(turn,attack,actor_ability,'prepared',get('wMoveMissed'))
            for attack,want in [('TACKLE',200),('EMBER',100),('SHOCK_FANG',200),('STONE_PRESS',100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HUGE_POWER');word(ap+'Attack',100);word(ap+'Special',100);call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack');assert game.register_file.B==want,(turn,attack,'huge power',game.register_file.B)
        for turn in (0,1):
            for foe in ('HARD_SHELL','IRON_WILL','LEVITATE','IMMUNITY','MULTISCALE','DISCIPLINE','PREPARED','WATER_ABSORB'):
                init(turn);aid(turn,'MOLD_BREAKER');aid(1-turn,foe);put('wStatAbilityGuard',128)
                call('AbilityGet',A=1-turn);assert game.register_file.A==0 and get('wAbilityResolvedExtended')==0,(turn,foe,'Mold Breaker target')
                call('AbilityGet',A=turn);assert game.register_file.A==255 and get('wAbilityResolvedExtended')==ab['MOLD_BREAKER']-255,(turn,foe,'Mold Breaker actor')
                put('wStatAbilityGuard',0);call('AbilityGet',A=1-turn);assert game.register_file.A==(255 if ab[foe]>=256 else ab[foe]),(turn,foe,'Mold Breaker inactive')
            for foe in ('FLAME_BODY','STATIC','PRESSURE','NEUTRALIZING_GAS'):
                init(turn);aid(turn,'MOLD_BREAKER');aid(1-turn,foe);put('wStatAbilityGuard',128)
                call('AbilityGet',A=1-turn);assert game.register_file.A==(255 if ab[foe]>=256 else ab[foe]),(turn,foe,'Mold Breaker preserves ability')
            put('wStatAbilityGuard',0)
        for turn in (0,1):
            for status,want in [(1,0),(3,0),(8,8),(16,16),(32,0),(64,64)]:
                ap,tp=init(turn);aid(1-turn,'SYNCHRONIZE');put(tp+'Status',status);put('wAbilityOldStatus',0);call('AbilitySporeScatter')
                assert get(ap+'Status')==want,(turn,status,'synchronize',get(ap+'Status'))
            for attack,want in [('TACKLE','GHOST'),('GROWL','GHOST'),('EMBER','FIRE'),('QUICK_ATTACK','GHOST')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SHADOW_TOUCH');call('AbilityAttempt')
                assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES[want],(turn,attack,'shadow touch')
        for turn in (0,1):
            for attack,initial,want in [('TACKLE',20,18),('TACKLE',2,0),('TACKLE',1,0),('TACKLE',0xc2,0xc0),('RECOVER',20,19),('THUNDER_WAVE',20,18)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'PRESSURE');put('wPressureEnemyTracked',0)
                if turn:
                    put('wEnemyMoveListIndex',0);put('wEnemyMonPP',initial);put('wEnemyMon1PP',initial);call('AbilityBeforeAction');call('AbilityAttempt')
                    assert get('wEnemyMonPP')==want,(turn,attack,initial,'pressure PP',get('wEnemyMonPP'))
                    assert get('wEnemyMon1PP')==want
                else:
                    put('wPlayerMoveListIndex',0);put('wBattleMonPP',initial);put('wPartyMon1PP',initial);call('AbilityBeforeAction');call('AbilityAttempt');call('DecrementPP',DE=addr('wPlayerSelectedMove'))
                    assert get('wBattleMonPP')==want and get('wPartyMon1PP')==want,(turn,attack,initial,'pressure PP',get('wBattleMonPP'),get('wPartyMon1PP'))
            ap,tp=init(turn);move(turn,'TACKLE');put('wEnemyMonPP',20);call('AbilityBeforeAction');call('AbilityAttempt')
            if turn:assert get('wEnemyMonPP')==20,(turn,'ordinary enemy PP unchanged')
        # An enemy avoids exhausted moves, falls back from AI preferences and
        # eventually uses Struggle. PP persists across a trainer switch-in.
        init(1);aid(0,'PRESSURE');put('wIsInBattle',1);put('wEnemyDisabledMove',0)
        game.memory[addr('wEnemyMonMoves'):addr('wEnemyMonMoves')+4]=[MOVES['TACKLE'],MOVES['GROWL'],0,0]
        game.memory[addr('wEnemyMonPP'):addr('wEnemyMonPP')+4]=[0,3,0,0]
        rng(0,1);call('AbilityPressureSelectEnemy');assert get('wCustomMove')==MOVES['GROWL'] and get('wEnemyMoveListIndex')==1
        game.memory[addr('wEnemyMonPP'):addr('wEnemyMonPP')+4]=[0,0,0,0]
        call('AbilityPressureSelectEnemy');assert get('wCustomMove')==MOVES['STRUGGLE']
        for battle_kind in (1,2):
            init(1);aid(0,'PRESSURE');put('wIsInBattle',battle_kind);put('wTrainerClass',1);put('wPressureEnemyTracked',0);put('wEnemyDisabledMove',0)
            game.memory[addr('wEnemyMonMoves'):addr('wEnemyMonMoves')+4]=[MOVES['TACKLE'],MOVES['GROWL'],0,0]
            game.memory[addr('wEnemyMonPP'):addr('wEnemyMonPP')+4]=[0,3,0,0]
            rng(1);call('SelectEnemyMove');assert get('wEnemySelectedMove')==MOVES['GROWL'],(battle_kind,'live pressure selection',get('wEnemySelectedMove'))
            game.memory[addr('wEnemyMonPP'):addr('wEnemyMonPP')+4]=[0,0,0,0]
            call('SelectEnemyMove');assert get('wEnemySelectedMove')==MOVES['STRUGGLE'],(battle_kind,'live pressure struggle')
        init(1);aid(0,'PRESSURE');move(1,'TACKLE');put('wEnemyMoveListIndex',0);put('wEnemyMonPP',9);put('wEnemyMon1PP',9);put('wPressureEnemyTracked',0);call('AbilityBeforeAction');call('AbilityAttempt')
        assert get('wEnemyMon1PP')==7 and get('wPressureEnemyTracked')==1
        put('wEnemyMonPP',99);call('AbilityPressureRestoreEnemyPP');assert get('wEnemyMonPP')==7
        aid(0,None);move(1,'TACKLE');call('AbilityBeforeAction');call('AbilityAttempt');assert get('wEnemyMonPP')==6 and get('wEnemyMon1PP')==6,('tracked enemy PP after Pressure leaves')
        # Ponyta family: reactive burn, opposing stat changes, speed and hit reactions.
        for turn in (0,1):
            for attack,roll,sub,actor_ability,actor_fire,want in [('TACKLE',0,0,None,False,16),('TACKLE',39,0,None,False,16),('TACKLE',40,0,None,False,0),('EARTHQUAKE',0,0,None,False,16),('FLAMETHROWER',0,0,None,False,0),('TACKLE',0,1,None,False,0),('TACKLE',0,0,'WATER_VEIL',False,0),('TACKLE',0,0,None,True,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,actor_ability);aid(1-turn,'FLAME_BODY');put('wCustomTargetHadSub',sub)
                if actor_fire:put(ap+'Type1',TYPES['FIRE']);put(ap+'Type2',TYPES['FIRE'])
                rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,sub,actor_ability,actor_fire,'flame body',get(ap+'Status'))
            for attack,actor_speed,target_speed,want in [('FLAMETHROWER',101,100,120),('FLAMETHROWER',100,100,100),('FLAMETHROWER',255,256,100),('FLAMETHROWER',256,255,120),('TACKLE',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BLAZING_TRAIL');word(ap+'Speed',actor_speed);word(tp+'Speed',target_speed);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,actor_speed,target_speed,'blazing trail',readword('wDamage'))
            ap,tp=init(turn);move(turn,'EMBER');aid(turn,'BLAZING_TRAIL');word(ap+'Speed',101);word(tp+'Speed',100);put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==120,(turn,'fixed blazing trail')
            for attack,want in [('TACKLE',8),('FLAMETHROWER',7),('GROWL',7)]:
                init(turn);move(turn,attack);aid(turn,'WILD_CHARGE');put('wAbilityHit',8);call('AbilitySandAfterAction');mod='w'+('Enemy' if turn else 'Player')+'MonSpeedMod';assert get(mod)==want,(turn,attack,'wild charge');call('AbilitySandAfterAction');assert get(mod)==want
            for attack,sub,want in [('TACKLE',0,8),('FLAMETHROWER',0,8),('TACKLE',1,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STAMINA');put('wCustomTargetHadSub',sub);call('AbilityAfterHit');mod='w'+('Player' if turn else 'Enemy')+'MonDefenseMod';assert get(mod)==want,(turn,attack,sub,'stamina');call('AbilityAfterHit');assert get(mod)==(9 if not sub else 7)
            # A successful opponent stage increase triggers once; decreases and capped increases do not.
            for delta,stage,want in [(1,7,8),(-1,7,7),(1,13,7)]:
                init(turn);aid(1-turn,'COMPETITIVE');put('wCustomSide',turn);put('wCustomStat',1);put('wCustomDelta',delta&255);put('w'+('Enemy' if turn else 'Player')+'MonDefenseMod',stage);call('CustomChangeStage');mod='w'+('Player' if turn else 'Enemy')+'MonAttackMod';assert get(mod)==want,(turn,delta,stage,'competitive',get(mod));call('CustomChangeStage');assert get(mod)==want
            # Both holders may react once without looping or corrupting the original stage change.
            init(turn);aid(turn,'COMPETITIVE');aid(1-turn,'COMPETITIVE');put('wCustomSide',turn);put('wCustomStat',1);put('wCustomDelta',1);call('CustomChangeStage');assert get('wPlayerMonAttackMod')==8 and get('wEnemyMonAttackMod')==8 and get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==8,(turn,'double competitive')
            # Entry abilities such as Tailwind also raise a stage.
            init(turn);aid(turn,'TAILWIND');aid(1-turn,'COMPETITIVE');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'entry competitive')
            # A defending Stamina holder's increase is visible to opposing Competitive.
            init(turn);move(turn,'TACKLE');aid(turn,'COMPETITIVE');aid(1-turn,'STAMINA');call('AbilityAfterHit');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==8
            # Real legacy stat-up move and a multi-stat custom move each trigger exactly once.
            patches={}
            for n in ('PlayCurrentMoveAnimation','PrintStatText','DelayFrames'):
                bank,address=syms[n];patches[n]=game.memory[bank,address];patch(n,[0xc9])
            init(turn);move(turn,'SWORDS_DANCE');aid(1-turn,'COMPETITIVE');call('JumpMoveEffect');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'legacy competitive')
            init(turn);move(turn,'SWORDS_DANCE');aid(1-turn,'COMPETITIVE');put('w'+('Enemy' if turn else 'Player')+'MonAttackMod',13);call('JumpMoveEffect');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7,(turn,'capped legacy competitive')
            init(turn);move(turn,'BULK_UP');aid(1-turn,'COMPETITIVE');call('_JumpMoveEffect');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'bulk up competitive')
            # Psych Up can raise several stages at once, but Competitive still triggers once.
            init(turn);move(turn,'PSYCH_UP');aid(1-turn,'COMPETITIVE');put('w'+('Player' if turn else 'Enemy')+'MonDefenseMod',9);put('w'+('Player' if turn else 'Enemy')+'MonSpeedMod',9);call('UtilityPsychUp');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'psych up competitive')
            for n,original in patches.items():
                bank,address=syms[n];game.memory[bank,address]=original
        # Slowpoke / Slowbro: both sides and ordinary/custom stat changes.
        patches={}
        for n in ('PlayCurrentMoveAnimation','PrintStatText','DelayFrames','MoveHitTest','UpdateLoweredStatDone'):
            bank,address=syms[n];patches[n]=game.memory[bank,address];patch(n,[0xc9])
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            target='w'+('Player' if turn else 'Enemy')
            for delta,stage,want in [(1,7,9),(2,7,11),(-1,7,5),(-2,7,3),(2,12,13),(-2,2,1)]:
                init(turn);aid(turn,'SIMPLE');put('wCustomSide',turn);put('wCustomStat',0);put('wCustomDelta',delta&255);put(actor+'MonAttackMod',stage)
                call('CustomChangeStage');assert get(actor+'MonAttackMod')==want,(turn,delta,stage,get(actor+'MonAttackMod'))
                assert get('wCustomDelta')==delta&255
            for attack,want in [('SWORDS_DANCE',11),('GROWL',5)]:
                init(turn);move(turn,attack);side=turn if attack=='SWORDS_DANCE' else 1-turn;aid(side,'SIMPLE')
                call('JumpMoveEffect' if attack=='SWORDS_DANCE' else 'StatModifierDownEffect')
                assert get(('wEnemyMonAttackMod' if side else 'wPlayerMonAttackMod'))==want,(turn,attack,get(('wEnemyMonAttackMod' if side else 'wPlayerMonAttackMod')))
                if attack=='SWORDS_DANCE':assert get(actor+'MonDefenseMod')==5,(turn,'Simple doubles Swords Dance defense drop')
            # Patient applies only after the opposing side has completed an action.
            for acted,want in [(0,100),(1<<turn,100),(1<<(1-turn),120)]:
                init(turn);move(turn,'TACKLE');aid(turn,'PATIENT');put('wPatientActed',acted);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,acted,readword('wDamage'))
            init(turn);aid(turn,'PATIENT');put('wPatientActed',1<<(1-turn));put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==120
            init(turn);call('AbilityPatientMarkAction');assert get('wPatientActed')==1<<turn;call('SequenceNewRound');assert get('wPatientActed')==0
            if turn:
                init(turn);move(turn,'TACKLE');aid(turn,'PATIENT');put('wActionResultOrTookBattleTurn',1);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120
            # Oblivious blocks confusion and flinch on the existing Steadfast paths.
            init(turn);aid(turn,'OBLIVIOUS');put(actor+'BattleStatus1',0x88);call('AbilitySteadfastActor');assert get(actor+'BattleStatus1')&0x88==0
            init(turn);aid(1-turn,'OBLIVIOUS');move(turn,'CONFUSE_RAY');call('AbilitySteadfastDirectCheck');assert get('wAbilityCheckResult')==1
            # Unaware uses neutral offense for positive boosts, but not drops.
            for attack in ('TACKLE','EMBER','PSYSHOCK'):
                for stage,stat in [(7,100),(9,200),(5,50)]:
                    ap,tp=init(turn);move(turn,attack);aid(1-turn,'UNAWARE');put(actor+'MonAttackMod',stage);put(actor+'MonSpecialMod',stage);word(ap+'Attack',stat);word(ap+'Special',stat)
                    call('BankedEnemyDamageVars' if turn else 'BankedPlayerDamageVars')
                    # The exported offense byte is H_MULTIPLICAND+1.
                    offense=game.memory[0xff97]
                    assert offense==(50 if stage==5 else 100),(turn,attack,stage,offense)
                    assert get(actor+'MonAttackMod')==stage and get(actor+'MonSpecialMod')==stage and readword(ap+'Attack')==stat and readword(ap+'Special')==stat
            # A positive Attack stage must not alter a negative Special stage,
            # and burn still halves the neutralized Attack.
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'UNAWARE');put(actor+'MonAttackMod',9);put(actor+'MonSpecialMod',5);word(ap+'Attack',100);word(ap+'Special',37);put(ap+'Status',16)
            call('UnawareBegin');assert readword(ap+'Attack')==50 and readword(ap+'Special')==37,(turn,readword(ap+'Attack'),readword(ap+'Special'));call('UnawareEnd')
            assert readword(ap+'Attack')==100 and readword(ap+'Special')==37
        for n,original in patches.items():
            bank,address=syms[n];game.memory[bank,address]=original
        # Magnemite / Magneton abilities on both sides.
        patches={}
        for n in ('PlayCurrentMoveAnimation','PrintStatText','DelayFrames','PrintNothingHappenedText'):
            bank,address=syms[n];patches[n]=game.memory[bank,address];patch(n,[0xc9])
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            target='w'+('Player' if turn else 'Enemy')
            # Thunderbolt has 15 max PP; each PP Up adds 3.
            for ups,pp,want in [(0,7,100),(0,8,120),(1,9,100),(1,10,120),(3,12,100),(3,13,120)]:
                ap,tp=init(turn);move(turn,'THUNDERBOLT');aid(turn,'BATTERY');put(ap+'Moves',MOVES['THUNDERBOLT']);put(ap+'PP',(ups<<6)|pp);put('wAbilityPPLeft',pp);word('wDamage',100)
                call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,ups,pp,readword('wDamage'))
            # A transformed user's copied moves always have maximum 5 PP.
            ap,tp=init(turn);move(turn,'THUNDERBOLT');aid(turn,'BATTERY');put(actor+'BattleStatus3',8)
            for pp,want in [(2,100),(3,120)]:
                put('wAbilityPPLeft',pp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'transformed PP',pp)
            # An Electric attack arms the next; intervening other moves do not consume it.
            ap,tp=init(turn);aid(turn,'CHAIN_REACTION');move(turn,'THUNDERBOLT');put('wAbilityHit',8);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
            call('AbilityRolloutAfterAction');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120
            move(turn,'TACKLE');call('AbilityRolloutAfterAction');move(turn,'THUNDERBOLT');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120
            put('wAbilitySide',turn);call('AbilityEntry');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
            # Only a surviving target hit by a special attack gets Overload, once per battle.
            for attack,want in [('TACKLE',7),('EMBER',8)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'OVERLOAD');call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want,(turn,attack,get(target+'MonSpecialMod'))
                put('wAbilityHit',0);call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want
            # A fainted field holder cannot prevent stage increases.
            ap,tp=init(turn);aid(1-turn,'MAGNETIC_FIELD');word(tp+'HP',0);put('wCustomSide',turn);put('wCustomStat',2);put('wCustomDelta',1);call('CustomChangeStage');assert get(actor+'MonSpeedMod')==8
            for stat,delta,want in [(2,1,7),(5,1,7),(0,1,8),(2,-1,6),(5,-1,6)]:
                init(turn);aid(1-turn,'MAGNETIC_FIELD');put('wCustomSide',turn);put('wCustomStat',stat);put('wCustomDelta',delta&255);call('CustomChangeStage')
                name=actor+'Mon'+('Attack','Defense','Speed','Special','Accuracy','Evasion')[stat]+'Mod';assert get(name)==want,(turn,stat,delta,get(name))
            for attack,stat in [('AGILITY','Speed'),('MINIMIZE','Evasion')]:
                init(turn);move(turn,attack);aid(1-turn,'MAGNETIC_FIELD');call('StatModifierUpEffect');assert get(actor+'Mon'+stat+'Mod')==7,(turn,attack)
            init(turn);move(turn,'PSYCH_UP');aid(1-turn,'MAGNETIC_FIELD');put(target+'MonSpeedMod',10);put(target+'MonEvasionMod',10);put(target+'MonDefenseMod',9);call('UtilityPsychUp')
            assert get(actor+'MonSpeedMod')==7 and get(actor+'MonEvasionMod')==7 and get(actor+'MonDefenseMod')==9,(turn,'psych up')
        for n,original in patches.items():
            bank,address=syms[n];game.memory[bank,address]=original
        # Farfetch'd's five abilities: both actor sides and exact boundaries.
        move_rows=re.findall(r'^\s*move (\w+),\s*\w+,\s*\d+,\s*\w+,\s*(\d+),',(ROOT/'data/moves.asm').read_text(),re.M)
        precision_names={name for name,accuracy in move_rows if int(accuracy)==95}
        move_list=(ROOT/'data/farfetch_ability_moves.asm').read_text().split('AbilityPrecisionMoves:')[1].split('$ff')[0]
        assert {n.strip() for n in move_list.replace('db','').replace('\n','').split(',') if n.strip()}==precision_names
        far_patches={}
        for n in ('MoveHitTest','CantLowerAnymore','UpdateLoweredStatDone'):
            bank,address=syms[n];far_patches[n]=game.memory[bank,address];patch(n,[0xc9])
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for foe,want in [('PIDGEY',100),('FARFETCHD',100),('PIDGEOT',120)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'UNDERDOG');put(ap+'Species',ids['FARFETCHD']);put(tp+'Species',ids[foe]);word('wDamage',100);call('AbilityModifyDamage')
                assert readword('wDamage')==want,(turn,foe,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'UNDERDOG');put(ap+'Species',ids['FARFETCHD']);put(tp+'Species',ids['PIDGEOT']);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==120
            for stat,delta,side,want in [(0,-1,1-turn,7),(1,-1,1-turn,7),(2,-1,1-turn,6),(0,1,1-turn,8),(0,-1,turn,6)]:
                init(turn);aid(side,'UNYIELDING');put('wCustomSide',side);put('wCustomStat',stat);put('wCustomDelta',delta&255);call('CustomChangeStage')
                name=('wEnemy' if side else 'wPlayer')+'Mon'+('Attack','Defense','Speed')[stat]+'Mod';assert get(name)==want,(turn,stat,delta,side,get(name))
            for attack,stat in [('GROWL','Attack'),('LEER','Defense')]:
                init(turn);move(turn,attack);aid(1-turn,'UNYIELDING');call('StatModifierDownEffect');assert get(target+'Mon'+stat+'Mod')==7,(turn,attack)
            for hp,critical,want in [(80,1,96),(155,1,160),(80,0,80),(0,1,0)]:
                ap,tp=init(turn);aid(turn,'TASTY_LEEK');word(ap+'HP',hp);put('wCriticalHitOrOHKO',critical);call('AbilityTastyLeek');assert readword(ap+'HP')==want,(turn,hp,critical,readword(ap+'HP'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'TASTY_LEEK');word(ap+'HP',80);put('wCriticalHitOrOHKO',1);call('AbilityAfterHit');assert readword(ap+'HP')==96
            for attack,want in [('TACKLE',120),('CUT',120),('SLASH',100),('CONFUSE_RAY',120)]:
                init(turn);move(turn,attack);aid(turn,'PRECISION');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            init(turn);move(turn,'TACKLE');aid(turn,'PRECISION');call('CalcHitChance');assert get(actor+'MoveAccuracy')==255,(turn,get(actor+'MoveAccuracy'))
            for attack,base,want in [('CUT',20,58),('SLASH',240,255),('TACKLE',20,20)]:
                init(turn);move(turn,attack);aid(turn,'RAZOR_EDGE');put('wNatureResult',base);call('AbilityRuthless');assert get('wNatureResult')==want,(turn,attack,get('wNatureResult'))
        for n,original in far_patches.items():
            bank,address=syms[n];game.memory[bank,address]=original
        # Doduo and Dodrio each have their own first slot.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for value in (0,51,52,127,128,254,255):
                init(turn);aid(turn,'TWIN_BEAKS');rng(value);call('MeasuredEffectRandom');assert game.register_file.A==value//2,(turn,value,game.register_file.A)
            for roll,changed in [(153,True),(154,False)]:
                ap,tp=init(turn);move(turn,'SCALD');aid(turn,'TWIN_BEAKS');rng(roll);call('UtilityHitEffect');assert bool(get(tp+'Status')&16)==changed,(turn,'twin beaks',roll)
            for attack,roll,want in [('BARRAGE',0,3),('BARRAGE',1,3),('BARRAGE',3,5),('DOUBLESLAP',0,2),('TRIPLE_KICK',0,3)]:
                init(turn);move(turn,attack);aid(turn,'TRIPLE_THREAT');rng(roll);call('TwoToFiveAttacksEffect');assert get(actor+'NumHits')==want,(turn,attack,roll,get(actor+'NumHits'))
            init(turn);move(turn,'TRIPLE_KICK');aid(turn,'TRIPLE_THREAT');rng(255);call('SequenceTripleAccuracy');assert get('wMoveMissed')==0
            for attack,want in [('BITE',0),('PSYBEAM',1)]:
                init(turn);move(turn,attack);aid(1-turn,'HEADSTRONG');call('AbilityEffectGate');assert get('wAbilityCheckResult')==want,(turn,attack)
            for attack,speed,foespeed,want in [('TACKLE',101,100,120),('TACKLE',100,100,100),('TACKLE',99,100,100),('EMBER',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'STAMPEDE');word(ap+'Speed',speed);word(tp+'Speed',foespeed);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,speed,foespeed,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'STAMPEDE');word(ap+'Speed',101);word(tp+'Speed',100);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==120
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'BIRD_RELENTLESS');slot=addr('wRolloutStacks')+turn
            for count in range(4):
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100+count*10,(turn,count,readword('wDamage'))
                # Multiple hits within one attack do not increase its boost.
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100+count*10
                put('wAbilityHit',8);call('AbilityRolloutAfterAction');assert game.memory[slot]==min(3,count+1)
            put('wAbilitySide',1-turn);call('AbilityEntry');assert game.memory[slot]==3
            put('wAbilityHit',8);move(turn,'GROWL');call('AbilityRolloutAfterAction');assert game.memory[slot]==0
            move(turn,'TACKLE');game.memory[slot]=2;put('wMoveMissed',1);call('AbilityRolloutAfterAction');assert game.memory[slot]==0
            init(turn);aid(turn,'HEADSTRONG');put(actor+'BattleStatus1',0x88);call('AbilitySteadfastActor');assert get(actor+'BattleStatus1')&0x88==8
            init(turn);move(turn,'CONFUSE_RAY');aid(1-turn,'HEADSTRONG');call('AbilitySteadfastDirectCheck');assert get('wAbilityCheckResult')==1
            for attack,want in [('PSYCHIC_M',75),('EMBER',100)]:
                init(turn);move(turn,attack);aid(1-turn,'HEADSTRONG');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
                init(turn);move(turn,attack);aid(1-turn,'HEADSTRONG');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed',readword('wDamage'))
        # Seel / Dewgong: normal moves change type before damage and STAB.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,expected_type,damage in [('TACKLE','ICE',120),('ICE_BEAM','ICE',100),('GROWL','NORMAL',100),('EMBER','FIRE',100)]:
                init(turn);move(turn,attack);aid(turn,'REFRIGERATE');call('AbilityAttempt');assert get(actor+'MoveType')==TYPES[expected_type],(turn,attack,get(actor+'MoveType'))
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==damage,(turn,attack,readword('wDamage'))
            ap,tp=init(turn);move(turn,'FACADE');aid(turn,'REFRIGERATE');call('AbilityAttempt');put(ap+'Status',16);word(ap+'Attack',50);word(ap+'Special',150);put('wCustomSide',turn);put('wCustomMove',MOVES['FACADE']);put('wCustomStat',3);call('ConditionalOffense');assert game.register_file.HL==150,(turn,'ice facade uses Special')
            for attack,want in [('EMBER',50),('ICE_BEAM',100),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(1-turn,'BLUBBER');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
                init(turn);move(turn,attack);aid(1-turn,'BLUBBER');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed')
            for attack,t1,t2,want in [('ICE','WATER','WATER',20),('ICE','WATER','GRASS',40),('ICE','WATER','ICE',10),('FIRE','WATER','WATER',5)]:
                ap,tp=init(turn);aid(turn,'ICEBREAKER');put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType')
                assert readword('wDamage')==want*10 and get('wDamageMultipliers')==want,(turn,attack,t1,t2,readword('wDamage'),get('wDamageMultipliers'))
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,attack,t1,t2,'AI')
            for attack,want in [('ICE_BEAM',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'SNOW_VEIL');put('wAbilityHit',8);call('AbilitySandAfterAction');assert get(actor+'MonEvasionMod')==want,(turn,attack)
                call('AbilitySandAfterAction');assert get(actor+'MonEvasionMod')==want
        # Blubber HP scaling uses persistent slot 1 and recalculates on capsules.
        for species in ('SEEL','DEWGONG'):
            for nature in (0,33,195):
                root='wPartyMon1';game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,species,2,nature);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root));call('NatureMigrateOne');base=readword(root+'MaxHP')
                metadata(root,species,1,nature);call('NatureMigrateOne');assert readword(root+'MaxHP')==base*120//100,(species,nature,base,readword(root+'MaxHP'))
                expected=readword(root+'MaxHP');word(root+'HP',expected-20);call('NatureMigrateOne');assert readword(root+'HP')==expected-20
                word(root+'HP',0);rng(1);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==base and readword(root+'HP')==0 and get(root+'CatchRate')==nature,(species,nature,'capsule')
                word(root+'HP',base-20);rng(0);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==base*120//100 and readword(root+'HP')==base*120//100-20,(species,nature,'gain blubber')
        maxima=[]
        for slot in (2,1):
            put('wEnemyMonSpecies2',ids['SEEL']);put('wCurEnemyLVL',20);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',slot)
            game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0);call('LoadEnemyMonData');maxima.append(readword('wEnemyMonMaxHP'))
        assert maxima[1]==maxima[0]*120//100,('wild Blubber',maxima)
        put('wPartyCount',0);put('wMonDataLocation',0x80);put('wcf91',ids['SEEL']);put('wCurEnemyLVL',20);call('AddPartyMon')
        assert get('wPartyMon1Type1')>>5==1 and readword('wPartyMon1MaxHP')==maxima[1],('caught Blubber',maxima,readword('wPartyMon1MaxHP'))
        # Grimer / Muk: poison rolls, either-side healing, and physical reactions.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,roll,sub,target_ability,poison_type,want in [('EARTHQUAKE',0,0,None,False,8),('EARTHQUAKE',59,0,None,False,8),('EARTHQUAKE',60,0,None,False,0),('TACKLE',0,0,None,False,0),('EARTHQUAKE',0,1,None,False,0),('EARTHQUAKE',0,0,'SHIELD_DUST',False,0),('EARTHQUAKE',0,0,'IMMUNITY',False,0),('EARTHQUAKE',0,0,None,True,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'CONTAMINATION');aid(1-turn,target_ability);put('wCustomTargetHadSub',sub)
                if poison_type:put(tp+'Type1',TYPES['POISON']);put(tp+'Type2',TYPES['POISON'])
                rng(roll);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,roll,sub,target_ability,poison_type,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'BONEMERANG');aid(turn,'CONTAMINATION');rng(60,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(tp+'Status')==0 and state['index']==1,(turn,'contamination rolls once per move')
            for own,other,foehp,hp,want in [(0,0,160,80,80),(8,0,160,80,90),(0,8,160,80,90),(8,8,160,80,90),(8,0,0,80,90),(0,8,0,80,80),(8,0,160,0,0),(8,0,160,155,160)]:
                ap,tp=init(turn);aid(turn,'GRIMER_TOXIC_WASTE');put(ap+'Status',own);put(tp+'Status',other);word(ap+'HP',hp);word(tp+'HP',foehp);put('wResidualRoundDone',0);call('AbilityEndRound')
                assert readword(ap+'HP')==want,(turn,own,other,foehp,hp,readword(ap+'HP'))
            # The existing Gloom and Venonat variants only check the opponent.
            for old_ability in ('TOXIC_WASTE','POISON_ABSORB'):
                ap,tp=init(turn);aid(turn,old_ability);put(ap+'Status',8);word(ap+'HP',80);put('wResidualRoundDone',0);call('AbilityEndRound');assert readword(ap+'HP')==80,(turn,old_ability)
            for attack,roll,sub,hp,want in [('TACKLE',0,0,160,6),('EARTHQUAKE',39,0,160,6),('TACKLE',40,0,160,7),('EMBER',0,0,160,7),('TACKLE',0,1,160,7),('TACKLE',0,0,0,6)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'STICKY_BODY');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);rng(roll);call('AbilityAfterHit');assert get(actor+'MonSpeedMod')==want,(turn,attack,roll,sub,hp,get(actor+'MonSpeedMod'))
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(1-turn,'STICKY_BODY');rng(0,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(actor+'MonSpeedMod')==5,(turn,'sticky body per hit')
            for attack,want in [('TACKLE',75),('KARATE_CHOP',75),('EMBER',100),('PSYCHIC_M',100)]:
                init(turn);move(turn,attack);aid(1-turn,'SOFT_BODY');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'soft body',readword('wDamage'))
                init(turn);move(turn,attack);aid(1-turn,'SOFT_BODY');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed soft body')
        # Shellder and Cloyster use all five ability slots on both sides.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,roll,want in [('BARRAGE',0,5),('BARRAGE',1,5),('BARRAGE',255,5),('DOUBLESLAP',0,2),('TWINEEDLE',0,2),('TRIPLE_KICK',0,3)]:
                init(turn);move(turn,attack);aid(turn,'SKILL_LINK');rng(roll);call('TwoToFiveAttacksEffect');assert get(actor+'NumHits')==want,(turn,attack,roll,get(actor+'NumHits'))
            init(turn);move(turn,'TRIPLE_KICK');aid(turn,'SKILL_LINK');rng(255);call('SequenceTripleAccuracy');assert get('wMoveMissed')==0
            for attack,holderhp,sub,actor_ability,actorhp,want in [('TACKLE',160,0,None,80,70),('EARTHQUAKE',160,0,None,80,70),('EMBER',160,0,None,80,80),('TACKLE',0,0,None,80,70),('TACKLE',160,1,None,80,80),('TACKLE',160,0,'MAGIC_GUARD',80,80),('TACKLE',160,0,None,5,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'SPIKED_SHELL');aid(turn,actor_ability);put('wCustomTargetHadSub',sub);word(ap+'HP',actorhp);word(tp+'HP',holderhp);call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,attack,holderhp,sub,actor_ability,actorhp,readword(ap+'HP'))
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(1-turn,'SPIKED_SHELL');word(ap+'HP',80);call('AbilityAfterHit');call('AbilityAfterHit');assert readword(ap+'HP')==60,(turn,'spiked shell per hit')
            for attack,want in [('TACKLE',100),('EARTHQUAKE',100),('EMBER',80),('PSYCHIC_M',80)]:
                init(turn);move(turn,attack);aid(1-turn,'DEEPSEA_PEARL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
                init(turn);move(turn,attack);aid(1-turn,'DEEPSEA_PEARL');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed')
            for attack,expected_type,damage in [('TACKLE','WATER',120),('WATER_GUN','WATER',100),('GROWL','NORMAL',100),('EMBER','FIRE',100)]:
                init(turn);move(turn,attack);aid(turn,'LIQUIDATE');call('AbilityAttempt');assert get(actor+'MoveType')==TYPES[expected_type],(turn,attack,get(actor+'MoveType'))
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==damage,(turn,attack,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'LIQUIDATE');call('AbilityAttempt');put(ap+'Type1',TYPES['WATER']);put(ap+'Type2',TYPES['WATER']);put(tp+'Type1',TYPES['FIRE']);put(tp+'Type2',TYPES['FIRE']);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==300 and get('wDamageMultipliers')==0x94,(turn,'liquidate STAB')
            ap,tp=init(turn);move(turn,'FACADE');aid(turn,'LIQUIDATE');call('AbilityAttempt');put(ap+'Status',16);word(ap+'Attack',50);word(ap+'Special',150);put('wCustomSide',turn);put('wCustomMove',MOVES['FACADE']);put('wCustomStat',3);call('ConditionalOffense');assert game.register_file.HL==150,(turn,'water facade uses Special')
        # Gastly / Haunter / Gengar, including their distinct evolution slots.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,want in [('GROWL',1),('CONFUSE_RAY',1),('METRONOME',1),('TACKLE',0),('BIDE',0),('QUICK_ATTACK',1)]:
                init(turn);move(turn,attack);aid(turn,'PRANKSTER');put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==want,(turn,attack,game.register_file.A)
            init(turn);aid(turn,'PRANKSTER');put(actor+'SelectedMove',255);put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==0,(turn,'no action priority')
            for status,want in [(0,100),(1,120),(7,120),(8,100)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'NOCTURNAL');put(tp+'Status',status);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,status,readword('wDamage'))
                ap,tp=init(turn);move(turn,'SONICBOOM');aid(turn,'NOCTURNAL');put(tp+'Status',status);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,status,'fixed nocturnal')
            for attack,roll,sub,attacker_ability,want in [('TACKLE',0,0,None,6),('EARTHQUAKE',59,0,None,6),('TACKLE',60,0,None,7),('EMBER',0,0,None,7),('TACKLE',0,1,None,7),('TACKLE',0,0,'KEEN_EYE',7),('TACKLE',0,0,'CLEAR_BODY',7)]:
                init(turn);move(turn,attack);aid(1-turn,'GAS_BODY');aid(turn,attacker_ability);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(actor+'MonAccuracyMod')==want,(turn,attack,roll,sub,attacker_ability,get(actor+'MonAccuracyMod'))
            for attack,roll,sub,actorhp,want in [('TACKLE',0,0,160,True),('EARTHQUAKE',39,0,160,True),('TACKLE',40,0,160,False),('EMBER',0,0,160,False),('TACKLE',0,1,160,False),('TACKLE',0,0,0,False)]:
                ap,tp=init(turn);call('ResidualClearAll');move(turn,attack);aid(1-turn,'CURSED_TOUCH');put('wCustomTargetHadSub',sub);word(ap+'HP',actorhp);rng(roll);call('AbilityAfterHit');res='wEnemyResidual' if turn else 'wPlayerResidual';assert bool(get(res)&2)==want,(turn,attack,roll,sub,actorhp,get(res))
            for roll,sub,known,already,want in [(0,0,True,False,True),(59,0,True,False,True),(60,0,True,False,False),(0,1,True,False,False),(0,0,False,False,False),(0,0,True,True,False)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'CURSED_BODY');put('wCustomTargetHadSub',sub);game.memory[addr(ap+'Moves'):addr(ap+'Moves')+4]=[MOVES['GROWL'],MOVES['EMBER'],MOVES['TACKLE'] if known else MOVES['CUT'],0]
                disabled=actor+'DisabledMove';number=actor+'DisabledMoveNumber';put(disabled,0x21 if already else 0);put(number,MOVES['EMBER'] if already else 0);rng(roll,3);call('AbilityAfterHit')
                assert (get(disabled)==0x35 and get(number)==MOVES['TACKLE'])==want,(turn,roll,sub,known,already,get(disabled),get(number))
                if already:assert get(disabled)==0x21 and get(number)==MOVES['EMBER']
            # Mind Games triggers only on new confusion, once per holder/battle.
            for previously,want in [(0,8),(128,7)]:
                init(turn);move(turn,'CONFUSE_RAY');aid(turn,'MIND_GAMES');put(target+'BattleStatus1',previously);call('AbilityBeforeAction');call('AbilityAttempt');put(target+'BattleStatus1',128);call('AbilityAfterAction');assert get(actor+'MonSpecialMod')==want,(turn,previously,get(actor+'MonSpecialMod'))
                put(target+'BattleStatus1',0);call('AbilityBeforeAction');call('AbilityAttempt');put(target+'BattleStatus1',128);call('AbilityAfterAction');assert get(actor+'MonSpecialMod')==8,(turn,'mind games once')
        # Onix: separate once-per-battle Sturdy and permanent stat scaling.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,own,foe,want in [('ROCK_THROW',101,100,120),('ROCK_THROW',100,100,100),('ROCK_THROW',255,256,100),('ROCK_THROW',256,255,120),('TACKLE',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'CRUSHING_WEIGHT');word(ap+'Defense',own);word(tp+'Defense',foe);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,own,foe,readword('wDamage'))
            ap,tp=init(turn);aid(turn,'COLOSSAL_SIZE');word(ap+'Speed',101);put(actor+'BattleStatus3',8);put('wAbilitySide',turn);call('AbilityOneSpeed');assert game.register_file.HL==75,(turn,'transformed colossal speed',game.register_file.HL)
            for hp,maximum,damage,sub,want in [(160,160,160,0,159),(159,160,160,0,160),(160,160,159,0,159),(160,160,160,1,160)]:
                ap,tp=init(turn);aid(1-turn,'ONIX_STURDY');word(tp+'HP',hp);word(tp+'MaxHP',maximum);word('wDamage',damage);put('wCustomTargetHadSub',sub);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==want,(turn,hp,damage,sub,readword('wDamage'))
            ap,tp=init(turn);aid(1-turn,'ONIX_STURDY');word('wDamage',65535);put('wCriticalHitOrOHKO',2);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==159 and get('wCriticalHitOrOHKO')==0,(turn,'sturdy OHKO')
            word('wDamage',65535);put('wCriticalHitOrOHKO',2);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==65535 and get('wCriticalHitOrOHKO')==2,(turn,'spent sturdy OHKO')
            ap,tp=init(turn);aid(1-turn,'ONIX_STURDY');word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==159
            word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==200,(turn,'sturdy once')
            put('wAbilitySide',1-turn);call('AbilityEntry');word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==200,(turn,'sturdy survives switch')
            party_index='wPlayerMonNumber' if turn else 'wEnemyMonPartyPos';put(party_index,1);call('AbilityEntry');word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==159,(turn,'sturdy per pokemon')
            put(party_index,0);word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==200,(turn,'first holder remains spent')
            for attack,roll,sub,holder,want in [('EARTHQUAKE',0,0,None,6),('EARTHQUAKE',39,0,None,6),('EARTHQUAKE',40,0,None,7),('TACKLE',0,0,None,7),('EARTHQUAKE',0,1,None,7),('EARTHQUAKE',0,0,'SHIELD_DUST',7),('EARTHQUAKE',0,0,'CLEAR_BODY',7)]:
                init(turn);move(turn,attack);aid(turn,'EARTHSHAKER');aid(1-turn,holder);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,roll,sub,holder,get(target+'MonSpeedMod'))
            init(turn);move(turn,'BONEMERANG');aid(turn,'EARTHSHAKER');rng(40,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(target+'MonSpeedMod')==7 and state['index']==1,(turn,'earthshaker once per attack')
            for attack,hp,roll,foe_type,offense_ability,want,missed in [('EARTHQUAKE',80,0,'NORMAL',None,120,2),('EARTHQUAKE',150,0,'NORMAL',None,160,2),('TACKLE',80,0,'NORMAL',None,80,0),('FISSURE',80,255,'NORMAL',None,80,1),('FISSURE',80,255,'NORMAL','NO_GUARD',120,2)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,offense_ability);aid(1-turn,'EARTH_EATER');word(tp+'HP',hp);put(tp+'Type1',TYPES[foe_type]);put(tp+'Type2',TYPES[foe_type]);rng(roll);call('MoveHitTest')
                assert readword(tp+'HP')==want and get('wMoveMissed')==missed,(turn,attack,hp,roll,offense_ability,readword(tp+'HP'),get('wMoveMissed'))
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(1-turn,'EARTH_EATER');word(tp+'HP',80);put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==0
        # Colossal Size is reflected in saved max HP and Speed, including capsules.
        for nature in (0,33,195):
            root='wPartyMon1';game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,'ONIX',1,nature);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root));call('NatureMigrateOne');basehp=readword(root+'MaxHP');basespeed=readword(root+'Speed')
            metadata(root,'ONIX',2,nature);call('NatureMigrateOne');assert readword(root+'MaxHP')==basehp*125//100 and readword(root+'Speed')==max(1,basespeed*75//100),(nature,basehp,basespeed,readword(root+'MaxHP'),readword(root+'Speed'))
            boosted=readword(root+'MaxHP');word(root+'HP',boosted-20);rng(0);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==basehp and readword(root+'Speed')==basespeed and readword(root+'HP')==max(1,basehp-20),(nature,'leave colossal')
            rng(1);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==boosted and readword(root+'Speed')==max(1,basespeed*75//100),(nature,'gain colossal')
        metadata('wPartyMon1','ONIX',2);word('wNatureInputHL',addr('wPartyMon1')+16)
        for stat,value,want in [(1,900,999),(1,100,125),(4,1,1),(4,101,75),(4,999,749)]:
            game.memory[addr('wNatureInputBC')+1]=stat;game.memory[0xff97:0xff99]=[value>>8,value&255];call('AbilityAncientHP');got=game.memory[0xff97]*256+game.memory[0xff98];assert got==want,(stat,value,got)
        maxima=[]
        for slot in (1,2):
            put('wEnemyMonSpecies2',ids['ONIX']);put('wCurEnemyLVL',20);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',slot);game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0);call('LoadEnemyMonData');maxima.append((readword('wEnemyMonMaxHP'),readword('wEnemyMonSpeed')))
        assert maxima[1]==(maxima[0][0]*125//100,max(1,maxima[0][1]*75//100)),('wild colossal',maxima)
        put('wPartyCount',0);put('wMonDataLocation',0x80);put('wcf91',ids['ONIX']);put('wCurEnemyLVL',20);call('AddPartyMon');assert get('wPartyMon1Type1')>>5==2 and (readword('wPartyMon1MaxHP'),readword('wPartyMon1Speed'))==maxima[1],('caught colossal',maxima)
        # Drowzee / Hypno: both sides, sleep boundaries and round timing.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for status,targethp,holderhp,protect,want in [(2,80,160,None,70),(7,5,160,None,0),(0,80,160,None,80),(2,80,0,None,80),(2,0,160,None,0),(2,80,160,'MAGIC_GUARD',80)]:
                ap,tp=init(turn);aid(turn,'NIGHTMARE');aid(1-turn,protect);put(tp+'Status',status);word(tp+'HP',targethp);word(ap+'HP',holderhp);put('wResidualRoundDone',0);call('AbilityEndRound');assert readword(tp+'HP')==want,(turn,status,targethp,holderhp,protect,readword(tp+'HP'))
            ap,tp=init(turn);call('ResidualClearAll');aid(turn,'NIGHTMARE');put(tp+'Status',2);word(tp+'HP',80);put('wResidualRoundDone',0);call('AbilityEndRound');call('ResidualEndRound');call('AbilityEndRound');assert readword(tp+'HP')==70,(turn,'nightmare once per round',readword(tp+'HP'))
            for attack,roll,sub,protection,status,want in [('EARTHQUAKE',0,0,None,0,2),('EARTHQUAKE',39,0,None,0,2),('EARTHQUAKE',40,0,None,0,0),('TACKLE',0,0,None,0,0),('EARTHQUAKE',0,1,None,0,0),('EARTHQUAKE',0,0,'SHIELD_DUST',0,0),('EARTHQUAKE',0,0,None,8,8)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SANDMAN');aid(1-turn,protection);put('wCustomTargetHadSub',sub);put(tp+'Status',status);rng(roll,2);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,roll,sub,protection,status,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'BONEMERANG');aid(turn,'SANDMAN');rng(40,0,2);call('AbilityAfterHit');call('AbilityAfterHit');assert get(tp+'Status')==0 and state['index']==1,(turn,'sandman rolls once per attack')
            # A successful sleep gets one extra count; a maxed counter is pending.
            for before,after,want,pending in [(0,2,3,False),(0,6,7,False),(0,7,7,True),(3,3,3,False)]:
                ap,tp=init(turn);move(turn,'HYPNOSIS');aid(turn,'DEEP_SLEEP');put(tp+'Status',before);call('AbilityBeforeAction');call('AbilityAttempt');put(tp+'Status',after);call('AbilityAfterAction')
                assert get(tp+'Status')==want and bool(game.memory[addr('wDeepSleepPending')+1-turn]&1)==pending,(turn,before,after,get(tp+'Status'))
                if pending:
                    call('SequenceNewRound');assert get(tp+'Status')==7 and game.memory[addr('wDeepSleepPending')+1-turn]&1
                    put(tp+'Status',6);call('SequenceNewRound');assert get(tp+'Status')==7 and not(game.memory[addr('wDeepSleepPending')+1-turn]&1)
                    put(tp+'Status',6);call('SequenceNewRound');assert get(tp+'Status')==6
            # Pending maximum sleep stays with the correct party member on switch.
            ap,tp=init(turn);move(turn,'HYPNOSIS');aid(turn,'DEEP_SLEEP');call('AbilityBeforeAction');call('AbilityAttempt');put(tp+'Status',7);call('AbilityAfterAction')
            idx='wPlayerMonNumber' if turn else 'wEnemyMonPartyPos';put(idx,1);put(tp+'Status',0);call('SequenceNewRound');assert game.memory[addr('wDeepSleepPending')+1-turn]&1
            put(idx,0);put(tp+'Status',6);call('SequenceNewRound');assert get(tp+'Status')==7 and not(game.memory[addr('wDeepSleepPending')+1-turn]&1)
            ap,tp=init(turn);game.memory[addr('wDeepSleepPending')+1-turn]=1;put(tp+'Status',6);word(tp+'HP',0);call('SequenceNewRound');assert get(tp+'Status')==6 and not(game.memory[addr('wDeepSleepPending')+1-turn]&1),(turn,'fainted sleep pending')
            # A cure clears a pending extension before any later sleep.
            ap,tp=init(turn);move(turn,'HYPNOSIS');aid(turn,'DEEP_SLEEP');call('AbilityBeforeAction');call('AbilityAttempt');put(tp+'Status',7);call('AbilityAfterAction');assert game.memory[addr('wDeepSleepPending')+1-turn]&1
            put(tp+'Status',0);call('AbilityBeforeAction');assert not(game.memory[addr('wDeepSleepPending')+1-turn]&1)
            for before,after,actorhp,used,want in [(0,2,80,True,100),(0,2,155,True,160),(0,2,0,True,0),(2,2,80,True,80),(0,0,80,True,80),(0,2,80,False,80)]:
                ap,tp=init(turn);move(turn,'HYPNOSIS');aid(turn,'DREAMCATCHER');word(ap+'HP',actorhp);put(tp+'Status',before);call('AbilityBeforeAction')
                if used:call('AbilityAttempt')
                put(tp+'Status',after);call('AbilityAfterAction');assert readword(ap+'HP')==want,(turn,before,after,actorhp,used,readword(ap+'HP'))
        # Krabby / Kingler: physical proc, power threshold and Attack protection.
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,6),('TACKLE',39,0,None,6),('TACKLE',40,0,None,7),('EMBER',0,0,None,7),('TACKLE',0,1,None,7),('TACKLE',0,0,'SHIELD_DUST',7),('TACKLE',0,0,'CLEAR_BODY',7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'CRUSHING_CLAWS');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonDefenseMod')==want,(turn,attack,roll,sub,protection,get(target+'MonDefenseMod'))
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(turn,'CRUSHING_CLAWS');rng(40,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(target+'MonDefenseMod')==7 and state['index']==1,(turn,'claws once per move')
            for attack,want in [('TACKLE',130),('BITE',130),('STOMP',100),('EMBER',100)]:
                init(turn);move(turn,attack);aid(turn,'BRUTE_FORCE');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,readword('wDamage'))
            for critical,want in [(0,100),(1,125),(2,100)]:
                init(turn);move(turn,'TACKLE');aid(turn,'HYPER_CUTTER');put('wCriticalHitOrOHKO',critical);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,critical,readword('wDamage'))
            for side in (turn,1-turn):
                for stat in range(6):
                    init(turn);aid(side,'HYPER_CUTTER');put('wCustomSide',side);put('wCustomStat',stat);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==(stat==0),(turn,side,stat)
                init(turn);aid(side,'HYPER_CUTTER');put('wCustomSide',side);put('wCustomStat',0);put('wCustomDelta',1);call('AbilityKeenEyeCustom');assert not get('wAbilityCheckResult')
        # Voltorb / Electrode: speed, confusion, knockout damage and streaks.
        for turn in (0,1):
            for attack,actor_speed,target_speed,want in [('THUNDERBOLT',101,100,120),('THUNDERBOLT',100,100,100),('THUNDERBOLT',99,100,100),('TACKLE',101,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HIGH_VOLTAGE');word(ap+'Speed',actor_speed);word(tp+'Speed',target_speed);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,actor_speed,target_speed,readword('wDamage'))
            for attack,roll,protection,sub,want in [('THUNDERBOLT',0,None,0,True),('THUNDERBOLT',29,None,0,True),('THUNDERBOLT',30,None,0,False),('TACKLE',0,None,0,False),('THUNDERBOLT',0,'SHIELD_DUST',0,False),('THUNDERBOLT',0,None,1,False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SHORT_CIRCUIT');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll,0);call('AbilityAfterHit');assert bool(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)==want,(turn,attack,roll,protection,sub)
            for hp,actorhp,sub,protect,want in [(0,160,0,None,128),(1,160,0,None,160),(0,160,1,None,160),(0,20,0,None,0),(0,160,0,'MAGIC_GUARD',160),(0,0,0,None,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'VOLATILE');aid(turn,protect);word(tp+'HP',hp);word(ap+'HP',actorhp);put('wCustomTargetHadSub',sub);call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,hp,actorhp,sub,protect,readword(ap+'HP'))
            ap,tp=init(turn);aid(turn,'VOLTORB_CHAIN');move(turn,'THUNDERBOLT');put('wAbilityHit',8)
            for want in (100,120,140,140):
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'chain',want,readword('wDamage'));call('AbilityRolloutAfterAction')
            move(turn,'TACKLE');call('AbilityRolloutAfterAction');move(turn,'THUNDERBOLT');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
            call('AbilityRolloutAfterAction');put('wMoveMissed',1);call('AbilityRolloutAfterAction');put('wMoveMissed',0);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for ability_name,attack,confused,hp,want in [('TRICKSTER','TACKLE',1,160,125),('TRICKSTER','TACKLE',0,160,100),('SHADOW_AMBUSH','LICK',0,160,130),('SHADOW_AMBUSH','LICK',0,159,100),('TECTONIC_WRATH','EARTHQUAKE',0,160,150),('TECTONIC_WRATH','TACKLE',0,160,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,ability_name);put(target+'BattleStatus1',128 if confused else 0);word(tp+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,ability_name,attack,readword('wDamage'))
            for attack,want in [('WATER_GUN',50),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(1-turn,'CLAY_ARMOR');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'clay armor')
            for attack,sub,hp,want in [('WATER_GUN',0,160,9),('TACKLE',0,160,7),('WATER_GUN',1,160,7),('WATER_GUN',0,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'CLAY_ARMOR');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);call('AbilityAfterHit');assert get(target+'MonAttackMod')==want,(turn,attack,sub,hp,'clay armor',get(target+'MonAttackMod'))
        for turn in (0,1):
            for attack,roll,want in [('TACKLE',39,8),('TACKLE',40,0),('EARTHQUAKE',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'ROCK_POISON_POINT');rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,'rock poison point')
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            init(turn);aid(turn,'TYRANITAR_TERRIFYING');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==6
            put('wAbilitySide',turn);call('AbilityEntry');call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==5,(turn,'tyranitar repeated entry')
            for attack,want in [('TACKLE',150),('EARTHQUAKE',160)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'CONTACT_SPIKED_SHELL');call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,attack,'contact spiked shell')
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,used,roll,speed,evasion in [('MEGA_PUNCH',1,0,8,7),('MEGA_PUNCH',1,1,7,8),('TACKLE',1,0,7,7),('MEGA_PUNCH',0,0,7,7)]:
                init(turn);move(turn,attack);aid(turn,'SHADOW_BOXING');put('wAbilityHit',8 if used else 0);rng(roll);call('AbilitySandAfterAction');assert (get(actor+'MonSpeedMod'),get(actor+'MonEvasionMod'))==(speed,evasion),(turn,attack,used,roll)
        # Gigantism applies to all five saved slots and does not compound on reload.
        bank,address=syms['AbilityHPScalingFamily'];original=bytes(game.memory[bank,address:address+4])
        for slot in range(1,6):
            root='wPartyMon1';init();game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,'UNIQUE_TENTACOOL_BIG',slot,0);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root))
            game.memory[bank,address:address+4]=[0x3e,1,0xb7,0xc9];call('NatureMigrateOne');baseline=readword(root+'MaxHP')
            game.memory[bank,address:address+4]=original;call('NatureMigrateOne');expected=min(999,baseline*2);assert readword(root+'MaxHP')==expected,(slot,'gigantism',baseline,readword(root+'MaxHP'));word(root+'HP',expected-20);call('NatureMigrateOne');assert readword(root+'MaxHP')==expected and readword(root+'HP')==expected-20,(slot,'gigantism reload')
        for slot in (1,5):
            maxima=[]
            for enabled in (False,True):
                init();put('wEnemyMonSpecies2',ids['UNIQUE_TENTACOOL_BIG']);put('wCurEnemyLVL',50);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',slot);game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0)
                if not enabled:game.memory[bank,address:address+4]=[0x3e,1,0xb7,0xc9]
                call('LoadEnemyMonData');maxima.append(readword('wEnemyMonMaxHP'));game.memory[bank,address:address+4]=original
            assert maxima[1]==min(999,maxima[0]*2),(slot,'enemy gigantism',maxima)
        # Mareanie line: poison-dependent guaranteed criticals and contact recoil.
        for turn in (0,1):
            for status,guard,want in [(8,None,1),(0,None,0),(8,'SHELL_ARMOR',0),(8,'NEUTRALIZING_GAS',0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'MERCILESS');aid(1-turn,guard);put(tp+'Status',status);rng(255);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==want,(turn,status,guard,get('wCriticalHitOrOHKO'))
            init(turn);move(turn,'SONICBOOM');aid(turn,'MERCILESS');put(('wBattleMon' if turn else 'wEnemyMon')+'Status',8);rng(255);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==0,(turn,'fixed')
            for attack,sub,protect,hp,want in [('TACKLE',0,None,160,140),('EARTHQUAKE',0,None,160,160),('TACKLE',1,None,160,160),('TACKLE',0,'MAGIC_GUARD',160,160),('TACKLE',0,None,0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'BARBED_SHELL');aid(turn,protect);word(ap+'HP',hp);put('wCustomTargetHadSub',sub);call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,attack,sub,protect,hp,readword(ap+'HP'))
        # Ancestor applies the ordinary same-type bonus exactly once.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,t1,t2,want in [('NORMAL','NORMAL','NORMAL',150),('FIRE','NORMAL','NORMAL',150),('PSYCHIC','NORMAL','NORMAL',150),('FIRE','GRASS','GRASS',300),('PSYCHIC','PSYCHIC','PSYCHIC',75),('NORMAL','GHOST','GHOST',0),('ICE','WATER','GRASS',150)]:
                ap,tp=init(turn);aid(turn,'ANCESTOR');put(ap+'Type1',TYPES['PSYCHIC']);put(ap+'Type2',TYPES['PSYCHIC']);put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==want,(turn,attack,t1,t2,readword('wDamage'));assert bool(get('wDamageMultipliers')&128),(turn,attack,'stab flag')
            for attack,want in [('NORMAL',100),('PSYCHIC',150)]:
                ap,tp=init(turn);aid(turn,'ANCESTOR');aid(1-turn,'NEUTRALIZING_GAS');put(ap+'Type1',TYPES['PSYCHIC']);put(ap+'Type2',TYPES['PSYCHIC']);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==want,(turn,attack,'suppressed',readword('wDamage'))
            ap,tp=init(turn);aid(turn,'ANCESTOR');put(ap+'Type1',TYPES['PSYCHIC']);put(ap+'Type2',TYPES['PSYCHIC']);put(actor+'MoveType',TYPES['NORMAL']);word('wDamage',1);call('AdjustDamageForMoveType');assert readword('wDamage')==1,(turn,'rounding')
        # Dominance blocks opponents, but permits self-inflicted effects.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for stat in range(6):
                init(turn);aid(1-turn,'DOMINANCE');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',255);call('CustomChangeStage');assert get(target+'Mon'+('Attack','Defense','Speed','Special','Accuracy','Evasion')[stat]+'Mod')==7,(turn,stat,'opponent drop')
                init(turn);aid(1-turn,'DOMINANCE');put('wCustomStat',stat);call('AbilityKeenEyeTarget');assert get('wAbilityCheckResult')==1,(turn,stat,'legacy drop')
                init(turn);aid(turn,'DOMINANCE');put('wCustomSide',turn);put('wCustomStat',stat);put('wCustomDelta',255);call('CustomChangeStage');assert get(actor+'Mon'+('Attack','Defense','Speed','Special','Accuracy','Evasion')[stat]+'Mod')==6,(turn,stat,'self drop')
            for status in (8,16,32,64):
                ap,tp=init(turn);aid(1-turn,'DOMINANCE');put('wCustomSide',1-turn);put('wCustomDelta',status);call('UtilityInflictStatus');assert get(tp+'Status')==0,(turn,status,'opponent status')
                ap,tp=init(turn);aid(turn,'DOMINANCE');put('wCustomSide',turn);put('wCustomDelta',status);call('UtilityInflictStatus');assert get(ap+'Status')==status,(turn,status,'self status')
            for reactive,stat in [('DUST_CLOUD','Accuracy'),('STICKY_TRAP','Speed'),('STICKY_BODY','Speed'),('GAS_BODY','Accuracy')]:
                init(turn);move(turn,'TACKLE');aid(turn,'DOMINANCE');aid(1-turn,reactive);rng(0);call('AbilityAfterHit');assert get(actor+'Mon'+stat+'Mod')==7,(turn,reactive,'reactive drop')
            for holder,stat in [('INTIMIDATE','Speed'),('GROWL_INTIMIDATE','Speed'),('TERRIFYING','Defense')]:
                init(turn);aid(turn,'DOMINANCE');aid(1-turn,holder);put('wAbilitySide',1-turn);call('AbilityEntrySpeed');assert get(actor+'Mon'+stat+'Mod')==7,(turn,holder,'entry drop')
            for reactive,rolls in [('FLAME_BODY',(0,)),('STATIC',(0,)),('POISON_POINT',(0,)),('EFFECT_SPORE',(0,2))]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'DOMINANCE');aid(1-turn,reactive);rng(*rolls);call('AbilityAfterHit');assert get(ap+'Status')==0,(turn,reactive,'reactive status',get(ap+'Status'))
            ap,tp=init(turn);aid(turn,'DOMINANCE');put(ap+'Status',8);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(ap+'Status')==8,(turn,'preexisting status')
            init(turn);move(turn,'CONFUSE_RAY');aid(1-turn,'DOMINANCE');call('AbilitySteadfastDirectCheck');assert get('wAbilityCheckResult')==0,(turn,'confusion allowed')
            ap,tp=init(turn);aid(1-turn,'DOMINANCE');aid(turn,'NEUTRALIZING_GAS');put('wCustomSide',1-turn);put('wCustomStat',0);put('wCustomDelta',255);call('CustomChangeStage');assert get(target+'MonAttackMod')==6,(turn,'suppressed drop')
            ap,tp=init(turn);aid(1-turn,'DOMINANCE');aid(turn,'NEUTRALIZING_GAS');put('wCustomSide',1-turn);put('wCustomDelta',8);call('UtilityInflictStatus');assert get(tp+'Status')==8,(turn,'suppressed status')
        # Six custom Gym miniboss abilities, for either battle side.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for mult,sub,hp,damage,want in [(20,0,160,100,50),(40,0,160,100,50),(10,0,160,100,100),(20,1,160,100,100),(20,0,0,100,100),(20,0,160,1,1),(20,0,160,0,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'INDOMITABLE');put('wDamageMultipliers',mult);put('wCustomTargetHadSub',sub);word(tp+'HP',hp);word('wDamage',damage);put('wAbilityHit',32);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,mult,sub,hp,damage,'indomitable',readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'INDOMITABLE');put('wDamageMultipliers',20);word('wDamage',100);put('wAbilityHit',32);call('AbilityFixedDamageModifiers');assert readword('wDamage')==50
            put('wAbilitySide',1-turn);call('AbilityEntry');word('wDamage',100);put('wAbilityHit',32);call('AbilityFixedDamageModifiers');assert readword('wDamage')==100,(turn,'indomitable spent across switches')
            init(turn);move(turn,'TACKLE');aid(1-turn,'INDOMITABLE');aid(turn,'NEUTRALIZING_GAS');put('wDamageMultipliers',20);word('wDamage',100);put('wAbilityHit',32);call('AbilityFixedDamageModifiers');assert readword('wDamage')==100,(turn,'indomitable suppressed')
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'INDOMITABLE');put('wDamageMultipliers',20);word('wDamage',65535);put('wCriticalHitOrOHKO',2);put('wAbilityHit',32);call('AbilityFixedDamageModifiers');assert readword('wDamage')==80 and get('wCriticalHitOrOHKO')==0,(turn,'indomitable OHKO')
            for attack,status,damage,want in [('TACKLE',8,100,125),('TACKLE',0,100,100),('EMBER',8,100,100),('TACKLE',8,0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SINISTER');put(tp+'Status',status);word('wDamage',damage);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,status,'sinister',readword('wDamage'))
            ap,tp=init(turn);move(turn,'SEISMIC_TOSS');aid(turn,'SINISTER');put(tp+'Status',8);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==125,(turn,'sinister fixed')
            for own,opponent,status,rounddone,want in [(80,160,8,0,100),(80,160,0,0,80),(0,160,8,0,0),(150,160,8,0,160),(80,0,8,0,80),(80,160,8,1,80)]:
                ap,tp=init(turn);aid(turn,'RECOVERY');word(ap+'HP',own);word(tp+'HP',opponent);put(tp+'Status',status);put('wResidualRoundDone',rounddone);call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,own,opponent,status,rounddone,'recovery',readword(ap+'HP'))
            for chance,want in [(0,64),(100,164),(191,255),(255,255)]:
                init(turn);aid(turn,'SHARP_VINES');put('wNatureResult',chance);call('AbilityRuthless');assert get('wNatureResult')==want,(turn,chance,'sharp vines',get('wNatureResult'))
            init(turn);aid(turn,'SHARP_VINES');aid(1-turn,'NEUTRALIZING_GAS');put('wNatureResult',100);call('AbilityRuthless');assert get('wNatureResult')==100,(turn,'sharp vines suppressed')
            init(turn);move(turn,'TACKLE');aid(turn,'SHARP_VINES');rng(40);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==1,(turn,'sharp vines live crit')
            for attack,used,hp,want in [('VINE_WHIP',1,80,100),('GROWTH',1,80,100),('TACKLE',1,80,80),('VINE_WHIP',0,80,80),('GROWTH',1,0,0),('GROWTH',1,150,160)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BIG_BLOOM');word(ap+'HP',hp);put('wAbilityHit',8 if used else 0);call('AbilitySandAfterAction');assert readword(ap+'HP')==want,(turn,attack,used,hp,'big bloom',readword(ap+'HP'))
            ap,tp=init(turn);move(turn,'GROWTH');aid(turn,'BIG_BLOOM');word(ap+'HP',80);put('wAbilityHit',8);call('AbilitySandAfterAction');call('AbilitySandAfterAction');assert readword(ap+'HP')==120,(turn,'big bloom every use')
            for status in (8,16,32,64):
                ap,tp=init(turn);aid(1-turn,'DISCIPLINE');put('wCustomSide',1-turn);put('wCustomDelta',status);call('UtilityInflictStatus');assert get(tp+'Status')==0,(turn,status,'discipline')
            init(turn);aid(turn,'DISCIPLINE');put(actor+'BattleStatus1',0x88);call('AbilitySteadfastActor');assert get(actor+'BattleStatus1')&0x88==0,(turn,'discipline volatile')
            init(turn);move(turn,'CONFUSE_RAY');aid(1-turn,'DISCIPLINE');call('AbilitySteadfastDirectCheck');assert get('wAbilityCheckResult')==1,(turn,'discipline confusion')
            for attack in ('HEADBUTT','PSYBEAM'):
                init(turn);move(turn,attack);aid(1-turn,'DISCIPLINE');call('AbilityEffectGate');assert get('wAbilityCheckResult')==1,(turn,attack,'discipline secondary')
            init(turn);move(turn,'PSYCHIC_M');aid(turn,'CONFOUNDING');aid(1-turn,'DISCIPLINE');rng(0);call('AbilityAfterHit');assert not(get(target+'BattleStatus1')&128),(turn,'discipline ability confusion')
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'DISCIPLINE');aid(1-turn,'EFFECT_SPORE');rng(0,2);call('AbilityAfterHit');assert get(ap+'Status')==0,(turn,'discipline effect spore sleep')
            ap,tp=init(turn);aid(1-turn,'DISCIPLINE');aid(turn,'NEUTRALIZING_GAS');put('wCustomSide',1-turn);put('wCustomDelta',8);call('UtilityInflictStatus');assert get(tp+'Status')==8,(turn,'discipline suppressed')
        for species,name in [('UNIQUE_ONIX_BROCK','INDOMITABLE'),('UNIQUE_NIDOKING_UNIQUE','SINISTER'),('UNIQUE_GRIMER_POISON','RECOVERY'),('UNIQUE_TANGELA_ERIKA','SHARP VINES'),('UNIQUE_VENUSAUR_ERIKA','BIG BLOOM'),('UNIQUE_RAICHU_UNIQUE','DISCIPLINE')]:
            metadata('wPartyMon1',species,1,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(species,name,'description')
        # Dratini line: reductions, temporary status Defense, and move trigger.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for ability_name,attack,hp,damage,want in [('MYSTIC_SCALES','EMBER',160,100,80),('MYSTIC_SCALES','TACKLE',160,100,100),('MYSTIC_SCALES','EMBER',160,1,1),('MULTISCALE','EMBER',160,100,50),('MULTISCALE','TACKLE',160,100,50),('MULTISCALE','TACKLE',159,100,100),('MULTISCALE','TACKLE',0,100,100),('MULTISCALE','TACKLE',160,1,1)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,ability_name);word(tp+'HP',hp);word('wDamage',damage);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,ability_name,attack,hp,damage,readword('wDamage'))
            for ability_name,attack,want in [('MYSTIC_SCALES','EMBER',80),('MYSTIC_SCALES','TACKLE',100),('MULTISCALE','TACKLE',50),('WATER_VEIL','EMBER',50)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,ability_name);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,ability_name,'fixed',readword('wDamage'))
            ap,tp=init(turn);move(turn,'EMBER');aid(1-turn,'MYSTIC_SCALES');aid(turn,'NEUTRALIZING_GAS');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'scales suppressed')
            for attack,used,want in [('DRAGON_RAGE',1,8),('DRAGON_DANCE',1,8),('TACKLE',1,7),('DRAGON_RAGE',0,7)]:
                init(turn);move(turn,attack);aid(turn,'SERPENT_GRACE');put('wAbilityHit',8 if used else 0);call('AbilitySandAfterAction');assert get(actor+'MonEvasionMod')==want,(turn,attack,used);call('AbilitySandAfterAction');assert get(actor+'MonEvasionMod')==want
            for status in (1,8,16,32,64):
                ap,tp=init(turn);aid(turn,'MARVEL_SCALE');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityGuts');assert get(actor+'MonDefenseMod')==8,(turn,status,'marvel gain');call('AbilityGuts');assert get(actor+'MonDefenseMod')==8;put(ap+'Status',0);call('AbilityGuts');assert get(actor+'MonDefenseMod')==7,(turn,status,'marvel cure')
            ap,tp=init(turn);aid(turn,'MARVEL_SCALE');put(ap+'Status',8);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(actor+'MonDefenseMod')==8,(turn,'marvel entry')
            aid(1-turn,'NEUTRALIZING_GAS');put('wAbilitySide',turn);call('AbilityGuts');assert get(actor+'MonDefenseMod')==7,(turn,'marvel suppressed')
            aid(1-turn,None);put('wAbilitySide',turn);call('AbilityGuts');assert get(actor+'MonDefenseMod')==8,(turn,'marvel restored')
            call('AbilityGutsHazeReset');put(actor+'MonDefenseMod',7);put(ap+'Status',0);call('AbilityQuickFeetBoth');assert get(actor+'MonDefenseMod')==7,(turn,'marvel haze')
            ap,tp=init(turn);aid(turn,'INNER_FOCUS');put(actor+'BattleStatus1',0x88);call('AbilitySteadfastActor');assert get(actor+'BattleStatus1')&0x88==0,(turn,'inner focus')
            init(turn);move(turn,'CONFUSE_RAY');aid(1-turn,'INNER_FOCUS');call('AbilitySteadfastDirectCheck');assert get('wAbilityCheckResult')==1,(turn,'confusion')
            for attack in ('HEADBUTT','PSYBEAM'):
                init(turn);move(turn,attack);aid(1-turn,'INNER_FOCUS');call('AbilityEffectGate');assert get('wAbilityCheckResult')==1,(turn,attack,'inner focus secondary')
            init(turn);move(turn,'HEADBUTT');aid(1-turn,'INNER_FOCUS');aid(turn,'NEUTRALIZING_GAS');call('AbilityEffectGate');assert get('wAbilityCheckResult')==0,(turn,'inner focus suppressed')
            init(turn);move(turn,'PSYCHIC_M');aid(turn,'CONFOUNDING');aid(1-turn,'INNER_FOCUS');rng(0);call('AbilityAfterHit');assert not(get(target+'BattleStatus1')&128),(turn,'ability confusion')
        # Intense Flames burns after any damaging hit, subject to protections.
        for turn in (0,1):
            for attack,sub,protection,typ,hp,status,want in [('TACKLE',0,None,'NORMAL',160,0,16),('EMBER',0,None,'NORMAL',160,0,16),('SONICBOOM',0,None,'NORMAL',160,0,16),('GROWL',0,None,'NORMAL',160,0,0),('TACKLE',1,None,'NORMAL',160,0,0),('TACKLE',0,'SHIELD_DUST','NORMAL',160,0,0),('TACKLE',0,'WATER_VEIL','NORMAL',160,0,0),('TACKLE',0,'ANTIVIRUS','NORMAL',160,0,0),('TACKLE',0,'NEUTRALIZING_GAS','NORMAL',160,0,0),('TACKLE',0,None,'FIRE',160,0,0),('TACKLE',0,None,'NORMAL',0,0,0),('TACKLE',0,None,'NORMAL',160,8,8)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'INTENSE_FLAMES');aid(1-turn,protection);put('wCustomTargetHadSub',sub);put(tp+'Type1',TYPES[typ]);put(tp+'Type2',TYPES[typ]);word(tp+'HP',hp);put(tp+'Status',status);rng(199);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,sub,protection,typ,hp,status,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'INTENSE_FLAMES');word('wDamage',0);call('AbilityAfterHit');assert get(tp+'Status')==0,(turn,'no damage')
        # Lightning Speed boosts Electric attacks and status moves for both sides.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,want in [('THUNDERSHOCK',1),('THUNDER_WAVE',1),('THUNDERCLAP',2),('TACKLE',0),('QUICK_ATTACK',1),('GROWL',0)]:
                init(turn);move(turn,attack);aid(turn,'LIGHTNING_SPEED');put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==want,(turn,attack,game.register_file.A)
            for invalid in (0,247,255):
                init(turn);aid(turn,'LIGHTNING_SPEED');put(actor+'SelectedMove',invalid);put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==0,(turn,invalid)
            init(turn);move(turn,'THUNDER_WAVE');aid(turn,'LIGHTNING_SPEED');aid(1-turn,'NEUTRALIZING_GAS');put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==0,(turn,'suppressed')
            init(turn);move(turn,'THUNDERCLAP');move(1-turn,'QUICK_ATTACK');aid(turn,'LIGHTNING_SPEED');call('AbilityPriority');assert get('wAbilityCheckResult')==(2 if turn else 1),(turn,'stacking order')
        # Absolute Zero neutralizes each resisted Ice matchup, including for AI.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player')
            for attack,t1,t2,want in [('ICE','WATER','WATER',10),('ICE','ICE','ICE',10),('ICE','WATER','ICE',10),('ICE','WATER','GRASS',20),('ICE','ICE','DRAGON',20),('ICE','GRASS','GROUND',40),('FIRE','WATER','WATER',5)]:
                ap,tp=init(turn);aid(turn,'ABSOLUTE_ZERO');put(ap+'Type1',TYPES['NORMAL']);put(ap+'Type2',TYPES['NORMAL']);put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==want*10 and get('wDamageMultipliers')==want,(turn,attack,t1,t2,readword('wDamage'),get('wDamageMultipliers'))
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,attack,t1,t2,'AI',get('wTypeEffectiveness'))
            ap,tp=init(turn);aid(turn,'ABSOLUTE_ZERO');aid(1-turn,'NEUTRALIZING_GAS');put(tp+'Type1',TYPES['WATER']);put(tp+'Type2',TYPES['WATER']);put(actor+'MoveType',TYPES['ICE']);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==50,(turn,'gas')
        # Heavy Sleeper heals only living sleeping holders, once per round.
        for turn in (0,1):
            for status,hp,want in [(2,80,90),(0,80,80),(2,0,0),(2,159,160)]:
                ap,tp=init(turn);aid(turn,'HEAVY_SLEEPER');put(ap+'Status',status);word(ap+'HP',hp);call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,status,hp,readword(ap+'HP'))
            ap,tp=init(turn);aid(turn,'HEAVY_SLEEPER');aid(1-turn,'NEUTRALIZING_GAS');put(ap+'Status',2);word(ap+'HP',80);call('AbilityEndRound');assert readword(ap+'HP')==80
            for status,damage,want in [(2,100,50),(0,100,100),(2,1,1),(2,0,0)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'SLEEPWALKER');put(ap+'Status',status);word('wDamage',damage);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,status,damage,readword('wDamage'))
            ap,tp=init(turn);move(turn,'SONICBOOM');aid(turn,'SLEEPWALKER');put(ap+'Status',2);put('wUnusedC000',16);word('wDamage',20);call('AbilityFixedDamageModifiers');assert readword('wDamage')==10,(turn,'fixed damage')
        # Terrifying triggers once per holder, and is blocked by Clear Body.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            init(turn);aid(turn,'TERRIFYING');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==6,(turn,'entry')
            put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==6,(turn,'once')
            put(target+'MonDefenseMod',7);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==7,(turn,'switch')
            init(turn);aid(turn,'TERRIFYING');aid(1-turn,'CLEAR_BODY');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==7,(turn,'clear body')
            aid(1-turn,None);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==7,(turn,'blocked still spent')
            init(turn);aid(turn,'TERRIFYING');aid(1-turn,'NEUTRALIZING_GAS');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==7,(turn,'gas')
            init(turn);aid(turn,'TERRIFYING');aid(1-turn,'MIRROR_ARMOR');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonDefenseMod')==7 and get(actor+'MonDefenseMod')==6,(turn,'mirror')
        init();aid(0,'TERRIFYING');aid(1,'TERRIFYING');put('wFirstMonsNotOutYet',1);put('wAbilitySide',1);call('AbilityEntrySpeed');assert get('wPlayerMonDefenseMod')==7
        put('wAbilitySide',0);call('AbilityEntrySpeed');assert get('wPlayerMonDefenseMod')==6 and get('wEnemyMonDefenseMod')==6
        init();aid(1,'TERRIFYING');put('wBattleMonSpecies',0);put('wAbilitySide',1);call('AbilityEntrySpeed');assert not(game.memory[addr('wAbilityFlags')+6]&64)
        put('wBattleMonSpecies',ids['PIDGEY']);put('wFirstMonsNotOutYet',1);put('wAbilitySide',0);call('AbilityEntrySpeed');assert get('wPlayerMonDefenseMod')==6
        # Kabuto's Executioner is 20%, distinct from Exeggcute's 25%.
        for turn in (0,1):
            for attack,hp,want in [('TACKLE',79,120),('TACKLE',80,100),('TACKLE',0,100),('EMBER',79,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'KABUTO_EXECUTIONER');word(tp+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,hp,readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'KABUTO_EXECUTIONER');aid(1-turn,'NEUTRALIZING_GAS');word(tp+'HP',79);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
        # Exeggcute / Exeggutor: thresholds, confusion, healing and protection.
        for turn in (0,1):
            for attack,roll,sub,protection,want in [('PSYCHIC_M',0,0,None,True),('PSYCHIC_M',39,0,None,True),('PSYCHIC_M',40,0,None,False),('TACKLE',0,0,None,False),('PSYCHIC_M',0,1,None,False),('PSYCHIC_M',0,0,'SHIELD_DUST',False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'COLLECTIVE_MIND');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll,0);call('AbilityAfterHit');assert bool(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)==want,(turn,attack,roll,sub,protection)
            for attack,hp,want in [('TACKLE',79,125),('TACKLE',80,100),('TACKLE',81,100),('TACKLE',0,100),('EMBER',79,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'EXECUTIONER');word(tp+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'executioner',attack,hp,readword('wDamage'))
            for attack,hp,want in [('VINE_WHIP',81,125),('VINE_WHIP',80,100),('VINE_WHIP',79,100),('TACKLE',160,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SOLAR_POWER');word(ap+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'solar power',attack,hp,readword('wDamage'))
            for attack,hp,used,want in [('VINE_WHIP',80,True,100),('VINE_WHIP',155,True,160),('VINE_WHIP',0,True,0),('TACKLE',80,True,80),('VINE_WHIP',80,False,80)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HARVEST');word(ap+'HP',hp);put('wAbilityHit',8 if used else 0);call('AbilitySandAfterAction');assert readword(ap+'HP')==want,(turn,'harvest',attack,hp,used,readword(ap+'HP'))
            for attack,want in [('TACKLE',80),('EMBER',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'THICK_TRUNK');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'thick trunk',attack,readword('wDamage'))
                word('wDamage',100);put('wUnusedC000',16);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,'fixed thick trunk',attack,readword('wDamage'))
            init(turn);aid(1-turn,'THICK_TRUNK');call('AbilityCriticalGuard');assert get('wAbilityCheckResult')==1
        for species in ('EXEGGCUTE','EXEGGUTOR'):
            for status,want in [(8,0),(72,64),(16,16)]:
                init();metadata('wPartyMon1',species,1);put('wPartyMon1Status',status);word('wNatureMonPtr',addr('wPartyMon1'));rng(3);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==4 and get('wPartyMon1Status')==want,(species,status,'immunity capsule',get('wPartyMon1Status'))
        # Cubone / Marowak: HP triggers, recoil, defense bypass and KO healing.
        for turn in (0,1):
            side='w'+('Enemy' if turn else 'Player')
            for ability_name,stat in [('LONELY','Defense'),('VENGEFUL','Attack')]:
                for hp,want in [(54,7),(53,8),(0,7)]:
                    ap,tp=init(turn);aid(turn,ability_name);word(ap+'HP',hp);put('wAbilitySide',turn);call('AbilityLowHP');assert get(side+'Mon'+stat+'Mod')==want,(turn,ability_name,hp);call('AbilityLowHP');assert get(side+'Mon'+stat+'Mod')==want
            for attack,want in [('TACKLE',80),('EMBER',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'THICK_SKULL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'thick skull')
                put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed thick skull')
            for ability_name,want in [('ROCK_HEAD',1),('MAGIC_GUARD',1),(None,0)]:
                init(turn);aid(turn,ability_name);call('AbilityRecoilGuardActor');assert get('wAbilityCheckResult')==want
            init(turn);aid(turn,'ROCK_HEAD');put('wAbilitySide',turn);call('AbilityMagicGuardCheck');assert not get('wAbilityCheckResult'),(turn,'rock head is not magic guard')
            for typ,defense,want in [('NORMAL',100,80),('FIRE',100,100),('NORMAL',1,1)]:
                init(turn);aid(turn,'BONE_BREAKER');put(side+'MoveType',TYPES[typ]);call('AdjustPiercingBeakDefense',BC=defense);assert game.register_file.B*256+game.register_file.C==want,(turn,typ,defense,game.register_file.B,game.register_file.C)
            for attack in ('TACKLE','EARTHQUAKE'):
                init(turn);move(turn,attack);aid(turn,'BONE_BREAKER');call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack');assert game.memory[0xff98]==80,(turn,attack,'bone breaker')
            for hp,targethp,hit,want in [(80,0,True,100),(155,0,True,160),(0,0,True,0),(80,1,True,80),(80,0,False,80)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'BONE_COLLECTOR');word(ap+'HP',hp);word(tp+'HP',targethp);put('wAbilityHit',1 if hit else 0);call('AbilityFrenzy');assert readword(ap+'HP')==want,(turn,hp,targethp,hit,readword(ap+'HP'))
        # Hitmonlee: recoil moves, first super-effective hit, kicks and Limber.
        for turn in (0,1):
            for ability_name,attack,want in [('RECKLESS','TAKE_DOWN',125),('RECKLESS','JUMP_KICK',125),('RECKLESS','TACKLE',100),('LONG_LEGS','MEGA_KICK',125),('LONG_LEGS','TRIPLE_KICK',125),('LONG_LEGS','TACKLE',100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,ability_name);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,ability_name,attack,readword('wDamage'))
            for mult,sub,want in [(20,0,25),(10,0,100),(0,0,100),(20,1,100)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'RESILIENCE');put('wDamageMultipliers',mult);put('wCustomTargetHadSub',sub);put('wAbilityHit',32);word('wDamage',100);call('AbilityIncomingDamage');assert readword('wDamage')==want,(turn,mult,sub,readword('wDamage'))
                if mult==20 and not sub:
                    put('wAbilityHit',32);word('wDamage',100);call('AbilityIncomingDamage');assert readword('wDamage')==100,(turn,'resilience spent')
            for attack,want in [('DOUBLE_KICK',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'FOOTWORK');put('wAbilityHit',8);call('AbilitySandAfterAction');name='w'+('Enemy' if turn else 'Player')+'MonEvasionMod';assert get(name)==want;call('AbilitySandAfterAction');assert get(name)==want
            ap,tp=init(turn);aid(turn,'LIMBER');word(ap+'Speed',101);put('w'+('Enemy' if turn else 'Player')+'BattleStatus3',8);put('wAbilitySide',turn);call('AbilityOneSpeed');assert game.register_file.HL==121,(turn,'transformed limber speed',game.register_file.HL)
            for status,want in [(64,0),(8,8)]:
                ap,tp=init(turn);aid(turn,'LIMBER');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(ap+'Status')==want,(turn,status,'limber entry')
            for status,want in [(64,0),(8,8)]:
                ap,tp=init(turn);aid(1-turn,'LIMBER');put('wCustomSide',1-turn);put('wCustomDelta',status);call('UtilityInflictStatus');assert get(tp+'Status')==want,(turn,status,'limber status')
            for attack,blocked in [('THUNDERBOLT',True),('BODY_SLAM',True),('FLAMETHROWER',False)]:
                init(turn);move(turn,attack);aid(1-turn,'LIMBER');call('AbilityEffectGate');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack,'limber secondary')
        for nature in (0,33,195):
            root='wPartyMon1';game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,'HITMONLEE',1,nature);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root));call('NatureMigrateOne');base=readword(root+'Speed');metadata(root,'HITMONLEE',5,nature);call('NatureMigrateOne');assert readword(root+'Speed')==base*120//100,(nature,base,readword(root+'Speed'))
        init();metadata('wPartyMon1','HITMONLEE',1);put('wPartyMon1Status',64);word('wNatureMonPtr',addr('wPartyMon1'));rng(4);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==5 and not get('wPartyMon1Status'),('limber capsule',get('wPartyMon1Status'))
        # Hitmonchan: threshold healing, punch streak and physical reactions.
        for turn in (0,1):
            for hp,want in [(54,54),(53,93),(1,41),(0,0)]:
                ap,tp=init(turn);aid(turn,'SECOND_WIND');word(ap+'HP',hp);put('wAbilitySide',turn);call('AbilityLowHP');assert readword(ap+'HP')==want,(turn,'second wind',hp,readword(ap+'HP'));word(ap+'HP',hp);call('AbilityLowHP');assert readword(ap+'HP')==hp,(turn,'second wind once',hp,readword(ap+'HP'))
            for attack,sub,hp,want in [('TACKLE',0,160,8),('EMBER',0,160,7),('TACKLE',1,160,7),('TACKLE',0,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'COUNTERPUNCH');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);call('AbilityAfterHit');stat='w'+('Player' if turn else 'Enemy')+'MonAttackMod';assert get(stat)==want,(turn,attack,sub,hp,get(stat));put('wAbilityHit',0);call('AbilityAfterHit');assert get(stat)==want
            for attack,want in [('TACKLE',80),('EMBER',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'GUARD_UP');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'guard up');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want
            ap,tp=init(turn);aid(turn,'COMBOS');move(turn,'MEGA_PUNCH');put('wAbilityHit',8)
            for want in (100,110,120,130,130):
                word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'combos',want,readword('wDamage'));call('AbilityRolloutAfterAction')
            move(turn,'TACKLE');call('AbilityRolloutAfterAction');move(turn,'MEGA_PUNCH');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
            call('AbilityRolloutAfterAction');put('wMoveMissed',1);call('AbilityRolloutAfterAction');put('wMoveMissed',0);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
            call('AbilityRolloutAfterAction');put('wAbilitySide',turn);call('AbilityEntry');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
        # Lickitung: Normal-move healing, physical confusion and max HP.
        for turn in (0,1):
            for attack,hp,used,want in [('TACKLE',80,True,100),('TACKLE',155,True,160),('TACKLE',0,True,0),('GROWL',80,True,80),('EMBER',80,True,80),('TACKLE',80,False,80)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'GLUTTONY');word(ap+'HP',hp);put('wAbilityHit',8 if used else 0);call('AbilitySandAfterAction');assert readword(ap+'HP')==want,(turn,'gluttony',attack,hp,used,readword(ap+'HP'))
            for attack,want in [('TACKLE',130),('EMBER',100)]:
                init(turn);move(turn,attack);aid(turn,'THICK_TONGUE');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'thick tongue',readword('wDamage'))
                put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed thick tongue',readword('wDamage'))
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,True),('TACKLE',29,0,None,True),('TACKLE',30,0,None,False),('EMBER',0,0,None,False),('TACKLE',0,1,None,False),('TACKLE',0,0,'SHIELD_DUST',False)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'SLOBBER');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll,0);call('AbilityAfterHit');assert bool(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128)==want,(turn,attack,roll,sub,protection,'slobber')
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(turn,'SLOBBER');rng(30,0);call('AbilityAfterHit');call('AbilityAfterHit');assert not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128) and state['index']==1,(turn,'slobber once per attack')
        for nature in (0,33,195):
            root='wPartyMon1';game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,'LICKITUNG',1,nature);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root));call('NatureMigrateOne');base=readword(root+'MaxHP');metadata(root,'LICKITUNG',5,nature);call('NatureMigrateOne');assert readword(root+'MaxHP')==base*120//100,(nature,base,readword(root+'MaxHP'))
            boosted=readword(root+'MaxHP');word(root+'HP',boosted-20);rng(0);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==base and readword(root+'HP')==max(1,base-20),(nature,'leave bottomless')
            rng(4);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==boosted and readword(root+'HP')==max(1,boosted-20),(nature,'gain bottomless')
        maxima=[]
        for slot in (1,5):
            put('wEnemyMonSpecies2',ids['LICKITUNG']);put('wCurEnemyLVL',20);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',slot);game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0);call('LoadEnemyMonData');maxima.append(readword('wEnemyMonMaxHP'))
        assert maxima[1]==maxima[0]*120//100,('wild bottomless',maxima)
        # Koffing / Weezing: toxic, residual damage, Fire reaction and suppression.
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for attack,roll,sub,protection,status,want in [('SLUDGE',0,0,None,0,8),('SLUDGE',39,0,None,0,8),('SLUDGE',40,0,None,0,0),('TACKLE',0,0,None,0,0),('SLUDGE',0,1,None,0,0),('SLUDGE',0,0,'SHIELD_DUST',0,0),('SLUDGE',0,0,'IMMUNITY',0,0),('SLUDGE',0,0,None,64,64)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'TOXIC_FUMES');aid(1-turn,protection);put('wCustomTargetHadSub',sub);put(tp+'Status',status);rng(roll);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,roll,sub,protection,status,get(tp+'Status'))
                if want==8:assert get(target+'BattleStatus3')&1,(turn,'bad poison')
            ap,tp=init(turn);move(turn,'TWINEEDLE');put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES['POISON']);aid(turn,'TOXIC_FUMES');rng(40,0);call('AbilityAfterHit');call('AbilityAfterHit');assert not get(tp+'Status') and state['index']==1,(turn,'toxic fumes once')
            for hp,foehp,protect,want in [(160,80,None,70),(0,80,None,80),(160,5,None,0),(160,0,None,0),(160,80,'MAGIC_GUARD',80)]:
                ap,tp=init(turn);aid(turn,'GAS_LEAK');aid(1-turn,protect);word(ap+'HP',hp);word(tp+'HP',foehp);put('wResidualRoundDone',0);call('AbilityEndRound');assert readword(tp+'HP')==want,(turn,hp,foehp,protect,readword(tp+'HP'))
            for attack,sub,hp,want in [('EMBER',0,160,8),('TACKLE',0,160,7),('EMBER',1,160,7),('EMBER',0,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'CHEMICAL_REACTION');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want,(turn,attack,sub,hp,get(target+'MonSpecialMod'));put('wAbilityHit',0);call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want
            # Suppression is symmetric, reversible on faint, and leaves saved slots intact.
            for blocked in ('LEVITATE','THICK_SKULL','SHELL_ARMOR','MAGIC_GUARD','POISON_HEAL','RUN_AWAY'):
                ap,tp=init(turn);aid(turn,'NEUTRALIZING_GAS');aid(1-turn,blocked);call('AbilityGet',A=1-turn);assert game.register_file.A==0,(turn,blocked,'suppressed');assert game.memory[addr('wActiveAbilities')+1-turn]==ab[blocked]
                call('AbilityGet',A=turn);assert game.register_file.A==ab['NEUTRALIZING_GAS']
                word(ap+'HP',0);call('AbilityGet',A=1-turn);assert game.register_file.A==ab[blocked],(turn,blocked,'restored')
            ap,tp=init(turn);aid(turn,'NEUTRALIZING_GAS');aid(1-turn,'NEUTRALIZING_GAS');call('AbilityGet',A=turn);assert game.register_file.A==ab['NEUTRALIZING_GAS'];call('AbilityGet',A=1-turn);assert game.register_file.A==ab['NEUTRALIZING_GAS']
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'NEUTRALIZING_GAS');aid(1-turn,'LEVITATE');call('AbilityLevitateCheck');assert not get('wAbilityCheckResult');word(ap+'HP',0);call('AbilityLevitateCheck');assert get('wAbilityCheckResult')==1
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'NEUTRALIZING_GAS');aid(1-turn,'THICK_SKULL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100
        # Rhyhorn / Rhydon: first physical attack, defenses and horns.
        for turn in (0,1):
            ap,tp=init(turn);aid(turn,'CHARGE')
            for attack,want in [('GROWL',100),('EMBER',100),('TACKLE',130),('TACKLE',100)]:
                call('AbilityBeforeAction');move(turn,attack);call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,'charge sequence',attack,want,readword('wDamage'))
                if attack=='TACKLE' and want==130:
                    word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==130,(turn,'all hits boosted')
            put('wAbilitySide',turn);call('AbilityEntry');call('AbilityBeforeAction');move(turn,'TACKLE');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==130,(turn,'charge on re-entry')
            for attack,want in [('TACKLE',80),('EMBER',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'ARMORED');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'armored');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want
            for multiplier,want in [(0,100),(5,100),(10,100),(20,75),(40,75)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'SOLID_ROCK');put('wDamageMultipliers',multiplier);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,multiplier,'solid rock',readword('wDamage'));put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,multiplier,'fixed solid rock')
            for attack,want in [('HORN_ATTACK',125),('FURY_ATTACK',125),('HORN_DRILL',125),('MEGAHORN',125),('TACKLE',100),('PECK',100)]:
                init(turn);move(turn,attack);aid(turn,'HORN_BREAKER');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'horn breaker',readword('wDamage'))
        # Chansey: cure and heal at switch, priority, secondary odds and crit defense.
        for turn in (0,1):
            party='wEnemyMon1' if turn else 'wPartyMon1';side='w'+('Enemy' if turn else 'Player');withdraw='AbilityEnemyWithdraw' if turn else 'AbilityPlayerWithdraw'
            for status in (1,7,8,16,32,64):
                ap,tp=init(turn);aid(turn,'NATURAL_CURE');put(ap+'Status',status);put(party+'Status',status);put(side+'BattleStatus3',1);put(side+'ToxicCounter',4);game.memory[addr('wDeepSleepPending')+turn]=1;call(withdraw);assert not get(ap+'Status') and not get(party+'Status') and not(get(side+'BattleStatus3')&1) and not get(side+'ToxicCounter') and not(game.memory[addr('wDeepSleepPending')+turn]&1),(turn,status,'natural cure')
            ap,tp=init(turn);aid(turn,'NATURAL_CURE');aid(1-turn,'NEUTRALIZING_GAS');put(ap+'Status',8);put(party+'Status',8);call(withdraw);assert get(ap+'Status')==8 and get(party+'Status')==8,(turn,'suppressed natural cure')
            for hp,want in [(80,96),(155,160),(0,0)]:
                ap,tp=init(turn);aid(turn,'HEALER');game.memory[addr('wDeepSleepPending')+turn]=1;call(withdraw);assert game.memory[addr('wDeepSleepPending')+turn]==129
                aid(turn,None);word(ap+'HP',hp);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert readword(ap+'HP')==want and game.memory[addr('wDeepSleepPending')+turn]==1,(turn,'healer',hp,readword(ap+'HP'));call('AbilityEntrySpeed');assert readword(ap+'HP')==want
            for attack,want in [('RECOVER',3),('REST',3),('DRAIN_PUNCH',3),('CLAMP',3),('TACKLE',0),('SWORDS_DANCE',0)]:
                init(turn);move(turn,attack);aid(turn,'TRIAGE');put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==want,(turn,attack,'triage',game.register_file.A)
            for value in (0,51,52,127,128,254,255):
                init(turn);move(turn,'TACKLE');aid(turn,'SERENE_GRACE');rng(value);call('MeasuredEffectRandom');assert game.register_file.A==value//2 and state['index']==1,(turn,value,'serene')
            for crit,want in [(0,100),(1,50),(2,100)]:
                init(turn);move(turn,'TACKLE');aid(1-turn,'LUCKY');put('wCriticalHitOrOHKO',crit);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,crit,'lucky',readword('wDamage'))
        # Tangela: Grass secondary odds, physical damage and existing abilities.
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for attack,roll,sub,protection,want in [('VINE_WHIP',0,0,None,6),('VINE_WHIP',59,0,None,6),('VINE_WHIP',60,0,None,7),('TACKLE',0,0,None,7),('VINE_WHIP',0,1,None,7),('VINE_WHIP',0,0,'SHIELD_DUST',7),('VINE_WHIP',0,0,'CLEAR_BODY',7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'ENTANGLE');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,roll,sub,protection,get(target+'MonSpeedMod'))
            ap,tp=init(turn);move(turn,'BARRAGE');aid(turn,'ENTANGLE');rng(60,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(target+'MonSpeedMod')==7 and state['index']==1,(turn,'entangle once per attack')
            for attack,want in [('TACKLE',120),('EMBER',100),('MEGA_PUNCH',120)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'THICK_VINES');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'thick vines');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed thick vines')
            ap,tp=init(turn);aid(turn,'REGROWTH');word(ap+'HP',80);put('wResidualRoundDone',0);call('AbilityEndRound');assert readword(ap+'HP')==90,(turn,'regrowth')
            for attack,want in [('WING_ATTACK',50),('TACKLE',100)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'VINE_GUARD');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'vine guard')
            ap,tp=init(turn);move(turn,'SELFDESTRUCT');aid(1-turn,'DAMP');call('AbilityDampCheck');assert get('wAbilityCheckResult')==1
        # Porygon: PP conservation, temporary Trace, immunity, and entry boosts.
        for roll,want in [(0,20),(63,20),(64,19),(255,19)]:
            init();move(0,'TACKLE');aid(0,'CONSERVATIVE');put('wBattleMonPP',20);put('wPartyMon1PP',20);call('AbilityBeforeAction');call('AbilityAttempt');rng(roll);call('DecrementPP',DE=addr('wPlayerSelectedMove'));call('AbilityAfterAction');assert (get('wBattleMonPP'),get('wPartyMon1PP'))==(want,want),(roll,'conservative',get('wBattleMonPP'),get('wPartyMon1PP'))
        init();move(0,'TACKLE');aid(0,'CONSERVATIVE');aid(1,'NEUTRALIZING_GAS');put('wBattleMonPP',20);put('wPartyMon1PP',20);call('AbilityBeforeAction');call('AbilityAttempt');rng(0);call('DecrementPP',DE=addr('wPlayerSelectedMove'));call('AbilityAfterAction');assert get('wBattleMonPP')==19 and get('wPartyMon1PP')==19,('suppressed conservative')
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for opponent in ('BLAZE','GALVANIZE','SAP_SIPPER'):
                ap,tp=init(turn);aid(turn,'TRACE');aid(1-turn,opponent);put('wAbilitySide',turn);call('AbilityEntrySpeed');actual=game.memory[addr('wActiveAbilities')+turn];extended=game.memory[addr('wActiveAbilityExtended')+turn];expected=ab[opponent];assert (actual,extended)==((255,expected-255) if expected>=256 else (expected,0)),(turn,opponent,'trace',actual,extended)
            for opponent,hp in [(None,160),('TRACE',160),('BLAZE',0),('NEUTRALIZING_GAS',160)]:
                ap,tp=init(turn);aid(turn,'TRACE');aid(1-turn,opponent);word(tp+'HP',hp);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert game.memory[addr('wActiveAbilityExtended')+turn]==ab['TRACE']-255,(turn,opponent,hp,'trace not copied')
            ap,tp=init(turn);aid(turn,'TRACE');aid(1-turn,'BLAZE');put('wAbilitySide',turn);call('AbilityEntrySpeed')
            if turn==0:
                metadata('wPartyMon1','PORYGON',2,17);put('wWhichPokemon',0);call('AbilityLoadPlayer')
            else:
                put('wEnemyMonSpecies2',ids['PORYGON']);put('wNatureEnemySlot',2);call('AbilityLoadEnemy')
            assert game.memory[addr('wActiveAbilityExtended')+turn]==ab['TRACE']-255,(turn,'trace restored on reload')
            for delta in (8,16,32,64):
                ap,tp=init(turn);aid(1-turn,'ANTIVIRUS');put('wCustomSide',1-turn);put('wCustomDelta',delta);call('UtilityInflictStatus');assert get(tp+'Status')==0,(turn,delta,'antivirus utility',get(tp+'Status'))
            for status in (1,3,8,16,32,64):
                ap,tp=init(turn);aid(turn,'ANTIVIRUS');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(ap+'Status')==0,(turn,status,'antivirus entry')
            for attack,want in [('GROWL',8),('TACKLE',8),('EMBER',7)]:
                init(turn);move(turn,attack);aid(turn,'OVERCLOCK');call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want,(turn,attack,'overclock');call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want
            for defense,special,atk,sp in [(99,100,8,7),(100,100,7,8),(101,100,7,8),(255,256,8,7),(256,255,7,8)]:
                ap,tp=init(turn);aid(turn,'DOWNLOAD');word(tp+'Defense',defense);word(tp+'Special',special);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert (get(actor+'MonAttackMod'),get(actor+'MonSpecialMod'))==(atk,sp),(turn,defense,special,'download',get(actor+'MonAttackMod'),get(actor+'MonSpecialMod'))
        init();aid(0,'BLAZE');aid(1,'TRACE');put('wFirstMonsNotOutYet',1);put('wAbilitySide',1);call('AbilityEntrySpeed');assert game.memory[addr('wActiveAbilityExtended')+1]==ab['TRACE']-255;put('wAbilitySide',0);call('AbilityEntrySpeed');assert game.memory[addr('wActiveAbilities')+1]==ab['BLAZE'],('first enemy trace')
        init();aid(0,'TAILWIND');aid(1,'TRACE');put('wFirstMonsNotOutYet',1);put('wAbilitySide',1);call('AbilityEntrySpeed');put('wAbilitySide',0);call('AbilityEntrySpeed');assert get('wEnemyMonSpeedMod')==8 and get('wPlayerMonSpeedMod')==8,('first enemy traced entry ability',get('wEnemyMonSpeedMod'),get('wPlayerMonSpeedMod'))
        for turn in (0,1):
            ap,tp=init(turn);aid(turn,'TRACE');aid(1-turn,'DOWNLOAD');word(tp+'Defense',100);word(tp+'Special',120);word(ap+'Defense',90);word(ap+'Special',100);put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==8,(turn,'traced download')
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'ANTIVIRUS');aid(1-turn,'EFFECT_SPORE');rng(0,2);call('AbilityAfterHit');assert get(ap+'Status')==0,(turn,'antivirus effect spore sleep')
        for slot,name in [(1,'CONSERVATIVE'),(2,'TRACE'),(3,'ANTIVIRUS'),(4,'OVERCLOCK'),(5,'DOWNLOAD')]:
            metadata('wPartyMon1','PORYGON',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Flareon: residual heat, protection, burn odds and Fluffy damage.
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for sourcehp,foehp,types,protection,suppression,rounddone,want in [(160,160,('NORMAL','NORMAL'),None,None,0,150),(160,80,('NORMAL','NORMAL'),None,None,0,70),(160,5,('NORMAL','NORMAL'),None,None,0,0),(0,160,('NORMAL','NORMAL'),None,None,0,160),(160,0,('NORMAL','NORMAL'),None,None,0,0),(160,160,('FIRE','NORMAL'),None,None,0,160),(160,160,('NORMAL','FIRE'),None,None,0,160),(160,160,('NORMAL','NORMAL'),'MAGIC_GUARD',None,0,160),(160,160,('NORMAL','NORMAL'),None,'NEUTRALIZING_GAS',0,160),(160,160,('NORMAL','NORMAL'),None,None,1,160)]:
                ap,tp=init(turn);aid(turn,'HEAT_WAVE');aid(1-turn,protection or suppression);word(ap+'HP',sourcehp);word(tp+'HP',foehp);put(tp+'Type1',TYPES[types[0]]);put(tp+'Type2',TYPES[types[1]]);put('wResidualRoundDone',rounddone);call('AbilityEndRound');assert readword(tp+'HP')==want,(turn,sourcehp,foehp,types,protection,suppression,rounddone,'heat wave',readword(tp+'HP'))
            for mult,want in [(0,100),(5,100),(10,100),(20,75),(40,75)]:
                init(turn);move(turn,'TACKLE');aid(1-turn,'MAGMA_COAT');put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,mult,'magma coat',readword('wDamage'))
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,16),('TACKLE',29,0,None,16),('TACKLE',30,0,None,0),('EMBER',0,0,None,0),('TACKLE',0,1,None,0),('TACKLE',0,0,'WATER_VEIL',0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'COMBUSTION');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(tp+'Status')==want,(turn,attack,roll,sub,protection,'combustion',get(tp+'Status'))
            for attack,damage,want in [('TACKLE',100,70),('KARATE_CHOP',100,70),('EMBER',100,200),('WATER_GUN',100,100),('TACKLE',1,1),('TACKLE',0,0)]:
                init(turn);move(turn,attack);aid(1-turn,'FLUFFY');word('wDamage',damage);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,damage,'fluffy',readword('wDamage'))
            init(turn);move(turn,'SEISMIC_TOSS');aid(1-turn,'FLUFFY');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==70,(turn,'fixed fluffy',readword('wDamage'))
            for attack,roll,want in [('TACKLE',0,16),('TACKLE',39,16),('TACKLE',40,0),('EMBER',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'FLAME_BODY');rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,'flareon flame body',get(ap+'Status'))
        for slot,name in [(1,'HEAT WAVE'),(2,'MAGMA COAT'),(4,'FLUFFY')]:
            metadata('wPartyMon1','FLAREON',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot in range(1,6):
            metadata('wPartyMon1','EEVEE',slot,17);put('wPartyMon1Species',ids['FLAREON']);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert get('wPartyMon1Type1')>>5==slot,(slot,'flareon evolution slot')
        # Jolteon: conversion, status speed, physical recoil and Electric absorption.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,want in [('TACKLE','ELECTRIC'),('GROWL','ELECTRIC'),('EMBER','FIRE')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'GALVANIZE');call('AbilityAttempt');assert get(actor+'MoveType')==TYPES[want],(turn,attack,'galvanize')
            for status,want in [(0,7),(8,8),(16,8),(32,8),(64,8)]:
                ap,tp=init(turn);aid(turn,'QUICK_FEET');put(ap+'Status',status);put('wAbilitySide',turn);call('AbilityQuickFeet');assert get(actor+'MonSpeedMod')==want,(turn,status,'quick feet',get(actor+'MonSpeedMod'));call('AbilityQuickFeet');assert get(actor+'MonSpeedMod')==want
            for attack,actorhp,maxhp,holderhp,sub,protection,want in [('TACKLE',80,160,160,0,None,70),('EARTHQUAKE',80,160,160,0,None,70),('EMBER',80,160,160,0,None,80),('TACKLE',80,160,160,1,None,80),('TACKLE',80,160,0,0,None,70),('TACKLE',80,160,160,0,'MAGIC_GUARD',80),('TACKLE',1,160,160,0,None,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,protection);aid(1-turn,'SPIKY_FUR');word(ap+'HP',actorhp);word(ap+'MaxHP',maxhp);word(tp+'HP',holderhp);put('wCustomTargetHadSub',sub);call('AbilityAfterHit');assert readword(ap+'HP')==want,(turn,attack,actorhp,holderhp,sub,protection,'spiky fur',readword(ap+'HP'))
            for attack,hp,roll,protection,want,missed in [('THUNDERBOLT',80,0,None,120,2),('THUNDERBOLT',150,0,None,160,2),('THUNDERBOLT',160,0,None,160,2),('TACKLE',80,0,None,80,0),('THUNDER',80,255,None,80,1),('THUNDERBOLT',80,0,'NEUTRALIZING_GAS',80,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,protection);aid(1-turn,'VOLT_ABSORB');word(tp+'HP',hp);rng(roll);call('MoveHitTest');assert readword(tp+'HP')==want and get('wMoveMissed')==missed,(turn,attack,hp,roll,protection,'volt absorb',readword(tp+'HP'),get('wMoveMissed'))
            ap,tp=init(turn);move(turn,'SNIPE_SHOT');put(actor+'MoveType',TYPES['ELECTRIC']);aid(1-turn,'VOLT_ABSORB');word(tp+'HP',80);rng(255);call('MoveHitTest');assert readword(tp+'HP')==120 and get('wMoveMissed')==2,(turn,'always hit volt absorb')
            ap,tp=init(turn);move(turn,'THUNDERBOLT');aid(1-turn,'VOLT_ABSORB');put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==0,(turn,'volt absorb AI')
            for attack,own,foe,want in [('THUNDERBOLT',101,100,120),('THUNDERBOLT',100,100,100),('THUNDERBOLT',99,100,100),('TACKLE',200,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'HIGH_VOLTAGE');word(ap+'Speed',own);word(tp+'Speed',foe);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,own,foe,'high voltage',readword('wDamage'))
        for slot,name in [(1,'GALVANIZE'),(3,'SPIKY FUR'),(4,'VOLT ABSORB')]:
            metadata('wPartyMon1','JOLTEON',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot in range(1,6):
            metadata('wPartyMon1','EEVEE',slot,17);put('wPartyMon1Species',ids['JOLTEON']);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert get('wPartyMon1Type1')>>5==slot,(slot,'jolteon evolution slot')
        # Vaporeon: physical protection, hit-based absorption, and Water effects.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,want in [('TACKLE',80),('KARATE_CHOP',80),('EMBER',100),('WATER_GUN',100)]:
                init(turn);move(turn,attack);aid(1-turn,'LIQUID_BODY');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'liquid body',readword('wDamage'))
            init(turn);move(turn,'SEISMIC_TOSS');aid(1-turn,'LIQUID_BODY');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==80,(turn,'fixed liquid body',readword('wDamage'))
            ap,tp=init(turn);move(turn,'FLAMETHROWER');aid(1-turn,'WATER_VEIL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==50,(turn,'water veil')
            ap,tp=init(turn);aid(turn,'REGENERATION');word(ap+'HP',80);call('AbilityEndRound');assert readword(ap+'HP')==90,(turn,'regeneration')
            for attack,hp,roll,protection,want,missed in [('WATER_GUN',80,0,None,120,2),('WATER_GUN',150,0,None,160,2),('WATER_GUN',160,0,None,160,2),('TACKLE',80,0,None,80,0),('HYDRO_PUMP',80,255,None,80,1),('SNIPE_SHOT',80,255,None,120,2),('WATER_GUN',80,0,'NEUTRALIZING_GAS',80,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,protection);aid(1-turn,'WATER_ABSORB');word(tp+'HP',hp);rng(roll);call('MoveHitTest');assert readword(tp+'HP')==want and get('wMoveMissed')==missed,(turn,attack,hp,roll,protection,'water absorb',readword(tp+'HP'),get('wMoveMissed'))
            ap,tp=init(turn);move(turn,'WATER_GUN');aid(1-turn,'WATER_ABSORB');word(tp+'HP',80);put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==0,(turn,'water absorb AI')
            for attack,roll,sub,protection,want in [('WATER_GUN',0,0,None,6),('WATER_GUN',39,0,None,6),('WATER_GUN',40,0,None,7),('TACKLE',0,0,None,7),('WATER_GUN',0,1,None,7),('WATER_GUN',0,0,'SHIELD_DUST',7),('WATER_GUN',0,0,'CLEAR_BODY',7)]:
                init(turn);move(turn,attack);aid(turn,'DEEP_SEA_PRESSURE');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,roll,sub,protection,'deep sea pressure',get(target+'MonSpeedMod'))
            ap,tp=init(turn);move(turn,'BARRAGE');put(actor+'MoveType',TYPES['WATER']);aid(turn,'DEEP_SEA_PRESSURE');rng(40,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(target+'MonSpeedMod')==7 and state['index']==1,(turn,'deep sea one roll')
        for slot,name in [(1,'LIQUID BODY'),(4,'WATER ABSORB'),(5,'DEEP SEA')]:
            metadata('wPartyMon1','VAPOREON',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot in range(1,6):
            metadata('wPartyMon1','EEVEE',slot,17);put('wPartyMon1Species',ids['VAPOREON']);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert get('wPartyMon1Type1')>>5==slot,(slot,'vaporeon evolution slot')
        # Eevee: current types, resistance, off-type Speed and Protean timing.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,types,want in [('TACKLE',('NORMAL','NORMAL'),100),('EMBER',('NORMAL','NORMAL'),120),('EMBER',('NORMAL','FIRE'),100),('WATER_GUN',('NORMAL','FIRE'),120)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'VERSATILITY');put(ap+'Type1',TYPES[types[0]]);put(ap+'Type2',TYPES[types[1]]);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,types,'versatility',readword('wDamage'))
            init(turn);move(turn,'SONICBOOM');aid(turn,'VERSATILITY');put(actor+'MoveType',TYPES['FIRE']);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==120,(turn,'versatility fixed',readword('wDamage'))
            for mult,want in [(0,100),(2,120),(5,120),(10,100),(20,100),(0x85,120)]:
                init(turn);move(turn,'TACKLE');aid(turn,'ADAPTABLE');put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,mult,'adaptable',readword('wDamage'))
            for mult,want in [(0,100),(5,100),(10,100),(20,75),(40,75),(0x94,75)]:
                init(turn);move(turn,'TACKLE');aid(1-turn,'FLEXIBLE');put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,mult,'flexible',readword('wDamage'))
            for attack,types,want in [('TACKLE',('NORMAL','NORMAL'),7),('EMBER',('NORMAL','NORMAL'),8),('EMBER',('NORMAL','FIRE'),7),('WILL_O_WISP',('NORMAL','NORMAL'),8)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'QUICK_LEARNER');put(ap+'Type1',TYPES[types[0]]);put(ap+'Type2',TYPES[types[1]]);call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want,(turn,attack,types,'quick learner',get(actor+'MonSpeedMod'));call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want,(turn,'quick learner once')
            for attack,want in [('EMBER','FIRE'),('WATER_GUN','WATER'),('GROWL','NORMAL'),('WILL_O_WISP','FIRE')]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'PROTEAN');put(ap+'Type1',TYPES['GRASS']);put(ap+'Type2',TYPES['WATER']);original=bytes(game.memory[addr('wPartyMon1Type1'):addr('wPartyMon1Type1')+2]);call('AbilityAttempt');assert (get(ap+'Type1'),get(ap+'Type2'))==(TYPES[want],TYPES[want]),(turn,attack,'protean',get(ap+'Type1'),get(ap+'Type2'));assert bytes(game.memory[addr('wPartyMon1Type1'):addr('wPartyMon1Type1')+2])==original,(turn,'protean party')
            ap,tp=init(turn);move(turn,'EMBER');aid(turn,'PROTEAN');aid(1-turn,'NEUTRALIZING_GAS');call('AbilityAttempt');assert get(ap+'Type1')==0 and get(ap+'Type2')==0,(turn,'suppressed protean')
        for slot,name in [(1,'VERSATILITY'),(2,'ADAPTABLE'),(3,'FLEXIBLE'),(4,'QUICK LEARNER'),(5,'PROTEAN')]:
            metadata('wPartyMon1','EEVEE',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Ditto: real transformations, copied PP, per-battle and residual effects.
        transform_bank,transform_addr=syms['PlayCurrentMoveAnimation'];transform_old=game.memory[transform_bank,transform_addr];patch('PlayCurrentMoveAnimation',[0xc9])
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for ability_name,pp in [('COPY_MASTER',10),(None,5),('PERFECT_COPY',5)]:
                ap,tp=init(turn);move(turn,'TRANSFORM');aid(turn,ability_name);game.memory[addr(tp+'Moves'):addr(tp+'Moves')+4]=[MOVES['TACKLE'],MOVES['BITE'],0,0];call('TransformEffect_');assert get(actor+'BattleStatus3')&8,(turn,ability_name,'transformed');assert list(game.memory[addr(ap+'PP'):addr(ap+'PP')+4])==[pp,pp,0,0],(turn,ability_name,'copied PP',list(game.memory[addr(ap+'PP'):addr(ap+'PP')+4]))
            ap,tp=init(turn);move(turn,'TRANSFORM');aid(turn,'COPY_MASTER');aid(1-turn,'NEUTRALIZING_GAS');game.memory[addr(tp+'Moves'):addr(tp+'Moves')+4]=[MOVES['TACKLE'],0,0,0];call('TransformEffect_');assert get(ap+'PP')==5,(turn,'suppressed copy master')
            for ability_name,hp,want in [('PERFECT_COPY',80,120),('PERFECT_COPY',150,160),('SHAPESHIFTER',80,80)]:
                ap,tp=init(turn);move(turn,'TRANSFORM');aid(turn,ability_name);word(ap+'HP',hp);call('TransformEffect_');assert readword(ap+'HP')==want,(turn,ability_name,'transform heal',readword(ap+'HP'));assert get(actor+'MonSpeedMod')==(8 if ability_name=='SHAPESHIFTER' else 7),(turn,ability_name,'transform speed',get(actor+'MonSpeedMod'));word(ap+'HP',80);call('TransformEffect_');assert readword(ap+'HP')==80 and get(actor+'MonSpeedMod')==7,(turn,ability_name,'transform once',readword(ap+'HP'),get(actor+'MonSpeedMod'))
            for ability_name in ('PERFECT_COPY','SHAPESHIFTER'):
                ap,tp=init(turn);move(turn,'TRANSFORM');aid(turn,ability_name);word(ap+'HP',80);put(target+'BattleStatus1',64);call('TransformEffect_');assert readword(ap+'HP')==80 and get(actor+'MonSpeedMod')==7 and not(get(actor+'BattleStatus3')&8),(turn,ability_name,'failed transform')
            for transformed,hp,blocked,want in [(0,80,False,80),(8,80,False,90),(8,155,False,160),(8,0,False,0),(8,80,True,80)]:
                ap,tp=init(turn);aid(turn,'UNSTABLE_DNA');put(actor+'BattleStatus3',transformed);word(ap+'HP',hp);put('wResidualRoundDone',int(blocked));call('AbilityEndRound');assert readword(ap+'HP')==want,(turn,transformed,hp,blocked,'unstable dna',readword(ap+'HP'))
            for attack,want in [('TACKLE',75),('KARATE_CHOP',75),('EMBER',100)]:
                init(turn);move(turn,attack);aid(1-turn,'SOFT_BODY');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'soft body',readword('wDamage'))
        game.memory[transform_bank,transform_addr]=transform_old
        init();aid(0,'COPY_MASTER');put('wMonDataLocation',4);put('wPlayerMonNumber',0);put('wCurrentMenuItem',0);put('wBattleMonMoves',MOVES['TACKLE']);put('wBattleMonPP',3);put('wPlayerBattleStatus3',8);call('GetMaxPP');assert get('wMaxPP')==10,('copy master max PP',get('wMaxPP'));put('wMonDataLocation',0);put('wPartyMon1Moves',MOVES['TACKLE']);put('wPartyMon1PP',3);call('GetMaxPP');assert get('wMaxPP')==35,('original move max PP',get('wMaxPP'))
        for slot,name in [(1,'PERFECT COPY'),(2,'UNSTABLE DNA'),(3,'SHAPESHIFTER'),(4,'COPY MASTER')]:
            metadata('wPartyMon1','DITTO',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Lapras: damage reduction, status-move healing and shared abilities.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,mult,want in [('TACKLE',20,75),('EMBER',40,75),('TACKLE',10,100),('TACKLE',5,100),('TACKLE',0,100)]:
                init(turn);move(turn,attack);aid(1-turn,'ANCIENT_SHELL');put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,mult,'ancient shell',readword('wDamage'))
            for mult,want in [(20,75),(10,100)]:
                init(turn);move(turn,'SONICBOOM');aid(1-turn,'ANCIENT_SHELL');put('wUnusedC000',16);put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==want,(turn,mult,'ancient shell fixed',readword('wDamage'))
            for attack,t1,t2,want in [('ICE','WATER','WATER',20),('ICE','WATER','GRASS',40),('ICE','WATER','ICE',10),('FIRE','WATER','WATER',5)]:
                ap,tp=init(turn);aid(turn,'ICEBREAKER');put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==want*10,(turn,attack,t1,t2,'icebreaker',readword('wDamage'));put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,attack,t1,t2,'icebreaker AI')
            for attack,sub,want in [('VINE_WHIP',0,8),('TACKLE',0,7),('VINE_WHIP',1,7)]:
                init(turn);move(turn,attack);aid(1-turn,'SAP_SIPPER');put('wCustomTargetHadSub',sub);rng(100);call('AbilityAfterHit');assert get(target+'MonAttackMod')==want,(turn,attack,sub,'sap sipper')
            for attack,hp,want in [('GROWL',80,100),('SPLASH',80,100),('RECOVER',80,100),('TACKLE',80,80),('BIDE',80,80),('GROWL',155,160),('GROWL',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'GENTLE_GIANT');word(ap+'HP',hp);call('AbilityAttempt');call('AbilityAfterAction');assert readword(ap+'HP')==want,(turn,attack,hp,'gentle giant',readword(ap+'HP'))
            init(turn);move(turn,'GROWL');aid(turn,'GENTLE_GIANT');call('AbilityAfterAction');assert readword(('wEnemyMon' if turn else 'wBattleMon')+'HP')==160,(turn,'gentle giant unexecuted')
            init(turn);aid(1-turn,'SHELL_ARMOR');call('AbilityCriticalGuard');assert get('wAbilityCheckResult')==1,(turn,'lapras shell armor')
        for slot,name in [(1,'ANCIENT SHELL'),(3,'SAP SIPPER'),(4,'GENTLE GIANT')]:
            metadata('wPartyMon1','LAPRAS',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Gyarados: independent multipliers, battle-long Wrath and biting moves.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for crit,mult,want in [(0,10,100),(1,10,125),(0,20,125),(1,20,156),(0,5,100),(2,20,100)]:
                init(turn);move(turn,'TACKLE');aid(turn,'OVERWHELMING');put('wCriticalHitOrOHKO',crit);put('wDamageMultipliers',mult);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,crit,mult,'overwhelming',readword('wDamage'))
            for attack,want in [('BITE',130),('CRUNCH',130),('HYPER_FANG',130),('POISON_FANG',130),('TACKLE',100),('EMBER',100)]:
                init(turn);move(turn,attack);aid(turn,'SAVAGE_JAWS');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'savage jaws',readword('wDamage'))
            init(turn);move(turn,'SUPER_FANG');aid(turn,'SAVAGE_JAWS');put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==130,(turn,'savage jaws fixed')
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'WRATH');call('AbilityAfterHit');put('turn',1-turn);move(1-turn,'GROWL');call('AbilityBeforeAction');call('AbilityAttempt');call('AbilityAfterAction');move(1-turn,'TACKLE');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120,(turn,'wrath after status',readword('wDamage'));word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120,(turn,'wrath all hits');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'wrath spent')
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'WRATH');put('wCustomTargetHadSub',1);call('AbilityAfterHit');put('turn',1-turn);move(1-turn,'TACKLE');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'wrath substitute')
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'WRATH');call('AbilityAfterHit');put('turn',1-turn);move(1-turn,'TACKLE');call('AbilityBeforeAction');call('AbilityAttempt');put('wMoveMissed',1);call('AbilityAfterAction');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'wrath miss consumes')
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'WRATH');call('AbilityAfterHit');put('turn',1-turn);move(1-turn,'BIDE');call('AbilityBeforeAction');call('AbilityAttempt');put('wAbilityHit',32);put('wUnusedC000',16);word('wDamage',100);call('AbilityFixedDamageModifiers');assert readword('wDamage')==120,(turn,'wrath bide release',readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'MOXIE');word(tp+'HP',0);call('AbilityAfterHit');call('AbilityAfterAction');assert get(actor+'MonAttackMod')==8,(turn,'gyarados moxie')
            ap,tp=init(turn);aid(turn,'GROWL_INTIMIDATE');put('wAbilitySide',turn);call('AbilityEntrySpeed');assert get(target+'MonSpeedMod')==6,(turn,'gyarados intimidate');call('AbilityEntrySpeed');assert get(target+'MonSpeedMod')==6,(turn,'intimidate once')
        for slot,name in [(1,'OVERWHELMING'),(3,'WRATH'),(4,'MOXIE'),(5,'SAVAGE JAWS')]:
            metadata('wPartyMon1','GYARADOS',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot in range(1,6):
            metadata('wPartyMon1','MAGIKARP',slot,17);before=get('wPartyMon1Type1')>>5;put('wPartyMon1Species',ids['GYARADOS']);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert get('wPartyMon1Type1')>>5==before==slot,(slot,'evolution slot')
        # Magikarp: experience, Splash, full-HP survival and low-HP offense.
        for slot,species in [(1,'MAGIKARP'),(2,'MAGIKARP'),(1,'GYARADOS'),(1,'PIDGEY')]:
            for award in (0,1,2,3,4,5,100,101,256,1000,65535):
                init();metadata('wPartyMon1',species,slot,17);put('wWhichPokemon',0);game.memory[0xff97:0xff99]=[award>>8,award&255];call('AbilityPatheticExperience');actual=game.memory[0xff97]*256+game.memory[0xff98];want=award*3//4 if species=='MAGIKARP' and slot==1 else award;assert actual==want,(species,slot,award,'pathetic',actual,want)
        init();metadata('wPartyMon1','MAGIKARP',1,17);metadata('wPartyMon2','MAGIKARP',2,17)
        for party,want in [(0,75),(1,100)]:
            put('wWhichPokemon',party);game.memory[0xff97:0xff99]=[0,100];call('AbilityPatheticExperience');assert game.memory[0xff97]*256+game.memory[0xff98]==want,(party,'individual exp slot')
        # Exercise the actual wild/trainer EXP award path, including trade bonuses.
        exp_bank,exp_addr=syms['AnimateEXPBar'];exp_original=game.memory[exp_bank,exp_addr];patch('AnimateEXPBar',[0xc9])
        for slot,battle,traded,want in [(1,1,False,75),(2,1,False,100),(1,2,False,112),(1,2,True,168)]:
            init();put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0);put('wCurEnemyLVL',20);put('wcf91',ids['MAGIKARP']);rng(1,0,0);call('AddPartyMon');metadata('wPartyMon1','MAGIKARP',slot,17)
            word('wPlayerID',1234);word('wPartyMon1OTID',4321 if traded else 1234);put('wIsInBattle',battle);put('wPartyGainExpFlags',1);put('wPartyFoughtCurrentEnemyFlags',1);put('wPlayerMonNumber',0);put('wBoostExpByExpAll',0);put('wEnemyMonLevel',10);put('wEnemyMonBaseExp',70)
            before=int.from_bytes(bytes(game.memory[addr('wPartyMon1Exp'):addr('wPartyMon1Exp')+3]),'big');call('GainExperience');after=int.from_bytes(bytes(game.memory[addr('wPartyMon1Exp'):addr('wPartyMon1Exp')+3]),'big');assert after-before==want,(slot,battle,traded,'real experience',before,after,want)
        init();put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0);put('wCurEnemyLVL',20);put('wcf91',ids['MAGIKARP']);rng(1,0,0);call('AddPartyMon');call('AddPartyMon');metadata('wPartyMon1','MAGIKARP',1,17);metadata('wPartyMon2','MAGIKARP',2,17)
        word('wPlayerID',1234);word('wPartyMon1OTID',1234);word('wPartyMon2OTID',1234);put('wIsInBattle',1);put('wPartyGainExpFlags',3);put('wPartyFoughtCurrentEnemyFlags',3);put('wPlayerMonNumber',0);put('wBoostExpByExpAll',0);put('wEnemyMonLevel',10);put('wEnemyMonBaseExp',70)
        before=[int.from_bytes(bytes(game.memory[addr('wPartyMon'+str(i)+'Exp'):addr('wPartyMon'+str(i)+'Exp')+3]),'big') for i in (1,2)];call('GainExperience');after=[int.from_bytes(bytes(game.memory[addr('wPartyMon'+str(i)+'Exp'):addr('wPartyMon'+str(i)+'Exp')+3]),'big') for i in (1,2)];assert [a-b for a,b in zip(after,before)]==[37,50],('shared experience',before,after)
        game.memory[exp_bank,exp_addr]=exp_original
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,want in [('SPLASH',8),('TACKLE',7),('GROWL',7)]:
                init(turn);move(turn,attack);aid(turn,'SPLASHING');call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonEvasionMod')==want,(turn,attack,'splashing',get(actor+'MonEvasionMod'));call('AbilityAfterAction');assert get(actor+'MonEvasionMod')==want,(turn,'splashing once')
            for hp,damage,sub,want in [(160,160,0,159),(160,159,0,159),(80,80,0,80),(160,200,1,200),(0,200,0,200)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'DETERMINATION');word(tp+'HP',hp);word('wDamage',damage);put('wAbilityHit',32);put('wCustomTargetHadSub',sub);call('AbilityIncomingDamage');assert readword('wDamage')==want,(turn,hp,damage,sub,'determination',readword('wDamage'))
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'DETERMINATION');word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==159;put('wAbilitySide',1-turn);call('AbilityEntry');word('wDamage',200);put('wAbilityHit',32);call('AbilityIncomingDamage');assert readword('wDamage')==200,(turn,'determination once across switches')
            for attack,want in [('WATER_GUN',9),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(1-turn,'SWIFT_SWIM');call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,'swift swim')
            for attack,hp,want in [('TACKLE',53,125),('TACKLE',54,100),('TACKLE',0,100),('EMBER',53,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'DESPERATION');word(ap+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,hp,'desperation',readword('wDamage'))
        for slot,name in [(1,'PATHETIC'),(2,'SPLASHING'),(3,'DETERMINATION'),(5,'DESPERATION')]:
            metadata('wPartyMon1','MAGIKARP',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Tauros: speed scaling, recoil, flinch protection and Grass reactions.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,own,foe,want in [('TACKLE',101,100,120),('TACKLE',100,100,100),('EMBER',150,100,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'STAMPEDE');word(ap+'Speed',own);word(tp+'Speed',foe);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,own,foe,'stampede',readword('wDamage'))
            for attack,want in [('TACKLE',125),('EMBER',100)]:
                init(turn);move(turn,attack);aid(turn,'RAMPAGE');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'rampage damage')
            for stat in range(6):
                init(turn);aid(1-turn,'UNSTOPPABLE');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==(stat==0),(turn,stat,'unstoppable custom');call('AbilityKeenEyeTarget');assert get('wAbilityCheckResult')==(stat==0),(turn,stat,'unstoppable legacy')
            for attack,blocked in [('BITE',True),('VINE_WHIP',True),('SLUDGE',False),('CONFUSION',False)]:
                init(turn);move(turn,attack);aid(1-turn,'UNSTOPPABLE');call('AbilityEffectGate');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack,'unstoppable flinch gate')
            ap,tp=init(turn);aid(turn,'UNSTOPPABLE');put(actor+'BattleStatus1',136);call('AbilityBeforeAction');assert get(actor+'BattleStatus1')==128,(turn,'unstoppable clears flinch only',get(actor+'BattleStatus1'))
            for crit,sub,hp,want in [(0,0,160,7),(1,0,160,9),(2,0,160,7),(1,1,160,7),(1,0,0,7)]:
                ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'ANGER_POINT');put('wCriticalHitOrOHKO',crit);put('wCustomTargetHadSub',sub);word(tp+'HP',hp);call('AbilityAfterHit');assert get(target+'MonAttackMod')==want,(turn,crit,sub,hp,'anger point',get(target+'MonAttackMod'));put('wAbilityHit',0);call('AbilityAfterHit');assert get(target+'MonAttackMod')==want,(turn,'anger point once')
            for attack,sub,hp,want in [('VINE_WHIP',0,160,8),('TACKLE',0,160,7),('VINE_WHIP',1,160,7),('VINE_WHIP',0,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'SAP_SIPPER');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);rng(100);call('AbilityAfterHit');assert get(target+'MonAttackMod')==want,(turn,attack,sub,hp,'sap sipper hit',get(target+'MonAttackMod'))
            for attack,miss,sub,want in [('SLEEP_POWDER',0,0,8),('STUN_SPORE',0,0,8),('LEECH_SEED',0,0,8),('GROWTH',0,0,7),('SLEEP_POWDER',1,0,7),('SLEEP_POWDER',0,1,7)]:
                init(turn);move(turn,attack);aid(1-turn,'SAP_SIPPER');call('AbilityAttempt');put('wMoveMissed',miss);put(target+'BattleStatus2',16 if sub else 0);call('AbilityAfterAction');assert get(target+'MonAttackMod')==want,(turn,attack,miss,sub,'sap sipper status',get(target+'MonAttackMod'))
        for slot,name in [(3,'UNSTOPPABLE'),(4,'ANGER POINT'),(5,'SAP SIPPER')]:
            metadata('wPartyMon1','TAUROS',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Pinsir: knockout boost, crit protection, type override and physical effects.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'MOXIE');word(tp+'HP',0);call('AbilityAfterHit');call('AbilityAfterAction');assert get(actor+'MonAttackMod')==8,(turn,'moxie direct KO')
            ap,tp=init(turn);aid(turn,'MOXIE');word(tp+'HP',0);call('AbilityAfterAction');assert get(actor+'MonAttackMod')==7,(turn,'moxie no direct KO')
            for stat in range(6):
                init(turn);aid(1-turn,'HYPER_CUTTER');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',255);call('AbilityKeenEyeCustom');assert get('wAbilityCheckResult')==(stat==0),(turn,stat,'hyper cutter')
            for crit,want in [(0,100),(1,125),(2,100)]:
                init(turn);move(turn,'TACKLE');aid(turn,'HYPER_CUTTER');put('wCriticalHitOrOHKO',crit);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,crit,'hyper cutter critical')
            for attack,t1,t2,enabled,want in [('BUG','ROCK','ROCK',True,20),('BUG','ROCK','FIRE',True,10),('BUG','ROCK','GRASS',True,40),('BUG','GHOST','ROCK',True,10),('BUG','ROCK','ROCK',False,10),('BUG','ROCK','FIRE',False,5),('FIRE','ROCK','ROCK',True,5)]:
                ap,tp=init(turn);aid(turn,'ARMOR_CRUSHER' if enabled else None);put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);put(actor+'MoveType',TYPES[attack]);word('wDamage',100);call('AdjustDamageForMoveType');assert readword('wDamage')==want*10 and get('wDamageMultipliers')==want,(turn,attack,t1,t2,enabled,'armor crusher',readword('wDamage'),get('wDamageMultipliers'));put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==want,(turn,attack,t1,t2,enabled,'armor crusher AI',get('wTypeEffectiveness'))
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,6),('TACKLE',39,0,None,6),('TACKLE',40,0,None,7),('EMBER',0,0,None,7),('TACKLE',0,1,None,7),('TACKLE',0,0,'SHIELD_DUST',7),('TACKLE',0,0,'CLEAR_BODY',7)]:
                init(turn);move(turn,attack);aid(turn,'CRUSHING_GRIP');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonDefenseMod')==want,(turn,attack,roll,sub,protection,'crushing grip',get(target+'MonDefenseMod'))
            for attack,want in [('TACKLE',75),('EMBER',100)]:
                init(turn);move(turn,attack);aid(1-turn,'HARD_SHELL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'hard shell')
        for slot,name in [(1,'MOXIE'),(3,'ARMOR CRUSHER'),(4,'CRUSHING GRIP')]:
            metadata('wPartyMon1','PINSIR',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Magmar: physical reactions, both freeze paths, healing and burn damage.
        anim_bank,anim_addr=syms['PlayBattleAnimation'];anim_original=game.memory[anim_bank,anim_addr];patch('PlayBattleAnimation',[0xc9])
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,16),('TACKLE',49,0,None,16),('TACKLE',50,0,None,0),('EMBER',0,0,None,0),('TACKLE',0,1,None,0),('TACKLE',0,0,'WATER_VEIL',0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,protection);aid(1-turn,'MAGMAR_FLAME_BODY');put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,sub,protection,'magmar flame body',get(ap+'Status'))
            for attack,want in [('TACKLE',8),('EMBER',7)]:
                init(turn);move(turn,attack);aid(1-turn,'HOT_TEMPER');rng(100);call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want,(turn,attack,'hot temper');put('wAbilityHit',0);call('AbilityAfterHit');assert get(target+'MonSpecialMod')==want
            for attack,want in [('ICE_BEAM',50),('TACKLE',100),('EMBER',100)]:
                init(turn);move(turn,attack);aid(1-turn,'MAGMA_ARMOR');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'magma armor',readword('wDamage'))
            for protection,blocked in [('MAGMA_ARMOR',True),(None,False)]:
                ap,tp=init(turn);move(turn,'ICE_BEAM');aid(1-turn,protection);put('wCustomSide',1-turn);put('wCustomDelta',32);call('UtilityInflictStatus');assert bool(get(tp+'Status')&32)!=blocked,(turn,'direct freeze',protection,get(tp+'Status'))
                ap,tp=init(turn);move(turn,'ICE_BEAM');aid(1-turn,protection);rng(0);call('FreezeBurnParalyzeEffect');assert bool(get(tp+'Status')&32)!=blocked,(turn,'secondary freeze',protection,get(tp+'Status'))
            ap,tp=init(turn);move(turn,'ICE_BEAM');aid(1-turn,'MAGMA_ARMOR');aid(turn,'NEUTRALIZING_GAS');rng(0);call('FreezeBurnParalyzeEffect');assert get(tp+'Status')&32,(turn,'suppressed magma armor')
            for attack,hp,want in [('EMBER',80,100),('WILL_O_WISP',80,100),('TACKLE',80,80),('EMBER',155,160),('EMBER',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'VITAL_HEAT');word(ap+'HP',hp);call('AbilityAttempt');call('AbilityAfterAction');assert readword(ap+'HP')==want,(turn,attack,hp,'vital heat',readword(ap+'HP'))
            for attack,status,want in [('TACKLE',16,125),('EMBER',16,125),('TACKLE',0,100),('TACKLE',8,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'BURNING_RAGE');put(tp+'Status',status);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,status,'burning rage',readword('wDamage'))
        game.memory[anim_bank,anim_addr]=anim_original
        for slot,name in [(1,'FLAME BODY'),(3,'MAGMA ARMOR'),(4,'VITAL HEAT'),(5,'BURNING RAGE')]:
            metadata('wPartyMon1','MAGMAR',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Electabuzz: HP threshold, Electric move hooks, and type conversion.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,hp,want in [('THUNDERBOLT',81,115),('THUNDERBOLT',80,100),('THUNDERBOLT',79,100),('THUNDERBOLT',0,100),('TACKLE',160,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'POWER_SURGE');word(ap+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,hp,'power surge',readword('wDamage'))
            for attack,hp,want in [('THUNDERBOLT',80,100),('THUNDER_WAVE',80,100),('TACKLE',80,80),('THUNDERBOLT',155,160),('THUNDERBOLT',0,0)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'ENERGY_DRAIN');word(ap+'HP',hp);call('AbilityAttempt');call('AbilityAfterAction');assert readword(ap+'HP')==want,(turn,attack,hp,'energy drain',readword(ap+'HP'))
            for attack,roll,sub,protection,want in [('THUNDERBOLT',0,0,None,True),('THUNDERBOLT',39,0,None,True),('THUNDERBOLT',40,0,None,False),('TACKLE',0,0,None,False),('THUNDERBOLT',0,1,None,False),('THUNDERBOLT',0,0,'SHIELD_DUST',False),('THUNDERBOLT',0,0,'OBLIVIOUS',False)]:
                init(turn);move(turn,attack);aid(turn,'THUNDERSTRUCK');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll,0);call('AbilityAfterHit');assert bool(get(target+'BattleStatus1')&128)==want,(turn,attack,roll,sub,protection,'thunderstruck')
            for attack,want in [('THUNDERBOLT',8),('THUNDER_WAVE',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'LIVE_WIRE');call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonAttackMod')==want,(turn,attack,'live wire',get(actor+'MonAttackMod'));call('AbilityAfterAction');assert get(actor+'MonAttackMod')==want,(turn,'live wire once')
            for attack,want in [('TACKLE','ELECTRIC'),('GROWL','ELECTRIC'),('SONICBOOM','ELECTRIC'),('EMBER','FIRE'),('THUNDERBOLT','ELECTRIC')]:
                init(turn);move(turn,attack);aid(turn,'GALVANIZE');call('AbilityAttempt');assert get(actor+'MoveType')==TYPES[want],(turn,attack,'galvanize',get(actor+'MoveType'))
            init(turn);move(turn,'TACKLE');aid(turn,'GALVANIZE');aid(1-turn,'NEUTRALIZING_GAS');call('AbilityAttempt');assert get(actor+'MoveType')==TYPES['NORMAL'],(turn,'suppressed galvanize')
        for slot,name in [(1,'POWER SURGE'),(2,'ENERGY DRAIN'),(3,'THUNDERSTRUCK'),(4,'LIVE WIRE'),(5,'GALVANIZE')]:
            metadata('wPartyMon1','ELECTABUZZ',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Jynx: once-per-battle boosts, hit effects, and Ice damage threshold.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for attack,want in [('GROWL',8),('SWORDS_DANCE',8),('TACKLE',7),('ICE_BEAM',7)]:
                init(turn);move(turn,attack);aid(turn,'DANCER');call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want,(turn,attack,'dancer',get(actor+'MonSpeedMod'));call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==want,(turn,'dancer once')
            init(turn);move(turn,'GROWL');aid(turn,'DANCER');call('AbilityAfterAction');assert get(actor+'MonSpeedMod')==7,(turn,'unexecuted dancer')
            for attack,roll,sub,protection,want in [('TACKLE',0,0,None,6),('TACKLE',39,0,None,6),('TACKLE',40,0,None,7),('EMBER',0,0,None,7),('TACKLE',0,1,None,7),('TACKLE',0,0,'SHIELD_DUST',7),('TACKLE',0,0,'CLEAR_BODY',7)]:
                init(turn);move(turn,attack);aid(turn,'COLD_TOUCH');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,roll,sub,protection,'cold touch',get(target+'MonSpeedMod'))
            for attack,roll,sub,protection,want in [('PSYCHIC_M',0,0,None,True),('PSYCHIC_M',39,0,None,True),('PSYCHIC_M',40,0,None,False),('TACKLE',0,0,None,False),('PSYCHIC_M',0,1,None,False),('PSYCHIC_M',0,0,'SHIELD_DUST',False),('PSYCHIC_M',0,0,'OBLIVIOUS',False)]:
                init(turn);move(turn,attack);aid(turn,'ENCHANTRESS');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll,0);call('AbilityAfterHit');assert bool(get(target+'BattleStatus1')&128)==want,(turn,attack,roll,sub,protection,'enchantress')
            for attack,hp,want in [('ICE_BEAM',81,125),('ICE_BEAM',80,100),('ICE_BEAM',79,100),('ICE_BEAM',0,100),('TACKLE',160,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'ICE_QUEEN');word(ap+'HP',hp);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,hp,'ice queen',readword('wDamage'))
            for attack,want in [('ICE_BEAM',8),('TACKLE',7)]:
                init(turn);move(turn,attack);aid(turn,'SNOW_VEIL');call('AbilityAttempt');call('AbilityAfterAction');assert get(actor+'MonEvasionMod')==want,(turn,attack,'snow veil');call('AbilityAfterAction');assert get(actor+'MonEvasionMod')==want
        for slot,name in [(1,'DANCER'),(2,'COLD TOUCH'),(3,'ENCHANTRESS'),(4,'ICE QUEEN')]:
            metadata('wPartyMon1','JYNX',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Scyther: cutting damage, first-attack priority, and extra strike odds.
        for turn in (0,1):
            for attack,want in [('SLASH',125),('CUT',125),('TACKLE',100),('EMBER',100)]:
                init(turn);move(turn,attack);aid(turn,'SHARP_BLADES');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'sharp blades',readword('wDamage'))
            for attack,want in [('TACKLE',1),('GROWL',0)]:
                init(turn);move(turn,attack);aid(turn,'VANGUARD');put('wAbilitySide',turn);call('AbilityPriorityOne');assert game.register_file.A==want,(turn,attack,'vanguard',game.register_file.A)
            for roll,scheduled in [(0,True),(39,True),(40,False),(199,False)]:
                init(turn);move(turn,'SLASH');aid(turn,'DOUBLE_SCYTHES');word('wDamage',100);rng(roll);call('AbilityAfterHit');assert bool(get('wParentalState')&2)==scheduled,(turn,roll,'double scythes',get('wParentalState'))
                if scheduled:
                    put('w'+('Enemy' if turn else 'Player')+'NumAttacksLeft',1);word('wDamage',200);call('AbilityParentalOverride');assert readword('wDamage')==50,(turn,'double scythes damage',readword('wDamage'))
                else:
                    call('AbilityAfterHit');assert state['index']==1,(turn,'double scythes one roll')
            init(turn);move(turn,'TACKLE');aid(turn,'DOUBLE_SCYTHES');rng(0);call('AbilityAfterHit');assert get('wParentalState')==0 and state['index']==0,(turn,'not cutting')
        # Kangaskhan: extended IDs, turn order, sleep and HP threshold.
        for turn in (0,1):
            for attack,acted,want in [('TACKLE',True,120),('TACKLE',False,100),('EMBER',True,100)]:
                init(turn);move(turn,attack);aid(turn,'HEAVY_HITTER');put('wPatientActed',(1<<(1-turn)) if acted else 0);put('wActionResultOrTookBattleTurn',0);put('wUnusedC000',0);word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,acted,'heavy hitter',readword('wDamage'))
            for hp,want in [(81,7),(80,7),(79,8),(0,7)]:
                ap,tp=init(turn);aid(turn,'MATERNAL_RAGE');word(ap+'HP',hp);put('wAbilitySide',turn);call('AbilityLowHP');name='w'+('Enemy' if turn else 'Player')+'MonAttackMod';assert get(name)==want,(turn,hp,'maternal rage',get(name));call('AbilityLowHP');assert get(name)==want
            for status,want in [(0,0),(1,1),(2,1),(3,2),(7,6),(8,8)]:
                ap,tp=init(turn);aid(turn,'EARLY_BIRD');put(ap+'Status',status);call('AbilityBeforeAction');assert get(ap+'Status')==want,(turn,status,'early bird',get(ap+'Status'))
            ap,tp=init(turn);move(turn,'DOUBLESLAP');aid(turn,'PARENTAL_BOND');call('AbilityAfterHit');call('AbilityMultiHitEffect');prefix='w'+('Enemy' if turn else 'Player');put(prefix+'NumAttacksLeft',1);call('AbilityAfterHit');assert get(prefix+'NumAttacksLeft')==2 and get(prefix+'NumHits')==3,(turn,'parental multihit count',get(prefix+'NumHits'))
            ap,tp=init(turn);move(turn,'EARTHQUAKE');aid(turn,'PARENTAL_BOND');word('wDamage',100);call('AbilityAfterHit');assert get('wParentalState')==3 and readword('wParentalFirstDamage')==100
            put('w'+('Enemy' if turn else 'Player')+'NumAttacksLeft',1);word('wDamage',200);call('AbilityParentalOverride');assert readword('wDamage')==25,(turn,'parental damage')
        for slot,name in [(1,'STATIC'),(2,'WOOL COAT'),(3,'SHED WOOL'),(4,'OVERCHARGE'),(5,'CHARGE UP')]:
            metadata('wPartyMon1','MAREEP',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'))
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255 if slot!=4 else ab['OVERCHARGE'])
            expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
            assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        metadata('wPartyMon1','FANGRIR',5,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'))
        game.memory[0xff40]=0;call('AbilityDrawDescription',A=255)
        name='MOLD BREAKER';expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
        assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected
        for slot,name in [(1,'AFTERMATH'),(2,'INFILTRATOR'),(3,'PRESSURE'),(4,'SYNCHRONIZE'),(5,'SHADOW TOUCH')]:
            metadata('wPartyMon1','UMBREON',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'))
            game.memory[0xff40]=0
            ability_id=ab['AFTERMATH'] if slot==1 else ab['INFILTRATOR'] if slot==2 else 255
            call('AbilityDrawDescription',A=ability_id)
            expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
            assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot,name in [(3,'SPORE SCATTER'),(5,'LIGHTWEIGHT')]:
            metadata('wPartyMon1','HOPPIP',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255)
            expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
            assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        for slot,name in [(1,'BEAR RAGE'),(2,'BLAZE'),(3,'FLAME BODY'),(4,'FURNACE'),(5,'HEAVY SLEEPER')]:
            metadata('wPartyMon1','EMBEAR',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255)
            expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
            assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Each extended slot has its own correct in-game description.
        for slot,name in [(1,'PARENTAL BOND'),(3,'HEAVY HITTER'),(4,'EARLY BIRD'),(5,'MATERNAL RAGE')]:
            metadata('wPartyMon1','KANGASKHAN',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Horsea / Seadra: physical reactions, Water chance and first-move bonus.
        for turn in (0,1):
            target='w'+('Player' if turn else 'Enemy')
            for attack,sub,hp,want in [('TACKLE',0,160,8),('EMBER',0,160,7),('TACKLE',1,160,7),('TACKLE',0,0,7)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'INK_CLOUD');put('wCustomTargetHadSub',sub);word(tp+'HP',hp);call('AbilityAfterHit');assert get(target+'MonEvasionMod')==want,(turn,attack,sub,hp,'ink cloud');put('wAbilityHit',0);call('AbilityAfterHit');assert get(target+'MonEvasionMod')==want
            for attack,roll,sub,protection,want in [('WATER_GUN',0,0,None,6),('WATER_GUN',39,0,None,6),('WATER_GUN',40,0,None,7),('TACKLE',0,0,None,7),('WATER_GUN',0,1,None,7),('WATER_GUN',0,0,'SHIELD_DUST',7),('WATER_GUN',0,0,'CLEAR_BODY',7)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'WATER_JET');aid(1-turn,protection);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(target+'MonSpeedMod')==want,(turn,attack,roll,sub,protection,'water jet',get(target+'MonSpeedMod'))
            ap,tp=init(turn);move(turn,'DOUBLESLAP');put('w'+('Enemy' if turn else 'Player')+'MoveType',TYPES['WATER']);aid(turn,'WATER_JET');rng(40,0);call('AbilityAfterHit');call('AbilityAfterHit');assert get(target+'MonSpeedMod')==7 and state['index']==1,(turn,'water jet once')
            for attack,roll,sub,protect,want in [('TACKLE',0,0,None,8),('TACKLE',49,0,None,8),('TACKLE',50,0,None,0),('EMBER',0,0,None,0),('TACKLE',0,1,None,0),('TACKLE',0,0,'IMMUNITY',0)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'TOXIC_SPINES');aid(turn,protect);put('wCustomTargetHadSub',sub);rng(roll);call('AbilityAfterHit');assert get(ap+'Status')==want,(turn,attack,roll,sub,protect,'toxic spines',get(ap+'Status'))
            ap,tp=init(turn);aid(turn,'FOCUSED');move(turn,'TACKLE');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120
            word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==120,(turn,'focused multi hit')
            call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'focused spent')
            put('wAbilitySide',turn);call('AbilityEntry');call('AbilityBeforeAction');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'focused persists across switch')
            ap,tp=init(turn);aid(turn,'FOCUSED');move(turn,'GROWL');call('AbilityBeforeAction');call('AbilityAttempt');call('AbilityBeforeAction');move(turn,'TACKLE');call('AbilityAttempt');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==100,(turn,'status consumes focused')
            ap,tp=init(turn);aid(turn,'FOCUSED');move(turn,'SONICBOOM');call('AbilityBeforeAction');call('AbilityAttempt');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==120,(turn,'focused fixed')
            ap,tp=init(turn);aid(turn,'FOCUSED');move(turn,'BIDE');call('AbilityBeforeAction');call('AbilityAttempt');call('AbilityBeforeAction');put('wAbilityHit',32);word('wDamage',40);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==48,(turn,'focused bide',readword('wDamage'))
            ap,tp=init(turn);aid(turn,'FOCUSED');move(turn,'BIDE');call('AbilityBeforeAction');call('AbilityAttempt');move(turn,'GROWL');call('AbilityBeforeAction');call('AbilityAttempt');move(turn,'BIDE');call('AbilityBeforeAction');put('wAbilityHit',32);word('wDamage',40);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==40,(turn,'focused interrupted bide',readword('wDamage'))
        for slot,name in [(2,'INK CLOUD'),(3,'WATER JET'),(4,'FOCUSED'),(5,'TOXIC SPINES')]:
            metadata('wPartyMon1','HORSEA',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Goldeen / Seaking: horn crit chance and Electric immunity.
        for turn in (0,1):
            for attack,base,want in [('HORN_ATTACK',0,64),('FURY_ATTACK',100,164),('HORN_DRILL',190,254),('MEGAHORN',200,255),('TACKLE',100,100),('PECK',100,100)]:
                init(turn);move(turn,attack);aid(turn,'ROYAL_HORN');put('wNatureResult',base);call('AbilityRuthless');assert get('wNatureResult')==want,(turn,attack,base,'royal horn',get('wNatureResult'))
            init(turn);move(turn,'HORN_ATTACK');rng(8);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==0,(turn,'ordinary horn critical boundary')
            init(turn);move(turn,'HORN_ATTACK');aid(turn,'ROYAL_HORN');rng(8);call('NatureCriticalHitTest');assert get('wCriticalHitOrOHKO')==1,(turn,'live royal horn critical boundary')
            for attack,blocked in [('THUNDERBOLT',True),('THUNDER_WAVE',True),('THUNDERCLAP',True),('TACKLE',False),('EARTHQUAKE',False)]:
                ap,tp=init(turn);move(turn,attack);aid(1-turn,'LIGHTNING_ROD');call('AbilityLevitateCheck');assert bool(get('wAbilityCheckResult'))==blocked,(turn,attack,'lightning rod')
                call('MoveHitTest');assert bool(get('wMoveMissed'))==blocked,(turn,attack,'live hit check',get('wMoveMissed'))
            ap,tp=init(turn);move(turn,'THUNDERBOLT');aid(1-turn,'LIGHTNING_ROD');aid(turn,'NEUTRALIZING_GAS');call('AbilityLevitateCheck');assert not get('wAbilityCheckResult'),(turn,'suppressed rod');word(ap+'HP',0);call('AbilityLevitateCheck');assert get('wAbilityCheckResult')==1
            ap,tp=init(turn);move(turn,'THUNDERBOLT');aid(1-turn,'LIGHTNING_ROD');put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==0,(turn,'AI lightning rod')
            for attack,want in [('HORN_ATTACK',125),('FURY_ATTACK',125),('MEGAHORN',125),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(turn,'HORN_BREAKER');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'horn breaker')
            ap,tp=init(turn);move(turn,'WATER_GUN');aid(1-turn,'SWIFT_SWIM');call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==9
            ap,tp=init(turn);move(turn,'FLAMETHROWER');aid(1-turn,'WATER_VEIL');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==50
        for slot,name in [(1,'ROYAL HORN'),(5,'LIGHTNING ROD')]:
            metadata('wPartyMon1','GOLDEEN',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Staryu / Starmie: withdrawal, special defense, accuracy, combined types.
        for turn in (0,1):
            withdraw='AbilityEnemyWithdraw' if turn else 'AbilityPlayerWithdraw';party='wEnemyMon1' if turn else 'wPartyMon1'
            for hp,want in [(80,120),(150,160),(1,41),(0,0)]:
                ap,tp=init(turn);aid(turn,'REGENERATOR');word(ap+'HP',hp);call(withdraw);assert readword(ap+'HP')==want,(turn,hp,'regenerator',readword(ap+'HP'))
                if hp:assert readword(party+'HP')==want,(turn,hp,'party heal')
            ap,tp=init(turn);aid(turn,'REGENERATOR');aid(1-turn,'NEUTRALIZING_GAS');word(ap+'HP',80);call(withdraw);assert readword(ap+'HP')==80,(turn,'suppressed regenerator')
            for attack,want in [('EMBER',80),('TACKLE',100)]:
                init(turn);move(turn,attack);aid(1-turn,'COSMIC_CORE');word('wDamage',100);call('AbilityModifyDamage');assert readword('wDamage')==want,(turn,attack,'cosmic core');put('wUnusedC000',16);word('wDamage',100);call('AbilityExistingFixedDamageModifiers');assert readword('wDamage')==want,(turn,attack,'fixed cosmic core')
            for attack in ('TACKLE','GROWL','THUNDER'):
                init(turn);move(turn,attack);aid(turn,'ILLUMINATE');game.memory[0xff97:0xff99]=[0,100];call('AbilityAccuracy');assert bytes(game.memory[0xff97:0xff99])==bytes([0,138]),(turn,attack,'illuminate')
            for attack,t1,t2,damage,want,mult in [('EMBER','WATER','WATER',100,100,10),('EMBER','WATER','DRAGON',100,100,10),('EMBER','GRASS','ICE',100,400,40),('EMBER','GRASS','WATER',100,100,10),('TACKLE','GHOST','GHOST',100,0,0),('EMBER','WATER','DRAGON',3,3,10)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'EQUALIZER');put(tp+'Type1',TYPES[t1]);put(tp+'Type2',TYPES[t2]);word('wDamage',damage);call('AdjustDamageForMoveType');call('AbilityDamageBoost');assert readword('wDamage')==want and get('wDamageMultipliers')&127==mult,(turn,attack,t1,t2,damage,'equalizer',readword('wDamage'),get('wDamageMultipliers'))
                if damage==3:assert not get('wMoveMissed'),(turn,'equalizer restores rounded zero')
                put('wUnusedC000',8 if turn==0 else 0);call('AIGetTypeEffectiveness');assert get('wTypeEffectiveness')==mult,(turn,attack,t1,t2,'equalizer AI',get('wTypeEffectiveness'))
            ap,tp=init(turn);move(turn,'GROWL');aid(turn,'EQUALIZER');put(tp+'Type1',TYPES['ROCK']);put(tp+'Type2',TYPES['ROCK']);word('wDamage',100);call('AdjustDamageForMoveType');call('AbilityDamageBoost');assert get('wDamageMultipliers')&127==5,(turn,'equalizer leaves status moves alone')
            ap,tp=init(turn);move(turn,'EMBER');aid(turn,'EQUALIZER');put(tp+'Type1',TYPES['WATER']);put(tp+'Type2',TYPES['DRAGON']);put('wMoveMissed',1);word('wDamage',3);call('AdjustDamageForMoveType');call('AbilityDamageBoost');assert get('wMoveMissed')==1,(turn,'equalizer preserves previous miss')
        for slot,name in [(1,'REGENERATOR'),(2,'COSMIC CORE'),(3,'ILLUMINATE'),(5,'EQUALIZER')]:
            metadata('wPartyMon1','STARYU',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Mr. Mime: exact copied stages, reflected drops, and hybrid offense.
        for turn in (0,1):
            actor='w'+('Enemy' if turn else 'Player');target='w'+('Player' if turn else 'Enemy')
            for stat,stage,delta,want in [(0,7,2,9),(1,12,2,8),(2,7,1,8),(3,7,1,8),(4,7,1,8),(5,7,1,8)]:
                init(turn);aid(1-turn,'COPYCAT');game.memory[addr(actor+'MonStatMods')+stat]=stage;put('wCustomSide',turn);put('wCustomStat',stat);put('wCustomDelta',delta);call('CustomChangeStage');assert game.memory[addr(target+'MonStatMods')+stat]==want,(turn,stat,stage,delta,'copycat',game.memory[addr(target+'MonStatMods')+stat])
            init(turn);aid(0,'COPYCAT');aid(1,'COPYCAT');put('wCustomSide',turn);put('wCustomStat',0);put('wCustomDelta',1);call('CustomChangeStage');assert get(actor+'MonAttackMod')==8 and get(target+'MonAttackMod')==8,(turn,'two copycats')
            anim_bank,anim_addr=syms['PlayCurrentMoveAnimation'];anim_old=game.memory[anim_bank,anim_addr];patch('PlayCurrentMoveAnimation',[0xc9])
            init(turn);move(turn,'PSYCH_UP');aid(1-turn,'COPYCAT');put(actor+'MonAttackMod',7);put(target+'MonAttackMod',9);call('UtilityPsychUp');assert get(actor+'MonAttackMod')==9 and get(target+'MonAttackMod')==11,(turn,'copycat psych up',get(actor+'MonAttackMod'),get(target+'MonAttackMod'))
            init(turn);move(turn,'AMNESIA');aid(1-turn,'COPYCAT');put(actor+'MonAttackMod',4);put('wCustomSide',turn);call('CustomAmnesia');assert get(actor+'MonAttackMod')==7 and get(target+'MonAttackMod')==10,(turn,'copycat stage reset',get(actor+'MonAttackMod'),get(target+'MonAttackMod'))
            init(turn);move(turn,'TRANSFORM');aid(1-turn,'COPYCAT');put(actor+'MonAttackMod',7);put(target+'MonAttackMod',9);call('TransformEffect_');assert get(actor+'MonAttackMod')==9 and get(target+'MonAttackMod')==11,(turn,'copycat transform',get(actor+'MonAttackMod'),get(target+'MonAttackMod'))
            game.memory[anim_bank,anim_addr]=anim_old
            for stat in range(6):
                init(turn);aid(1-turn,'MIRROR_ARMOR');put('wCustomSide',1-turn);put('wCustomStat',stat);put('wCustomDelta',254);call('CustomChangeStage');assert game.memory[addr(target+'MonStatMods')+stat]==7 and game.memory[addr(actor+'MonStatMods')+stat]==5,(turn,stat,'mirror armor')
            init(turn);aid(0,'MIRROR_ARMOR');aid(1,'MIRROR_ARMOR');put('wCustomSide',1-turn);put('wCustomStat',0);put('wCustomDelta',255);call('CustomChangeStage');assert get(target+'MonAttackMod')==7 and get(actor+'MonAttackMod')==6,(turn,'mirror recursion')
            init(turn);aid(turn,'CLEAR_BODY');aid(1-turn,'MIRROR_ARMOR');put('wCustomSide',1-turn);put('wCustomStat',0);put('wCustomDelta',255);call('CustomChangeStage');assert get(target+'MonAttackMod')==7 and get(actor+'MonAttackMod')==7,(turn,'clear body blocks reflection')
            init(turn);aid(turn,'NEUTRALIZING_GAS');aid(1-turn,'MIRROR_ARMOR');put('wCustomSide',1-turn);put('wCustomStat',0);put('wCustomDelta',255);call('CustomChangeStage');assert get(target+'MonAttackMod')==6 and get(actor+'MonAttackMod')==7,(turn,'suppressed mirror armor')
            init(turn);aid(turn,'MIRROR_ARMOR');put('wCustomSide',turn);put('wCustomStat',0);put('wCustomDelta',255);call('CustomChangeStage');assert get(actor+'MonAttackMod')==7 and get(target+'MonAttackMod')==6,(turn,'mirror self reduction')
            for attack,offense,want in [('TACKLE',200,200),('FACADE',200,200),('EMBER',200,200),('STONE_PRESS',200,100)]:
                ap,tp=init(turn);move(turn,attack);aid(turn,'STRONGMAN');word(ap+'Attack',100);word(ap+'Defense',100);word(ap+'Special',offense);call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack');assert game.register_file.B==want,(turn,attack,'strongman',game.register_file.B,want)
            # Critical hits use the holder's unmodified Special, not unmodified Attack.
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'STRONGMAN');put('wCriticalHitOrOHKO',1);put('w'+('Enemy' if turn else 'Player')+'BattleStatus3',8);word('w'+('Enemy' if turn else 'Player')+'MonUnmodifiedAttack',100);word('w'+('Enemy' if turn else 'Player')+'MonUnmodifiedSpecial',200);call('GetDamageVarsForEnemyAttack' if turn else 'GetDamageVarsForPlayerAttack');assert game.register_file.B==200,(turn,'critical strongman',game.register_file.B)
        for slot,name in [(1,'COPYCAT'),(4,'STRONGMAN'),(5,'MIRROR ARMOR')]:
            metadata('wPartyMon1','MR_MIME',slot,17);call('AbilityEnsureMon',HL=addr('wPartyMon1'));assert game.register_file.A==255
            game.memory[0xff40]=0;call('AbilityDrawDescription',A=255);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name);assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(slot,name)
        # Greedy rewards only a participating holder and never stacks.
        init();metadata('wPartyMon1','MEOWTH',2);put('wPartyCount',1);put('wAbilitySide',0);aid(0,'GREEDY');call('AbilityEntry')
        game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3]=[0x00,0x12,0x34];put('wd72d',0);call('PrintEndBattleText')
        assert bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3])==bytes([0x00,0x24,0x68]),(version,bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3]),get('wPartyCount'),get('wPartyMon1Type1'),get('wAbilityFlags'))
        game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3]=[0x60,0x00,0x00];call('AbilityGreedyPrize')
        assert bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3])==bytes([0x99,0x99,0x99])
        game.memory[addr('wAbilityFlags')]=0;game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3]=[0x00,0x12,0x34];call('AbilityGreedyPrize')
        assert bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3])==bytes([0x00,0x12,0x34])
        metadata('wPartyMon1','MEOWTH',1);game.memory[addr('wAbilityFlags')]=64;call('AbilityGreedyPrize')
        assert bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3])==bytes([0x00,0x12,0x34])
        # Resourceful max PP, 63 cap, PP Ups, live/box/daycare sources and healing.
        init();metadata('wPartyMon1','MEOWTH',3);put('wPartyCount',1);put('wPartySpecies',ids['MEOWTH']);game.memory[addr('wPartySpecies')+1]=255
        put('wWhichPokemon',0);put('wMonDataLocation',0);put('wCurrentMenuItem',0);put('wPartyMon1Moves',MOVES['GROWL']);put('wPartyMon1PP',0xc0|50)
        call('GetMaxPP');assert get('wMaxPP')==63,(version,'max PP',get('wMaxPP'))
        put('wPartyMon1Moves',MOVES['TACKLE']);put('wPartyMon1PP',20);call('GetMaxPP');assert get('wMaxPP')==40,(version,'base max',get('wMaxPP'))
        put('wPartyMon1Moves',MOVES['GROWL']);put('wPartyMon1PP',0xc0|50);put('wIsInBattle',0);call('HealParty')
        assert get('wPartyMon1PP')==0xc0|63,(version,'heal',get('wPartyMon1PP'))
        call('HealParty');assert get('wPartyMon1PP')==0xc0|63
        put('wMonDataLocation',4);put('wPlayerMonNumber',0);put('wBattleMonMoves',MOVES['TACKLE']);put('wBattleMonPP',20);put('wPlayerBattleStatus3',0)
        call('GetMaxPP');assert get('wMaxPP')==40
        put('wPlayerBattleStatus3',8);call('GetMaxPP');assert get('wMaxPP')==35
        put('wPlayerBattleStatus3',0)
        for root,location in [('wBoxMon1',2),('wDayCareMon',3)]:
            metadata(root,'MEOWTH',3);put(root+'Moves',MOVES['TACKLE']);put(root+'PP',20);put('wWhichPokemon',0);put('wMonDataLocation',location);call('GetMaxPP');assert get('wMaxPP')==40,(root,get('wMaxPP'))
        # Capsule gain/loss adjusts by the real change at the PP-Up cap.
        for base_move,packed,gained in [('TACKLE',20,25),('GROWL',0xc0|50,0xc0|52)]:
            metadata('wPartyMon1','MEOWTH',1);put('wPartyMon1Moves',MOVES[base_move]);put('wPartyMon1PP',packed);put('wPartyMon1Moves' ,MOVES[base_move]);game.memory[addr('wPartyMon1Moves')+1:addr('wPartyMon1Moves')+4]=[0,0,0]
            word('wNatureMonPtr',addr('wPartyMon1'));rng(2);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==3 and get('wPartyMon1PP')==gained,(version,base_move,'gain',get('wPartyMon1PP'),gained)
            rng(0);call('AbilityCapsuleApply');assert get('wPartyMon1Type1')>>5==1 and get('wPartyMon1PP')==packed,(version,base_move,'loss',get('wPartyMon1PP'),packed)
        # A PP Up at the storage cap must not spill into its two count bits.
        metadata('wPartyMon1','MEOWTH',3);put('wPartyMon1Moves',MOVES['GROWL']);put('wPartyMon1PP',0xc0|63);put('wUsingPPUp',1)
        game.memory[addr('wNormalMaxPPList')]=40;call('AddBonusPP',HL=addr('wPartyMon1PP'),DE=addr('wNormalMaxPPList'))
        assert get('wPartyMon1PP')==0xc0|63
        # Newly obtained Resourceful Pokémon and moves receive their bonus immediately.
        init();put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0);put('wCurEnemyLVL',20);put('wcf91',ids['MEOWTH']);rng(2,0,0,0);call('AddPartyMon')
        assert get('wPartyMon1Type1')>>5==3,(version,'new ability',get('wPartyMon1Type1'))
        for i in range(4):
            m=game.memory[addr('wPartyMon1Moves')+i]
            if m:
                bank,base=syms['Moves'];normal=game.memory[bank,base+(m-1)*6+5]
                assert game.memory[addr('wPartyMon1PP')+i]==min(normal+5,63),(version,'new PP',m)
        put('wWhichPokemon',0);put('wIsInBattle',0);put('wMoveNum',MOVES['GROWL'])
        game.memory[addr('wPartyMon1Moves'):addr('wPartyMon1Moves')+4]=[MOVES['TACKLE'],0,0,0]
        game.memory[addr('wPartyMon1PP'):addr('wPartyMon1PP')+4]=[40,0,0,0]
        call('LearnMove');assert game.memory[addr('wPartyMon1Moves')+1]==MOVES['GROWL'] and game.memory[addr('wPartyMon1PP')+1]==45,(version,'learn PP')
        init();put('wEnemyMonSpecies2',ids['MEOWTH']);put('wCurEnemyLVL',20);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',3)
        rng(0);call('LoadEnemyMonData');assert game.memory[addr('wActiveAbilities')+1]==ab['RESOURCEFUL']
        for i in range(4):
            m=game.memory[addr('wEnemyMonMoves')+i]
            if m:
                bank,base=syms['Moves'];normal=game.memory[bank,base+(m-1)*6+5]
                assert game.memory[addr('wEnemyMonPP')+i]==min(normal+5,63),(version,'wild PP',m,game.memory[addr('wEnemyMonPP')+i],normal)
        # A third PP Up preserves its count while reaching the six-bit cap.
        metadata('wPartyMon1','MEOWTH',3);put('wPartyMon1PP',0xc0|59);put('wUsingPPUp',1);game.memory[addr('wNormalMaxPPList')]=40
        call('AddBonusPP',HL=addr('wPartyMon1PP'),DE=addr('wNormalMaxPPList'));assert get('wPartyMon1PP')==0xc0|63
        # Exact 10%, 15%, 25% rolls, including high-byte rejection.
        for percent in (10,15,20,25,30):
            success=0
            for value in range(200):rng(value);call('AbilityRoll',BC=percent<<8);success+=bool(game.register_file.F&16)
            assert success==2*percent
            rng(255,200,0);call('AbilityRoll',BC=percent<<8);assert game.register_file.F&16 and state['index']==3
        # Priority includes +2 versus +1 and Counter's -1 becoming 0.
        for player,enemy,quick_side,want in [('TACKLE','QUICK_ATTACK',0,0),('QUICK_ATTACK','QUICK_ATTACK',0,1),('COUNTER','TACKLE',0,0),('TACKLE','COUNTER',1,0),('GROWL','TACKLE',0,0),('TACKLE','TACKLE',1,2)]:
            init();move(0,player);move(1,enemy);aid(quick_side,'QUICK_REFLEXES');call('AbilityPriority');assert get('wAbilityCheckResult')==want,(player,enemy,quick_side,get('wAbilityCheckResult'))
        init();move(0,'TACKLE');move(1,'TACKLE');aid(0,'QUICK_REFLEXES');call('AbilityPriority');assert get('wAbilityCheckResult')==1
        call('AbilityAttempt');call('AbilityPriority');assert get('wAbilityCheckResult')==0
        put('wAbilitySide',0);call('AbilityEntry');call('AbilityPriority');assert get('wAbilityCheckResult')==1
        for hp,quick,want in [(79,False,0),(80,False,2),(79,True,1),(80,True,0)]:
            init();move(0,'AMBUSH');move(1,'QUICK_ATTACK');word('wEnemyMonHP',hp)
            if quick:aid(0,'QUICK_REFLEXES')
            call('AbilityPriority');assert get('wAbilityCheckResult')==want,('Ambush priority',hp,quick)
        for invalid in (0,247,255):
            call('AbilityMoveFlags',A=invalid);assert game.register_file.A==0
        # All implemented and reserved descriptions render without changing IDs.
        game.memory[0xff40]=0
        for n in range(1,252):
            active=bytes(game.memory[addr('wActiveAbilities'):addr('wActiveAbilities')+2]);game.memory[addr('wTileMap'):addr('wTileMap')+360]=[0x7f]*360;call('AbilityDrawDescription',A=n)
            assert bytes(game.memory[addr('wActiveAbilities'):addr('wActiveAbilities')+2])==active
            assert game.memory[addr('wTileMap')+4*20+2]!=0x7f,n
        for n,name in [(1,'POISON LEAF'),(135,'MAGIC BOUNCE'),(143,'ACIDIC'),(146,'DIGESTIVE ACID')]:
            call('AbilityDrawDescription',A=n);expected=bytes(0x7f if c==' ' else 0x80+ord(c)-ord('A') for c in name)
            assert bytes(game.memory[addr('wTileMap')+4*20+2:addr('wTileMap')+4*20+2+len(name)])==expected,(n,name)
        # AI avoids selecting a guaranteed-failing Will-O-Wisp against Water Veil.
        init();move(1,'WILL_O_WISP');aid(0,'WATER_VEIL');call('UtilityAIStatusScore');assert get('wCustomRandomValue')==1
        # Ancient is persistent stat scaling; nature remains independent.
        for species in ('SQUIRTLE','WARTORTLE','BLASTOISE'):
            for nature in (0,33,195):
                root='wPartyMon1';game.memory[addr(root):addr(root)+44]=[0]*44;metadata(root,species,1,nature);put(root+'Level',50);word(root+'HP',100);word(root+'MaxHP',100);word('wNatureMonPtr',addr(root));call('NatureMigrateOne');base=readword(root+'MaxHP')
                metadata(root,species,3,nature);call('NatureMigrateOne');assert readword(root+'MaxHP')==base*120//100,(species,nature,base,readword(root+'MaxHP'))
                expected=readword(root+'MaxHP');word(root+'HP',expected-20);call('NatureMigrateOne');assert readword(root+'HP')==expected-20
                word(root+'HP',0);call('NatureMigrateOne');assert readword(root+'HP')==0
                # Capsule leaving Ancient removes HP bonus without reviving or changing nature.
                rng(0);call('AbilityCapsuleApply');assert readword(root+'MaxHP')==base and readword(root+'HP')==0 and get(root+'CatchRate')==nature
        # Native wild creation and capture agree on Ancient's maximum HP.
        maxima=[]
        for slot in (1,3):
            put('wEnemyMonSpecies2',ids['SQUIRTLE']);put('wCurEnemyLVL',20);put('wIsInBattle',1);put('wNatureMode',2);put('wNatureEnemySlot',slot)
            game.memory[addr('wNatureIDs')+1]=0;game.memory[addr('wNatureStatSources')+1]=0;rng(0)
            call('LoadEnemyMonData');maxima.append(readword('wEnemyMonMaxHP'))
        assert maxima[1]==maxima[0]*120//100,('wild Ancient',maxima)
        put('wPartyCount',0);put('wMonDataLocation',0x80);put('wcf91',ids['SQUIRTLE']);put('wCurEnemyLVL',20);call('AddPartyMon')
        assert get('wPartyMon1Type1')>>5==3 and readword('wPartyMon1MaxHP')==maxima[1]
        # Actual PC and daycare round trips preserve Ancient without stacking HP.
        put('wPartyCount',0);put('wMonDataLocation',0x80);put('wIsInBattle',0);put('wCurEnemyLVL',20);put('wcf91',ids['SQUIRTLE']);rng(2,0,0,0)
        call('AddPartyMon');assert get('wPartyMon1Type1')>>5==3
        maximum=readword('wPartyMon1MaxHP');word('wPartyMon1HP',maximum-10)
        put('wNumInBox',0);put('wWhichPokemon',0);put('wMoveMonType',1);call('MoveMon')
        assert get('wBoxMon1Type1')>>5==3
        put('wRemoveMonFromBox',0);call('RemovePokemon');assert get('wPartyCount')==0
        put('wMoveMonType',0);put('wWhichPokemon',0);put('wcf91',ids['SQUIRTLE']);call('MoveMon')
        assert readword('wPartyMon1MaxHP')==maximum and readword('wPartyMon1HP')==maximum-10
        put('wRemoveMonFromBox',1);call('RemovePokemon')
        put('wMoveMonType',3);put('wWhichPokemon',0);put('wcf91',ids['SQUIRTLE']);call('MoveMon')
        assert get('wDayCareMonType1')>>5==3
        put('wRemoveMonFromBox',0);call('RemovePokemon');put('wDayCareInUse',1)
        put('wMoveMonType',2);put('wWhichPokemon',0);put('wcf91',ids['SQUIRTLE']);call('MoveMon')
        assert get('wPartyMon1Type1')>>5==3 and readword('wPartyMon1MaxHP')==maximum
        before=bytes(game.memory[addr('wPartyMon1'):addr('wPartyMon1')+44])
        call('SaveSAVtoSRAM0');call('SaveSAVtoSRAM2');game.memory[addr('wPartyMon1'):addr('wPartyMon1')+44]=[0]*44
        call('LoadSAV0');call('LoadSAV2');assert bytes(game.memory[addr('wPartyMon1'):addr('wPartyMon1')+44])==before
        # Execute complete native move flows; only presentation is stubbed.
        for n in ('PrintText','PrintMonName1Text','PlayMoveAnimation','PlayCurrentMoveAnimation',
                  'PlayCurrentMoveAnimation2','PrintCriticalOHKOText','DisplayEffectiveness',
                  'RandomizeDamage','DelayFrames','Delay3','Func_78e98','PlayBattleAnimation',
                  'DrawPlayerHUDAndHPBar','DrawEnemyHUDAndHPBar','UpdateHPBar2','MoveAnimation',
                  'HideSubstituteShowMonAnim','ReshowSubstituteAnim','DrawHUDsAndHPBars'):
            patch(n,[0xc9])
        def execute(attack,turn,actor=None,target=None,pp=20,status=0,hp=160,actor_hp=160,counter_damage=None,random_value=0,subhp=None,screens=0,target_types=None,target_entry=False,bide_damage=None,actor_status=0):
            ap,tp=init(turn)
            put('wActionResultOrTookBattleTurn',0);put('wMonIsDisobedient',0)
            for side in (0,1):
                prefix='wEnemy' if side else 'wPlayer';move(side,attack)
                for n in ('DisabledMove','DisabledMoveNumber','NumAttacksLeft','NumHits'):put(prefix+n,0)
            for pref in ('wBattleMon','wPartyMon1','wEnemyMon','wEnemyMon1'):
                put(pref+'Species',ids['BULBASAUR'] if pref in ('wBattleMon','wPartyMon1') else ids['CHARMANDER'])
                put(pref+'Level',50);put(pref+'PP',pp);put(pref+'Moves',MOVES[attack])
            aid(turn,actor);aid(1-turn,target);put(tp+'Status',status);put(ap+'Status',actor_status);word(tp+'HP',hp);word(ap+'HP',actor_hp);rng(random_value)
            if target_types:
                put(tp+'Type1',TYPES[target_types[0]]);put(tp+'Type2',TYPES[target_types[1]])
            target_name='Player' if turn else 'Enemy'
            put('w'+target_name+'BattleStatus3',screens)
            if subhp is not None:
                put('w'+target_name+'BattleStatus2',16);put('w'+target_name+'SubstituteHP',subhp)
            if target_entry:
                put('wAbilitySide',1-turn);call('AbilityEntry');call('AbilityEntrySpeed')
            if bide_damage is not None:
                side='Enemy' if turn else 'Player';put('w'+side+'BattleStatus1',1);put('w'+side+'MoveEffect',0);word('w'+side+'BideAccumulatedDamage',bide_damage)
            if counter_damage is not None:
                word('wCounterDamage',counter_damage);put('wCounterRecipient',turn)
            call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove')
            return ap,tp
        for turn in (0,1):
            ap,tp=execute('TACKLE',turn,target='MULTISCALE',random_value=100); reduced=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='MOLD_BREAKER',target='MULTISCALE',random_value=100); assert 160-readword(tp+'HP')>reduced,(turn,'Mold Breaker multiscale')
            ap,tp=execute('THUNDER_WAVE',turn,target='LIMBER',random_value=100); assert get(tp+'Status')==0,(turn,'limber baseline')
            ap,tp=execute('THUNDER_WAVE',turn,actor='MOLD_BREAKER',target='LIMBER',random_value=100); assert get(tp+'Status')==64,(turn,'Mold Breaker limber')
            ap,tp=execute('WATER_GUN',turn,actor='MOLD_BREAKER',target='WATER_ABSORB',random_value=100); assert readword(tp+'HP')<160,(turn,'Mold Breaker water absorb')
            ap,tp=execute('BULLDOZE',turn,actor='MOLD_BREAKER',target='LEVITATE',target_types=('ELECTRIC','ELECTRIC'),random_value=100); assert readword(tp+'HP')<160,(turn,'Mold Breaker levitate')
            ap,tp=execute('GROWL',turn,actor='MOLD_BREAKER',target='CLEAR_BODY',random_value=100); assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==6,(turn,'Mold Breaker clear body')
            ap,tp=execute('QUICK_ATTACK',turn,actor='MOLD_BREAKER',target='PREPARED',random_value=100); assert readword(tp+'HP')<160,(turn,'Mold Breaker prepared')
            ap,tp=execute('TACKLE',turn,actor='MOLD_BREAKER',target='FLAME_BODY',random_value=0); assert get(ap+'Status')==16,(turn,'Mold Breaker preserves flame body')
            assert not (get('wStatAbilityGuard') & 128),(turn,'Mold Breaker action guard cleared')
        for turn in (0,1):
            put('wPressureEnemyTracked',0)
            ap,tp=execute('TACKLE',turn,target='PRESSURE',pp=20,random_value=100)
            active='wEnemyMonPP' if turn else 'wBattleMonPP'
            party='wEnemyMon1PP' if turn else 'wPartyMon1PP'
            assert get(active)==18 and get(party)==18,(turn,'live Pressure PP',get(active),get(party))
        for turn in (0,1):
            for attack,status in [('POISONPOWDER',8),('STUN_SPORE',64),('WILL_O_WISP',16)]:
                ap,tp=execute(attack,turn,target='SPORE_SCATTER',random_value=0)
                assert get(tp+'Status')==status and get(ap+'Status')==status,(turn,attack,'live spore scatter',get(tp+'Status'),get(ap+'Status'))
            ap,tp=execute('TACKLE',turn,actor='SPORE_SCATTER',target='FLAME_BODY',random_value=0)
            assert get(ap+'Status')==16 and get(tp+'Status')==16,(turn,'reactive spore scatter',get(ap+'Status'),get(tp+'Status'))
            ap,tp=execute('POISONPOWDER',turn,actor='IMMUNITY',target='SPORE_SCATTER',random_value=0)
            assert get(tp+'Status')==8 and get(ap+'Status')==0,(turn,'spore scatter poison immunity')
            ap,tp=execute('POISONPOWDER',turn,actor='DISCIPLINE',target='SPORE_SCATTER',random_value=0)
            assert get(tp+'Status')==8 and get(ap+'Status')==0,(turn,'spore scatter status immunity')
        for turn in (0,1):
            for attack,status in [('POISONPOWDER',8),('THUNDER_WAVE',64),('WILL_O_WISP',16)]:
                ap,tp=execute(attack,turn,target='SYNCHRONIZE',random_value=0)
                assert get(ap+'Status')==status and get(tp+'Status')==status,(turn,attack,'live synchronize',get(ap+'Status'),get(tp+'Status'))
            ap,tp=execute('FLASH_FREEZE',turn,target='SYNCHRONIZE',random_value=0)
            assert get(ap+'Status')==0 and get(tp+'Status')==32,(turn,'synchronize excludes freeze')
            ap,tp=execute('TACKLE',turn,actor='SYNCHRONIZE',target='FLAME_BODY',random_value=0)
            assert get(ap+'Status')==16 and get(tp+'Status')==16,(turn,'synchronize reactive burn')
            ap,tp=execute('QUICK_ATTACK',turn,actor='SHADOW_TOUCH',target_types=('GHOST','GHOST'),random_value=0)
            assert readword(tp+'HP')<160,(turn,'live shadow touch ghost hit')
        for turn in (0,1):
            ap,tp=execute('WATER_GUN',turn,target_types=('ROCK','GROUND'),random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('WATER_GUN',turn,target='INDOMITABLE',target_types=('ROCK','GROUND'),random_value=100);assert 160-readword(tp+'HP')==max(1,normal//2),(turn,'live indomitable',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,status=8,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='SINISTER',status=8,random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live sinister',normal,readword(tp+'HP'))
            ap,tp=execute('REST',turn,actor='DISCIPLINE',actor_hp=80,random_value=100);assert get(ap+'Status')==0 and readword(ap+'HP')==80,(turn,'discipline rest')
            for attack in ('SLEEP_POWDER','POISONPOWDER','THUNDER_WAVE','WILL_O_WISP','FLASH_FREEZE'):
                ap,tp=execute(attack,turn,target='DISCIPLINE',random_value=100);assert get(tp+'Status')==0,(turn,attack,'live discipline')
            ap,tp=execute('CONFUSE_RAY',turn,target='DISCIPLINE',random_value=100);assert not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128),(turn,'live discipline confusion')
            ap,tp=execute('TACKLE',turn,actor='DISCIPLINE',target='FLAME_BODY',random_value=0);assert get(ap+'Status')==0,(turn,'live discipline reactive')
            ap,tp=execute('VINE_WHIP',turn,actor='BIG_BLOOM',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live big bloom',readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,actor='MERCILESS',status=8,random_value=200);assert get('wCriticalHitOrOHKO')==1 and readword(tp+'HP')<160,(turn,'live merciless',get('wCriticalHitOrOHKO'))
            ap,tp=execute('TACKLE',turn,target='BARBED_SHELL',actor_hp=80,random_value=100);assert readword(ap+'HP')==60,(turn,'live barbed shell',readword(ap+'HP'))
            ap,tp=execute('WATER_GUN',turn,target='CLAY_ARMOR',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==9,(turn,'live clay armor')
            ap,tp=execute('MEGA_PUNCH',turn,actor='SHADOW_BOXING',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8,(turn,'live shadow boxing')
            ap,tp=execute('EMBER',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,actor='ANCESTOR',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live ancestor',normal,readword(tp+'HP'))
            ap,tp=execute('SONICBOOM',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('SONICBOOM',turn,actor='ANCESTOR',random_value=100);assert 160-readword(tp+'HP')==normal==20,(turn,'fixed damage',normal,readword(tp+'HP'))
            for attack in ('SLEEP_POWDER','POISONPOWDER','THUNDER_WAVE','WILL_O_WISP','FLASH_FREEZE'):
                ap,tp=execute(attack,turn,target='DOMINANCE',random_value=100);assert get(tp+'Status')==0,(turn,attack,'live dominance status')
            for attack in ('FLAMETHROWER','ICE_BEAM','THUNDERSHOCK'):
                ap,tp=execute(attack,turn,target='DOMINANCE',random_value=0);assert get(tp+'Status')==0 and readword(tp+'HP')<160,(turn,attack,'live dominance secondary')
            ap,tp=execute('TACKLE',turn,actor='INTENSE_FLAMES',target='DOMINANCE',random_value=100);assert get(tp+'Status')==0 and readword(tp+'HP')<160,(turn,'intense flames')
            ap,tp=execute('GROWL',turn,target='DOMINANCE',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7,(turn,'live dominance stat')
            ap,tp=execute('FURY_ATTACK',turn,actor='DOMINANCE',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==6,(turn,'live self drop')
            ap,tp=execute('REST',turn,actor='DOMINANCE',actor_hp=80,random_value=100);assert get(ap+'Status')&7 and readword(ap+'HP')==160,(turn,'live self rest',get(ap+'Status'),readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,actor='DOMINANCE',target='FLAME_BODY',random_value=0);assert get(ap+'Status')==0,(turn,'live reactive status')
            ap,tp=execute('EMBER',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,target='MYSTIC_SCALES',random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live mystic scales')
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='MULTISCALE',random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live multiscale')
            ap,tp=execute('DRAGON_RAGE',turn,actor='SERPENT_GRACE',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8,(turn,'live serpent grace')
            ap,tp=execute('CONFUSE_RAY',turn,target='INNER_FOCUS',random_value=100);assert not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128),(turn,'live inner focus')
            for attack in ('TACKLE','EMBER','SONICBOOM'):
                ap,tp=execute(attack,turn,actor='INTENSE_FLAMES',random_value=100);assert get(tp+'Status')==16 and readword(tp+'HP')<160,(turn,attack,'live intense flames',get(tp+'Status'))
            ap,tp=execute('BIDE',turn,actor='INTENSE_FLAMES',bide_damage=20,random_value=100);assert get(tp+'Status')==16 and readword(tp+'HP')<160,(turn,'bide intense flames',get(tp+'Status'),readword(tp+'HP'))
            ap,tp=execute('COUNTER',turn,actor='INTENSE_FLAMES',counter_damage=20,random_value=100);assert get(tp+'Status')==16 and readword(tp+'HP')<160,(turn,'counter intense flames',get(tp+'Status'),readword(tp+'HP'))
            ap,tp=execute('FIRE_BLAST',turn,actor='INTENSE_FLAMES',random_value=254);assert get(tp+'Status')==0 and readword(tp+'HP')==160,(turn,'miss')
            ap,tp=execute('TACKLE',turn,actor='INTENSE_FLAMES',target='WATER_VEIL',random_value=100);assert get(tp+'Status')==0,(turn,'water veil')
            ap,tp=execute('TACKLE',turn,actor='INTENSE_FLAMES',subhp=40,random_value=100);assert get(tp+'Status')==0,(turn,'substitute')
            ap,tp=execute('ICE_BEAM',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('ICE_BEAM',turn,actor='ABSOLUTE_ZERO',target_types=('WATER','WATER'),random_value=100);assert 160-readword(tp+'HP')==normal,(turn,'live absolute zero',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='SLEEPWALKER',actor_status=2,random_value=100);assert 160-readword(tp+'HP')==normal//2 and get(ap+'Status')==1,(turn,'sleepwalking tackle',normal,readword(tp+'HP'),get(ap+'Status'))
            ap,tp=execute('TACKLE',turn,actor_status=2,random_value=100);assert readword(tp+'HP')==160 and get(ap+'Status')==1,(turn,'ordinary sleep')
            ap,tp=execute('TACKLE',turn,actor='SLEEPWALKER',actor_status=1,random_value=100);assert 160-readword(tp+'HP')==normal and get(ap+'Status')==0,(turn,'wake')
            ap,tp=execute('SONICBOOM',turn,actor='SLEEPWALKER',actor_status=2,random_value=100);assert 160-readword(tp+'HP')==10,(turn,'sleepwalking fixed damage',readword(tp+'HP'))
            ap,tp=execute('GROWL',turn,actor='SLEEPWALKER',actor_status=2,random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==6,(turn,'sleepwalking status move')
            ap,tp=execute('TACKLE',turn,actor='SLEEPWALKER',target='NEUTRALIZING_GAS',actor_status=2,random_value=100);assert readword(tp+'HP')==160,(turn,'sleepwalker suppressed')
            if turn==0:
                ap,tp=execute('TACKLE',turn,actor='CONSERVATIVE',pp=20,random_value=0);assert get('wBattleMonPP')==20 and get('wPartyMon1PP')==20,('live conservative',get('wBattleMonPP'),get('wPartyMon1PP'))
                ap,tp=execute('METRONOME',turn,actor='CONSERVATIVE',pp=20,random_value=MOVES['TACKLE']);assert get('wBattleMonPP')==20 and get('wPartyMon1PP')==20,('conservative metronome',get('wBattleMonPP'),get('wPartyMon1PP'))
            for attack in ('SLEEP_POWDER','POISONPOWDER','THUNDER_WAVE','WILL_O_WISP','FLASH_FREEZE'):
                ap,tp=execute(attack,turn,target='ANTIVIRUS',random_value=100);assert get(tp+'Status')==0,(turn,attack,'live antivirus',get(tp+'Status'))
            for attack in ('EMBER','ICE_BEAM','THUNDERSHOCK'):
                ap,tp=execute(attack,turn,target='ANTIVIRUS',random_value=0);assert get(tp+'Status')==0 and readword(tp+'HP')<160,(turn,attack,'live antivirus secondary',get(tp+'Status'),readword(tp+'HP'))
            ap,tp=execute('REST',turn,actor='ANTIVIRUS',actor_hp=80,random_value=100);assert get(ap+'Status')==0 and readword(ap+'HP')==80,(turn,'antivirus rest',get(ap+'Status'),readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='FLUFFY',random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live fluffy physical')
            ap,tp=execute('EMBER',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,target='FLUFFY',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live fluffy fire')
            ap,tp=execute('THUNDERBOLT',turn,target='VOLT_ABSORB',hp=80,random_value=100);assert readword(tp+'HP')==120,(turn,'live volt absorb',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='SPIKY_FUR',actor_hp=80,random_value=100);assert readword(ap+'HP')==70 and readword(tp+'HP')<160,(turn,'live spiky fur')
            ap,tp=execute('TACKLE',turn,actor='GALVANIZE',target_types=('WATER','WATER'),random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['ELECTRIC'] and readword(tp+'HP')<160,(turn,'live jolteon galvanize')
            ap,tp=execute('WATER_GUN',turn,target='WATER_ABSORB',hp=80,random_value=100);assert readword(tp+'HP')==120,(turn,'live water absorb',readword(tp+'HP'))
            ap,tp=execute('SNIPE_SHOT',turn,target='WATER_ABSORB',hp=80,random_value=100);assert readword(tp+'HP')==120,(turn,'always-hit water absorb',readword(tp+'HP'))
            ap,tp=execute('WATER_GUN',turn,actor='DEEP_SEA_PRESSURE',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==6,(turn,'live deep sea pressure')
            ap,tp=execute('EMBER',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,actor='VERSATILITY',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live versatility')
            ap,tp=execute('EMBER',turn,actor='PROTEAN',random_value=100);assert get(ap+'Type1')==TYPES['FIRE'] and get(ap+'Type2')==TYPES['FIRE'] and 160-readword(tp+'HP')>normal,(turn,'live protean STAB')
            ap,tp=execute('METRONOME',turn,actor='PROTEAN',random_value=MOVES['EMBER']);assert get(ap+'Type1')==TYPES['FIRE'] and get(ap+'Type2')==TYPES['FIRE'],(turn,'protean metronome',get(ap+'Type1'))
            ap,tp=execute('WILL_O_WISP',turn,actor='QUICK_LEARNER',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8,(turn,'live quick learner')
            ap,tp=execute('GROWL',turn,actor='GENTLE_GIANT',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live gentle giant')
            ap,tp=execute('THUNDERBOLT',turn,target_types=('WATER','WATER'),random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('THUNDERBOLT',turn,target='ANCIENT_SHELL',target_types=('WATER','WATER'),random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live ancient shell',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',1-turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='WRATH',random_value=100);move(1-turn,'TACKLE');put('wActionResultOrTookBattleTurn',0);call('ExecutePlayerMove' if turn else 'ExecuteEnemyMove');assert 160-readword(ap+'HP')>normal,(turn,'live wrath',normal,readword(ap+'HP'))
            ap,tp=execute('BITE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('BITE',turn,actor='SAVAGE_JAWS',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live savage jaws',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=0);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='OVERWHELMING',random_value=0);assert 160-readword(tp+'HP')>normal,(turn,'live overwhelming critical',normal,readword(tp+'HP'))
            ap,tp=execute('SPLASH',turn,actor='SPLASHING',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8,(turn,'live splashing')
            ap,tp=execute('TACKLE',turn,target='DETERMINATION',hp=160,random_value=100);assert readword(tp+'HP')>0,(turn,'live determination nonfatal')
            ap,tp=execute('WATER_GUN',turn,target='SWIFT_SWIM',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==9,(turn,'live swift swim')
            ap,tp=execute('TACKLE',turn,actor='DESPERATION',actor_hp=53,random_value=100);with_ability=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor_hp=53,random_value=100);assert with_ability>160-readword(tp+'HP'),(turn,'live desperation')
            ap,tp=execute('TACKLE',turn,target='ANGER_POINT',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==9,(turn,'live anger point')
            ap,tp=execute('VINE_WHIP',turn,target='SAP_SIPPER',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8 and readword(tp+'HP')<160,(turn,'live sap sipper damage')
            ap,tp=execute('SLEEP_POWDER',turn,target='SAP_SIPPER',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'live sap sipper status')
            ap,tp=execute('GROWTH',turn,target='SAP_SIPPER',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7,(turn,'live sap sipper self move')
            ap,tp=execute('TACKLE',turn,actor='MOXIE',hp=1,random_value=100);assert readword(tp+'HP')==0 and get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==8,(turn,'live moxie')
            ap,tp=execute('TACKLE',turn,actor='CRUSHING_GRIP',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==6,(turn,'live crushing grip')
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='HARD_SHELL',random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live hard shell',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='MAGMAR_FLAME_BODY',random_value=0);assert get(ap+'Status')==16,(turn,'live magmar flame body')
            ap,tp=execute('TACKLE',turn,target='HOT_TEMPER',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonSpecialMod')==8,(turn,'live hot temper')
            ap,tp=execute('ICE_BEAM',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('ICE_BEAM',turn,target='MAGMA_ARMOR',random_value=100);assert 160-readword(tp+'HP')<normal,(turn,'live magma armor',normal,readword(tp+'HP'))
            ap,tp=execute('EMBER',turn,actor='VITAL_HEAT',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live vital heat')
            ap,tp=execute('TACKLE',turn,status=16,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='BURNING_RAGE',status=16,random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live burning rage',normal,readword(tp+'HP'))
            ap,tp=execute('THUNDERBOLT',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('THUNDERBOLT',turn,actor='POWER_SURGE',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live power surge',normal,readword(tp+'HP'))
            ap,tp=execute('THUNDERBOLT',turn,actor='ENERGY_DRAIN',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live energy drain',readword(ap+'HP'))
            ap,tp=execute('THUNDERBOLT',turn,actor='THUNDERSTRUCK',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128,(turn,'live thunderstruck')
            ap,tp=execute('THUNDERBOLT',turn,actor='LIVE_WIRE',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==8,(turn,'live wire')
            ap,tp=execute('TACKLE',turn,actor='GALVANIZE',target_types=('WATER','WATER'),random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['ELECTRIC'] and readword(tp+'HP')<160,(turn,'live galvanize')
            ap,tp=execute('GROWL',turn,actor='DANCER',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8,(turn,'live dancer')
            ap,tp=execute('TACKLE',turn,actor='COLD_TOUCH',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==6,(turn,'live cold touch')
            ap,tp=execute('PSYCHIC_M',turn,actor='ENCHANTRESS',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128,(turn,'live enchantress')
            ap,tp=execute('ICE_BEAM',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('ICE_BEAM',turn,actor='ICE_QUEEN',random_value=100);assert 160-readword(tp+'HP')>normal,(turn,'live ice queen',normal,readword(tp+'HP'))
            ap,tp=execute('ICE_BEAM',turn,actor='SNOW_VEIL',random_value=100);assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8,(turn,'live snow veil')
            ap,tp=execute('SWORDS_DANCE',turn,target='COPYCAT',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==9,(turn,'live copycat',get('w'+('Player' if turn else 'Enemy')+'MonAttackMod'))
            ap,tp=execute('SWORDS_DANCE',turn,actor='CLEAR_BODY',target='MIRROR_ARMOR',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==6 and get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==7,(turn,'self-inflicted Swords Dance drop')
            ap,tp=execute('BARRIER',turn,actor='CLEAR_BODY',target='MIRROR_ARMOR',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==9 and get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==6 and get('w'+('Player' if turn else 'Enemy')+'MonSpecialMod')==7,(turn,'Barrier self drop')
            ap,tp=execute('BARRIER',turn,actor='SIMPLE',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==11 and get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==5,(turn,'Simple Barrier')
            ap,tp=execute('GROWL',turn,target='MIRROR_ARMOR',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7 and get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==6,(turn,'live mirror armor')
            ap,tp=execute('SCREECH',turn,target='MIRROR_ARMOR',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==7 and get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==5,(turn,'live mirror two-stage drop')
            ap,tp=execute('EMBER',turn,target_types=('NORMAL','NORMAL'),random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,actor='EQUALIZER',target_types=('WATER','DRAGON'),random_value=100);assert 160-readword(tp+'HP')==normal,(turn,'live equalizer',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,actor='EQUALIZER',target_types=('GHOST','GHOST'),random_value=100);assert readword(tp+'HP')==160,(turn,'equalizer preserves immunity')
            ap,tp=execute('THUNDERBOLT',turn,target='LIGHTNING_ROD',random_value=100);assert readword(tp+'HP')==160,(turn,'live lightning rod',readword(tp+'HP'))
            ap,tp=execute('THUNDER_WAVE',turn,target='LIGHTNING_ROD',random_value=0);assert not get(tp+'Status'),(turn,'lightning rod blocks status')
            ap,tp=execute('THUNDERBOLT',turn,actor='NEUTRALIZING_GAS',target='LIGHTNING_ROD',random_value=100);assert readword(tp+'HP')<160,(turn,'live suppressed lightning rod',readword(tp+'HP'))
            ap,tp=execute('WATER_GUN',turn,actor='WATER_JET',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==6,(turn,'live water jet')
            ap,tp=execute('TACKLE',turn,target='INK_CLOUD',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==8,(turn,'live ink cloud')
            ap,tp=execute('TACKLE',turn,target='TOXIC_SPINES',random_value=0);assert get(ap+'Status')==8,(turn,'live toxic spines')
            ap,tp=execute('SONICBOOM',turn,actor='FOCUSED',random_value=100);assert readword(tp+'HP')==136,(turn,'live focused fixed',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,actor='EARLY_BIRD',random_value=100);put(ap+'Status',7)
            for expected in (5,3,1,0):
                call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove');assert get(ap+'Status')==expected,(turn,'live early bird sleep',expected,get(ap+'Status'));call('SequenceNewRound')
            ap,tp=execute('CUT',turn,random_value=0);normal=160-readword(tp+'HP')
            ap,tp=execute('CUT',turn,actor='DOUBLE_SCYTHES',random_value=0);assert 160-readword(tp+'HP')==normal+max(1,normal//2),(turn,'live double scythes',normal,readword(tp+'HP'))
            ap,tp=execute('SLASH',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('SLASH',turn,actor='DOUBLE_SCYTHES',random_value=100);assert 160-readword(tp+'HP')==normal,(turn,'live double scythes no proc',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='PARENTAL_BOND',random_value=100);assert 160-readword(tp+'HP')==normal+max(1,normal//4),(turn,'live parental tackle',normal,readword(tp+'HP'))
            ap,tp=execute('SONICBOOM',turn,actor='PARENTAL_BOND',random_value=0);assert readword(tp+'HP')==135,(turn,'live parental fixed',readword(tp+'HP'))
            ap,tp=execute('COUNTER',turn,actor='PARENTAL_BOND',counter_damage=20,random_value=0);assert readword(tp+'HP')==110,(turn,'live parental counter',readword(tp+'HP'))
            ap,tp=execute('BIDE',turn,actor='PARENTAL_BOND',bide_damage=20,random_value=0);assert readword(tp+'HP')==110,(turn,'live parental bide',readword(tp+'HP'))
            ap,tp=execute('DOUBLESLAP',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('DOUBLESLAP',turn,actor='PARENTAL_BOND',random_value=100);assert 160-readword(tp+'HP')==normal+max(1,(normal//2)//4),(turn,'live parental multihit',normal,readword(tp+'HP'))
            ap,tp=execute('GROWL',turn,actor='PARENTAL_BOND',random_value=100);assert get('wParentalState')==0,(turn,'parental status move',get('wParentalState'))
            ap,tp=execute('TACKLE',turn,actor='PARENTAL_BOND',hp=1,random_value=100);assert not(get('wParentalState')&2),(turn,'parental no hit after knockout')
            ap,tp=execute('TACKLE',turn,actor='PARENTAL_BOND',random_value=255);assert readword(tp+'HP')==160 and get('wParentalState')==0,(turn,'parental miss',readword(tp+'HP'),get('wParentalState'))
            ap,tp=execute('TACKLE',turn,actor='PARENTAL_BOND',target_types=('GHOST','GHOST'),random_value=100);assert readword(tp+'HP')==160 and get('wParentalState')==0,(turn,'parental immunity')
            ap,tp=execute('TACKLE',turn,random_value=100,subhp=120);normal=120-get('w'+('Player' if turn else 'Enemy')+'SubstituteHP')
            ap,tp=execute('TACKLE',turn,actor='PARENTAL_BOND',random_value=100,subhp=120);assert 120-get('w'+('Player' if turn else 'Enemy')+'SubstituteHP')==normal+max(1,normal//4),(turn,'parental substitute',normal,get('w'+('Player' if turn else 'Enemy')+'SubstituteHP'))
            ap,tp=execute('ABSORB',turn,random_value=100,actor_hp=80);normal=160-readword(tp+'HP')
            ap,tp=execute('ABSORB',turn,actor='PARENTAL_BOND',random_value=100,actor_hp=80);assert 160-readword(tp+'HP')==normal+max(1,normal//4),(turn,'parental drain',normal,readword(tp+'HP'))
            ap,tp=execute('VINE_WHIP',turn,actor='ENTANGLE',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==6,(turn,'live entangle')
            ap,tp=execute('SONICBOOM',turn,actor='THICK_VINES');assert readword(tp+'HP')==136,(turn,'fixed thick vines',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=0);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='LUCKY' ,random_value=0);assert 160-readword(tp+'HP')==max(1,normal//2),(turn,'live lucky',normal,readword(tp+'HP'))
            ap,tp=execute('BIDE',turn,actor='CHARGE',bide_damage=20);assert readword(tp+'HP')==108,(turn,'bide charge',readword(tp+'HP'))
            ap,tp=execute('COUNTER',turn,actor='CHARGE',counter_damage=20);assert readword(tp+'HP')==108,(turn,'counter charge',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='CHARGE',random_value=100);assert 160-readword(tp+'HP')==normal*130//100,(turn,'live charge',normal,readword(tp+'HP'))
            ap,tp=execute('HORN_ATTACK',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('HORN_ATTACK',turn,actor='HORN_BREAKER',random_value=100);assert 160-readword(tp+'HP')==normal*125//100,(turn,'live horn breaker',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target_types=('ROCK','ROCK'),random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='SOLID_ROCK',target_types=('ROCK','ROCK'),random_value=100);assert 160-readword(tp+'HP')==normal,(turn,'neutral or resisted solid rock')
            ap,tp=execute('SLUDGE',turn,actor='TOXIC_FUMES',random_value=0);assert get(tp+'Status')==8 and get('w'+('Player' if turn else 'Enemy')+'BattleStatus3')&1,(turn,'live toxic fumes')
            ap,tp=execute('EMBER',turn,target='CHEMICAL_REACTION',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonSpecialMod')==8,(turn,'live chemical reaction')
            ap,tp=execute('EARTHQUAKE',turn,actor='NEUTRALIZING_GAS',target='LEVITATE',random_value=100);assert readword(tp+'HP')<160,(turn,'live suppression levitate',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,actor='SLOBBER',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128,(turn,'live slobber')
            ap,tp=execute('TACKLE',turn,actor='GLUTTONY',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live gluttony',readword(ap+'HP'))
            ap,tp=execute('SONICBOOM',turn,actor='THICK_TONGUE');assert readword(tp+'HP')==134,(turn,'fixed thick tongue',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='COUNTERPUNCH',random_value=100);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'live counterpunch')
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='GUARD_UP',random_value=100);assert 160-readword(tp+'HP')==normal*80//100,(turn,'live guard up',normal,readword(tp+'HP'))
            ap,tp=execute('THUNDER_WAVE',turn,target='LIMBER',random_value=0);assert not get(tp+'Status'),(turn,'live limber status')
            ap,tp=execute('THUNDERBOLT',turn,target='LIMBER',random_value=0);assert not get(tp+'Status'),(turn,'live limber secondary')
            ap,tp=execute('DOUBLE_EDGE',turn,actor='ROCK_HEAD',actor_hp=160,random_value=100);assert readword(ap+'HP')==160,(turn,'live rock head',readword(ap+'HP'))
            ap,tp=execute('DOUBLE_EDGE',turn,actor_hp=160,random_value=100);assert readword(ap+'HP')<160,(turn,'ordinary recoil',readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,actor='BONE_COLLECTOR',actor_hp=80,hp=1,random_value=100);assert readword(ap+'HP')==100,(turn,'live bone collector',readword(ap+'HP'))
            ap,tp=execute('PSYCHIC_M',turn,actor='COLLECTIVE_MIND',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128,(turn,'live collective mind')
            ap,tp=execute('VINE_WHIP',turn,actor='HARVEST',actor_hp=80,random_value=100);assert readword(ap+'HP')==100,(turn,'live harvest',readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='THICK_TRUNK',random_value=100);assert 160-readword(tp+'HP')==normal*80//100,(turn,'live thick trunk',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='VOLATILE',hp=1,actor_hp=160,random_value=0);assert readword(ap+'HP')==128,(turn,'live volatile',readword(ap+'HP'))
            ap,tp=execute('THUNDERBOLT',turn,actor='SHORT_CIRCUIT',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&128,(turn,'live short circuit')
            ap,tp=execute('TACKLE',turn,actor='CRUSHING_CLAWS',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==6,(turn,'live crushing claws')
            ap,tp=execute('GROWL',turn,target='HYPER_CUTTER');assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==7,(turn,'live hyper cutter')
            ap,tp=execute('LEER',turn,target='HYPER_CUTTER');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==6,(turn,'hyper cutter permits defense drop')
            ap,tp=execute('SONICBOOM',turn,actor='BRUTE_FORCE');assert readword(tp+'HP')==140,(turn,'fixed damage brute force',readword(tp+'HP'))
            ap,tp=execute('COUNTER',turn,actor='BRUTE_FORCE',counter_damage=20);assert readword(tp+'HP')==120,(turn,'counter brute force',readword(tp+'HP'))
            ap,tp=execute('BIDE',turn,actor='BRUTE_FORCE',bide_damage=20);assert readword(tp+'HP')==120,(turn,'bide brute force',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='BRUTE_FORCE',random_value=100);assert 160-readword(tp+'HP')==normal*130//100,(turn,'live brute force',normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,random_value=0);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='HYPER_CUTTER',random_value=0);assert 160-readword(tp+'HP')==normal*125//100,(turn,'live hyper cutter crit',normal,readword(tp+'HP'))
            ap,tp=execute('HYPNOSIS',turn,actor='DEEP_SLEEP',random_value=7);assert get(tp+'Status')==7
            for sleep_turn in range(7):
                call('ExecutePlayerMove' if turn else 'ExecuteEnemyMove');assert get(tp+'Status')&7,(turn,'max deep sleep',sleep_turn,get(tp+'Status'));call('SequenceNewRound')
            call('ExecutePlayerMove' if turn else 'ExecuteEnemyMove');assert not(get(tp+'Status')&7),(turn,'max deep sleep wake')
            ap,tp=execute('HYPNOSIS',turn,actor='DEEP_SLEEP',random_value=2);assert get(tp+'Status')==3,(turn,'live deep sleep',get(tp+'Status'))
            ap,tp=execute('METRONOME',turn,actor='DEEP_SLEEP',random_value=MOVES['HYPNOSIS']);assert get(tp+'Status')==7 and game.memory[addr('wDeepSleepPending')+1-turn]&1,(turn,'called sleep extended')
            ap,tp=execute('METRONOME',turn,actor='DREAMCATCHER',actor_hp=80,random_value=MOVES['HYPNOSIS']);assert readword(ap+'HP')==100 and get(tp+'Status')&7,(turn,'called sleep healed')
            ap,tp=execute('HYPNOSIS',turn,actor='DREAMCATCHER',actor_hp=80,random_value=2);assert readword(ap+'HP')==100 and get(tp+'Status')==2,(turn,'live dreamcatcher',readword(ap+'HP'),get(tp+'Status'))
            ap,tp=execute('EARTHQUAKE',turn,actor='SANDMAN',random_value=2);assert get(tp+'Status')==2,(turn,'live sandman',get(tp+'Status'))
            ap,tp=execute('EARTHQUAKE',turn,actor='EARTHSHAKER',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonSpeedMod')==6,(turn,'live earthshaker')
            ap,tp=execute('EARTHQUAKE',turn,target='EARTH_EATER',hp=80,random_value=0);assert readword(tp+'HP')==120,(turn,'live earth eater',readword(tp+'HP'))
            ap,tp=execute('EARTHQUAKE',turn,target='EARTH_EATER',hp=80,random_value=0,target_types=('FLYING','FLYING'));assert readword(tp+'HP')==120,(turn,'earth eater despite type immunity',readword(tp+'HP'))
            ap,tp=execute('FISSURE',turn,target='EARTH_EATER',hp=80,random_value=255);assert readword(tp+'HP')==80,(turn,'earth eater miss',readword(tp+'HP'))
            ap,tp=execute('SONICBOOM',turn,actor='NOCTURNAL',status=1);assert readword(tp+'HP')==136,(turn,'live fixed nocturnal',readword(tp+'HP'))
            ap,tp=execute('COUNTER',turn,actor='NOCTURNAL',status=1,counter_damage=20);assert readword(tp+'HP')==112,(turn,'counter nocturnal',readword(tp+'HP'))
            ap,tp=execute('BIDE',turn,actor='NOCTURNAL',status=1,bide_damage=20);assert readword(tp+'HP')==112,(turn,'bide nocturnal',readword(tp+'HP'))
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='CURSED_TOUCH',random_value=0);assert get('wEnemyResidual' if turn else 'wPlayerResidual')&2,(turn,'live cursed touch')
            call('ResidualClearAll')
            ap,tp=execute('TACKLE',turn,target='CURSED_BODY',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'DisabledMoveNumber')==MOVES['TACKLE'] and get('w'+('Enemy' if turn else 'Player')+'DisabledMove')==0x12,(turn,'live cursed body')
            target_hp=readword(tp+'HP');call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove');assert readword(tp+'HP')==target_hp and get('w'+('Enemy' if turn else 'Player')+'DisabledMove')==0x11,(turn,'disabled next action')
            ap,tp=execute('PSYBEAM',turn,actor='MIND_GAMES',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==8,(turn,'live mind games secondary')
            ap,tp=execute('CONFUSE_RAY',turn,actor='MIND_GAMES',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==8,(turn,'live mind games')
            ap,tp=execute('TACKLE',turn,target='GAS_BODY',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonAccuracyMod')==6,(turn,'live gas body')
            ap,tp=execute('SONICBOOM',turn,actor='LIQUIDATE');assert readword(tp+'HP')==136,(turn,'fixed liquidate',readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target_types=('FIRE','FIRE'));normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='LIQUIDATE',target_types=('FIRE','FIRE'));assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['WATER'] and 160-readword(tp+'HP')>normal,(turn,'live liquidate')
            ap,tp=execute('METRONOME',turn,actor='LIQUIDATE',target_types=('FIRE','FIRE'),random_value=MOVES['TACKLE']);assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['WATER'] and readword(tp+'HP')<160,(turn,'metronome liquidate')
            ap,tp=execute('TACKLE',turn,target='SPIKED_SHELL',actor_hp=80);assert readword(ap+'HP')==70,(turn,'live spiked shell')
            ap,tp=execute('EARTHQUAKE',turn,actor='CONTAMINATION',random_value=0);assert get(tp+'Status')==8,(turn,'live contamination',get(tp+'Status'))
            ap,tp=execute('TACKLE',turn,target='STICKY_BODY',random_value=0);assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==6,(turn,'live sticky body')
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='SOFT_BODY',random_value=100);assert 160-readword(tp+'HP')==max(1,normal*75//100),(turn,'live soft body',normal,readword(tp+'HP'))
            ap,tp=execute('SONICBOOM',turn,actor='REFRIGERATE');assert readword(tp+'HP')==136,(turn,'fixed refrigerate',readword(tp+'HP'))
            ap,tp=execute('ICE_BEAM',turn,target_types=('WATER','WATER'));resisted=160-readword(tp+'HP')
            ap,tp=execute('ICE_BEAM',turn,actor='ICEBREAKER',target_types=('WATER','WATER'));assert 160-readword(tp+'HP')>resisted,(turn,'live icebreaker')
            ap,tp=execute('TACKLE',turn,target_types=('GRASS','GRASS'));normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='REFRIGERATE',target_types=('GRASS','GRASS'));assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['ICE'] and 160-readword(tp+'HP')>normal,(turn,'live refrigerate')
            ap,tp=execute('METRONOME',turn,actor='REFRIGERATE',target_types=('GRASS','GRASS'),random_value=MOVES['TACKLE']);assert get('w'+('Enemy' if turn else 'Player')+'MoveType')==TYPES['ICE'] and readword(tp+'HP')<160,(turn,'metronome refrigerate')
            ap,tp=execute('TACKLE',turn,target='FLAME_BODY',random_value=0);assert get(ap+'Status')==16,(turn,'live flame body')
            ap,tp=execute('DOUBLESLAP',turn,target='STAMINA',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==9,(turn,'live stamina')
            ap,tp=execute('SWORDS_DANCE',turn,target='COMPETITIVE',random_value=0);assert get('w'+('Player' if turn else 'Enemy')+'MonAttackMod')==8,(turn,'live competitive')
            ap,tp=execute('POISONPOWDER',turn,target='MAGIC_BOUNCE');assert get(ap+'Status')==8 and get(tp+'Status')==0,(turn,'live bounce')
            ap,tp=execute('GROWL',turn,target='MAGIC_BOUNCE');assert get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==6
            ap,tp=execute('ABSORB',turn,target='LIQUID_OOZE',actor_hp=80,random_value=100);damage=160-readword(tp+'HP');assert readword(ap+'HP')==80-max(1,damage//2),(turn,'live liquid ooze',damage,readword(ap+'HP'))
            ap,tp=execute('ABSORB',turn,target='LIQUID_OOZE',actor_hp=1,random_value=100);assert readword(ap+'HP')==0,(turn,'ooze knockout')
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='TECHNICIAN',random_value=100);assert 160-readword(tp+'HP')==normal*150//100,(turn,normal,readword(tp+'HP'))
            # Threshold triggers also run immediately after recoil and poison,
            # before the opposing Pokémon can take its action.
            ap,tp=execute('TACKLE',turn,random_value=100);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='AMBUSH',random_value=100);assert 160-readword(tp+'HP')==normal*125//100
            ap,tp=execute('DOUBLESLAP',turn,random_value=100);multi=160-readword(tp+'HP')
            ap,tp=execute('DOUBLESLAP',turn,actor='AMBUSH',random_value=100);assert 160-readword(tp+'HP')==2*((multi//2)*125//100),(turn,multi,readword(tp+'HP'))
            ap,tp=execute('DIG',turn,random_value=100);assert readword(tp+'HP')==160;call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove');normal=160-readword(tp+'HP')
            ap,tp=execute('DIG',turn,actor='AMBUSH',random_value=100);assert readword(tp+'HP')==160;call('ExecuteEnemyMove' if turn else 'ExecutePlayerMove')
            assert 160-readword(tp+'HP')==normal*125//100,(turn,normal,readword(tp+'HP'))
            ap,tp=execute('SEISMIC_TOSS',turn,actor='AMBUSH');assert readword(tp+'HP')==98
            ap,tp=execute('BIDE',turn,actor='AMBUSH',bide_damage=20);assert readword(tp+'HP')==110,(turn,readword(tp+'HP'),get('wMoveMissed'),readword('wDamage'),get('wAbilityHit'),get('wPlayerMoveNum'),get('wPlayerMovePower'),get('wPlayerBattleStatus1'),get('wPlayerNumAttacksLeft'),readword('wPlayerBideAccumulatedDamage'))
            ap,tp=execute('BIDE',turn,target='ELUSIVE',target_entry=True,bide_damage=20)
            assert readword(tp+'HP')==120 and get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==7
            ap,tp=execute('TACKLE',turn,target='ELUSIVE',target_entry=True,random_value=254)
            assert get('wMoveMissed')==1 and get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==7
            ap,tp=execute('TACKLE',turn,target='ELUSIVE',target_entry=True,subhp=120);assert readword(tp+'HP')==160 and get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==7
            ap,tp=execute('GROWL',turn,target='ELUSIVE',target_entry=True)
            assert get('w'+('Player' if turn else 'Enemy')+'MonEvasionMod')==8
            ap,tp=execute('EARTHQUAKE',turn,actor='SAND_RUSH');assert get('w'+('Enemy' if turn else 'Player')+'MonSpeedMod')==8
            ap,tp=execute('EARTHQUAKE',turn,actor='AFTERSHOCK');assert get(tp+'Status')==64
            ap,tp=execute('EARTHQUAKE',turn,actor='AFTERSHOCK',target='SHIELD_DUST');assert get(tp+'Status')==0
            ap,tp=execute('TACKLE',turn,actor='LEECHING',actor_hp=80);damage=160-readword(tp+'HP')
            assert readword(ap+'HP')==80+max(1,damage//10),(turn,damage,readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,actor='LEECHING',actor_hp=80,subhp=20);assert readword(ap+'HP')==82
            ap,tp=execute('TACKLE',turn,target='PARASITE',subhp=120);assert game.memory[addr('wActiveAbilities')+turn]==0
            ap,tp=execute('TACKLE',turn,target='PARASITE');assert game.memory[addr('wActiveAbilities')+turn]==ab['PARASITE']
            ap,tp=execute('EARTHQUAKE',turn,target='PARASITE');assert game.memory[addr('wActiveAbilities')+turn]==0
            ap,tp=execute('SING',turn,random_value=254);assert not(get(tp+'Status')&7)
            ap,tp=execute('SING',turn,actor='MYCELIUM',random_value=254);assert get(tp+'Status')&7
            ap,tp=execute('SING',turn,actor='MYCELIUM',random_value=254,status=16);assert get(tp+'Status')==16
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='DEATH_SPORE',hp=1,random_value=0)
            assert get('wEnemyResidual' if turn else 'wPlayerResidual')&2 and get(ap+'Status')==0
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='DEATH_SPORE',hp=1,random_value=1)
            assert get(ap+'Status')==8 and not(get('wEnemyResidual' if turn else 'wPlayerResidual')&2)
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='DEATH_SPORE',hp=160)
            assert get(ap+'Status')==0 and not(get('wEnemyResidual' if turn else 'wPlayerResidual')&2)
            ap,tp=execute('TACKLE',turn,random_value=100,target_types=('ROCK','ROCK'));normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,actor='TINTED_LENS',random_value=100,target_types=('ROCK','ROCK'))
            assert 160-readword(tp+'HP')==2*normal,(turn,normal,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,actor='TINTED_LENS',random_value=100,target_types=('GHOST','GHOST'));assert readword(tp+'HP')==160
            ap,tp=execute('VINE_WHIP',turn,random_value=100,target_types=('GRASS','POISON'));normal=160-readword(tp+'HP')
            ap,tp=execute('VINE_WHIP',turn,actor='TINTED_LENS',random_value=100,target_types=('GRASS','POISON'));assert 160-readword(tp+'HP')==2*normal
            ap,tp=execute('TACKLE',turn,actor='TOXIC_SCALES',target='PARASITE');assert get(tp+'Status')==8 and game.memory[addr('wActiveAbilities')+turn]==ab['PARASITE']
            ap,tp=execute('TACKLE',turn,actor='TOXIC_SCALES');assert get(tp+'Status')==8
            ap,tp=execute('TACKLE',turn,actor='TOXIC_SCALES',target='SHIELD_DUST');assert get(tp+'Status')==0
            ap,tp=execute('SEISMIC_TOSS',turn,actor='VENOMOUS',status=8);assert readword(tp+'HP')==98
            # Infiltrator affects the damage calculation and restores intact screens.
            for attack,screen in [('TACKLE',4),('EMBER',2),('AERIAL_ACE',4),('SHOCK_WAVE',2)]:
                ap,tp=execute(attack,turn,random_value=100);normal=160-readword(tp+'HP')
                ap,tp=execute(attack,turn,screens=screen,random_value=100);screened=160-readword(tp+'HP')
                ap,tp=execute(attack,turn,actor='INFILTRATOR',screens=screen,random_value=100);bypass=160-readword(tp+'HP')
                assert bypass==normal and screened<normal,(turn,attack,normal,screened,bypass)
                assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus3')&screen
            ap,tp=execute('BRICK_BREAK',turn,actor='INFILTRATOR',screens=6,subhp=120)
            assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus3')&6==0
            assert readword(tp+'HP')<160 and get('w'+('Player' if turn else 'Enemy')+'SubstituteHP')==120
            assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus2')&16
            ap,tp=execute('TACKLE',turn,actor='INFILTRATOR',subhp=120)
            assert readword(tp+'HP')<160 and get('w'+('Player' if turn else 'Enemy')+'SubstituteHP')==120
            assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus2')&16
            ap,tp=execute('SING',turn,actor='INFILTRATOR',subhp=120,random_value=100)
            assert get(tp+'Status')&7 and get('w'+('Player' if turn else 'Enemy')+'BattleStatus2')&16
            ap,tp=init(turn);move(turn,'TACKLE');aid(turn,'INFILTRATOR');target_side='Player' if turn else 'Enemy'
            put('w'+target_side+'BattleStatus2',16);call('AbilityBeforeAction');assert not(get('w'+target_side+'BattleStatus2')&16)
            put('wPlayerMonNumber' if turn else 'wEnemyMonPartyPos',1);call('AbilityAfterAction')
            assert not(get('w'+target_side+'BattleStatus2')&16)
            ap,tp=execute('SING',turn,random_value=190);assert not(get(tp+'Status')&7)
            ap,tp=execute('SING',turn,actor='ECHOLOCATION',random_value=190);assert get(tp+'Status')&7
            for damage in (1,2,3,4,255,256,999):
                init(turn);aid(turn,'BLOODSUCKER');word('wDamage',damage);call('AbilityBloodsuckerCache');word('wDamage',max(1,damage//2));call('AbilityBloodsuckerAdd')
                assert readword('wDamage')==max(1,damage//2)+damage//4,(turn,damage,readword('wDamage'))
            for attack in ('ABSORB','DRAIN_PUNCH'):
                ap,tp=execute(attack,turn,actor='BLOODSUCKER',actor_hp=80);damage=160-readword(tp+'HP')
                assert readword(ap+'HP')==min(160,80+max(1,damage//2)+damage//4),(turn,attack,damage,readword(ap+'HP'))
            ap,tp=execute('ABSORB',turn,actor='BLOODSUCKER',actor_hp=80,hp=1);assert readword(ap+'HP')==81
            ap,tp=execute('SHADOW_LEECH',turn,actor='BLOODSUCKER',actor_hp=80,status=1);damage=160-readword(tp+'HP')
            assert readword(ap+'HP')==min(160,80+damage+damage//4),(turn,damage,readword(ap+'HP'))
            ap,tp=execute('SLEEP_POWDER',turn,random_value=220);assert not(get(tp+'Status')&7)
            ap,tp=execute('SLEEP_POWDER',turn,actor='POLLEN',random_value=220);assert get(tp+'Status')&7
            ap,tp=execute('ABSORB',turn,actor='ABSORPTION',actor_hp=80);damage=160-readword(tp+'HP')
            assert readword(ap+'HP')==min(160,80+max(1,damage//2)+damage//4),(turn,damage,readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,target='EFFECT_SPORE');assert get(ap+'Status')==8
            for attack in ('THUNDERBOLT','THUNDER_WAVE','SHOCK_WAVE','FLASH'):
                ap,tp=execute(attack,turn,target='RUBBER_SKIN');assert readword(tp+'HP')==160 and get(tp+'Status')==0,(turn,attack,readword(tp+'HP'),get(tp+'Status'))
                assert get('wMoveMissed')==1 and get('wDamageMultipliers')&127==0,(turn,attack,get('wMoveMissed'),get('wDamageMultipliers'))
                assert get('w'+('Player' if turn else 'Enemy')+'MonAccuracyMod')==7
            ap,tp=execute('TACKLE',turn,target='RUBBER_SKIN');assert readword(tp+'HP')<160
            ap,tp=init(turn);move(turn,'TACKLE');aid(1-turn,'INFLATABLE');put('wCustomTargetHadSub',1);call('AbilityAfterHit');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==7
            ap,tp=execute('EMBER',turn);fire_damage=160-readword(tp+'HP')
            ap,tp=execute('EMBER',turn,target='THICK_FAT');assert 160-readword(tp+'HP')==max(1,fire_damage//2),(turn,fire_damage,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='INFLATABLE');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==8
            ap,tp=execute('EARTHQUAKE',turn,target='INFLATABLE');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==8
            ap,tp=execute('EMBER',turn,target='INFLATABLE');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==7
            ap,tp=execute('DOUBLESLAP',turn,target='INFLATABLE');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==9
            ap,tp=execute('SING',turn,actor='SOOTHING_VOICE',actor_hp=80,random_value=254);assert readword(ap+'HP')==100
            ap,tp=execute('SNARL',turn,actor='SOOTHING_VOICE',actor_hp=80);assert readword(ap+'HP')==100
            ap,tp=execute('TACKLE',turn);normal=160-readword(tp+'HP')
            ap,tp=execute('TACKLE',turn,target='ILLUSION');assert 160-readword(tp+'HP')==max(1,normal//2),(turn,normal,readword(tp+'HP'))
            ap,tp=execute('DOUBLESLAP',turn);multi=160-readword(tp+'HP')
            ap,tp=execute('DOUBLESLAP',turn,target='ILLUSION');assert abs((160-readword(tp+'HP'))-multi//2)<=1,(turn,multi,readword(tp+'HP'))
            ap,tp=execute('TACKLE',turn,target='NINE_LIVES',hp=1);assert readword(tp+'HP')==1
            ap,tp=execute('SEISMIC_TOSS',turn,target='NINE_LIVES',hp=10);assert readword(tp+'HP')==1
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='AFTERMATH',hp=1)
            assert readword(tp+'HP')==0 and get('wEnemyResidual' if turn else 'wPlayerResidual')&2
            call('ResidualClearAll');ap,tp=execute('TACKLE',turn,target='AFTERMATH',hp=160)
            assert not(get('wEnemyResidual' if turn else 'wPlayerResidual')&2)
            ap,tp=execute('EMBER',turn,actor='FOXFIRE');assert get(tp+'Status')==16 and get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==8
            put('wAbilityOldStatus',0);call('AbilityFoxfire');assert get('w'+('Enemy' if turn else 'Player')+'MonSpecialMod')==8
            ap,tp=execute('LICK',turn,actor='FOXS_CUNNING');assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8
            call('AbilitySandAfterAction');assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8
            ap,tp=execute('METRONOME',turn,random_value=MOVES['TACKLE']);normal=160-readword(tp+'HP')
            ap,tp=execute('METRONOME',turn,actor='UNPREDICTABLE',random_value=MOVES['TACKLE']);assert 160-readword(tp+'HP')>normal,(turn,normal,readword(tp+'HP'))
            ap,tp=init(turn);aid(turn,'MOON_CHILD');word(ap+'HP',80);put('wResidualRoundDone',0);call('AbilityEndRound');assert readword(ap+'HP')==90
            for status in (8,16):
                ap,tp=init(turn);aid(turn,'MAGIC_GUARD');word(ap+'HP',80);put(ap+'Status',status)
                put('w'+('Enemy' if turn else 'Player')+'BattleStatus2',128);call('HandlePoisonBurnLeechSeed')
                assert readword(ap+'HP')==80 and readword(tp+'HP')==160,(turn,status,readword(ap+'HP'))
            ap,tp=init(turn);aid(turn,'MAGIC_GUARD');word(ap+'HP',80);put('w'+('Enemy' if turn else 'Player')+'BattleStatus2',128);call('HandlePoisonBurnLeechSeed');assert readword(ap+'HP')==80
            ap,tp=init(turn);aid(turn,'MAGIC_GUARD');word(ap+'HP',80);put('wCustomSide',turn);put('wCustomChance',0);put('wCustomDelta',3);call('ResidualFraction');assert readword(ap+'HP')==80
            ap,tp=init(turn);call('ResidualClearAll');aid(turn,'MAGIC_GUARD');word(ap+'HP',80);put('wResidualRoundDone',0)
            residual='wEnemyResidual' if turn else 'wPlayerResidual'
            game.memory[addr(residual):addr(residual)+5]=[2,2,2,0,20];call('ResidualEndRound');assert readword(ap+'HP')==80,(turn,readword(ap+'HP'));call('ResidualClearAll')
            ap,tp=execute('TAKE_DOWN',turn,actor='MAGIC_GUARD',actor_hp=80);assert readword(ap+'HP')==80 and readword(tp+'HP')<160
            ap,tp=execute('TACKLE',turn,actor='MAGIC_GUARD',target='SPINY_ARMOR',actor_hp=80);assert readword(ap+'HP')==80 and readword(tp+'HP')<160
            ap,tp=execute('SLUDGE',turn);normal=160-readword(tp+'HP');assert get(tp+'Status')==8
            ap,tp=execute('SLUDGE',turn,actor='SHEER_FORCE');assert 160-readword(tp+'HP')>normal and get(tp+'Status')==0
            ap,tp=execute('TWINEEDLE',turn,actor='SHEER_FORCE');assert get(tp+'Status')==0 and readword(tp+'HP')<160
            ap,tp=execute('SCALD',turn,actor='SHEER_FORCE');assert get(tp+'Status')==0 and readword(tp+'HP')<160
            ap,tp=execute('TACKLE',turn,actor='RAMPAGE');dealt=160-readword(tp+'HP');assert readword(ap+'HP')==160-max(1,dealt//10),(turn,dealt,readword(ap+'HP'))
            ap,tp=execute('SEISMIC_TOSS',turn,actor='RAMPAGE');assert readword(tp+'HP')==98 and readword(ap+'HP')==154,(turn,readword(tp+'HP'),readword(ap+'HP'))
            ap,tp=execute('TACKLE',turn,actor='RAMPAGE',hp=1);assert readword(ap+'HP')==159 and readword(tp+'HP')==0
            ap,tp=execute('DOUBLESLAP',turn,actor='RAMPAGE',actor_hp=1);assert readword(ap+'HP')==0 and get('w'+('Enemy' if turn else 'Player')+'NumAttacksLeft')==0
            ap,tp=execute('TAKE_DOWN',turn,actor='PROTECTIVE_INSTINCT',actor_hp=85)
            assert readword(ap+'HP')<80 and get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==8
            ap,tp=init(turn);aid(turn,'PROTECTIVE_INSTINCT');word(ap+'HP',85);put(ap+'Status',8)
            call('HandlePoisonBurnLeechSeed')
            assert readword(ap+'HP')==75 and get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==8
            ap,tp=execute('SEISMIC_TOSS',turn,actor='MEASURED');assert readword(tp+'HP')==120
            ap,tp=execute('SEISMIC_TOSS',turn,target='THICK_HIDE');assert readword(tp+'HP')==118
            ap,tp=execute('SEISMIC_TOSS',turn,actor='MEASURED',target='THICK_HIDE');assert readword(tp+'HP')==126
            ap,tp=execute('COUNTER',turn,actor='MEASURED',target='THICK_HIDE',counter_damage=20);assert readword(tp+'HP')==133,(turn,readword(tp+'HP'),get('wMoveMissed'),get('w'+('Enemy' if turn else 'Player')+'MoveNum'),get('wUnusedC000'),get('wActiveAbilities'),game.memory[addr('wActiveAbilities')+1])
            ap,tp=execute('TACKLE',turn,target='SPINY_ARMOR',actor_hp=80);assert readword(ap+'HP')==70 and readword(tp+'HP')<160
            ap,tp=execute('EARTHQUAKE',turn,target='SPINY_ARMOR',actor_hp=80);assert readword(ap+'HP')==70 and readword(tp+'HP')<160
            ap,tp=execute('EMBER',turn,target='SPINY_ARMOR',actor_hp=80);assert readword(ap+'HP')==80 and readword(tp+'HP')<160
            ap,tp=execute('DOUBLESLAP',turn,target='SPINY_ARMOR',actor_hp=5)
            assert readword(ap+'HP')==0 and 0<readword(tp+'HP')<160
            assert get('w'+('Enemy' if turn else 'Player')+'NumAttacksLeft')==0
            ap,tp=execute('TACKLE',turn,target='SPINY_ARMOR',hp=1,actor_hp=5)
            assert readword(ap+'HP')==0 and readword(tp+'HP')==0 and game.register_file.B==0
            ap,tp=execute('EARTHQUAKE',turn,actor='BURROWER',actor_hp=80);assert readword(ap+'HP')==100
            ap,tp=execute('GROWL',turn,actor='ROLLING_DEFENSE');assert get('w'+('Enemy' if turn else 'Player')+'MonDefenseMod')==8
            ap,tp=execute('EARTHQUAKE',turn,actor='SAND_VEIL');assert get('w'+('Enemy' if turn else 'Player')+'MonEvasionMod')==8
            ap,tp=execute('SLUDGE',turn,target='SHIELD_DUST');assert get(tp+'Status')==0 and readword(tp+'HP')<160
            ap,tp=execute('FLASH',turn,target='SHIELD_DUST');assert get('w'+('Player' if turn else 'Enemy')+'MonAccuracyMod')==7 and readword(tp+'HP')<160
            ap,tp=execute('EMBER',turn,target='WATER_VEIL');assert get(tp+'Status')==0
            ap,tp=execute('WILL_O_WISP',turn,target='WATER_VEIL');assert get(tp+'Status')==0
            ap,tp=execute('SCALD',turn,target='WATER_VEIL');assert get(tp+'Status')==0
            ap,tp=execute('EMBER',turn,target='WATER_VEIL',status=32);assert get(tp+'Status')==0,('Veil still thaws',turn)
            ap,tp=execute('TACKLE',turn,actor='REPULSIVE');assert get('w'+('Player' if turn else 'Enemy')+'BattleStatus1')&8
            ap,tp=execute('TACKLE',turn,target='POISON_POINT');assert get(ap+'Status')==8 and not(get('w'+('Enemy' if turn else 'Player')+'BattleStatus3')&1)
            ap,tp=execute('VINE_WHIP',turn,actor='POISON_LEAF');assert get(tp+'Status')==8 and not(get('w'+('Player' if turn else 'Enemy')+'BattleStatus3')&1)
            ap,tp=execute('TACKLE',turn,target='POISON_POINT',hp=1);assert readword(tp+'HP')==0 and get(ap+'Status')==8
            ap,tp=execute('WATER_GUN',turn,pp=15);normal=160-readword(tp+'HP')
            ap,tp=execute('WATER_GUN',turn,actor='WATER_PRESSURE',pp=15);assert 160-readword(tp+'HP')>normal
            assert get('wAbilityPPLeft')==15,('before-deduction PP',turn,get('wAbilityPPLeft'))
            ap,tp=execute('TWINEEDLE',turn,target='SHIELD_DUST');blocked_hp=readword(tp+'HP');assert get(tp+'Status')==0
            ap,tp=execute('TWINEEDLE',turn);assert get(tp+'Status')==8 and readword(tp+'HP')==blocked_hp
            ap,tp=execute('TWINEEDLE',turn,target='SHELL_GUARD');assert get('w'+('Player' if turn else 'Enemy')+'MonDefenseMod')==9
            ap,tp=execute('TACKLE',turn,actor='FRENZY',hp=1);assert readword(tp+'HP')==0 and get('w'+('Enemy' if turn else 'Player')+'MonAttackMod')==8
        # Run Away guarantees escape from wild battles, never trainer battles.
        for n in ('PlaySoundWaitForCurrent','WaitForSoundToFinish','SaveScreenTilesToBuffer1','LoadScreenTilesFromBuffer1'):patch(n,[0xc9])
        for battle,want in [(1,True),(2,False)]:
            init();aid(0,'RUN_AWAY');put('wBattleType',0);put('wIsInBattle',battle);put('wEnemyMonSpecies',ids['PIDGEY']);call('TryRunningFromBattle')
            assert bool(game.register_file.F&16)==want,('Run Away',battle)
        # A new player's entry resets the NEW party member's entry flag only.
        metadata('wPartyMon2','CATERPIE',4);put('wWhichPokemon',1);put('wPlayerMonNumber',0)
        game.memory[addr('wAbilityFlags')]=8;game.memory[addr('wAbilityFlags')+1]=8
        call('AbilityLoadPlayer');assert game.memory[addr('wAbilityFlags')]==8 and game.memory[addr('wAbilityFlags')+1]==0
        print(f'{version}: all configured species and ability slots, damage/contact/status/crit/priority/accuracy/threshold/KO/healing effects, exact proc odds and Ancient/capsule HP scaling passed')
    finally:game.stop(save=False)

if __name__=='__main__':
    for version in ('pokered','pokeblue'):validate(version)
