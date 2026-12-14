"""Bindings from the inverted survey to local enemy implementations.

Tuple keys keep these rooms distinct from numbered first-castle V5 cards.
Reserve empty slots for strikes, never the next monster in a dense row.
"""
from nightmare_inverted_plan import SWAPS

BANK = {39: 0x801b71f4, 41: 0x80180040, 44: 0x80180040, 45: 0x80180040}
ROOMS = {(area, 8*room): ((area, room), BANK.get(area, 0x8018002c),
                          tuple(i for i, who in enumerate(data[5], 1) if who))
         for (area, room), data in SWAPS.items()}
TARGETS = {key: (key[0], 8*key[1], *data[:5]) for key, data in SWAPS.items()}
# Stage-owned sub-entities observed alongside their respective root.
PARTS = {386: (23,), 389: (27,), 229: (41, 41), 217: (35,), 264: (32,),
         322: (37,)*4, 262: (29,), 188: (51,)*14+(54,), 211: (26, 27),
         236: (44,), 165: (71,), 271: (55, 56, 56)}
CHILDREN = {key: PARTS[row[2]] for key, row in SWAPS.items() if row[2] in PARTS}
STRIKE = 144
# World-space floor in pixels, or the bottom of a flier's attack arc.
FLOOR = {
    42: {4: 176, 6: 176, 8: 192},
    35: {12: 208, 18: 208, 23: 368},
    37: {7: 160, 8: 800},
    38: {2: 176, 3: 176, 5: 176},
    34: {0: 688, 6: 192, 12: 208},
    32: {0: 704, 7: 208, 10: 208},
    33: {4: 336, 9: 208, 13: 496},
    36: {4: 240, 7: 224, 15: 240},
    39: {5: 208, 9: 208, 15: 336},
    41: {9: 208, 11: 160, 23: 448},
    44: {10: 224, 18: 480, 22: 208},
    45: {3: 256, 4: 272},
}
PLACEMENTS = {key: (row[3], FLOOR[key[0]][key[1]], 76) for key, row in SWAPS.items()}
