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
	call ExtraClose
	jp HeldItemSwapBattleFlags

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
	push af
	ld c, EVERSTONE
	call HeldItemCompare
	jr c, .blocked
	pop af
	ld c, EVIOLITE
	jr HeldItemCompare
.blocked
	pop af
	scf
	ret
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
	ld [wNatureIndex], a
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
	call HeldItemRecalculateIfNeeded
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
	ld [wNatureIndex], a
	di
	call HeldItemPartyAddress
	xor a
	ld [hl], a
	call ExtraClose
	ei
	call HeldItemRecalculateIfNeeded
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
	call HeldItemBoostPrize
	jp HeldItemMedicBadge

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
HeldItemResidualHealing::
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	ret z
	ret c
	ld a, b
	ld c, LEFTOVERS
	call HeldItemCompare
	jr c, .leftovers
	ld a, [wBattleMonStatus]
	and SLP
	ret z
	ld a, [wPlayerMonNumber]
	ld c, DREAM_DUST
	call HeldItemCompare
	ret nc
	ld d, 0 ; three shifts: 1/8
	jr .checkHP
.leftovers
	ld d, 1 ; four shifts: 1/16
.checkHP
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonHP + 1]
	or b
	ret z
	; Restore 1/8 or 1/16 maximum HP, minimum 1; cap at max HP.
	ld a, [wBattleMonMaxHP]
	ld b, a
	ld a, [wBattleMonMaxHP + 1]
	ld c, a
	rept 3
		srl b
		rr c
	endr
	ld a, d
	and a
	jr z, .shiftDone
	srl b
	rr c
.shiftDone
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

; CalcStats' ROM0 trampoline saved the original BC and HL below the far-call
; return and bank values. DE still points at the destination stat block.
HeldItemCalcStats::
	ld hl, sp + 6
	ld a, [hli] ; original C
	ld c, a
	ld a, [hli] ; original B
	ld b, a
	ld a, [hli] ; original L
	ld h, [hl]
	ld l, a
	ld c, 0
.loop
	inc c
	call CalcStat
	ld a, [H_MULTIPLICAND + 1]
	ld [de], a
	inc de
	ld a, [H_MULTIPLICAND + 2]
	ld [de], a
	inc de
	ld a, c
	cp NUM_STATS
	jr nz, .loop
	push hl
	push de
	push bc
	call HeldItemApplyCalculatedStats
	pop bc
	pop de
	pop hl
	ret

; DE is immediately after the five calculated stats. Only real party stats
; are modified; enemy data and the temporary boxed status screen are untouched.
HeldItemApplyCalculatedStats:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
	ld hl, wPartyMon1MaxHP + NUM_STATS * 2
.findParty
	ld a, h
	cp d
	jr nz, .nextParty
	ld a, l
	cp e
	jr z, .foundParty
.nextParty
	push bc
	ld bc, wPartyMon2 - wPartyMon1
	add hl, bc
	pop bc
	inc c
	dec b
	jr nz, .findParty
	ret
.foundParty
	push bc
	ld a, c
	ld c, TRAINING_WEIGHT
	call HeldItemCompare
	pop bc
	jp c, HeldItemTrainingSpeed
	push bc
	ld a, c
	ld c, EVIOLITE
	call HeldItemCompare
	pop bc
	ret nc
	ld b, 0
	ld hl, wPartySpecies
	add hl, bc
	ld a, [hl]
	push bc
	ld hl, EvioliteEligibleSpecies
	ld de, 1
	call IsInArray
	pop bc
	ret nc
	ld a, c
	ld hl, wPartyMon1Attack
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld b, 4
.nextStat
	push bc
	push hl
	ld a, [hli]
	ld d, a
	ld e, [hl]
	ld bc, 0
.divideTen
	ld a, d
	and a
	jr nz, .subtractTen
	ld a, e
	cp 10
	jr c, .quotientReady
.subtractTen
	ld a, e
	sub 10
	ld e, a
	ld a, d
	sbc 0
	ld d, a
	inc bc
	jr .divideTen
.quotientReady
	pop hl
	ld a, [hli]
	ld d, a
	ld e, [hl]
	ld a, e
	add c
	ld e, a
	ld a, d
	adc b
	ld d, a
	; Match the battle engine's 999 stat cap.
	cp HIGH(999)
	jr c, .storeStat
	jr nz, .capStat
	ld a, e
	cp LOW(999)
	jr c, .storeStat
.capStat
	ld de, 999
