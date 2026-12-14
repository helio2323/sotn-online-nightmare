"""Room-bound patrols, projectiles and surprise fights for the V5 route.

Use room coordinates, never a player's viewport. A visitor and its single
strike both use the normal entity collision pass. Clocks and locked aim are
in shared entity state so a new authority can finish an attack in progress.
"""
from struct import pack, pack_into

from nightmare_art import BANK_ID, PALETTE
import nightmare_patrols as patrols
import nightmare_caverns as caves
import nightmare_surprises as surprises
import nightmare_inverted as reverse
from nightmare_v5 import TARGETS


# Card: world x, floor top, first free sprite page.
PLACEMENTS = {
    **reverse.PLACEMENTS,
    **surprises.PLACEMENTS,
    110: (1584, 1960, 76), 111: (1584, 1960, 76),
    112: (426, 1848, 82),
    99: (640, 175, 76), 100: (990, 848, 80),
    116: (1152, 208, 80), 117: (512, 208, 68),
    **patrols.PLACEMENTS,
    **caves.PLACEMENTS,
    14: (1702, 192, 80),
    17: (312, 1136, 80),
    24: (144, 160, 75),
    137: (1702, 192, 80),
    138: (512, 192, 72),
    6: (128, 704, 76),
    9: (280, 672, 78),
    10: (288, 128, 80),
    136: (809, 160, 76),
}

# Enemy: center above floor, hurtbox half-width and half-height, cycle.
PROFILES = {
    **surprises.PROFILES,
    37: (10, 18, 8, 127), 396: (40, 12, 31, 178), 280: (34, 12, 27, 210),
    77: (49, 18, 34, 187), 183: (28, 14, 26, 186),
    271: (37, 12, 23, 148),
    **patrols.PROFILES,
    **caves.PROFILES,
    31: (30, 21, 24, 188),
    124: (19, 9, 16, 128),
    133: (41, 20, 30, 166),
    206: (24, 12, 19, 152),
    211: (29, 15, 24, 184),
    253: (24, 9, 18, 124),
    322: (53, 10, 27, 146),
    386: (43, 16, 31, 184),
    6: (31, 12, 27, 156),
    165: (36, 14, 27, 169),
    146: (24, 10, 20, 128),
    264: (36, 12, 28, 156),
    102: (16, 10, 14, 142),
    126: (20, 9, 18, 164),
    243: (32, 15, 26, 196),
}


def companion(at, card):
    # The adjacent Marionettes are independent. Keep both of them.
    # TOP 02 has another Flea Rider in slot 118. Slot 133 is spare.
    if card in reverse.SWAPS:
        return at + (reverse.STRIKE - reverse.SWAPS[card][0])*188
    return at + {17: 6, 112: 16, 141: 6}.get(card, 1)*188


# Child slots occupied by the actor being replaced. An unexpected slot
# belongs to someone else, so leave the original encounter untouched.
CHILDREN = {
    **reverse.CHILDREN,
    139: (76,), 146: (39,), 147: (60, 61, 61),
    110: (42,), 111: (42,),
    99: (60, 61, 61), 100: (71,), 117: (86,)*14+(91, 91, 0, 86),
    74: (59,), 77: (31, 31), 78: (34, 0, 0), 86: (72, 72),
    96: (24, 23, 23), 98: (53, 53),
    25: (34,), 35: (52,), 37: (75,), 39: (62,), 48: (40,),
    51: (65,)*16, 53: (55,), 55: (35,), 63: (61, 62),
    85: (69,), 92: (79,), 103: (57,),
}


def available(e, at, card):
    if card in reverse.SWAPS:
        if any(e.read(e.entity(i)+38, "<H") for i in range(reverse.STRIKE, reverse.STRIKE+3)):
            return False
        return all(e.read(at+i*188+38, "<H") in (0, kind)
                   for i, kind in enumerate(CHILDREN.get(card, ()), 1))
    if card in CHILDREN:
        return all(e.read(at+i*188+38, "<H") in (0, kind)
                   for i, kind in enumerate(CHILDREN[card], 1))
    if card in (14, 137):
        # A Diplocephalus is 19 entities, including its rider. Verify the
        # complete family before touching any of the subordinate slots.
        kinds = [34]*4 + [35]*4 + [36]*7 + [37]*2 + [38]
        return all(e.read(at+i*188+38, "<H") in (0, k) for i, k in enumerate(kinds, 1))
    return e.read(companion(at, card)+38, "<H") in (0, {24: 75, 138: 52}.get(card))


