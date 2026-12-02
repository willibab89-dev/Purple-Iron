#!/usr/bin/env python3
"""Check type-held-item multipliers for ordinary and fixed damage."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants, MOVES


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    items = constants(ROOT / 'constants/item_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def word(n, v): game.memory[addr(n):addr(n)+2] = [v >> 8, v & 255]
        def read(n): return int.from_bytes(bytes(game.memory[addr(n):addr(n)+2]), 'big')
        def patch(n):
            bank, a = syms[n]; game.memory[bank, a] = 0xc9
        def call(n):
            bank, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(200):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def held(i, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + 40*i + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        try:
            call('ExtraInitialize'); put('wPartyCount', 2); put('wPlayerMonNumber', 1)
            game.memory[0xfff3] = 0
            for item, type_id in (('CHARCOAL',20), ('MYSTIC_WATER',21), ('MIRACLE_LEAF',22), ('MAGNET',23), ('NEVER_MELT_ICE',25), ('TWISTED_SPOON',24), ('BLACK_BELT',1), ('POISON_BARB',3), ('SOFT_SAND',4), ('HARD_STONE',5), ('SHARP_BEAK',2), ('SILVER_POWDER',7), ('SPELL_TAG',8), ('DRAGON_FANG',26), ('SILK_SCARF',0)):
                held(0, 0); held(1, items[item])
                for move_type, factor in ((type_id, 120), (0 if type_id != 0 else 1, 90), (20 if type_id != 20 else 21, 90)):
                    put('wPlayerMoveType', move_type)
                    for amount in (0, 1, 9, 10, 100, 997):
                        word('wDamage', amount); call('HeldItemApplyTypeDamage')
                        expected = max(1, amount*factor//100) if amount else 0
                        assert read('wDamage') == expected, (version, item, move_type, amount, read('wDamage'), expected)
                # Other party members and enemy attacks cannot use the item.
                put('wPlayerMonNumber', 0); word('wDamage', 100); call('HeldItemApplyTypeDamage'); assert read('wDamage') == 100
                put('wPlayerMonNumber', 1); game.memory[0xfff3] = 1
                word('wDamage', 100); call('HeldItemApplyTypeDamage'); assert read('wDamage') == 100
                game.memory[0xfff3] = 0
            # Exercise the ordinary hook and then its later HP-application
            # hook: the latter must not compound an ordinary move's bonus.
            patch('AbilityDamageBoost'); patch('AbilityFixedDamageModifiers')
            held(1, items['CHARCOAL']); put('wPlayerMonNumber', 1); game.memory[0xfff3] = 0
            put('wPlayerMoveType', 20); put('wPlayerMoveNum', MOVES['TACKLE'])
            put('wUnusedC000', 0); put('wMoveMissed', 0); word('wDamage', 100)
            call('HeldItemDamageBoost'); assert read('wDamage') == 120
            call('HeldItemFixedDamageModifiers'); assert read('wDamage') == 120
            # The separate fixed path must not reapply the bonus to normal hits,
            # and must not affect crash damage on a miss.
            patch('AbilityFixedDamageModifiers')
            held(1, items['CHARCOAL']); put('wPlayerMoveType', 20)
            put('wPlayerMoveNum', MOVES['TACKLE'])
            for fixed, missed, expected in ((0, 0, 100), (16, 0, 120), (16, 1, 100)):
                put('wUnusedC000', fixed); put('wMoveMissed', missed)
                word('wDamage', 100); call('HeldItemFixedDamageModifiers'); assert read('wDamage') == expected
            for move in ('COUNTER', 'BIDE'):
                put('wUnusedC000', 0); put('wMoveMissed', 0); put('wPlayerMoveNum', MOVES[move])
                word('wDamage', 100); call('HeldItemFixedDamageModifiers'); assert read('wDamage') == 120
            # Rubber Boots halve incoming Electric damage, with a minimum of one.
            held(1, items['RUBBER_BOOTS']); put('wPlayerMonNumber', 1)
            for turn, move_type, damage, expected in ((1, 23, 100, 50), (1, 23, 1, 1), (1, 23, 0, 0), (1, 20, 100, 100), (0, 23, 100, 100)):
                game.memory[0xfff3] = turn; put('wEnemyMoveType', move_type); word('wDamage', damage)
                call('HeldItemRubberBoots'); assert read('wDamage') == expected, (turn, move_type, damage, read('wDamage'))
            # No effect if the item belongs to a different party member.
            game.memory[0xfff3] = 1; put('wPlayerMonNumber', 0); word('wDamage', 100)
            call('HeldItemRubberBoots'); assert read('wDamage') == 100
            print(f'{version} {"CGB" if cgb else "DMG"}: fifteen type items, immunities, fixed damage and non-stacking passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
