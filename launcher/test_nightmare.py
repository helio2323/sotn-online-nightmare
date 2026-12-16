"""Nightmare menu smoke tests. No personal saves or discs needed."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import app
import library
import paths
import test_ui
from ui.screens.nightmare import book, GRIDS, scene_picture, atlas, default_id, saved_version, sprite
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

        mode["mode"] = "story"
        flags = rules.clean({"edition": "nightmare"})
        assert not flags["skip_prologue"]
        assert ("prologue", "") not in table(flags, False, None, False, True)
        assert ("prologue", "") not in table(flags, True, {"mode": "rush"}, False, True)
        assert ("prologue", "") not in table(flags, True, mode, True, True)
        assert ("prologue", "") not in table(rules.clean({}), True, mode, False, True)
        inputs = [[], *(["down"] for _ in range(4)), ["right"], *(["up"] for _ in range(4)), ["ok"]]
        m = Menus(test_ui.Inputs(inputs), theme, None)
        sent = {}
        assert castle_settings(m, "New", flags, sent.update, start=True, mode=mode, ultimate=True) == "start"
        assert rules.clean(sent)["skip_prologue"]
        assert not rules.clean(dict(sent, edition="normal")).get("skip_prologue")
        assert rules.encode(sent) == rules.encode(dict(sent, skip_prologue=False))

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
        # New Ultimate story castles opt into relic routing once, never on resume.
        for edition in ("nightmare", "normal"):
            def choose(name, flags, mode):
                assert flags["edition"] == "nightmare"
                flags["edition"] = edition
                return "start"

            with (patch.object(launcher, "ask_text", return_value="Review"),
                  patch.object(launcher, "new_castle_settings", side_effect=choose)):
                castle, fresh = launcher.new_castle()
            assert fresh and castle.info["rules"]["edition"] == edition
            assert ("journey" in castle.meta()) == (edition == "nightmare")
        old = test_ui.Castle("Original")
        old.info["disc"] = None
        assert saved_version(old) == "Co-op básico"
        # Switching to an old save may load the basic disc. The preference survives.
        assert launcher.use_disc(None)
        assert default_id(paths.load_settings()) == version["id"]
        frames = [[], ["down"], ["ok"], ["up"], ["ok"], ["right"], ["ok"], ["back"]]
        atlas(Menus(test_ui.Inputs(frames), theme, None))
        cells = set()
        for i, (x, y, w, h) in enumerate((r["x"], r["y"], r["w"], r["h"]) for r in book.GARDEN):
            assert scene_picture(i + 1, False).get_height() <= 170
            for a in range(x, x + w):
                for b in range(y, y + h):
                    assert (a, b) not in cells
                    cells.add((a, b))
        assert len(cells) == 31
        visited, queue = set(), [1]
        while queue:
            current = queue.pop()
            if current in visited:
                continue
            visited.add(current)
            for _, _, dest in book.GARDEN[current - 1]["doors"]:
                if isinstance(dest, int):
                    queue.append(dest)
        assert visited == set(range(1, 13))
        assert len(book.AREAS) == len(GRIDS) == 5
        for reverse in (False, True):
            for area, grid in enumerate(GRIDS):
                assert len(grid) == len(set(grid)) == (8 if area else 12)
                first = book.AREAS[area][1]
                for k in range(first, first + len(grid)):
                    pic = scene_picture(k, reverse)
                    assert 0 < pic.get_height() <= 170 and pic.get_width() <= 462
                for kind in book.KINDS[bool(area)]:
                    pic = sprite(area, kind)
                    assert 0 < pygame.mask.from_surface(pic).count() < pic.get_width() * pic.get_height()
        actions = [[], ["page_next"]] + [["ok"], ["down"], ["ok"], ["ok"], ["right"]] * 5
        atlas(Menus(test_ui.Inputs(actions + [["back"]]), theme, None))


def test_pending_ultimate():
    """Opening the launcher finishes a pending install without a menu or extra confirmation."""
    import nightmare_setup
    with TemporaryDirectory() as d, patch.dict(os.environ, {"COOP_INSTALL_ROOT": d}):
        (Path(d) / "nightmare-install.json").write_text("{}")
        data = paths.data_dir()
        (data / nightmare_setup.STATUS).write_text("missing PSP")
        paths.save_settings({"game_disc": None, "nightmare_default": None})
        player = app.Launcher.__new__(app.Launcher)
        player.settings = paths.load_settings()
        player.menus = None
        player.ui = Mock()
        player.ui.wait_for.side_effect = lambda title, text, task: task(lambda *_: None)
        player.ui.menu.side_effect = AssertionError("manual preset selection")
        player.prepare_art = Mock()
        player.copy_disc_in = Mock()
        player.update_disc = Mock()
        player.move_old_data = Mock()

        def create(settings, found, progress):
            game = library.add(settings, [library.ultimate_mod()])
            cue = data / "game.cue"
            cue.touch()
            game["built"] = {"cue": str(cue), "patch": 1, "crc": 1}
            settings.update(game_disc=game["id"], nightmare_default=game["id"])
            paths.save_settings(settings)

        with (patch.object(nightmare_setup, "collect", return_value=dict.fromkeys(nightmare_setup.DISCS)),
              patch.object(nightmare_setup, "build", side_effect=create) as build,
              patch("ultimate.patch_crc", return_value=1),
              patch("nightmare_setup.shutil.disk_usage", return_value=Mock(free=5_000_000_000))):
            player.wizard()
            assert player.ultimate_game() and default_id(player.settings) == player.settings["game_disc"]
            player.wizard()
            build.assert_called_once()
            player.ui.message.assert_not_called()
            assert not nightmare_setup.pending()


def test_opening():
    from gameview import Opening, KEYS
    assert KEYS[0][pygame.K_RETURN] == "start"
    g = Mock()
    opening = Opening(1)
    # Enter held from the lobby is not a new request. A fresh tap during boot is.
    opening.buttons([g], ["start"], True)
    assert not opening.fast
    opening.buttons([g], [""], True)
    opening.buttons([g], ["start"], True)
    assert opening.fast
    g.read.side_effect = lambda symbol: 8 if symbol == "g_GameState" else 17
    assert opening.buttons([g], ["right+start"], False) == ["right"]
    assert not opening.fast and "nome" in opening.hint
    assert opening.buttons([g], ["cross"], False) == ["cross"]
    assert opening.buttons([g], ["start"], False) == ["start"]
    g.read.side_effect = None
    g.read.return_value = 5
    assert opening.buttons([g], [""], False) == ["start"]
    assert opening.fast
    assert opening.buttons([g], [""], False) == ["start"]
    assert opening.buttons([g], ["start"], False) == [""]
    g.read.return_value = 4
    assert opening.buttons([g], ["start"], False) == [""]
    g.read.return_value = 2
    assert opening.buttons([g], ["right+start"], False) == ["right"]
    assert not opening.fast and not opening.done
    assert opening.buttons([g], ["right"], False) == ["right"]
    assert opening.done

    # A manual name confirmation alone should still let the player watch the movie.
    opening = Opening(1)
    opening.buttons([g], [""], True)
    g.read.return_value = 8
    opening.buttons([g], ["start"], False)
    g.read.return_value = 5
    assert opening.buttons([g], ["start"], False) == [""]
    assert not opening.fast
    for _ in range(60):
        assert opening.buttons([g], [""], False) == [""]
    opening.buttons([g], ["start"], False)
    assert opening.fast

    # On a split screen, never inject a movie tap into the other game's menus or play.
    other = Mock()
    other.read.return_value = 8
    opening = Opening(2)
    opening.buttons([g, other], ["", ""], True)
    assert opening.buttons([g, other], ["start", "cross"], False) == ["start", "cross"]
    assert not opening.fast
    other.read.return_value = 5
    assert opening.buttons([g, other], ["", ""], False) == ["start", "start"]
    assert opening.fast
    g.read.return_value = 2
    assert opening.buttons([g, other], ["left", ""], False) == ["left", "start"]
    assert not opening.fast
    other.read.return_value = 2
    assert opening.buttons([g, other], ["start", "right"], False) == ["start", "right"]
    assert opening.done


def test_skip_prologue():
    from gameview import Opening, STAGE_ST0

    for record in (0, 153):
        data = {"g_GameState": 5, "g_GameStep": 3, "g_StageId": STAGE_ST0, "g_GameEngineStep": 0,
                "g_Settings": record, "g_Player": 1, "g_Tilemap": 38}
        g = Mock()
        g.read.side_effect = lambda k, *args: data[k]
        g.write.side_effect = lambda k, value, *args: data.update({k: value})
        opening = Opening(1, skip_prologue=True)
        opening.buttons([g], [""], True)
        assert opening.fast
        opening.buttons([g], [""], False)
        data["g_GameState"] = 2
        opening.buttons([g], ["left"], False)
        g.write.assert_not_called()  # Engine_Init
        data["g_GameEngineStep"] = 1
        assert opening.buttons([g], ["left"], False) == [""]
        assert data["g_GameState"] == 7 and data["g_GameStep"] == 0
        assert data["g_Settings"] == (record or 301)
        data["g_GameStep"] = 6
        opening.buttons([g], [""], False)
        assert data["g_GameStep"] == 16
        data.update(g_GameState=2, g_StageId=65)
        assert opening.buttons([g], ["right"], False) == [""]
        data["g_Player"] = 0
        assert opening.buttons([g], ["right"], False) == ["right"]
        assert opening.done and not opening.fast
        # Starting outside ST0 (a different preset) must never jump to the prologue end.
        g.write.reset_mock()
        opening = Opening(1, skip_prologue=True)
        assert opening.buttons([g], ["left"], False) == ["left"]
        assert opening.done
        g.write.assert_not_called()


def test_guest_rejoin():
    """Drive the view's online poll against a real mailbox backed by fake RAM."""
    import struct
    from dataclasses import replace
    from gameview import GameView, STAGE_ST0
    from link.jointsave import JointSave, PARTNER_GONE_FRAMES
    from link.mailbox import (BOSS, BUSY, CMD, CMD_ARRIVE, CMD_DONE, CMD_SAVE_NOW, CUTSCENE, DEAD,
                              FLIP_LOADING, FLIP_TELEPORT_IN, IN_PLAY, Mailbox, PAUSED, Presence)

    ram = bytearray(0x23000)
    adapter = Mock()
    adapter.read_bytes.side_effect = lambda addr, n: bytes(ram[addr:addr+n])
    adapter.write_bytes.side_effect = lambda addr, data: ram.__setitem__(slice(addr, addr+len(data)), data)
    mailbox = Mailbox(adapter, 0)
    guest = Presence(flags=IN_PLAY, stage=7, room_id=16, room_frames=90, x=110, y=170)
    host = Presence(flags=IN_PLAY, stage=43, room_id=16, room_frames=180,
                    x=800, y=590, ground_x=760, ground_y=643)
    game = Mock(spec=["host", "mailbox", "read"])
    game.host.return_value = {"partner_hello": {"fresh": True}}
    demo = 0
    game.read.side_effect = lambda addr, *args: demo if addr == "g_Player" else struct.unpack_from("<I", ram, addr)[0]
    joint = JointSave([mailbox], None, rank=1)
    session = Mock(games=[game], joint=joint, solo=False, room_on=False)
    clock = Mock()
    clock.get_fps.return_value = 60

    def view(rejoin=True, joiner=True, edition="nightmare"):
        with patch("pygame.font.SysFont"):
            return GameView(session, Mock(), None, None, rules={"edition": edition}, joiner=joiner, rejoin=rejoin)

    def poll(v, me=guest, other=host, age=0):
        presence = {"self_presence": me, "partner_presence": other, "partner_age": age}
        game.mailbox.side_effect = lambda name, *a: presence[name] if name in presence else getattr(mailbox, name)(*a)
        with patch("module.symbols", return_value={"g_CoopLink": 0}):
            v.status_line(clock)

    poll(view(joiner=False))
    poll(view(edition="normal"))
    ordinary = view(rejoin=False)
    poll(ordinary, age=65535)  # initial handshake
    poll(ordinary)
    poll(ordinary, age=100)
    poll(ordinary)
    returning = view()
    poll(returning, age=31)
    for changes in ([{"flags": IN_PLAY | flag} for flag in (BUSY, PAUSED, DEAD, CUTSCENE, BOSS)]
                    + [{"flags": 0}, {"stage": STAGE_ST0}, {"flip_x": FLIP_LOADING},
                       {"flip_x": FLIP_TELEPORT_IN}, {"room_frames": 1}]):
        poll(returning, me=replace(guest, **changes))
        poll(returning, other=replace(host, **changes))
    for changes in ({"room_id": 7}, {"stage": 0xFFFF}, {"ground_y": -1}):
        poll(returning, other=replace(host, **changes))
    demo = 1
    poll(returning)
    demo = 0
    joint._arrive = [[mailbox, 1, (7, 16, 110, 170)]]
    poll(returning)
    joint._arrive = []
    adapter.write_bytes.assert_not_called()
    seq = mailbox.command(CMD_SAVE_NOW)
    poll(returning)
    poll(returning, me=replace(host, x=host.ground_x, y=host.ground_y))
    assert adapter.write_bytes.call_count == 1  # a pending save keeps its slot
    struct.pack_into("<I", ram, CMD_DONE, seq)
    adapter.write_bytes.reset_mock()

    # The host moved while loading. Only the arrival command may be written, once.
    latest = replace(host, room_id=24, ground_x=716)
    poll(returning, other=latest)
    struct.pack_into("<I", ram, CMD_DONE, seq + 1)
    poll(returning)
    adapter.write_bytes.assert_called_once_with(CMD, struct.pack("<IHHHhhH", seq + 1, CMD_ARRIVE, 43, 24, 716, 643, 0))

    # Already landed via the module or joint save. Walking apart later must not pull us back.
    landed = view()
    poll(landed, me=replace(host, x=host.ground_x, y=host.ground_y))
    poll(landed)
    assert adapter.write_bytes.call_count == 1
    # A real drop with the view still running, even in a long room on the same stage.
    poll(ordinary, age=PARTNER_GONE_FRAMES + 1)
    poll(ordinary, me=replace(guest, stage=host.stage))
    assert adapter.write_bytes.call_count == 2
    assert struct.unpack_from("<IHHHhhH", ram, CMD) == (seq + 2, CMD_ARRIVE, 43, 16, 760, 643, 0)


