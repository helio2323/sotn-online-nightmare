"""Nightmare launcher. Focus, new-game defaults and saved discs are independent."""

import json
from functools import lru_cache
from pathlib import Path

import pygame as pg

from ..theme import _hide

ART = Path(__file__).resolve().parents[2] / "assets" / "nightmare"
GOLD, PAPER, DIM = "#f4ca86", "#fff2d8", "#c5bfd8"
MINT, DARK, RULE = "#8cf4d4", "#0b0819", "#795470"


@lru_cache(None)
def font(size, face):
    pg.font.init()
    name = "georgia,timesnewroman,dejavuserif" if face == "title" else "arial,dejavusans"
    return pg.font.SysFont(name, size, bold=face == "bold")


def label(s, word, x, y, size=11, color=PAPER, face="bold", limit=460, right=False):
    f = font(size, face)
    word = _hide(str(word))
    if f.size(word)[0] > limit:
        while word and f.size(word + "...")[0] > limit:
            word = word[:-1]
        word += "..."
    ink = f.render(word, True, color)
    s.blit(ink, (x - ink.get_width() if right else x, y))


@lru_cache(None)
def image(name):
    return pg.image.load(str(ART / (name + ".png")))


@lru_cache(None)
def sky():
    s = pg.transform.smoothscale(image("eclipse"), (480, 320))
    veil = pg.Surface((480, 270), pg.SRCALPHA)
    for x in range(290):
        pg.draw.line(veil, (6, 4, 19, max(0, 218 - max(0, x - 125) * 2)), (x, 0), (x, 269))
    s.blit(veil, (0, 0))
    return s


def box(s, rect, active=False):
    x, y, w, h = rect
    pg.draw.rect(s, "#591a3c" if active else "#100d22", rect)
    pg.draw.rect(s, GOLD if active else RULE, rect, 1)
    for a, dx in ((x, 1), (x + w - 1, -1)):
        for b, dy in ((y, 1), (y + h - 1, -1)):
            pg.draw.lines(s, GOLD, False, [(a + dx * 5, b), (a, b), (a, b + dy * 4)])


def diamond(s, x, y, color=GOLD):
    pg.draw.polygon(s, color, [(x - 4, y), (x, y - 4), (x + 4, y), (x, y + 4)])
    pg.draw.rect(s, DARK, (x - 1, y - 1, 3, 3))


def foot(m, keys, pad, extra=""):
    s = m.s
    pg.draw.rect(s, DARK, (0, 247, 480, 23))
    pg.draw.line(s, RULE, (0, 247), (479, 247))
    label(s, pad if m.device == "pad" else keys, 14, 253, 10, DIM, limit=311)
    label(s, extra, 466, 253, 10, GOLD, limit=136, right=True)


def saved_version(castle):
    if not castle:
        return "Sem partida salva"
    if (castle.info.get("rules") or {}).get("edition") == "nightmare":
        return "Nightmare Edition"
    return castle.info.get("mod") or ("Versão indisponível" if castle.info.get("disc") else "Co-op básico")


def default_id(settings):
    import library

    did = settings.get("nightmare_default")
    if "nightmare_default" in settings and (did is None or library.get(settings, did)):
        return did
    return next((g["id"] for g in library.discs(settings) if library.is_ultimate(g) and library.ready(g, None)), None)


def default_name(settings):
    import library

    disc = library.get(settings, default_id(settings))
    return library.name(disc) if disc else "Co-op básico"


LABELS = dict(
    solo="Solo",
    couch="Cooperativo local",
    online="Cooperativo online",
    discs="Discos",
    mods="Versões e mods",
    settings="Opções",
    atlas="Atlas do castelo",
    quit="Sair",
)


def draw_home(m, items, sel, version, note, castle, default, hover):
    s = m.s
    s.blit(sky(), (0, 0))
    label(s, "S Y M P H O N Y   O F   T H E   N I G H T", 20, 13, 9, GOLD)
    label(s, "Nightmare", 17, 20, 39, PAPER, "title")
    pg.draw.line(s, RULE, (19, 70), (192, 70))
    diamond(s, 106, 70)
    for i, (key, name, _) in enumerate(items):
        rect = (15, 81 + i * 20, 165, 19)
        m.hit(i, rect)
        if i == sel:
            box(s, rect, True)
            diamond(s, 26, rect[1] + 9)
        label(s, LABELS.get(key, name), 37, rect[1] + 3, 12, PAPER if i == sel else DIM, limit=140)
    box(s, (205, 153, 260, 86))
    label(s, "NOVO CASTELO", 217, 161, 9, GOLD)
    label(s, default, 217, 172, 15, MINT, "title", 232)
    pg.draw.line(s, RULE, (217, 193), (451, 193))
    label(s, "CONTINUAR", 217, 199, 9, GOLD)
    label(s, saved_version(castle), 452, 198, 10, DIM, limit=160, right=True)
    label(s, castle.info.get("name") or "Sem nome" if castle else "Crie seu primeiro castelo", 217, 213, 12, limit=227)
    foot(m, "↑ ↓  Navegar     Enter  Abrir", "Direcional   Navegar     A / ×   Abrir", note or f"Co-op   v{version}")
    for key, name, x in (("github", "GitHub", 198), ("discord", "Discord", 248)):
        label(s, name, x, 253, 10, PAPER if hover == key else DIM)
        m.hit(key, (x, 248, 48, 21))


