"""Sign a complete set of verified Nightmare packages using a private key outside git."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT / "launcher")]
import nightmare_install as installer
import nightmare_update as feed

SIGN = """
const fs = require('node:fs'), crypto = require('node:crypto');
const key = fs.readFileSync(process.argv[1]);
const msg = fs.readFileSync(0);
const signature = crypto.sign(null, msg, key);
if (!crypto.verify(null, msg, process.argv[2], signature)) process.exit(1);
process.stdout.write(signature.toString('base64'));
"""


def sign(folder, key, notes, lobby=None):
    name = folder.name
    feed.version(name)
    if not 1 <= len(notes) <= 3 or any(not line.strip() or len(line) > 100 for line in notes):
        raise ValueError("Informe de uma a três notas curtas.")
    if key.resolve().is_relative_to(ROOT):
        raise ValueError("Mantenha a chave privada fora do repositório.")
    packages = {}
    for system, arch in [("windows", "x86_64"), ("linux", "x86_64"), ("macos", "arm64")]:
        package = folder / feed.Release(name, system, 0, "", ()).filename
        info, digest = installer.verificar_pacote(package, plataforma=system, arquitetura=arch)
        if info["versao"] != name:
            raise ValueError(f"Versão divergente em {package.name}")
        with zipfile.ZipFile(package) as archive:
            if feed.KEY.encode() not in archive.read("app/launcher/nightmare_update.py"):
                raise ValueError(f"Chave de atualização incompatível em {package.name}")
        packages[system] = {"sha256": digest, "size": package.stat().st_size}
    data = dict(product=feed.PRODUCT, format=1, version=name, channel="stable", packages=packages, notes=notes)
    if lobby:
        data["lobby"] = lobby
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NODE_")}
    proc = subprocess.run(["node", "-e", SIGN, "--", str(key.resolve()), feed.KEY],
                          input=feed.canonical(data), stdout=subprocess.PIPE, env=env, check=True)
    return {"release": data, "signature": proc.stdout.decode("ascii")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="Versioned folder with ZIPs and SHA256SUMS.txt")
    parser.add_argument("--key", required=True, type=Path)
    parser.add_argument("--note", action="append", required=True)
    parser.add_argument("--output", type=Path, default=HERE / "channel.json")
    parser.add_argument("--lobby", help="Nightmare UDP server, host:port")
    args = parser.parse_args()
    signed = sign(args.folder, args.key, args.note, args.lobby)
    args.output.write_text(json.dumps(signed, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
