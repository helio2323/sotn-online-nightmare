"""Nightmare desktop releases. Check in the menu, install only after consent."""
import base64
from dataclasses import dataclass
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

PRODUCT = "sotn-online-nightmare"
CHANNEL = "https://raw.githubusercontent.com/helio2323/sotn-online-nightmare/main/installer/nightmare/online/channel.json"
BASE = "https://s3.viralshortsai.com.br/sotn-nightmare/"
KEY = """-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAL+BjcE0CqaU7FrPG6caRWeHzy4BLYF5y3dnPYJ9LEKQ=
-----END PUBLIC KEY-----"""
SYSTEMS = {"win32": "windows", "darwin": "macos", "linux": "linux"}
INTERVAL = 900
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
log = logging.getLogger(__name__)


def version(name):
    if not isinstance(name, str) or not re.fullmatch(r"(0|[1-9]\d{0,5})(\.(0|[1-9]\d{0,5})){2}", name, re.ASCII):
        raise ValueError("Versão inválida")
    return tuple(map(int, name.split(".")))


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def _installation(root):
    data = json.loads((root / "nightmare-install.json").read_bytes())
    if data["produto"] != PRODUCT or data["plataforma"] != SYSTEMS[sys.platform]:
        raise ValueError("Instalação incompatível")
    version(data["versao"])
    return data


def installed(root):
    return _installation(root)["versao"]


@dataclass(frozen=True)
class Release:
    name: str
    system: str
    size: int
    sha256: str
    notes: tuple
    lobby: str = ""

    @property
    def filename(self):
        return f"SOTN-Nightmare-{self.name}-{self.system}.zip"

    @property
    def url(self):
        return BASE + self.name + "/" + self.filename


def verify(root, payload, signature):
    # Use the crypto API of the runtime shipped with Ultimate. Neither the key
    # nor the verification code is supplied by the remote server.
    node = root / "app/bin" / ("node.exe" if os.name == "nt" else "node")
    script = ("const ok=require('node:crypto').verify(null,require('node:fs').readFileSync(0),"
              "process.argv[1],Buffer.from(process.argv[2],'base64'));process.exit(ok?0:1)")
    if len(base64.b64decode(signature, validate=True)) != 64:
        raise ValueError("Assinatura inválida")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NODE_")}
    subprocess.run([str(node), "-e", script, "--", KEY, signature], input=payload,
                   check=True, env=env, timeout=8, creationflags=NO_WINDOW, cwd=root)


def parse(root, raw):
    if len(raw) > 32768:
        raise ValueError("Canal muito grande")
    envelope = json.loads(raw)
    data = envelope["release"]
    verify(root, canonical(data), envelope["signature"])
    if data["product"] != PRODUCT or data["format"] != 1 or data["channel"] != "stable":
        raise ValueError("Canal inválido")
    version(data["version"])
    system = SYSTEMS[sys.platform]
    asset = data["packages"][system]
    if (type(asset["size"]) is not int or not 0 < asset["size"] <= 2 ** 30 or
            not re.fullmatch("[0-9a-f]{64}", asset["sha256"])):
        raise ValueError("Pacote inválido")
    notes = data["notes"]
    if not isinstance(notes, list) or any(not isinstance(line, str) or len(line) > 100 for line in notes):
        raise ValueError("Notas inválidas")
    return Release(data["version"], system, asset["size"], asset["sha256"], tuple(notes[:3]), data.get("lobby", ""))


def request(url, timeout):
    from link.tls import context
    req = urllib.request.Request(url, headers={"User-Agent": "NightmareUpdater/1"})
    response = urllib.request.urlopen(req, timeout=timeout, context=context())
    if response.geturl() != url:
        response.close()
        raise OSError("Endereço de atualização inesperado.")
    return response


def latest(root):
    with request(CHANNEL, 6) as response:
        return parse(root, response.read(32769))


class Checker:
    def __init__(self, root, settings):
        self.root, self.settings = root, settings
        self.result, self.next_check = None, 0
        self.busy = threading.Lock()
        self.just_updated = False
        try:
            info = _installation(root)
            self.mine = info["versao"]
            previous = info.get("versao_anterior")
            self.just_updated = bool(previous and previous != self.mine and
                                     settings.get("nightmare_seen_version") != self.mine)
        except (KeyError, ValueError, OSError, TypeError):
            self.mine = None

    def remember_lobby(self, release):
        # Only called on verified feeds, including when no package update is needed.
        if isinstance(release.lobby, str) and re.fullmatch(r"[a-zA-Z0-9.-]{1,253}:[0-9]{1,5}", release.lobby):
            self.settings["nightmare_lobby"] = release.lobby

    def menu_note(self):
        if self.result:
            return f"Nova versão {self.result.name}"
        if self.just_updated:
            # The launcher persists settings on exit. Keep the confirmation
            # visible throughout the first session after a successful swap.
            self.settings["nightmare_seen_version"] = self.mine
            return f"Atualizado · {self.mine}"
        return f"Nightmare {self.mine or 'Beta'}"

    def start(self):
        if (not self.mine or time.monotonic() < self.next_check or
                os.environ.get("NIGHTMARE_OFFLINE") == "1" or not self.busy.acquire(False)):
            return self
        self.next_check = time.monotonic() + INTERVAL
        threading.Thread(target=self._background, daemon=True).start()
        return self

    def _background(self):
        try:
            r = latest(self.root)
            self.remember_lobby(r)
            if version(r.name) > version(self.mine) and r.name != self.settings.get("nightmare_skip"):
                self.result = r
        except Exception:
            log.warning("Canal Nightmare indisponível", exc_info=True)
        finally:
            self.busy.release()

    def manual(self):
        if not self.mine:
            raise OSError("Atualize uma vez com o instalador da Nightmare Edition.")
        with self.busy:
            try:
                r = latest(self.root)
                self.remember_lobby(r)
            except Exception as exc:
                raise OSError("Não foi possível verificar a versão. Tente novamente mais tarde.") from exc
            self.result = r if version(r.name) > version(self.mine) else None
            self.next_check = time.monotonic() + INTERVAL
            return self.result


