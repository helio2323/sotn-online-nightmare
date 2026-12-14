"""Build a standalone Portuguese guide from the same 4bpp banks as the campaign."""
import base64
import json
import sys
import zlib
from pathlib import Path

from . import catalogue as data

HERE = Path(__file__).parent


def packed(raw):
    return base64.b64encode(zlib.compress(raw, 7)).decode("ascii")


def catalog():
    pages = []
    for reverse in (False, True):
        side = []
        for i in range(1, len(data.ROOMS) + 1):
            r = data.layout(i, reverse)
            area = r.get("zone", -1) + 1
            team = {k: [data.stats(area, k, n, reverse) for n in (1, 2, 3)]
                    for k in data.KINDS[bool(area)]}
            side.append(dict(r, team=team, raw=packed(data.texture(r))))
        pages.append(side)
    art = [packed(data.sheet(i)) for i in range(6)]
    names = [dict(zip(data.KINDS[bool(a)], row)) for a, row in enumerate(data.NAMES)]
    return json.dumps([pages, art, names], ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    template = (HERE / "review.html").read_text(encoding="utf-8")
    dest = Path(sys.argv[1])
    # The standalone atlas can also ship by itself in a portable install.
    if dest.with_name("Bestiario-Nightmare.html").is_file():
        template = template.replace("/*BESTIARY*/false", "true")
    dest.write_text(template.replace("/*BANK*/null", catalog()), encoding="utf-8")
