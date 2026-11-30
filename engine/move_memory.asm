; Permanent move history in bytes 0–30 of a Pokémon extension record.
SECTION "Move memory", ROMX, BANK[$2a]

MOVE_MEMORY_BIT_CAPACITY EQU 31 * 8

; A = move ID, DE = open SRAM record. Invalid or empty IDs are ignored.
MoveMemorySetBit:
	and a
	ret z
	cp MOVE_MEMORY_BIT_CAPACITY + 1
	ret nc
	cp MAX_MOVE_ID + 1
	ret nc
	cp STRUGGLE
	ret z
	dec a
	ld c, a
	and 7
	ld b, a
	ld a, 1
	inc b
.mask
	dec b
	jr z, .maskReady
	add a
	jr .mask
.maskReady
	ld b, a
	ld a, c
	srl a
	srl a
	srl a
	add e
	ld e, a
	jr nc, .addressReady
	inc d
.addressReady
	ld a, [de]
	or b
	ld [de], a
	ret

; A = party index. Returns DE = record with bank 4 open.
MoveMemoryPartyRecord:
	push af
	call ExtraOpen
	pop af
	ld hl, sExtraParty
	call ExtraAtIndex
	ld d, h
	ld e, l
	ret

; Record the four current moves. HL = WRAM move list, DE = SRAM record.
MoveMemorySeedMoves:
	ld b, NUM_MOVES
.loop
	ld a, [hli]
	push hl
	push de
	push bc
	call MoveMemorySetBit
	pop bc
	pop de
	pop hl
	dec b
	jr nz, .loop
	jp ExtraClose

MoveMemoryNewParty::
	ld a, [wMonDataLocation]
	and $f
	ret nz
	ld a, [hNewPartyLength]
	and a
	ret z
	cp PARTY_LENGTH + 1
	ret nc
	dec a
	push af
	call MoveMemoryPartyRecord
	pop af
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	jp MoveMemorySeedMoves

MoveMemoryNewBox::
	call ExtraOpen
	ld de, sExtraActiveBox
	ld hl, wBoxMon1Moves
	jp MoveMemorySeedMoves

MoveMemoryLearned::
	ld a, [wWhichPokemon]
	cp PARTY_LENGTH
	ret nc
	call MoveMemoryPartyRecord
	ld a, [wMoveNum]
	call MoveMemorySetBit
	jp ExtraClose

MoveMemoryDaycareLearned::
	ld a, [wPartyCount]
	and a
	ret z
	cp PARTY_LENGTH + 1
	ret nc
	dec a
	call MoveMemoryPartyRecord
	ld a, [wMoveNum]
	call MoveMemorySetBit
	jp ExtraClose

; Return carry if the selected party Pokémon remembers wMoveNum.
; Invalid move IDs are treated as absent and never index the bitfield.
MoveMemoryKnows::
	ld a, [wMoveNum]
	and a
	ret z
	cp MOVE_MEMORY_BIT_CAPACITY + 1
	jr nc, .invalidMove
	cp MAX_MOVE_ID + 1
	jr nc, .invalidMove
	cp STRUGGLE
	jr nz, .valid
.invalidMove
	and a
	ret
.valid
	ld a, [wWhichPokemon]
	cp PARTY_LENGTH
	jr c, .validParty
	and a
	ret
.validParty
	call MoveMemoryPartyRecord
	ld a, [wMoveNum]
	dec a
	ld c, a
	and 7
	ld b, a
	ld a, 1
	inc b
.mask
	dec b
	jr z, .maskReady
	add a
	jr .mask
.maskReady
	ld b, a
	ld a, c
	srl a
	srl a
	srl a
	add e
	ld e, a
	jr nc, .addressReady
	inc d
.addressReady
	ld a, [de]
	and b
	push af
	call ExtraClose
	pop af
	ret z
	scf
	ret

; Check the selected party member and active move slot. Carry = valid;
; HL points at that slot in the party moves array.
MoveMemorySelectedSlot:
	ld a, [wWhichPokemon]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .invalid
	jr c, .invalid
	ld a, [wCurrentMenuItem]
	cp NUM_MOVES
	jr nc, .invalid
	ld a, b
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, [wCurrentMenuItem]
	ld c, a
	ld b, 0
	add hl, bc
	scf
	ret
