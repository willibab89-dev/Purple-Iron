#!/usr/bin/env python3
"""Check Lucky Egg and Amulet Coin math and real reward hooks."""
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants
from test_move_patch_1 import CHARMAP


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    items = constants(ROOT / 'constants/item_constants.asm')
    species = constants(ROOT / 'constants/pokemon_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc')
        shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def patch(n, code):
            bank, a = syms[n]; game.memory[bank, a:a+len(code)] = code
        def call(n):
            bank, a = syms[n]
            game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(600):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def held(index, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + index * 40 + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        def amount(value):
            game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3] = bytes.fromhex(f'{value:06d}')
        def get_amount():
            return int(bytes(game.memory[addr('wAmountMoneyWon'):addr('wAmountMoneyWon')+3]).hex())
        try:
            # Verify both IDs are wired into the actual item handler and the
            # Game Corner prize-room vendor, with usable buy/sell prices.
            image = rom.read_bytes()
            def rom_bytes(label, count, offset=0):
                bank, a = syms[label]
                location = bank * 0x4000 + a - 0x4000 if bank else a
                return image[location+offset:location+offset+count]
            expected_shop = bytes([254, 12, items['LUCKY_EGG'], items['AMULET_COIN'], items['LEFTOVERS'], items['MEDIC_BADGE'], items['REPELLENT_TAG'], items['HUNTER_WHISTLE'], items['GRAVITY_CHARM'], items['CHARCOAL'], items['MYSTIC_WATER'], items['MIRACLE_LEAF'], items['MAGNET'], items['NEVER_MELT_ICE'], 255])
            assert rom_bytes('CeladonPrizeRoomText2', len(expected_shop)) == expected_shop
            new_shop = bytes([254, 11, items['TWISTED_SPOON'], items['BLACK_BELT'], items['POISON_BARB'], items['SOFT_SAND'], items['HARD_STONE'], items['SHARP_BEAK'], items['SILVER_POWDER'], items['SPELL_TAG'], items['DRAGON_FANG'], items['SILK_SCARF'], items['WILD_CHARM'], 255])
            assert rom_bytes('CeladonPrizeRoomText1', len(new_shop)) == new_shop
            assert rom_bytes('PokemonTower1Text5', 4) == bytes([254, 1, items['DREAM_DUST'], 255])
            berry_shop = bytes([254, 13, items['ORAN_BERRY'], items['LUM_BERRY'], items['POWER_SEED'], items['MYSTIC_SEED'], items['SWIFT_SEED'], items['RUBBER_BOOTS'], items['SAFETY_HELM'], items['MIRACLE_SEED'], items['GENTLE_GLOVE'], items['REGEN_STONE'], items['LUCKY_RIBBON'], items['TRAINING_WEIGHT'], items['NATURE_STONE'], 255])
            assert rom_bytes('ViridianForestText8', len(berry_shop)) == berry_shop
            item_handler = syms['ItemUseHeldItem'][1].to_bytes(2, 'little')
            for item, price in (('LUCKY_EGG', 15000), ('AMULET_COIN', 12000), ('DREAM_DUST', 8000), ('MEDIC_BADGE', 12000), ('REPELLENT_TAG', 10000), ('HUNTER_WHISTLE', 10000), ('GRAVITY_CHARM', 10000), ('CHARCOAL', 5000), ('MYSTIC_WATER', 5000), ('MIRACLE_LEAF', 5000), ('MAGNET', 5000), ('NEVER_MELT_ICE', 5000), ('TWISTED_SPOON', 5000), ('BLACK_BELT', 5000), ('POISON_BARB', 5000), ('SOFT_SAND', 5000), ('HARD_STONE', 5000), ('SHARP_BEAK', 5000), ('SILVER_POWDER', 5000), ('SPELL_TAG', 5000), ('DRAGON_FANG', 5000), ('SILK_SCARF', 5000), ('ORAN_BERRY', 1000), ('LUM_BERRY', 1500), ('POWER_SEED', 2000), ('MYSTIC_SEED', 2000), ('SWIFT_SEED', 2000), ('RUBBER_BOOTS', 7000), ('SAFETY_HELM', 7000), ('MIRACLE_SEED', 10000), ('GENTLE_GLOVE', 10000), ('WILD_CHARM', 12000), ('REGEN_STONE', 10000), ('LUCKY_RIBBON', 12000), ('TRAINING_WEIGHT', 12000), ('NATURE_STONE', 12000)):
                assert rom_bytes('ItemUsePtrTable', 2, 2 * (items[item] - 1)) == item_handler
                assert rom_bytes('ItemPrices', 3, 3 * (items[item] - 1)) == bytes.fromhex(f'{price:06d}')
                put('wd11e', items[item]); put('wNameListType', 2)
                call('GetItemName')
                name = ({'HUNTER_WHISTLE': 'HUNTER WHISTL', 'NEVER_MELT_ICE': 'NEVERMELT ICE', 'TRAINING_WEIGHT': 'TRAINING WGHT'}.get(item, item.replace('_', ' '))) + '@'
                assert bytes(game.memory[addr('wcd6d'):addr('wcd6d')+len(name)]) == bytes(CHARMAP[c] for c in name)
                put('wcf91', items[item]); put('wListMenuID', 0)
                game.memory[addr('wItemPrices'):addr('wItemPrices')+2] = [addr('ItemPrices') & 255, addr('ItemPrices') >> 8]
                call('GetItemPrice')
                assert bytes(game.memory[0xff8b:0xff8e]) == bytes.fromhex(f'{price:06d}')
            # The item name must fit before the Bag's right-hand border.
            bag = addr('wNumBagItems')
            game.memory[bag:bag+4] = [1, items['HUNTER_WHISTLE'], 1, 255]
            game.memory[addr('wListPointer'):addr('wListPointer')+2] = [bag & 255, bag >> 8]
            put('wListMenuID', 3); put('wListScrollOffset', 0); put('wPrintItemPrices', 0)
            tilemap = addr('wTileMap'); right_border = tilemap + 4 * 20 + 19
            game.memory[right_border] = 0x7d
            call('PrintListMenuEntries')
            name = 'HUNTER WHISTL'
            assert bytes(game.memory[tilemap + 4*20 + 6:tilemap + 4*20 + 6 + len(name)]) == bytes(CHARMAP[c] for c in name)
            assert game.memory[right_border] == 0x7d, (version, 'item name overwrote menu border')
            for item in ('TWISTED_SPOON', 'BLACK_BELT', 'POISON_BARB', 'SOFT_SAND', 'HARD_STONE', 'SHARP_BEAK', 'SILVER_POWDER', 'SPELL_TAG', 'DRAGON_FANG', 'SILK_SCARF'):
                game.memory[bag + 1] = items[item]; game.memory[right_border] = 0x7d
                call('PrintListMenuEntries')
                name = item.replace('_', ' ')
                assert bytes(game.memory[tilemap + 4*20 + 6:tilemap + 4*20 + 6 + len(name)]) == bytes(CHARMAP[c] for c in name)
                assert game.memory[right_border] == 0x7d, (version, item, 'menu border')
            call('ExtraInitialize')
            put('wPartyCount', 2); put('wWhichPokemon', 0)
            held(0, items['LUCKY_EGG']); held(1, 0)
            for value in (0, 1, 4, 5, 99, 100, 255, 256, 54612, 60000, 65535):
                game.memory[0xff97:0xff99] = [value >> 8, value & 255]
                call('HeldItemBoostExperience')
                actual = game.memory[0xff97] * 256 + game.memory[0xff98]
                assert actual == min(65535, value + value // 5), (version, value, actual)
            put('wWhichPokemon', 1)
            game.memory[0xff97:0xff99] = [0, 100]; call('HeldItemBoostExperience')
            assert game.memory[0xff98] == 100
            # Use actual trainer payout hook, including the Greedy wrapper.
            call('AbilityResetBattle'); put('wIsInBattle', 2); put('wLinkState', 0); put('wd72d', 0)
            held(0, 0); held(1, items['AMULET_COIN'])
            scratch = addr('wMoveBuffer') + 44
            game.memory[scratch:scratch+3] = [0x91, 0x23, 0x57]
            for value in (0, 1, 3, 4, 5, 9, 10, 99, 100, 999, 1234, 99999, 799999, 999999):
                amount(value); call('PrintEndBattleText')
                assert get_amount() == min(999999, value + value // 4), (version, value, get_amount())
                assert bytes(game.memory[scratch:scratch+3]) == bytes([0x91, 0x23, 0x57])
            held(0, items['AMULET_COIN']); amount(1000); call('PrintEndBattleText')
            assert get_amount() == 1250
            for battle, link in ((1, 0), (2, 4)):
                put('wIsInBattle', battle); put('wLinkState', link)
                amount(1000); call('HeldItemBoostPrize'); assert get_amount() == 1000
            # A Greedy Meowth that participated doubles first, then Coin adds 25%.
            put('wIsInBattle', 2); put('wLinkState', 0)
            put('wPartyMon1Species', species['MEOWTH'])
            put('wPartyMon1Type1', 2 << 5); put('wPartyMon1Type2', 192)
            put('wAbilityFlags', 64); amount(1234); call('PrintEndBattleText')
            assert get_amount() == 3085, ('greedy + coin', get_amount())
            # The real experience routine grants the bonus to the holder only,
            # after shared EXP, traded-Pokemon and trainer multipliers.
            for name in ('PrintText', 'AnimateEXPBar', 'CustomPrintStatName', 'DrawHUDsAndHPBars'):
                patch(name, [0xc9])
            put('wPartyCount', 0); put('wMonDataLocation', 0x80)
            put('wIsInBattle', 0); put('wCurEnemyLVL', 20)
            for _ in range(2):
                put('wcf91', species['MAGIKARP']); call('AddPartyMon')
            for i in (1, 2):
                put(f'wPartyMon{i}Type1', 2 << 5)
                put(f'wPartyMon{i}Type2', 192)
                game.memory[addr(f'wPartyMon{i}OTID'):addr(f'wPartyMon{i}OTID')+2] = [4, 210]
            game.memory[addr('wPlayerID'):addr('wPlayerID')+2] = [4, 210]
            held(0, items['LUCKY_EGG']); held(1, 0)
            put('wIsInBattle', 1); put('wLinkState', 0); put('wPartyGainExpFlags', 3)
            put('wPartyFoughtCurrentEnemyFlags', 3); put('wPlayerMonNumber', 0)
            put('wBoostExpByExpAll', 0); put('wEnemyMonLevel', 10); put('wEnemyMonBaseExp', 70)
            def exp(i): return int.from_bytes(bytes(game.memory[addr(f'wPartyMon{i}Exp'):addr(f'wPartyMon{i}Exp')+3]), 'big')
            before = [exp(i) for i in (1, 2)]
            call('GainExperience')
            assert [exp(i) - before[i-1] for i in (1, 2)] == [60, 50], (version, before, exp(1), exp(2))
            for traded, expected in ((False, [90, 75]), (True, [134, 75])):
                put('wIsInBattle', 2); put('wEnemyMonBaseExp', 70)
                put('wPartyGainExpFlags', 3); put('wPartyFoughtCurrentEnemyFlags', 3)
                game.memory[addr('wPartyMon1OTID'):addr('wPartyMon1OTID')+2] = [16, 225] if traded else [4, 210]
                before = [exp(i) for i in (1, 2)]
                call('GainExperience')
                assert [exp(i) - before[i-1] for i in (1, 2)] == expected, (version, traded, expected, exp(1), exp(2), before)
            # Training Weight boosts each awarded Stat EXP value, including
            # values over 255, without affecting the other party member.
            put('wIsInBattle', 1); put('wEnemyMonLevel', 10); put('wEnemyMonBaseExp', 70)
            put('wPartyGainExpFlags', 3); put('wPartyFoughtCurrentEnemyFlags', 3)
            held(0, items['TRAINING_WEIGHT']); held(1, 0)
            # Two participants split each listed yield in half.
            raw = [80, 200, 240, 250, 254]
            game.memory[addr('wEnemyMonBaseStats'):addr('wEnemyMonBaseStats')+5] = raw
            for mon in (1, 2):
                game.memory[addr(f'wPartyMon{mon}HPExp'):addr(f'wPartyMon{mon}HPExp')+10] = [0]*10
            call('GainExperience')
            def statexp(mon):
                p = addr(f'wPartyMon{mon}HPExp'); v = bytes(game.memory[p:p+10])
                return [int.from_bytes(v[i:i+2], 'big') for i in range(0, 10, 2)]
            divided = [v//2 for v in raw]
            assert statexp(1) == [v + v//4 for v in divided], (version, statexp(1), divided)
            assert statexp(2) == divided, (version, statexp(2), divided)
            # A yield of 255 produces 318, and saturates at 65535.
            put('wPartyGainExpFlags', 1); put('wPartyFoughtCurrentEnemyFlags', 1)
            put('wEnemyMonLevel', 10); put('wEnemyMonBaseExp', 1)
            game.memory[addr('wEnemyMonBaseStats'):addr('wEnemyMonBaseStats')+5] = [255]*5
            game.memory[addr('wPartyMon1HPExp'):addr('wPartyMon1HPExp')+10] = [0]*10
            call('GainExperience'); assert statexp(1) == [318]*5, statexp(1)
            game.memory[addr('wEnemyMonBaseStats'):addr('wEnemyMonBaseStats')+5] = [255]*5
            put('wPartyGainExpFlags', 1); put('wPartyFoughtCurrentEnemyFlags', 1)
            game.memory[addr('wPartyMon1HPExp'):addr('wPartyMon1HPExp')+10] = [0xff,0xf0]*5
            call('GainExperience'); assert statexp(1) == [65535]*5
            # Catch-rate bonus is per throw, capped, and never changes the original.
            put('wPartyCount', 2); put('wPlayerMonNumber', 0); put('wBattleType', 0)
            held(0, items['LUCKY_RIBBON']); held(1, 0)
            for base in (0, 1, 3, 4, 45, 200, 204, 205, 255):
                put('wEnemyMonActualCatchRate', base); call('HeldItemPrepareCatchRate')
                expected = min(255, base + max(1, base//4)) if base else 0
                assert game.memory[addr('wCatchEffectiveRate')] == expected
                call('HeldItemPrepareCatchRate')
                assert game.memory[addr('wCatchEffectiveRate')] == expected and game.memory[addr('wEnemyMonActualCatchRate')] == base
            held(0, 0); held(1, items['LUCKY_RIBBON']); put('wEnemyMonActualCatchRate', 45)
            call('HeldItemPrepareCatchRate'); assert game.memory[addr('wCatchEffectiveRate')] == 45
            put('wBattleType', 2); call('HeldItemPrepareCatchRate')
            assert game.memory[addr('wCatchEffectiveRate')] == 56
            # Drive the real ball calculation with deterministic random rolls.
            for name in ('RunDefaultPaletteCommand', 'LoadScreenTilesFromBuffer1', 'PrintText'):
                patch(name, [0xc9])
            patch('IsGhostBattle', [0x3e, 1, 0xb7, 0xc9]); patch('Random', [0x3e, 50, 0xc9])
            result = []
            for label, outcome in (('ItemUseBall.captured', 0x11), ('ItemUseBall.setAnimData', 0x22)):
                patch(label, [0xc9])
                bank, address = syms[label]
                game.hook_register(bank, address, lambda value: result.append(value), outcome)
            put('wIsInBattle', 1); put('wBattleType', 0); put('wPlayerMonNumber', 0)
            put('wcf91', items['POKE_BALL']); put('wCurMap', 0); put('wEnemyMonStatus', 0)
            game.memory[addr('wEnemyMonHP'):addr('wEnemyMonHP')+2] = [0, 1]
            game.memory[addr('wEnemyMonMaxHP'):addr('wEnemyMonMaxHP')+2] = [0, 100]
            for item, expected in ((0, 0x22), (items['LUCKY_RIBBON'], 0x11)):
                held(0, item); put('wEnemyMonActualCatchRate', 45); result.clear(); call('ItemUseBall')
                assert result == [expected], (version, item, result)
            print(f'{version} {"CGB" if cgb else "DMG"}: Lucky Egg and Amulet Coin reward math passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