.storeStat
	ld [hl], e
	dec hl
	ld [hl], d
	inc hl
	inc hl
	pop bc
	dec b
	jr nz, .nextStat
	ret

EvioliteEligibleSpecies:
INCLUDE "data/eviolite_eligible.asm"

; Recompute the selected party member immediately after giving or taking.
HeldItemRecalculateIfNeeded:
	ld a, [wcf91]
	cp EVIOLITE
	jp z, HeldItemRecalculateParty
	cp TRAINING_WEIGHT
	ret nz
	jp HeldItemRecalculatePartyAny
HeldItemRecalculateParty:
	ld a, [wNatureIndex]
	ld c, a
	ld b, 0
	ld hl, wPartySpecies
	add hl, bc
	ld a, [hl]
	ld hl, EvioliteEligibleSpecies
	ld de, 1
	call IsInArray
	ret nc
HeldItemRecalculatePartyAny:
	ld a, [wNatureIndex]
	ld hl, wPartyMon1
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, h
	ld [wNatureMonPtr], a
	ld a, l
	ld [wNatureMonPtr + 1], a
	; NatureMigrateOne normally adjusts HP for changing maximum HP. The
	; item never changes either HP field, even for previously stale stats.
	inc hl
	ld a, [hli]
	push af
	ld a, [hl]
	push af
	ld bc, wPartyMon1MaxHP - (wPartyMon1HP + 1)
	add hl, bc
	ld a, [hli]
	push af
	ld a, [hl]
	push af
	callab NatureMigrateOne
	ld a, [wNatureMonPtr]
	ld h, a
	ld a, [wNatureMonPtr + 1]
	ld l, a
	ld bc, wPartyMon1MaxHP + 1 - wPartyMon1
	add hl, bc
	pop af
	ld [hld], a
	pop af
	ld [hl], a
	ld bc, (wPartyMon1HP + 1) - wPartyMon1MaxHP
	add hl, bc
	pop af
	ld [hld], a
	pop af
	ld [hl], a
	ret

; Called only from the trainer-victory reward path. Each living party holder
; recovers floor(max HP / 10), minimum 1, and the active battle HP is synced.
HeldItemMedicBadge::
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
	ld c, 0
.loop
	push bc
	ld a, c
	ld c, MEDIC_BADGE
	call HeldItemCompare
	pop bc
	jr nc, .next
	push bc
	ld a, c
	ld hl, wPartyMon1HP
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, [hli]
	ld d, a
	ld a, [hld]
	or d
	jr z, .fainted
	push hl
	ld bc, wPartyMon1MaxHP - wPartyMon1HP
	add hl, bc
	ld a, [hli]
	ld d, a
	ld e, [hl]
	push de
	ld bc, 0
.divide
	ld a, d
	and a
	jr nz, .subtract
	ld a, e
	cp 10
	jr c, .amount
.subtract
	ld a, e
	sub 10
	ld e, a
	ld a, d
	sbc 0
	ld d, a
	inc bc
	jr .divide
.amount
	ld a, b
	or c
	jr nz, .nonzero
	inc c
.nonzero
	pop de
	pop hl
	inc hl
	ld a, [hl]
	add c
	ld c, a
	dec hl
	ld a, [hl]
	adc b
	ld b, a
	jr c, .cap
	cp d
	jr c, .store
	jr nz, .cap
	ld a, c
	cp e
	jr c, .store
	jr z, .store
.cap
	ld b, d
	ld c, e
.store
	ld a, b
	ld [hli], a
	ld a, c
	ld [hld], a
	pop bc
	ld a, [wPlayerMonNumber]
	cp c
	jr nz, .next
	ld a, [hli]
	ld [wBattleMonHP], a
	ld a, [hl]
	ld [wBattleMonHP + 1], a
	jr .next
.fainted
	pop bc
.next
	inc c
	dec b
	jr nz, .loop
	ret

; Carry if any party member holds the requested encounter item. Multiple
; copies do not stack. These are called from overworld code with SRAM closed.
HeldItemAnyRepellentTag::
	ld c, REPELLENT_TAG
	jr HeldItemAnyEncounterItem
HeldItemAnyHunterWhistle::
	ld c, HUNTER_WHISTLE
	jr HeldItemAnyEncounterItem
HeldItemAnyGravityCharm::
	ld c, GRAVITY_CHARM
HeldItemAnyEncounterItem:
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	di
	call ExtraOpen
	ld hl, sExtraParty + MON_EXTRA_HELD_ITEM
	ld de, MON_EXTRA_RECORD_SIZE
