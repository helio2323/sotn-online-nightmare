"""Local, ephemeral solo Ash Garden on a disposable Ultimate Co-op game."""

import emu
if __package__:
    from .flor import Encounter
    from .combat import Combat
    from . import ritual, garden_moves as gm
else:
    from flor import Encounter
    from combat import Combat
    import ritual, garden_moves as gm
import os
import json
import struct
from pathlib import Path
from struct import pack

here = Path(__file__).resolve().parent
base = Path(os.environ.get("JARDIM_GAME_DIR", here.parent / "ultimate-coop"))
cue = None if __package__ else next((base / "data/game-discs").glob("*/sotn_ultimate*.cue"))
states = None if __package__ else next((base / "app/.env/savestates").glob("sotn_ultimate*"))
assets = (
    here
    if (here / "tiles").exists()
    else base.parent / "Planejamento/Jardim-das-Cinzas/Jardim-v3"
)
data = json.loads((assets / "atlas.json").read_text())
rooms = [data["test"], *data["rooms"]]
# Free 16 KiB after Maria HUD backup, before the partner familiar.
B = 0x807DC000
ROOM_CLUTS = pack("<256H", *[48 + i%16 + (i//16)*64 for i in range(256)])


def place(e, x, y, sx=0, sy=4):
    for off, v in [(8, sx), (12, sy)]:
        e.write("g_Tilemap", v << 16, "I", off)
    for off, v in [(0, x - sx), (4, y - sy), (8, 0), (12, 0)]:
        e.write("g_Entities", v << 16, "i", off)
    e.write("g_PlayerX", x)
    e.write("g_PlayerY", y)


def stage(e, r, campaign=False, mirror=False):
    w, h = r["w"], r["h"]
    # The engine reads the layout, tile definitions and collision bytes on every step.
    e.write("g_Tilemap", B)
    e.write("g_Tilemap", B + 0x1000, "I", 4)
    e.write_bytes(
        B + 0x1000, pack("<4I", B + 0x1100, B + 0x1600, B + 0x1B00, B + 0x2000)
    )
    for off, v in [
        (8, 0),
        (12, 4 << 16),
        (24, 96),
        (28, 1),
        (32, w),
        (36, h),
        (40, 0),
        (52, 13 + w),
        (56, 35 + h),
        (60, 0),
        (64, 0),
        (68, 256 * w),
        (72, 256 * h),
    ]:
        e.write("g_Tilemap", v, "I", off)
    for j in range(16):
        e.write("g_BgLayers", 0, "I", 0x1C + j * 48)
    if campaign and not mirror:
        e.write_bytes(e.entity(64), bytes((151-64)*188))
        e.write_bytes(e.entity(152), bytes((192-152)*188))
    elif not campaign:
        e.write_bytes(e.entity(64), bytes(192 * 188))
    # Replace the laboratory spawner with an empty callback in this session only.
    e.write_bytes(B + 0x3000, pack("<II", 0x03E00008, 0))
    e.write(0x8003C77C, B + 0x3000)
    n = w * h * 256
    rows = [(x, y) for y in range(h * 16) for x in range(w * 16)]
    if "zone" in r:
        from .wings import texture
        tex = texture(r)
    else:
        tex = (assets / "tiles" / f"{r['id']}.tiles").read_bytes()
        if r.get("inverted"):
            from .reflection import turn
            tex = turn(tex, r["id"], w, h)
    assert len(tex) == n + 8192 + 131072
    e.write_bytes(B, pack(f"<{n}H", *range(1, n + 1)))
    e.write_bytes(B + 0x1101, bytes((x // 16) + (y // 16) * w for x, y in rows))
    e.write_bytes(B + 0x1601, bytes(x % 16 + (y % 16) * 16 for x, y in rows))
    e.write_bytes(B + 0x1B01, tex[:n])
    collision = bytearray(3 if y >= h * 16 - 2 else 0 for x, y in rows)
    for x, y, k in r["platforms"]:
        for a in range(x, x + k):
            collision[y * w * 16 + a] = 0xE7

    # Ramps are native 45 degree PSX floor types. Back each run with solid tiles
    # so the foot sensors can cross the diagonal seams in both directions.
    def fill(col, top, tile):
        for row in range(top, h * 16):
            collision[row * w * 16 + col] = tile if row == top else 3

    for x, y, k in r.get("blocks", []):
        for i in range(k):
            fill(x + i, y, 3)
    for x, y, k, sign in r.get("ramps", []):
        for i in range(k):
            fill(
                x + i, y + (k - 1 - i if sign == 1 else i), 0x80 if sign == 1 else 0x83
            )
    if campaign:
        # Heavy hit recoil waits for a real wall or ceiling contact before
        # the engine restores gravity. A position clamp alone traps the player.
        for a,(x,y) in enumerate(rows):
            if x in (0, w*16-1) or y < 2:
                collision[a] = 3
    e.write_bytes(B + 0x2001, collision)
    # Use the room CLUT bank only. Preserve the HUD and player palettes.
    e.write_bytes("g_ClutIds", ROOM_CLUTS)
    e.write_vram(768, 0, struct.iter_unpack("<256H", tex[n : n + 8192]))
    e.write_vram(512, 0, struct.iter_unpack("<256H", tex[n + 8192 :]))


def boot(e):
    e.load_state_file(states / "nz0.state")
    e.step(160)
    if not (
        e.snapshot()["stage"] == 12
        and e.snapshot()["hp"] == 85
        and not any(e.read_bytes(B, 0x3100))
    ):
        raise RuntimeError(
            "O estado de teste não corresponde ao Ultimate Co-op 1.5 esperado."
        )
    return e.save_state()


def spawn(e, seed, idx, x=49, y=None):
    e.load_state(seed)
    r = rooms[idx]
    stage(e, r)
    y = y or r["h"] * 256 - 59
    place(
        e,
        x,
        y,
        max(0, min(x - 128, 256 * r["w"] - 256)),
        max(4, min(y - 128, 256 * r["h"] - 257)),
    )
    e.step(10)


def residents(e, r):
    # Baked idle poses use world-anchored stage entities for native contact damage.
    # 0x0C000000 keeps the actor anchored when the camera moves.
    # Mask 1 enables player contact only. A move set and enemy health are out of scope.
    for i, (kind, x, y) in enumerate(r["enemies"]):
        a = e.entity(88 + i)
        s = e.snapshot()
        w, h, dx, atk = [
            (13, 15, 0, 10),
            (15, 11, -1, 12),
            (15, 26, -2, 15),
            (21, 40, -6, 18),
        ][kind]
        e.write(a, (x + dx - s["world_x"] + s["x"]) << 16, "i")
        e.write(a, (y - h - 2 - s["world_y"] + s["y"]) << 16, "i", 4)
        e.write(a, 1, "H", 0x26)
        e.write(a, B + 0x3000, "I", 0x28)
        e.write(a, 1, "H", 0x2C)
        e.write(a, 0x0C000000, "I", 0x34)
        e.write_bytes(a, pack("<HHHHHBB", 1, 0x7FFF, atk, 1, 0, w, h), 0x3C)


CONTACT_X = (61, 212, 350, 548)


class Garden:
    layout = rooms

    def __init__(self, e):
        self.e = e
        self.seed = boot(e)
        self.harm = False
        self.flags = self.message_time = 0
        self.message = ""
        self.opened = set()
        self.visited = set()
        self.notice = ""
        self.load(1)

    def load(self, idx, x=None, y=None, keep=False):
        prev = self.e.snapshot()["hp"] if keep else 85
        self.idx = idx
        self.message_time = 0
        self.visited.add(idx)
        self.notice = ""
        self.room = rooms[idx]
        self.width, self.height = self.room["w"] * 256, self.room["h"] * 256
        if idx == 1 and x is None and y is None:
            x, y = 66, 199
        if x is None and idx in (6, 11, 3):
            x = {6: 454, 11: 448, 3: 128}[idx]
            y = {6: 455, 11: 199, 3: 199}[idx]
        spawn(self.e, self.seed, idx, x or 48, y)
        self.encounter = Encounter(self.e, assets, self.room)
        self.e.write(emu.SYMBOLS["g_Status"] + 0x23C + self.e.status_shift(), prev, "i")
        self.lift = None
        if idx:
            self.combat = Combat(self.e, assets, self.room, B+0x3000, self.encounter.flowers)
        else:
            residents(self.e, self.room)
            self.set_harm(self.harm)
        self.wait_release = False
        self.lock = 16
        self.last_hit = ""
        self.grace = 0
        self.e.take_audio()

    def set_harm(self, value):
        self.harm = value
        if self.idx:
            return
        for i in range(len(self.room["enemies"])):
            self.e.write(self.e.entity(88 + i), int(value), "H", 0x3C)

    def exits(self):
        """Read pad directions at the passage. Shafts can be used from below."""
        s = self.e.snapshot()
        x, feet = s["world_x"], s["world_y"] + 25
        doors = {}
        for side, offset, to in self.room["doors"]:
            if not isinstance(to, int):
                continue
            if side in ("l", "r"):
                distance = x if side == "l" else self.width - x
                if distance <= 34:
                    if abs(feet - offset) < 46 or self.height == 256:
                        doors["left" if side == "l" else "right"] = to
            elif abs(x - offset) <= 40:
                if side == "u" and (self.height == 256 or feet <= 285):
                    doors["up"] = to
                elif side == "d" and feet >= self.height - (112 if "zone" in self.room else 80):
                    doors["down"] = to
        for gate in self.room.get("links", []):
            if abs(gate["x"] - x) <= 32 and abs(gate["y"] - feet) <= (76 if "zone" in self.room else 38):
                if gate["opens"] or gate["icon"] in self.opened:
                    doors["up"] = gate["to"]
        return doors

    def hint(self):
        if self.lift:
            return "Elevador em movimento"
        if self.message_time:
            return self.message
        s = self.e.snapshot()
        action = ritual.interaction(self.idx, s["world_x"], s["world_y"]+25)
        if action > 8:
            return "↑  Tocar o sino"
        if action and not self.flags & action:
            return "↑  Acender a árvore"
        if self.notice and self.lock:
            return self.notice
        for gate in self.room.get("links", []):
            if (
                abs(gate["x"] - self.e.snapshot()["world_x"]) <= 32
                and not gate["opens"]
                and gate["icon"] not in self.opened
            ):
                return "Atalho fechado • abra do outro lado, na sala %02d" % gate["to"]
        labels = {"up": "↑", "down": "↓", "left": "←", "right": "→"}
        options = self.exits()
        if options:
            return "     ".join(
                f"{labels[key]}  {v:02} {rooms[v]['name']}"
                for key, v in options.items()
            )
        # Keep the direction of every connected room visible between doors.
        hints = []
        x = self.e.snapshot()["world_x"]
        for side, offset, dest in self.room["doors"]:
            if not isinstance(dest, int):
                continue
            if side in ("l", "r"):
                arrow = "←" if side == "l" else "→"
                where = (
                    (" alto" if offset == 224 else " piso") if self.height > 256 else ""
                )
            else:
                arrow = ("←" if offset < x else "→") + (" ↑" if side == "u" else " ↓")
                where = " abertura"
            hints.append(f"{arrow}{where}  {dest:02}")
        return "       ".join(hints)

    def enter(self, to):
        for gate in self.room.get("links", []):
            if gate["to"] != to:
                continue
            target = next(k for k in self.layout[to]["links"] if k["to"] == self.idx)
            self.opened.add(gate["icon"])
            self.load(to, target["x"], target["y"] - 25, True)
            self.lock = 55
            self.notice = "Atalho aberto • " + (
                "espelhos" if gate["icon"] == "mirror" else "lápides"
            )
            self.wait_release = True
            return
        side, off, _ = next(d for d in self.layout[to]["doors"] if d[2] == self.idx)
        w, h = self.layout[to]["w"] * 256, self.layout[to]["h"] * 256
        if side in ("r", "l"):
            x, y = (w - 39 if side == "r" else 39), off - 25
        else:
            x, y = off, (h - 57 if side == "d" else 69)
        if self.room.get("inverted") or "zone" in self.room:
            if side == "u":
                y = 199
            self.load(to, x, y, True)
            return
        if to == 11:
            x, y = 450, 199
        elif to == 6 and side == "u":
            x, y = 50, 199
        elif to == 3:
            x, y = 128, 199
        if to == 6 and self.idx == 12:
            x, y = 467, 199
        self.load(to, x, y, True)

    def ride(self, direction, to):
        side = "u" if direction == "up" else "d"
        passage = next((x for k, x, dest in self.room["doors"]
                        if k == side and dest == to), None)
        if passage is None:
            return False
        s = self.e.snapshot()
        # Keep the player on the car through each frame of the ride.
        # No input repeat is needed once the platform is called.
        self.lift = (to, s["world_x"], s["world_y"], passage,
                     49 if side == "u" else self.height-52, 0, side)
        return True

    def ride_frame(self, advance=True):
        dest, x, y, tx, ty, t, side = self.lift
        e = self.e
        t += 1
        duration = 18+abs(ty-y)//3
        f = min(1, t/duration)
        q = f*f*(3-2*f)
        xx, yy = round(x+(tx-x)*q), round(y+(ty-y)*q)
        if side == "d" and dest:
            yy -= round(13*4*q*(1-q))
        sx = min(self.width-256, max(0, xx-128))
        sy = max(4, min(self.height-257, yy-128))
        place(e, xx, yy, sx, sy)
        # A moving car supports the player even between tile rows.
        e.write("g_Player", 1, "I", 0x350)
        e.write("g_Player", 1, "I", 0x354)
        self.combat.update(e, e.snapshot(), False, (xx, yy+25))
        if advance:
            e.step(1, "")
        place(e, xx, yy, sx, sy)
        self.lift = (dest, x, y, tx, ty, t, side)
        if t < duration:
            return
        if dest:
            self.enter(dest)
            if side == "d":
                s = e.snapshot()
                xx = s["world_x"]
                self.lift = (0, xx, 50, xx, 199, 0, side)
            else:
                self.lock = 18
        else:
            self.lift = None
            self.wait_release = True
            self.lock = 12

    def tick(self, pad="", advance=True):
        e = self.e
        if self.lock:
            self.lock -= 1
        if self.grace:
            self.grace -= 1
        prev = e.snapshot()
        if prev["hp"] <= 0 or (advance and prev["stage"] != 12) or e.read("g_Tilemap") != B:
            # Only the standalone practice loop may reset its own room. In
            # campaign mode a lethal hit can precede the native DEAD flag by
            # a frame. Stay out of the way of native death and co-op revival.
            if advance:
                self.load(self.idx)
            return
        if self.lift:
            self.ride_frame(advance)
            return
        buttons = set(pad.split("+"))
        self.message_time = max(0, self.message_time-1)
        bell = None
        if "up" in buttons and not self.wait_release and not self.lock:
            action = ritual.interaction(self.idx, prev["world_x"], prev["world_y"]+25, self.room.get("inverted"))
            if action:
                self.wait_release = True
                if action > 8:
                    bell = action
                    self.message = "O sino atrai a Jardineira"
                else:
                    self.flags |= action
                    self.message = f"Árvores acesas  •  {(self.flags & 7).bit_count()} / 3"
                self.message_time = 95
        if "up" not in buttons:
            self.wait_release = False
        if not self.wait_release and not self.lock and "cross" not in buttons:
            doors = self.exits()
            for direction in ("up", "down", "left", "right"):
                if direction in doors and direction in buttons:
                    if direction in ("up", "down") and self.ride(direction, doors[direction]):
                        self.ride_frame(advance)
                        return
                    self.enter(doors[direction])
                    return
        self.encounter.run(e, prev)
        if self.idx:
            self.combat.update(e, prev, self.harm, players=getattr(self, "party", None), bell=bell, flags=self.flags)
            if self.idx == 12 and any(v.effect == "defeated" for v in self.combat.events):
                self.flags |= ritual.WON
                self.message, self.message_time = "Jardineira vencida  •  Abra a lápide a leste", 170
        if not advance:
            return
        e.step(1, pad)
        s = e.snapshot()
        if s["hp"] < prev["hp"]:
            self.grace = 90
            self.last_hit = f"{prev['hp']} → {s['hp']} HP"
        # Do not let an edge or knockback load a real laboratory exit.
        for value, low, high, offset, key in [
            (s["world_x"], 16, self.width - 16, 0, "g_PlayerX"),
            (s["world_y"], 49, self.height - 31, 4, "g_PlayerY"),
        ]:
            clamped = max(low, min(value, high))
            if value != clamped:
                e.write(
                    "g_Entities",
                    e.read("g_Entities", "i", offset) + (clamped - value) * 65536,
                    "i",
                    offset,
                )
                e.write("g_Entities", 0, "i", 8 + offset)
                e.write(key, clamped, "i")


def play(demo=False, boss=False):
    import pygame as pg
    import gameview
    import guia

    pg.display.init()
    pg.font.init()
    screen = pg.display.set_mode(
        (768, min(800, pg.display.get_desktop_sizes()[0][1] - 92)), pg.RESIZABLE
    )
    pg.display.set_caption(
        "Nightmare   •   Jardineira Cega   |   Treino" if boss else "Nightmare   •   Jardim das Cinzas"
    )
    font = pg.font.SysFont("arial", 15, True)
    small = pg.font.SysFont("arial", 14)
    title = pg.font.SysFont("georgia", 19)
    pads = gameview.Pads()

    # SDL mixer queue avoids holding the Python lock while a device callback exits.
    class Sound:
        def __init__(self):
            self.data = bytearray()
            self.chan = None
            try:
                pg.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                self.chan = pg.mixer.Channel(0)
            except pg.error:
                print("Saída de áudio indisponível.")

        def push(self, chunk):
            if self.chan is None:
                return
            self.data.extend(chunk)
            if len(self.data) >= 5880 and not self.chan.get_queue():
                snd = pg.mixer.Sound(buffer=bytes(self.data[:5880]))
                del self.data[:5880]
                self.chan.queue(snd)
            if len(self.data) > 29400:
                del self.data[:-5880]

        def close(self):
            pg.mixer.quit()

    audio = Sound()
    frame = None
    clock = gameview.Pacer()
    last = set()
    with emu.Emu(cue, audio=True) as e:
        g = Garden(e)

        def practice():
            g.flags = ritual.ALL
            g.load(12, 433, 199)

        g.set_harm(True)
        if boss:
            practice()
        count = 0
        opened_map = False
        while True:
            command = None
            for ev in pg.event.get():
                if (
                    ev.type == pg.QUIT
                    or ev.type == pg.KEYDOWN
                    and ev.key == pg.K_ESCAPE
                ):
                    audio.close()
                    return
                if ev.type in (pg.CONTROLLERDEVICEADDED, pg.CONTROLLERDEVICEREMOVED):
                    pads.refresh()
                if ev.type == pg.KEYDOWN:
                    command = pg.key.name(ev.key)
            buttons = set(pads.mask(0, pg.key.get_pressed()).split("+")) - {""}
            fresh = buttons - last
            last = buttons
            if command == "h" or "l2" in fresh:
                g.set_harm(not g.harm)
            if command == "tab" or "select" in fresh:
                opened_map = not opened_map
            if opened_map:
                image = assets / "Jardim.png"
                if not image.exists():
                    image = (
                        here.parents[1] / "launcher/assets/nightmare/cinzas/Jardim.png"
                    )
                guia.show(pg, screen, g, rooms, image)
                clock.wait()
                continue
            if boss and g.idx == 12 and command == "v" and not g.combat.states[0].reborn:
                e.write(e.entity(88)+62, 0, "h")
            if boss and g.idx == 12 and (command in ("f", "g") or "r2" in fresh):
                hp = e.read(e.entity(88)+62, "h")
                maximum = g.combat.maximum[0]
                if g.combat.states[0].reborn:
                    maximum = gm.second_life(maximum)
                target = maximum//2
                if g.combat.states[0].reborn:
                    target = maximum//4
                elif command == "g":
                    target = maximum*(3 if hp > maximum//2 else 1)//4
                if hp > target:
                    e.write(e.entity(88)+62, target, "h")
            if command == "r" or "start" in fresh:
                if boss:
                    practice()
                else:
                    g.load(g.idx)
            elif command == "e" or "r1" in fresh:
                g.load(g.idx % 12 + 1)
            elif command == "q" or "l1" in fresh:
                g.load((g.idx - 2) % 12 + 1)
            pad = "+".join(
                sorted(
                    buttons
                    & {
                        "left",
                        "right",
                        "up",
                        "down",
                        "circle",
                        "square",
                        "cross",
                        "triangle",
                    }
                )
            )
            if boss and e.snapshot()["hp"] <= 0:
                practice()
            g.tick("" if demo else pad)
            audio.push(e.take_audio())
            w, h, fmt, pitch, buf = e.raw_frame()
            frame = gameview.frame_surface(frame, fmt, pitch, h)
            frame.get_buffer().write(buf)
            width, height = screen.get_size()
            f = min(width / w, max(height - 80, 1) / h)
            dw, dh = round(w * f), round(h * f)
            screen.fill("#0c0915")
            screen.blit(
                pg.transform.scale(frame.subsurface((0, 0, w, h)), (dw, dh)),
                ((width - dw) // 2, 37),
            )

            def label(t, x, y, face=small, col="#e6dfef", right=False):
                a = face.render(t, True, col)
                screen.blit(a, (x - a.get_width() if right else x, y))

            label(f"{g.idx:02}    {g.room['name']}", 14, 7, title, "#f1d195")
            if boss and g.idx == 12:
                hp = max(0, e.read(e.entity(88)+62, "h"))
                pose = g.combat.events[0].pose if g.combat.events else ""
                shield = pose in ("ward", "roar")
                second = g.combat.states[0].reborn
                maximum = gm.second_life(480) if second else 480
                tag = "IMUNE" if shield else "Rainha" if second else "Jardineira"
                text = "A rosa desperta..." if pose == "rebirth" else f"{tag}   {hp} / {maximum}"
                label(text, width // 2 - 72, 9, font, "#ffcf70" if shield else "#ffa7b5")
            elif g.encounter.text:
                label(g.encounter.text, width // 2, 10, font, "#ffc17d")
            label(
                g.last_hit if g.grace and g.harm else
                f"{e.snapshot()['hp']} HP    •    " + ("Combate" if g.harm else "Sem dano"),
                width - 14,
                10,
                font,
                "#ff8383" if g.grace and g.harm else "#9ce4c6",
                True,
            )
            label(
                "Afaste-se do botão. A Rainha dos Espinhos está prestes a despertar."
                if boss and g.idx == 12 and pose == "rebirth" else
                "Chuva de rosas   •   Saia das três marcas no chão. Volte após a última queda."
                if boss and g.idx == 12 and pose in ("rain_warn", "rain") else
                "Coroa de espinhos   •   Pare de andar ou toque o sino com ↑. O corpo ainda causa dano."
                if boss and g.idx == 12 and pose == "ward" else
                "Transformação   •   Afaste-se e espere o círculo dourado desaparecer."
                if boss and g.idx == 12 and pose == "roar" else
                "Mantenha distância do corpo. Salte os espinhos e agache-se no corte. Ataque quando ela se curvar."
                if boss and g.idx == 12 and hp else "Passagens     " + g.hint(),
                12,
                dh + 39,
                font,
                "#f1d195" if g.exits() else "#c3b8db",
            )
            label(
                "Z Pulo  •  X Ataque  •  G Coroa  •  F / R2 Fúria  •  V Renascer  •  H / L2 Dano  •  R / Start Reiniciar  •  Esc Sair"
                if boss else "Tab  Mapa     •     Z  Pulo     •     X  Ataque     •     H  Dano     •     Q E  Salas     •     R  Reiniciar",
                12,
                dh + 59,
                small,
                "#baafc9",
            )
            pg.display.flip()
            count += 1
            if demo and count == 96:
                pg.image.save(screen, "explorar.png")
                guia.show(
                    pg,
                    screen,
                    g,
                    rooms,
                    assets / "Jardim.png"
                    if (assets / "Jardim.png").exists()
                    else here.parents[1]
                    / "launcher/assets/nightmare/cinzas/Jardim.png",
                )
                pg.image.save(screen, "mapa-pausa.png")
                audio.close()
                return
            clock.wait()


if __name__ == "__main__":
    import sys

    play("--demo" in sys.argv, "--jardineira" in sys.argv)
