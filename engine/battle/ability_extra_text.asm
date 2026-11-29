SECTION "Expanded ability descriptions", ROMX, BANK[$39]

; Extended IDs from 280 onward use this separate bank.
AbilityDrawExtraDescription:
 ld a, [wAbilityResolvedExtended]
 sub AB_ICE_QUEEN - ABILITY_EXTENDED
 cp 109
 jr nc, .none
 ld c, a
 ld b, 0
 sla c
 rl b
 ld hl, AbilityExtraTextPointers
 add hl, bc
 ld a, [hli]
 ld d, [hl]
 ld e, a
 coord hl, 2, 4
 jp PlaceString
.none
 ld de, AbilityExtraNone
 coord hl, 2, 4
 jp PlaceString

AbilityExtraTextPointers:
	dw AbilityText280, AbilityText281, AbilityText282, AbilityText283
	dw AbilityText284, AbilityText285, AbilityText286, AbilityText287
	dw AbilityText288, AbilityText289, AbilityText290, AbilityText291
	dw AbilityText292, AbilityText293, AbilityText294, AbilityText295
	dw AbilityText296, AbilityText297, AbilityText298, AbilityText299
	dw AbilityText300, AbilityText301, AbilityText302, AbilityText303
	dw AbilityText304, AbilityText305, AbilityText306, AbilityText307
	dw AbilityText308, AbilityText309, AbilityText310, AbilityText311
	dw AbilityText312, AbilityText313, AbilityText314, AbilityText315
	dw AbilityText316, AbilityText317, AbilityText318, AbilityText319
	dw AbilityText320, AbilityText321
	dw AbilityText322, AbilityText323, AbilityText324, AbilityText325
	dw AbilityText326, AbilityText327, AbilityText328, AbilityText329
	dw AbilityText330, AbilityText331, AbilityText332, AbilityText333
	dw AbilityText334, AbilityText335, AbilityText336, AbilityText337
	dw AbilityText338, AbilityText339, AbilityText340, AbilityText341
	dw AbilityText342, AbilityText343, AbilityText344, AbilityText345
	dw AbilityText346, AbilityText347, AbilityText348, AbilityText349
	dw AbilityText350, AbilityText351, AbilityText352, AbilityText353
	dw AbilityText354, AbilityText355, AbilityText356, AbilityText357
	dw AbilityText358, AbilityText359, AbilityText360, AbilityText361
	dw AbilityText362, AbilityText363, AbilityText364, AbilityText365
	dw AbilityText366, AbilityText367, AbilityText368, AbilityText369
	dw AbilityText370, AbilityText371, AbilityText372, AbilityText373
	dw AbilityText374, AbilityText375, AbilityText376, AbilityText377
	dw AbilityText378, AbilityText379, AbilityText380, AbilityText381
	dw AbilityText382, AbilityText383, AbilityText384, AbilityText385
	dw AbilityText386, AbilityText387, AbilityText388
AbilityExtraNone:
	db "NO ABILITY@"
AbilityText280:
	db "ICE QUEEN",$4e,"Ice moves x1.25",$4e,"above half HP.@"
AbilityText281:
	db "POWER SURGE",$4e,"Electric moves",$4e,"x1.15 above half",$4e,"HP.@"
AbilityText282:
	db "ENERGY DRAIN",$4e,"Electric move:",$4e,"heal 1/8 max HP.@"
AbilityText283:
	db "THUNDERSTRUCK",$4e,"Electric hit:",$4e,"20 pct confuses",$4e,"foe.@"
AbilityText284:
	db "LIVE WIRE",$4e,"Electric move:",$4e,"Attack up 1",$4e,"once per battle.@"
AbilityText285:
	db "GALVANIZE",$4e,"Normal moves",$4e,"become Electric",$4e,"type.@"
AbilityText286:
	db "FLAME BODY",$4e,"Physical hit:",$4e,"25 pct burns",$4e,"attacker.@"
