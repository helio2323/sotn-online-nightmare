import unittest
from collections import Counter

import nightmare_inverted_plan as P

AREAS = {"RARE", "RCAT", "RCHI", "RDAI", "RLIB", "RNO0", "RNO1",
         "RNO2", "RNO3", "RNO4", "RNZ0", "RNZ1"}
BATTLE_NAMES = {"The Creature", "Darkwing Bat", "Akmodan II", "Medusa", "Death",
                "Doppelgänger40", "Fake Trio", "Beelzebub", "Galamoth", "Shaft", "Dracula"}


class SwapTests(unittest.TestCase):
    def setUp(self):
        self.rooms = P.rooms()

    def test_rooms_exist_and_areas_covered(self):
        per_area = Counter()
        for key in P.SWAPS:
            self.assertIn(key, self.rooms, key)
            per_area[self.rooms[key][0]] += 1
        self.assertEqual(set(per_area), AREAS)
        for area, n in per_area.items():
            available = len({k for k, v in self.rooms.items()
                             if v[0] == area and k not in P.native_boss_rooms()})
            self.assertTrue(min(2, available) <= n <= 4, area)

    def test_no_native_boss_rooms(self):
        self.assertIn((45, 0), P.native_boss_rooms())
        self.assertFalse(P.native_boss_rooms() & set(P.SWAPS))

    def test_swap_matches_real_row_and_position(self):
        for key, (slot, tipo, orig, x, y, variants, why) in P.SWAPS.items():
            area, w, h, rows = self.rooms[key]
            match = [r for r in rows if (r[8], r[7], r[10], r[5], r[6]) == (slot, tipo, orig, x, y)]
            self.assertEqual(len(match), 1, key)
            self.assertTrue(0 <= x < w * 256 and 0 <= y < h * 256, key)
            self.assertIsInstance(why, str)
            self.assertTrue(why.strip())

    def test_targets_without_children_unless_documented(self):
        for key, (slot, tipo, orig, x, y, *_ ) in P.SWAPS.items():
            same = [r for r in self.rooms[key][3] if (r[5], r[6]) == (x, y)]
            if key not in P.CHILD_RISK:
                self.assertEqual(len(same), 1, key)
            # filhos só aceitos onde a área não oferece alternativa
            elif key in P.CHILD_RISK:
                self.assertIn("filho", P.SWAPS[key][6])

    def test_variants_valid_harder_coherent(self):
        for key, (slot, tipo, orig, x, y, variants, _) in P.SWAPS.items():
            self.assertEqual(len(variants), 3)
            chosen = [v for v in variants if v]
            self.assertTrue(chosen, key)
            base = P.threat(orig)
            last = base or 0
            for v in chosen:
                self.assertIn(v, P.ENCOUNTERS, key)
                self.assertNotEqual(v, orig, key)
                if v in P.BOSS_IDS:
                    self.assertIn(v, P.COMMON_BOSSES, key)
                self.assertEqual(v in P.AIR, orig in P.AIR, key)
                self.assertGreaterEqual(P.threat(v), last, key)
                last = P.threat(v)

    def test_enemy_for(self):
        self.assertEqual(P.enemy_for((42, 4), 1), 386)
        self.assertEqual(P.enemy_for((42, 4), 3), 224)


class ScaleTests(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(P.scale(100, 7, 1), (100, 7))
        self.assertEqual(P.scale(100, 7, 2), (200, 11))
        self.assertEqual(P.scale(100, 7, 3), (300, 14))
        self.assertEqual(P.scale(100, 7, 2, boss=True), (300, 11))
        self.assertEqual(P.scale(100, 7, 3, boss=True), (600, 14))


class BattleTests(unittest.TestCase):
    def test_battles(self):
        self.assertEqual(set(P.BATTLES), BATTLE_NAMES)
        for name, (a, b, how) in P.BATTLES.items():
            self.assertIn(a, P.WAVES)
            self.assertIn(b, P.WAVES)
            self.assertNotEqual(a, b)
            self.assertFalse({a, b} & P.BATTLE_NATIVE.get(name, set()), name)
            self.assertTrue(how.strip())

    def test_battle_extras(self):
        self.assertEqual(P.battle_extras("Death", 1), [])
        self.assertEqual(P.battle_extras("Death", 2), [(243, 600, 9)])
        self.assertEqual([e[0] for e in P.battle_extras("Death", 3)], [243, 254])
        self.assertEqual(P.battle_extras("Death", 3)[1], (254, 1200, 14))


if __name__ == "__main__":
    unittest.main()
