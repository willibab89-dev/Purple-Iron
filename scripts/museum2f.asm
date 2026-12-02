Museum2FScript:
	jp EnableAutoTextBoxDrawing

Museum2FTextPointers:
	dw Museum2FText1
	dw Museum2FText2
	dw Museum2FText3
	dw Museum2FText4
	dw Museum2FText5
	dw Museum2FText6
	dw Museum2FText7

Museum2FText1:
	TX_FAR _Museum2FText1
	db "@"

Museum2FText2:
	TX_FAR _Museum2FText2
	db "@"

Museum2FText3:
	TX_ASM
	CheckEvent EVENT_GOT_MUSEUM_EVIOLITE
	jr nz, .alreadyGiven
	ld hl, .offer
	call PrintText
	lb bc, EVIOLITE, 1
	call GiveItem
	jr nc, .bagFull
	SetEvent EVENT_GOT_MUSEUM_EVIOLITE
	ld hl, .received
	jr .print
.bagFull
	ld hl, .full
	jr .print
.alreadyGiven
	ld hl, .after
.print
	call PrintText
	jp TextScriptEnd
.offer
	text "This ancient stone"
	line "helps young #MON."
	para "Please take it!"
	prompt
.received
	text "Received EVIOLITE!"
	prompt
.full
	text "Your BAG is full."
	prompt
.after
	text "EVIOLITE helps"
	line "#MON that can"
	cont "still evolve."
	done

Museum2FText4:
	TX_FAR _Museum2FText4
	db "@"

Museum2FText5:
	TX_FAR _Museum2FText5
	db "@"

Museum2FText6:
	TX_FAR _Museum2FText6
	db "@"

Museum2FText7:
	TX_FAR _Museum2FText7
	db "@"