AbilityText287:
	db "MAGMA ARMOR",$4e,"Prevents freeze;",$4e,"Ice damage x0.5.@"
AbilityText288:
	db "VITAL HEAT",$4e,"Fire move: heal",$4e,"1/8 max HP.@"
AbilityText289:
	db "BURNING RAGE",$4e,"Damage x1.25 vs",$4e,"burned foe.@"
AbilityText290:
	db "MOXIE",$4e,"Knock out a foe:",$4e,"Attack up 1.@"
AbilityText291:
	db "ARMOR CRUSHER",$4e,"Bug moves are",$4e,"strong against",$4e,"Rock.@"
AbilityText292:
	db "CRUSHING GRIP",$4e,"Physical hits:",$4e,"20 pct chance to",$4e,"lower foe",$4e,"Defense 1.@"
AbilityText293:
	db "UNSTOPPABLE",$4e,"Prevents",$4e,"flinching and",$4e,"Attack drops.@"
AbilityText294:
	db "ANGER POINT",$4e,"Critical hit",$4e,"taken: Attack up",$4e,"2 once per",$4e,"battle.@"
AbilityText295:
	db "SAP SIPPER",$4e,"Grass move hit:",$4e,"Attack up 1.@"
AbilityText296:
	db "PATHETIC",$4e,"Experience",$4e,"gained is",$4e,"reduced by",$4e,"25 pct.@"
AbilityText297:
	db "SPLASHING",$4e,"Splash: Evasion",$4e,"up 1 once per",$4e,"battle.@"
AbilityText298:
	db "DETERMINATION",$4e,"At full HP,",$4e,"survive fatal",$4e,"hit at 1 HP once",$4e,"per battle.@"
AbilityText299:
	db "DESPERATION",$4e,"Physical moves",$4e,"x1.25 below 1/3",$4e,"HP.@"
AbilityText300:
	db "OVERWHELMING",$4e,"Crit and super",$4e,"hit damage x1.25",$4e,"each.@"
AbilityText301:
	db "WRATH",$4e,"Hit: next attack",$4e,"deals x1.2",$4e,"damage.@"
AbilityText302:
	db "SAVAGE JAWS",$4e,"Biting moves",$4e,"deal x1.3",$4e,"damage.@"
AbilityText303:
	db "ANCIENT SHELL",$4e,"Super-effective",$4e,"damage x0.75.@"
AbilityText304:
	db "GENTLE GIANT",$4e,"Status move:",$4e,"heal 1/8 max HP.@"
AbilityText305:
	db "PERFECT COPY",$4e,"Transform: heal",$4e,"1/4 max HP once",$4e,"per battle.@"
AbilityText306:
	db "UNSTABLE DNA",$4e,"Transformed:",$4e,"heal 1/16 HP per",$4e,"turn.@"
AbilityText307:
	db "SHAPESHIFTER",$4e,"Transform: Speed",$4e,"up 1 once per",$4e,"battle.@"
AbilityText308:
	db "COPY MASTER",$4e,"Transformed",$4e,"moves have 10",$4e,"PP.@"
AbilityText309:
	db "VERSATILITY",$4e,"Off-type moves",$4e,"deal x1.2",$4e,"damage.@"
AbilityText310:
	db "ADAPTABLE",$4e,"Resisted hits",$4e,"deal x1.2",$4e,"damage.@"
AbilityText311:
	db "FLEXIBLE",$4e,"Super-effective",$4e,"damage x0.75.@"
AbilityText312:
	db "QUICK LEARNER",$4e,"Off-type move:",$4e,"Speed up 1 once",$4e,"per battle.@"
AbilityText313:
	db "PROTEAN",$4e,"Changes type to",$4e,"the move used.@"
AbilityText314:
	db "LIQUID BODY",$4e,"Physical damage",$4e,"received x0.8.@"
AbilityText315:
	db "WATER ABSORB",$4e,"Water hits heal",$4e,"1/4 maximum HP.@"
