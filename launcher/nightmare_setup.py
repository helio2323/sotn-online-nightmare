"""Prepare the pinned Nightmare preset from verified local discs, a backup or the download mirrors."""
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
import zlib

APP = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path[:0] = [str(APP / "launcher"), str(APP / "patcher"), str(APP / "harness"), str(APP)]

import paths

# Track 1 is the data track. The builder does not use either CD's audio track.
DISCS = {
    "PS1": ("SLUS-00067.bin", 538655040, "ce01203a9df93e001b88ef4c350889c19f11ffba89d20f214bdd8dec0b2d8d7c"),
    "Saturn": ("T-9527G.bin", 481720176, "1527e91044fe6f662998a3606e2af4e0af328ea49ba0c91e2b882d0dc69d4451"),
    "PSP": ("ULUS-10277.iso", 1111359488, "0a809cf7a8d5e200318210607025b7815b1018d0f68c1eb569a5036dfb818511"),
}
TARGET = "ecca034f1b7c96e83b4bc3887af0943a44f579219452236dc28f0004bee537ea"
CHUNK = 2 ** 20
STATUS = "nightmare-setup.txt"


def candidates(folder, depth=1):
    try:
        for p in folder.iterdir():
            if p.is_symlink() or p.name.startswith(".") or getattr(p, "is_junction", lambda: False)():
                continue
            if depth and p.is_dir():
                yield from candidates(p, depth - 1)
            elif p.suffix.lower() in (".bin", ".iso", ".zip") and p.is_file():
                yield p
    except OSError:
        return


def sources(settings):
    import discs
    # The Windows assistant can accept drops from any local folder, including
    # redirected Downloads. collect() verifies every byte again when copying.
    for slot in DISCS:
        selected = os.environ.get("NIGHTMARE_INPUT_" + slot.upper())
        if selected:
            path = Path(selected)
            if (path.is_absolute() and not path.is_symlink() and path.is_file()
                    and path.suffix.lower() in (".bin", ".iso")):
                yield path
    for key in ("disc_source", "saturn_disc", "dxc_iso"):
        if settings.get(key):
            source = discs.data_file(settings[key])
            if source and source.is_file():
                yield source
    yield from candidates(paths.data_dir() / "discs", 0)
    yield from candidates(paths.install_root() / "Importar", 2)
    # Only likely game archives and exact-size disc images, never the whole home folder.
    for p in candidates(Path.home() / "Downloads"):
        if p.suffix.lower() != ".zip" or any(word in p.stem.lower() for word in ("castlevania", "dracula", "sotn", "akumajou")):
            yield p


def collect(files, tmp, progress=None):
    """Only copy exact, verified data to our own filenames. Never extract a ZIP path."""
    found = {}
    sizes = {v[1]: k for k, v in DISCS.items()}

    def take(name, size, opener):
        slot = sizes.get(size)
        if not slot or slot in found:
            return
        filename, _, digest = DISCS[slot]
        if not name.lower().endswith(Path(filename).suffix):
            return
        dest = tmp / filename
        sha = hashlib.sha256()
        with opener() as src, dest.open("wb") as out:
            left = size
            while left:
                block = src.read(min(left, CHUNK))
                if not block:
                    return
                sha.update(block)
                out.write(block)
                left -= len(block)
                if progress:
                    progress(len(found) * size + size - left, size * len(DISCS), "Disco " + slot)
            if not src.read(1) and sha.hexdigest() == digest:
                found[slot] = dest
            elif progress:
                progress(0, 0, "SHA-256 incompatível " + slot)

    for path in files:
        try:
            if path.suffix.lower() == ".zip":
                with zipfile.ZipFile(path) as z:
                    for member in z.infolist():
                        if not member.is_dir() and not member.flag_bits & 1:
                            take(member.filename, member.file_size, lambda: z.open(member))
            else:
                take(path.name, path.stat().st_size, lambda: path.open("rb"))
        except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError, FileNotFoundError, PermissionError):
            continue
        if len(found) == len(DISCS):
            break
    return found


