"""Room-bound patrols, projectiles and surprise fights for the V5 route.

Use room coordinates, never a player's viewport. A visitor and its single
strike both use the normal entity collision pass. Clocks and locked aim are
in shared entity state so a new authority can finish an attack in progress.
"""
from struct import pack, pack_into

from nightmare_art import BANK_ID
from nightmare_v5 import TARGETS


# Card: world x, floor top, first free sprite page.
PLACEMENTS = {
    6: (128, 704, 76),
    9: (280, 672, 78),
    10: (288, 128, 80),
    136: (809, 160, 76),
}

# Enemy: center above floor, hurtbox half-width and half-height, cycle.
PROFILES = {
    6: (31, 12, 27, 156),
    165: (36, 14, 27, 169),
    146: (24, 10, 20, 128),
    264: (36, 12, 28, 156),
    102: (16, 10, 14, 142),
    126: (20, 9, 18, 164),
    243: (32, 15, 26, 196),
}


def init(e, at, card, number, body):
    _, _, _, kind, before, *_ = TARGETS[card]
    _, _, page = PLACEMENTS[card]
    _, width, height, _ = PROFILES[number]
    actor = body(e, kind, number, e.read(at+50, "<H"))
    strike = body(e, kind, number, 0)
    for raw in (actor, strike):
        pack_into("<H", raw, 90, page)
        pack_into("<H", raw, 0x7c, number)
        if card == 136:
            # An arena ID here would pull other players in and mark a boss
            # fight. Preserve the displaced enemy's kill/drop identity.
            pack_into("<H", raw, 58, before)
    pack_into("<I", actor, 52, 0x88000000)
    pack_into("<BB", actor, 70, width, height)
    pack_into("<HH", actor, 84, 0x8000 | BANK_ID, 1)
    pack_into("<I", strike, 52, 0x0c000000)
    pack_into("<HH", strike, 60, 0, 32767)
    e.write_bytes(at, actor + strike)


def update(e, me, at, card, number, prey):
    origin, ground, _ = PLACEMENTS[card]
    above, _, _, duration = PROFILES[number]
    strike = at + 188
    t = e.read(at + 0x80, "<H")
    if e.read(at + 62, "<h") <= 0 or e.read(at + 52) & 0x100:
        # Stop all damage on the first death frame, including a live beam.
        e.write(strike+60, 0, "<H")
        e.write(strike+84, 0)
        e.write(at+60, 0, "<H")
        e.write(at+25, 1, "B")
        if t >= 316:
            e.write_bytes(at, bytes(376))
        else:
            e.write(at+0x80, max(t, 299)+1, "<H")
        return

    x, y = origin, ground - above
    if t < 30:
        dx = prey.x - x
        if abs(dx) > 182 or abs(prey.y-y) > 69:
            t = 0
        e.write(at+20, int(dx > 0), "<H")
        e.write(at+0x82, max(38, min(abs(dx), 116)), "<H")
    distance = e.read(at+0x82, "<H")
    direction = 1 if e.read(at+20, "<H") else -1
    frame = 1
    sx, sy, effect, w, h = x, y, 0, 0, 0

    if number == 6:
        # The returning axe can be jumped or avoided by going behind him.
        if t < 32:
            frame = 1+t//5
        elif t < 58:
            frame = 13+(t-32)//4
        elif t < 126:
            frame = 21 if t < 85 else 22
            f = t-58
            sx += direction*(18+3*min(f, 68-f))
            sy -= 3 if f < 34 else 15
            effect, w, h = 47+(f//3)%4, 8, 8
        else:
            frame = 8 if t < 141 else 1
    elif number == 165:
        frame = 1+(t//10)%3
        if 36 <= t < 56:
            frame = 4
        elif 56 <= t < 141:
            frame = min(10, 5+(t-56)//4)
            # The bomb comes to rest before the damaging flash.
            f = min(38, t-56)
            sx += direction*(16 + (distance-16)*f//38)
            edge = (x + direction*distance <= 64 or x + direction*distance >= 192)
            rise = 32 if edge else 0
            sy = ground - 8 - rise*f//38 - ((38-f)*(62+5*f))//38
            if t < 111:
                effect = 36
            elif t < 123:
                sy -= 10
                effect, w, h = 41, 20, 20
            else:
                effect = 37+(t-123)//5
        elif t >= 141:
            frame = min(16, 11+(t-141)//5)
    elif number == 146:
        # Footwork, windup, thrust and a long recovery.
        advance = min(16, t, 127-t)
        x += direction*advance
        frame = 1+(t//5)%6
        if 32 <= t < 62:
            frame = 7+(t-32)//5
        elif 62 <= t < 82:
            frame = min(15, 13+(t-62)//5)
            sx, sy, w, h = x+direction*33, y-12, 19, 5
        elif 82 <= t < 99:
            frame = 16
    elif number == 264:
        # Telescope and rush. Its low profile and fixed endpoint leave the
        # path overhead open, and the long turn is a safe window behind it.
        step = max(0, min(64, (t-53)*3, (155-t)*2))
        x += direction*step
        frame = 1+(t//6)%4
        if 30 <= t < 53:
            frame = (6, 8, 10, 14, 16)[(t-30)//5]
        elif 53 <= t < 92:
            frame = 53+(t-53)//7
        elif 92 <= t < 120:
            frame = 1
    elif number == 102:
        # Single shot; there is no secondary squad behind the landing.
        frame = 1 if t < 34 else 12
        if 52 <= t < 76:
            frame = 2 if t < 59 else 1
            sx += direction*(26+6*(t-52))
            sy -= 8
            effect, w, h = 31, 6, 3
        elif t >= 76:
            frame = 13+(t-76)//6
    elif number == 126:
        frame = 1
        if 22 <= t < 72:
            frame = min(20, 7+(t-22)//3)
        if 40 <= t < 92:
            sx += direction*94
            sy -= 6
            effect = 37
            if t >= 72:
                effect, frame, w, h = 38, 21, 80, 4
        elif t >= 92:
            frame = 23 if t < 112 else 1
    elif number == 243:
        # Crouch, raise the spear and commit. Do not chase into the ramp.
        frame = 1+(t//8)%5
        if t < 30:
            frame = 18
        elif t < 60:
            frame = (17, 16, 12, 10, 6)[(t-30)//6]
        elif t < 88:
            x += direction*min(22, (t-60)*2)
            frame = 14 if t < 70 else 15
            sx, sy, w, h = x+direction*51, y-5, 31, 5
        else:
            x += direction*max(0, 22-(t-88)//2)
            frame = 16 if t < 111 else 29
        # The low ceiling makes a full jump impossible. During the lowered
        # recovery pose allow passage and keep the exposed body attackable.
        e.write(at+60, 0x22 if t >= 88 else 0x23, "<H")

    for ent, px, py in ((at, x, y), (strike, sx, sy)):
        e.write(ent+2, px-me.scroll_x, "<h")
        e.write(ent+6, py-me.scroll_y, "<h")
    e.write(strike+20, int(direction > 0), "<H")
    e.write(strike+70, w | (h << 8), "<H")
    e.write(strike+60, int(w > 0), "<H")
    e.write(strike+84, (0x8000 | BANK_ID) if effect else 0, "<H")
    e.write(strike+86, effect, "<H")
    e.write(at+86, frame, "<H")
    e.write(at+0x80, (t+1) % duration, "<H")
