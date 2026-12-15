"""Garden transport. Keep the current character and castle in the same core."""
from math import sin
from struct import pack, pack_into, unpack

from experiments.cinzas.jardim import Garden, B, ROOM_CLUTS, assets, rooms, place, stage, Encounter, Combat
from experiments.cinzas.scene import FIRST, CAPACITY
from experiments.cinzas import ritual, wings, mechanisms
from experiments.cinzas.wing_combat import Ensemble
from experiments.cinzas.reflection import invert

NORMAL = rooms + wings.ROOMS
REVERSE = [rooms[0]] + [invert(r) for r in rooms[1:]] + [wings.reverse(r) for r in wings.ROOMS]
from experiments.cinzas.garden_moves import PlayerInput, ActorState, STATE_SIZE
from link.mailbox import (CMD, CMD_ARRIVE, FLIP_LOADING, IN_PLAY, ROLE_GUEST, COOP_PARTNERS, CUTSCENE, BUSY, DEAD)
from nightmare_visitors import body
import nightmare_journey as journey

# A curtain in NO3 and the brass door next to the NZ0 furnace.
ENTRY = {(65, 16): (596, 183, 1), (7, 16): (596, 183, 1), (12, 80): (660, 151, 9),
         (39, 16): (1630, 183, 1), (44, 40): (128, 167, 9)}
# Raised doors leave the original floor open for through traffic.
EXTRA = {
    (2,48): (389,167,13), (34,48): (358,183,13),
    (13,24): (299,135,18), (45,24): (299,183,18),
    (9,72): (368,183,21), (41,72): (362,183,21),
    (1,72): (612,167,27), (33,72): (621,167,27),
    (11,16): (1526,1935,37), (43,16): (192,135,37),
}
ENTRY.update(EXTRA)
RETURN = {1: (65, 16, 596, 180), 9: (12, 80, 660, 128)}
BACK = {1: (39, 16, 1630, 180), 9: (44, 40, 128, 156)}
TAG = 0x47444e31
CONTROL = 151
STAGE_SPAWNER = 0x80180008
# Survives a core savestate. Never borrow castle flags or inventory slots.
BACKUP = B+0x3100
PROGRESS = B+0x3400
KEY_TAG = 0x48455242
PAD = ((0x1000, "up"), (0x4000, "down"), (0x8000, "left"), (0x2000, "right"), (0x40, "cross"))


# A pointed arch in mint glass. Use untextured TILEs so no original
# palette or sprite data needs to change at the entrance.
SIGN, COUNT = 840, 34
SIGN_TAG = b"ASHG"


