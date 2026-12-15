# Ash Garden fixture

This manual fixture requires an existing Ultimate Co-op installation with the 8 MB SwanStation core, the Ultimate 1.5 co-op disc and nz0.state in its local test state directory. Set JARDIM_GAME_DIR to the installation root (the directory containing app, data and env.sh). Source env.sh from that directory, then run jardim.py with the resulting Python environment. Use a writable output directory for validar.py. No fixture, disc, character or BIOS data is included.

| Path | Purpose |
|---|---|
| jardim.py | Boots a temporary solo session, installs the current tile layer, assigns native contact boxes and runs the room controls. |
| percurso.py | Walks all 26 directed passages with directional inputs and jumps, starting in room 01. Checks HP on every frame. |
| validar.py | Tests HP, clean traversal, jumping and the 22 directed transitions in the emulator. Emits screenshots in the working directory. |
| atlas.json | Room geometry, collision runs, actor foot positions and exits. Room 0 isolates all four contact tests. |
| tiles/ | Original graphics for each scene. In row order, one CLUT index per tile, then a 256 × 16 BGR555 palette bank, then four horizontal 4bpp pages. |
| LEIA-ME.md | Local player controls and limitations in Portuguese. |
| flor.py | Animated plant encounter, native graphics and hit feedback. |
| guia.py | Pause map, player marker and travel links. |
| moves.py | Checks both attacks, evasion and interrupt on a clean game. |
| DESIGN.md | Movement measurements, design decisions, sources and playtest limits. |
| elenco.mjs | Converts the ten original local two-character concept sheets to 4-bit sprite banks with shared palettes per character. |
| weave.mjs | Rebuilds the Gardener's two lives and effects from local art or refreshes effects from the packed keys. |
| jardineira.py | Plays attack keys, resurrection, the returning rose and falling blooms from the synchronized room state. |
| scene.py | Sprite and prop renderer on the native ordering table. |
| garden_moves.py | Deterministic movement and attack state machines. |
| test_garden_moves.py | Unit tests for movement, counters and snapshots. |
| combat.py | Native body and attack collision boxes, health, scaling and visual cues. |
| reflection.py | Inverted Garden, rotated 4bpp pages, accessible landings and enemy placement. |
| ritual.py | Interactive lights, bell positions and visual effects. |
| confrontos.py | Exercises the four attacks, native player hits, lift, three switches and boss phases. |
| wings.json | Door graph, balconies, lifts, sites and initial actors for the Archive, Aqueduct, Village and Observatory. |
| wings.py | Mirrored route, awards, site and entrance interaction, in-game labels. |
| wing_combat.py | Four rosters of enemies, party scaling, hit boxes, attack cues and network pose records. |
| mechanisms.py | Shared bridge collisions, clock, rescued villagers and return routes. |
| review.py | Builds the offline room guide from the runtime assets and stat functions. |
| review.html | Portuguese room inspector template. Run `python -m experiments.cinzas.review atlas.html` from the project root. |
| catalogue.py | Room geometry, sprite decoding and party stats for both atlas views. |
| bestiario.py, bestiario.html | Builds the offline move viewer using the actor sheets, recorded draw calls and combat logic for both castles. |

### Offline review

Run from the project root. Generate the bestiary first so the atlas can detect
the sibling file and link every encounter to its movement study.

```sh
python -m experiments.cinzas.bestiario "$OUT/Bestiario-Nightmare.html"
python -m experiments.cinzas.review "$OUT/Atlas-Jogavel.html"
python -m unittest experiments.cinzas.test_bestiario
```

The viewer uses scripted targets to demonstrate each action. An action can use
a single body pose with movement, facing, light or particle changes. A frame
in the timeline is a simulation tick, not necessarily a distinct drawing.
The roster, attacks and HP are independent of any playthrough or disc.

All five bosses now have two lives. The second uses two thirds of the scaled
maximum HP, rounded down. The four outer wings store the second form in the
high bit of the replicated frame byte. The pose record keeps its original
size. Both peers must use the updated client to decode it. Only the final
defeat awards the seal. The native damage bit applies to the body as well
as the attack, except during lifts, revivals and harmless practice.

### In-core checks

In the Ultimate test environment, `harness/test_nightmare_garden.py` checks
all twelve rooms at level 12, including the crystal, two boss phases and return
through the tomb. The three-core check moves two guests away from the crystal
and back. `harness/test_nightmare_wings.py` also runs solo encounters at levels
16, 19, 21 and 38 using stage-appropriate equipment. These profiles and the
initial castle positions are test fixtures. They do not represent a continuous
playthrough or a change to campaign relic locations.

### New Ultimate campaigns in local build 9

The launcher marks new Nightmare story castles with the journey flag. An old
save keeps its previous entrances. The normal castle uses the five routes in
order. The inverted journal remains independent. The practice launcher skips
the requirements. The librarian sells the group a single key for 500 gold.
The Garden, Archive, Aqueduct and Village bosses grant the native door,
double jump, mist and bat relics. The Observatory opens the staircase.

To generate the offline walkthrough after building the atlas and bestiary,
run `node experiments/cinzas/jornada.cjs "$OUT"` with playwright-core and
Chrome available. The guide compares both sets of rules without reading saves.
