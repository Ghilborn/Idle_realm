# Stage 2: one real street in the running game

**Result:** `--view3d=1` shows the running game in the new view. A test street with the tavern, a smithy, a store and two homes stands on real ground, with townsfolk, lamps, doors, weathered paving and life. Outside it holds the frame rate on the phone.

**What stays 2D in this stage:** speech, damage numbers, pop-ups, spell effects, the HUD. They are drawn over the 3D world and need no change.

**The owner's choice (2026-12-25): a mix.** Taverns, inns, guilds, temple, castle and villas are finished buildings; homes, trades and all others are put together from the kit (`GUIDE.md` 12). In the settings a slider goes from smooth (far left) to blocky. This file was changed for both; new tasks are S2-24 to S2-42.

**In the cloud:** `HELPER.md` is all a helper reads besides the task. The line `fetch:` says what to give to `tools/world3d/cloud/setup.sh`.

**The look outdoors (owner, 2026-12-25):** the previous building kit's (kit v3) and the existing game's paving, now in real 3D. One sample of each thing first; nothing spreads before the owner's yes to its sample (`GUIDE.md` 1 and 6.6). S2-37 gathers the samples in one corner.

**First of all:** S2-24 and S2-25. The phone showed 1.6 GB of pictures against the 400 MB of `GUIDE.md` 8.4; that comes down before a street is built.

**Side by side:** art (S2-08 to S2-11, S2-14, S2-26) and engine (the rest) are independent of each other after S2-07.

---

### S2-24 The newest main comes in
needs: S1-18
owns: `scripts/hero/hero_3d_sprite.gd`, `scripts/hero/horse_3d.gd`, `scripts/world3d/actor_rig.gd`, `tests/run_tests.gd`
size: S
gate: -
fetch: `people (and `git fetch --unshallow origin world3d main`)`

**Goal** `world3d` holds everything `main` holds, before the people's pictures are touched.

**Read first** `git log world3d..origin/main`. Task S1-12 (it moved the rig from `Hero3DSprite` into `ActorRig`).

**Steps**
1. Merge `origin/main`. Seen on 2026-12-25: conflicts in `hero_3d_sprite.gd`, `horse_3d.gd` and `run_tests.gd`. `main` puts weapons away while mounted (`_stow`, `_off_stays`) and moves the horse (`horse_motion.gd`): carry the first over into `ActorRig`, so hero sprite and 3D world both get it.
2. `main` dropped the tests of the big taverns and the station rules; drop them here too.

**Checks**
- The full check fails on nothing that passes on `main`. Hero and horse tests pass. Hero pictures from before and after are equal, except mounted ones.

---

### S2-25 The people's pictures take less memory
needs: S2-24
owns: `assets/hero3d/*.import`, `tools/hero3d_imports.py`, `docs/plans/world_rebuild/measurements.md`
size: L
gate: -
fetch: `people`

**Goal** Texture memory within `GUIDE.md` 8.4 (Ultra 400 MB, High 350) in the tavern with six guests, and a download that does not grow.

**Read first** `measurements.md` (memory). `GUIDE.md` 8.4. `docs/outfit_install_guide.md`.

**Steps**
1. The cause: the 2,216 pictures in `assets/hero3d/` are imported as lossy WebP (`compress/mode=1`). That is small in the file, but the phone keeps it unpacked: 5.3 MB for each picture of 1024.
2. `hero3d_imports.py` rewrites the import settings of all of them, and of new outfits later: Basis Universal (`compress/mode=4`, `rdo_quality_loss=2`), at most 512 (`process/size_limit`). Tried on 18 of them: 0.13 MB a file (today 0.12) and about a fifteenth of the memory. Plain ETC2 at 1024 would make the download about 800 MB bigger: do not.
3. Look: six looks of the hero in the game, on the paper doll at its largest and in the lab at zoom 1.4, before and after. Where 512 shows (faces, chest pieces), 1024 for these kinds only. Normal maps: check for steps in the shading.
4. These pictures belong to the running game too: run all hero and look tests, and compare how long a change of clothes takes before and after.
5. Then the rest: print what each kind takes (people, stored light, library, buffers) and note it. Stored light stays as it is.
6. The lab on the owner's phone: Speed test and What costs once more.

**Checks**
- The lab prints at most 400 MB at Ultra. The build is not more than 20 MB bigger. A fresh reviewer cannot tell which hero is which in four of six pairs.

**Traps** Do not touch the source pictures, only the `.import` files. Reading a compressed picture back (`Image.get_pixel`) needs `decompress()` first: search for it in `scripts/hero/`.

---

### S2-26 What the reviewers found
needs: S1-18
owns: `scripts/world3d/fx_3d.gd`, `shaders/world3d/fx_flame.gdshader`, `data/world3d/light.json`, `shaders/world3d/w3_actor.gdshaderinc`, `shaders/world3d/actor_lit.gdshader`, `data/world3d/sets/tavern_hearth.json`, `tools/world3d/sets/tavern_hearth.py`, `assets/world3d/sets/tavern_hearth/*`
size: M
gate: -
fetch: `art`

**Goal** The faults that both taverns still have are gone before other buildings copy them.

**Read first** `compare.md`; `w3 guide 5.5 6.1 9`; `w3 set tavern_hearth`; `shaders/world3d/fx_flame.gdshader`; in `scripts/world3d/sky_clock.gd` how `light.json` is used.

**Steps**
1. Flames look like cut-outs: soften the edge, brighter core, two layers that move apart.
2. By day the floor is too pale and shadows are black: set the sky's and bounce's share in `light.json` with four day pictures side by side.
3. The hero gets lost in the dark: a floor for the probes' light on people (not on things) and a thin rim from the moon's side.
4. `tavern_hearth`: more warm window light and chimney smoke on the street side; the string lights look modern: hang lanterns instead. Bake again (`tools/world3d/build_set.py tavern_hearth --plan=front|back --bake --data`, about 25 minutes a plan on four cores).
5. The hard-edged dirt patches belong to the lab's stand-in ground and go with S2-04.

**Checks**
- `check_set.py tavern_hearth`: GATE PASS, smooth and blocky. A fresh reviewer who gets the list finds none of the faults.

---

### S2-01 The 2D world stops drawing
needs: S1-18
owns: `scripts/world/world_map.gd`, `scripts/world/settlement/settlement_streamer.gd`, `scripts/world/poi_manager.gd`, `tests/test_w3_view.gd`
size: M
gate: -
fetch: `map`

**Goal** One flag that turns all 2D world drawing off while the game underneath runs on unchanged.

**Read first** `w3 guide 3.1`. Then only these functions: `scripts/world/world_map.gd`: `catching_up` (the same idea exists there for time away), `_draw_cell`, `_draw_blend`, `_draw_raised`, `_start_mountains`, `_step_dunes`, `_load_chunk`, `finish_view`. `settlement_streamer.gd`: `_make`.

**Steps**
1. Add `var draws := true` to `WorldMap`. When false: `_draw_cell`, `_draw_blend`, `_draw_raised`, mountains and dunes return at once; chunks still load, `chunk_loaded`, `chunk_unloaded`, `cells_revealed` and `cells_changed` still fire; `finish_view` reports done when the chunks are loaded.
2. In the streamer's `_make`: with `draws` false make no picture nodes. A `Building` is still needed as a holder of its doors and for `Building.note_hero_cell`: make it, but skip its pieces (`visible = false` is not enough: do not load its art). `interiors.activate` must run as before. Walls, props, kerbs and piers: no node; put their dictionaries into a list `made_3d` and emit a new signal `item_made(chunk, item)` and `item_freed(chunk, item)`.
3. The same signals from `PoiManager` for its nodes (`_spawn_nodes`, `_load_dungeon_chunk`).
4. Walkers keep running with their nodes; only `Walker.visual` is hidden (an `Actor3D` will show them).
5. Test `world3d: the game runs without 2D drawing`: a world with `draws` false; the hero walks 60 steps through the city; no `TileMapLayer` holds a cell; walkability and the path equal those of a drawing world.

**Checks**
- `w3 test world3d,town,stream,interior,mines,waystation,nav` fails on nothing that passes without your change (63 tests, about 5 minutes; on a clean copy 60 pass, and fort kit, docks and draw order fail for want of pictures). The coordinator runs the whole suite afterwards.
- The test prints that fewer than 5% of the nodes of the old view exist.

---

### S2-02 The new view beside the game
needs: S2-01
owns: `scripts/world3d/world_3d_view.gd`, `scripts/main.gd`, `scripts/core/settings.gd`, `scripts/world3d/camera_rig_3d.gd`
size: L
gate: -
fetch: `map`

**Goal** `--view3d=1` starts the real game in the new view.

**Read first** `scripts/main.gd`: `_ready` from "world = WorldMap.new()" to the end, `_process`, `_exit_tree`, `_user_arg`. `GUIDE.md` 3.1, 3.2.

**Steps**
1. `Settings.DEFAULTS` gets `"view3d": false`. `main.gd` reads `--view3d=1|0` first, then the setting. With it on: `world.draws = false` before `world.setup`, and `World3DView.new().setup(world, hero, camera)` right after the camera is made.
2. `World3DView extends Node3D`, `process_priority = 100` (after hero and camera). Children in this order: `CameraRig3D`, `SkyClock` with sun and environment, `Ground3D`, `LightGrid`, `SetLayer`, `PieceLayer`, `ActorLayer`, `FxLayer`.
3. It listens to `chunk_loaded`, `chunk_unloaded`, `cells_changed`, `cells_revealed` and the signals of S2-01, and hands work to the layers through one queue with 4 ms a frame; chunks nearest to the hero first.
4. The camera: every frame the middle of the screen in 2D map pixels is `get_viewport().get_canvas_transform().affine_inverse() * (visible size / 2)`. Give that and the zoom to `Iso3D.aim`. Do not use the camera's own position: the game shifts it with `camera.offset`.
5. The hour comes from `hero.life` as in `Lighting`; the 2D `darkness` (`CanvasModulate`) stays white.
6. `finish_view` waits for the 3D view too: `World3DView.view_ready() -> bool` (ground, sets and pieces on the screen are there). The loading screen, `DeathFade` and `TeleportScreen` use it through `WorldMap.finish_view`.
7. `_exit_tree` joins every thread and pending load. Closing the game must not crash.
8. In this task ground and houses may still be flat grey; the point is that everything lines up.

