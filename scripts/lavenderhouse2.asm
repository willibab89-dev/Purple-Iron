LavenderHouse2Script:
	call EnableAutoTextBoxDrawing
	ld hl, LavenderHouse2LessonHeader
	ld de, LavenderHouse2LessonScripts
	ld a, [wLavenderLessonCurScript]
	call ExecuteCurMapScriptInTable
	ld [wLavenderLessonCurScript], a
	ret

LavenderHouse2LessonScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

LavenderHouse2TextPointers:
	dw LavenderHouse2Text1
	dw LavenderHouse2Text2

LavenderHouse2Text1:
	TX_FAR _LavenderHouse2Text1
	TX_ASM
	ld a, CUBONE
	call PlayCry
	jp TextScriptEnd

LavenderHouse2Text2:
	TX_ASM
	CheckEvent EVENT_RESCUED_MR_FUJI
	jr nz, .asm_65711
	ld hl, LavenderHouse2Text_1d9dc
	call PrintText
	jr .asm_64be1
.asm_65711
	ld hl, LavenderHouse2Text_1d9e1
	call PrintText
.asm_64be1
	CheckEvent EVENT_RESCUED_MR_FUJI
	jp z, TextScriptEnd
	jp LavenderHouse2LessonConversation

LavenderHouse2Text_1d9dc:
	TX_FAR _LavenderHouse2Text_1d9dc
	db "@"

LavenderHouse2Text_1d9e1:
	TX_FAR _LavenderHouse2Text_1d9e1
	db "@"

; Talk-only teacher, independent of existing story and trades.
LavenderHouse2LessonConversation:
	CheckEvent EVENT_92E
	jr nz, .after
	ld hl, LavenderHouse2LessonOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declined
	ld hl, LavenderHouse2LessonHeader
	call TalkToTrainer
	jp TextScriptEnd
.declined
	ld hl, LavenderHouse2LessonDeclined
	call PrintText
	jp TextScriptEnd
.after
	ld hl, LavenderHouse2LessonAfter
	call PrintText
	jp TextScriptEnd

LavenderHouse2LessonHeader:
	dbEventFlagBit EVENT_92E
	db 0
	dwEventFlagAddress EVENT_92E
	dw LavenderHouse2LessonBefore
	dw LavenderHouse2LessonAfter
	dw LavenderHouse2LessonEnd
	dw LavenderHouse2LessonEnd
	db $ff
LavenderHouse2LessonOffer:
	text "Want a lesson on"
	line "GHOST types?"
	done
LavenderHouse2LessonDeclined:
	text "No hurry. Come"
	line "back any time."
	done
LavenderHouse2LessonBefore:
	text "Some attacks pass"
	line "right through a"
	cont "GHOST!"
	done
LavenderHouse2LessonEnd:
	text "Well played!"
	done
LavenderHouse2LessonAfter:
	text "NORMAL attacks do"
	line "not affect GHOST"
	cont "types."
	done
