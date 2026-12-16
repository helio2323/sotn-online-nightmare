"""Visiting combatants. The room authority directs, all cores draw and collide."""
from struct import pack, pack_into, unpack_from

from link.mailbox import CMD, CMD_ARRIVE, COOP_PARTNERS, FLIP_LOADING, IN_PLAY, ROLE_GUEST
from nightmare_art import EnemyArt, BANKS, BANK_ID, API_BANKS, PALETTE
from nightmare_native import QUEUE_DATA
import nightmare_arena as arena
import nightmare_waves as waves
from nightmare_boss_art import PairArt
import nightmare_caverns as caves
import nightmare_encounters as encounters
import nightmare_patrols as patrols
import nightmare_surprises as surprises
import nightmare_inverted as reverse
from nightmare_v5 import TARGETS, ENCOUNTERS

# Permanent, empty update for host-directed actors. AI state lives in the
# entity extension so the ordinary room snapshot carries it on migration.
IDLE = QUEUE_DATA + 0x40
MARK = 0x354d4e
ENTRANCE = 0x801bdb78

# (stage, room byte offset) -> source card, stage sprite table, supported
# party sizes. Capture the spawn once, never replace it during combat.
ROOMS = {
    **reverse.ROOMS,
    (11, 16): (110, 0x80180034, (2, 3)),
    (13, 32): (99, 0x80180040, (2, 3)),
    (13, 80): (100, 0x80180040, (2, 3)),
    (7, 16): (116, 0x801b8650, (2, 3)),
    (7, 40): (117, 0x801b8650, (2, 3)),
    (9, 16): (70, 0x8018002c, (2, 3)),
    (9, 200): (71, 0x8018002c, (2, 3)),
    (9, 24): (74, 0x8018002c, (2, 3)),
    (5, 88): (77, 0x80180040, (2, 3)),
    (5, 24): (78, 0x80180040, (2, 3)),
    (5, 32): (80, 0x80180040, (2, 3)),
    (3, 168): (86, 0x8018002c, (1, 2, 3)),
    (4, 56): (94, 0x8018002c, (2, 3)),
    (4, 0): (96, 0x8018002c, (2, 3)),
    (4, 64): (98, 0x8018002c, (1, 2, 3)),
    (1, 72): (25, 0x8018002c, (2, 3)),
    (1, 104): (26, 0x8018002c, (3,)),
    (2, 24): (35, 0x8018002c, (2, 3)),
    (2, 72): (39, 0x8018002c, (2, 3)),
    (6, 88): (48, 0x8018002c, (2, 3)),
    (6, 72): (51, 0x8018002c, (2, 3)),
    (10, 56): (53, 0x8018002c, (2, 3)),
    (10, 16): (55, 0x8018002c, (3,)),
    (10, 88): (63, 0x8018002c, (2, 3)),
    (3, 128): (85, 0x8018002c, (2, 3)),
    (3, 144): (92, 0x8018002c, (2, 3)),
    (13, 48): (103, 0x80180040, (2, 3)),
    (0, 64): (14, 0x8018002c, (2, 3)),
    (0, 16): (17, 0x8018002c, (2, 3)),
    (1, 32): (24, 0x8018002c, (2, 3)),
    (2, 96): (138, 0x8018002c, (1, 2, 3)),
    (12, 128): (124, 0x8018002c, (2, 3)),
    (12, 160): (6, 0x8018002c, (2, 3)),
    (12, 152): (9, 0x8018002c, (2, 3)),
    (12, 80): (10, 0x8018002c, (2, 3)),
    (12, 24): (136, 0x8018002c, (1, 2, 3)),
    (65, 16): (0, ENTRANCE, (2,)),
    (65, 56): (4, ENTRANCE, (2, 3)),
    (65, 120): (5, ENTRANCE, (2, 3)),
    (0, 56): (22, 0x8018002c, (3,)),
    (6, 112): (44, 0x8018002c, (3,)),
}


