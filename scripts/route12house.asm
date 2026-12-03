Route12HouseScript:
	call EnableAutoTextBoxDrawing
	ld hl, FishingChallengeHeader
	ld de, FishingChallengeScripts
	ld a, [wFishingChallengeCurScript]
	call ExecuteCurMapScriptInTable
	ld [wFishingChallengeCurScript], a
	ret

FishingChallengeScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

Route12HouseTextPointers:
	dw Route12HouseText1

Route12HouseText1:
	TX_ASM
	ld a, [wd728]
	bit 5, a
	jr nz, .asm_b4cad
	ld hl, Route12HouseText_564c0
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .asm_a2d76
	lb bc, SUPER_ROD, 1
	call GiveItem
	jr nc, .BagFull
	ld hl, wd728
	set 5, [hl]
	ld hl, Route12HouseText_564c5
	jr .asm_df984
.BagFull
	ld hl, Route12HouseText_564d9
	jr .asm_df984
.asm_a2d76
	ld hl, Route12HouseText_564cf
	jr .asm_df984
.asm_b4cad
	jp FishingChallengeConversation
.asm_df984
	call PrintText
	jp TextScriptEnd

Route12HouseText_564c0:
	TX_FAR _Route12HouseText_564c0
	db "@"

Route12HouseText_564c5:
	TX_FAR _Route12HouseText_564c5
	TX_SFX_ITEM_1
	TX_FAR _Route12HouseText_564ca
	db "@"

Route12HouseText_564cf:
	TX_FAR _Route12HouseText_564cf
	db "@"

Route12HouseText_564d4:
	TX_FAR _Route12HouseText_564d4
	db "@"

Route12HouseText_564d9:
	TX_FAR _Route12HouseText_564d9
	db "@"

; The rod remains available before this entirely optional battle.
FishingChallengeConversation:
	CheckEvent EVENT_931
	jr nz, .after
	ld hl, FishingChallengeOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, FishingChallengeHeader
	call TalkToTrainer
.done
	jp TextScriptEnd
.after
	ld hl, FishingChallengeAfter
	call PrintText
	jp TextScriptEnd

FishingChallengeHeader:
	dbEventFlagBit EVENT_931
	db 0
	dwEventFlagAddress EVENT_931
	dw FishingChallengeBefore
	dw FishingChallengeAfter
	dw FishingChallengeEnd
	dw FishingChallengeEnd
	db $ff
FishingChallengeOffer:
	text "How about a match"
	line "with my best catch?"
	done
FishingChallengeBefore:
	text "Some catches are"
	line "older than others!"
	done
FishingChallengeEnd:
	text "Great catch!"
	done
FishingChallengeAfter:
	text "The SUPER ROD may"
	line "find surprises in"
	cont "familiar waters."
	done