AbilityText316:
	db "DEEP SEA",$4e,"PRESSURE",$4e,"Water hits:",$4e,"20 pct chance to",$4e,"lower foe Speed",$4e,"1 stage.@"
AbilityText317:
	db "SPIKY FUR",$4e,"Physical",$4e,"attacker loses",$4e,"1/16 maximum HP.@"
AbilityText318:
	db "VOLT ABSORB",$4e,"Electric hits",$4e,"heal 1/4 maximum",$4e,"HP.@"
AbilityText319:
	db "HEAT WAVE",$4e,"Foe loses 1/16",$4e,"max HP per turn",$4e,"unless Fire",$4e,"type.@"
AbilityText320:
	db "MAGMA COAT",$4e,"Super-effective",$4e,"damage x0.75.@"
AbilityText321:
	db "FLUFFY",$4e,"Physical x0.7;",$4e,"Fire damage x2.@"

AbilityText322:
	db "CONSERVATIVE",$4e,"Moves: 25 pct",$4e,"chance to save",$4e,"PP.@"
AbilityText323:
	db "TRACE",$4e,"Copies foe",$4e,"ability until",$4e,"switch out.@"
AbilityText324:
	db "ANTIVIRUS",$4e,"Immune to major",$4e,"status",$4e,"conditions.@"
AbilityText325:
	db "OVERCLOCK",$4e,"Normal move:",$4e,"Speed up 1 once",$4e,"per battle.@"
AbilityText326:
	db "DOWNLOAD",$4e,"Entry: Attack up",$4e,"1 if foe Defense",$4e,"is below their",$4e,"Special; else",$4e,"Special up 1.@"
AbilityText327:
	db "ANCIENT POWER",$4e,"Hits: 10 pct to",$4e,"raise Attack,",$4e,"Defense, Speed",$4e,"and Special by",$4e,"1 once per",$4e,"battle.@"
AbilityText328:
	db "MIND'S EYE",$4e,"Ignore foe",$4e,"Evasion; Normal",$4e,"and Fighting hit",$4e,"Ghosts.@"
AbilityText329:
	db "EXECUTIONER",$4e,"Physical x1.2 vs",$4e,"foes below half",$4e,"HP.@"
AbilityText330:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Defense down 1",$4e,"once per battle.@"
AbilityText331:
	db "HEAVY SLEEPER",$4e,"Asleep: heal",$4e,"1/16 HP each",$4e,"turn.@"
AbilityText332:
	db "SLEEPWALKER",$4e,"Acts asleep;",$4e,"deals half",$4e,"damage.@"
AbilityText333:
	db "ABSOLUTE ZERO",$4e,"Ice attacks",$4e,"ignore Ice",$4e,"resistance.@"
AbilityText334:
	db "LIGHTNING SPEED",$4e,"Electric moves",$4e,"gain 1 priority.@"
AbilityText335:
	db "INTENSE FLAMES",$4e,"Damaging hits",$4e,"burn the target.@"
AbilityText336:
	db "MYSTIC SCALES",$4e,"Special damage",$4e,"received x0.8.@"
AbilityText337:
	db "SERPENT GRACE",$4e,"Dragon move:",$4e,"Evasion up 1",$4e,"once per battle.@"
AbilityText338:
	db "MARVEL SCALE",$4e,"Status: Defense",$4e,"up 1 until",$4e,"cured.@"
AbilityText339:
	db "MULTISCALE",$4e,"At full HP:",$4e,"damage x0.5.@"
AbilityText340:
	db "INNER FOCUS",$4e,"Prevents",$4e,"flinching and",$4e,"confusion.@"
AbilityText341:
	db "DOMINANCE",$4e,"Foe cannot lower",$4e,"stats or add",$4e,"status.@"
AbilityText342:
	db "ANCESTOR",$4e,"All move types",$4e,"get same-type",$4e,"bonus.@"
AbilityText343:
	db "MERCILESS",$4e,"Critical hits vs",$4e,"poisoned",$4e,"targets.@"
