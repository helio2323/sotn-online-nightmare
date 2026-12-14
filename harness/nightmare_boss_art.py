"""Pack just the two reinforcement movesets into the room's free sprite banks."""
from struct import pack, pack_into, unpack_from

from nightmare_art import (
    API_BANKS, BANKS, BANK_ID, PALETTE, POSES, SOURCES, effects, overlay, palette, pointer, tile,
)
from nightmare_arena import ArenaArt, RESERVE

# The native frames are kept in disc order, except for multipart bat wings.
FRAMES = {
    254: (1, 2, 3, 4, 14, 15, 16, 17),
    243: (1, 2, 3, 18, 17, 16, 14, 15),
    280: (19, 15, 16, 17, 18, 22),
    206: (1, 2, 3, 4, 7, 10, 12, 18, 19, 20),
    203: (1, 2, 3, 4, 9, 10, 11, 12, 18, 15),
    273: (1, 2, 3, 4, 20, 21, 22, 23),
    334: (159, 160, 161, 162, 163, 164),
    337: (169, 170, 171, 172, 181, 182, 183, 184, 187),
    342: (24, 25, 26, 27, 28),
    328: (7, 8, 9, 34, 35, 36, 37, 38, 39, 40, 41, 45, 46),
}
EXTRA = {
    273: ("RNZ1", 5, 45, 512, 1, 1, (0, 1, 2, 3, 4, 5, 6)),
    334: ("RBO0", 4, 167, 528, 12, 1, tuple(range(9))),
    342: ("DRE", 1, 88, 512, 5, 1, tuple(range(1, 9))),
    337: ("RBO0", 4, 195, 528, 10, 1, tuple(range(9))),
}
# Physical page numbers in the target room. A sprite only addresses the
# page relative to its own base, so gaps between groups are fine.
PAGES = {
    125: (76, 77, 78, 79), 126: (68, 69, 80, 81),
    127: (76, 77, 78, 79), 128: (68, 69, 70, 71),
    129: (68, 69, 70, 71), 130: (80, 81, 82, 83, 84, 85),
    131: (68, 69, 76, 77, 78, 79), 132: (68, 69, 70, 71),
    133: (68, 69, 70, 71, 87, 88), 134: (76, 77, 78, 79),
    135: (76, 77, 78, 80, 81),
}


class PairArt:
    def __init__(self, disc, card, party):
        self.tiles, self.colors, self.bank = {}, [], {}
        self.double = None
        pages = list(PAGES[card])
        tables = []
        cursor = POSES
        for who in party:
            if who in (253, 372):
                page = pages.pop(-2)
                assert pages.pop() == page+1
                self.double = ArenaArt(disc, double_page=page)
                self.bank[who] = (BANK_ID-1, PALETTE+6, page)
                continue
            idx = BANK_ID-len(tables)
            base = pages[0]
            self.bank[who] = (idx, PALETTE, base)
            stage, bank, _, first, _, group, indices = EXTRA.get(who) or SOURCES[who]
            data = overlay(disc, stage)
            layout = pointer(data, pointer(data, 36)+4*group)
            start = pointer(data, pointer(data, 20)+4*bank)
            used, colors, frames = {}, {}, []
            for number in FRAMES[who]:
                loc = pointer(data, start+4*number)
                n = unpack_from("<H", data, loc)[0]
                if not 1 <= n <= 24:
                    raise ValueError("Invalid boss frame")
                raw = bytearray(data[loc:loc+2+n*22])
                for j in range(n):
                    off = 12+22*j
                    pal, pg = unpack_from("<HH", raw, off)
                    if pg not in used:
                        used[pg] = pages.pop(0)
                        self.tiles[used[pg]] = tile(data, pointer(data, layout+12*(indices[pg]+1)))
                    if pal not in colors:
                        colors[pal] = len(self.colors)
                        self.colors.append(palette(data, first+pal))
                    pack_into("<HH", raw, off, colors[pal], used[pg]-base)
                frames.append(raw)
            if who == 337:
                page = pages.pop(0)
                self.tiles[page], color, shots = effects(337, page-base, len(self.colors))
                self.colors.append(color)
                frames.extend(shots)
            blob = bytearray(4*(len(frames)+1))
            for j, raw in enumerate(frames, 1):
                pack_into("<I", blob, 4*j, cursor+len(blob))
                blob.extend(raw)
                blob.extend(bytes(-len(blob)%4))
            tables.append((idx, cursor, bytes(blob)))
            cursor += len(blob)
        if cursor > (RESERVE if self.double else 0x80300000) or len(self.colors) > (6 if self.double else 13):
            raise ValueError(f"Arena {card} exceeds its bank")
        self.tables = tables

    def load(self, e, original):
        if self.double:
            self.double.load(e, original)
        else:
            e.write_bytes(BANKS, e.read_bytes(original, 4*BANK_ID))
        for idx, address, frames in self.tables:
            e.write(BANKS+4*idx, address)
            e.write_bytes(address, frames)
        for page, tile in self.tiles.items():
            e.write_vram((page//4-16)*64+(page&1)*32, 256+(page&2)*64, tile)
        for i, color in enumerate(self.colors, PALETTE):
            clut = e.read("g_ClutIds", "<H", 2*i)
            e.write_bytes("g_Clut", pack("<16H", *color), 32*i)
            e.write_vram((clut&63)*16, clut>>6, [color])
        e.write(API_BANKS, BANKS)
