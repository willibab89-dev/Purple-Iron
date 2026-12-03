FuchsiaHouse1Script:
	call EnableAutoTextBoxDrawing
	ld hl, FuchsiaHouse1LessonHeader
	ld de, FuchsiaHouse1LessonScripts
	ld a, [wFuchsiaLessonCurScript]
	call ExecuteCurMapScriptInTable
	ld [wFuchsiaLessonCurScript], a
	ret

FuchsiaHouse1LessonScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

FuchsiaHouse1TextPointers:
	dw FuchsiaHouse1Text1
	dw FuchsiaHouse1Text2
	dw FuchsiaHouse1Text3

FuchsiaHouse1Text1:
	TX_FAR _FuchsiaHouse1Text1
	db "@"

FuchsiaHouse1Text2:
	TX_ASM
	ld hl, FuchsiaHouse1OriginalText
	call PrintText
	jp FuchsiaHouse1LessonConversation

FuchsiaHouse1OriginalText:
	TX_FAR _FuchsiaHouse1Text2
	db "@"

FuchsiaHouse1Text3:
	TX_FAR _FuchsiaHouse1Text3
	db "@"

; Talk-only teacher, independent of existing story and trades.
FuchsiaHouse1LessonConversation:
	CheckEvent EVENT_92F
	jr nz, .after
	ld hl, FuchsiaHouse1LessonOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declined
	ld hl, FuchsiaHouse1LessonHeader
	call TalkToTrainer
	jp TextScriptEnd
.declined
	ld hl, FuchsiaHouse1LessonDeclined
	call PrintText
	jp TextScriptEnd
.after
	ld hl, FuchsiaHouse1LessonAfter
	call PrintText
	jp TextScriptEnd

FuchsiaHouse1LessonHeader:
	dbEventFlagBit EVENT_92F
	db 0
	dwEventFlagAddress EVENT_92F
	dw FuchsiaHouse1LessonBefore
	dw FuchsiaHouse1LessonAfter
	dw FuchsiaHouse1LessonEnd
	dw FuchsiaHouse1LessonEnd
	db $ff
FuchsiaHouse1LessonOffer:
	text "Want a lesson on"
	line "lasting longer"
	cont "in battle?"
	done
FuchsiaHouse1LessonDeclined:
	text "No hurry. Come"
	line "back any time."
	done
FuchsiaHouse1LessonBefore:
	text "My team can drain"
	line "and recover HP!"
	done
FuchsiaHouse1LessonEnd:
	text "Well played!"
	done
FuchsiaHouse1LessonAfter:
	text "Recovery helps,"
	line "but pressure can"
	cont "still win."
	done
