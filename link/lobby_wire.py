"""Nightmare lobby v1. Integers are network order. No saved game state at the relay."""
import hmac
import struct

HELLO, COOKIE, JOIN, LIST, DATA, LEAVE = (b'NM1' + bytes([i]) for i in range(6))
# room digest, room-specific private ticket, incarnation, capacity (0 for guest)
REG = struct.Struct('!16s16s8sB')
# sender and recipient incarnations prevent stale frames crossing a reconnect
ROUTE = struct.Struct('!8s8s')
ROSTER = struct.Struct('!8sQB8s8s8s8s')
EMPTY = bytes(8)
WAIT, FULL, TAKEN = 250, 251, 252
LIMIT = 4096


def mac(key, data):
    return hmac.digest(key, data, 'sha256')[:16]


def valid(key, data):
    return len(data) >= 20 and hmac.compare_digest(data[-16:], mac(key, data[:-16]))
