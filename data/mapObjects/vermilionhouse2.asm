VermilionHouse2Object:
	db $a ; border block

	db 2 ; warps
	warp 2, 7, 8, -1
	warp 3, 7, 8, -1

	db 0 ; signs

	db 3 ; objects
	object SPRITE_FISHER, 2, 4, STAY, RIGHT, 1 ; person
	object SPRITE_SAILOR, 1, 2, STAY, DOWN, 2, OPP_SAILOR, 1
	object SPRITE_BLACK_HAIR_BOY_2, 6, 2, STAY, DOWN, 3, OPP_SUPER_NERD, 2

	; warp-to
	warp_to 2, 7, VERMILION_HOUSE_2_WIDTH
	warp_to 3, 7, VERMILION_HOUSE_2_WIDTH
