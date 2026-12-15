"""Check a newly installed Nightmare story in the bundled runtime, without a saved game."""
import os
from pathlib import Path
from unittest.mock import Mock

os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
                  COOP_BIOS=str(Path.cwd() / "app/bios/openbios-fast.bin"))

import app
import gameview
import library
import nightmare_setup
import paths
import pygame
from display import Display
from session import Session
from ui.screens.nightmare import default_id


def check():
    root = Path.cwd() / "data"
    assert paths.data_dir() == root and (root / "nightmare-setup.txt").read_text().strip() == "ready"
    settings = paths.load_settings()
    game = library.current(settings)
    assert nightmare_setup.verified(game)
    assert default_id(settings) == settings["nightmare_default"] == game["id"]
    assert all(Path(settings[k]).is_file() and Path(settings[k]).is_relative_to(root)
               for k in ("disc_source", "saturn_disc", "dxc_iso", "disc"))
    print("PASS Ultimate 1.5 SHA-256 and alternate Co-op disc", flush=True)
    launcher = app.Launcher.__new__(app.Launcher)
    launcher.settings = settings
    launcher.menus = True
    launcher.ask_text = lambda *args, **kwargs: "Teste R12"

    def choose(name, flags, mode):
        assert flags["edition"] == "nightmare" and mode["preset"] == game["id"]
        return "start"

    launcher.new_castle_settings = choose
    castle, fresh = launcher.new_castle()
    assert fresh and castle.meta()["journey"] == 1 and castle.info["rules"]["edition"] == "nightmare"
    print("PASS new Nightmare story, five key gates", flush=True)
    from pygame._sdl2 import INIT_AUDIO, init_subsystem
    pygame.display.init()
    pygame.font.init()
    init_subsystem(INIT_AUDIO)
    display = Display({})
    audio = gameview.Audio()
    pads = Mock()
    pads.missing = lambda i: False
    positions = {}

    def pad(i, keys):
        g = session.games[i]
        if (g.read("g_GameState") == 2 and g.read("g_StageId") == 65 and
                g.read("g_GameEngineStep") == 1 and g.snapshot()["room"] == (2, 38)
                and not g.read("g_Player", "H", 0x32c)):
            positions.setdefault(i, (view.frame, g.snapshot()["world_x"]))
            if len(positions) == 2:
                view.frames = min(view.frames, view.frame + 125)
            return "right"
        return ""

    pads.mask = pad
    gameview.Pacer.wait = lambda *args: None
    with Session(Path(game["built"]["cue"]), starts=(None, None), audio=True) as session:
        view = gameview.GameView(session, display, pads, audio, frames=8400,
                                 rules={"edition": "nightmare", "skip_prologue": True},
                                 script=app.NEW_GAME_INPUTS)
        view.run()
        print("Entrance", positions, "frames", view.frame, flush=True)
        assert len(positions) == 2
        for i, g in enumerate(session.games):
            assert g.snapshot()["world_x"] > positions[i][1] + 45
            assert g.read("g_Settings", "i", 0x30) == 301 and g.snapshot()["stage"] == 65
        print("PASS both players moved after skipping prologue", flush=True)


if __name__ == "__main__":
    check()
