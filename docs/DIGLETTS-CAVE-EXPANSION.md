# Diglett's Cave expansion

The original Route 2–Route 11 route is unchanged as a required path. Two ladders in the existing cave connect to opposite ends of a looped side tunnel. A third ladder leads to a four-way deep junction. Its exits connect to the side tunnel, Mt. Moon 1F, Rock Tunnel 1F and the Diglett colony.

Each junction arm has two pushable boulders across a two-tile corridor. Strength is needed to cross a gate in either direction; boulders reset on map entry, so a return trip needs Strength again. Every entrance can be reached from its own side without moving a boulder, avoiding a one-way trap. The colony contains an independently flagged hidden item and a rare Sableye encounter.

The new maps use IDs $69–$6b, previously unused. The new Mt. Moon and Rock Tunnel entry scripts restore the appropriate `wLastMap` for their existing exterior exits. Rock Tunnel initializes darkness on entry from the junction; leaving it for the junction clears darkness, and using Flash remains effective. The side tunnel uses the original cave encounters; deep and colony encounter tables are in `data/wildPokemon`.

`tools/test_diglett_expansion.py` checks ROM map headers, reciprocal warps, encounters, Town Map entries, the hidden-item index, exterior exit state and cave palette handling in both game versions. Its path search checks the unchanged original route and boulder puzzles in both directions. Manual PyBoy checks also exercised the side-tunnel ladder and two Strength gates.
