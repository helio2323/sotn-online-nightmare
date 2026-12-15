"""Exercise the four new routes on disposable cores with native input.

Coordinates on isolated sections and initial stage arrivals are test fixtures.
Travel between doors, combat hits and the return route run through the core.
"""

import sys
from pathlib import Path

# Sets the standalone runner search path before importing game modules.
# isort: split
from test_nightmare_campaign import OnlineSession, Session, setup, travel, ultimate_disc

# isort: split
from test_nightmare_garden import approach, climb
from nightmare_garden import CONTROL, EXTRA, NORMAL, REVERSE, B

from experiments.cinzas import mechanisms, wing_combat, wings


def movement(reverse):
    """Test the patrol edges and both ends of each dive, including net state restore."""
    layout = REVERSE if reverse else NORMAL
    tested = set()
    for room in layout[13:]:
        for home in room['enemies']:
            kind, x, y = home
            if kind not in (1, 2):
                continue
            zone, width = room['zone'], room['w'] * 256
            actor = wing_combat.Fighter(*home)
            patrol = wing_combat.patrol_limits(room, home)

            def advance(t, target):
                actor.step(zone, width, home, t, [target], False, reverse, patrol=patrol)
                assert wing_combat.Fighter.decode(actor.encode()) == actor

            if kind == 2:
                lo, hi = patrol
                assert lo <= x <= hi
                actor.timer = 65530
                seen = set()
                for t in range(500):
                    advance(t, (-300, y))
                    assert lo <= actor.x <= hi and actor.y == y
                    seen.add(actor.x)
                assert min(seen) == lo and max(seen) == hi
                advance(500, (x, y))
                stop = actor.x
                for t in range(501, 532):
                    advance(t, (x, y))
                    assert actor.x == stop and actor.pose != wing_combat.IDLE
            else:
                hit = False
                for t in range(1, 210):
                    before = actor.x, actor.y
                    advance(t, (x + 60, 224))
                    assert abs(actor.x - before[0]) <= 7 and abs(actor.y - before[1]) <= 12
                    hit |= actor.x == x + 60 and actor.y == 219
                assert hit
            tested.add((zone, kind))
    assert len(tested) == 8
    print("PASS", reverse, "keeper patrol bounds, idle timer saturation and continuous dives")


def finish_both_lives(s, g, run, zone):
    slot = g.entity(88)
    hp = g.read(slot + 62, "h")
    award = wings.AWARDS[zone]
    g.write(slot + 62, -1, "h")
    g.write(slot + 52, g.read(slot + 52) | 256, "I")
    s.step(4)
    assert not run.seals & award
    assert not g.read(slot + 60, "H") and not g.read(slot + 248, "H")
    s.step(wing_combat.REBIRTH_TICKS)
    assert not run.seals & award and g.read(slot + 62, "h") == hp * 2 // 3
    assert g.read(slot + 60, "H") & 1
    g.write(slot + 62, 0, "h")
    s.step(5)
    assert run.seals & award


def verify(reverse):
    stage = 34 if reverse else 2
    with OnlineSession(
        ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
    ) as s:
        g = s.local
        setup([g])
        s.step(70)
        g.write("g_Status", 4500, "i", 0x23C + g.status_shift())
        approach(s, [g], stage, 6, 358 if reverse else 389, 159)
        climb(s, [g], 13)
        s.step(35)
        portal = g.w.campaign.portal
        run = portal.run
        assert run

        def at(i, x, y=224):
            run.load(i, x, y - 25)
            s.step(4)
            assert run is portal.run
            run.wait_release = False
            run.lock = 0

        for i in range(13, 45):
            r = run.layout[i]
            for x, y, bit in r["sites"]:
                at(i, x, y)
                s.step(6, "up")
                s.step(4)
                assert run.seals & (bit << (4 * r["zone"])), (
                    stage,
                    i,
                    run.seals,
                    g.snapshot(),
                )
                g.screenshot().save(out / f"site{stage}-{i}.png")
            if i in wings.BOSSES:
                assert not wings.missing(r["zone"], run.seals), (i, run.seals)
                at(i, 342)
                s.step(98)
                g.screenshot().save(out / f"boss{stage}-{i}.png")
                finish_both_lives(s, g, run, r["zone"])
                assert run.seals & wings.AWARDS[r["zone"]]
        print("seals", stage, hex(run.seals), flush=True)
        count = 0
        for i in range(13, 45):
            r = run.layout[i]
            w = r["w"] * 256
            for side, x, to in list(r["doors"]) + [
                ("gate", k["x"], k["to"]) for k in r["links"]
            ]:
                if type(to) != int:
                    continue
                at(i, 25 if side == "l" else w - 25 if side == "r" else x)
                pad = {"l": "left", "r": "right", "u": "up", "d": "down", "gate": "up"}[
                    side
                ]
                if side == "gate" and to in (19, 29):
                    s.step(19, "cross")
                    s.step(40)
                    pad = "right" if reverse else "left"
                for t in range(24):
                    s.step(6, pad if run.idx == i else "")
                    if run.idx != i and not run.lift:
                        break
                assert run.idx == to and run is portal.run and not run.lift, (
                    stage,
                    i,
                    side,
                    to,
                    run.idx,
                )
                count += 1
        assert count == 64
        print(
            "PASS",
            stage,
            count,
            "door directions, all sites, simulated final hits",
            flush=True,
        )


