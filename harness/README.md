# Test harness

Headless SOTN games for testing, plus the tests that drive them.

## Files
| File | What it does |
|---|---|
| `nightmare.py` | Nightmare Edition campaign scaling, once per worker with the player’s Ultimate 1.5 disc. |
| `test_nightmare_guest.py` | Replicated guest enemy sprite banks and stale slot regression tests. |
| `nightmare_garden.py` | Nightmare campaign entrances, party and authority controls, garden state and return to the castle. |
| `test_nightmare_wings.py` | Ten campaign entrances, 128 directed transitions, shared boss stats and full pad routes in the four wings. |
| `test_nightmare_resume.py` | **Manual**. Recover a pre-save moment on Ultimate, resume over UDP, then save both players. |
| `test_nightmare_music.py` | **Manual**. Check native XA music, boss transitions, cleared rooms, exits and co-op on Ultimate 1.5. |
| `test_nightmare_garden.py` | Live entry and exit, lifts, shared stats and state restore in the Garden. |
| `nightmare_art.py` | Read guest frames from the local disc into the stage renderer. |
| `nightmare_caverns.py` | Water, mine and crypt encounters with safe passage between landings. |
| `nightmare_surprises.py` | Return conditions and optional encounters outside arenas. |
| `nightmare_poses.py` | Assemble joint sprites for multi-part guards at load time. |
| `nightmare_patrols.py` | Mid-castle moves, return encounters and recovery windows. |
| `nightmare_arena.py` | V5 reinforcements and native reward timing in the Laboratory. |
| `nightmare_boss_art.py` | Compact per-arena sprite banks for boss reinforcements from the local disc. |
| `nightmare_inverted_plan.py` | Survey, party choices and second-castle reinforcements. |
| `nightmare_inverted.py` | Inverted room bindings, stage banks, child guards and floor positions. |
| `test_inverted_plan.py` | Offline survey and scale invariants. |
| `test_nightmare_reserve.py` | Shared Galamoth and Dracula health beyond the 16-bit bar. |
| `test_nightmare_escorts.py` | Inverted escort stats, native phase changes and final transitions on independent cores. |
| `test_nightmare_inverted.py` | Live checks for 73 party variations in the inverted castle. |
| `nightmare_waves.py` | V5 arena triggers, shared boss moves and release of the original fight. |
| `nightmare_encounters.py` | Patrols, attack tells and projectiles for routed encounters. |
| `nightmare_visitors.py` | Visiting enemies with host-directed movement and native collision. |
| `nightmare_native.py` | Guarded room spawns, sprite pages and solo volley logic for Ultimate actors in their own stage. |
| `nightmare_v5.py` | Approved normal-castle encounter parties, stats and choreography. |
| `test_nightmare_waves.py` | Scripted arena falls, replicated party and native victory checks across UDP cores. |
| `test_nightmare_keep.py` | Stair approach, shared guards, native ending and landing after the rescue. |
| `test_nightmare_campaign.py` | V5 checks on one, two and three cores, including native actors and the Normal Version control. |
| `bots.py` | Scripted players. |
| `categories.py` | The test categories, which source files touch which, and the PR gate's list (D179). |
| `commands.py` | Registers the launcher checks, UI flows and patcher test with the runner. |
| `coop_env.py` | Loads `env.example.toml` and `env.toml`. |
| `core_check.py` | **Manual.** Checks a SwanStation core build on this machine. |
| `emu.py` | One headless, frame-stepped game on SwanStation. |
| `fixtures_m12.py` | Builds the savestates the coverage tests start from. |
| `lockstep.py` | **Manual.** Checks determinism: two processes, same inputs, RAM hashes compared. |
| `editor_hacks.js` | **Manual.** Applies SOTN Editor hacks for `mods.py` and `make_hack_patches.py`. |
| `make_hack_patches.py` | **Manual.** Makes `patcher/mods/hacks.json` from the pinned SOTN Editor: each tested hack's bytes, checked against the editor's own builds. |
| `m17_measure.py` | **Manual.** What two, three and four linked games cost per frame (emulation and the link), for M17's caps. |
| `mods.py` | **Manual.** Builds the randomizer's presets with co-op layered on, and their savestates. Keeps only the tested presets' discs (540 MB each); `--test` checks every preset one disc at a time. |
| `module.py` | Reads the co-op module's symbols and state from RAM. |
| `playtest.py` | **Manual.** Bots play two games for minutes and flag anything odd. |
| `redux_check.lua` | Checks the module in PCSX-Redux, run by `scripts/redux_check.sh`. |
| `replay.py` | **Manual.** Replays a player's F9 report. |
| `requirements.txt` | Python packages for the harness. |
| `run.py` | The test runner. |
| `savestates.py` | Builds the savestate library from the player's own disc. |
| `scenario.py` | Runs one-game tests and writes their evidence. |
| `scenarios.py` | Basic one-game tests of the module. |
| `scenarios_m12.py` | One-game coverage: Maria's guardians, test castles and more. |
| `scenarios_m13.py` | One-game tests of the partner as a real player. |
| `scenarios_m8.py` | One-game tests of Richter and Maria in Alucard's castle. |
| `scenarios_relics.py` | Relics, per character. |
| `scenarios_ultimate.py` | Other mods' characters: Ultimate Maria in the castle, her sub-weapons, and as the partner. |
| `session_ultimate.py` | Two games on the SOTN Ultimate disc: linked, its own areas together, and its choices set by the castle. |
| `scenarios_widescreen.py` | Widescreen in one game: the shape option, fades, every stage's windows, a red door that comes back, no judder near a room's edge. |
| `session.py` | Runs two linked games, on the couch or online. |
| `session_bossrush.py` | Boss rush, end to end. |
| `session_inverted.py` | Inverted castle: travel and what partners share there. |
| `session_endings.py` | Both games play an ending through to the title: Dracula's and Richter's, one mixed pair each. |
| `session_widescreen.py` | Widescreen with two games: each player's own shape, the partner drawn in the wider view. |
| `session_m11.py` | Castles, solo and the shared level. |
| `session_m12.py` | Cutscenes, bosses and story scenes together. |
| `session_m15.py` | PvP. |
| `realtime.py` | **Manual.** Two games at full speed on their own clocks, over a simulated connection: routes, screenshots, hangs. |
| `session_netplay.py` | Online play on the game's own route, with a playtest-like connection. |
| `session_rooms.py` | What the 0.14 playtest's reports found: doors, camera limits, the partner's body, scene votes. |
| `session_carry.py` | Hanging onto Bat Alucard, a castle rule. |
| `session_rules.py` | Each castle rule, turned off or moved, in two games. |
| `session_three.py` | Three players (M17): each game runs both partners' bodies, two partners on one character, enemy HP, a shared room with two guests, one purse, a player rejoining, a boss going for all three. `--full` only. |
| `session_m4b.py` | Fixes from the first playtest. |
| `session_m5.py` | Bosses together. |
| `session_m8.py` | Mixed-character teams. |
| `session_m9.py` | Android's way of running a game, online with a PC. |
| `session_online.py` | Online PC co-op: connect codes and version checks. |
| `session_progress.py` | Shared progression. |
| `session_saverooms.py` | Joint saves in the game's save rooms. |
| `session_scenarios.py` | The link between two games, and presence. |
| `session_shared.py` | Shared rooms and enemies. |
| `session_travel.py` | Teleport, respawn, pause rules and joint saves. |
| `spec_test.py` | A partner written from `docs/link-protocol.md` alone, against a real game. |
| `widescreen_edges.py` | **Manual.** At a widescreen width, what each debug start's entities do in the view's extra width: pop in, vanish, or freeze (design/M19-widescreen.md). `--raw` without the module's stage windows. |
| `vram_survey.py` | Reads VRAM out of savestates: which blocks the stages use, and whether a window is free. The Maria graphics tests use it. |