def init(e, at, card, number, body):
    _, _, _, kind, before, *_ = (reverse.TARGETS[card] if card in reverse.TARGETS else TARGETS[116 if card == 145 else card])
    _, _, page = PLACEMENTS[card]
    _, width, height, _ = PROFILES[number]
    actor = body(e, kind, number, e.read(at+50, "<H"))
    strike = body(e, kind, number, 0)
    for raw in (actor, strike):
        pack_into("<H", raw, 90, page)
        pack_into("<H", raw, 0x7c, number)
        if number == 350:
            pack_into("<H", raw, 64, 50)
        if number in (221, 217, 366):
            # No curse, freeze or petrification for the shoreline variants.
            pack_into("<H", raw, 66, 0x20)
        if number == 224 and card == 63:
            # The hidden chest is optional. Cap this guard at 40 ATK.
            pack_into("<H", raw, 64, 40)
        if card in surprises.PLACEMENTS or card in (86, 110, 111, 136, 137, 138) or number in (323, 372):
            # An arena ID here would pull other players in and mark a boss
            # fight. Preserve the displaced enemy's kill/drop identity.
            pack_into("<H", raw, 58, before)
    pack_into("<I", actor, 52, 0x88000000)
    pack_into("<BB", actor, 70, width, height)
    pack_into("<HH", actor, 84, 0x8000 | BANK_ID, 1)
    pack_into("<I", strike, 52, 0x0c000000)
    pack_into("<HH", strike, 60, 0, 32767)
    if number == 350:
        # The lake animates its own water palette. Use its live bank.
        pack_into("<H", actor, 84, 0x8009)
        pack_into("<H", actor, 22, 539)
        pack_into("<H", actor, 90, 80)
    if card == 112:
        pack_into("<H", actor, 84, 0x8000 | (BANK_ID-1))
        pack_into("<H", actor, 22, PALETTE+10)
    if number in (253, 372):
        pack_into("<H", actor, 84, 0x8000 | (BANK_ID-1))
        pack_into("<H", actor, 22, PALETTE+6)
    if card in (14, 137):
        e.write_bytes(at+188, bytes(188*18))
    if len(CHILDREN.get(card, ())) > 1 or card in reverse.CHILDREN:
        e.write_bytes(at+188, bytes(188*len(CHILDREN[card])))
    e.write_bytes(at, actor)
    e.write_bytes(companion(at, card), strike*(3 if number in (136, 138) else 1))


