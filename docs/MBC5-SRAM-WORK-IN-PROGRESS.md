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
features. A newly acquired Pokémon's record is cleared, then its current
moves are recorded; the held-item and future bytes remain zero. The allocation
supports move IDs 1–248; any larger move-ID range needs a format revision.
The current move table ends at ID 246. Everstone, Smoke Ball, Lucky Egg,
Amulet Coin, Leftovers, Eviolite, Dream Dust, Medic Badge, Repellent Tag,
Hunter Whistle, Gravity Charm and the fifteen elemental items use the held-item
byte.

| Bank | Contents |
| --- | --- |
| 0–3 | Existing sprite buffers, Hall of Fame, core save, and twelve PC boxes |
| 4 | Working party (6), active box (20) and daycare (1) records |
| 5–6 | Working records for boxes 1–6 and 7–12, 20 records per box |
| 7 | Saved copy of party, active box and daycare; checksum and commit metadata |
| 8–9 | Saved copies of the twelve stored boxes |
| 10 | Temporary move-list scratch area; remaining space is unallocated |
| 11 | Temporary sprite-state backup while the move list is open |
| 12–15 | Unallocated, reserving 32 KiB for future systems |

The unused portions of banks 4–9 remain available as well. The active box
is authoritative in bank 4; its stored-box record area is cleared when the
box is selected, just as the existing core box code clears the corresponding
SRAM box after copying it into the active cache. On box change the old cache
is stored and the selected box becomes the new cache. PC capacity remains
twelve boxes of twenty Pokémon.

## Move memory

New Pokémon remember the moves they have on acquisition. Successfully learned
level-up, TM, HM, relearner and daycare moves are added to the individual
record. Evolution, party rearrangement, PC transfers and daycare transfers
preserve history; temporary Transform and Mimic moves are not recorded.
Invalid IDs and the non-learnable fallback move Struggle are rejected.

At any PC, **MANAGE MOVES** selects a party member and a move slot, then
shows a scrollable list of remembered moves that are not currently active.
Choosing a move shows its base type, power, PP and accuracy before confirmation.
The first empty slot is available when there is room; slots remain compact.
Recalling is free, replaces HMs when requested, and gives the recalled move its
full base PP. PP Ups on a replaced move are lost after an explicit warning.
Inactive PP and PP Ups are not stored. The existing paid relearner remains.

On the second status page, **SELECT** opens move-position selection. Choose
two occupied moves with A; B cancels. The moves and their complete PP bytes
swap together. In battle the active Pokémon's battle moves, PP and disabled
move index are synchronized. As in the battle move menu, swapping the active
Pokémon's moves is blocked while it is transformed.

The list is built in bank 10, then copied to a temporarily backed-up WRAM
sprite page for the existing list menu. Bank 11 holds that page's transient
backup; neither scratch region is included in the saved Pokémon records.

## Held items

Everstone and Smoke Ball are sold at Celadon Department Store 4F. Lucky Egg,
Amulet Coin, Leftovers, Medic Badge, Repellent Tag, Hunter Whistle, Gravity
Charm, Charcoal, Mystic Water, Miracle Leaf, Magnet and Never-Melt Ice are sold
in the Game Corner prize room. A second seller there carries Twisted Spoon,
Black Belt, Poison Barb, Soft Sand, Hard Stone, Sharp Beak, Silver Powder,
Spell Tag, Dragon Fang and Silk Scarf. Hunter Whistle appears as
HUNTER WHISTL so its name fits in the existing item window.
A Viridian Forest merchant sells Oran Berry, Lum Berry, Power Seed, Mystic
Seed and Swift Seed. These items are not consumed and each holder can activate
its item once per battle. Oran restores 1/4 maximum HP below half HP; Lum cures
a major status condition and confusion; Power, Mystic and Swift raise Attack,
Special and Speed respectively by one stage below 1/4 HP. The seeds wait until
the stat can actually rise. A battle-local party bitfield follows party swaps
and resets at battle start. The same merchant sells Rubber Boots, which halve
incoming Electric move damage, and Safety Helm, which halves recoil from
recoil moves. Both effects round down with a minimum of 1 damage and do not
consume the item. Crash damage from missed kicks is unaffected. The merchant
also sells Miracle Seed, which lets a holder at full HP survive one lethal
direct hit per battle at 1 HP, and Gentle Glove, which limits direct damage to
wild Pokémon so they retain 1 HP. Neither item is consumed. Substitute hits
are unaffected, and Gentle Glove does not protect trainer Pokémon. Wild Charm,
sold in the Celadon prize room, raises one randomly selected stage among Attack,
Defense, Speed, Special, Accuracy and Evasion when its holder first enters
battle. It can activate once per holder per battle and is not consumed. The
Viridian Forest merchant also sells Regen Stone. Every ten real overworld
steps, each living holder below maximum HP restores 1 HP. Holders share a
saved step clock, so the first heal after acquiring one can come sooner than
10 steps. Simulated movement does not count. The stone is not consumed.
Lucky Ribbon, also sold there, increases the wild Pokémon catch rate used for
each throw by 25%, rounded down with a minimum increase of 1 for nonzero rates
and capped at 255. The active holder applies the bonus; in the Safari Zone,
any party holder does. Multiple ribbons do not stack and it is not consumed.
Training Weight, also sold in Viridian Forest, lowers the holder’s calculated
Speed by 20% (rounded down, minimum 1) and increases each Stat EXP award by
25% (bonus rounded down), after experience sharing. Stat EXP remains capped at
65535. Giving or taking it immediately recalculates the holder’s stats.
Nature Stone, sold by the same merchant, gives a wild Pokémon a 50% chance
of inheriting the nature of the first living party Pokémon if that lead holds
it. It does not affect trainer Pokémon, the ability slot or capture reloads,
and is not consumed. A naturally matching roll can also occur.
Use an item from the Bag and choose a party Pokémon to give it to; an existing
held item must first be removed using **TAKE ITEM** at a PC. A full Bag prevents
removal without changing the held item. Each Pokémon can hold one item.

