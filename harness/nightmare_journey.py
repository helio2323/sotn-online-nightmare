"""Physical access routes in the original rooms of Nightmare castles."""
from struct import pack, unpack

# Existing bits 0..39 cover both objective journals. The book purchase lives
# alongside them, outside the native inventory, so an older castle stays vanilla.
KEY, ARCHIVE_KEY, WATER_KEY, VILLAGE_KEY, SKY_KEY = (1 << i for i in range(40, 45))
KEYS = KEY | ARCHIVE_KEY | WATER_KEY | VILLAGE_KEY | SKY_KEY
GARDEN, ARCHIVE, WATER, VILLAGE, SKY = (1 << i for i in (3, 7, 11, 15, 19))
RELICS = ((16, GARDEN), (13, ARCHIVE), (7, WATER), (0, VILLAGE), (8, SKY))
SHOP = (2, 32)
KEEP = (11, 16)
# Keep the observatory on the pillar above the armoured patrol.
OBSERVATORY = (1540, 1807, 37)
PEDESTALS = {
    SHOP: (202, 151, 1),
    KEEP: (416, 1815, 13),
    (10, 48): (232, 135, 21),
    (2, 0): (1056, 919, 19),
}
# Slot, native relic id, prior victory, replacement key. Positions come from
# the live relic entities, so walking into the room alone never grants a key.
ORBS = {
    KEEP: ((72, 13, GARDEN, ARCHIVE_KEY), (74, 8, VILLAGE, SKY_KEY)),
    (10, 48): ((71, 7, ARCHIVE, WATER_KEY),),
    (2, 0): ((68, 0, WATER, VILLAGE_KEY),),
}
CHAPTERS = (
    (KEY, GARDEN, "Compre a Chave Jardim na Biblioteca por 500 de ouro.",
     "Suba até a porta dos lobos ou use a varanda da Biblioteca."),
    (ARCHIVE_KEY, ARCHIVE, "Procure a Chave do Arquivo no lugar do salto duplo na Torre de Menagem.",
     "Entre no Arquivo pela Biblioteca ou pela Torre de Menagem."),
    (WATER_KEY, WATER, "Pegue a Chave do Aqueduto no Coliseu após o Minotauro e o Lobisomem.",
     "Entre no Aqueduto pelas Cavernas ou pela comporta do Coliseu."),
    (VILLAGE_KEY, VILLAGE, "Atravesse a grade da Biblioteca em névoa e pegue a Chave da Aldeia.",
     "Entre pelo retrato da sala 19 do Arquivo."),
    (SKY_KEY, SKY, "Voe ao alto da Torre de Menagem. Busque a Chave do Eclipse à esquerda.",
     "Voe ao pilar acima da patrulha na Torre de Menagem. Vença o Astrônomo."),
)
NEEDED = {
    1: KEY, 13: GARDEN | ARCHIVE_KEY, 21: ARCHIVE | WATER_KEY, 19: WATER | VILLAGE_KEY,
    37: GARDEN | ARCHIVE | WATER | VILLAGE | SKY_KEY,
}
SHORTCUTS = {9: GARDEN, 18: ARCHIVE, 27: WATER}


def next_step(bits):
    for token, award, find, use in CHAPTERS:
        if not bits & award:
            return use if bits & token else find
    return ""


def past_keys(bits):
    # Castle saves made before the pedestal keys already earned their powers.
    return sum(token for token, award, _, _ in CHAPTERS if bits & award)


def entrance(key, x, original):
    if key in PEDESTALS and (key != KEEP or x < 900):
        return PEDESTALS[key]
    return OBSERVATORY if key == KEEP else original


def available(key, entry, bits):
    if 32 <= key[0] < 64:
        return True
    idx = entry[2]
    required = SHORTCUTS[idx] if idx in SHORTCUTS else NEEDED[idx]
    bits |= past_keys(bits)
    return bits & required == required


def label(e, address, expected, replacement):
    if e.read_bytes(address, len(expected)) == expected:
        e.write_bytes(address, replacement)


def shop_labels(e):
    # Shop list uses an offset font. The help line uses ASCII. Only replace
    # exact known text in a resident overlay, never instructions or pointers.
    def font(text):
        return bytes(ord(c) - 32 for c in text) + b'\xff'
    label(e, 0x801ad660, font("Jewel of Open"), font("Chave Jardim "))
    label(e, 0x800e01fc, b"Can open locked blue doors\0", b"Abre a porta do Jardim\0")