def sign(e, x=0, y=0, clock=None, down=False):
    buf = bytearray(e.read_bytes("g_PrimBuf", 52*COUNT, 52*SIGN))
    for j in range(COUNT):
        start = 52*j
        if buf[start+7] == 1 and buf[start+40:start+44] == SIGN_TAG:
            buf[start:start+52] = bytes(52)
    free = iter(j*52 for j in range(COUNT) if not buf[j*52+7])

    def pixel(dx, dy, w, h, color):
        a = next(free, None)
        if a is None:
            return
        pack_into("<4BhhBB", buf, a+4, *color, 1, x+dx, y+dy, w, h)
        pack_into("<H", buf, a+38, 175)
        buf[a+40:a+44] = SIGN_TAG
        pack_into("<H", buf, a+50, 4)

    if clock is not None:
        stone, brass = (69, 85, 92), (211, 163, 94)
        glint = (147, 235 + int(17*sin(clock/14)), 204)
        if down:  # The sealed stairs still indicate which way to retreat.
            for i in range(-4, 5):
                pixel(i, -56-abs(i), 1, 2, glint)
            pixel(0, -64, 1, 8, glint)
        else:
            # Two carved jambs, pointed arch and an illuminated sill. Leave the
            # centre transparent so the silhouette remains legible while crossing.
            for d in (-1, 1):
                for k in range(5):
                    pixel(d*(k*4+2)-2, -68+k*3, 4, 4, brass if k==0 else stone)
                pixel(d*18-2, -53, 4, 51, stone)
                pixel(d*16, -51, 1, 48, glint)
                for h in (-55, -6):
                    pixel(d*18-4, h, 8, 5, stone)
                    pixel(d*18-4, h, 8, 1, brass)
            pixel(-20, -2, 40, 2, brass)
            pixel(-15, -3, 30, 1, glint)
            pixel(-2, -65, 4, 5, glint)
            for i in range(6):
                t = (clock+17*i)%90
                pixel(int(13*sin(i*2+t/18)), -5-t*3//5, 1, 2, glint)
    e.write_bytes("g_PrimBuf", bytes(buf), SIGN*52)


def journal(key):
    return PROGRESS + (16 if 32 <= key[0] < 64 else 0)


# Two independent 20-bit records per castle. Only the objective bits leave
# the core. The transient animation clock, room number and lift never do.
def progress(e, earned=0):
    result = 0
    for offset in (0, 16):
        shift = 20 if offset else 0
        addr = PROGRESS + offset
        field = (earned >> shift) & 0xfffff
        if e.read(addr) == TAG:
            field |= (e.read(addr+8, 'B') & 15) | ((e.read(addr+12) & 65535) << 4)
        if field:
            if e.read(addr) != TAG:
                e.write(addr, TAG)
                e.write(addr+4, 0)
            e.write(addr+8, field & 15, 'B')
            e.write(addr+12, field >> 4)
        result |= field << shift
    if earned & journey.KEY:
        e.write(PROGRESS+32, KEY_TAG)
    if e.read(PROGRESS+32) == KEY_TAG:
        result |= journey.KEY
    return result


def at_stairs(me):
    return (me.stage, me.room_id) == (11, 16) and 1024 <= me.x <= 1516 and 768 <= me.y <= 1016


def sealed(e, me, story=False):
    # Never relock a cleared castle or intercept a cutscene or the lower Keep.
    if not at_stairs(me) or e.read("g_Settings", "<I", 0x30 + 4*14):
        return False
    needed = wings.AWARDS[0] | wings.AWARDS[1] | wings.AWARDS[3]
    if story:
        return bool(journey.next_step(progress(e)))
    return not (e.read(PROGRESS) == TAG and (e.read(PROGRESS+12) & needed) == needed)


def hold_stairs(e, me):
    if me.x < 1136:
        player = e.entity(0)
        dx = 1136 - me.x
        e.write(player+2, e.read(player+2, "<h")+dx, "<h")
        e.write("g_PlayerX", e.read("g_PlayerX", "<i")+dx, "<i")
        if e.read(player+8, "<i") < 0:
            e.write(player+8, 0, "<i")


class Expedition(Garden):
    def __init__(self, e, mailbox, key, size, flags, mirror=False, story=False, start=None):
        self.e, self.mailbox, self.key, self.size = e, mailbox, key, size
        self.inverted = 32 <= key[0] < 64
        self.layout = REVERSE if self.inverted else NORMAL
        self.seals = e.read(journal(key)+12) if e.read(journal(key)) == TAG else 0
        self.harm, self.flags = True, flags
        self.opened, self.visited = set(), set()
        if flags & ritual.WON:
            self.opened.add("tomb")
        if flags & 4:
            self.opened.add("mirror")
        self.notice = self.message = self.last_hit = ""
        self.grace = self.message_time = 0
        self.leaving = self.exit_wait = 0
        self.remaining = mechanisms.MIDNIGHT
        self.edge_ready = False
        self.mirror = mirror
        self.party = None
        self.previous = {}
        self.cluts = e.read_bytes('g_ClutIds', 512)
        self.callback = e.read(0x8003c77c)
        self.origin = e.read_bytes('g_Tilemap', 76)
        self.ctrl = e.entity(CONTROL)
        self.serial = 0
        self.story = story and not self.inverted
        self.start = e.read(self.ctrl+147, "B") if mirror else start
        if not self.start:
            self.start = ENTRY.get(key, journey.PEDESTALS.get(key))[2]
        if e.read("g_Tilemap") == B and e.read(BACKUP) == TAG:
            self.callback = e.read(BACKUP+4)
            self.origin = e.read_bytes(BACKUP+8, 76)
            self.cluts = e.read_bytes(BACKUP+84, 512)
        else:
            e.write_bytes(BACKUP, pack("<II", TAG, self.callback) + self.origin + self.cluts)
            e.write(BACKUP+616, e.read(STAGE_SPAWNER))
        # WidescreenStage also calls the overlay header directly when
        # partner cameras separate. The corridor must stay asleep there too.
        e.write(STAGE_SPAWNER, B+0x3000)
        if self.story and key in journey.PEDESTALS and e.read("g_Tilemap") != B:
            journey.clear_overlay(e)
        if mirror:
            return
        # The co-op engine shares encounters over the whole room. A passive
        # anchor keeps both cameras connected past the normal distance cutoff.
        raw = body(e, 64, 253 if size > 1 else 5, 0)
        pack_into('<I', raw, 40, B+0x3000)
        pack_into('<I', raw, 52, 0x0c000000)
        pack_into('<HH', raw, 60, 0, 32767)
        pack_into('<I', raw, 120, TAG)
        e.write_bytes(self.ctrl, raw)
        e.write(self.ctrl+146, size, "B")
        e.write(self.ctrl+147, self.start, "B")

    def decorate_room(self):
        intro = self.key[0] == 65 or (self.story and self.start == 1 and not self.flags & ritual.WON)
        self.room = dict(self.room, intro=intro, origin=self.start)
        if self.story and self.idx in (2, 6):
            self.room["needs_key"] = not progress(self.e) & journey.KEY
        if self.story and self.idx == 19:
            if self.start == 19:
                # Jump through the portrait. The left edge leads back to the library.
                self.room["doors"] = [("d", 64, "Biblioteca")]
            elif not progress(self.e) & journey.WATER:
                self.room["links"] = []

    def load(self, idx, x=None, y=None, keep=False):
        e = self.e
        if hasattr(self, "idx"):
            e.write_bytes("g_PrimBuf", bytes(52*(FIRST+CAPACITY-832)), 52*832)
        self.idx, self.room = idx, self.layout[idx]
        self.visited.add(idx)
        self.width, self.height = self.room['w']*256, self.room['h']*256
        self.decorate_room()
        self.notice, self.message_time = '', 0
        self.wait_release, self.lock, self.lift = True, 30, None
        self.edge_ready = False
        stage(e, self.room, campaign=True, mirror=self.mirror)
        left, top = e.read('g_Tilemap', 'i', 44), e.read('g_Tilemap', 'i', 48)
        e.write('g_Tilemap', left+self.room['w']-1, 'i', 52)
        e.write('g_Tilemap', top+self.room['h']-1, 'i', 56)
        if not x and "zone" in self.room:
            x = wings.landing(self.room)
        x = x or (128 if idx == 1 or self.inverted else 384)
        y = y or 199
        place(e, x, y, max(0, min(x-128, self.width-256)), max(4, min(y-128, self.height-257)))
        self.encounter = Encounter(e, assets, self.room)
        self.start_combat(self.mirror)
        if not self.mirror:
            e.write(self.ctrl+124, idx, 'B')
            e.write_bytes(self.ctrl+128, pack("<4h", x, y, 0, 0))

    def start_combat(self, mirror):
        if 'zone' in self.room:
            self.combat = Ensemble(self.e, assets, self.room, B+0x3000, self.size, mirror, self.seals)
        else:
            self.combat = Combat(self.e, assets, self.room, B+0x3000, self.encounter.flowers, self.size, mirror)

    def resume(self):
        e = self.e
        idx = e.read(self.ctrl+124, 'B')
        if not 1 <= idx < len(self.layout):
            return False
        self.idx, self.room = idx, self.layout[idx]
        self.width, self.height = self.room["w"]*256, self.room["h"]*256
        self.decorate_room()
        self.lock, self.wait_release, self.lift = 15, True, None
        self.opened = {v for i, v in enumerate(("mirror", "tomb")) if e.read(self.ctrl+126, "B") & 1<<i}
        e.write_bytes("g_PrimBuf", bytes(52*(FIRST+CAPACITY-832)), 52*832)
        self.encounter = Encounter(e, assets, self.room)
        self.remaining = e.read(self.ctrl+138,'H') or mechanisms.MIDNIGHT
        self.start_combat(True)
        self.combat.clock = e.read(self.ctrl+136, "H")
        if 'zone' in self.room:
            self.combat.restore(e)
        for j, state in enumerate(getattr(self.combat, 'states', ())):
            at = e.entity(88+2*j)
            if state and e.read(at+120, "B") == state.kind:
                self.combat.states[j] = ActorState.unpack(e.read_bytes(at+120, STATE_SIZE))
        if e.read(BACKUP+600):
            dest, x, y, tx, ty, t, up = unpack("<B5hB", e.read_bytes(BACKUP+604, 12))
            self.lift = dest, x, y, tx, ty, t, "u" if up else "d"
        return True

    def checkpoint(self):
        self.serial = (self.serial+1) & 0xffffffff
        self.e.write_bytes(journal(self.key), pack("<IIB3xI", TAG, self.serial, self.flags, self.seals))
        if self.lift:
            self.e.write_bytes(BACKUP+600, pack("<IB5hB", 1, *self.lift[:-1], self.lift[-1] == "u"))
        else:
            self.e.write(BACKUP+600, 0)

    def exits(self):
        doors = super().exits()
        if doors.get("up") in (19, 29) and self.idx in (19, 29):
            del doors["up"]  # The village painting is crossed like an exterior door.
        if self.flags & ritual.ALL != ritual.ALL or self.room.get("needs_key"):
            doors = {k: v for k, v in doors.items() if v != 12}
        if not self.flags & ritual.WON:
            doors = {k: v for k, v in doors.items() if not (self.idx == 12 and v == 2)}
        return {k:v for k,v in doors.items() if wings.allowed(v,self.seals)}

    def depart(self, dest):
        if self.size > 1 and not self.mirror and not self.exit_wait:
            self.exit_wait = 20
            self.e.write(self.ctrl+127, dest, 'B')
            return
        self.finish(dest)

    def finish(self, dest):
        e, mailbox = self.e, self.mailbox
        if e.read(mailbox.address+CMD) != mailbox.command_done():
            return
        e.write_bytes('g_Tilemap', self.origin)
        e.write_bytes('g_ClutIds', self.cluts)
        e.write(0x8003c77c, self.callback)
        e.write(STAGE_SPAWNER, e.read(BACKUP+616))
        e.write_bytes('g_PrimBuf', bytes(52*(FIRST+CAPACITY-832)), 52*832)
        e.write_bytes(e.entity(64), bytes(128*188))
        pedestal = journey.PEDESTALS.get(self.key)
        if self.story and pedestal and dest == self.start == pedestal[2]:
            target = (*self.key, pedestal[0], pedestal[1] - 4)
        elif self.story and dest == 37:
            x, y, _ = journey.OBSERVATORY
            target = (*journey.KEEP, x, y-4)
        elif self.key in EXTRA or dest in (13, 18, 21, 27, 37):
            dest_key = next(k for k,(_,_,idx) in EXTRA.items()
                            if idx == dest and (32 <= k[0] < 64) == self.inverted)
            x, y, _ = EXTRA[dest_key]
            target = (*dest_key, x, y-4)
        elif self.inverted:
            target = BACK[dest]
        else:
            target = RETURN[dest]
            if dest == 1 and self.key[0] != 65:
                target = (7, *target[1:])
        mailbox.command(CMD_ARRIVE, *target)
        self.leaving = dest

    def clamp(self, px, py):
        e = self.e
        for v, lo, hi, off, key in ((px, 16, self.width-16, 0, 'g_PlayerX'),
                                     (py, 49, self.height-31, 4, 'g_PlayerY')):
            delta = max(lo, min(hi, v))-v
            if delta:
                e.write('g_Entities', e.read('g_Entities', 'i', off)+delta*65536, 'i', off)
                e.write('g_Entities', 0, 'i', off+8)
                e.write(key, v+delta, 'i')

    def frame(self, me):
        e = self.e
        # The native palette animation can rotate the underlying corridor's
        # indices between frames, even when the Garden texture is unchanged.
        if e.read_bytes("g_ClutIds", 512) != ROOM_CLUTS:
            e.write_bytes("g_ClutIds", ROOM_CLUTS)
        self.mirror = me.role == ROLE_GUEST
        if self.mirror:
            dest = e.read(self.ctrl+127, "B")
            self.seals = e.read(self.ctrl+140)
            self.remaining = e.read(self.ctrl+138,'H') or mechanisms.MIDNIGHT
            if dest in RETURN or dest in (13,18,19,21,27,37):
                self.exit_wait += 1
                if self.exit_wait >= 18:
                    self.finish(dest)
                return
            idx = e.read(self.ctrl+124, "B")
            if not 1 <= idx < len(self.layout):
                return
            if getattr(self, "idx", None) != idx:
                self.load(idx, e.read(self.ctrl+128,"h"), e.read(self.ctrl+130,"h"))
            else:
                self.clamp(me.x, me.y)
            self.flags = e.read(self.ctrl+125, "B")
            self.opened = {v for i,v in enumerate(("mirror", "tomb")) if e.read(self.ctrl+126,"B") & 1<<i}
            lift = None
            if e.read(self.ctrl+132, "h"):
                x, y = e.read(self.ctrl+132, "h"), e.read(self.ctrl+134, "h")
                place(e, x, y-25, max(0,min(x-128, self.width-256)), max(4,min(y-153,self.height-257)))
                e.write("g_Player", 1, "I", 0x350)
                e.write("g_Player", 1, "I", 0x354)
                lift = x, y
            if 'zone' in self.room:
                self.combat.seals = self.seals
                self.combat.remaining = self.remaining
            self.combat.mirror(e, e.snapshot(), self.flags, e.read(self.ctrl+136, "H"), lift)
            return
        if self.exit_wait:
            self.exit_wait -= 1
            if not self.exit_wait:
                self.finish(e.read(self.ctrl+127, "B"))
            return
        if self.size > 1:
            group = []
            for k in range(-1, COOP_PARTNERS):
                if k >= 0 and self.mailbox.partner_age(k) >= 20:
                    continue
                p = me if k < 0 else self.mailbox.partner_presence(k)
                if p.room != me.room or p.flags & DEAD or not p.flags & IN_PLAY:
                    continue
                x, y = self.previous.get(k, (p.x,p.y))
                group.append(PlayerInput(p.x,p.y+25,p.x-x,p.y-y,1,1))
                self.previous[k] = p.x,p.y
            self.party = tuple(group[:3]) or None
        buttons = e.read('g_pads', 'H')
        pad = '+'.join(name for mask, name in PAD if buttons & mask)
        s = e.snapshot()
        px, py = s['world_x'], s['world_y']
        self.clamp(px, py)
        if self.room.get("zone")==2 and self.seals & 0x700 != 0x700 and not self.lift:
            self.remaining -= 1
            if self.remaining <= 0:
                self.remaining = mechanisms.MIDNIGHT
                self.load(29,672 if self.inverted else 96,199)
                self.e.write(self.ctrl+138,self.remaining,'H')
                return
            self.combat.remaining = self.remaining
        # The outside edge is opposite the corridor leading deeper inside.
        # Release the approach direction first so a held stick cannot bounce back.
        exit_right = ritual.exit_right(self.idx, self.inverted)
        outward = 0x2000 if exit_right else 0x8000
        if not buttons & outward:
            self.edge_ready = True
        if not self.lock and not self.lift:
            edge = self.width - px if exit_right else px
            if self.edge_ready and edge <= 34 and buttons & outward and py > 150:
                garden = self.idx == 1 or (self.idx == 9 and not self.room.get("intro"))
                wing = self.idx in (13, 18, 21, 27, 37)
                if (garden or self.idx == self.start == 19 or
                        (wing and (self.idx == self.start or self.seals & wings.AWARDS[self.room["zone"]]))):
                    self.depart(self.idx)
                    return
            # A running leap across the village square must not pull the party
            # into the painting. Jump vertically inside its frame.
            if self.idx in (19, 29) and not buttons & 0xa000:
                for link in self.room["links"]:
                    if link["to"] not in (19, 29):
                        continue
                    if (abs(px-link["x"]) <= 18 and 26 <= link["y"]-py-25 <= 86
                            and e.read(e.entity(0)+44, "H") in (3, 4)):
                        self.enter(link["to"])
                        return
            if 'zone' in self.room and not self.wait_release:
                origin = self.start
                if (self.idx in (13,18,21,27,37) or self.idx == origin == 19) and wings.door(self.room,px,py,buttons):
                    # Cross-castle shortcuts only after winning that wing.
                    if self.idx == origin or self.seals & wings.AWARDS[self.room['zone']]:
                        self.depart(self.idx)
                        return
                if buttons & 0x1000:
                    warp = mechanisms.shortcut(self.room,px,py+25,self.seals)
                    if warp:
                        target, wx, feet = warp
                        self.load(target,wx,feet-25)
                        return
                    bit = wings.site(self.room,px,py+25)
                    if bit and not self.seals & bit:
                        self.seals |= bit
                        self.combat.seals = self.seals
                        self.wait_release = True
            if self.inverted and abs(px-128) <= 34 and py > 157:
                if self.idx == 1 and buttons & 0x1000 and not self.wait_release:
                    self.depart(1)
                    return
                if self.idx == 9 and buttons & 0x4000:
                    self.depart(9)
                    return
            if not self.inverted and self.idx == 1 and abs(px-128) <= 34 and buttons & 0x4000 and py > 157:
                self.depart(1)
                return
            # NO3 is the initial run. Do not let a visit to the Garden
            # bypass Death or return a later player to the intro overlay.
            if (not self.inverted and self.idx == 9 and not self.room["intro"] and abs(px-384) <= 34 and
                    buttons & 0x1000 and not self.wait_release):
                self.depart(9)
                return
        self.tick(pad, advance=False)
        if not self.leaving:
            if 'zone' in self.room:
                self.seals = self.combat.seals
            e.write(self.ctrl+138,self.remaining,"H")
            e.write(self.ctrl+140, self.seals)
            bits = int("mirror" in self.opened) | 2*int("tomb" in self.opened)
            e.write_bytes(self.ctrl+125, bytes((self.flags, bits)))
            now = e.snapshot()
            x, y = (now['world_x'],now['world_y']+25) if self.lift else (0,0)
            e.write_bytes(self.ctrl+132, pack('<hhH', x, y, self.combat.clock & 65535))


class Portal:
    def __init__(self):
        self.story = False
        self.hint = ""
        self.run = None
        self.cooldown = self.flags = self.approach = 0
        self.previous = None
        self.visible = False
        self.stairs = False

    def tick(self, e, mailbox, me, size):
        key = me.stage, me.room_id
        if self.previous and self.previous[0] != key:
            self.previous = None
            self.approach = 0
        self.stairs = False
        self.hint = ""
        entry = ENTRY.get(key)
        bits = 0
        if self.story:
            entry = journey.entrance(key, me.x, entry)
            bits = progress(e)
            if not me.flip_x & FLIP_LOADING and e.read("g_StageId", "H") == me.stage:
                updated = journey.synchronize(e, key, bits)
                if updated != bits:
                    bits = progress(e, updated)
        if self.visible and (not entry or e.read("g_Tilemap") == B or me.flip_x & FLIP_LOADING):
            sign(e)
            self.visible = False
        if self.run and (self.run.key != key or e.read('g_Tilemap') != B):
            self.run = None
            self.previous = None
            self.approach = 0
        if self.cooldown:
            self.cooldown -= 1
        if not entry:
            return False
        if (me.flip_x & FLIP_LOADING or me.flags & (CUTSCENE | BUSY | DEAD) or
                not me.flags & IN_PLAY or not me.room_frames or e.read('g_GameEngineStep') != 1):
            return self.run is not None
        if e.read("g_Tilemap") == B and e.read(BACKUP) == TAG:
            if not self.run or self.run.serial != e.read(journal(key)+4):
                slot = e.entity(CONTROL)
                if e.read(slot+120) == TAG:
                    self.run = Expedition(e, mailbox, key, e.read(slot+146, "B"),
                                          e.read(slot+125, "B"), mirror=True, story=self.story)
                    if not self.run.resume():
                        self.run = None
                        return False
        elif not self.run:
            self.flags = e.read(journal(key)+8, "B") if e.read(journal(key)) == TAG else 0
        if not self.cooldown and not self.run and me.role == ROLE_GUEST and e.read(e.entity(CONTROL)+120) == TAG:
            self.run = Expedition(e, mailbox, key, size, self.flags, mirror=True, story=self.story)
        if self.run:
            self.run.frame(me)
            self.flags = self.run.flags
            self.run.checkpoint()
            if self.run.idx in (19, 29) and self.run.room["links"]:
                self.hint = "Pule na vertical dentro da moldura para atravessar."
            if self.run.story and self.run.idx <= 12 and not bits & journey.KEY:
                self.hint = "Jardim · A chave do livreiro (500 G) abre a nave da Jardineira."
            if self.run.leaving:
                self.run = None
                self.cooldown = 180
            return True
        if sealed(e, me, self.story):
            self.stairs = True
            hold_stairs(e, me)
            sign(e, 1120-me.scroll_x, 976-me.scroll_y, me.frame, down=True)
            self.visible = True
            return False
        x, y, idx = entry
        pedestal = self.story and (entry == journey.PEDESTALS.get(key) or entry == journey.OBSERVATORY)
        # Short clearances in the clockwork and under the old Keep bridge.
        rise = 0 if pedestal else (12 if idx in (18, 37) else 48)
        if self.story and not (32 <= key[0] < 64):
            near = abs(me.x-x) < 104 and abs(me.y-y) < 70
            allowed = journey.available(key, entry, bits)
            if near and not self.cooldown:
                if not allowed:
                    self.hint = journey.next_step(bits)
                elif pedestal:
                    self.hint = journey.HINTS[idx]
                else:
                    self.hint = "Salte pelo arco para entrar. Continue pelo chão para passar."
            if allowed and near and size > 1 and not self.cooldown:
                self.hint = ("Aguarde o guia desta sala atravessar o arco." if me.role == ROLE_GUEST
                             else "Você guia o grupo. " + self.hint)
            if not allowed:
                if self.visible:
                    sign(e)
                    self.visible = False
                self.previous = None
                self.approach = 0
                return False
        if -20 < x-me.scroll_x < 276 and -20 < y-me.scroll_y < 310 and not self.cooldown:
            sign(e, x-me.scroll_x, y+25-rise-me.scroll_y, me.frame)
            self.visible = True
        elif self.visible:
            sign(e)
            self.visible = False
        buttons = e.read("g_pads", "H")
        # Remember takeoff and bat release through the fall. A spawn, save load
        # or return to the same pedestal must never count as an approach.
        self.approach = 78 if buttons & 0xa840 else max(0, self.approach - 1)
        previous = self.previous
        self.previous = (key, idx, me.x, me.y)
        if (me.role == ROLE_GUEST or size > 3 or self.cooldown or abs(me.x-x) > 19 or
                not previous or previous[:2] != (key, idx) or e.read(e.entity(CONTROL)+38, 'H')):
            return False
        dx, dy = me.x-previous[2], me.y-previous[3]
        toward = abs(me.x-x) < abs(previous[2]-x)
        walking = toward and 0 < abs(dx) <= 6 and buttons & (0x2000 if dx > 0 else 0x8000)
        step = e.read(e.entity(0)+44, "H")
        if step not in (0, 1, 2, 3, 4):
            return False
        jumping = self.approach and step in (3, 4) and -10 <= dy < 0
        if pedestal:
            # Enter on foot or on landing, not while flying above the doorway.
            landed = self.approach and 0 < dy <= 10 and previous[3] < y
            if abs(me.y-y) > 5 or not (walking or landed or jumping):
                return False
        elif not (rise-12 < y-me.y <= rise+35 and (jumping or walking)):
            return False
        if size > 1:
            here = sum(mailbox.partner_age(k) < 20 and mailbox.partner_presence(k).room == me.room
                       and mailbox.partner_presence(k).role == ROLE_GUEST for k in range(COOP_PARTNERS))
            if here != size-1:
                self.hint = "Reúna o grupo nesta sala e atravesse o arco."
                return False
        self.previous = None
        self.approach = 0
        sign(e)
        self.visible = False
        self.run = Expedition(e, mailbox, key, size, self.flags, story=self.story, start=idx)
        self.run.load(idx)
        self.run.checkpoint()
        return True
