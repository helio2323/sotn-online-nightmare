"""In-session map. Kept separate from the castle's save/map bits."""

from functools import lru_cache


@lru_cache(maxsize=1)
def atlas(pg, path):
    return pg.transform.scale(pg.image.load(str(path)), (640, 480)).convert()


def show(pg, screen, g, rooms, image):
    board = pg.Surface((768, 692))
    ink = "#0b0916"
    gold = "#efc688"
    mint = "#93f7cb"
    text = "#f8f0db"
    dim = "#b3aac6"
    board.fill(ink)

    def put(msg, x, y, size=15, col=text, face="arial", right=False):
        s = pg.font.SysFont(face, size, bold=face == "arial").render(msg, True, col)
        board.blit(s, (x - s.get_width() if right else x, y))

    put("Jardim das Cinzas", 22, 13, 29, text, "georgia")
    put(
        f"{len(g.visited)} / 12 salas    •    {len(g.opened)} / 2 atalhos",
        745,
        22,
        15,
        mint,
        right=True,
    )
    pg.draw.line(board, "#52425b", (20, 60), (748, 60))
    full = atlas(pg, image)
    for r in rooms[1:]:
        i = r["id"]
        x, y = (r["x"] - 2) * 80, (r["y"] - 32) * 80
        w, h = r["w"] * 80, r["h"] * 80
        box = pg.Rect(64 + x, 80 + y, w, h)
        seen = i in g.visited
        active = i == g.idx
        if seen:
            board.blit(full, box, (x, y, w, h))
        else:
            pg.draw.rect(board, "#1e1931", box)
            for a in range(0, w, 80):
                for b in range(0, h, 80):
                    pg.draw.rect(board, "#29223b", (box.x + a, box.y + b, 80, 80), 1)
        pg.draw.rect(
            board,
            mint if active else "#706083" if seen else "#473751",
            box,
            3 if active else 1,
        )
        pg.draw.rect(board, ink, (box.x + 3, box.y + 3, 24, 20))
        put(
            f"{i:02}",
            box.x + 7,
            box.y + 4,
            14,
            mint if active else gold if seen else "#918799",
        )
    for r in rooms[1:]:
        for side, off, t in r["doors"]:
            if not isinstance(t, int) or t < r["id"]:
                continue
            x = (
                64
                + (r["x"] - 2) * 80
                + (
                    0
                    if side == "l"
                    else r["w"] * 80
                    if side == "r"
                    else round(off * 80 / 256)
                )
            )
            y = (
                80
                + (r["y"] - 32) * 80
                + (
                    0
                    if side == "u"
                    else r["h"] * 80
                    if side == "d"
                    else round(off * 80 / 256)
                )
            )
            pg.draw.circle(board, ink, (x, y), 6)
            pg.draw.circle(
                board,
                gold if r["id"] in g.visited or t in g.visited else "#675879",
                (x, y),
                3,
            )
        for gate in r.get("links", []):
            if gate["icon"] not in g.opened:
                continue
            x = 64 + (r["x"] - 2) * 80 + round(gate["x"] * 80 / 256)
            y = 80 + (r["y"] - 32) * 80 + round(gate["y"] * 80 / 256) - 10
            pg.draw.circle(
                board, mint if gate["icon"] == "mirror" else "#ffa2b1", (x, y), 7, 3
            )
    r = g.room
    s = g.e.snapshot()
    px = 64 + (r["x"] - 2) * 80 + round(s["world_x"] * 80 / 256)
    py = 80 + (r["y"] - 32) * 80 + round(s["world_y"] * 80 / 256)
    pg.draw.circle(board, ink, (px, py), 8)
    pg.draw.circle(board, mint, (px, py), 6)
    pg.draw.circle(board, text, (px, py), 3)
    put("ATALHOS", 236, 175, 13, gold)
    for k, (icon, name, pair) in enumerate(
        [("mirror", "Espelhos", "11 ↔ 04"), ("tomb", "Lápides", "12 ↔ 02")]
    ):
        put(f"{name}   {pair}", 236, 195 + 20 * k, 15, dim)
        put(
            "Aberto" if icon in g.opened else "Fechado",
            447,
            195 + 20 * k,
            14,
            (mint if not k else "#ffa2b1") if icon in g.opened else dim,
        )
    pg.draw.line(board, "#52425b", (20, 583), (748, 583))
    put(f"{g.idx:02}    {r['name']}", 22, 597, 23, text, "georgia")
    put("Tab / Select    Voltar", 745, 603, 15, gold, right=True)
    put("Passagens     " + g.hint(), 22, 645, 15, mint)
    screen.fill(ink)
    fit = board.get_rect().fit(screen.get_rect())
    screen.blit(pg.transform.smoothscale(board, fit.size), fit)
    pg.display.flip()