def presets(m, rows, selected, default, preferred, current, latest):
    """Return the same row indices as options(), plus separate actions for changing the default."""
    s = m.s
    focus, first = selected, 0
    while True:
        for a in m.poll(raw=True):
            if a == "back":
                return None
            if isinstance(a, tuple):
                kind, value = a
                if kind == "event" and value.type == pg.DROPFILE:
                    return "drop", value.file
                if kind in ("click", "hover") and isinstance(value, int) and 0 < value < len(rows):
                    focus = value
                    if kind == "click":
                        a = "ok"
            if a in ("up", "down"):
                focus = (focus - 1 + (1 if a == "down" else -1)) % (len(rows) - 1) + 1
            if a == "ok":
                return "choose", focus
        m.begin("Mods")
        s.blit(sky(), (0, 0))
        label(s, "Versões e mods", 16, 9, 25, PAPER, "title")
        label(s, "Escolha a versão para as próximas partidas.", 17, 43, 11, DIM)
        box(s, (14, 62, 452, 46))
        label(s, "NOVOS CASTELOS", 25, 69, 9, GOLD)
        label(s, default, 25, 82, 14, MINT, "title", 200)
        pg.draw.line(s, RULE, (233, 70), (233, 99))
        label(s, "ÚLTIMO SAVE", 246, 69, 9, GOLD)
        label(s, saved_version(latest), 246, 82, 14, PAPER, "title", 205)
        first = max(1, min(max(first, focus - 3), focus))
        for k, row in enumerate(rows[first : first + 4], first):
            y = 115 + (k - first) * 25
            box(s, (14, y, 452, 24), k == focus)
            if k == focus:
                diamond(s, 25, y + 12)
            did = None if row["key"] == "plain" else row["key"]
            name = "Co-op básico" if not did else row["label"]
            label(s, "+  Criar versão" if did == "new" else name, 36, y + 5, 12, limit=193)
            if did != "new":
                if did == current:
                    label(s, "CARREGADO", 236, y + 6, 10, PAPER)
                if did == preferred:
                    label(s, "PADRÃO", 320, y + 6, 10, MINT)
                label(s, row["value"] or "0 saves", 453, y + 6, 10, DIM, right=True)
            m.hit(k, (14, y, 452, 24))
        box(s, (14, 218, 452, 23))
        label(s, "Cada save mantém sua versão. Para jogar online, usem a mesma versão.", 23, 223, 11, DIM)
        foot(m, "Enter  Abrir     Esc  Voltar", "A / ×  Abrir     B / ○  Voltar", f"{focus} / {len(rows) - 1}")
        m.show()


# Art studies only. Each room is a rectangle of map cells x, y, width, height.
GARDEN = json.loads((ART / "cinzas/atlas.json").read_text(encoding="utf8"))
AREAS = (
    (
        "jardim",
        "Jardim das Cinzas",
        "Entrada",
        "Laboratório",
        211,
        tuple(GARDEN["names"]),
        (34, 31, 59, 94),
        (0, 70, 0, 0),
        tuple((r["x"] - 2, r["y"] - 32, r["w"], r["h"]) for r in GARDEN["rooms"]),
        tuple(r["name"] for r in GARDEN["rooms"]),
    ),
    (
        "arquivo",
        "Arquivo das Molduras",
        "Biblioteca",
        "Torre do Relógio",
        200,
        ("Máscara alada", "Escriba de tinta", "Dama sem rosto", "O Restaurador"),
        (41, 37, 63, 90),
        (65, 0, 0, 0),
        (
            (0, 3, 2, 1),
            (2, 1, 1, 5),
            (3, 1, 3, 1),
            (3, 5, 3, 1),
            (6, 1, 1, 5),
            (7, 3, 3, 1),
            (8, 4, 1, 2),
            (8, 6, 3, 1),
            (10, 1, 1, 3),
            (9, 1, 1, 1),
            (11, 1, 4, 1),
            (11, 6, 3, 1),
        ),
        (
            "Depósito",
            "Escadaria",
            "Passado",
            "Presente",
            "Arquivo",
            "Quadro da aldeia",
            "Escada secreta",
            "Tinteiros",
            "Elevador",
            "Refúgio",
            "Saída",
            "Ateliê",
        ),
    ),
)
TABS = ("Cenário", "Mapa", "Bestiário")


