"""Nightmare launcher. Focus, new-game defaults and saved discs are independent."""

from functools import lru_cache
from pathlib import Path

import pygame as pg

from experiments.cinzas import catalogue as book, ritual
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
            if did not in ("new", "prepare"):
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


TABS = ("Cenário", "Mapa", "Bestiário")
# Junction coordinates, in units of the diagram grid. Links come from the game.
GRIDS = (
    ((1, 5), (2, 5), (2, 4), (2, 3), (1, 4), (0, 3), (0, 0), (2, 0), (4, 0), (4, 1), (4, 3), (1, 2)),
    ((0, 1), (1, 1), (2, 1), (3, 1), (1, 0), (0, 0), (3, 0), (4, 0)),
    ((0, 1), (1, 1), (3, 1), (1, 2), (2, 2), (3, 2), (3, 0), (4, 0)),
    ((2, 1), (0, 1), (0, 0), (3, 1), (4, 1), (2, 0), (3, 0), (4, 0)),
    ((0, 2), (1, 2), (4, 2), (1, 1), (3, 1), (4, 1), (3, 0), (4, 0)),
)


@lru_cache(maxsize=84)
def sprite(area, kind, frame=0):
    return pg.image.frombytes(*book.actor(area, kind, frame), "RGBA")


@lru_cache(maxsize=12)
def scene_picture(i, reverse):
    room = book.layout(i, reverse)
    area = room.get("zone", -1) + 1
    scene = pg.image.frombytes(*book.background(room), "RGBA")
    for kind, x, y in room["enemies"]:
        pic = sprite(area, kind)
        dx = 40 if not area and kind == 3 else pic.get_width() // 2
        scene.blit(pic, (x - dx, y - pic.get_height()))
    for x, y, _ in room["sites"]:
        diamond(scene, x, y - 56, MINT)
    rect = scene.get_rect().fit((0, 0, 462, 164))
    return pg.transform.scale(scene, rect.size)


