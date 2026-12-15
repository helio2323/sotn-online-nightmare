"""Gera um bestiário local sem emulador. Execute com python3 -m experiments.cinzas.bestiario DESTINO.html."""

import base64
import json
import struct
import sys
import zlib
from functools import cache
from pathlib import Path

from . import catalogue, flor, jardineira, garden_moves as garden, wing_combat as wing
from .scene import Scene, ensemble

# Uma ocorrência por criatura, na ordem de catalogue.NAMES. Usamos salas de um andar.
ROOMS = ((10, 10, 4, 12), (14, 14, 13, 20), (24, 24, 21, 28),
         (30, 30, 29, 36), (40, 40, 37, 44))
POSES = dict(
    hover="Voo", aim="Mira", dive="Mergulho", settled="Pouso", rise="Subida",
    lured="Atração", stunned="Atordoamento", patrol="Patrulha", heat="Aquecimento",
    beam="Feixe", cool="Resfriamento", alert="Alerta", stagger="Desequilíbrio",
    listen="Escuta", stalk="Perseguição", sweep_warn="Aviso da varredura",
    sweep="Varredura", erupt_warn="Aviso do pilar", erupt="Pilar",
    glide_warn="Recuo do cajado", glide="Corte de seda", rose_warn="Botão de rosa", rose="Rosa de luto",
    recover="Recuperação", distracted="Distração", rebirth="Ressurreição", rain_warn="Presságio", rain="Chuva de rosas",
    ward="Coroa de espinhos", roar="Rugido", dead="Derrota",
)
# Categorias da linha do tempo
REST, WARN, HIT, AFTER, REACT = range(5)


def png(pixels, size):
    """RGBA sem filtros. Dispensa dependências de imagem e preserva o índice transparente."""
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload)))

    w, h = size
    stride = w * 4
    assert len(pixels) == stride * h
    rows = b"".join(b"\0" + pixels[y:y+stride] for y in range(0, len(pixels), stride))
    raw = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(raw).decode()


@cache
def sheet(index):
    if index == -1:
        return jardineira.bank()[:jardineira.FX_END]
    if index >= 100:
        offset = jardineira.FX_END + (index-100)*jardineira.STRIDE
        return jardineira.bank()[-32:] + jardineira.bank()[offset:offset+jardineira.STRIDE]
    return catalogue.sheet(index)


