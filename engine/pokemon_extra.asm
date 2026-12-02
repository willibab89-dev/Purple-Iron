; Working records live together in SRAM bank 4. These routines are called
; only from game paths that have closed SRAM; each closes it before return.
SECTION "Pokemon extension records", ROMX, BANK[$2a]

; The existing menu buffer is shared with overworld state. Preserve every
; byte we borrow so a save or box change cannot disturb the caller.
extra_push_scratch: MACRO
	ld a, [wSwitchPartyMonTempBuffer]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 1]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 2]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 3]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 4]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 5]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 6]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 7]
	push af
	ld a, [wSwitchPartyMonTempBuffer + 8]
	push af
ENDM

extra_pop_scratch: MACRO
	pop af
	ld [wSwitchPartyMonTempBuffer + 8], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 7], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 6], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 5], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 4], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 3], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 2], a
	pop af
	ld [wSwitchPartyMonTempBuffer + 1], a
	pop af
	ld [wSwitchPartyMonTempBuffer], a
ENDM

ExtraOpen:
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 4
	ld [MBC1SRamBank], a
	ret

ExtraClose:
	xor a
	ld [MBC1SRamBank], a
	ld [MBC1SRamEnable], a
	ret

; A = index, HL = start of record array. Result HL = record.
ExtraAtIndex:
	ld bc, MON_EXTRA_RECORD_SIZE
	jp AddNTimes

; HL = source, DE = destination. Records may not overlap.
ExtraCopy:
	ld bc, MON_EXTRA_RECORD_SIZE
	jp CopyData

; HL = record.
ExtraClear:
	ld b, MON_EXTRA_RECORD_SIZE
	xor a
.loop
	ld [hli], a
	dec b
	jr nz, .loop
	ret

ExtraNewPartyMon::
	ld a, [wMonDataLocation]
	and $f
	ret nz ; enemy party records are never ours
	call ExtraOpen
	ld a, [wPartyCount]
	dec a
	ld hl, sExtraParty
	call ExtraAtIndex
	call ExtraClear
	jp ExtraClose

; Called after the box count is incremented. Captures go into box slot 0.
ExtraNewBoxMon::
	call ExtraOpen
	ld a, [wNumInBox]
	dec a
	jr z, .clear
	dec a
	ld hl, sExtraActiveBox
	call ExtraAtIndex
	ld a, [wNumInBox]
	dec a
	ld b, a
.shift
	push bc
	push hl
	ld de, MON_EXTRA_RECORD_SIZE
	add hl, de
	ld d, h
	ld e, l
	pop hl
	push hl
	call ExtraCopy
	pop hl
	ld de, -MON_EXTRA_RECORD_SIZE
	add hl, de
	pop bc
	dec b
	jr nz, .shift
.clear
	ld hl, sExtraActiveBox
	call ExtraClear
	jp ExtraClose

; Called before the ordinary removal decrements the count. Compact the
; matching records and clear the now-unused last slot.
ExtraRemoveMon::
	call ExtraOpen
	ld hl, sExtraParty
	ld a, [wPartyCount]
	ld d, a
	ld a, [wRemoveMonFromBox]
	and a
	jr z, .selected
	ld hl, sExtraActiveBox
	ld a, [wNumInBox]
	ld d, a
.selected
	ld a, [wWhichPokemon]
	ld e, a
	ld a, d
	sub e
	dec a
	push af
	ld a, e
	call ExtraAtIndex
	pop af
	and a
	jr z, .clear
	ld b, a
.shift
	push bc
	push hl
	ld d, h
	ld e, l
	ld bc, MON_EXTRA_RECORD_SIZE
	add hl, bc
	push hl
	call ExtraCopy
	pop hl
	pop de
	pop bc
	dec b
	jr nz, .shift
.clear
	call ExtraClear
	jp ExtraClose