.loop
	ld a, [hl]
	cp c
	jr z, .found
	add hl, de
	dec b
	jr nz, .loop
	call ExtraClose
	ei
	and a
	ret
.found
	call ExtraClose
	ei
	scf
	ret

; Preserve trainer phazing behavior, but block a wild enemy's Teleport when
; the active player Pokemon holds the charm. Player escape is unaffected.
HeldItemEntryTryPhaze::
	callab EntryTryPhaze
	ret nz
	ld a, [wIsInBattle]
	cp 1
	jr nz, .allow
	ld a, [H_WHOSETURN]
	and a
	jr z, .allow
	ld a, [wEnemyMoveNum]
	cp TELEPORT
	jr nz, .allow
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .allow
	jr c, .allow
	ld a, b
	ld c, GRAVITY_CHARM
	call HeldItemCompare
	jr nc, .allow
	callab PrintButItFailedText_
	ld a, 1
	and a
	ret
.allow
	xor a
	ret

; Safari has no active battler, so any party holder prevents fleeing.
HeldItemSafariFleeCheck::
	callab PrintSafariZoneBattleText
	jp HeldItemAnyGravityCharm

; Ordinary and fixed-damage paths are separate; apply the item once in the
; same paths used by the existing damage-modifying abilities.
HeldItemDamageBoost::
	callab AbilityDamageBoost
	call HeldItemRubberBoots
	jp HeldItemApplyTypeDamage

HeldItemFixedDamageModifiers::
	ld a, [wAbilityHit]
	push af ; direct-hit marker is cleared by the ability handler
	callab AbilityFixedDamageModifiers
	ld a, [wMoveMissed]
	and a
	jr nz, .finish
	ld a, [wUnusedC000]
	bit 4, a
	jr nz, .typeDamage
	ld a, [wPlayerMoveNum]
	cp COUNTER
	jr z, .typeDamage
	cp BIDE
	jr nz, .finish
.typeDamage
	call HeldItemApplyTypeDamage
.finish
	pop af
	bit 5, a
	ret z
	call HeldItemMiracleSeed
	jp HeldItemGentleGlove

HeldItemApplyTypeDamage:
	; Only the player's attacking Pokemon can hold these items.
	ld a, [H_WHOSETURN]
	and a
	ret nz
	ld a, [wDamage]
	ld b, a
	ld a, [wDamage + 1]
	or b
	ret z
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	ret z
	ret c
	ld a, b
	di
	call HeldItemPartyAddress
	ld a, [hl]
	push af
	call ExtraClose
	pop af
	ei
	sub CHARCOAL
	cp 15
	ret nc
	ld e, a
	ld d, 0
	ld hl, .types
	add hl, de
	ld a, [wPlayerMoveType]
	cp [hl]
	ld c, 90
	jr nz, .scale
	ld c, 120
.scale
	xor a
	ld [H_MULTIPLICAND], a
	ld a, [wDamage]
	ld [H_MULTIPLICAND + 1], a
	ld a, [wDamage + 1]
	ld [H_MULTIPLICAND + 2], a
	ld a, c
	ld [H_MULTIPLIER], a
	call Multiply
	ld a, 100
	ld [H_DIVISOR], a
	ld b, 4
	call Divide
	ld a, [H_QUOTIENT + 2]
	ld [wDamage], a
	ld b, a
	ld a, [H_QUOTIENT + 3]
	ld c, a
	or b
	ld a, c
	jr nz, .store
	inc a ; a successful hit still deals at least 1 damage
.store
	ld [wDamage + 1], a
	ret
.types
	db FIRE, WATER, GRASS, ELECTRIC, ICE, PSYCHIC, FIGHTING, POISON, GROUND, ROCK
	db FLYING, BUG, GHOST, DRAGON, NORMAL

HeldItemResetResidual::
	callab ResidualClearAll
	xor a
	ld [wHeldItemBattleUsed], a
	ret
HeldItemAfterHit::
	callab AbilityAfterHit
	jp HeldItemCheckBerry
HeldItemAfterAction::
	callab AbilityAfterAction
	jp HeldItemCheckBerry
HeldItemEntrySpeed::
	ld a, [wAbilitySide]
	push af
	callab AbilityEntrySpeed
	pop af
	and a
	call z, HeldItemWildCharm
	jp HeldItemCheckBerry
HeldItemLowHPBoth::
	callab AbilityLowHPBoth
	jp HeldItemCheckBerry