Everstone prevents the holder's evolution, including stone evolutions. Smoke
Ball guarantees escape from wild battles, including when Mean Look is active;
it does not permit escape from trainer battles. Neither item is consumed by
its effect. Lucky Egg adds floor(20% of the holder’s final experience),
after splitting and other bonuses. Amulet Coin adds floor(25% of trainer
prize money) once when any party Pokémon holds one, even if it did not enter
battle; multiple Coins do not stack. The bonus applies after Greedy and prize
money remains capped at 999,999. Neither item is consumed. Medic Badge heals
each living holder by 10% of maximum HP after a trainer victory, rounded down
with a minimum of 1 HP; it does not revive fainted Pokémon. Leftovers restores
1/16 of the active holder’s maximum HP at the end of each round, rounded down
with a minimum of 1 HP; it never revives a fainted Pokémon. A museum aide on
the second floor of the Pewter Museum gives one Eviolite; a Pokémon Tower
channeler sells Dream Dust.
Dream Dust restores 1/8 of the sleeping holder’s maximum HP at the end of each
round, rounded down with a minimum of 1 HP, and is not consumed. Eviolite
prevents the holder from evolving and
raises Attack, Defense, Speed and Special by 10%, rounded down and capped at
999, without changing HP. The bonus applies to Pokémon with an available
Kantwo evolution, including unique forms whose ordinary counterpart can evolve
in Kantwo. `data/eviolite_eligible.asm` enumerates those forms and a regression
test checks it against the evolution table. Giving and taking Eviolite
recalculates the party member; stat recalculation after levels, PC or daycare
transfers uses the same held record. Records transfer and save through the
same extension infrastructure as move memory. A Repellent Tag held anywhere
in the party halves the normal grass, water and cave encounter threshold,
rounded down. A Hunter Whistle held anywhere in the party adds 50% to that
threshold, rounded down and capped at 255. Multiple copies of either item do
not stack. When both are present, the tag applies first and the whistle
second; normal Repel filtering remains. Charcoal, Mystic Water, Miracle Leaf,
Magnet, Never-Melt Ice, Twisted Spoon, Black Belt, Poison Barb, Soft Sand,
Hard Stone, Sharp Beak, Silver Powder, Spell Tag, Dragon Fang and Silk Scarf
multiply the holder’s matching-type move damage by
1.2 and other move damage by 0.9, rounded down with a 1-damage minimum. This
also applies to fixed-damage moves without overriding type immunity.
Never-Melt Ice appears as NEVERMELT ICE to fit the item menu. Gravity Charm
prevents wild enemies from fleeing via Teleport when held by the active Pokémon. In Safari battles, where
no Pokémon is active, a holder anywhere in the party prevents fleeing.

`HeldItemPartyAddress` opens the working-record SRAM bank and locates byte 31;
callers disable interrupts before opening it and close SRAM before re-enabling
them. The evolution and escape checks validate their party index. The Bag and
PC handlers use the normal inventory and party-selection routines.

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
preserve the other party member's record and initialize the received record
with its starting moves. `tools/test_move_memory.py` tests move acquisition,
lookup, replacement, PP, daycare and the existing relearner. The PyBoy
`tools/test_move_memory_ui.py` test uses button input through the PC and status
menus, including scrolling, move details, cancellation, HM replacement,
PP-Up confirmation, and save/restart persistence. Temporary Transform and
Mimic moves are checked by `tools/test_early_abilities.py`.
`tools/test_held_items.py` exercises the party and PC controls, full-bag
handling, evolution, wild and trainer escape, save/load and emulator restart
in both DMG and CGB modes.
`tools/test_repellent_tag.py` exhaustively checks both encounter items, roll
thresholds, party slots, grass, water, caves, stacking, their combined effect,
the rate cap and normal Repel filtering.
`tools/test_type_held_items.py` checks the fifteen type multipliers, rounding,
immunities and the fixed-damage path. `tools/test_new_requested_moves.py` also
checks actual normal and fixed-damage battle moves with these items.
`tools/test_gravity_charm.py` checks wild Teleport and the Safari flee branch.
`tools/test_medic_badge.py` verifies trainer-victory healing, fainted holders,
HP caps, active battle synchronization and wild/link exclusions.
`tools/test_eviolite.py` verifies eligibility, museum gift, stat recalculation,
PC/daycare transfers and evolution blocking. `tools/test_held_items.py` tests
giving and taking Eviolite with real menu input.
`tools/test_leftovers.py` verifies Leftovers and Dream Dust healing, capping,
fainting, sleep requirements, active-holder
selection and party HP synchronization in both DMG and CGB modes.
`tools/test_held_rewards.py` verifies the new items, shop stock, experience
awards and prize money, including shared EXP, trade, trainer and Greedy
bonuses, rounding, stacking and caps in both DMG and CGB modes.
`tools/test_mbc5_sram.py` checks all sixteen banks
and 128 KiB battery persistence. Tests run on PyBoy 2.9.0; physical hardware
and independent emulators have not been verified. An emulator, flash cart
or save manager must support non-rumble MBC5 and preserve the full 128 KiB
save file. Evolution's headless test skips audiovisual presentation.
