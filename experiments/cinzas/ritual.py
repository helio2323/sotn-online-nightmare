"""Three persistent hearths, an optional retreat and a bell to distract the boss."""
if __package__:
    from .garden_moves import Rect
else:
    from garden_moves import Rect

TREES = {4: (384, 224, 1), 6: (256, 176, 2), 11: (280, 352, 4)}
ALL, WON = 7, 8


def interaction(idx, x, feet):
    if idx in TREES:
        tx, ty, bit = TREES[idx]
        if abs(x-tx) <= 32 and abs(feet-ty) < 28:
            return bit
    if idx == 12 and abs(feet-224) < 35:
        return next((bell for bell in (192, 576) if abs(x-bell) <= 34), 0)
    return 0


def light(idx, flags):
    if idx in TREES:
        x, y, bit = TREES[idx]
        if flags & bit:
            return Rect(x-32, y-96, 64, 96)
    if idx == 12 and flags & ALL == ALL:
        return Rect(344, 88, 80, 136)


def decorate(scene, idx, flags):
    active = light(idx, flags)
    if idx in TREES:
        x, y, bit = TREES[idx]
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
