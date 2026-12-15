"""Exercise a shipped runtime and the real update handoff in an isolated copy, with no player data."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

CHANNEL = Path(__file__).resolve().parents[1] / "online/channel.json"
MARKER = "nightmare-install.json"


def child():
    base = Path.cwd()
    sys.path[:0] = [str(base / "app" / part) for part in ("launcher", "harness", "patcher", ".")]
    import nightmare_update as feed
    raw = CHANNEL.read_bytes()
    release = feed.parse(base, raw)
    try:
        feed.parse(base, raw.replace(b'"stable"', b'"edited"'))
    except subprocess.CalledProcessError:
        pass
    else:
        raise AssertionError("Modified announcement accepted")
    from unittest.mock import patch
    live = os.environ.get("NIGHTMARE_TEST_LIVE") == "yes"
    # Candidates use the verified checkout. On main, exercise the exact
    # startup URL shipped in the desktop client, including its TLS stack.
    from contextlib import nullcontext
    source = nullcontext() if live else patch.object(feed, "latest", return_value=release)
    with source, patch.dict(os.environ, NIGHTMARE_OFFLINE="0"):
        check = feed.Checker(base, {}).start()
        with check.busy:
            found = check.result
        if live:
            deadline = time.monotonic() + 320
            while found is None and time.monotonic() < deadline:
                print("Public feed has not offered the new version yet", flush=True)
                time.sleep(15)
                found = check.manual()
            assert found == release, "Public feed did not offer this release"
            print(f"PASS live channel from installed game {check.mine} -> {found.name}", flush=True)
        assert found == release
    worker = feed.prepare(base, check.result, lambda *_: None)
    worker.stdin.write(b"install\n")
    worker.stdin.close()
    print("PASS signed menu offer, tamper rejection and verified package download", flush=True)


def run(source):
    with tempfile.TemporaryDirectory(prefix="Teste de upgrade ") as tmp:
        base = Path(tmp).resolve()
        for name in ("app", "python"):
            shutil.copytree(source / name, base / name)
        data = base / "data"
        data.mkdir()
        save = data / "teste.save"
        save.write_bytes(b"keep")
        marker = base / MARKER
        original = json.loads((source / MARKER).read_bytes())
        release = json.loads(CHANNEL.read_bytes())["release"]
        source_version = original["versao"]
        assert tuple(map(int, source_version.split("."))) < tuple(map(int, release["version"].split(".")))
        marker.write_bytes((source / MARKER).read_bytes())
        # Record the relaunch request instead of opening an interactive game in CI.
        installer = base / "app/installer/nightmare/nightmare_install.py"
        with installer.open("a", encoding="utf8") as out:
            out.write("\ndef abrir_jogo(destino):\n    (destino / 'restarted').touch()\n")
        exe = base / ("python/python.exe" if os.name == "nt" else "python/bin/python3")
        subprocess.run([str(exe), "-I", "-B", str(Path(__file__).resolve()), "--child"],
                       cwd=base, check=True, timeout=780)
        for _ in range(120):
            if (base / "restarted").exists():
                break
            time.sleep(.5)
        print((data / "nightmare-update.log").read_text(errors="replace")[-800:])
        assert (base / "restarted").exists()
        assert not (data / "nightmare-update-failed.txt").exists()
        assert b"(destino / 'restarted').touch()" not in installer.read_bytes()
        updated = json.loads(marker.read_bytes())
        assert updated["versao_anterior"] == source_version
        assert updated["versao"] == release["version"]
        assert updated["pacote_sha256"] == release["packages"][original["plataforma"]]["sha256"]
        print(f"PASS real upgrade {source_version} -> {updated['versao']}")
        assert save.read_bytes() == b"keep" and not (data / "nightmare-setup.txt").exists()
        print("PASS runtime swap, relaunch request, player data intact, no disc setup")
        time.sleep(1)  # allow Windows to release the temporary interpreter


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child()
    else:
        run(Path(sys.argv[1]).resolve())