; MoveMon has already appended the destination species and updated its count.
ExtraTransferMon::
	call ExtraOpen
	ld a, [wMoveMonType]
	cp DAYCARE_TO_PARTY
	jr z, .fromDaycare
	and a
	ld hl, sExtraActiveBox
	jr z, .sourceIndexed
	ld hl, sExtraParty
.sourceIndexed
	ld a, [wWhichPokemon]
	call ExtraAtIndex
	jr .sourceReady
.fromDaycare
	ld hl, sExtraDayCare
.sourceReady
	push hl
	ld a, [wMoveMonType]
	cp PARTY_TO_DAYCARE
	jr z, .toDaycare
	cp PARTY_TO_BOX
	ld hl, sExtraActiveBox
	ld a, [wNumInBox]
	jr z, .destIndexed
	ld hl, sExtraParty
	ld a, [wPartyCount]
.destIndexed
	dec a
	call ExtraAtIndex
	jr .destReady
.toDaycare
	ld hl, sExtraDayCare
.destReady
	ld d, h
	ld e, l
	pop hl
	call ExtraCopy
	ld a, [wMoveMonType]
	cp DAYCARE_TO_PARTY
	jr nz, .done
	ld hl, sExtraDayCare
	call ExtraClear
.done
	jp ExtraClose

ExtraSwapPartyMons::
	call ExtraOpen
	ld hl, sExtraParty
	ld a, [wMenuItemToSwap]
	call ExtraAtIndex
	push hl
	ld hl, sExtraParty
	ld a, [wCurrentMenuItem]
	call ExtraAtIndex
	pop de
	ld b, MON_EXTRA_RECORD_SIZE
.swap
	ld a, [de]
	ld c, a
	ld a, [hl]
	ld [de], a
	ld [hl], c
	inc hl
	inc de
	dec b
	jr nz, .swap
	jp ExtraClose

; Working copy initialization does not alter the last committed save.
ExtraInitialize::
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld d, 4
.bank
	ld a, d
	ld [MBC1SRamBank], a
	ld hl, $a000
	ld bc, $2000
	xor a
.clear
	ld [hli], a
	dec bc
	push af
	ld a, b
	or c
	jr z, .next
	pop af
	jr .clear
.next
	pop af
	inc d
	ld a, d
	cp 7
	jr nz, .bank
	jp ExtraClose

; New Game Plus preserves boxes, but the core clears party and daycare.
ExtraInitializeNewGamePlus::
	call ExtraOpen
	ld hl, sExtraParty
	ld c, 6
.party
	push bc
	call ExtraClear
	pop bc
	dec c
	jr nz, .party
	ld hl, sExtraDayCare
	call ExtraClear
	jp ExtraClose

; Copy BC bytes from source bank/address HL to destination bank/address DE.
; The bank numbers are held in the menu's temporary buffer during this
; non-menu operation. Source and destination may have different addresses.
ExtraCopyAcross:
.loop
	ld a, [wSwitchPartyMonTempBuffer]
	ld [MBC1SRamBank], a
	ld a, [hli]
	ld [wSwitchPartyMonTempBuffer + 2], a
	ld a, [wSwitchPartyMonTempBuffer + 1]
	ld [MBC1SRamBank], a
	ld a, [wSwitchPartyMonTempBuffer + 2]
	ld [de], a
	inc de
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ret

; A = box number 0..11. Returns HL address and A bank.
ExtraBoxLocation:
	and $7f
	ld d, 5
	cp 6
	jr c, .withinBank
	sub 6
	inc d
.withinBank
	ld hl, sExtraBoxes1
	ld bc, MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call AddNTimes
	ld a, d
	ret

