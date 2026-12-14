"""Authority-directed V5 boss waves. Replicate the clocks with the room."""
from struct import pack, pack_into

from link.mailbox import ROLE_GUEST, CUTSCENE, BOSS
from nightmare_caverns import path
from nightmare_v5 import ENCOUNTERS
from nightmare_inverted_plan import BATTLES, battle_extras

# card, sprite bank, host slot, host ID, left/right bounds, walkable floor
ROOMS = {
    (58, 0): ("The Creature", 0x8018002c, 80, 370, 110, 402, 192),
    (45, 0): ("Darkwing Bat", 0x80180040, 80, 273, 46, 210, 208),
    (55, 0): ("Akmodan II", 0x8018002c, 96, 267, 56, 456, 448),
    (59, 0): ("Medusa", 0x8018002c, 80, 366, 85, 427, 208),
    (60, 0): ("Death", 0x8018002c, 80, 356, 48, 464, 224),
    (57, 0): ("Doppelgänger40", 0x80180034, 64, 372, 38, 218, 224),
    (62, 0): ("Fake Trio", 0x8018002c, 80, 328, 54, 458, 224),
    (61, 0): ("Beelzebub", 0x80180040, 80, 324, 40, 435, 448),
    (54, 0): ("Galamoth", 0x8018002c, 80, 198, 160, 324, 448),
    (40, 8): ("Shaft", 0x80180040, 80, 351, 308, 460, 480),
    (56, 16): ("Dracula", 0x80180040, 80, 379, 38, 218, 208),
    (26, 0): (125, 0x80180034, 64, 253, 42, 470, 192),
    (2, 0): (126, 0x8018002c, 80, 23, 279, 748, 704),
    (25, 0): (127, 0x8018002c, 80, 300, 85, 427, 208),
    (28, 0): (128, 0x8018002c, 81, 206, 52, 458, 208),
    (27, 0): (129, 0x8018002c, 80, 287, 112, 469, 184),
    (18, 0): (130, 0x80180040, 80, 342, 54, 464, 208),
    (22, 0): (131, 0x80180040, 80, 363, 82, 429, 208),
    (29, 0): (132, 0x8018002c, 80, 295, 40, 468, 416),
    (30, 0): (133, 0x8018002c, 96, 50, 54, 462, 464),
    (13, 0): (134, 0x80180040, 80, 280, 48, 208, 208),
}
# floor offset, radii, attack duration
PROFILES = {
    254: (114, 15, 17, 187), 243: (36, 14, 28, 161),
    253: (24, 9, 18, 149), 372: (24, 9, 18, 151),
    280: (115, 13, 23, 194), 273: (116, 14, 18, 185),
    206: (26, 13, 21, 157), 203: (43, 17, 31, 197),
    334: (115, 9, 19, 167), 337: (100, 10, 18, 199),
    342: (96, 13, 22, 176), 328: (25, 9, 20, 175),
}
TAG = 0x35574156


def control(card):
    # The mirror sequence uses slots 64 through 143 for the clone's effects.
    return 152 if card == 125 or card in BATTLES else 138


EMPTY = bytes(188)
# Controller extension. The two slots following each guest are never
# pooled projectiles: one has the body, one its single moving strike.
PARTY, NEXT, DONE, WAIT = 124, 125, 126, 127
GATE, FIRST_FALL, PREV_HP, PHASE = 128, 130, 136, 138

# Ultimate 1.5's BossRealUpdate maps stage slots to native update functions.
# Only arm a slot when BOTH the co-op wrapper and its expected local function
# match. Keep the callback out of the replicated data.
WRAPPER, UPDATES = 0x8028b5d0, 0x802ca434
NATIVE = {
    125: ((64, 0x801c3870),), 126: ((80, 0x801be72c),),
    127: ((80, 0x801a2074),), 128: ((81, 0x801b3d3c), (84, 0x801a29dc)),
    129: ((80, 0x801a2b3c),), 130: ((80, 0x80192f1c),),
    131: ((80, 0x80194d3c),), 132: ((80, 0x801a1878),),
    133: ((98, 0x801b3684),), 134: ((80, 0x801aac50),),
}


