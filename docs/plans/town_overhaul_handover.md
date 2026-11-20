# Town overhaul (roadmap 14): handover, 2026-11-20

Where the city and village overhaul stands, what is left, and how to work on the building kit.
Read with `docs/roadmap.md` (14.x entries, each with a "Left:" line), `docs/design.md` (city
section) and the per-milestone plans in `docs/plans/14_*.md`.

## 1. State

All of 14.1–14.11 is done and committed. The full check passed on the last tree: 165 tests,
0 failed, clean boot.

| Milestone | What it gave | Plan |
|---|---|---|
| 14.3 / 14.3b | Procedural city replaces the old town; density pass: L/Z main streets, grid wards, land value, porches. 45° buildings dropped. | `settlement_8dir.md` (superseded, kept for reference) |
| 14.4 | Interiors in game: walk data, doors, night locks (townsfolk have keys), per-room cut-away, stairs | `14_4_ingame.md` |
| 14.5 | `NavGrid` per-chunk cache, `PathQueue` budget, off-screen townsfolk on `TownsfolkSchedule` | `14_5_nav.md` |
| 14.6 | `service_nearest` / `find_service`: the nearest open service by walking distance | `14_6_services.md` |
| 14.7 | Save VERSION 2 with migration; city house plots for sale (`CityPlots`) | `14_7_saves.md` |
| 14.8 | Street classes, riding only on main streets, hitching posts, Stables only for stays | `14_8_streets.md` |
| 14.9 | Staff for every workplace, shifts, the watch, castle court; 208 townsfolk on seed 7 | `14_9_roles.md` |
| 14.10 | `WorldSites`: rare extra cities, village kinds from the land, lazy per region | `14_10_placement.md` |
| 14.11 | Modular kit rendered (768 pieces) and drawn in game by `BuildingKit` | `14_11_ingame.md`, `docs/art/building_kit.md` |

## 2. What is left (rough priority)

### Bugs and risks
1. **Corpse-recovery death loop** (hero brain, not town code). On seed 7 `sim_house` the hero
   dies about 11 times an hour fetching its corpse in a dangerous biome. This is not a regression:
   the layout change that came with 14.4 moved the spawn and exposed it. Repro:
   `tools/sim_house.gd -- --hours=0.5 --seed=7`. Owner said skip for now.
2. **Load hitches.**
   - The first touch of a city costs 0.9–6 s, from lazy city caches (14.5).
   - Laying out an extra city costs about 3 s on the main thread when the hero comes within about
     700 tiles (14.10).
   - Warm both at load, or move them to a worker thread.
3. **Mountain cities:** some side-street doors at height 2 are unreachable (the
   relief/`_connect_terraces` gap). This is excluded from the tests.
4. **Path searches with margin 24** can take 10–20 ms on their own, over the queue budget. They
   need resumable searches or smaller townsfolk margins.

### Interiors and upper floors
- Upper floors are still the old plain room (`upstairs.gd`). Staff whose spot is upstairs work
  downstairs.
- `SettlementTown` still places old placeholder furniture; it should furnish from
  `InteriorLayout` (seats, NPC spots).
- `InteriorView` draws furniture, room walls and stairs as placeholder boxes. The kit's
  `furniture` sheet is rendered but not wired in.
- Village townsfolk spots aren't protected from furniture.

### Kit in game (14.11 follow-ups; see section 3)
- **Not placed yet:** jetties (0.32 overhang + beams), porches, balconies, lean-tos, dormers,
  buttresses, `shop_closed` at night.
- **Gates and water:** the gate passage, portcullis, gate leaves and machicolation aren't placed;
  gates are a gap between towers. Water gates are placeholder blocks.
- **Mismatches:** 3×3 town towers use the granite castle pieces, and 2×2 castle towers use the
  rubble town pieces. Kit city walls are 168 px tall, against 72 px before; they tower over
  1-storey houses.
- **Readability:** shaded thatch and slate slopes read dark, and long slum rows show mostly roof.
- **Doors:** a street door on a far wall shows a static `interior_door` from inside.
- **Speed:** pieces are re-assembled on every part redraw. Cheap so far, but not measured on a
  phone.

### Gameplay hooks still missing
- The brothel, fighting pits, jail and castle court are staffed scenery only.
- City kinds (mining, port, market) are labels only; they don't shape districts yet.
- No highways between cities.
- Scouting (`orders.gd`) counts only villages as towns, not cities.
- Villages and extra cities: the horse is led on foot (posts only in the home city), and village
  staff are unchanged.
- Stables trips are not routed via a post.
- Some trades are up to 85 steps from a hitching post.
- There are no moving townsfolk riders, only tied horses.
- Only the main building of a role had a keeper before 14.9. Now all are staffed, but dialogue
  should come from `town.staff_at(b)[0]`.

### Housing (14.7)
- A hero with a crafted deed, or one who can't afford a plot, settles in the wilds instead of
  saving up.
- The house door is always on +y.
- A Keep rarely fits a plot.
- Houses on raised plots haven't been looked at in game.
- `--house=` still places the demo house in the wilds.

