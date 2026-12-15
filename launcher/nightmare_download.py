"""Fetch the pinned Nightmare inputs from Google Drive or MinIO. Only verified files reach the builder."""
import errno
import hashlib
import http.client
import os
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import ExitStack, contextmanager, suppress
from html.parser import HTMLParser

from link.tls import context

BASE = "https://s3.viralshortsai.com.br/sotn-nightmare/disc-v1/"
CHUNK = 1024 * 1024
DRIVE_ENDPOINT = "https://drive.usercontent.google.com/download"
# Also compiled into the manual download buttons by online/build.py.
DRIVE = {
    "PS1": ("PlayStation", "https://drive.google.com/file/d/1QePZ33B6C2Ms3qTHvYrYiOGRiLyYhP3r/view?usp=drivesdk"),
    "Saturn": ("Saturn", "https://drive.google.com/file/d/1PgNiR04iOMwnp-ocg4JFX2MolJ8UiVzk/view?usp=drivesdk"),
    "PSP": ("PSP", "https://drive.google.com/file/d/1iagOaNLHAdKOhNI6pZkhFFY0ktq5G8Zi/view?usp=drivesdk"),
}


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


class _DriveForm(HTMLParser):
    """Read the public large-file confirmation, never a login or a quota page."""
    def __init__(self):
        super().__init__()
        self.params = {}
        self.active = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "form":
            self.active = (fields.get("id") == "download-form" and
                           fields.get("action") == DRIVE_ENDPOINT and
                           (fields.get("method") or "get").lower() == "get")
            if self.active:
                self.params.clear()
        if tag == "input" and self.active and fields.get("type") == "hidden":
            name = fields.get("name")
            if name in ("id", "export", "confirm", "uuid") and fields.get("value"):
                self.params[name] = fields["value"]

    def handle_endtag(self, tag):
        if tag == "form":
            self.active = False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _drive_open(request):
    opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=context()))
    return opener.open(request, timeout=18)


@contextmanager
def _media(filename, have, drive_id):
    headers = {"User-Agent": "SOTN-Nightmare/0.1"}
    if have:
        headers["Range"] = f"bytes={have}-"
    params = {"id": drive_id, "export": "download"}
    with ExitStack() as stack:
        for attempt in range(2):
            url = DRIVE_ENDPOINT + "?" + urllib.parse.urlencode(params) if drive_id else BASE + filename
            request = urllib.request.Request(url, headers=headers)
            response = stack.enter_context(_drive_open(request) if drive_id else
                                           urllib.request.urlopen(request, timeout=60, context=context()))
            if response.geturl() != url:
                raise ValueError("Redirecionamento inesperado")
            if "text/html" not in response.headers.get("Content-Type", "").lower():
                yield response
                return
            if not drive_id or attempt or response.status != 200:
                raise ValueError("Página inesperada")
            page = response.read(65537)
            if len(page) > 65536 or filename.encode() not in page:
                raise ValueError("Drive indisponível")
            form = _DriveForm()
            form.feed(page.decode("utf-8", errors="replace"))
            form.close()
            params = form.params
            if (params.get("id") != drive_id or params.get("export") != "download" or
                    not params.get("confirm")):
                raise ValueError("Drive indisponível")


def _transfer(part, filename, size, digest, update, drive_id):
    have = _offset(part, size)
    update(have)
    if have < size:
        with _media(filename, have, drive_id) as response:
            if response.status == 200:
                if drive_id and have:
                    raise ValueError("Sem suporte à retomada")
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
                progress(done + n, total, f"Baixando {slot} {100*n//size}% · {source}")

        # A failure affects this file only. Both origins serve the exact same bytes.
        first_attempt = 0 if os.environ.get("NIGHTMARE_SOURCE") == "automatic" else 1
        for attempt in range(first_attempt, 4):
            source = "Google Drive" if attempt == 0 else "VPS"
            if _offset(part, size) == size:
                source = "cache"
            drive_id = DRIVE[slot][1].split("/d/")[1].split("/")[0] if source == "Google Drive" else None
            try:
                _transfer(part, filename, size, digest, update, drive_id)
                break
            except (OSError, http.client.HTTPException, ValueError) as exc:
                if getattr(exc, "errno", None) == errno.ENOSPC:
                    raise
                if isinstance(exc, urllib.error.HTTPError):
                    reason = f"HTTP {exc.code}"
                    exc.close()
                else:
                    reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
                if progress:
                    note = f"{slot} Drive → VPS · {reason}" if drive_id else (
                        f"{slot} VPS {attempt}/3 · {reason}")
                    progress(done + _offset(part, size), total, note)
                if attempt == 3:
                    return "download " + slot
                if not drive_id:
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
            progress(done, total, f"Baixando {slot} SHA-256 OK · {source}")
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
