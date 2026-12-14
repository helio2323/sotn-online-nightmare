"""Traverse all routes in one session using only gameplay inputs."""

from jardim import Garden, emu, cue


def check():
    with emu.Emu(cue) as e:
        g = Garden(e)
        route = [g.idx]

        def pos():
            s = e.snapshot()
            return s["world_x"], s["world_y"] + 25

        def press(key, n=1):
            for _ in range(n):
                g.tick(key)
                assert e.snapshot()["hp"] == 85

        def walk(x):
            i = g.idx
            for n in range(700):
                px, py = pos()
                if abs(px - x) <= 2:
                    break
                press("right" if px < x else "left")
                assert g.idx == i, (i, g.idx, x, pos())
            else:
                raise AssertionError((i, x, pos()))

        def through(key, to):
            i = g.idx
            for n in range(720):
                press(key)
                if g.idx != i and not g.lift:
                    break
            assert g.idx == to, (i, to, key, pos(), g.exits())
            route.append(g.idx)
            press("", 40)
            print(i, "->", to, pos(), flush=True)

        def jump(d, n=35):
            press(d + "+cross", n)
            press("", 42)

        def report(name):
            print(name, pos(), g.exits(), flush=True)
            e.screenshot(name + ".png")

        press("", 32)
        through("right", 2)
        walk(128)
        through("up", 3)
        through("up", 4)
        walk(128)
        through("down", 5)
        through("up", 4)
        through("left", 6)
        walk(54)
        report("escada")
        jump("right")
        report("varanda")
        assert pos()[1] == 176
        through("right", 12)
        walk(720)
        through("up", 2)
        press("", 28)
        through("up", 12)
        through("left", 6)
        jump("left")
        walk(128)
        through("up", 7)
        through("right", 8)
        walk(69)
        jump("right")
        report("vidro1")
        walk(187)
        jump("right")
        report("vidro2")
        assert pos()[1] == 112
        through("right", 9)
        walk(384)
        through("down", 10)
        walk(384)
        through("down", 11)
        walk(63)
        through("up", 4)
        press("", 30)
        through("up", 11)
        walk(426)
        through("up", 10)
        walk(128)
        through("up", 9)
        through("left", 8)
        through("left", 7)
        walk(120)
        through("down", 6)
        through("right", 4)
        walk(640)
        through("down", 3)
        through("down", 2)
        through("left", 1)
        edges = set(zip(route, route[1:]))
        print("OK", len(g.visited), len(edges), g.opened)
        assert len(edges) == 26 and len(g.visited) == 12


if __name__ == "__main__":
    check()