.invalid
	and a
	ret

; Swap two occupied active moves and their complete PP bytes. The first
; index is one-based in wMenuItemToSwap; the second is wCurrentMenuItem.
MoveMemorySwapPartyMoves::
	ld a, [wIsInBattle]
	and a
	jr z, .checkIndices
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wWhichPokemon]
	cp b
	jr nz, .checkIndices
	ld a, [wPlayerBattleStatus3]
	bit TRANSFORMED, a
	jp nz, .invalid
.checkIndices
	ld a, [wMenuItemToSwap]
	and a
	ret z
	cp NUM_MOVES + 1
	jp nc, .invalid
	dec a
	ld b, a
	ld a, [wCurrentMenuItem]
	cp b
	jp z, .invalid
	call MoveMemorySelectedSlot
	jp nc, .invalid
	ld a, [hl]
	and a
	jp z, .invalid
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	push hl
	ld a, [wMenuItemToSwap]
	dec a
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [hl]
	and a
	pop hl
	jp z, .invalid
	push hl
	call .swapBytes
	pop hl
	ld bc, wPartyMon1PP - wPartyMon1Moves
	add hl, bc
	call .swapBytes
	ld a, [wIsInBattle]
	and a
	jr z, .success
	ld a, [wPlayerMonNumber]
	ld b, a
	ld a, [wWhichPokemon]
	cp b
	jr nz, .success
	ld hl, wBattleMonMoves
	call .swapBytes
	ld hl, wBattleMonPP
	call .swapBytes
	; Disable stores a one-based move index in its high nibble.
	ld hl, wPlayerDisabledMove
	ld a, [hl]
	swap a
	and $f
	ld b, a
	ld a, [wCurrentMenuItem]
	inc a
	cp b
	jr nz, .checkDisabledFirst
	ld a, [wMenuItemToSwap]
	jr .writeDisabled
.checkDisabledFirst
	ld a, [wMenuItemToSwap]
	cp b
	jr nz, .success
	ld a, [wCurrentMenuItem]
	inc a
.writeDisabled
	swap a
	ld b, a
	ld a, [hl]
	and $f
	or b
	ld [hl], a
.success
	scf
	ret
.swapBytes
	push hl
	ld a, [wMenuItemToSwap]
	dec a
	ld c, a
	ld b, 0
	add hl, bc
	ld d, h
	ld e, l
	pop hl
	ld a, [wCurrentMenuItem]
	ld c, a
	add hl, bc
	ld a, [de]
	ld c, a
	ld a, [hl]
	ld [de], a
	ld [hl], c
	ret
.invalid
	and a
	ret

; Carry means the selected active move has PP Ups that will be lost.
MoveMemorySelectedHasPPUps::
	call MoveMemorySelectedSlot
	ret nc
	ld bc, wPartyMon1PP - wPartyMon1Moves
	add hl, bc
	ld a, [hl]
	and $c0
	ret z
	scf
	ret

; Replace the selected party move with wMoveNum if it is remembered and not
; already active. Return carry on success. The UI must confirm the change
; and warn about PP Ups before calling this routine.
MoveMemoryReplace::
	call MoveMemorySelectedSlot
	ret nc
	call MoveMemoryKnows
	ret nc
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, [wMoveNum]
	ld b, NUM_MOVES
.checkDuplicate
	cp [hl]
	jr z, .invalid
	inc hl
	dec b
	jr nz, .checkDuplicate
	call MoveMemorySelectedSlot
	jr nc, .invalid
	ld a, [wMoveNum]
	ld [hl], a
	ld bc, wPartyMon1PP - wPartyMon1Moves
	add hl, bc
	push hl
	dec a
	ld hl, Moves
	ld bc, MoveEnd - Moves
	call AddNTimes
	ld de, wBuffer
	ld a, BANK(Moves)
	call FarCopyData
	ld a, [wBuffer + 5]
	pop hl
	ld [hl], a
	scf
	ret
.invalid
	and a
	ret

