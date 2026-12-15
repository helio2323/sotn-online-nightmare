"""Determinism, counterplay and room-12 texture budget, without a disc."""
import unittest
from dataclasses import replace

from . import catalogue, garden_moves as gm, jardineira, ritual
from .combat import CUE, POSES
from .scene import Scene


class GardenerTests(unittest.TestCase):
    def setUp(self):
        self.room = gm.Room.from_atlas(catalogue.layout(12, False))
        self.boss, = gm.spawn_room(self.room)

    def fight(self, turn, phase=0, x=389):
        s = replace(self.boss, turn=turn, phase=phase)
        player = gm.PlayerInput(x, 224, 2, 0, 80, 80)
        frames = []
        for t in range(210):
            # Crossing behind the caster must not move an existing tell.
            active = player if t < 2 else player._replace(x=608)
            s, out = gm.step(s, self.room, gm.TickInput((active,), 100, 100))
            frames.append((s, out))
            if s.mode == gm.G_RECOVER:
                break
        self.assertEqual(s.mode, gm.G_RECOVER)
        self.assertTrue(out.vulnerable)
        self.assertIsNone(out.hitbox)
        return frames

    def test_glide_has_a_fixed_lane_and_crouch_clearance(self):
        for phase in (0, 1):
            frames = self.fight(1, phase)
            lane, = {o.warning for _, o in frames if o.warning}
            self.assertEqual(sum(s.mode == gm.G_GLIDE_WARN for s, _ in frames), (48, 38)[phase])
            hits = [o.hitbox for _, o in frames if o.hitbox]
            self.assertTrue(any(r.overlaps(gm.Rect(382, 177, 14, 47)) for r in hits))
            for r in hits:
                self.assertTrue(lane.x <= r.x and r.x+r.w <= lane.x+lane.w)
                self.assertFalse(r.overlaps(gm.Rect(382, 194, 14, 30)))
            self.assertLess(frames[-1][0].x, 389)

    def test_contact_tracks_the_glide_and_ends_on_death(self):
        for s, out in self.fight(1):
            if s.mode == gm.G_GLIDE:
                self.assertFalse(out.body.overlaps(gm.Rect(s.x-7, 194, 14, 30)))
                self.assertTrue(out.body.overlaps(gm.Rect(s.x-7, 177, 14, 47)))
        _, out = gm.step(s, self.room, gm.TickInput((gm.PlayerInput(389, 224, 0, 0, 80, 80),), 0, 480))
        self.assertIsNone(out.body)

    def test_window_does_not_drop_her_on_a_ducking_player(self):
        s = replace(self.boss, mode=gm.G_GLIDE, x=434, target_x=361, facing=-1)
        inp = gm.TickInput((gm.PlayerInput(429, 224, 0, 0, 80, 80),), 480, 480,
                           light=gm.Rect(344, 130, 80, 94))
        for _ in range(10):
            s, out = gm.step(s, self.room, inp)
            if s.mode == gm.G_STUNNED:
                break
            self.assertFalse(out.body.overlaps(gm.Rect(422, 194, 14, 30)))
        self.assertEqual(s.mode, gm.G_STUNNED)
        self.assertGreaterEqual(abs(429-s.x), 30)

    def test_crown_counters_noise_but_rewards_silence(self):
        for phase, hp in enumerate((360, 120)):
            for moving in (False, True):
                boss = replace(self.boss, phase=phase, last_hp=hp+1)
                for tick in range(gm.WARD_TICKS[phase]+1):
                    step = moving and tick in (5, 17)
                    p = gm.PlayerInput(420+tick, 224, int(step), 0, 40, 40)
                    boss, out = gm.step(boss, self.room, gm.TickInput((p,), hp, 480))
                    if tick < gm.WARD_TICKS[phase]:
                        self.assertFalse(out.vulnerable)
                        self.assertEqual(boss.mode, gm.G_WARD)
                        self.assertIsNone(out.hitbox)
                        self.assertIsNotNone(out.body)
                        self.assertEqual(gm.ActorState.unpack(boss.pack()).mode, gm.G_WARD)
                self.assertTrue(out.vulnerable)
                self.assertEqual(boss.mode, gm.G_ERUPT_WARN if moving else gm.G_RECOVER)
                if moving:
                    self.assertEqual(boss.target_x, 437)
                boss, _ = gm.step(boss, self.room, gm.TickInput((p,), hp-1, 480))
                self.assertNotEqual(boss.mode, gm.G_WARD)

    def test_guard_breaks_but_transformation_takes_priority(self):
        p = gm.PlayerInput(380, 224, 0, 0, 40, 40)
        base = replace(self.boss, last_hp=480)
        for hp, mode in ((360, gm.G_WARD), (240, gm.G_ROAR)):
            boss, _ = gm.step(base, self.room, gm.TickInput((p,), hp, 480))
            self.assertEqual(boss.mode, mode)
            for light, bell, broken in ((gm.Rect(480, 160, 60, 64), None, gm.G_STUNNED),
                                        (None, 576, gm.G_DISTRACTED)):
                nxt, out = gm.step(boss, self.room, gm.TickInput((p,), hp, 480, light, bell))
                self.assertEqual(nxt.mode, broken if mode == gm.G_WARD else gm.G_ROAR)
                self.assertEqual(out.vulnerable, mode == gm.G_WARD)

    def test_second_life_restores_once_and_keeps_the_first_kill_out_of_the_journal(self):
        p = gm.PlayerInput(420, 224, 0, 0, 70, 80)
        for maximum in (480, 1440, 2880):
            s = self.boss
            for t in range(gm.REBIRTH_TICKS):
                s, out = gm.step(s, self.room, gm.TickInput((p,), -7 if not t else 0, maximum))
                self.assertEqual(s.mode, gm.G_REBIRTH)
                self.assertFalse(out.body or out.hitbox or out.vulnerable or out.effect == "defeated")
                self.assertEqual(gm.ActorState.unpack(s.pack()), s)
            s, out = gm.step(s, self.room, gm.TickInput((p,), 0, maximum))
            self.assertTrue(s.reborn and out.warning)
            self.assertEqual(s.last_hp, maximum*2//3)
            self.assertEqual(gm.ActorState.unpack(s.pack()), s)
            columns = set()
            for _ in range(145):
                s, out = gm.step(s, self.room, gm.TickInput((p,), s.last_hp, maximum*2//3))
                if out.hitbox:
                    columns.add(out.hitbox.x)
            self.assertEqual(len(columns), 3)
            for event in ("defeated", ""):
                s, out = gm.step(s, self.room, gm.TickInput((p,), 0, maximum*2//3))
                self.assertEqual((s.mode, out.effect), (gm.DEAD, event))

    def test_second_phase_rose_returns_high(self):
        for phase in (0, 1):
            frames = self.fight(3, phase)
            hits = [o.hitbox for _, o in frames if o.hitbox]
            self.assertGreater(hits[0].x, hits[40].x)
            self.assertGreaterEqual(min(hits[:40], key=lambda r:r.y).y, 192)
            if phase:
                self.assertEqual(hits[0].x, hits[-1].x)
                self.assertLess(hits[-1].y + hits[-1].h, 194)
            else:
                self.assertEqual(hits[-1].x, min(r.x for r in hits))

    def test_bell_cancels_both_new_attacks(self):
        for turn in (1, 3):
            s, _ = self.fight(turn)[9]
            p = gm.PlayerInput(410, 224, 0, 0, 20, 20)
            s, o = gm.step(s, self.room, gm.TickInput((p,), 100, 100, bell=576))
            self.assertTrue(o.vulnerable and not o.warning and not o.hitbox)
            self.assertEqual(s.mode, gm.G_DISTRACTED)

    def test_footsteps_rotate_without_targeting_dead_or_airborne_players(self):
        p = gm.PlayerInput(455, 224, 1, 0, 30, 30)
        group = (p, p._replace(x=590), p._replace(x=620))
        for turn in range(6):
            s = replace(self.boss, turn=turn)
            self.assertEqual(gm.step(s, self.room, gm.TickInput(group, 100, 100))[0].target_x,
                             group[turn % 3].x)
        quiet = (p._replace(hp=0), p._replace(vy=3), p._replace(vx=0))
        self.assertEqual(gm.step(s, self.room, gm.TickInput(quiet, 100, 100))[0].mode, gm.G_LISTEN)

    def test_mirror_recreates_pose_and_effects_from_wire_state(self):
        self.assertLessEqual(120+gm.STATE_SIZE+CUE.size, 188)
        for phase in (0, 1):
            for turn, distance in enumerate((48, 120, 120, 120)):
                frames = self.fight(turn, phase, self.boss.x - distance)
                for s, out in frames:
                    other = gm.ActorState.unpack(s.pack())
                    cue, *bounds = CUE.unpack(CUE.pack(("", "warn", "attack").index(out.cue),
                                                      *(out.warning or out.hitbox or (0,)*4)))
                    copied = gm.Output(other.x, other.y, POSES[3][other.mode], other.facing, False,
                                       ("", "warn", "attack")[cue], gm.Rect(*bounds) if cue == 1 else None,
                                       gm.Rect(*bounds) if cue == 2 else None, None, "")
                    a, b = Scene(275, 4, s.clock), Scene(275, 4, s.clock)
                    for scene, state, picture in ((a, s, out), (b, other, copied)):
                        ritual.decorate(scene, 12, ritual.ALL)
                        scene.actor(state, picture)
                    self.assertEqual((a.costume, a.raw), (b.costume, b.raw))
                    self.assertIn(a.costume, range(jardineira.COUNT))
                    self.assertLessEqual(jardineira.FX_END+(a.costume+1)*jardineira.STRIDE,
                                         len(jardineira.bank()))
