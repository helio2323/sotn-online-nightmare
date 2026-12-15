"""Check both castles against the game banks without loading a disc."""

from unittest import TestCase

from . import bestiario, catalogue


class BestiaryTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = bestiario.build()

    def test_atlas_order_and_team_stats(self):
        entries = self.book["people"]
        self.assertEqual(len(entries), 20)
        for i, person in enumerate(entries):
            zone, index = divmod(i, 4)
            kind = catalogue.KINDS[bool(zone)][index]
            self.assertEqual(person["area"], zone)
            self.assertEqual(person["name"], catalogue.NAMES[zone][index])
            self.assertEqual(person["boss"], kind == 3)
            self.assertEqual(len(person["sides"]), 2)
            for reverse, side in enumerate(person["sides"]):
                with self.subTest(enemy=person["name"], inverted=reverse):
                    room = self.book["rooms"][side["room"]]
                    atlas = catalogue.layout(room["number"], bool(reverse))
                    self.assertIn(kind, [k for k, x, y in atlas["enemies"]])
                    self.assertEqual(side["stats"], [
                        catalogue.stats(zone, kind, n, bool(reverse)) for n in (1, 2, 3)
                    ])

    def test_queen_and_all_eight_actor_keys(self):
        from .scene import ensemble, DIMENSIONS
        self.assertEqual(len(DIMENSIONS), 22)
        for i, (w, h) in DIMENSIONS.items():
            poses = {ensemble()[i, f][1] for f in range(8)}
            self.assertEqual(len(poses), 8, i)
            self.assertTrue(all(len(p) == w*h//2 and any(p) for p in poses))
        for side in self.book["people"][3]["sides"]:
            opening, fury, queen = side["phases"]
            self.assertEqual(queen[0]["name"], "Chuva de rosas")
            self.assertTrue(all(any(c["name"] == "Ressurreição" for c in bar)
                                for bar in (opening, fury)))

    def test_second_form_survives_network_pose_round_trip(self):
        from .wing_combat import Fighter, REBIRTH_TICKS, STRIKE, DEAD
        for zone in range(4):
            for reverse in (False, True):
                home = (3, 540, 224)
                boss = Fighter(*home)
                boss.fall()
                hits = 0
                for tick in range(REBIRTH_TICKS + 250):
                    mirror = Fighter.decode(boss.encode())
                    self.assertEqual(mirror, boss)
                    if tick < REBIRTH_TICKS:
                        self.assertIsNone(mirror.body())
                    else:
                        self.assertTrue(mirror.reborn)
                        self.assertIsNotNone(mirror.body())
                    if mirror.pose == STRIKE:
                        hits += 1
                        self.assertGreater(mirror.rect.w, 0)
                    boss.step(zone, 768, home, tick, [(440, 224)], False, reverse)
                self.assertGreater(hits, 0)
                mirror.fall()
                self.assertEqual(mirror.pose, DEAD)
                self.assertIsNone(mirror.body())
                self.assertFalse(mirror.rect.w)

    def test_other_boss_returns(self):
        for zone, (name, attack, _) in enumerate(bestiario.SECOND_FORMS):
            boss = self.book["people"][7 + zone * 4]
            self.assertEqual(boss["form"], name)
            for side in boss["sides"]:
                opening, second = side["phases"]
                self.assertEqual(second[0]["name"], attack)
                self.assertEqual(opening[-1]["name"], "Ressurreição")
                self.assertTrue(all(not f[3] and not f[6] for f in opening[-1]["frames"]))

    def test_live_frames_and_attacks(self):
        for person in self.book["people"]:
            for side in person["sides"]:
                for phase in side["phases"]:
                    self.assertTrue({"move", "attack"} <= {clip["kind"] for clip in phase})
                    for clip in phase:
                        with self.subTest(enemy=person["name"], move=clip["name"], room=side["room"]):
                            frames = clip["frames"]
                            self.assertTrue(any(f[-1] for f in frames))
                            for frame in frames:
                                for cmd in frame[-1]:
                                    self.assertIn(cmd[0], range(len(person["images"])))
                            if clip["kind"] == "attack":
                                self.assertTrue(any(f[0] == bestiario.HIT and f[6] for f in frames))