def build(settings, found, progress=None):
    import characters
    import library
    import patcher
    import ultimate

    files = APP / "patcher"
    coop_crc = int(json.loads((files / "manifest.json").read_text())["target_crc32"], 16)
    # Use a new recipe rather than clearing a pre-existing preset or evicting its files.
    game = library.add(settings, [library.ultimate_mod()])
    dest = library.folder() / game["id"]
    dest.mkdir()
    installed = []
    pair = None
    try:
        if progress:
            progress(0, 0, "tools")
        cue = ultimate.make(found["PS1"], found["Saturn"], found["PSP"], dest,
                            ultimate.patch_path(), progress)
        if progress:
            progress(0, 0, "checksum")
        if ultimate._sha256(patcher.find_track1(cue)[0]) != TARGET:
            raise ValueError("O disco final diverge do Ultimate 1.5 do Nightmare.")
        crc = ultimate.patch_crc()
        if crc is None:
            raise ValueError("Patch Ultimate ausente.")
        game["built"] = {"cue": str(cue), "patch": crc, "crc": crc}
        char_dir = paths.characters_dir() / ("ultimate-" + ultimate.PIN["version"])
        char_dir.mkdir(exist_ok=True)
        patches = ultimate.character_patches()
        if progress:
            progress(0, 3, "characters")
        characters.maria_blob(found["PSP"], patches, char_dir / "maria.blob")
        if progress:
            progress(1, 3, "characters")
        characters.saturn_maria_blob(found["Saturn"], cue, patches, char_dir / "saturn-maria.blob")
        if progress:
            progress(2, 3, "characters")
        characters.ultimate_disc_richter_blob(cue, char_dir / "ultimate-richter.blob")
        # Keep the original data tracks inside the installation even after Downloads is cleared.
        inside = paths.data_dir() / "discs"
        inside.mkdir(exist_ok=True)
        local = {slot: inside / (game["id"] + "-" + f.name) for slot, f in found.items()}
        if progress:
            progress(0, 0, "fallback")
        coop = patcher.apply(found["PS1"], files / "sotn-coop.bps", found["PS1"].parent,
                             progress=(lambda n, total: progress(n, total, "fallback")) if progress else None)
        if progress:
            progress(0, 0, "save")
        if any(path.exists() for path in local.values()):
            raise FileExistsError("Disco existente")
        for slot, src in found.items():
            installed.append(src.replace(local[slot]))
        # The CUE refers to its sibling by filename, keep the pair together.
        (inside / game["id"]).mkdir()
        pair = inside / game["id"]
        track = patcher.find_track1(coop)[0]
        track.replace(pair / track.name)
        coop = coop.replace(pair / coop.name)
        settings.update(disc_source=str(local["PS1"]), disc=str(coop), disc_patch=coop_crc,
                        saturn_disc=str(local["Saturn"]), dxc_iso=str(local["PSP"]),
                        game_disc=game["id"], nightmare_default=game["id"])
        paths.save_settings(settings)
    except Exception:
        shutil.rmtree(dest, ignore_errors=True)
        if pair:
            shutil.rmtree(pair, ignore_errors=True)
        for path in installed:
            path.unlink(missing_ok=True)
        raise


def verified(game):
    import library
    import patcher
    import ultimate
    if not library.is_ultimate(game) or not library.ready(game, None):
        return False
    try:
        track, *_ = patcher.find_track1(game["built"]["cue"])
        return ultimate._sha256(track) == TARGET
    except (OSError, patcher.DiscError):
        return False


def pending():
    """Only retry an incomplete install. Later choices made in Mods remain in effect."""
    try:
        return (paths.data_dir() / STATUS).read_text(encoding="ascii").strip() != "ready"
    except (OSError, UnicodeError):
        return True