; Called after a box choice succeeds and before the core changes the box.
ExtraChangeBox::
	extra_push_scratch
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, [wCurrentBoxNum]
	call ExtraBoxLocation
	ld [wSwitchPartyMonTempBuffer + 1], a
	ld a, 4
	ld [wSwitchPartyMonTempBuffer], a
	ld d, h
	ld e, l
	ld hl, sExtraActiveBox
	ld bc, MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraCopyAcross
	ld a, [wCurrentMenuItem]
	call ExtraBoxLocation
	ld [wSwitchPartyMonTempBuffer], a
	ld a, 4
	ld [wSwitchPartyMonTempBuffer + 1], a
	ld de, sExtraActiveBox
	ld bc, MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraCopyAcross
	; The core empties the selected stored box when it becomes the cache.
	ld a, [wCurrentMenuItem]
	call ExtraBoxLocation
	ld [MBC1SRamBank], a
	ld bc, MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	xor a
	call FillMemory
	call ExtraClose
	extra_pop_scratch
	ret

; Snapshot or restore all records. Input A = first source bank, D = first
; destination bank. Bank pairs are 4/7, 5/8 and 6/9 in either direction.
ExtraCopyAll:
	ld [wSwitchPartyMonTempBuffer + 3], a
	ld a, d
	ld [wSwitchPartyMonTempBuffer + 4], a
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 3
	ld [wSwitchPartyMonTempBuffer + 5], a
.bank
	ld a, [wSwitchPartyMonTempBuffer + 3]
	ld [wSwitchPartyMonTempBuffer], a
	ld a, [wSwitchPartyMonTempBuffer + 4]
	ld [wSwitchPartyMonTempBuffer + 1], a
	ld hl, $a000
	ld de, $a000
	ld bc, 6 * MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	ld a, [wSwitchPartyMonTempBuffer + 5]
	cp 3
	jr nz, .copy
	ld bc, 27 * MON_EXTRA_RECORD_SIZE
.copy
	call ExtraCopyAcross
	ld hl, wSwitchPartyMonTempBuffer + 3
	inc [hl]
	inc hl
	inc [hl]
	inc hl
	dec [hl]
	jr nz, .bank
	jp ExtraClose

ExtraInvalidateSave::
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 7
	ld [MBC1SRamBank], a
	xor a
	ld [sSavedExtraMagic], a
	ld [sSavedExtraMagic + 1], a
	jp ExtraClose

; Complemented byte sum, like the existing game's save checksums.
ExtraChecksum:
	ld d, 0
.loop
	ld a, [hli]
	add d
	ld d, a
	dec bc
	ld a, b
	or c
	jr nz, .loop
	ld a, d
	cpl
	ret

; A = SRAM bank, BC = length. Return checksum in A.
ExtraBankChecksum:
	ld [MBC1SRamBank], a
	ld hl, $a000
	jp ExtraChecksum

ExtraSave::
	extra_push_scratch
	ld a, 4
	ld d, 7
	call ExtraCopyAll
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 7
	ld bc, 27 * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld [sSavedExtraActiveChecksum], a
	ld a, 8
	ld bc, 6 * MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld e, a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, e
	ld [sSavedExtraBoxChecksums], a
	ld a, 9
	ld bc, 6 * MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld e, a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, e
	ld [sSavedExtraBoxChecksums + 1], a
	ld a, 1
	ld [MBC1SRamBank], a
	ld a, [sMainDataCheckSum]
	ld [wSwitchPartyMonTempBuffer + 6], a
	ld a, 2
	ld bc, sBank2AllBoxesChecksum - sBox1
	call ExtraBankChecksum
	ld [wSwitchPartyMonTempBuffer + 7], a
	ld a, 3
	ld bc, sBank3AllBoxesChecksum - sBox7
	call ExtraBankChecksum
	ld [wSwitchPartyMonTempBuffer + 8], a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, [wSwitchPartyMonTempBuffer + 6]
	ld [sSavedExtraCoreChecksums], a
	ld a, [wSwitchPartyMonTempBuffer + 7]
	ld [sSavedExtraCoreChecksums + 1], a
	ld a, [wSwitchPartyMonTempBuffer + 8]
	ld [sSavedExtraCoreChecksums + 2], a
	ld a, $4b
	ld [sSavedExtraMagic], a
	ld a, $35
	ld [sSavedExtraMagic + 1], a
	call ExtraClose
	extra_pop_scratch
	ret

