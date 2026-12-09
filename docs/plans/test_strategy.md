# Test strategy: run what a change touches, run everything on a schedule

Status: built 2026-12-08 (branch `test-tiers`), except a nightly or scheduled run: the owner chose a full check before every push to origin/main instead.

## Where the time goes today (from `tests/test_times.txt`)

| | tests | serial time | share |
|---|---|---|---|
| all | 331 | 14,600 s (243 min) | 100 % |
| over 60 s ("slow") | 86 | 10,000 s | 68 % |
| 60-300 s | 82 | 8,600 s | |
| over 300 s | 4 | 1,480 s | |
| 10-60 s | 123 | 4,240 s | |
| under 10 s | 122 | 316 s | 2 % |

- 8 processes at once turn 243 minutes into about 30 minutes for a `-Full` run.
- The default "fast" check runs every test under 60 s, which is a floor of 4,600 s, or about 10 minutes on 8 processes. Slow tests are added when their code names a changed file. So even a one-line change costs at least 10 minutes, and often more.

Why the slow tests are slow:

1. **They are simulations, not unit tests.** For example, `traits change behaviour` (467 s), `Lazy/Diligent heroes never pick Rest` (220 s each) and `hero remembers resource spots` (310 s) each make a full-size world and run a hero for 1-10 game minutes, often for 3 seeds.
2. **Worlds are rebuilt over and over.** Making a world costs 30-50 s, and it happens again in three cases:
   - The test-run world cache is wiped at the start of every check, so its 9 seeds are re-made each time.
   - Tests use seeds outside the warm-up list, such as `11, 22, 33`, `3, 17, 41` and `4321`, so those worlds are always made from scratch.
   - A second world of the same seed in one test is always made from scratch (`WorldCache._asked`). That rule is right for tests that compare worlds, but it also hits tests that only start two heroes on the same seed. `traits change behaviour` makes 6 worlds, and 3 of them are forced from scratch.
3. **Test selection is a name search.** A slow test is picked when its source contains a changed file's name or `class_name`. That misses tests that reach a changed script only through another one; for example, a pathfinder change reaches the hero tests through `Hero`. It also never drops the 10-minute floor of the fast tests.
4. **The full run happens too often.** CLAUDE.md asks for `-Full` before every milestone commit or merge. Commits are frequent (about 480 in the last month), and nothing runs the full suite on a schedule, so a full run on the work PC is the only safety net.

## What the industry does (short)

