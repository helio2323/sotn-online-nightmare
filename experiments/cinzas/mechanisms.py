"""Shared changes to the walkable surfaces, clock and shortcuts in the wings."""

from math import cos, sin

from .wings import AWARDS, BOSSES

# The viaduct tops are one-way in the native collision grid. No jump needs
# more than the basic 72 pixels. A saved lever always raises the same object.
BRIDGES = {
    14: ((2, 256, 160, 96),),
    16: ((2, 144, 160, 96),),
    18: ((2, 288, 96, 96),),
    20: ((1, 144, 160, 96), (2, 336, 160, 96), (4, 528, 160, 96)),
    23: ((16, 144, 160, 128), (32, 272, 112, 128), (64, 400, 160, 128)),
    26: ((16, 144, 160, 128),),
    28: ((16, 128, 160, 128), (32, 320, 160, 128), (64, 512, 160, 128)),
    43: ((4096, 112, 160, 96), (8192, 208, 112, 352), (16384, 560, 160, 96)),
    44: ((4096, 96, 160, 96), (8192, 336, 160, 96), (16384, 576, 160, 96)),
}
SHELVES = {14: 304, 16: 192}
MIDNIGHT = 90 * 60


def point(room, x):
    return room["w"] * 256 - x if room.get("inverted") else x


def bridges(room, seals):
    for key, x, y, w in BRIDGES.get(room["id"], ()):
        if key & seals:
            yield point(room, x + w) if room.get("inverted") else x, y, w


def raise_bridges(e, collision, room, seals):
    for x, y, w in bridges(room, seals):
        offset = (y // 16) * (room["w"] * 16) + x // 16
        e.write_bytes(collision + offset, b"\xe7" * (w // 16))


def shortcut(room, x, feet, seals):
    i = room["id"]
    if (
        i in SHELVES
        and seals & 2
        and abs(feet - 160) < 12
        and abs(point(room, SHELVES[i]) - x) < 32
    ):
        target = 30 - i
        x = SHELVES[target]
        if room.get("inverted"):
            x = (768 if target == 14 else 512) - x
        return target, x, 160
    if i in BOSSES and seals & AWARDS[room["zone"]] and abs(x - 384) < 43:
        # Return to the Village square, not straight out of its painting.
        return (
            i - 7,
            96 if not room.get("inverted") else (768 if i == 36 else 512) - 96,
            224,
        )
    return None


def lights(scene, room, seals):
    i, z = room["id"], room["zone"]
    for x, y, w in bridges(room, seals):
        if z == 1:
            for a in range(x, x + w, 64):
                scene.quad(a - scene.x, y - 24, 96, 184, 64, 40, page=13, pal=-1)
        elif z == 0:
            scene.quad(x - scene.x, y, 0, 184, 96, 40, pal=-1)
        else:
            for a in range(x, x + w, 64):
                scene.quad(
                    a - scene.x, y, 0, 100, 64, 16, light=145, width=min(x + w - a, 64)
                )
                scene.quad(
                    a + 12 - scene.x,
                    y - 4,
                    212,
                    0,
                    40,
                    40,
                    page=12,
                    pal=-1,
                    width=21,
                    height=21,
                )
    if i in SHELVES and seals & 2:
        scene.sparks(point(room, SHELVES[i]) - scene.x, 142, True)
    if z == 1:
        level = 210 - 9 * ((seals >> 4) & 7).bit_count()
        for j in range(5):
            scene.quad(
                j * 64 - (scene.x + scene.t // 3) % 64,
                level + round(2 * sin(j + scene.t / 16)),
                192,
                210,
                64,
                14,
                pal=-1,
                z=120,
            )
    if z == 2:
        for x, y, mask in room["sites"]:
            if not seals & (mask << 8):
                scene.quad(x - 16 - scene.x, y - 40, 160, 184, 32, 40, pal=-1)
        if i == 29:
            for j in range(3):
                if seals & (256 << j):
                    scene.quad(
                        300 + 58 * j - scene.x,
                        184,
                        160,
                        184,
                        32,
                        40,
                        pal=-1,
                        flip=j == 1,
                    )
    if z == 3:
        for j in range(3):
            a = scene.t / (35 + 15 * j) + 2 * j
            if seals & (4096 << j):
                a = -1.57
            d = 38 + j * 19
            x = room["w"] * 128 + round(cos(a) * d) - scene.x
            scene.quad(
                x - 12,
                110 + round(sin(a) * d) - 13,
                212,
                0,
                40,
                40,
                page=12,
                pal=-1,
                width=22,
                height=22,
                light=186 if seals & (4096 << j) else 108,
            )