; A compact party-index bitset follows party swaps during battle.
HeldItemSwapBattleFlags:
	ld a, [wIsInBattle]
	and a
	ret z
	ld a, [wMenuItemToSwap]
	call HeldItemIndexMask
	ld d, a
	ld a, [wCurrentMenuItem]
	call HeldItemIndexMask
	ld e, a
	ld a, [wHeldItemBattleUsed]
	and d
	jr z, .firstClear
	ld a, [wHeldItemBattleUsed]
	and e
	ret nz
	jr .swap
.firstClear
	ld a, [wHeldItemBattleUsed]
	and e
	ret z
.swap
	ld a, d
	or e
	ld b, a
	ld a, [wHeldItemBattleUsed]
	xor b
	ld [wHeldItemBattleUsed], a
	ret

; A = index 0..5; A = bit mask.
HeldItemIndexMask:
	ld b, a
	ld a, 1
	inc b
.loop
	dec b
	ret z
	add a
	jr .loop

HeldItemCheckBerry::
	ld a, [wIsInBattle]
	and a
	ret z
	ld a, [wBattleType]
	cp BATTLE_TYPE_SAFARI
	ret z
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	ret z
	ret c
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonHP + 1]
	or b
	ret z
	ld a, [wPlayerMonNumber]
	call HeldItemIndexMask
	ld e, a
	ld a, [wHeldItemBattleUsed]
	and e
	ret nz
	push de
	ld a, [wPlayerMonNumber]
	di
	call HeldItemPartyAddress
	ld a, [hl]
	push af
	call ExtraClose
	pop af
	ei
	pop de
	cp ORAN_BERRY
	jr z, .oran
	cp LUM_BERRY
	jr z, .lum
	cp POWER_SEED
	jr z, .power
	cp MYSTIC_SEED
	jr z, .mystic
	cp SWIFT_SEED
	ret nz
	ld a, 2 ; Speed
	jr .seed
.power
	xor a ; Attack
	jr .seed
.mystic
	ld a, 3 ; Special
.seed
	push af
	push de
	ld b, 2
	call HeldItemBelowFraction
	pop de
	jr nc, .seedNo
	pop af
	ld c, a
	ld b, 0
	ld hl, wPlayerMonAttackMod
	add hl, bc
	ld a, [hl]
	cp 13
	ret nc
	ld a, c
	ld [wCustomStat], a
	call HeldItemMarkUsed
	xor a
	ld [wCustomSide], a
	inc a
	ld [wCustomDelta], a
	jpab CustomChangeStage
.seedNo
	pop af
	ret
.oran
	push de
	ld b, 1
	call HeldItemBelowFraction
	pop de
	ret nc
	call HeldItemMarkUsed
	jp HeldItemBerryHealQuarter
.lum
	ld a, [wBattleMonStatus]
	and a
	jr nz, .cure
	ld hl, wPlayerBattleStatus1
	bit CONFUSED, [hl]
	ret z
.cure
	call HeldItemMarkUsed
	xor a
	ld [wBattleMonStatus], a
	ld [wPlayerConfusedCounter], a
	ld [wPlayerToxicCounter], a
	ld [wCustomSide], a
	ld hl, wPlayerBattleStatus1
	res CONFUSED, [hl]
	ld hl, wPlayerBattleStatus3
	res BADLY_POISONED, [hl]
	callab CustomRecalculate
	jpab UtilitySyncParty

HeldItemMarkUsed:
	ld a, [wHeldItemBattleUsed]
	or e
	ld [wHeldItemBattleUsed], a
	ret

; Carry if current HP is strictly below max HP / (2 ** B).
HeldItemBelowFraction:
	ld a, [wBattleMonHP]
	ld h, a
	ld a, [wBattleMonHP + 1]
	ld l, a
.shift
	add hl, hl
	jr c, .no
	dec b
	jr nz, .shift
	ld a, [wBattleMonMaxHP]
	ld d, a
	ld a, [wBattleMonMaxHP + 1]
	ld e, a
	ld a, h
	cp d
	ret c
	ret nz
	ld a, l
	cp e
	ret
.no
	and a
	ret

HeldItemBerryHealQuarter:
	ld a, [wBattleMonMaxHP]
	ld b, a
	ld a, [wBattleMonMaxHP + 1]
	ld c, a
	srl b
	rr c
	srl b
	rr c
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

