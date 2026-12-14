"""Package a verified x64 release into a standalone per-user Windows executable."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(folder):
    checksum = folder / "SHA256SUMS.txt"
    digest, name = checksum.read_text(encoding="utf8").split()
    name = name.lstrip("*")
    if not re.fullmatch(r"SOTN-Nightmare-[A-Za-z0-9._-]+-windows\.zip", name):
        raise ValueError("Expected one Windows release")
    bundle = folder / name
    if sha256(bundle) != digest.lower():
        raise ValueError("Package checksum mismatch")
    output = folder / (bundle.stem + "-setup.exe")
    with tempfile.TemporaryDirectory(dir=folder) as path:
        tmp = Path(path)
        shutil.copyfile(Path(__file__).with_name("windows_setup.c"), tmp / "main.c")
        shutil.copyfile(bundle, tmp / name)
        shutil.copyfile(checksum, tmp / checksum.name)
        files = [name, checksum.name, "instalar.py"]
        with ZipFile(bundle) as archive:
            (tmp / "instalar.py").write_bytes(archive.read("app/installer/nightmare/nightmare_install.py"))
            for entry in archive.namelist():
                if not re.fullmatch(r"python/[A-Za-z0-9_]+\.(dll|pyd|zip|_pth|exe|txt)", entry):
                    continue
                local = entry.split("/")[1]
                if local in files:
                    raise ValueError(f"Duplicate runtime file {entry}")
                files.append(local)
                raw = archive.read(entry)
                if local.endswith("._pth"):
                    raw = (local.split(".")[0] + ".zip\r\n.\r\n").encode("ascii")
                (tmp / local).write_bytes(raw)
        if "python.exe" not in files:
            raise ValueError("Missing Windows Python runtime")
        (tmp / "resources.h").write_text(
            "static const wchar_t *names[] = {\n" +
            "".join("    L" + json.dumps(item) + ",\n" for item in files) +
            "    NULL\n};\n", encoding="ascii")
        (tmp / "setup.manifest").write_text(
            '<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">'
            '<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges>'
            '<requestedExecutionLevel level="asInvoker" uiAccess="false"/>'
            '</requestedPrivileges></security></trustInfo></assembly>', encoding="ascii")
        (tmp / "data.rc").write_text(
            '1 24 "setup.manifest"\n' +
            "".join(f'{100+i} RCDATA "{item}"\n' for i, item in enumerate(files)), encoding="ascii")
        prefix = "x86_64-w64-mingw32-"
        subprocess.run([prefix+"windres", "data.rc", "-O", "coff", "-o", "data.o"], cwd=tmp, check=True)
        subprocess.run([prefix+"gcc", "-Os", "-municode", "-Wall", "-Werror", "main.c",
                        "data.o", "-lole32", "-o", "setup.exe"], cwd=tmp, check=True)
        (tmp / "setup.exe").replace(output)
    digest = sha256(output)
    output.with_suffix(".exe.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
    print(output, digest)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
