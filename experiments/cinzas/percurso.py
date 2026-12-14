"""One playthrough. Only controller inputs, no shortcuts, no direct room loads."""

from jardim import emu, Garden, cue


def walk():
    with emu.Emu(cue) as e:
        g = Garden(e)
        route = [
            1,
            2,
            3,
            4,
            5,
            4,
            6,
            12,
            6,
            7,
            8,
            9,
            10,
            11,
            10,
            9,
            8,
            7,
            6,
            4,
            3,
            2,
            1,
        ]
        assert g.idx == route[0] and not g.harm
        for dest in route[1:]:
            orig = g.idx
            side, off, _ = next(d for d in g.room["doors"] if d[2] == dest)
            for i in range(610):
                s = e.snapshot()
                x = s["world_x"]
                doors = g.exits()
                if dest in doors.values():
                    key = next(k for k, v in doors.items() if v == dest)
                elif side in ["u", "d"]:
                    key = "right" if x < off else "left"
                else:
                    key = "right" if side == "r" else "left"
                g.tick(key)
                assert e.snapshot()["hp"] == 85
                if g.idx != orig:
                    break
            print(orig, key, g.idx, i, e.snapshot()["world_x"], flush=True)
            assert g.idx == dest, (dest, s)
        print("OK 12 salas, 22 travessias sem atalhos")


if __name__ == "__main__":
    walk()