; Return carry only for an active player holder, never an enemy attacker.
HeldItemSafetyHelm::
	ld a, [H_WHOSETURN]
	and a
	ret nz
	ld c, SAFETY_HELM
	jr HeldItemActiveCompare

HeldItemRubberBoots::
	ld a, [H_WHOSETURN]
	and a
	ret z
	ld a, [wEnemyMoveType]
	cp ELECTRIC
	ret nz
	ld c, RUBBER_BOOTS
	call HeldItemActiveCompare
	ret nc
	ld a, [wDamage]
	ld b, a
	ld a, [wDamage + 1]
	ld c, a
	or b
	ret z
	srl b
	rr c
	ld a, b
	ld [wDamage], a
	or c
	jr nz, .store
	inc c
.store
	ld a, c
	ld [wDamage + 1], a
	ret

HeldItemActiveCompare:
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .no
	jr c, .no
	ld a, b
	jp HeldItemCompare
.no
	and a
	ret

; Only real hits on a Pokemon qualify; do not protect a substitute or recoil.
HeldItemEligibleDirectHit:
	ld a, [wCustomTargetHadSub]
	and a
	ret nz
	ld a, [wMoveMissed]
	and a
	ret nz
	scf
	ret

HeldItemMiracleSeed::
	ld a, [H_WHOSETURN]
	and a
	ret z
	call HeldItemEligibleDirectHit
	ret nc
	ld c, MIRACLE_SEED
	call HeldItemActiveCompare
	ret nc
	ld a, [wPlayerMonNumber]
	call HeldItemIndexMask
	ld e, a
	ld a, [wHeldItemBattleUsed]
	and e
	ret nz
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonMaxHP]
	cp b
	ret nz
	ld a, [wBattleMonHP + 1]
	ld c, a
	ld a, [wBattleMonMaxHP + 1]
	cp c
	ret nz
	ld a, b
	or c
	ret z
	ld a, [wDamage]
	cp b
	ret c
	jr nz, .survive
	ld a, [wDamage + 1]
	cp c
	ret c
.survive
	call HeldItemMarkUsed
	ld a, c
	sub 1
	ld [wDamage + 1], a
	ld a, b
	sbc 0
	ld [wDamage], a
	ld a, [wCriticalHitOrOHKO]
	cp 2
	ret nz
	xor a
	ld [wCriticalHitOrOHKO], a
	ret

HeldItemGentleGlove::
	ld a, [H_WHOSETURN]
	and a
	ret nz
	ld a, [wIsInBattle]
	cp 1
	ret nz
	call HeldItemEligibleDirectHit
	ret nc
	ld c, GENTLE_GLOVE
	call HeldItemActiveCompare
	ret nc
	ld a, [wEnemyMonHP]
	ld b, a
	ld a, [wEnemyMonHP + 1]
	ld c, a
	or b
	ret z
	ld a, [wDamage]
	cp b
	ret c
	jr nz, .cap
	ld a, [wDamage + 1]
	cp c
	ret c
.cap
	ld a, c
	sub 1
	ld [wDamage + 1], a
	ld a, b
	sbc 0
	ld [wDamage], a
	ld a, [wCriticalHitOrOHKO]
	cp 2
	ret nz
	xor a
	ld [wCriticalHitOrOHKO], a
	ret

; The first time a holder enters each battle, choose one of the six
; standard battle stages uniformly; the held item is not consumed.
HeldItemWildCharm::
	ld a, [wIsInBattle]
	and a
	ret z
	ld a, [wBattleType]
	cp BATTLE_TYPE_SAFARI
	ret z
	ld c, WILD_CHARM
	call HeldItemActiveCompare
	ret nc
	ld a, [wBattleMonHP]
	ld b, a
	ld a, [wBattleMonHP + 1]
	or b
	ret z
	ld a, [wPlayerMonNumber]
	call HeldItemIndexMask
	ld e, a
	ld a, [wHeldItemBattleUsed]
	and e
	ret nz
	call HeldItemMarkUsed
.roll
	callab CustomRandomInBattleBank
	ld a, [wCustomRandomValue]
	and 7
	cp 6
	jr nc, .roll
	ld [wCustomStat], a
	xor a
	ld [wCustomSide], a
	inc a
	ld [wCustomDelta], a
	jpab CustomChangeStage

; Called once per real overworld step, including while cycling or surfing.
; All party holders share a ten-step clock; HP is never raised from zero.
HeldItemRegenStep::
	ld a, [wRegenStoneSteps]
	inc a
	cp 10
	jr nc, .heal
	ld [wRegenStoneSteps], a
	ret
