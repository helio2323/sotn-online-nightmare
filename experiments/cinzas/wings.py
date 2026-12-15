"""Routes and co-op rules for the four wings. Each has three sites and a boss."""

import json
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).parent
ROOMS = json.loads((HERE / "wings.json").read_text(encoding="utf8"))
BOSSES = (20, 28, 36, 44)
AWARDS = (8, 128, 2048, 32768)
OPPOSITE = {"l":"r", "r":"l", "u":"d", "d":"u"}


@lru_cache(maxsize=12)
def bank(name):
    with ZipFile(HERE / "tiles/wings.pack") as z:
        return z.read(name)


def reverse(r):
    w, n = r["w"] * 256, r["w"] * 16
    return dict(
        r,
        inverted=True,
        doors=[(OPPOSITE[s], x if s in "lr" else w - x, to) for s, x, to in r["doors"]],
        links=[dict(a, x=w - a["x"]) for a in r["links"]],
        sites=[(w - x, y, k) for x, y, k in r["sites"]],
        enemies=[(k, w - x, y) for k, x, y in r["enemies"]],
        ramps=[(n - x - k, y, k, -d) for x, y, k, d in r["ramps"]],
        blocks=[(n - x - k, y, k) for x, y, k in r["blocks"]],
        platforms=[(n - x - k, y, k) for x, y, k in r["platforms"]],
    )


def texture(r):
    return bank(str(r["id"] + 100 * bool(r.get("inverted"))) + ".tiles")


def missing(zone, seals):
    goals = [1 << (zone * 4 + j) for j in range(3)]
    if zone == 3:
        goals.extend(AWARDS[:2])
    return [bit for bit in goals if not bit & seals]


def site(r, x, y):
    for tx, ty, bit in r["sites"]:
        if abs(x - tx) <= 36 and abs(y - ty) <= 76:
            return bit << (4 * r["zone"])
    return 0


def landing(r):
    for side, x, dest in r["doors"]:
        if isinstance(dest, str):
            return x
    raise ValueError(r["name"])


def door(r, x, y, buttons):
    if abs(x - landing(r)) > 34 or y < 156:
        return False
    return bool(buttons & (0x1000 if r.get("inverted") else 0x4000))


def allowed(dest, seals):
    return dest not in BOSSES or not missing(BOSSES.index(dest), seals)


LABELS = ("ARQUIVO", "AQUEDUTO", "ALDEIA", "OBSERVATORIO")
SITE_NAMES = ("ESTANTE", "VALVULA", "MEMORIA", "ANEL")
REWARDS = ("LENTE DE PRATA", "CONTRAPESO", "CARTA DE LISA", "ECLIPSE")
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/:-^v"


def sill(r):
    """Walk to the far side of the raised picture frame."""
    x = r["links"][0]["x"]
    return (1 if r.get("inverted") else -1), ((x//16 - 3, 10 if r["id"] == 29 else 11, 6),)


def hint(r, x, y, seals, clock):
    zone = r["zone"]
    if r["id"] in BOSSES and seals & AWARDS[zone]:
        return REWARDS[zone]
    active = site(r, x, y)
    if active:
        count = ((seals >> (4 * zone)) & 7).bit_count()
        return f"{'OK' if active & seals else '^'} {SITE_NAMES[zone]} {count}/3"
    for link in r["links"]:
        if abs(x - link["x"]) < 42:
            target = {15: "PRESENTE", 16: "PASSADO", 29: "ALDEIA", 19: "ARQUIVO"}
            if link["to"] in (19, 29):
                return "SUBA E SIGA " + ("DIREITA" if r.get("inverted") else "ESQUERDA")
            return "^ " + target[link["to"]]
    for s, u, dest in r["doors"]:
        delta = x if s == "l" else r["w"] * 256 - x if s == "r" else abs(u - x)
        if delta > 50:
            continue
        if isinstance(dest, str):
            if r.get("origin") != r["id"] and not seals & AWARDS[zone]:
                return "VENCA O CHEFE"
            return "SAIDA DIREITA" if r.get("inverted") else "SAIDA ESQUERDA"
        if dest in BOSSES:
            if not allowed(dest, seals):
                if zone == 3 and not seals & AWARDS[0]:
                    return "FALTA A LENTE"
                if zone == 3 and not seals & AWARDS[1]:
                    return "FALTA CONTRAPESO"
                return f"FALTA {len(missing(zone, seals))}/3"
            return "CHEFE"
        if s in "ud":
            return ("^" if s == "u" else "v") + " ELEVADOR"
    if clock < 95:
        return LABELS[zone] + f"  {r['id'] - 12 - zone * 8:02}"
    return ""


def ribbon(scene, text):
    if not text or scene.count + len(text) + 1 > 60:
        return
    left = 128 - len(text) * 3
    scene.quad(
        left - 4,
        37,
        202,
        132,
        6,
        7,
        pal=-1,
        page=12,
        z=177,
        width=8 + 6 * len(text),
        height=13,
    )
    for j, ch in enumerate(text):
        if ch == " ":
            continue
        i = ALPHABET.index(ch)
        u, v = (
            (160 + i % 8 * 6, i // 8 * 7)
            if i < 36
            else (184 + i % 4 * 6, 97 + (i - 36) // 4 * 7)
        )
        scene.quad(
            left + j * 6,
            40,
            u,
            v,
            6,
            7,
            pal=-1,
            page=12,
            z=178,
            width=6,
            height=7,
            light=170,
        )
