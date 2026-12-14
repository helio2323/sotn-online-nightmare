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


# 32767 is the engine's indestructible sentinel. Spend any excess on
# observed damage before allowing the visible, signed 16-bit bar to fall.
# The invisible stage entity follows ordinary room replication and saves.
LONG_FIGHTS = {(54, 0): (198, 12000), (56, 16): (379, 10000)}
RESERVE_SLOT = 150
RESERVE_TAG = 0x48505256
BAR = 32766


def reserve(e, me, size, body, idle):
    from struct import pack, pack_into
    from link.mailbox import ROLE_GUEST

    who, base = LONG_FIGHTS[me.stage, me.room_id]
    head, ctrl = e.entity(80), e.entity(RESERVE_SLOT)
    if me.role == ROLE_GUEST:
        # Local callbacks are not part of the mirrored entity payload.
        if e.read(ctrl+120) == RESERVE_TAG and e.read(idle) != 0x03e00008:
            e.write_bytes(idle, pack("<II", 0x03e00008, 0))
        return
    if not e.read(head+38, "<H") or e.read(head+58, "<H") != who:
        return
    hp = e.read(head+62, "<h")
    if hp <= 0 or hp > BAR or e.read(head+52) & 256:
        return
    if e.read(ctrl+120) != RESERVE_TAG:
        if size not in (2, 3) or e.read(ctrl+38, "<H"):
            return
        total = base*(3 if size == 2 else 6)
        if total <= BAR:
            return
        raw = body(e, 64, 5, 0)
        pack_into("<I", raw, 52, 0x0c000000)
        pack_into("<HH", raw, 60, 0, 32767)
        pack_into("<III", raw, 120, RESERVE_TAG, who, total-BAR)
        e.write_bytes(idle, pack("<II", 0x03e00008, 0))
        e.write_bytes(ctrl, raw)
    if e.read(ctrl+124) != who:
        return
    remaining = e.read(ctrl+128)
    spent = min(remaining, BAR-hp)
    if spent:
        e.write(ctrl+128, remaining-spent)
        e.write(head+62, hp+spent, "<h")


def retire_death(e, me):
    """Retired limbs must stop pulling other players back to a won arena."""
    from link.mailbox import ROLE_GUEST

    if me.role == ROLE_GUEST or not e.read("g_Settings", "<I", 0x30+4*12):
        return
    root = e.entity(96)
    if (e.read(root+38, "<H") != 27 or e.read(root+58, "<H") != 361 or
            e.read(root+44, "<H") != 6 or e.read(root+46, "<H") != 5 or
            not e.read(root+52) & 256):
        return
    for j in range(97, 109):
        part = e.entity(j)
        if (e.read(part+38, "<H") == 28 and e.read(part+58, "<H") == 361 and
                e.read(part+44, "<H") == 3 and not e.read(part+60, "<H") and
                e.read(part+62, "<h") > 0):
            e.write(part+62, 0, "<h")