.heal
	xor a
	ld [wRegenStoneSteps], a
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
.loop
	push bc
	ld a, c
	ld c, REGEN_STONE
	call HeldItemCompare
	pop bc
	jr nc, .next
	push bc
	ld a, c
	ld hl, wPartyMon1HP
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	push hl
	ld a, [hli]
	ld b, a
	ld a, [hl]
	ld c, a
	or b
	jr z, .doneMon
	ld de, wPartyMon1MaxHP - (wPartyMon1HP + 1)
	add hl, de
	ld a, [hli]
	cp b
	jr c, .doneMon
	jr nz, .increment
	ld a, [hl]
	cp c
	jr z, .doneMon
	jr c, .doneMon
.increment
	pop hl
	inc hl
	inc [hl]
	jr nz, .incremented
	dec hl
	inc [hl]
.incremented
	pop bc
	jr .next
.doneMon
	pop hl
	pop bc
.next
	inc c
	dec b
	jr nz, .loop
	ret

; Store a throw-local catch rate: active holder in a wild battle, or any
; party holder in Safari. Multiple ribbons do not stack. Do not change the
; species catch rate, so repeated throws cannot compound the bonus.
HeldItemPrepareCatchRate::
	ld a, [wEnemyMonActualCatchRate]
	ld [wCatchEffectiveRate], a
	ld a, [wBattleType]
	cp BATTLE_TYPE_SAFARI
	jr nz, .active
	ld c, LUCKY_RIBBON
	call HeldItemAnyEncounterItem
	jr .checked
.active
	ld c, LUCKY_RIBBON
	call HeldItemActiveCompare
.checked
	ret nc
	ld a, [wCatchEffectiveRate]
	and a
	ret z
	ld b, a
	srl a
	srl a
	jr nz, .bonus
	inc a
.bonus
	add b
	jr nc, .store
	ld a, 255
.store
	ld [wCatchEffectiveRate], a
	ret

; C is the party index. Reduce calculated Speed to floor(4/5), minimum 1.
HeldItemTrainingSpeed:
	ld a, c
	ld hl, wPartyMon1Speed
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	push hl
	ld a, [hli]
	ld d, a
	ld e, [hl]
	ld bc, 0
.divideFive
	ld a, d
	and a
	jr nz, .subtract
	ld a, e
	cp 5
	jr c, .remainder
.subtract
	ld a, e
	sub 5
	ld e, a
	ld a, d
	sbc 0
	ld d, a
	inc bc
	jr .divideFive
.remainder
	ld a, d
	or e
	jr z, .gotCeil
	inc bc
.gotCeil
	pop hl
	inc hl
	ld a, [hl]
	sub c
	ld [hld], a
	ld a, [hl]
	sbc b
	ld [hli], a
	or [hl]
	ret nz
	inc [hl]
	ret

; Called once for each recipient before their Stat EXP is added. This
; scratch byte is shared with the catch calculation, never concurrently.
HeldItemPrepareTrainingWeight::
	xor a
	ld [wTrainingWeightFlag], a
	ld a, [wWhichPokemon]
	ld c, TRAINING_WEIGHT
	call HeldItemCompare
	ret nc
	ld a, 1
	ld [wTrainingWeightFlag], a
	ret

; A living lead holding Nature Stone gives wild Pokemon a 50% chance to
; share its nature. The first living party member is the battle lead; the
; enemy is initialized before wPlayerMonNumber is selected.
HeldItemNatureStone::
	ld a, [wIsInBattle]
	cp 1
	ret nz
	ld a, [wPartyCount]
	and a
	ret z
	ld b, a
	ld c, 0
	ld hl, wPartyMon1HP
.findLead
	ld a, [hli]
	or [hl]
	jr nz, .foundLead
	dec hl
	ld de, wPartyMon2 - wPartyMon1
	add hl, de
	inc c
	dec b
	jr nz, .findLead
	ret
.foundLead
	push bc
	ld a, c
	ld c, NATURE_STONE
	call HeldItemCompare
	pop bc
	ret nc
	ld a, c
	ld hl, wPartyMon1Type2
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, [hli]
	and NATURE_FORMAT_MASK
	cp NATURE_FORMAT_TAG
	ret nz
	ld a, [hl]
	cp NUM_NATURES
	ret nc
	push af
	call Random
	cp 128
	jr nc, .keepWildNature
	pop af
	ld [wNatureID], a
	ret
.keepWildNature
	pop af
	ret
