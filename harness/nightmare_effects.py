"""Keep Ultimate's player effect dispatcher within its two 16-entry hand tables."""
from struct import pack

# During partner simulation an action can spawn a child with a stage effect
# number plus the hand offset (0xE0 or 0xF0). Observed 0x111, 0x116, 0x160.
# Ultimate treats every ID >= 0xF0 as a left-hand callback index, jumping
# into unrelated data. The spawn and call occur within ONE emulated frame.
# Check at dispatch so even pending effects from a restored state are safe.
_LOOP = 0x8011A118
_ORIGINAL = pack("<19I",
    0x34020010, 0x16220007, 0, 0x96020026, 0, 0x14400007, 0, 0x3C018007,
    0xA4202F68, 0x96020026, 0, 0x1040006A, 0, 0x9602002C, 0, 0x14400034,
    0, 0x96030026, 0)
_CHECKED = pack("<19I",
    0x96030026,  # 118 lhu v1, entityId(s0)
    0,
    0x2C620100,  # 120 sltiu v0, v1, 256
    0x14400004,  # 124 bnez v0, 138
    0,
    0x0C041715,  # 12c jal DestroyEntity (Ultimate, 0x80105C54)
    0x02002021,  # 130 move a0, s0
    0x00001821,  # 134 treat the freed slot as empty
    0x14600006,  # 138 bnez v1, 154
    0x34020010,  # 13c ori v0, zero, 16
    0x1622006B,  # 140 bne s1, v0, 2f0 (next slot)
    0x3C018007,  # 144 lui at, 0x8007
    0,           # 148
    0x080468BC,  # 14c j 8011a2f0
    0xA4202F68,  # 150 clear the slot 16 latch as in the original
    0x9602002C,  # 154 lhu v0, step(s0)
    0,
    0x14400032,  # 15c bnez v0, 228 (existing callback)
    0)           # 160 fall through to normal ID lookup with v1 already loaded


def guard_effects(e):
    """Patch only the matching Ultimate loop in RAM. Recheck after loads."""
    if (e.read(_LOOP) == 0x34020010
            and e.read_bytes(_LOOP, len(_ORIGINAL)) == _ORIGINAL
            and e.read(0x8011A164) == 0x2C6200D0
            and e.read(0x8011AC60) == 0x0C041715):
        e.write_bytes(_LOOP, _CHECKED)
