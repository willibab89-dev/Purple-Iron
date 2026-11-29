VermilionHouse1Script:
	call EnableAutoTextBoxDrawing
	ret

VermilionHouse1TextPointers:
	dw VermilionHouse1Text1
	dw VermilionHouse1Text2
	dw VermilionHouse1Text3
	dw VermilionHouse1Text4

VermilionHouse1Text1:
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
