"""Local Ultimate runs with unmodified pads, real UDP, and mid-lift state restore."""
from pathlib import Path
import sys

from test_nightmare_campaign import OnlineSession, Session, setup, travel, ultimate_disc
from nightmare_garden import B, CONTROL, TAG, ROOM_CLUTS



def approach(s, games, stage, room, x, y):
    """Start by the old marker. Isolate jumps from patrol knockback during setup."""
    from link.mailbox import CMD_ARRIVE
    for g in games:
        g.mailbox('command', CMD_ARRIVE, stage, room*8, x, y)
    for _ in range(26):
        s.step(10)
        for g in games:
            g.write("g_Player", 360, "H", 0x34c)
    for g in games:
        p = g.mailbox('self_presence')
        assert (p.stage, p.room_id) == (stage, room*8)


def climb(s, games, idx, locked=False, captures=None):
    """Only the person guiding this room sends pad input. Let go on each landing."""
    from link.mailbox import ROLE_AUTHORITY
    from nightmare_garden import B
    import nightmare_journey as j

    p = games[0].mailbox("self_presence")
    stage = p.stage
    path = j.BALCONIES[stage, idx]
    d = "right" if path[0] == 1 else "left"
    if len(path[1]) == 1:
        steps = [(20, "cross"), (40, "")]
    else:
        steps = [(19, "cross"), (41, ""), (18, d + "+cross"), (40, "")]
    if (stage, idx) == (11, 37):
        steps += [(16, "right+cross"), (46, "")]
    if (stage, idx) == (10, 21):
        steps = [(32, "left"), (20, "left+cross"), (40, "")]
    if (stage, idx) == (13, 18):
        steps = [(25, "right"), (18, "cross"), (42, "")]
    if (stage, idx) == (11, 13):
        steps = [(27, "right"), (20, "cross"), (40, ""), (27, "right+cross"), (40, "")]

    def move(frames, pad):
        if len(games) == 1:
            s.step(frames, pad)
        else:
            s.step(frames, tuple(pad if g.mailbox("self_presence").role == ROLE_AUTHORITY
                                 else "" for g in games))

    for i, (t, button) in enumerate(steps):
        if i == 0 and (stage, idx) == (11, 37) and len(games) > 1:
            # Keep the party in camera range during the ascent to the observatory.
            s.step(t, (button,)*len(games))
        else:
            move(t, button)
        assert all(g.read("g_Tilemap") != B for g in games)
    guide = next((g for g in games if g.mailbox("self_presence").role == ROLE_AUTHORITY), games[0])
    if captures is not None:
        guide.screenshot().save(captures / f"{stage}-{idx}-top.png")
    before = guide.snapshot()
    assert abs(before["world_y"]+25-j.threshold(path)[1]) <= 1, (stage, idx, before)
    for _ in range(24):
        move(3, d)
        if guide.read("g_Tilemap") == B:
            break
    assert (guide.read("g_Tilemap") == B) != locked, (stage, idx, before, guide.snapshot())
    for g in games:
        g.write("g_Player", 0, "H", 0x34c)


