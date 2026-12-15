"""Exercise the public Win32 assistant on a disposable Windows runner with clean online and offline modes."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

URL = "https://s3.viralshortsai.com.br/sotn-nightmare/beta-v0.1-r15.1/Nightmare-Windows.exe"
SHA256 = "64241832023bfe5375aa84ae1516a6f8c840c108ce0a869024b525f1c57416e7"


def check():
    assert os.environ.get("GITHUB_ACTIONS") == "true" and os.name == "nt"
    offline = os.getenv("NIGHTMARE_OFFLINE") == "1"
    root = Path(os.environ["RUNNER_TEMP"])
    package = root / "assistant.exe"
    dest = root / ("Testes offline" if offline else "Nightmare instalação online")
    assert not dest.exists()
    urllib.request.urlretrieve(URL, package)
    assert hashlib.sha256(package.read_bytes()).hexdigest() == SHA256
    ui = ctypes.windll.user32

    def text(handle):
        buf = ctypes.create_unicode_buffer(512)
        ui.SendMessageW(handle, 0x000D, len(buf), ctypes.byref(buf))  # WM_GETTEXT
        return buf.value

    def click(control):
        ui.SendMessageW(control, 0x00F5, 0, 0)

    def preview(name):
        # Print only this test process's client area. Do not capture the desktop.
        if not os.environ.get("NIGHTMARE_PREVIEW"):
            return
        import struct
        gdi = ctypes.windll.gdi32
        rect = (ctypes.c_long * 4)()
        assert ui.GetClientRect(window, rect)
        w, h = rect[2], rect[3]
        screen = ui.GetDC(window)
        dc = gdi.CreateCompatibleDC(screen)
        bitmap = gdi.CreateCompatibleBitmap(screen, w, h)
        assert screen and dc and bitmap
        try:
            previous = gdi.SelectObject(dc, bitmap)
            assert ui.PrintWindow(window, dc, 1)
            gdi.SelectObject(dc, previous)
            raw = ctypes.create_string_buffer(w * h * 4)
            header = struct.pack("<IiiHHIIiiII", 40, w, h, 1, 32, 0, len(raw), 0, 0, 0, 0)
            info = ctypes.create_string_buffer(header)
            assert gdi.GetDIBits(dc, bitmap, 0, h, raw, info, 0) == h
            output = root / "wizard"
            output.mkdir(exist_ok=True)
            bmp = struct.pack("<2sIHHI", b"BM", 54 + len(raw), 0, 0, 54)
            (output / (name + ".bmp")).write_bytes(bmp + header + raw.raw)
        finally:
            gdi.DeleteObject(bitmap)
            gdi.DeleteDC(dc)
            ui.ReleaseDC(window, screen)

    def wait_for(condition, seconds=60):
        deadline = time.monotonic() + seconds
        while not condition():
            if time.monotonic() >= deadline:
                raise TimeoutError([text(ui.GetDlgItem(window, num)) for num in [12, 14, 30, 31, 32]])
            time.sleep(.25)

    # The browser is external to the assistant. Use identical test inputs from
    # the mirror to exercise detection without relying on an interactive login.
    manual = not offline and os.getenv("NIGHTMARE_TEST_MANUAL") == "yes"
    if manual:
        imports = dest / "Importar"
        imports.mkdir(parents=True)
        downloads = Path.home() / "Downloads"
        downloads.mkdir(exist_ok=True)
        for name, target in [("SLUS-00067.bin", downloads / "Original (1).bin"),
                             ("T-9527G.bin", imports / "Saturn Japão.bin"),
                             ("ULUS-10277.iso", root / "aguardando.iso")]:
            assert not target.exists()
            urllib.request.urlretrieve("https://s3.viralshortsai.com.br/sotn-nightmare/disc-v1/" + name, target)
    with subprocess.Popen([str(package)]) as proc:
        try:
            end = time.monotonic() + (150 if offline else 1800)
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
            label = ui.GetDlgItem(window, 15)
            button = ui.GetDlgItem(window, 2)
            assert edit and bar and label and text(button) == "Avançar"
            ui.SendMessageW(edit, 0x000C, 0, ctypes.c_wchar_p(str(dest)))  # WM_SETTEXT
            assert text(edit) == str(dest)
            preview("01-folder")
            click(button)
            assert ui.IsWindowVisible(ui.GetDlgItem(window, 4))
            automatic = ui.GetDlgItem(window, 8)
            manual_button = ui.GetDlgItem(window, 17)
            links = [ui.GetDlgItem(window, i) for i in (20, 21, 22)]
            assert ui.SendMessageW(automatic, 0x00F0, 0, 0) == 1  # BM_GETCHECK
            assert ui.IsWindowEnabled(button) and text(button) == "Baixar e instalar"
            assert "Google Drive" in text(ui.GetDlgItem(window, 13)) and "VPS" in text(ui.GetDlgItem(window, 13))
            assert all(text(link) == "Baixar no Drive" and ui.IsWindowVisible(link) for link in links)
            if not manual:
                wait_for(lambda: "reutilizados" in text(ui.GetDlgItem(window, 14)))
                assert all(ui.IsWindowEnabled(link) for link in links)
                preview("02-automatic")
            click(manual_button)
            assert ui.SendMessageW(automatic, 0x00F0, 0, 0) == 0
            assert not ui.IsWindowEnabled(button)
            assert "Downloads" in text(ui.GetDlgItem(window, 13))
            if not manual:
                preview("03-manual")
                click(ui.GetDlgItem(window, 6))
                assert text(button) == "Avançar"
                click(button)
                assert not ui.IsWindowEnabled(button)
                click(automatic)
                assert ui.IsWindowEnabled(button) and text(button) == "Baixar e instalar"
                print("PASS default automatic, Drive links, manual validation and back", flush=True)
            else:
                wait_for(lambda: all(text(ui.GetDlgItem(window, i)) == "Validado" for i in [30, 31]))
                bad = imports / "ULUS-10277.iso"
                with bad.open("wb") as out:
                    out.truncate(1111359488)
                click(ui.GetDlgItem(window, 7))
                wait_for(lambda: text(ui.GetDlgItem(window, 32)) == "Arquivo incorreto")
                assert not ui.IsWindowEnabled(button)
                print("PASS corrupt PSP rejected at the correct size", flush=True)
                bad.unlink()
                (root / "aguardando.iso").rename(imports / "Meu jogo.iso")
                wait_for(lambda: ui.IsWindowEnabled(button))
                assert text(button) == "Instalar"
                assert all(text(ui.GetDlgItem(window, i)) == "Validado" for i in [30, 31, 32])
                print("PASS automatic detection, SHA-256 and corrected PSP without another click", flush=True)
            click(button)
            previous = 0
            while time.monotonic() < end:
                time.sleep(.2)
                finished = ui.IsWindowEnabled(button)
                current = ui.SendMessageW(bar, 0x0408, 0, 0)  # PBM_GETPOS
                assert previous <= current <= 100, text(label)
                if current > 0 and not previous:
                    preview("04-progress")
                if current > previous:
                    print(current, text(label).splitlines()[0], flush=True)
                previous = current
                if finished:
                    break
            else:
                raise TimeoutError(text(label))
            print("Win32", previous, text(label), flush=True)
            if not offline:
                report = dest / "data/nightmare-setup.log"
                if report.exists():
                    print(*report.read_text(encoding="utf8").splitlines()[-12:], sep="\n", flush=True)
                assert text(ui.GetDlgItem(window, 19)) == "100%"
                assert previous == 100 and text(button) == "Jogar agora", text(label)
            else:
                preview("05-recovery")
                assert text(ui.GetDlgItem(window, 19)) == str(previous) + "%"
                assert 0 < previous < 100 and text(button) == "Retomar instalação"
                assert text(label).startswith("Aplicativo instalado. Faltam PS1 Saturn PSP.")
                assert (dest / "data/nightmare-setup.txt").read_text().strip() == "missing PS1 Saturn PSP"
                cache, = Path(os.environ["TEMP"]).glob("Nightmare-*/setup.exe")
                cache_time = cache.stat().st_mtime_ns
                assert ui.IsWindowEnabled(ui.GetDlgItem(window, 4))
                assert ui.IsWindowEnabled(ui.GetDlgItem(window, 5))
                ui.SendMessageW(button, 0x00F5, 0, 0)
                while not ui.IsWindowEnabled(button):
                    if time.monotonic() >= end:
                        raise TimeoutError(text(label))
                    time.sleep(.2)
                print("Win32 retry", text(label), flush=True)
                assert text(label).startswith("Aplicativo instalado. Faltam PS1 Saturn PSP.")
                assert ui.SendMessageW(bar, 0x0408, 0, 0) < 100
                assert cache.stat().st_mtime_ns == cache_time
                print("PASS retry reused verified package", flush=True)
                with cache.open("r+b") as stream:
                    stream.write(b"XX")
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
    assert install["versao"] == "0.1.0-local20"
    assert install["pacote_sha256"] == "cf079ed29077970c100ec53676d560c9e753179ec20e43f30bc69c1d94b073b3"
    assert (dest / "data/nightmare-setup.txt").read_text().strip() == ("missing PS1 Saturn PSP" if offline else "ready")
    assert (dest / "data/nightmare-setup.log").is_file()
    assert (dest / "Jogar SOTN Nightmare.bat").is_file()
    if offline:
        print("PASS offline diagnostic and retry")
        return
    log = (dest / "data/nightmare-setup.log").read_text(encoding="utf8")
    for slot in ("PS1", "Saturn", "PSP"):
        if manual:
            assert f"Baixando {slot}" not in log
        else:
            assert f"Baixando {slot} 0% · Google Drive" in log
            final = next(line for line in log.splitlines() if f"Baixando {slot} SHA-256 OK" in line)
            assert ("Google Drive" in final or ("VPS" in final and f"{slot} Drive → VPS" in log))
            print("PASS", final, flush=True)
    assert (dest / "Nightmare-v01.ico").is_file()
    desktop = ctypes.create_unicode_buffer(260)
    assert ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, desktop) == 0
    assert (Path(desktop.value) / "Nightmare Edition.lnk").is_file()
    print("PASS", "manual" if manual else "automatic", "installation, shortcut and game ready", flush=True)
    test = Path(__file__).with_name("windows_play.py").resolve()
    subprocess.run([str(dest / "python/python.exe"), "-I", "-B", "-X", "utf8", str(test)],
                   cwd=dest, check=True, timeout=420)


if __name__ == "__main__":
    check()