def synchronize(e, key, bits):
    """Intercept shop ownership, then let native relics work after each boss.

    Relic bit 0 means owned, bit 1 means active. While the shop is resident
    keep only ownership for its sold-out check. Elsewhere even a companion
    whose moves check ownership instead of activation must wait for the boss.
    """
    status = e.read_bytes("g_Status", 17)
    if not bits & GARDEN:
        # A shared purchase can arrive while the other player is elsewhere.
        if status[16] & 1:
            bits |= KEY
        if key == SHOP:
            shop_labels(e)
    else:
        label(e, 0x800e01fc, b"Abre a porta do Jardim\0", b"Can open locked blue doors\0")
    for slot, award in RELICS:
        if bits & award:
            if not status[slot] & 1 or (slot == 16 and status[slot] == 1):
                e.write("g_Status", 3, "B", slot)
        else:
            value = int(slot == 16 and key == SHOP and bool(bits & KEY))
            if status[slot] != value:
                e.write("g_Status", value, "B", slot)
    return bits


def shared_keys(hosts, bits):
    """Repeated peer announcements cover split parties and lost packets.

    Never import boss awards from peers. Only a key for an already unlocked
    pedestal is eligible, including when the guest picked it up first.
    """
    local = (bits & KEYS) >> 41  # the shop already uses native purchase sync
    remote = 0
    for h in hosts:
        h.hello["nm_keys"] = local
        if not h.partner_hello or h.partner_left or h.mismatch:
            continue
        value = h.partner_hello.get("nm_keys")
        if type(value) is int and 0 <= value < 16:
            remote |= value
    if remote & ~local:
        for group in ORBS.values():
            for _, _, previous, token in group:
                if bits & previous and remote << 41 & token:
                    bits |= token
    return bits


def pedestal(e, key, me, bits, playing):
    """Disable the original grant before collision, even if the key is owned."""
    icon = None
    for slot, relic, previous, token in ORBS.get(key, ()):
        actor = e.entity(slot)
        if (e.read(actor+38, "H") != 11 or e.read(actor+48, "H") != relic
                or e.read(actor+44, "H") != 1):
            continue
        e.write(actor+60, 0, "H")
        # Hide the native icon (the first primitive in this relic's chain).
        index = e.read(actor+100, "h")
        if e.read(actor+52) & 0x800000 and 0 <= index < 832:
            e.write("g_PrimBuf", 8, "H", index*52+50)
        if bits & token or past_keys(bits) & token:
            continue
        x, y = e.read(actor+2, "h"), e.read(actor+6, "h")
        if not (-12 < x < 268 and -12 < y < 252):
            continue
        ready = bool(bits & previous)
        if (ready and playing and abs(me.x-me.scroll_x-x) <= 14
                and -20 <= y+me.scroll_y-me.y <= 29):
            bits |= token
        else:
            icon = (x, y, ready)
    return bits, icon


def clear_overlay(e):
    # A few shop props live above the range reserved for shared actors.
    # Retire only native stage objects and their owned primitive chains.
    # The return trip uses CMD_ARRIVE to reload the original room.
    base = e.addr("g_PrimBuf")
    for slot in range(64, 256):
        a = e.entity(slot)
        if not 0x80180000 <= e.read(a+40) < 0x801e0000:
            continue
        if e.read(a+52) & 0x800000:
            index = e.read(a+100, "i")
            while 0 <= index < 832:
                addr = base + index * 52
                next_addr = e.read(addr)
                e.write_bytes(addr, bytes(52))
                index, remainder = divmod(next_addr - base, 52)
                if remainder:
                    break
        e.write_bytes(a, bytes(188))


# Each balcony is a run of native 16 px one-way tiles (column, row, width).
# The last run leads to the door. Its sign gives the direction of travel.
WOLVES = (1, ((36, 10, 3), (40, 7, 5)))
BALCONIES = {
    (65, 1): WOLVES, (7, 1): WOLVES,
    (39, 1): (-1, ((100, 10, 3), (94, 7, 5))),
    (12, 9): (-1, ((38, 9, 3), (35, 7, 5))),
    (44, 9): (1, ((7, 9, 5),)),
    (2, 13): (-1, ((23, 9, 3), (18, 7, 5))),
    (34, 13): (-1, ((21, 10, 3), (16, 8, 5))),
    (13, 18): (1, ((20, 7, 5),)),
    (45, 18): (1, ((21, 14, 4),)),
    (9, 21): (-1, ((22, 10, 3), (19, 7, 5))),
    (41, 21): (1, ((21, 10, 3), (22, 8, 5))),
    (1, 27): (-1, ((37, 9, 3), (32, 7, 5))),
    (33, 27): (-1, ((37, 9, 3), (32, 7, 5))),
    (43, 37): (-1, ((8, 9, 5),)),
    (2, 1): (-1, ((8, 8, 5),)),
    (11, 13): (1, ((27, 112, 3), (30, 109, 5))),
    (10, 21): (-1, ((9, 10, 4), (5, 7, 5))),
    (2, 19): (-1, ((62, 56, 5),)),
    (11, 37): (1, ((95, 111, 3), (98, 105, 5))),
}


