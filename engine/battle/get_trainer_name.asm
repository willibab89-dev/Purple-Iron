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
	jp .foundName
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
	jp .foundName
.schoolboy
	cp BUG_CATCHER
	jr nz, .ordinaryName
	ld a, [wTrainerNo]
	cp 1
	jr nz, .ordinaryName
	ld hl, SchoolTrainerName
	jp .foundName
.checkPewterTeacher
	cp PEWTER_HOUSE_2
	jr z, .teacherScientist14
	cp CERULEAN_HOUSE_1
	jr z, .teacherFemale25
	cp VERMILION_HOUSE_1
	jr z, .teacherScientist15
	cp LAVENDER_HOUSE_2
	jr z, .teacherFemale26
	cp FUCHSIA_HOUSE_1
	jr nz, .ordinaryName
	ld b, 16
	jr .teacherScientist
.teacherScientist14
	ld b, 14
	jr .teacherScientist
.teacherScientist15
	ld b, 15
.teacherScientist
	ld a, [wTrainerClass]
	cp SCIENTIST
	jr nz, .ordinaryName
	jr .teacherNumber
.teacherFemale25
	ld b, 25
	jr .teacherFemale
.teacherFemale26
	ld b, 26
.teacherFemale
	ld a, [wTrainerClass]
	cp JR_TRAINER_F
	jr nz, .ordinaryName
.teacherNumber
	ld a, [wTrainerNo]
	cp b
	jr nz, .ordinaryName
	ld hl, SchoolTeacherName
	jp .foundName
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
