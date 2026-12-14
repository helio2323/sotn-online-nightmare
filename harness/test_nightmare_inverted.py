"""Arrival checks against the player's own Ultimate disc, separate UDP cores."""
import sys
from pathlib import Path

from test_nightmare_campaign import CMD_ARRIVE, Session, OnlineSession, baseline, setup, ultimate_disc
from nightmare_inverted import SWAPS, STRIKE
from nightmare_visitors import MARK
from nightmare_art import BANKS, API_BANKS

# Approach from the side. Dropping onto a monster can push a player
# straight through a door, particularly in the Colosseum and the Library.
APPROACH = {
    (38, 3): (300, 111), (32, 10): (330, 110), (34, 0): (378, 610),
    (34, 6): (343, 130), (42, 8): (454, 110), (35, 18): (603, 100),
    (32, 0): (1070, 643), (38, 2): (746, 100), (38, 5): (407, 100),
    (33, 9): (84, 140),
}


def run(n, out):
    disc = ultimate_disc()
    base = baseline(disc)
    with (Session(disc, ("entrance",)*n) if n > 1 else
          OnlineSession(disc, "entrance", bind_host="127.0.0.1", in_process=True)) as s:
        games = s.games if n > 1 else [s.local]
        setup(games)
        s.step(65)
        seeds = [g.save_state() for g in games]
        for (stage, room), (slot, kind, _, x, y, modes, _) in SWAPS.items():
            number = modes[n-1]
            if not number:
                continue
            px, py = APPROACH.get((stage, room), (max(48, x-86), max(32, y-28)))
            for g, seed in zip(games, seeds):
                g.load_state(seed)
                g.mailbox("command", CMD_ARRIVE, stage, room*8, px, py)
            s.step(260 if stage == 32 else 228)
            hp, atk = base[number]
            # All replacements here are ordinary enemies, even Lesser Demon.
            expected = stage, room*8, kind, number, hp*n, (atk*(n+1)+1)//2
            for g in games:
                m = g.mailbox("self_presence")
                a = g.entity(slot)
                actual = (m.stage, m.room_id, g.read(a+38, "<H"), g.read(a+124, "<H"),
                          g.read(a+62, "<h"), g.read(a+64, "<h"))
                g.screenshot().save(out/f"reverse-{stage}-{room}-{n}-{g.name}.png")
                assert actual == expected, (g.name, expected, actual)
                assert g.read(a+120) == MARK and g.read(g.entity(STRIKE)+120) == MARK
                assert g.read(API_BANKS) == BANKS
                assert abs(g.read(a+2, "<h")+m.scroll_x-x) < 152, (stage, room, x)
            print("PASS", stage, room, n, number, flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for size in (1, 2, 3):
        run(size, folder)