def download(release, target, report):
    checksum = hashlib.sha256()
    n = 0
    with request(release.url, 35) as response, target.open("xb") as out:
        if (response.status != 200 or int(response.headers.get("Content-Length", release.size)) != release.size):
            raise OSError("Tamanho de pacote inesperado.")
        while chunk := response.read(1024 * 512):
            n += len(chunk)
            if n > release.size:
                raise OSError("Pacote maior que o publicado.")
            checksum.update(chunk)
            out.write(chunk)
            report(n, release.size)
    if n != release.size or checksum.hexdigest() != release.sha256:
        raise OSError("O pacote não passou na verificação SHA-256.")


def prepare(root, release, report):
    mine = installed(root)
    if version(release.name) <= version(mine) or release.system != SYSTEMS[sys.platform]:
        raise OSError("A versão é incompatível com esta instalação.")
    if shutil.disk_usage(root).free < release.size + 1024 ** 3:
        raise OSError("Libere 1,2 GB na unidade do Nightmare.")
    work = Path(tempfile.mkdtemp(prefix=".nightmare-update-", dir=root))
    try:
        download(release, work / release.filename, report)
        # Use a private interpreter outside app/ and python/. Windows locks
        # the running executable. The helper may replace both after we exit.
        shutil.copytree(root / "python", work / "python",
                        ignore=shutil.ignore_patterns("site-packages", "__pycache__"))
        shutil.copyfile(root / "app/installer/nightmare/nightmare_install.py", work / "install.py")
        shutil.copyfile(Path(__file__), work / "apply.py")
        exe = "python/python.exe" if os.name == "nt" else "python/bin/python3"
        cmd = [str(work / exe), "-I", "-B", str(work / "apply.py"), mine, release.name,
               release.sha256, str(os.getpid())]
        with (root / "data/nightmare-update.log").open("ab") as output:
            worker = subprocess.Popen(cmd, cwd=work, stdin=subprocess.PIPE, stdout=output,
                                      stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
        # If the copied runtime cannot load, keep the running game open.
        for _ in range(150):
            if worker.poll() is not None:
                break
            if (work / ".ready").is_file():
                return worker
            time.sleep(.1)
        worker.stdin.close()
        raise OSError("O atualizador não iniciou. Confira data/nightmare-update.log.")
    except Exception:
        shutil.rmtree(work, ignore_errors=True)
        raise


def wait_parent(pid):
    if os.name == "nt":
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x100000, False, pid)
        if not handle:
            if ctypes.get_last_error() == 87:  # parent already exited
                return
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if kernel.WaitForSingleObject(ctypes.c_void_p(handle), 30000) != 0:
                raise TimeoutError("O jogo ainda está aberto.")
        finally:
            kernel.CloseHandle(ctypes.c_void_p(handle))
    else:
        for _ in range(300):
            if os.getppid() != pid:
                return
            time.sleep(.1)
        raise TimeoutError("O jogo ainda está aberto.")


def cleanup(root):
    # A previous helper can still hold its interpreter open on Windows.
    for folder in root.glob(".nightmare-update-*"):
        if folder.is_symlink() or getattr(folder, "is_junction", lambda: False)():
            continue
        if (folder / ".finished").is_file():
            shutil.rmtree(folder, ignore_errors=True)


def apply():
    import importlib.util
    work = Path(__file__).resolve().parent
    root = work.parent
    mine, new, digest, pid = sys.argv[1:]
    if not work.name.startswith(".nightmare-update-"):
        return
    spec = importlib.util.spec_from_file_location("install", work / "install.py")
    installer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(installer)
    (work / ".ready").touch()
    if sys.stdin.buffer.readline() != b"install\n":
        (work / ".finished").touch()
        return
    package = work / Release(new, SYSTEMS[sys.platform], 0, digest, ()).filename
    logfile = root / "data/nightmare-update.log"
    logging.basicConfig(filename=logfile, level=logging.INFO, format="%(asctime)s %(message)s")
    try:
        wait_parent(int(pid))
        installer.instalar(package, root, sha256_fixado=digest, aviso=log.info, upgrade=(mine, new))
        log.info("Atualizado para %s", new)
    except Exception:
        log.exception("Falha ao instalar %s", new)
        (root / "data/nightmare-update-failed.txt").write_text(new, encoding="utf8")
    finally:
        try:
            package.unlink(missing_ok=True)
            (work / ".finished").touch()
        except OSError:
            log.warning("Falha ao limpar arquivos temporários", exc_info=True)
    installer.abrir_jogo(root)


if __name__ == "__main__":
    apply()
