"""Exercise the public Win32 assistant on a disposable Windows runner without game data."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

URL = "https://vmi2988659.contaboserver.net/nightmare/beta-v0.1-r10/Nightmare-Windows.exe"
SHA256 = "4a602f6fcaf87526361259f42589f2e96a846ea2f7d660dc68bf8a9af1107344"


def check():
    assert os.environ.get("GITHUB_ACTIONS") == "true" and os.name == "nt"
    root = Path(os.environ["RUNNER_TEMP"])
    package = root / "assistant.exe"
    dest = root / "Nightmare instalação online"
    assert not dest.exists()
    urllib.request.urlretrieve(URL, package)
    assert hashlib.sha256(package.read_bytes()).hexdigest() == SHA256
    ui = ctypes.windll.user32

    def text(handle):
        buf = ctypes.create_unicode_buffer(512)
        ui.SendMessageW(handle, 0x000D, len(buf), ctypes.byref(buf))  # WM_GETTEXT
        return buf.value

    with subprocess.Popen([str(package)]) as proc:
        try:
            end = time.monotonic() + 150
            while time.monotonic() < end:
                window = ui.FindWindowW("SotnNetSetup", None)
                pid = ctypes.c_ulong()
                if window:
                    ui.GetWindowThreadProcessId(window, ctypes.byref(pid))
                    if pid.value == proc.pid and ui.GetDlgItem(window, 2):
                        break
                assert proc.poll() is None, "assistant exited before presenting its window"
                time.sleep(.1)
            else:
                raise TimeoutError("assistant window")
            edit = ui.FindWindowExW(window, 0, "Edit", None)
            bar = ui.FindWindowExW(window, 0, "msctls_progress32", None)
            label = ui.FindWindowExW(window, bar, "Static", None)
            button = ui.GetDlgItem(window, 2)
            assert edit and bar and label and text(button) == "Baixar e instalar"
            ui.SendMessageW(edit, 0x000C, 0, ctypes.c_wchar_p(str(dest)))  # WM_SETTEXT
            assert text(edit) == str(dest)
            ui.SendMessageW(button, 0x00F5, 0, 0)  # BM_CLICK
            assert text(label).startswith("Para baixar da VPS") and not dest.exists()
            print("PASS no silent fallback on empty key", flush=True)
            local = ui.GetDlgItem(window, 5)
            key = ui.GetDlgItem(window, 4)
            ui.SendMessageW(local, 0x00F5, 0, 0)
            assert not ui.IsWindowEnabled(key)
            ui.SendMessageW(button, 0x00F5, 0, 0)
            previous = 0
            while time.monotonic() < end:
                time.sleep(.2)
                finished = ui.IsWindowEnabled(button)
                current = ui.SendMessageW(bar, 0x0408, 0, 0)  # PBM_GETPOS
                assert previous <= current <= 100, text(label)
                previous = current
                if finished:
                    break
            else:
                raise TimeoutError(text(label))
            print("Win32", previous, text(label), flush=True)
            assert 0 < previous < 100 and text(button) == "Tentar novamente"
            assert text(label).startswith("Faltam PS1 Saturn PSP.")
            assert (dest / "data/nightmare-setup.txt").read_text().strip() == "missing PS1 Saturn PSP"
            cache, = Path(os.environ["TEMP"]).glob("Nightmare-*/setup.exe")
            cache_time = cache.stat().st_mtime_ns
            ui.SendMessageW(local, 0x00F5, 0, 0)
            assert key and ui.IsWindowEnabled(key)
            ui.SendMessageW(key, 0x000C, 0, ctypes.c_wchar_p("0" * 32))
            ui.SendMessageW(button, 0x00F5, 0, 0)
            assert not text(key)
            while not ui.IsWindowEnabled(button):
                if time.monotonic() >= end:
                    raise TimeoutError(text(label))
                time.sleep(.2)
            print("Win32 retry", text(label), flush=True)
            assert text(label).startswith("Backup não encontrado.")
            assert ui.SendMessageW(bar, 0x0408, 0, 0) < 100
            assert cache.stat().st_mtime_ns == cache_time
            print("PASS retry reused verified package", flush=True)
            with cache.open("r+b") as stream:
                stream.write(b"XX")
            ui.SendMessageW(local, 0x00F5, 0, 0)
            ui.SendMessageW(button, 0x00F5, 0, 0)
            while not ui.IsWindowEnabled(button):
                if time.monotonic() >= end:
                    raise TimeoutError(text(label))
                time.sleep(.2)
            assert text(label).startswith("Arquivo incompleto") and not cache.exists(), text(label)
            print("PASS tampered cache refused and deleted", flush=True)
            ui.PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
            assert proc.wait(timeout=10) == 0
        finally:
            if proc.poll() is None:
                proc.kill()

    install = json.loads((dest / "nightmare-install.json").read_text(encoding="utf-8"))
    assert install["versao"] == "0.1.0-local16"
    assert install["pacote_sha256"] == "7e108d386c183d410fb6bf3271118bef59f024235966be8bfdc5db2ac4d05cfe"
    assert (dest / "data/nightmare-setup.txt").read_text().strip() == "key"
    assert (dest / "data/nightmare-setup.log").is_file()
    assert (dest / "Jogar SOTN Nightmare.bat").is_file()
    assert (dest / "Nightmare-v01.ico").is_file()
    desktop = ctypes.create_unicode_buffer(260)
    assert ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, desktop) == 0
    assert (Path(desktop.value) / "Nightmare Edition.lnk").is_file()
    print("PASS online assistant, download, installation, shortcut and missing-disc feedback")


if __name__ == "__main__":
    check()
