Route16HouseScript:
	call EnableAutoTextBoxDrawing
	ld hl, RetreatChallengeHeader
	ld de, RetreatChallengeScripts
	ld a, [wRetreatChallengeCurScript]
	call ExecuteCurMapScriptInTable
	ld [wRetreatChallengeCurScript], a
	ret

RetreatChallengeScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

Route16HouseTextPointers:
	dw Route16HouseText1
	dw Route16HouseText2

Route16HouseText1:
	TX_ASM
	CheckEvent EVENT_GOT_HM02
	ld hl, HM02ExplanationText
	jp nz, RetreatChallengeConversation
	ld hl, Route16HouseText3
	call PrintText
	lb bc, HM_02, 1
	call GiveItem
	jr nc, .BagFull
	SetEvent EVENT_GOT_HM02
	ld hl, ReceivedHM02Text
	jr .asm_13616
.BagFull
	ld hl, HM02NoRoomText
.asm_13616
	call PrintText
	jp TextScriptEnd

Route16HouseText3:
	TX_FAR _Route16HouseText3
	db "@"

ReceivedHM02Text:
	TX_FAR _ReceivedHM02Text
	TX_SFX_KEY_ITEM
	db "@"

HM02ExplanationText:
	TX_FAR _HM02ExplanationText
	db "@"

HM02NoRoomText:
	TX_FAR _HM02NoRoomText
	db "@"

Route16HouseText2:
	TX_ASM
	ld hl, Route16HouseText_1e652
	call PrintText
	ld a, FEAROW
	call PlayCry
	call WaitForSoundToFinish
	jp TextScriptEnd

Route16HouseText_1e652:
	TX_FAR _Route16HouseText_1e652
	db "@"

RetreatChallengeConversation:
	CheckEvent EVENT_932
	jr nz, .after
	ld hl, RetreatChallengeOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, RetreatChallengeHeader
	call TalkToTrainer
.done
	jp TextScriptEnd
.after
	CheckEvent EVENT_934
	jr nz, .finished
	ld hl, RetreatChallengeGift
	call PrintText
	lb bc, PP_UP, 1
	call GiveItem
	jr nc, .full
	SetEvent EVENT_934
	ld hl, RetreatChallengeReceived
	call PrintText
	jp TextScriptEnd
.full
	ld hl, RetreatChallengeFull
	call PrintText
	jp TextScriptEnd
.finished
	ld hl, RetreatChallengeAfter
	call PrintText
	jp TextScriptEnd

RetreatChallengeHeader:
	dbEventFlagBit EVENT_932
	db 0
	dwEventFlagAddress EVENT_932
	dw RetreatChallengeBefore
	dw RetreatChallengeAfter
	dw RetreatChallengeEnd
	dw RetreatChallengeEnd
	db $ff
RetreatChallengeOffer:
	text "You found my"
	line "quiet retreat."
	cont "Want a battle?"
	done
RetreatChallengeBefore:
	text "My birds know"
	line "these skies!"
	done
RetreatChallengeEnd:
	text "You earned this"
	line "quiet moment!"
	done
RetreatChallengeAfter:
	text "Keep this retreat"
	line "our little secret."
	done
RetreatChallengeGift:
	text "For winning, I"
	line "saved you a gift!"
	done
RetreatChallengeReceived:
	text "<PLAYER> received"
	line "PP UP!"
	done
RetreatChallengeFull:
	text "Your BAG is full."
	line "Come back later!"
	done