def lethal_hit(reverse):
    """A lethal strike can land one frame before the co-op module sees DEAD."""
    from link.mailbox import DEAD

    with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True) as s:
        g = s.local
        setup([g])
        s.step(70)
        approach(s, [g], 34 if reverse else 2, 6, 358 if reverse else 389, 159)
        climb(s, [g], 13)
        s.step(35)
        run = g.w.campaign.portal.run
        run.load(20, 384, 199)
        s.step(8)
        g.write("g_Status", 1, "i", 0x23c + g.status_shift())
        dead = False
        for _ in range(480):
            s.step(1)
            dead |= bool(g.mailbox("self_presence").flags & DEAD)
            if g.read("g_GameState") == 3:
                break
        assert dead and g.snapshot()["hp"] == 0 and g.read("g_GameState") == 3
        assert not run.seals & wings.AWARDS[0]
        print("PASS", reverse, "native death in a room with no castle exit")



def crossed_doors():
    """Use real pad input on both sides of each mapped campaign threshold."""
    import nightmare_journey as J
    from nightmare_garden import ENTRY

    # The Keep has two entrances in Story, in place of the legacy lower door.
    doors = [(k, v) for k, v in ENTRY.items() if k != J.KEEP]
    doors.extend(J.PEDESTALS.items())
    doors.append((J.KEEP, J.OBSERVATORY))
    for key, (x, y, idx) in doors:
        stage, room = key
        inverted = 32 <= stage < 64
        with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True) as s:
            g = s.local
            setup([g], journey=True)
            s.step(76)
            g.write("g_CastleFlags", 1, "B", 0x72)
            # Only the relics available at this point in the story.
            bits = {1: 0, 9: 15, 13: 15, 18: 255, 21: 255, 27: 4095, 19: 4095, 37: 65535}[idx]
            if bits or not inverted:
                g.eclipse(J.KEY | bits | J.NEEDED.get(idx, 0))
            approach(s, [g], stage, room // 8, x, y - 6)
            s.step(22, "up")
            assert g.read("g_Tilemap") != B, key
            if idx in (1, 13):
                assert not any(g.read("g_Status", "B", slot) for slot in (13, 7, 0))
            g.screenshot().save(out / f"{stage}-{idx}.png")
            climb(s, [g], idx, captures=out)
            s.step(60)
            g.screenshot().save(out / f"{stage}-{idx}-in.png")
            assert g.read("g_Tilemap") == B and g.read(g.entity(CONTROL) + 124, "B") == idx, key
            direction = "right" if (idx == 9) != inverted else "left"
            for _ in range(28):
                s.step(10, direction)
                if g.read("g_Tilemap") != B:
                    break
            s.step(270)
            p = g.mailbox("self_presence")
            assert g.read("g_Tilemap") != B and (p.stage, p.room_id) == key, key
    print("PASS", len(doors), "campaign entrances, no Up, correct return", flush=True)


def wolf_corridor():
    """The floor remains a through route. The balcony requires the shop key."""
    with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True) as s:
        g = s.local
        setup([g], journey=True)
        s.step(76)
        travel(s, [g], 65, 2, 500, 169, 246)
        s.step(110, "right")
        s.step(24)
        assert g.read("g_Tilemap") != B and g.snapshot()["world_x"] > 635
        s.step(35, "left")
        s.step(24, "left+cross")
        s.step(45)
        assert g.read("g_Tilemap") != B
        approach(s, [g], 65, 2, 596, 177)
        climb(s, [g], 1, locked=True)
        print("PASS wolf corridor, ordinary jump and locked door", flush=True)

    # No patrol protection on this approach. A held jump must still be safe
    # when the door is unlocked, and a saved balcony must remain walkable.
    import nightmare_journey as J
    with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True) as s:
        g = s.local
        setup([g], journey=True)
        s.step(76)
        travel(s, [g], 65, 2, 596, 177, 260)
        g.eclipse(J.KEY)
        assert not g.read("g_Player", "H", 0x34c)
        start = g.save_state()
        s.step(19, "cross")
        s.step(41)
        s.step(90, "right+cross")
        s.step(45)
        assert g.read("g_Tilemap") != B
        g.load_state(start)
        s.step(19, "cross")
        s.step(41)
        s.step(18, "right+cross")
        s.step(40)
        balcony = g.save_state()
        for reload in (False, True):
            if reload:
                g.load_state(balcony)
            s.step(18)
            assert g.snapshot()["world_y"] == 87
            s.step(45, "right")
            s.step(50)
            assert g.read("g_Tilemap") == B and g.read(g.entity(CONTROL) + 124, "B") == 1
        print("PASS held jump, live patrol and restored balcony", flush=True)


