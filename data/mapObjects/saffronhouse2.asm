SaffronHouse2Object:
	db $a ; border block

	db 2 ; warps
	warp 2, 7, 7, -1
	warp 3, 7, 7, -1

	db 0 ; signs

	db 2 ; objects
	object SPRITE_FISHER, 5, 3, STAY, LEFT, 1 ; person
	object SPRITE_BLACK_HAIR_BOY_2, 1, 2, STAY, DOWN, 2 ; special trader

	; warp-to
	warp_to 2, 7, SAFFRON_HOUSE_2_WIDTH
	warp_to 3, 7, SAFFRON_HOUSE_2_WIDTH
