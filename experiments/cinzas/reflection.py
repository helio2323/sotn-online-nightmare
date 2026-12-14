"""Inverted Garden. Rotate the tile banks, then rebuild surfaces for downward gravity."""
from functools import lru_cache

# Broad walkable stone galleries underneath the old masonry. The lower doors
# and upper doors trade places. Landings are never over 64 px apart.
GALLERIES = {
    6: [(0, 14, 23), (16, 18, 16), (9, 22, 17), (2, 26, 14)],
    7: [(13, 14, 19), (4, 18, 17), (0, 22, 12), (9, 26, 16)],
    11: [(0, 14, 20), (14, 18, 15), (8, 22, 14), (15, 26, 17)],
}
# Intermediate landings for the standard 72 px jump.
STEPS = {1: [(2, 9, 6), (6, 12, 7)], 2: [(9, 11, 9), (33, 11, 7)],
         4: [(10, 11, 9), (30, 11, 8)], 8: [(7, 11, 10), (31, 11, 9)]}
ENEMIES = {
    1: [(1, 95, 111)],
    2: [(2, 278, 128), (1, 499, 101), (0, 363, 224), (1, 153, 183)],
    3: [(1, 87, 104)],
    4: [(2, 218, 224), (1, 510, 101), (0, 349, 128), (1, 678, 119)],
    5: [],
    6: [(2, 122, 224), (0, 410, 288), (1, 236, 409), (2, 273, 480)],
    7: [(1, 361, 328), (2, 264, 288), (0, 106, 352), (1, 72, 445)],
    8: [(0, 145, 224), (2, 341, 128), (1, 538, 187), (0, 571, 80)],
    9: [(1, 252, 100), (2, 341, 224)],
    10: [(2, 274, 224), (1, 376, 116)],
    11: [(2, 156, 224), (1, 310, 397), (0, 412, 416)],
    12: [(3, 259, 224)],
}
OPPOSITE = {'l':'r', 'r':'l', 'u':'d', 'd':'u'}


def invert(room):
    i, w, h = room['id'], room['w']*256, room['h']*256
    def opposite(side, off, to):
        if side in 'lr':
            off = h+192-off
        else:
            off = w-off
        return OPPOSITE[side], off, to
    platforms = GALLERIES.get(i, [(w//16-x-n, h//16-y-1, n) for x,y,n in room['platforms']])
    return dict(room, inverted=True, platforms=platforms + STEPS.get(i, []), blocks=[], ramps=[],
                doors=[opposite(*door) for door in room['doors']],
                links=[dict(link, x=280 if i == 11 else w-link['x'], y=h+192-link['y']) for link in room.get('links', [])],
                enemies=ENEMIES[i])


# A 4-bit page has two pixels per byte. Reversing pixel order also swaps nibbles.
NIBBLES = bytes(((i&15)<<4)|(i>>4) for i in range(256))


@lru_cache(maxsize=12)
def turn(tex, idx, w, h):
    n = w*h*256
    palette = tex[n:n+8192]
    src = tex[n+8192:]
    raw = bytearray(len(src))
    indices = bytearray(tex[:n][::-1])
    for page in range(w*h):
        for row in range(256):
            start = row*512+128*page
            end = (255-row)*512+128*(w*h-page-1)
            raw[end:end+128] = src[start:start+128][::-1].translate(NIBBLES)
    cols, rows = w*16, h*16

    def offset(x, y):
        return y%16*16*512 + ((y//16)*w+x//16)*128 + x%16*8

    def stone(x, y):
        # The side wall supplies alternating, palette-matched blocks.
        sy = 1+(x&1)
        indices[y*cols+x] = tex[sy*cols]
        pos = offset(x,y)
        for dy in range(16):
            source = offset(0,sy)+dy*512
            raw[pos:pos+8] = src[source:source+8]
            pos += 512

    for x in range(cols):
        stone(x,rows-2)
    for left, y, count in GALLERIES.get(idx, []) + STEPS.get(idx, []):
        for x in range(left,left+count):
            stone(x,y)
    return bytes(indices)+palette+bytes(raw)
