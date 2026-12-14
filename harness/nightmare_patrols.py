"""Attack sequences for the mid-castle route. All positions are world-space."""
from math import cos, sin, tau

from nightmare_art import BANK_ID

# Origin, ground (or flight center), first unoccupied texture page.
PLACEMENTS = {
    25: (512, 192, 76), 26: (296, 1038, 87),
    35: (320, 192, 80), 37: (153, 192, 80), 39: (1700, 108, 72),
    48: (1834, 508, 80), 51: (256, 448, 76),
    53: (351, 192, 86), 55: (464, 192, 78), 63: (536, 448, 78),
    85: (336, 176, 80), 92: (316, 192, 76), 103: (146, 322, 80),
}

# Center above ground, width/height radii and duration.
PROFILES = {
    97: (43, 16, 34, 182), 167: (41, 12, 32, 174),
    195: (0, 11, 13, 158), 122: (24, 10, 20, 140),
    227: (40, 6, 24, 144), 262: (30, 14, 25, 148),
    225: (0, 10, 10, 142), 323: (0, 9, 14, 148),
    261: (0, 25, 31, 176), 228: (33, 12, 28, 164), 138: (64, 10, 32, 172),
    188: (46, 13, 33, 172), 186: (46, 13, 33, 182), 389: (28, 11, 20, 160),
    190: (46, 13, 33, 155), 224: (49, 8, 31, 178), 116: (23, 9, 17, 138),
}


def rotate(e, actor, angle):
    e.write(actor+25, 4, "B")
    e.write(actor+30, angle & 4095, "<H")


def orbit(e, me, strike, x, y, t):
    # Three separated blades. Close them into the hilt for the recovery.
    radius = max(0, min(44, (t-17)*2, (132-t)*2))
    for i in range(3):
        at = strike + i*188
        angle = (t*33+1365*i) & 4095
        dx = int(cos(tau*angle/4096)*radius)
        dy = int(sin(tau*angle/4096)*radius)
        e.write(at+2, x+dx-me.scroll_x, "<h")
        e.write(at+6, y+dy-me.scroll_y, "<h")
        e.write(at+84, (0x8000 | BANK_ID) if radius > 14 else 0, "<H")
        e.write(at+86, 3, "<H")
        e.write(at+70, 0x0808 if radius > 30 else 0, "<H")
        e.write(at+60, int(radius > 30), "<H")
        rotate(e, at, angle-1024)


