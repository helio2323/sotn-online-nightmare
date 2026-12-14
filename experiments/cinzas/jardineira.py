"""Nave da Jardineira. Pose selection and petals are pure functions of the shared state."""
from functools import cache
from pathlib import Path
from struct import iter_unpack

if __package__:
    from . import garden_moves as gm
else:
    import garden_moves as gm

# Slot 12 is normally the lily sheet. No flowers live in either version of room 12.
WIDTH, HEIGHT = 160, 112
STRIDE = WIDTH * HEIGHT // 2
FX_END = 32 + 128 * HEIGHT


@cache
def bank():
    data = (Path(__file__).with_name("tiles") / "jardineira.4bpp").read_bytes()
    if len(data) != FX_END + 44 * STRIDE:
        raise ValueError("Invalid Gardener texture bank")
    return data


def install(e):
    raw = bank()
    e.write_vram(896, 15, iter_unpack("<16H", raw[:32]))
    e.write_vram(768, 24 + HEIGHT, iter_unpack("<64H", raw[32:FX_END]))


def upload(e, index):
    start = FX_END + index * STRIDE
    e.write_vram(768, 24, iter_unpack("<40H", bank()[start:start + STRIDE]))


def frame(s):
    t = s.timer
    if s.mode in gm.CASTS:
        duration = gm.CASTS[s.mode][1][s.phase]
        keys = {gm.G_SWEEP_WARN: (8, 9, 10, 11, 12, 13),
                gm.G_ERUPT_WARN: (17, 18, 19, 19, 20, 21),
                gm.G_GLIDE_WARN: (33, 26, 27, 27, 27, 28),
                gm.G_ROSE_WARN: (34, 35, 36, 35, 36, 37)}[s.mode]
        if t >= duration - 6:
            return keys[3 + min(2, (t - duration + 6)//2)]
        return keys[min(2, t*4//(duration-6))]
    if s.mode == gm.G_SWEEP:
        return (14, 15, 16)[min(2, t//5)]
    if s.mode == gm.G_ERUPT:
        return 22 if t < 10 else 23
    if s.mode == gm.G_GLIDE:
        return (29, 30, 31, 30)[t//3 % 4]
    if s.mode == gm.G_ROSE:
        if s.phase and t >= gm.ROSE_TRAVEL[1]:
            # Beckon the returning bloom as it rises, then catch it at the sleeve.
            n = t - gm.ROSE_TRAVEL[1]
            return (34, 17, 18, 19, 18, 17, 34, 35, 36, 37, 37)[min(10, n//6)]
        return (38, 38, 37, 39, 17, 34, 35, 36, 35, 34)[min(9, t//5)]
    if s.mode == gm.G_ROAR:
        return (40, 40, 41, 42, 43, 42, 43, 42, 41, 17)[min(9, t//6)]
    if s.mode in (gm.G_STUNNED, gm.G_RECOVER):
        duration = gm.GARDENER_STUN_TICKS[s.phase] if s.mode == gm.G_STUNNED else gm.RECOVER_TICKS[s.phase]
        if t < 8 and s.mode == gm.G_RECOVER and s.turn % 4 == 2:
            return 32 + t//4
        return (23, 24, 25, 25, 24, 25, 24, 23)[min(7, t*8//duration)]
    if s.mode in (gm.G_STALK, gm.G_DISTRACTED):
        return 4 + t//(5 if s.phase else 7) % 4
    return (0, 1, 2, 3)[t//10 % 4]


def draw(scene, s, out):
    x, y = s.x - scene.x, s.y - scene.y
    t, facing, flip = s.timer, s.facing, s.facing > 0

    def fx(cx, cy, u, v, w, h, brightness=128, **kwargs):
        scene.quad(cx-w//2, cy-h//2, u, HEIGHT+v, w, h, -1, flip, brightness, page=12, **kwargs)

    def petal(cx, cy, j, brightness=128):
        fx(cx, cy, 128+12*(j%4), 66, 12, 12, brightness)

    def star(cx, cy):
        fx(cx, cy, 192, 8, 17, 17, 168)

    def rose(cx, cy, tick):
        fx(cx, cy, 32*(tick//3%6), 0, 32, 32, 144)

    if s.mode == gm.DEAD:
        if t < 32:
            scene.costume = (23, 24, 25, 25)[t//8]
            scene.quad(x-(82 if flip else 78), y-110, 0, 0, WIDTH, HEIGHT, 2, flip,
                       212-t*6, page=12)
        for i in range(14):
            petal(x + (i*31%29-14)*(t+8)//9, y-12-i*17%68-t, i+t//4, max(40,180-3*t))
        return

    scene.costume = frame(s)
    light = 128
    if out.warning:
        light += min(30, t*30//gm.CASTS[s.mode][1][s.phase])
    if s.mode == gm.G_ROAR:
        light += max(0, 95-abs(t-20)*5)
    if out.pose in ("recover", "distracted", "stunned") and 0 < s.cooldown <= 6:
        light += s.cooldown * 15
        x -= facing * (s.cooldown//2)
    scene.quad(x-(82 if flip else 78), y-110, 0, 0, WIDTH, HEIGHT, 2, flip, light, page=12)

    if s.mode in (gm.G_GLIDE, gm.G_STALK, gm.G_DISTRACTED) or s.phase:
        for j in range(7 if s.mode == gm.G_GLIDE else 3):
            age = (s.clock+13*j) % 38
            petal(x-facing*(15+age*(2 if s.mode == gm.G_GLIDE else 1)), y-4-(age*(j+2)//4)%58,
                  age//5+j, 155-age*2)
    if s.mode in (gm.G_ROAR, gm.G_STUNNED):
        for j in range(9):
            age = (s.clock+j*7)%60
            petal(x+(age*(j*17%13-6))//4, y-12-age*2, j+age//4)
    if out.pose in ("recover", "distracted", "stunned"):
        # Open flower at the chest. The bell and stained glass share this tell.
        star(x+facing*12, y-(42 if s.mode != gm.G_DISTRACTED else 58))
    if s.mode == gm.G_ROAR and 12 <= t < 52:
        # A wreath opens around the body. No hazardous area during the transition.
        radius = min(54, (t-10)*3)
        for j, (dx, dy) in enumerate(((0, -10), (5, -9), (9, -5), (10, 0), (9, 5), (5, 9),
                                      (0, 10), (-5, 9), (-9, 5), (-10, 0), (-9, -5), (-5, -9))):
            petal(x+dx*radius//10, y-60+dy*radius//10, j+t//4, min(175, (55-t)*9))
    if out.warning:
        r = out.warning
        left, bottom = r.x-scene.x, r.y+r.h-scene.y
        duration = gm.CASTS[s.mode][1][s.phase]
        if s.mode == gm.G_ERUPT_WARN:
            center = left + r.w//2
            for side in (-1, 1):
                star(center+side*(19-15*t//duration), bottom-4)
            for j in range(4):
                age = (t+7*j)%28
                petal(center+(6 if j%2 else -6), bottom-age, j+age//5)
        elif s.mode == gm.G_SWEEP_WARN:
            for j in range(5):
                cx = x+facing*(21+j*16)
                petal(cx, y-3-(t+4*j)%8, j+t//5)
                if t*5 >= j*duration:
                    star(cx, y-4)
        elif s.mode == gm.G_GLIDE_WARN:
            for j in range(0, r.w-21, 24):
                cx = left+j+12 if flip else left+r.w-j-12
                fx(cx, y-42, 226, 41, 24, 14, 80 + (t+j//2)%24*4)
        else:
            rose(x+facing*29, y-66, t)
            for j in range(6):
                petal(x+facing*(29+j*(r.w-29)//5), y-16-(j+t//4)%5, t//6+j)
        return
    if not out.hitbox:
        return
    r = out.hitbox
    cx, cy = r.x + r.w//2 - scene.x, r.y + r.h//2 - scene.y
    if s.mode == gm.G_SWEEP:
        for j in range(5):
            px = x + facing*(20+j*16)
            fx(px, y-12, 128+24*((j+t//3)%4), 37, 24, 24, 161 if t<4 else 128)
            petal(px, y-15-(t*2+j*7)%23, j+t//4)
    elif s.mode == gm.G_ERUPT:
        fx(cx, y-39, 32*(t//4%4), 32, 32, 78)
        rose(cx, y-70, t)
        for j in range(5):
            petal(cx+(j-2)*(5+t), y-61-(j*11+t)%21, j+t//4)
    elif s.mode == gm.G_GLIDE:
        for i in (-1, 0, 1):
            fx(cx, cy+i*6, 192, 72, 32, 2, 128 if i else 194, width=40)
        star(cx+facing*16, cy)
    else:
        rose(cx, cy, t)
        back = s.phase and t > gm.ROSE_TRAVEL[1] + gm.ROSE_PAUSE
        for j in range(5):
            petal(cx+facing*(1 if back else -1)*(12+5*j), cy+(j*13+t)%15-7, t//4+j)