# These encounters depend on the local route, relics or visit history. A
# guest can arrive by a different route. Index just their possible roots,
# never a strike or an arbitrary marked entity from another room.
def _variant_roots():
    rooms = {}
    for card in (14, 137, 35, 37, 39, 71, 99, 110, 111, 112, 116, 136, 138,
                 *surprises.PLACEMENTS):
        stage, room, slot, kind, *_ = TARGETS[116 if card == 145 else card]
        slots = (80, 82) if card == 146 else (slot,)
        # Solo-only substitutions here repeat the same visitor in co-op.
        # The other solo entries name the original, unmodified enemy.
        numbers = {party[0][0] for party in ENCOUNTERS[card][3][1:]}
        for root in slots:
            rooms.setdefault((stage, room), []).append((root, kind, numbers, card))
    return rooms


VARIANT_ROOTS = _variant_roots()


def mirrored_room(e, key):
    for slot, kind, numbers, card in VARIANT_ROOTS.get(key, ()):
        at = e.entity(slot)
        if (e.read(at+120) == MARK and e.read(at+40) == IDLE and
                e.read(at+38, "<H") == kind and e.read(at+124, "<H") in numbers):
            # Both Keep banks are loaded together, even with only the side
            # encounter left. Surprise-only rooms use the standard table.
            original = ROOMS[key][1] if key in ROOMS else 0x8018002c
            return (110 if card == 112 else card), original, ()
    return None


def target(mailbox, me, x):
    candidates = [me]
    for index in range(COOP_PARTNERS):
        if mailbox.partner_age(index) < 20:
            partner = mailbox.partner_presence(index)
            if partner.flags & IN_PLAY and partner.room == me.room:
                candidates.append(partner)
    return min(candidates, key=lambda p: abs(p.x - x))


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


def duelist(e, source, x):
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
        dx = target(mailbox, me, x).x - x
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


PERCH = {4: (144, 100), 44: (429, 555)}


def flier(e, at, card, number):
    imp = number == 284
    main = body(e, TARGETS[card][3], number, e.read(at + 50, "<H"))
    pack_into("<H", main, 36, 176)
    pack_into("<H", main, 70, 0x0809 if imp else 0x130d)
    pack_into("<HHHH", main, 84, 0x8000 | BANK_ID, 1, 0, 80)
    x, y = PERCH[card]
    pack_into("<hhhhh", main, 0x80, x, y, 0, x, y)
    e.write_bytes(at, main)


