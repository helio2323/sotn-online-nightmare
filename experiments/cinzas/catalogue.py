"""Campaign catalogue shared by the launcher and the offline planner."""

import json
from functools import lru_cache
from pathlib import Path

from . import combat, reflection, ritual, wing_combat, wings, scene, jardineira

HERE = Path(__file__).parent
TILES = HERE / "tiles"
GARDEN = json.loads((HERE / "atlas.json").read_text(encoding="utf8"))["rooms"]
ROOMS = GARDEN + wings.ROOMS
AREAS = (
    ("Jardim das Cinzas", 1, "Entrada ou Laboratório", "Acenda as árvores 04, 06 e 11."),
    ("Arquivo das Molduras", 13, "Biblioteca ou Torre do Relógio", "Ative as estantes 14, 16 e 18."),
    ("Aqueduto dos Afogados", 21, "Cavernas ou Muralha Externa", "Abra as válvulas 24, 25 e 23."),
    ("Aldeia sem Amanhã", 29, "Retrato na sala 19 do Arquivo", "Resgate 31, 33 e 34. A praça guarda os resgates."),
    ("Observatório do Eclipse", 37, "Torre de Menagem", "Lente, contrapeso e anéis 39, 40 e 42."),
)
NAMES = (
    ("Lírio Voraz", "Mariposa Fúnebre", "Vigia de Bronze", "Jardineira Cega"),
    ("Máscara Alada", "Escriba", "Grimório", "Restaurador"),
    ("Arraia", "Mergulhador", "Anêmona", "Barqueiro de Chumbo"),
    ("Corvo", "Sacristão", "Sino Errante", "Carrilhoneiro"),
    ("Estrela", "Astrólogo", "Engrenagem", "Astrônomo Cego"),
)
KINDS = ((0, 1, 2, 3), (1, 2, 4, 3))


@lru_cache(None)
def layout(i, reverse=False):
    r = ROOMS[i - 1]
    assert r["id"] == i
    if i > 12:
        return wings.reverse(r) if reverse else r
    trees = ritual.INVERTED if reverse else ritual.TREES
    return dict(reflection.invert(r) if reverse else r, sites=[trees[i]] if i in trees else [])


def texture(room):
    if "zone" in room:
        return wings.texture(room)
    raw = (TILES / f"{room['id']}.tiles").read_bytes()
    if room.get("inverted"):
        return reflection.turn(raw, room["id"], room["w"], room["h"])
    return raw


def stats(area, kind, players, reverse):
    if area:
        return wing_combat.stats(area - 1, kind, players, reverse)
    return combat.stats(kind, players, reverse)


def sheet(index):
    if index < 2:
        return (TILES / ("lirio.4bpp", "actors.4bpp")[index]).read_bytes()
    return wings.bank(f"actors{index - 2}.4bpp")


def palette(raw, offset, transparent=False):
    colors = []
    for j in range(offset, offset + 32, 2):
        c = raw[j] | raw[j + 1] << 8
        colors.append(bytes([(c >> shift & 31) * 255 // 31 for shift in (0, 5, 10)] + [255]))
    if transparent:
        colors[0] = bytes(4)
    return [colors[k & 15] + colors[k >> 4] for k in range(256)]


def actor(area, kind, frame=0):
    if area or kind:
        index = area*4+KINDS[bool(area)].index(kind)
        if index == 3:
            w, h = jardineira.WIDTH, jardineira.HEIGHT
            begin = jardineira.FX_END + frame*jardineira.STRIDE
            pal = jardineira.bank()[-32:]
            data = jardineira.bank()[begin:begin+jardineira.STRIDE]
        else:
            w, h = scene.DIMENSIONS[index]
            pal, data = scene.ensemble()[index, frame]
        pairs = palette(pal, 0, True)
        return b"".join(pairs[c] for c in data), (w, h)
    else:
        u, v, w, h = ((0, 0, 64, 56), (0, 0, 48, 31), (48, 0, 46, 59), (96, 0, 105, 94))[kind]
        raw, pal, start = sheet(int(kind > 0)), max(0, kind - 1), 128 if kind else 32
    pairs = palette(raw, pal * 32, True)
    rows = []
    for y in range(v, v + h):
        off = start + 128 * y + u // 2
        rows.append(b"".join(pairs[c] for c in raw[off:off + (w + 1) // 2])[:4 * w])
    return b"".join(rows), (w, h)


def background(room):
    raw = texture(room)
    w, h = room["w"], room["h"]
    count = w * h * 256
    tables = {k: palette(raw, count + 32 * k) for k in set(raw[:count])}
    pieces = []
    for y in range(h * 256):
        row = count + 8192 + (y % 256) * 512 + (y // 256) * w * 128
        start = (y // 16) * w * 16
        for x in range(w * 16):
            pairs = tables[raw[start + x]]
            off = row + 8 * x
            pieces.extend(pairs[k] for k in raw[off:off + 8])
    return b"".join(pieces), (w * 256, h * 256)
