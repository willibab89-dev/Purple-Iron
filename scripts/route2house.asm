Route2HouseScript:
	call EnableAutoTextBoxDrawing
	ld hl, CaveChallengeHeader
	ld de, CaveChallengeScripts
	ld a, [wRoute2ChallengeCurScript]
	call ExecuteCurMapScriptInTable
	ld [wRoute2ChallengeCurScript], a
	ret

CaveChallengeScripts:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

Route2HouseTextPointers:
	dw Route2HouseText1
	dw Route2HouseText2
	dw Route2HouseText3

Route2HouseText1:
	TX_ASM
	ld hl, Route2HouseOriginalText1
	call PrintText
	jp CaveChallengeConversation

Route2HouseOriginalText1:
	TX_FAR _Route2HouseText1
	db "@"

Route2HouseText2:
	TX_ASM
	ld a, $1
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd

Route2HouseText3:
	TX_ASM
	CheckEvent EVENT_BEAT_BROCK
	jr z, .locked
	ld hl, Route2SpecialTradeOffer
	call PrintText
	ld a, 10
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd
.locked
	ld hl, Route2SpecialTradeLocked
	call PrintText
	jp TextScriptEnd

Route2SpecialTradeLocked:
	text "Beat BROCK first,"
	line "then let's talk"
	cont "about a trade."
	done
Route2SpecialTradeOffer:
	text "My MAREEP has"
	line "SHED WOOL. I want"
	cont "a SPEAROW."
	done

CaveChallengeConversation:
	CheckEvent EVENT_933
	jr nz, .after
	ld hl, CaveChallengeOffer
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .done
	ld hl, CaveChallengeHeader
	call TalkToTrainer
.done
	jp TextScriptEnd
.after
	CheckEvent EVENT_935
	jr nz, .finished
	ld hl, CaveChallengeGift
	call PrintText
	lb bc, SUPER_POTION, 1
	call GiveItem
	jr nc, .full
	SetEvent EVENT_935
	ld hl, CaveChallengeReceived
	call PrintText
	jp TextScriptEnd
.full
	ld hl, CaveChallengeFull
	call PrintText
	jp TextScriptEnd
.finished
	ld hl, CaveChallengeAfter
	call PrintText
	jp TextScriptEnd

CaveChallengeHeader:
	dbEventFlagBit EVENT_933
	db 0
	dwEventFlagAddress EVENT_933
	dw CaveChallengeBefore
	dw CaveChallengeAfter
	dw CaveChallengeEnd
	dw CaveChallengeEnd
	db $ff
CaveChallengeOffer:
	text "Want to test your"
	line "team after the"
	cont "cave?"
	done
CaveChallengeBefore:
	text "We have trained"
	line "all around here!"
	done
CaveChallengeEnd:
	text "A fine battle!"
	done
CaveChallengeAfter:
	text "A little planning"
	line "goes a long way."
	done
CaveChallengeGift:
	text "For winning, I"
	line "saved you a gift!"
	done
CaveChallengeReceived:
	text "<PLAYER> received"
	line "SUPER POTION!"
	done
CaveChallengeFull:
	text "Your BAG is full."
	line "Come back later!"
	done
