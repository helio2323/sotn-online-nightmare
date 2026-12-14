"""V5 laboratory reinforcements, driven only by the room authority."""
from struct import pack, pack_into, unpack_from

from nightmare_art import BANKS, BANK_ID, POSES, PALETTE, EnemyArt, overlay, pointer

MANAGER = 0x801b4414
TAG = 0x35414e
CLONE = 253
WOLF = 206
RESERVE = POSES + 2800


class ArenaArt:
    """Keep both guests resident. The double uses packed character frames,
    not a normal enemy bank. Never overwrite a player's streaming texture.
    """
    def __init__(self, disc, *, double_page=None):
        self.wolf = None if double_page is not None else EnemyArt(disc, WOLF)
        if self.wolf and POSES + len(self.wolf.poses) > RESERVE:
            raise ValueError("No room to load the double")
        page = double_page or 78
        page_x = (page//4-16)*64+(page & 1)*32
        page_y = 256+(page & 2)*64
        data = overlay(disc, "BO6")
        table = pointer(data, pointer(data, 20) + 4)
        frames = (1, 3, 6, 9, 11, 12, 17, 19, 21, 42, 101, 191)
        self.poses = bytearray(4*(1+len(frames)))
        self.tiles = []
        for i, frame in enumerate(frames):
            at = pointer(data, table + 4*frame)
            key, x, y = unpack_from("<Hhh", data, at)
            src = pointer(data, pointer(data, 44) + 4*(key & 0x7fff))
            w, h, dx, dy = data[src:src+4]
            if w > 40 or h > 56 or w % 4:
                raise ValueError("Unsupported double frame")
            u, v = i%3*40, i//3%2*56
            rows = [unpack_from(f"<{w//4}H", data, src+4+j*w//2) for j in range(h)]
            self.tiles.append((page_x + i//6*32 + u//4, page_y+v, rows))
            pack_into("<I", self.poses, 4*(i+1), RESERVE + len(self.poses))
            self.poses.extend(pack("<H11h", 1, 0, x+dx, y+dy, w, h, 0, i//6, u, v, u+w, v+h))

    def load(self, e, original):
        if self.wolf:
            self.wolf.load(e, original, 80)
        else:
            from nightmare_art import API_BANKS
            e.write_bytes(BANKS, e.read_bytes(original, 4 * BANK_ID))
            e.write(API_BANKS, BANKS)
        e.write(BANKS + 4*(BANK_ID-1), RESERVE)
        e.write_bytes(RESERVE, bytes(self.poses))
        for x, y, rows in self.tiles:
            e.write_vram(x, y, rows)
        # Violet silhouette to distinguish the double from either player.
        colors = (0, 0x1804, 0x2808, 0x440b, 0x6010, 0x6c7a, 0x7d7f, 0x7fff,
                  0x2007, 0x384a, 0x54d0, 0x7156, 0x7dba, 0x7e5d, 0x7f3f, 0x7fff)
        clut = e.read("g_ClutIds", "<H", 2*(PALETTE+6))
        e.write_bytes("g_Clut", pack("<16H", *colors), 32*(PALETTE+6))
        e.write_vram((clut & 63)*16, clut >> 6, [colors])


def alive(e, at, number):
    return (e.read(at+58, "<H") == number and e.read(at+62, "<h") > 0
            and not e.read(at+52) & 0x100)


def spawn(e, at, number, me, body):
    if e.read(at+38, "<H"):
        return False
    wolf = number == WOLF
    actor = body(e, 64, number, 0)
    offset = -84 if me.x > 738 or (wolf and me.x > 190) else 84
    x = min(850, max(56, me.x+offset))
    pack_into("<H", actor, 22, PALETTE if wolf else PALETTE+6)
    pack_into("<I", actor, 52, 0x0c000000)
    pack_into("<HHHH", actor, 84, 0x8000 | (BANK_ID if wolf else BANK_ID-1),
              1, 0, 80 if wolf else 78)
    pack_into("<hh", actor, 0x80, x, 0)
    e.write_bytes(at, actor)
    return True


def move(e, at, number, me, mailbox, target):
    wolf = number == WOLF
    x, t = unpack_from("<hh", e.read_bytes(at+0x80, 4))
    dx = target(mailbox, me, x).x - x
    prev = x
    y = 424
    width, height = (13, 20) if wolf else (9, 20)
    cycle = 152 if wolf else 128
    phase = t % cycle
    if phase < 43:
        e.write(at+20, int(dx > 0 if wolf else dx < 0), "<H")
    sign = 1 if bool(e.read(at+20, "<H")) == wolf else -1
    if phase < 43:
        if abs(dx) > 62:
            x += sign * (2 if t >= cycle else 1)
        pose = 1 + phase//7%6
    elif phase < 68:
        pose = (13, 14, 15, 16, 17)[(phase-43)//5] if wolf else 7
        if not wolf:
            y += 7
            height = 13
    elif phase < 100:
        f = phase - 68
        if wolf:
            x += 3*sign
            y -= f*(32-f)//4
            pose = (7, 8, 9, 10, 10, 11, 11, 12)[f//4]
        elif t >= cycle:
            x += 3*sign
            y -= f*(32-f)//6
            pose = 11 if f < 16 else 12
        else:
            x += 5*sign if f < 16 else 0
            pose = 10 if f < 16 else 9
            width = 15 if f < 16 else 9
    elif wolf and phase < 116:
        pose = 18 + (phase-100)//4
        width = 23
    else:
        pose = 3 if wolf else 8
        if phase > cycle-18:
            x -= sign
    # The right landing starts at x=896 and stands two tiles higher.
    # Take a short running hop instead of attacking through solid stone.
    hop = e.read(at+0x84, "<H")
    if not hop and prev < 896 and x >= 880 and dx > 18 and y > 392:
        hop = 1
    if hop:
        x = 880 + hop*2
        y = 424 - hop*2 - hop*(16-hop)//3
        pose = (7 if hop < 9 else 12) if wolf else 11
        hop = (hop+1) % 17
    elif x >= 896:
        y = min(y, 392)
    elif prev >= 896 or e.read(at+0x86, "<H"):
        drop = e.read(at+0x86, "<H")+1
        y = min(y, 392 + drop*drop//2)
        e.write(at+0x86, drop if drop < 8 else 0, "<H")
    e.write(at+0x84, hop, "<H")
    x = max(54, min(974, x))
    e.write(at+2, x - me.scroll_x, "<h")
    e.write(at+6, y - me.scroll_y, "<h")
    e.write(at+70, width | (height << 8) if t >= 24 else 0, "<H")
    e.write(at+86, pose, "<H")
    e.write_bytes(at+0x80, pack("<hh", x, (t+1) % (2*cycle)))


def update(e, me, mailbox, size, body, target, idle, mark):
    mgr = e.entity(208)
    if (e.read(mgr+38, "<H") != 62 or e.read(mgr+44, "<H") != 4
            or e.read(mgr+40) not in (MANAGER, idle)):
        return
    # Unused tail of the fight manager travels with the room snapshot.
    addr = mgr+0xa8
    tag, party, spawned, wait = unpack_from("<IBBH", e.read_bytes(addr, 8))
    fallen = sum(not alive(e, e.entity(i), k) for i, k in ((80, 243), (88, 254)))
    if tag != TAG:
        if size not in (2, 3) or fallen or tag or any(e.read(e.entity(i)+38, "<H") for i in (144, 146)):
            return
        party, spawned, wait = size, 0, 0
    if fallen:
        # Keep the native doors and reward intact. Only postpone the check
        # for an empty arena, never set any progress bit ourselves.
        e.write(mgr+40, idle)
        live = 0
        for index, number in enumerate((CLONE, WOLF)[:party-1]):
            at = e.entity(144+2*index)
            if spawned <= index:
                if fallen <= index:
                    break
                if index and wait < 36:
                    wait += 1
                    break
                if not spawn(e, at, number, me, body):
                    party = 1 + spawned
                    break
                spawned += 1
            if e.read(at+0x78) != mark or not alive(e, at, number):
                if e.read(at+0x78) == mark:
                    e.write_bytes(at, bytes(188))
                fallen += 1
            else:
                move(e, at, number, me, mailbox, target)
                live += 1
        if not live and spawned == party-1:
            e.write(mgr+40, MANAGER)
            e.write_bytes(addr, bytes(8))
            return
    e.write_bytes(addr, pack("<IBBH", TAG, party, spawned, wait))
