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
        self.assertEqual(len(DIMENSIONS), 18)
        for i, (w, h) in DIMENSIONS.items():
            poses = {ensemble()[i, f][1] for f in range(8)}
            self.assertEqual(len(poses), 8, i)
            self.assertTrue(all(len(p) == w*h//2 and any(p) for p in poses))
        for side in self.book["people"][3]["sides"]:
            opening, fury, queen = side["phases"]
            self.assertEqual(queen[0]["name"], "Chuva de rosas")
            self.assertTrue(all(any(c["name"] == "Ressurreição" for c in bar)
                                for bar in (opening, fury)))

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