AbilityText344:
	db "BARBED SHELL",$4e,"Contact attacker",$4e,"loses 1/8 of its",$4e,"maximum HP.@"
AbilityText345:
	db "TRICKSTER",$4e,"Damage x1.25 vs",$4e,"confused foes.@"
AbilityText346:
	db "SHADOW AMBUSH",$4e,"Ghost x1.3 vs",$4e,"foe at full HP.@"
AbilityText347:
	db "CLAY ARMOR",$4e,"Water damage",$4e,"taken x0.5; when",$4e,"hit by Water,",$4e,"Attack up 2.@"
AbilityText348:
	db "TECTONIC WRATH",$4e,"Ground damage",$4e,"x1.5.@"
AbilityText349:
	db "POISON POINT",$4e,"Contact hit",$4e,"taken: 20 pct",$4e,"chance to poison",$4e,"attacker.@"
AbilityText350:
	db "SHADOW BOXING",$4e,"Punch: Evasion",$4e,"or Speed up 1 at",$4e,"random.@"
AbilityText351:
	db "GIGANTISM",$4e,"Maximum HP x2.@"
AbilityText352:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Defense down 1",$4e,"stage.@"
AbilityText353:
	db "SPIKED SHELL",$4e,"Contact attacker",$4e,"loses 1/16 of",$4e,"its maximum HP.@"
AbilityText354:
	db "INDOMITABLE",$4e,"First super",$4e,"effective hit",$4e,"taken per battle",$4e,"deals half",$4e,"damage.@"
AbilityText355:
	db "SINISTER",$4e,"Physical x1.25",$4e,"vs poisoned",$4e,"foes.@"
AbilityText356:
	db "RECOVERY",$4e,"At turn end:",$4e,"heal 1/8 max HP",$4e,"if foe is",$4e,"poisoned.@"
AbilityText357:
	db "SHARP VINES",$4e,"Critical chance",$4e,"up 25 percentage",$4e,"points.@"
AbilityText358:
	db "BIG BLOOM",$4e,"Grass move: heal",$4e,"1/8 maximum HP.@"
AbilityText359:
	db "DISCIPLINE",$4e,"Immune to major",$4e,"status,",$4e,"confusion",$4e,"and flinching.@"

AbilityText360:
	db "HAPPY RETURN",$4e,"Transform below",$4e,"full HP: heal",$4e,"1/4 max HP once",$4e,"per battle.@"
AbilityText361:
	db "DUELIST",$4e,"First damaging",$4e,"Fighting hit:",$4e,"Defense up 1",$4e,"once per battle.@"
AbilityText362:
	db "SHELL REFLEX",$4e,"When physically",$4e,"hit: Speed up 1",$4e,"once per battle.@"
AbilityText363:
	db "EFFICIENT",$4e,"Damage moves:",$4e,"20 pct chance to",$4e,"save PP.@"
AbilityText364:
	db "KINDLING",$4e,"Damaging Normal",$4e,"move: next Fire",$4e,"attack damage",$4e,"x1.3. Does not",$4e,"stack; lost on",$4e,"switch.@"
AbilityText365:
	db "ANCIENT MALICE",$4e,"Damaging hits:",$4e,"10 pct chance to",$4e,"confuse foe.@"
AbilityText366:
	db "TOXIC PURSUIT",$4e,"Damaging moves",$4e,"gain priority 1",$4e,"vs poisoned",$4e,"foes.@"
AbilityText367:
	db "CAREGIVER",$4e,"Heal Bell heals",$4e,"each living ally",$4e,"1/8 max HP, once",$4e,"per battle.@"
AbilityText368:
	db "BORROWED",$4e,"STRENGTH",$4e,"Damaging moves",$4e,"copied using",$4e,"Duplicate hit",$4e,"again for half",$4e,"damage.@"
AbilityText369:
	db "HORN SPECIALIST",$4e,"Horn Attack,",$4e,"Pierce and Horn",$4e,"Drill use the",$4e,"Fighting bonus",$4e,"but Normal type",$4e,"matchups.@"

