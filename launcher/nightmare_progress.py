"""Overall progress for both the native installer and the launcher, with a local diagnostic log."""
import os
import shutil
import sys
import threading
import time
from contextlib import suppress

import paths

# Approximate shares of a full build, measured on Ultimate 1.5. The builder supplies
# independent counters, including 0/0 for expensive stages with no measurable total.
STEPS = {
    "scan": (1, 1, "Procurando discos"),
    "existing": (2, 9, "Verificando Ultimate existente"),
    "tools": (10, 10, "Preparando ferramentas"),
    "Ultimate's builder (v1.5)": (10, 13, "Baixando ferramenta do Ultimate"),
    "Node.js": (13, 14, "Baixando Node.js"),
    "Applying the patch to your PS1 disc": (15, 18, "Aplicando patch do PS1"),
    "Checking the patched disc": (18, 21, "Conferindo patch do PS1"),
    "Converting the the horse ride's sounds": (21, 22, "Sons da introdução"),
    "Converting the Saturn Maria HUD": (45, 45, "Interface da Maria"),
    "Converting the castle map": (45, 45, "Mapa do castelo"),
    "Converting the PSP English script": (52, 52, "Textos do PSP"),
    "Converting the Saturn equipment icons": (52, 52, "Ícones do Saturn"),
    "Converting the Saturn title portraits": (54, 54, "Retratos do Saturn"),
    "Converting the Saturn Maria": (55, 55, "Montando Maria"),
    "Converting the Saturn items, enemies and props": (55, 55, "Itens e inimigos do Saturn"),
    "Converting the Saturn weapons": (56, 56, "Equipamentos do Saturn"),
    "Converting the Saturn stage sounds": (22, 27, "Sons das fases do Saturn"),
    "Converting the Saturn bestiary pictures": (27, 28, "Imagens do bestiário"),
    "Converting the PSP player voices": (28, 29, "Vozes do PSP"),
    "Converting the PSP stage and familiar sounds": (29, 41, "Sons das fases e familiares"),
    "Converting the Saturn Maria's voice and sounds": (41, 42, "Maria do Saturn"),
    "Converting the PSP Maria's voice": (42, 44, "Maria do PSP"),
    "Converting the Saturn Maria boss sounds": (44, 45, "Sons da Maria do Saturn"),
    "Converting the Underground Garden": (45, 46, "Underground Garden"),
    "Converting the Cursed Prison": (46, 47, "Cursed Prison"),
    "Converting the Hell Garden": (47, 48, "Hell Garden"),
    "Converting the Soul Prison": (48, 49, "Soul Prison"),
    "Converting the Saturn rooms in PS1 stages": (49, 50, "Salas do Saturn"),
    "Converting the PSP Maria boss sounds": (50, 52, "Sons da Maria do PSP"),
    "Converting the Saturn room links in PS1 stages": (52, 54, "Passagens do Saturn"),
    "Converting the Saturn Maria boss data": (54, 55, "Dados da Maria"),
    "Converting the Richter's Saturn coat": (55, 56, "Richter do Saturn"),
    "Converting the Saturn music": (56, 75, "Músicas do Saturn"),
    "Converting the PSP fairy song": (75, 76, "Canção da fada"),
    "Converting the PSP and Japanese voices": (76, 90, "Vozes do PSP e japonesas"),
    "Checking the finished disc": (90, 92, "Conferindo disco montado"),
    "Checking SOTN Ultimate": (92, 93, "Conferindo Ultimate 1.5"),
    "Adding co-op": (93, 95, "Aplicando cooperativo"),
    "checksum": (95, 96, "Verificando SHA-256 final"),
    "characters": (96, 97, "Preparando personagens"),
    "fallback": (97, 98, "Preparando disco cooperativo"),
    "save": (99, 99, "Salvando configuração"),
    "ready": (100, 100, "Nightmare Edition pronta"),
}


class Progress:
    def __init__(self, callback):
        self.callback = callback
        self.start = self.changed = time.monotonic()
        self.last = self.start - 10
        self.percent = 0
        self.downloading = False
        self.detail = ""
        self.log = paths.data_dir() / "nightmare-setup.log"
        self.stop = threading.Event()
        self.lock = threading.Lock()

    def note(self, message):
        with suppress(OSError):
            with self.log.open("a", encoding="utf-8") as out:
                stamp = time.strftime("%Y-%m-%d %H:%M:%S")
                elapsed = int(time.monotonic() - self.start)
                print(f"{stamp} pid={os.getpid()} +{elapsed}s {message}", file=out)

    def __enter__(self):
        with suppress(OSError):
            if self.log.exists() and self.log.stat().st_size > 1024 * 1024:
                self.log.replace(self.log.with_suffix(".previous.log"))
        self.note(f"inicio sistema={sys.platform} python={sys.version.split()[0]}")
        with suppress(OSError):
            self.note(f"livres_MB={shutil.disk_usage(self.log.parent).free // 1000000}")
        self(0, 0, "scan")
        self.worker = threading.Thread(target=self.heartbeat, daemon=True)
        self.worker.start()
        return self

    def heartbeat(self):
        while not self.stop.wait(15):
            with self.lock:
                age = int(time.monotonic() - self.changed)
                self.note(f"{self.percent}% aguardando atualização há {age}s | {self.detail}")

    def __exit__(self, *_):
        self.stop.set()
        self.worker.join()

    def __call__(self, done, total, step):
        start, end, title = STEPS.get(step, (0, 0, step[:40]))
        if step.startswith("Disco "):
            start, end = 2, 9
        if step.startswith("Baixando "):
            title = step[:48]  # Keep the verified source visible even for Saturn.
            self.downloading = True
            start, end = 10, 45
        elif self.downloading and start >= 10:
            start = 45 + (start - 10) * 55 // 90
            end = 45 + (end - 10) * 55 // 90
        frac = max(0, min(1, done / total)) if total else 0
        count = f" ({done}/{total})" if 0 < total < 10000 else ""
        pct = max(self.percent, start + int((end - start) * frac))
        detail = title + count
        now = time.monotonic()
        with self.lock:
            if self.detail == detail and self.percent == pct:
                return
            changed_stage = getattr(self, "stage", None) != step
            self.stage, self.detail, self.percent, self.changed = step, detail, pct, now
            if changed_stage or now - self.last >= 2 or pct == 100:
                self.last = now
                self.note(f"{pct}% {detail} | {done}/{total}")
                # Atomic snapshot for the small Win32 installer, never a user-supplied path.
                with suppress(OSError):
                    paths.write_atomic(self.log.with_name("nightmare-progress.txt"),
                                       f"{pct} {detail}\n".encode("utf-8"))
        if self.callback:
            self.callback(pct, 100, detail)

    def finish(self, status):
        if status == "ready":
            self(1, 1, "ready")
        self.note("resultado=" + status)
