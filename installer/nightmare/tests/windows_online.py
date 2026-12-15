"""Exercise the public Win32 assistant on a disposable Windows runner without game data."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

URL = "https://vmi2988659.contaboserver.net/nightmare/beta-v0.1-r8/Nightmare-Windows.exe"
SHA256 = "7e6ed069c51d5f6f9c8abfaa406466f6ebf0e9808119bddf283727162591d580"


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
            assert previous == 100 and text(button) == "Abrir pasta"
            assert text(label).startswith("Falta conferir: PS1 Saturn PSP.")
            ui.PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
            assert proc.wait(timeout=10) == 0
        finally:
            if proc.poll() is None:
                proc.kill()

    install = json.loads((dest / "nightmare-install.json").read_text(encoding="utf-8"))
    assert install["versao"] == "0.1.0-local15"
    assert install["pacote_sha256"] == "85ec32d9bbf2b06c74ebf6a93e1080469f5a270ebfeea5a63d9cab3fa6022dd4"
    assert (dest / "data/nightmare-setup.txt").read_text().strip() == "missing PS1 Saturn PSP"
    assert (dest / "data/nightmare-setup.log").is_file()
    assert (dest / "Jogar SOTN Nightmare.bat").is_file()
    assert (dest / "Nightmare-v01.ico").is_file()
    desktop = ctypes.create_unicode_buffer(260)
    assert ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, desktop) == 0
    assert (Path(desktop.value) / "Nightmare Edition.lnk").is_file()
    print("PASS online assistant, download, installation, shortcut and missing-disc feedback")


if __name__ == "__main__":
    check()
