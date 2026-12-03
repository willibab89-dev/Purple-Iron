VermilionHouse1Script:
	call EnableAutoTextBoxDrawing
	ld hl, VermilionHouse1LessonHeader
	ld de, VermilionHouse1LessonScripts
	ld a, [wVermilionLessonCurScript]
	call ExecuteCurMapScriptInTable
	ld [wVermilionLessonCurScript], a
	ret

VermilionHouse1LessonScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

VermilionHouse1TextPointers:
	dw VermilionHouse1Text1
	dw VermilionHouse1Text2
	dw VermilionHouse1Text3
	dw VermilionHouse1Text4

VermilionHouse1Text1:
	TX_ASM
	ld hl, VermilionHouse1OriginalText
	call PrintText
	jp VermilionHouse1LessonConversation

VermilionHouse1OriginalText:
	TX_FAR _VermilionHouse1Text1
	db "@"

VermilionHouse1Text2:
	TX_FAR _VermilionHouse1Text2
	TX_ASM
	ld a, PIDGEY
	call PlayCry
	call WaitForSoundToFinish
	jp TextScriptEnd

VermilionHouse1Text3:
	TX_FAR _VermilionHouse1Text3
	db "@"

VermilionHouse1Text4:
	TX_ASM
	CheckEvent EVENT_BEAT_ROCKET_HIDEOUT_GIOVANNI
	jr z, .locked
	ld hl, VermilionSpecialTradeOffer
	call PrintText
	ld a, 11
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd
.locked
	ld hl, VermilionSpecialTradeLocked
	call PrintText
	jp TextScriptEnd

VermilionSpecialTradeLocked:
	text "TEAM ROCKET is"
	line "hiding in CELADON."
	cont "Stop their boss,"
	cont "then visit me."
	done
VermilionSpecialTradeOffer:
	text "My TYKER has"
	line "SAVAGE JAWS. Trade"
	cont "me a PIKACHU?"
	done

; Talk-only teacher, independent of existing story and trades.
VermilionHouse1LessonConversation:
	CheckEvent EVENT_92D
	jr nz, .after
	ld hl, VermilionHouse1LessonOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .declined
	ld hl, VermilionHouse1LessonHeader
	call TalkToTrainer
	jp TextScriptEnd
.declined
	ld hl, VermilionHouse1LessonDeclined
	call PrintText
	jp TextScriptEnd
.after
	ld hl, VermilionHouse1LessonAfter
	call PrintText
	jp TextScriptEnd

VermilionHouse1LessonHeader:
	dbEventFlagBit EVENT_92D
	db 0
	dwEventFlagAddress EVENT_92D
	dw VermilionHouse1LessonBefore
	dw VermilionHouse1LessonAfter
	dw VermilionHouse1LessonEnd
	dw VermilionHouse1LessonEnd
	db $ff
VermilionHouse1LessonOffer:
	text "Want a lesson in"
	line "speed and timing?"
	done
VermilionHouse1LessonDeclined:
	text "No hurry. Come"
	line "back any time."
	done
VermilionHouse1LessonBefore:
	text "Fast attacks can"
	line "change the order"
	cont "of a battle!"
	done
VermilionHouse1LessonEnd:
	text "Well played!"
	done
VermilionHouse1LessonAfter:
	text "Watch the move,"
	line "not just the"
	cont "user's SPEED."
	done
