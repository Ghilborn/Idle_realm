# Test suite audit (2026-12-09)

Method: `tests/test_times.txt` (341 tests, 9,957 s serial), the `_run(` list in `tests/run_tests.gd`, the `tests/test_*.gd` files, and `git log --diff-filter=D` / commit messages for removed features. Nothing was run; savings are estimates from the recorded times. Not verified: whether each test still passes (no `build/test_history.tsv` here).

## 1. Outdated tests

No test points at a deleted file: every `res://` path in `tests/` exists (the one exception is a deliberate `no/such/sheet.json` in `test_art_scale.gd`). Removed classes (`Corpse`, `JumpFade`, `Town`, `Caravan` as a class) are not referenced either; `test_char_sheets.gd` was deleted with its feature. `caravan_positions` still exists in `trade_network.gd`, so that test is live.

What is stale:

| test | why |
|---|---|
| `dungeons: levels connect, walled (caves and mines open, with ore), boss treasure` | Ore was removed from mines and caves (b8840bf). The test now asserts there is NO ore (run_tests.gd ~2323). Only the name is stale; rename it. |
| `settlement: 250-450 city buildings, ...` (`_test_settlement_service`) | The 250-450 range is the layout-4 city. With open cities (v5) it accepts 60-80 (`open_city` branch, line ~6507). Name is misleading; check that the v4 branch is still needed. |
| `_test_weapons_refining` part 5: `h3["corpse"]` migration | The corpse system was removed (d055427). `save_game.gd` still migrates `corpse` (lines 316, 595), so the test is valid, but it keeps dead code alive. Drop both together if saves older than v4 no longer matter. |
| `3-biome overhaul: purged monsters absent`, `beginner cellar removed...` | Absence tests of removed content. Cheap (9-12 s), only worth keeping as regression guards; candidates to merge into one smoke test. |
| `desert overhaul` | Failing per `docs/plans/test_strategy.md` (dune height range). Fix or delete. |
| `roof plan: the pieces cover the roof silhouette` (57 s) | Failing for seed 7 per the same doc. Decide whether it is a planner bug. |

Legacy-version guards (valid only while old saves/layouts must load). Each pins a hash or layout version, so they never need to run in the affected tier unless their files change:

- `open cities: layout version 4 unchanged`, `towns: city layouts v4 and v5 are untouched`, `building gap: ... old layout versions unchanged`, `building variety: ... v1 unchanged`, `building shape: seed-7 rectangles unchanged with layout version 1`, `city kinds: old layout versions keep cities, roads and the home city`, `water v2: old worlds keep their terrain exactly` (77 s), `biome scale: a save from before keeps its old terrain`, `saves v2` (v1 saves), `saves v4` (v2/v3 saves), `saves v5` migration, `hero look: a version-2 save migrates` (115 s). If the owner has no saves older than v9/v10, delete the oldest of these.
- Dead branches in tests: `BuildingShape.layout_version < 5` code in `run_tests.gd` (lines ~6173, 6256, 6310) exists only for layout 4/3 runs.

## 2. Overlap

- **Open cities (19 tests, ~950 s serial).** All read the same 20 layouts (5 seeds x 4 kinds) through a `static var _cache`, which is per process. The check splits tests over ~8 processes, so nearly every process pays the ~55 s layout generation again (the recorded times are all 48-60 s, even for trivial checks). Options: persist the layouts to disk the way `WorldCache` does; give the shards affinity by test script; or cut to 2-3 seeds. Estimated saving: 300-450 s serial. The same pattern may apply to `test_towns`, `test_roles`, `test_city_kinds` and `test_streets`, whose small tests all cost 20-40 s.
- **Water scans.** `water v2: nothing is walled in` (286 s: 2 seeds x 2 scales x 250k `natural_tile` calls), `water v2: same seed ... any order` (150 s), `water v2: old worlds keep their terrain` (77 s) and `min water: no small ponds` (298 s) all sweep large grids of `natural_tile`.
  - `min_water.ponds` samples every 3rd cell over 1400x1400 and calls `biome_at` before `natural_tile`; test the cheap `natural_tile == WATER` first (most cells are land), and use step 6 if the minimum pond is bigger than 36 tiles. Estimated 300 s to 40-80 s.
  - `reachability`: one seed (or step 32) is enough for a connectivity rule; saves ~150 s.
  - `deterministic`: 97-step grid over 8000x8000 is ~6.8k cells; fine, but it builds worlds from scratch by design (`any order`).
- **Lazy / Diligent never pick Rest** (199 s + 162 s): the same function, 3 seeds x 600 s of play each. One seed would still catch a trait that picks Rest; or assert it on the brain's scoring directly. Saves ~240 s.
- **Simulation tests that all spawn a hero on seeds 11/22/33** (`traits change behaviour` 284 s, `direction sliders` 152 s, `activity sliders` 137 s, `hero remembers resource spots`, `hero explores`...): four of them test "a setting changes what the hero explores". Merge them to share one simulated hero per setting, or shorten to 120 s of play.
- **Saves**: `saves v2` (6 tests), `saves v4` (4), `saves v5`, `saves in game` (`saving: everything survives`), `hero look: ... version-2 save`, `weapons refining ... legacy save migration`. Each builds a world and a hero. One shared fixture (spawn once, mutate the dict, call `SaveGame.migrate`) would turn most of them into pure-dictionary tests. Migration-only checks don't need a world.
- **House tests**: `house deeds` (210 s), `home: storage`, `housing d4/w2`, `saves v4 house of each tier`. `house deeds` alone is the 4th slowest test.
- **Towns**: `towns: the home city is joined straight to a lakefront and a mining town` runs as 4 slices of 5 seeds (24 + 41 + 38 + 33 s); `settlement layout` x2, `placement` x4, `city kinds` x3, `towns` x6 all lay out cities. Reduce the seed range (e.g. 1-5 plus 16-20) for the affected tier and keep all in `-Full`.
- **Roads**: 8 `roads:` tests plus `jump warmer: stepwise road preparing equals the lazy roads`, `roads: same in any order of visiting` (73 s) and `every city is on one connected trade network` (123 s) check the same trade network on the same seeds.
- **`start_town` / `gates`**: `starting town has every building` (89 s), `heroes leave and enter the walled town by its gates` (98 s), `gates: ... far side outside` (110 s), `gates: ... dungeon outside` (63 s): four walk-through-a-gate tests; the first two share a setup.
- **Tile sheet / art tests**: `tile sheets` (24 s), `building kit`, `kit v3`, `draw order`, `wall geometry`, `wall runs`: render-geometry checks that only depend on art/script changes and are already selected by file name; fine.

## 3. Efficiency changes in order of payoff (estimates, serial seconds)

1. Open-cities layout cache across processes or script affinity: 300-450 s.
2. `min water` reorder + coarser step: ~250 s.
3. `water v2 reachability` fewer seeds/scales: ~150-200 s.
4. `Lazy/Diligent` one seed: ~240 s.
5. Trait/slider simulations shortened or merged: ~200-400 s.
6. `water v2 old worlds`, `hero look v2 save` (115 s), `house deeds` (210 s): look for world-making being counted twice; ~150 s.
7. Delete legacy-version guards if old saves are no longer supported: ~350 s (the `water v2 old worlds`, `biome scale` save check, `saves v2`, `saves v4`, `hero look v2 save`).
8. Rename stale tests and fix the two failing ones, so a red full run means something.

Roughly 1,500-2,000 s serial (15-20 %) is recoverable, about 3-4 min off the 22-minute full check.
