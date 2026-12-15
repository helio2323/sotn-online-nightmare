"""Native hit boxes and the small pose record sent by the room authority."""

from dataclasses import dataclass
from math import sin
from struct import Struct, iter_unpack, pack_into

from . import mechanisms, ritual, wings
from .combat import box
from .garden_moves import Rect, second_life
from .scene import Scene, install

# Flier, keeper, boss, ranged. Each row is one wing.
STATS = (
    ((48, 14), (115, 18), (980, 26), (62, 16)),
    ((65, 19), (142, 23), (1350, 30), (82, 21)),
    ((80, 22), (165, 24), (1550, 32), (88, 21)),
    ((100, 24), (195, 27), (2020, 35), (132, 24)),
)
FRAMES = {1: (40, 38, 0), 2: (52, 58, 38), 4: (46, 48, 96), 3: (80, 80, 144)}
STATE = Struct("<BhhbHhhBB4h")
IDLE, WARNING, STRIKE, DEAD, REBIRTH = range(5)
REBIRTH_TICKS = 108


def stats(zone, kind, size, reverse):
    hp, attack = STATS[zone][kind - 1]
    if reverse:
        hp = hp * 2 + (480 if kind == 3 else 64)
        attack += 18
    return hp * ((1, 3, 6)[size - 1] if kind == 3 else size), (
        attack * (size + 1) + 1
    ) // 2


EMPTY = Rect(0, 0, 0, 0)


def patrol_limits(room, home):
    """Flat part of the keeper's own ledge. A ramp or doorway ends the patrol."""
    kind, x, feet = home
    if kind != 2:
        return None
    lo, hi = 16, room["w"] * 256 - 16
    for col, row, count, *_ in room["blocks"] + room["ramps"]:
        left, right = col * 16, (col + count) * 16
        if left <= x < right and row * 16 == feet:
            lo, hi = left, right
            break
        if row * 16 < feet:
            if right <= x:
                lo = max(lo, right)
            elif left > x:
                hi = min(hi, left)
    return max(lo + 14, x - 60), min(hi - 14, x + 60)


def hover(home, clock):
    return home[1] + round(43 * sin(clock / 38)), home[2] + round(16 * sin(clock / 23))