## Running things
Headless, frame-stepped SOTN on the SwanStation libretro core, at about 25× real time. Two linked games (`session.py`) run as two processes at about 30× each. Setup is in `../DEVELOPER_GUIDE.md`.
Run these with the venv: `.env/src/sotn-decomp/.venv/bin/python <script>`. How to run the tests is in `../AGENTS.md`.

| Command | What it does |
|---|---|
| `python savestates.py [disc.cue]` | Builds the savestate library for that disc (~20 s): `entrance` (after Death takes the gear), `nz0` Alchemy Lab, `no0` Marble Gallery, `no1` Outer Wall. |
| `python run.py` | The test runner: see `../AGENTS.md` for what to run when (`-c CATEGORY`, `--changed`, the gate, `--full`). Writes `.env/out/<name>/report.json`, `clip.gif` and `log.txt`, adds each result to `.env/out/history.jsonl`, and skips tests already passed on this build. |
| `python lockstep.py --minutes 10` | Determinism check from M0: two processes, same inputs, rollback-style state reloads, RAM hashes compared every second. `--inject-desync N` proves it can fail. A check that each game is deterministic. |
| `../scripts/build_disc.sh` | Builds `.env/out/disc/sotn_coop.us.cue`: DRA with its hooks, the boot stub, and `COOP.BIN`. Fails if a hook changes DRA's size or a retail file moves (`check_disc_layout.py`). Then run `savestates.py` on it. |
| `../scripts/redux_check.sh` | The same module check in the Windows PCSX-Redux, headless, via `redux_check.lua`. |

