"""Fetch the pinned Nightmare inputs from MinIO. Only verified files reach the builder."""
import errno
import hashlib
import http.client
import os
import shutil
import time
import urllib.error
import urllib.request
from contextlib import suppress

from link.tls import context

BASE = "https://s3.viralshortsai.com.br/sotn-nightmare/disc-v1/"
CHUNK = 1024 * 1024


def _offset(part, size):
    if part.is_symlink() or (part.exists() and (not part.is_file() or part.stat().st_nlink > 1)):
        raise ValueError("Arquivo temporário inseguro")
    if not part.exists():
        return 0
    have = part.stat().st_size
    if have > size:
        part.unlink()
        return 0
    return have


def _transfer(part, filename, size, digest, update):
    have = _offset(part, size)
    update(have)
    if have < size:
        request = urllib.request.Request(BASE + filename, headers={"User-Agent": "SOTN-Nightmare/0.1"})
        if have:
            request.add_header("Range", f"bytes={have}-")
        with urllib.request.urlopen(request, timeout=60, context=context()) as response:
            if response.geturl() != request.full_url:
                raise ValueError("Redirecionamento inesperado")
            if response.status == 200:
                have = 0  # A proxy ignored Range. Restart instead of appending a full image.
            elif response.status != 206 or response.headers.get("Content-Range") != f"bytes {have}-{size-1}/{size}":
                raise ValueError("Intervalo HTTP incompatível")
            if response.headers.get("Content-Length") != str(size - have):
                raise ValueError("Tamanho HTTP incompatível")
            with part.open("ab" if have else "wb") as f:
                while have < size:
                    chunk = response.read(min(CHUNK, size - have))
                    if not chunk:
                        raise ConnectionError("Transferência interrompida")
                    f.write(chunk)
                    have += len(chunk)
                    update(have)
    with part.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            part.unlink()
            raise ValueError("SHA-256 incompatível")


def fetch(spec, missing, tmp, found, progress):
    cache = tmp.parent / ".nightmare-downloads"
    cache.mkdir(exist_ok=True)
    if cache.is_symlink() or getattr(cache, "is_junction", lambda: False)():
        raise ValueError("Pasta temporária inválida")
    parts = {k: cache / (spec[k][0] + ".part") for k in missing}
    total = sum(spec[k][1] for k in missing)
    remaining = total - sum(_offset(parts[k], spec[k][1]) for k in missing)
    if shutil.disk_usage(cache).free < 2700000000 + remaining:
        return "space"
    done = 0
    for slot in missing:
        filename, size, digest = spec[slot]
        part = parts[slot]

        def update(n):
            if progress:
                progress(done + n, total, f"Baixando {slot} {100*n//size}%")

        for attempt in range(1, 4):
            try:
                _transfer(part, filename, size, digest, update)
                break
            except (OSError, http.client.HTTPException, ValueError) as exc:
                if getattr(exc, "errno", None) == errno.ENOSPC:
                    raise
                reason = f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else (
                    str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
                if progress:
                    progress(done, total, f"{slot} tentativa {attempt}/3 {reason}")
                if attempt == 3:
                    return "download " + slot
                time.sleep(attempt)
        target = tmp / filename
        target.unlink(missing_ok=True)  # a rejected local file may have left an incomplete copy
        try:
            os.link(part, target)
        except OSError:  # e.g. exFAT, no hard links
            shutil.copyfile(part, target)
        found[slot] = target
        done += size
        if progress:
            progress(done, total, f"Baixando {slot} SHA-256 OK")
    return None


def cleanup(data, spec):
    cache = data / ".nightmare-downloads"
    if not cache.is_dir() or cache.is_symlink() or getattr(cache, "is_junction", lambda: False)():
        return
    for filename, _, _ in spec.values():
        with suppress(OSError):
            (cache / (filename + ".part")).unlink()
    with suppress(OSError):
        cache.rmdir()
