"""Pedestal routes for new Ultimate Nightmare castles. Never patch the disc."""

# Existing bits 0..39 cover both objective journals. The book purchase lives
# alongside them, outside the native inventory, so an older castle stays vanilla.
KEY = 1 << 40
GARDEN, ARCHIVE, WATER, VILLAGE, SKY = (1 << i for i in (3, 7, 11, 15, 19))
RELICS = ((16, GARDEN), (13, ARCHIVE), (7, WATER), (0, VILLAGE))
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
# Entity slots verified on the local Ultimate 1.5 native layouts.
ORBS = {KEEP: (72, 13), (10, 48): (71, 7), (2, 0): (68, 0)}
HINTS = {
    1: "Jardim das Cinzas · Atravesse a estante à direita do livreiro.",
    13: "Arquivo das Molduras · Pouse no pedestal da tela rasgada.",
    21: "Aqueduto dos Afogados · Salte até a comporta.",
    19: "Aldeia sem Amanhã · Atravesse a grade e caminhe até o retrato.",
    37: "Observatório do Eclipse · Pouse no pilar e atravesse o arco.",
}
NEEDED = {
    1: KEY, 13: GARDEN, 21: ARCHIVE, 19: WATER,
    37: GARDEN | ARCHIVE | WATER | VILLAGE,
}
# The mapped front entrances open one chapter earlier than the return shortcuts.
# The wolf corridor is open immediately. The garden boss still needs the shop key.
SHORTCUTS = {1: 0, 9: GARDEN, 13: GARDEN, 18: ARCHIVE, 21: ARCHIVE, 27: WATER}
STEPS = (
    (KEY, "Compre a Chave Jardim na Biblioteca por 500 de ouro."),
    (GARDEN, "Entre no Jardim pelo corredor dos lobos ou pela estante do livreiro."),
    (ARCHIVE, "Entre no Arquivo pela Biblioteca ou pela Torre de Menagem."),
    (WATER, "Entre no Aqueduto pelas Cavernas ou pela comporta do Coliseu."),
    (VILLAGE, "Passe pela grade da Biblioteca em névoa e salte no retrato."),
    (SKY, "Voe ao pilar acima da patrulha na Torre de Menagem. Vença o Astrônomo."),
)


def next_step(bits):
    return next((line for mask, line in STEPS if not bits & mask), "")


def entrance(key, x, original):
    if key in PEDESTALS and (key != KEEP or x < 900):
        return PEDESTALS[key]
    return OBSERVATORY if key == KEEP else original


def available(key, entry, bits):
    if 32 <= key[0] < 64:
        return True
    idx = entry[2]
    required = NEEDED[idx] if entry == PEDESTALS.get(key) or idx == 37 else SHORTCUTS[idx]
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
    label(e, 0x800e01fc, b"Can open locked blue doors\0", b"Abre o livro do Jardim\0")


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
        label(e, 0x800e01fc, b"Abre o livro do Jardim\0", b"Can open locked blue doors\0")
    for slot, award in RELICS:
        if bits & award:
            if not status[slot] & 1 or (slot == 16 and status[slot] == 1):
                e.write("g_Status", 3, "B", slot)
        else:
            value = int(slot == 16 and key == SHOP and bool(bits & KEY))
            if status[slot] != value:
                e.write("g_Status", value, "B", slot)
    if key in ORBS:
        slot, relic = ORBS[key]
        actor = e.entity(slot)
        # Keep the relic's original sparkle as a landmark. No free pickup.
        if (e.read(actor+38, "H") == 11 and e.read(actor+48, "H") == relic
                and e.read(actor+44, "H") == 1 and e.read(actor+60, "H") == 1):
            e.write(actor+60, 0, "H")
    return bits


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
