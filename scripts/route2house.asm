Route2HouseScript:
	jp EnableAutoTextBoxDrawing

Route2HouseTextPointers:
	dw Route2HouseText1
	dw Route2HouseText2
	dw Route2HouseText3

Route2HouseText1:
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
