"""Idle plants and their seed use GT4s on the game's ordering table, drawn by the PSX core."""

from struct import pack, pack_into, iter_unpack
from dataclasses import dataclass
from math import sin, pi
if __package__:
    from .garden_moves import Rect
else:
    from garden_moves import Rect


def put(e, slot, frame, x, y, direction=-1, glow=128):
    # Fixed pose base. Reverse the U coordinates when facing right.
    u, v = (frame % 4) * 64, (frame // 4) * 56 + 24
    x, y = round(x), round(y)
    p = bytearray(52)
    for i in range(4):
        dx, dy = i % 2, i // 2
        pack_into(
            "<4BhhBBH",
            p,
            4 + i * 12,
            glow,
            glow,
            glow,
            4 if i == 0 else 0,
            x + 64 * dx,
            y + 56 * dy,
            u + (dx if direction < 0 else 1 - dx) * 63,
            v + dy * 55,
            [248, 12, 0xA3, 4][i],
        )
    e.write_bytes("g_PrimBuf", p, 52 * slot)


def load_art(e, assets):
    raw = (assets / "tiles/lirio.4bpp").read_bytes()
    assert len(raw) == 32 + 128 * 224
    e.write_vram(896, 15, iter_unpack("<16H", raw[:32]))
    e.write_vram(768, 24, iter_unpack("<64H", raw[32:]))


def swings(e):
    # Native active melee boxes. Empty recovery frames don't count as strikes.
    hits = []
    for i in range(16, 20):
        a = e.entity(i)
        if e.read(a, "H", 60) & 2:
            w, h = e.read_bytes(a, 2, 70)
            if w and h:
                sign = -1 if e.read(a, "H", 20) else 1
                hits.append(
                    (
                        e.read(a, "h", 2) + sign * e.read(a, "h", 16),
                        e.read(a, "h", 6) + e.read(a, "h", 18),
                        w,
                        h,
                    )
                )
    return hits


@dataclass
class Lily:
    x: int
    y: int
    slot: int
    phase: str = "rest"
    ticks: int = 0
    direction: int = -1
    seed: tuple | None = None
    picture: tuple = (0, 128, 0, 0, 0)
    dead: bool = False
    strike: Rect | None = None
    struck: bool = False
    wait: int = 35
    target: tuple = (0, 0)

    def state(self, phase):
        self.phase, self.ticks = phase, 0

    def update(self, e, s, hits):
        ox, oy = s["world_x"] - s["x"], s["world_y"] - s["y"]
        x, y = self.x - ox, self.y - oy
        px, py = s["x"], s["y"] + e.read(e.entity(0), "h", 18)
        pw, ph = e.read_bytes(e.entity(0), 2, 70)
        self.strike = None
        if self.dead:
            self.picture = (255, 128, 0, 0, 0)
            for slot in (self.slot, self.slot+1):
                put(e, slot, 0, -96, -96)
            self.seed = None
            return ""
        event = ""
        self.ticks += 1
        dx, dy = px - x, py - (y - 18)
        if abs(dx) > 250 or abs(dy) > 174:
            self.state("rest")
            self.wait = 22
            self.seed = None
        if self.phase != "stun" and any(
            abs(hx - x) < w + 15 and abs(hy - y + 17) < h + 16 for hx, hy, w, h in hits
        ):
            self.state("stun")
            event = "Lírio atordoado"
        if self.phase == "rest":
            self.direction = -1 if dx < 0 else 1
            self.wait = max(0, self.wait - 1)
            if (
                self.wait == 0
                and -10 <= x <= 266
                and 0 <= y <= 258
                and abs(dx) <= 147
                and abs(dy) <= 77
            ):
                self.struck = False
                self.target = (s["world_x"], py + oy)
                self.state("bite" if abs(dx) <= 56 and abs(dy) < 40 else "cast")
        glow = 128
        t = self.ticks
        if self.phase == "rest":
            frame = (0, 1, 2, 1)[t // 11 % 4]
        elif self.phase == "bite":
            if t < 27:
                frame = 3 + min(2, t // 9)
                glow = 138 + (t // 4 % 2) * 42
            elif t < 41:
                frame = (6, 7, 7, 8, 9)[min(4, (t - 27) // 3)]
                if t <= 37:
                    self.strike = Rect(self.x+24*self.direction-21, self.y-30, 42, 24)
                if (
                    26 <= t <= 37
                    and not self.struck
                    and abs(dx - 24 * self.direction) < 21 + pw
                    and abs(dy) < 12 + ph
                ):
                    self.struck = True
                    event = "Mordida • toque"
            else:
                self.state("recover")
                self.wait = 62
                frame = 10
        elif self.phase == "cast":
            if t < 40:
                frame = 11 if t < 18 else 12
                glow = 128 + (t // 5 % 2) * 55
            elif t == 40:
                frame = 13
                self.seed = (self.x + 16 * self.direction, self.y - 27, *self.target, 0)
                event = "Semente lançada"
            else:
                frame = 13
                if t >= 50:
                    self.state("recover")
                    self.wait = 78
        elif self.phase == "stun":
            frame = 10 if t < 46 else 3
            glow = 215 if t % 8 < 4 else 92
            if t >= 56:
                self.state("recover")
                self.wait = 48
        else:
            frame = 10 if t < 12 else 0
            if t >= 23:
                self.state("rest")
        # Keep the root pinned to the same world pixel when turning.
        put(
            e,
            self.slot,
            frame,
            x - (39 if self.direction < 0 else 25),
            y - 54,
            self.direction,
            glow,
        )
        self.picture = (frame, glow, 0, 0, 0)
        if self.seed:
            a, b, c, d, k = self.seed
            q = k / 48
            fx, fy = a + (c - a) * q - ox, b + (d - b) * q - 29 * sin(pi * q) - oy
            self.picture = (frame, glow, 14+k//4%2, round(fx+ox), round(fy+oy))
            put(e, self.slot + 1, 14 + k // 4 % 2, fx - 31, fy - 27)
            self.strike = Rect(round(fx+ox)-5, round(fy+oy)-5, 10, 10)
            if abs(fx - px) <= pw + 5 and abs(fy - py) <= ph + 5:
                self.seed = None
                event = "Semente • toque"
            elif k >= 48:
                self.seed = None
                event = "Semente desviada"
            else:
                self.seed = (a, b, c, d, k + 1)
        else:
            put(e, self.slot + 1, 14, -96, -96)
        return event


class Encounter:
    def __init__(self, e, assets, room):
        self.flowers = []
        self.text = ""
        self.duration = 0
        if room["id"] == 0:
            return
        for kind, x, y in room["enemies"]:
            if kind == 0:
                self.flowers.append(Lily(x, y, 832 + 2 * len(self.flowers)))
        if self.flowers:
            load_art(e, assets)
            for lily in self.flowers:
                for slot in [lily.slot, lily.slot + 1]:
                    if e.read("g_PrimBuf", "B", slot * 52 + 7):
                        raise RuntimeError("Espaço gráfico ocupado")
                    put(e, slot, 0, -96, -96)

    def run(self, e, s):
        if self.duration:
            self.duration -= 1
        else:
            self.text = ""
        if not self.flowers:
            return
        hits = swings(e)
        for lily in self.flowers:
            event = lily.update(e, s, hits)
            if event:
                self.text, self.duration = event, 42
