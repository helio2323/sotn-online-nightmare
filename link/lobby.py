"""Nightmare VPS lobby. One UDP socket per game, one independent Host per live peer."""
from collections import deque
import hashlib
import logging
import secrets
import socket
import time

from .connect import room_token
from .lobby_wire import (HELLO, COOKIE, JOIN, LIST, DATA, LEAVE, WAIT, TAKEN,
                         FULL, REG, ROSTER, EMPTY, LIMIT, ROUTE, mac, valid)
from .mailbox import Partners
from .mesh import slot
from .transport import UdpTransport

log = logging.getLogger(__name__)
DEFAULT = 'vmi2988659.contaboserver.net:47882'


class Lane:
    """Socket interface used by UdpTransport. No extra thread or frame of buffering."""
    def __init__(self, lobby, generation):
        self.lobby = lobby
        self.generation = generation
        self.queue = deque(maxlen=2048)

    def bind(self, addr):
        pass

    def getsockname(self):
        return ('vps', 1)

    def setblocking(self, flag):
        pass

    def close(self):
        self.queue.clear()

    def sendto(self, pkt, addr):
        hub = self.lobby
        frame = DATA + ROUTE.pack(hub.gen, self.generation) + pkt
        hub.send(frame + mac(hub.key, frame))

    def recvfrom(self, size):
        if not self.queue:
            raise BlockingIOError
        return self.queue.popleft(), ('vps', 1)


class LobbyRoom:
    def __init__(self, mailbox, code, hosting, transport, make_host, endpoint, identity, max_players=4):
        self.sock = transport.sock
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1024 * 1024)
        self.server = endpoint
        self.view = Partners(mailbox)
        self.make_host = make_host
        self.token = room_token(code)
        self.key = hashlib.sha256(b'Nightmare game v1/' + code.encode()).digest()
        self.gen = secrets.token_bytes(8)
        self.reg = REG.pack(mac(self.key, b'room'), mac(self.key, identity.encode()), self.gen,
                            max_players if hosting else 0)
        self.proof = None
        self.serial = -1
        self.me = 0 if hosting else None
        self.hosts = {}
        self.lanes = {}
        self.failed = ''
        self.started = time.monotonic()
        self.last_reply = self.next_send = 0
        self.previous_host = None
        self.send(HELLO + self.reg)

    def send(self, data):
        try:
            self.sock.sendto(data, self.server)
        except OSError:
            pass  # the next heartbeat retries

    def all_hosts(self):
        return list(self.hosts.values())

    def _sync(self, slots):
        for n, h in list(self.hosts.items()):
            if h.transport.sock.generation != slots[n]:
                h.partner_left = True
                del self.lanes[h.transport.sock.generation]
                del self.hosts[n]
        for n, gen in enumerate(slots):
            if n == self.me or gen == EMPTY or n in self.hosts:
                continue
            lane = self.lanes[gen] = Lane(self, gen)
            transport = UdpTransport(sock=lane)
            transport.connect(('vps', 1))
            h = self.hosts[n] = self.make_host(self.view.view(slot(self.me, n)), transport, self.me)
            h.hello.update(room=self.token, epoch=self.gen.hex())
            if self.me == 0:
                h.hello['seat'] = n
            elif n == 0:
                # The host relaunched while this guest kept playing. Do not
                # reload this player's world from the host's older save.
                if self.previous_host and self.previous_host != gen:
                    h.hello['staying'] = True
                self.previous_host = gen
            log.info('Nightmare VPS: assigned local=%d peer=%d', self.me, n)
        if self.me == 0:
            for h in self.hosts.values():
                h.hello['players'] = sorted([0, *self.hosts])

    def receive(self, data, now):
        tag = data[:4]
        if tag == DATA and len(data) >= 4 + ROUTE.size + 12 + 16:
            src, dst = ROUTE.unpack_from(data, 4)
            lane = self.lanes.get(src)
            if dst == self.gen and lane and valid(self.key, data):
                lane.queue.append(data[4 + ROUTE.size:-16])
        elif tag == COOKIE and len(data) == 28 and data[4:12] == self.gen:
            self.proof = data[12:]
            self.next_send = 0
        elif tag == LIST and len(data) == 4 + ROSTER.size + 16 and self.proof and valid(self.proof, data):
            gen, serial, me, *slots = ROSTER.unpack_from(data, 4)
            if gen != self.gen or (serial and serial <= self.serial and now - self.last_reply < 4):
                return
            self.last_reply = now
            if me == WAIT:
                return
            if me == FULL:
                self.failed = 'Sala cheia. As vagas de quem caiu ficam reservadas por 3 minutos.'
                return
            if me == TAKEN:
                self.failed = 'Outra sessão já usa essa vaga. Confira o código da sala.'
                return
            if me >= 4 or slots[me] != gen:
                return
            self.me, self.serial = me, serial
            self._sync(slots)

    def tick(self, game_running=False):
        now = time.monotonic()
        for _ in range(2048):
            try:
                data, addr = self.sock.recvfrom(LIMIT + 1)
            except OSError:
                break
            if addr == self.server and len(data) <= LIMIT:
                self.receive(data, now)
        if now >= self.next_send and not self.failed:
            self.send(JOIN + self.reg + self.proof if self.proof else HELLO + self.reg)
            self.next_send = now + (1 if self.hosts else .25)
        for h in self.hosts.values():
            if game_running:
                h.hello['running'] = True
                h.after_frame()
            else:
                h.handshake_tick()
            if h.partner_hello and h.partner_hello.get('epoch') == h.transport.sock.generation.hex():
                h.hello['seen'] = h.partner_hello['epoch']
                if self.me == 0 and h.partner_hello.get('staying'):
                    h.hello['host_return'] = True

    def status(self):
        now = time.monotonic()
        reason = self.failed
        if now - (self.last_reply or self.started) > 9:
            reason = 'VPS indisponível. Os dois podem selecionar P2P no menu online.'
        elif now - self.started > 300 and not self.hosts:
            reason = 'Tempo de espera esgotado. Confira o código e tente novamente.'
        out = dict(me=self.me, players=sorted([self.me, *self.hosts]) if self.me is not None else [],
                   partners={}, vps=True, waiting={'state': 'waiting'})
        for n, h in self.hosts.items():
            status = h.status()
            if status['mismatch']:
                out['waiting'] = status
            if (not status['partner_left'] and (h.partner_hello or {}).get('seen') == self.gen.hex()
                    and status['rx_age'] is not None and status['rx_age'] < 4 and not status['mismatch']):
                out['partners'][n] = dict(status, state='connected')
        if reason:
            out['waiting'] = dict(state='failed', reason=reason)
        return out

    def goodbye(self):
        for h in self.hosts.values():
            h.goodbye()
        if self.proof:
            self.send(LEAVE + self.reg + self.proof)
