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
    with patch.object(feed, "latest", return_value=release), patch.dict(os.environ, NIGHTMARE_OFFLINE="0"):
        check = feed.Checker(base, {}).start()
        with check.busy:
            assert check.result == release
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
        assert original["versao"] == json.loads(CHANNEL.read_bytes())["release"]["version"]
        marker.write_text(json.dumps(dict(original, versao="0.1.15")), encoding="utf8")
        # Record the relaunch request instead of opening an interactive game in CI.
        installer = base / "app/installer/nightmare/nightmare_install.py"
        with installer.open("a", encoding="utf8") as out:
            out.write("\ndef abrir_jogo(destino):\n    (destino / 'restarted').touch()\n")
        exe = base / ("python/python.exe" if os.name == "nt" else "python/bin/python3")
        subprocess.run([str(exe), "-I", "-B", str(Path(__file__).resolve()), "--child"],
                       cwd=base, check=True, timeout=420)
        for _ in range(120):
            if (base / "restarted").exists():
                break
            time.sleep(.5)
        print((data / "nightmare-update.log").read_text(errors="replace")[-800:])
        assert (base / "restarted").exists()
        assert not (data / "nightmare-update-failed.txt").exists()
        assert installer.read_bytes() == (source / "app/installer/nightmare/nightmare_install.py").read_bytes()
        assert json.loads(marker.read_bytes())["versao"] == original["versao"]
        assert save.read_bytes() == b"keep" and not (data / "nightmare-setup.txt").exists()
        print("PASS runtime swap, relaunch request, player data intact, no disc setup")
        time.sleep(1)  # allow Windows to release the temporary interpreter


if __name__ == "__main__":
    if sys.argv[1] == "--child":
        child()
    else:
        run(Path(sys.argv[1]).resolve())
