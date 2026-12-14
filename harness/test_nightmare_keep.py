"""V5 #135. Walk into BO6 from the stairs. Exercise both native outcomes."""
from pathlib import Path
import sys

from test_nightmare_campaign import (OnlineSession, Session, actors, setup, travel, ultimate_disc)
from link.mailbox import CUTSCENE, IN_PLAY, ROLE_GUEST
from nightmare_waves import TAG


def throne(out, n, rescue, night=True):
    disc = ultimate_disc()
    with (Session(disc, ("entrance",)*n) if n > 1 else
          OnlineSession(disc, "entrance", bind_host="127.0.0.1", in_process=True)) as s:
        games = s.games if n > 1 else [s.local]
        setup(games, night)
        s.step(65)
        if rescue:
            # Only the player wearing the glasses should see a target.
            for g in games:
                g.write("g_Status", 0x22, "<I", 0x29c+g.status_shift()+8)
        travel(s, games, 11, 2, 1620, 897, 248)

        def advance(frames, key=""):
            for g in games:
                g.write("g_Status", 850, "i", 0x23c+g.status_shift())
            s.step(frames, (key,)*n if n > 1 else key)

        def players():
            return [g.mailbox("self_presence") for g in games]

        def records():
            return [g.read("g_Settings", "<I", 0x30+4*14) for g in games]

        def hit(slot):
            for g in games:
                if g.mailbox("self_presence").role != ROLE_GUEST:
                    a = g.entity(slot)
                    assert g.read(a+38, "<H")
                    g.write(a+62, 0, "<h")
                    g.write(a+52, g.read(a+52) | 256)

        if night:
            # Verify the mandatory route before fast-forwarding the three awards.
            advance(335, "left")
            assert all(p.stage == 11 and p.x >= 1130 for p in players()), players()
            for g in games:
                bits, closed = g.eclipse()
                assert closed and not bits & (32768 << 4)
                assert g.read(g.entity(138)+120) != TAG
            advance(105, "right")
            assert all(p.x > 1240 for p in players()), players()
            for g in games:
                assert g.eclipse(0xf0ff0)[0] & 0xf0ff0 == 0xf0ff0
            travel(s, games, 11, 2, 1620, 897, 248)
        guards = [328, 372][:n-1] if night else []
        if guards:
            advance(136, "left")
            for g in games:
                assert g.read(g.entity(138)+120) == TAG
                assert not any(row[1] == 372 for row in actors(g))
                if rescue:
                    g.screenshot().save(out/f"arena-135-{n}-1-{g.name}.png")
            for _ in range(16):
                advance(22, "left")
            for g in games:
                for j, who in enumerate(guards):
                    hp, attack = {328: (1200, 38), 372: (777, 35)}[who]
                    want = (139+2*j, who, hp*(3 if n == 2 else 6), (attack*(n+1)+1)//2)
                    assert want in actors(g), (g.name, want)
                if n == 3 and rescue:
                    g.screenshot().save(out/f"arena-135-{n}-2-{g.name}.png")
            assert all(p.stage == 11 and p.x >= 1126 for p in players())
            for j in range(len(guards)):
                hit(139+2*j)
                advance(28, "left")
                if j+1 < len(guards):
                    assert all(p.x >= 1126 and p.stage == 11 for p in players())
            assert not any(records())
        else:
            advance(135, "left")
            assert all(g.read(g.entity(138)+120) != TAG for g in games)
            if not night:
                print(f"PASS Normal x{n} no guards", flush=True)
                return

        for j in range(145):
            p = players()[0]
            if (p.stage == 24 and not p.flags & CUTSCENE
                    and all(any(a == 64 and who == 307 for a, who, *_ in actors(g)) for g in games)
                    and (not rescue or all((112, 327, 10, 0) in actors(g) for g in games))):
                break
            advance(20, "left" if p.stage == 11 else "start" if p.flags & CUTSCENE and j%8 == 0 else "")
        else:
            raise AssertionError(("arena", n, rescue, players()))
        for g in games:
            assert (64, 307, (400, 1200, 2400)[n-1], (25, 38, 50)[n-1]) in actors(g)
        hit(112 if rescue else 64)
        if rescue:
            for _ in range(300):
                advance(40)
                if all(p.stage == 43 and p.flags & IN_PLAY for p in players()):
                    break
            advance(120)
            assert all(records()) and len(set(records())) == 1, records()
            for g, p in zip(games, players()):
                assert (p.stage, p.room_id, p.x, p.y) == (43, 16, 1728, 1351), (g.name, p)
                g.screenshot().save(out/f"rescue-{n}-{g.name}.png")
            print(f"PASS 135 x{n} guests={guards} records={records()}", flush=True)
        else:
            for _ in range(90):
                advance(40)
                if all(g.read("g_GameState") == 9 for g in games):
                    break
            else:
                raise AssertionError(("ending", n, players()))
            assert not any(records()), records()
            print(f"PASS ending x{n}", flush=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for n in ([int(sys.argv[2])] if len(sys.argv)>2 else (1, 2, 3)):
        throne(out, n, True)
        throne(out, n, False)
        if n > 1:
            throne(out, n, False, False)
