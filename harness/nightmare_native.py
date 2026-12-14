"""Room-local replacements with the actor implementations already in that overlay.

Change both directional spawn lists before the camera reaches the spawn.
The surrounding room index / destruction flag is preserved. Never substitute
an entity ID from a different stage: those are indices into local functions.
"""
from struct import pack, unpack_from

from nightmare_v5 import TARGETS

OVERLAY = 0x80180000
# Co-op 1.5 link map ends at 0x802fd420, character blobs begin at 0x80300000.
QUEUE_DATA = 0x802ff000

# stage: card, party size, horizontal/vertical entries, original x/y, room flag,
# replacement type and first free actor slot. Skelerang takes FOUR consecutive
# slots, including both boomerangs. Slot 94 is a different, original skeleton.
SPAWNS = {
    65: (0, 3, 0x4426, 0x4b9e, 1408, 168, 9, 0x2d, 128),
    0: (22, 2, 0x3364, 0x41ee, 432, 172, 20, 0x2e, 100),
    1: (26, 2, 0x3b7a, 0x4374, 292, 1072, 3, 0x46, 74),
    6: (44, 2, 0x2f54, 0x38be, 429, 586, 17, 0x35, 81),
    10: (55, 2, 0x2f46, 0x35c4, 464, 184, 19, 0x4b, 84),
}


def records(stage):
    card, players, a, b, x, y, flag, kind, slot = SPAWNS[stage]
    _, room, old_slot, old_kind, *_ = TARGETS[card]

    def entry(type_id, first, params=0):
        return pack("<HHHBBH", x, y, type_id, first - 64, flag, params)

    return (players, room, OVERLAY + a, OVERLAY + b,
            entry(old_kind, old_slot), entry(kind, slot, 2 if stage == 1 else 0))


LAYOUTS = {stage: records(stage) for stage in SPAWNS}


def graphics(e, stage):
    # Schedule native LoadPendingGfx, using only graphics already loaded on
    # this player's disc. Don't overwrite the original room's texture pages.
    if stage == 10:
        bank = OVERLAY + 0x738  # ARE's own Grave Keeper bank
        if e.read(bank) != 4 or e.read(bank + 28) != 0xffffffff:
            return False
        entry = bank + 4
    else:
        # NO0's Skelerang normally uses pages 72/73. 73 belongs to the room.
        # Redirect the two loads to 76/77, keeping the source pointers.
        bank = OVERLAY + 0x5cc
        if e.read(bank) != 4 or e.read(bank + 12) != OVERLAY + 0xb5dc or e.read(bank + 24) != OVERLAY + 0xc234:
            return False
        entry = QUEUE_DATA
        descriptors = bytearray(e.read_bytes(bank + 4, 24))
        descriptors[2:4] = pack("<H", 192)
        descriptors[14:16] = pack("<H", 224)
        e.write_bytes(entry, bytes(descriptors) + b"\xff" * 4)
    queue = e.read_bytes("g_GfxLoad", 12 * 16)
    for idx in range(0, len(queue), 12):
        if not unpack_from("<H", queue, idx + 4)[0]:
            e.write_bytes("g_GfxLoad", pack("<I4H", entry, 4, 0, 0, 0), idx)
            return True
    return False


def lone_guard(e):
    # Parameter 2 is a wingman, so the native AI never creates units in
    # slots 75-76. Point its volley completion signal at itself. Alternate
    # the real volley and reload animations, skipping the squad's shuffle.
    at = e.entity(74)
    if (e.read(at + 0x26, "<H") != 70 or e.read(at + 0x3a, "<H") != 102
            or e.read(at + 0x30, "<H") != 2):
        return
    state = e.read(at + 0x2c, "<H")
    if state == 2:
        e.write(at + 0x88, at)
        player = e.entity(0)
        dx = e.read(at + 2, "<h") - e.read(player + 2, "<h")
        dy = e.read(at + 6, "<h") - e.read(player + 6, "<h")
        if not (0 < dx < 192 and abs(dy) <= 34):
            return
    if state in (2, 4, 6):
        e.write(at + 0x2c, {2: 3, 4: 5, 6: 2}[state])
        e.write(at + 0x50, 0)


class NativeRooms:
    def __init__(self):
        self.loaded = None

    def tick(self, e, me, size):
        stage = e.read("g_StageId", "<H")
        if stage not in LAYOUTS:
            self.loaded = None
            return
        players, room, a, b, old, new = LAYOUTS[stage]
        target = new if size == players else old
        first, second = e.read_bytes(a, 10), e.read_bytes(b, 10)
        if first not in (old, new) or second not in (old, new):
            self.loaded = None
            return
        if first != target or second != target:
            e.write_bytes(a, target)
            e.write_bytes(b, target)
        if me.stage != stage or me.room_id != room or not me.room_frames:
            self.loaded = None
            return
        if stage == 1:
            lone_guard(e)
        if stage not in (0, 10):
            return
        if size == players and self.loaded != stage and graphics(e, stage):
            self.loaded = stage
        if stage == 10:
            # The fountain draws the duelist at depth 92, behind this room's
            # stone walls. Use the depth of the adjacent Blade Master here.
            at = e.entity(84)
            if e.read(at + 0x3a, "<H") == 111 and e.read(at + 0x24, "<H") == 92:
                e.write(at + 0x24, 136, "<H")
        if stage == 0:
            for slot in range(100, 104):
                at = e.entity(slot)
                if e.read(at + 0x3a, "<H") in (11, 12) and e.read(at + 0x5a, "<H") == 72:
                    e.write(at + 0x5a, 76, "<H")
