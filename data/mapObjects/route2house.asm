Route2HouseObject:
	db $a ; border block

	db 2 ; warps
	warp 2, 7, 2, -1
	warp 3, 7, 2, -1

	db 0 ; signs

	db 3 ; objects
	object SPRITE_OAK_AIDE, 2, 4, STAY, RIGHT, 1, OPP_JR_TRAINER_F, 2
	object SPRITE_GAMEBOY_KID_COPY, 4, 1, STAY, DOWN, 2 ; person
	object SPRITE_BLACK_HAIR_BOY_2, 6, 2, STAY, DOWN, 3 ; special trader

	; warp-to
	warp_to 2, 7, ROUTE_2_HOUSE_WIDTH
	warp_to 3, 7, ROUTE_2_HOUSE_WIDTH