@dataclass
class Fighter:
    kind: int
    x: int
    y: int
    facing: int = -1
    timer: int = 0
    target: int = 0
    height: int = 0
    pose: int = IDLE
    frame: int = 0
    rect: Rect = EMPTY
    reborn: bool = False

    def encode(self):
        return STATE.pack(
            self.kind,
            self.x,
            self.y,
            self.facing,
            self.timer,
            self.target,
            self.height,
            self.pose,
            self.frame | (self.reborn << 7),  # reuse the spare bit in the network pose
            *self.rect,
        )

    @classmethod
    def decode(cls, raw):
        k, x, y, d, t, tx, ty, pose, frame, *r = STATE.unpack(raw)
        return cls(k, x, y, d, t, tx, ty, pose, frame & 127, Rect(*r), bool(frame & 128))

    def body(self):
        if self.pose in (DEAD, REBIRTH):
            return None
        w, h = ((0, 0), (26, 28), (26, 50), (46, 66), (28, 32))[self.kind]
        if self.reborn:
            w, h = 48, 52
        return Rect(self.x - w // 2, self.y - h, w, h)

    def fall(self):
        self.pose = REBIRTH if self.kind == 3 and not self.reborn else DEAD
        self.timer, self.frame, self.rect = 0, 0, EMPTY

    def second_attack(self, zone, width, players, reverse):
        """Lock the target once per combination. All timing comes from the pose."""
        self.timer += 1
        idle = 42 if reverse else 54
        if self.timer < idle:
            px, py = min(players, key=lambda p: abs(p[0] - self.x))
            self.facing = 1 if px > self.x else -1
            if abs(px - self.x) > 112:
                self.x += self.facing * (2 if reverse else 1)
            self.target, self.height = px, py
            return
        prep = 26 if reverse else 34
        duration = (34, 16, 48, 20)[zone]
        passes = (2, 3, 1, 2)[zone]
        beat, t = divmod(self.timer - idle, prep + duration)
        if beat >= passes:
            self.pose, self.timer, self.frame = IDLE, 0, 0
            return
        t -= prep
        self.pose = WARNING if t < 0 else STRIKE
        self.frame = 1 if t < 0 else 2 if t < duration // 2 else 3
        d = self.facing
        if zone == 0:
            # A high sweep leaves the ground clear, then returns at ankle height.
            y = 206 if beat else 174
            left = self.x - (204 if d < 0 else 0)
            if t < 0:
                self.rect = Rect(left, y, 204, 16)
            else:
                progress = (duration - 1 - t if beat else t) * 168 // (duration - 1)
                self.rect = Rect(left + (progress if d > 0 else 168 - progress), y, 36, 16)
        elif zone == 1:
            # Three geysers, no tracking after the first warning.
            x = min(width - 24, max(24, self.target + (0, 68, -68)[beat] * d))
            h = 134 if t < 0 else min(134, (t + 1) * 28)
            self.rect = Rect(x - 22, 224 - h, 44, h)
        elif zone == 2:
            # The slam sends a low wave down the floor.
            if t < 0:
                self.rect = Rect(self.x - (232 if d < 0 else 0), 201, 232, 23)
            else:
                self.rect = Rect(self.x + d * (22 + 4 * t) - 22, 201, 44, 23)
        else:
            # First the column, then a crossing ray that leaves room underneath.
            self.rect = (Rect(self.target - 108, 170, 216, 18) if beat
                         else Rect(self.target - 18, 36, 36, 188))

    def step(self, zone, width, home, time, players, phase, reverse, patrol=None):
        if self.pose == DEAD:
            return
        self.rect = EMPTY
        if self.pose == REBIRTH:
            self.timer += 1
            if self.timer >= REBIRTH_TICKS:
                self.reborn, self.pose, self.timer = True, IDLE, 0
            return
        if self.reborn:
            self.second_attack(zone, width, players, reverse)
            return
        k = self.kind
        speed = 2 if reverse or phase else 1
        if self.pose == IDLE:
            self.timer = min(65535, self.timer + 1)
            px, py = min(players, key=lambda p: abs(p[0] - self.x))
            if k != 2 or patrol is None:
                self.facing = 1 if px > self.x else -1
            self.frame = (time // 9) % (3 if k == 3 else 4)
            if k == 1:
                self.x, self.y = hover(home, time)
            elif k == 2 and patrol is not None:
                lo, hi = patrol
                if self.x <= lo or self.x >= hi:
                    self.facing = 1 if self.x <= lo else -1
                if speed == 2 or time % 2 == 0:
                    self.x = max(lo, min(hi, self.x + self.facing))
            elif k == 4:
                self.y = home[2] - 13 + round(8 * sin(time / 19))
            elif k == 3 and abs(self.x - px) > 104:
                self.x += speed * self.facing
            delay = (144 if zone == 1 else 105) if k == 3 else (126 if k == 4 else 92)
            if phase and k == 3:
                delay -= 15
            if self.timer < delay or abs(px - self.x) > (122 if k == 2 else 211):
                return
            self.facing = 1 if px > self.x else -1
            self.target, self.height = px, py
            self.pose, self.timer = WARNING, 0
        self.timer += 1
        prep = 25 if reverse or phase else 34
        t = self.timer - prep
        active = t > 0
        self.pose = STRIKE if active else WARNING
        self.frame = 2 if active else 1
        x, y, d = self.x, self.y, self.facing
        tx, ty = self.target, self.height
        length = 32
        if k == 1:
            # Lock the landing point before diving. Rise on a different arc.
            length = 45
            if active:
                # Start from the actual hovering position. Rejoin the moving
                # path on the last tick without a teleport at either end.
                goal = (tx, ty - 5) if t <= 20 else hover(home, (time + length - t) & 65535)
                remaining = (20 if t <= 20 else length) - t + 1
                self.x += round((goal[0] - x) / remaining)
                self.y += round((goal[1] - y) / remaining)
                self.rect = Rect(self.x - 11, self.y - 18, 22, 15)
            else:
                self.rect = Rect(tx - 14, ty - 8, 28, 8)
        elif k == 2:
            length = 18
            reach = (78, 97, 70, 106)[zone]
            h = (18, 12, 44, 13)[zone]
            self.rect = Rect(
                x - reach if d < 0 else x, y - h - (12 if zone == 3 else 1), reach, h
            )
        elif k == 4:
            # Ranged attack aimed at the player's position on the tell.
            length = 54
            f = min(1, max(0, t) / length) if active else 1
            self.rect = Rect(
                round(x + f * (tx - x)) - 8,
                round(y - 27 + f * (ty - y + 8) - 42 * sin(f * 3.14)) - 8,
                16,
                16,
            )
        elif zone == 0:
            # A trail of ink spreads across the marked floor.
            length = 53
            w = min(148, 32 + max(0, t) * 5) if active else 148
            self.rect = Rect(tx - w // 2, 205, w, 19)
        elif zone == 1:
            # The boat charges along the ground. Leap over its bow.
            length = 32
            if active:
                self.x = max(50, min(width - 50, x + d * (6 + speed)))
                self.rect = Rect(self.x - 39, 198, 78, 26)
            else:
                self.rect = Rect(x - 176 if d < 0 else x, 209, 176, 15)
        elif zone == 2:
            # Two pulses of the great bell leave a safe interval.
            length = 65
            if t <= 14 or 44 <= t <= 60:
                self.rect = Rect(tx - 51, 180, 102, 44)
            elif 14 < t < 44:
                self.pose = WARNING
                self.rect = Rect(tx - 51, 180, 102, 44)
        else:
            # A fixed column falls from the ceiling after the star settles.
            length = 28
            self.rect = Rect(tx - 25, 36, 50, 188)
        if active and t > length//2:
            self.frame = 3
        if t >= length:
            self.pose, self.timer, self.rect = IDLE, 0, EMPTY

    def paint(self, scene, zone):
        if self.pose == DEAD:
            return
        index = (zone+1)*4 + (1, 2, 4, 3).index(self.kind)
        if self.pose == REBIRTH:
            t = self.timer
            x, y = self.x - scene.x, self.y - scene.y
            if t < 49:
                scene.figure(index, 6 if t < 14 else 7, x, y, self.facing > 0, 144 - t * 3)
            elif t >= 59:
                key = 7 if t < 76 else 4 if t < 94 else 3
                scene.figure(20 + zone, key, x, y, self.facing > 0, min(208, (t - 58) * 6))
            for side in (-1, 1):
                scene.sparks(x + side * abs(54 - t) // 2, y - 9, True)
            return
        if self.reborn:
            index = 20 + zone
        # Fixed cadence from the replicated timer/pose. A moving actor
        # brakes, coils, extends and follows through before the next step.
        if self.pose == IDLE:
            key = 7 if self.timer < 7 else (self.timer//(4 if self.kind == 1 else 7))%4
        elif self.pose == WARNING:
            key = 3 if self.timer < 5 else 4
        else:
            key = 5 if self.frame == 2 else 6
        light = 135 + int(42 * abs(sin(scene.t / 4))) if self.pose == WARNING else 128
        if zone == 3 and self.kind == 3:
            scene.figure(index, key, self.x-scene.x, 119, self.facing < 0, 55, upside=True)
        scene.figure(index, key, self.x-scene.x, self.y-scene.y, self.facing > 0, light)
        if self.rect.w:
            x, y, w, h = self.rect
            x, y = x - scene.x, y - scene.y
            if self.pose == WARNING:
                for i in range(0, w, 14):
                    scene.quad(
                        x + i,
                        y + h - 7,
                        99,
                        101,
                        11,
                        11,
                        width=7,
                        height=7,
                        light=light,
                    )
            elif self.reborn:
                if zone == 1 or (zone == 3 and h > w):
                    scene.quad(x, y, 112, 100, 32, 80, width=w, height=h, light=198)
                    scene.sparks(x + w // 2, y + 25, True)
                else:
                    for dx in range(0, w, 24):
                        scene.quad(x + dx, y, 212, (41, 0, 0, 82)[zone], 40, 40,
                                   pal=-1, page=12, width=min(32, w-dx), height=h,
                                   flip=self.facing > 0, light=194)
            elif self.kind == 3 and zone == 3:
                scene.quad(x, y, 112, 100, 32, 80, width=w, height=h, light=188)
            elif self.kind == 3 and zone == 0:
                for j in range(0, w, 19):
                    scene.quad(
                        x + j - 4,
                        y - 8,
                        212,
                        41,
                        40,
                        40,
                        pal=-1,
                        page=12,
                        width=27,
                        height=33 + int(4 * sin(scene.t + j)),
                        flip=bool(j % 2),
                    )
            elif self.kind == 3 and zone == 2:
                for n in range(3):
                    a = 20 + (self.timer + n * 9) % 26 * 3
                    scene.quad(
                        x + (w - a) // 2,
                        y + h // 2 - a // 4,
                        212,
                        0,
                        40,
                        40,
                        pal=-1,
                        page=12,
                        width=a,
                        height=a // 2,
                    )
            elif self.kind == 3 and zone == 1:
                scene.sparks(x + (w if self.facing > 0 else 0), y + h, True)
            elif self.kind in (1, 4):
                scene.quad(
                    x - 5,
                    y - 5,
                    212,
                    82,
                    40,
                    40,
                    pal=-1,
                    page=12,
                    width=w + 10,
                    height=h + 10,
                    light=186,
                )
            else:
                for j in range(0, w, 20):
                    scene.quad(
                        x + j - 6,
                        y - 4,
                        212,
                        82,
                        40,
                        40,
                        pal=-1,
                        page=12,
                        width=34,
                        height=h + 12,
                        flip=self.facing > 0,
                    )


class Ensemble:
    def __init__(self, e, assets, room, idle, size, mirror, seals):
        self.atlas = room
        self.remaining = mechanisms.MIDNIGHT
        self.built = None
        self.zone = room["zone"]
        self.reverse = bool(room.get("inverted"))
        self.width = room["w"] * 256
        self.actors, self.maximum = [], []
        self.patrols = [patrol_limits(room, home) for home in room["enemies"]]
        self.clock, self.seals = 0, seals
        # The lift and spark sheet stays on page 13. The four new sets
        # take turns on the flower page. A room never needs both.
        install(e, assets)
        props = wings.bank(f"props{self.zone}.4bpp")
        e.write_vram(832, 208, iter_unpack("<64H", props))
        raw = wings.bank(f"actors{self.zone}.4bpp")
        e.write_vram(896, 15, iter_unpack("<16H", raw[:32]))
        e.write_vram(768, 24, iter_unpack("<64H", raw[32:]))
        for j, (k, x, y) in enumerate(room["enemies"]):
            actor = Fighter(k, x, y, timer=7 * j)
            hp, atk = stats(self.zone, k, size, self.reverse)
            self.maximum.append(hp)
            self.actors.append(actor)
            if k == 3 and self.seals & wings.AWARDS[self.zone]:
                actor.pose = DEAD
                hp = 0
            if mirror:
                continue
            pair = bytearray(376)
            for off in (0, 188):
                pack_into("<HHIH", pair, off + 36, 136, 64, idle, 1)
                pack_into("<I", pair, off + 52, 0x0C000000)
                pack_into(
                    "<HHHHH",
                    pair,
                    off + 58,
                    5 if off else 175,
                    0,
                    32767 if off else hp,
                    atk,
                    1,
                )
            pair[120 : 120 + STATE.size] = actor.encode()
            e.write_bytes(e.entity(88 + 2 * j), pair)

    def restore(self, e):
        for j, actor in enumerate(self.actors):
            data = e.read_bytes(e.entity(88 + 2 * j) + 120, STATE.size)
            if data[0] == actor.kind:
                self.actors[j] = Fighter.decode(data)

    def draw(self, e, s, lift):
        scene = Scene(s["world_x"] - s["x"], s["world_y"] - s["y"], self.clock)
        if lift:
            scene.lift(*lift)
        else:
            r = self.atlas
            ritual.navigation(scene, r, 7)
            mechanisms.lights(scene, r, self.seals)
            if self.built != self.seals:
                mechanisms.raise_bridges(e, e.read("g_Tilemap") + 0x2001, r, self.seals)
                self.built = self.seals
            for x, y, bit in r["sites"]:
                active = (bit << (4 * self.zone)) & self.seals
                scene.quad(
                    x - scene.x - 6,
                    y - scene.y - 71,
                    148 if active else 99,
                    116 if active else 101,
                    11,
                    11,
                    light=184,
                )
                if active:
                    scene.sparks(x - scene.x, y - scene.y - 39, True)
            for link in r["links"]:
                x = link["x"] - scene.x
                if link["to"] in (19, 29):
                    side, ((col, row, width),) = wings.sill(r)
                    for j in range(width):
                        scene.quad((col+j)*16-scene.x, row*16-scene.y, 99, 101,
                                   11, 11, width=16, height=7, light=145, z=116)
                    x += 29 * side
                scene.sparks(x, 166 - scene.y, True)
            for side, x, to in r["doors"]:
                if to in wings.BOSSES:
                    for j, bit in enumerate(wings.missing(self.zone, self.seals)):
                        scene.quad(
                            (22 if side == "l" else self.width - 35) - scene.x,
                            142 + 13 * j,
                            99,
                            101,
                            11,
                            11,
                            light=90,
                        )
            if r["id"] in wings.BOSSES and self.seals & wings.AWARDS[self.zone]:
                scene.sparks(384 - scene.x, 190, True)
        for actor in self.actors:
            actor.paint(scene, self.zone)
        if not lift:
            x, feet = s["world_x"], s["world_y"] + 25
            text = wings.hint(r, x, feet, self.seals, self.clock)
            if mechanisms.shortcut(r, x, feet, self.seals):
                text = "^ VOLTAR" if r["id"] in wings.BOSSES else "^ ATALHO"
            elif not text and self.zone == 2 and self.seals & 0x700 != 0x700:
                text = f"SINO {self.remaining // 60:02}"
            wings.ribbon(scene, text)
        scene.finish(e)

    def mirror(self, e, s, flags, clock, lift):
        self.clock = clock
        self.restore(e)
        self.draw(e, s, lift)

    def update(self, e, s, harm, lift=None, players=None, **ignored):
        self.clock = (self.clock + 1) & 65535
        ox, oy = s["world_x"] - s["x"], s["world_y"] - s["y"]
        group = (
            [(p.x, p.y) for p in players]
            if players
            else [(s["world_x"], s["world_y"] + 25)]
        )
        for j, actor in enumerate(self.actors):
            a = e.entity(88 + 2 * j)
            hp = e.read(a + 62, "h")
            if actor.pose not in (DEAD, REBIRTH) and (hp <= 0 or e.read(a + 52) & 256):
                actor.fall()
                if actor.kind == 3 and actor.pose == DEAD:
                    self.seals |= wings.AWARDS[self.zone]
            rising = actor.pose == REBIRTH
            if not lift:
                actor.step(
                    self.zone,
                    self.width,
                    self.atlas["enemies"][j],
                    self.clock,
                    group,
                    hp * 2 <= self.maximum[j],
                    self.reverse,
                    patrol=self.patrols[j],
                )
            if rising:
                # Keep the synchronized slot alive, but harmless until fully risen.
                e.write(a + 52, e.read(a + 52) & ~256, "<I")
                e.write(a + 62, second_life(self.maximum[j]) if actor.reborn else 0, "<h")
            box(e, a, actor.body(), ox, oy, 0x22 | int(harm and not lift))
            box(
                e,
                a + 188,
                actor.rect if actor.pose == STRIKE and actor.rect.w else None,
                ox,
                oy,
                int(harm and not lift),
            )
            e.write_bytes(a + 120, actor.encode())
        self.draw(e, s, lift)