AbilityText370:
	db "BEAR RAGE",$4e,"Below half HP:",$4e,"Attack up 1 once",$4e,"per battle.@"
AbilityText371:
	db "FURNACE",$4e,"When physically",$4e,"hit: Special up",$4e,"1 stage.@"
AbilityText372:
	db "FLAME BODY",$4e,"Contact hit",$4e,"taken: 20 pct",$4e,"chance to burn",$4e,"attacker.@"
AbilityText373:
	db "BLAZE",$4e,"At or below 1/3",$4e,"HP: Fire damage",$4e,"x1.5.@"

AbilityText374:
	db "SPORE SCATTER",$4e,"Foe inflicts",$4e,"major status:",$4e,"inflict the same",$4e,"status on foe.@"
AbilityText375:
	db "LIGHTWEIGHT",$4e,"Physical hit:",$4e,"Evasion up 1",$4e,"once per battle.@"

AbilityText376:
	db "WOOL COAT",$4e,"Physical damage",$4e,"received x0.8.@"
AbilityText377:
	db "WOOL COAT",$4e,"Physical x0.75;",$4e,"Fire damage",$4e,"x1.5.@"
AbilityText378:
	db "SHED WOOL",$4e,"Below half HP:",$4e,"heal 1/5 max HP",$4e,"once per battle.@"
AbilityText379:
	db "CHARGE UP",$4e,"When hit: next",$4e,"Electric attack",$4e,"damage x1.3.@"
AbilityText380:
	db "STATIC",$4e,"Contact hit",$4e,"taken: 20 pct",$4e,"chance to",$4e,"paralyze foe.@"

AbilityText381:
	db "BLUFF",$4e,"On entry: 50 pct",$4e,"chance to lower",$4e,"foe Attack 1",$4e,"stage.@"
AbilityText382:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Attack down 1",$4e,"stage.@"
AbilityText383:
	db "PREPARED",$4e,"Blocks opposing",$4e,"priority moves.@"
AbilityText384:
	db "HUGE POWER",$4e,"Doubles Attack",$4e,"when calculating",$4e,"move damage.@"

AbilityText385:
	db "SYNCHRONIZE",$4e,"Burn, poison or",$4e,"para also",$4e,"affects foe.@"
AbilityText386:
	db "SHADOW TOUCH",$4e,"Normal moves",$4e,"become Ghost",$4e,"type.@"
AbilityText387:
	db "PRESSURE",$4e,"Foe spends 1",$4e,"extra PP on",$4e,"moves targeting",$4e,"this mon.@"

AbilityText388:
	db "MOLD BREAKER",$4e,"Moves bypass",$4e,"many defensive",$4e,"foe abilities.@"

; Only suppress defenses while the Mold Breaker holder executes its move.
; Contact and other reactions are deliberately absent from these lists.
; Input B is queried side, C is its base ability; C becomes zero if bypassed.
AbilityMoldBreakerSuppress:
 ld b, d
 ld c, e
 ld a, [wStatAbilityGuard]
 bit 7, a
 ret z
 ld a, [H_WHOSETURN]
 cp b
 ret z
 ld hl, wActiveAbilities
 and a
 jr z, .actorAbility
 inc hl
.actorAbility
 ld a, [hl]
 cp ABILITY_EXTENDED
 ret nz
 ld hl, wActiveAbilityExtended
 ld a, [H_WHOSETURN]
 and a
 jr z, .actorExtended
 inc hl
.actorExtended
 ld a, [hl]
 cp AB_MOLD_BREAKER - ABILITY_EXTENDED
 ret nz
 ld a, c
 cp ABILITY_EXTENDED
 jr z, .extended
 ld d, c
 ld hl, MoldBreakerNormalDefenses
 jr .scan
.extended
 ld hl, wActiveAbilityExtended
 ld a, b
 and a
 jr z, .targetExtended
 inc hl
.targetExtended
 ld d, [hl]
 ld hl, MoldBreakerExtendedDefenses
