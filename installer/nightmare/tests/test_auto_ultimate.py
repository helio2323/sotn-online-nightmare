"""Exercise local disc import with tiny synthetic fixtures and no network."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / d) for d in ("launcher", "patcher", "harness", ".")]
import library
import nightmare_setup as setup
import paths


class AutoUltimate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "nightmare-install.json").write_text("{}")
        self.downloads = self.root / "Downloads"
        self.downloads.mkdir()
        self.inputs = {"PS1": b"one", "Saturn": b"four", "PSP": b"three"}
        spec = {k: (k + (".iso" if k == "PSP" else ".bin"), len(v), hashlib.sha256(v).hexdigest())
                for k, v in self.inputs.items()}
        for p in (patch.dict(os.environ, COOP_INSTALL_ROOT=str(self.root), NIGHTMARE_OFFLINE="1"),
                  patch.object(Path, "home", return_value=self.root),
                  patch.object(setup, "DISCS", spec)):
            p.start()
            self.addCleanup(p.stop)

    def test_exact_data_only(self):
        with zipfile.ZipFile(self.downloads / "Castlevania.zip", "w") as z:
            z.writestr("../../outside.bin", self.inputs["PS1"])
            z.writestr("another.bin", b"junk")
            z.writestr("audio.wav", b"four")
        (self.downloads / "Dracula.zip").write_bytes(b"broken")
        (self.downloads / "psp.iso").write_bytes(b"three")
        (self.downloads / "random.bin").write_bytes(b"two")
        with patch.object(setup, "build") as build:
            self.assertEqual(setup.run(), "missing Saturn")
            build.assert_not_called()
        self.assertFalse((self.root / "outside.bin").exists())
        self.assertFalse((paths.data_dir() / "settings.json").exists())
        self.assertEqual((paths.data_dir() / setup.STATUS).read_text().strip(), "missing Saturn")
        self.assertFalse(list(paths.data_dir().glob(".ultimate-*")))

    def test_retry_with_import_folder_and_unrelated_zip(self):
        with zipfile.ZipFile(self.downloads / "other.zip", "w") as z:
            z.writestr("track.bin", b"one")
        self.assertEqual(setup.run(), "missing PS1 Saturn PSP")
        folder = self.root / "Importar"
        (self.downloads / "other.zip").rename(folder / "custom.zip")
        (folder / "track.bin").write_bytes(b"four")
        (self.downloads / "game.ISO").write_bytes(b"three")
        def inspect(settings, found, progress):
            self.assertEqual({k: f.read_bytes() for k, f in found.items()}, self.inputs)
        with patch.object(setup, "build", side_effect=inspect) as build:
            self.assertEqual(setup.run(), "ready")
            build.assert_called_once()
        self.assertTrue((folder / "custom.zip").is_file())

    def test_install_over_plain_coop_selects_verified_ultimate(self):
        s = {"nightmare_default": None, "game_disc": None, "name": "player"}
        game = library.add(s, [library.ultimate_mod()])
        paths.save_settings(s)
        with patch.object(setup, "verified", return_value=True), patch.object(
                setup, "collect", side_effect=AssertionError):
            self.assertTrue(setup.pending())
            self.assertEqual(setup.run(), "ready")
            self.assertFalse(setup.pending())
        result = paths.load_settings()
        self.assertEqual(result["game_disc"], game["id"])
        self.assertEqual(result["nightmare_default"], game["id"])
        self.assertEqual(result["name"], "player")
        # Once prepared, changing the choice manually does not schedule a reset on launch.
        paths.save_settings(s)
        self.assertFalse(setup.pending())

    def test_update_prepares_instead_of_skipping_plain_preset(self):
        paths.save_settings({"nightmare_default": None, "game_disc": None})
        self.assertEqual(setup.run(), "missing PS1 Saturn PSP")
        self.assertTrue(setup.pending())
        for slot, data in self.inputs.items():
            (self.downloads / setup.DISCS[slot][0]).write_bytes(data)
        with patch.object(setup, "build") as build:
            self.assertEqual(setup.run(), "ready")
            build.assert_called_once()
        self.assertFalse(setup.pending())

    def test_existing_ultimate_needs_matching_data(self):
        s = {}
        game = library.add(s, [library.ultimate_mod()])
        track = self.root / "result.bin"
        track.write_bytes(b"disc")
        game["built"] = {"cue": str(track), "patch": 42}
        s["game_disc"] = game["id"]
        paths.save_settings(s)
        with patch("ultimate.patch_crc", return_value=42), patch.object(
                setup, "TARGET", hashlib.sha256(b"disc").hexdigest()):
            self.assertEqual(setup.prepare(), "ready")
            track.write_bytes(b"oops")
            self.assertEqual(setup.run(), "missing PS1 Saturn PSP")
            self.assertTrue(setup.pending())

    def test_restore_only_missing_disc(self):
        (self.downloads / "ps1.bin").write_bytes(self.inputs["PS1"])
        (self.downloads / "saturn.bin").write_bytes(self.inputs["Saturn"])

        def restore(code, missing, tmp, found, progress):
            self.assertNotIn("NIGHTMARE_RESTORE_KEY", os.environ)
            self.assertEqual(code, "a" * 32)
            self.assertEqual(missing, ["PSP"])
            self.assertEqual(set(found), {"Saturn", "PS1"})
            found["PSP"] = tmp / "PSP.iso"
            found["PSP"].write_bytes(self.inputs["PSP"])

        with patch.dict(os.environ, NIGHTMARE_RESTORE_KEY="A" * 32), \
                patch.object(setup, "restore", side_effect=restore), patch.object(setup, "build") as build, \
                patch.object(setup.shutil, "disk_usage") as usage:
            usage.return_value.free = 6000000000
            self.assertEqual(setup.run(), "ready")
            build.assert_called_once()
            self.assertEqual(set(build.call_args.args[1]), set(self.inputs))

    def test_invalid_key_never_downloads_or_builds(self):
        with patch.dict(os.environ, NIGHTMARE_RESTORE_KEY="not-a-code"), \
                patch.object(setup.subprocess, "Popen") as popen, patch.object(setup, "build") as build, \
                patch.object(setup.shutil, "disk_usage") as usage:
            usage.return_value.free = 6000000000
            self.assertEqual(setup.run(), "key")
            popen.assert_not_called()
            build.assert_not_called()
            self.assertNotIn("not-a-code", (paths.data_dir() / "nightmare-setup.log").read_text())
            self.assertTrue(setup.pending())

    def test_keep_malformed_settings(self):
        f = paths.data_dir() / "settings.json"
        f.write_text("{bad")
        with self.assertRaises(json.JSONDecodeError):
            setup.prepare()
        self.assertEqual(f.read_text(), "{bad")


if __name__ == "__main__":
    unittest.main()