def restore(code, missing, tmp, found, progress):
    """Only authenticated discs can reach build(). Never log the code or hand it to the builder."""
    if not re.fullmatch("[0-9a-f]{32}", code):
        return "key"
    node = APP / "bin" / ("node.exe" if sys.platform == "win32" else "node")
    script = APP / "launcher" / "nightmare_restore.mjs"
    for slot in missing:
        filename, size, digest = DISCS[slot]
        target = tmp / filename
        partial = tmp / (filename + ".part")
        if progress:
            progress(0, size, "Restaurando " + slot)
        for attempt in range(2):
            partial.unlink(missing_ok=True)
            with subprocess.Popen([str(node), str(script), slot, str(partial), str(size), digest],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                  env={k: v for k, v in os.environ.items()
                                       if k.upper() not in ("NODE_OPTIONS", "NODE_TLS_REJECT_UNAUTHORIZED",
                                                            "NIGHTMARE_RESTORE_KEY")}) as child:
                child.stdin.write(code.encode("ascii"))
                child.stdin.close()
                for line in child.stdout:
                    if progress and line.strip().isdigit():
                        done = min(size, int(line))
                        progress(done, size, f"Restaurando {slot} {done*100//size}%")
                result = child.wait()
            if result == 2:
                return "key"
            if result == 3:
                return "space"
            if result == 0 and partial.is_file() and partial.stat().st_size == size:
                with partial.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                        found[slot] = partial.replace(target)
                        break
        else:
            return "download"
    return None


def prepare(progress=None):
    import library
    code = os.environ.pop("NIGHTMARE_RESTORE_KEY", "").strip().lower()
    data = paths.data_dir()
    settings_file = data / "settings.json"
    if settings_file.exists():
        # Never replace a malformed settings file with defaults.
        if not isinstance(json.loads(settings_file.read_text()), dict):
            raise ValueError("Revise settings.json")
    settings = paths.load_settings()
    current = library.current(settings)
    # Installing this edition resets only the preset for future castles. Saved
    # castles still point to their own disc IDs. Reuse an existing verified build.
    for g in sorted(library.discs(settings), key=lambda g: g != current):
        if progress and library.is_ultimate(g):
            progress(0, 0, "existing")
        if verified(g):
            if settings.get("game_disc") != g["id"] or settings.get("nightmare_default") != g["id"]:
                settings.update(game_disc=g["id"], nightmare_default=g["id"])
                paths.save_settings(settings)
            return "ready"
    (paths.install_root() / "Importar").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ultimate-", dir=data) as tmp:
        found = collect(sources(settings), Path(tmp), progress)
        missing = [k for k in DISCS if k not in found]
        # A moved or modified file must not silently switch a manual install to automatic.
        if missing and os.environ.get("NIGHTMARE_SOURCE") in ("manual", "drive"):
            return "missing " + " ".join(missing)
        if missing and code:
            needed = 2700000000 + sum(DISCS[k][1] for k in missing)
            if shutil.disk_usage(data).free < needed:
                return "space"
            error = restore(code, missing, Path(tmp), found, progress)
            if error:
                return error
        elif missing:
            if os.environ.get("NIGHTMARE_OFFLINE") == "1":
                return "missing " + " ".join(missing)
            import nightmare_download
            error = nightmare_download.fetch(DISCS, missing, Path(tmp), found, progress)
            if error:
                return error
        if shutil.disk_usage(data).free < 2700000000:
            return "space"
        build(settings, found, progress)
        import nightmare_download
        nightmare_download.cleanup(data, DISCS)
        return "ready"


def run(progress=None):
    import errno
    import logging
    import traceback
    from nightmare_progress import Progress

    with Progress(progress) as report:
        try:
            status = prepare(report)
        except Exception as exc:
            logging.exception("Ultimate setup")
            frame = traceback.extract_tb(exc.__traceback__)[-1]
            report.note(f"falha {type(exc).__name__} {Path(frame.filename).name}:{frame.lineno} "
                        f"errno={getattr(exc, 'errno', None)} winerror={getattr(exc, 'winerror', None)}")
            if not isinstance(exc, OSError):
                report.note(str(exc).replace("\n", " ")[:500])
            status = "space" if getattr(exc, "errno", None) == errno.ENOSPC else "error"
        try:
            paths.write_atomic(paths.data_dir() / STATUS, (status + "\n").encode())
        except OSError:
            logging.exception("Erro ao registrar o resultado da montagem")
        report.finish(status)
        return status


if __name__ == "__main__":
    print(run())
