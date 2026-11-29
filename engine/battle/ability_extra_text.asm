SECTION "Expanded ability descriptions", ROMX, BANK[$39]

; Extended IDs from 322 onward use this separate bank.
AbilityDrawExtraDescription:
 ld a, [wAbilityResolvedExtended]
 sub AB_CONSERVATIVE - ABILITY_EXTENDED
 cp 67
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
AbilityText322:
	db "CONSERVATIVE",$4e,"Moves: 25 pct",$4e,"chance to save",$4e,"PP.@"
AbilityText323:
	db "TRACE",$4e,"Copies foe",$4e,"ability until",$4e,"switch out.@"
AbilityText324:
	db "ANTIVIRUS",$4e,"Immune to major",$4e,"status",$4e,"conditions.@"
AbilityText325:
	db "OVERCLOCK",$4e,"Normal move:",$4e,"Speed up 1 once",$4e,"per battle.@"
AbilityText326:
	db "DOWNLOAD",$4e,"Entry: Attack or",$4e,"Special up 1.@"
AbilityText327:
	db "ANCIENT POWER",$4e,"Hits: 10 pct all",$4e,"stats up 1 once",$4e,"per battle.@"
AbilityText328:
	db "MIND'S EYE",$4e,"Ignores foe",$4e,"evasion; hits",$4e,"Ghosts.@"
AbilityText329:
	db "EXECUTIONER",$4e,"Physical x1.2 vs",$4e,"foes below half",$4e,"HP.@"
AbilityText330:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Defense -1 once",$4e,"per battle.@"
AbilityText331:
	db "HEAVY SLEEPER",$4e,"Asleep: heal",$4e,"1/16 HP each",$4e,"turn.@"
AbilityText332:
	db "SLEEPWALKER",$4e,"Acts asleep;",$4e,"deals half",$4e,"damage.@"
AbilityText333:
	db "ABSOLUTE ZERO",$4e,"Ice attacks",$4e,"ignore Ice",$4e,"resistance.@"
AbilityText334:
	db "LIGHTNING SPEED",$4e,"Electric moves",$4e,"gain priority up",$4e,"1.@"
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
	db "BARBED SHELL",$4e,"Contact hurts",$4e,"foe for 1/8 max",$4e,"HP.@"
AbilityText345:
	db "TRICKSTER",$4e,"Damage x1.25 vs",$4e,"confused foes.@"
AbilityText346:
	db "SHADOW AMBUSH",$4e,"Ghost x1.3 vs",$4e,"foe at full HP.@"
AbilityText347:
	db "CLAY ARMOR",$4e,"Water damage",$4e,"x0.5; Water hit:",$4e,"Atk up 2.@"
AbilityText348:
	db "TECTONIC WRATH",$4e,"Ground damage",$4e,"x1.5.@"
AbilityText349:
	db "POISON POINT",$4e,"Contact: 20 pct",$4e,"chance to poison",$4e,"foe.@"
AbilityText350:
	db "SHADOW BOXING",$4e,"Punch: Evasion",$4e,"or Speed up 1 at",$4e,"random.@"
AbilityText351:
	db "GIGANTISM",$4e,"Maximum HP x2.@"
AbilityText352:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Defense -1.@"
AbilityText353:
	db "SPIKED SHELL",$4e,"Contact hurts",$4e,"foe for 1/16 max",$4e,"HP.@"
AbilityText354:
	db "INDOMITABLE",$4e,"First super hit:",$4e,"damage x0.5.@"
AbilityText355:
	db "SINISTER",$4e,"Physical x1.25",$4e,"vs poisoned",$4e,"foes.@"
AbilityText356:
	db "RECOVERY",$4e,"Heal 1/8 HP",$4e,"while foe is",$4e,"poisoned.@"
AbilityText357:
	db "SHARP VINES",$4e,"Critical chance",$4e,"up 25 points.@"
AbilityText358:
	db "BIG BLOOM",$4e,"Grass move: heal",$4e,"1/8 maximum HP.@"
