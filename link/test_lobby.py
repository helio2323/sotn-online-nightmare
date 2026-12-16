"""Run with python -m unittest link.test_lobby. No external network or game files."""
import secrets
import socket
import unittest

from link.host import Host
from link.lobby import LobbyRoom
from link.lobby_wire import COOKIE, DATA, HELLO, JOIN, LIST, REG, ROUTE
from link.mailbox import SELF, Mailbox, Presence
from link.test_malformed import MAILBOX, Memory
from link.transport import UdpTransport
from server.lobby import Lobby


class Network:
    def __init__(self, endpoint=None):
        self.server = Lobby()
        self.tick = 0
        self.clients = {}
        self.socks = []
        self.sock = None
        if not endpoint:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind(('127.0.0.1', 0))
            self.sock.setblocking(False)
            endpoint = self.sock.getsockname()
        self.addr = endpoint
        self.code = secrets.token_hex(16)

    def add(self, n, x, cap=3, identity=None):
        def factory(m, t, rank):
            h = Host(m, t, rank)
            h.set_player_id(identity or str(n))
            return h
        t = UdpTransport(bind_host='0.0.0.0')
        self.socks.append(t)
        raw = Memory()
        box = Mailbox(raw, MAILBOX)
        raw.write_bytes(MAILBOX + SELF, Presence(flags=1, stage=1, x=x, y=50).pack())
        room = LobbyRoom(box, self.code, n == 0, t, factory, self.addr, identity or str(n), cap)
        self.clients[n] = room, box
        return room

    def frame(self, playing=False):
        self.tick += 1
        if self.sock:
            while True:
                try:
                    data, addr = self.sock.recvfrom(5000)
                except BlockingIOError:
                    break
                reply = self.server.handle(data, addr, self.tick / 60)
                if reply:
                    self.sock.sendto(*reply)
        for room, _ in self.clients.values():
            if self.sock and self.tick % 10 == 0:
                room.next_send = 0
            room.tick(playing)

    def close(self):
        for r, _ in self.clients.values():
            r.goodbye()
        for t in self.socks:
            t.close()
        if self.sock:
            self.sock.close()


class Tests(unittest.TestCase):
    def setUp(self):
        self.net = Network()
        self.addCleanup(self.net.close)

    def frames(self, n=60, playing=True):
        for _ in range(n):
            self.net.frame(playing)

    def test_confirm_and_rejoin(self):
        a = self.net.add(0, 100)
        self.frames(4, False)
        b = self.net.add(1, 101)
        self.frames(4, False)
        self.assertFalse(a.status()['partners'])
        self.frames(80, False)
        self.assertTrue(a.status()['partners'][1])
        self.assertTrue(b.status()['partners'][0])
        self.frames()
        self.assertEqual(self.net.clients[0][1].partner_presence(0).x, 101)
        old = b.gen
        b = self.net.add(1, 222)
        self.frames(180)
        self.assertNotIn(old, a.lanes)
        self.assertEqual(b.me, 1)
        self.assertEqual(list(a.hosts), [1])
        self.assertEqual(self.net.clients[0][1].partner_presence(0).x, 222)
        self.assertEqual(self.net.clients[1][1].partner_presence(0).x, 100)
        c = self.net.add(2, 333)
        self.frames(140)
        for r in (a,b,c):
            self.assertEqual(len(r.status()['partners']), 2)
            self.assertEqual(r.status()['players'], [0,1,2])
        self.assertEqual(self.net.clients[1][1].partner_presence(1).x, 333)
        self.assertEqual(self.net.clients[2][1].partner_presence(1).x, 222)

    def test_full_and_host_return(self):
        a = self.net.add(0, 100, 2)
        b = self.net.add(1, 101, 2)
        self.frames()
        b.goodbye()
        del self.net.clients[1]
        c = self.net.add(2, 333, 2)
        self.frames()
        self.assertIn('cheia', c.failed)
        b = self.net.add(1, 211, 2)
        self.frames()
        self.assertEqual(b.me, 1)
        a = self.net.add(0, 444, 2)
        self.frames(150)
        self.assertTrue(a.hosts[1].partner_hello.get("staying"))
        self.assertTrue(b.hosts[0].partner_hello.get("host_return"))
        self.assertEqual(self.net.clients[1][1].partner_presence(0).x, 444)
        self.assertEqual(self.net.clients[0][1].partner_presence(0).x, 211)

    def test_cookie_isolation_and_expiry(self):
        s = self.net.server
        addr = ('127.0.0.1', 1000)
        req = REG.pack(bytes(16), b'h'*16, b'a'*8, 2)
        reply, _ = s.handle(HELLO+req, addr, 1)
        self.assertEqual(reply[:4], COOKIE)
        self.assertFalse(s.rooms)
        msg = JOIN + req + reply[-16:]
        s.handle(msg, ('127.0.0.1', 2000), 1)
        self.assertFalse(s.rooms)
        self.assertEqual(s.handle(msg, addr, 1)[0][:4], LIST)
        other = ('127.0.0.1', 2001)
        req = REG.pack(b'z'*16, b'h'*16, b'b'*8, 2)
        reply, _ = s.handle(HELLO+req, other, 2)
        s.handle(JOIN+req+reply[-16:], other, 2)
        data = DATA + ROUTE.pack(b'a'*8, b'b'*8) + bytes(80)
        self.assertIsNone(s.handle(data, addr, 3))
        self.assertIsNone(s.handle(data, other, 3))
        s.expire(200)
        self.assertFalse(s.rooms or s.routes)
