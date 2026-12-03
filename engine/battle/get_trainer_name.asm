GetTrainerName_:
	ld hl, wGrassRate
	ld a, [wLinkState]
	and a
	jp nz, .foundName
	ld a, [wCurMap]
	cp VERMILION_HOUSE_2
	jr nz, .checkSchool
	ld a, [wTrainerClass]
	cp SAILOR
	jr nz, .ordinaryName
	ld a, [wTrainerNo]
	cp 1
	jr nz, .ordinaryName
	ld hl, IndoorSoldierName
	jr .foundName
.checkSchool
	ld a, [wCurMap]
	cp VIRIDIAN_SCHOOL
	jr nz, .checkPewterTeacher
	ld a, [wTrainerClass]
	cp JR_TRAINER_F
	jr nz, .schoolboy
	ld a, [wTrainerNo]
	cp 24
	jr nz, .ordinaryName
	ld hl, SchoolTeacherName
	jr .foundName
.schoolboy
	cp BUG_CATCHER
	jr nz, .ordinaryName
	ld a, [wTrainerNo]
	cp 1
	jr nz, .ordinaryName
	ld hl, SchoolTrainerName
	jr .foundName
.checkPewterTeacher
	cp PEWTER_HOUSE_2
	jr nz, .ordinaryName
	ld a, [wTrainerClass]
	cp SCIENTIST
	jr nz, .ordinaryName
	ld a, [wTrainerNo]
	cp 14
	jr nz, .ordinaryName
	ld hl, SchoolTeacherName
	jr .foundName
.ordinaryName
	ld hl, wRivalName
	ld a, [wTrainerClass]
	cp SONY1
	jr z, .foundName
	cp SONY2
	jr z, .foundName
	cp SONY3
	jr z, .foundName
	ld [wd0b5], a
	ld a, TRAINER_NAME
	ld [wNameListType], a
	ld a, BANK(TrainerNames)
	ld [wPredefBank], a
	call GetName
	ld hl, wcd6d
.foundName
	ld de, wTrainerName
	ld bc, $d
	jp CopyData

SchoolTrainerName:
	db "SCHOOLBOY@"
	ds 3
IndoorSoldierName:
	db "SOLDIER@"
	ds 5

SchoolTeacherName:
	db "TEACHER@"
	ds 5
