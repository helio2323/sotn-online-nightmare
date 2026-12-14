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
                    self.assertIn(a.costume, range(44))
                    self.assertLessEqual(jardineira.FX_END+(a.costume+1)*jardineira.STRIDE,
                                         len(jardineira.bank()))
