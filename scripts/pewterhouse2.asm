PewterHouse2Script:
	call EnableAutoTextBoxDrawing
	ld hl, PewterHouse2TrainerHeader
	ld de, PewterHouse2ScriptPointers
	ld a, [wPewterHouse2CurScript]
	call ExecuteCurMapScriptInTable
	ld [wPewterHouse2CurScript], a
	ret

PewterHouse2ScriptPointers:
	dw CheckFightingMapTrainers
	dw DisplayEnemyTrainerTextAndStartBattle
	dw EndTrainerBattle

PewterHouse2TextPointers:
	dw PewterHouse2Text1
	dw PewterHouse2Text2
	dw PewterHouse2Text3

PewterHouse2TrainerHeader:
	dbEventFlagBit EVENT_DEFEATED_PEWTER_COLLECTOR ; object 3
	db 0
	dwEventFlagAddress EVENT_DEFEATED_PEWTER_COLLECTOR
	dw PewterHouse2BattleText
	dw PewterHouse2AfterText
	dw PewterHouse2EndText
	dw PewterHouse2EndText
	db $ff

PewterHouse2Text3:
	TX_ASM
	callab IndoorNerdEarlyConversation
	jr nc, .done
	ld hl, PewterHouse2TrainerHeader
	call TalkToTrainer
.done
	jp TextScriptEnd

PewterHouse2BattleText:
	text "Show me what you"
	line "learned!"
	done
PewterHouse2EndText:
	text "Impressive!"
	done
PewterHouse2AfterText:
	text "Keep exploring!"
	done

PewterHouse2Text1:
	TX_FAR _PewterHouse2Text1
	db "@"

PewterHouse2Text2:
	TX_FAR _PewterHouse2Text2
	db "@"