def test_continue():
    import archive
    from link.jointsave import write_session, SAVE_DATA_SIZE
    with TemporaryDirectory() as d, patch.dict(os.environ, {"COOP_DATA": d}), \
            patch.object(library, "ready", return_value=True):
        launcher = app.Launcher.__new__(app.Launcher)
        launcher.settings = {"game_disc": "new", "game_discs": [
            {"id": "new", "mods": [{"kind": "ultimate", "version": "1.5"}]}]}
        launcher.ui = Mock()
        launcher.coop_patch_crc = lambda: 0
        castle = archive.Castle.new(name="Legacy")
        castle.info.update(disc="old", mod="SOTN Ultimate v1.5", journey=1, eclipse=1 << 40)
        castle.set_rules({"edition": "nightmare"})
        assert launcher.castle_on_disc(castle, False)
        migrated = archive.Castle(castle.dir)
        assert migrated.info["disc"] == "new" and migrated.info["eclipse"] == 1 << 40
        assert migrated.info["journey"] == 1 and migrated.info["rules"]["edition"] == "nightmare"
        assert launcher.continue_castle(Mock(), migrated, False) and launcher.new_castle_start
        launcher.ui.confirm.assert_not_called()
        for ids in (None, ["me", "guest"]):
            write_session(castle.joint_save, [bytes(SAVE_DATA_SIZE)] * 2, ids)
            before = castle.joint_save.read_bytes()
            with patch.object(launcher, "boot_to_title", return_value=True), patch.object(launcher, "apply_players"):
                assert launcher.castle_on_disc(migrated, False)
                s = Mock(games=[Mock()])
                assert launcher.continue_castle(s, migrated, False) and not launcher.new_castle_start
                s.joint.resume.assert_called_once()
            assert castle.joint_save.read_bytes() == before
        castle.joint_save.write_bytes(before[:-1])
        assert not launcher.castle_on_disc(migrated, False)
        assert castle.joint_save.read_bytes() == before[:-1]
        launcher.ui.message.assert_called_once()
        migrated.info.update(disc="older", mod="SOTN Ultimate v1.4")
        launcher.ui.confirm.return_value = False
        assert not launcher.castle_on_disc(migrated, False) and migrated.info["disc"] == "older"
        launcher.ui.confirm.assert_called_once()
        print("PASS legacy preset rebinding, new castle, v1/v2 saves and original file protection")


if __name__ == "__main__":
    test_continue()
    test_skip_prologue()
    test_guest_rejoin()
    test_opening()
    test_pending_ultimate()
    test_menu()
    print("Nightmare menu and atlas OK")