def install(e, card, idle):
    # Damage and the native death update can happen in the same PSX frame.
    # Waiting until the next network tick would already award the victory.
    # Alive, released, or controller gone -> tail call the original function.
    for idx, (_, native) in enumerate(NATIVE[card]):
        flag = e.entity(control(card))+GATE+idx
        code = (
            0x3c020000 | ((flag+0x8000)>>16),  # lui v0, hi(flag)
            0x90420000 | (flag & 0xffff),      # lbu v0, lo(flag)(v0)
            0x8483003e,                       # lh v1, hitPoints(a0)
            0x10400005,                       # beqz v0, run
            0x8c820034,                       # lw v0, flags(a0)
            0x18600005,                       # blez v1, wait
            0x30420100,                       # andi v0, FLAG_DEAD
            0x14400003, 0,                    # bnez v0, wait
            0x08000000 | ((native>>2)&0x3ffffff), 0,  # run: j native
            0x03e00008, 0,                    # wait: jr ra
        )
        e.write_bytes(idle+16+64*idx, pack("<13I", *code))


def gate(e, card, idle, idx, pending):
    slot, native = NATIVE[card][idx]
    ptr = UPDATES+4*(slot-64)
    hook = idle+16+64*idx
    if card == 133:
        # The second form's head holds its HP. The torso owns the death
        # sequence and is outside the co-op module's aggro wrapper.
        ptr = e.entity(slot)+40
    if (card == 133 or e.read(e.entity(slot)+40) == WRAPPER) and e.read(ptr) in (native, hook):
        e.write(ptr, hook if pending else native)
    e.write(e.entity(control(card))+GATE+idx, int(pending), "B")


def pair(card):
    if card in BATTLES:
        return BATTLES[card][:2]
    return tuple(who for who, _ in ENCOUNTERS[card][3][2][-2:])