def route(n, out):
    cue = ultimate_disc()
    with (Session(cue, ('entrance',)*n) if n > 1 else
          OnlineSession(cue, 'entrance', bind_host='127.0.0.1', in_process=True)) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(69)
        approach(s, games, 65, 2, 596, 169)

        def walk(frames, pad=''):
            s.step(frames, (pad,)*n if n > 1 else pad)

        def check(idx, target=0):
            for j, g in enumerate(games):
                ctrl = g.entity(CONTROL)
                assert g.read('g_Tilemap') == B
                assert g.read(ctrl+120) == TAG and g.read(ctrl+124, 'B') == idx
                assert g.read_bytes('g_ClutIds', 512) == ROOM_CLUTS
                if target:
                    assert g.read(g.entity(88)+62, 'h') == target*n
                g.screenshot().save(out/f'garden-{idx}-{n}-{j}.png')

        def native(stage, room):
            for j, g in enumerate(games):
                p = g.mailbox('self_presence')
                assert (p.stage, p.room_id) == (stage, room), p
                assert g.read('g_Tilemap') != B and g.read(g.entity(CONTROL)+120) != TAG
                assert g.snapshot()['hp'] == hp[j]
                assert g.read_bytes('g_Status', 28, 0x29c+g.status_shift()) == equipment[j]

        hp = [g.snapshot()['hp'] for g in games]
        equipment = [g.read_bytes('g_Status', 28, 0x29c+g.status_shift()) for g in games]
        climb(s, games, 1)
        walk(26)
        check(1, 32)
        walk(120, 'right')
        walk(22)
        check(2, 44)
        walk(31, 'up')
        for j, g in enumerate(games):
            assert 85 < g.snapshot()['world_y'] < 177
            g.screenshot().save(out/f'lift-{n}-{j}.png')
        if n == 1:
            mid = games[0].save_state()
        walk(80)
        check(3, 44)
        walk(32, 'up')
        walk(85)
        check(4, 32)
        walk(25, 'down')
        walk(118)
        check(3, 44)

        def return_home():
            walk(30, 'down')
            walk(138)
            check(2, 44)
            walk(120, 'left')
            walk(25)
            check(1, 32)
            walk(32, 'down')
            walk(260)
            native(65, 16)

        return_home()
        if n == 1:
            games[0].load_state(mid)
            walk(80)
            check(3, 44)
            return_home()
        approach(s, games, 12, 10, 660, 141)
        climb(s, games, 9)
        walk(40)
        check(9, 78)
        walk(38, 'up')
        walk(280)
        native(12, 80)
        print('PASS', n, 'both portals, two lifts, native return and intact equipment', flush=True)


