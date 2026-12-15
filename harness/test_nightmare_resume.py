"""Continue before the first coffin, then make an ordinary joint save with a guest."""
import os
import tempfile
from pathlib import Path

from test_nightmare_garden import OnlineSession, setup, ultimate_disc
from archive import Castle
from link.connect import FileRelay
from link.jointsave import read_session
from link.mailbox import IN_PLAY, BUSY
from link.rendezvous import make_room_code
from nightmare_resume import recover, check_save


def test_history(folder):
    castle = Castle(folder / "original")
    with OnlineSession(ultimate_disc(), "entrance", bind_host="127.0.0.1") as s:
        setup(s.games, journey=True)
        s.step(120)
        game = s.local
        p = game.mailbox("self_presence")
        assert p.flags & IN_PLAY
        castle.savestate("Quit", [game])
        game.write("g_GameState", 8, "I")  # a later exit at the file menu
        castle.savestate("Quit", [game])
    (castle.states / "99991231-000000 Quit A.state.zst").write_bytes(b"ZLIBbroken")
    pairs = castle.savestate_pairs()
    originals = [file.read_bytes() for _, file, _ in pairs]
    slots, start = recover(ultimate_disc(), pairs, True, lambda *_: None)
    assert len(slots) == 1 and start[:2] == (p.stage, p.room_id)
    assert originals == [file.read_bytes() for _, file, _ in pairs] and not castle.joint_save.exists()
    print("PASS recovered before first save, preserved history")
    return castle, slots, start


def test_online(folder, castle, slots, start):
    guest = Castle(folder / "guest")
    with OnlineSession(ultimate_disc(), rank=0, session_file=castle.joint_save, bind_host="127.0.0.1") as a, \
         OnlineSession(ultimate_disc(), rank=1, session_file=guest.joint_save, bind_host="127.0.0.1") as b:
        opts = dict(relay=FileRelay(str(folder / "relay")), stun_servers=(), resolve=False)
        room = make_room_code()
        a.start_room(room, True, pid="host", **opts)
        b.start_room(room, False, pid="guest", **opts)
        for s in (a, b):
            setup(s.games, journey=True)
        games = [a.local, b.local]

        def step(n):
            for _ in range(n):
                a.step()
                b.step()

        for _ in range(140):
            step(50)
            if all(g.read("g_GameState") == 1 and g.mailbox("partner_age") < 10 for g in games):
                break
        assert all(g.mailbox("partner_age") < 10 for g in games)
        a.joint.checkpoint, a.joint.start = slots, start
        a.joint.resume()
        step(900)
        for g in games:
            p = g.mailbox("self_presence")
            assert p.flags & IN_PLAY and not p.flags & BUSY and (p.stage, p.room_id) == start[:2], p
            assert g.status_shift() == 20 and 0 < g.snapshot()["hp"] < 5000
        assert not castle.joint_save.exists() and not guest.joint_save.exists()
        print("PASS room host and guest resumed after cold boot")
        a.joint.request()
        for _ in range(90):
            step(10)
            if a.joint.saves and b.joint.saves:
                break
        assert a.joint.saves and b.joint.saves and a.joint.checkpoint is None and a.joint.start is None
        for c in (castle, guest):
            check_save(c.joint_save)
            assert len(read_session(c.joint_save)) == 2
        print("PASS first joint save replaced temporary checkpoint for both players")


if __name__ == "__main__":
    os.environ["COOP_NO_PORTMAP"] = "1"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "relay").mkdir()
        test_online(folder, *test_history(folder))
