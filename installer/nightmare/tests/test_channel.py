"""Offline coverage of in-game Nightmare update policy and data preservation."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "launcher"))
import nightmare_update as feed
from test_nightmare_install import Base, PLAT, ni, retrato

NEW = feed.Release("0.1.16", PLAT, 3, hashlib.sha256(b"abc").hexdigest(), ())


class TestChannel(Base):
    def setUp(self):
        super().setUp()
        self.instalar(self.pacote("0.1.15"))

    def test_signed_manifest(self):
        raw = (Path(__file__).resolve().parents[1] / "online/channel.json").read_bytes()
        envelope = json.loads(raw)
        with mock.patch.object(feed, "verify") as verify:
            result = feed.parse(self.destino, raw)
            verify.assert_called_once_with(self.destino, feed.canonical(envelope["release"]), envelope["signature"])
            self.assertEqual(result.system, PLAT)
            self.assertTrue(result.url.startswith(feed.BASE + result.name + "/"))
            envelope["release"]["version"] = "../traversal"
            with self.assertRaises(ValueError):
                feed.parse(self.destino, json.dumps(envelope))
        with self.assertRaises(ValueError):
            feed.verify(self.destino, b"", "AA==")

    def test_menu_poll_and_manual_override(self):
        with mock.patch.dict(os.environ, NIGHTMARE_OFFLINE="0"), mock.patch.object(feed, "latest", return_value=NEW) as fetch:
            c = feed.Checker(self.destino, {"nightmare_skip": NEW.name}).start()
            with c.busy:
                self.assertIsNone(c.result)
            c.start()
            fetch.assert_called_once()
            self.assertEqual(c.manual(), NEW)
            fetch.side_effect = OSError("offline")
            with self.assertRaises(OSError):
                c.manual()
            self.assertFalse(c.busy.locked())

    def test_offline_and_no_downgrade(self):
        with mock.patch.dict(os.environ, NIGHTMARE_OFFLINE="1"), mock.patch.object(feed, "latest") as fetch:
            c = feed.Checker(self.destino, {}).start()
            fetch.assert_not_called()
            fetch.return_value = feed.Release("0.1.9", PLAT, 1, "", ())
            self.assertIsNone(c.manual())
            with self.assertRaises(OSError):
                feed.prepare(self.destino, fetch.return_value, None)

    def test_menu_confirms_only_first_session_after_upgrade(self):
        settings = {}
        fresh = feed.Checker(self.destino, settings)
        self.assertEqual(fresh.menu_note(), "Nightmare 0.1.15")
        self.assertNotIn("nightmare_seen_version", settings)
        self.instalar(self.pacote("0.1.16"))
        first = feed.Checker(self.destino, settings)
        self.assertEqual(first.menu_note(), "Atualizado · 0.1.16")
        self.assertEqual(first.menu_note(), "Atualizado · 0.1.16")
        again = feed.Checker(self.destino, settings)
        self.assertEqual(again.menu_note(), "Nightmare 0.1.16")
        self.instalar(self.pacote("0.1.17"))
        current = feed.Checker(self.destino, settings)
        self.assertEqual(current.menu_note(), "Atualizado · 0.1.17")

    def test_corruption(self):
        for body in (b"a", b"abcde", b"xyz", b"abc"):
            response = io.BytesIO(body)
            response.status, response.headers = 200, {}
            with mock.patch.object(feed, "request", return_value=response):
                if body == b"abc":
                    feed.download(NEW, self.tmp / body.hex(), mock.Mock())
                else:
                    with self.assertRaises(OSError):
                        feed.download(NEW, self.tmp / body.hex(), mock.Mock())

    def test_refresh_only_runtime(self):
        saved = self.criar_dados()
        target = self.pacote(NEW.name)
        digest = ni.sha256_arquivo(target)
        with mock.patch.object(ni, "_preparar_ultimate") as import_discs:
            for previous, new, sha in [("0.1.14", NEW.name, digest), ("0.1.15", "1.0.0", digest),
                                       ("0.1.15", NEW.name, None), ("0.1.15", NEW.name, "0" * 64)]:
                with self.assertRaises(ni.ErroInstalacao):
                    self.instalar(target, sha256_fixado=sha, upgrade=(previous, new))
                self.assertEqual(self.registro()["versao"], "0.1.15")
            self.instalar(target, sha256_fixado=digest, upgrade=("0.1.15", NEW.name))
            self.assertEqual(self.registro()["versao"], NEW.name)
            self.assertEqual(retrato(self.destino / "data"), saved)
            import_discs.assert_not_called()
