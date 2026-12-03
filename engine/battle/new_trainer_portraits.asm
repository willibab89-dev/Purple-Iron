SECTION "New trainer portraits", ROMX, BANK[$3b]

; Carry and DE identify a map-specific replacement. Clear carry means retain
; the original class portrait. Trainer rosters and class mechanics are intact.
FindNewTrainerPortrait::
 ld hl, NewTrainerPortraitAssignments
.loop
 ld a, [hli]
 cp $ff
 jr z, .none
 ld b, a
 ld a, [wCurMap]
 cp b
 jr nz, .skip4
 ld a, [hli]
 ld b, a
 ld a, [wTrainerClass]
 cp b
 jr nz, .skip3
 ld a, [hli]
 ld b, a
 ld a, [wTrainerNo]
 cp b
 jr nz, .skip2
 ld a, [hli]
 ld e, a
 ld d, [hl]
 scf
 ret
.skip4
 inc hl
.skip3
 inc hl
.skip2
 inc hl
 inc hl
 jr .loop
.none
 and a
 ret

; map, trainer class, team number, compressed portrait
NewTrainerPortraitAssignments::
 db PEWTER_HOUSE_2, SUPER_NERD, 1
 dw NewTrainer_supernerd2
 db PEWTER_HOUSE_2, SCIENTIST, 14
 dw NewTrainer_teachermale
 db VERMILION_HOUSE_2, SUPER_NERD, 2
 dw NewTrainer_supernerd2
 db VERMILION_HOUSE_2, SAILOR, 1
 dw NewTrainer_soldier
 db VIRIDIAN_SCHOOL, BUG_CATCHER, 1
 dw NewTrainer_schoolboy
 db VIRIDIAN_SCHOOL, JR_TRAINER_F, 24
 dw NewTrainer_teacherfemale
 db CERULEAN_HOUSE_1, JR_TRAINER_F, 25
 dw NewTrainer_teacherfemale
 db VERMILION_HOUSE_1, SCIENTIST, 15
 dw NewTrainer_teachermale
 db LAVENDER_HOUSE_2, JR_TRAINER_F, 26
 dw NewTrainer_teacherfemale
 db FUCHSIA_HOUSE_1, SCIENTIST, 16
 dw NewTrainer_teachermale
 db ROUTE_3, YOUNGSTER, 1
 dw NewTrainer_schoolboy
 db ROUTE_3, YOUNGSTER, 2
 dw NewTrainer_youngster2
 db ROUTE_25, YOUNGSTER, 5
 dw NewTrainer_youngster3
 db ROUTE_11, YOUNGSTER, 10
 dw NewTrainer_richboy
 db ROUTE_25, YOUNGSTER, 6
 dw NewTrainer_youngster2
 db ROUTE_11, YOUNGSTER, 11
 dw NewTrainer_youngster3
 db VIRIDIAN_FOREST, BUG_CATCHER, 2
 dw NewTrainer_bugcatcher2
 db ROUTE_3, BUG_CATCHER, 5
 dw NewTrainer_bugcatcher2
 db ROUTE_3, LASS, 2
 dw NewTrainer_lass2
 db ROUTE_8, LASS, 15
 dw NewTrainer_eccentricgirl
 db ROUTE_24, LASS, 7
 dw NewTrainer_twins
 db ROUTE_13, BEAUTY, 4
 dw NewTrainer_beauty2
 db CELADON_GYM, BEAUTY, 1
 dw NewTrainer_kimono
 db CELADON_GYM, BEAUTY, 2
 dw NewTrainer_richgirl
 db ROUTE_17, BIKER, 9
 dw NewTrainer_biker2
 db ROUTE_15, BIKER, 4
 dw NewTrainer_biker2
 db FIGHTING_DOJO, BLACKBELT, 2
 dw NewTrainer_blackbelt2
 db VIRIDIAN_GYM, BLACKBELT, 7
 dw NewTrainer_blackbelt2
 db MANSION_2, BURGLAR, 4
 dw NewTrainer_burglar2
 db CINNABAR_GYM, BURGLAR, 2
 dw NewTrainer_firebreather
 db VICTORY_ROAD_1, COOLTRAINER_M, 4
 dw NewTrainer_challenger
 db POKEMONTOWER_4, CHANNELER, 4
 dw NewTrainer_channeler2
 db SS_ANNE_8, GENTLEMAN, 2
 dw NewTrainer_elder
 db ROUTE_11, ENGINEER, 2
 dw NewTrainer_engineer2
 db ROUTE_18, BIRD_KEEPER, 9
 dw NewTrainer_falkener
 db ROUTE_14, BIRD_KEEPER, 12
 dw NewTrainer_hunter
 db ROUTE_12, FISHER, 4
 dw NewTrainer_fisherman2
 db FUCHSIA_GYM, JUGGLER, 5
 dw NewTrainer_juggler2
 db SILPH_CO_3F, SCIENTIST, 3
 dw NewTrainer_scientist
 db ROCKET_HIDEOUT_3, ROCKET, 14
 dw NewTrainer_rockettamer
 db ROCKET_HIDEOUT_1, ROCKET, 8
 dw NewTrainer_soldier
 db ROUTE_9, JR_TRAINER_M, 6
 dw NewTrainer_sprinter
 db ROUTE_8, SUPER_NERD, 3
 dw NewTrainer_supernerd2
 db VICTORY_ROAD_3, COOLTRAINER_F, 2
 dw NewTrainer_superstarfemale
 db VICTORY_ROAD_3, COOLTRAINER_M, 2
 dw NewTrainer_superstarmale
 db ROUTE_19, SWIMMER, 3
 dw NewTrainer_swimmer2
 db FUCHSIA_GYM, TAMER, 1
 dw NewTrainer_tamer
 db CELADON_GYM, JR_TRAINER_F, 10
 dw NewTrainer_teacherfemale
 db SILPH_CO_2F, SCIENTIST, 2
 dw NewTrainer_teachermale
 db $ff

