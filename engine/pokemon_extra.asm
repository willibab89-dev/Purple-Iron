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
