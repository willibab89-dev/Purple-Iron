PewterHouse2Script:
	call EnableAutoTextBoxDrawing
	ld hl, PewterHouse2TrainerHeader
	ld de, PewterHouse2ScriptPointers
	ld a, [wPewterHouse2CurScript]
	call ExecuteCurMapScriptInTable
	ld [wPewterHouse2CurScript], a
	ret

PewterHouse2ScriptPointers:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

PewterHouse2TextPointers:
	dw PewterHouse2Text1
	dw PewterHouse2Text2
	dw PewterHouse2Text3

PewterHouse2TrainerHeader:
	dbEventFlagBit EVENT_DEFEATED_PEWTER_COLLECTOR ; object 3
	db 0
	dwEventFlagAddress EVENT_DEFEATED_PEWTER_COLLECTOR
	dw PewterHouse2BattleText
	dw PewterHouse2AfterText
	dw PewterHouse2EndText
	dw PewterHouse2EndText
	db $ff

PewterHouse2Text3:
	TX_ASM
	callab IndoorNerdEarlyConversation
	jr nc, .done
	ld hl, PewterHouse2TrainerHeader
	call TalkToTrainer
.done
	jp TextScriptEnd

PewterHouse2BattleText:
	text "Show me what you"
	line "learned!"
	done
PewterHouse2EndText:
	text "Impressive!"
	done
PewterHouse2AfterText:
	text "Keep exploring!"
	done

PewterHouse2Text1:
	TX_ASM
	ld hl, PewterHouse2Text1Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, PewterHouse2Text1Answer
	jr z, .show
	ld hl, PewterHouse2Text1Decline
.show
	call PrintText
	CheckEvent EVENT_927
	jr nz, .done
	ld hl, PewterTeacherOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declineBattle
	ld hl, PewterTeacherHeader
	call TalkToTrainer
	jr .done
.declineBattle
	ld hl, PewterTeacherDeclined
	call PrintText
.done
	jp TextScriptEnd

PewterHouse2Text1Question:
	TX_FAR _PewterHouse2Text1Question
	db "@"
PewterHouse2Text1Answer:
	TX_FAR _PewterHouse2Text1Answer
	db "@"
PewterHouse2Text1Decline:
	TX_FAR _PewterHouse2Text1Decline
	db "@"

PewterHouse2Text2:
	TX_ASM
	ld hl, PewterHouse2Text2Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, PewterHouse2Text2Answer
	jr z, .show
	ld hl, PewterHouse2Text2Decline
.show
	call PrintText
	jp TextScriptEnd

PewterHouse2Text2Question:
	TX_FAR _PewterHouse2Text2Question
	db "@"
PewterHouse2Text2Answer:
	TX_FAR _PewterHouse2Text2Answer
	db "@"
PewterHouse2Text2Decline:
	TX_FAR _PewterHouse2Text2Decline
	db "@"

PewterTeacherHeader:
	dbEventFlagBit EVENT_927
	db 0
	dwEventFlagAddress EVENT_927
	dw PewterTeacherBefore
	dw PewterTeacherAfter
	dw PewterTeacherEnd
	dw PewterTeacherEnd
	db $ff
PewterTeacherOffer:
	TX_FAR _PewterTeacherOffer
	db "@"
PewterTeacherDeclined:
	TX_FAR _PewterTeacherDeclined
	db "@"
PewterTeacherBefore:
	TX_FAR _PewterTeacherBefore
	db "@"
PewterTeacherEnd:
	TX_FAR _PewterTeacherEnd
	db "@"
PewterTeacherAfter:
	TX_FAR _PewterTeacherAfter
	db "@"