### Unconfirmed
- An "Enter dungeon / Visit" flip-flop was seen once in two intermediate 14.8 sweeps and didn't
  reproduce.

## 3. Working on the modular building kit

### Files
| What | Where |
|---|---|
| Spec (units, snapping, districts, piece families, tier-3 notes) | `docs/art/building_kit.md` |
| Shared sizes and builders: storey 84 px, doors 76 px, jetty 0.32, wall thickness, `wall()`, `corner()`, `gable_roof()`, palettes per district (`PALETTES`, `mats()`) | `tools/blender/kit_pieces.py` |
| The catalogue: which pieces each sheet holds and how each is built (`district_walls`, `porch`, `stub`, `door_open`, roof slices `_slice_box`, ...) | `tools/blender/kit_catalog.py` |
| Renders one sheet at 1x, trims and packs it, writes `<sheet>.png` + `<sheet>.json` | `tools/blender/kit_render.py` |
| Renders every sheet, logging to a file | `tools/blender/kit_render_all.sh` |
| Sets every kit `.import` to lossy WebP (quality 0.49), like the character sheets | `tools/blender/kit_imports.py` |
| Overview contact sheet and mock-ups | `kit_overview.py`, `kit_mockup.py`, `docs/mockups/art/kit_full_overview.png` |
| Camera, light and material helpers shared with all art | `tools/blender/common.py`, `kit_common.py` |
| In game: building dict → pieces | `scripts/world/building_kit.gd` (`BuildingKit`) |
| District → material set, roof spans, crenels, chimneys | `data/building_kit.json` |
| City walls and towers | `scripts/world/settlement/wall_block.gd` (`WallBlock`) |
| Tests | `tests/test_building_kit.gd` (`--only="building kit"`) |

Sheets: `walls_<d>` and `roofs_<d>` for d in slum, common, wealthy, civic, castle, plus
`furniture props terrain fort docks_farm`.

### Re-render loop
Use the `create_art_assets` skill. Its approval ladder is: cheap stills first, then the owner
looks, then the full render.

1. Edit the builder in `kit_pieces.py` / `kit_catalog.py`.
2. Quick look, rendering only some pieces:
   ```bash
   A:/Tools/blender/blender.exe -b --python tools/blender/kit_render.py -- walls_common <scratch dir> --samples=16 --only=plain_L,door_closed_L
   ```
   Or a mock-up with `kit_mockup.py`. Look at the PNG before going further.
3. Full render of the changed sheets, in the background:
   ```bash
   bash tools/blender/kit_render_all.sh assets/rendered/buildings kit_render.log 32 walls_common roofs_common
   ```
   The whole kit takes about 20 min on the GPU. Grep the log for `EMPTY`, `CLIPPED`, `Error`,
   `saved`. GPU out-of-memory has happened: just re-run that sheet.
4. If a sheet gained a new PNG page, run `python tools/blender/kit_imports.py` (Blender's Python
   works) so it imports as lossy WebP, not the default lossless.
5. Run `tools/check.ps1`. It imports, then the building-kit tests check that every seed-7 building
   still assembles with no missing piece in all 4 views. Then take screenshots:
   `--seed=7`, `--zoom=0.4`, `--start=blacksmith`. Use CLAUDE.md's full-resolution recipe and
   delete `override.cfg` afterwards.

### Rules that keep pieces fitting
- Piece ids are the contract with `BuildingKit` and `data/building_kit.json`. Renaming or removing
  one makes those buildings fall back to the placeholder box; the kit test reports it as missing.
  Add new ids rather than renaming.
- Every piece is 1x, trimmed, with its `anchor` at its world origin: an edge midpoint, a vertex or
  a cell centre at base z. New pieces must keep that, or they draw offset.
- Walls come as L/R facings plus `interior_*` and `stub_*` variants: the cut-away needs all three.
  Furniture, porches, stairs and ramps have 4 facings (S/E/N/W).
- Keep the shared sizes: 84 px storey, 76 px doors, 32 px height level, 64×32 tiles.
- No ground shadows in renders; the game draws one soft shadow per footprint.
- Light comes from the upper left (`common.py`). The look is no longer tied to Ultima Online: take it from the owner's reference images (ask when planning).
  All art is original and procedural.

### Wiring a new piece family into the game
- Add the choice to `BuildingKit` (assembler, pure logic) and any per-district switches to
  `data/building_kit.json`.
- Add a test case to `tests/test_building_kit.gd`.
- Jetties, porches and balconies need offsets and a draw order in `BuildingKit`. Porches already
  exist as walkable `porch` cells in the layout (14.3b), so match those cells.
- Kit furniture belongs in `InteriorView`. It reads the InteriorLayout furniture: cell, size,
  facing, purpose.

## 4. How the work was run
- Agents worked in parallel, each owning its own files. They ran only `--only=` tests and never
  committed. The coordinator ran `tools/check.ps1` (7–8 min, in the background, logging to a file,
  grepped) and committed.
- Lesson: one round passed every test but failed the boot on a parse error in a script the tests
  don't load (`hud.gd`). Agents should `--check-only` every edited script and boot the main scene
  before reporting.
- Usage-limit rule: CLAUDE.md, "Usage limits and agent hand-offs".
