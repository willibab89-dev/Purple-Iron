PewterHouse1Script:
	jp EnableAutoTextBoxDrawing

PewterHouse1TextPointers:
	dw PewterHouse1Text1
	dw PewterHouse1Text2
	dw PewterHouse1Text3

PewterHouse1Text1:
	TX_FAR _PewterHouse1Text1
	TX_ASM
	ld a, NIDORAN_M
	call PlayCry
	call WaitForSoundToFinish
	jp TextScriptEnd

PewterHouse1Text2:
	TX_FAR _PewterHouse1Text2
	db "@"

PewterHouse1Text3:
	TX_ASM
	ld hl, PewterHouse1Text3Question
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	ld hl, PewterHouse1Text3Answer
	jr z, .show
	ld hl, PewterHouse1Text3Decline
.show
	call PrintText
	jp TextScriptEnd

PewterHouse1Text3Question:
	TX_FAR _PewterHouse1Text3Question
	db "@"
PewterHouse1Text3Answer:
	TX_FAR _PewterHouse1Text3Answer
	db "@"
PewterHouse1Text3Decline:
	TX_FAR _PewterHouse1Text3Decline
	db "@"