; Prepare the standard scrollable move-list representation in SRAM bank 10:
; count, move IDs, $ff terminator. It is scratch data, not part of the save.
; wWhichPokemon identifies the party member. Already-active moves are omitted.
MoveMemoryBuildList::
	extra_push_scratch
	ld a, [wMoveNum]
	push af
	xor a
	ld [wSwitchPartyMonTempBuffer + 1], a ; count
	ld a, [wWhichPokemon]
	ld b, a
	ld a, [wPartyCount]
	cp b
	jr z, .finish
	jr c, .finish
	ld a, b
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld a, l
	ld [wSwitchPartyMonTempBuffer + 2], a
	ld a, h
	ld [wSwitchPartyMonTempBuffer + 3], a
	ld a, 1
	ld [wSwitchPartyMonTempBuffer], a ; candidate ID
.next
	ld a, [wSwitchPartyMonTempBuffer]
	ld [wMoveNum], a
	ld a, [wSwitchPartyMonTempBuffer + 2]
	ld l, a
	ld a, [wSwitchPartyMonTempBuffer + 3]
	ld h, a
	ld a, [wMoveNum]
	ld b, NUM_MOVES
.activeLoop
	cp [hl]
	jr z, .skip
	inc hl
	dec b
	jr nz, .activeLoop
	call MoveMemoryKnows
	jr nc, .skip
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 10
	ld [MBC1SRamBank], a
	ld a, [wSwitchPartyMonTempBuffer + 1]
	ld c, a
	ld b, 0
	ld hl, sMoveMemoryList + 1
	add hl, bc
	ld a, [wMoveNum]
	ld [hl], a
	ld hl, wSwitchPartyMonTempBuffer + 1
	inc [hl]
	call ExtraClose
.skip
	ld hl, wSwitchPartyMonTempBuffer
	inc [hl]
	ld a, [hl]
	cp MAX_MOVE_ID + 1
	jr c, .next
.finish
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 10
	ld [MBC1SRamBank], a
	ld a, [wSwitchPartyMonTempBuffer + 1]
	ld [sMoveMemoryList], a
	ld c, a
	ld b, 0
	ld hl, sMoveMemoryList + 1
	add hl, bc
	ld [hl], $ff
	call ExtraClose
	pop af
	ld [wMoveNum], a
	extra_pop_scratch
	ret

; PC menu controller. The regular party and scrollable list menus are reused.
MoveMemoryManagePC::
	ld a, [wPartyCount]
	and a
	ret z
	; These bytes also back overworld movement scripts. Keep their prior values
	; while using them to remember the selected Pokémon and slot.
	ld a, [wMoveBuffer + 45]
	push af
	ld a, [wMoveBuffer + 46]
	push af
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
	jp c, .exit
	ld a, [wWhichPokemon]
	ld [wMoveBuffer + 45], a
.chooseSlot
	ld a, [wMoveBuffer + 45]
	ld [wWhichPokemon], a
	call .drawSlots
	; Select the occupied moves or the first empty slot; this keeps the
	; game's move array compact, as required by the rest of the engine.
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	ld b, 0
.countMoves
	ld a, [hli]
	and a
	jr z, .countDone
	inc b
	ld a, b
	cp NUM_MOVES
	jr c, .countMoves
	dec b
.countDone
	ld a, b
	ld [wMaxMenuItem], a
	ld a, 3
	ld [wTopMenuItemY], a
	ld a, 1
	ld [wTopMenuItemX], a
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ld [wMenuWatchMovingOutOfBounds], a
	ld [wMenuJoypadPollCount], a
	ld a, A_BUTTON | B_BUTTON
	ld [wMenuWatchedKeys], a
	ld hl, hFlags_0xFFF6
	res 1, [hl]
	call HandleMenuInput
	ld hl, hFlags_0xFFF6
	res 1, [hl]
	bit 1, a
	jr z, .slotChosen
	ld a, 1
	ld [wUpdateSpritesEnabled], a
	jp .exit
