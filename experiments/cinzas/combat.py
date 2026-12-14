"""Bridge deterministic Garden moves to native enemy and strike hitboxes."""
from struct import pack_into

from garden_moves import PlayerInput, TickInput, Rect, Room, spawn, step, WARDEN
from scene import Scene, install
import ritual

STATS = ((32, 10), (44, 12), (78, 15), (480, 22))


def stats(kind, players):
    hp, atk = STATS[kind]
    return hp*((1, 3, 6)[players-1] if kind == 3 else players), (atk*(players+1)+1)//2


def box(e, a, rect, ox, oy, mode):
    e.write(a+60, mode if rect else 0, '<H')
    if rect:
        x, y, w, h = rect
        e.write(a+2, x+w//2-ox, '<h')
        e.write(a+6, y+h//2-oy, '<h')
        e.write(a+70, (w//2) | ((h//2)<<8), '<H')
    else:
        e.write(a+70, 0, '<H')


class Combat:
    def __init__(self, e, assets, room, idle, plants, size=1):
        self.room = Room.from_atlas(room)
        self.states, self.maximum, self.plants = [], [], {}
        self.clock, self.events = 0, []
        install(e, assets)
        lilies = iter(plants)
        for j, (kind, x, y) in enumerate(self.room.enemies):
            self.states.append(spawn(kind, x, y) if kind else None)
            if not kind:
                self.plants[j] = next(lilies)
            hp, atk = stats(kind, size)
            self.maximum.append(hp)
            pair = bytearray(376)
            for off in (0, 188):
                pack_into('<HHIH', pair, off+36, 136, 64, idle, 1)
                pack_into('<I', pair, off+52, 0x0c000000)
                pack_into('<HHHHH', pair, off+58, 5 if off else 175, 0,
                          32767 if off else hp, atk, 1)
            e.write_bytes(e.entity(88+2*j), pair)

    def update(self, e, s, harm, lift=None, players=None, bell=None, flags=0):
        self.clock += 1
        self.events = []
        px, py = s['world_x'], s['world_y']
        ox, oy = px-s['x'], py-s['y']
        scene = Scene(ox, oy, self.clock)
        if players is None:
            players = (PlayerInput(px, py+25, e.read(e.entity(0)+8, 'i')>>16,
                                   e.read(e.entity(0)+12, 'i')>>16, s['hp'], max(1, s['hp'])),)
        ritual.decorate(scene, self.room.id, flags)
        light = ritual.light(self.room.id, flags)
        order = sorted(range(len(self.states)), key=lambda j: self.room.enemies[j][0] != WARDEN)
        for j in order:
            a = e.entity(88+2*j)
            hp = e.read(a+62, '<h')
            if e.read(a+52) & 256:
                hp = 0
            if j in self.plants:
                plant = self.plants[j]
                plant.dead = hp <= 0
                body = None if plant.dead else Rect(plant.x-13, plant.y-31, 26, 31)
                strike = None if plant.dead else plant.strike
                vulnerable = True
            else:
                inp = TickInput(players, hp, self.maximum[j], light, bell)
                state, out = step(self.states[j], self.room, inp)
                self.states[j] = state
                body, strike, vulnerable = out.body, out.hitbox, out.vulnerable
                if state.kind == WARDEN and strike:
                    light = strike
                scene.actor(state, out)
                self.events.append(out)
            box(e, a, body, ox, oy, 0x22 if vulnerable else 0)
            box(e, a+188, strike, ox, oy, int(harm and not lift))
        if lift:
            scene.lift(*lift)
        scene.finish(e)
