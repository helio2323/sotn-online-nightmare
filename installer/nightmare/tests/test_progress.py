"""Progress counter, diagnostics and partial writes without disc data."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "launcher"))
import nightmare_setup
from nightmare_progress import Progress
import ultimate


class ProgressTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        folder = patch.dict(os.environ, COOP_DATA=tmp.name, COOP_INSTALL_ROOT="")
        folder.start()
        self.addCleanup(folder.stop)

    def test_stage_reset_and_unknown_totals(self):
        seen = []
        with Progress(lambda done, total, text: seen.append((done, text))) as report:
            report(70, 100, "Checking the patched disc")
            report(0, 0, "Converting the Saturn stage sounds")
            report(0, 0, "Converting the Saturn music")
            report(11, 11, "Converting the Saturn music")
            report(0, 0, "Converting the PSP fairy song")
            report(10, 100, "unknown stage")
            report(1, 1, "save")
            self.assertNotIn(100, [n for n, label in seen])
            report.finish("ready")
        self.assertEqual([n for n, _ in seen], sorted(n for n, _ in seen))
        self.assertEqual(seen[-1][0], 100)
        self.assertIn("Músicas do Saturn", (self.d / "nightmare-setup.log").read_text(encoding="utf8"))
        self.assertIn("100 ", (self.d / "nightmare-progress.txt").read_text(encoding="utf8"))

    def test_builder_interrupted_mid_write(self):
        log = self.d / "builder.log"
        log.write_bytes(b'{"step":"x","done":70,"of":100}\n{"step":"\xc3')
        self.assertEqual(ultimate._report(log, None)["done"], 70)
        log.write_text('{"step":')
        self.assertEqual(ultimate._report(log, None), {})

    def test_failure_never_reports_ready(self):
        with patch.object(nightmare_setup, "prepare", side_effect=OSError(28, "no space")), self.assertLogs():
            self.assertEqual(nightmare_setup.run(), "space")
        data = (self.d / "nightmare-setup.log").read_text(encoding="utf8")
        self.assertIn("errno=28", data)
        self.assertIn("resultado=space", data)
        self.assertNotIn("100%", data)


if __name__ == "__main__":
    unittest.main()
