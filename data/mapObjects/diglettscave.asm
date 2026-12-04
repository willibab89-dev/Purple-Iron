DiglettsCaveObject:
	db $19 ; border block

	db 4 ; warps
	warp 5, 5, 2, DIGLETTS_CAVE_EXIT
	warp 37, 31, 2, DIGLETTS_CAVE_ENTRANCE
	warp 15, 27, 0, DIGLETTS_TUNNELS
	warp 23, 29, 1, DIGLETTS_TUNNELS

	db 0 ; signs

	db 0 ; objects

	; warp-to
	warp_to 5, 5, DIGLETTS_CAVE_WIDTH ; DIGLETTS_CAVE_EXIT
	warp_to 37, 31, DIGLETTS_CAVE_WIDTH ; DIGLETTS_CAVE_ENTRANCE
	warp_to 15, 27, DIGLETTS_CAVE_WIDTH
	warp_to 23, 29, DIGLETTS_CAVE_WIDTH