@lru_cache(None)
def sprite(area, i):
    if area == 0:
        return image(f"cinzas/{i}")
    sheet = image(AREAS[area][0] + "-elenco")
    # The brush of the Restorer reaches past the centre of the lower strip.
    x, y = (690 if i % 2 else 0), (460 if i >= 2 else 0)
    cell = sheet.subsurface((x, y, 846 if x else 690, 564 if y else 460))
    crop = cell.subsurface(cell.get_bounding_rect(100))
    height = AREAS[area][6][i]
    small = pg.transform.smoothscale(
        crop.premul_alpha(), (round(crop.get_width() * height / crop.get_height()), height)
    )
    # Hard silhouette for native pixel scale. Recover straight colour after alpha-weighted sampling.
    for x in range(small.get_width()):
        for y in range(height):
            r, g, b, a = small.get_at((x, y))
            rgba = [min(255, round(v * 285 / a)) for v in (r, g, b)] + [255] if a >= 82 else (0, 0, 0, 0)
            small.set_at((x, y), rgba)
    return small


@lru_cache(None)
def backdrop(area):
    bg = pg.transform.smoothscale(image(AREAS[area][0]), (480, 270))
    bg.fill((175, 173, 199), special_flags=pg.BLEND_RGB_MULT)
    return bg


@lru_cache(None)
def garden_picture(room):
    pic = image("cinzas/Jardim")
    if room is None:
        return pg.transform.scale(pic, (248, 186))
    x, y, w, h = AREAS[0][8][room]
    crop = pic.subsurface((x * 256, y * 256, w * 256, h * 256))
    target = crop.get_rect().fit((0, 0, 468, 170))
    return pg.transform.scale(crop, target.size)


def garden_map(m, room):
    s = m.s
    s.blit(garden_picture(None), (10, 51))
    for i, (x, y, w, h) in enumerate(AREAS[0][8]):
        rect = pg.Rect(10 + x * 31, 51 + y * 31, w * 31, h * 31)
        color = "#ff85a4" if i == 11 else "#87baff" if i == 4 else DIM
        pg.draw.rect(s, MINT if i == room else RULE, rect, 2 if i == room else 1)
        pg.draw.rect(s, DARK, (rect.x + 2, rect.y + 2, 15, 12))
        label(s, f"{i + 1:02}", rect.x + 4, rect.y + 2, 10, MINT if i == room else color)
        m.hit(("room", i), rect)
    box(s, (267, 48, 205, 193))
    names = AREAS[0][9]
    label(s, f"SALA   {room + 1:02} / 12     ·     31 QUADRANTES", 278, 59, 9, GOLD)
    label(s, names[room], 278, 75, 16, PAPER, "title", 185)
    label(s, "PASSAGENS", 278, 104, 9, GOLD)
    for k, (side, _, dest) in enumerate(GARDEN["rooms"][room]["doors"]):
        text = f"{dest:02}   {names[dest - 1]}" if isinstance(dest, int) else dest
        arrow = dict(u="↑", d="↓", l="←", r="→")[side]
        label(s, f"{arrow}   {text}", 278, 120 + k * 16, 11, MINT, limit=185)
    pg.draw.line(s, RULE, (278, 190), (460, 190))
    label(s, "01  Entrada     /     09  Laboratório", 278, 199, 10, DIM)
    label(s, "05  Refúgio     /     12  Chefe opcional", 278, 216, 10, DIM)


def floorplan(m, area, room):
    s = m.s
    _, _, entry, exit_, _, _, _, _, rooms, names = AREAS[area]
    box(s, (10, 47, 460, 161))
    label(s, entry, 22, 54, 11, MINT)
    label(s, exit_, 458, 54, 11, MINT, right=True)
    for i, (x, y, w, h) in enumerate(rooms):
        rect = pg.Rect(30 + x * 28, 59 + y * 17, w * 28 - 2, h * 17 - 2)
        color = "#ac345b" if i == 11 else "#318377" if names[i] == "Refúgio" else "#403384"
        pg.draw.rect(s, color, rect)
        pg.draw.rect(s, GOLD if room == i else "#958ed0", rect, 2 if room == i else 1)
        for j in range(1, w):
            pg.draw.line(s, "#6e6a9f", (rect.x + j * 28, rect.y + 3), (rect.x + j * 28, rect.bottom - 4))
        label(s, f"{i + 1:02}", rect.x + 6, rect.y + 2, 9)
        m.hit(("room", i), rect)
    label(s, f"{room + 1:02}    {names[room]}", 23, 184, 13, GOLD)
    label(s, "Verde   Refúgio      Rubi   Chefe opcional", 457, 185, 10, DIM, right=True)


