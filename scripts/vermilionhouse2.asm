VermilionHouse2Script:
	call EnableAutoTextBoxDrawing
	ld hl, VermilionHouse2TrainerHeader0
	ld de, VermilionHouse2ScriptPointers
	ld a, [wVermilionHouse2CurScript]
	call ExecuteCurMapScriptInTable
	ld [wVermilionHouse2CurScript], a
	ret

VermilionHouse2ScriptPointers:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw VermilionHouse2EndTrainerBattle

; The two trainers use different event-flag bytes, so restore the selected
; header before the common battle-completion handler reads its flag address.
VermilionHouse2EndTrainerBattle:
	ld a, [wTrainerHeaderFlagBit]
	cp 3
	jr nz, .first
	ld hl, VermilionHouse2TrainerHeader1
	call StoreTrainerHeaderPointer
.first
	jp EndTrainerBattle

VermilionHouse2TextPointers:
	dw VermilionHouse2Text1
	dw VermilionHouse2Text2
	dw VermilionHouse2Text3

VermilionHouse2TrainerHeader0:
	dbEventFlagBit EVENT_DEFEATED_HOUSE_SOLDIER ; object 2
	db 0
	dwEventFlagAddress EVENT_DEFEATED_HOUSE_SOLDIER
	dw VermilionHouse2BattleText
	dw VermilionHouse2AfterText
	dw VermilionHouse2EndText
	dw VermilionHouse2EndText

VermilionHouse2TrainerHeader1:
	dbEventFlagBit EVENT_DEFEATED_VERMILION_COLLECTOR ; object 3
	db 0
	dwEventFlagAddress EVENT_DEFEATED_VERMILION_COLLECTOR
	dw VermilionHouse2NerdBattleText
	dw VermilionHouse2AfterText
	dw VermilionHouse2EndText
	dw VermilionHouse2EndText
	db $ff

VermilionHouse2Text2:
	TX_ASM
	callab IndoorSoldierConversation
	jr nc, .done
	ld hl, VermilionHouse2TrainerHeader0
	call TalkToTrainer
.done
	jp TextScriptEnd

VermilionHouse2Text3:
	TX_ASM
	callab IndoorNerdLateConversation
	jr nc, .done
	ld hl, VermilionHouse2TrainerHeader1
	call TalkToTrainer
.done
	jp TextScriptEnd

VermilionHouse2BattleText:
	text "Defend yourself!"
	done
VermilionHouse2NerdBattleText:
	text "Let's compare"
	line "our discoveries!"
	done
VermilionHouse2EndText:
	text "Well fought!"
	done
VermilionHouse2AfterText:
	text "See you around!"
	done

VermilionHouse2Text1:
	TX_ASM
	ld a, [wd728]
	bit 3, a
	jr nz, .asm_03ef5
	ld hl, VermilionHouse2Text_560b1
	call PrintText
	call YesNoChoice
	ld a, [wCurrentMenuItem]
	and a
	jr nz, .asm_eb1b7
	lb bc, OLD_ROD, 1
	call GiveItem
	jr nc, .BagFull
	ld hl, wd728
	set 3, [hl]
	ld hl, VermilionHouse2Text_560b6
	jr .asm_5dd95
.BagFull
	ld hl, VermilionHouse2Text_560ca
	jr .asm_5dd95
.asm_eb1b7
	ld hl, VermilionHouse2Text_560c0
	jr .asm_5dd95
.asm_03ef5
	ld hl, VermilionHouse2Text_560c5
.asm_5dd95
	call PrintText
	jp TextScriptEnd

VermilionHouse2Text_560b1:
	TX_FAR _VermilionHouse2Text_560b1
	db "@"

VermilionHouse2Text_560b6:
	TX_FAR _VermilionHouse2Text_560b6
	TX_SFX_ITEM_1
	TX_FAR _VermilionHouse2Text_560bb
	db "@"

VermilionHouse2Text_560c0:
	TX_FAR _VermilionHouse2Text_560c0
	db "@"

VermilionHouse2Text_560c5:
	TX_FAR _VermilionHouse2Text_560c5
	db "@"

VermilionHouse2Text_560ca:
	TX_FAR _VermilionHouse2Text_560ca
	db "@"
