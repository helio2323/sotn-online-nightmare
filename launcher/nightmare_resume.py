"""Recover playable moments as portable joint saves, without loading an old core into a live game."""
import logging
import struct
import zlib
from pathlib import Path

from link import jointsave
from link.mailbox import (BUILD_ULTIMATE, BUSY, CMD_SAVE_NOW, CUTSCENE, DEAD,
                          FLIP_LOADING, IN_PLAY, SAVE_DATA_SIZE)

log = logging.getLogger("launcher")


def check_save(path):
    # Reject broken / future files before resume(), including in optimized builds.
    with Path(path).open("rb") as f:
        header = f.read(16)
        if len(header) != 16:
            raise ValueError("Save incompleto")
        magic, version, n = struct.unpack("<8sII", header)
        if magic != jointsave.MAGIC or version not in (jointsave.VERSION, jointsave.VERSION_IDS):
            raise ValueError("Formato de save desconhecido")
        slot = SAVE_DATA_SIZE + (jointsave.PID_SIZE if version == jointsave.VERSION_IDS else 0)
        if n < 1 or f.seek(0, 2) != 16 + n * slot:
            raise ValueError("Tamanho de save inválido")


def equivalent(settings, info):
    """An installed disc id is local. Only follow the same recipe across installs."""
    import library
    title = info.get("mod")
    if not title:
        return None
    for disc in library.discs(settings):
        description = library.describe(disc)
        if title == description or (library.is_ultimate(disc) and title == description.replace("Ultimate v", "Ultimate ")):
            return disc["id"]
    return None


def extract(game, state, ultimate):
    # This worker has disposable cards, no peer, and no path to the player's save.
    if len(state) < 8 or state.startswith((b"ZPRE", b"ZSTD")):
        raise ValueError("Estado incompleto ou compactação incompatível")
    game.load_state(state)
    if not game.mailbox("ready") or bool(game.mailbox("build") & BUILD_ULTIMATE) != ultimate:
        raise ValueError("Estado de outra versão do disco")
    p = game.mailbox("self_presence")
    if (game.read("g_GameState") != 2 or game.read("g_GameEngineStep") != 1 or
            not p.flags & IN_PLAY or p.flags & (BUSY | DEAD | CUTSCENE) or
            p.flip_x & FLIP_LOADING or p.stage == 0x1F or not p.room_frames):
        return None
    # A custom wing uses a synthetic tilemap. A disc save can only load a native room.
    from nightmare_garden import B
    if game.read("g_Tilemap") == B:
        return None
    seq = game.mailbox("save_seq")
    game.mailbox("command", CMD_SAVE_NOW, p.stage, 0, p.room_left, p.room_top)
    for _ in range(60):
        game.step(10)
        if game.mailbox("save_seq") != seq:
            blob = game.mailbox("save_out")
            if len(blob) != SAVE_DATA_SIZE or jointsave.save_room(blob) != (p.stage, p.room_left, p.room_top):
                raise ValueError("Local do save inconsistente")
            x, y = (p.ground_x, p.ground_y) if p.ground_y > 0 else (p.x, p.y)
            return blob, (p.stage, p.room_id, x, y)
    raise ValueError("O jogo não conseguiu gerar o save")


def recover(disc, pairs, ultimate, progress, in_process=False):
    """Newest playable state first. Skip the title, game over and partial states."""
    from archive import load_pair, zstd
    from session import OnlineSession
    errors = (OSError, ValueError, RuntimeError, struct.error, zlib.error)
    if zstd:
        errors += (zstd.ZstdError,)
    failed = False
    with OnlineSession(disc, bind_host="127.0.0.1", in_process=in_process) as session:
        session.local.unlink()
        for i, (label, a, b) in enumerate(pairs):
            progress(i, len(pairs))
            try:
                first, second = load_pair(a, b)
                one = extract(session.local, first, ultimate)
                if not one:
                    continue
                blob, start = one
                slots = [blob]
                if second is not None:
                    other = extract(session.local, second, ultimate)
                    if not other:
                        continue
                    slots.append(other[0])
                log.info("Nightmare: retomada pelo histórico %s (%d jogador(es))", label, len(slots))
                return slots, start
            except errors as exc:
                failed = True
                log.warning("Nightmare: ignorando estado %s: %s", label, exc)
    if failed:
        raise ValueError("Nenhum estado compatível encontrado")
    return None
