"""Single-port UDP room service. Run with python3 -m server.lobby."""
import argparse
from dataclasses import dataclass, field
import hmac
import secrets
import socket
import time

from link.lobby_wire import (HELLO, COOKIE, JOIN, LIST, DATA, LEAVE, WAIT, TAKEN,
                             FULL, REG, ROSTER, EMPTY, LIMIT, ROUTE, mac)

SILENT = 8
RESERVE = 180
MAX_ROOMS = 128


@dataclass
class Player:
    ticket: bytes
    generation: bytes
    addr: tuple
    seen: float
    retired: set = field(default_factory=set)


@dataclass
class Room:
    capacity: int
    seats: dict = field(default_factory=dict)
    serial: int = 0


class Lobby:
    def __init__(self):
        self.key = secrets.token_bytes(32)
        self.rooms = {}
        self.routes = {}
        self.period = -1
        self.rates = {}
        self.forwarded = self.dropped = 0

    def cookie(self, addr, request, period):
        return mac(self.key, repr((addr, period)).encode() + request)

    def expire(self, now):
        for rid, room in list(self.rooms.items()):
            for i, p in list(room.seats.items()):
                if now - p.seen > SILENT:
                    self.routes.pop((p.addr, p.generation), None)
                    if i and now - p.seen > RESERVE:
                        del room.seats[i]
            if now - room.seats[0].seen > RESERVE:
                for p in room.seats.values():
                    self.routes.pop((p.addr, p.generation), None)
                del self.rooms[rid]

    def handle(self, raw, addr, now):
        if self.period != int(now):
            self.period = int(now)
            self.rates.clear()
            self.expire(now)
        if len(raw) < 4 or len(raw) > LIMIT or not addr[1]:
            return
        tag = raw[:4]
        if len(self.rates) >= 4096 and addr[0] not in self.rates:
            return
        rate = self.rates.setdefault(addr[0], [0, 0, 0])
        rate[0] += len(raw)
        rate[1] += 1
        rate[2] += tag != DATA
        if rate[0] > 4_000_000 or rate[1] > 12000 or rate[2] > 120:
            self.dropped += 1
            return
        if tag == DATA and len(raw) >= 4 + ROUTE.size + 12 + 16:
            src, dst = ROUTE.unpack_from(raw, 4)
            route = self.routes.get((addr, src))
            if route is None or src == dst:
                return
            room, p = route
            if now - p.seen > SILENT:
                return
            for peer in room.seats.values():
                if peer.generation == dst and now - peer.seen <= SILENT:
                    self.forwarded += 1
                    return raw, peer.addr
            return
        period = int(now // 30)
        if tag == HELLO and len(raw) == 4 + REG.size:
            return COOKIE + raw[-9:-1] + self.cookie(addr, raw[4:], period), addr
        if tag not in (JOIN, LEAVE) or len(raw) != 4 + REG.size + 16:
            return
        req, proof = raw[4:-16], raw[-16:]
        if not any(hmac.compare_digest(proof, self.cookie(addr, req, t)) for t in (period, period-1)):
            return COOKIE + req[-9:-1] + self.cookie(addr, req, period), addr
        rid, ticket, gen, cap = REG.unpack(req)
        if gen == EMPTY or cap not in (0, 2, 3, 4):
            return
        room = self.rooms.get(rid)
        if tag == LEAVE:
            if room:
                for p in room.seats.values():
                    if (p.addr, p.generation, p.ticket) == (addr, gen, ticket):
                        self.routes.pop((addr, gen), None)
                        p.seen = now - SILENT - 1
            return
        if not room and cap and len(self.rooms) < MAX_ROOMS:
            room = self.rooms[rid] = Room(cap)
        seat = WAIT
        slots = [EMPTY] * 4
        serial = 0
        if room:
            seat = self.assign(room, addr, ticket, gen, cap, now)
            room.serial += 1
            serial = room.serial
            if seat < 4:
                for i, p in room.seats.items():
                    if now - p.seen <= SILENT:
                        slots[i] = p.generation
        msg = LIST + ROSTER.pack(gen, serial, seat, *slots)
        return msg + mac(proof, msg), addr

    def assign(self, room, addr, ticket, gen, cap, now):
        seats = room.seats
        i = next((n for n, p in seats.items() if p.ticket == ticket), None)
        if i is None:
            if cap:
                if 0 in seats:
                    return TAKEN
                i = 0
            else:
                if now - seats[0].seen > SILENT:
                    return WAIT
                i = next((n for n in range(1, room.capacity) if n not in seats), None)
                if i is None:
                    return FULL
        if (i == 0) != bool(cap) or any(p.generation == gen for n,p in seats.items() if n != i):
            return TAKEN
        old = seats.get(i)
        if old:
            if gen in old.retired:
                return TAKEN
            if gen != old.generation:
                if len(old.retired) >= 256:
                    return TAKEN
                old.retired.add(old.generation)
            self.routes.pop((old.addr, old.generation), None)
        if i == 0:
            room.capacity = max(cap, max(seats, default=0) + 1)
        player = Player(ticket, gen, addr, now, old.retired if old else set())
        seats[i] = player
        self.routes[addr, gen] = room, player
        return i


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bind', default='127.0.0.1')
    parser.add_argument('--port', default=47882, type=int)
    args = parser.parse_args()
    lobby = Lobby()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((args.bind, args.port))
    sock.settimeout(1)
    report = time.monotonic()
    while True:
        try:
            raw, addr = sock.recvfrom(LIMIT + 1)
            reply = lobby.handle(raw, addr, time.monotonic())
            if reply:
                sock.sendto(*reply)
        except OSError:
            pass
        now = time.monotonic()
        if now - report >= 30:
            lobby.expire(now)
            print('rooms', len(lobby.rooms), 'online', len(lobby.routes),
                  'forwarded', lobby.forwarded, 'limited', lobby.dropped, flush=True)
            report = now


if __name__ == '__main__':
    main()
