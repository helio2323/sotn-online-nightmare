"""Optional V5 encounters. Never start an arena or own a story flag."""

from nightmare_caverns import path

PLACEMENTS = {
    139: (174, 208, 80), 140: (503, 645, 80), 141: (512, 160, 80),
    145: (1152, 208, 68), 146: (659, 192, 80), 147: (618, 175, 76),
}
PROFILES = {
    328: (25, 9, 20, 158), 254: (29, 18, 19, 202), 366: (34, 14, 26, 189),
    370: (24, 22, 26, 215), 203: (43, 17, 32, 188), 337: (59, 10, 17, 196),
}
ALL = (1, 2, 3)


class Visits:
    def __init__(self):
        self.current = self.card = self.colosseum = None
        self.seen = set()
        self.gaibon = False
        self.both = False

    def pick(self, e, me, normal):
        key = me.stage, me.room_id
        if me.stage not in (6, 25):
            self.gaibon = False
        if me.stage != 10:
            self.colosseum = None
        if not me.room_frames:
            self.current = None
            return normal
        if self.current != key:
            self.current = key
            self.both = False
            self.card = None
            if key == (10, 72) and self.colosseum != 146:
                if key in self.seen or e.read("g_Settings", "<I", 0x30+4*4):
                    self.card = self.colosseum = 139
            elif key == (10, 48) and self.colosseum != 139:
                if e.read("g_Settings", "<I", 0x30+4*4):
                    self.card = 146
            elif key == (6, 136) and not self.gaibon:
                self.card = 140
            elif key == (9, 120) and e.read("g_CastleFlags", "B", 0xc3):
                self.card = 141
            elif key == (7, 16) and key in self.seen:
                # The Entrance generator shares its pool with other
                # zombies. Use the plan's fixed-slot fallback in NP3 02.
                self.card = 145
            elif key == (13, 32) and key in self.seen:
                # On this roof the two silhouettes would fill the lane.
                # Replace the knight rather than adding a second hitbox.
                self.card = 147
            if key in ((10, 72), (7, 16), (13, 32)):
                self.seen.add(key)
        if self.card:
            return self.card, normal[1] if normal else 0x8018002c, ALL
        return normal

    def soldier(self, e, mark):
        standing = []
        for slot in (80, 82):
            at = e.entity(slot)
            if e.read(at+120) == mark and e.read(at+124, "<H") == 203:
                return slot
            if (e.read(at+38, "<H") == 38 and e.read(at+58, "<H") == 124 and
                    e.read(at+62, "<h") > 0 and not e.read(at+52) & 256):
                standing.append(slot)
        if len(standing) == 2:
            self.both = True
        elif self.both and len(standing) == 1 and self.colosseum != 146:
            self.colosseum = 146
            return standing[0]
        return None


def motion(e, me, at, number, x, y, t, d, distance):
    sx, sy, effect, w, h = x, y, 0, 0, 0
    if number == 328:
        # Trevor's whip faces right in the source. No full-screen lash.
        e.write(at+20, int(d < 0), "<H")
        frame = 7+t//9%3
        if 34 <= t < 59:
            frame = 34+(t-34)//5
        elif 59 <= t < 90:
            frame = 39+min(6, (t-59)//4)
            sx, sy, w, h = x+d*50, y-3, 39, 4
        elif 90 <= t < 116:
            frame = 46 if t < 102 else 50
        free = t >= 96
    elif number == 254:
        e.write(at+36, 182, "<H")
        frame = 1+t//6%4
        f = path(t, 54, 154, 50)
        x += d*min(95, distance)*f//50
        y += f*42//50-abs(t%42-21)//3
        if 54 <= t < 154:
            frame = 14+(t//6)%4
            guard = e.entity(128)
            if e.read(guard+38, "<H") == 38 and e.read(guard+58, "<H") == 128:
                e.write_bytes(guard, bytes(188))
        free = t < 45 or t >= 151
    elif number == 366:
        # Grounded sword arc only. No gaze or petrifying hit category.
        frame = 1+t//11%2
        if 33 <= t < 77:
            frame = 3+min(9, (t-33)//4)
        elif 77 <= t < 104:
            frame = 13+(t-77)//5
            if 88 <= t < 102:
                sx, sy, w, h = x+d*29, y-1, 20, 6
        free = t >= 104
    elif number == 370:
        frame = 1+t//8%6
        e.write(at+20, int(d < 0), "<H")
        x += d*path(t, 34, 201, 71)
        if 62 <= t < 120:
            frame = 7+min(11, (t-62)//5)
            if 99 <= t < 118:
                sx, sy, w, h = x+d*43, y+3, 23, 14
        free = t >= 128
    elif number == 203:
        frame = 1+t//9%4
        x += d*path(t, 67, 165, 66)
        if 38 <= t < 77:
            frame = 9+(t-38)//10
        elif 77 <= t < 117:
            frame = 18 if t < 92 else 15
            if t < 99:
                sx, sy, w, h = x+d*43, y+7, 23, 13
        free = t > 117
    else:
        frame = 169+t//6%11
        y -= abs(t%46-23)//3
        if 41 <= t < 73:
            frame = 180+(t-41)//4
        elif 73 <= t < 126:
            f = t-73
            sx, sy = x+d*(17+f*2), y+f*2
            frame, effect, w, h = 187, 196, 14, 14
        free = t >= 126
    e.write(at+60, 0x22 if free else 0x23, "<H")
    return x, y, frame, sx, sy, effect, w, h