; Validate before touching the working records. Carry means damaged or
; uncommitted extension data, so the caller rejects the entire save.
ExtraLoad::
	extra_push_scratch
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, [sSavedExtraMagic]
	cp $4b
	jp nz, .bad
	ld a, [sSavedExtraMagic + 1]
	cp $35
	jp nz, .bad
	ld a, [sSavedExtraCoreChecksums]
	ld [wSwitchPartyMonTempBuffer + 6], a
	ld a, [sSavedExtraCoreChecksums + 1]
	ld [wSwitchPartyMonTempBuffer + 7], a
	ld a, [sSavedExtraCoreChecksums + 2]
	ld [wSwitchPartyMonTempBuffer + 8], a
	ld a, 1
	ld [MBC1SRamBank], a
	ld a, [sMainDataCheckSum]
	ld b, a
	ld a, [wSwitchPartyMonTempBuffer + 6]
	cp b
	jp nz, .bad
	ld a, 2
	ld bc, sBank2AllBoxesChecksum - sBox1
	call ExtraBankChecksum
	ld b, a
	ld a, [wSwitchPartyMonTempBuffer + 7]
	cp b
	jp nz, .bad
	ld a, 3
	ld bc, sBank3AllBoxesChecksum - sBox7
	call ExtraBankChecksum
	ld b, a
	ld a, [wSwitchPartyMonTempBuffer + 8]
	cp b
	jp nz, .bad
	ld a, 7
	ld bc, 27 * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld e, a
	ld a, [sSavedExtraActiveChecksum]
	cp e
	jp nz, .bad
	ld a, 8
	ld bc, 6 * MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld e, a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, [sSavedExtraBoxChecksums]
	cp e
	jp nz, .bad
	ld a, 9
	ld bc, 6 * MONS_PER_BOX * MON_EXTRA_RECORD_SIZE
	call ExtraBankChecksum
	ld e, a
	ld a, 7
	ld [MBC1SRamBank], a
	ld a, [sSavedExtraBoxChecksums + 1]
	cp e
	jp nz, .bad
	call ExtraClose
	ld a, 7
	ld d, 4
	call ExtraCopyAll
	extra_pop_scratch
	and a
	ret
.bad
	call ExtraClose
	extra_pop_scratch
	scf
	ret

; Held items occupy byte 31 of the existing per-Pokemon extension record.
; Call with interrupts disabled, A = party index; leaves SRAM open and HL
; pointing at the held item. The caller closes SRAM before enabling interrupts.
HeldItemPartyAddress:
	push af
	call ExtraOpen
	pop af
	ld hl, sExtraParty
	call ExtraAtIndex
	ld bc, MON_EXTRA_HELD_ITEM
	add hl, bc
	ret

; Return carry if the selected party Pokemon holds an Everstone.
HeldItemBlocksEvolution::
	ld a, [wWhichPokemon]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .no
	jr c, .no
	ld a, b
	ld c, EVERSTONE
	jr HeldItemCompare
.no
	and a
	ret

; Return carry if the active player Pokemon holds a Smoke Ball.
HeldItemAllowsEscape::
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .no
	jr c, .no
	ld a, b
	ld c, SMOKE_BALL
	jr HeldItemCompare
.no
	and a
	ret

HeldItemCompare:
	; ExtraAtIndex uses BC, so keep the item to compare on the stack.
	push bc
	di
	call HeldItemPartyAddress
	pop bc
	ld a, [hl]
	cp c
	push af
	call ExtraClose
	pop af
	ei
	jr nz, .no
	scf
	ret
.no
	and a
	ret

