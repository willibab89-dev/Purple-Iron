# MBC5 and Pokémon extension records

Kantwo uses MBC5+RAM+BATTERY (header $1b) with 128 KiB of SRAM (header
$04), split into sixteen 8 KiB banks. The cartridge is non-rumble; an MBC5
rumble cartridge cannot provide the same sixteen RAM banks. The ROM remains
1 MiB and works in both DMG and CGB mode. The existing ROM-bank ABI uses an
8-bit bank number; startup clears MBC5's ninth ROM-bank bit, so ROM banks
256–511 are not supported without additional changes. Existing MBC1-named
register constants use addresses shared with MBC5; writes to the obsolete
$6000 banking-mode register have no effect on MBC5.

## Records and bank layout

Each individual extension record is 40 bytes: bytes 0–30 are reserved for
move-memory bits, byte 31 for a held-item ID, and bytes 32–39 for future
features. A newly acquired Pokémon's record is all zero. The allocation
supports move IDs 1–248; any larger move-ID range needs a format revision.
The move-memory and held-item gameplay systems are not implemented.

| Bank | Contents |
| --- | --- |
| 0–3 | Existing sprite buffers, Hall of Fame, core save, and twelve PC boxes |
| 4 | Working party (6), active box (20) and daycare (1) records |
| 5–6 | Working records for boxes 1–6 and 7–12, 20 records per box |
| 7 | Saved copy of party, active box and daycare; checksum and commit metadata |
| 8–9 | Saved copies of the twelve stored boxes |
| 10–15 | Unallocated, reserving 48 KiB for future systems |

The unused portions of banks 4–9 remain available as well. The active box
is authoritative in bank 4; its stored-box record area is cleared when the
box is selected, just as the existing core box code clears the corresponding
SRAM box after copying it into the active cache. On box change the old cache
is stored and the selected box becomes the new cache. PC capacity remains
twelve boxes of twenty Pokémon.

## Lifecycle and save behavior

`engine/pokemon_extra.asm` contains the common address, copy, clear, swap,
transfer, box-change, initialization and snapshot routines. Working-record
hooks cover player party creation, direct-to-box creation, party and box
removal/compaction, party swaps, PC and daycare transfers, and box switching.
Evolution and healing leave the record in its existing slot. NPC trades and
scripted removals use the same add/remove paths. New games clear working
records; New Game Plus preserves the box records that the original game
preserves, while clearing party and daycare records.

On a full save the prior extension commit marker is invalidated, the normal
game data is saved, then all working records are copied to banks 7–9. The
commit stores complemented byte-sum checksums for the three extension
regions and for the two underlying stored-box data regions, plus the core
save checksum. The marker is written last. Loading verifies the marker and
checksums before restoring any working records. A missing, interrupted,
damaged or mismatched extension commit is treated as a damaged save through
the game's existing save-error path. As with the original game's byte-sum
checksums, these detect many errors but cannot detect every possible
corruption or checksum collision. There is no rollback to a previous commit.

Existing save files are not migrated. Link trades are not supported for
extension history. The routines enter with SRAM closed, select the required
bank and close SRAM with bank 0 selected. Multi-bank routines preserve the
overworld/menu scratch bytes they borrow. The VBlank call tree was checked
for SRAM access; PyBoy tests also run snapshot operations with VBlank enabled.

## Verification and compatibility

`tools/test_pokemon_extra.py` tests 40-byte patterns, all twelve full record
boxes, real party/PC/daycare transfers, real full-box change and automatic
save, cancelling the first box selection, direct-to-box creation, healing,
same-species re-acquisition, snapshot corruption, new-game and New Game Plus
initialization, repeated saves and emulator restart.
`tools/test_umbreon_evolution.py` checks that a record survives the real
evolution routine; `tools/test_special_trades.py` checks that NPC trades
preserve the other party member's record and clear the received record.
`tools/test_mbc5_sram.py` checks all sixteen banks
and 128 KiB battery persistence. Tests run on PyBoy 2.9.0; physical hardware
and independent emulators have not been verified. An emulator, flash cart
or save manager must support non-rumble MBC5 and preserve the full 128 KiB
save file. Evolution's headless test skips audiovisual presentation.
