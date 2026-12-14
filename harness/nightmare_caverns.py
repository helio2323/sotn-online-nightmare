"""Waterline, mine and dry crypt. Room-specific bypasses stay open."""
from nightmare_patrols import orbit

PLACEMENTS = {
    70: (136, 98, 80), 71: (145, 278, 72), 74: (218, 544, 80),
    77: (345, 191, 76), 78: (59, 655, 76), 80: (796, 176, 72),
    86: (248, 403, 76), 94: (1104, 192, 76), 96: (207, 544, 76),
    98: (994, 960, 80),
}

PROFILES = {
    221: (0, 8, 23, 168), 217: (0, 9, 21, 176), 38: (0, 17, 10, 158),
    350: (0, 24, 13, 190), 61: (26, 10, 21, 159), 153: (24, 10, 19, 158),
    233: (44, 19, 35, 242), 79: (44, 12, 30, 171),
    136: (44, 9, 24, 175), 229: (56, 10, 20, 155),
    131: (18, 13, 15, 163), 392: (7, 17, 22, 184),
    23: (34, 13, 25, 195), 239: (89, 14, 18, 142), 14: (24, 10, 18, 157),
    40: (15, 6, 11, 102), 41: (16, 11, 13, 138), 71: (49, 17, 37, 186), 372: (24, 9, 19, 160),
}


def path(t, start, end, reach):
    """Travel out and return to a fixed origin without retargeting."""
    half = (end-start)//2
    return max(0, min(half, t-start, end-t))*reach//half