**Checks**
- `--view3d=1 --seed=7 --nosave --start=tavern`: hero's speech bubble, name badges and tap target sit exactly where the 3D ground says; two pictures as proof, with a debug grid drawn once in 2D and once in 3D (`--grid3d=1`): lines cover each other while walking.
- Start and quit ten times in a row headless and in a window: no error, no crash.
- `check.ps1` passes.

---

### S2-03 Far places and upper floors
needs: S2-02
owns: `scripts/world3d/world_3d_view.gd`, `scripts/world3d/iso3d.gd`, `tests/test_w3_core.gd`
size: M
gate: -
fetch: `map`

**Goal** Nothing shakes 150,000 cells from home, and going upstairs is a change of height, not of place.

**Read first** `GUIDE.md` 3.2 (both notes). `scripts/world/upstairs.gd`: `locate`, `on_floor`, `is_upstairs`.

**Steps**
1. `Iso3D.place(cell, height) -> Vector3`: for an upstairs cell use `Upstairs.locate(cell)`: the ground-plan cell at `floor * storey`. All layers use this function only.
2. `World3DView.move_origin(to)` when the hero is more than 512 cells from the origin: set `Iso3D.origin`, shift every direct child layer's contents by the difference in one frame, shift the light grid's area, set the shader globals that hold places.
3. The camera upstairs: the 2D camera stands at the far copy of the house. Turn its middle back to the ground plan with the hero's own difference: middle 3D = hero 3D + (camera 2D - hero 2D) turned into units.
4. 2D overlays upstairs keep working because they are drawn relative to the 2D camera; check the height offset: the hero's 2D node is at the far cell without lift, the 3D hero is one storey up, and the camera follows him, so both sit in the same place on the screen.
5. Tests: `world3d: upstairs is above` (20 cells), `world3d: moving the origin moves nothing on the screen` (projected places before and after agree to 0.01 px).

**Checks**
- Tests pass. A teleport from the city to a dungeon and back (`--view3d=1`, waystone or `--start=cave`): no jump, no shaking, two pictures.

---

### S2-04 The ground
needs: S2-01
owns: `scenes/ground_look.tscn`, `scripts/dev/ground_look.gd`, `scripts/world3d/ground_3d.gd`, `shaders/world3d/ground.gdshader`, `data/world3d/ground.json`
size: L
gate: -
fetch: `map reference_art/world`

**Goal** One continuous surface without visible tiles, for every ground kind of the world.

**Beside S2-02.** `World3DView` is being made by someone else at the same time. Build `Ground3D` so that it only needs a `WorldMap` with `draws` false and a place to look at: `setup(world)` and `step(middle)`. Try it in a small scene of your own (`scenes/ground_look.tscn`, `scripts/dev/ground_look.gd`) with the lab's camera and clock. If `World3DView` is on world3d when you are done, put it in there with two lines; else say so with `w3 note S2-02`.

**Read first** `w3 guide 3.1 3.2 5.2 5.4 6.2 6.5`; `scripts/world3d/ground_patch.gd` (the stand-in it replaces: its hard-edged dirt is a named fault); `shaders/world3d/set_lit.gdshader` (light, blocks). `scripts/world/terrain_art.gd`, `ground_kind`. The list of kinds at the top of `scripts/world/ground_blend.gd`. `scripts/world/heights.gd`, `WorldGenerator.relief_at`.

**Steps**
1. **Kinds map.** An `Image` of 256 x 256 cells (format R8 for the kind, a second for height in levels) as a moving window round the hero; cell (x, y) lives at texel (x mod 256, y mod 256), so moving only rewrites the new rows. Filled from `world.view_tile` and `TerrainArt.ground_kind` as chunks load, on a worker thread where possible, uploaded once a frame at most.
2. **Mesh.** One flat grid mesh per chunk (16 x 16 cells, 2 quads per cell), all chunks share it; the vertex shader reads the height map for relief. No skirts between chunks: both sides read the same values.
3. **Blend.** In the fragment shader look at the four nearest cells. Before looking, push the place by two octaves of noise (0.35 and 0.12 units) so edges wander. The weight of each cell's kind = its bilinear share plus the cavity value of its texture times 0.35 plus its `rank`; keep the best two and blend over 0.08 to 0.2. That gives grass creeping between stones instead of a soft smear.
4. Each kind reads the library at two scales (span and span x 3.7, turned 37 degrees) mixed by slow noise, and a large tone variation (12 units) of plus or minus 10%: no visible repeat.
5. **Light.** Sky x openness, sun x angle (live or stored as `set_lit` with `stored = false`), plus the light grid. Wetness (from `ground.json`, and the weather later) darkens the colour by 30% and adds a streaky highlight of the grid's light: wet cobbles under a lamp.
6. **Openness**: a third channel of the map: 1 in the open, down to 0.45 beside walls and under eaves, from the footprints of buildings and big trees, blurred over 1.5 cells. This is what makes houses stand on the ground.
7. `ground.json`: all 17 kinds of `GroundBlend` to layers: WATER 0 to 32 with dark tint (real water comes in S4-07), COBBLE 20, ROAD 30, DIRT 30, PEBBLE 34, BANK 33, WET 31, GRASS 28, MEADOW 29, BLOOM 29, SAND 32, SWAMP_WATER 37, TURF 28, PAVED 21, SWAMP_BANK 37, DESERT_SAND 32, OASIS_TURF 29. Add street kinds: main street 21, side street 20, yard 30, market 27.

**Blocky.** `w3_voxel` (the slider of S2-21) works on the ground as in `set_lit`: the same block size, blocks in line with the houses'.

**Checks**
- One picture smooth and one at 0.0625 beside a house: blocks of ground and house are the same size.
- Pictures at zoom 1.4 and 0.7 of a town street, meadow by a road, desert edge and shore: the critic's `repeat` is at most 0.20 for each, and a fresh reviewer cannot point out a tile border.
- Walking 200 cells: no pop, no seam, main thread below 1 ms a frame for the ground (`PerfProbe`).

**Traps** Texel reads need `filter_nearest` and `repeat_enable`. Half a texel of error shows as a doubled edge at every cell.

---

### S2-05 A street worth walking on
needs: S2-04, S1-14, S2-37
owns: `tools/world3d/pieces/street_edges.py`, `data/world3d/pieces/street_edges.json`, `assets/world3d/pieces/street_*`, `shaders/world3d/ground.gdshader`
size: M
gate: -
fetch: `art reference_art/town_ground reference_art/roads`