def update(e, me, at, card, number, prey):
    origin, ground, _ = PLACEMENTS[card]
    above, _, _, duration = PROFILES[number]
    strike = companion(at, card)
    t = e.read(at + 0x80, "<H")
    if e.read(at + 62, "<h") <= 0 or e.read(at + 52) & 0x100:
        if number in (136, 138):
            e.write_bytes(strike+188, bytes(376))
        # Stop all damage on the first death frame, including a live beam.
        e.write(strike+60, 0, "<H")
        e.write(strike+84, 0)
        e.write(at+60, 0, "<H")
        e.write(at+25, 1, "B")
        if t >= 316:
            e.write_bytes(strike, bytes(188))
            e.write_bytes(at, bytes(188))
        else:
            e.write(at+0x80, max(t, 299)+1, "<H")
        return

    if card in (77, 78, 80, 112):
        # Give a party arriving via a room transition time to take control.
        grace = e.read(at+0x88, "<H")
        if grace < 57:
            e.write(at+0x88, grace+1, "<H")
            t = 0
    x, y = origin, ground - above
    if t < 30:
        dx = prey.x - x
        if abs(dx) > 182 or abs(prey.y-y) > 69:
            t = 0
        if number in (195, 261):
            if abs(dx) > 112 or abs(prey.y-y) > 66 or (card == 26 and prey.x < 192):
                t = 0
        e.write(at+20, int(dx > 0), "<H")
        e.write(at+0x82, max(38, min(abs(dx), 116)), "<H")
    distance = e.read(at+0x82, "<H")
    direction = 1 if e.read(at+20, "<H") else -1
    frame = 1
    sx, sy, effect, w, h = x, y, 0, 0, 0

    # Free fall over the crumbling bridge is outside the attack lane.
    if card == 112 and e.read(at+0x88, "<H") < 57:
        e.write(at+60, 0x22, "<H")
    if card == 100:
        if not (898 <= prey.x < 1060 and 733 <= prey.y <= 841):
            t = 0
        distance = min(distance, 72 if direction < 0 else 52)

    if number in (253, 372) and t >= 30:
        direction *= -1
    if number in surprises.PROFILES:
        x, y, frame, sx, sy, effect, w, h = surprises.motion(
            e, me, at, number, x, y, t, direction, distance)
    elif number in caves.PROFILES:
        x, y, frame, sx, sy, effect, w, h = caves.motion(
            e, me, at, strike, card, number, x, y, t, direction, distance, prey)
    elif number in patrols.PROFILES:
        x, y, frame, sx, sy, effect, w, h = patrols.motion(
            e, me, at, strike, card, number, x, y, t, direction, distance, prey)
    elif number == 37:
        # Low tell, leap and settle on the same long ledge.
        if 33 <= t < 77:
            f = t-33
            frame = 2+min(8, f//5)
            y -= f*(44-f)//12
        x += direction*caves.path(t, 33, 121, 63)
        e.write(at+60, 0x22 if t >= 83 else 0x23, "<H")
    elif number == 396:
        frame = 1+t//10%3
        if 32 <= t < 68:
            frame = 4+(t-32)//7
        elif 68 <= t < 107:
            frame = 9+min(5, (t-68)//4)
            if 74 <= t < 96:
                sx, sy, w, h = x+direction*43, y+1, 24, 6
        x += direction*caves.path(t, 66, 132, 34)
        e.write(at+60, 0x22 if t >= 107 else 0x23, "<H")
    elif number == 280:
        # Landing, takeoff, a single low pass, then a recovery window.
        frame = 1+t//10%3
        if 30 <= t < 57:
            frame = 4+(t-30)//5
        elif 57 <= t < 179:
            frame = 10+(t-57)//4%8
            y -= caves.path(t, 57, 179, 72)-caves.path(t, 90, 146, 55)
            x += direction*caves.path(t, 75, 169, min(120, distance+19))
        e.write(at+60, 0x23 if 45 <= t < 163 else 0x22, "<H")
    elif number == 77:
        # Outbound and returning wheel follow the roof's 1:2 slope.
        frame = 1+t//9%5
        if 34 <= t < 62:
            frame = 6+(t-34)//7
        elif 62 <= t < 136:
            f = caves.path(t, 62, 136, 71)
            frame = 10+min(3, (t-62)//6)
            sx, sy = x+direction*(36+f), y+9
            if card == 99:
                sy += f//2
            effect, w, h = 16, 13, 13
        e.write(at+60, 0x22 if t >= 136 else 0x23, "<H")
    elif number == 183:
        # Lower then upper skull. Only one shot at a time.
        frame = 26
        if 31 <= t < 51:
            frame = 27+(t-31)//10
        elif 93 <= t < 113:
            frame = 29+(t-93)//10
        elif 51 <= t < 88 or 113 <= t < 150:
            sx = x+direction*(16+2*((t-51)%62))
            sy = y+(11 if t < 88 else -14)
            if 906 <= sx <= 1054:
                effect, w, h = 23, 7, 7
    elif number == 271:
        frame = 8+t//9%2
        if 34 <= t < 57:
            frame = 10
            y -= t-34
        if 57 <= t < 119:
            frame = 11
            y -= max(0, 23-(t-57))
            x += direction*caves.path(t, 57, 119, min(distance, 79))
            if 64 <= t < 90:
                sx, sy, w, h = x+direction*22, y+4, 5, 21
        e.write(at+60, 0x22 if t >= 108 else 0x23, "<H")
    elif number == 211:
        # One long, committed leap. The club is only active on landing.
        frame = 1+(t//6)%4
        f = min(44, max(0, t-48))
        if t >= 48:
            x += direction*min(f*3, distance+22, (184-t)*2)
        if 28 <= t < 48:
            frame = 10
        elif 48 <= t < 92:
            y -= f*(44-f)//8
            frame = 11+min(2, f//14)
        elif 92 <= t < 119:
            frame = 14+min(2, (t-92)//6)
            if t < 109:
                sx, sy, w, h = x+direction*51, y+14, 29, 7
    elif number == 31:
        # Gorgon braces, rushes and recovers. Leave the upper lane open.
        f = max(0, min((t-56)*3, 126, (188-t)*2))
        x += direction*f
        frame = 38 if 28 <= t < 56 or f and (t//5)%2 else 37
        if 56 <= t < 99:
            sx, sy, w, h = x+direction*30, y+5, 12, 8
    elif number == 124:
        x += direction*max(0, min(20, (t-46)*2, 128-t))
        frame = 1+(t//6)%5
        if 30 <= t < 60:
            frame = 9+(t-30)//4
        elif 60 <= t < 87:
            frame = 17+min(5, (t-60)//4)
            if t < 75:
                sx, sy, w, h = x+direction*26, y-4, 16, 5
    elif number == 322:
        # Pitch from the perch, then settle back on the same platform.
        f = min(48, max(0, t-50))
        frame = 7 if 30 <= t < 50 else 1+(t//12)%2
        x += direction*f*(48-f)//18
        y -= f*(48-f)//16
        if 68 <= t <= 91:
            sx, sy, w, h = x, y+35, 6, 16
    elif number == 133:
        f = max(0, min(46, (t-55)*2, 166-t))
        x += direction*f
        frame = 1+(t//6)%5
        if 30 <= t < 55:
            frame = 11+(t-30)//7
        elif 55 <= t < 96:
            frame = 6+(t//6)%5
            sx, sy, w, h = x+direction*36, y+7, 21, 4
    elif number == 386:
        frame = 1+(t//9)%4
        if 36 <= t < 80:
            frame = 9+(t-36)//11
        elif 80 <= t < 117:
            frame = 15
            if t < 96:
                sx, sy, w, h = x+direction*45, y+15, 25, 13
        # The ledge is shallow. Walk past while the axe is down.
        e.write(at+60, 0x22 if 96 <= t < 161 else 0x23, "<H")
    elif number == 206:
        # Chase within a two-screen leash. No arena state or forced pull.
        last = e.read(at+0x84, "<H") or origin
        delta = prey.x-last
        x = last
        if t < 42:
            if abs(delta) > 58:
                x += 2 if delta > 0 else -2
            direction = 1 if delta > 0 else -1
            e.write(at+20, int(direction > 0), "<H")
        frame = 1+(t//7)%6
        if 42 <= t < 68:
            frame = 13+min(4, (t-42)//5)
        elif 68 <= t < 100:
            f = t-68
            x += direction*3
            y -= f*(32-f)//4
            frame = (7, 8, 9, 10, 10, 11, 11, 12)[f//4]
        elif 100 <= t < 116:
            frame = 18+(t-100)//4
            sx, sy, w, h = x+direction*22, y-7, 11, 6
        if abs(prey.x-origin) > 256:
            x = last + max(-2, min(2, origin-last))
            y, frame, w, h = ground-above, 1, 0, 0
        x = max(origin-248, min(origin+248, x))
        e.write(at+0x84, x, "<H")
        e.write(at+60, 0x22 if t >= 116 else 0x23, "<H")
    elif number == 253:
        # Echo the approach, lock the dash, then leave a safe gap.
        f = max(0, min(distance, (t-48)*4, (124-t)*2))
        x += f*direction
        frame = 1+(t//5)%6
        if 30 <= t < 48:
            frame = 7
        elif 48 <= t < 77:
            frame = 10
            sx, sy, w, h = x+direction*14, y-4, 9, 6
        e.write(at+20, int(direction < 0), "<H")
        e.write(at+60, 0x22 if t >= 77 else 0x23, "<H")
    elif number == 6:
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
            rise = 32 if edge and card != 100 else 0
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

    if number in (136, 138):
        e.write(at+2, x-me.scroll_x, "<h")
        e.write(at+6, y-me.scroll_y, "<h")
        e.write(at+86, frame, "<H")
        e.write(at+0x80, (t+1) % duration, "<H")
        return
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
