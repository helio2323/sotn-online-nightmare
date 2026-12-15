import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from online.build import build, DRIVE, render


class OnlineSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder / "out"
        self.base = "https://example.org/release/v1"
        lines = []
        for name in ("macos.zip", "linux.zip", "windows-setup.exe"):
            package = self.folder / ("SOTN-Nightmare-1.0-" + name)
            raw = name.encode()
            package.write_bytes(raw)
            lines.append(f"{hashlib.sha256(raw).hexdigest()}  {package.name}")
        (self.folder / "SHA256SUMS.txt").write_text("\n".join(lines))

    def test_windows_drive_links_and_slot_order(self):
        src = render("windows.c", {})
        self.assertNotIn("@DRIVE_DISCS@", src)
        self.assertNotIn("@WINDOWS_DISCS@", src)
        self.assertNotIn("@WINDOWS_THEME@", src)
        self.assertEqual(list(DRIVE), ["PS1", "Saturn", "PSP"])
        self.assertEqual(len({url for _, url in DRIVE.values()}), 3)
        for slot, (_, url) in DRIVE.items():
            self.assertIn('L"' + url + '"', src)
            self.assertIn('L"NIGHTMARE_INPUT_' + slot.upper() + '"', src)

    def test_refuse_http(self):
        with self.assertRaises(ValueError):
            build(self.folder, "http://example.org/download", self.output, True)

    def test_refuse_corrupt_source(self):
        (self.folder / "SOTN-Nightmare-1.0-macos.zip").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "SHA256"):
            build(self.folder, self.base, self.output, True)
        self.assertFalse((self.output / "download-mac.sh").exists())

    @unittest.skipIf(sys.platform == "win32", "Unix shell templates")
    def test_unix_payloads_are_pinned(self):
        build(self.folder, self.base, self.output, True)
        for name, package in (("download-mac.sh", "macos.zip"), ("Nightmare-Linux.sh", "linux.zip")):
            script = (self.output / name).read_text()
            self.assertIn(self.base + "/SOTN-Nightmare-1.0-" + package, script)
            self.assertIn(hashlib.sha256(package.encode()).hexdigest(), script)
            self.assertIn("--proto '=https'", script)
            self.assertNotIn("@INSTALL@", script)
            self.assertLess(script.index('REAL" = "$ESPERADO'), script.index('unzip -q'))


class MacSigning(unittest.TestCase):
    def test_no_adhoc_notarization(self):
        from online.mac_bundle import build_mac
        from unittest.mock import patch
        with patch.dict("os.environ", {"NIGHTMARE_NOTARY_PROFILE": "test"}, clear=True):
            with self.assertRaisesRegex(ValueError, "Developer ID Application"):
                build_mac(None, None, None, None)

    def test_apple_rejection_stops_before_stapling(self):
        from online.mac_bundle import notarize
        from unittest.mock import patch
        with patch("online.mac_bundle.subprocess.run") as run:
            run.return_value.stdout = '{"status":"Invalid","id":"rejected-test"}'
            with self.assertRaisesRegex(RuntimeError, "rejected-test"):
                notarize(Path("Test.app"), "test", Path("."))
            self.assertEqual(run.call_count, 2)

    def test_accepted_requires_ticket_and_gatekeeper(self):
        from online.mac_bundle import notarize
        from unittest.mock import patch
        with patch("online.mac_bundle.subprocess.run") as run:
            run.return_value.stdout = '{"status":"Accepted","id":"test"}'
            notarize(Path("Test.app"), "test", Path("."))
            commands = [c.args[0] for c in run.call_args_list]
            self.assertEqual([cmd[2] for cmd in commands if cmd[0] == "xcrun"], ["submit", "staple", "validate"])
            self.assertEqual(commands[-1][:2], ["spctl", "--assess"])
            self.assertTrue(all(c.kwargs["check"] for c in run.call_args_list))