HeldItemGiveFromBag::
	ld a, [wIsInBattle]
	and a
	jp nz, .notTime
	ld a, [wPartyCount]
	and a
	jp z, .noEffect
	ld a, [wWhichPokemon]
	push af
	ld a, [wcf91]
	push af
	ld a, USE_ITEM_PARTY_MENU
	ld [wPartyMenuTypeOrMessageID], a
	ld a, $ff
	ld [wUpdateSpritesEnabled], a
	call DisplayPartyMenu
	jr c, .cancel
	ld a, [wWhichPokemon]
	di
	call HeldItemPartyAddress
	ld a, [hl]
	and a
	jr nz, .occupied
	; Item ID is on the stack, but must remain there for restoring the bag.
	pop bc
	ld a, b
	ld [hl], a
	push bc
	call ExtraClose
	ei
	pop af
	ld [wcf91], a
	pop af
	ld [wWhichPokemon], a
	ld hl, .givenText
	call PrintText
	jpab RemoveUsedItem
.occupied
	call ExtraClose
	ei
	pop af
	ld [wcf91], a
	pop af
	ld [wWhichPokemon], a
	ld hl, .occupiedText
	call PrintText
	xor a
	ld [wActionResultOrTookBattleTurn], a
	ret
.cancel
	pop af
	ld [wcf91], a
	pop af
	ld [wWhichPokemon], a
	xor a
	ld [wActionResultOrTookBattleTurn], a
	ret
.noEffect
	jpab ItemUseNoEffect
.notTime
	jpab ItemUseNotTime
.givenText
	text "The #MON is"
	line "holding the item."
	prompt
.occupiedText
	text "Already holding"
	line "an item!"
	prompt

HeldItemTakePC::
	ld a, [wPartyCount]
	and a
	ret z
	call SaveScreenTilesToBuffer2
	xor a
	ld [wListScrollOffset], a
	ld [wPartyMenuTypeOrMessageID], a
	ld [wUpdateSpritesEnabled], a
	ld [wMenuItemToSwap], a
	call DisplayPartyMenu
	push af
	call GBPalWhiteOutWithDelay3
	call RestoreScreenTilesAndReloadTilePatterns
	call LoadGBPal
	pop af
	ret c
	ld a, [wWhichPokemon]
	push af
	di
	call HeldItemPartyAddress
	ld a, [hl]
	push af
	call ExtraClose
	pop af
	ei
	and a
	jr z, .nothing
	ld [wcf91], a
	ld a, 1
	ld [wItemQuantity], a
	ld hl, wNumBagItems
	call AddItemToInventory
	jr nc, .full
	pop af
	di
	call HeldItemPartyAddress
	xor a
	ld [hl], a
	call ExtraClose
	ei
	ld hl, .takenText
	jp PrintText
.nothing
	pop af
	ld hl, .nothingText
	jp PrintText
.full
	pop af
	ld hl, .fullText
	jp PrintText
.takenText
	text "Item returned to"
	line "the BAG."
	prompt
.nothingText
	text "It isn't holding"
	line "an item."
	prompt
.fullText
	text "Your BAG is full."
	prompt

; Boost this experience recipient's final experience by floor(amount / 5).
; The normal calculation has already split EXP and applied ability bonuses.
HeldItemBoostExperience::
	ld a, [wWhichPokemon]
	ld b, a
	ld a, [wPartyCount]
	cp b
	ret z
	ret c
	ld a, b
	ld c, LUCKY_EGG
	call HeldItemCompare
	ret nc
	ld a, [H_QUOTIENT + 2]
	ld b, a
	ld [H_DIVIDEND], a
	ld a, [H_QUOTIENT + 3]
	ld c, a
	ld [H_DIVIDEND + 1], a
	push bc
	ld a, 5
	ld [H_DIVISOR], a
	ld b, 2
	call Divide
	pop bc
	ld a, [H_QUOTIENT + 3]
	add c
	ld [H_QUOTIENT + 3], a
	ld a, [H_QUOTIENT + 2]
	adc b
	ld [H_QUOTIENT + 2], a
	ret nc
	ld a, $ff
	ld [H_QUOTIENT + 2], a
	ld [H_QUOTIENT + 3], a
	ret

