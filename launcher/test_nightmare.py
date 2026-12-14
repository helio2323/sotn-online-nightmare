"""Nightmare menu smoke tests. No personal saves or discs needed."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import app
import library
import paths
import test_ui
from ui.screens.nightmare import AREAS, atlas, default_id, saved_version, sprite
from ui.theme import Theme
from ui.widgets import Menus


def test_menu():
    pygame.init()
    with (
        TemporaryDirectory() as d,
        patch.dict(os.environ, {"COOP_DATA": d}),
        patch.object(library, "ready", return_value=True),
    ):
        with patch.object(app.sys, "platform", "darwin"), patch("subprocess.run") as picker:
            picker.return_value.stdout = "/tmp/Minha versão.cue\n"
            assert app.pick_file("Imagem", []) == Path("/tmp/Minha versão.cue")
            picker.return_value.stdout = "\n"
            assert app.pick_file("Imagem", []) is None
        test_ui.made_up_art(d)
        launcher = app.Launcher.__new__(app.Launcher)
        launcher.settings = {}
        version = library.add(launcher.settings, [library.ultimate_mod()])
        theme = Theme(Path(d))

        import rules
        from ui.screens.castle_settings import castle_settings, table
        for presses, edition in (([], "nightmare"), (["right"], "normal"), (["left", "right"], "nightmare")):
            mode = {"preset": version["id"], "presets": [(version["id"], "Ultimate")]}
            frames = [[], ["down"], ["down"]] + [[k] for k in presses] + [["up"], ["up"], ["ok"]]
            settings = rules.clean({"edition": "nightmare", "max_players": 3})
            m = Menus(test_ui.Inputs(frames), theme, None)
            assert castle_settings(m, "New", settings, settings.update, start=True, mode=mode, ultimate=True) == "start"
            assert settings["edition"] == edition
            assert (("difficulty", "") in table(settings, True, mode, False, True)) == (edition == "normal")
        assert ("edition", "") not in table(rules.clean({}), True, None, False, False)

        def use(*frames):
            launcher.menus = Menus(test_ui.Inputs(frames), theme, None)
            launcher.mods_screen()

        assert default_id(launcher.settings) == version["id"]
        use([], ["down"], ["back"])
        assert "nightmare_default" not in launcher.settings
        use([], ["ok"], ["back"], ["back"])
        assert "nightmare_default" not in launcher.settings
        use([], ["ok"], ["ok"], ["back"])
        assert default_id(paths.load_settings()) is None
        use([], [("mouse", 48, 146, True)], ["ok"], ["back"])
        assert default_id(paths.load_settings()) == version["id"]
        assert paths.load_settings()["game_disc"] == version["id"]
        old = test_ui.Castle("Original")
        old.info["disc"] = None
        assert saved_version(old) == "Co-op básico"
        # Switching to an old save may load the basic disc. The preference survives.
        assert launcher.use_disc(None)
        assert default_id(paths.load_settings()) == version["id"]
        frames = [[], ["down"], ["ok"], ["up"], ["ok"], ["right"], ["ok"], ["back"]]
        atlas(Menus(test_ui.Inputs(frames), theme, None))
        for area, data in enumerate(AREAS):
            assert len(data[8]) == len(data[9]) == 12
            for i in range(4):
                pic = sprite(area, i)
                assert pic.get_height() == data[6][i]
                assert 0 < pygame.mask.from_surface(pic).count() < pic.get_width() * pic.get_height()


if __name__ == "__main__":
    test_menu()
    print("Nightmare menu and atlas OK")