## Writing a scenario
Name it for what it checks (no milestone prefix): `<feature>_<what>`, pairings `_<A>_and_<B>` (`_vs_` for PvP). `@scenario(..., full=True)` / `@session_scenario(..., full=True)` puts it in `--full` only: for a slow test still worth keeping. Test one pairing (a mixed one), and another only where it runs different code (D212). Its name must match a category in `categories.py` (`run.py --list` shows each test's). Add it to `categories.EVERYDAY` (the PR gate) only if it covers something no gate test does.
```python
@scenario(start="entrance")                  # savestate name; disc=... for a co-op build
def my_test(run):
    s = run.play(walker("left", attack_every=8), 600, until=lambda s: s["room"] == (14, 40))
    run.expect(s["room"] == (14, 40), "reaches the hall", room=s["room"])
```
`run.emu` gives you `step(n, p1, p2)`, `read("symbol", fmt, offset)`, `write(...)`, `snapshot()`, `save_state()`, `screenshot()`, and `vram_rect(x, y, w, h)` / `write_vram(x, y, rows)` for VRAM in 16-bit words. Symbols come from the decomp's `config/symbols.us*.txt`, and co-op module symbols come from `build/coop/coop.map` (`module.py`).

## Writing a two-game scenario
```python
@session_scenario(starts=("entrance", "entrance"))   # one savestate per game; discs=(a, b) optional
def my_test(run):
    run.step(60, p1=("right", ""))                     # (pad A, pad B), or a function of (i, snap A, snap B)
    run.expect(run.s.b.mailbox("partner_presence").x > 100, "B sees A move right")
```
`run.s.a` / `run.s.b` proxy every `Emu` call, plus `mailbox(...)`, `unlink()` / `link()` (stop or resume a game's host), and `proc` (its worker process). The driver steps the games alternately, one frame each, so B gets A's presence for frame N before B's frame N+1. `session_scenarios.partner_pixels(game)` renders a game's next frames with and without its partner, to find the partner on screen. `session_progress.arrive(run, game, stage, roomId, x, y)` sends a game anywhere (CMD_ARRIVE), and `take()` stands it on a pickup. `Session(..., session_file=path)` runs the couch launcher's joint saves (`link/jointsave.py`).

**Three or four games (M17):** give `starts` three or four savestates. Every pair is linked, and each game runs a Host per partner, keeping each partner in its slot (`link/mesh.py` `slot()`). `run.s.c` and `run.s.d` are the extra games, `run.step` takes a pad for each, and `g._ask("call", ("hosts", name, args, kwargs))` calls every Host of a game (`"host1"`, `"transport2"`: one partner's). `partition()` cuts all of a game's links, `_ask("partition_k", (k, True))` one. These tests are `full=True` (`session_three.py`).

## Autonomous playtests
`python playtest.py [tour ...] [--minutes N] [--seed S]` plays both games with bots for minutes at a time. The tours are `entrance`, `nz0`, `no0`, `no1`, and `castle`, which hops between stages through the game's own stage doors. The bots cycle through phases: together, apart, regroup by map teleport, room hops, and no healing.

**Flagged automatically:**
- a game stuck out of play;
- a frozen screen;
- dropped events;
- shared-room roles flapping;
- a guest whose enemies differ from the authority's;
- diverged progress.

**Output:** `.env/out/playtest/<tour>/` holds `report.json` and a screenshot of each anomaly. It also holds contact sheets, plus `suspect_*.png`: the six moments when the two screens differed most while sharing a camera, so look at those first.

## F9 reports
`python replay.py <report.zip> [--from N]` replays a player's F9 report in the harness, saving both screens every 10 frames next to the zip. The link isn't deterministic in the launcher, so a replay can differ a little; the states in `now/` are exact, for inspecting RAM.

## Things to know
- **The harness reads module addresses from `build/coop/coop.map`.** Don't rebuild the module (`make`) while tests run against the current disc: a moved `g_CoopLink` makes every mailbox read garbage. Rebuilding also needs `savestates.py` again, because savestates hold the module's code.
- **Savestates are per disc image.** SwanStation refuses a state made on a different image, so rebuild the library after every `build_disc.sh` (it takes about 20 s).
- **Harness-only shortcuts** (never in the mod): `savestates.skip_prologue` (the game's own Richter-game-over path), `savestates.warp` (the debug module's stage load, keeping the player's status), the RAM transplant in `no_effect_on_play`, and `heal()` in the soak.
- Savestates, discs and GIFs contain game data. They live in git-ignored `.env/` and are never committed.
