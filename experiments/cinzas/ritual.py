"""Three persistent hearths, an optional retreat and a bell to distract the boss."""
if __package__:
    from .garden_moves import Rect
else:
    from garden_moves import Rect

TREES = {4: (384, 224, 1), 6: (256, 176, 2), 11: (280, 352, 4)}
INVERTED = {4: (384, 224, 1), 6: (256, 352, 2), 11: (150, 352, 4)}
ALL, WON = 7, 8


def interaction(idx, x, feet, inverted=False):
    if idx in TREES:
        tx, ty, bit = (INVERTED if inverted else TREES)[idx]
        if abs(x-tx) <= 32 and abs(feet-ty) < 28:
            return bit
    if idx == 12 and abs(feet-224) < 35:
        return next((bell for bell in (192, 576) if abs(x-bell) <= 34), 0)
    return 0


def light(idx, flags, inverted=False):
    if idx in TREES:
        x, y, bit = (INVERTED if inverted else TREES)[idx]
        if flags & bit:
            return Rect(x-32, y-96, 64, 96)
    if idx == 12 and flags & ALL == ALL:
        return Rect(344, 88, 80, 136)


def decorate(scene, idx, flags, inverted=False):
    active = light(idx, flags, inverted)
    if idx in TREES:
        x, y, bit = (INVERTED if inverted else TREES)[idx]
        x, y = x-scene.x, y-scene.y
        scene.quad(x-6, y-41, 148 if active else 99, 116 if active else 101,
                   11, 11, light=125+scene.t%40)
        if active:
            for off in (-24, 0, 24):
                scene.sparks(x+off, y-38-(off == 0)*18, True)
    elif idx == 12:
        for x in (192, 576):
            scene.quad(x-scene.x-6, 91-scene.y, 99, 101, 11, 11, light=165)
        if active:
            for x in (354, 381, 410):
                scene.sparks(x-scene.x, 194-scene.y, True)
    elif idx == 5:
        scene.sparks(128-scene.x, 150-scene.y, True)


def exit_right(idx, inverted):
    """Room 09 connects to the lab on the far side of the gallery."""
    return (idx == 9) != inverted


def navigation(scene, room, flags):
    """A pair of glints points into a passage. Amber marks the castle."""
    w, h = room['w']*256, room['h']*256
    def mark(x, y, side, gold=False):
        dx, dy = {'l': (-1,0), 'r': (1,0), 'u': (0,-1), 'd': (0,1)}[side]
        pulse = abs((scene.t//5)%8-4)
        x, y = x-scene.x+dx*pulse, y-scene.y+dy*pulse
        if not (-8 <= x <= 264 and 0 < y < 240):
            return
        for i in range(-2,3):
            s = 7 if not i else 5
            scene.quad(x-abs(i)*dx*3+dy*i*3-s//2, y-abs(i)*dy*3+dx*i*3-s//2,
                       99 if gold else 148, 101 if gold else 116, 11, 11,
                       width=s, height=s, light=145+pulse*12)
    for side, offset, target in room['doors']:
        if target == 'Laboratório' and room.get('intro'):
            continue
        if isinstance(target, str) and "origin" in room:
            right = exit_right(room["id"], bool(room.get("inverted")))
            mark(w-12 if right else 12, 177, "r" if right else "l", True)
            continue
        if side in 'lr':
            x = 12 if side == 'l' else w-12
            if target == 12 and (flags & ALL != ALL or room.get("needs_key")):
                for i in range(3):
                    scene.quad(x-5-scene.x,offset-70+15*i-scene.y,99,101,11,11,
                               light=210 if flags & (1<<i) else 58)
                continue
            mark(x, offset-47, side)
        else:
            mark(offset, 73 if side == 'u' else h-44, side, isinstance(target, str))
    if room['id'] == 11 or (room['id'] == 12 and flags & WON):
        for gate in room['links']:
            mark(gate['x'], gate['y']-60, 'u', True)
