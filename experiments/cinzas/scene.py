"""World-space Garden objects rendered on the core's ordering table."""
from struct import iter_unpack, pack_into
from math import sin
from functools import cache
from pathlib import Path

if __package__:
    from . import jardineira
else:
    import jardineira

FIRST, CAPACITY = 840, 60


def install(e, assets):
    data = (assets / 'tiles/actors.4bpp').read_bytes()
    if len(data) != 128 + 128*224:
        raise ValueError('Invalid Garden sprite sheet')
    e.write_vram(912, 15, iter_unpack('<64H', data[:128]))
    e.write_vram(832, 24, iter_unpack('<64H', data[128:]))


# Page 13's top 96 rows contain only the old fixed bodies. New rooms
# have at most three animated characters; the lily uses a separate page.
DIMENSIONS = {1: (48, 40), 2: (56, 64)}
for area in range(1, 5):
    for slot, size in enumerate(((48, 40), (56, 64), (48, 48), (80, 80))):
        DIMENSIONS[area*4 + slot] = size
DIMENSIONS.update({20 + zone: (80, 80) for zone in range(4)})


@cache
def ensemble():
    data = (Path(__file__).with_name("tiles") / "elenco.4bpp").read_bytes()
    result, start = {}, 0
    for index, (w, h) in DIMENSIONS.items():
        stride = w*h//2
        pal = data[start:start+32]
        start += 32
        for key in range(8):
            result[index, key] = (pal, data[start:start+stride])
            start += stride
    if start != len(data):
        raise ValueError("Unexpected ensemble sheet size")
    return result


class Scene:
    def __init__(self, x, y, t):
        self.x, self.y, self.t = x, y, t
        self.raw = bytearray(52*CAPACITY)
        self.count = 0
        self.costume = None
        self.figures = {}

    def quad(self, x, y, u, v, w, h, pal=3, flip=False, light=128, width=None, height=None, z=164, page=13, upside=False):
        dw, dh = width or w, height or h
        if x+dw < 0 or x > 256 or y+dh < 0 or y > 240:
            return
        if self.count >= CAPACITY:
            raise ValueError('Garden primitive budget exceeded')
        for i in range(4):
            dx, dy = i%2, i//2
            pack_into('<4BhhBBH', self.raw, self.count*52+4+i*12,
                      light, light, light, 4 if not i else 0,
                      int(x+dw*dx), int(y+dh*dy), u+(dx ^ flip)*(w-1), v+24+(dy ^ upside)*(h-1),
                      (249+pal, page, z, 4)[i])
        self.count += 1

    def figure(self, index, key, x, y, flip, light, upside=False):
        w, h = DIMENSIONS[index]
        slot = self.figures.setdefault((index, key), len(self.figures))
        if slot >= 3:
            raise ValueError("Too many streamed actors")
        self.quad(x-w//2, y-h, 80*slot, 0, w, h, slot, flip, light, upside=upside)

    def finish(self, e):
        for sprite, slot in self.figures.items():
            w, h = DIMENSIONS[sprite[0]]
            pal, data = ensemble()[sprite]
            e.write_vram(912+16*slot, 15, iter_unpack('<16H', pal))
            e.write_vram(832+20*slot, 24, iter_unpack(f'<{w//4}H', data))
        e.write_bytes('g_PrimBuf', bytes(self.raw), 52*FIRST)

    def lift(self, x, y):
        x, y = x-self.x, y-self.y
        for cx in (x-34, x+30):
            for i in range(4):
                self.quad(cx, y-(i+1)*64, 88, 100, 5, 64, z=133)
        self.quad(x-40, y, 0, 100, 80, 16)
        self.quad(x-6, y+1, 99, 101, 11, 11, light=135+int(40*sin(self.t/7)))

    def sparks(self, x, y, bright=False):
        for j in range(4):
            p = (self.t+13*j)%50
            self.quad(x+int(sin(j*4+p/8)*11)-4, y-p, 148, 116, 12, 12,
                      light=max(30, 185-3*p), width=7 if bright else 4, height=7 if bright else 4)

    def actor(self, state, out):
        x, y, t = out.x-self.x, out.y-self.y, state.clock
        flip = out.facing > 0
        light = 139+(t//5%2)*55 if out.cue == 'warn' else 128
        if state.kind == 3:
            if out.pose != 'dead' or state.timer < 50:
                jardineira.draw(self, state, out)
            return
        if out.pose == 'dead':
            if state.timer < 50:
                self.sparks(x, y-12, True)
            return
        if state.kind == 1:
            key = {"aim": 4, "dive": 5, "settled": 6, "lured": 4, "stunned": 7}.get(
                out.pose, (0, 1, 2, 3, 2, 1)[t//4 % 6])
            self.figure(1, key, x, y+3, flip, light)
            if out.pose in ('aim', 'dive'):
                self.sparks(x, y+6)
        elif state.kind == 2:
            key = {"heat": 4, "beam": 5, "cool": 6, "alert": 4, "stagger": 7}.get(
                out.pose, t//6 % 4)
            self.figure(2, key, x, y, flip, light)
            if out.cue:
                self.quad(x+out.facing*14-5, y-30, 99, 101, 11, 11, light=light)
        rect = out.warning or out.hitbox
        if rect:
            rx, ry, w, h = rect.x-self.x, rect.y-self.y, rect.w, rect.h
            if out.warning:
                for j in range(0, w, 12):
                    self.quad(rx+j, ry+h-6, 99, 101, 11, 11, light=light, width=7, height=7)
            elif state.kind == 2:
                self.quad(rx, ry, 148, 100, 96, 12, width=w, height=h, light=174)
