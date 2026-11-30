SECTION "Sprite Buffers", SRAM, BANK[0]

sSpriteBuffer0:: ds SPRITEBUFFERSIZE ; a000
sSpriteBuffer1:: ds SPRITEBUFFERSIZE ; a188
sSpriteBuffer2:: ds SPRITEBUFFERSIZE ; a310

	ds $100

sHallOfFame:: ds HOF_TEAM * HOF_TEAM_CAPACITY ; a598


SECTION "Save Data", SRAM, BANK[1]
	ds $598

sPlayerName::  ds NAME_LENGTH ; a598
sMainData::    ds wMainDataEnd   - wMainDataStart ; a5a3
sSpriteData::  ds wSpriteDataEnd - wSpriteDataStart ; ad2c
sPartyData::   ds wPartyDataEnd  - wPartyDataStart ; af2c
sCurBoxData::  ds wBoxDataEnd    - wBoxDataStart ; b0c0
sTilesetType:: ds 1 ; b522
sMainDataCheckSum:: ds 1 ; b523


SECTION "Saved Boxes 1", SRAM, BANK[2]

sBox1:: ds wBoxDataEnd - wBoxDataStart ; a000
sBox2:: ds wBoxDataEnd - wBoxDataStart ; a462
sBox3:: ds wBoxDataEnd - wBoxDataStart ; a8c4
sBox4:: ds wBoxDataEnd - wBoxDataStart ; ad26
sBox5:: ds wBoxDataEnd - wBoxDataStart ; b188
sBox6:: ds wBoxDataEnd - wBoxDataStart ; b5ea
sBank2AllBoxesChecksum:: ds 1 ; ba4c
sBank2IndividualBoxChecksums:: ds 6 ; ba4d


SECTION "Saved Boxes 2", SRAM, BANK[3]

sBox7::  ds wBoxDataEnd - wBoxDataStart ; a000
sBox8::  ds wBoxDataEnd - wBoxDataStart ; a462
sBox9::  ds wBoxDataEnd - wBoxDataStart ; a8c4
sBox10:: ds wBoxDataEnd - wBoxDataStart ; ad26
sBox11:: ds wBoxDataEnd - wBoxDataStart ; b188
sBox12:: ds wBoxDataEnd - wBoxDataStart ; b5ea
sBank3AllBoxesChecksum:: ds 1 ; ba4c
sBank3IndividualBoxChecksums:: ds 6 ; ba4d

; Reserved layout only. No game logic reads or writes these records yet.
; Records contain 31 move-history bytes, one held-item byte and eight bytes
; reserved for later per-Pokemon features. Live records and committed save
; records occupy separate banks so loading can discard unsaved changes.
SECTION "Reserved Party and Active Box Extras", SRAM, BANK[4]
sExtraParty:: ds 6 * MON_EXTRA_RECORD_SIZE
sExtraActiveBox:: ds 20 * MON_EXTRA_RECORD_SIZE
sExtraDayCare:: ds MON_EXTRA_RECORD_SIZE
sExtraActiveChecksum:: ds 1

SECTION "Reserved Box Extras 1", SRAM, BANK[5]
sExtraBoxes1:: ds 6 * 20 * MON_EXTRA_RECORD_SIZE

SECTION "Reserved Box Extras 2", SRAM, BANK[6]
sExtraBoxes2:: ds 6 * 20 * MON_EXTRA_RECORD_SIZE

SECTION "Reserved Saved Party and Active Box Extras", SRAM, BANK[7]
sSavedExtraParty:: ds 6 * MON_EXTRA_RECORD_SIZE
sSavedExtraActiveBox:: ds 20 * MON_EXTRA_RECORD_SIZE
sSavedExtraDayCare:: ds MON_EXTRA_RECORD_SIZE
sSavedExtraActiveChecksum:: ds 1
sSavedExtraBoxChecksums:: ds 12
sSavedExtraMagic:: ds 2
sSavedExtraCoreChecksums:: ds 3

SECTION "Reserved Saved Box Extras 1", SRAM, BANK[8]
sSavedExtraBoxes1:: ds 6 * 20 * MON_EXTRA_RECORD_SIZE

SECTION "Reserved Saved Box Extras 2", SRAM, BANK[9]
sSavedExtraBoxes2:: ds 6 * 20 * MON_EXTRA_RECORD_SIZE

; Transient menu list. This bank is outside the persistent record snapshots.
SECTION "Move Memory Menu Scratch", SRAM, BANK[10]
sMoveMemoryList:: ds MAX_MOVE_ID + 2

SECTION "Move Memory Sprite Backup", SRAM, BANK[11]
sMoveMemorySpriteBackup:: ds $100
