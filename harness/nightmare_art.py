"""Resolve a guest enemy's frames from the player's Ultimate disc, at run time.

No images or overlay code in a preset. Resolve only the selected animation
table, compressed pages and palettes. Keep the native sprite renderer.
"""
import mmap
from struct import pack, pack_into, unpack_from

from link.portraits import track, _span
from nightmare_native import OVERLAY, QUEUE_DATA

BANKS = QUEUE_DATA + 0x100
API_BANKS = 0x8003c788
POSES = BANKS + 0x100
BANK_ID = 63
PALETTE = 0x2bd


def overlay(disc, stage):
    from patcher import find_file
    folder = "BOSS" if "BO" in stage else "ST"
    with open(track(disc), "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as image:
        first, length = find_file(image, f"{folder}/{stage}/{stage}.BIN")
        return _span(image, first, 0, length)


def tile(data, offset):
    """One compressed 128x128 stage tile to 32-word rows, low nibble first."""
    dictionary = data[offset:offset+8]
    stream = (n for byte in data[offset+8:offset+0x5000] for n in (byte >> 4, byte & 15))
    pixels = bytearray()
    while len(pixels) < 16384:
        code = next(stream)
        if code == 15:
            break
        if 7 <= code <= 14:
            mode, ink = divmod(dictionary[code-7], 16)
            if mode == 6:
                pixels.extend(bytes(ink+3))
            elif mode in (1, 2):
                pixels.extend([ink] * mode)
            else:
                raise ValueError("Invalid tile dictionary")
        elif code == 0:
            pixels.extend(bytes(19 + next(stream)*16 + next(stream)))
        elif code == 6:
            pixels.extend(bytes(3 + next(stream)))
        elif code == 5:
            pixels.extend([next(stream)] * (3 + next(stream)))
        elif code <= 2:
            pixels.extend([next(stream)] * code)
        else:
            for _ in range(code-1):
                pixels.append(next(stream))
    if len(pixels) != 16384:
        raise ValueError("Unexpected page size")
    page = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
    return [unpack_from("<32H", page, n) for n in range(0, 8192, 64)]


def pointer(data, offset):
    result = unpack_from("<I", data, offset)[0] - OVERLAY
    if not 0 <= result < len(data):
        raise ValueError("Unknown sprite bank")
    return result


def palette(data, index):
    loc = pointer(data, pointer(data, 24))
    if unpack_from("<I", data, loc)[0] != 5:
        raise ValueError("Unsupported stage palette")
    for pos in range(loc + 4, len(data) - 12, 12):
        first, size = unpack_from("<II", data, pos)
        if first == 0xffffffff:
            break
        if first <= index * 16 <= first + size - 16:
            return unpack_from("<16H", data, pointer(data, pos+8) + (16*index-first)*2)
    raise ValueError("Missing enemy palette")


def frames(data, bank, count, dest=POSES, *, selected=None, effects=(), remap=None):
    table = pointer(data, pointer(data, 20) + bank*4)
    poses = bytearray((count+1+len(effects))*4)

    def add(number, raw):
        pack_into("<I", poses, 4*number, dest + len(poses))
        poses.extend(raw)
        poses.extend(bytes(-len(poses) % 4))

    for number in range(1, count+1):
        if selected and number not in selected:
            # A stale snapshot must never dereference a null frame.
            poses[4*number:4*number+4] = poses[4:8]
            continue
        frame = pointer(data, table + 4*number)
        parts = unpack_from("<H", data, frame)[0]
        if not 1 <= parts <= 24:
            raise ValueError("Unsupported multipart sprite")
        raw = data[frame:frame+2+parts*22]
        if remap:
            raw = bytearray(raw)
            for j in range(parts):
                off = 14+22*j
                pack_into("<H", raw, off, remap[unpack_from("<H", raw, off)[0]])
        add(number, raw)
    for index, raw in enumerate(effects, count+1):
        add(index, raw)
    if dest + len(poses) > 0x80300000:
        raise ValueError("Guest bank too large")
    return bytes(poses)


# stage, sprite bank, last pose, palette, number of palettes, graphics
# group and zero-based entries in that group, in local sprite page order.
SOURCES = {
    328: ("RBO0", 4, 50, 528, 9, 1, (0, 1, 2, 3, 4)),
    254: ("RCHI", 4, 18, 515, 1, 1, (3, 4)),
    366: ("RBO3", 3, 18, 544, 1, 1, (0, 1, 2, 3, 4)),
    370: ("RBO4", 3, 18, 512, 1, 1, (0, 1, 2, 3, 6)),
    203: ("BO2", 2, 18, 512, 2, 2, (0, 1, 2, 3)),
    337: ("RBO0", 4, 195, 528, 10, 1, (4, 6, 7, 8)),
    188: ("RNO0", 9, 20, 544, 3, 1, (11,)),
    396: ("RNO0", 3, 15, 518, 6, 1, (6, 7, 8, 9)),
    280: ("NZ1", 11, 27, 562, 6, 1, (0, 1, 2, 3)),
    37: ("RDAI", 9, 11, 568, 1, 4, (0,)),
    183: ("DAI", 5, 25, 534, 3, 2, (1,)),
    271: ("NZ1", 5, 7, 522, 4, 2, (0,)),
    14: ("RNO2", 7, 19, 542, 2, 2, (3,)),
    23: ("LIB", 10, 47, 585, 5, 7, (3, 4, 5)),
    38: ("RNO4", 3, 17, 544, 7, 1, (3,)),
    41: ("LIB", 13, 20, 628, 3, 6, (0,)),
    61: ("NO1", 6, 15, 531, 2, 2, (8,)),
    71: ("CAT", 4, 52, 548, 12, 3, (0, 1, 2)),
    77: ("CAT", 4, 16, 548, 9, 3, (0, 1)),
    79: ("RNZ0", 5, 19, 541, 1, 2, (7, 8)),
    131: ("CAT", 3, 46, 534, 13, 1, (2, 3)),
    136: ("DAI", 13, 8, 564, 9, 7, (0,)),
    153: ("RNO4", 4, 34, 551, 2, 1, (0, 1, 2)),
    217: ("RCAT", 3, 31, 512, 6, 1, (0, 1, 2)),
    221: ("CHI", 3, 60, 516, 2, 3, (0, 1)),
    229: ("RCAT", 4, 57, 518, 11, 1, (3, 4)),
    233: ("NO0", 14, 44, 568, 4, 1, (6, 7, 8)),
    350: ("NO4", 9, 6, 539, 2, 5, (3,)),
    392: ("RNO4", 7, 45, 564, 17, 1, (8, 9)),
    97: ("NO0", 5, 22, 555, 3, 1, (3,)),
    122: ("ARE", 3, 35, 513, 2, 3, (0, 1, 2)),
    138: ("RDAI", 4, 8, 533, 9, 2, (0,)),
    167: ("RNO4", 5, 68, 552, 4, 1, (4, 5)),
    186: ("RNO0", 9, 20, 547, 3, 1, (11,)),
    190: ("RNO0", 9, 20, 541, 3, 1, (11,)),
    195: ("RDAI", 5, 17, 548, 2, 1, (2, 3, 4)),
    224: ("RDAI", 4, 2, 533, 4, 2, (0,)),
    225: ("CHI", 2, 16, 512, 4, 2, (0,)),
    227: ("DAI", 12, 2, 562, 2, 6, (4,)),
    228: ("NZ1", 6, 29, 527, 2, 10, (0, 1, 2)),
    261: ("RTOP", 7, 8, 523, 1, 1, (0, 1)),
    262: ("RLIB", 3, 19, 512, 3, 1, (0, 1, 2)),
    323: ("RLIB", 5, 13, 539, 3, 1, (4,)),
    389: ("RARE", 4, 11, 553, 1, 2, (7, 8)),
    31: ("RNO0", 11, 38, 560, 5, 1, (4,)),
    124: ("ARE", 4, 24, 515, 2, 1, (2,)),
    133: ("NO2", 5, 17, 519, 3, 6, (3, 4, 5)),
    211: ("RNO1", 3, 16, 512, 2, 1, (3, 4)),
    322: ("RLIB", 5, 13, 542, 3, 1, (4,)),
    386: ("RARE", 3, 15, 512, 2, 1, (0, 1, 2, 3, 4)),
    206: ("BO2", 3, 22, 528, 6, 2, (10, 11)),
    6: ("NO1", 3, 50, 512, 2, 6, (0, 1)),
    102: ("NO1", 9, 30, 534, 4, 2, (6,)),
    126: ("RNO0", 8, 36, 532, 5, 1, (0, 1)),
    146: ("LIB", 3, 26, 512, 1, 1, (1,)),
    165: ("RNO4", 5, 40, 552, 4, 1, (4, 5)),
    243: ("NZ0", 13, 35, 551, 3, 16, (0, 1, 2)),
    264: ("RLIB", 4, 58, 518, 6, 1, (3,)),
    111: ("ARE", 24, 19, 553, 1, 9, (0, 1)),
    116: ("RNO0", 7, 21, 528, 1, 1, (2,)),
    118: ("DAI", 7, 23, 554, 1, 3, (0,)),
    239: ("NZ1", 4, 10, 518, 2, 7, (0, 1)),
    284: ("RDAI", 6, 6, 557, 1, 1, (5,)),
}


# Include only the poses actually used by each visitor. The room has
# 3584 bytes for poses, whatever the size of the donor animation table.
SELECTED = {
    328: {1, 7, 8, 9, 12, 13, 14, 15, *range(34, 47), 50},
    203: {1, 2, 3, 4, 9, 10, 11, 12, 15, 18},
    337: {1, *range(169, 196)},
    71: {1, *range(25, 38), 49, 50, 51, 52},
    233: {1, 3, 5, *range(8, 19), 26, 30, *range(38, 45)},
    392: {1, *range(3, 31), *range(40, 46)},
    122: {1, 2, 3, 4, 5, 6, 17, 19, *range(22, 35)},
    167: {1, *range(41, 51), 53, 54, 55, 65, 66, 67, 68},
    228: {1, 2, 3, 4, *range(6, 15), 18, 19, 20, 21},
    262: {1, 2, 3, 4, *range(6, 19)},
    31: {1, 37, 38},
    211: {1, 2, 3, 4, 10, 11, 12, 13, 14, 15, 16},
    386: {1, 2, 3, 4, 9, 10, 11, 12, 15},
    6: {*range(1, 9), *range(13, 23), *range(47, 51)},
    146: {*range(1, 18), 21, 22, 23},
    165: {*range(1, 18), *range(36, 41)},
    243: {*range(1, 9), 10, 12, 14, 15, 16, 17, 18, 20, 27, 29, 30, 35},
    264: {1, 2, 3, 4, 5, 6, 7, 8, 10, 14, 16, 18, 22, 31, 42, 53, 54, 55, 56, 57, 58},
}


def effects(number, page, color):
    # Local geometry for impact and tell frames. No game texture is modified.
    def part(x, y, w, h, u, v):
        return pack("<11h", 0, x, y, w, h, color, page, u, v, u+w, v+h)

    def pose(*parts):
        return pack("<H", len(parts)) + b"".join(parts)

    blue = number in (126, 337)
    palette = ((0, 0x5004, 0x7c27, 0x7f10, 0x7fff) if blue else
               (0, 0x0c17, 0x015f, 0x02ff, 0x7fff)) + (0,)*11
    def ink(x, y):
        if y < 16:
            dy = abs(y-8)
            return 4 if dy <= 1 else 3 if dy == 2 else 2 if dy < 5 else 1 if dy == 5 else 0
        if y < 24:
            return 3 if y == 20 and x%8 < 4 else 0
        dx, dy = x-24, y-48
        d = dx*dx + dy*dy
        if y < 72 and d < 400 + (x*7+y*11)%11*14:
            return 4 if d < 80 else 3 if d < 195 else 2 if d < 348 else 1
        return 0
    rows = [tuple(sum(ink(x+j,y) << (4*j) for j in range(4)) for x in range(0,48,4))
            for y in range(72)]
    if number == 126:
        shots = [pose(*(part(-80+32*i,-4,32,8,0,16) for i in range(5))),
                 pose(*(part(-80+32*i,-8,32,16,0,0) for i in range(5)))]
    elif number == 102:
        shots = [pose(part(-6,-3,12,6,0,5))]
    else:
        shots = [pose(part(-24,-24,48,48,0,24))]
    return rows, palette, shots


class EnemyArt:
    def __init__(self, disc, number, *, secondary=False):
        self.dest = POSES+3100 if secondary else POSES
        self.bank = BANK_ID-int(secondary)
        self.palette = PALETTE+10*int(secondary)
        stage, bank, count, color, total, group, pages = SOURCES[number]
        data = overlay(disc, stage)
        self.colors = [palette(data, color+i) for i in range(total)]
        layout = pointer(data, pointer(data, 36) + group*4)
        self.tiles = [tile(data, pointer(data, layout + 12*(i+1))) for i in pages]

        extra = ()
        if number in (97, 186, 188, 190, 183, 271):
            from nightmare_poses import assembled
            extra = assembled(data, pointer(data, pointer(data, 20) + bank*4), number)
        if number in (71, 79):
            # Use the early flame from the mine's gremlin at a private
            # page offset for the two demons that use primitive fire.
            source = overlay(disc, "CHI")
            group = pointer(source, pointer(source, 36)+2*4)
            self.tiles.append(tile(source, pointer(source, group+12)))
            bank_at = pointer(source, pointer(source, 20)+2*4)
            flame = []
            for i in range(7, 16):
                start = pointer(source, bank_at+4*i)
                parts = unpack_from("<H", source, start)[0]
                raw = bytearray(source[start:start+2+parts*22])
                for j in range(parts):
                    off = 12+j*22
                    pal = unpack_from("<H", raw, off)[0]
                    pack_into("<HH", raw, off, total+pal, len(self.tiles)-1)
                flame.append(raw)
            self.colors.extend(palette(source, 512+i) for i in range(4))
            extra = tuple(flame)
        if number in (102, 126, 165, 337):
            rows, colors, extra = effects(number, len(pages), total)
            self.tiles.append(rows)
            self.colors.append(colors)
        self.poses = frames(data, bank, count, self.dest, selected=SELECTED.get(number),
                            effects=extra, remap={p: i for i, p in enumerate(pages)} if number in (337, 370) else None)

    def load(self, e, base, first_page):
        # A private table keeps the existing stage's banks untouched. Pages
        # 80 and 81 are free in NO3 and DAI 14. NO0 07 reserves page 80.
        if self.bank == BANK_ID:
            e.write_bytes(BANKS, e.read_bytes(base, 4 * BANK_ID))
        e.write(BANKS + self.bank * 4, self.dest)
        e.write_bytes(self.dest, self.poses)
        for i, page in enumerate(self.tiles):
            index = first_page + i
            e.write_vram((index//4-16)*64 + (index & 1)*32, 256 + (index & 2)*64, page)
        for i, row in enumerate(self.colors, self.palette):
            clut = e.read("g_ClutIds", "<H", 2*i)
            e.write_bytes("g_Clut", pack("<16H", *row), 32*i)
            e.write_vram((clut & 63)*16, clut >> 6, [row])
        e.write(API_BANKS, BANKS)
