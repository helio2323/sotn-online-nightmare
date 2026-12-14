"""Local Ultimate runs with unmodified pads, real UDP, and mid-lift state restore."""
from pathlib import Path
import sys

from test_nightmare_campaign import OnlineSession, Session, setup, travel, ultimate_disc
from nightmare_garden import B, CONTROL, TAG, ROOM_CLUTS


def route(n, out):
    cue = ultimate_disc()
    with (Session(cue, ('entrance',)*n) if n > 1 else
          OnlineSession(cue, 'entrance', bind_host='127.0.0.1', in_process=True)) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(69)
        travel(s, games, 65, 2, 596, 169, 253)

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
        walk(32, 'up')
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
        travel(s, games, 12, 10, 660, 141, 258)
        walk(32, 'up')
        walk(40)
        check(9, 78)
        walk(38, 'up')
        walk(280)
        native(12, 80)
        print('PASS', n, 'both portals, two lifts, native return and intact equipment', flush=True)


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
            travel(s, games, stage, room, x, y, 255)
            for g in games:
                g.write('g_Status', 1500, 'i', 0x23c+g.status_shift())
            walk(24, 'up')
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
        travel(s, [g], stage, 2, x, 167, 254)
        g.write('g_Status', 1500, 'i', 0x23c+g.status_shift())
        s.step(22, 'up')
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
        assert run.flags == 15, run.flags
        for idx, target in ((12, 2), (2, 12), (11, 4), (4, 11)):
            link, = run.layout[idx]['links']
            stand(idx, link['x'], link['y'])
            s.step(6, 'up')
            assert run.idx == target, (idx, target, run.exits(), g.snapshot())
            s.step(6)
        print('PASS', stage, 'three lights, boss gate, simulated KO, four shortcuts', flush=True)


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for inverted in (False, True):
        quest(inverted, out)
    for count in range(1, 4):
        route(count, out)
        reverse(count, out)
