"""Headless Ultimate campaign tests with independent cores and real UDP links."""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "launcher"))
from session import OnlineSession, Session
from link.mailbox import BOSS, CMD_ARRIVE, IN_PLAY, ROLE_AUTHORITY, ROLE_GUEST
from module import ultimate_disc
from nightmare import DEFS, STRIDE, COUNT, baseline
from nightmare_native import LAYOUTS, SPAWNS
from nightmare_v5 import UNITS, ENCOUNTERS, TARGETS
import rules


def actors(g):
    data = g.read_bytes("g_Entities", 256 * 188)
    return [(k, *struct.unpack_from("<Hxxhh", data, k * 188 + 58)) for k in range(64, 256)
            if struct.unpack_from("<H", data, k * 188 + 38)[0]]


def setup(games, night=True, journey=False):
    config = rules.clean({"edition": "nightmare" if night else "normal", "max_players": 3})
    for k, g in enumerate(games):
        g.host("set_rules", rules.encode(config), config if k == 0 else None, nightmare=night, journey=journey)


def travel(s, games, stage, room, x, y, frames=230):
    for g in games:
        g.mailbox("command", CMD_ARRIVE, stage, 8 * room, x, y)
    s.step(frames)
    for g in games:
        me = g.mailbox("self_presence")
        assert (me.stage, me.room_id) == (stage, room * 8), (g.name, me)


