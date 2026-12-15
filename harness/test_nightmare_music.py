"""Run the Ultimate score on real cores. No music or disc data in the test."""
from test_nightmare_garden import OnlineSession, Session, setup, ultimate_disc, approach, climb
from nightmare_garden import (B, CONTROL, XA_PLAYING, VAMPIRE_KILLER, FESTIVAL_OF_SERVANTS,
                              SOUND_READ, SOUND_WRITE, SOUND_RING, CD_STEP, CD_QUEUE_SIZE,
                              play_music, room_music)
from experiments.cinzas import wings, ritual


def check_queue():
    from unittest.mock import Mock
    e = Mock()
    state = {SOUND_WRITE: 255, SOUND_READ: 255, CD_QUEUE_SIZE: 0, CD_STEP: 0, XA_PLAYING: 9}
    e.read.side_effect = lambda addr, *args: state[addr]
    for addr, value in ((SOUND_WRITE, 256), (SOUND_READ, 254), (CD_STEP, 5), (CD_QUEUE_SIZE, 1),
                        (XA_PLAYING, VAMPIRE_KILLER - 0x300)):
        original = state[addr]
        state[addr] = value
        play_music(e, VAMPIRE_KILLER)
        e.write.assert_not_called()
        state[addr] = original
    play_music(e, VAMPIRE_KILLER)
    assert e.write.call_count == 2
    assert e.write.call_args_list[0].args == (SOUND_RING + 510, 0x535, "H")
    assert e.write.call_args_list[1].args == (SOUND_WRITE, 0, "H")
    for idx in range(1, 45):
        assert room_music(idx, 0, 0) == (0x31D if idx in (12, *wings.BOSSES) else 0x535)
        assert room_music(idx, ritual.WON, sum(wings.AWARDS)) == 0x535


def playing(g):
    return g.read(XA_PLAYING, "H") + 0x300


def route(reverse):
    stage = 34 if reverse else 2
    with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1", in_process=True, audio=True) as s:
        g = s.local
        setup([g])
        s.step(70)
        approach(s, [g], stage, 6, 358 if reverse else 389, 159)
        native = playing(g)
        climb(s, [g], 13)
        s.step(90)
        portal = g.w.campaign.portal
        run = portal.run
        assert run and playing(g) == VAMPIRE_KILLER
        g.write("g_Status", 4500, "i", 0x23C + g.status_shift())

        def enter(idx):
            run.load(idx, 364, 199)
            s.step(90)
            assert portal.run is run and run.idx == idx

        def audible():
            from array import array
            g.w.emu.take_audio()
            s.step(45)
            pcm = array("h", g.w.emu.take_audio())
            assert len(pcm) > 30000 and max(pcm) > 100, (len(pcm), playing(g))

        audible()
        for area, arena in zip((2, 14, 22, 30, 38), (12, *wings.BOSSES)):
            before = g.read(SOUND_WRITE, "H")
            enter(area)
            assert playing(g) == VAMPIRE_KILLER and g.read(SOUND_WRITE, "H") == before
            enter(arena)
            assert playing(g) == FESTIVAL_OF_SERVANTS
            audible()
            slot = g.entity(88)
            g.write(slot + 62, -1, "h")
            g.write(slot + 52, g.read(slot + 52) | 256, "I")
            before = g.read(SOUND_WRITE, "H")
            for _ in range(15):
                s.step(10)
                assert playing(g) == FESTIVAL_OF_SERVANTS, (arena, playing(g))
            assert g.read(SOUND_WRITE, "H") == before and g.read(slot + 62, "h") > 0
            g.write(slot + 62, 0, "h")
            s.step(90)
            assert playing(g) == VAMPIRE_KILLER, (arena, playing(g), run.flags, run.seals)
            enter(area)
            enter(arena)
            assert playing(g) == VAMPIRE_KILLER
            print("PASS", stage, arena, "explore, fight, rebirth, win and revisit", flush=True)
        run.depart(13)
        s.step(420)
        assert g.read("g_Tilemap") != B and playing(g) == native
        print("PASS original stage music restored", stage, hex(native), flush=True)


def party():
    with Session(ultimate_disc(), ("entrance", "entrance")) as s:
        games = s.games
        setup(games)
        s.step(70)
        approach(s, games, 65, 2, 596, 169)
        climb(s, games, 1)
        s.step(90)
        for g in games:
            assert g.read(g.entity(CONTROL) + 124, "B") == 1
            assert playing(g) == VAMPIRE_KILLER
        print("PASS both co-op clients in Garden")


if __name__ == "__main__":
    check_queue()
    route(False)
    route(True)
    party()
