"""Compose multipart guards from the local overlay's joint sprites."""
from struct import pack, unpack_from


def assembled(data, table, enemy):
    def combine(pieces):
        out = []
        for index, dx, dy in pieces:
            offset = unpack_from("<I", data, table+index*4)[0] - 0x80180000
            count = unpack_from("<H", data, offset)[0]
            if not 1 <= count <= 4:
                raise ValueError("Unexpected guard joint")
            for j in range(count):
                flags, x, y, *rest = unpack_from("<11h", data, offset+2+22*j)
                out.append(pack("<11h", flags, x+dx, y+dy, *rest))
        return pack("<H", len(out)) + b"".join(out)

    if enemy == 183:
        # Each skull opens before its own shot.
        return tuple(combine([(a, 0, 0), (b, 0, 0)])
                     for a, b in ((1, 10), (5, 10), (8, 10), (1, 14), (1, 17)))
    if enemy == 271:
        return tuple(combine([(7, x, y), (body, 0, 0), (cape, 0, 0)])
                     for cape, body, x, y in ((3, 1, -13, 1), (4, 1, -15, -3),
                                               (5, 2, -16, -10), (6, 2, -23, 1)))

    def pose(t):
        reach = (0, -5, -16, -9)[t]
        if enemy == 97:
            return [(1, 0, -30), (4, 12, -22), (7, 8, 5), (2, 0, -16),
                    (6, 12, -12), (3, 0, 0), (11, 11, 13), (12, -11, 14),
                    (13, 13, 32), (16, -17, 39), (14, -16, 31),
                    (9, -7, -11), (10, -11+reach, -1-t*2)]
        arm = (2, -3, -16, -6)[t]
        return [(16, 0, -12), (1, 0, -16), (2, 0, -12), (3, 0, 8),
                (4, 0, -12), (5, arm, -3), (6, arm+reach//2, 7),
                (7, -7, 22), (8, -8, 36), (9, -8, 36),
                (13, 5, 23), (14, 10, 37), (15, 10, 37),
                (10, 0, -12), (11, -4+reach//2, -3), (12, -8+reach, 7)]

    return tuple(combine(pose(t)) for t in range(4))