**Goal** (Waits for the owner's yes to the corner, S2-37.) Streets with a crown, gutters, wear and edges instead of a flat pattern.

**Read first** `reference_art/town_ground/`, `reference_art/roads/`. `GUIDE.md` 6.5 (one paving pattern to every edge is what failed). The kinds in `SettlementLayout` that `is_street_kind` lists.

**Steps**
1. In the ground shader: a slow worn path along the middle of streets (lighter, smoother stones, from the distance to the street's edge), dirt and leaves gathered at the edges, puddles in dips in wet weather.
2. Pieces, each stone modelled (`GUIDE.md` 6.2): gutter grating (the kerb is S2-41), doorstep, two stone steps, drain, loose stones, weeds in cracks (no moss on roofs; plants on the ground are fine), cart ruts as a decal strip.
3. `Pieces3D` scatters them by seed, never on a walked middle line.
4. One paving everywhere: the existing game's (S2-38). Districts differ by wear, dirt and what stands there, not by another stone. Yards dirt.

**Checks**
- Three street pictures by day, two by night: critic PASS, reviewer PASS.

---

### S2-06 Lamps and walls for the light grid
needs: S2-02, S1-11
owns: `scripts/world3d/light_grid.gd`, `scripts/world3d/lamp_keeper.gd`
size: M
gate: -
fetch: `map`

**Goal** The grid knows every wall and flame in the running game.

**Read first** `GUIDE.md` 3.3 and the two rows about the grid in section 9. `Lighting.add` in `scripts/world/lighting.gd` and its callers (`hero.gd`, `npc.gd`, `prop_art.gd`, `camp_kit.gd` and others).

**Steps**
1. Walls: from `solid` of each set near the hero (0.3 thick on the outer edge, open where a door stands open), city walls, cliffs, big tree trunks as 0.5 discs. Dungeon walls: every cell that is not floor.
2. `LampKeeper` finds lamps: the `spills` of sets (on when the building's fires burn), pieces with a `lamp`, and every `LightGlow` node made by `Lighting.add` that belongs to something in the 3D view (hero's torch, watchmen's lanterns, spell glows): read its radius (px / 45 = units), colour, flicker and energy each frame.
3. Sort by strength at the hero; hand over at most 32.
4. By day the grid runs at a quarter of its rate when no lamp is stronger than 0.2 of the sky.

**Checks**
- Night picture of a street: pools under lamps, dark alleys, light falling out of the open door and stopping at the wall beside it.
- The hero's torch moves the light with him; walking past a house does not light its inside.

---

### S2-07 The catalogue: finished buildings first, the kit second
needs: S1-18, S1-07, S1-08
owns: `scripts/world3d/set_catalogue.gd`, `scripts/world/settlement/interiors.gd`, `tests/test_w3_catalogue.gd`
size: L
gate: -
fetch: `code`

**Goal** The simulation can live in our finished sets, in the exact words it already uses, and one question tells which of the two ways a building stands.

**Read first** The comment at the top of `scripts/world/settlement/interior_layout.gd` (the result format) and `generate`. `Interiors.layout_of`, `handles`, `activate`, `blocks`, `flight_of`. `Hero.piece_stand`. `w3 guide 3.4 5.1`; `w3 set tavern_hearth`; `data/world3d/sets/tavern_hearth.json`; `scripts/world3d/set_node.gd` (how the lab uses the same file).

**Steps**
1. `SetCatalogue extends RefCounted`, static: `info(id)`, `ids_for(type) -> Array[String]`, `min_footprint(type) -> Vector2i`, all from `data/world3d/sets/*.json`, read once (list the folder with `DirAccess`, sort the names).
2. `rect_for(id, side) -> Vector2i` (size as placed: swapped for E and W), `to_world(id, side, rect, local: Vector2i) -> Vector2i` and back; `side_of_piece(side, facing) -> String` (swapped: N becomes W, S becomes E and the other way round).
3. `SetCatalogue.has(type) -> bool` is asked first for every building. No set: the building keeps its `InteriorLayout` as today, and the view builds it with `KitHouse` (S2-27). A type can move from the kit to a finished set later by adding the set's file, nothing else.
4. `layout_of(b: Dictionary) -> Dictionary`: for a building with `b["set"]` and `b["door_side"]` returns `{id, type, rect, empty: false, floors, seats, beds, workstations, npc_anchors, dropped_rooms: [], problems: [], ms: 0}` in world cells, same keys and value types as `InteriorLayout.generate`. Upper floors use ground-plan cells, as there.
5. `building_dict(id, side, at: Vector2i, sid: int, district: String) -> Dictionary` with all keys a settlement building has: `id, type, sid, name, rect, door, door_front, door_side, inside, interior, inner_parts, stories, box_stories, district, placeholder: true, set, side, vseed`.
6. In `Interiors.layout_of`: when `b` has `set`, return `SetCatalogue.layout_of(b)`; add `b.get("set", "")` and the side to the cache key. That is the only change to the old code.
7. Walkable floor: cells with `.` in `solid` that no blocking piece covers. For outlines with notches fill `inner_parts` with rectangles that cover exactly the `.` cells.
8. Tests for the tavern on all four sides: `world3d: a set speaks the interiors' language` (compare keys and types with a generated layout), `world3d: every seat and station can be reached` (walk through `Interiors` with a real `GridPathfinder` from `door_front`), `world3d: two sides, one room` (S and E have the same furniture count and the same walking distances).

**Checks**
- `w3 test world3d,interior` passes but for the fort kit test, which needs pictures you did not fetch.

**Traps** `door` is the cell in the wall row, `inside` the floor cell behind it, `door_front` the street cell before it. Compare with a building of `Settlement` in the debugger before writing.

---

### S2-08 The stations of smithy and store
needs: S1-18, S1-23
owns: `tools/world3d/pieces/stations.py`, `data/world3d/pieces/stations.json`, `assets/world3d/pieces/sn_*`
size: M
gate: -
fetch: `art reference_art/stations`

**Goal** What makes a room from the kit a smithy or a store: coal light on iron, and a hundred small things under one warm lamp.

**Read first** `MODELS.md`: `st_forge` and `st_smelter` (S1-23). `SETS.md`, rows `smithy_forge` and `general_store`: the brief for the furnishing. `reference_art/stations/`. `GUIDE.md` 5.3.

**Steps**
1. Smithy: the owner's forge and smelter with real `flame`, `sparks` and `steam`; by script anvil on its block, bellows, quench trough, rack of blades, wall of tongs, coal heap, horseshoes on a beam.
2. Store: counter with scales, shelves to the ceiling with jars, bolts, ropes and tins (12 small meshes in other tints, not 300), seed drawers (the hero buys seeds here), lamp over the counter, ladder on a rail.
3. `kit.json` gets the furniture tag to model lines of both. A piece at most 900 triangles, a full shelf 1,500.

**Checks**
- Contact sheet by day and night, smooth and blocky; fresh reviewer PASS.

---

### S2-09 Kit pieces: timber whole, and fieldstone
needs: S1-18, S1-20
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`
size: XL
gate: -
fetch: `art docs/art`

**Goal** Every timber and every fieldstone house the generator can plan has all its pieces.

**Read first** `w3 guide 5.2 5.3 6.1 6.2`; `w3 show S1-20`, and as built: `tools/world3d/kit/tavern_kit.py`, `tools/world3d/kit/plan.gd`, `data/world3d/kit.json`. `scripts/world/building_kit.gd` (comment at the top), `data/building_kit.json` (`kit4`), `docs/art/building_kit_v4.md` for the shapes only. `compare.md`: what the reviewers said against the kit. `tools/world3d/bake_piece.py` (its first comment).

**Steps**
1. `tools/world3d/kit/ids.gd` (headless): plan every building of the cities, towns and villages of ten seeds, list each piece id per style with how often it stands. Model by that list, the most used first. The whole kit has about 2,100 ids in six styles, about half as many models after turning.
2. The profile of two pieces that meet is the same (S1-20 step 4): courses, beams and slates run on. Eight in a row in every order of two.
3. Cure what lost the comparison: three roof pictures and a ridge that sags so a big roof does not repeat; chimneys down to the roof; bigger windows that glow; shop fronts that stand open.
4. Budget as in S1-20; bake openness with `bake_piece.py`, in one run that can be stopped and started again.

**Checks**
- `ids.gd` finds a model for every timber and fieldstone id of ten seeds. Contact sheet, smooth and blocky: no gap, reviewer PASS.

---

### S2-10 Kit pieces: log, castle stone, sandstone, adobe
needs: S2-09
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`
size: XL
gate: -
fetch: `art docs/art`

**Goal** The other four styles, so any settlement can stand from the kit.

**Read first** As S2-09, and S2-09 as built.

**Steps**
1. As S2-09. What two styles share (floors, stairs, inner walls, chimneys, windows) is one model with another library layer.
2. Sandstone and adobe with flat roofs, their low wall and water spouts: the desert add-ons of S5-30 sit on them.
3. Castle stone serves barracks, jail and the hero's tower and keep; the castle itself is a finished set.
4. Write into `GUIDE.md` 7 (through the coordinator) how long a style took.

5. Cure in timber and fieldstone what a fresh reviewer named on 2026-12-25 (S2-09's pictures), worst first:
   - Blocky: the stone gable is pale blue-grey over a brown-grey wall with a hard line between them. Same stone, same tint, in both styles.
   - Flat-roofed stone houses look like modern boxes: a door in view, windows of two sizes not in a grid, buttress or stair or awning, a darker roof with a broken edge.
   - The balcony has only a window behind it and hangs over the window below: a door behind it, and none under it.
   - Shop front in fieldstone: sign, door and stall crammed together, and the low eave hides the awning.
   - Thatch has even dark bands like corrugated sheet; the "X" crack in the fieldstone comes back four times a wall; the timber room's floor is too orange and its boards too small.
   - Opened rooms: one wall jumps from full height to a low blunt end.
   - Small: a dormer that runs into the chimney foot, one row of crooked slates that repeats, white dashes along the stone base.

6. The stones themselves are S2-31, the houses' shapes S2-34.

**Checks**
- The pictures of S2-09 taken again: a fresh reviewer who gets this list finds none of the first six.
- `ids.gd` finds a model for every id of ten seeds in all six styles. Contact sheets, smooth and blocky: reviewer PASS. All pieces together under 25 MB in the build.

---

### S2-11 Things that stand in a street
needs: S1-18, S1-14, S1-23
owns: `tools/world3d/pieces/street.py`, `data/world3d/pieces/street.json`, `assets/world3d/pieces/st_*`
size: L
gate: -
fetch: `art reference_art/props reference_art/cities`

**Goal** The props of a town: the owner's models first, the rest made by script.

**Read first** `scripts/world/prop_art.gd` (the `kind` names the generator uses; every town kind needs a piece). `reference_art/props/`, `reference_art/cities/`.

**Steps**
1. From the owner's models (convert through `bake_piece.py` like all pieces): `street_light`, `lantern_wall`, `message_board`, `flag_market`, all six stall models, `wagon_empty`, `wagon_full`, `wood_pile`, `trough_water`, `trough_feed`, `hay_bale`, `fence_wood`, `mine_cart`, `rope_bundle`, `net_pile`, `dirt_pile`, `cage`.
2. By script, id `st_<kind>`, only what is not in that list: lamp post (3), wall lantern, barrel (3), crate (3), sack pile, cart, wagon, well, fountain, bench, trough, hitching post, signpost, notice board, market stall in three colours with goods, firewood stack, bucket, broom, flower tub, flower box, vine for walls and arbours (3 lengths), laundry line, ladder, wheelbarrow, fence (straight, corner, gate, broken), low stone wall, gallows, statue (2), outhouse, hay bale, chicken coop, rowboat ashore, net rack, spoil heap, ore cart.
3. Shop signs: 35 boards with a clear symbol, no letters, on a bracket, one per trade (`st_sign_<type>`).
4. Scripted pieces have at most 900 triangles, the fountain 2,500; models as in `MODELS.md`. Two LODs: the second under 25%.
5. Map from the game's `kind` to the piece in `street.json`. A `kind` without a piece prints one warning and shows a plain crate-sized block.

**Checks**
- Contact sheet of all pieces under the game's camera, day and night. Reviewer PASS.
- A script lists the kinds the generator can place in settlements (seeds 7, 9, 12) and finds a piece for each.

---

### S2-12 Everybody has a body
needs: S2-02, S1-12, S2-25
owns: `scripts/world3d/actor_layer.gd`, `scripts/world3d/actor_card.gd`, `scripts/world3d/actor_3d.gd`, `data/world3d/actors.json`, `tests/test_w3_actors.gd`
size: M
gate: -
fetch: `people assets/rendered`

**Goal** Every walker of the game appears in the new view, with or without a 3D model.

**Read first** `GUIDE.md` 5.6. `scripts/actors/walker.gd` (`visual`, `_sprite`, `_facing`, `lift`, `_is_wading`). `scripts/actors/horse_mount.gd`, `scripts/combat/monster.gd`, `scripts/actors/animal.gd`.

**Steps**
1. `ActorLayer` follows the children of `WorldMap` that are `Walker`s (group or `child_entered_tree`): makes an `Actor3D` for each, frees it with them. Key: hero, townsfolk, or the monster or animal id.
2. Each frame: place = the walker's 2D position turned into units (this keeps its smooth steps), plus `lift()` / 39.19 as height, facing and the name of the running animation. Nothing is written back.
3. `ActorCard`: a quad with the walker's current sprite frame (`SpriteFrames.get_frame_texture`), upright, turned 45 degrees to face the camera, height stretched by 1.1547, bottom at the feet, alpha-cut at 0.5, lit by probes and grid like the models but softer (its shading is painted in). All layers of the walker's `visual` that are sprites become quads 0.01 apart in the same order.
4. Hidden walkers (inside a closed building, `Building.hidden_indoors`) are hidden in 3D as well; upstairs people show only when that floor is open.
5. The hero uses the `ActorRig` model; the `Hero3DSprite`'s own viewport is switched off then (no double work).
6. Badges, name plates, health bars and speech stay 2D children of the walker; only the body sprites hide.
7. The hero's horse tied at a hitching post is no walker (`Hero.tied_at`, the `Animal` it makes there): it gets a body too, saddled.
8. Test `world3d: every walker gets a body and loses it` with 30 spawned walkers.

**Checks**
- Pictures: hero, two townsfolk, a horse, a wolf, a draugr on the test street or a meadow: feet on the ground, right facing, no doubled 2D body.
- `check.ps1` passes.

---

### S2-13 Townsfolk in 3D
needs: S2-12
owns: `scripts/world3d/crowd.gd`, `tools/world3d/lod_actor.py`, `assets/world3d/crowd/*`, `data/world3d/actors.json`
size: L
gate: -
fetch: `people`

**Goal** A street full of people from the outfits that exist, at a crowd's price.

**Read first** `assets/hero3d/manifest.json`, `docs/outfit_install_guide.md` (names and parts of outfits). `scripts/actors/people_look.gd` and `data/looks.json` (who wears what). `GUIDE.md` 5.6.

**Steps**
1. `lod_actor.py` (Blender): body + outfit + hair of a finished look joined into one mesh, reduced to 9,000 and 2,500 triangles, textures merged into one 1024 atlas (colour, normal, roughness), same skeleton, eight bones weights at most four per vertex. It only reads the owner's files and writes to `assets/world3d/crowd/`. The atlases get the import settings of S2-25: 14 looks take under 60 MB of memory together.
2. Make about 14 looks (7 per sex) that cover the townsfolk roles; colour zones tinted per person.
3. `Crowd`: near people (under 8 units from the hero, at most 6) animate every frame at 9,000; others every second or third frame at 2,500; beyond the screen none. Share the `AnimationLibrary`.
4. Map the game's animation names (`stance`, `walk`, `work`, ...) to the clips in `assets/hero3d/anim_f.glb` and `anim_m.glb`; where a clip is missing use `stance` and list it in the proof for the owner.
5. Roles without a fitting outfit stay on cards. List them in the proof: the owner is making more outfits, and adding one must be a run of `lod_actor.py` plus one line in `actors.json`.

**Checks**
- 30 people on the test street: under 90 more draw calls and 200,000 more triangles, script time under 1.5 ms on this PC.
- A picture of eight different people that do not look like twins. Reviewer PASS.

**Traps** The owner's models are being worked on in the main checkout. Copy what is committed; do not read half-written files.

---

### S2-14 Street trees and hedges
needs: S1-18, S1-03
owns: `tools/world3d/pieces/trees_town.py`, `assets/world3d/pieces/tr_*`, `data/world3d/pieces/trees_town.json`, `shaders/world3d/leaf.gdshader`
size: L
gate: -
fetch: `art reference_art/world`

**Goal** The first trees: frames for the pictures, moving in the wind. The tool made here makes the forest in stage 4.

**Read first** `w3 guide 5.3 6.1 6.2`; `docs/plans/world_rebuild/tavern.py`: only `tree`, `pine`, `leafmesh`, `pinemesh`; `shaders/world3d/set_lit.gdshader`; `scripts/world3d/pieces_3d.gd` (how a piece file is read). The pictures in `reference_art/world/`.

**Steps**
1. A tree maker: trunk and three levels of branches from a seed, bark 13; leaves as clumps of 6 to 10 bent quads with the leaf shape cut by alpha (texture made by the script), normals taken from a sphere round the clump so the crown shades softly as a whole.
2. `leaf.gdshader`: `set_lit` with `stored = false`, alpha cut, light shining through leaves when the sun is behind (30%), wind: the trunk leans with its height, clumps flutter; the wind is one global (`w3_wind`: direction, strength), added to the shader globals.
3. Trees: oak, birch, pine, willow, two sizes each; hedge (straight, corner, end), two bushes (the owner's list of 2026-12-25; linden, cypress and apple are gone). LOD: 3,500, 900, and a crossed card of 8 triangles.
4. Crowns that stand between camera and hero dissolve to 0.75 in a circle of 2.5 units round him (the `dissolve` of `set_lit`, driven by distance on the screen in the shader).

**Blocky.** The leaf shader honours `w3_voxel` like `set_lit`.

**Checks**
- Picture sheet of all trees in day and night light; reviewer PASS. 60 trees on the screen: at most 20 draw calls (MultiMesh).

---

### S2-28 Everyone finds a seat in a booth
needs: S2-07
owns: `scripts/world3d/set_catalogue.gd`, `scripts/world/settlement/interior_layout.gd`, `scripts/world/settlement/interiors.gd`, `scripts/world/settlement/settlement_town.gd`, `tests/test_w3_seats.gd`
size: S
gate: -
fetch: `code`

**Goal** A booth tight in a corner (the owner's wish for every tavern) seats people on every bench a guest could slide into, not on one.

**Read first** `w3 show S2-26` (its last notes) and `w3 show S2-07` (notes on seats). `SetCatalogue.layout_of` where it leaves out seats in the wall row. `SettlementTown._furnish_from_layout` and who uses `b.seats`. `Hero._free_seat` and `Hero.piece_stand`.

**Steps**
1. A seat is a cell of a bench. Seats that lie in the wall row or column count when a walkable cell touches the booth's table or its free bench: they get `from`, the cell one walks to, and `cell`, where one sits. Seats with no wall between them and `from` only.
2. Everyone who sits down (hero, townsfolk) walks to `from` when a seat has one, then sits at `cell`; and stands up at `from`. Two people never get the same `from` in the same moment.
3. For today's rooms (layout version 8 and older) nothing changes, not even which seat is chosen: only seats of finished sets and layout version 9 get `from`.

**Checks**
- Test `world3d: four to a booth`: each corner booth of `tavern_hearth` seats at least three on all four sides, all of them reached and left again. `w3 test world3d,interior,tavern,townsfolk` fails on nothing else than before.

---

### S2-29 The trees made again
needs: S2-14
owns: `tools/world3d/pieces/trees_town.py`, `tools/world3d/pieces/trees_look.gd`, `assets/world3d/pieces/tr_*`, `data/world3d/pieces/trees_town.json`, `shaders/world3d/leaf.gdshader`, `tests/test_w3_trees.gd`
size: L
gate: owner
fetch: `art reference_art/world reference_art/cities reference_art/swamp`

**Goal** Trees that would stand in a finished game. Owner, 2026-12-25: "Keep only oak, birch, hedge and bush. Add pine instead of cyprus, and willow instead of linden. All trees need much more work".

**Read first** `w3 guide 6.1 6.2`; `w3 show S2-14` and this task's notes; `tools/world3d/pieces/trees_town.py`. The close pictures in the project folder under `world3d/review/trees_one_by_one` are what the owner found not good enough. The trees in `reference_art/cities/Garden District.png`, `Building Style B.png`, `reference_art/swamp/tree_sheet.jpg` are the bar.

**Look at the first try (2026-12-25)** The oak of 03:22 passed a fresh reviewer and the owner said no: "So far the trees are very low quality, I want visible leaves."

**Steps**
0. Leaves one can see one by one at the game's normal zoom (0.7 and 1.0 on the phone's screen, not in a close picture): single leaves or small sprigs of three to five with their own light side, dark side and edge; at the normal zoom a leaf is 20 to 25 pixels long, about 2.5 times life size (the first oak had 10 by 5 and nobody could make them out). No smear, no speckle, no lump. Try two or three ways on one branch first (modelled leaves, sprig cards with a clean cut-out, or both), look at them at phone size, and show the owner the best. Everything below holds as well.
1. The oak first, alone, in two sizes. What is wrong today: the crown is one lump of large flat leaf cards, the trunk a short brown cone without roots, branches poke out in odd places, one green from top to foot. Wanted: a trunk with root flare and bark that has depth, limbs that carry clearly separate masses of leaves with sky and shade between them, small leaves that read as leaves, dark inside and light at the rim, a broken outline.
2. The owner sees the oak beside the reference before the other kinds follow.
3. Then birch, pine, willow, two sizes each; hedge (straight, corner, end); two bushes. Every kind is known by its outline alone. Linden, cypress and apple go from the files.
4. What the first look found stays true: at night no jagged trunk tip in front of a crown, leaves keep their own green in lamplight, the moon gives an edge; the switch to the middle level does not show; blocky crowns are not fish scales; the hole over the hero is small and ragged and takes a trunk whole.
5. Triangles: up to 12,000 near for the sample; the count that sixty trees can afford is settled with S2-40 after the yes.

**Checks**
- The owner's yes to the oak; a fresh reviewer who holds each kind against the references says PASS to "would this stand in a finished $100 game". `trees_look`: `SIXTY OK`.

---

### S2-30 The doors
needs: S1-18, S1-03
owns: `tools/world3d/pieces/doors.py`, `data/world3d/pieces/doors.json`, `assets/world3d/pieces/dr_*`, `tests/test_w3_doors.gd`
size: S
gate: -
fetch: `art`

**Goal** The leaves that S2-17 will swing.

**Read first** `w3 guide 5.3 6.1 6.2`; `tools/world3d/pieces/` (how pieces are made and listed); in `tools/world3d/sets/tavern_hearth.py` how the street door and the counter-high bar door are built.

**Steps**
1. Plank, panelled, iron-bound, double barn, grille, inner curtain, and the counter-high swinging bar door (owner: every bar has one). Leaf with its hinge at x = 0, frame a piece of its own, about 1.0 x 2.1 units; both faces are seen. At most 300 triangles a leaf.
2. `doors.json`: per kind the mesh, frame, opening angle, seconds to open, how much light it lets through when closed.

**Checks**
- A sheet of all kinds closed, half open and open, day and night, smooth and blocky, in a timber and a stone wall: fresh reviewer PASS.

---

### S2-31 The previous kit in real 3D: stairs, then one house
needs: S2-09
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `data/world3d/kit/*`, `tests/test_w3_houses.gd`
size: L
gate: owner
fetch: `art docs/art assets/rendered`

**Goal** The look the owner liked, no longer flat.

**The owner's words** (2026-12-25): "I liked the paved ground tiles from the existing game. I don't want any other paving currently." "I would like to see each ground tile as they are created." "I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur." "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d".
And before that, on walls: "I want actual 3d bricks that are combined into walls".

**Read first** `w3 guide 1 6.2 6.6`. `docs/art/building_kit_v3.md` sections 1, 3 and 8; `docs/art/style_v3_palette.json`. The kit's own source: `tools/blender/kit3_style.py` (`Vox`, `M`, `door`, `porch_steps`), `kit3_roofset.py`, `kit3_pieces.py`, `kit3_g8.py`. Its pictures in `assets/rendered/buildings3` and `kit4`.

**Steps**
1. The stairs and steps: stone steps before a door, porch steps, wooden stairs inside. Shapes, proportions, stone and tread sizes and colours are read from the kit's scripts, not guessed from pictures, and laid again as modelled stones and boards with bevelled edges under our light. Same camera angle, old picture beside the new piece. Each piece goes to the owner alone.
2. Then one whole house, `common` (timber over plaster, stone base, layered slate with a butt lip, recessed windows with mullions and sills, stone steps): walls, corner, window, door, roof, chimney. Old and new beside each other, day and night, smooth and one step blocky.
3. The kit draws in blocks of 1/66 unit. Do not carry over its blocks as triangles: carry over the shapes it cuts out of them (stone by stone, slate by slate, beam by beam).
4. Stones have no painted joints (library layers 2, 3, 4, 7, 24 and 42 are plain now) and the kit's joint width and colours.
5. What the owner says goes into `w3 note`, and the piece is changed until the yes. Only then S2-39.

**Budgets** From outside at most 14,000 triangles for a house. A second level for the step Medium at a fifth.

**Checks**
- The owner's yes to the steps and to the house. A fresh reviewer, given old picture and new piece, says it is the same design with more depth. The houses' tests pass.

---

### S2-32 The library made again
needs: S1-18
owns: `tools/world3d/library.py`, `assets/world3d/library/library*`, `tools/world3d/setkit/*`, `assets/world3d/sets/tavern_hearth/*`
size: L
gate: owner

**Owner's answers, 27 December, evening:** Sent back for one thing: "Stone roof should be bricks not whatever that is." The flat stone roof gets bricks; the walls had no remark.
fetch: `art docs/art reference_art/cities reference_art/tavern`

**Goal** Materials that look like stuff and not like drawings of stuff, in the previous kit's colours.

**The owner's words** (2026-12-25): "I liked the paved ground tiles from the existing game. I don't want any other paving currently." "I would like to see each ground tile as they are created." "I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur." "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d".

**Read first** `w3 guide 5.2 6.2 6.6`. `docs/art/style_v3_palette.json` and `M` in `tools/blender/kit3_style.py`: how the previous kit colours stone, plaster, timber and slate, and how it varies them. `library.py`.

**Steps**
1. Done: 2, 3, 4, 7, 24 and 42 are the face of one stone, without joints.
2. One material at a time, on a real piece and beside the previous kit's picture of it, shown alone to the owner: plaster, timber, slate, stone. Tone varies from stone to stone and beam to beam as in the kit; no smears, no streaks, no speckle.
3. After the yes the rest in the same manner: wood 8 to 13, roofs 14 to 17.
4. Paving: only what S2-38 makes. Layers 20 and 21 become the existing game's paving; 22 and 27 stay for floors inside until something needs their place, and are not laid outdoors.
5. Same layer numbers and spans. Where a tint was chosen against the old colour, correct it. The approved tavern inside keeps its look: compare before and after, and say so if it moves.
6. Tavern: its footing, hearth, chimneys and kitchen walls lose the painted lines with step 1; look for flat stone faces left over and lay them. Use a build that keeps the stored light.

7. Floors and inside walls of the kit's houses still wear the painted library (crazy paving with black joints in the smithy, drawn board ends in the store, repeated stains on the plaster): bring them to the approved fine relief, stones and boards modelled or in calm faces. The tavern's inside is not touched.

**Checks**
- The owner's yes to the first four. Before and after of the tavern, day and night. Tavern gate PASS.

---

### S2-33 Daylight and night outdoors
needs: S1-18
owns: `data/world3d/light.json`, `scripts/world3d/sky_clock.gd`, `shaders/world3d/set_lit.gdshader`
size: M
gate: -
fetch: `art reference_art/cities`

**Goal** By day one visible wall of every house stands in warm sun; by night the grass and roofs are still readable.

**Read first** `w3 guide 5.5 6.1`. A fresh reviewer, 2026-12-25: shadows are near-black blocks in front of every house, both walls we see are unlit, the night's surroundings nearly black, lit windows flat cream, day panes pinkish-white like paper.

**Steps**
1. Today the sun stands behind the houses (`sun_way` about 0) and all shadows fall towards the viewer. Let it stand in the south-west most of the day, so the wall facing the lower left is lit and shadows fall to the right; it still wanders from hour to hour. The stored direct sun of finished sets is only used at Low: check that its shadows there do not contradict the rest, or leave them out at Low.
2. Warm sun, blue sky in the shade; a shadow on paving keeps 45 to 55% of the sunlit brightness.
3. Night: moonlight 50 to 70% stronger and blue-green on grass, darkness still wins between the lamps.
4. Glass (layers 60 to 63): by day dark blue-grey with a soft sky reflection; lit amber, brighter in the middle, a small halo.
5. A hero and guests stand out from what is behind them, in day and night: a soft light edge in the actor shader's tone, not an outline (say with `w3 note` if `w3_actor.gdshaderinc` has to change).

**Checks**
- Tavern and six kit houses at 8, 12, 16, 18.5, 22 and 1 h, before and after; the critic passes at each; a fresh reviewer prefers the new ones and names no black shadow. Light tests pass.

---

### S2-34 Houses with a shape
needs: S2-39
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `tests/test_w3_houses.gd`
size: L
gate: -
fetch: `art docs/art reference_art/cities`

**Goal** No plain box in any street. Porches, bays, dormers and towers as the previous kit has them (`docs/art/building_kit_v3.md` 8.2 and 8.3), not new inventions.

**Read first** The pictures `Building Style B` to `D` and `Castle Example` in `reference_art/cities/`. The pictures under `world3d/review/S2-10` in the project folder.

**Steps**
1. Eaves 0.4 to 0.6 out with rafter ends; upper floor of timber houses 0.3 to 0.4 out on brackets; every house at least two of porch, bay, lean-to, cross gable, outside chimney.
2. Windows: glass set 0.12 to 0.15 back, thicker frame and sill, in line by floor.
3. Dormers whole and clear of the tiles, with cheek walls: on the adobe house with the tile roof one is sunk into the slope with its window buried (`1_four_new_styles_day`, lower middle). The rule in `stand.gd` refuses a place where any of the window would be covered.
4. Keep: corner towers 2 to 3 units higher, arrow slits below, an arched gate, few windows. Flat roofs: small slabs in rows, a hatch, a drain, crates; plain plaster on adobe.
5. Thatch 0.3 thick at the eaves with a soft round edge and one ridge band. Adobe: two or three bare spots of brick instead of the row of drips.

**Checks**
- The six pictures of S2-10 again: a fresh reviewer who holds them against the references says PASS. `ids.sh` IDS OK. Triangles as in S2-31.

---

### S2-35 The doors, a second look
needs: S2-30
owns: `tools/world3d/pieces/doors.py`, `tools/world3d/pieces/doors_look.gd`, `data/world3d/pieces/doors.json`, `assets/world3d/pieces/dr_*`, `tests/test_w3_doors.gd`
size: S
gate: owner

**Owner's answers, 27 December, evening:** "Doors look good, far left is missing steps." Far left in the picture was the timber door in its wall. Add the steps, then this is approved.
fetch: `art reference_art/cities reference_art/tavern`

**Approved** (owner, 2026-12-25) with the timber house: door and window in fine relief (the `_f` versions). Now the other doors and windows of the kit to match, for S2-39.

**Goal** The previous kit's doors in real 3D.

**The owner's words** (2026-12-25): "I liked the paved ground tiles from the existing game. I don't want any other paving currently." "I would like to see each ground tile as they are created." "I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur." "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d".


**Read first** `w3 guide 6.6`; `door` in `tools/blender/kit3_style.py` and `docs/art/building_kit_v3.md` 8.2: shapes, sizes and colours come from there. `w3 show S2-30`. The pictures under `world3d/review/S2-30` in the project folder.

**Steps**
0. One door first, the timber door of a `common` house with its stone step, old picture beside it. The others only after the owner's yes.
1. Leaf 0.08 thick with visible edge; boards modelled with real gaps, full height without drawn joints (the barn door has random black dashes); hinge straps 0.08 to 0.10 wide and raised, nail heads, a ring handle 0.15 across, a worn stone step.
2. Stone frame: alternating long and short corner stones, an arch with a keystone, bedded into a plaster wall as well as a stone one.
3. Curtain: deep folds, rod with rings. Bar door: a panelled half door that matches the counter, no yellow caps, no garden fence.
4. Darker, browner wood: tint until S2-32 brings the new wood, then look again.
5. At most 700 triangles a leaf.

**Checks**
- The same sheets, smooth and blocky, day and night: a fresh reviewer who holds them against the references says PASS.

---

### S2-36 Green at the foot of walls
needs: S2-29, S2-37
owns: `tools/world3d/pieces/plants_town.py`, `data/world3d/pieces/plants_town.json`, `assets/world3d/pieces/pt_*`, `scripts/world3d/plants_3d.gd`, `tests/test_w3_plants.gd`
size: M
gate: -
fetch: `art reference_art/cities reference_art/world`

**Goal** In the references plants hide nearly every edge between wall, path and lawn. Ours stand bare on a flat green.

**Read first** `reference_art/cities/Garden District.png`, `Building Style B.png`. `stages/stage_4.md` S4-04 (the grass of the open country, which comes later and uses the same wind).

**Steps**
1. Pieces with the leaf shader: grass tuft (3), flower clump in four colours, fern, low shrub (2), climbing rose, ivy for a wall, weeds at a wall's foot, flower bed (straight, corner).
2. `Plants3D`: MultiMesh per chunk, by seed: dense along walls and fences, thinner towards the path, never on a walked cell or before a door; tufts on lawns within a town. Amount per quality step.
3. At most 12 draw calls and 60,000 triangles on the screen at Ultra.

**Checks**
- Tavern and four houses with and without, day and night: a fresh reviewer prefers with, PASS against the references. A test: no plant on a street or door cell.

---

### S2-38 The ground tiles, one by one
needs: S2-04
owns: `tools/world3d/ground_tiles.py`, `scenes/ground_look.tscn`, `scripts/dev/ground_look.gd`, `scripts/world3d/ground_3d.gd`, `shaders/world3d/ground.gdshader`, `data/world3d/ground.json`
size: L
gate: owner
fetch: `map art docs/art assets/rendered reference_art/town_ground`

**Goal** The existing game's ground, with depth and light, one tile after another under the owner's eye.

**Approved:** town paving, grass for lawns and meadows. Next: dirt, sand, the wet kinds.

**The owner's words** (2026-12-25): "I liked the paved ground tiles from the existing game. I don't want any other paving currently." "I would like to see each ground tile as they are created." "I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur." "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d".

**Read first** `w3 guide 1 6.6`. Where the old tiles come from: `tools/blender/ground_town.py` and the `ground_v*.py` scripts; `COBBLE`, `MARKET_COBBLE`, `ROUGH_COBBLE`, `TRADE_COBBLE` in `scripts/world/terrain_art.gd`; `PAVED` in `scripts/world/ground_blend.gd`.

**Steps**
1. The town paving first: same stones, sizes, joints and colours as the tile in today's game, with real height in the shader or as geometry, whichever looks right at phone size. Old beside new, same place, day and night.
2. The owner sees each tile alone as it is made: paving, grass, dirt, road, then shore, sand, meadow and the rest of `ground.json`. The next one may be started while one waits, but none goes into the world without its yes.
3. No other paving: brick, flagstone, setts and gravel streets go from `ground.json`; every street kind points to the one paving.
4. Edges between two kinds as soft and wandering as the old game's; no torn-paper patches, no speckled carpet, no black rim of the world at far zoom.

**Checks**
- The owner's yes per tile, written down with `w3 note`. `repeat` at most 0.20. The ground's tests pass.

---

### S2-42 A smithy and a store with everything in its place
needs: S2-08, S2-15
owns: `scripts/world/settlement/interior_layout.gd`, `data/settlement/building_types.json`, `scripts/world3d/kit_house.gd`, `tests/test_w3_stations.gd`
size: M
gate: -
fetch: `code art`

**Goal** What S2-08 made and nobody places stands in the houses of the running game: bellows, water trough, coal bin, sword rack, horseshoes, the store's ladder on its rail.

**Read first** `w3 show S2-08` (its last note) and its picture `rooms.jpg` in the project folder under `world3d/review/S2-08`: that is how the rooms should look. The comment at the top of `interior_layout.gd`. `KitHouse` rows for what hangs on walls. S3-37 in `stages/stage_3.md`: the general rules come there; here only these two types.

**Beside S2-39**, which holds `data/world3d/kit.json`: add only your own rows there, in one small push, and name it in your proof.

**Steps**
1. What stands on the floor (`sn_bellows` beside the forge, `sn_quench` within two cells of the anvil, `sn_coal` between forge and smelter, `sn_blades` in the shop part) becomes furniture of `blacksmith`, from layout version 9 on, so walkers go round it. A room too small leaves out the last in this order: forge, anvil, smelter, bellows, trough, coal, swords. Forge, anvil and smelter always stand (owner's rule).
2. What hangs or leans (`sn_horseshoes`, `sn_ladder`, `sn_ladder_rail`) is view only, by seed, on far walls and the store's shelves, and never in a walking lane.
3. Worlds of version 8 and older keep their rooms cell by cell; what is view only may show there too.
4. The smith works at anvil, forge, trough and bellows in turn where the game already has an animation for it; nothing new is invented.

**Checks**
- Test: rooms of version 8 and older are unchanged on seeds 7 and 9; on ten seeds of version 9 every smithy has its stations reachable and no lane is blocked. `check_house.py blacksmith general_store --seeds=5`: HOUSE PASS. A fresh reviewer holds the houses against `rooms.jpg`: PASS.

---

### S2-37 One corner of the world
needs: S2-31
owns: `scenes/corner_look.tscn`, `scripts/dev/corner_look.gd`
size: S
gate: owner
fetch: `art`

**Goal** Paving with its curb, grass, one house of the previous kit with its steps and door, one oak, a lamp, the hero: one small place that looks like a finished $100 game, before anything is made in number.

**Approved so far** (owner, 2026-12-25): stairs, town paving, curb, grass, the timber house in fine relief with its door and window. Open: the oak (S2-29): build the corner with today's oak and take the new one when it comes; the owner sees the corner only after their yes to the oak. Take each as it stands on `world3d`; the tasks they come from may still be making more of the same.

**Read first** `w3 guide 6.6`. The notes with the owner's words on each sample.

**Steps**
1. The scene from the approved samples, with the lab's camera and clock.
2. Hold it beside the tavern (which the owner calls good) and `reference_art/cities/Garden District.png`. What falls behind goes back to its task.
3. Six pictures: 8, 12, 18.5 and 22 h, near and at phone size, smooth and one step blocky; and the phone app with this corner.

**Checks**
- The owner's yes. Then S2-05 and S2-36 may start.

---

### S2-39 The kit in the approved look: timber whole, then the other styles
needs: S2-31
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `data/world3d/kit/*`, `tests/test_w3_houses.gd`
size: XL
gate: owner

**Owner's answers, 27 December, evening:** Castle houses: no turret, a roof all of stone. The desert look, with the adobe houses in it, has the owner's yes. The parked adobe and castle houses were merged on branch `w3-lights` the same evening.
fetch: `art docs/art assets/rendered`

**Goal** Every style and piece of the kit in the look the owner chose for all houses on 2026-12-25: "fine relief". That is finish B of S2-31: shapes, sizes and colours of kit v3, with the modelled faces of stone, plaster and timber (`M.face_stone`, `M.face_plaster`, `M.face_timber`).

**Read first** `w3 guide 6.2 6.6`. `w3 show S2-31` (its notes: how the house is made, what is left). `docs/art/building_kit_v3.md` 8.2 and 9.1.

**Steps**
1. Slim the approved timber house: 21,000 triangles with doors and windows, 14,000 allowed (chimney bricks take 4,700, slate edges come next). Before and after at phone size must look the same. Close the pixels of light between the ridge stones.
2. The whole timber set: walls, gables, footings, chimneys, roofs, porches, every id. Only faces the camera can see get stones. Doors and windows come from S2-35.
3. One sample house of each other style, in this order: fieldstone, log, sandstone, adobe, castle stone. Each goes to the owner beside the old kit's picture; its other pieces follow after the yes to it, and the next sample may be made meanwhile.
4. The second level for Medium, a fifth of the triangles. All kit pieces together at most 35 MB in the build.

**Checks**
- The owner's yes to each style, in `w3 note`. `ids.sh` IDS OK; the houses' tests; `kit_numbers.gd` run again.

---

### S2-40 Room for a street on the phone
needs: S2-25
owns: `scripts/world3d/quality_3d.gd`, `data/world3d/quality.json`, `scripts/world3d/perf_probe.gd`, `scripts/world3d/lab.gd`, `docs/plans/world_rebuild/measurements.md`
size: L
gate: -
fetch: `game`

**Goal** 60 steady on the owner's Pixel 8 with room left. Targets there, for the tavern: graphics at most 9 ms on High and 11 on Ultra, at most 2% late frames, 95% of the frames under 18 ms.

**Read first** `measurements.md`, above all the run of 2026-12-25 (second table). `w3 guide 8.4 8.5`.

**Steps**
1. Find the cause before curing. The figures say: script and graphics add up to 12 to 16 ms, yet 10 to 32% of the frames are late; a step held at 30 shows more graphics time than one at 60, so the phone changes its clocks and a time in ms means little without them. Suspects, in this order: frame pacing (Godot's Android setting for it, off or on, and which way), clocks and heat, graphics time that peaks in single frames.
2. The lab gets a test that runs one step for three minutes and prints each 20 seconds on its own (heat shows as a slope), and one that switches frame pacing. Late frames are printed with what happened in them.
3. What a pass costs: depth before colour, shadow map, transparent things, glow, the light grid. Turn each off once; the button "What costs" is there.
4. Then win room: shadows only from what throws a visible one and not every frame for things that stand still; second level of models by size on the screen; people beyond ten units lighter; things hidden by the roof not drawn; one material pass fewer where two do the same.
5. One run by the owner proves it: a single button, under four minutes. Ask through the coordinator.

**Checks**
- The targets on the owner's phone. A fresh reviewer sees no difference in four pictures, before and after. Notes in `measurements.md` say what each cure gained.

---

### S2-41 A curb along the town roads
needs: S2-04
owns: `scripts/world3d/kerb_3d.gd`, `scripts/world3d/kerb_lines.gd`, `scripts/dev/kerb_look.gd`, `scenes/kerb_look.tscn`, `data/world3d/kerb.json`, `tests/test_w3_kerb.gd`
size: M
gate: owner
fetch: `map art assets/rendered/kerb build/mockups/town_ground`

**Goal** The existing game's kerb in real 3D along every paved town road and round the grass islands.

**The owner's words** (2026-12-25): "Stairs approved. Paving approve, make sure there is a curb along town roads". "In general the previous kit had a good look to them, they just weren't 3d". (Earlier the kerb was for main streets only; these words are newer.)

**Read first** `w3 guide 1 6.6`. The old kerb: `tools/kerb4.py`, `scripts/world/settlement/island_kerb.gd`, `island_curve.gd`, `SettlementTown.street_kerbs`; its picture `build/mockups/town_ground/tier3b/crop_island_kerb_2x.png`.

**Steps**
1. Single stones, two courses, each with its own length, height, worn edge and one plain colour, as the approved stairs have it (S2-31). Straight, outer and inner corner, any curve, end, and a lowered stone where a door, a gate or a side path meets the road.
2. Laid from the layout's own lines, no gap at a corner. The paving runs up to the kerb on one side, grass or earth on the other: the ground (S2-38) needs the kerb's line for that.
3. One mesh a chunk, no picture of its own, at most 3,000 triangles in a chunk full of streets; a lighter level for Medium.
4. The owner sees it alone: old beside new, then a street by day and at night. Only after the yes it becomes a layer of `World3DView`.

**Checks**
- The owner's yes, written down with `w3 note`. A test: every border of a paved town road has a kerb or a lowered stone, and no gap wider than a joint. Smooth and blocky.

---

### S2-27 Any house from the kit
needs: S2-07, S2-09
owns: `scripts/world3d/kit_house.gd`, `scripts/world3d/kit_light.gd`, `tools/world3d/check_house.py`, `tests/test_w3_kit.gd`
size: L
gate: -
fetch: `code`

**Goal** `KitHouse` builds every building the generator makes, not only the tavern of stage 1, and one command judges it.

**Read first** `scripts/world3d/kit_house.gd` as built in S1-21. `BuildingKit.assemble`, `InteriorLayout.generate`, `InteriorView.floor_of`, `flight_pieces`. `GUIDE.md` 12.

**Steps**
1. Input is the settlement's own dictionary: pieces from `BuildingKit.assemble`, furniture from `InteriorLayout`, any side, any number of floors, all six styles. The hand-made plan file of the tavern goes.
2. Melting on a thread: one mesh per part and material. Measure the time to build one, on the phone too; aim: under 60 ms on the thread, under 2 ms on the main thread. Houses with the same pieces share the result.
3. Light: one focal lamp per room, the hearth before the lamps, and falling off, so tables near it do not bleach (the fault the reviewers named). Lamps are live and few: at most 6 a floor.
4. `check_house.py <type> [--seeds=5]`: for each seed closed and open, day and night, smooth and blocky; every seat, bed and station reachable; exactly one focal light per room; at most 40,000 triangles for a house and 80,000 for a hall; the critic's figures; one contact sheet. Ends in `HOUSE PASS` or names the seed.

**Checks**
- `check_house.py house blacksmith general_store --seeds=5`: HOUSE PASS. Fresh reviewer PASS on the sheet.
- Test `world3d: every building of a city has all its kit pieces` on seeds 7, 9, 12.

---

### S2-15 Houses in the running game
needs: S2-02, S2-06, S2-07, S2-27
owns: `scripts/world3d/set_layer.gd`, `scripts/world3d/set_node.gd`, `scripts/world3d/camera_rig_3d.gd`
size: L
gate: -
fetch: `map`

**Goal** Sets appear, open, close and hide others without a hitch.

**Read first** `Building.note_hero_cell`, `Building.hidden_indoors`. `SettlementStreamer.step` (budget). `GUIDE.md` 3.5.

**Heights** Finished buildings and the people in them stand 0.1 above the ground, houses from the kit at 0 (S2-04).

**Steps**
1. `SetLayer` makes a `SetNode` for each building item of S2-01 whose dictionary has `set`, and a `KitHouse` (S2-27) for every other; both have the same functions, so all below holds for both: request when its chunk loads, add one part a frame once ready, then its props, lamps and effects. Free it 8 cells after its chunk unloads.
2. Hero inside (`Building.note_hero_cell` tells which building and floor): that set opens, its neighbours that stand in front of the room (nearer to the camera and overlapping it on the screen) dissolve to 0.85.
3. Hero outside but behind a house: a soft hole of 2 units round him in roof and front, using the same per-pixel test as the trees.
4. **Framing.** Inside a set the camera eases (0.8 s) to a zoom that shows the whole room, but not less than 1.0, and its middle leans a third of the way from the hero to the room's middle. Outside it eases back to the player's zoom. A pinch or the +/- buttons win at once and stay until the hero leaves.
5. Night: fires B go out by household when its people sleep (`TownsfolkSchedule` knows), A goes down to 30% after midnight except in taverns, inns and smithies at work. Never all dark: at least one lit window per 12 cells of street.
6. No more than 20 finished sets and 40 kit houses stay in memory; print the texture memory in `PerfProbe`.

**Checks**
- Walking in and out ten times: longest frame under 25 ms on this PC, no missing part, no leftover dissolve.
- Pictures: hero behind a house, in the tavern, in the smithy with the tavern in front dissolved.

---

### S2-16 Things drawn over the world
needs: S2-12, S2-15
owns: `scripts/hero/hero.gd`, `scripts/combat/floating_text.gd`, `scripts/ui/hud.gd`, `scripts/world/lighting.gd`
size: M
gate: -
fetch: `game`

**Goal** Everything 2D that stays sits in the right place, and everything 2D that must go is gone.

**Read first** Which nodes are children of `Walker.visual`, and which effects are children of `WorldMap`: `SpellFx`, `MoveFx`, `FloatingText`, `Speech`, `SpellAura`, `TorchFlame`, `FishingLine`, `FishingShow`, `FoundFlourish`, `ItemPopup`.

**Steps**
1. Go through the list. For each decide by looking: stays 2D (text, bars, pop-ups, spell pictures until S5-22) or is hidden in the new view because 3D shows it (torch flame, additive light glows, 2D shadow, wading clip). Write the list with the decision into your proof.
2. Lifted actors (stairs, piers, upper floor): overlays follow the 3D head, not the 2D cell: offset = height x 39.19 px.
3. Tap on ground, person, house, plant: same cell as before. On a raised place use the 3D ray against the height map (`Ground3D.height_at`).
4. The minimap, map view and paper doll keep their 2D drawing.

**Checks**
- A 60-second recording at 5 pictures a second of the hero fighting a wolf, talking, picking up an item and casting a spell (`--view3d=1` with the demo options): text and effects sit on the actors in each picture.
- `check.ps1` passes.

---

### S2-17 Doors
needs: S2-15, S2-35
owns: `scripts/world/settlement/door_node.gd`, `scripts/world3d/door_3d.gd`
size: M
gate: -

**Owner's answers, 27 December, evening:** The doors' look has the owner's yes ("Doors look good"). Left: the timber door is missing its steps (S2-35).
fetch: `art`

**Goal** Real doors that swing for whoever passes.

**Read first** `scripts/world/settlement/door_node.gd`, `door_state.gd`.

**Steps**
1. The leaves are there (S2-30). The set's json names the kind per door; for a house from the kit `kit.json` does.
2. `Door3D` reads the `DoorState` of the `DoorNode` (which stays, without drawing) and turns the leaf.
3. An open street door lets light out: tell `LampKeeper` to switch the spill between 15% (closed) and 100% and `LightGrid` to open the wall there.

**Checks**
- Night pictures: door closed (thin line of light), open (light on the street). A townsperson passes without the leaf cutting through him.

---

### S2-18 The test street
needs: S1-18, S2-07, S2-08, S2-25, S2-27, S2-32, S2-34, S2-37, S2-39, S2-40, S2-42
owns: `scripts/dev/street_3d.gd`, `scripts/main.gd`
size: M
gate: -
fetch: `map`

**Goal** A place in the running game where the new sets stand, before the town generator knows them.

**Read first** `HeightDemo.stamp(generator)` in `scripts/world/height_demo.gd` (how a test patch is put into the world before the map exists). `Interiors.register`, `activate`. How `SettlementStreamer._setup_npcs` makes townsfolk. `Hero.service_building`.

**Steps**
1. `Street3D.stamp(generator)` for `--start=street3d`: a flat meadow 60 x 40 near the start city, no trees. A street 5 wide from east to west, a small square with the well at its west end.
2. Five buildings: the finished tavern (door S, `SetCatalogue.building_dict`), and from the kit the store (door S) beside it, smithy (door N) and a two-storey house (door N) on the south side, a cottage with its door to the east at the square. Their sizes come from `SETS.md`. So finished and kit stand side by side.
3. Put their rects into the generator's structures (`set_structure_cells` for walls and floor as the settlement does), register them with `gen.interiors`, activate them when near, and send the item signals of S2-01.
4. Twelve townsfolk: 6 patrons and staff in the tavern, a smith at the forge, a keeper in the store, four walking between benches, well and doors with plain `Npc` specs.
5. Lamps, trees, stalls and props placed by hand in a json (`data/world3d/street3d.json`) with rule 1 in mind: the tavern door is the brightest thing on the street.

**Checks**
- `--view3d=1 --start=street3d --nosave` runs five minutes without an error; the hero walks into each house, up the stairs and out again by tapping.

---

### S2-19 Life in the street
needs: S1-18, S2-18, S2-11, S2-29, S2-36
owns: `scripts/world3d/fx_3d.gd`, `scripts/world3d/ambient_life.gd`, `data/world3d/ambient.json`
size: M
gate: -
fetch: `map`

**Goal** Rule 7: something moves in every view.

**Read first** `GUIDE.md` 6.1. Task S1-13.

**Steps**
1. Outdoor kinds: falling leaves, birds that rise when the hero comes near (8 simple flapping cards), a cat on a wall, smoke from chimneys bending with the wind, swinging signs and lanterns (vertex shader), cloth on stalls and lines, moths at lamps by night, dust by day, ground mist at dawn (two large soft planes low over the ground, faded where they meet it; quality Medium and up).
2. `AmbientLife` keeps at most 12 of these near the screen, chosen by place, hour and weather from `ambient.json`.
3. All of it is view only: no effect on the game, seeded, freed with the view.

**Checks**
- Ten pictures half a second apart: a difference picture shows movement in at least three separate parts of the screen, day and night.
- At most 25 more draw calls, script under 0.4 ms.

---

### S2-20 Pictures of places, and the day limits
needs: S1-18, S2-18
owns: `tools/world3d/shots3d.gd`, `data/world3d/shots.json`, `tools/world3d/critic.gd`
size: M
gate: -
fetch: `game`

**Goal** One command that photographs all important places the same way each time, and judges them.

**Read first** `tools/render_shots.py`, `tools/world3d/critic.gd`, `GUIDE.md` 8.1.

**Steps**
1. `shots.json`: sets of shots `{set, name, seed, start or cell, hour, zoom, inside}`. First set `stage2`: street at 8, 12, 19 and 22 o'clock; tavern, smithy, store and cottage inside at 21.
2. `shots3d.gd -- --set=<name> [--only=<shot>] --out=build/world3d/shots`: starts the game once per seed, moves the hero, sets the hour, waits for `view_ready` and 1.5 s, writes 720 x 1280 PNGs without the HUD, then a contact sheet.
3. `--judge` runs the critic over the results, night limits after 20 and before 6, day limits else, and prints PASS or FAIL per picture.
4. Day limits: take the eight best day pictures (as chosen by a fresh reviewer from twenty different views of the street) and the four worst; set the limits so the best pass and at least three of the worst fail. Write numbers and pictures' names into the comment in `critic.gd` and into `GUIDE.md` 8.1.

5. **Both styles.** `--voxel=0,0.0625` takes every picture smooth and blocky and judges both; the limits are set on smooth ones, and `repeat` may be 0.05 higher when blocky. The sheet puts the two side by side.

**Checks**
- `shots3d.gd -- --set=stage2 --judge`: 8 pictures in both styles, all PASS (else fix the street, not the limits).
- The whole run takes under two minutes.

---

### S2-21 Quality steps in the game
needs: S2-04, S2-15, S1-15
owns: `scripts/world3d/quality_3d.gd`, `data/world3d/quality.json`, `scripts/ui/hud.gd`
size: M
gate: -
fetch: `game`

**Goal** The graphics slider of the game drives the whole new view.

**Read first** `scripts/ui/hud.gd` round `QUALITY_TIERS`. `GUIDE.md` 8.5.

**Steps**
1. The slider calls `Quality3D.apply` live. New setting "New 3D world" (on or off, needs a restart).
2. **Block size** (owner, 2026-12-25: "Make it a slider"): a slider of its own, apart from the character quality slider, which stays as it is. Stops of `w3_voxel`: 0 (far left, smooth, the start value), 0.03, 0.0625, 0.125 (blocky). It works live on buildings, ground, plants and things; people, animals and enemies stay smooth. The quality steps never move it.
3. First start: choose a step from the phone (memory, GPU name, a 3-second hidden measurement on the loading screen), stored once; the player's own choice wins for ever.
4. If the frame rate stays under 80% of the goal for 20 seconds, lower only the 3D scale in steps of 5% down to the next step's value; raise it again after a minute of room. Never touch other settings by itself.

**Checks**
- All six steps on the test street: six pictures side by side; the light looks the same in all, only sharpness and extras differ.
- The street at all four stops of the block size, day and night: reviewer PASS; the frame rate is the same within 5%. The choice survives a restart.
- `check.ps1 -Only "setting,hud,world3d"` passes.

---

### S2-22 The street on the phone
needs: S2-13, S2-17, S2-19, S2-20, S2-21
owns: `docs/plans/world_rebuild/measurements.md`
size: M
gate: -

**Owner's answers, 27 December, evening:** The test build goes to GitHub as a private draft (a draft release).
fetch: `game`

**Goal** Outdoor numbers, with the real game running underneath.

**Read first** Task S1-17, `GUIDE.md` 8.4.

**Known to be over the limit** (S2-36, 2026-12-27; seed 7, home city, Medium, 1080x1920, 11 h, HUD off): with the approved plants at house walls, cell 24,30 has 180,781 triangles and 106 draws, cell 50,4 has 184,568 and 118; allowed are 180,000 and 120. The plants are 38,272 and 39,464 of them, 6,000 and 14,000 more than before. A frame changes by up to 25,000 as townsfolk walk: measure a few times. The owner approved the look as it is, so win the room elsewhere; thin the plants only with the owner's yes.

**Since then** (S2-41, `b00b308e`, 2026-12-27; same place, hour and step): houses' shadows, stalls, kerbs and lawns are drawn without what nobody sees, 8,000 to 10,000 triangles less in a street, same picture. Measured after it, once the street had settled: cells 24,30, 50,4 and 50,-28 still have 190,000 to 195,000 triangles (yards and lampposts came in between); one guard walking through adds 11,000. Tried and given up: hidden faces of closed houses (300 a house), leaving out a horse at the picture's edge (one pixel of it is seen). The owner asked how far they are over: about 10,000 to 15,000 of 180,000. Next ideas, in order: fewer triangles for people far from the hero, plainer yard things (`st_<name>_lo`), the plants. `handover/2026-12-27/rooms_and_decor.md` has more.

**Steps**
1. Build the game with the new view behind a developer option under its own package name. Phone as in S1-17.
2. Measure on the test street, all steps: standing in the square, walking the street, in the tavern with patrons, at noon and at 22 o'clock, smooth and at block size 0.0625; ten minutes for heat (this also stands in for the heat run that stage 1 left open).
3. Fix what is over budget, the biggest first, and measure again. Usual order: transparent layers, shadow distance (20 units are enough), number of animated people, glow, ground shader (drop the second scale on Low and Med-Low).

**Checks**
- `measurements.md` has the table for the street. The flagship columns meet 8.4, or the coordinator has told the owner by how much they miss it.

---

### S2-23 The owner sees the street
needs: S2-22
owns: `docs/plans/world_rebuild/measurements.md`
size: S
gate: owner
fetch: `plan`

**Goal** A yes to spend stage 3.

**Read first** `GUIDE.md` 10.

**Steps**
1. `check.ps1 -Full` on `world3d`; merge the newest `main` into it first and settle conflicts.
2. Send the owner: the contact sheet of S2-20, a 30-second recording of the hero walking from the square into the tavern at dusk, the phone numbers, the time measured for kit pieces (S2-09, S2-10), and the time and usage stage 3 will take at that rate.
3. Ask: go on, and what to change in look, brightness, size of people, zoom. Then ask whether the other taverns and inns, planned with upper floors in `SETS.md`, should have one floor like `tavern_hearth`, before S3-14 and S3-15.
4. Write the answers into `GUIDE.md` 1.

**Checks**
- `check.ps1 -Full` passes. The answers stand in `GUIDE.md`.
