from jardim import emu, Garden, cue

with emu.Emu(cue) as e:
    g = Garden(e)
    for test, x, y in [
        ("far", 66, 199),
        ("near", 146, 135),
        ("cut", 153, 135),
        ("evade", 66, 199),
    ]:
        g.load(1, x, y)
        f = g.encounter.flowers[0]
        seen = set()
        phases = []
        for t in range(155):
            key = (
                "right+square"
                if test == "cut" and t == 39
                else "left"
                if test == "evade" and 48 < t < 80
                else ""
            )
            g.tick(key)
            assert e.snapshot()["hp"] == 85
            if not phases or phases[-1] != f.phase:
                phases.append(f.phase)
            if g.encounter.text:
                seen.add(g.encounter.text)
            if t in (12, 48, 66, 90, 107):
                e.screenshot(f"{test}{t}.png")
        print(test, phases, seen)
        assert {
            "far": "Semente • toque",
            "near": "Mordida • toque",
            "cut": "Lírio atordoado",
            "evade": "Semente desviada",
        }[test] in seen
        if test == "cut":
            assert "Mordida • toque" not in seen
