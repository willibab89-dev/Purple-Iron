#!/usr/bin/env python3
"""Verify every ability description remains inside the visible ability panel."""
from pyboy import PyBoy
from test_unique_species import ROOT, symbols
import re

# These entries have easy-to-miss conditions or share names with abilities
# that work differently. Check what is actually drawn, not just source text.
IMPORTANT_LINES = {
    29: {1: 'Contact hit', 2: 'taken: 25 pct'},
    61: {1: 'Physical hits:', 2: '25 pct poison'},
    112: {1: 'Psychic hits:', 2: '20 pct chance to'},
    139: {2: 'x1.2 if foe', 4: 'user Attack.'},
    212: {1: 'When knocked out', 3: 'foe loses 1/5 of'},
    326: {1: 'Entry: Attack up', 2: '1 if foe Defense'},
    364: {1: 'Damaging Normal', 3: 'attack damage', 4: 'x1.3. Does not'},
    366: {2: 'gain priority 1'},
    388: {2: 'many defensive'},
}

def encode_line(line):
    chars = {' ': 0x7f, ':': 0x9c, ';': 0x9d, '.': 0xe8, ',': 0xf4, '/': 0xf3, '-': 0xe3, "'": 0xe0, '!': 0xe7, '?': 0xe6}
    chars.update({chr(ord('A') + i): 0x80 + i for i in range(26)})
    chars.update({chr(ord('a') + i): 0xa0 + i for i in range(26)})
    chars.update({str(i): 0xf6 + i for i in range(10)})
    ligatures = {"'d": 0xbb, "'l": 0xbc, "'s": 0xbd, "'t": 0xbe, "'v": 0xbf, "'r": 0xe4, "'m": 0xe5}
    result = []
    while line:
        if line[:2] in ligatures:
            result.append(ligatures[line[:2]])
            line = line[2:]
        else:
            result.append(chars[line[0]])
            line = line[1:]
    return bytes(result)

def expected_descriptions():
    main = (ROOT / 'engine/battle/ability_text.asm').read_text()
    extra = (ROOT / 'engine/battle/ability_extra_text.asm').read_text()
    def pointers(section):
        return re.findall(r'Ability(?:Text\d+|None|PoisonLeaf|Chlorophyll|Overgrowth|PhotosynthesisText|VineGuard|Blaze|Combustion|Wildfire|HotTemper|Confident)', section)
    normal = pointers(main.split('AbilityTextPointers:', 1)[1].split('AbilityNone:', 1)[0])
    expanded = pointers(extra.split('AbilityExtraTextPointers:', 1)[1].split('AbilityExtraNone:', 1)[0])
    assert len(normal) == 280 and len(expanded) == 109
    definitions = {
        label: [part.removesuffix('@') for part in re.findall(r'"([^"]*)"', line)]
        for label, line in re.findall(r'(?m)^(Ability\w+):\n\s*db ([^\n]+)', main + '\n' + extra)
    }
    return {i: definitions[label] for i, label in enumerate(normal + expanded) if i <= 251 or i >= 256}

def validate(version):
    syms=symbols(ROOT/(version+'.sym'))
    game=PyBoy(str(ROOT/(version+'.gbc')),window='null',sound_emulated=False)
    game.set_emulation_speed(0);game.tick(90,False)
    def addr(name):return syms[name][1]
    def call(name,a):
        bank,target=syms[name];game.memory[0x2000]=game.memory[0xffb8]=bank or 1
        game.memory[0,0x100:0x108]=[0xf3,0xcd,target&255,target>>8,0xc3,4,1,0]
        game.memory[0xffff]=game.memory[0xff0f]=0;game.register_file.SP=0xdffe;game.register_file.PC=0x100;game.register_file.A=a
        for _ in range(150):
            game.tick(1,False)
            if game.register_file.PC in (0x104,0x105,0x106):return
        raise AssertionError((version,name,hex(game.register_file.PC)))
    try:
        game.memory[0xff40]=0 # no presentation delays while exercising text placement
        start=addr('wTileMap'); flag=0xfff6
        descriptions = expected_descriptions()
        for ability in list(range(1,252))+list(range(256,389)):
            game.memory[start:start+20*18]=[0x7f]*(20*18)
            for y in range(18):
                for x in (0,1,18,19):game.memory[start+y*20+x]=0x60
            for x in range(20):game.memory[start+14*20+x]=0x61
            game.memory[flag]=0x81
            game.memory[addr('wAbilityResolvedExtended')]=ability-255 if ability>=256 else 0
            call('AbilityDrawDescription',255 if ability>=256 else ability)
            assert game.memory[flag]==0x81,(version,ability,'text flags restored')
            for row, line in enumerate(descriptions[ability]):
                encoded = encode_line(line)
                left = start + (4 + row) * 20 + 2
                assert bytes(game.memory[left:left+len(encoded)]) == encoded, (version, ability, row, line)
            for row, expected in IMPORTANT_LINES.get(ability, {}).items():
                left = start + (4 + row) * 20 + 2
                assert bytes(game.memory[left:left+len(expected)]) == encode_line(expected), (version, ability, row, expected)
            for y in list(range(14))+list(range(15,18)):
                for x in (0,1,18,19):assert game.memory[start+y*20+x]==0x60,(version,ability,'side border',x,y)
            assert bytes(game.memory[start+14*20:start+15*20])==bytes([0x61]*20),(version,ability,'help area')
            for y in range(4,14):
                assert all(tile not in (0x25,0x2b,0x3e) for tile in game.memory[start+y*20+2:start+y*20+18]),(version,ability,'unsupported glyph',y)
        print(f'{version}: all 384 ability descriptions fit the panel and restore text flags')
    finally:game.stop(save=False)

if __name__=='__main__':
    for version in ('pokered','pokeblue'):validate(version)
