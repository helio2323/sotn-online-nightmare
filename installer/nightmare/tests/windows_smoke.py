"""Packaged-runtime check, with synthetic input only. Run in the disposable CI install."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import ultimate
import paths
import nightmare_setup
from nightmare_progress import Progress


def check():
    assert os.name == "nt" and paths.nightmare_install()
    print(sys.version, subprocess.check_output([ultimate.node_path(), "-v"], text=True), flush=True)
    assert nightmare_setup.run().startswith("missing ")
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    import pygame
    import app
    pygame.init()
    assert pygame.display.set_mode((960, 540))
    assert ctypes.CDLL(str(Path.cwd() / "app/bin/swanstation_libretro.dll"))
    assert app.Launcher
    import nightmare_journey as journey
    import rules
    import gameview
    assert rules.clean({"edition": "nightmare", "skip_prologue": True})["skip_prologue"]
    assert len(journey.CHAPTERS) == 5
    assert gameview.GameView.valid_earnings(journey.KEYS) == journey.KEYS
    for i, idx in enumerate((1, 13, 21, 19, 37)):
        token = journey.CHAPTERS[i][0]
        bits = journey.NEEDED[idx]
        assert not journey.available((2, 0), (0, 0, idx), bits ^ token)
        assert journey.available((2, 0), (0, 0, idx), bits)
    print("PASS installed Nightmare campaign, prologue option and five key gates")
    with TemporaryDirectory(dir=paths.data_dir()) as tmp:
        root = Path(tmp)
        script = root / "ultimate_builder.mjs"
        script.write_text("""
import fs from 'node:fs';
process.stderr.write('x'.repeat(512 * 1024));
for (const msg of [{step:'Checking the patched disc',done:70,of:100},
                   {step:'Converting the Saturn music',done:0,of:0},
                   {ok:true}]) {
  fs.appendFileSync(process.env.ULT_PROGRESS, JSON.stringify(msg)+'\\n');
  await new Promise(resolve=>setTimeout(resolve,900));
}
""", encoding="utf-8")
        events = []
        with patch.object(ultimate, "HERE", root), patch.object(ultimate, "node_path", return_value=ultimate.node_path()):
            result = ultimate._run_builder([], root / "builder.log", lambda *args: events.append(args))
        overall = []
        with Progress(lambda n, total, step: overall.append(n)) as report:
            for event in events:
                report(*event)
            report.finish("ready")
        print("Step transitions", events, "total", overall, flush=True)
        assert overall == sorted(overall) and overall[-1] == 100
        assert (paths.data_dir() / "nightmare-progress.txt").read_text(encoding="utf8").startswith("100 ")
        assert "Músicas do Saturn" in (paths.data_dir() / "nightmare-setup.log").read_text(encoding="utf8")
        script.write_text("process.exit(17)", encoding="utf8")
        with patch.object(ultimate, "HERE", root), patch.object(ultimate, "node_path", return_value=ultimate.node_path()):
            try:
                ultimate._run_builder([], root / "builder.log", None)
            except ultimate.UltimateError as error:
                assert "exit=17" in str(error)
            else:
                raise AssertionError("missing Node error")
        assert result["ok"] and (70, 100, "Checking the patched disc") in events
        assert (0, 0, "Converting the Saturn music") in events
    print("PASS Windows setup, runtime and stage transitions")


if __name__ == "__main__":
    check()
