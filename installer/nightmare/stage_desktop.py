"""Stage a local macOS, Windows or Linux release from clean runtime and patch inputs.

Only named files from the upstream release are used. Never point the packager
at an installed game or at the directory containing a player's discs.
"""
import argparse
import subprocess
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns

ROOT = Path(__file__).resolve().parents[2]
IGNORE = ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "._*", ".git", "*.log")


def stage(folder, release, runtime, wheels, core, node=None):
    if folder.exists():
        raise ValueError("Choose a new staging directory")
    windows = core.suffix == ".dll"
    if core.suffix not in (".dylib", ".so", ".dll") or not core.is_file():
        raise ValueError("Expected a desktop SwanStation core")
    if windows:
        if not all((runtime/name).is_file() for name in ("python.exe", "pythonw.exe")):
            raise ValueError("Expected an embedded Windows CPython runtime")
        pth, = runtime.glob("python3*._pth")
        archive = pth.with_suffix(".zip")
        if not archive.is_file():
            raise ValueError("Missing the embedded Python standard library")
    elif not (runtime / "bin/python3").is_file():
        raise ValueError("Expected a standalone CPython runtime")
    folder.mkdir(parents=True)
    python = folder / "python"
    copytree(runtime, python, ignore=IGNORE)
    if windows:
        # Embedded Python ignores PYTHONPATH, including in spawned co-op workers.
        paths = [archive.name, ".", "Lib/site-packages", "../app/launcher", "../app/harness",
                 "../app/patcher", "../app"]
        (python/pth.name).write_bytes(("\r\n".join(paths)+"\r\n").replace("/", "\\").encode("ascii"))
        site = python/"Lib/site-packages"
    else:
        site, = (python / "lib").glob("python3.*/site-packages")
    copytree(wheels, site, dirs_exist_ok=True, ignore=IGNORE)
    app = folder / "app"

    def add(source, dest=None):
        target = app / (dest or source.relative_to(ROOT))
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(source, target)

    if node:
        exe = "node.exe" if windows else "bin/node"
        add(node/exe, "bin/"+Path(exe).name)
        add(node/"LICENSE", "LICENSES/Node.js.txt")

    for name in ("env.example.toml", "NOTICE", "LICENSE", "launcher/ultimate_builder.mjs", "launcher/nightmare_restore.mjs"):
        add(ROOT/name)
    for name in ("emu", "session", "coop_env", "module", "savestates", "bots"):
        add(ROOT/f"harness/{name}.py")
    for source in (ROOT/"harness").glob("nightmare*.py"):
        add(source)
    garden = ROOT/"experiments/cinzas"
    for name in ("jardim.py", "jardineira.py", "flor.py", "combat.py", "scene.py", "ritual.py", "reflection.py", "garden_moves.py", "atlas.json",
                 "wings.py", "catalogue.py", "mechanisms.py", "wing_combat.py", "wings.json"):
        add(garden/name)
    for source in (garden/"tiles").glob("*"):
        if source.suffix in (".tiles", ".4bpp", ".pack") and source.name != "0.tiles":
            add(source)
    for name in ("launcher", "link", "patcher"):
        for source in (ROOT/name).glob("*.py"):
            if not source.name.startswith("test_"):
                add(source)
    if core.suffix == ".dylib":
        subprocess.run(["clang", "-O2", "-dynamiclib", "-arch", "arm64", "-mmacosx-version-min=13.0",
                        "-framework", "CoreFoundation", "-framework", "IOKit", Path(__file__).with_name("nightmare_pad.c"),
                        "-o", app/"launcher/nightmare_pad.dylib"], check=True)
    for name in ("launcher/assets", "launcher/ui"):
        copytree(ROOT/name, app/name, ignore=IGNORE)
    copytree(ROOT/"licenses", app/"LICENSES", dirs_exist_ok=True, ignore=IGNORE)
    for name in ("bios/openbios-fast.bin", "bios/openbios.bin", "build/coop/coop.map",
                 "config/symbols.us.txt", "config/symbols.us.main.txt", "config/symbols.us.dra.txt"):
        add(release/name, name)
    for source in (release/"patcher").rglob("*"):
        if source.is_file() and source.suffix in (".json", ".bps", ".ppf"):
            add(source, source.relative_to(release))
    for required in ("manifest.json", "sotn-coop.bps", "sotn-coop-ultimate-1.5.bps", "mods/ultimate.json"):
        if not (app/"patcher"/required).is_file():
            raise ValueError(f"Missing patch input: {required}")
    add(core, "bin/swanstation_libretro"+core.suffix)
    (app/"env.toml").write_text(
        '[paths]\nrepo = "."\ndisks = ".env/out/disc"\nenv = ".env"\n'
        f'[tools]\nswanstation_core = "bin/swanstation_libretro{core.suffix}"\n'
        'bios_dir = "bios"\nsavestates = ".env/savestates"\nout = ".env/out"\n',
        encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "release", "runtime", "wheels", "core"):
        parser.add_argument("--"+key, type=Path, required=True)
    parser.add_argument("--node", type=Path, help="Extracted Node.js distribution for the target OS")
    stage(**vars(parser.parse_args()))
