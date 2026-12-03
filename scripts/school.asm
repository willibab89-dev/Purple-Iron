SchoolScript:
	call EnableAutoTextBoxDrawing
	ld hl, SchoolTrainerHeader
	ld de, SchoolScriptPointers
	ld a, [wSchoolCurScript]
	call ExecuteCurMapScriptInTable
	ld [wSchoolCurScript], a
	ret

SchoolScriptPointers:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

SchoolTextPointers:
	dw SchoolText1
	dw SchoolText2
	dw SchoolText3 ;joenote - added more text

SchoolText1:
	TX_ASM
	ld hl, SchoolText1Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, SchoolText1Answer
	jr z, .show
	ld hl, SchoolText1Decline
.show
	call PrintText
	jp TextScriptEnd

SchoolText1Question:
	TX_FAR _SchoolText1Question
	db "@"
SchoolText1Answer:
	TX_FAR _SchoolText1Answer
	db "@"
SchoolText1Decline:
	TX_FAR _SchoolText1Decline
	db "@"

SchoolText2:
	TX_ASM
	ld hl, SchoolText2Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, SchoolText2Answer
	jr z, .show
	ld hl, SchoolText2Decline
.show
	call PrintText
	CheckEvent EVENT_91D
	jr nz, .done
	ld hl, SchoolTeacherOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declineBattle
	ld hl, SchoolTeacherHeader
	call TalkToTrainer
	jr .done
.declineBattle
	ld hl, SchoolTeacherDeclined
	call PrintText
.done
	jp TextScriptEnd

SchoolText2Question:
	TX_FAR _SchoolText2Question
	db "@"
SchoolText2Answer:
	TX_FAR _SchoolText2Answer
	db "@"
SchoolText2Decline:
	TX_FAR _SchoolText2Decline
	db "@"

SchoolText3:
	TX_ASM
	ld hl, SchoolTrainerHeader
	call TalkToTrainer
	jp TextScriptEnd

SchoolTrainerHeader:
	dbEventFlagBit EVENT_91B ; bit 3 matches the third map object
	db 0 ; talk to this student to start the battle
	dwEventFlagAddress EVENT_91B
	dw SchoolTrainerBeforeText
	dw SchoolTrainerAfterText
	dw SchoolTrainerEndText
	dw SchoolTrainerEndText
	db $ff

SchoolTrainerBeforeText:
	TX_FAR _SchoolTrainerBeforeText
	db "@"
SchoolTrainerEndText:
	TX_FAR _SchoolTrainerEndText
	db "@"
SchoolTrainerAfterText:
	TX_FAR _SchoolText3
	db "@"

; Separate defeat flag from the schoolboy and all other trainers.
SchoolTeacherHeader:
	dbEventFlagBit EVENT_91D
	db 0
	dwEventFlagAddress EVENT_91D
	dw SchoolTeacherBefore
	dw SchoolTeacherAfter
	dw SchoolTeacherEnd
	dw SchoolTeacherEnd
	db $ff
SchoolTeacherOffer:
	TX_FAR _SchoolTeacherOffer
	db "@"
SchoolTeacherDeclined:
	TX_FAR _SchoolTeacherDeclined
	db "@"
SchoolTeacherBefore:
	TX_FAR _SchoolTeacherBefore
	db "@"
SchoolTeacherEnd:
	TX_FAR _SchoolTeacherEnd
	db "@"
SchoolTeacherAfter:
	TX_FAR _SchoolTeacherAfter
	db "@"