def assert_stats(g, n):
    data = g.read_bytes(DEFS, COUNT * STRIDE)
    for who, (enemy, hp, attack) in UNITS.items():
        stats = struct.unpack_from("<hh", data, enemy * STRIDE + 4)
        boss = any(idx == enemy and is_boss for _, _, _, parties, _ in ENCOUNTERS
                   for mode in parties for idx, is_boss in mode)
        expected = (hp * ((1, 3, 6)[n-1] if boss else n), (attack * (n+1) + 1) // 2)
        assert stats == expected, (g.name, who, stats, expected)


def assert_actor(g, enemy, hp, attack):
    found = [(h, a) for _, idx, h, a in actors(g) if idx == enemy and 0 < h < 32767]
    assert (hp, attack) in found, (g.name, enemy, hp, attack, found)


def test_combat(n, out):
    cue = ultimate_disc()
    with (Session(cue, ("nz0",) * n) if n > 1 else
          OnlineSession(cue, "nz0", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(80)
        base = baseline(cue)
        for who, (idx, hp, atk) in UNITS.items():
            assert base[idx] == (hp, atk), who
        for g in games:
            assert_stats(g, n)
        travel(s, games, 12, 16, 865, 389)
        roles = [g.mailbox("self_presence").role for g in games]
        if n > 1:
            assert roles.count(ROLE_GUEST) == n-1 and roles.count(ROLE_AUTHORITY) == 1, roles
        for g in games:
            assert_actor(g, 243, (200, 600, 1200)[n-1], (6, 9, 12)[n-1])
            assert_actor(g, 254, (200, 600, 1200)[n-1], (7, 11, 14)[n-1])
        games[0].screenshot().save(out / f"laboratorio-{n}.png")
        travel(s, games, 65, 2, 210, 140)
        for g in games:
            assert_actor(g, 175, 32 * n, (20, 30, 40)[n-1])
        travel(s, games, 24, 0, 120, 135, 420)
        for g in games:
            assert_actor(g, 307, (400, 1200, 2400)[n-1], (25, 38, 50)[n-1])
        print("V5", n, "players, 129 definitions, Warg, Slogra, Gaibon and Richter OK", flush=True)


def test_resident(n, out):
    # Camera positions that leave enough space to see the new actor.
    views = {0: (1363, 154, 276), 22: (346, 175, 300), 26: (255, 1052, 270),
             44: (384, 572, 250), 55: (419, 170, 265)}
    with Session(ultimate_disc(), ("nz0",) * n) as s:
        setup(s.games)
        s.step(70)
        for stage, (card, size, *_, kind, slot) in SPAWNS.items():
            if size != n:
                continue
            _, room, a, b, old, new = LAYOUTS[stage]
            enemy, boss = ENCOUNTERS[card][3][n-1][0]
            _, hp, attack = next(v for v in UNITS.values() if v[0] == enemy)
            x, y, wait = views[card]
            travel(s, s.games, stage, room // 8, x, y, wait)
            for g in s.games:
                assert g.read_bytes(a, 10) == g.read_bytes(b, 10) == new
                def field(offset, index=slot):
                    return g.read("g_Entities", "<H", 188 * index + offset)
                assert (field(38), field(58)) == (kind, enemy), (card, g.name, actors(g))
                assert field(62) == hp * n and field(64) == (attack * (n+1) + 1) // 2
                assert field(86) and field(2) < 256 and field(6) < 224, (card, field(86), field(2), field(6))
                screen = g.screenshot().convert("RGB")
                screen.save(out / f"v5-{card}-{g.name}.png")
                if card == 0:
                    assert field(58, 112) == 175
                if card == 22:
                    assert field(90) == 76 and field(58, 90) == field(58, 94) == 75
                    assert field(58, 102) == field(58, 103) == 12
                if card == 26:
                    assert field(58, 76) == 6 and field(38, 75) == 0
                    assert field(44) == 3 and field(0x30) == 2
                if card == 55:
                    # With depth 92, every stat and VRAM page matches but
                    # the green coat is fully hidden by the architecture.
                    assert field(36) == 136
                    cx, cy = field(2), field(6)
                    coat = screen.crop((cx-20, cy-22, cx+20, cy+22))
                    green = sum(count for count, (r, gch, bch) in coat.getcolors(2048)
                                if gch >= 40 and gch > r + 10 and gch > bch + 15)
                    assert green >= 12, (card, g.name, green)
            if card == 26:
                s.step(140)
                for g in s.games:
                    assert g.read("g_Entities", "<H", 74 * 188 + 44) == 5
            print("Resident", card, n, "players, slot", slot, "enemy", enemy, "OK", flush=True)


def test_duelist(out, bypass):
    # Two independent character inputs. No damage/HP injection, time skips
    # or room commands during combat or passage.
    with Session(ultimate_disc(), ("nz0", "nz0")) as s:
        setup(s.games)
        s.step(65)
        x, wait = (1334, 263) if bypass else (1384, 240)
        travel(s, s.games, 65, 2, x, 154, wait)
        for g in s.games:
            assert_actor(g, 111, 246, 30)
            assert_actor(g, 175, 64, 30)
        if bypass:
            s.step(32, ("right+cross",) * 2)
            for g in s.games:
                g.screenshot().save(out / f"passage-{g.name}.png")
            s.step(16, ("right+cross",) * 2)
            s.step(140, ("right",) * 2)
            for g in s.games:
                assert g.mailbox("self_presence").x > 1580 and g.snapshot()["hp"] == 85
                assert_actor(g, 111, 246, 30)
            print("NO3 02, two players jumped past the live duelist unharmed", flush=True)
        else:
            for tick in range(72):
                pad = ("left+" if 41 <= tick < 70 else "") + "down"
                if tick % 3 == 0:
                    pad += "+square"
                s.step(4, (pad, pad))
                if tick in (2, 15, 39, 55):
                    for g in s.games:
                        g.screenshot().save(out / f"duel-{tick}-{g.name}.png")
                        if tick == 15:
                            assert 0 < g.read("g_Entities", "<h", 128*188+62) < 246
                            assert 0 < g.snapshot()["hp"] < 85
            for g in s.games:
                assert not any(slot in (128, 129) for slot, *_ in actors(g))
            print("NO3 02, Grave Keeper hit both clients and was defeated, both slots cleared", flush=True)
        travel(s, s.games, 10, 9, 123, 171, 265)
        for g in s.games:
            assert_actor(g, 111, 246, 30)
            assert g.read("g_api", "<I", 20) == 0x8018002c


def test_fliers(n, out):
    with Session(ultimate_disc(), ("nz0",)*n) as s:
        setup(s.games)
        s.step(65)
        for card in ([4] if n == 2 else [4, 44]):
            stage, room, slot, _, _, x, y = TARGETS[card]
            if card == 44:
                x, y = 455, 578  # land on the balcony above the shaft
            travel(s, s.games, stage, room // 8, x, y, 250)
            expected = (239, 52, 27) if n == 2 else (284, 129, 20)
            health = [g.snapshot()["hp"] for g in s.games]
            for g in s.games:
                assert_actor(g, *expected)
                assert g.read("g_Entities", "<H", 188*slot+58) == expected[0]
                if card == 4:
                    assert all(g.read("g_Entities", "<H", 188*i+58) == 64 for i in (99, 100, 101))
            s.step(60)
            for g in s.games:
                g.screenshot().save(out / f"flight-{card}-{n}-{g.name}.png")
            s.step(40)
            for g, hp in zip(s.games, health):
                assert 0 < g.snapshot()["hp"] < hp, (card, n, g.name, hp, g.snapshot()["hp"])
            print("Flight", card, n, "players, enemy", expected[0], "dive OK", flush=True)


def test_skeletons(n, out):
    with Session(ultimate_disc(), ("nz0",)*n) as s:
        setup(s.games)
        s.step(65)
        for card in ([5] if n == 2 else [5, 22]):
            stage, room, slot, _, _, x, y = TARGETS[card]
            if card == 22:
                x, y = 330, 158
            travel(s, s.games, stage, room // 8, x, y, 250)
            hp = [g.snapshot()["hp"] for g in s.games]
            for g in s.games:
                assert_actor(g, *( (118, 60, 18) if n == 2 else (116, 60, 80) ))
            s.step(50 if n == 2 else 60)
            for g in s.games:
                g.screenshot().save(out / f"guard-{card}-{n}-{g.name}.png")
                assert g.read("g_Entities", "<H", 188*(slot+1)+70)
                if n == 3:
                    assert g.read("g_Entities", "<H", 188*(slot+1)+86) == 21
            s.step(50)
            for g, before in zip(s.games, hp):
                assert not g.read("g_Entities", "<H", 188*(slot+1)+70)
                if n == 2 or card == 22:
                    assert 0 < g.snapshot()["hp"] < before
            print("Guard", card, n, "players, strike and recovery OK", flush=True)


DEPTHS = (
    (70, 89, 115, 263), (71, 98, 228, 244), (74, 175, 473, 262),
    (77, 242, 123, 270), (78, 100, 610, 258), (80, 725, 126, 265),
    (86, 164, 346, 252), (94, 1022, 153, 246), (96, 163, 515, 255),
    (98, 954, 891, 270),
)


def test_surprises(n, out):
    from nightmare_visitors import MARK
    cue = ultimate_disc()
    with (Session(cue, ("entrance",)*n) if n > 1 else
          OnlineSession(cue, "entrance", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(65)
        for card, x, y, wait in (
            (139, 107, 171, 248), (140, 448, 602, 265), (141, 439, 119, 273),
            (145, 1077, 161, 263), (146, 641, 146, 235), (147, 547, 126, 291)
        ):
            stage, room, slot, _, before, *_ = TARGETS[116 if card == 145 else card]
            if card in (139, 145, 147):
                travel(s, games, stage, room//8, x, y, 234)
                for g in games:
                    assert g.read(g.entity(slot)+124, "<H") != ENCOUNTERS[card][3][0][0][0]
                travel(s, games, 1, 4, 110, 120, 260)
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                if card == 141:
                    g.write("g_CastleFlags", 1, "B", 0xc3)
                if card == 146:
                    g.write("g_Settings", 1, "<I", 0x30+4*4)
            travel(s, games, stage, room//8, x, y, wait)
            if card == 146:
                for g in games:
                    assert g.read(g.entity(80)+58, "<H") == 124
                    assert g.read(g.entity(82)+58, "<H") == 124
                    fallen = g.entity(82 if n != 3 else 80)
                    g.write(fallen+62, 0, "<h")
                    g.write(fallen+52, g.read(fallen+52) | 256)
                    g.write(fallen+60, 0, "<H")
                slot = 82 if n == 3 else 80
                s.step(45)
            enemy = ENCOUNTERS[card][3][n-1][0][0]
            _, hp, atk = next(v for v in UNITS.values() if v[0] == enemy)
            for g in games:
                actor = g.entity(slot)
                image = g.screenshot()
                if card == 147:
                    # Loading large sprites during the warp used to leave
                    # a strip of bad tiles above the HUD on the next roof.
                    assert not any(max(image.getpixel((i, j))[:3]) > 100
                                   for i in range(64) for j in range(17))
                image.save(out / f"extra-{card}-{n}-{g.name}.png")
                assert g.read(actor+120) == MARK, (card, n, g.name, actors(g))
                assert g.read(actor+124, "<H") == enemy, (card, n, g.name)
                assert g.read(actor+62, "<h") == hp*(1, 3, 6)[n-1], (card, actors(g))
                assert g.read(actor+64, "<h") == (atk*(n+1)+1)//2, (card, actors(g))
                assert g.read(actor+58, "<H") == before
                assert not g.mailbox("self_presence").flags & BOSS
                assert g.snapshot()["hp"] > 0, (card, n)
            print("Surprise", card, n, "players OK", flush=True)


def test_return(n, out):
    from nightmare_visitors import MARK
    cue = ultimate_disc()
    with (Session(cue, ("entrance",)*n) if n > 1 else
          OnlineSession(cue, "entrance", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(65)
        travel(s, games, 11, 2, 1513, 1890, 245)
        for g in games:
            assert g.read(g.entity(130)+58, "<H") == 6
            assert g.read(g.entity(130)+120) != MARK
            g.write("g_Status", 3, "B", 13)
        for card, x, y, wait in (
            (99, 547, 126, 267), (100, 919, 812, 255),
            (110, 1513, 1890, 268), (116, 1083, 161, 254),
            (112, 514, 1800, 289), (117, 436, 173, 290),
            (111, 1513, 1890, 272), (123, 83, 434, 238)
        ):
            if n == 1 and card not in (111, 123):
                continue
            stage, room, slot, _, before, *_ = TARGETS[card]
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                if card == 111:
                    if n == 3:
                        g.write("g_Status", 34, "<I", 0x29c+g.status_shift()+8)
                    else:
                        g.write("g_Status", 1, "B", 0xd6+34)
            if n == 1 and card == 111:
                travel(s, games, 7, 2, 1083, 161, 239)
            travel(s, games, stage, room//8, x, y, wait)
            for g in games:
                actor = g.entity(slot)
                if card == 123:
                    assert g.read(actor+58, "<H") == 254
                    assert g.read(actor+62, "<h") == (200, 1500, 3000)[n-1], actors(g)
                    assert g.read(g.entity(80)+58, "<H") == 243
                else:
                    source = 144 if n == 1 else card
                    enemy, boss = ENCOUNTERS[source][3][n-1][0]
                    _, hp, atk = next(v for v in UNITS.values() if v[0] == enemy)
                    assert g.read(actor+120) == MARK, (card, n, g.name, actors(g))
                    assert g.read(actor+124, "<H") == enemy, (card, n, g.name)
                    assert g.read(actor+62, "<h") == hp*((1, 3, 6)[n-1] if boss else n)
                    assert g.read(actor+64, "<h") == (atk*(n+1)+1)//2, (card, actors(g))
                    assert g.read(actor+58, "<H") == (before if card in (110, 111) else enemy)
                    assert not g.mailbox("self_presence").flags & BOSS
                if card == 112:
                    assert g.snapshot()["hp"] == 85
                assert g.snapshot()["hp"] > 0, (card, n)
                g.screenshot().save(out / f"return-{card}-{n}-{g.name}.png")
            print("Return", card, n, "players OK", flush=True)


def test_depths(n, out):
    from nightmare_visitors import MARK
    cue = ultimate_disc()
    with (Session(cue, ("entrance",)*n) if n > 1 else
          OnlineSession(cue, "entrance", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(65)
        if n == 3:
            travel(s, games, 9, 25, 98, 228, 250)
            for g in games:
                assert g.read(g.entity(112)+58, "<H") == 350
                assert not g.read(g.entity(112)+120) == MARK
        for card, x, y, wait in DEPTHS:
            if n == 1 and card not in (86, 98):
                continue
            stage, room, slot, _, before, *_ = TARGETS[card]
            source = {86: 142, 98: 143}[card] if n == 1 else card
            enemy, boss = ENCOUNTERS[source][3][n-1][0]
            _, hp, atk = next(v for v in UNITS.values() if v[0] == enemy)
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                if card == 71:
                    g.write("g_Status", 3, "B", 14)
            travel(s, games, stage, room//8, x, y, wait)
            for g in games:
                actor = g.entity(slot)
                assert g.read(actor+120) == MARK, (card, n, g.name, actors(g))
                assert g.read(actor+124, "<H") == enemy, (card, n, g.name)
                assert g.read(actor+62, "<h") == hp*((1, 3, 6)[n-1] if boss else n)
                assert g.read(actor+64, "<h") == (50 if enemy == 350 else (atk*(n+1)+1)//2)
                assert g.read(actor+58, "<H") == (before if boss else enemy)
                assert not g.mailbox("self_presence").flags & BOSS
                assert g.snapshot()["hp"] > 0, (card, n)
                if card == 74 and n == 3:
                    assert not any(i in (82, 86) and who == 108 for i, who, *_ in actors(g))
                g.screenshot().save(out / f"depths-{card}-{n}-{g.name}.png")
            if card == 86:
                s.step(72)
                for g in games:
                    assert g.read(g.entity(82)+58, "<H") == 225
                    assert [i for i, who, *_ in actors(g) if who == 225 and
                            g.read(g.entity(i)+120) == MARK and i not in (80, 81)] == [82]
                    assert not g.mailbox("self_presence").flags & BOSS
                    g.screenshot().save(out / f"summon-{n}-{g.name}.png")
            if card == 96 and n == 2:
                for g in games:
                    g.write(g.entity(84)+62, 0, "<h")
                s.step(12)
                for g in games:
                    assert_actor(g, 40, 22, 14)
                    assert g.read(g.entity(84)+58, "<H") == 40
                    g.screenshot().save(out / f"pilot-{g.name}.png")
            if card == 98:
                s.step(75)
                for g in games:
                    assert not g.mailbox("self_presence").flags & BOSS
                    assert g.read(g.entity(96)+124, "<H") == enemy
            print("Depths", card, n, "players, enemy", enemy, "OK", flush=True)
        if n == 2:
            travel(s, games, 4, 7, 1022, 153, 260)
            for g in games:
                g.write("g_Settings", 1, "<I", 0x30+4)
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
            travel(s, games, 4, 8, 954, 891, 260)
            for g in games:
                at = g.entity(96)
                assert g.read(at+124, "<H") == 372 and g.read(at+120) == MARK
                assert g.read(at+62, "<h") == 3*next(v[1] for v in UNITS.values() if v[0] == 372)
                assert g.read(at+58, "<H") == 133
                assert not g.mailbox("self_presence").flags & BOSS
                g.screenshot().save(out / f"extra-143-2-{g.name}.png")
            print("NO2 return after Olrox, 2 players OK", flush=True)


# card, position, frames to capture. Walk-up cameras and ground levels differ
# from the original source checks, which aim to find the entity slot.
MID_ROUTE = (
    (25, 431, 146, 276), (26, 232, 1052, 270),
    (35, 380, 158, 255), (39, 1630, 120, 255), (37, 120, 134, 237),
    (48, 1770, 493, 270), (51, 186, 368, 272),
    (53, 282, 139, 272), (55, 420, 173, 268), (63, 445, 410, 264),
    (85, 286, 137, 265), (92, 387, 154, 286), (103, 77, 365, 252),
)


def test_patrols(n, out):
    from nightmare_patrols import EXCLUDES
    from nightmare_visitors import MARK
    from nightmare_encounters import companion
    with Session(ultimate_disc(), ("entrance",)*n) as s:
        games = s.games
        setup(games)
        s.step(70)
        travel(s, games, 2, 9, 1630, 120, 253)
        for g in games:
            assert g.read(g.entity(106)+58, "<H") == 251
            assert g.read(g.entity(106)+120) != MARK
        for card, x, y, wait in MID_ROUTE:
            if card in (26, 55) and n == 2:
                continue  # covered by test_resident
            stage, room, slot, kind, before, *_ = TARGETS[card]
            enemy, boss = ENCOUNTERS[card][3][n-1][0]
            _, hp, atk = next(v for v in UNITS.values() if v[0] == enemy)
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                if card == 39:
                    g.write("g_Status", 3, "B")
            travel(s, games, stage, room//8, x, y, wait)
            for g in games:
                actor = g.entity(slot)
                assert g.read(actor+120) == MARK, (g.name, n, card, actors(g))
                assert g.read(actor+124, "<H") == enemy
                assert g.read(actor+62, "<h") == hp*n, (card, g.name, actors(g))
                expected = 40 if enemy == 224 else (atk*(n+1)+1)//2
                assert g.read(actor+64, "<h") == expected
                assert g.read(actor+58, "<H") == (before if enemy == 323 else enemy)
                assert not g.mailbox("self_presence").flags & BOSS
                if card == 37:
                    assert g.read(g.entity(100)+58, "<H") == 146
                if card == 51:
                    assert not any(v[1] == 137 for v in actors(g))
                    if n == 3:
                        assert all(g.read(g.entity(i)+86, "<H") == 3 for i in (81, 82, 83))
                for other, _, exclude in EXCLUDES.get((card, enemy), ()):
                    assert g.read(g.entity(other)+58, "<H") != exclude
                assert g.snapshot()["hp"] > 0
                g.screenshot().save(out / f"patrol-{card}-{n}-{g.name}.png")
            # Advance the actual native collision pass beyond the tell.
            s.step(14)
            for g in games:
                actor = g.entity(slot)
                assert g.read(actor+120) == MARK and g.read(companion(actor, card)+120) == MARK
            if card == 25:
                s.step(46)
                for g in games:
                    assert g.snapshot()["hp"] < 85
            print("Patrol", card, n, "players, enemy", enemy, "OK", flush=True)
        if n == 3:
            travel(s, games, 10, 7, 787, 140, 265)
            for g in games:
                assert not any(i == 116 and idx == 6 for i, idx, *_ in actors(g))
            travel(s, games, 1, 13, 54, 1170, 275)
            for g in games:
                assert g.read(g.entity(74)+128, "<H") <= 1
                assert g.read(g.entity(75)+60, "<H") == 0


def test_route(n, out):
    cue = ultimate_disc()
    with (Session(cue, ("entrance",)*n) if n > 1 else
          OnlineSession(cue, "entrance", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(70)
        travel(s, games, 2, 12, 429, 154, 250)
        for g in games:
            assert not g.read("g_Status", "B") & 1
            assert g.read(g.entity(82)+58, "<H") == 146
            assert g.read(g.entity(82)+124, "<H") != 253
        for card, x, y, pause in ((14, 1620, 150, 42), (17, 362, 1090, 25),
                                   (24, 91, 108, 21), (138, 429, 154, 12), (137, 1620, 150, 57)):
            stage, room, slot, _, old, *_ = TARGETS[card]
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                if card == 138:
                    g.write("g_Status", 3, "B")
            travel(s, games, stage, room//8, x, y, 250)
            s.step(pause)
            enemy, boss = ENCOUNTERS[card][3][n-1][0]
            _, hp, atk = next(row for row in UNITS.values() if row[0] == enemy)
            for g in games:
                actor = g.entity(slot)
                if n == 1 and not boss:
                    assert g.read(actor+58, "<H") == old
                    continue
                assert not g.mailbox("self_presence").flags & BOSS
                assert g.read(actor+124, "<H") == enemy, (card, n, g.name, actors(g))
                assert g.read(actor+62, "<h") == hp*((1, 3, 6)[n-1] if boss else n)
                assert g.read(actor+64, "<h") == (atk*(n+1)+1)//2
                if card in (14, 137):
                    assert not any(120 <= k <= 136 for k, *_ in actors(g))
                if card == 17:
                    assert g.read(g.entity(83)+58, "<H") == 49
                assert g.snapshot()["hp"] > 0
                g.screenshot().save(out / f"route-{card}-{n}-{g.name}.png")
            if card == 14:
                # The actual far-end map tile is revealed by the game. The
                # return visit must wait for a room change to become active.
                travel(s, games, 0, 8, 2555, 150, 270)
                for g in games:
                    assert g.read("g_CastleMap", "B", 413) & 4
            if card == 138:
                s.step(27)
                for g in games:
                    assert 0 < g.snapshot()["hp"] < 85
        travel(s, games, 2, 12, 429, 154, 250)
        for g in games:
            assert g.read(g.entity(82)+124, "<H") != 253
            assert g.read(g.entity(82)+58, "<H") == 146
        print("Gallery, Outer Wall, Library", n, "players, outbound and return triggers OK", flush=True)


def test_arena(n, out):
    # Send lethal flags for the scripted phase changes only. Normal pad
    # input checks that guests can wound the extra boss and take damage.
    with Session(ultimate_disc(), ("entrance",)*n) as s:
        games = s.games
        setup(games)
        s.step(70)
        travel(s, games, 12, 16, 805, 394, 265)
        order = ((80,), (88, 89)) if n == 2 else ((88, 89), (80,))
        hp = 360 if n == 2 else 720
        for t in range(31):
            for g in games:
                g.write("g_Status", 85, "i", 0x23c+g.status_shift())
                for i in {2: order[0], 10: order[1], 22: (144,), 24: (146,) if n == 3 else ()}.get(t, ()):
                    at = g.entity(i)
                    assert g.read(at+38, "<H")
                    g.write(at+62, 0, "<h")
                    g.write(at+52, g.read(at+52) | 256)
            if 11 <= t <= 21:
                s.step(5, ("left+square",)*n)
                s.step(15)
            else:
                s.step(20)
            for g in games:
                if t < (24 if n == 3 else 22):
                    assert not g.read("g_CastleFlags", "B", 132)
                    assert g.read(g.entity(208)+44, "<H") == 4
                if t == 1:
                    assert not g.read(g.entity(144)+38, "<H")
                if t == 2:
                    assert_actor(g, 253, hp, 11 if n == 2 else 14)
                    g.screenshot().save(out / f"clone-{n}-{g.name}.png")
                if t == 10:
                    assert not g.read(g.entity(146)+38, "<H")
                if t == 12:
                    assert 0 < g.read(g.entity(144)+62, "<h") < hp
                    assert 0 < g.snapshot()["hp"] < 85
                    if n == 3:
                        assert_actor(g, 206, 1560, 40)
                if t == 15 and n == 3:
                    g.screenshot().save(out / f"wolf-{n}-{g.name}.png")
                if t == 22 and n == 3:
                    assert g.read(g.entity(146)+58, "<H") == 206
                    assert not g.read(g.entity(144)+38, "<H")
                if t == (26 if n == 3 else 24):
                    assert g.read("g_CastleFlags", "B", 132) == 1
                    assert g.read(g.entity(208)+44, "<H") == 7
                    assert [k for k, *_ in actors(g) if g.read(g.entity(k)+38, "<H") == 73] == [160]
        s.step(190)
        travel(s, games, 12, 10, 211, 115, 250)
        travel(s, games, 12, 3, 713, 122, 296)
        for g in games:
            assert g.read("g_CastleFlags", "B", 132) == 1
            assert g.read(g.entity(102)+124, "<H") == 243
            assert not g.mailbox("self_presence").flags & BOSS
        print("NZ0 arena", n, "players, staged defeats, live hits, one reward and return OK", flush=True)


def test_lab(n, out):
    cue = ultimate_disc()
    with (Session(cue, ("entrance",) * n) if n > 1 else
          OnlineSession(cue, "entrance", bind_host="127.0.0.1")) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(70)
        # No surprise the first time around. Seed the same completion byte
        # used by the original boss manager for an isolated return test.
        travel(s, games, 12, 3, 713, 122, 245)
        for g in games:
            assert g.read("g_CastleFlags", "B", 132) == 0
            assert g.read("g_Entities", "<H", 102*188+58) == 13
            assert not g.read("g_Entities", "<H", 102*188+124) == 243
        travel(s, games, 12, 10, 211, 115, 235)
        for g in games:
            g.write("g_CastleFlags", 1, "B", 132)
        travel(s, games, 12, 3, 713, 122, 296)
        hp = []
        for g in games:
            p = g.mailbox("self_presence")
            hp.append(g.snapshot()["hp"])
            assert not p.flags & BOSS and p.x < 750
            assert g.read("g_Entities", "<H", 102*188+124) == 243
            assert g.read("g_Entities", "<h", 102*188+62) == (200, 600, 1200)[n-1]
            assert g.read("g_Entities", "<h", 102*188+64) == (6, 9, 12)[n-1]
            g.screenshot().save(out / f"return-{n}-{g.name}.png")
        s.step(140, ("right",)*n if n > 1 else "right")
        for g, before in zip(games, hp):
            p = g.mailbox("self_presence")
            assert p.x > 875 and not p.flags & BOSS and g.snapshot()["hp"] == before > 0, (n, p, before)
            assert g.read("g_CastleFlags", "B", 132) == 1
        print("NZ0 return", n, "players passed a living Slogra without damage or arena", flush=True)
    if n == 1:
        return
    for card, x, y in ((6, 54, 634), (9, 232, 638), (10, 211, 115)):
        with Session(cue, ("entrance",)*n) as s:
            setup(s.games)
            s.step(65)
            _, room, slot, *_ = TARGETS[card]
            travel(s, s.games, 12, room//8, x, y, 250)
            if n == 3 and card == 10:
                # Count from the first shared warning frame. A warp may
                # finish on different frames across machines.
                for _ in range(36):
                    if all(g.read(g.entity(slot+1)+86, "<H") == 37 for g in s.games):
                        break
                    s.step(1)
            enemy = ENCOUNTERS[card][3][n-1][0][0]
            _, hp, atk = next(row for row in UNITS.values() if row[0] == enemy)
            for g in s.games:
                assert_actor(g, enemy, hp*n, (atk*(n+1)+1)//2)
                assert g.read("g_Entities", "<H", slot*188+58) == enemy
                if n == 3 and card == 9:
                    assert g.read(DEFS + 264*STRIDE + 10, "<h") == 8
                if n == 3 and card == 10:
                    assert g.read("g_Entities", "<H", (slot+1)*188+86) == 37
                    assert not g.read("g_Entities", "<H", (slot+1)*188+60)
                    g.screenshot().save(out / f"warning-{g.name}.png")
            s.step({6: 28, 9: 10, 10: 32 if n == 3 else 10}[card])
            for g in s.games:
                g.screenshot().save(out / f"lab-{card}-{n}-{g.name}.png")
                if n == 3 and card == 10:
                    assert g.read("g_Entities", "<H", (slot+1)*188+86) == 38
                    assert g.read("g_Entities", "<H", (slot+1)*188+60)
            s.step(60)
            for g in s.games:
                assert 0 < g.snapshot()["hp"] < 85, (card, n, g.name, g.snapshot()["hp"])
                if card == 10:
                    assert not g.read("g_Entities", "<H", (slot+1)*188+60)
            if n == 3 and card == 9:
                travel(s, s.games, 12, 3, 713, 122, 240)
                for g in s.games:
                    assert g.read(DEFS + 264*STRIDE + 10, "<h") == 36
            print("NZ0", card, n, "players, enemy", enemy, "damage and timing OK", flush=True)


def test_sources():
    # No substitutions in Normal. Check the exact live source actor first,
    # including the limbs/parts that share IDs with their parents.
    checked = set()
    for start in ("nz0", "entrance"):
        with OnlineSession(ultimate_disc(), start, bind_host="127.0.0.1", in_process=True) as s:
            s.step(60)
            g = s.local
            seed = g.save_state()
            for card, target in TARGETS.items():
                stage, room, slot, code, enemy, x, y = target
                if (stage == 12) != (start == "entrance") or target in checked:
                    continue
                g.load_state(seed)
                g.mailbox("command", CMD_ARRIVE, stage, room, x, y)
                for t in range(60):
                    s.step(5)
                    me = g.mailbox("self_presence")
                    if t > 4 and me.stage == stage and me.room_id == room and me.flags & IN_PLAY and me.room_frames > 4:
                        break
                s.step(10)
                me = g.mailbox("self_presence")
                got = (me.stage, me.room_id, g.read("g_Entities", "<H", slot * 188 + 38),
                       g.read("g_Entities", "<H", slot * 188 + 58))
                assert got == (stage, room, code, enemy), (card, target, got)
                checked.add(target)
    assert checked == set(TARGETS.values())
    print("Normal Version", len(checked), "live sources for", len(TARGETS), "cards OK", flush=True)


def test_rejoin():
    with Session(ultimate_disc(), ("nz0", "nz0")) as s:
        setup(s.games)
        s.step(100)
        for g in s.games:
            assert_stats(g, 2)
            g.partition(True)
        s.step(640)
        for g in s.games:
            assert_stats(g, 1)
            g.partition(False)
        s.step(120)
        for g in s.games:
            assert_stats(g, 2)
        travel(s, s.games, 0x31, 3, 100, 128, 340)
        for g in s.games:
            assert struct.unpack("<hh", g.read_bytes(DEFS + 243 * 40 + 4, 4)) == (400, 9)
            assert struct.unpack("<hh", g.read_bytes(DEFS + 356 * 40 + 4, 4)) == (2664, 53)
        travel(s, s.games, 0x11, 3, 100, 128, 340)
        for g in s.games:
            assert_stats(g, 2)
    print("Disconnect, reconnect, inverted and normal return OK", flush=True)


def test_normal():
    with Session(ultimate_disc(), ("nz0",) * 3) as s:
        setup(s.games, False)
        s.step(90)
        for g in s.games:
            assert struct.unpack("<hh", g.read_bytes(DEFS + 243 * 40 + 4, 4)) == (550, 6)
    print("Normal Version, native trio OK", flush=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for size in (1, 2, 3):
        test_combat(size, out)
        test_lab(size, out)
        test_route(size, out)
        test_surprises(size, out)
        test_return(size, out)
        test_depths(size, out)
    for size in (2, 3):
        test_patrols(size, out)
        test_arena(size, out)
        test_resident(size, out)
        test_fliers(size, out)
        test_skeletons(size, out)
    test_duelist(out, True)
    test_duelist(out, False)
    test_normal()
    test_rejoin()
    test_sources()
