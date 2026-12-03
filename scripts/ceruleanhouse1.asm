CeruleanHouse1Script:
	call EnableAutoTextBoxDrawing
	ld hl, CeruleanHouse1LessonHeader
	ld de, CeruleanHouse1LessonScripts
	ld a, [wCeruleanLessonCurScript]
	call ExecuteCurMapScriptInTable
	ld [wCeruleanLessonCurScript], a
	ret

CeruleanHouse1LessonScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

CeruleanHouse1TextPointers:
	dw CeruleanHouse1Text1
	dw CeruleanHouse1Text2

CeruleanHouse1Text1:
	TX_ASM
	ld hl, CeruleanHouse1OriginalText
	call PrintText
	jp CeruleanHouse1LessonConversation

CeruleanHouse1OriginalText:
	TX_FAR _CeruleanHouse1Text1
	db "@"

CeruleanHouse1Text2:
	TX_ASM
	ld a, $6
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd

; Talk-only teacher, independent of existing story and trades.
CeruleanHouse1LessonConversation:
	CheckEvent EVENT_92C
	jr nz, .after
	ld hl, CeruleanHouse1LessonOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declined
	ld hl, CeruleanHouse1LessonHeader
	call TalkToTrainer
	jp TextScriptEnd
.declined
	ld hl, CeruleanHouse1LessonDeclined
	call PrintText
	jp TextScriptEnd
.after
	ld hl, CeruleanHouse1LessonAfter
	call PrintText
	jp TextScriptEnd

CeruleanHouse1LessonHeader:
	dbEventFlagBit EVENT_92C
	db 0
	dwEventFlagAddress EVENT_92C
	dw CeruleanHouse1LessonBefore
	dw CeruleanHouse1LessonAfter
	dw CeruleanHouse1LessonEnd
	dw CeruleanHouse1LessonEnd
	db $ff
CeruleanHouse1LessonOffer:
	text "Want to practice"
	line "against status"
	cont "effects?"
	done
CeruleanHouse1LessonDeclined:
	text "No hurry. Come"
	line "back any time."
	done
CeruleanHouse1LessonBefore:
	text "A status problem"
	line "can change the"
	cont "whole battle!"
	done
CeruleanHouse1LessonEnd:
	text "Well played!"
	done
CeruleanHouse1LessonAfter:
	text "Status is useful,"
	line "but it will not"
	cont "win on its own."
	done
