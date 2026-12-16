"""Offline room snapshots. No disc, core, or network required."""
import struct
import unittest
from unittest.mock import Mock, patch

from link.mailbox import BUILD_ULTIMATE, IN_PLAY, Presence, ROLE_AUTHORITY, ROLE_GUEST
from nightmare import API_DEFS, COUNT, DEFS, Campaign
from nightmare_art import API_BANKS, BANKS, BANK_ID, POSES, EnemyArt
import nightmare_encounters as encounters
from nightmare_visitors import ROOMS, Visitors, body
from nightmare_v5 import TARGETS


class Memory:
    symbols = {key: 0x80000000 + i*0x1000 for i, key in enumerate((
        "g_Status", "g_Settings", "g_CastleFlags", "g_StageId", "g_GameState",
        "g_GameEngineStep", "g_Tilemap", "g_api", "g_CastleMap"))}

    def __init__(self):
        self.ram = bytearray(0x800000)
        self.write(API_DEFS, DEFS)
        self.write("g_api", DEFS, "<I", 0x94)
        self.write("g_GameState", 2)
        self.write_vram = Mock()

    def entity(self, slot):
        return 0x80080000 + 188*slot

    def read_bytes(self, key, size, offset=0):
        start = self.symbols.get(key, key) - 0x80000000 + offset
        return bytes(self.ram[start:start+size])

    def write_bytes(self, key, data, offset=0):
        start = self.symbols.get(key, key) - 0x80000000 + offset
        self.ram[start:start+len(data)] = data

    def read(self, key, fmt="<I", offset=0):
        return struct.unpack(fmt, self.read_bytes(key, struct.calcsize(fmt), offset))[0]

    def write(self, key, value, fmt="<I", offset=0):
        self.write_bytes(key, struct.pack(fmt, value), offset)

    def status_shift(self):
        return 0


class TileArt(EnemyArt):
    """Use the real bank loader with a single identifiable tile per visitor."""
    def __init__(self, disc, number, *, secondary=False):
        self.bank = BANK_ID - secondary
        self.dest = POSES + 3100*secondary
        self.palette = 0
        self.poses = struct.pack("<I", number)
        self.tiles = [number]
        self.colors = []


@patch("nightmare_visitors.EnemyArt", TileArt)
class GuestSprites(unittest.TestCase):
    def guest(self, card, ages=(600, 0, 600)):
        stage, room = TARGETS[116 if card == 145 else card][:2]
        me = Presence(stage=stage, room_id=room, room_frames=10, role=ROLE_GUEST, flags=IN_PLAY)
        mailbox = Mock()
        mailbox.build.return_value = BUILD_ULTIMATE
        mailbox.self_presence.return_value = me
        mailbox.partner_age.side_effect = ages.__getitem__
        mailbox.partner_presence.return_value = Presence()
        campaign = Campaign(None)
        campaign.base = ((0, 0),)*COUNT
        e = Memory()
        e.write("g_StageId", stage)
        e.write(API_BANKS, ROOMS.get((stage, room), (None, 0x8018002c))[1])
        campaign.tick(e, mailbox)
        return e, campaign, mailbox

    def mirror(self, card, slot, number, ages=(600, 0, 600), extra=()):
        e, campaign, mailbox = self.guest(card, ages)
        # The first snapshot arrives after the guest made its local choice.
        for c, root, who in ((card, slot, number), *extra):
            encounters.init(e, e.entity(root), c, who, body)
        before = e.read_bytes(e.entity(64), 192*188)
        campaign.tick(e, mailbox)
        self.assertEqual(e.read_bytes(e.entity(64), 192*188), before)
        self.assertEqual(e.read(API_BANKS), BANKS)
        return e

    def test_first_visit_with_returning_authority(self):
        e, campaign, mailbox = self.guest(139)
        host = Memory()
        host.write(API_BANKS, e.read(API_BANKS))
        stage, room, slot, kind, before, *_ = TARGETS[139]
        host.write(host.entity(slot)+38, kind, "<H")
        host.write(host.entity(slot)+58, before, "<H")
        host.write(DEFS+328*40+4, 100, "<h")
        visitors = Visitors(None)
        visitors.surprises.seen.add((stage, room))
        me = Presence(stage=stage, room_id=room, room_frames=10, role=ROLE_AUTHORITY, flags=IN_PLAY)
        visitors.tick(host, mailbox, me, 2)
        self.assertEqual(host.read(POSES), 328)
        snapshot = host.read_bytes(host.entity(64), 192*188)
        e.write_bytes(e.entity(64), snapshot)
        campaign.tick(e, mailbox)
        self.assertEqual(e.read_bytes(e.entity(64), len(snapshot)), snapshot)
        self.assertEqual(e.read(API_BANKS), BANKS)
        self.assertEqual(e.read(POSES), 328)
        # Once the visitor is gone the local, unvisited room has no override.
        e.write_bytes(e.entity(64), bytes(len(snapshot)))
        campaign.tick(e, mailbox)
        self.assertEqual(e.read(API_BANKS), 0x8018002c)

    def test_surviving_soldier_in_either_slot(self):
        for slot in (80, 82):
            with self.subTest(slot=slot):
                e = self.mirror(146, slot, 203, (0, 600, 1))
                self.assertEqual(e.read(POSES), 203)

    def test_library_return_uses_other_root(self):
        e = self.mirror(37, 94, 227)
        self.assertEqual(e.read(POSES), 227)

    def test_entrance_return_uses_another_texture_page(self):
        e = self.mirror(145, 86, 370)
        self.assertEqual(e.read(POSES), 370)
        e.write_vram.assert_called_with(64, 256, 370)  # page 68, not 80

    def test_keep_side_bank_without_local_unlock(self):
        e = self.mirror(112, 117, 37, (0, 1, 599))
        self.assertEqual(e.read(e.read(BANKS + 4*(BANK_ID-1))), 37)

    def test_both_keep_banks_with_only_one_recent_partner(self):
        e = self.mirror(110, 130, 396, extra=((112, 117, 37),))
        self.assertEqual(e.read(POSES), 396)
        self.assertEqual(e.read(e.read(BANKS + 4*(BANK_ID-1))), 37)

    def test_stale_marker_does_not_select_art(self):
        e, campaign, mailbox = self.guest(139)
        at = e.entity(80)
        encounters.init(e, at, 139, 328, body)
        e.write(at+40, 0)
        campaign.tick(e, mailbox)
        self.assertEqual(e.read(API_BANKS), 0x8018002c)
        e.write_vram.assert_not_called()
