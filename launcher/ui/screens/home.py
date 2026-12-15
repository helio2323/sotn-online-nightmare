"""Main menu navigation and save captions."""
from ..widgets import move

LINKS = {"github": "https://github.com/helio2323/sotn-online-nightmare", "discord": "https://discord.gg/q7V9eFtAW"}


def castle_lines(castle):
    """A castle in three short lines: its name, where and what level, when it was started and last played."""
    import time
    info = castle.info
    name = (info.get("name") or "New castle") + (f" ({info['copy']})" if info.get("copy") else "")
    where = "  ".join(b for b in (info.get("where"), f"Lv {info['level']}" if info.get("level") else None) if b)
    day = "%b %d, %H:%M"
    when = time.strftime(f"Played {day}", time.localtime(info.get("played", info.get("created", 0))))
    return name, where or ("Histórico automático" if info.get("stages") else "Início do castelo"), when


def started(castle):
    """ "Nov 08": the day a castle began (what tells two of the same name apart)."""
    import time
    return time.strftime("%b %d", time.localtime(castle.info.get("created", 0)))


def home(m, items, about, version, sel=0, note="", interrupt=None, default="Co-op básico"):
    """items: [(key, label, hint)]. about(key) -> {"lines": [...], "castle": Castle or None,
    "portrait": a picture's name or None}. Returns an item's key, a link's ("link", url), or None
    (back: nothing to go back to, so it only moves to Quit). interrupt() -> a key to return at once
    (an update found while the menu was up), or None."""
    from .nightmare import draw_home
    castle = (about("solo") or {}).get("castle")
    hover, frames = None, 0
    while True:
        if m.sound and frames % 30 == 0:  # (again now and then: the first time, it's still being decoded)
            m.sound.music(True)
        frames += 1
        if interrupt and interrupt():
            return interrupt()
        for a in m.poll():
            if a in ("up", "down"):
                sel = move(sel, a, len(items))
            elif a == "ok":
                return items[sel][0]
            elif a == "back":
                sel = len(items) - 1
            elif isinstance(a, tuple) and a[0] in ("hover", "click"):
                hover = a[1] if isinstance(a[1], str) else None
                if isinstance(a[1], int) and a[1] < len(items):
                    sel = a[1]
                    if a[0] == "click":
                        return items[sel][0]
                elif a[0] == "click" and a[1] in LINKS:
                    return ("link", LINKS[a[1]])
        m.begin("Home")
        draw_home(m, items, sel, version, note, castle, default, hover)
        m.show()