AbilityText359:
	db "DISCIPLINE",$4e,"Immune to",$4e,"status,",$4e,"confusion,",$4e,"flinch.@"

AbilityText360:
	db "HAPPY RETURN",$4e,"Transform: heal",$4e,"1/4 HP once.@"
AbilityText361:
	db "DUELIST",$4e,"Fighting hit:",$4e,"Def up 1 once",$4e,"per battle.@"
AbilityText362:
	db "SHELL REFLEX",$4e,"Physical hit:",$4e,"Speed up 1 once",$4e,"per battle.@"
AbilityText363:
	db "EFFICIENT",$4e,"Damage moves:",$4e,"20 pct chance to",$4e,"save PP.@"
AbilityText364:
	db "KINDLING",$4e,"Normal move",$4e,"powers next Fire",$4e,"move.@"
AbilityText365:
	db "ANCIENT MALICE",$4e,"Hits: 10 pct",$4e,"chance to",$4e,"confuse foe.@"
AbilityText366:
	db "TOXIC PURSUIT",$4e,"Damage moves",$4e,"first vs",$4e,"poisoned foes.@"
AbilityText367:
	db "CAREGIVER",$4e,"Heal Bell heals",$4e,"team 1/8 HP",$4e,"once.@"
AbilityText368:
	db "BORROWED",$4e,"STRENGTH",$4e,"Duplicate moves",$4e,"hit again for",$4e,"half.@"
AbilityText369:
	db "HORN SPECIALIST",$4e,"Horn moves:",$4e,"Fighting bonus;",$4e,"Normal chart.@"

AbilityText370:
	db "BEAR RAGE",$4e,"Half HP: Attack",$4e,"up 1 once per",$4e,"battle.@"
AbilityText371:
	db "FURNACE",$4e,"Physical hit:",$4e,"Special up 1.@"
AbilityText372:
	db "FLAME BODY",$4e,"Contact: 20 pct",$4e,"burn the",$4e,"attacker.@"
AbilityText373:
	db "BLAZE",$4e,"Low HP: Fire",$4e,"moves deal x1.5",$4e,"damage.@"

AbilityText374:
	db "SPORE SCATTER",$4e,"Status received:",$4e,"also status foe.@"
AbilityText375:
	db "LIGHTWEIGHT",$4e,"Physical hit:",$4e,"Evasion up 1",$4e,"once per battle.@"

AbilityText376:
	db "WOOL COAT",$4e,"Physical damage",$4e,"received x0.8.@"
AbilityText377:
	db "WOOL COAT",$4e,"Physical x0.75;",$4e,"Fire damage",$4e,"x1.5.@"
AbilityText378:
	db "SHED WOOL",$4e,"Half HP: heal",$4e,"1/5 once per",$4e,"battle.@"
AbilityText379:
	db "CHARGE UP",$4e,"Hit: next",$4e,"Electric attack",$4e,"damage x1.3.@"
AbilityText380:
	db "STATIC",$4e,"Contact: 20 pct",$4e,"chance to",$4e,"paralyze foe.@"

AbilityText381:
	db "BLUFF",$4e,"Entry: 50 pct",$4e,"chance foe",$4e,"Attack -1.@"
AbilityText382:
	db "TERRIFYING",$4e,"Entry: foe",$4e,"Attack -1.@"
AbilityText383:
	db "PREPARED",$4e,"Blocks opposing",$4e,"priority moves.@"
AbilityText384:
	db "HUGE POWER",$4e,"Doubles Attack",$4e,"for physical",$4e,"moves.@"

AbilityText385:
	db "SYNCHRONIZE",$4e,"Burn, poison or",$4e,"para also",$4e,"affects foe.@"
AbilityText386:
	db "SHADOW TOUCH",$4e,"Normal moves",$4e,"become Ghost",$4e,"type.@"
AbilityText387:
	db "PRESSURE",$4e,"Foe uses extra",$4e,"PP targeting",$4e,"this mon.@"

AbilityText388:
	db "MOLD BREAKER",$4e,"Moves bypass foe",$4e,"defensive",$4e,"abilities.@"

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