.slotChosen
	ld a, [wCurrentMenuItem]
	ld [wMoveBuffer + 46], a
	ld a, [wMoveBuffer + 45]
	ld [wWhichPokemon], a
	; SRAM bank selection and reads must not be interrupted mid-build.
	di
	call MoveMemoryBuildList
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 10
	ld [MBC1SRamBank], a
	ld a, [sMoveMemoryList]
	and a
	jp z, .noMoves
	; The list menu can change SRAM banks. Preserve the first sprite-state
	; page in scratch SRAM, then expose the list in WRAM for the whole menu.
	xor a
	ld [wUpdateSpritesEnabled], a
	ld a, 11
	ld [MBC1SRamBank], a
	ld hl, wSpriteStateData1
	ld de, sMoveMemorySpriteBackup
	ld bc, $100
	call CopyData
	ld a, 10
	ld [MBC1SRamBank], a
	ld hl, sMoveMemoryList
	ld de, wSpriteStateData1
	ld bc, MAX_MOVE_ID + 2
	call CopyData
	call ExtraClose
	ei
	nop
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ld [wListScrollOffset], a
	ld [wPrintItemPrices], a
	ld [wUpdateSpritesEnabled], a
	ld a, MOVESLISTMENU
	ld [wListMenuID], a
	ld hl, wSpriteStateData1
	ld a, l
	ld [wListPointer], a
	ld a, h
	ld [wListPointer + 1], a
	call DisplayListMenuID
	push af
	di
	ld a, SRAM_ENABLE
	ld [MBC1SRamEnable], a
	ld a, 11
	ld [MBC1SRamBank], a
	ld hl, sMoveMemorySpriteBackup
	ld de, wSpriteStateData1
	ld bc, $100
	call CopyData
	call ExtraClose
	ei
	nop
	pop af
	jp c, .chooseSlot
	ld a, [wcf91]
	ld [wMoveNum], a
	call .showMoveInfo
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, .chooseSlot
	call .restoreSelection
	call MoveMemorySelectedHasPPUps
	jr c, .ppWarning
	jr .replace
.ppWarning
	call ClearScreen
	coord hl, 1, 3
	ld de, MoveMemoryPPWarning
	call PlaceString
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jp nz, .chooseSlot
.replace
	call .restoreSelection
	di
	call MoveMemoryReplace
	ei
	nop
	jp .chooseSlot
.noMoves
	call ExtraClose
	ei
	nop
	call ClearScreen
	coord hl, 1, 3
	ld de, MoveMemoryNoMoves
	call PlaceString
	call WaitForTextScrollButtonPress
	jp .chooseSlot

.exit
	pop af
	ld [wMoveBuffer + 46], a
	pop af
	ld [wMoveBuffer + 45], a
	ret

.restoreSelection
	ld a, [wMoveBuffer + 45]
	ld [wWhichPokemon], a
	ld a, [wMoveBuffer + 46]
	ld [wCurrentMenuItem], a
	ret

.drawSlots
	call ClearScreen
	coord hl, 0, 0
	ld b, 9
	ld c, 18
	call TextBoxBorder
	coord hl, 2, 1
	ld de, MoveMemoryChooseSlot
	call PlaceString
	coord hl, 2, 3
	xor a
	call .drawSlot
	coord hl, 2, 5
	ld a, 1
	call .drawSlot
	coord hl, 2, 7
	ld a, 2
	call .drawSlot
	coord hl, 2, 9
	ld a, 3
	call .drawSlot
	ld a, 1
	ld [H_AUTOBGTRANSFERENABLED], a
	jp Delay3
.drawSlot
	push hl
	push af
	ld a, [wWhichPokemon]
	ld hl, wPartyMon1Moves
	ld bc, wPartyMon2 - wPartyMon1
	call AddNTimes
	pop af
	ld c, a
	ld b, 0
	add hl, bc
	ld a, [hl]
	and a
	jr nz, .namedSlot
	ld de, MoveMemoryEmptySlot
	pop hl
	jp PlaceString
.namedSlot
	ld [wd11e], a
	call GetMoveName
	pop hl
	jp PlaceString

.showMoveInfo
	call ClearScreen
	coord hl, 1, 1
	ld de, MoveMemoryConfirm
	call PlaceString
	ld a, [wMoveNum]
	ld [wd11e], a
	call GetMoveName
	coord hl, 1, 3
	call PlaceString
	ld a, [wMoveNum]
	dec a
	ld hl, Moves
	ld bc, MoveEnd - Moves
	call AddNTimes
	ld de, wBuffer
	ld a, BANK(Moves)
	call FarCopyData
	coord hl, 1, 5
	ld de, MoveMemoryTypeText
	call PlaceString
	ld a, [wBuffer + 3]
	ld [wPlayerMoveType], a
	coord hl, 7, 5
	predef PrintMoveType
	coord hl, 1, 7
	ld de, MoveMemoryPowerText
	call PlaceString
	coord hl, 7, 7
	ld a, [wBuffer + 2]
	cp 2
	jr nc, .printPower
	ld de, MoveMemoryDash
	call PlaceString
	jr .printPP