def cooperation():
    with Session(ultimate_disc(), ('entrance',)*3) as s:
        games = s.games
        setup(games)
        s.step(69)
        approach(s, games, 65, 2, 596, 169)

        def walk(frames, pad=''):
            s.step(frames, (pad,)*3)

        hp = [g.snapshot()['hp'] for g in games]
        climb(s, games, 1)
        for pad, frames in [('', 26), ('right', 120), ('', 22),
                            ('up', 31), ('', 80), ('up', 32), ('', 85)]:
            walk(frames, pad)
        # This fixture isolates crystal recovery after the party cleared room 4.
        for game in games:
            for slot in (88, 90, 92):
                game.write(game.entity(slot) + 62, 0, 'h')
        walk(4)
        # Descend to the oratory. Two guests step out from under the
        # crystal, then rejoin. HP and maximum HP are private per core.
        for _ in range(44):
            delta = games[0].snapshot()['world_x'] - 128
            if abs(delta) <= 8:
                break
            walk(min(12, abs(delta)//2), 'left' if delta > 0 else 'right')
        walk(15, 'down')
        walk(140)
        assert all(g.read(g.entity(CONTROL)+124, 'B') == 5 for g in games)
        s.step(36, ('', 'right', 'right'))
        for j, g in enumerate(games):
            g.write('g_Status', 10+j, 'i', 0x23c+g.status_shift())
        s.step(230)
        assert [g.snapshot()['hp'] for g in games] == [hp[0], 11, 12]
        s.step(36, ('', 'left', 'left'))
        s.step(230)
        assert [g.snapshot()['hp'] for g in games] == hp
        print('PASS local healing only under crystal, three cores', flush=True)


def reverse(n, out):
    with (Session(ultimate_disc(), ('entrance',)*n) if n > 1 else
          OnlineSession(ultimate_disc(), 'entrance', bind_host='127.0.0.1', in_process=True)) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(69)
        def walk(frames, pad=''):
            s.step(frames, (pad,)*n if n > 1 else pad)
        def check(idx):
            for g in games:
                c = g.entity(CONTROL)
                assert g.read(c+120) == TAG
                assert g.read(g.entity(88)+62, 'h') == (310 if idx == 2 else 180)*n
                assert g.read_bytes('g_ClutIds', 512) == ROOM_CLUTS
                g.screenshot().save(out/f'rev-{n}-{g.name}-{idx}.png')
                assert g.read('g_Tilemap') == B and g.read(c+124, 'B') == idx
        for stage, room, x, y, first, exit_pad in [(39, 2, 1630, 167, 1, 'up'), (44, 5, 128, 157, 9, 'down')]:
            approach(s, games, stage, room, x, y)
            for g in games:
                g.write('g_Status', 1500, 'i', 0x23c+g.status_shift())
            climb(s, games, first)
            walk(31)
            check(first)
            if first==1:
                walk(116, 'left')
                walk(24)
                check(2)
                walk(30, 'down')
                walk(105)
                check(3)
                walk(30, 'up')
                walk(99)
                check(2)
                walk(117, 'right')
                walk(20)
                check(1)
            walk(32, exit_pad)
            walk(255)
            for g in games:
                p=g.mailbox('self_presence')
                assert g.read(0x80180008) != B+0x3000
                assert (p.stage, p.room_id)==(stage, room*8) and g.read('g_Tilemap') != B
        print('PASS', n, 'inverted portals, descent and return', flush=True)


def quest(inverted, out):
    """Place at the interaction sites and exercise the pad and gates in the core."""
    from experiments.cinzas import ritual
    with OnlineSession(ultimate_disc(), 'entrance', bind_host='127.0.0.1', in_process=True) as s:
        g = s.local
        setup([g])
        s.step(70)
        stage, x = (39, 1630) if inverted else (65, 596)
        approach(s, [g], stage, 2, x, 167)
        g.write('g_Status', 1500, 'i', 0x23c+g.status_shift())
        climb(s, [g], 1)
        s.step(31)
        run = g.w.campaign.portal.run
        assert run and run.inverted == inverted and not run.flags

        def stand(idx, x, feet):
            run.load(idx, x, feet-25)
            s.step(4)
            run.lock = 0
            assert g.w.campaign.portal.run is run
            g.screenshot().save(out/f'site-{stage}-{idx}-{x}.png')

        def gate():
            stand(6, 23 if inverted else 489, 480 if inverted else 224)
            return 12 in run.exits().values()

        assert not gate()
        for idx, (sx, y, bit) in (ritual.INVERTED if inverted else ritual.TREES).items():
            stand(idx, sx, y)
            s.step(4, 'up')
            assert run.flags & bit, (idx, g.snapshot(), run.flags)
            s.step(5)
        assert gate()
        s.step(6, 'left' if inverted else 'right')
        assert run.idx == 12
        s.step(32)
        # Simulate the final blow. The boss's actual moves and hurt boxes
        # have separate tests in experiments/cinzas/confrontos.py.
        g.write(g.entity(88)+62, 0, 'h')
        s.step(6)
        assert run.flags == 7
        s.step(126)
        assert run.combat.states[0].reborn and run.flags == 7
        g.write(g.entity(88)+62, 0, 'h')
        s.step(6)
        assert run.flags == 15, run.flags
        for idx, target in ((12, 2), (2, 12), (11, 4), (4, 11)):
            link, = run.layout[idx]['links']
            stand(idx, link['x'], link['y'])
            s.step(6, 'up')
            assert run.idx == target, (idx, target, run.exits(), g.snapshot())
            s.step(6)
        print('PASS', stage, 'three lights, boss gate, simulated KO, four shortcuts', flush=True)


def level_character(s, g, name):
    """Create a stage-appropriate character in memory. Reload so the core derives attack and defense."""
    import bossstarts as starts
    from link.mailbox import CMD_LOAD_SAVE, CMD_SAVE_NOW

    e = g.w.emu
    shift = e.status_shift()
    assert shift == 0x14  # Ultimate's larger inventory

    class Profile:
        # bossstarts assumes the smaller US inventory. Only copy the scalar
        # status and gear fields from its temporary buffer, never item arrays.
        read, write = e.read, e.write

        def write_bytes(self, key, data):
            assert key == 'g_Status'
            e.write_bytes(key, data[0x23c:0x2b8], 0x23c + shift)
            for relic in profile['relics']:
                e.write(key, 3, 'B', starts.RELICS.index(relic))

    profile = next(b for b in starts.B if b['name'] == name)
    starts.apply(Profile(), profile, e.read_bytes('g_Status', 0x334, shift), {})
    seq = g.mailbox('save_seq')
    p = g.mailbox('self_presence')
    g.mailbox('command', CMD_SAVE_NOW, p.stage, 0, p.room_left, p.room_top)
    for _ in range(600):
        s.step(1)
        if g.mailbox('save_seq') != seq:
            break
    assert g.mailbox('save_seq') != seq
    g.mailbox('put_save', g.mailbox('save_out'))
    g.mailbox('command', CMD_LOAD_SAVE)
    s.step(720)
    assert g.snapshot()['game_state'] == 2
    for relic in ('soul of bat', 'form of mist', 'leap stone', 'jewel of open'):
        assert bool(e.read('g_Status', 'B', starts.RELICS.index(relic))) == (relic in profile['relics'])
    assert e.read('g_Status', 'i', shift + starts.STATUS_LEVEL) == profile['level']
    assert e.read('g_Status', 'i', shift + starts.STATUS_EQUIP) == starts.HAND[profile['gear'][0]]
    assert g.snapshot()['hp'] == e.read('g_Status', 'i', shift + starts.STATUS_HP + 4)


def pilgrimage(out):
    """No room loads, HP overrides or forced kills after reaching the native entrance."""
    from experiments.cinzas import garden_moves as moves

    with OnlineSession(ultimate_disc(), 'entrance', bind_host='127.0.0.1', in_process=True) as s:
        g = s.local
        setup([g])
        s.step(70)
        level_character(s, g, 'Doppleganger10')
        import nightmare_journey as J
        setup([g], journey=True)
        g.write('g_CastleFlags', 1, 'B', 0x72)  # Skip the introductory dialogue
        travel(s, [g], 2, 4, 236, 120, 252)
        gold = 0x28c + g.status_shift()
        cash = g.read('g_Status', 'I', gold)
        for frames, pad in [(100, 'left'), (130, 'up'), (100, 'cross'), (60, ''),
                            (50, 'cross'), (55, ''), (20, 'cross'), (60, '')]:
            s.step(frames, pad)
        assert g.read('g_Status', 'I', gold) == cash - 500
        assert g.eclipse()[0] == J.KEY and g.read('g_Status', 'B', 16) == 1
        for frames, pad in [(60, 'triangle'), (40, ''), (55, 'triangle'), (70, ''),
                            (34, 'right'), (20, '')]:
            s.step(frames, pad)
        full = g.snapshot()['hp']
        climb(s, [g], 1)
        s.step(37)
        run = g.w.campaign.portal.run
        assert run.idx == 1 and not run.flags

        def press(pad='', frames=1):
            s.step(frames, pad)
            assert g.snapshot()['hp'] > 0

        def x():
            return g.snapshot()['world_x']

        def move(goal):
            before = run.idx
            for _ in range(110):
                diff = goal - x()
                if abs(diff) <= 3:
                    return
                press('right' if diff > 0 else 'left', min(8, max(1, abs(diff)//2)))
                assert run.idx == before
            raise AssertionError((run.idx, goal, g.snapshot()))

        def door(pad, idx):
            before = run.idx
            for _ in range(100):
                press(pad, 6)
                if run.idx != before or run.lift:
                    break
            for _ in range(40):
                if not run.lift:
                    break
                press('', 6)
            press('', 32)
            assert not run.lift and run.idx == idx, (idx, run.idx, g.snapshot())

        def light(goal, bit):
            move(goal)
            press('up', 5)
            press('', 4)
            assert run.flags & bit

        def balcony():
            door('left', 6)
            clear_lily(438)
            move(54)
            press('right+cross', 35)
            press('', 42)
            assert g.snapshot()['world_y'] + 25 == 176

        def clear_lily(plant):
            # Strike from outside the flower's contact range.
            face = 'left' if x() > plant else 'right'
            if abs(x() - plant) > 50:
                move(plant + (43 if face == 'left' else -43))
            for _ in range(3):
                press(face + '+down', 3)
                press('down+square', 5)
                press('', 18)

        def rest():
            if x() > 260:
                clear_lily(198)
            move(128)
            door('down', 5)
            before = g.snapshot()['hp']
            press('', 145)
            assert g.snapshot()['hp'] == full
            g.screenshot().save(out / 'oratory.png')
            door('up', 4)
            return before

        door('right', 2)
        move(128)
        door('up', 3)
        door('up', 4)
        light(384, 1)
        rest()
        balcony()
        light(256, 2)
        move(128)
        door('up', 7)
        door('right', 8)
        clear_lily(261)
        door('right', 9)
        move(157)
        for _ in range(7):
            press("right", 2)
            press("square", 5)
            press("", 18)
        move(384)
        door('down', 10)
        clear_lily(336)
        move(384)
        door('down', 11)
        light(280, 4)
        move(171)
        press('left+cross', 40)
        press('left', 15)
        press('', 26)
        move(64)
        door('up', 4)
        wounded = rest()
        assert wounded < full
        balcony()
        door('right', 12)
        assert run.visited == set(range(1, 13)) and run.flags == 7
        assert g.read(g.entity(88)+62, 'h') == 480
        move(355)
        # Approach on foot, dodge the marked lane, jump the sweep and punish recovery.
        phases = set()
        seen = set()
        for _ in range(2000):
            state = run.combat.states[0]
            if run.flags & 8:
                break
            phases.add(state.phase)
            seen.add(state.mode)
            diff = state.x - x()
            face = 'right' if diff > 0 else 'left'
            away = 'left' if diff > 0 else 'right'
            gap = abs(diff)
            if state.mode == moves.G_REBIRTH:
                press(away if gap < 46 else '', 4)
            elif state.mode == moves.G_RAIN_WARN:
                press(away if abs(x()-state.target_x) < 78 else '', 4)
            elif state.mode == moves.G_RAIN:
                press(away if abs(x()-state.target_x) < 78 else '', 3)
            elif state.mode in (moves.G_GLIDE_WARN, moves.G_GLIDE):
                press('down', 3)
            elif state.mode == moves.G_WARD:
                press('', 5)  # Stay silent so the delayed pillar never locks.
            elif state.mode == moves.G_ROSE_WARN:
                if state.timer > moves.CASTS[moves.G_ROSE_WARN][1][state.phase] - 14:
                    press('cross', 32)
                else:
                    press(away if gap < 40 else face if gap > 52 else '', 3)
            elif state.mode == moves.G_ROSE:
                press('down' if state.timer >= moves.ROSE_TRAVEL[state.phase] else '', 3)
            elif state.mode == moves.G_ERUPT_WARN:
                press(away if abs(state.target_x-x()) < 34 else '', 4)
            elif state.mode == moves.G_SWEEP_WARN and state.timer >= moves.SWEEP_WARN_TICKS[state.phase]-18:
                press('cross', 31)
                press('', 4)
            elif gap < 32:
                press(away, 4)
            elif state.mode in (moves.G_RECOVER, moves.G_STUNNED, moves.G_DISTRACTED) and gap <= 44:
                press(face, 2)
                press('square', 3)
                press('', 12)
            elif gap > 41:
                press(face, 3)
            else:
                press(away if state.mode in (moves.G_LISTEN, moves.G_STALK) else '', 3)
        assert run.flags == 15 and phases == {0, 1}
        assert {moves.G_REBIRTH, moves.G_RAIN} <= seen
        move(722)
        door('up', 2)
        press('', 44)
        door('up', 12)
        assert g.read(g.entity(88)+62, 'h') == 0
        assert run.combat.states[0].mode == moves.DEAD
        press('', 44)
        door('up', 2)
        clear_lily(388)
        door('left', 1)
        move(128)
        press('down', 32)
        press('', 280)
        assert g.read('g_Tilemap') != B and g.eclipse()[0] == J.KEY | 15
        assert g.read('g_Status', 'B', 16) == 3
        p = g.mailbox('self_presence')
        assert (p.stage, p.room_id) == J.SHOP
        print('PASS level 12, all 12 rooms, no mobility relics, both boss phases, no respawn,',
              'rest', wounded, '->', full, 'return', g.snapshot()['hp'], flush=True)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    pilgrimage(out)
    cooperation()
    for inverted in (False, True):
        quest(inverted, out)
    for count in range(1, 4):
        route(count, out)
        reverse(count, out)