AbilityGreedyAndHeldPrize::
	callab AbilityGreedyPrize
	jp HeldItemBoostPrize

; An Amulet Coin anywhere in the player's party increases trainer winnings
; once, even with multiple holders. Greedy is applied before this bonus.
HeldItemBoostPrize::
	ld a, [wIsInBattle]
	cp 2
	ret nz
	ld a, [wLinkState]
	cp LINK_STATE_BATTLING
	ret z
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	di
	call ExtraOpen
	ld hl, sExtraParty + MON_EXTRA_HELD_ITEM
	ld de, MON_EXTRA_RECORD_SIZE
.scan
	ld a, [hl]
	cp AMULET_COIN
	jr z, .found
	add hl, de
	dec b
	jr nz, .scan
	call ExtraClose
	ei
	ret
.found
	call ExtraClose
	ei
	; Use a preserved overworld buffer as a three-byte BCD quarter of the
	; payout, then add it with the game's saturating BCD arithmetic.
	ld a, [wMoveBuffer + 44]
	push af
	ld a, [wMoveBuffer + 45]
	push af
	ld a, [wMoveBuffer + 46]
	push af
	ld hl, wAmountMoneyWon
	ld de, wMoveBuffer + 44
	ld b, 0 ; decimal long-division remainder
.loop
	ld a, [hl]
	swap a
	and $f
	call .divideDigit
	swap a
	ld [de], a
	ld a, [hli]
	and $f
	call .divideDigit
	ld c, a
	ld a, [de]
	or c
	ld [de], a
	inc de
	ld a, l
	cp LOW(wAmountMoneyWon + 3)
	jr nz, .loop
	ld hl, wMoveBuffer + 46
	ld de, wAmountMoneyWon + 2
	ld c, 3
	predef AddBCDPredef
	pop af
	ld [wMoveBuffer + 46], a
	pop af
	ld [wMoveBuffer + 45], a
	pop af
	ld [wMoveBuffer + 44], a
	ret
.divideDigit
	ld c, a
	ld a, b
	add a
	ld b, a
	add a
	add a
	add b
	add c
	ld c, 0
.subtract
	cp 4
	jr c, .digitDone
	sub 4
	inc c
	jr .subtract
.digitDone
	ld b, a
	ld a, c
	ret

; Heal the active item holder once per completed round.
HeldItemLeftovers::
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	ret z
	ret c
	ld a, b
	ld c, LEFTOVERS
	call HeldItemCompare
	ret nc
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonHP + 1]
	or b
	ret z
	; floor(max HP / 16), minimum 1; cap at max HP.
	ld a, [wBattleMonMaxHP]
	ld b, a
	ld a, [wBattleMonMaxHP + 1]
	ld c, a
	rept 4
		srl b
		rr c
	endr
	ld a, b
	or c
	jr nz, .amountReady
	inc c
.amountReady
	ld a, [wBattleMonHP + 1]
	add c
	ld l, a
	ld a, [wBattleMonHP]
	adc b
	ld h, a
	jr c, .cap
	ld a, [wBattleMonMaxHP]
	cp h
	jr c, .cap
	jr nz, .store
	ld a, [wBattleMonMaxHP + 1]
	cp l
	jr nc, .store
.cap
	ld a, [wBattleMonMaxHP]
	ld h, a
	ld a, [wBattleMonMaxHP + 1]
	ld l, a
.store
	ld a, h
	ld [wBattleMonHP], a
	ld a, l
	ld [wBattleMonHP + 1], a
	xor a
	ld [wCustomSide], a
	jpab UtilitySyncParty
