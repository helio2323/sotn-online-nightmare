"""Exercise the real installer loop with tiny, synthetic HTTP responses."""
import hashlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / d) for d in ("launcher", "patcher", "harness", ".")]
import nightmare_download as download
import nightmare_setup as setup
import paths


class Response(io.BytesIO):
    def __init__(self, request, body, *, total=None, start=None):
        super().__init__(body)
        self.geturl = lambda: request.full_url
        self.status = 200 if start is None else 206
        total = total or len(body)
        self.headers = {"Content-Length": str(total - (start or 0))}
        if start is not None:
            self.headers["Content-Range"] = f"bytes {start}-{total-1}/{total}"


class DownloadTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "nightmare-install.json").write_text("{}")
        self.files = {"PS1.bin": b"123", "Saturn.bin": b"4567", "PSP.iso": b"89101"}
        spec = {Path(k).stem: (k, len(v), hashlib.sha256(v).hexdigest()) for k, v in self.files.items()}
        self.enterContext(patch.object(setup, "DISCS", spec))
        self.enterContext(patch.dict(os.environ, COOP_INSTALL_ROOT=str(self.root),
                                     NIGHTMARE_RESTORE_KEY="", NIGHTMARE_OFFLINE="0"))
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(patch.object(download, "context"))
        self.enterContext(patch.object(download.time, "sleep"))
        self.enterContext(patch.object(download.shutil, "disk_usage")).return_value.free = 6000000000
        self.get = self.enterContext(patch.object(download.urllib.request, "urlopen"))
        self.build = self.enterContext(patch.object(setup, "build"))
        self.build.side_effect = self.inspect
        self.cache = paths.data_dir() / ".nightmare-downloads"

    def inspect(self, settings, found, progress):
        self.assertEqual({f.name: f.read_bytes() for f in found.values()}, self.files)

    def good(self, request, **kwargs):
        filename = request.full_url.removeprefix(download.BASE)
        return Response(request, self.files[filename])

    def test_drive_dropped_files_mixed_with_local_folders(self):
        imports = self.root / "Importar"
        imports.mkdir()
        downloads = self.root / "Downloads"
        downloads.mkdir()
        (imports / "saturn (1).BIN").write_bytes(self.files["Saturn.bin"])
        (downloads / "jogo.bin").write_bytes(self.files["PS1.bin"])
        dropped = self.root / "Em outra pasta.ISO"
        dropped.write_bytes(self.files["PSP.iso"])
        with patch.dict(os.environ, NIGHTMARE_SOURCE="drive", NIGHTMARE_INPUT_PSP=str(dropped)):
            self.assertEqual(setup.run(), "ready")
        self.assertEqual(dropped.read_bytes(), self.files["PSP.iso"])
        self.get.assert_not_called()
        self.build.assert_called_once()

    def test_drive_disappeared_or_modified_after_preview(self):
        inputs = {"NIGHTMARE_INPUT_" + Path(f).stem.upper(): str(self.root / f) for f in self.files}
        for name, body in self.files.items():
            (self.root / name).write_bytes(body)
        (self.root / "PS1.bin").unlink()
        (self.root / "PSP.iso").write_bytes(b"00000")
        with patch.dict(os.environ, NIGHTMARE_SOURCE="drive", **inputs):
            self.assertEqual(setup.run(), "missing PS1 PSP")
        self.get.assert_not_called()
        self.build.assert_not_called()

    def test_clean_and_resume_interrupted_transfer(self):
        def first(request, **kwargs):
            if request.full_url.endswith("Saturn.bin"):
                if not request.get_header("Range"):
                    return Response(request, b"45", total=4)
                raise TimeoutError()
            return self.good(request)

        self.get.side_effect = first
        self.assertEqual(setup.run(), "download Saturn")
        self.assertTrue(setup.pending())
        self.build.assert_not_called()
        self.assertEqual((self.cache / "Saturn.bin.part").read_bytes(), b"45")

        def resume(request, **kwargs):
            self.assertFalse(request.full_url.endswith("PS1.bin"))
            if request.full_url.endswith("Saturn.bin"):
                self.assertEqual(request.get_header("Range"), "bytes=2-")
                return Response(request, b"67", total=4, start=2)
            return self.good(request)

        self.get.side_effect = resume
        steps = []
        self.assertEqual(setup.run(lambda n, *_: steps.append(n)), "ready")
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(steps[-1], 100)
        self.assertFalse(self.cache.exists())
        self.build.assert_called_once()

    def test_skip_valid_local_and_handle_ignored_range(self):
        folder = self.root / "Importar"
        folder.mkdir()
        (folder / "ps.bin").write_bytes(self.files["PS1.bin"])
        self.cache.mkdir()
        (self.cache / "Saturn.bin.part").write_bytes(b"45")
        self.get.side_effect = self.good
        self.assertEqual(setup.run(), "ready")
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(self.get.call_args_list[0].args[0].get_header("Range"), "bytes=2-")

    def test_reject_bad_digest(self):
        self.get.side_effect = lambda req, **kw: Response(req, b"BAD")
        self.assertEqual(setup.run(), "download PS1")
        self.assertEqual(self.get.call_count, 3)
        self.build.assert_not_called()
        self.assertFalse((self.cache / "PS1.bin.part").exists())
        self.assertIn("SHA-256 incompatível", (paths.data_dir() / "nightmare-setup.log").read_text())

    def test_reject_inconsistent_range(self):
        self.cache.mkdir()
        partial = self.cache / "PS1.bin.part"
        partial.write_bytes(b"1")
        self.get.side_effect = lambda req, **kw: Response(req, b"3", total=3, start=2)
        self.assertEqual(setup.run(), "download PS1")
        self.assertEqual(partial.read_bytes(), b"1")
        self.build.assert_not_called()

    def test_rebuild_after_failure_uses_cache(self):
        self.get.side_effect = self.good
        self.build.side_effect = OSError(28, "no space")
        with self.assertLogs():
            self.assertEqual(setup.run(), "space")
        self.build.side_effect = self.inspect
        self.get.reset_mock()
        self.assertEqual(setup.run(), "ready")
        self.get.assert_not_called()

    def automatic(self, drive):
        self.enterContext(patch.dict(os.environ, NIGHTMARE_SOURCE="automatic"))
        return self.enterContext(patch.object(download, "_drive_open", side_effect=drive))

    def from_drive(self, request):
        for slot, (_, link) in download.DRIVE.items():
            if link.split("/d/")[1].split("/")[0] in request.full_url:
                return Response(request, self.files[setup.DISCS[slot][0]])
        self.fail("Unexpected Drive URL")

    def html(self, request, content):
        page = Response(request, content.encode())
        page.headers["Content-Type"] = "text/html; charset=UTF-8"
        return page

    def test_public_drive_large_file_confirmation(self):
        def serve(request):
            self.assertTrue(request.full_url.startswith(download.DRIVE_ENDPOINT + "?"))
            params = urllib.parse.parse_qs(urllib.parse.urlsplit(request.full_url).query)
            if "confirm" in params:
                self.assertEqual(params["uuid"], ["private-confirmation"])
                self.assertNotIn("other", params)
                return self.from_drive(request)
            return self.html(request, f"""
                <form id="download-form" method="get" action="{download.DRIVE_ENDPOINT}">
                PS1.bin Saturn.bin PSP.iso
                <input type="hidden" name="id" value="{params['id'][0]}">
                <input type="hidden" name="export" value="download">
                <input type="hidden" name="confirm" value="t">
                <input type="hidden" name="uuid" value="private-confirmation">
                <input type="hidden" name="other" value="ignore"></form>""")

        drive = self.automatic(serve)
        self.assertEqual(setup.run(), "ready")
        self.assertEqual(drive.call_count, 6)
        self.get.assert_not_called()
        log = (paths.data_dir() / "nightmare-setup.log").read_text()
        self.assertNotIn("private-confirmation", log)
        self.assertEqual(log.count("SHA-256 OK · Google Drive"), 3)

    def test_automatic_resumes_just_interrupted_file_on_vps(self):
        def serve(request):
            expected = self.from_drive(request)
            if expected.getvalue() == b"4567":
                return Response(request, b"45", total=4)
            return expected

        drive = self.automatic(serve)
        self.get.side_effect = lambda req, **kw: Response(req, b"67", total=4, start=2)
        steps = []
        self.assertEqual(setup.run(lambda n, *_: steps.append(n)), "ready")
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(drive.call_count, 3)
        self.get.assert_called_once()
        request = self.get.call_args.args[0]
        self.assertEqual(request.full_url, download.BASE + "Saturn.bin")
        self.assertEqual(request.get_header("Range"), "bytes=2-")
        log = (paths.data_dir() / "nightmare-setup.log").read_text()
        self.assertIn("Saturn Drive → VPS", log)
        self.assertIn("PSP SHA-256 OK · Google Drive", log)

    def test_refuse_untrusted_forms_quota_and_corrupt_media(self):
        def serve(request):
            expected = self.from_drive(request)
            if expected.getvalue() == b"123":
                return self.html(request, '<form action="https://other.invalid" id="download-form">PS1.bin</form>')
            if expected.getvalue() == b"4567":
                raise urllib.error.HTTPError(request.full_url, 429, "quota", {}, None)
            return Response(request, b"WRONG")

        drive = self.automatic(serve)
        self.get.side_effect = self.good
        self.assertEqual(setup.run(), "ready")
        self.assertEqual(drive.call_count, 3)
        self.assertEqual(self.get.call_count, 3)
        log = (paths.data_dir() / "nightmare-setup.log").read_text()
        for reason in ("Drive indisponível", "HTTP 429", "SHA-256 incompatível"):
            self.assertIn(reason, log)

    def test_manual_does_not_fetch_missing_discs(self):
        with patch.dict(os.environ, NIGHTMARE_SOURCE="manual"), patch.object(download, "_drive_open") as drive:
            self.assertEqual(setup.run(), "missing PS1 Saturn PSP")
        drive.assert_not_called()
        self.get.assert_not_called()
        self.build.assert_not_called()

    def test_drive_resume_and_skip_local(self):
        imports = self.root / "Importar"
        imports.mkdir()
        (imports / "game.iso").write_bytes(self.files["PSP.iso"])
        self.cache.mkdir()
        (self.cache / "PS1.bin.part").write_bytes(b"12")

        def serve(request):
            if self.from_drive(request).getvalue() == b"123":
                self.assertEqual(request.get_header("Range"), "bytes=2-")
                return Response(request, b"3", total=3, start=2)
            return self.from_drive(request)

        drive = self.automatic(serve)
        self.assertEqual(setup.run(), "ready")
        self.assertEqual(drive.call_count, 2)
        self.get.assert_not_called()
