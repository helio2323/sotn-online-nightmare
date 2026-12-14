"""Headless Ultimate campaign tests with independent cores and real UDP links."""

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "launcher"))
from session import OnlineSession, Session
from link.mailbox import CMD_ARRIVE, IN_PLAY, ROLE_AUTHORITY, ROLE_GUEST
from module import ultimate_disc
from nightmare import DEFS, STRIDE, COUNT, baseline
from nightmare_v5 import UNITS, ENCOUNTERS, TARGETS
import rules


def actors(g):
    data = g.read_bytes("g_Entities", 256 * 188)
    return [(k, *struct.unpack_from("<Hxxhh", data, k * 188 + 58)) for k in range(64, 256)
            if struct.unpack_from("<H", data, k * 188 + 38)[0]]


def setup(games, night=True):
    config = rules.clean({"edition": "nightmare" if night else "normal", "max_players": 3})
    for k, g in enumerate(games):
        g.host("set_rules", rules.encode(config), config if k == 0 else None, nightmare=night)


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
            assert struct.unpack("<hh", g.read_bytes(DEFS + 243 * 40 + 4, 4)) == (400, 6)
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
    test_normal()
    test_rejoin()
    test_sources()
