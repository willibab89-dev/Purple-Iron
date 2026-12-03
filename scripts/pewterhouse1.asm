PewterHouse1Script:
	call EnableAutoTextBoxDrawing
	ld hl, PewterChallengeHeader
	ld de, PewterChallengeScripts
	ld a, [wPewterChallengeCurScript]
	call ExecuteCurMapScriptInTable
	ld [wPewterChallengeCurScript], a
	ret

PewterChallengeScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

PewterHouse1TextPointers:
	dw PewterHouse1Text1
	dw PewterHouse1Text2
	dw PewterHouse1Text3

PewterHouse1Text1:
	TX_FAR _PewterHouse1Text1
	TX_ASM
	ld a, NIDORAN_M
	call PlayCry
	call WaitForSoundToFinish
	jp TextScriptEnd

PewterHouse1Text2:
	TX_ASM
	ld hl, PewterHouse1OriginalText2
	call PrintText
	jp PewterChallengeConversation

PewterHouse1OriginalText2:
	TX_FAR _PewterHouse1Text2
	db "@"

PewterHouse1Text3:
	TX_ASM
	ld hl, PewterHouse1Text3Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, PewterHouse1Text3Answer
	jr z, .show
	ld hl, PewterHouse1Text3Decline
.show
	call PrintText
	jp TextScriptEnd

PewterHouse1Text3Question:
	TX_FAR _PewterHouse1Text3Question
	db "@"
PewterHouse1Text3Answer:
	TX_FAR _PewterHouse1Text3Answer
	db "@"
PewterHouse1Text3Decline:
	TX_FAR _PewterHouse1Text3Decline
	db "@"

; A talk-only battle; this does not affect the held-item explanation.
PewterChallengeConversation:
	CheckEvent EVENT_930
	jr nz, .after
	ld hl, PewterChallengeOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, PewterChallengeHeader
	call TalkToTrainer
.done
	jp TextScriptEnd
.after
	ld hl, PewterChallengeAfter
	call PrintText
	jp TextScriptEnd

PewterChallengeHeader:
	dbEventFlagBit EVENT_930
	db 0
	dwEventFlagAddress EVENT_930
	dw PewterChallengeBefore
	dw PewterChallengeAfter
	dw PewterChallengeEnd
	dw PewterChallengeEnd
	db $ff
PewterChallengeOffer:
	text "Fancy a match with"
	line "my mountain team?"
	done
PewterChallengeBefore:
	text "These three are"
	line "tough as stone!"
	done
PewterChallengeEnd:
	text "You cracked it!"
	done
PewterChallengeAfter:
	text "That was a good"
	line "climb. Thanks!"
	done