def motion(e, me, at, strike, card, number, x, y, t, d, distance, prey):
    sx, sy, effect, w, h = x, y, 0, 0, 0
    frame = 1
    if number == 97:
        # Plate Lord's weight returns along the floor after the swing.
        frame = 23 if t < 34 or t >= 138 else 24 if t < 57 else 25 if t < 99 else 26
        effect = 22
        reach = max(0, min(122, (t-54)*4, (138-t)*3))
        sx += d*(18+reach)
        sy += 32 - max(0, min(34, (t-32)*2, (78-t)*2))
        if 54 <= t < 132:
            w, h = 10, 10
    elif number == 167:
        frame = 41+(t//8)%3
        if 37 <= t < 57:
            frame = 44
        elif 57 <= t < 138:
            frame = 45+min(5, (t-57)//4)
            f = min(44, t-57)
            sx += d*(12+(distance-12)*f//44)
            sy += -24+54*f//44-f*(44-f)//10
            if f < 44:
                effect, w, h = 65, 10, 10
            elif t < 119:
                effect = 66+(t-101)//6
        elif t >= 138:
            frame = 53+min(2, (t-138)//9)
    elif number == 195:
        # Commit to the target before firing. Don't follow through the lift,
        # the chapel exit or the clockwork corridor beyond this landing.
        frame = 1+(t//5)%12
        y += abs(t%36-18)//2
        if t < 32:
            e.write(at+0x84, max(-12, min(51, prey.y-y)), "<h")
        if 32 <= t < 64:
            frame = min(16, 13+(t-32)//8)
        if 64 <= t < 101:
            travel = 16+(t-64)*4
            sx += d*travel
            sy += 9 + (e.read(at+0x84, "<h")-9)*travel//max(45, distance)
            if (card != 26 or sx >= 192) and abs(sx-x) < 148:
                effect, w, h = 17, 7, 5
    elif number == 122:
        # Guard, flash, then step in and riposte. The back remains open.
        frame = 1+(t//6)%5
        if 28 <= t < 55:
            frame = 17
        elif 55 <= t < 100:
            frame = 22+min(12, (t-55)//3)
            x += d*min(19, (t-55)*2, 100-t)
            if 73 <= t < 89:
                sx, sy, w, h = x+d*27, y-2, 16, 13
    elif number in (227, 224):
        # The sword itself is the moving hurtbox. Long tell and a clear
        # retreat window for the party to go past the protected chest.
        frame = 2 if number == 224 or 43 <= t < 56 else 1
        f = min(44, max(0, t-56))
        x += d*min(distance, f*3, max(0, (PROFILES[number][3]-t)*3))
        y += f*(44-f)//24 - max(0, min(24, t-24, 69-t))
        turn = min(1024, max(0, min((t-30)*40, (108-t)*40)))
        rotate(e, at, -turn*d)
        e.write(at+70, 0x0617 if turn > 512 else 0x1706, "<H")
        e.write(at+60, 0x22 if t > 103 or (card == 112 and t < 30) else 0x23, "<H")
    elif number == 262:
        frame = 1+(t//8)%4
        if 33 <= t < 94:
            frame = 6+min(12, (t-33)//4)
            x += d*max(0, min(18, t-42, 94-t))
            if 56 <= t < 76:
                sx, sy, w, h = x+37*d, y, 19, 14
    elif number in (225, 323):
        # Fly along a short arc, never through the adjacent shopping door.
        frame = (1+(t//5)%6 if number == 225 else 8+(t//6)%6)
        y += abs(t%36-18)-9
        if t < 32:
            e.write(at+0x84, min(64, max(-44, prey.y-y)), "<h")
        if 45 <= t < 115:
            f = t-45
            weight = min(32, f, 70-f)
            y += e.read(at+0x84, "<h")*weight//32
            x += d*min(distance+6, 104)*weight//32
            if number == 225 and 60 <= t < 91:
                effect, w, h = 7+(t-60)//4, 7, 7
                sx, sy = x+18*d, y+4
    elif number == 261:
        frame = 1 if t < 35 else 2 if t < 57 else 3 if t < 109 else 1
        y += abs(t%56-28)//2
        if 68 <= t < 109:
            f = t-68
            sx += d*(21+f*3)
            sy += 12+f*4//5
            effect, w, h = 6+f//4%3, 11, 12
    elif number == 228:
        y -= 12 + abs(t%60-30)//2
        frame = 1+(t//7)%4
        if 38 <= t < 78:
            frame = 6+(t-38)//5
        if 78 <= t < 115:
            frame = min(21, 18+(t-78)//6)
            x += d*min(55, (t-78)*4, (115-t)*3)
            if t < 104:
                sx, sy, w, h = x+42*d, y-11, 26, 6
    elif number == 138:
        x += d*max(0, min(60, t-33, (155-t)*2))
        y += abs(t%54-27)//2-7
        orbit(e, me, strike, x, y, t)
    elif number in (186, 188, 190):
        hammer = number == 186
        frame = 21 if t < 33 or t >= 116 else 22 if t < 73 else 23 if t < 99 else 24
        x += d*max(0, min(22, (t-63)*2, (134-t)))
        effect = {186: 18, 188: 20, 190: 19}[number]
        sx, sy = x+19*d, y+5
        angle = -300
        if 33 <= t < 73:
            angle = -300-(t-33)*17
        elif 73 <= t < 116:
            angle = min(1080, -980+(t-73)*160)
            sx += d*min(5, t-73)
            sy += min(6, t-73)
            if 82 <= t < 103:
                w, h = (30, 15) if hammer else (19, 9)
        rotate(e, strike, angle*d)
    elif number == 389:
        frame = 1+(t//7)%6
        if 32 <= t < 56:
            frame = 10
        elif 56 <= t < 100:
            f = t-56
            frame = (7, 8, 9, 10)[f//11]
            x += d*min(distance+24, f*3)
            y -= f*(44-f)//6
        elif t >= 100:
            x += d*min(distance+24, (160-t)*3)
            frame = 11
            e.write(at+60, 0x22, "<H")
        if t == 0:
            e.write(at+60, 0x23, "<H")
    elif number == 116:
        frame = 1+t//6%6
        if 30 <= t < 60:
            frame = 7+(t-30)//6
        elif 60 <= t < 100:
            frame = 12
            f = t-60
            sx += d*(12+f*5//2)
            sy += f*(f-36)//12-12
            effect, w, h = 21, 6, 6
            rotate(e, strike, d*f*192)
    return x, y, frame, sx, sy, effect, w, h


# V5 exclusions are local to this variant. Only retire the named actor
# and its own children. Never alter spawn records or persistent kills.
EXCLUDES = {
    (74, 153): ((82, 76, 108), (86, 76, 108)),
    (53, 386): ((116, 50, 6), (117, 52, 7)),
    (85, 389): ((84, 50, 71), (85, 54, 74)),
    (103, 195): ((128, 88, 304),),
}


def separate(e, card, number):
    for slot, kind, enemy in EXCLUDES.get((card, number), ()):
        at = e.entity(slot)
        if e.read(at+38, "<H") == kind and e.read(at+58, "<H") == enemy:
            e.write_bytes(at, bytes(188))