def atlas(m):
    area = room = enemy = 0
    tab = 1
    s = m.s
    while True:
        for a in m.poll():
            if a == "back":
                return
            if a in ("left", "right"):
                area = 1 - area
                room = enemy = 0
            if a == "ok":
                tab = (tab + 1) % 3
            if a in ("up", "down"):
                step = 1 if a == "down" else -1
                if tab == 1 or (area == 0 and tab == 0):
                    room = (room + step) % len(AREAS[area][8])
                else:
                    enemy = (enemy + step) % 4
            if isinstance(a, tuple) and a[0] == "click" and isinstance(a[1], tuple):
                kind, idx = a[1]
                if kind == "area":
                    area, room, enemy = 1 - area, 0, 0
                elif kind == "room" and tab == 1:
                    room = idx
                    if area == 0:
                        tab = 0
                elif kind == "tab":
                    tab = idx
                elif kind == "enemy" and tab != 1:
                    enemy = idx
        m.begin("Atlas")
        _, title, _, _, floor, names, _, lift, _, _ = AREAS[area]
        if area == 0:
            s.fill(DARK)
        else:
            s.blit(backdrop(area), (0, 0))
        if tab == 0 and area == 0:
            scene = garden_picture(room)
            s.blit(scene, scene.get_rect(center=(240, 129)))
        elif tab == 0:
            for i, x in enumerate((56, 148, 248, 385)):
                pic = sprite(area, i)
                pos = pic.get_rect(midbottom=(x, floor - lift[i]))
                s.blit(pic, pos)
                if i == enemy:
                    diamond(s, x, pos.top - 8)
                m.hit(("enemy", i), pos.inflate(9, 9))
        elif tab == 1:
            if area == 0:
                garden_map(m, room)
            else:
                floorplan(m, area, room)
        pg.draw.rect(s, DARK, (0, 0, 480, 41))
        label(s, "PRÉVIA   /   " + str(area + 1) + " DE 2", 14, 4, 9, GOLD)
        label(s, title, 14, 15, 17, PAPER, "title")
        label(s, "‹     ›", 209, 12, 18, GOLD)
        m.hit(("area", 0), (0, 0, 252, 41))
        for i, text in enumerate(TABS):
            x = 258 + 71 * i
            box(s, (x, 9, 68, 23), i == tab)
            label(s, text, x + 8, 14, 11)
            m.hit(("tab", i), (x, 9, 68, 23))
        if tab == 2:
            box(s, (10, 47, 460, 196))
            for i in range(4):
                box(s, (17, 56 + 36 * i, 166, 33), i == enemy)
                label(s, "CHEFE" if i == 3 else f"INIMIGO   0{i + 1}", 26, 59 + 36 * i, 9, GOLD)
                label(s, names[i], 26, 71 + 36 * i, 12)
                m.hit(("enemy", i), (17, 56 + 36 * i, 166, 33))
            pic = sprite(area, enemy)
            w, h = pic.get_size()
            scale = min(233 // w, 150 // h, 4)
            big = pg.transform.scale_by(pic, scale)
            s.blit(big, big.get_rect(center=(325, 132)))
            label(s, f"Sprite    {w} × {h} px     /     {scale}x", 222, 216, 12, MINT)
            label(s, "Pose inicial", 25, 216, 11, DIM)
        elif tab == 0:
            box(s, (11, 217, 458, 26))
            if area == 0:
                label(s, f"{room + 1:02}   {AREAS[0][9][room]}", 22, 222, 13)
                label(s, "↑ ↓   Trocar sala", 452, 223, 11, GOLD, right=True)
            else:
                label(s, names[enemy], 22, 222, 13)
                label(s, "Chefe opcional" if enemy == 3 else "Inimigo", 452, 223, 11, GOLD, right=True)
        elif area == 1:
            box(s, (11, 217, 458, 26))
            label(s, "Entrada pela sala 01     /     Saída pela 11     /     Chefe na 12", 23, 224, 11)
        foot(
            m,
            "← →  Área     ↑ ↓  Seleção     Enter  Aba     Esc  Voltar",
            "← →  Área     ↑ ↓  Seleção     A / ×  Aba     B / ○  Voltar",
            "Estudo visual",
        )
        m.show()
