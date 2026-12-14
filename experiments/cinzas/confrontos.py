"""Native attacks, HP, lift, ritual and both boss phases on a disposable state."""
from jardim import Garden, emu, cue
from combat import stats


def check():
    assert [stats(3, n) for n in (1, 2, 3)] == [(480, 22), (1440, 33), (2880, 44)]
    with emu.Emu(cue) as e:
        g = Garden(e)
        for i, x, y in ((4, 384, 199), (6, 256, 151), (11, 280, 327)):
            g.load(i, x, y)
            for _ in range(22):
                g.tick()
            g.tick("up")
        assert g.flags == 7
        g.load(2, 128, 199)
        for j in range(102):
            g.tick("up" if j == 19 else "")
            if j == 50:
                assert 64 < e.snapshot()["world_y"] < 180
                assert e.read(e.entity(0)+44, "H") == 0
                e.screenshot("elevador.png")
        assert g.idx == 3
        for i, x, y, slot in ((1, 146, 135, 88), (3, 120, 199, 88), (2, 429, 87, 92), (12, 438, 199, 88)):
            g.load(i, x, y)
            hp = e.read(e.entity(slot)+62, "h")
            for t in range(250):
                g.tick("right" if t < 12 else "square" if t%20 == 13 else "")
            assert e.snapshot()["hp"] == 85
            assert e.read(e.entity(slot)+62, "h") < hp, i
        for i, x, y in ((1, 66, 199), (3, 125, 199), (2, 406, 87), (12, 429, 199)):
            g.load(i, x, y)
            g.set_harm(True)
            for t in range(170):
                g.tick("right" if i == 12 and t < 6 else "")
                if e.snapshot()["hp"] < 85:
                    print("ataque", i, t, e.snapshot()["hp"])
                    break
            else:
                raise AssertionError(("missing attack", i))
        g.set_harm(False)
        g.load(12, 576, 199)
        for _ in range(20):
            g.tick()
        g.tick("up")
        assert g.combat.events[0].pose == "distracted"
        e.write(e.entity(88)+62, 230, "h")
        g.tick()
        assert g.combat.events[0].pose == "roar"
        e.write(e.entity(88)+62, 0, "h")
        g.tick()
        assert g.flags == 15
        print("OK • 3 árvores, 4 encontros, sino, segunda fase, elevador")


if __name__ == "__main__":
    check()
