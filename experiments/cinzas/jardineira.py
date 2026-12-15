"""Nave da Jardineira. Pose selection and petals are pure functions of the shared state."""
from functools import cache
from math import cos, pi, sin
from pathlib import Path
from struct import iter_unpack

if __package__:
    from . import garden_moves as gm
else:
    import garden_moves as gm

# Slot 12 is normally the lily sheet. No flowers live in either version of room 12.
WIDTH, HEIGHT = 160, 112
COUNT = 48
STRIDE = WIDTH * HEIGHT // 2
FX_END = 32 + 128 * HEIGHT


@cache
def bank():
    data = (Path(__file__).with_name("tiles") / "jardineira.4bpp").read_bytes()
    if len(data) != FX_END + COUNT * STRIDE + 32:
        raise ValueError("Invalid Gardener texture bank")
    return data


def install(e):
    raw = bank()
    e.write_vram(944, 15, iter_unpack("<16H", raw[-32:]))
    e.write_vram(896, 15, iter_unpack("<16H", raw[:32]))
    e.write_vram(768, 24 + HEIGHT, iter_unpack("<64H", raw[32:FX_END]))


def upload(e, index):
    start = FX_END + index * STRIDE
    e.write_vram(768, 24, iter_unpack("<40H", bank()[start:start + STRIDE]))


def _pose(t, keys):
    """Each key holds until the given tick. The last drawing settles."""
    for end, drawing in keys:
        if t < end:
            return drawing
    return keys[-1][1]


# A held anticipation survives the faster second phase. The final arc
# always takes six ticks, regardless of the length of the warning.
CAST_KEYS = {
    gm.G_SWEEP_WARN: ((11, 20, 4), (25, 5, 21)),
    gm.G_ERUPT_WARN: ((28, 24, 5), (25, 21, 6)),
    gm.G_GLIDE_WARN: ((1, 17, 20), (18, 2, 6)),
    gm.G_ROSE_WARN: ((19, 3, 29), (9, 30, 31)),
}


