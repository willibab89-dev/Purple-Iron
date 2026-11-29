SECTION "Special trade abilities", ROMX, BANK[$3d]

; wNatureOverride holds the trade ID captured before the trade animation.
; Only the three added trades have fixed slots. These abilities do not alter
; stored HP, Speed or PP, so setting the slot after generation is safe.
ApplySpecialTradeAbility::
 ld a, [wNatureOverride]
 cp 10
 ret c
 cp 13
 ret nc
 sub 10
 ld c, a
 ld b, 0
 ld hl, SpecialTradeAbilitySlots
 add hl, bc
 ld a, [hl]
 rrca
 rrca
 rrca
 and $e0
 push af
 ld hl, wPartyMon1Type1
 ld bc, wPartyMon2 - wPartyMon1
 ld a, [wPartyCount]
 dec a
 call AddNTimes
 pop af
 ld b, a
 ld a, [hl]
 and $1f
 or b
 ld [hl], a
 ret
SpecialTradeAbilitySlots:
 db 3, 5, 5 ; Shed Wool, Savage Jaws, Shadow Ambush