def spawn(e, at, who, art, room, me, body):
    card, _, _, _, left, right, ground = room
    bank, palette, page = art.bank[who]
    x = max(left, min(right, me.x+(104 if me.x < (left+right)//2 else -104)))
    actor = body(e, 64, who, 0)
    strike = body(e, 64, who, 0)
    for raw in (actor, strike):
        pack_into("<H", raw, 22, palette)
        pack_into("<I", raw, 52, 0x0c000000)
        pack_into("<H", raw, 90, page)
        pack_into("<H", raw, 124, who)
        pack_into("<hh", raw, 128, x, 0)
    pack_into("<HH", actor, 84, 0x8000|bank, 1)
    # A hitbox must not count as a second living boss.
    pack_into("<HHH", strike, 58, 5, 0, 32767)
    e.write_bytes(at, actor+strike)


def move(e, at, who, room, me, mailbox, target, hold):
    card, _, _, _, left, right, floor = room
    rise, w, h, cycle = PROFILES[who]
    t = e.read(at+130, "<H")
    x = e.read(at+128, "<h")
    prey = target(mailbox, me, x)
    dx = prey.x-x
    air = rise > 70
    if t <= 40:
        sign = 1 if dx > 0 else -1
        e.write(at+132, sign, "<h")
        e.write(at+134, min(139, max(32, abs(dx))), "<H")
        if abs(dx) > (135 if air else 89):
            x += sign*(2 if who in (206, 253, 372) else 1)
        if t == 40 and (hold or abs(dx)>175):
            t = 39
    d = e.read(at+132, "<h")
    length = e.read(at+134, "<H")
    e.write(at+128, max(left, min(right, x)), "<h")
    y = floor-rise
    if card == "Beelzebub":
        y = max(68, min(448-rise, prey.y-94))
    if card == 132:
        y = max(85, min(360, prey.y-94))
    strike = at+188
    sx, sy, sw, sh, effect = x, y, 0, 0, 0
    frame = 1
    if who in (254, 280, 273, 334, 342):
        # Track horizontally on approach. Dive towards the locked position,
        # rising clear of the ground again before another attack.
        f = path(t, 58, 150, 46)
        y += (rise-33)*f//46-abs(t%44-22)//3
        x += d*length*f//46
        if who in (254, 273):
            frame = (5 if f or 41 <= t < 58 else 1)+t//6%4
        elif who == 280:
            frame = 1+t//7%6
        elif who == 334:
            frame = (4 if f else 1)+t//6%3
        else:
            frame = 1+t//7%5
    elif who == 243:
        frame = 1+t//7%3
        if 40 <= t < 74:
            frame = 4+(t-40)//12
        elif 74 <= t < 102:
            frame = 7 if t < 83 else 8
            x += d*path(t, 74, 102, 18)
            sx, sy, sw, sh = x+48*d, y-5, 29, 5
    elif who in (253, 372):
        frame = 1+t//6%6
        if 40 <= t < 59:
            frame = 7
        elif 59 <= t < 117:
            frame = 11 if t < 76 else 10
            x += d*path(t, 59, 117, length)
            y -= (t-59)*(117-t)//19
            if 79 <= t <= 98:
                sx, sy, sw, sh = x+18*d, y, 13, 6
    elif who == 206:
        frame = 1+t//7%4
        if 40 <= t < 60:
            frame = 5
        if 60 <= t < 118:
            x += d*path(t, 60, 118, length)
            y -= (t-60)*(118-t)//16
            frame = 6 if t < 82 else 7
            if 83 <= t < 109:
                frame = 8+(t-83)//9
                sx, sy, sw, sh = x+19*d, y, 11, 10
    elif who == 203:
        frame = 1+t//8%4
        if 42 <= t < 86:
            frame = 5+(t-42)//11
        if 86 <= t < 121:
            x += d*path(t, 86, 121, 24)
            frame = 9 if t < 98 else 10
            if t < 107:
                sx, sy, sw, sh = x+43*d, y+9, 25, 12
    elif who == 337:
        frame = 1+t//6%4
        if 41 <= t < 73:
            frame = 5+(t-41)//8
        if 73 <= t < 133:
            frame, effect = 9, 10
            sx, sy = x+d*(t-73)*length//52, y+(t-73)*3//2
            sw, sh = 15, 15
    elif who == 328:
        frame = 1+t//8%3
        if 41 <= t < 71:
            frame = 4+(t-41)//6
        if 71 <= t < 104:
            frame = 9+min(4, (t-71)//6)
            sx, sy, sw, sh = x+50*d, y-4, 38, 4
    x = max(left, min(right, x))
    if not left-24 <= sx <= right+24:
        sw = sh = effect = 0
    e.write(at+2, x-me.scroll_x, "<h")
    e.write(at+6, y-me.scroll_y, "<h")
    e.write(at+20, int((d>0) != (who in (253, 372, 328))), "<H")
    e.write(at+70, w | h<<8 if 23 <= t < cycle-30 else 0, "<H")
    e.write(at+60, 0x23 if 23 <= t < cycle-30 else 0x22, "<H")
    e.write(at+86, frame, "<H")
    e.write(at+130, (t+1)%cycle, "<H")
    e.write(strike+2, sx-me.scroll_x, "<h")
    e.write(strike+6, sy-me.scroll_y, "<h")
    e.write(strike+70, sw | sh<<8, "<H")
    e.write(strike+60, int(bool(sw)), "<H")
    e.write(strike+84, e.read(at+84, "<H") if effect else 0, "<H")
    e.write(strike+86, effect, "<H")


def dead(e, at):
    return e.read(at+62, "<h") <= 0 or bool(e.read(at+52) & 256)


def ready(e, card, lead, hp, full, step, me):
    if card in (125, 126, 131, 134):
        return hp*100 <= full*{125: 75, 126: 70, 131: 65, 134: 60}[card]
    if card == 127:
        return step >= 6 and e.read(lead+6, "<h")+me.scroll_y >= 177
    if card == 129:
        return step in (2, 3, 4) and e.read(lead+60, "<H") and me.x < 501
    if card == 130:
        return step == 11 and e.read(lead+46, "<H") >= 5
    if card == 133:
        return bool(e.read(lead+60, "<H"))
    if card == 132:
        return step >= 4 and e.read(lead+60, "<H")
    return False


def update(e, me, mailbox, size, room, art, body, target, idle, mark):
    if me.role == ROLE_GUEST or me.flags & CUTSCENE:
        return
    card, _, slot, host, *_ = room
    first = control(card)+1
    ctrl, lead = e.entity(control(card)), e.entity(slot)
    if e.read(ctrl+120) != TAG:
        if card == 125 and not me.flags & BOSS:
            return
        if (size not in (2, 3) or e.read(lead+58, "<H") != host or
                dead(e, lead) or not e.read(lead+60, "<H")):
            return
        if any(e.read(e.entity(j)+38, "<H") for j in range(control(card), first+4)):
            return
        raw = body(e, 64, 5, 0)
        pack_into("<I", raw, 52, 0x0c000000)
        pack_into("<HH", raw, 60, 0, 32767)
        pack_into("<IB", raw, 120, TAG, size)
        e.write_bytes(ctrl, raw)
    if e.read(ctrl+DONE, "B"):
        return
    party = e.read(ctrl+PARTY, "B")
    spawned = e.read(ctrl+NEXT, "B")
    wait = e.read(ctrl+WAIT, "B")
    who = pair(card)
    full = e.read(e.read("g_api", "<I", 0x94)+host*40+4, "<H")
    hp, step = e.read(lead+62, "<h"), e.read(lead+44, "<H")
    if card == 126 and not dead(e, lead) and step == 14:
        # State 14 begins the native summon and saves the HP while casting.
        # Replace its entry with the aerial patrol before that first update.
        if hp == 32767:
            hp = e.read(ctrl+PREV_HP, "<H") or full
            e.write(lead+62, hp, "<H")
        e.write(lead+44, 9, "<H")
        e.write(lead+46, 0, "<H")
    if 0 < hp < 32767:
        e.write(ctrl+PREV_HP, hp, "<H")
    if card == 133:
        # Let Olrox transform freely. Only the second form owns the victory.
        if e.read(e.entity(101)+58, "<H") == 56:
            e.write(ctrl+PHASE, 1, "B")
        originals = (e.entity(101),) if e.read(ctrl+PHASE, "B") else ()
    else:
        originals = (lead, e.entity(84)) if card == 128 else (lead,)
    falls = sum(dead(e, a) or not e.read(a+38, "<H") for a in originals)
    if card == 128 and falls and not e.read(ctrl+FIRST_FALL, "B"):
        e.write(ctrl+FIRST_FALL, 1 if dead(e, lead) else 2, "B")
    for idx, a in enumerate(originals):
        pending = card != 128 or idx+1 != e.read(ctrl+FIRST_FALL, "B")
        gate(e, card, idle, idx, pending)
        if pending and dead(e, a):
            e.write(a+60, 0, "<H")
            e.write(a+86, 0, "<H")
    if card == 128:
        # Unlike the other arenas the Coliseum has a separate referee.
        # It can otherwise grant the time attack record on a double KO.
        referee = e.entity(80)
        if e.read(referee+44, "<H") == 6 and e.read(referee+40) == 0x801a4160:
            e.write(referee+40, idle)
    living = []
    for idx in range(spawned):
        at = e.entity(first+2*idx)
        if e.read(at+120) == mark:
            if dead(e, at):
                e.write_bytes(at, EMPTY*2)
            else:
                living.append(idx)
    losses = falls+spawned-len(living)
    if spawned == party-1 and not living:
        for idx in range(len(NATIVE[card])):
            gate(e, card, idle, idx, False)
        if card == 128 and e.read(e.entity(80)+40) == idle:
            e.write(e.entity(80)+40, 0x801a4160)
        e.write(ctrl+DONE, 1, "B")
        return
    trigger = losses >= max(1, spawned) if card != 128 else losses > spawned
    if not spawned and not falls:
        trigger = ready(e, card, lead, hp, full, step, me)
    if card == 133 and spawned:
        trigger = bool(falls or (originals and e.read(lead+44, "<H") == 64 and e.read(originals[0]+44, "<H") >= 3))
    if wait:
        e.write(ctrl+WAIT, wait-1, "B")
    elif spawned < party-1 and trigger:
        at = e.entity(first+2*spawned)
        if e.read(at+38, "<H") or e.read(at+188+38, "<H"):
            # A conflicting stage allocation must not lock a door.
            e.write(ctrl+PARTY, spawned+1, "B")
        else:
            spawn(e, at, who[spawned], art, room, me, body)
            living.append(spawned)
            e.write(ctrl+NEXT, spawned+1, "B")
            e.write(ctrl+WAIT, 48, "B")
    for idx in living:
        other = e.entity(first+2*(1-idx))
        hold = 1-idx in living and 40 < e.read(other+130, "<H") < 122
        if not falls:
            if card == 127:
                hold |= e.read(lead+6, "<h")+me.scroll_y < 160
            elif card == 130:
                hold |= step == 11
            elif card == 133:
                hold |= dead(e, lead) and (not originals or step != 64 or e.read(originals[0]+44, "<H") < 3)
            elif card == 134:
                hold |= step not in (2, 4, 10)
            elif card == 131:
                hold |= step == 10 or any(e.read(e.entity(j)+58, "<H") == 364
                                          for j in range(160, 176))
        move(e, e.entity(first+2*idx), who[idx], room, me, mailbox, target, hold)


# TOP 02 includes the lower keep and an upper approach to BO6. No native
# victory or time-attack event belongs to the guards. Only protect the left
# exit while they live. The stairs to the right always remain open.
KEEP = (135, 0x80180034, 0, 0, 1156, 1492, 976)


def approaching(me):
    return 1024 <= me.x <= 1516 and 768 <= me.y <= 1016


def guard_room(e, me, size, mailbox):
    from link.mailbox import COOP_PARTNERS, IN_PLAY
    ctrl = e.entity(control(135))
    if e.read(ctrl+120) == TAG:
        return not e.read(ctrl+DONE, "B")
    if size not in (2, 3) or e.read("g_Settings", "<I", 0x30+4*14):
        return False
    if approaching(me):
        return True
    for k in range(COOP_PARTNERS):
        if mailbox.partner_age(k) < 20:
            p = mailbox.partner_presence(k)
            if p.flags & IN_PLAY and p.room == me.room and approaching(p):
                return True
    return False


def guard(e, me, mailbox, size, art, body, target, mark):
    if me.flags & CUTSCENE:
        return
    ctrl = e.entity(control(135))
    if me.role != ROLE_GUEST:
        if e.read(ctrl+120) != TAG:
            if any(e.read(e.entity(j)+38, "<H") for j in range(138, 143)):
                return
            raw = body(e, 64, 5, 0)
            bank, palette, page = art.bank[328]
            pack_into("<H", raw, 22, palette)
            pack_into("<H", raw, 36, 175)
            pack_into("<I", raw, 52, 0x0c000000)
            pack_into("<HH", raw, 60, 0, 32767)
            pack_into("<HHHH", raw, 84, 0x8000|bank, 14, 0, page)
            pack_into("<IB", raw, 120, TAG, size)
            e.write_bytes(ctrl, raw)
        e.write(ctrl+2, 1118-me.scroll_x, "<h")
        e.write(ctrl+6, KEEP[-1]-me.scroll_y, "<h")
        count = e.read(ctrl+PARTY, "B")-1
        spawned = e.read(ctrl+NEXT, "B")
        wait = e.read(ctrl+WAIT, "B")
        who = pair(135)
        if wait:
            e.write(ctrl+WAIT, wait-1, "B")
        elif spawned < count:
            at = e.entity(139+2*spawned)
            if e.read(at+38, "<H") or e.read(at+188+38, "<H"):
                e.write(ctrl+PARTY, spawned+1, "B")
            else:
                spawn(e, at, who[spawned], art, KEEP, me, body)
                e.write(at+128, (1320, 1198)[spawned], "<h")
                spawned += 1
                e.write(ctrl+NEXT, spawned, "B")
                e.write(ctrl+WAIT, 68, "B")
        living = []
        for i in range(spawned):
            at = e.entity(139+2*i)
            if e.read(at+120) == mark:
                if dead(e, at):
                    e.write_bytes(at, EMPTY*2)
                else:
                    living.append(i)
        if not living and spawned == count:
            e.write(ctrl+84, 0)
            e.write(ctrl+DONE, 1, "B")
            return
        for i in living:
            other = e.entity(139+2*(1-i))
            hold = 1-i in living and 40 < e.read(other+130, "<H") < 122
            move(e, e.entity(139+2*i), who[i], KEEP, me, mailbox, target, hold)
    if e.read(ctrl+120) == TAG and not e.read(ctrl+DONE, "B") and approaching(me) and me.x < 1136:
        player = e.entity(0)
        dx = 1136-me.x
        e.write(player+2, e.read(player+2, "<h")+dx, "<h")
        e.write("g_PlayerX", e.read("g_PlayerX", "<i")+dx, "<i")
        if e.read(player+8, "<i") < 0:
            e.write(player+8, 0, "<i")


def inverted(e, me, mailbox, size, room, art, body, target, mark):
    """Escorts never hold the native victory, change a record or lock an exit."""
    if me.role == ROLE_GUEST:
        return
    card, _, slot, host, left, right, _ = room
    first = control(card)+1
    lead, ctrl = e.entity(slot), e.entity(first-1)
    armed = e.read(ctrl+120) == TAG
    if armed and e.read(ctrl+DONE, "B"):
        return

    def active(j, who):
        at = e.entity(j)
        return e.read(at+38, "<H") and e.read(at+58, "<H") == who and not dead(e, at)

    step = e.read(lead+44, "<H")
    fighting = active(slot, host)
    ready = bool(e.read(lead+60, "<H"))
    if card == "Fake Trio":
        # A revived impostor must not summon the same wave again.
        alive = sum(bool(active(j, n)) for j, n in ((80, 328), (88, 334), (96, 337)))
        fighting = alive > 0
        ready = alive == 3 and all(e.read(e.entity(j)+60, "<H") for j in (80, 88, 96))
    elif card == "Shaft":
        fighting = fighting and step in (2, 3) and any(
            e.read(e.entity(j)+38, "<H") == 26 for j in (83, 84))
    elif card in ("Death", "Dracula"):
        fighting = fighting and step > 1
    elif card in ("Doppelgänger40", "Beelzebub"):
        ready = ready and step > 1
    fighting = fighting and me.flags & BOSS and not me.flags & CUTSCENE
    if not armed:
        if not fighting or not ready or size not in (2, 3):
            return
        if any(e.read(e.entity(j)+38, "<H") for j in range(first-1, first+4)):
            return
        raw = body(e, 64, 5, 0)
        pack_into("<I", raw, 52, 0x0c000000)
        pack_into("<HH", raw, 60, 0, 32767)
        pack_into("<IBBBB", raw, 120, TAG, size, 0, 0, 38)
        e.write_bytes(ctrl, raw)
    party = e.read(ctrl+PARTY, "B")
    spawned = e.read(ctrl+NEXT, "B")
    wait = e.read(ctrl+WAIT, "B")
    guests = pair(card)
    living = []
    for i in range(spawned):
        at = e.entity(first+2*i)
        if fighting and e.read(at+120) == mark and not dead(e, at):
            living.append(i)
            continue
        for part in (at, at+188):
            if e.read(part+120) == mark:
                e.write_bytes(part, EMPTY)
    if not fighting or (not living and spawned == party-1):
        e.write(ctrl+DONE, 1, "B")
        return
    if card == "Fake Trio" and alive == 3 and not spawned:
        return
    if wait:
        e.write(ctrl+WAIT, wait-1, "B")
    elif spawned < party-1:
        at = e.entity(first+2*spawned)
        if e.read(at+38, "<H") or e.read(at+188+38, "<H"):
            e.write(ctrl+PARTY, spawned+1, "B")
        else:
            who = guests[spawned]
            spawn(e, at, who, art, room, me, body)
            # In the second castle some of these IDs normally scale as
            # ordinary monsters. Only these two escort slots get boss HP.
            e.write(at+62, battle_extras(card, party)[spawned][1], "<h")
            if card in ("The Creature", "Akmodan II", "Galamoth") or spawned:
                side = me.x < (left+right)//2
                if card == "Akmodan II":
                    side = not side
                if card == "Galamoth":
                    side = e.read(lead+2, "<h")+me.scroll_x < (left+right)//2
                if spawned:
                    side = not side
                e.write(at+128, right if side else left, "<h")
            living.append(spawned)
            e.write(ctrl+NEXT, spawned+1, "B")
            e.write(ctrl+WAIT, 89, "B")
    for i in living:
        other = e.entity(first+2*(1-i))
        hold = 1-i in living and 40 < e.read(other+130, "<H") < 122
        move(e, e.entity(first+2*i), guests[i], room, me, mailbox, target, hold)
