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


def frames(data, bank, count, dest=POSES):
    table = pointer(data, pointer(data, 20) + bank*4)
    poses = bytearray((count+1)*4)
    for number in range(1, count+1):
        frame = pointer(data, table + 4*number)
        parts = unpack_from("<H", data, frame)[0]
        if not 1 <= parts <= 24:
            raise ValueError("Unsupported multipart sprite")
        pack_into("<I", poses, 4*number, dest + len(poses))
        poses.extend(data[frame:frame+2+parts*22])
        poses.extend(bytes(-len(poses) % 4))
    if dest + len(poses) > 0x80300000:
        raise ValueError("Guest bank too large")
    return bytes(poses)


# stage, sprite bank, last pose, palette, number of palettes, graphics
# group and zero-based entries in that group, in local sprite page order.
SOURCES = {
    111: ("ARE", 24, 19, 553, 1, 9, (0, 1)),
    116: ("RNO0", 7, 21, 528, 1, 1, (2,)),
    118: ("DAI", 7, 23, 554, 1, 3, (0,)),
    239: ("NZ1", 4, 10, 518, 2, 7, (0, 1)),
    284: ("RDAI", 6, 6, 557, 1, 1, (5,)),
}


class EnemyArt:
    def __init__(self, disc, number):
        stage, bank, count, color, total, group, pages = SOURCES[number]
        data = overlay(disc, stage)
        self.poses = frames(data, bank, count)
        self.colors = [palette(data, color+i) for i in range(total)]
        layout = pointer(data, pointer(data, 36) + group*4)
        self.tiles = [tile(data, pointer(data, layout + 12*(i+1))) for i in pages]

    def load(self, e, base, first_page):
        # A private table keeps the existing stage's banks untouched. Pages
        # 80 and 81 are free in NO3 and DAI 14. NO0 07 reserves page 80.
        e.write_bytes(BANKS, e.read_bytes(base, 4 * BANK_ID))
        e.write(BANKS + BANK_ID * 4, POSES)
        e.write_bytes(POSES, self.poses)
        for i, page in enumerate(self.tiles):
            e.write_vram((first_page//4-16)*64 + i*32, 256, page)
        for i, row in enumerate(self.colors, PALETTE):
            clut = e.read("g_ClutIds", "<H", 2*i)
            e.write_bytes("g_Clut", pack("<16H", *row), 32*i)
            e.write_vram((clut & 63)*16, clut >> 6, [row])
        e.write(API_BANKS, BANKS)