NewTrainerPortraits::
NewTrainer_beauty2:: INCBIN "pic/new_trainers/beauty2.pic"
NewTrainer_biker2:: INCBIN "pic/new_trainers/biker2.pic"
NewTrainer_blackbelt2:: INCBIN "pic/new_trainers/blackbelt2.pic"
NewTrainer_bugcatcher2:: INCBIN "pic/new_trainers/bugcatcher2.pic"
NewTrainer_burglar2:: INCBIN "pic/new_trainers/burglar2.pic"
NewTrainer_challenger:: INCBIN "pic/new_trainers/challenger.pic"
NewTrainer_channeler2:: INCBIN "pic/new_trainers/channeler2.pic"
NewTrainer_eccentricgirl:: INCBIN "pic/new_trainers/eccentricgirl.pic"
NewTrainer_elder:: INCBIN "pic/new_trainers/elder.pic"
NewTrainer_engineer2:: INCBIN "pic/new_trainers/engineer2.pic"
NewTrainer_falkener:: INCBIN "pic/new_trainers/falkener.pic"
NewTrainer_firebreather:: INCBIN "pic/new_trainers/firebreather.pic"
NewTrainer_fisherman2:: INCBIN "pic/new_trainers/fisherman2.pic"
NewTrainer_hunter:: INCBIN "pic/new_trainers/hunter.pic"
NewTrainer_juggler2:: INCBIN "pic/new_trainers/juggler2.pic"
NewTrainer_kimono:: INCBIN "pic/new_trainers/kimono.pic"
NewTrainer_lass2:: INCBIN "pic/new_trainers/lass2.pic"
NewTrainer_richboy:: INCBIN "pic/new_trainers/richboy.pic"
NewTrainer_richgirl:: INCBIN "pic/new_trainers/richgirl.pic"
NewTrainer_rockettamer:: INCBIN "pic/new_trainers/rockettamer.pic"
NewTrainer_schoolboy:: INCBIN "pic/new_trainers/schoolboy.pic"
NewTrainer_scientist:: INCBIN "pic/new_trainers/scientist.pic"
NewTrainer_soldier:: INCBIN "pic/new_trainers/soldier.pic"
NewTrainer_sprinter:: INCBIN "pic/new_trainers/sprinter.pic"
NewTrainer_supernerd2:: INCBIN "pic/new_trainers/supernerd2.pic"
NewTrainer_superstarfemale:: INCBIN "pic/new_trainers/superstarfemale.pic"
NewTrainer_superstarmale:: INCBIN "pic/new_trainers/superstarmale.pic"
NewTrainer_swimmer2:: INCBIN "pic/new_trainers/swimmer2.pic"
NewTrainer_tamer:: INCBIN "pic/new_trainers/tamer.pic"
NewTrainer_teacherfemale:: INCBIN "pic/new_trainers/teacherfemale.pic"
NewTrainer_teachermale:: INCBIN "pic/new_trainers/teachermale.pic"
NewTrainer_twins:: INCBIN "pic/new_trainers/twins.pic"
NewTrainer_youngster2:: INCBIN "pic/new_trainers/youngster2.pic"
NewTrainer_youngster3:: INCBIN "pic/new_trainers/youngster3.pic"