def motion(e, me, at, strike, card, number, x, y, t, d, distance, prey):
    sx, sy, effect, w, h = x, y, 0, 0, 0
    frame = 1
    if number in (221, 217):
        # Keep the exit from the shaft clear even when a second player
        # reaches it during a cast. The projectile has no status effect.
        y += abs(t%48-24)//2
        frame = 1+t//7%8
        if 36 <= t < 73:
            frame = 33+(t//6)%6 if number == 221 else 18+(t//7)%4
        elif 73 <= t < 116:
            f = t-73
            sx, sy = x+d*(12+2*f), y+9+f
            effect = 45+f//6 if number == 221 else 24+f//9%3
            if 80 <= sx <= 179 and sy < 151:
                w, h = 6, 7
            else:
                effect = 0
    elif number == 350:
        # Two different rush lengths, split by an unmistakable pause.
        frame = 1+t//6%4
        if 27 <= t < 40 or 98 <= t < 113:
            frame = 5
        x += d*(path(t, 40, 88, 63)+path(t, 113, 177, 81))
        y += abs(t%32-16)//2
    elif number == 38:
        y += 10
        frame = 1+t//7%8
        if 33 <= t < 71:
            frame = 9+(t//7)%5
            y -= path(t, 33, 71, 36)
        elif 71 <= t < 123:
            x += d*path(t, 71, 123, 35)
            sx, sy = x+d*27, y+11
            if t < 98:
                w, h = 15, 6
    elif number in (61, 153):
        # Land on the wide right-hand shelf, never in the stairwell.
        frame = 1+t//8%5
        if 31 <= t < 56:
            frame = 6 if number == 61 else 10
        if 56 <= t < 94:
            f = t-56
            frame = 7+f//5 if number == 61 else 12
            y -= f*(38-f)//8
        leap = d*path(t, 56, 148, 55)
        x = x+leap if isinstance(card, tuple) else max(157, min(231, x+leap))
        if number == 153 and 90 <= t < 108:
            frame = 16+(t-90)//6
            sx, sy, w, h = x, y+16, 27, 6
    elif number in (233, 79):
        ctulhu = number == 233
        f = t%121 if ctulhu else t
        frame = (1, 3, 5, 3)[f//6%4] if ctulhu else 4+f//7%5
        if 26 <= f < 57:
            frame = 8+(f-26)//5 if ctulhu else 10+(f-26)//6
        elif 57 <= f < 99:
            k = f-57
            frame = 15 if ctulhu else 16
            ice = ctulhu and t >= 121
            sx = x+d*(24+3*k)
            sy = y + (-1 if ice else 14)
            effect = (44 if ice else 38+k//5%5) if ctulhu else 20+k//5
            if 221 <= sx < 455:
                w, h = (7, 19) if ice else (9, 8)
            else:
                effect = 0
    elif number == 136:
        y += abs(t%54-27)//2
        orbit(e, me, strike, x, y, t)
    elif number == 229:
        x += path(t, 15, 139, 40)
        y += abs(t%40-20)//2
        frame = 1+t//5%8
        if 34 <= t < 61:
            frame = 9+(t-34)//5
        if 61 <= t < 102:
            sx, sy = x+d*(t-61)*2, y+16+t-61
            if 20 < sx < 129:
                effect, w, h = 29+(t//4)%4, 6, 6
    elif number == 131:
        frame = 1+t//8%4
        if 32 <= t < 82:
            frame = 5+(t-32)//4
        if 64 <= t < 128:
            sx, sy = x+d*min(distance, 88), y+9
            if t < 84:
                effect = 21
            else:
                effect = 18+(t//6)%3
                w, h = 12, 9
    elif number == 392:
        # One plant. Its root starts with a small bud, never at a doorway.
        frame = 1 if t < 25 else 3+(t//6)%13
        e.write(at+18, -17, "<h")
        e.write(at+60, 0x22 if t < 25 else 0x23, "<H")
        if 46 <= t < 137:
            sx, sy = x+d*min(distance, 66), y+2
            effect = 40+min(5, (t-46)//7)
            if t >= 76:
                frame = 24+t//6%7
                w, h = 9, 9
    elif number == 23:
        frame = 1+t//7%6
        if 34 <= t < 62:
            frame = 7+(t-34)//7
        elif 62 <= t < 144:
            frame = 12+(t//5)%5
            y -= path(t, 62, 144, 10)
            x += d*path(t, 62, 144, 47)
            sx = x+d*min(56, (t-62)*2)
            sy = 396
            effect = 29+(t//6)%9
            if 85 <= t < 128:
                w, h = 11, 11
        e.write(at+60, 0x22 if t >= 144 else 0x23, "<H")
    elif number == 239:
        frame = 1+t//5%6
        f = path(t, 43, 123, 40)
        x += d*distance*f//40
        y += 53*f//40 + abs(t%32-16)//2
        if 58 <= t < 92:
            frame = 7+(t//7)%3
    elif number == 14:
        frame = 1+t//7%3
        if 38 <= t < 122:
            frame = 7+(t//6)%4
            effect = 4+(t//8)%3
            sx, sy = x+d*path(t, 38, 122, 105), y-13-path(t, 38, 122, 19)
            w, h = 8, 8
    elif number == 40:
        # The pilot jumps after the armor breaks. Never stack two jumps.
        f = min(38, max(0, t-24))
        frame = 16+min(4, f//8)
        x = max(162, min(222, x+d*path(t, 24, 100, 45)))
        y -= f*(38-f)//9
    elif number == 41:
        frame = 1+t//6%3
        if 29 <= t < 73:
            f = t-29
            x += d*min(35, f*2)
            y -= f*(44-f)//10
            frame = 4+f//9
        elif t >= 73:
            x += d*min(35, 138-t)
            frame = 9
    elif number == 71:
        frame = 25+t//7%6
        if 41 <= t < 70:
            frame = 31+(t-41)//6
        elif 70 <= t < 119:
            frame = 36
            sx, sy = x+d*(26+(t-70)*3), y+26
            effect, w, h = 53+(t//4)%9, 10, 9
        e.write(at+60, 0x22 if 110 <= t < 169 else 0x23, "<H")
    elif number == 372:
        # The duplicate never starts an arena, owns a save flag or moves
        # the player. Stay on the near side of the stairs.
        f = path(t, 49, 129, 40)
        x = max(961, min(1140, x+d*min(112, distance+14)*f//40))
        y -= (40*40-(t-89)**2)//27 if 49 < t < 129 else 0
        frame = 7 if 30 <= t < 49 else 11 if f else 1+t//6%6
        if 80 <= t < 101:
            frame = 10
            sx, sy, w, h = x+d*18, y-3, 12, 7
        e.write(at+20, int(d < 0), "<H")
        e.write(at+60, 0x22 if t > 120 else 0x23, "<H")
    return x, y, frame, sx, sy, effect, w, h


def entourage(e, me, at, body, mark):
    """The gremlin uses the displaced emitter slot and the crypt's own bank."""
    helper = at+2*188
    alive = e.read(at+0x78) == mark and e.read(at+62, "<h") > 0 and not e.read(at+52) & 256
    if e.read(helper+0x78) != mark:
        if not alive or e.read(helper+38, "<H") or e.read(at+0x80, "<H") != 92:
            return
        from struct import pack_into
        raw = body(e, 71, 225, 0)
        pack_into("<H", raw, 22, 568)
        pack_into("<I", raw, 52, 0x88000000)
        pack_into("<H", raw, 70, 0x0909)
        pack_into("<HHHH", raw, 84, 0x800a, 1, 0, 79)
        e.write_bytes(helper, raw)
    t = e.read(helper+128, "<H")
    if not alive or t >= 138 or e.read(helper+62, "<h") <= 0 or e.read(helper+52) & 256:
        e.write_bytes(helper, bytes(188))
        return
    sign = 1 if e.read(helper+20, "<H") else -1
    if not t:
        sign = 1 if me.x >= 248 else -1
        e.write(helper+20, int(sign > 0), "<H")
    x = 243+sign*path(t, 15, 134, 78)
    y = 362+path(t, 29, 103, 19)
    e.write(helper+2, x-me.scroll_x, "<h")
    e.write(helper+6, y-me.scroll_y, "<h")
    e.write(helper+86, 1+t//5%6, "<H")
    e.write(helper+128, t+1, "<H")