def fly(e, mailbox, me, at, card, number):
    # Approach, telegraph, dive at a fixed point, then give the party space.
    # Never hijack a player's pad or follow anyone into the water/shaft.
    x, y, t, aim_x, aim_y = unpack_from("<5h", e.read_bytes(at + 0x80, 10))
    imp = number == 284
    home_x, home_y = PERCH[card]
    if e.read(at + 62, "<h") <= 0 or e.read(at + 52) & 0x100:
        e.write(at + 60, 0, "<H")
        t = max(200, t)
        e.write(at + 25, 1, "B")
        y += 2
        if t >= 216:
            e.write_bytes(at, bytes(188))
            return
    else:
        if t < 44:
            prey = target(mailbox, me, x)
            dx = prey.x - x
            e.write(at + 20, int(dx < 0 if imp else dx > 0), "<H")
            if abs(dx) < 156 and abs(prey.y-home_y) < 125:
                aim_x = max(home_x-92, min(home_x+92, prey.x))
                aim_y = max(home_y, min(home_y+96, prey.y))
            else:
                aim_x, aim_y = home_x, home_y
            y = home_y + abs(12 - t % 24) - 6
        elif t < 64:
            y = home_y - (t-44)
        elif t <= 94:
            k = t-64
            x = home_x + (aim_x - home_x)*k//30
            y = home_y - 20 + (aim_y - home_y + 20)*k//30
        else:
            k = 142-t
            x = home_x + (aim_x - home_x)*k//48
            y = home_y + (aim_y - home_y)*k//48 - k*(48-k)//20
    pose = (1, 2, 3, 4, 5, 6, 5, 4, 3, 2)[t//4 % 10] if imp else 1 + t//6 % 5
    if 44 <= t < 95 and not imp:
        pose += 5
    e.write(at + 2, x-me.scroll_x, "<h")
    e.write(at + 6, y-me.scroll_y, "<h")
    e.write(at + 86, pose, "<H")
    e.write_bytes(at + 0x80, pack("<5h", x, y, 0 if t == 142 else t+1, aim_x, aim_y))


def skeleton(e, at, card, number, page):
    kind = TARGETS[card][3]
    main = body(e, kind, number, e.read(at + 50, "<H"))
    pack_into("<H", main, 70, 0x1409)
    pack_into("<HHHH", main, 84, 0x8000 | BANK_ID, 1, 0, page)
    extra = body(e, kind, number+1, 0)
    pack_into("<H", extra, 62, 32767)
    pack_into("<H", extra, 90, page)
    # Keep the helper paired with the owner until the attack ends.
    pack_into("<I", extra, 52, 0x0c000000)
    e.write_bytes(at, main + extra)


def patrol(e, mailbox, me, at, card, number):
    # The tight landing only allows a short step. Keep the staircase clear.
    home, floor = (176, 393) if card == 5 else (432, 169)
    extra = at+188
    t = e.read(at + 0x80, "<H")
    if e.read(at + 62, "<h") <= 0 or e.read(at + 52) & 0x100:
        e.write_bytes(at, bytes(376))
        return
    if t < 30:
        prey = target(mailbox, me, home)
        e.write(at + 20, int(prey.x > home), "<H")
        if abs(prey.x-home) > 186 or abs(prey.y-floor) > 65:
            t = 0
    sign = 1 if e.read(at + 20, "<H") else -1
    x = home + min(9, t//3, (137-t)//3)*sign
    pose = t//5 % 6 + 1
    bx, by = x, floor
    extent, projectile = 0, 0
    if number == 118:
        # Telegraph for over half a second, extend, then leave the body open.
        if 30 <= t < 58:
            pose = 8 + (t-30)//4
        elif 58 <= t < 82:
            pose = 15 + (t-58)//3
            if 17 <= pose <= 21:
                bx = x + (34 if pose == 17 else 49)*sign
                by -= 2
                extent = 0x0618
        elif t >= 82:
            pose = 23 if t < 97 else 1
    else:
        # A discrete, rotating bone. The exposed thrower stays vulnerable.
        if 30 <= t < 60:
            pose = 7 + (t-30)//6
        elif 60 <= t < 100:
            pose = 12
            f = t-60
            bx += sign*(12 + (5*f)//2)
            by += (f*(f-36))//12 - 12
            extent, projectile = 0x0606, 21
            e.write(extra + 25, 4, "B")
            e.write(extra + 30, (sign*f*192) & 4095, "<H")
    for ent, xpos, ypos in ((at, x, floor), (extra, bx, by)):
        e.write(ent + 2, xpos-me.scroll_x, "<h")
        e.write(ent + 6, ypos-me.scroll_y, "<h")
    e.write(extra + 70, extent, "<H")
    e.write(extra + 60, int(bool(extent)), "<H")
    e.write(extra + 84, (0x8000 | BANK_ID) if projectile else 0, "<H")
    e.write(extra + 86, projectile, "<H")
    e.write(at + 86, pose, "<H")
    e.write(at + 0x80, (t+1) % 138, "<H")


class Visitors:
    def __init__(self, disc):
        self.disc = disc
        self.cache = {}
        self.surprises = surprises.Visits()
        self.rematch = False
        self.dream_guest = False
        self.rescue_guest = False
        self.followed = False
        self.keep = None
        self.leaving_lab = False
        self.gallery_return = None
        self.seen_double = False
        self.library_return = None
        self.library_room = None
        self.defense = None
        self.loaded = None

    def post_richter(self, e, mailbox, me):
        # A guest can inherit another player's automated walk and stop
        # short of the portal. Follow only after the shared rescue and
        # a real crossing. The floor loads as the player falls to y=1351.
        if self.followed or me.flip_x & FLIP_LOADING or not e.read("g_Settings", "<I", 0x30+4*14):
            return
        if e.read(mailbox.address+CMD) != mailbox.command_done():
            return
        for k in range(COOP_PARTNERS):
            if mailbox.partner_age(k) < 20:
                p = mailbox.partner_presence(k)
                if p.stage == 43 and p.flags & IN_PLAY:
                    mailbox.command(CMD_ARRIVE, 43, 16, 1728, 1184)
                    self.followed = True
                    break

    def tick(self, e, mailbox, me, size):
        # The new room ID can coexist with the previous frame counter
        # during a warp. Wait for the engine to finish loading the banks.
        if me.flip_x & FLIP_LOADING:
            return
        if (me.stage, me.room_id) == (60, 0) and me.room_frames:
            reverse.retire_death(e, me)
        if (me.stage, me.room_id) in reverse.LONG_FIGHTS and me.room_frames:
            reverse.reserve(e, me, size, body, IDLE)
        room = self.surprises.pick(e, me, ROOMS.get((me.stage, me.room_id)))
        if (me.stage, me.room_id) != (7, 88):
            self.rematch = False
        elif not self.rematch and me.room_frames:
            # NP3 11 is a single screen wide. Keep the native pickup and
            # retreat script, using the alternate HP specified by card 123.
            at = e.entity(88)
            if e.read(at+38, "<H") == 81 and e.read(at+58, "<H") == 254:
                self.rematch = True
                defs = e.read("g_api", "<I", 0x94)
                if (me.role != ROLE_GUEST and size in (2, 3) and
                        e.read(at+62, "<h") == e.read(defs+254*40+4, "<h")):
                    e.write(at+62, e.read(defs+280*40+4, "<h"), "<h")
        if room and room[0] == 71 and size == 3 and not e.read("g_Status", "B", 14) & 1:
            room = None
        # Soul of Bat marks the return from the lower Library. Latch the
        # choice until departure, including if a partner finds it mid-room.
        if room and room[0] in (35, 39):
            if self.library_room != me.room_id and me.room_frames:
                self.library_room = me.room_id
                self.library_return = bool(e.read("g_Status", "B") & 1)
            if room[0] == 35 and self.library_return:
                room = (37, room[1], room[2])
            elif room[0] == 39 and not self.library_return:
                room = None
        else:
            self.library_room = self.library_return = None
        if room and room[0] == 14:
            # The far end has to be mapped before entry. Never change an
            # existing fight just because a partner reaches the far end.
            if self.gallery_return is None and me.room_frames:
                self.gallery_return = bool(e.read("g_CastleMap", "B", 413) & 4)
            if self.gallery_return:
                room = (137, room[1], (1, 2, 3))
        else:
            self.gallery_return = None
        if room and room[0] == 138:
            if self.seen_double or not e.read("g_Status", "B") & 1:
                room = None
        elif self.loaded and self.loaded[0] == 138:
            self.seen_double = True
        # Suppress the rematch on the immediate exit, independent of how
        # long the player waits in the corridor or a stage takes to load.
        if me.room_frames and (me.stage, me.room_id) != (12, 24):
            self.leaving_lab = (me.stage, me.room_id) == (12, 128)
        if room and room[0] == 136 and (self.leaving_lab or not e.read("g_CastleFlags", "B", 132)):
            room = None
        # The Tin Man has 36 DEF in the inverted library. Apply the V5
        # introductory reduction only here, apart from any HP rewrites.
        defense = e.read("g_api", "<I", 0x94) + 264*40 + 10
        if room and room[0] == 9 and size == 3:
            if e.read(defense, "<h") == 36:
                e.write(defense, 8, "<h")
                self.defense = 36
        elif self.defense is not None:
            if e.read(defense, "<h") == 8:
                e.write(defense, self.defense, "<h")
            self.defense = None
        if room and room[0] == 110:
            if self.keep is None and me.room_frames:
                # Ultimate has seven more hand item counts before the body
                # inventory. Equipment follows the full status shift.
                glasses = (e.read("g_Status", "B", 0xcf+7+0x22) or
                           e.read("g_Status", "<I", 0x29c+e.status_shift()+8) == 0x22)
                self.keep = 111 if glasses else 110 if e.read("g_Status", "B", 13) & 1 else 0
            if not self.keep:
                room = None
            elif self.keep == 111:
                room = (111, room[1], (1, 2, 3))
        else:
            self.keep = None
        # Winning with the glasses splits BO6. The follower would otherwise
        # reload a fresh fight. Start the native castle movie (ending 0)
        # only after the rescue record is shared. Don't touch story flags.
        if me.stage != 24:
            self.rescue_guest = self.followed = False
        elif me.role == ROLE_GUEST:
            self.rescue_guest = True
        elif self.rescue_guest and e.read("g_Settings", "<I", 0x30+4*14):
            if e.read("g_GameStep") == 3 and e.read(0x800978b4, "B") == 0:
                e.write("g_GameState", 9)
                e.write("g_GameStep", 0)
            return
        if me.stage != 18:
            self.dream_guest = False
        elif me.role == ROLE_GUEST:
            self.dream_guest = True
        elif self.dream_guest and e.read("g_Settings", "<I", 0x30+4*9):
            # The scene splits the room. A follower can reload the pre-fight
            # dream with a fresh Succubus. Wait for the shared wake-up flag
            # before returning to the exact NO4 landing. Never grant an item.
            if e.read("g_CastleFlags", "B", 0xd4):
                if e.read(mailbox.address+CMD) == mailbox.command_done():
                    mailbox.command(CMD_ARRIVE, 9, 296, 128, 167)
                    self.dream_guest = False
            return
        if me.role == ROLE_GUEST and me.room_frames:
            # Resolve before restoring the original bank. The snapshot can
            # arrive after we preloaded a different visitor or no art at all.
            room = mirrored_room(e, (me.stage, me.room_id)) or room
        wave = waves.ROOMS.get((me.stage, me.room_id))
        if (me.stage, me.room_id) == (11, 16) and waves.guard_room(e, me, size, mailbox):
            from nightmare_garden import sealed
            if not sealed(e, me):
                wave = waves.KEEP
        if wave:
            room = (*wave[:2], (2, 3))
        table = e.read(API_BANKS)
        if self.loaded and (not room or self.loaded[0] != room[0]):
            if table == BANKS:
                table = self.loaded[1]
                e.write(API_BANKS, table)
            self.loaded = None
        if not room or not me.room_frames:
            return
        card, original, sizes = room
        if wave:
            if table not in (original, BANKS):
                return
            if size not in sizes and e.read(e.entity(waves.control(card))+120) != waves.TAG:
                return
            key = card, original, 0
            if self.loaded != key or table != BANKS:
                if key not in self.cache:
                    self.cache[key] = PairArt(self.disc, card, waves.pair(card))
                self.cache[key].load(e, original)
                e.write_bytes(IDLE, pack("<II", 0x03e00008, 0))
                if card != 135 and card not in waves.BATTLES:
                    waves.install(e, card, IDLE)
                self.loaded = key
            if card in waves.BATTLES:
                waves.inverted(e, me, mailbox, size, wave, self.cache[key], body, target, MARK)
                return
            if card == 135:
                waves.guard(e, me, mailbox, size, self.cache[key], body, target, MARK)
                return
            waves.update(e, me, mailbox, size, wave, self.cache[key], body, target, IDLE, MARK)
            if card == 127 and e.read(e.entity(waves.control(card))+120) == waves.TAG and e.read(e.entity(waves.control(card))+waves.NEXT, "B"):
                self.surprises.gaibon = True
            return
        if card in (110, 111):
            # Both ends can be in view on different clients. Load both
            # banks and reserve a different hitbox for each encounter.
            if table not in (original, BANKS):
                return
            def resident(k):
                root = e.entity(TARGETS[k][2])
                if e.read(root+120) == MARK and e.read(root+40) == IDLE:
                    return e.read(root+124, "<H")
                # All three partner slots can still be inside the age
                # window. Never predict a fourth-player bank in that case.
                if size in (2, 3) or (size == 1 and k == 111):
                    source = 144 if size == 1 else k
                    return ENCOUNTERS[source][3][size-1][0][0]
                return None

            who, side = resident(card), resident(112)
            if not (who or side):
                return
            key = card, original, (who, side)
            if key != self.loaded or table != BANKS:
                # A disconnection can leave only the side fight alive.
                who = who or 188
                if who not in self.cache:
                    self.cache[who] = EnemyArt(self.disc, who)
                main = self.cache[who]
                if len(main.poses) > 3100:
                    raise ValueError("Keep bank overlap")
                main.load(e, original, 76)
                if side:
                    if ("side", side) not in self.cache:
                        self.cache["side", side] = EnemyArt(self.disc, side, secondary=True)
                    self.cache["side", side].load(e, original, 82)
                e.write_bytes(IDLE, pack("<II", 0x03e00008, 0))
                self.loaded = key
            if side:
                self.spawn(e, mailbox, me, size, 112, original, (2, 3), BANKS)
        self.spawn(e, mailbox, me, size, card, original, sizes, table)

    def spawn(self, e, mailbox, me, size, card, original, sizes, table):
        if card == 124:
            if size not in sizes and e.read(e.entity(208)+0xa8) != arena.TAG:
                return
            key = card, original, 0
            if self.loaded != key or table != BANKS:
                if table not in (original, BANKS):
                    return
                if "arena" not in self.cache:
                    self.cache["arena"] = arena.ArenaArt(self.disc)
                self.cache["arena"].load(e, original)
                e.write_bytes(IDLE, pack("<II", 0x03e00008, 0))
                self.loaded = key
            if me.role != ROLE_GUEST:
                arena.update(e, me, mailbox, size, body, target, IDLE, MARK)
            return
        _, _, slot, kind, before, *_ = (reverse.TARGETS[card] if card in reverse.TARGETS else TARGETS[116 if card == 145 else card])
        if card == 146:
            slot = self.surprises.soldier(e, MARK)
            if not slot:
                return
        at = e.entity(slot)
        active = e.read(at + 0x78) == MARK and e.read(at + 40) == IDLE
        patrol_room = card in encounters.PLACEMENTS
        if (patrol_room or card in (0, 5, 22)) and me.role != ROLE_GUEST:
            # The camera can cull the root first. Retire its strike with it,
            # even on the frame the room changes authority.
            helper = encounters.companion(at, card)
            present = e.read(helper + 0x78) == MARK and e.read(helper + 40) == IDLE
            if card == 86 and not active and e.read(at+376+0x78) == MARK:
                e.write_bytes(at+376, bytes(188))
            if present and not active:
                count = 3 if e.read(helper+124, "<H") in (136, 138) else 1
                e.write_bytes(helper, bytes(188*count))
            elif active and not present:
                e.write_bytes(at, bytes(188))
                return
        if active:
            number = e.read(at + (0x7c if patrol_room else 58), "<H")
        elif size in sizes and card in reverse.SWAPS:
            number = reverse.SWAPS[card][5][size-1]
        elif size in sizes:
            source = {86: 142, 98: 143, 111: 144}.get(card, card) if size == 1 else card
            if card == 98 and size == 2 and e.read("g_Settings", "<I", 0x30+4):
                # After Olrox the duplicate takes over the duo detour.
                source = 143
            number = ENCOUNTERS[source][3][size-1][0][0]
        else:
            return
        page = 76 if card == 22 else 80
        if patrol_room:
            page = encounters.PLACEMENTS[card][2]
        art_id = 41 if number == 40 else number
        key = card, original, art_id
        if card not in (110, 111, 112) and (table != BANKS or self.loaded != key):
            if table not in (BANKS, original):
                return
            if art_id not in self.cache:
                self.cache[art_id] = (arena.ArenaArt(self.disc, double_page=page) if number in (253, 372)
                                      else EnemyArt(self.disc, art_id))
            if number in (253, 372):
                self.cache[art_id].load(e, original)
            else:
                self.cache[art_id].load(e, original, page)
            e.write_bytes(IDLE, pack("<II", 0x03e00008, 0))
            self.loaded = key
        if me.role == ROLE_GUEST:
            return
        patrols.separate(e, card, number)
        if not active:
            if card == 77 and number == 233:
                # Require the two players to have reached the chamber.
                if not any(mailbox.partner_age(i) < 20 and
                           mailbox.partner_presence(i).room == me.room and
                           mailbox.partner_presence(i).y >= 110
                           for i in range(COOP_PARTNERS)) or me.y < 110:
                    return
            if e.read(at + 38, "<H") != kind or e.read(at + 58, "<H") != before:
                return
            if patrol_room:
                if not encounters.available(e, at, card):
                    return
                encounters.init(e, at, card, number, body)
            elif card == 0:
                if e.read(at + 50, "<H") != 9 or e.read(at + 188 + 38, "<H") not in (0, 75):
                    return
                duelist(e, at, 1408)
            elif card in (5, 22):
                if e.read(at + 188 + 38, "<H"):
                    return
                skeleton(e, at, card, number, page)
            else:
                flier(e, at, card, number)
        if patrol_room:
            if card == 86:
                caves.entourage(e, me, at, body, MARK)
            if number == 41 and (e.read(at+62, "<h") <= 0 or e.read(at+52) & 256):
                number = 40
                encounters.init(e, at, card, number, body)
            prey = target(mailbox, me, encounters.PLACEMENTS[card][0])
            encounters.update(e, me, at, card, number, prey)
        elif card == 0:
            fight(e, mailbox, me, at)
        elif card in (5, 22):
            patrol(e, mailbox, me, at, card, number)
        else:
            fly(e, mailbox, me, at, card, number)
