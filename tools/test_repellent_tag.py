#!/usr/bin/env python3
"""Exercise Repellent Tag against the real wild-encounter thresholds."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    items = constants(ROOT / 'constants/item_constants.asm')
    mons = constants(ROOT / 'constants/pokemon_constants.asm')
    maps = re.findall(r'^\s*mapconst\s+(\w+),', (ROOT / 'constants/map_constants.asm').read_text(), re.M)
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def call(n):
            bank, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(100):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        def patch(n, code):
            bank, a = syms[n]; game.memory[bank, a:a+len(code)] = code
        def held(i, item):
            game.memory[0] = 10; game.memory[0x4000] = 4
            game.memory[addr('sExtraParty') + i * 40 + 31] = item
            game.memory[0x4000] = 0; game.memory[0] = 0
        def encounter(roll):
            game.memory[0xffd3] = roll; game.memory[0xffd4] = 0
            call('TryDoWildEncounter')
            return bool(game.register_file.F & 128)
        try:
            call('ExtraInitialize')
            for n in ('wNPCMovementScriptPointerTableNum', 'wd736', 'wRepelRemainingSteps', 'wFontLoaded'):
                put(n, 0)
            patch('IsPlayerStandingOnDoorTileOrWarpTile', [0xaf, 0xc9])
            patch('IsPlayerJustOutsideMap', [0x3e, 1, 0xa7, 0xc9])
            for n in ('DisallowMew', 'GetRandMonSafari', 'TryUniqueWildEncounter', 'ShinyAttractFunction'):
                patch(n, [0xc9])
            put('wPartyCount', 2); put('wCurMap', maps.index('ROUTE_1'))
            put('wGrassTile', 1); put('wGrassRate', 100); put('wWaterRate', 80)
            game.memory[addr('wGrassMons'):addr('wGrassMons') + 20] = [10, mons['PIDGEY']] * 10
            game.memory[addr('wWaterMons'):addr('wWaterMons') + 20] = [10, mons['GOLDEEN']] * 10
            tile = addr('wTileMap') + 9 * 20 + 9
            game.memory[tile] = 1
            held(0, 0); held(1, 0)
            assert sum(encounter(i) for i in range(256)) == 100
            held(1, items['REPELLENT_TAG'])
            assert sum(encounter(i) for i in range(256)) == 50
            held(0, items['REPELLENT_TAG'])
            assert sum(encounter(i) for i in range(256)) == 50  # no stacking
            put('wGrassRate', 25); assert sum(encounter(i) for i in range(256)) == 12
            put('wGrassRate', 100)
            game.memory[tile] = 0x14
            assert sum(encounter(i) for i in range(256)) == 40
            # Caves use the grass rate even without a grass tile.
            game.memory[tile] = 0; put('wCurMap', maps.index('MT_MOON_1')); put('wCurMapTileset', 0)
            assert sum(encounter(i) for i in range(256)) == 50
            # An item in the sixth slot works, but an unused slot cannot leak.
            put('wCurMap', maps.index('ROUTE_1')); game.memory[tile] = 1
            held(0, 0); held(1, 0); held(5, items['REPELLENT_TAG'])
            put('wPartyCount', 6); assert sum(encounter(i) for i in range(256)) == 50
            put('wPartyCount', 5); assert sum(encounter(i) for i in range(256)) == 100
            # Whistles add 50% to the rate, saturating at 255. Multiple
            # whistles do not stack, and both items multiply in that order.
            held(0, 0); held(1, items['HUNTER_WHISTLE']); held(5, 0)
            put('wPartyCount', 2); put('wGrassRate', 100)
            assert sum(encounter(i) for i in range(256)) == 150
            game.memory[tile] = 0; put('wCurMap', maps.index('MT_MOON_1')); put('wCurMapTileset', 0)
            assert sum(encounter(i) for i in range(256)) == 150
            game.memory[tile] = 1; put('wCurMap', maps.index('ROUTE_1'))
            held(0, items['HUNTER_WHISTLE'])
            assert sum(encounter(i) for i in range(256)) == 150
            put('wGrassRate', 25); assert sum(encounter(i) for i in range(256)) == 37
            put('wGrassRate', 200); assert sum(encounter(i) for i in range(256)) == 255
            put('wGrassRate', 100); held(0, items['REPELLENT_TAG'])
            assert sum(encounter(i) for i in range(256)) == 75
            put('wGrassRate', 25); assert sum(encounter(i) for i in range(256)) == 18
            put('wGrassRate', 100)
            game.memory[tile] = 0x14
            assert sum(encounter(i) for i in range(256)) == 60
            # A whistle in the last active slot works; stale slots do not.
            game.memory[tile] = 1; held(0, 0); held(1, 0); held(5, items['HUNTER_WHISTLE'])
            put('wPartyCount', 6); assert sum(encounter(i) for i in range(256)) == 150
            put('wPartyCount', 5); assert sum(encounter(i) for i in range(256)) == 100
            held(5, 0)
            put('wPartyCount', 2); held(1, items['REPELLENT_TAG'])
            # Normal Repel still filters low-level encounters after the roll.
            game.memory[tile] = 1; put('wPartyMon1Level', 50); put('wRepelRemainingSteps', 2)
            assert not encounter(0)
            assert game.memory[addr('wRepelRemainingSteps')] == 1
            held(1, items['HUNTER_WHISTLE']); put('wRepelRemainingSteps', 2)
            assert not encounter(0) and game.memory[addr('wRepelRemainingSteps')] == 1
            print(f'{version} {"CGB" if cgb else "DMG"}: encounter items, combinations, rate caps and Repel passed')
        finally: game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