def back(n):
    with (
        OnlineSession(
            ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
        )
        if n == 1
        else Session(ultimate_disc(), ("entrance",) * n)
    ) as s:
        games = [s.local] if n == 1 else s.games
        g = games[0]
        setup(games)
        s.step(70)
        seeds = [g.save_state() for g in games]

        def walk(t, pad=""):
            s.step(t, (pad,) * n if n > 1 else pad)

        for (a, r), (x, y, idx) in EXTRA.items():
            for g0, seed in zip(games, seeds):
                g0.load_state(seed)
                g0.write("g_Status", 1800, "i", 0x23C + g0.status_shift())
            approach(s, games, a, r // 8, x, y - 5)
            g.screenshot().save(out / f"orig{a}-{n}.png")
            climb(s, games, idx)
            walk(35)
            for g0 in games:
                p = g0.mailbox("self_presence")
                k = g0.read(g0.entity(CONTROL) + 124, "B")
                assert k == idx and g0.read("g_Tilemap") == B, (
                    a,
                    idx,
                    g0.name,
                    p.x,
                    p.y,
                )
                assert g0.read(g0.entity(CONTROL) + 146, "B") == n
                g0.screenshot().save(out / f"in{a}-{n}-{g0.name}.png")
            walk(85, "right" if a >= 32 else "left")
            walk(260)
            for g0 in games:
                p = g0.mailbox("self_presence")
                assert (p.stage, p.room_id) == (a, r) and g0.read("g_Tilemap") != B, (a, r, g0.name, g0.snapshot())
        print("PASS", n, "players and ten entrances", flush=True)


def evade(walk, zone, boss, distance, face, x, wounded):
    """Use only the pad. Save enough time after a sword swing to dodge the tell."""
    delay = (144 if zone == 1 else 105) - (15 if wounded else 0)
    prep = 25 if wounded else 34
    if boss.reborn:
        if boss.pose == wing_combat.IDLE:
            if boss.timer < 26 or (abs(distance) > 48 and boss.timer < 49) or zone == 3:
                return False
            walk(3)
        elif zone == 1:
            # Retreat from the first mark, then reuse the middle lane.
            away = "left" if boss.facing < 0 else "right"
            if boss.timer < 104:
                walk(3, away if abs(x - boss.target) < 40 else "")
            elif boss.timer < 154:
                walk(3, face if abs(distance) > 50 else "")
            else:
                return False
        elif zone in (0, 2):
            if zone == 0 and boss.timer < 122:
                walk(3, "down")
            elif boss.timer < (146 if zone == 0 else 78):
                walk(2)
            elif boss.pose == wing_combat.WARNING:
                walk(39, "cross")
                walk(14)
            else:
                walk(3)
        elif boss.rect.x - 12 <= x <= boss.rect.x + boss.rect.w + 12:
            if boss.rect.h <= 20:
                walk(4, "down")
            else:
                walk(5, "left" if face == "right" else "right")
        else:
            walk(3)
        return True
    if boss.pose == wing_combat.IDLE:
        if boss.timer < delay - (21, 24, 25, 21)[zone] or (zone != 1 and abs(distance) > 44):
            return False
        walk(2)
    elif zone == 1:
        if boss.pose == wing_combat.STRIKE:
            walk(5, face)
        elif boss.timer >= prep - (18 if abs(distance) < 96 else 10):
            walk(26, "cross")
            walk(4)
            walk(19, "cross+" + face)
            walk(12, face)
        else:
            walk(1)
    else:
        if zone == 0 and abs(distance) > 45 and abs(boss.x - boss.target) > 136:
            walk(5, face)
            return True
        direction = "left" if face == "right" else "right"
        delta = abs(boss.target - x)
        if zone in (0, 2) and boss.pose == wing_combat.STRIKE and boss.timer - prep >= (36 if zone == 0 else 34):
            walk(20, face + "+cross")
            walk(17, "cross")
            walk(19)
        elif delta >= (84, 0, 61, 38)[zone]:
            walk(7)
        elif boss.pose == wing_combat.WARNING and delta < 15 and zone in (0, 2):
            if boss.timer < prep - 14:
                walk(2)
            else:
                walk(25, direction + "+cross")
        else:
            walk(2, direction)
    return True


def go(n, reverse, zone, combat=False, route=False, levelled=False):
    with (
        OnlineSession(
            ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
        )
        if n == 1
        else Session(ultimate_disc(), ("entrance",) * n)
    ) as s:
        games = [s.local] if n == 1 else s.games
        g = games[0]
        setup(games)
        s.step(75)
        if levelled:
            from test_nightmare_garden import level_character
            assert n == 1 and combat and not route and not reverse
            profile = ("Hippogryph", "Minotaur & Werewolf", "Lesser Demon", "Richter")[zone]
            level_character(s, g, profile)
            initial_hp = g.snapshot()["hp"]
            import nightmare_journey as J
            setup(games, journey=True)
            g.eclipse(J.KEY | J.CHAPTERS[zone+1][0] | ((1 << (4 * (zone + 1))) - 1))

        def walk(t, pad=""):
            s.step(t, (pad,) * n if n > 1 else pad)
            if levelled:
                assert g.snapshot()["hp"] > 0, (profile, idx())

        def idx(game=g):
            return game.read(game.entity(CONTROL) + 124, "B")

        def seals():
            return g.read(g.entity(CONTROL) + 140)

        def pos():
            return g.snapshot()["world_x"]

        def frame(name):
            for j, game in enumerate(games):
                game.screenshot().save(
                    out / f"j{n}-{int(reverse)}-{zone}-{name}-{j}.png"
                )

        def check(i):
            for game in games:
                assert idx(game) == i and game.read("g_Tilemap") == B, (
                    game.name,
                    idx(game),
                    i,
                    game.snapshot(),
                )
            frame(i)
            print("room", n, reverse, i, pos(), g.snapshot()["hp"], hex(seals()), flush=True)

        def move(x, i, tol=14):
            for step in range(160):
                if idx() != i:
                    return
                d = x - pos()
                if abs(d) < tol:
                    return
                pad = "left" if d < 0 else "right"
                # Fight ground enemies blocking the route instead of pushing through.
                if levelled and zone == 1 and i == 22 and 108 <= pos() <= 137:
                    walk(33, "right+cross")
                    walk(7, "right")
                    walk(20, "right+cross+square")
                    walk(23, "right")
                    continue
                engaged = False
                for j, (kind, _, _) in enumerate((REVERSE if reverse else NORMAL)[i]["enemies"]):
                    slot = g.entity(88 + 2*j)
                    dx = g.read(slot + 121, "h") - pos()
                    dy = g.read(slot + 123, "h") - g.snapshot()["world_y"] - 25
                    if (levelled and zone == 1 and i in (21,23,25,26,27) and kind in (2,4)
                            and 52 < abs(dx) < 85 and d * dx > 0 and abs(d)>100):
                        engaged = True
                        walk(29, pad + "+cross")
                        walk(8, pad)
                        walk(27, pad + "+cross")
                        walk(24, pad)
                        break
                    if (kind in (2, 4) and g.read(slot + 62, "h") > 0
                            and 0 < dx * (1 if d > 0 else -1) <= 50 and abs(dy) < 32):
                        engaged = True
                        walk(2, pad)
                        walk(4, "square")
                        walk(15)
                        break
                if engaged:
                    continue
                jump = step % 11 in (5, 6) and step > 11 and abs(d) > 86
                if levelled and zone != 1:
                    jump = step % 7 in (1, 2, 3) and abs(d) > 80
                if jump:
                    pad += "+cross"
                walk(max(1, min(abs(d) // 2, 14)), pad)
            frame("stuck")
            raise AssertionError((i, x, g.snapshot()))

        def edge(i, j):
            r = (REVERSE if reverse else NORMAL)[i]
            for link in r["links"]:
                if link["to"] == j:
                    x = link["x"]
                    pad = "cross" if (i, j) in ((19, 29), (29, 19)) else "up"
                    break
            else:
                side, x, _ = next(d for d in r["doors"] if d[2] == j)
                if side in "lr":
                    x = 17 if side == "l" else r["w"] * 256 - 17
                pad = {"l": "left", "r": "right", "u": "up", "d": "down"}[side]
            for _ in range(7):
                move(x, i)
                if idx() != i:
                    break
                walk(6)
                if pad == "cross":
                    walk(20, "cross")
                    walk(40)
                    walk(26, "right" if reverse else "left")
                else:
                    walk(12, pad)
                if pad in ("up", "down", "cross"):
                    walk(96)
                if idx() != i:
                    break
            walk(36)
            check(j)

        def site(i):
            r = (REVERSE if reverse else NORMAL)[i]
            x, _, bit = r["sites"][0]
            mask = bit << (r["zone"] * 4)
            for _ in range(7):
                move(x, i)
                walk(4)
                walk(8, "up")
                walk(6)
                if seals() & mask:
                    break
            frame(f"key{i}")
            assert seals() & mask, (i, hex(seals()), g.snapshot())

        def battle(i):
            def hp():
                return g.read(g.entity(88) + 62, "h")

            start = hp()
            print("boss", start, flush=True)
            for q in range(3800):
                if seals() & (8 << ((i - 13) // 8 * 4)):
                    break
                if hp() <= 0:
                    walk(5)
                    continue
                x = g.read(g.entity(88) + 121, "h")
                d = x - pos()
                face = "right" if d > 0 else "left"
                if not levelled:
                    # The entry fixture uses a shorter blade and has no mobility relics.
                    if abs(d) > 48:
                        walk(min(10, (abs(d) - 36) // 2), face)
                    else:
                        walk(1, face)
                        walk(4, "square")
                        walk(15)
                    continue
                actor = g.w.campaign.portal.run.combat.actors[0]
                if evade(walk, zone, actor, d, face, pos(), hp() * 2 <= start):
                    continue
                radius = 42 if actor.reborn else 36
                if zone == 1 and g.snapshot()["world_y"] == 135:
                    gaps = [v for v in (105, 273, 299, 470, 492, 668) if abs(x-v) >= 52]
                    aim = min(gaps, key=lambda v: abs(v - pos()) + abs(v - x))
                    walk(8, "left" if pos() > aim else "right")
                    continue
                if zone == 0 and g.snapshot()["world_y"] < 199 and abs(d) <= radius + 8:
                    walk(3, "square")
                    walk(8)
                elif abs(d) <= radius:
                    walk(3, "left" if d > 0 else "right")
                elif abs(d) > radius+6:
                    walk(min(8, (abs(d) - radius-4) // 2), face)
                else:
                    walk(2, face + "+down")
                    walk(4, "down+square")
                    walk(17)
                if q % 40 == 0:
                    print("hit", q, x, pos(), hp(), g.snapshot()["hp"], flush=True)
                    frame(f"hit{q}")
            walk(12)
            assert seals() & (8 << ((i - 13) // 8 * 4))
            if levelled:
                print("PASS", profile, "HP", initial_hp, "->", g.snapshot()["hp"], flush=True)
            print("done", hp(), hex(seals()), flush=True)

        def enter(a, r):
            a += 32 * reverse
            x, y, i = EXTRA[(a, r)]
            if levelled and zone == 3:
                x, y, i = J.OBSERVATORY
            elif levelled:
                a, r = (J.KEEP, (10, 48), (2, 0))[zone]
                x, y, i = J.PEDESTALS[a, r]
            if not levelled:
                for game in games:
                    for off in (0x23C, 0x240):
                        game.write("g_Status", 9600, "i", off + game.status_shift())
            approach(s, games, a, r // 8, x, y - 5)
            climb(s, games, i)
            walk(39)
            check(i)

        for zone in ([0,1,3] if route else [zone]):
            if zone == 0:
                enter(2, 48)
                steps = [13, 14, 0, 15, 16, 0, 19, 17, 18, 0, 17, 19, 20]
            elif zone == 1:
                enter(9, 72)
                steps = [21, 22, 24, 0, 25, 0, 26, 23, 0, 27, 28]
            elif zone == 2:
                enter(13, 24)
                steps = [
                    18,
                    17,
                    19,
                    29,
                    30,
                    31,
                    0,
                    30,
                    29,
                    32,
                    33,
                    0,
                    32,
                    29,
                    34,
                    0,
                    35,
                    36,
                ]
            else:
                enter(11, 16)
                steps = [37, 38, 40, 0, 41, 42, 0, 39, 0, 38, 40, 41, 43]
            if levelled and zone == 2:
                steps = steps[2:]
            if levelled:
                slot, award = J.RELICS[zone + 1]
                assert not g.read("g_Status", "B", slot)
            i = steps[0]
            for j in steps[1:]:
                if j:
                    edge(i, j)
                    i = j
                else:
                    site(i)
            if (route or levelled) and zone == 3:
                assert seals() & 0x88 == 0x88
                edge(i,44)
                i=44
                battle(i)
            elif zone == 3:
                move(17 if reverse else 751, 43)
                walk(45, "left" if reverse else "right")
                check(43)
            elif combat:
                battle(i)
            else:
                hp, attack = wing_combat.stats(zone, 3, n, reverse)
                for game in games:
                    assert game.read(game.entity(88) + 62, "h") == hp
                    assert game.read(game.entity(89) + 64, "h") == attack

            if levelled:
                walk(8)
                assert g.eclipse()[0] & award and g.read("g_Status", "B", slot) == 3
                if zone == 3:
                    assert not J.next_step(g.eclipse()[0])
            if route:
                walk(65)
                goal = (8 << (4 * zone))
                assert all(game.eclipse()[0] >> (24 if reverse else 4) & goal for game in games)
                move(384, i)
                walk(6)
                walk(12, "up")
                walk(41)
                first = i - 7
                check(first)
                r = (REVERSE if reverse else NORMAL)[first]
                move(wings.landing(r), first)
                walk(10)
                walk(24, 'up' if reverse else 'down')
                walk(270)
                for game in games:
                    assert game.read('g_Tilemap') != B, (game.name, game.snapshot())
                print("PASS", n, "boss, award and altar return", zone, flush=True)

        if route and not reverse:
            travel(s, games, 11, 2, 1620, 897, 246)
            walk(275, "left")
            assert all(not game.eclipse()[1] for game in games)
            assert all(game.eclipse()[0] & 0xf0ff0 == 0xf0ff0 for game in games)
            print("PASS", n, "Eclipse cleared with native damage and staircase reopened", flush=True)


def story(rev):
    with OnlineSession(
        ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
    ) as s:
        g = s.local
        setup([g])
        s.step(69)
        g.write("g_Status", 9600, "i", 0x23C + g.status_shift())
        g.write("g_Status", 9600, "i", 0x240 + g.status_shift())
        seals = 0
        for first, ids in [
            (13, [14, 16, 18, 20, 31, 33, 34, 36]),
            (21, [24, 25, 23, 28]),
            (37, [39, 40, 42, 44]),
        ]:
            key = next(
                k for k, v in EXTRA.items() if v[2] == first and (k[0] >= 32) == rev
            )
            a, r = key
            x, y, _ = EXTRA[key]
            approach(s, [g], a, r // 8, x, y - 4)
            climb(s, [g], first)
            s.step(42)
            run = g.w.campaign.portal.run
            print("arrive", a, run.idx, hex(run.seals), flush=True)
            assert run.seals == seals

            def at(idx, x):
                current = g.w.campaign.portal.run
                current.load(idx, x, 199)
                s.step(3)
                current.lock = 0

            # Fast-forward the approach and final hit to test persistence separately.
            for j in ids:
                room = run.layout[j]
                if room["sites"]:
                    px = room["sites"][0][0]
                    at(j, px)
                    s.step(4, "up")
                    s.step(6)
                else:
                    assert wings.allowed(j, run.seals)
                    at(j, 384)
                    s.step(116)
                    finish_both_lives(s, g, run, room["zone"])
                    assert run.seals & wings.AWARDS[room["zone"]]
                    g.screenshot().save(out / f"won{rev}-{j}.png")
                    saved = g.save_state()
                    s.step(6)
                    g.load_state(saved)
                    s.step(4)
                    run = g.w.campaign.portal.run
                    assert run.seals & wings.AWARDS[room["zone"]]
                print("at", j, hex(run.seals), flush=True)
            seals = run.seals
            to = {13: 18, 21: 27, 37: 37}[first]
            at(to, wings.landing(run.layout[to]))
            s.step(20, "up" if rev else "down")
            s.step(270)
            p = g.mailbox("self_presence")
            print("back", p.stage, p.room_id, flush=True)
            assert g.read("g_Tilemap") != B and EXTRA[(p.stage, p.room_id)][2] == to
        assert seals == 65535


def body_damage(s, g, run):
    """Touch each species before it can swing, with time for native i-frames to expire."""
    seen = set()
    for i in (4, 12, *range(13, 45)):
        for j, (kind, x, y) in enumerate(run.layout[i]["enemies"]):
            key = ((i - 13) // 8 + 1 if i >= 13 else 0, kind)
            if key in seen:
                continue
            run.load(5, 36, 199)
            s.step(100)
            hp = g.snapshot()["hp"]
            run.load(i, x, y - 25)
            s.step(7)
            slot = g.entity(88 + 2 * j)
            assert g.read(slot + 60, "H") & 1
            assert not g.read(slot + 248, "H")
            assert 0 < g.snapshot()["hp"] < hp, (i, key, hp, g.snapshot())
            seen.add(key)
    assert len(seen) == 20
    print("PASS 20 bodies before any attack", flush=True)


def effects(rev):
    with OnlineSession(
        ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
    ) as s:
        g = s.local
        setup([g])
        s.step(69)
        for off in (0x23C, 0x240):
            g.write("g_Status", 9600, "i", off + g.status_shift())
        a = 34 if rev else 2
        approach(s, [g], a, 6, 358 if rev else 389, 158)
        climb(s, [g], 13)
        s.step(39)
        run = g.w.campaign.portal.run

        def at(i, x, feet=224):
            run.load(i, mechanisms.point(run.layout[i], x), feet - 25)
            s.step(5)
            run.lock = 0
            g.screenshot().save(out / f"fx{a}-{i}.png")

        run.seals = 0x7777
        body_damage(s, g, run)
        for i, x in ((16, 192), (14, 304)):
            at(i, x, 160)
            assert abs(g.snapshot()["world_y"] - 135) < 2
            s.step(5, "up")
            assert run.idx == 30 - i
        for i, x in ((23, 207), (26, 216), (28, 388), (43, 158), (44, 615)):
            at(i, x, 160)
            assert abs(g.snapshot()["world_y"] - 135) < 2, (i, g.snapshot())
        run.seals = 0x100
        at(33, 400)
        run.remaining = 5
        s.step(15)
        assert run.idx == 29 and run.seals == 0x100
        for i in (20, 28, 36, 44):
            run.seals = 65535
            at(i, 384)
            s.step(6, "up")
            assert run.idx == i - 7, (i, run.idx)
        print("PASS", a, "shelves, ferry, rings, midnight and return", flush=True)


def pedestal_keys(n):
    """Keep the host at the entrance while a partner collects each key."""
    import nightmare_journey as J

    tests = ((11, 2, 434, 1800, "left"), (10, 6, 195, 122, "right"),
             (2, 0, 1012, 908, "right"), (11, 2, 442, 1195, "left"))
    for chapter, (stage, room, x, y, direction) in enumerate(tests, 1):
        with (OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True)
              if n == 1 else Session(ultimate_disc(), ("entrance",) * n)) as s:
            games = [s.local] if n == 1 else s.games
            setup(games, journey=True)
            s.step(75)
            g = games[-1]
            token, award, find, use = J.CHAPTERS[chapter]
            before = sum(k | victory for k, victory, _, _ in J.CHAPTERS[:chapter])
            slot, _ = J.RELICS[chapter]
            assert J.next_step(before) == find
            for game in games:
                game.eclipse(before)
            travel(s, [g], stage, room, x, y, 465 if n > 1 else 256)
            assert all(game.eclipse()[0] == before for game in games)
            g.screenshot().save(out / f"key-{chapter}-{n}.png")
            s.step(30, direction if n == 1 else ("",)*(n-1)+(direction,))
            s.step(130)
            g.screenshot().save(out / f"picked-{chapter}-{n}.png")
            for game in games:
                bits = game.eclipse()[0]
                assert bits == before | token, (chapter, n, hex(bits))
                assert J.next_step(bits) == use
                assert not game.read("g_Status", "B", slot)
                game.eclipse(award)
            s.step(8)
            assert all(game.read("g_Status", "B", slot) == 3 for game in games)
            assert J.next_step(before | award) == J.next_step(before | token | award)
    print("PASS", n, "four pedestal keys, split party, relics withheld until victory")


def locked_routes():
    """A previous victory alone never opens a front door or a return shortcut."""
    import nightmare_journey as J
    from nightmare_garden import ENTRY

    for key, (x, y, idx) in ENTRY.items():
        if key[0] >= 32 or idx in J.SHORTCUTS:
            continue
        before = {1: 0, 13: J.GARDEN, 21: J.GARDEN | J.ARCHIVE,
                  37: J.GARDEN | J.ARCHIVE | J.WATER | J.VILLAGE}[idx]
        with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True) as s:
            g = s.local
            setup([g], journey=True)
            s.step(75)
            g.eclipse(before | J.past_keys(before))
            approach(s, [g], key[0], key[1] // 8, x, y-6)
            climb(s, [g], idx, locked=True)
    for key, entry in J.PEDESTALS.items():
        required = J.NEEDED[entry[2]]
        assert not J.available(key, entry, required & ~J.KEYS)
        assert J.available(key, entry, required)
    for key, entry in ENTRY.items():
        if key[0] < 32 and entry[2] in J.SHORTCUTS:
            assert not J.available(key, entry, J.KEYS)
    print("PASS locked front doors and return shortcuts")


def journey_party(n):
    """A partner buys from another room. No victory, no relic, even on return."""
    import nightmare_journey as J

    with Session(ultimate_disc(), ("entrance",) * n) as s:
        games = s.games
        setup(games, journey=True)
        s.step(75)
        for g in games:
            g.write("g_CastleFlags", 1, "B", 0x72)
            g.write("g_Status", 2000, "I", 0x28c + g.status_shift())
        if n == 2:
            travel(s, [games[1]], 2, 4, 236, 120, 252)
            for frames, key in [(100, "left"), (130, "up"), (100, "cross"), (60, ""),
                                (50, "cross"), (55, ""), (20, "cross"), (60, ""),
                                (60, "triangle"), (40, ""), (55, "triangle"), (70, "")]:
                s.step(frames, ("", key))
            assert all(g.eclipse()[0] == J.KEY for g in games)
            assert not games[0].read("g_Status", "B", 16)
        else:
            for g in games:
                g.eclipse(J.KEY)

        def inside(room):
            for g in games:
                assert g.read("g_Tilemap") == B
                assert g.read(g.entity(CONTROL) + 124, "B") == room

        expected = J.KEY
        for stage_room, (x, y, start) in [*J.PEDESTALS.items(), (J.KEEP, J.OBSERVATORY)]:
            expected |= J.NEEDED[start]
            for g in games:
                g.eclipse(expected)
            stage, room = stage_room
            approach(s, games, stage, room // 8, x, y - 5)
            # The player already in the shop may lead this room even as a joiner.
            from link.mailbox import ROLE_AUTHORITY
            def lead(frames, button):
                pads = tuple(button if g.mailbox("self_presence").role == ROLE_AUTHORITY else ""
                             for g in games)
                assert pads.count(button) == 1
                s.step(frames, pads)

            climb(s, games, start)
            s.step(60)
            inside(start)
            if start == 19:
                for target in (29, 19):
                    lead(20, "cross")
                    s.step(40)
                    lead(23, "left")
                    s.step(70)
                    inside(target)
            lead(80, "left")
            # Inspect the landing before the Keep patrol can knock players away.
            s.step(236)
            for g in games:
                me = g.mailbox("self_presence")
                assert g.read("g_Tilemap") != B and (me.stage, me.room_id) == stage_room
                assert abs(me.x - x) < 44 and abs(me.y - y) < 32
                assert g.eclipse()[0] == expected
                for slot, award in J.RELICS:
                    value = g.read("g_Status", "B", slot)
                    assert value == (3 if expected & award else int(slot == 16 and stage_room == J.SHOP))
        print("PASS", n, "journey, all five retreats, no early unlocks")


def saved_castle():
    """Copy the host's normal and inverted unlocks to a guest, then restart solo."""
    from os import environ
    from tempfile import TemporaryDirectory
    from unittest.mock import patch
    from archive import Castle
    from gameview import GameView

    def view(game, castle, guest):
        v = GameView.__new__(GameView)
        v.rules = {"edition": "nightmare"}
        v.playthrough, v.rush = castle, None
        v.joiner, v.online, v.games = guest, True, [game]
        v.earned = v.valid_earnings(castle.info.get("eclipse"))
        return v

    with TemporaryDirectory() as tmp, patch.dict(environ, {"COOP_DATA": tmp}):
        source = Castle.new(name="Local")
        source.info["journey"] = 1
        copy = Castle.receive(source.meta())
        assert copy.info["journey"] == 1
        import nightmare_journey as J
        awards = 0xf0ff0 | (0xf000f << 20) | J.KEYS
        with Session(ultimate_disc(), ("entrance",) * 2) as s:
            setup(s.games)
            s.step(145)
            a, b = s.games
            host, guest = view(a, source, False), view(b, copy, True)
            host.sync_eclipse()
            assert host.earned == guest.earned == 0
            a.eclipse(awards)
            host.sync_eclipse()
            assert source.meta()["eclipse"] == awards
            assert b.eclipse()[0] == 0
            s.step(135)
            guest.sync_eclipse()
            assert guest.earned == awards and b.eclipse()[0] == awards
        with OnlineSession(
            ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True
        ) as s:
            setup([s.local])
            s.step(72)
            restored = view(s.local, Castle(copy.dir), False)
            assert s.local.eclipse()[0] == 0
            restored.sync_eclipse()
            assert s.local.eclipse()[0] == awards
            assert restored.playthrough.info["journey"] == 1
            assert "journey" not in Castle.new().meta()
            assert "eclipse" not in Castle.new().meta()
        print("PASS independent restart of guest copy, both journals and clean new game")


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    wolf_corridor()
    crossed_doors()
    locked_routes()
    for n in (1, 2, 3):
        pedestal_keys(n)
    for reverse in (False, True):
        movement(reverse)
        lethal_hit(reverse)
        verify(reverse)
        story(reverse)
        effects(reverse)
    for n in (1, 2, 3):
        back(n)
    for z in range(4):
        go(1, False, z, z != 3)
        go(1, False, z, combat=True, levelled=True)
    go(3, True, 0)
    go(1, False, 0, combat=True, route=True)
    saved_castle()
    for n in (2, 3):
        journey_party(n)
