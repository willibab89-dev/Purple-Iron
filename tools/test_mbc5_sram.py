#!/usr/bin/env python3
"""Exercise MBC5's sixteen RAM banks and battery-backed persistence in PyBoy."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[1]


def check_reserved_layout(name):
    symbols = {}
    for line in (ROOT / name.replace('.gbc', '.sym')).read_text().splitlines():
        fields = line.split()
        if len(fields) == 2 and ':' in fields[0]:
            bank, address = fields[0].split(':')
            symbols[fields[1]] = (int(bank, 16), int(address, 16))
    expected = {
        'sExtraParty': (4, 0xa000),
        'sExtraActiveBox': (4, 0xa000 + 6 * 40),
        'sExtraDayCare': (4, 0xa000 + 26 * 40),
        'sExtraActiveChecksum': (4, 0xa000 + 27 * 40),
        'sExtraBoxes1': (5, 0xa000),
        'sExtraBoxes2': (6, 0xa000),
        'sSavedExtraParty': (7, 0xa000),
        'sSavedExtraActiveBox': (7, 0xa000 + 6 * 40),
        'sSavedExtraDayCare': (7, 0xa000 + 26 * 40),
        'sSavedExtraActiveChecksum': (7, 0xa000 + 27 * 40),
        'sSavedExtraBoxChecksums': (7, 0xa001 + 27 * 40),
        'sSavedExtraBoxes1': (8, 0xa000),
        'sSavedExtraBoxes2': (9, 0xa000),
    }
    for label, location in expected.items():
        assert symbols[label] == location, (name, label, symbols[label], location)
    assert 6 * 20 * 40 <= 0x2000


def exercise(name):
    check_reserved_layout(name)
    with TemporaryDirectory() as directory:
        rom = Path(directory) / name
        shutil.copyfile(ROOT / name, rom)
        image = rom.read_bytes()
        assert image[0x147] == 0x1b  # MBC5+RAM+BATTERY, no rumble
        assert image[0x149] == 0x04  # sixteen 8 KiB SRAM banks
        emulator = PyBoy(str(rom), window='null', sound_emulated=False)
        try:
            emulator.memory[0] = 0x0a
            for bank in range(16):
                emulator.memory[0x4000] = bank
                for offset in (0, 0x123, 0x1fff):
                    emulator.memory[0xa000 + offset] = (bank * 13 + offset) & 0xff
            for bank in range(16):
                emulator.memory[0x4000] = bank
                for offset in (0, 0x123, 0x1fff):
                    assert emulator.memory[0xa000 + offset] == (bank * 13 + offset) & 0xff
        finally:
            emulator.stop(save=True)
        save = Path(str(rom) + '.ram')
        assert save.stat().st_size == 128 * 1024
        emulator = PyBoy(str(rom), window='null', sound_emulated=False)
        try:
            emulator.memory[0] = 0x0a
            for bank in range(16):
                emulator.memory[0x4000] = bank
                for offset in (0, 0x123, 0x1fff):
                    assert emulator.memory[0xa000 + offset] == (bank * 13 + offset) & 0xff
        finally:
            emulator.stop(save=False)
        print(f'{name}: 16 distinct SRAM banks persisted across emulator restart')


if __name__ == '__main__':
    exercise('pokered.gbc')
    exercise('pokeblue.gbc')
