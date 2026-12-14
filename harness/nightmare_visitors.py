"""Visiting combatants. The room authority directs, all cores draw and collide."""
from struct import pack, pack_into, unpack_from

from link.mailbox import COOP_PARTNERS, IN_PLAY, ROLE_GUEST
from nightmare_art import DuelistArt, BANKS, BANK_ID, API_BANKS, PALETTE
from nightmare_native import QUEUE_DATA

# Permanent, empty update for host-directed actors. AI state lives in the
# entity extension so the ordinary room snapshot carries it on migration.
IDLE = QUEUE_DATA + 0x40
MARK = 0x354d4e
ENTRANCE = 0x801bdb78
ROOT = 128


def target(mailbox, me, x):
    candidates = [me.ground_x]
    for index in range(COOP_PARTNERS):
        if mailbox.partner_age(index) < 20:
            partner = mailbox.partner_presence(index)
            if partner.flags & IN_PLAY and partner.room == me.room:
                candidates.append(partner.ground_x)
    return min(candidates, key=lambda px: abs(px - x))


def body(e, key, number, room_index):
    # Use the current difficulty's actual HP, element, defenses, damage and
    # experience ID. These are normal enemies for the native combat code.
    entry = e.read("g_api", "<I", 0x94) + number * 40
    stats = e.read_bytes(entry, 40)
    raw = bytearray(188)
    pack_into("<H", raw, 22, PALETTE)
    pack_into("<HHIHHHH", raw, 36, 136, key, IDLE, 1, 0, 0, room_index)
    raw[54:56] = stats[38:40]
    raw[58:60] = pack("<H", number)
    raw[60:62] = stats[12:14]
    raw[62:68] = stats[4:10]
    pack_into("<I", raw, 0x78, MARK)
    return raw


def spawn(e, source, x):
    main = body(e, 74, 111, e.read(source + 50, "<H"))
    pack_into("<HH", main, 70, 0x080a, 0)
    pack_into("<H", main, 18, 8)
    pack_into("<HHHH", main, 84, 0x8000 | BANK_ID, 11, 0, 80)
    pack_into("<hh", main, 0x80, x, 0)
    hand = body(e, 75, 112, 0)
    e.write_bytes(source, main + hand)


def fight(e, mailbox, me, at):
    hand = at + 188
    x, t = unpack_from("<hh", e.read_bytes(at + 0x80, 4))
    hp = e.read(at + 62, "<h")
    dead = hp <= 0 or e.read(at + 52) & 0x100
    pose, reach, y = 1, 0, 185
    if dead:
        t = max(t, 300)
        e.write(at + 60, 0, "<H")
        if t >= 336:
            e.write_bytes(at, bytes(376))
            return
        pose = 14 + (t-300) // 6
    else:
        # Give both entrances a readable windup. The forward attack locks
        # direction until recovery. Alternate short jab and airborne kick.
        dx = target(mailbox, me, x) - x
        phase = t % 104
        kick = t >= 104
        if phase < 28:
            e.write(at + 20, int(dx > 0), "<H")
        sign = 1 if e.read(at + 20, "<H") else -1
        if phase < 28:
            if abs(dx) > 37:
                x += sign
                pose = (1, 2, 3, 2)[phase // 7]
            else:
                pose = 11
        elif phase < 46:
            pose = 6 if kick else 4
        elif phase < 70:
            frame = phase - 46
            if kick:
                y -= (frame * (24-frame)) // 4
                x += 3 * sign
                pose = 8 if frame < 5 else 9
                reach = 5 <= frame < 21
            else:
                if frame < 6:
                    x += 3 * sign
                pose = 5 if frame < 13 else 4
                reach = frame < 13
        elif phase < 82:
            pose = 7 if kick else 1
        else:
            pose = 12
            x -= sign if phase < 98 else 0
        x = min(1510, max(1320, x))
    screen_x = x - me.scroll_x
    for entity in (at, hand):
        e.write(entity + 2, screen_x, "<h")
        e.write(entity + 6, y - me.scroll_y, "<h")
    e.write(hand + 20, e.read(at + 20, "<H"), "<H")
    e.write_bytes(hand + 16, pack("<hh", -17, -5 if pose == 5 else 0))
    e.write(hand + 70, 0x0509 if reach else 0, "<H")
    duck = pose in (11, 12, 13)
    e.write(at + 18, 8 if duck else 0, "<H")
    e.write(at + 71, 8 if duck else 20, "B")
    e.write(at + 86, pose, "<H")
    e.write_bytes(at + 0x80, pack("<hh", x, t+1 if dead else (t+1) % 208))


class Visitors:
    def __init__(self, disc):
        self.disc = disc
        self.art = None

    def tick(self, e, mailbox, me, size):
        if me.stage != 65 or me.room_id != 16 or not me.room_frames:
            if e.read(API_BANKS) == BANKS:
                e.write(API_BANKS, ENTRANCE)
            return
        at = e.entity(ROOT)
        active = e.read(at + 0x78) == MARK
        if size != 2 and not active:
            return
        table = e.read(API_BANKS)
        if table != BANKS:
            if table != ENTRANCE:
                return
            if self.art is None:
                self.art = DuelistArt(self.disc)
            self.art.load(e, table)
            e.write_bytes(IDLE, pack("<II", 0x03e00008, 0))
        if me.role == ROLE_GUEST:
            return
        if not active:
            if (e.read(at + 38, "<H") != 74 or e.read(at + 58, "<H") != 175
                    or e.read(at + 50, "<H") != 9 or e.read(at + 188 + 38, "<H") not in (0, 75)):
                return
            spawn(e, at, 1408)
        fight(e, mailbox, me, at)
