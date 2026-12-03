#!/usr/bin/env python3
"""Exercise the early lab, grass guard, Pokédex, rival and shop scripts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
from test_move_patch_3 import constants


def validate(version, cgb):
    syms = symbols(ROOT / (version + '.sym'))
    events = constants(ROOT / 'constants/event_constants.asm')
    with TemporaryDirectory() as tmp:
        rom = Path(tmp) / (version + '.gbc'); shutil.copyfile(ROOT / (version + '.gbc'), rom)
        game = PyBoy(str(rom), window='null', sound_emulated=False, cgb=cgb)
        game.set_emulation_speed(0); game.tick(90, False)
        def addr(n): return syms[n][1]
        def put(n, v): game.memory[addr(n)] = v
        def get(n): return game.memory[addr(n)]
        def event(n):
            i = events[n]; return bool(game.memory[addr('wEventFlags') + i // 8] & (1 << (i % 8)))
        def patch(n):
            bank, a = syms[n]; game.memory[bank, a] = 0xc9
        def call(n):
            bank, a = syms[n]; game.memory[0x2000] = game.memory[0xffb8] = bank or 1
            game.memory[0, 0x100:0x108] = [0xf3, 0xcd, a & 255, a >> 8, 0xc3, 4, 1, 0]
            game.memory[0xffff] = game.memory[0xff0f] = 0
            game.register_file.SP = 0xdffe; game.register_file.PC = 0x100
            for _ in range(300):
                game.tick(1, False)
                if game.register_file.PC in (0x104, 0x105, 0x106): return
            raise AssertionError((version, n, hex(game.register_file.PC)))
        try:
            for n in ('PrintText', 'DisplayTextID', 'ShowObject', 'HideObject', 'GetMonName',
                      'SetSpriteFacingDirectionAndDelay', 'Delay3', 'EnableAutoTextBoxDrawing',
                      'PlayMusic', 'UpdateSprites', 'CalcPositionOfPlayerRelativeToNPC',
                      'FindPathToPlayer', 'MoveSprite', 'GetSpritePosition1',
                      'SaveEndBattleTextPointers'):
                patch(n)
            game.memory[addr('wEventFlags'):addr('wEventFlags')+320] = [0]*320
            put('wYCoord', 1); put('wPalletTownCurScript', 0)
            call('PalletTownScript0')
            assert get('wPalletTownCurScript') == 1 and get('wSimulatedJoypadStatesIndex') == 1
            put('wSimulatedJoypadStatesIndex', 0); call('PalletTownScript1')
            assert get('wPalletTownCurScript') == 0
            call('OaksLabScript0')
            assert get('wOaksLabCurScript') == 5
            assert event('EVENT_FOLLOWED_OAK_INTO_LAB') and event('EVENT_FOLLOWED_OAK_INTO_LAB_2')
            # Walking north into the lab must not trigger the exit warning.
            put('wYCoord', 6); put('wOaksLabCurScript', 6)
            game.memory[addr('wSpriteStateData1') + 9] = 4  # facing up
            call('OaksLabScript6'); assert get('wOaksLabCurScript') == 6
            game.memory[addr('wSpriteStateData1') + 9] = 0  # facing down
            call('OaksLabScript6'); assert get('wOaksLabCurScript') == 7
            put('wd730', 0); put('wRivalStarterBallSpriteIndex', 2); put('wRivalStarterTemp', 177)
            call('OaksLabScript9')
            assert event('EVENT_GOT_STARTER') and event('EVENT_GOT_POKEDEX') and event('EVENT_OAK_GOT_PARCEL')
            assert event('EVENT_1ST_ROUTE22_RIVAL_BATTLE') and event('EVENT_ROUTE22_RIVAL_WANTS_BATTLE')
            assert not event('EVENT_GOT_OAKS_PARCEL') and get('wOaksLabCurScript') == 10
            put('wYCoord', 6); call('OaksLabScript10')
            assert get('wOaksLabCurScript') == 11
            put('wd730', 0); call('OaksLabScript11')
            assert get('wOaksLabCurScript') == 12 and get('wCurOpponent') != 0
            put('wPalletTownCurScript', 0); put('wYCoord', 1); call('PalletTownScript0')
            assert get('wPalletTownCurScript') == 5
            for name in ('EVENT_GOT_TOWN_MAP', 'EVENT_ENTERED_BLUES_HOUSE', 'EVENT_GOT_POKEBALLS_FROM_OAK'):
                i = events[name]; game.memory[addr('wEventFlags') + i // 8] |= 1 << (i % 8)
            call('PalletTownScript5'); assert event('EVENT_DAISY_WALKING')
            call('PalletTownScript5'); assert event('EVENT_PALLET_AFTER_GETTING_POKEBALLS_2')
            call('ViridianMartScript')
            pointer = game.memory[addr('wMapTextPtr')] | game.memory[addr('wMapTextPtr')+1] << 8
            assert pointer == addr('ViridianMartTextPointers') + 10
            print(f'{version} {"CGB" if cgb else "DMG"}: opening scripts passed')
        finally:
            game.stop(save=False)

if __name__ == '__main__':
    for version in ('pokered', 'pokeblue'):
        for cgb in (False, True): validate(version, cgb)
