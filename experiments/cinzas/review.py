"""Build a standalone Portuguese guide from the same 4bpp banks as the campaign."""
import base64
import json
import sys
import zlib
from pathlib import Path

from . import combat, reflection, ritual, wing_combat, wings

HERE = Path(__file__).parent
TILES = HERE / "tiles"


def packed(raw):
    return base64.b64encode(zlib.compress(raw, 7)).decode("ascii")


def catalog():
    rooms = json.loads((HERE / "atlas.json").read_text())["rooms"]
    pages = []
    for reverse in (False, True):
        side = []
        for original in rooms + wings.ROOMS:
            r = dict(original)
            if "zone" in r:
                if reverse:
                    r = wings.reverse(r)
                raw = wings.texture(r)
                stats = wing_combat.stats
                zone = r["zone"]
                team = {k: [stats(zone, k, n, reverse) for n in (1, 2, 3)] for k in range(1, 5)}
            else:
                raw = (TILES / f"{r['id']}.tiles").read_bytes()
                if reverse:
                    r = reflection.invert(r)
                    raw = reflection.turn(raw, r["id"], r["w"], r["h"])
                trees = ritual.INVERTED if reverse else ritual.TREES
                r["sites"] = [trees[r["id"]]] if r["id"] in trees else []
                team = {k: [combat.stats(k, n, reverse) for n in (1, 2, 3)] for k in range(4)}
            side.append(dict(r, team=team, raw=packed(raw)))
        pages.append(side)
    art = [packed((TILES / f"{name}.4bpp").read_bytes()) for name in ("lirio", "actors")]
    art += [packed(wings.bank(f"actors{z}.4bpp")) for z in range(4)]
    return json.dumps([pages, art], ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    template = (HERE / "review.html").read_text(encoding="utf-8")
    Path(sys.argv[1]).write_text(template.replace("/*BANK*/null", catalog()), encoding="utf-8")
