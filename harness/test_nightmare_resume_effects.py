"""Regression tests for Ultimate co-op effects and guests with an older save."""
import base64
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import Mock

from harness.test_nightmare_guest import Memory
from link import jointsave as joint
from nightmare_effects import _CHECKED, _LOOP, _ORIGINAL, guard_effects


class Effects(unittest.TestCase):
    def test_only_matching_loop_and_reapply_after_reload(self):
        e = Memory()
        e.write_bytes(_LOOP, _ORIGINAL)
        e.write(0x8011A164, 0x2C6200D0)
        guard_effects(e)
        self.assertEqual(e.read_bytes(_LOOP, len(_ORIGINAL)), _ORIGINAL)
        e.write(0x8011AC60, 0x0C041715)
        e.write(_LOOP+12, 1)
        guard_effects(e)
        self.assertEqual(e.read(_LOOP+12), 1)
        for _ in range(2):
            e.write_bytes(_LOOP, _ORIGINAL)
            guard_effects(e)
            guard_effects(e)
            self.assertEqual(e.read_bytes(_LOOP, len(_ORIGINAL)), _CHECKED)
            self.assertEqual(e.read(0x8011A164), 0x2C6200D0)


def slot(marker, stage, x, y):
    b = bytearray([marker]*joint.SAVE_DATA_SIZE)
    b[joint._ULT_MAGIC:joint._ULT_MAGIC+4] = b"SAT3"
    struct.pack_into("<h", b, 0x228, stage)
    struct.pack_into("<HH", b, 0x22c, x, y)
    return bytes(b)


class GuestLoad(unittest.TestCase):
    def test_guest_keeps_own_character_and_disk_copy(self):
        guest, host = slot(1, 12, 7, 30), slot(2, 12, 15, 27)
        with tempfile.TemporaryDirectory() as temp:
            m = Mock()
            pair = joint.JointSave([m], Path(temp)/"castle.coop", rank=1)
            pair._load(m, dict(yours=base64.b64encode(guest), mine=base64.b64encode(host)))
            m.put_save.assert_called_once_with(slot(1, 12, 15, 27))
            self.assertEqual(list(joint.read_session(pair.path)), [guest, host])

    def test_stage_and_unrelated_layouts(self):
        guest = slot(1, 12, 7, 30)
        self.assertEqual(joint.at_host_save(guest, slot(2, 0, 0, 0)), slot(1, 0, 0, 0))
        for other in (bytes(joint.SAVE_DATA_SIZE), slot(2, 12, 64, 0), b""):
            self.assertEqual(joint.at_host_save(guest, other), guest)


if __name__ == "__main__":
    unittest.main()
