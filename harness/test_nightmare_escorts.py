"""Inverted boss reinforcements, independent UDP peers, scripted final hits."""
from pathlib import Path
import sys

from test_nightmare_campaign import BOSS, ROLE_AUTHORITY, Session, setup, travel, ultimate_disc
from nightmare_inverted_plan import BATTLES, battle_extras
from nightmare_visitors import MARK
from nightmare_waves import ROOMS, TAG, NEXT, control
from link.mailbox import CUTSCENE

# Arrival coordinates and native victory record. Finish with the two
# interconnected last rooms so we can check the actual handoff and credits.
ARRIVALS = {
    (58, 0): (134, 126, 16), (45, 0): (68, 140, 20),
    (55, 0): (178, 414, 19), (59, 0): (165, 136, 15),
    (57, 0): (197, 174, 18), (62, 0): (258, 121, 11),
    (61, 0): (45, 136, 8), (54, 0): (310, 397, 21),
    (60, 0): (365, 177, 12), (40, 8): (384, 385, None),
    (56, 16): (112, 180, None),
}


def hit(g, slot):
    a = g.entity(slot)
    g.write(a+62, 0, "<h")
    g.write(a+52, g.read(a+52) | 256)


def check(n, out, stages):
    with Session(ultimate_disc(), ("entrance",)*n) as s:
        setup(s.games)
        s.step(65)

        def advance(frames, keys=""):
            for g in s.games:
                g.write("g_Status", 1500, "i", 0x23c+g.status_shift())
            s.step(frames, (keys,)*n)

        def authority():
            return next(g for g in s.games if g.mailbox("self_presence").role == ROLE_AUTHORITY)

        for key, (x, y, event) in ARRIVALS.items():
            stage, room = key
            if stages and stage not in stages:
                continue
            name, _, lead, *_ = ROOMS[key]
            ctrl = control(name)
            if stage == 40:
                for g in s.games:
                    for relic in range(25, 30):
                        g.write("g_Status", 3, "B", relic)
            if stage != 56 or (stages and 40 not in stages):
                travel(s, s.games, stage, room//8, x, y, 253)
            plan = battle_extras(name, n)
            for t in range(140):
                if stage == 40:
                    # Direct arrival skips the lift signal and the audio
                    # stop callback. Supply those two cues in this test only.
                    if t == 1:
                        authority().write(0x801adfe0, 2)
                    if t == 11 and authority().read(authority().entity(80)+44, "<H") == 1:
                        authority().write(authority().entity(80)+46, 3, "<H")
                if stage == 62 and t == 18:
                    assert not any(g.read(g.entity(ctrl)+NEXT, "B") for g in s.games)
                    hit(authority(), 80)
                if all(g.read(g.entity(ctrl)+120) == TAG and
                       g.read(g.entity(ctrl)+NEXT, "B") == n-1 for g in s.games):
                    break
                for g in s.games:
                    if g.mailbox("self_presence").flags & CUTSCENE:
                        assert g.read(g.entity(ctrl+1)+120) != MARK
                advance(32, "right" if stage == 61 and t < 10 else "")
            else:
                raise AssertionError((n, name, "no escorts"))
            advance(36)
            for g in s.games:
                for j, (who, hp, atk) in enumerate(plan):
                    at = g.entity(ctrl+1+2*j)
                    actual = tuple(g.read(at+k, "<h") for k in (58, 62, 64))
                    assert actual == (who, hp, atk), (n, name, g.name, actual, plan)
                    assert g.read(at+120) == MARK and g.read(at+86, "<H")
                if n == 2:
                    assert g.read(g.entity(ctrl+3)+120) != MARK
                if event:
                    assert not g.read("g_Settings", "<I", 0x30+event*4)
                g.screenshot().save(out/f"arena-{stage}-{n}-{g.name}.png")
            if n == 2 and stage not in (40, 56):
                hit(authority(), ctrl+1)
                advance(38)
                for g in s.games:
                    assert g.read(g.entity(ctrl+1)+120) != MARK
                    assert g.mailbox("self_presence").flags & BOSS
            g = authority()
            for slot in ((88, 96) if stage == 62 else (lead,)):
                hit(g, slot)
            advance(30)
            for g in s.games:
                assert all(g.read(g.entity(ctrl+j)+120) != MARK for j in range(1, 5)), (g.name, name)
            if stage == 60:
                advance(240)
                for g in s.games:
                    assert g.read(g.entity(96)+58, "<H") == 361
                hit(authority(), 96)
            for _ in range(76):
                advance(60)
                if stage == 40:
                    if all(g.mailbox("self_presence").stage == 56 for g in s.games):
                        break
                elif stage == 56:
                    if all(g.read("g_GameState") == 9 for g in s.games):
                        break
                else:
                    times = [g.read("g_Settings", "<I", 0x30+4*event) for g in s.games]
                    if all(times) and len(set(times)) == 1 and not any(
                            g.mailbox("self_presence").flags & BOSS for g in s.games):
                        break
            else:
                raise AssertionError((n, name, "no victory", times if event else None,
                                      [g.mailbox("self_presence") for g in s.games]))
            print("PASS", n, stage, name, plan, flush=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    assert {ROOMS[k][0] for k in ARRIVALS} == set(BATTLES)
    for n in ([int(sys.argv[2])] if len(sys.argv) >= 3 else (2, 3)):
        check(n, out, {int(i) for i in sys.argv[3:]})
