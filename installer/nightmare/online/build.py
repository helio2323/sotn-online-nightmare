"""Generate small interactive clients for a fixed HTTPS release on an Apple Silicon build Mac."""
import argparse
import base64
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent


def render(source, fields):
    text = (HERE / source).read_text(encoding="utf8")
    for key, value in fields.items():
        text = text.replace(f"@{key}@", str(value))
    return text


def package(folder, system):
    matches = []
    for line in (folder / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split()
        if not re.fullmatch(r"SOTN-Nightmare-[A-Za-z0-9._-]+-(linux\.zip|macos\.zip|windows-setup\.exe)", name):
            raise ValueError(name)
        if "-" + system in name:
            file = folder / name
            with file.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError("SHA256 mismatch " + name)
            matches.append((file, digest))
    item, = matches
    return item


def build(folder, base, out, shell_only=False):
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+/[a-zA-Z0-9_./-]+", base):
        raise ValueError("Use a versioned HTTPS directory")
    out.mkdir(exist_ok=True, parents=True)
    out = out.resolve()
    icons = out / "icons"
    if not shell_only:
        subprocess.run(["sh", HERE / "icons.sh", icons], check=True)
    for system in ("macos", "linux", "windows"):
        file, digest = package(folder, system)
        url = base.rstrip("/") + "/" + file.name
        fields = dict(URL=url, SIZE=file.stat().st_size, SHA=digest,
                      HOST=urlsplit(url).hostname, PATH=urlsplit(url).path)
        if system != "windows":
            logo = base64.encodebytes((HERE / "linux.png").read_bytes()).decode().strip()
            fields.update(LOGO=logo if system == "linux" else "", PLATFORM="Darwin:arm64" if system == "macos" else "Linux:x86_64",
                          INSTALL=(HERE.parent / "instalar.sh").read_text())
            script = out / ("Nightmare-Linux.sh" if system == "linux" else "download-mac.sh")
            script.write_text(render("download.sh", fields), encoding="utf8")
            script.chmod(0o755)
            subprocess.run(["sh", "-n", script], check=True)
        if shell_only:
            continue
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            if system == "macos":
                from mac_bundle import build_mac
                build_mac(tmp, icons, script, out)
            if system == "windows":
                (tmp / "Nightmare.ico").write_bytes((icons / "Nightmare.ico").read_bytes())
                (tmp / "icon.rc").write_text('101 ICON "Nightmare.ico"\n102 RCDATA "Nightmare.ico"\n')
                subprocess.run(["x86_64-w64-mingw32-windres", "icon.rc", "-O", "coff", "-o", "icon.o"],
                               cwd=tmp, check=True)
                src = tmp / "installer.c"
                src.write_text(render("windows.c", fields), encoding="utf8")
                subprocess.run(["x86_64-w64-mingw32-gcc", "-Os", "-Wall", "-Werror", "-municode",
                                "-mwindows", "-s", src, tmp / "icon.o", "-luuid", "-lwinhttp", "-ladvapi32", "-lole32",
                                "-lshell32", "-lcomctl32", "-lgdi32", "-o", out / "Nightmare-Windows.exe"], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("base")
    parser.add_argument("out", type=Path)
    parser.add_argument("--shell-only", action="store_true")
    build(**vars(parser.parse_args()))