.printPower
	ld de, wBuffer + 2
	lb bc, 1, 3
	call PrintNumber
.printPP
	coord hl, 1, 9
	ld de, MoveMemoryPPText
	call PlaceString
	coord hl, 7, 9
	ld de, wBuffer + 5
	lb bc, 1, 2
	call PrintNumber
	coord hl, 1, 11
	ld de, MoveMemoryAccuracyText
	call PlaceString
	ld a, [wBuffer + 4]
	and a
	jr nz, .calculateAccuracy
	coord hl, 7, 11
	ld de, MoveMemoryDash
	jp PlaceString
.calculateAccuracy
	ld [H_MULTIPLICAND + 2], a
	xor a
	ld [H_MULTIPLICAND], a
	ld [H_MULTIPLICAND + 1], a
	ld a, 100
	ld [H_MULTIPLIER], a
	call Multiply
	ld a, [H_PRODUCT + 3]
	add 127
	ld [H_PRODUCT + 3], a
	ld a, [H_PRODUCT + 2]
	adc 0
	ld [H_PRODUCT + 2], a
	ld a, 255
	ld [H_DIVISOR], a
	ld b, 4
	call Divide
	ld a, [H_QUOTIENT + 3]
	ld [wcd6d], a
	coord hl, 7, 11
	ld de, wcd6d
	lb bc, 1, 3
	jp PrintNumber

MoveMemoryChooseSlot: db "CHOOSE A SLOT@"
MoveMemoryEmptySlot: db "-----@"
MoveMemoryNoMoves: db "NO OTHER MOVES@"
MoveMemoryConfirm: db "LEARN THIS MOVE?@"
MoveMemoryPPWarning: db "LOSE PP UPS?@"
MoveMemoryTypeText: db "TYPE@"
MoveMemoryPowerText: db "PWR@"
MoveMemoryPPText: db "PP@"
MoveMemoryAccuracyText: db "ACC@"
MoveMemoryDash: db "--@"

; Status page two waits for A/B, or lets a player select two moves with
; SELECT followed by A. Carry asks the caller to redraw the status page.
MoveMemoryStatusWait::
.wait
	call JoypadLowSensitivity
	ld a, [hJoy5]
	bit 2, a
	jr nz, .select
	and A_BUTTON | B_BUTTON
	jr z, .wait
	and a
	ret
.select
	ld hl, wLoadedMonMoves
	ld b, 0
.count
	ld a, [hli]
	and a
	jr z, .countDone
	inc b
	ld a, b
	cp NUM_MOVES
	jr c, .count
.countDone
	ld a, b
	cp 2
	jr c, .wait
	dec a
	ld [wMaxMenuItem], a
	ld a, 9
	ld [wTopMenuItemY], a
	ld a, 1
	ld [wTopMenuItemX], a
	xor a
	ld [wCurrentMenuItem], a
	ld [wLastMenuItem], a
	ld [wMenuWatchMovingOutOfBounds], a
	ld [wMenuJoypadPollCount], a
	ld a, A_BUTTON | B_BUTTON
	ld [wMenuWatchedKeys], a
	call .choose
	bit 1, a
	jr nz, .redraw
	ld a, [wCurrentMenuItem]
	inc a
	ld [wMenuItemToSwap], a
	call .choose
	bit 1, a
	jr nz, .redraw
	call MoveMemorySwapPartyMoves
	jr nc, .redraw
	ld hl, wLoadedMonMoves
	call MoveMemorySwapPartyMoves.swapBytes
	ld hl, wLoadedMonPP
	call MoveMemorySwapPartyMoves.swapBytes
.redraw
	xor a
	ld [wMenuItemToSwap], a
	scf
	ret
.choose
	ld a, [hFlags_0xFFF6]
	push af
	res 1, a
	ld [hFlags_0xFFF6], a
	call HandleMenuInput
	ld b, a
	pop af
	ld [hFlags_0xFFF6], a
	ld a, b
	ret