def frame(s):
    t = s.timer
    if s.mode == gm.G_REBIRTH:
        return _pose(t, ((4, 12), (11, 13), (22, 14), (46, 15), (71, 32),
                         (86, 33), (100, 34), (107, 40), (116, 41), (126, 35)))
    if s.reborn:
        if s.mode == gm.G_RAIN_WARN:
            return _pose(t, ((8, 40), (15, 35), (36, 41), (42, 42)))
        if s.mode == gm.G_RAIN:
            return _pose(t % gm.RAIN_STEP, ((6, 42), (13, 41), (18, 42), (27, 43), (32, 44)))
        if s.mode in CAST_KEYS:
            keys = {gm.G_SWEEP_WARN: (36, 40, 41, 42), gm.G_ERUPT_WARN: (40, 41, 42, 43),
                    gm.G_GLIDE_WARN: (37, 38, 44, 38), gm.G_ROSE_WARN: (40, 35, 41, 42)}
            return keys[s.mode][min(3, t*4//gm.CASTS[s.mode][1][s.phase])]
        if s.mode == gm.G_GLIDE:
            return 45
        if s.mode in (gm.G_SWEEP, gm.G_ERUPT):
            return 43 if t < 8 else 44
        if s.mode == gm.G_ROSE:
            return (42, 41, 35, 40, 41, 42)[min(5, t//18)]
        if s.mode in (gm.G_RECOVER, gm.G_STUNNED):
            return 46 if t < 4 or s.cooldown in (4, 5, 6) else 44 if t < 22 else 40
        if s.mode == gm.G_WARD:
            return 40
        if s.mode in (gm.G_STALK, gm.G_DISTRACTED):
            return (36, 37, 38, 39)[t//4%4]
        return (35, 36, 35, 40)[t//14%4]
    if s.mode in CAST_KEYS:
        release = gm.CASTS[s.mode][1][s.phase] - 6
        prepare, arc = CAST_KEYS[s.mode]
        if t >= release:
            return arc[min(2, (t-release)//2)]
        return prepare[min(2, t*4//release)]
    if s.mode == gm.G_SWEEP:
        return _pose(t, ((2, 6), (4, 23), (8, 27), (12, 26)))
    if s.mode == gm.G_ERUPT:
        return _pose(t, ((2, 23), (5, 26), (10, 7), (14, 27)))
    if s.mode == gm.G_GLIDE:
        return 22
    if s.mode == gm.G_ROSE:
        if s.phase and t >= gm.ROSE_TRAVEL[1]:
            return _pose(t-gm.ROSE_TRAVEL[1], ((8, 19), (13, 3), (20, 29), (28, 30),
                                              (37, 31), (45, 10), (53, 19), (64, 28)))
        return _pose(t, ((6, 31), (15, 10), (21, 19), (30, 0), (40, 16), (59, 11)))
    if s.mode == gm.G_WARD:
        if t >= gm.WARD_TICKS[s.phase]-6:
            return 24 if t < gm.WARD_TICKS[s.phase]-3 else 28
        return _pose(t, ((3, 12), (7, 28), (12, 24), (16, 8))) if t < 16 else (8, 24)[t//12%2]
    if s.mode == gm.G_ROAR:
        return _pose(t, ((4, 13), (10, 8), (14, 24), (17, 28), (19, 29), (22, 9),
                         (30, 30), (37, 31), (42, 30), (48, 9), (54, 29), (60, 3)))
    if s.mode in (gm.G_STUNNED, gm.G_RECOVER):
        stunned = s.mode == gm.G_STUNNED
        length = (gm.GARDENER_STUN_TICKS if stunned else gm.RECOVER_TICKS)[s.phase]
        if t < 8 and stunned:
            return 12 if t < 4 else 13
        if t < 8 and s.turn % 4 == 2:
            return 6 if t < 3 else 23
        if t >= length-12:
            return (13, 24, 28)[min(2, (t-length+12)//4)]
        return 14 if stunned or t < length//2 else 13
    if s.mode == gm.G_DISTRACTED:
        return _pose(t, ((6, 28), (12, 11), (20, 19), (28, 16))) if t < 28 else (1, 17)[t//9%2]
    if s.mode == gm.G_STALK:
        return (1, 17, 18, 2, 18, 17)[t//(3 if s.phase else 5)%6]
    return (0, 16, 19, 16, 0, 11)[t//12 % 6]


def elevation(s):
    if s.mode == gm.G_GLIDE:
        # The airborne drawing already clears the ground by 10 pixels.
        return 22 if s.reborn else 25
    if s.mode == gm.G_GLIDE_WARN:
        return (0, 2, 5, 10, 16, 22)[max(0, s.timer-gm.CASTS[s.mode][1][s.phase]+6)]
    if s.mode == gm.G_RECOVER and s.turn % 4 == 2 and s.timer < 6:
        return (26, 21, 14, 8, 4, 1)[s.timer]
    return 0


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
            scene.costume = (46 if t < 6 else 47) if s.reborn else _pose(t, ((3, 12), (7, 13), (14, 14), (32, 15)))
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
    scene.quad(x-(82 if flip else 78), y-110-elevation(s), 0, 0, WIDTH, HEIGHT, 2, flip, light, page=12)
    if s.mode == gm.G_REBIRTH:
        # Petals spiral inward to close the bud, then burst outward.
        for j in range(16):
            angle = j*pi/8+t*.084
            radius = (11+abs(t-67))*(1+j%3*.16)
            petal(x+round(radius*cos(angle)), y-33+round(radius*.54*sin(angle))-max(0,t-80),
                  j+t//3, min(175, 74+t))
        if 45 <= t < 103:
            star(x, y-47-(t-45)//2)
        return
    if s.mode in (gm.G_WARD, gm.G_ROAR):
        # The gold mandorla closes from below. Only the red petals linger
        # after the seal opens. The arc never has a damage primitive.
        duration = gm.WARD_TICKS[s.phase] if s.mode == gm.G_WARD else gm.ROAR_TICKS
        for side in (-1, 1):
            for top in (False, True):
                for i, (u, v) in enumerate(((0, 24), (20, 20), (24, 0))):
                    opening = i if top else 5-i
                    if min(t+2, duration-t+2) >= opening*2:
                        scene.quad(x+(u if side > 0 else -32-u), y-51+(-32-v if top else v),
                                   128+32*i, HEIGHT+80, 32, 32, -1, side < 0,
                                   138+round(26*sin(t*.16+i)), upside=not top, page=12)
        for j in range(6):
            a = j*pi/3+t*.035
            star(x+round(44*cos(a)), y-51+round(44*sin(a)))
    if s.mode in (gm.G_GLIDE, gm.G_STALK, gm.G_DISTRACTED) or s.phase:
        for j in range(7 if s.mode == gm.G_GLIDE else 3):
            age = (s.clock+13*j) % 38
            petal(x-facing*(15+age*(2 if s.mode == gm.G_GLIDE else 1)), y-4-elevation(s)-(age*(j+2)//4)%46,
                  age//5+j, 155-age*2)
    if s.mode in (gm.G_ROAR, gm.G_STUNNED):
        for j in range(9):
            age = (s.clock+j*7)%60
            petal(x+(age*(j*17%13-6))//4, y-12-age*2, j+age//4)
    if out.pose in ("recover", "distracted", "stunned"):
        # Open flower at the chest. The bell and stained glass share this tell.
        star(x+facing*9, y-(26 if scene.costume == 14 else 43 if s.mode != gm.G_DISTRACTED else 58))
    if s.mode == gm.G_ROAR and 12 <= t < 52:
        # A wreath opens around the body. No hazardous area during the transition.
        radius = min(54, (t-10)*3)
        for j, (dx, dy) in enumerate(((0, -10), (5, -9), (9, -5), (10, 0), (9, 5), (5, 9),
                                      (0, 10), (-5, 9), (-9, 5), (-10, 0), (-9, -5), (-5, -9))):
            petal(x+dx*radius//10, y-60+dy*radius//10, j+t//4, min(175, (55-t)*9))
    if s.mode in (gm.G_RAIN_WARN, gm.G_RAIN):
        wave = 0 if out.warning else t//gm.RAIN_STEP
        for i in range(wave, 3):
            px = gm.rain_x(s, i)-scene.x
            for side in (-1, 1):
                petal(px+side*11, y-4, i+t//4)
            if i == wave:
                star(px, y-6)
                if out.warning:
                    rose(px, y-187, t)
                elif out.hitbox:
                    py = out.hitbox.y+12-scene.y
                    rose(px, py, t)
                    for j in range(4):
                        petal(px+(-1)**j*(5+j), py-11-j*6, t//3+j)
                else:
                    for j in range(5):
                        petal(px+(j-2)*8, y-6-((j+3*t)%16), t//3+j)
        return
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
        fx(x+facing*46, y-60, 224, 0, 32, 39, 145+(t%3)*11)
        fx(cx, cy, 192, 72, 32, 2, 170, width=42)
        star(cx+facing*11, cy)
        for j in range(4):
            age = (t+3*j)%12
            petal(x+facing*(30-5*age), cy-abs(6-age), j+t//3, 169-age*8)
    else:
        rose(cx, cy, t)
        back = s.phase and t > gm.ROSE_TRAVEL[1] + gm.ROSE_PAUSE
        for j in range(5):
            petal(cx+facing*(1 if back else -1)*(12+5*j), cy+(j*13+t)%15-7, t//4+j)