def sprite(bank, pal, u, v, w, h):
    if bank <= -2:
        clut, body = ensemble()[divmod(-bank-2, 8)]
        pairs = catalogue.palette(clut, 0, True)
        return png(b"".join(pairs[c] for c in body), (w, h))
    raw = sheet(bank)
    start = 128 if bank == 1 else 32
    colors = catalogue.palette(raw, pal * 32, True)
    assert 0 <= u <= 256-w and 0 <= v <= 224-h
    rows = []
    stride = jardineira.WIDTH//2 if bank >= 100 else 128
    for y in range(v, v+h):
        pos = start + y*stride + u//2
        row = b"".join(colors[b] for b in raw[pos:pos+(w+1+u%2)//2])
        rows.append(row[4*(u%2):4*(u%2+w)])
    pixels = b"".join(rows)
    assert any(pixels[3::4]), (bank, pal, u, v)
    return png(pixels, (w, h))


class Recorder(Scene):
    """Guarda os quads antes do recorte da câmera, em coordenadas da sala."""
    def __init__(self, bank):
        super().__init__(0, 0, 0)
        self.bank = bank
        self.images = {}
        self.draw = []

    def quad(self, x, y, u, v, w, h, pal=3, flip=False, light=128, width=None,
             height=None, z=164, page=13, upside=False):
        bank = self.bank if page == 12 else 1
        if page == 12 and self.costume is not None:
            bank = 100+self.costume if pal == 2 else -1
            if bank < 0:
                v -= jardineira.HEIGHT
            pal = 0
        if page == 13 and v == 0 and self.figures and pal in range(3):
            index, key = list(self.figures)[pal]
            bank, u, pal = -2-index*8-key, 0, 0
            self.figures.clear()
        key = bank, max(0, pal), u, v, w, h
        index = self.images.setdefault(key, len(self.images))
        body = (page == 12 and ((v < 168 or u < 128) if not bank else u < 212)
                or page == 13 and pal != 3) and not upside
        if bank == -1 or bank >= 100:
            body = bank >= 100
        self.draw.append([index, int(x), int(y), width or w, height or h, light,
                          int(flip) + 2*int(upside), int(body)])

    def frame(self, category, pose, target, body, vulnerable=True, warning=None, strike=None):
        assert self.draw and len(self.draw) <= 60
        f = [category, pose, target, body, vulnerable, warning, strike, self.draw]
        self.draw = []
        return f

    def gallery(self):
        images, unique = [], {}
        for key in self.images:
            url = sprite(*key)
            images.append(dict(src=url, original=unique.setdefault(url, len(images))))
        return images


class LilyScreen:
    """Adaptador mínimo de Lily.update. Lê as primitivas reais emitidas por flor.put."""
    def __init__(self, rec, ox):
        self.rec, self.ox = rec, ox

    def entity(self, slot):
        return slot

    def read(self, slot, fmt, offset):
        return 0

    def read_bytes(self, slot, count, offset):
        return (8, 16)

    def write_bytes(self, name, data, offset):
        light, x, y, u, v = struct.unpack_from("<B3xhhBB", data, 4)
        if y == -96:
            return
        self.rec.quad(x+self.ox, y, u//64*64, v-24, 64, 56, pal=0,
                      flip=bool(u%64), light=light, page=12)


def sequence(name, description, frames, kind="attack"):
    assert frames
    if kind == "attack":
        assert {WARN, HIT} <= {f[0] for f in frames}, name
    return dict(name=name, note=description, frames=frames, kind=kind)


def lily(rec, home):
    _, x, y = home
    screen = LilyScreen(rec, x-164)
    # Numeração da galeria segue a ordem de leitura da folha do Lírio.
    for i in range(16):
        rec.images[(0, 0, (i%4)*64, (i//4)*56, 64, 56)] = i
    clips = []
    for title, note, distance, ticks, kind in (
        ("Semente", "A flor fixa a posição do alvo ao abrir o cálice. A semente segue um arco até o contato.", 118, 135, "attack"),
        ("Mordida", "A até 56 px na horizontal e quase na mesma altura, a flor morde à frente da raiz.", 40, 103, "attack"),
        ("Repouso", "A raiz fica fixa. O cálice alterna três desenhos e passa duas vezes pela pose intermediária.", 160, 88, "move"),
        ("Atordoamento", "Um golpe de referência interrompe a preparação da mordida. O brilho alterna durante a reação.", 40, 123, "react"),
    ):
        plant = flor.Lily(x, y, 832)
        frames = []
        for t in range(ticks):
            tx, ty = x-distance, y-18
            hits = [(164, ty, 8, 8)] if kind == "react" and t == 50 else []
            plant.update(screen, dict(world_x=tx, world_y=ty, x=tx-screen.ox, y=ty), hits)
            if plant.strike:
                cat, pose = HIT, "Semente em voo" if plant.picture[2] else "Mordida"
            elif plant.phase == "stun":
                cat, pose = REACT, "Atordoamento"
            elif plant.phase == "rest":
                cat, pose = REST, "Repouso"
            elif plant.phase == "recover" or (plant.phase == "bite" and plant.ticks > 37):
                cat, pose = AFTER, "Recuperação"
            else:
                cat, pose = WARN, "Preparação"
            frames.append(rec.frame(cat, pose, (tx, ty) if kind != "move" else None,
                                    (x-13, y-31, 26, 31), strike=plant.strike))
        clips.append(sequence(title, note, frames, kind))
    return clips


def garden_clips(rec, atlas, home, hp, phase):
    k, x, y = home
    room = garden.Room.from_atlas(atlas)
    clips = []
    sign = 1 if k == 3 and x < 384 else -1

    def demo(action, name, note, ticks, kind="attack"):
        state = garden.spawn(*home)
        queen = phase == 2 and action != "rebirth"
        if queen:
            state.reborn, state.phase = 1, 1
        frames = []
        for t in range(ticks):
            vx = 0
            if k == 3 and t == (61 if phase == 1 else 0):
                state.turn = {"glide": 1, "rose": 3, "sweep": 2, "pillar": 2}.get(action, 0)
            feet = room.floor
            distance = 76 if k == 1 else 90
            if k == 3:
                distance = 48 if action == "sweep" else 134
                if action in ("sweep", "pillar", "glide", "rose") and t in ((61, 62, 84) if phase == 1 else (0, 1)):
                    vx = 2
                if action == "walk":
                    distance = 280
                    vx = 3 if t == (61 if phase == 1 else 0) else 0
            tx = x + sign*distance
            # Alvo fora do alcance para os ciclos de locomoção.
            silent = action in ("idle", "bell", "light", "death")
            if silent:
                tx = x - 200
            maximum = garden.second_life(hp) if queen or state.reborn else hp
            health = hp//2 if phase == 1 else maximum
            if action == "ward" and t >= (72 if phase else 12):
                health = maximum//4 if phase else 3*hp//4
                vx = int(t in (108, 109)) if phase else 0
            if action == "interrupt" and t >= 20:
                health -= 1
            if action == "death" and t >= 10:
                health = 0
            if k == 3 and action == "rebirth" and t >= 12:
                health = 0 if t < 12+garden.REBIRTH_TICKS else garden.second_life(hp)
                distance = 100
                tx = x + sign*distance
            light = None
            if action == "light" and t >= (72 if phase else 12):
                light = garden.Rect(x-72, y+18, 30, 36) if k == 1 else garden.Rect(x-20, y-64, 40, 64)
            bell = (576 if sign < 0 else 192) if k == 3 else x+64
            inp = garden.TickInput((garden.PlayerInput(tx, feet, vx, 0, 100, 100),),
                                   health, maximum, light, bell if action == "bell" and t == (72 if phase else 12) else None)
            state, out = garden.step(state, room, inp)
            rec.t = state.clock
            rec.actor(state, out)
            cat = WARN if out.warning else HIT if out.hitbox else REST
            if out.pose in ("recover", "settled", "rise", "cool"):
                cat = AFTER
            elif out.pose in ("rebirth", "ward", "roar", "lured", "stunned", "distracted", "alert", "stagger", "dead"):
                cat = REACT
            frames.append(rec.frame(cat, POSES[out.pose], None if silent or action == "walk" else (tx, feet-18),
                                    out.body, out.vulnerable, out.warning, out.hitbox))
        clips.append(sequence(name, note, frames, kind))

    if k == 1:
        demo("dive", "Mergulho", "A mira acompanha o alvo por 24 ciclos. Depois da descida, a mariposa pousa por 40 ciclos e volta a subir.", 208)
        demo("idle", "Voo", "Oscila na vertical e se aproxima do alvo distante dentro do espaço livre.", 112, "move")
        demo("light", "Atração pela luz", "Uma zona de luz simulada desvia a mariposa por 90 ciclos.", 114, "react")
        demo("interrupt", "Queda", "Perder HP durante a mira interrompe o mergulho e provoca uma queda.", 97, "react")
    elif k == 2:
        demo("beam", "Feixe de luz", "A lanterna aquece por 48 ciclos e emite uma faixa baixa de luz por 16 ciclos.", 119)
        demo("idle", "Patrulha", "O Vigia percorre a plataforma e vira ao atingir o limite da ronda.", 220, "move")
        demo("bell", "Alerta do sino", "O toque do sino muda a orientação do Vigia e suspende a patrulha.", 107, "react")
        demo("interrupt", "Desequilíbrio", "Ao perder HP no aquecimento, o Vigia cancela o feixe e fica vulnerável.", 96, "react")
    else:
        if phase == 2:
            demo("rebirth", "Chuva de rosas", "A Rainha renasce com uma segunda barra. Saia das três marcas antes da chuva de rosas.", 285)
        demo("sweep", "Varredura" if not phase else "Varredura e pilar",
             "Ao ouvir um passo próximo, a Jardineira espalha raízes à frente." if not phase else
             "A varredura emenda um pilar antes da recuperação.", 210 if phase else 111)
        demo("pillar", "Pilar de raízes", "Um passo distante fixa a posição da coluna. As raízes sobem 80 px no ponto marcado.", 180 if phase else 119)
        demo("glide", "Corte de seda", "Ela recolhe o cajado e dispara na direção dos espinhos. Agache-se e ataque na freada.", 209 if phase else 142)
        demo("rose", "Rosa de luto", "A flor sai rente ao chão. Salte sobre ela." if not phase else
             "Salte na ida. Quando a rosa subir e voltar, agache-se para deixá-la passar.", 270 if phase else 171)
        if phase != 2:
            demo("rebirth", "Ressurreição", "Ao zerar a primeira barra, a rosa se fecha. A luta continua na forma de Rainha dos Espinhos.", 137, "react")
        demo("ward", "Coroa de espinhos",
             "A 25% de vida o último passo chama raízes. Afaste-se da marca." if phase else
             "A 75% de vida a coroa bloqueia golpes. Fique imóvel para ganhar uma abertura ou toque o sino.",
             216 if phase else 132, "react")
        demo("walk", "Perseguição", "O som de uma corrida distante faz a chefe seguir a última posição ouvida.", 144 if phase else 138, "move")
        demo("idle", "Escuta", "Sem passos audíveis, a chefe permanece no lugar.", 115 if phase else 60, "move")
        demo("bell", "Distração pelo sino", "O sino desvia a Jardineira. Ela se vira para o som e deixa a guarda aberta.", 145 if phase else 125, "react")
        demo("light", "Luz do vitral", "A entrada de luz simula o contato com o vitral e deixa a chefe atordoada.", 137 if phase else 106, "react")
    if k == 3 and phase != 2:
        return clips
    demo("death", "Derrota", "A Rainha se desfaz em pétalas e libera a passagem." if k == 3 else
         "Ao zerar o HP, o corpo desaparece e restam partículas.", 60, "react")
    return clips

BOSSES = (
    ("Mancha de tinta", "A tinta se espalha pelo piso em torno da posição marcada, até atingir 148 px de largura."),
    ("Investida", "A proa avança na direção marcada. A área de contato acompanha o barco durante a travessia."),
    ("Dupla badalada", "Dois pulsos atingem a mesma faixa. O aviso reaparece durante o intervalo entre eles."),
    ("Coluna do eclipse", "Uma coluna de 50 × 188 px cai sobre a marca. A figura invertida no teto é um reflexo sem colisão."),
)


SECOND_FORMS = (
    ("Devorador de Telas", "Foices de tinta", "Abaixe-se na ida e pule a lâmina que volta rente ao piso."),
    ("Leviatã Afogado", "Três ressacas", "Saia da marca. As duas colunas seguintes brotam nas laterais, a 68 px do centro."),
    ("Colosso de Bronze", "Tremor de bronze", "Quando o punho cair, salte a onda rasteira e ataque durante a recuperação."),
    ("Serafim do Eclipse", "Cruz do eclipse", "Saia da coluna e abaixe-se quando a luz cruzar a sala na horizontal."),
)


def wing_clips(rec, atlas, index, phase):
    zone = atlas["zone"]
    reverse = bool(atlas.get("inverted"))
    home = atlas["enemies"][index]
    k, x, y = home
    width = atlas["w"]*256
    direction = 1 if reverse else -1
    # O alvo fica adiante da ronda, também no trecho curto junto à rampa da Aldeia.
    patrol_distance = 16 if reverse else (20 if zone == 2 else 84)
    distance = {1: 96, 2: patrol_distance, 3: 163, 4: 122}[k]
    target = (x + distance*direction, 224)
    actor = wing.Fighter(*home, timer=7*index, reborn=bool(k == 3 and phase))
    move, motion, title, note = {
        1: ("Voo", "Oscila em dois eixos até fixar um ponto de pouso.",
            "Mergulho", "Marca a posição do alvo, mergulha e sobe de volta. O contato acompanha o corpo durante o retorno."),
        2: ("Patrulha", "Anda dentro da faixa segura do piso e para para golpear. O manto acompanha o passo e o recuo.",
            "Golpe frontal", f"Interrompe a patrulha e atinge uma faixa de {(78, 97, 70, 106)[zone]} px à frente."),
        3: ("Aproximação", "Avança até ficar a 104 px do alvo e aguarda o ataque.", *BOSSES[zone]),
        4: ("Flutuação", "Flutua na vertical sem mudar de posição horizontal.",
            "Disparo em arco", "O projétil viaja até a posição registrada no início do aviso. A trajetória não acompanha desvios."),
    }[k]
    if actor.reborn:
        _, title, note = SECOND_FORMS[zone]
        motion = "Avança até fixar o alvo. Durante o golpe, a marca não segue o jogador."
    # Mesmos passos de Ensemble.update, com uma única referência e sem dano.
    frames = []
    for t in range(1, 300):
        actor.step(zone, width, home, t, [target], phase, reverse,
                   patrol=wing.patrol_limits(atlas, home))
        rec.t = t
        actor.paint(rec, zone)
        body = actor.body()
        rect = actor.rect if actor.rect.w else None
        warning = rect if actor.pose == wing.WARNING else None
        strike = rect if actor.pose == wing.STRIKE else None
        category, pose = REST, move
        if warning:
            category, pose = WARN, "Preparação"
        elif strike:
            category, pose = HIT, title
        elif actor.pose == wing.STRIKE or actor.timer == 0:
            category, pose = AFTER, "Fim do golpe"
        frames.append(rec.frame(category, pose, (target[0], target[1]-18), body, True, warning, strike))
        if actor.timer == 0:
            break
    else:
        raise ValueError((atlas["name"], k))
    end = next(i for i, f in enumerate(frames) if f[0] == WARN)
    clips = [sequence(title, note, frames), sequence(move, motion, frames[:end], "move")]
    if k == 3 and not phase:
        actor.fall()
        transition = []
        for tick in range(wing.REBIRTH_TICKS):
            rec.t = tick
            actor.paint(rec, zone)
            transition.append(rec.frame(REACT, "Ressurreição", target, actor.body(), False))
            actor.step(zone, width, home, tick, [target], False, reverse)
        clips.append(sequence("Ressurreição",
            f"Quando a primeira barra acaba, surge {SECOND_FORMS[zone][0]} com dois terços do HP inicial.",
            transition, "react"))
    return clips


def build():
    people, rooms = [], {}
    for area, names in enumerate(catalogue.NAMES):
        for n, (k, name) in enumerate(zip(catalogue.KINDS[bool(area)], names)):
            rec = Recorder(area+1 if area else int(k > 0))
            sides = []
            for reverse in (False, True):
                room_id = 2 if reverse and not k else ROOMS[area][n]
                atlas = catalogue.layout(room_id, reverse)
                key = str(room_id+100*reverse)
                if key not in rooms:
                    rooms[key] = dict(number=room_id, name=atlas["name"],
                                      src=png(*catalogue.background(atlas)))
                index = next(j for j, enemy in enumerate(atlas["enemies"]) if enemy[0] == k)
                home = atlas["enemies"][index]
                stats = [catalogue.stats(area, k, count, reverse) for count in (1, 2, 3)]
                phases = []
                for phase in range(3 if area == 0 and k == 3 else 2 if k == 3 or area else 1):
                    if area:
                        clips = wing_clips(rec, atlas, index, phase)
                    elif k:
                        clips = garden_clips(rec, atlas, home, stats[0][0], phase)
                    else:
                        clips = lily(rec, home)
                    phases.append(clips)
                sides.append(dict(room=key, stats=stats, phases=phases))
            images = rec.gallery()
            roles = [set() for _ in images]
            for side in sides:
                for clips in side["phases"]:
                    for clip in clips:
                        for cat, pose, _, _, _, _, _, commands in clip["frames"]:
                            for idx, *_, body in commands:
                                role = cat if body else 5
                                # O projétil ainda está ativo quando o Lírio já voltou ao repouso.
                                if not k and pose == "Semente em voo" and idx in (0, 10):
                                    role = REST if idx == 0 else AFTER
                                roles[idx].add(role)
            for image, used in zip(images, roles):
                image["roles"] = sorted(used)
            assert all(roles)
            people.append(dict(name=name, form=SECOND_FORMS[area-1][0] if area and k == 3 else None, area=area, boss=k==3, sides=sides, images=images))
    assert len(people) == 20 and sum(p["boss"] for p in people) == 5
    return dict(areas=[a[0] for a in catalogue.AREAS], people=people, rooms=rooms)


def main(path):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    assert template.count("/*BESTIARIO*/null") == 1
    payload = json.dumps(build(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    path.write_text(template.replace("/*BESTIARIO*/null", payload), encoding="utf-8")
    print(f"{path} · {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
