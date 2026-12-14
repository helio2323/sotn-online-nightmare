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


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for count in range(1, 4):
        route(count, out)