.scan
 ld a, [hli]
 and a
 ret z
 cp d
 jr nz, .scan
 ld e, 0
 ret

MoldBreakerNormalDefenses:
 db AB_VINE_GUARD, AB_WATER_VEIL, AB_SHELL_ARMOR, AB_SHIELD_DUST, AB_HARD_SHELL, AB_BATTLE_ARMOR
 db AB_WONDER_SKIN, AB_SAND_ARMOR, AB_KEEN_EYE, AB_THICK_HIDE, AB_IRON_WILL
 db AB_RUBBER_SKIN, AB_THICK_FAT, AB_STENCH, AB_SUBTERRANEAN, AB_DAMP, AB_CLOUD_NINE
 db AB_MIND_READER, AB_STEADFAST, AB_ELEGANT_MANE, AB_MENTAL_SHIELD
 db AB_MAGIC_BOUNCE, AB_CLEAR_BODY, AB_JELLY_BODY, AB_LEVITATE, AB_IMMUNITY
 db AB_STURDY, AB_OBLIVIOUS, AB_UNAWARE, AB_MAGNETIC_FIELD, AB_UNYIELDING, AB_BLUBBER, AB_SOFT_BODY
 db AB_DEEPSEA_PEARL
 db AB_ONIX_STURDY, AB_EARTH_EATER, AB_HYPER_CUTTER, AB_THICK_TRUNK
 db AB_THICK_SKULL, AB_RESILIENCE, AB_LIMBER, AB_GUARD_UP, AB_ARMORED
 db AB_SOLID_ROCK, AB_LUCKY, 0
MoldBreakerExtendedDefenses:
 db AB_LIGHTNING_ROD - ABILITY_EXTENDED, AB_COSMIC_CORE - ABILITY_EXTENDED
 db AB_MIRROR_ARMOR - ABILITY_EXTENDED, AB_MAGMA_ARMOR - ABILITY_EXTENDED
 db AB_UNSTOPPABLE - ABILITY_EXTENDED, AB_DETERMINATION - ABILITY_EXTENDED
 db AB_ANCIENT_SHELL - ABILITY_EXTENDED, AB_FLEXIBLE - ABILITY_EXTENDED
 db AB_LIQUID_BODY - ABILITY_EXTENDED, AB_WATER_ABSORB - ABILITY_EXTENDED
 db AB_VOLT_ABSORB - ABILITY_EXTENDED, AB_MAGMA_COAT - ABILITY_EXTENDED
 db AB_FLUFFY - ABILITY_EXTENDED, AB_ANTIVIRUS - ABILITY_EXTENDED
 db AB_MYSTIC_SCALES - ABILITY_EXTENDED, AB_MULTISCALE - ABILITY_EXTENDED
 db AB_INNER_FOCUS - ABILITY_EXTENDED, AB_DOMINANCE - ABILITY_EXTENDED
 db AB_CLAY_ARMOR - ABILITY_EXTENDED, AB_INDOMITABLE - ABILITY_EXTENDED
 db AB_DISCIPLINE - ABILITY_EXTENDED, AB_WOOL_COAT - ABILITY_EXTENDED
 db AB_AMPHAROS_WOOL - ABILITY_EXTENDED, AB_PREPARED - ABILITY_EXTENDED, 0


AbilityStrongmanCheck:
 xor a
 ld [wAbilityCheckResult], a
 callab AbilityActorResult
 ld a, [wAbilityCheckResult]
 push af
 xor a
 ld [wAbilityCheckResult], a
 pop af
 cp ABILITY_EXTENDED
 ret nz
 ld a, [wAbilityResolvedExtended]
 cp AB_STRONGMAN - ABILITY_EXTENDED
 ret nz
 ld hl, wPlayerMoveType
 ld a, [H_WHOSETURN]
 and a
 jr z, .check
 ld hl, wEnemyMoveType
.check
 ld a, [hl]
 cp FIRE
 ret nc
 ld a, 1
 ld [wAbilityCheckResult], a
 ret