- **Tiers.** Studios split tests into tiers:
  - A fast "smoke" or "build verification" set runs on every change. It answers whether the build is worth testing further.
  - Broader suites run after merge.
  - Slow suites, soak tests and device matrices run nightly or on weekends on separate machines. [Riot](https://www.riotgames.com/en/news/automated-testing-league-legends) runs a first set of build verification tests to decide whether a build goes on to the rest. EA Sports ran a central smoke set on every build ([talk](https://de.slideshare.net/TechWellPresentations/game-on-automating-sports-video-game-testing)). Vendor guides ([CircleCI](https://circleci.com/blog/ci-cd-for-gaming), [Kobiton](https://kobiton.com/blog/automated-testing-for-an-unreal-engine-project/), [Game Developer](https://gamedeveloper.com/programming/automated-tests-and-continuous-integration-in-game-projects)) give the same split: PR = compile + smoke, nightly = slow.
- **Test impact analysis.** Large codebases run only the tests whose dependencies changed:
  - Google's TAP and Bazel work from the build graph, which is safe but runs some tests that didn't need to run. Google found about 99 of 100 affected-test runs pass, so tests that rarely fail can run less often ([Google study](https://huang.isis.vanderbilt.edu/cs8395-f23/paper/google-testing-icse-seip-17.pdf)).
  - Facebook's predictive selection catches over 95 % of failing tests and 99.9 % of faulty changes while running far fewer tests ([paper](https://arxiv.org/pdf/1810.05286.pdf)).
  - Microsoft uses a call graph ([Fowler, "The Rise of Test Impact Analysis"](https://martinfowler.com/articles/rise-test-impact-analysis.html)).
  - The common rule behind all three: a cheap affected set on every change, and the full set on a schedule to catch what selection missed.
- **GitHub practice.** Fast required checks run on each push or PR, filtered by changed paths ([dorny/paths-filter](https://github.com/dorny/paths-filter)). The full suite runs on a `schedule:` trigger. Long suites are split into a matrix of parallel jobs. This repo is public, so standard GitHub-hosted runners cost nothing.

## What was built

### Tiers (`tools/check.ps1`, settings in `tests/test_tiers.json`)

| tier | what | when |
|---|---|---|
| **smoke** (`-Smoke`) | every test that took at most `smoke_max_sec` (10 s) last time, and any new test; the boot pair; no import | while iterating |
| **affected** (default) | smoke + the tests a change can touch (below) + tests that failed in the last 14 days | after every change, before each commit |
| **full** (`-Full`) | every test + the boots | **before every push to origin/main** |

`-Quick` (every test, no boots) and `-Only "a,b"` stay. The 300 s+ simulations stay in the full check; no soak tier
was built (it needs a schedule).

### Picking the affected tests (`tools/test_select.py`)

- The runner lists its own tests (`run_tests.gd -- --list`: number, script, method, name). This also fixed a bug:
  `check.ps1` used to count `_run(` lines in the source, but one line in a loop makes four tests. Every number after it
  was off by three, so the last three tests (desert overhaul, corrupted oasis, continent) never ran in any check.
- For each test, its own code is the test function plus the functions of its file it calls. The runner's helpers that
  six or more tests call (`_spawn_hero`, `_simulate`, `_gen`, ...) are "shared"; what only they name is kept apart.
- Code names files by class name, autoload, `res://` path (a cut-off path such as `".../layers/%s.png"` names every file
  it starts) and quoted file name (`"monsters.json"`).
- **direct** (always run): the test's own code names a changed file. A changed data file, image, shader or scene
  counts as a change to every script that names it. A changed test function (by diff lines) picks the tests that reach
  it; a change outside the functions of a `tests/test_*.gd` file picks all of that file's tests.
- **shared** (budgeted): the change is named only by the shared helpers the test calls. These run cheapest first,
  within `budget_min` (5) minutes on the check's processes; the rest are printed as left for the full check.
- `project.godot` picks everything. Non-script files under `docs/`, `reference_art/` and `tools/` pick nothing.
- Following the dependency graph any further was measured and rejected. Through two steps, almost every script reaches
  almost every test (everything hangs off `WorldGenerator` and `Hero`): one step picked 89 % of the suite for a median
  commit of the last 60.
- `python tools/test_select.py --list <list> --explain <files>` says what a change would run and why; `--eval N` replays
  the last N commits.

### Cheaper tests

- **World cache kept between runs** in `.godot/test_worlds` (git-ignored with `.godot/`). Each file's name holds its
  whole key, including the hash of the data files and world scripts, so a change to those starts new files. Files
  unused for 14 days are removed. `-ColdCache` gives a fresh folder for one run, as before. The warm-up skips seeds that
  are already warm.
- **A second world of a seed in one test** now comes from the cache too, unless the test's name has a word from
  `COMPARE_TEST_WORDS` (repeatable, same, unchanged, untouched, match, equal). About 60 tests make several worlds of one
  seed one after another (a hero spawned again, a save reloaded); none compares world making, which the
  `COLD_TEST_WORDS` tests check.
- **Odd seeds** (`11, 22, 33`, `4321`, ...) are cached after their first run, so no seed list had to change.
- **Profile:** every test prints `PROF` (worlds from scratch, again and from the cache; hero simulation; the rest) and
  `check.ps1` writes `build/test_profile.txt`. Each run adds to `build/test_history.tsv`.
- **Budget rule:** the check warns about a new test over 10 s and any test over `warn_sec` (120 s) not listed in
  `slow_ok`.

## Results (measured 2026-12-08)

| | before | now |
|---|---|---|
| full check (`-Full`, 338 tests, 8 processes) | about 30 min, and the last 3 tests never ran | **22.6 min** (1,356 s), every test |
| serial test time | 12,979 s | 8,298 s (-36 %) |
| world making in tests | mostly from scratch | 439 s from scratch, 776 s from the kept cache |
| a typical change (median of the last 40 commits, `--eval 40`) | 10+ min | **7.8 min** |
| one file: `hud.gd` / `roof_plan.gd` / `roads.gd` / `brain.gd` / `hero.gd` | 10+ min | 1.1 / 1.1 / 2.3 / 4.9 / 7.8 min |

- What is left of the time is mostly the tests' own work, not world making: 6,483 s "rest", 588 s hero simulation.
  The slowest are scans of a whole world tile by tile: `water v2: nothing is walled in` (339 s) and `min water: no small
  ponds` (300 s). They are next to trim (a coarser grid or a smaller area that still proves the rule).
- Memory: 8 test processes alone left 3.6 GB free at the lowest. With 5-6 extra simulations running beside them, every
  process crashed (`Parameter "mem" is null`).
- **Bugs the new runs found:**
  - The 3 tests that never ran: `desert overhaul` now fails (smooth dune heights -0.76..1.65, test wants 0..2).
  - `roof plan` fails for seed 7's rangers' guild ("hip with a hidden plane"); it fails from a fresh cache too, so it is
    in the roof planner (probably the continent world moving seed 7's city), not in the test cache.
  - `settlement interiors ... fast` checks a speed (2.5 ms per building) that 8 busy processes miss (2.55-3.3 ms).
  - Two test processes wrote the same `user://test_world_cache.world`: each seed and process now has its own file.
  - **A game bug:** when the home city's service walk fields come from the world cache, the town's ways in were never
    made, so no service (bank, shop) was found from outside the city. A hero out in the wilds or a dungeon with a full
    bag never went to sell after loading a cached world. Fixed in `SettlementTown.home`; checked by the world cache
    test. Found because a second world of a seed in a test now comes from the cache.

## Risks

- **Selection misses a test.** The selection is a static guess. The full check before every push catches what it
  misses, and failures from the last 14 days always re-run.
- **A stale kept cache.** The cache key covers the data files and the scripts in `WorldCache.WORLD_SCRIPTS`. A
  world-making script missing from that list would be a bug for players too. Use `-ColdCache` to rule the cache out.
- **Two checks at once.** Several checks, or heavy simulations beside a check, can run out of memory: a test process
  holds 2-5 GB, and the PC has 16 GB.
