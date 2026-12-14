"""Ultimate 1.5, independent UDP cores. Scripted hits, native victory checks."""
import sys
from pathlib import Path

from test_nightmare_campaign import (
    BOSS, ENCOUNTERS, Session, actors, baseline, setup, travel, ultimate_disc,
)
from nightmare_waves import control, TAG
from link.mailbox import CUTSCENE

# Interior coordinates, native lead, time-attack record. Not a save or route.
POINTS = {
    125: (26, 319, 132, 64, 2), 126: (2, 596, 648, 80, 17),
    127: (25, 60, 135, 80, 7), 128: (28, 225, 183, 81, 4),
    129: (27, 244, 155, 80, 5), 130: (18, 266, 173, 80, 9),
    131: (22, 62, 135, 80, 13), 132: (29, 446, 142, 80, 3),
    133: (30, 361, 439, 96, 1), 134: (13, 215, 145, 80, 10),
}
APPROACH = {
    126: (98, "left"), 127: (114, "right"), 131: (96, "right"),
    132: (120, "left"), 133: (75, "left"),
}


def arena(card, n, out):
    stage, x, y, lead, event = POINTS[card]
    ctrl = control(card)
    cue = ultimate_disc()
    base = baseline(cue)
    plan = ENCOUNTERS[card][3]
    guests = [who for who, boss in plan[n-1][len(plan[0]):] if boss]
    assert len(guests) == n-1
    with Session(cue, ("entrance",)*n) as s:
        setup(s.games)
        s.step(65)
        travel(s, s.games, stage, 0, x, y, 247)
        if card in (125, 128):
            s.step(505 if card == 125 else 1500)
        if card in APPROACH:
            frames, direction = APPROACH[card]
            s.step(frames, (direction,)*n)

        def advance(frames):
            # Keep the idle players alive while checking long scenes.
            for g in s.games:
                g.write("g_Status", 850, "i", 0x23c+g.status_shift())
            s.step(frames)

        def hit(slot, hp=0):
            for g in s.games:
                at = g.entity(slot)
                assert g.read(at+38, "<H"), (card, n, g.name, slot)
                g.write(at+62, hp, "<h")
                if not hp:
                    g.write(at+52, g.read(at+52) | 256)

        def records():
            return [g.read("g_Settings", "<I", 0x30+4*event) for g in s.games]

        def check_guest(index):
            slot = ctrl+1+index*2
            who = guests[index]
            hp, power = base[who]
            want = (slot, who, hp*(3 if n == 2 else 6), (power*(n+1)+1)//2)
            for _ in range(85):
                if want in actors(s.a):
                    break
                advance(10)
            advance(34)
            clocks = []
            for g in s.games:
                rows = actors(g)
                assert want in rows, (card, g.name, want, [a for a in rows if a[0] == slot])
                assert g.read(g.entity(ctrl)+120) == TAG, (card, n, g.name)
                if card == 126:
                    assert not any(row[1] in (214, 215) for row in rows)
                clocks.append(g.read("g_Timer"))
                g.screenshot().save(out / f"arena-{card}-{n}-{index+1}-{g.name}.png")
            advance(42)
            for g, clock in zip(s.games, clocks):
                assert g.read("g_Timer") > clock, (card, g.name, "stalled")
            assert not any(records()), (card, n, "early", records())

        if card == 130:
            for _ in range(100):
                if not s.a.mailbox("self_presence").flags & CUTSCENE:
                    break
                advance(80)
        advance(40)
        if card == 128:
            hit(84)
        if card == 132:
            for slot, enemy, _, _ in actors(s.a):
                if enemy == 296:
                    hit(slot)
        if card in (125, 126, 131, 134):
            assert not s.a.read(s.a.entity(ctrl+1)+38, "<H")
            hit(lead, 95 if card == 125 else 120)
        check_guest(0)
        # Duos drop the native lead first. Trios try the reverse order.
        if n == 3:
            hit(ctrl+1)
            advance(20)
        if card == 133:
            hit(lead)
            advance(1100)
            assert s.a.read(s.a.entity(101)+58, "<H") == 56
        if n == 3:
            check_guest(1)
        if card == 133:
            # Lethal hit on the head and its multipart death chain.
            hit(101)
            hit(98)
        else:
            hit(lead)
        advance(120)
        assert not any(records()), (card, n, "pending reinforcement", records())
        hit(ctrl+1 if n == 2 else ctrl+3)
        for _ in range(60 if card == 130 else 15):
            advance(90)
            if card == 130 and any(g.mailbox("self_presence").stage != 9 for g in s.games):
                continue
            if all(records()) and not any(g.mailbox("self_presence").flags & BOSS for g in s.games):
                break
        assert all(records()) and len(set(records())) == 1, (card, n, records())
        for g in s.games:
            me = g.mailbox("self_presence")
            assert not me.flags & BOSS, (card, n, g.name, me)
            if card == 130:
                assert (me.stage, me.room_id) == (9, 296) and g.read("g_CastleFlags", "B", 0xd4), me
                g.screenshot().save(out / f"return-{card}-{n}-{g.name}.png")
        print(f"PASS {card} x{n} guests={guests} records={records()}", flush=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for n in ([int(sys.argv[2])] if len(sys.argv) > 2 else (2, 3)):
        for card in (list(map(int, sys.argv[3:])) or POINTS):
            arena(card, n, out)
