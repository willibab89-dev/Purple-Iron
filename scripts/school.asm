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
	TX_FAR _SchoolText1
	db "@"

SchoolText2:
	TX_FAR _SchoolText2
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