def balcony(key, entry):
    return BALCONIES[key[0], entry[2]]


def threshold(path):
    side, runs = path
    col, row, width = runs[-1]
    return (col + (width if side > 0 else 0)) * 16 - 19 * side, row * 16


class Crossing:
    """A jump held into a door cannot take the party out of a room."""

    def __init__(self):
        self.armed = self.last = None

    def crossed(self, e, path, x, y):
        side = path[0]
        door, floor = threshold(path)
        col, _, width = path[1][-1]
        last, self.last = self.last, x
        if (abs(y+25-floor) > 1 or e.read(e.entity(0)+44, "H") not in (0, 1)
                or not col*16-5 <= x <= (col+width)*16+5):
            self.armed = None
            return False
        if not e.read("g_pads", "H") & (0x2000 if side > 0 else 0x8000):
            self.armed = path
            return False
        return (self.armed == path and last is not None
                and 0 <= (x-door)*side < (x-last)*side <= 5)


# Temporary tile definitions in the Garden buffer, below the native callback.
# Keep the small undo log in emulated RAM so saving on a ledge is reversible.

UNDO = 0x807DA000
DEFS = UNDO + 256
PITCH = 0x1020


def restore_tiles(e):
    if e.read(UNDO) != 0x42414C43:
        return
    stage, layout, original, base, count = unpack("<5I", e.read_bytes(UNDO+4, 20))
    if (1 <= count <= 29 and 0x80180000 <= layout < 0x801f0000
            and 0x80180000 <= original < 0x801f0000 and e.read("g_StageId", "H") == stage):
        for j in range(count):
            addr, tile = unpack("<IH", e.read_bytes(UNDO+24+6*j, 6))
            if layout <= addr < 0x80200000 and e.read(addr, "H") == base+j:
                e.write(addr, tile, "H")
        if e.read("g_Tilemap") == layout and e.read("g_Tilemap", "I", 4) == DEFS:
            e.write("g_Tilemap", original, "I", 4)
    e.write(UNDO, 0)


def mount(e, stage, path):
    """Clone resident tile definitions, replacing only selected collision bytes."""
    layout, original = unpack("<II", e.read_bytes("g_Tilemap", 8))
    tag = (stage << 16) | (threshold(path)[0] << 4) | (threshold(path)[1] // 16 & 15)
    if original == DEFS and e.read(UNDO+200) == tag:
        return True
    restore_tiles(e)
    original = e.read("g_Tilemap", "I", 4)
    if not (0x80180000 <= layout < 0x801f0000 and 0x80180000 <= original < 0x801f0000):
        return False
    src = unpack("<4I", e.read_bytes(original, 16))
    n = src[1]-src[0]
    if n not in (1024, 2048, 4096) or any(src[i] != src[0]+i*n for i in range(4)):
        return False
    width, height = unpack("<II", e.read_bytes("g_Tilemap", 8, 32))
    cells = []
    for col, row, size in path[1]:
        if col+size > width*16 or row >= height*16:
            return False
        for c in range(col, col+size):
            addr = layout + 2*(row*width*16+c)
            tile = e.read(addr, "H")
            if tile >= n or e.read(src[3]+tile, "B") not in (0, 231):
                return False
            cells.append((addr, tile))
    if len(cells) > 29:  # The room tag starts at byte 200 of the undo log.
        return False
    dst = [DEFS+16+i*PITCH for i in range(4)]
    e.write_bytes(DEFS, pack("<4I", *dst))
    for k in range(4):
        bank = e.read_bytes(src[k], n)
        extra = bytes(bank[t] if k < 3 else 231 for _, t in cells)
        e.write_bytes(dst[k], bank + extra)
    e.write_bytes(UNDO, pack("<6I", 0x42414C43, stage, layout, original, n, len(cells)) +
                  b"".join(pack("<IH", *cell) for cell in cells))
    e.write(UNDO+200, tag)
    e.write("g_Tilemap", DEFS, "I", 4)
    for j, (addr, _) in enumerate(cells):
        e.write(addr, n+j, "H")
    return True
