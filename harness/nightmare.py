"""Nightmare Edition. Apply the V5 rules once per core, even with multiple links.

Read the original stats from the player's own Ultimate disc. The module adjusts
HP when the party changes, so never use the current RAM table as a baseline.
"""
import mmap
from struct import Struct

from link.mailbox import BUILD_ULTIMATE, COOP_PARTNERS, ROLE_GUEST, IN_PLAY
from link.portraits import track, _span
from nightmare_effects import guard_effects
from nightmare_v5 import ENCOUNTERS
from nightmare_inverted_plan import BOSS_IDS, COMMON_BOSSES
from nightmare_native import NativeRooms
from nightmare_visitors import Visitors
from nightmare_garden import Portal

DEFS = 0x800A8544
API_DEFS = 0x8003C808
COUNT, STRIDE = 426, 40
STAT = Struct("<hh")
MAX_HP = 32767
NATIVE = (100, 200, 275, 350)
BOSSES = frozenset(i for _, _, _, parties, _ in ENCOUNTERS for party in parties for i, boss in party if boss)
# Second Granfaloon entity, Skeleton Leader and Maria on Ultimate.
BOSSES |= {296, 404, 408}
NORMAL = frozenset(range(0x0f)) | {0x10, 0x11, 0x12, *range(0x16, 0x1f), 0x41}
# The same four bosses return as ordinary monsters in the second castle.
INVERTED = frozenset(stage+0x20 for stage in NORMAL if stage < 0x20)
INVERTED_BOSSES = (BOSSES | BOSS_IDS) - COMMON_BOSSES


def baseline(disc):
    from patcher import find_file
    with open(track(disc), "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as image:
        sector = find_file(image, "DRA.BIN")[0]
        table = _span(image, sector, DEFS - 0x800A0000, COUNT * STRIDE)
    base = tuple(STAT.unpack_from(table, i * STRIDE + 4) for i in range(COUNT))
    if (base[175], base[243], base[254]) != ((32, 20), (200, 6), (200, 7)):
        raise ValueError("Nightmare Edition requires the Ultimate 1.5 enemy table")
    return base


def scale(i, hp, attack, size, nightmare=True, inverted=False):
    if nightmare:
        if i == 327:  # Shaft's orb is the rescue objective, not a boss.
            return hp, attack
        bosses = INVERTED_BOSSES if inverted else BOSSES
        factor = (1, 3, 6)[size - 1] if i in bosses else size
        if 0 < hp < MAX_HP:
            hp = min(MAX_HP - 1, hp * factor)
        if 0 < attack < MAX_HP:
            attack = min(MAX_HP - 1, (attack * (size + 1) + 1) // 2)
    elif 0 < hp < MAX_HP:
        hp = min(MAX_HP, hp * NATIVE[size - 1] // 100)
    return hp, attack


class Campaign:
    def __init__(self, disc):
        self.disc = disc
        self.rooms = NativeRooms()
        self.visitors = Visitors(disc)
        self.portal = Portal()
        self.base = self.last = self.key = None

    def tick(self, e, mailbox, hosts=()):
        if not mailbox.ready() or not mailbox.build() & BUILD_ULTIMATE:
            return
        if e.read(API_DEFS) != DEFS or e.read("g_GameState") != 2:
            return
        guard_effects(e)
        me = mailbox.self_presence()
        size = 1 + sum(mailbox.partner_age(k) < 600 for k in range(COOP_PARTNERS))
        if self.portal.tick(e, mailbox, me, size, hosts):
            return
        self.rooms.tick(e, me, size)
        # TOP_ALT is the link's logical stage. On Ultimate, guests can
        # still report TOP in g_StageId throughout the scripted walk.
        stage = e.read("g_StageId", "<H")
        if me.flags & IN_PLAY and me.stage == 75 and stage in (11, 75):
            self.visitors.post_richter(e, mailbox, me)
            return
        if not me.flags & IN_PLAY or me.stage != stage:
            return
        self.visitors.tick(e, mailbox, me, size)
        inverted = me.stage in INVERTED
        active = (me.stage in NORMAL or inverted) and size <= 3
        if self.base is None:
            if not active:
                return
            self.base = baseline(self.disc)
        key = active, size, inverted
        # Recheck two entries on state loads and the module's own HP rewrites.
        # Ultimate resets Richter's attack in the Saturn balance pass on each
        # frame, including during his intro. Preserve all the other fields.
        if active:
            attack = scale(307, *self.base[307], size)[1]
            if e.read(DEFS + 307 * STRIDE + 6, "<h") != attack:
                e.write(DEFS + 307 * STRIDE + 6, attack, "<h")
            if me.stage == 0x18:
                slot = e.entity(64)
                if e.read(slot + 0x3a, "<H") == 307 and e.read(slot + 0x40, "<h") in (25, 45):
                    e.write(slot + 0x40, attack, "<h")
        if key == self.key and all(
            STAT.unpack(e.read_bytes(DEFS + i * STRIDE + 4, 4)) == self.last[i]
            for i in (175, 243)
        ):
            return
        stats = tuple(scale(i, h, a, size, active, inverted) for i, (h, a) in enumerate(self.base))
        current = bytearray(e.read_bytes(DEFS, COUNT * STRIDE))
        old = tuple(STAT.unpack_from(current, i * STRIDE + 4) for i in range(COUNT))
        for i, (hp, attack) in enumerate(stats):
            STAT.pack_into(current, i * STRIDE + 4, hp, attack)
        e.write_bytes(DEFS, current)
        if me.role != ROLE_GUEST:
            self._spawned(e, old, stats)
        self.key, self.last = key, stats

    def _spawned(self, e, old, stats):
        # A stage may already have initialized its first actors. Never refill a
        # wounded enemy, rewrite a custom attack or modify a guest's mirror.
        raw = e.read_bytes("g_Entities", 256 * 0xbc)
        for slot in range(64, 256):
            off = slot * 0xbc
            if not raw[off + 0x26:off + 0x28].strip(b"\0"):
                continue
            i = int.from_bytes(raw[off + 0x3a:off + 0x3c], "little")
            if not 0 < i < COUNT:
                continue
            hp, attack = STAT.unpack_from(raw, off + 0x3e)
            was = (self.last or old)[i]
            new_hp, new_attack = stats[i]
            if 0 < hp < MAX_HP and hp == was[0]:
                e.write("g_Entities", new_hp, "<h", off + 0x3e)
            if attack > 0 and attack == was[1]:
                e.write("g_Entities", new_attack, "<h", off + 0x40)
