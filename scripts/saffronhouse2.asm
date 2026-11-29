SaffronHouse2Script:
	jp EnableAutoTextBoxDrawing

SaffronHouse2TextPointers:
	dw SaffronHouse2Text1
	dw SaffronHouse2Text2

SaffronHouse2Text2:
	TX_ASM
	CheckEvent EVENT_BEAT_SILPH_CO_GIOVANNI
	jr z, .locked
	ld hl, SaffronSpecialTradeOffer
	call PrintText
	ld a, 12
	ld [wWhichTrade], a
	predef DoInGameTradeDialogue
	jp TextScriptEnd
.locked
	ld hl, SaffronSpecialTradeLocked
	call PrintText
	jp TextScriptEnd

SaffronSpecialTradeLocked:
	text "ROCKET occupies"
	line "SILPH CO.! Drive"
	cont "their boss out,"
	cont "then come back."
	done
SaffronSpecialTradeOffer:
	text "My SABLEYE has"
	line "SHADOW AMBUSH."
	cont "Trade a DROWZEE?"
	done

SaffronHouse2Text1:
	TX_ASM
	CheckEvent EVENT_GOT_TM29
	jr nz, .asm_9e72b
	ld hl, TM29PreReceiveText
	call PrintText
	lb bc, TM_29, 1
	call GiveItem
	jr nc, .BagFull
	ld hl, ReceivedTM29Text
	call PrintText
	SetEvent EVENT_GOT_TM29
	jr .asm_fe4e1
.BagFull
	ld hl, TM29NoRoomText
	call PrintText
	jr .asm_fe4e1
.asm_9e72b
	ld hl, TM29ExplanationText
	call PrintText
.asm_fe4e1
	jp TextScriptEnd

TM29PreReceiveText:
	TX_FAR _TM29PreReceiveText
	db "@"

ReceivedTM29Text:
	TX_FAR _ReceivedTM29Text
	TX_SFX_ITEM_1
	db "@"

TM29ExplanationText:
	TX_FAR _TM29ExplanationText
	db "@"

TM29NoRoomText:
	TX_FAR _TM29NoRoomText
	db "@"