def floorplan(m, area, reverse, room):
    s = m.s
    _, first, origin, objective = book.AREAS[area]
    if not reverse:
        origin = ("Entrada • varanda dos lobos", "Biblioteca • estantes",
                  "Cavernas • comporta", "Arquivo • retrato da sala 19",
                  "Menagem • pilar da patrulha")[area]
        origin = {9: "Laboratório • após a Jardineira", 18: "Relógio • após o Restaurador",
                  27: "Muralha • após o Barqueiro"}.get(room["id"], origin)
        objective = ("Chave no livreiro (500 G) • Joia da Abertura",
                     "Chave na Torre de Menagem • Salto duplo",
                     "Chave no Coliseu • Forma de Névoa",
                     "Chave após a grade da Biblioteca • Morcego",
                     "Chave no alto da torre • Poder da Névoa")[area]
    grid = GRIDS[area]
    high = max(y for x, y in grid)
    centers = {first + j: (34 + (4 - x if reverse else x) * 51,
                           63 + (high - y if reverse else y) * (125 // high))
               for j, (x, y) in enumerate(grid)}
    box(s, (10, 44, 255, 171))
    box(s, (272, 44, 198, 171))
    for k, pos in centers.items():
        for _, _, dest in book.layout(k, reverse)["doors"]:
            if dest in centers and k < dest:
                pg.draw.line(s, "#8876a9", pos, centers[dest], 2)
    for k, (x, y) in centers.items():
        r = book.layout(k, reverse)
        b = pg.Rect(x - 14, y - 10, 28, 20)
        color = "#873451" if k == first + len(grid) - 1 else "#286657" if r["sites"] else "#433765"
        pg.draw.rect(s, color, b)
        pg.draw.rect(s, GOLD if room["id"] == k else "#9484bd", b, 2 if room["id"] == k else 1)
        label(s, f"{k:02}", x - 6, y - 7, 11)
        m.hit(("room", k - first), b)
    label(s, f"SALA   {room['id']:02}    /    {room['w']} × {room['h']} TELAS", 282, 54, 10, GOLD)
    label(s, room["name"], 282, 69, 15, PAPER, "title", 177)
    for j, (direction, _, dest) in enumerate(room["doors"]):
        arrow = dict(l="←", r="→", u="↑", d="↓")[direction]
        if isinstance(dest, str):
            arrow = "→" if ritual.exit_right(room["id"], reverse) else "←"
        target = f"{dest:02}  {book.layout(dest)['name']}" if isinstance(dest, int) else dest
        label(s, f"{arrow}  {target}", 282, 91 + 16 * j, 11, MINT, limit=178)
    for link in room.get("links", []):
        action = "Peitoril para" if link["to"] in (19, 29) else "↑  Atalho para"
        label(s, f"{action} {link['to']:02}", 282, 141, 11, GOLD)
    label(s, "ACESSO  /  SUBA ATÉ A PORTA", 282, 170, 10, GOLD)
    label(s, origin, 282, 186, 11, PAPER, limit=178)
    label(s, objective, 14, 222, 11, MINT, limit=308)
    label(s, "Verde  Objetivo    Rubi  Chefe", 465, 222, 10, DIM, right=True)


def bestiary(m, area, reverse, enemy):
    s = m.s
    box(s, (10, 46, 460, 192))
    for i, name in enumerate(book.NAMES[area]):
        y = 54 + 45 * i
        box(s, (18, y, 158, 40), i == enemy)
        label(s, "CHEFE" if i == 3 else f"INIMIGO   0{i + 1}", 27, y + 4, 10, GOLD)
        label(s, name, 27, y + 18, 12, PAPER, limit=145)
        m.hit(("enemy", i), (18, y, 158, 40))
    k = book.KINDS[bool(area)][enemy]
    frame = (pg.time.get_ticks() // 165) % (3 if k == 3 else 4) if area else 0
    pic = sprite(area, k, frame)
    scale = min(132 // pic.get_width(), 150 // pic.get_height(), 3)
    big = pg.transform.scale_by(pic, scale)
    s.blit(big, big.get_rect(center=(247, 134)))
    label(s, "GRUPO", 320, 77, 10, GOLD)
    label(s, "HP", 409, 77, 10, GOLD, right=True)
    label(s, "ATQ", 455, 77, 10, GOLD, right=True)
    for n, name in enumerate(("Solo", "Dupla", "Trio"), 1):
        hp, atk = book.stats(area, k, n, reverse)
        y = 74 + 26 * n
        label(s, name, 320, y, 12)
        label(s, str(hp), 409, y, 12, MINT, right=True)
        label(s, str(atk), 455, y, 12, right=True)
    first = book.AREAS[area][1]
    homes = [f"{i:02}" for i in range(first, first + len(GRIDS[area]))
             if any(a[0] == k for a in book.layout(i, reverse)["enemies"])]
    label(s, "Salas   " + "  ·  ".join(homes), 191, 209, 11, DIM, limit=266)


def atlas(m):
    from ..widgets import page_step

    area = room = enemy = 0
    reverse = False
    tab = 1
    s = m.s
    while True:
        for a in m.poll():
            if a == "back":
                return
            if page_step(a):
                reverse = not reverse
            if a in ("left", "right"):
                area = (area + (1 if a == "right" else -1)) % len(book.AREAS)
                room = enemy = 0
            if a == "ok":
                tab = (tab + 1) % 3
            if a in ("up", "down"):
                step = 1 if a == "down" else -1
                if tab == 2:
                    enemy = (enemy + step) % 4
                else:
                    room = (room + step) % len(GRIDS[area])
            if isinstance(a, tuple) and a[0] == "click" and isinstance(a[1], tuple):
                kind, idx = a[1]
                if kind == "area":
                    area, room, enemy = (area + 1) % len(book.AREAS), 0, 0
                elif kind == "room":
                    room, tab = idx, 0
                elif kind == "tab":
                    tab = idx
                elif kind == "enemy":
                    enemy = idx
        m.begin("Atlas")
        s.fill(DARK)
        title, first, _, _ = book.AREAS[area]
        chosen = book.layout(first + room, reverse)
        label(s, f"{'INVERTIDO' if reverse else 'NORMAL'}    /    ALA  {area + 1} DE 5", 14, 4, 9, GOLD)
        label(s, title, 14, 15, 17, PAPER, "title", 235)
        m.hit(("area", 0), (0, 0, 243, 41))
        for i, text in enumerate(TABS):
            x = 249 + 74 * i
            box(s, (x, 9, 71, 24), i == tab)
            label(s, text, x + 9, 14, 11)
            m.hit(("tab", i), (x, 9, 71, 24))
        if tab == 0:
            pic = scene_picture(chosen["id"], reverse)
            s.blit(pic, pic.get_rect(center=(240, 127)))
            box(s, (11, 216, 458, 26))
            label(s, f"{chosen['id']:02}   {chosen['name']}", 22, 221, 13)
            label(s, "↑ ↓   Trocar sala", 452, 222, 11, GOLD, right=True)
        elif tab == 1:
            floorplan(m, area, reverse, chosen)
        else:
            bestiary(m, area, reverse, enemy)
        foot(m, "← →  Ala    ↑ ↓  Seleção    Enter  Aba    Esc  Sair",
             "← →  Ala    ↑ ↓  Seleção    A  Aba    B  Sair",
             "L1 / R1   Castelo" if m.device == "pad" else "Q / E   Castelo")
        m.hit(("page", 1), (348, 247, 132, 23))
        m.show()


def update_offer(m, current, release):
    """The offer only opens at home or following a manual check."""
    choices = (("update", "Atualizar agora"), ("later", "Mais tarde"), ("skip", "Pular versão"))
    selected = 0
    while True:
        for a in m.poll():
            if a in ("left", "right", "up", "down"):
                selected = (selected + (1 if a in ("right", "down") else -1)) % len(choices)
            elif a == "back":
                return "later"
            elif a == "ok":
                return choices[selected][0]
            elif isinstance(a, tuple) and a[0] in ("hover", "click") and isinstance(a[1], int) and 0 <= a[1] < len(choices):
                selected = a[1]
                if a[0] == "click":
                    return choices[selected][0]
        m.begin("Nightmare Edition")
        s = m.s
        s.blit(sky(), (0, 0))
        box(s, (20, 24, 440, 211))
        label(s, f"Nightmare {release.name} disponível", 37, 37, 22, PAPER, "title", 402)
        label(s, f"Versão atual   {current}     /     Download   {max(1, round(release.size/1e6))} MB",
              38, 69, 11, GOLD)
        pg.draw.line(s, RULE, (38, 90), (442, 90))
        for index, line in enumerate(release.notes):
            diamond(s, 43, 107 + index*17)
            label(s, line, 55, 100 + index*17, 11, PAPER, limit=382)
        label(s, "O jogo vai reiniciar. Seus saves e discos serão mantidos.", 38, 164, 12, MINT, limit=402)
        for index, (key, text) in enumerate(choices):
            rect = (37 + index*138, 191, 130, 27)
            box(s, rect, index == selected)
            label(s, text, rect[0]+14, 197, 12, GOLD if index == selected else DIM, limit=109)
            m.hit(index, rect)
        foot(m, "← →   Escolher     Enter   Confirmar     Esc   Mais tarde", "Direcional   Escolher     A / ×   Confirmar")
        m.show()
