"""unittest suite for garden_moves. Run from the project root:

    python3 -m unittest test_garden_moves -v
"""

import json
import struct
import sys
import unittest
from dataclasses import fields
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import garden_moves as gm  # noqa: E402
from garden_moves import PlayerInput, Rect, TickInput  # noqa: E402

ATLAS = json.loads((Path(__file__).resolve().parent / "atlas.json")
                   .read_text(encoding="utf-8"))
ROOMS = gm.rooms_from_atlas(ATLAS)


def player(x, y, vx=0, vy=0, hp=80, hp_max=80):
    return PlayerInput(x, y, vx, vy, hp, hp_max)


def tick(*players, hp=100, hp_max=100, light=None, bell=None):
    return TickInput(tuple(players), hp, hp_max, light, bell)


def body(p):
    return Rect(p.x - 8, p.y - 40, 16, 40)


def run(state, room, make_input, ticks):
    """make_input(index, previous_state) -> TickInput. Returns (states, outputs)."""
    states, outputs = [], []
    for i in range(ticks):
        state, out = gm.step(state, room, make_input(i, state))
        states.append(state)
        outputs.append(out)
    return states, outputs


def first_hitbox(outputs):
    return next(i for i, o in enumerate(outputs) if o.hitbox is not None)


def wander(room, home_y, i):
    """Deterministic pressure: two players crossing the room, jumps, light, bell, damage."""
    w = room.width
    p1 = player((i * 5) % w, room.floor, vx=5)
    p2 = player(w - (i * 2) % w, home_y, vx=-2, vy=0 if i % 40 < 30 else -4,
                hp=0 if 400 <= i < 460 else 80)
    light = Rect(p1.x - 16, p1.y - 48, 32, 32) if i % 200 < 20 else None
    bell = p2.x if i % 333 == 0 else None
    return tick(p1, p2, hp=100 - (i // 150) * 10, light=light, bell=bell)


class AtlasTests(unittest.TestCase):
    def test_twelve_rooms_and_spawns(self):
        self.assertEqual(sorted(ROOMS), list(range(1, 13)))
        kinds = [s.kind for room in ROOMS.values() for s in gm.spawn_room(room)]
        self.assertEqual(kinds.count(gm.MOTH), 9)
        self.assertEqual(kinds.count(gm.WARDEN), 6)
        self.assertEqual(kinds.count(gm.GARDENER), 1)
        self.assertNotIn(0, kinds)  # the Lírio stays in flor.py
        self.assertEqual([s.kind for s in gm.spawn_room(ROOMS[12])], [gm.GARDENER])

    def test_every_spawn_has_valid_ground(self):
        for room in ROOMS.values():
            for s in gm.spawn_room(room):
                with self.subTest(room=room.id, kind=s.kind):
                    self.assertTrue(0 < s.x < room.width and 0 < s.y < room.height)
                    if s.kind == gm.MOTH:
                        lo, hi = gm.flight_span(room, s.x, s.y)
                        self.assertTrue(lo < s.x < hi)
                    else:
                        self.assertIsNotNone(room.ledge(s.x, s.y))

    def test_geometry_reading(self):
        room6 = ROOMS[6]
        self.assertEqual(room6.ledge(390, 176), (80, 448))
        self.assertEqual(room6.ground_below(241, 295), 352)  # brass block under the moth
        self.assertEqual(room6.ground_below(100, 0), 176)  # platform above the staircase
        self.assertEqual(room6.ground_below(100, 200), 244)  # stair ramp
        room4 = ROOMS[4]
        self.assertEqual(room4.ledge(600, 224), (152, 616))  # cut by the door gap at 640
        self.assertEqual(gm.warden_span(room4, 600, 224), (546, 606))


class SerializationTests(unittest.TestCase):
    def test_size_limit(self):
        self.assertLessEqual(gm.STATE_SIZE, 32)

    def test_roundtrip_and_authority_replay(self):
        for room in ROOMS.values():
            for start in gm.spawn_room(room):
                with self.subTest(room=room.id, kind=start.kind):
                    s = start
                    for i in range(400):
                        inp = wander(room, start.home_y, i)
                        data = s.pack()
                        self.assertEqual(len(data), gm.STATE_SIZE)
                        copy = gm.ActorState.unpack(data)
                        self.assertEqual(copy, s)
                        s, out = gm.step(s, room, inp)
                        copy, out_copy = gm.step(copy, room, inp)
                        self.assertEqual(copy, s)
                        self.assertEqual(out_copy, out)

    def test_bad_bytes(self):
        with self.assertRaises(struct.error):
            gm.ActorState.unpack(b"\x01" * 10)
        with self.assertRaises(ValueError):
            gm.ActorState.unpack(gm.ActorState(kind=gm.MOTH).pack().replace(b"\x01", b"\x07", 1))

    def test_only_integers(self):
        room = ROOMS[12]
        s = gm.spawn_room(room)[0]
        for i in range(300):
            s, out = gm.step(s, room, wander(room, s.home_y, i))
            for f in fields(s):
                self.assertIs(type(getattr(s, f.name)), int)
            for v in (out.x, out.y, out.facing):
                self.assertIs(type(v), int)
            for r in (out.warning, out.hitbox, out.body):
                if r is not None:
                    self.assertTrue(all(type(v) is int for v in r))


class InputTests(unittest.TestCase):
    def test_player_count_and_types(self):
        room = ROOMS[12]
        s = gm.spawn_room(room)[0]
        with self.assertRaises(ValueError):
            gm.step(s, room, tick())
        with self.assertRaises(ValueError):
            gm.step(s, room, tick(*[player(100, 224)] * 4))
        with self.assertRaises(TypeError):
            gm.step(s, room, tick(player(100.5, 224)))
        for n in (1, 2, 3):
            gm.step(s, room, tick(*[player(100, 224)] * n))

    def test_step_does_not_mutate(self):
        room = ROOMS[12]
        s = gm.spawn_room(room)[0]
        before = s.pack()
        gm.step(s, room, tick(player(480, 224, vx=1)))
        self.assertEqual(s.pack(), before)

    def test_death(self):
        room = ROOMS[10]
        s = gm.spawn(gm.MOTH, 239, 135)
        s, out = gm.step(s, room, tick(player(279, 224), hp=0))
        self.assertEqual((out.pose, out.effect, out.hitbox), ("dead", "defeated", None))
        s, out = gm.step(s, room, tick(player(279, 224), hp=0))
        self.assertEqual(out.effect, "")


class MothTests(unittest.TestCase):
    room = ROOMS[10]

    def start(self):
        return gm.spawn(gm.MOTH, 239, 135)

    def test_stays_inside_its_gap(self):
        for room in ROOMS.values():
            for start in [s for s in gm.spawn_room(room) if s.kind == gm.MOTH]:
                lo, hi = gm.flight_span(room, start.home_x, start.home_y)
                band = start.home_y - gm.MOTH_H
                with self.subTest(room=room.id, x=start.home_x):
                    _, outs = run(start, room, lambda i, _: wander(room, start.home_y, i), 900)
                    for o in outs:
                        self.assertTrue(lo <= o.x <= hi)
                        self.assertGreaterEqual(o.y, room.ceiling_above(o.x, band) + gm.MOTH_H)
                        self.assertLessEqual(o.y, room.ground_below(o.x, band) - 2)
                    self.assertTrue(any(o.pose == "dive" for o in outs))

    def test_telegraphed_dive_then_punish_window(self):
        p = player(279, 224)
        _, outs = run(self.start(), self.room, lambda i, _: tick(p), 160)
        i = first_hitbox(outs)
        self.assertGreaterEqual(i, gm.AIM_TICKS)
        self.assertTrue(all(o.cue == "warn" and o.pose == "aim" for o in outs[i - gm.AIM_TICKS:i]))
        dive = [o for o in outs if o.hitbox is not None]
        self.assertTrue(any(o.hitbox.overlaps(body(p)) for o in dive))
        end = max(k for k, o in enumerate(outs) if o.hitbox is not None)
        window = 0
        while end + 1 + window < len(outs) and outs[end + 1 + window].vulnerable:
            window += 1
        self.assertGreaterEqual(window, gm.SETTLE_TICKS)
        self.assertEqual(outs[end + 1].pose, "settled")

    def test_target_locks_and_can_be_dodged(self):
        pos = {"x": 279}

        def make(i, prev):
            if prev.mode == gm.M_AIM and prev.timer >= gm.AIM_TRACK:
                pos["x"] += 3
            return tick(player(pos["x"], 224, vx=3 if pos["x"] != 279 else 0))

        state, outs, players = self.start(), [], []
        for i in range(120):
            inp = make(i, state)
            state, out = gm.step(state, self.room, inp)
            outs.append(out)
            players.append(inp.players[0])
            if out.pose == "settled":
                break
        warns = [o.warning for o in outs if o.cue == "warn"]
        locked = warns[gm.AIM_TRACK + 1:]
        self.assertEqual(len(set(locked)), 1)
        for o, p in zip(outs, players):
            if o.hitbox is not None:
                self.assertFalse(o.hitbox.overlaps(body(p)))

    def test_hit_during_aim_stuns(self):
        s = self.start()
        s, out = gm.step(s, self.room, tick(player(279, 224)))
        self.assertEqual(out.pose, "aim")
        s, out = gm.step(s, self.room, tick(player(279, 224), hp=90))
        self.assertEqual((out.pose, out.effect, out.vulnerable, out.hitbox),
                         ("stunned", "stunned", True, None))

    def test_light_lures_then_guard(self):
        light = Rect(300, 100, 32, 32)
        far = player(239, 20)  # above the moth: never a dive target
        _, outs = run(self.start(), self.room, lambda i, _: tick(far, light=light), 260)
        self.assertEqual(outs[0].effect, "lured")
        lured = outs[:gm.LURE_TICKS]
        self.assertTrue(all(o.pose == "lured" and o.vulnerable and o.hitbox is None for o in lured))
        self.assertFalse(any(o.pose == "lured" for o in outs[gm.LURE_TICKS:gm.LURE_TICKS + 150]))


class WardenTests(unittest.TestCase):
    room = ROOMS[2]

    def start(self):
        return gm.spawn(gm.WARDEN, 474, 112)

    def test_patrol_covers_ledge_and_never_leaves(self):
        lo, hi = gm.warden_span(self.room, 474, 112)
        self.assertEqual((lo, hi), (420, 528))
        below = player(470, 224)  # on the floor, not on the guarded ledge
        _, outs = run(self.start(), self.room, lambda i, _: tick(below), 600)
        xs = [o.x for o in outs]
        self.assertEqual((min(xs), max(xs)), (lo, hi))
        self.assertTrue(all(o.y == 112 and o.hitbox is None for o in outs))

    def test_all_wardens_stay_on_their_ledge(self):
        for room in ROOMS.values():
            for start in [s for s in gm.spawn_room(room) if s.kind == gm.WARDEN]:
                ledge = room.ledge(start.home_x, start.home_y)
                with self.subTest(room=room.id):
                    _, outs = run(start, room, lambda i, _: wander(room, start.home_y, i), 900)
                    for o in outs:
                        self.assertEqual(o.y, start.home_y)
                        self.assertEqual(room.ledge(o.x, o.y), ledge)
                        if o.hitbox:
                            self.assertTrue(0 <= o.hitbox.x and o.hitbox.x + o.hitbox.w <= room.width)

    def test_heat_then_avoidable_band(self):
        target = player(440, 112)
        _, outs = run(self.start(), self.room, lambda i, _: tick(target), 120)
        self.assertEqual(outs[0].effect, "lantern_heating")
        i = first_hitbox(outs)
        self.assertEqual(i, gm.HEAT_TICKS)
        band = outs[i].hitbox
        self.assertTrue(all(o.cue == "warn" and o.warning == band and o.vulnerable
                            for o in outs[:i]))
        self.assertEqual(outs[i].effect, "light_band")
        self.assertEqual(sum(o.hitbox is not None for o in outs), gm.BEAM_TICKS)
        self.assertTrue(band.overlaps(body(target)))
        self.assertFalse(band.overlaps(body(player(440, 112 - gm.BAND_TOP - 4))))  # jumped
        self.assertFalse(band.overlaps(body(player(490, 112))))  # behind the lantern
        self.assertFalse(band.overlaps(body(player(440, 224))))  # dropped to the floor
        after = outs[i + gm.BEAM_TICKS:i + gm.BEAM_TICKS + gm.COOL_TICKS]
        self.assertTrue(all(o.pose == "cool" and o.vulnerable for o in after))

    def test_does_not_see_behind(self):
        _, outs = run(self.start(), self.room, lambda i, _: tick(player(520, 112)), 30)
        self.assertTrue(all(o.cue == "" for o in outs))

    def test_hit_during_heat_staggers(self):
        s = self.start()
        s, out = gm.step(s, self.room, tick(player(440, 112)))
        self.assertEqual(out.pose, "heat")
        s, out = gm.step(s, self.room, tick(player(440, 112), hp=80))
        self.assertEqual((out.pose, out.effect, out.hitbox), ("stagger", "lantern_dropped", None))

    def test_bell_turns_it_away_once(self):
        below = player(470, 224)

        def make(i, _):
            return tick(below, bell=600 if i in (0, 80) else None)

        _, outs = run(self.start(), self.room, make, 90)
        self.assertEqual((outs[0].pose, outs[0].facing, outs[0].effect), ("alert", 1, "bell_heard"))
        self.assertTrue(all(o.pose == "alert" and o.vulnerable for o in outs[:gm.ALERT_TICKS]))
        self.assertEqual(outs[80].pose, "patrol")


class GardenerTests(unittest.TestCase):
    room = ROOMS[12]

    def start(self):
        return gm.spawn_room(self.room)[0]

    def test_still_player_is_not_heard(self):
        _, outs = run(self.start(), self.room, lambda i, _: tick(player(450, 224)), 300)
        self.assertTrue(all(o.pose == "listen" and o.cue == "" for o in outs))
        jumper = player(450, 200, vx=2, vy=-3)
        _, outs = run(self.start(), self.room, lambda i, _: tick(jumper), 60)
        self.assertTrue(all(o.pose == "listen" for o in outs))

    def test_footsteps_sweep_with_punish_window(self):
        walker = player(470, 224, vx=1)
        _, outs = run(self.start(), self.room, lambda i, _: tick(walker), 200)
        self.assertEqual(outs[0].pose, "stalk")
        i = first_hitbox(outs)
        warn = gm.SWEEP_WARN_TICKS[0]
        self.assertTrue(all(o.pose == "sweep_warn" and o.warning == outs[i].hitbox
                            for o in outs[i - warn:i]))
        self.assertTrue(outs[i].hitbox.overlaps(body(walker)))
        self.assertFalse(outs[i].hitbox.overlaps(body(player(470, 194))))  # jumped over the roots
        strike = gm.STRIKE_TICKS[0]
        recover = outs[i + strike:i + strike + gm.RECOVER_TICKS[0]]
        self.assertTrue(all(o.pose == "recover" and o.vulnerable and o.hitbox is None
                            for o in recover))

    def test_root_pillar_locks_on_heard_position(self):
        pos = {"x": 300}

        def make(i, _):
            if i >= 2:
                pos["x"] += 3
            return tick(player(pos["x"], 224, vx=3))

        state, outs, players = self.start(), [], []
        for i in range(80):
            inp = make(i, state)
            state, out = gm.step(state, self.room, inp)
            outs.append(out)
            players.append(inp.players[0])
        i = first_hitbox(outs)
        warn = gm.ERUPT_WARN_TICKS[0]
        marks = {o.warning for o in outs[i - warn:i]}
        self.assertEqual(len(marks), 1)
        mark = marks.pop()
        self.assertEqual(mark.x + mark.w // 2, 300)
        pillar = outs[i].hitbox
        self.assertEqual(pillar.x + pillar.w // 2, 300)
        self.assertFalse(pillar.overlaps(body(players[i])))  # the runner already left

    def test_bell_cancels_telegraph(self):
        walker = player(470, 224, vx=1)
        _, outs = run(self.start(), self.room,
                      lambda i, _: tick(walker, bell=700 if i == 2 else None), 110)
        self.assertEqual(outs[1].pose, "sweep_warn")
        self.assertEqual(outs[2].effect, "bell_heard")
        distracted = outs[2:2 + gm.DISTRACT_TICKS[0]]
        self.assertTrue(all(o.pose == "distracted" and o.vulnerable and o.hitbox is None
                            for o in distracted))
        self.assertGreater(distracted[-1].x, outs[1].x)  # walked towards the bell

    def test_light_stuns_once_per_guard(self):
        walker = player(470, 224, vx=1)
        light = Rect(480, 150, 40, 40)
        _, outs = run(self.start(), self.room, lambda i, _: tick(walker, light=light), 200)
        stun = gm.GARDENER_STUN_TICKS[0]
        self.assertEqual(outs[0].effect, "stunned")
        self.assertTrue(all(o.pose == "stunned" and o.vulnerable for o in outs[:stun]))
        self.assertFalse(any(o.pose == "stunned" for o in outs[stun:stun + 100]))

    def test_second_phase(self):
        walker = player(470, 224, vx=1)
        _, outs = run(self.start(), self.room, lambda i, _: tick(walker, hp=50), 260)
        self.assertEqual(outs[0].effect, "phase_two")
        roar = outs[:gm.ROAR_TICKS]
        self.assertTrue(all(o.pose == "roar" and not o.vulnerable and o.hitbox is None for o in roar))
        i = first_hitbox(outs)
        warn = 0
        while outs[i - 1 - warn].cue == "warn":
            warn += 1
        self.assertEqual(warn, gm.SWEEP_WARN_TICKS[1])
        first_recover = next(k for k, o in enumerate(outs) if o.pose == "recover")
        poses = [o.pose for o in outs[i:first_recover]]
        self.assertIn("sweep", poses)
        self.assertIn("erupt_warn", poses)
        self.assertIn("erupt", poses)
        window = outs[first_recover:first_recover + gm.RECOVER_TICKS[1]]
        self.assertTrue(all(o.pose == "recover" and o.vulnerable for o in window))

    def test_never_leaves_the_nave(self):
        lo, hi = gm.gardener_span(self.room, 509, 224)

        def make(i, _):
            x = 20 + (i * 3) % 730
            return tick(player(x, 224, vx=3), hp=100 - (i // 300) * 20,
                        bell=x if i % 400 == 399 else None)

        _, outs = run(self.start(), self.room, make, 1200)
        for o in outs:
            self.assertTrue(lo <= o.x <= hi and o.y == 224)
            for r in (o.hitbox, o.warning):
                if r is not None:
                    self.assertTrue(0 <= r.x and r.x + r.w <= self.room.width and r.y >= 0)
        self.assertTrue(any(o.hitbox is not None for o in outs))


if __name__ == "__main__":
    unittest.main()
