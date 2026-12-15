"""Deterministic state machines for the Jardim das Cinzas enemies, kinds 1 to 3.

Kind 0 (Lírio Voraz) lives in flor.py and is not handled here.

Conventions
-----------
* Units are integer pixels in room space, the same coordinates the atlas uses:
  x grows to the right, y grows downwards and an actor's y is its sole.
* One call to ``step`` is one tick at 60 fps.  No floats, no I/O, no randomness.
* An actor's whole state is an ``ActorState`` that packs to ``STATE_SIZE`` bytes
  (32).  The authority steps it and broadcasts the bytes; anyone holding the
  same ``Room`` and ``TickInput`` reproduces the same result.
* Room geometry comes from one atlas room: cells of 256 px, tiles of 16 px,
  the floor top 32 px above the bottom of the room, a "d" door leaves a
  48 px gap in the floor.  Platforms and blocks are flat tops, ramps are 45°.

Inputs per tick (``TickInput``)
  players  1-3 ``PlayerInput`` (x, y, vx, vy, hp, hp_max); hp <= 0 is ignored
  hp, hp_max  the actor's own HP as the engine sees it (damage is the engine's)
  light    ``Rect`` lit this tick, or None
  bell     x of a bell sound heard this tick, or None

Output per tick (``Output``)
  position, pose name, facing (-1/1), vulnerable, cue ("", "warn", "attack"),
  warning rect, at most one attack hitbox, body rect and a one-tick effect name.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, fields, replace
from functools import cache
from typing import NamedTuple

TILE = 16
CELL = 256
FLOOR_MARGIN = 32
HOLE_HALF = 24
SLAB = 16  # assumed thickness of anything an actor could bump its head on
EDGE = 16  # flyers keep this far from the room's side walls

MOTH, WARDEN, GARDENER = 1, 2, 3
KINDS = (MOTH, WARDEN, GARDENER)
DEAD = 15
G_REBIRTH, G_RAIN_WARN, G_RAIN = 16, 17, 18
REBIRTH_TICKS = 126
RAIN_STEP = 32


def second_life(maximum):
    return maximum * 2 // 3

# Mariposa Fúnebre
M_HOVER, M_AIM, M_DIVE, M_SETTLE, M_RISE, M_LURED, M_STUN = range(7)
MOTH_POSES = ("hover", "aim", "dive", "settled", "rise", "lured", "stunned")
MOTH_H = 16
MOTH_SIGHT = 120  # horizontal reach of the dive trigger
MOTH_DROP = 176  # how far below itself the moth looks for prey
AIM_TICKS = 36  # telegraph before the dive
AIM_TRACK = 24  # the target follows the prey only up to this tick, then locks
LEAD = 8  # ticks of prey velocity added to the dive target
DIVE_SPEED = 5
DIVE_MAX = 40
SETTLE_TICKS = 40  # punish window after the dive
MOTH_REST = 70
LURE_TICKS = 90
LURE_GUARD = 240
MOTH_STUN_TICKS = 50

# Vigia de Bronze
W_PATROL, W_HEAT, W_BEAM, W_COOL, W_ALERT, W_STAGGER = range(6)
WARDEN_POSES = ("patrol", "heat", "beam", "cool", "alert", "stagger")
GUARD_RADIUS = 64
WARDEN_INSET = 10
WARDEN_SIGHT = 160
HEAT_TICKS = 48
BEAM_TICKS = 16
COOL_TICKS = 44
STAGGER_TICKS = 60
ALERT_TICKS = 75
WARDEN_BELL_GUARD = 240
BAND_LEN = 128
BAND_TOP = 20  # the band spans sole-20 .. sole-8: a 20 px hop clears it
BAND_H = 12

# Jardineira Cega (index 0 = first phase, 1 = second phase)
(G_LISTEN, G_STALK, G_SWEEP_WARN, G_SWEEP, G_ERUPT_WARN, G_ERUPT,
 G_RECOVER, G_DISTRACTED, G_STUNNED, G_ROAR, G_GLIDE_WARN, G_GLIDE, G_ROSE_WARN, G_ROSE, G_WARD) = range(15)
GARDENER_POSES = ("listen", "stalk", "sweep_warn", "sweep", "erupt_warn", "erupt",
                  "recover", "distracted", "stunned", "roar", "glide_warn", "glide", "rose_warn", "rose", "ward",
                  "dead", "rebirth", "rain_warn", "rain")
GARDENER_INSET = 40
WALK_HEARING = 160
RUN_HEARING = 320  # |vx| >= 3 counts as running
FORGET = 150
MEMORY_MAX = 999
SWEEP_REACH = 64
ERUPT_REACH = 256
STRIKE_TICKS = (12, 12)
ERUPT_STRIKE_TICKS = (14, 14)
SWEEP_WARN_TICKS = (40, 28)
ERUPT_WARN_TICKS = (45, 34)
RECOVER_TICKS = (54, 38)
DISTRACT_TICKS = (100, 64)
GARDENER_STUN_TICKS = (80, 56)
REST_TICKS = (40, 24)
STALK_SPEED = (1, 2)
ROAR_TICKS = 60
WARD_TICKS = (64, 86)
GARDENER_BELL_GUARD = 360
GARDENER_LIGHT_GUARD = 300
ROSE_TRAVEL = (58, 44)
ROSE_PAUSE = 20
CASTS = {G_RAIN_WARN: (G_RAIN, (48, 42), "rain"),
         G_SWEEP_WARN: (G_SWEEP, SWEEP_WARN_TICKS, "roots"),
         G_ERUPT_WARN: (G_ERUPT, ERUPT_WARN_TICKS, "roots"),
         G_GLIDE_WARN: (G_GLIDE, (48, 38), "glide"),
         G_ROSE_WARN: (G_ROSE, (54, 42), "bloom")}
ACTIVE = {G_RAIN: (3*RAIN_STEP, 3*RAIN_STEP), G_SWEEP: STRIKE_TICKS, G_ERUPT: ERUPT_STRIKE_TICKS, G_GLIDE: None,
          G_ROSE: (ROSE_TRAVEL[0]+1, ROSE_TRAVEL[1]*2 + ROSE_PAUSE + 1)}


class Rect(NamedTuple):
    x: int
    y: int
    w: int
    h: int

    def overlaps(self, other: Rect) -> bool:
        return (self.x < other.x + other.w and other.x < self.x + self.w
                and self.y < other.y + other.h and other.y < self.y + self.h)


class PlayerInput(NamedTuple):
    x: int
    y: int
    vx: int
    vy: int
    hp: int
    hp_max: int


class TickInput(NamedTuple):
    players: tuple[PlayerInput, ...]
    hp: int
    hp_max: int
    light: Rect | None = None
    bell: int | None = None


@dataclass(frozen=True)
class Output:
    x: int
    y: int
    pose: str
    facing: int
    vulnerable: bool
    cue: str
    warning: Rect | None
    hitbox: Rect | None
    body: Rect | None
    effect: str


STATE_FORMAT = struct.Struct("<BBBbHHHHHHHhhhhhhH")
STATE_SIZE = STATE_FORMAT.size


@dataclass
class ActorState:
    kind: int
    mode: int = 0
    phase: int = 0
    facing: int = -1
    timer: int = 0  # ticks since the current mode started
    cooldown: int = 0
    bell_guard: int = 0
    light_guard: int = 0
    memory: int = 0  # ticks since the last footstep was heard
    last_hp: int = 0
    clock: int = 0
    x: int = 0
    y: int = 0
    home_x: int = 0
    home_y: int = 0
    target_x: int = 0
    target_y: int = 0
    turn: int = 0  # Garden cast and audible target rotation

    reborn: int = 0

    def pack(self) -> bytes:
        # Preserve the size and cue offset on the wire. Low bit = tempo,
        # high bit = second life. The two must not be used interchangeably.
        values = [getattr(self, f.name) for f in fields(self) if f.name != "reborn"]
        values[2] |= int(self.reborn) << 7
        return STATE_FORMAT.pack(*values)

    @classmethod
    def unpack(cls, data: bytes) -> ActorState:
        state = cls(*STATE_FORMAT.unpack(data))
        state.reborn = state.phase >> 7
        state.phase &= 127
        if state.kind not in KINDS:
            raise ValueError(f"unknown kind {state.kind}")
        return state


@dataclass(frozen=True)
class Room:
    id: int
    width: int
    height: int
    flats: tuple[tuple[int, int, int], ...]  # (left, right, top), right exclusive
    ramps: tuple[tuple[int, int, int, int], ...]  # (left, right, y at left, slope)
    enemies: tuple[tuple[int, int, int], ...]

    @property
    def floor(self) -> int:
        return self.height - FLOOR_MARGIN

    @classmethod
    def from_atlas(cls, room: dict) -> Room:
        width, height = room["w"] * CELL, room["h"] * CELL
        floor = height - FLOOR_MARGIN
        flats, left = [], 0
        for hole in sorted(d[1] for d in room["doors"] if d[0] == "d"):
            if hole - HOLE_HALF > left:
                flats.append((left, hole - HOLE_HALF, floor))
            left = hole + HOLE_HALF
        if left < width:
            flats.append((left, width, floor))
        for tx, ty, n in [*room["platforms"], *room["blocks"]]:
            flats.append((tx * TILE, (tx + n) * TILE, ty * TILE))
        ramps = []
        for tx, ty, n, d in room["ramps"]:
            if d < 0:  # starts high at the left, goes down to the right
                ramps.append((tx * TILE, (tx + n) * TILE, ty * TILE, 1))
            else:  # starts low at the left, goes up to the right
                ramps.append((tx * TILE, (tx + n) * TILE, (ty + n) * TILE, -1))
        enemies = tuple(tuple(e) for e in room["enemies"])
        return cls(room["id"], width, height, tuple(flats), tuple(ramps), enemies)

    def tops_at(self, x: int) -> list[int]:
        tops = [top for left, right, top in self.flats if left <= x < right]
        tops += [y0 + s * (x - left) for left, right, y0, s in self.ramps if left <= x <= right]
        return tops

    def ground_below(self, x: int, y: int) -> int:
        """First surface top at or below y; door gaps count as the floor line."""
        return min([t for t in self.tops_at(x) if t >= y] + [self.floor])

    def ceiling_above(self, x: int, y: int) -> int:
        return max((t for t in self.tops_at(x) if t < y), default=0) + SLAB

    def ledge(self, x: int, y: int) -> tuple[int, int] | None:
        for left, right, top in self.flats:
            if left <= x < right and top == y:
                return left, right
        return None


def rooms_from_atlas(atlas: dict) -> dict[int, Room]:
    return {r["id"]: Room.from_atlas(r) for r in atlas["rooms"]}


@cache
def flight_span(room: Room, x: int, y: int) -> tuple[int, int]:
    """Horizontal stretch of the gap where a moth with sole y fits without touching terrain."""
    top = y - MOTH_H

    def clear(cx: int) -> bool:
        return room.ground_below(cx, top) > y + 2 and room.ceiling_above(cx, top) <= top

    if not clear(x):
        return x, x
    lo, hi = x, x
    while lo - 1 >= EDGE and clear(lo - 1):
        lo -= 1
    while hi + 1 <= room.width - EDGE and clear(hi + 1):
        hi += 1
    return lo, hi


def warden_span(room: Room, x: int, y: int) -> tuple[int, int]:
    left, right = room.ledge(x, y) or (x - GUARD_RADIUS, x + GUARD_RADIUS)
    lo = max(left, x - GUARD_RADIUS) + WARDEN_INSET
    hi = min(right, x + GUARD_RADIUS) - WARDEN_INSET
    return (lo, hi) if lo <= hi else (x, x)


def gardener_span(room: Room, x: int, y: int) -> tuple[int, int]:
    left, right = room.ledge(x, y) or (x - 2 * GARDENER_INSET, x + 2 * GARDENER_INSET)
    return left + GARDENER_INSET, right - GARDENER_INSET


def spawn(kind: int, x: int, y: int) -> ActorState:
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind}")
    return ActorState(kind=kind, x=x, y=y, home_x=x, home_y=y,
                      target_x=x, target_y=y, memory=MEMORY_MAX)


def spawn_room(room: Room) -> list[ActorState]:
    return [spawn(k, x, y) for k, x, y in room.enemies if k in KINDS]


# Small integer helpers


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


def _sign(v: int, default: int) -> int:
    return 1 if v > 0 else -1 if v < 0 else default


def _toward(a: int, b: int, step: int) -> int:
    return min(a + step, b) if a < b else max(a - step, b)


def _scale(v: int, num: int, den: int) -> int:
    q = abs(v) * num // den
    return q if v >= 0 else -q


def _approach(s: ActorState, tx: int, ty: int, speed: int) -> bool:
    dx, dy = tx - s.x, ty - s.y
    far = max(abs(dx), abs(dy))
    if far <= speed:
        s.x, s.y = tx, ty
        return True
    s.x += _scale(dx, speed, far)
    s.y += _scale(dy, speed, far)
    return False


def _wave(clock: int) -> int:
    p = (clock + 16) % 64
    v = p if p < 32 else 64 - p
    return v * 12 // 32 - 6


def _set(s: ActorState, mode: int) -> None:
    s.mode, s.timer = mode, 0


def _clip(room: Room, r: Rect) -> Rect:
    x0, y0 = max(0, r.x), max(0, r.y)
    x1, y1 = min(room.width, r.x + r.w), min(room.height, r.y + r.h)
    return Rect(x0, y0, max(0, x1 - x0), max(0, y1 - y0))


def _alive(inp: TickInput) -> list[PlayerInput]:
    return [p for p in inp.players if p.hp > 0]


def _nearest(inp: TickInput, x: int, y: int) -> PlayerInput | None:
    return min(_alive(inp), key=lambda p: abs(p.x - x) + abs(p.y - y), default=None)


def _check_input(inp: TickInput) -> None:
    if not 1 <= len(inp.players) <= 3:
        raise ValueError("between 1 and 3 players are required")
    values = [inp.hp, inp.hp_max, *(v for p in inp.players for v in p)]
    if inp.light is not None:
        values += list(inp.light)
    if inp.bell is not None:
        values.append(inp.bell)
    if any(type(v) is not int for v in values):
        raise TypeError("inputs must be plain ints")
    if inp.hp_max <= 0:
        raise ValueError("hp_max must be positive")


# Mariposa Fúnebre: hovers in its gap, telegraphs, dives, rests on the ground.


def _moth_sees(s: ActorState, p: PlayerInput, lo: int, hi: int) -> bool:
    return (lo - 24 <= p.x <= hi + 24 and abs(p.x - s.x) <= MOTH_SIGHT
            and s.y - 8 <= p.y <= s.y + MOTH_DROP)


def _moth(s: ActorState, room: Room, inp: TickInput, hit: bool) -> Output:
    lo, hi = flight_span(room, s.home_x, s.home_y)
    band = s.home_y - MOTH_H

    def floor_at(x: int) -> int:
        return room.ground_below(x, band) - 2

    def ceil_at(x: int) -> int:
        return room.ceiling_above(x, band) + MOTH_H

    def aim(p: PlayerInput) -> None:
        s.target_x = _clamp(p.x + p.vx * LEAD, lo, hi)
        s.target_y = min(max(p.y - 6, s.home_y), floor_at(s.target_x))
        s.facing = _sign(s.target_x - s.x, s.facing)

    prey = _nearest(inp, s.x, s.y)
    light, effect = inp.light, ""
    if (light is not None and s.light_guard == 0 and s.mode in (M_HOVER, M_AIM, M_RISE)
            and light.overlaps(Rect(s.x - 96, s.y - 104, 192, 192))):
        s.target_x = _clamp(light.x + light.w // 2, lo, hi)
        s.target_y = _clamp(light.y + light.h // 2, ceil_at(s.target_x), floor_at(s.target_x))
        s.facing = _sign(s.target_x - s.x, s.facing)
        _set(s, M_LURED)
        effect = "lured"
    elif hit and s.mode == M_AIM:
        _set(s, M_STUN)
        effect = "stunned"
    elif s.mode == M_HOVER:
        if s.clock % 2 == 0:
            s.x = _toward(s.x, _clamp(prey.x, lo, hi) if prey else s.home_x, 1)
        s.y = s.home_y + _wave(s.clock)
        if prey:
            s.facing = _sign(prey.x - s.x, s.facing)
            if s.cooldown == 0 and _moth_sees(s, prey, lo, hi):
                _set(s, M_AIM)
                aim(prey)
    elif s.mode == M_AIM:
        if s.timer >= AIM_TICKS:
            _set(s, M_DIVE)
            effect = "dive"
        else:
            if prey and s.timer <= AIM_TRACK:
                aim(prey)
            if s.timer % 3 == 0:
                s.y -= 1  # wind-up: the moth lifts before dropping
    elif s.mode == M_DIVE:
        if (s.x, s.y) == (s.target_x, s.target_y) or s.timer > DIVE_MAX:
            _set(s, M_SETTLE)
            effect = "landed"
        else:
            _approach(s, s.target_x, s.target_y, DIVE_SPEED)
            s.y = min(s.y, floor_at(s.x))
    elif s.mode == M_SETTLE:
        if s.timer >= SETTLE_TICKS:
            _set(s, M_RISE)
    elif s.mode == M_RISE:
        if _approach(s, _clamp(s.x, lo, hi), s.home_y, 1):
            _set(s, M_HOVER)
            s.cooldown = MOTH_REST
    elif s.mode == M_LURED:
        if s.timer >= LURE_TICKS:
            _set(s, M_RISE)
            s.light_guard = LURE_GUARD
        else:
            _approach(s, s.target_x, s.target_y, 1)
    elif s.mode == M_STUN:
        if s.timer >= MOTH_STUN_TICKS:
            _set(s, M_RISE)
        else:
            s.y = min(s.y + 3, floor_at(s.x))
    s.x = _clamp(s.x, lo, hi)
    s.y = _clamp(s.y, ceil_at(s.x), floor_at(s.x))

    body = Rect(s.x - 9, s.y - MOTH_H, 18, MOTH_H)
    cue, warning, hitbox = "", None, None
    if s.mode == M_AIM:
        cue, warning = "warn", Rect(s.target_x - 9, s.target_y - MOTH_H, 18, MOTH_H)
    elif s.mode == M_DIVE:
        cue, hitbox = "attack", body
    vulnerable = s.mode in (M_AIM, M_SETTLE, M_RISE, M_LURED, M_STUN)
    return Output(s.x, s.y, MOTH_POSES[s.mode], s.facing, vulnerable,
                  cue, warning, hitbox, body, effect)


# Vigia de Bronze: patrols its ledge, heats the lantern, sweeps a low light band.


def _warden_sees(s: ActorState, p: PlayerInput, lo: int, hi: int) -> bool:
    ahead = (p.x - s.x) * s.facing
    return (abs(p.y - s.home_y) <= 32 and lo - 96 <= p.x <= hi + 96
            and -12 <= ahead <= WARDEN_SIGHT)


def light_band(room: Room, s: ActorState) -> Rect:
    if s.facing > 0:
        r = Rect(s.x + 10, s.y - BAND_TOP, BAND_LEN, BAND_H)
    else:
        r = Rect(s.x - 10 - BAND_LEN, s.y - BAND_TOP, BAND_LEN, BAND_H)
    return _clip(room, r)


def _warden(s: ActorState, room: Room, inp: TickInput, hit: bool) -> Output:
    lo, hi = warden_span(room, s.home_x, s.home_y)
    effect = ""
    if inp.bell is not None and s.bell_guard == 0 and s.mode in (W_PATROL, W_COOL):
        s.facing = _sign(inp.bell - s.x, s.facing)
        _set(s, W_ALERT)
        s.bell_guard = WARDEN_BELL_GUARD
        effect = "bell_heard"
    elif hit and s.mode == W_HEAT:
        _set(s, W_STAGGER)
        effect = "lantern_dropped"
    elif s.mode == W_PATROL:
        seen = [p for p in _alive(inp) if _warden_sees(s, p, lo, hi)]
        if seen and s.cooldown == 0:
            prey = min(seen, key=lambda p: abs(p.x - s.x))
            s.facing = _sign(prey.x - s.x, s.facing)
            s.target_x, s.target_y = prey.x, prey.y
            _set(s, W_HEAT)
            effect = "lantern_heating"
        elif s.clock % 2 == 0:
            if lo <= s.x + s.facing <= hi:
                s.x += s.facing
            else:
                s.facing = -s.facing
    elif s.mode == W_HEAT and s.timer >= HEAT_TICKS:
        _set(s, W_BEAM)
        effect = "light_band"
    elif s.mode == W_BEAM and s.timer >= BEAM_TICKS:
        _set(s, W_COOL)
    elif s.mode == W_COOL and s.timer >= COOL_TICKS:
        _set(s, W_PATROL)
        s.cooldown = 60
    elif s.mode == W_STAGGER and s.timer >= STAGGER_TICKS:
        _set(s, W_PATROL)
        s.cooldown = 90
    elif s.mode == W_ALERT and s.timer >= ALERT_TICKS:
        _set(s, W_PATROL)
        s.cooldown = 20
    s.x, s.y = _clamp(s.x, lo, hi), s.home_y

    cue, warning, hitbox = "", None, None
    if s.mode == W_HEAT:
        cue, warning = "warn", light_band(room, s)
    elif s.mode == W_BEAM:
        cue, hitbox = "attack", light_band(room, s)
    vulnerable = s.mode in (W_HEAT, W_COOL, W_STAGGER, W_ALERT)
    return Output(s.x, s.y, WARDEN_POSES[s.mode], s.facing, vulnerable, cue, warning,
                  hitbox, Rect(s.x - 10, s.y - 40, 20, 40), effect)


# Jardineira Cega: hunts footsteps, roots telegraph on the ground, bell and light counter.


def _listen(s: ActorState, inp: TickInput) -> PlayerInput | None:
    # A footstep, never an airborne player. Rotate audible targets between casts.
    heard = [p for p in _alive(inp) if p.vy == 0 and p.vx and abs(p.y - s.y) <= 96
             and abs(p.x - s.x) <= (RUN_HEARING if abs(p.vx) >= 3 else WALK_HEARING)]
    if heard:
        return heard[s.turn % len(heard)]


def _gardener_body(s: ActorState) -> Rect:
    # The hem and drifting ribbons are decoration. When airborne the contact
    # zone lifts with the torso so the player can duck through the glide.
    if s.mode == G_GLIDE:
        return Rect(s.x - 12, s.y - 77, 24, 42)
    # The skirt trails behind the torso. Include the visible front and
    # the first folds at the back, but never the full train or the staff.
    h = 50 if s.mode in (G_STUNNED, G_RECOVER) else 78
    return Rect(s.x - 19 - 3*s.facing, s.y-h, 38, h)


def _cast(s, lo, hi):
    """Commit to a direction. No tracking after the first tell."""
    distance = abs(s.target_x - s.x)
    option = s.turn % 4
    if s.reborn and option == 0:
        s.target_x = _clamp(s.target_x, lo+46, hi-46)
        _set(s, G_RAIN_WARN)
        return
    if option == 1:
        # The crook passes at shoulder height. The white train never hits.
        end = _clamp(s.x + s.facing * min(154, distance + 68), lo, hi)
        if abs(end - s.x) >= 60:
            s.target_x = end
            _set(s, G_GLIDE_WARN)
            return
    if option == 3:
        edge = hi + 22 if s.facing > 0 else lo - 22
        reach = min(abs(edge - s.x), _clamp(distance + 55, 114, 206))
        if reach >= 64:
            s.target_x = s.x + s.facing * reach
            _set(s, G_ROSE_WARN)
            return
    _set(s, G_SWEEP_WARN if distance <= SWEEP_REACH else G_ERUPT_WARN)


def rain_x(s, index):
    return s.target_x + (0, -46, 46)[index]*s.facing


def _rose(s):
    # A low skipping rose. After a short suspension it returns high in phase two.
    n = ROSE_TRAVEL[s.phase]
    k = min(s.timer, n)
    back = max(0, s.timer - n - ROSE_PAUSE)
    start = s.x + s.facing * 28
    x = start + _scale(s.target_x - start, k - back, n)
    height = 16 + 6 * 4 * k * (n - k) // (n*n)
    if s.timer > n:
        height += min(26, 26 * (s.timer - n) // ROSE_PAUSE)
    return Rect(x - 10, s.y - height - 10, 20, 20)


def _gardener(s: ActorState, room: Room, inp: TickInput, hit: bool) -> Output:
    lo, hi = gardener_span(room, s.home_x, s.home_y)
    ph = s.phase
    effect = ""
    if hit and s.mode in (G_RECOVER, G_DISTRACTED, G_STUNNED):
        s.cooldown = 6  # Brief recoil inside the opening. Never prolong the opening.
    hearing = s.mode in (G_LISTEN, G_STALK, G_RECOVER, G_STUNNED)
    heard = _listen(s, inp) if hearing else None
    if hit and hearing and not heard:
        heard = _nearest(inp, s.x, s.y)
    if heard is not None:
        s.target_x, s.memory = _clamp(heard.x, lo, hi), 0
    else:
        s.memory = min(s.memory + 1, MEMORY_MAX)

    threshold = (3 if not ph else 1) * inp.hp_max
    if not ph and inp.hp * 2 <= inp.hp_max:
        s.phase, s.turn, s.memory = 1, 0, MEMORY_MAX
        _set(s, G_ROAR)
        effect = "phase_two"
    elif hit and inp.hp*4 <= threshold < s.last_hp*4:
        # One threshold crossing per guard, with phase change taking priority.
        s.memory, s.cooldown = MEMORY_MAX, 0
        _set(s, G_WARD)
        effect = "crown"
    elif (inp.light is not None and not s.light_guard and s.mode not in (G_STUNNED, G_ROAR)
          and inp.light.overlaps(_gardener_body(s))
          # A window can interrupt the dash, but must not drop her on
          # someone who correctly ducked underneath it.
          and not (s.mode == G_GLIDE and any(abs(p.x-s.x) < 30 for p in _alive(inp)))):
        _set(s, G_STUNNED)
        s.light_guard, s.memory = GARDENER_LIGHT_GUARD, MEMORY_MAX
        effect = "stunned"
    elif (inp.bell is not None and not s.bell_guard
          and s.mode in (G_LISTEN, G_STALK, G_RECOVER, G_WARD, *CASTS)):
        s.target_x = _clamp(inp.bell, lo, hi)
        s.facing = _sign(s.target_x - s.x, s.facing)
        _set(s, G_DISTRACTED)
        s.bell_guard = GARDENER_BELL_GUARD
        effect = "bell_heard"
    elif s.mode == G_WARD:
        if s.timer >= WARD_TICKS[ph]:
            # Last footfall during the delay wins. A silent party gets an opening.
            if s.memory <= WARD_TICKS[ph]:
                s.facing = _sign(s.target_x - s.x, s.facing)
                _set(s, G_ERUPT_WARN)
            else:
                _set(s, G_RECOVER)
        else:
            footstep = _listen(s, inp)
            if footstep:
                s.target_x, s.memory = _clamp(footstep.x, lo, hi), 0
    elif s.mode == G_LISTEN:
        if heard:
            _set(s, G_STALK)
    elif s.mode == G_STALK:
        dx = s.target_x - s.x
        s.facing = _sign(dx, s.facing)
        if s.memory > FORGET:
            _set(s, G_LISTEN)
        elif not s.cooldown and abs(dx) <= ERUPT_REACH and s.memory <= 20:
            _cast(s, lo, hi)
        elif abs(dx) > 32:
            s.x = _toward(s.x, s.target_x, STALK_SPEED[ph])
    elif s.mode in CASTS:
        active, delay, sound = CASTS[s.mode]
        if s.timer >= delay[ph]:
            _set(s, active)
            effect = sound
    elif s.mode in ACTIVE:
        if s.mode == G_GLIDE:
            s.x = _toward(s.x, s.target_x, (6, 8)[ph])
        ended = (s.x == s.target_x if s.mode == G_GLIDE else s.timer >= ACTIVE[s.mode][ph])
        if ended:
            if ph and s.mode == G_SWEEP:
                _set(s, G_ERUPT_WARN)
            else:
                s.turn = (s.turn + 1) % 12
                s.memory = MEMORY_MAX
                _set(s, G_RECOVER)
    elif s.mode in (G_RECOVER, G_STUNNED, G_ROAR):
        limit = {G_RECOVER: RECOVER_TICKS[ph], G_STUNNED: GARDENER_STUN_TICKS[ph],
                 G_ROAR: ROAR_TICKS}[s.mode]
        if s.timer >= limit:
            _set(s, G_STALK if s.memory <= FORGET else G_LISTEN)
            s.cooldown = REST_TICKS[ph]
    elif s.mode == G_DISTRACTED:
        if s.timer >= DISTRACT_TICKS[ph]:
            _set(s, G_LISTEN)
            s.memory = MEMORY_MAX
            s.cooldown = REST_TICKS[ph]
        else:
            s.x = _toward(s.x, s.target_x, STALK_SPEED[ph])
    s.x, s.y = _clamp(s.x, lo, hi), s.home_y

    warning = hitbox = None
    if s.mode in (G_SWEEP_WARN, G_SWEEP):
        sweep = _clip(room, Rect(s.x + (12 if s.facing > 0 else -96), s.y - 24, 84, 24))
        if s.mode == G_SWEEP_WARN:
            warning = sweep
        else:
            hitbox = sweep
    elif s.mode == G_ERUPT_WARN:
        warning = Rect(s.target_x - 20, s.y - 6, 40, 6)
    elif s.mode == G_ERUPT:
        hitbox = Rect(s.target_x - 16, s.y - 80, 32, 80)
    elif s.mode == G_GLIDE_WARN:
        warning = _clip(room, Rect(min(s.x, s.target_x) + (0 if s.facing > 0 else -44),
                                   s.y - 50, abs(s.x - s.target_x) + 44, 16))
    elif s.mode == G_GLIDE:
        hitbox = _clip(room, Rect(s.x + (0 if s.facing > 0 else -44), s.y - 50, 44, 16))
    elif s.mode == G_RAIN_WARN:
        warning = Rect(s.target_x-60, s.y-6, 120, 6)
    elif s.mode == G_RAIN:
        wave, t = divmod(s.timer, RAIN_STEP)
        cx = rain_x(s, wave)
        if t < 27:
            # Accelerate near the floor. Each impact leaves a five-tick gap.
            cy = s.y-187 + 175*t*t//676
            hitbox = Rect(cx-12, cy-12, 24, 24)
    elif s.mode == G_ROSE_WARN:
        warning = Rect(min(s.x, s.target_x), s.y-26, abs(s.target_x-s.x), 24)
    elif s.mode == G_ROSE:
        hitbox = _rose(s)
    vulnerable = s.mode not in (G_WARD, G_ROAR)
    cue = "warn" if warning else "attack" if hitbox else ""
    return Output(s.x, s.y, GARDENER_POSES[s.mode], s.facing, vulnerable, cue, warning,
                  hitbox, _gardener_body(s), effect)


_BRAINS = {MOTH: _moth, WARDEN: _warden, GARDENER: _gardener}


def step(state: ActorState, room: Room, inp: TickInput) -> tuple[ActorState, Output]:
    """Advance one actor by one tick. The given state is not modified."""
    _check_input(inp)
    s = replace(state)
    s.clock = (s.clock + 1) & 0xFFFF
    s.timer = min(s.timer + 1, 0xFFFF)
    s.cooldown = max(0, s.cooldown - 1)
    s.bell_guard = max(0, s.bell_guard - 1)
    s.light_guard = max(0, s.light_guard - 1)
    hit = 0 < inp.hp < s.last_hp
    if s.kind == GARDENER and s.mode != DEAD and not s.reborn and (
            inp.hp <= 0 or s.mode == G_REBIRTH):
        if s.mode != G_REBIRTH:
            _set(s, G_REBIRTH)
            s.last_hp = 0
        if s.timer < REBIRTH_TICKS:
            return s, Output(s.x, s.y, "rebirth", s.facing, False, "", None, None, None,
                             "wilt" if not s.timer else "")
        # Let the player move away before the core restores body contact.
        s.phase, s.reborn, s.turn = 1, 1, 0
        s.last_hp = second_life(inp.hp_max)
        s.bell_guard, s.light_guard, s.cooldown = 0, 90, 0
        lo, hi = gardener_span(room, s.home_x, s.home_y)
        target = _nearest(inp, s.x, s.y)
        s.target_x = _clamp(target.x if target else s.x, lo+46, hi-46)
        s.facing = _sign(s.target_x-s.x, s.facing)
        _set(s, G_RAIN_WARN)
        out = _gardener(s, room, inp._replace(hp=s.last_hp, hp_max=s.last_hp), False)
        return s, replace(out, effect="bloom")
    if inp.hp <= 0 or s.mode == DEAD:
        effect = "" if s.mode == DEAD else "defeated"
        if s.mode != DEAD:
            _set(s, DEAD)
        return s, Output(s.x, s.y, "dead", s.facing, False, "", None, None, None, effect)
    out = _BRAINS[s.kind](s, room, inp, hit)
    s.last_hp = _clamp(inp.hp, 0, 0xFFFF)
    return s, out
