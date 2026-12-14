"""Packaged-runtime check, with synthetic input only. Run in the disposable CI install."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import ultimate
import paths
import nightmare_setup


def check():
    assert os.name == "nt" and paths.nightmare_install()
    print(sys.version, subprocess.check_output([ultimate.node_path(), "-v"], text=True), flush=True)
    assert nightmare_setup.run().startswith("missing ")
    with TemporaryDirectory(dir=paths.data_dir()) as tmp:
        root = Path(tmp)
        script = root / "ultimate_builder.mjs"
        script.write_text("""
import fs from 'node:fs';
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
        print("Step transitions", events, flush=True)
        assert result["ok"] and (70, 100, "Checking the patched disc") in events
        assert (0, 0, "Converting the Saturn music") in events
    print("PASS Windows setup, runtime and stage transitions")


if __name__ == "__main__":
    check()
