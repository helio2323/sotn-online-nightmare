"""Exercise long health bars on the authority after the co-op link forms."""
from pathlib import Path
import sys

from test_nightmare_campaign import ROLE_AUTHORITY, Session, setup, travel, ultimate_disc
from nightmare_inverted import BAR, RESERVE_SLOT, RESERVE_TAG


def health(g):
    ctrl = g.entity(RESERVE_SLOT)
    extra = g.read(ctrl+128) if g.read(ctrl+120) == RESERVE_TAG else 0
    return g.read(g.entity(80)+62, "<h"), extra


def check(n):
    with Session(ultimate_disc(), ("entrance",)*n) as s:
        setup(s.games)
        s.step(65)
        for stage, room, base, who in ((54, 0, 12000, 198), (56, 2, 10000, 379)):
            travel(s, s.games, stage, room, 40 if not room else 112, 175, 260)

            def role(g):
                return g.mailbox("self_presence").role

            # Dracula's opening dialogue is played individually.
            for _ in range(150):
                if all(role(g) for g in s.games):
                    break
                for g in s.games:
                    g.write("g_Status", 850, "i", 0x23c+g.status_shift())
                s.step(26)
            s.step(12)
            assert all(role(g) for g in s.games)
            total = base*(3 if n == 2 else 6)
            for damage in (0, 1100, 2310, 13100, 12800, 11200):
                if total-damage < 500:
                    break
                host, = [g for g in s.games if role(g) == ROLE_AUTHORITY]
                if damage:
                    host.write(host.entity(80)+62, health(host)[0]-damage, "<h")
                    s.step(10)
                    total -= damage
                for g in s.games:
                    assert g.read(g.entity(80)+58, "<H") == who
                    want = (min(BAR, total), max(0, total-BAR))
                    assert health(g) == want, (n, who, g.name, health(g), want)
            assert total < BAR
            print("PASS", n, who, base*(3 if n == 2 else 6), "remaining", total, flush=True)


if __name__ == "__main__":
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    for players in (2, 3):
        check(players)
