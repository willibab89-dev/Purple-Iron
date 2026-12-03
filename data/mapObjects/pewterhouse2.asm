PewterHouse2Object:
	db $a ; border block

	db 2 ; warps
	warp 2, 7, 5, -1
	warp 3, 7, 5, -1

	db 0 ; signs

	db 3 ; objects
	object SPRITE_GAMBLER, 2, 3, STAY, RIGHT, 1, OPP_SCIENTIST, 14 ; retired teacher
	object SPRITE_BUG_CATCHER, 4, 5, STAY, NONE, 2 ; person
	object SPRITE_BLACK_HAIR_BOY_2, 6, 2, STAY, DOWN, 3, OPP_SUPER_NERD, 1

	; warp-to
	warp_to 2, 7, PEWTER_HOUSE_2_WIDTH
	warp_to 3, 7, PEWTER_HOUSE_2_WIDTH
