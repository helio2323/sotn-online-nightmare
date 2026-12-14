from jardim import *


def check():
    with emu.Emu(cue) as e:
        g = Garden(e)
        assert g.idx == 1 and not g.harm
        g.set_harm(True)  # Only the separate contact regression enables this.
        for i in range(4):
            g.load(0, CONTACT_X[i])
            for _ in range(25):
                g.tick()
            assert e.snapshot()["hp"] == 85
            for step in range(90):
                g.tick("right")
                if e.snapshot()["hp"] < 85:
                    break
            print("contato", data["names"][i], step, e.snapshot())
            assert e.snapshot()["hp"] == [76, 74, 71, 68][i]
            for _ in range(5):
                g.tick()
            e.screenshot(f"hit{i}.png")
            for _ in range(60):
                g.tick()
            assert e.snapshot()["hp"] == [76, 74, 71, 68][i]
        g.set_harm(False)
        g.load(0)
        for j in range(620):
            g.tick("right")
        print("right", e.snapshot())
        assert e.snapshot()["hp"] == 85 and e.snapshot()["world_x"] >= 749
        for j in range(610):
            g.tick("left")
        assert e.snapshot()["world_x"] <= 20 and e.snapshot()["stage"] == 12
        g.load(1)
        for _ in range(150):
            g.tick("right")
        assert g.idx == 2
        print("01 → 02", e.snapshot())
        g.load(1, 193)
        for _ in range(33):
            g.tick("cross")
        for _ in range(40):
            g.tick()
        print("pulo", e.snapshot())
        assert e.snapshot()["world_y"] == 135
        count = 0
        for r in rooms[1:]:
            g.load(r["id"])
            for _ in range(60):
                g.tick()
            assert e.read("g_Tilemap") == B
            e.screenshot("teste" + str(g.idx) + ".png")
            for side, off, to in r["doors"]:
                if not isinstance(to, int):
                    continue
                x = 22 if side == "l" else r["w"] * 256 - 22 if side == "r" else off
                y = (
                    off - 25
                    if side in "lr"
                    else (r["h"] * 256 - 57 if side == "d" else 101)
                )
                g.load(r["id"], x, y)
                g.lock = 0
                print(r["id"], side, to, g.exits(), e.snapshot()["world_y"])
                assert to in g.exits().values()
                g.tick(next(k for k, v in g.exits().items() if v == to))
                for _ in range(170):
                    if not g.lift:
                        break
                    g.tick()
                assert not g.lift
                assert g.idx == to and e.read("g_Tilemap") == B
                count += 1
        assert count == 22
        for i, r in enumerate(rooms[1:], 1):
            g.load(i)
            for j in range(145):
                g.tick("right+cross" if j % 65 < 35 else "right")
            assert e.read("g_Tilemap") == B
        print("OK", count)


if __name__ == "__main__":
    check()
