# Stage 1: one tavern, on the phone

**Result:** the tavern `tavern_hearth` stands in Godot with real light. The hero walks in, the roof opens, day turns into night. A second version of the same tavern stands beside it, put together from 3D kit pieces by today's generator. Both have been measured on the owner's phone. The owner has compared them, and the smooth with the voxel look, and has chosen.

**The point of this stage** is to find out early whether the look and the speed are right. Nothing in the running game changes; everything happens in a separate lab scene.

**Side by side:** S1-02, S1-03, S1-04 and S1-19 can run together after S1-01. The engine tasks (S1-08 to S1-11) can start with the toy room before the tavern is finished. The kit pieces (S1-20) can be made at the same time as the tavern.

**Needed from the owner:** a yes to start; the NVIDIA driver update if possible; for S1-17 the phone connected with USB debugging on.

---

### S1-01 Branch, folders and shader globals
needs: -
owns: `project.godot`, `shaders/world3d/*`, `scripts/world3d/iso3d.gd`, `tests/test_w3_core.gd`, `export_presets.cfg`
size: S
gate: -

**Goal** The place where everything else goes, and the space maths under test.

**Read first** `GUIDE.md` sections 2, 3.2, 4. `reference/iso3d.gd`.

**Steps**
1. Ask the coordinator to confirm the owner's yes for stage 1, and that this plan folder is committed on `main` (the coordinator commits only `docs/plans/world_rebuild/`, nothing else that lies around; without it the worktrees have no guide). Make the branch `world3d` from `main` in its own worktree (`git worktree add A:/IdleRealm-world3d -b world3d main`). Do not touch the main checkout.
2. Make the folders `scripts/world3d/`, `shaders/world3d/`, `assets/world3d/{sets,pieces,library,fx}/`, `data/world3d/{sets,pieces}/`, `tools/world3d/{sets,pieces,setkit}/`. An empty folder needs no file in git; make each with its first content.
3. Copy `reference/iso3d.gd` to `scripts/world3d/iso3d.gd`; copy `set_lit.gdshader`, `light_grid.gdshader`, `w3_actor.gdshaderinc` to `shaders/world3d/`.
4. Add the `[shader_globals]` block from `GUIDE.md` section 4 to `project.godot`. For `w3_grid` leave the value empty.
5. In `export_presets.cfg` add to `include_filter`: `data/world3d/*.json, data/world3d/sets/*.json, data/world3d/pieces/*.json, assets/world3d/sets/*/*.json`.
6. Write `tests/test_w3_core.gd` in the manner of `tests/test_big_taverns.gd` (an `_init(runner)` and one function per test) and register it in `tests/run_tests.gd`. Tests: `world3d: cells and units agree` (cell to 3D and back for 20 cells, also with an origin of (-150000, 20000)), `world3d: the camera agrees with the 2D view` (for 20 cells, the 2D place `((x - y) * 32, (x + y) * 16)` equals the projected 3D place to 0.01 px; do the projection by hand from the rotation in section 3.2, since the test runs headless).

**Checks**
- `powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Only "world3d"`: 2 passed.
- `powershell -ExecutionPolicy Bypass -File tools\check.ps1`: passes; the game itself is unchanged.
- `git diff --stat main` shows only the owned files and `tests/run_tests.gd`.

---

### S1-02 The texture library
needs: S1-01
owns: `tools/world3d/library.py`, `assets/world3d/library/*`
size: L
gate: -

**Goal** 64 seamless surfaces in two pictures, painted-looking, that make every later set look good.

**Read first** `GUIDE.md` 5.2 (the layer table) and 6.2. `reference_art/tavern/` (look at two pictures for how wood, plaster and stone are painted). `tavern.py`, function `mat` and the material list, for the colours that worked.

**Steps**
1. Write `tools/world3d/library.py`, run by Blender's Python (`A:\Tools\blender\5.3\python\bin\python.exe`, numpy only) for noise-made tiles. Where real shapes make it better (stone courses, planks, slates, thatch, cobbles) model a small patch that repeats at its edges and bake its height with Blender instead (`blender -b --python library.py -- --bake=<layer>`).
2. For each layer make a height field first (512 x 512, wrapping at the edges: use periodic noise, and place stones and boards on a torus). From it get: normal (x, y), cavity (blurred height minus height, 0 to 1), roughness (by material, a little higher in the cavities).
3. Colour: at most five tones of one hue per layer, chosen by height and a slow noise; dark in the joints; a light worn edge on the upper side of boards and stones. Average brightness between 0.35 and 0.6 so the vertex tint can work in both directions. Layers 61 to 63 are plain white with a soft vertical gradient.
4. Write each tile into its place: layer n is column `n % 8`, row `n / 8`, in `library_albedo.png` (RGB) and `library_nrm.png` (R normal x, G normal y, B roughness, A cavity). Exactly 4096 x 4096.
5. Copy `reference/library_import.txt` beside each as `library_albedo.png.import` and `library_nrm.png.import`, then run Godot `--headless --path . --import`.
6. Make a contact sheet `build/world3d/library.png`: every layer drawn 2 x 2, so seams show.
7. Look at the sheet. Redo the layers that look like noise instead of material. The important ones, in order: 9 oak, 0 plaster, 2 fieldstone, 10 floor planks, 14 slate, 20 cobbles, 28 turf, 16 thatch.

**Checks**
- Seams: the script compares each tile's first and last column and row; the mean step across the edge is no larger than 1.3 times the mean step inside. It prints `SEAMS OK 64`.
- Godot: `load("res://assets/world3d/library/library_albedo.png")` is a `CompressedTexture2DArray` with 64 layers (a small `--script` prints it).
- A fresh reviewer names the material of 12 randomly chosen tiles from the contact sheet; at least 10 right.

**Traps** A `.blend` file inside the project stops the import. Keep all .blend files in `build/world3d/`.

---

### S1-03 The set kit
needs: S1-01
owns: `tools/world3d/setkit/*`
size: L
gate: -

**Goal** The modelling words every set script uses, so a set is a page of placement, not geometry.

**Read first** `tavern.py` in this folder from top to bottom: it has working versions of most helpers. `GUIDE.md` 3.4, 3.5, 5.1, 6.1, 6.3.

**Steps**
1. Make the package `tools/world3d/setkit/` with `core.py`, `build.py`, `furniture.py`, `clutter.py`, `outside.py`. Take the helpers from `tavern.py` (`mat`, `emat`, `boxm`, `box`, `beam`, `lathe`, `rock`, `stonewall`, `slates`, `barrel`, `table`, `candle`, `fire` and the rest) and change them as follows.
2. **Game axes.** Every helper takes game coordinates: x along the street, h up, z towards the street. `core.py` turns them into Blender's (x, -z, h) in one function, `P(x, h, z)`. No other file may write a Blender coordinate.
3. **Parts.** `with part("in_furniture"):` puts everything made inside it into the collection `part_in_furniture`. Names outside the table in `GUIDE.md` 3.5 raise an error.
4. **Materials.** `M.oak`, `M.plaster` and so on are Blender materials with the properties `layer` and `tint`, named after the table in 5.2. Each object gets a small random tint (plus or minus 8% brightness, 2% hue) from the set's seed. UVs: box projection in units, wood grain along the longest side, a random offset per object.
5. **Lights.** `lamp("A", at, power, colour, size)` makes an area or point light called `A.<n>` and notes it for the json; `glow("A")` gives the material `emit_A` on layer 61 (62 for B, 63 for C). `sun()` makes the light `SUN` with the direction (0.45, -0.77, 0.45) in game axes.
6. **Set object.** `S = Set("tavern_hearth", 18, 12, storeys=2, seed=1)` holds the plan (`S.solid`, `S.furniture(...)`, `S.door`, `S.spill`, `S.fx`, `S.prop_slot`, `S.sign`, `S.skins`) and writes `data/world3d/sets/<id>.json` in the format of 5.1. A furniture call places the model **and** the plan entry, so they can never disagree.
7. **Triangle care.** Small round things have 8 sides, large ones 12 to 16; bevels only on edges longer than 0.4 units; backs and undersides that the camera never sees (north and west faces outside, undersides of floors) are deleted by `core.trim_unseen()` at the end. `S.count()` prints triangles per part.
8. **Furniture list:** every tag in `data/settlement/furniture.json` gets a function with the same name and the size given there. Where `MODELS.md` has a model for it, the function places that model; else it is made here. First the ones a tavern needs; the others come with the sets that use them.
9. Test scene: `python tools/world3d/setkit/demo.py` through Blender makes one small room with one of everything and a contact picture.

**Checks**
- The demo room bakes with `reference/bake_set.py` at 256 px and ends in `BAKE OK`.
- `data/world3d/sets/` receives a json that loads, with `solid` rows of equal length.
- The contact picture shows every helper upright, on the floor, textured, none black or pink.

**Traps** `tavern.py` was written for a look picture and is heavy. Watch `S.count()`: a mug has at most 120 triangles, a chair 200, a table 300.

---

### S1-04 The bake tools and one command to build a set
needs: S1-01
owns: `tools/world3d/bake_set.py`, `tools/world3d/bake_piece.py`, `tools/world3d/build_set.py`, `tools/world3d/look.py`
size: M
gate: -

**Goal** `build_set.py` does everything between a set script and files in the game.

**Read first** `reference/bake_set.py` and `bake_piece.py`, `render.py` (the camera of the proposal pictures), `GUIDE.md` 7.

**Steps**
1. Copy both bake tools to `tools/world3d/` unchanged.
2. `build_set.py <id> [--plan=front|back] [--quick] [--bake] [--data]`, run by the system Python, starts Blender with the set script and saves `build/world3d/<id>/<id>_<plan>.blend`.
3. `--quick`: `look.py` opens the .blend and renders four pictures at 540 x 960 with the game's camera (rotation as in 3.2, orthographic), 16 samples and denoising: `closed_day`, `closed_night`, `open_day`, `open_night`. Night: sky (0.10, 0.14, 0.26), moon weak and blue, fires on. Day: sky (0.35, 0.42, 0.55), sun (1.3, 1.15, 0.9), fires at a quarter. "Open" hides `roof*`, `front*` and `up_*`. The camera centres on `focal` for the open pictures. Goal: all four in about a minute.
4. `--bake`: runs `bake_set.py` for each plan with the size from the table in 6.3 (512, 768, 1536, 2048 by a `res` entry in the set), 64 samples, into `assets/world3d/sets/<id>/`. The log goes to `build/world3d/<id>/bake_<plan>.log`.
5. Write the `.import` files next to the pictures: `_a`, `_b`, `_m` as `CompressedTexture2D`, VRAM compressed, mipmaps on, no sRGB change, filter on. Then run Godot's `--import`.
6. Time one full bake of the toy room at 512, 768 and 1536 px with 64 samples. Put the three times into `GUIDE.md` 2.4 (ask the coordinator) and into your proof. If Blender offers OptiX or CUDA on this PC, time that as well and use the faster.

**Checks**
- `python tools/world3d/build_set.py toy --quick` gives four pictures; `--bake` ends in `BAKE OK`.
- Loading the toy in Godot shows the same light as `reference/proof/proof.png`.
- `git status` shows no .blend file in `assets/`.

**Traps** The stored numbers are square roots. If the import treats the pictures as sRGB, dark parts come out wrong: compare one pixel with the PNG.

---

### S1-19 The owner's models, made light
needs: S1-01
owns: `tools/world3d/model_in.py`, `tools/world3d/library_models.py`, `tools/world3d/models.json`, `tools/world3d/convert_models.py`, `assets/world3d/library/models_*`, `CREDITS.md`
size: L
gate: -

**Split on 2026-12-24.** Only the 31 tavern models of `models_in` were in git when this was done; the other 60 are task S1-23.

**Goal** All 91 models ready to be placed by one word in a set script.

**Read first** `MODELS.md`, all of it. `reference/model_in.py`, `reference/library_models.py`. `reference/proof/room.py` (how a tile's place gets into the UVs).

**Steps**
1. Copy both tools to `tools/world3d/`. Write `models.json`: every row of the three tables in `MODELS.md` with source, id, size, triangles, tile, turn, tilt, floor cut, in the table's order. Four ids of 256 share a layer.
2. `convert_models.py [--only=id,id]` runs `model_in.py` for each, two at a time, into `build/world3d/models/`, and prints one line per model. The palms run alone at the end.
3. Make a contact sheet from the game's angle, each model beside a grey person of 1.65 units, all at `front = S`. Compare it with `models.png` in this folder. Correct in `models.json`: fronts marked `?`, sizes that look wrong beside the person, slabs, stray bits, holes.
4. Pack the arrays with `library_models.py`: `models_in`, `models_out`, `models_big` (`--tile=1024`) into `assets/world3d/library/`. Import like the library (`library_import.txt`; for `models_big` set both `slices` to 4).
5. Keep the light meshes as one file, `build/world3d/models/all.blend`, made again by one command (`convert_models.py --all`), because .blend files are not in git. The set kit loads from it.
6. `setkit.place("chair", at=(x, h, z), turn=90, tint=...)` puts a copy into the current part's twin (`in_furniture` becomes `in_furniture_m`) with the layer and UV shift from the array's json. If S1-03 is not finished, write this as `setkit/models.py` and tell its agent.
7. Pieces placed outdoors many times also go through `bake_piece.py` later (S2-11), from the same file.
8. `CREDITS.md`: one entry for the group (TRELLIS, MIT licence, from the owner's pictures).

**Checks**
- `MODEL OK` for all 31 of `models_in`.
- `ARRAY OK` for `models_in`; Godot loads 64 layers.
- The contact sheet has no model lying down, floating, full of holes, or the wrong size. A fresh reviewer agrees.

**Traps** Read from `A:/IdleRealm/3d assets/...` only; the owner works in that folder. Blender needs up to 3 GB for the palms.

---

### S1-23 The other 60 models, made light
needs: S1-19
owns: `tools/world3d/models.json`, `assets/world3d/library/models_out*`, `assets/world3d/library/models_big*`
size: M
gate: -

**Goal** The owner's market, farm, trade, graveyard, mine and desert models as ready as the tavern's.

**Read first** S1-19 as built. `MODELS.md`.

**Steps**
1. The files are on the owner's PC in `3d assets/` and not in git. Run this task there, or after the owner has added them.
2. `convert_models.py --all`, the contact sheet, `--pack`, as in S1-19 steps 2 to 5, for `models_out` and `models_big`.

**Checks**
- `MODEL OK` for at least 57 of 60; the rest are named in the proof with the reason.
- `ARRAY OK` for both; Godot loads 64 and 16 layers.
- A fresh reviewer agrees with the contact sheet.

---

### S1-05 The tavern
needs: S1-02, S1-03, S1-04, S1-19
owns: `tools/world3d/sets/tavern_hearth.py`, `data/world3d/sets/tavern_hearth.json`
size: XL
gate: owner

**Goal** The picture that decides the project: a room as good as the references.

**Read first** `MODELS.md`, and `reference/proof/room_night.png`: that room took a few minutes to place and shows what the models give for free; the walls, floor, beams, clutter and light are what you add. `SETS.md` (rules, `tavern_hearth`). `GUIDE.md` 6 and 7. All pictures in `reference_art/tavern/`; for each, write down what the focus is, what frames it, and five small things in use. `tavern.py` as the starting point. The entry `tavern` in `data/settlement/building_types.json`. `tests/test_big_taverns.gd` (what a taproom must hold).

**Steps**
1. Draw the front plan as text, 18 x 12: taproom 12 x 10, bar along the north wall with four stools, closed on every side with a swinging door as high as the counter, hearth in the middle of the west wall, booths tight in the corners and one on the kitchen's low wall, three round and three small tables in the middle, kitchen and a small store room (all casks and boxes) in the north-east, L stair in the corner. Check every path by hand.
2. Build in this order and take a quick look after each: (a) floor, back walls, hearth and its light; (b) beams, posts, half wall, stair; (c) bar, booths, tables, casks, with the owner's models: `fireplace`, `bar_straight`, `bar_corner`, `stool`, `booth`, `table_round`, `table_gambling`, `chair`, `shelf_bottles`, `bookshelf`, `lantern_wall`, `tapestry`, `floor_light`, `clock`, `portrait_man`, `skull_mounted`; (d) clutter; (e) front wall, upper storey, roof, chimney; (f) step, lantern, bench and barrels outside.
3. After (a) the picture must already work: a hearth glowing on stone, the far corner dark. If it does not, fix the light before adding anything.
4. The room's detail: ceiling beams with mugs and herbs at the back only (so they never hide people), uneven plaster with timber frame, flagstones round the hearth and planks elsewhere, a rug, coats, a map, a shelf of bottles with a lamp behind them, wood by the fire.
5. Lights: hearth A (the winner), two bar lamps and one candle per table B (weak), one small lantern on the stairs B. Two spills: door and the window beside it.
6. Prop slots: each table top, the bar top, the shelves, the mantel, two floor corners.
7. Upper storey from outside only in this stage (`up_front`, `up_base`, `roof_0` to `roof_7`); `up_in_*` with three guest rooms and a landing, simply furnished.
8. Run the critic on the open night picture. Have a fresh reviewer compare it with the references. At most three rounds.
9. Back plan: the door goes to the north wall where the bar ends; the bar moves one bay east. Quick look.
10. Send the owner four pictures (`open_night`, `closed_night`, `open_day`, and a second `open_night` zoomed in on the hearth) next to `reference_art/tavern`'s Firefly's Rest. Ask: is this the look?

**Checks**
- `critic.gd -- --kind=night open_night.png`: PASS on every figure.
- `S.count()`: at most 60,000 triangles, 22,000 from outside, at most 8 parts from outside.
- The reviewer's list of faults is empty or answered.

**Done when** the owner has said yes in their own words.

---

### S1-06 The set gate and the critic
needs: S1-04
owns: `tools/world3d/check_set.py`, `tools/world3d/critic.gd`
size: M
gate: -

**Goal** PASS or FAIL for a set, so nobody has to judge what a script can.

**Read first** `GUIDE.md` 8.1, 8.2, 6.3, 6.4. `reference/critic.gd`.

**Steps**
1. Copy `reference/critic.gd` to `tools/world3d/critic.gd`.
2. Write `check_set.py <id> [...]|--all` with the system Python (plain json and struct; read the .glb's json chunk for triangle counts and names). One line per rule of 8.2: `PASS triangles 48211 of 60000` or `FAIL ...`; the last line `GATE PASS` or `GATE FAIL (n)`; exit code 1 on failure.
3. Walkability: flood fill over `solid` minus blocking furniture from `inside`. A piece blocks unless its role is `seat` or its tag is a carpet or banner (the same rule as `Interiors.blocks`).
4. Make three broken copies of the toy's json in a temporary folder (a blocked seat, a missing station, a wrong row length) and see that each fails.

**Checks**
- The toy passes; the three broken copies fail with the right line.
- The critic gives `reference_art/tavern`'s Firefly's Rest a PASS and `docs/plans/world_rebuild`'s figures in 8.1 within 0.03.

---

### S1-07 The tavern baked
needs: S1-05, S1-06
owns: `assets/world3d/sets/tavern_hearth/*`
size: M
gate: -

**Goal** Both plans with their stored light, in the game's folder.

**Read first** `GUIDE.md` 7 steps 7 to 10.

**Steps**
1. `python tools/world3d/build_set.py tavern_hearth --bake --data` in the background, log to a file. Nothing else heavy beside it.
2. When done: `python tools/world3d/check_set.py tavern_hearth`.
3. Look at each `_a`, `_b`, `_m` picture once at a quarter of its size: smooth, no black islands, no speckles.
4. Note the time of the bake and the size of the files on disk and after import (the sum of its files in `.godot/imported/`).

**Checks**
- `BAKE OK` twice, `GATE PASS`.
- The proof names: minutes per plan, MB in the repository, MB imported. Compare with the plan's figure for a hall: 14 MB in the APK with ordinary compression (4.9 models, 9.4 light). The coordinator corrects the table in `GUIDE.md` 8.4. If the total comes to more than 1.3 GB, stop and tell the coordinator. Look at the dark tones of the light pictures with ordinary and with fine compression side by side; take fine only where bands can be seen.

---

### S1-08 Sets in Godot
needs: S1-01, S1-04
owns: `scripts/world3d/set_library.gd`, `scripts/world3d/set_node.gd`, `scripts/world3d/set_probes.gd`, `tests/test_w3_sets.gd`
size: L
gate: -

**Goal** Two classes: one that loads sets, one that shows a set and opens it.

**Read first** `reference/proof/t.gd` (it does all of this by hand for the toy), `reference/set_probes.gd`, `reference/set_lit.gdshader`. `GUIDE.md` 3.4, 3.5, 5.1, 9.

**Steps**
1. `SetLibrary` (static): `info(id) -> Dictionary` (the json), `request(id, plan)` (threaded load of the glb and its pictures), `ready(id, plan) -> bool`, `parts(id, plan) -> Array[Dictionary]` (`{name, mesh}` from the glb, once). Keep the last 12 sets; free older ones that no node uses.
2. `SetNode extends Node3D`: `setup(id: String, side: String, cell: Vector2i, seed: int)`. `side` is S, E, N or W: plan and swap from 3.4. Its place is `Iso3D.at(cell)` for the rect's north-west corner, less half a cell on both axes (a set's origin is the corner, not the cell's middle).
3. One `ShaderMaterial` per set and plan for all parts; per-node values (`dissolve`) as instance uniforms with `set_instance_shader_parameter`. Uniforms: `light_a`, `light_b` (`_m` when swapped), `range_a`, `range_b`, `lib_albedo`, `lib_nrm`, and `use_skin` with `skin`.
4. `open(state: String)` with `"closed"`, `"in"`, `"up_in"`: `step(delta)` moves each part's `dissolve` to its goal as 3.5 says; a part at 1 has `visible = false`; a part at 0 has no dither cost.
5. `flicker`: `fire_a`, `fire_b`, `fire_c` = colour x power x (1 + noise(time, lamp seed) x flicker), noise from a sum of three sines at 1.7, 4.3 and 9.1 Hz. Fires marked `always` burn by day at 60%.
6. Install `set_probes.gd`. Test the swapped reading, which nobody has looked at yet: for the toy, `read(p, tones, false)` at a place in the unswapped room equals `read` for the swapped one with x and z of the directions exchanged. Put that into a test.
7. Tests (`tests/test_w3_sets.gd`, registered): `world3d: a set's sides` (door cell and outside cell for S, E, N, W land where the json says), `world3d: probes in a swapped set`, `world3d: parts open and close` (names to states, without rendering).

**Checks**
- `check.ps1 -Only "world3d"` passes.
- A small scene with the toy as S and E looks like `reference/proof/proof.png`.

**Traps** Godot allows 16 instance uniforms per mesh. Keep per-building values in the material, not per part.

---

### S1-09 The lab scene
needs: S1-08
owns: `scenes/world3d_lab.tscn`, `scripts/world3d/lab.gd`, `scripts/world3d/camera_rig_3d.gd`
size: M
gate: -

**Goal** One scene to look at anything we make, on PC and phone.

**Read first** `scripts/main.gd` around the line `ArtScale.zoom` (the game's zoom and camera smoothing), `reference/proof/t.gd`.

**Steps**
1. `CameraRig3D extends Node3D`: owns the `Camera3D`; `follow(cam: Camera2D)` places it with `Iso3D.aim` from the middle of the screen (`get_viewport().get_canvas_transform().affine_inverse() * (visible size / 2)`) and the zoom. In the lab a plain `Camera2D` on a target node with the game's smoothing (6) and zoom does the leading.
2. `lab.gd`: a flat ground 40 x 40 with `set_lit` (`stored = false`, cobble layer 20 near the set, turf 28 further out), one `SetNode` chosen with `-- --set=<id> --side=S`, and buttons big enough for a thumb: hour slider, open or closed, next set, side, voxel (off, 0.03, 0.0625, 0.125), quality step.
3. `--shot=<file> --hour=22 --open=1 --seconds=2` takes one picture and quits.
4. The lab works with the toy first; the tavern drops in when S1-07 is done.

**Checks**
- `--shot` pictures at hours 12 and 22, open and closed, at 720 x 1280: four files, none black.
- Moving the target: 3D ground and a 2D test diamond drawn at the same cell stay together to half a pixel (compare two pictures).

---

### S1-10 The hours of the day
needs: S1-09
owns: `scripts/world3d/sky_clock.gd`, `data/world3d/light.json`, `tests/test_w3_light.gd`
size: M
gate: -

**Goal** Light that moves through the day, and the camera's film look.

**Read first** `GUIDE.md` 3.3, 5.5, 6.1. `scripts/world/lighting.gd` and `hero.life.night_amount()` (how the 2D game knows it is night).

**Steps**
1. `light.json` with the eight moments of 5.5. Start values (sky; sun or moon; lamps): dawn (0.30, 0.30, 0.42; 0.9, 0.55, 0.35; 0.6), morning (0.34, 0.42, 0.55; 1.2, 1.05, 0.8; 0.15), noon (0.38, 0.45, 0.56; 1.35, 1.2, 0.95; 0.1), afternoon (0.35, 0.40, 0.50; 1.3, 1.05, 0.7; 0.15), golden (0.30, 0.30, 0.42; 1.4, 0.7, 0.3; 0.5), dusk (0.16, 0.18, 0.34; 0.35, 0.2, 0.25; 0.9), night (0.085, 0.12, 0.23; 0.10, 0.14, 0.26; 1.0), deep night (0.06, 0.09, 0.19; 0.08, 0.12, 0.24; 0.85).
2. `SkyClock extends RefCounted`: `at(hour: float) -> Dictionary` blends the two neighbours smoothly; `apply(d)` sets the globals `w3_sky`, `w3_sun`, `w3_sun_dir`, `w3_live_sun` with `RenderingServer.global_shader_parameter_set`, moves the `DirectionalLight3D` and sets the `Environment`.
3. The sun goes from low in the east over the upper left to low in the west; shadows always fall towards the lower right half of the screen (the art's rule: light from the upper left). Keep the azimuth between -60 and +30 degrees of the default direction.
4. `Environment`: filmic or AgX tone mapping, glow on (intensity 0.5, bloom 0.05, threshold 1.0), colour adjustment with a small lookup picture per moment (made by the script: lift blues at night, warm the lights at golden hour), background colour nearly black blue.
5. A soft dark edge as one full-screen `ColorRect` under the HUD (rule 3 of 6.1): 0 in the middle, 35% at the corners.
6. Tests: `world3d: the hours blend` (no jump larger than 0.05 between any two minutes, midnight joins up), `world3d: night is darker than day`.

**Checks**
- `check.ps1 -Only "world3d"` passes.
- A strip of eight lab pictures (toy or tavern, open) through the day, in one image. The critic passes the night one.

**Traps** Colours brighter than 2.0 are cut off by the Mobile renderer before glow: keep surfaces under 1.6.

---

### S1-11 The light grid
needs: S1-09
owns: `scripts/world3d/light_grid.gd`, `shaders/world3d/light_grid.gdshader`
size: M
gate: -

**Goal** Live flames that light the ground and stop at walls.

**Read first** `reference/light_grid.gdshader`, `reference/proof/t.gd` (how the two viewports take turns). `GUIDE.md` 3.3.

**Steps**
1. `LightGrid extends Node`: two `SubViewport`s of 128 x 128 with `use_hdr_2d`, each with a `ColorRect` using the shader; the picture of the last frame goes in as `prev`; the finished one becomes the global `w3_grid`.
2. The area is 24 x 24 units, centred on the hero, moved in whole texels. When it moves, `prev` is read shifted by the same amount, or the light swims.
3. Walls: an `Image` (one byte per texel) filled from rectangles in units; redrawn only when the area moves by more than 2 units or a door opens.
4. Lamps: `add(at: Vector2, colour: Color, reach: float, height: float) -> int`, `move`, `remove`. Up to 32; when more are near, the strongest at the hero win and the others fade over 0.3 s.
5. Update rate and size come from the quality step (8.5). At fewer than 60 a second keep the last picture.
6. In the lab: four movable lamps, walls of the toy or tavern, a torch on the target.

**Checks**
- A picture with a lamp behind a wall: the ground behind the wall is dark, the gap in the doorway lit.
- Walking 20 units: no flicker, no swimming (compare ten pictures: the lit floor beside a fixed lamp changes by less than 3%).
- The profiler on this PC shows less than 0.5 ms for the grid.

---

### S1-12 The hero inside the light
needs: S1-08, S1-10
owns: `scripts/world3d/actor_3d.gd`, `scripts/world3d/actor_rig.gd`, `shaders/world3d/actor_lit.gdshader`, `data/world3d/actors.json`
size: L
gate: -

**Goal** The existing 3D hero stands in the 3D world directly, lit by the room.

**Read first** `scripts/hero/hero_3d_sprite.gd`: `_load_rig`, `_make_socket`, `apply_look`, `_mount_glb_meshes`, `_apply_lit_material`, `set_facing`, `play_anim`, `_apply_sit_pose`. `shaders/hero3d_lit.gdshader`. `reference/w3_actor.gdshaderinc`.

**Steps**
1. Move the parts of `Hero3DSprite` that build the rig (skeleton, sockets, clips, outfit, hair, items, tints) into `ActorRig extends Node3D` **without changing them**: `Hero3DSprite` then contains an `ActorRig` inside its viewport and forwards its calls. The current game must look exactly as before.
2. `Actor3D extends Node3D`: `body` (an `ActorRig`), `cell_pos: Vector2`, `height: float`, `facing: int`; `step(delta)`.
3. `actor_lit.gdshader`: copy `hero3d_lit.gdshader`, remove its own key, fill and rim lights, include `w3_actor.gdshaderinc`: light = six probe directions weighted by the normal, plus the light grid at the feet, plus the live sun through `light()`. Keep the skin and metal treatment. Add a thin rim of light from the strongest probe direction so figures stand out from dark rooms (at most 20%).
4. `Actor3D` reads the probes at chest height when it has moved more than 0.25 units or the light changed by more than 2%, and glides to the new values over 0.15 s.
5. A soft round shadow under the feet (a dark disc in the ground shader or a small quad), stronger indoors where there is no live shadow.
6. Scale: the model's height gives 1.65 units. Facing 0 to 7 is W, NW, N, NE, E, SE, S, SW on screen; in 3D that is a turn of the model about y (work out one direction by eye, then the others are steps of 45 degrees).
7. In the lab: hero in common clothes, one in plate, one female outfit; buttons for walk, sit, stance.

**Checks**
- The existing hero tests pass: `check.ps1 -Only "hero3d,outfit"` (use the names that `--list` shows), and a picture of the running game before and after step 1 differs by less than 1% of pixels.
- Lab pictures: hero by the hearth (warm side towards the fire), in the far corner (dim, cool), outside at noon with a shadow.

---

### S1-13 Fire, smoke and dust
needs: S1-09
owns: `scripts/world3d/fx_3d.gd`, `shaders/world3d/fx_*.gdshader`, `assets/world3d/fx/*`
size: M
gate: -

**Goal** Things that move, cheaply.

**Read first** `GUIDE.md` 6.1 rule 7. `scripts/hero/torch_flame.gd` for the flame colours the owner has approved.

**Steps**
1. `Fx3D.make(kind, at, size) -> Node3D` from the set's `fx` list. Each kind is one quad or one `MultiMesh`, moved in the shader by `TIME`. No `GPUParticles3D` with collision, no script work per frame.
2. Kinds: `flame` (two crossed upright quads, noise scrolling upwards, white-yellow core to orange to nothing), `candle`, `embers` (24 points rising and dying), `hearth_smoke` (3 soft quads), `chimney_smoke` (8 quads, bends with the wind), `dust` (60 tiny points drifting in light shafts), `shaft` (a pale additive prism from a window, only by day or moon), `steam`, `sparks`, `moths` (4 points circling a lamp).
3. Flames brighten and shrink with the same noise as `fire_a` in `SetNode`, so the light and the flame agree.
4. All transparent things are small and few: at most 12% of the screen covered twice.

**Checks**
- A lab picture per kind on one sheet.
- With all kinds in the tavern, draw calls rise by at most 15.

---

### S1-14 Dressing the tavern
needs: S1-08, S1-07
owns: `scripts/world3d/pieces_3d.gd`, `tools/world3d/pieces/table_goods.py`, `assets/world3d/pieces/*`, `data/world3d/pieces/table_goods.json`, `data/world3d/dress.json`
size: M
gate: -

**Goal** The same room looks different in the next town, without a new bake.

**Read first** `SETS.md` 5. `GUIDE.md` 5.3. `reference/bake_piece.py`.

**Steps**
1. Pieces: from the owner's models `mug_empty`, `mug_full`, `plate`, `plate_pork`, `plate_chicken`, `platter_pig`, `bottle_wicker`; by script about 16 more: bowl, bread, cheese, candle stub, jug, books, dice, coins, cards, basket, apples, sack, small barrel, lute, cloak on a peg, flowers in a jar, cat asleep, map. At most 400 triangles each. Bake with `bake_piece.py`.
2. `Pieces3D` puts pieces into `MultiMesh`es per kind. Inside a set the light comes from the probes, read once per piece and passed as instance colour or custom data (average of the six directions, plus one warm direction), again when the hour changes by 10 minutes or a fire goes out.
3. `dress.json`: per dressing and slot kind a weighted list of groups ("two mugs and a plate", "candle and cards"). `SetNode` fills its slots from the seed.
4. The three dressings `poor`, `common`, `rich` in the lab, with a button.

**Checks**
- Three pictures of the same room with the three dressings; a reviewer can tell which is which.
- All props together: at most 12 more draw calls.

---

### S1-15 Quality steps and measuring
needs: S1-10, S1-11
owns: `scripts/world3d/quality_3d.gd`, `scripts/world3d/perf_probe.gd`, `data/world3d/quality.json`
size: M
gate: -

**Goal** Numbers instead of guesses, and a dial that works.

**Read first** `GUIDE.md` 8.4, 8.5. `scripts/core/settings.gd` (`QUALITY_TIERS`, `quality_profile`). `scripts/hero/hero_3d_sprite.gd`, function `apply_quality_tier`.

**Steps**
1. `quality.json` holds the table of 8.5 as six steps. `Quality3D.apply(step)` sets the root viewport's `scaling_3d_scale` and `msaa_3d`, the sun's shadow, `w3_live_sun`, the grid's size and rate, the grass share, mist and water modes, `Engine.max_fps`. The 2D HUD stays at full sharpness.
2. Keep `Settings.QUALITY_TIERS` working; add the sixth step `Ultra` there with `res` 384, `msaa` 2, `normal_maps` true, `lod_bias` 0.3, `fps` 60, and see that the slider in `scripts/ui/hud.gd` shows six stops.
3. `PerfProbe`: every second writes a line to `user://perf3d.csv`: time, frame rate, 95% and longest frame time, script time, graphics time (`RenderingServer.viewport_get_measured_render_time_gpu` with measuring on), draw calls, triangles, texture memory, step, place. A small readable panel shows the same on the screen.
4. `--perf=60` runs 60 seconds along a fixed path (target walks from outside through the door to the bar and back, twice, hours 12 and 22), writes a summary and quits.

**Checks**
- On this PC `--perf=60` prints a summary for all six steps. Low has fewer draw calls or pixels than Ultra in every column.
- `check.ps1 -Only "setting,hud"` passes.

---

### S1-16 Walking in
needs: S1-12, S1-13, S1-14
owns: `scripts/world3d/lab.gd`, `scripts/world3d/lab_walk.gd`
size: M
gate: -

**Goal** The moment that sells it: the hero walks up to the lit door at night and the room opens.

**Read first** `scripts/world/building.gd`, `note_hero_cell` (when a building opens today). `SETS.md`, plan of `tavern_hearth`.

**Steps**
1. Tap on the ground: the hero walks there on the plan of the set (A* over `solid` and furniture, 4 cells a second; `AStarGrid2D` is enough here).
2. When the hero's cell is the door or inside: `SetNode.open("in")`. On the stairs' last cell: `"up_in"`. Leaving closes it again after 0.4 s.
3. The door leaf swings 95 degrees when the hero is within 1.5 cells.
4. Six patrons (townsfolk outfits from `assets/hero3d/outfits/`, sitting or standing at their spots) and a barmaid walking between bar and tables.
5. A button "show" plays 25 seconds without touch: dusk, the hero comes from the dark, the door, the room opens, he sits by the fire, night passes to morning light through the window.

**Checks**
- The show runs through without an error line in the log.
- Four pictures of the show at seconds 3, 8, 14, 23.
- `--perf=60` again: draw calls at most 200 with the patrons.

---

### S1-20 Kit pieces for one tavern
needs: S1-02, S1-03, S1-04, S1-19
owns: `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `data/world3d/kit/tavern.json`
size: L
gate: -

**Goal** The same tavern a second way: from small 3D pieces that today's generator puts together. The owner compares both on the phone (S1-22) and chooses.

**Read first** `scripts/world/building_kit.gd`, the comment at its top (what a piece is) and `assemble`. `docs/art/building_kit_v4.md` (what each id shows; for the shapes only). `GUIDE.md` 1 (what may be used of the old kit), 5.2, 5.3, 6.1, 6.2.

**Steps**
1. `tools/world3d/kit/plan.gd` (headless): the building `{"type": "tavern", "rect": 18 x 12, "facing": "S", "stories": 2, "district": "market"}` with `sid` 1, `placeholder` true, the door in the middle of the south side and `door_front` one cell south of it, on `BuildingShape.CURRENT`: same size and side as `tavern_hearth`, so the pictures match. Timber walls through `BuildingKit.use_config` (`kit4.type_styles.tavern` = `{"timber": 1.0}`). Write the pieces of the views `full`, `inside` and door open, the floor (`InteriorView.floor_of`), the stair (`InteriorView.flight_pieces`), and the result of `InteriorLayout.generate` with seed 5 to 9 (take the best room of the five), to `data/world3d/kit/tavern.json`.
2. From that file list the ids. Tried on 2026-12-23: this building has no layout problem with any of the five seeds and uses 44 ids. `_L` and `_R` are one model turned by 90 degrees, as are `rx_` and `ry_`, which leaves about 31 models, and with floor and turning stair about 36.
3. Model them with the set kit in `tools/world3d/kit/tavern_kit.py`: one cell wide, a storey 2.14 high (84 pixels), sizes of roof pieces from their ids (slices along the slope). Everything of 6.1 and 6.2 holds: bent timber, chipped stone, three different plain walls. New models only: never trace or load the old sheets.
4. Pieces meet: at both ends of a piece the profile is the same for all its variants (courses, beams, slates at the same heights). Put eight in a row in every order of two: no gap, no step.
5. Bake openness with `bake_piece.py`: walls with a floor in front of them, so they darken at the foot; interior walls with a ceiling over them.
6. At most 300 triangles for a wall, 150 for a roof slice, 200 for an add-on: the whole building stays under 60,000.
7. `kit.json`: id to `{"mesh", "turn", "part"}`, and furniture tag to the owner's model (`booth` to `booth`, `bar_counter` to `bar_straight`, `round_table` to `table_round`, `taproom_chair` to `chair`, and so on).

**Checks**
- Every id in `data/world3d/kit/tavern.json` has a model; the script says how many.
- Contact picture of all models and of the eight-in-a-row test: no gap, none black.

**Traps** Do not add fine shapes the pieces cannot carry (a hand-placed crooked wall over three cells). This version must be what the kit can really do in every town.

---

### S1-21 The kit tavern stands
needs: S1-20, S1-08, S1-09, S1-10, S1-11, S1-13, S1-14
owns: `scripts/world3d/kit_house.gd`, `tools/world3d/kit/shot.gd`, `tests/test_w3_kit.gd`
size: XL
gate: -

**Goal** The kit version at its honest best, with live light only.

**Read first** Tasks S1-08, S1-11, S1-14 as built. `scripts/world/settlement/interior_view.gd` (`placements`: how furniture stands today). `GUIDE.md` 3.3, 3.5.

**Steps**
1. `KitHouse extends Node3D`, `setup(plan: Dictionary)` with the file of S1-20. A piece at `u, v, z` stands at `(u + 0.5, z / 39.1918, v + 0.5)` less the origin; its turn comes from `kit.json` and `dir`.
2. On a worker thread melt all pieces with the same part name into one mesh per picture array. Part names as in 3.5 (`base`, `stub`, `front`, `roof_0` and so on, `in_*`), so opening works exactly like `SetNode`: same function names, `open(state)` and `step(delta)`. Note how many milliseconds it takes.
3. Furniture from the interior plan with the owner's models by `kit.json`; the loose things on tables from `dress.json` as in S1-14.
4. Light. Nothing is stored here, so in this one case the inside lamps **do** go into the light grid: hearth, bar lamps, one candle per table, two spills. Same colours and powers as in `tavern_hearth`. Add one plain glow per room: the sum of its burning lamps x 0.15 as an even light on everything inside. Sky inside a room: a third of the sky outside. The live sun as everywhere.
5. Flames, smoke and dust of S1-13 at the same kinds of places.
6. Look, critic, fresh reviewer, fix: at most three rounds, the same as the other version had. Put real effort in; the owner must be able to trust the comparison.
7. Tests: `world3d: every kit id has a model`, `world3d: the kit tavern opens like a set`.

**Checks**
- `check.ps1 -Only "world3d"` passes.
- Pictures by day and night, open and closed, with `tools/world3d/kit/shot.gd`, which loads the lab scene and puts `KitHouse` in the place of the set (`lab.gd` itself belongs to S1-16 at that time). The critic's figures are written down, pass or not.
- Draw calls and triangles written down.

---

### S1-22 Side by side
needs: S1-16, S1-21
owns: `scripts/world3d/lab.gd`, `scripts/world3d/lab_walk.gd`, `docs/plans/world_rebuild/compare.md`, `docs/plans/world_rebuild/compare/*`
size: M
gate: -

**Goal** Two taverns under equal conditions, and the facts beside them.

**Read first** Task S1-16. `GUIDE.md` 12.

**Steps**
1. A big button in the lab: "A" the finished building, "B" the kit building. It changes the building on the spot; hour, weather, hero, dressing and camera stay. A second button puts both next to each other as on a street.
2. The walk, the patrons and the 25-second show work for both (B on its interior plan).
3. Pictures of both from the same place: night open, night closed, day open, day closed, close to the hearth, and one the way the player sees it while walking in. Sheet: pairs next to each other, A left, B right, into `compare/`.
4. Blind test: a fresh reviewer gets the six pairs without letters and with the sides mixed at random, and says for each which looks better and why. Repeat with a second reviewer.
5. `compare.md`, one page for the owner: the sheet, the blind result, critic figures, triangles, draw calls, time until the building stands, MB per building in the APK, expected size of the whole game both ways, hours of work on each (from the board's times), and what each way means for the rest of the plan in five lines (from `GUIDE.md` 12). No advice hidden in the wording: say openly which one you would take and why, in one line at the end.

**Checks**
- The button works in both directions ten times without an error or a leak (memory the same after).
- The pairs show the same view: door and hearth no more than 40 pixels apart.

---

### S1-17 On the owner's phone
needs: S1-15, S1-16, S1-22
owns: `docs/plans/world_rebuild/measurements.md`, `export_presets.cfg`
size: M
gate: -

**Goal** The first real numbers.

**Read first** `tools/build_android.ps1`, `GUIDE.md` 8.4.

**Steps**
1. Give the lab its own export preset "Android 3D lab" in `export_presets.cfg` (another package name, so the owner's game and saves stay untouched; main scene through a feature tag override `run/main_scene.w3lab`). Leave out `assets/rendered/*` to keep it small.
2. Build. Ask the owner to connect the phone with USB debugging, then install with `A:\Tools\android-sdk\platform-tools\adb.exe install -r <apk>` and start it. If the owner is not there, `block` the task and say so; the apk can also be handed over with `tools/serve_apk.bat`.
3. Run `--perf` from a button for all six steps: both taverns smooth, and the finished one with voxels. Fetch the csv with `adb exec-out run-as <package> cat files/perf3d.csv`.
4. Let the show loop for ten minutes on Ultra, once for each tavern; note the frame rate in minute 1, 5 and 10 (heat).
5. Write `measurements.md`: phone model, the table of 8.4 with target and measured for both taverns (and put the figures into `compare.md`), one paragraph on what costs the most.
6. If a target is missed, try in this order and measure each: 3D scale, MSAA, grid size, glow, live shadow, texture size of the library. Note what each gives.

**Checks**
- `measurements.md` holds numbers for six steps and the ten-minute run of both taverns, none invented; what could not be measured says so.

---

### S1-18 The owner decides
needs: S1-17
owns: `docs/plans/world_rebuild/measurements.md`, `docs/plans/world_rebuild/GUIDE.md`, `docs/plans/world_rebuild/stages/*`, `docs/plans/world_rebuild/SETS.md`
size: S
gate: owner

**Goal** The stop point the owner was promised.

**Read first** `compare.md`, `measurements.md`, `GUIDE.md` 10 and 12.

**Steps**
1. Leave the lab on the owner's phone with the A and B button, so the owner can walk through both. Send the sheet of pairs, the same picture smooth and with voxels 0.0625, the phone numbers of both in three lines, and the expected size of the game both ways.
2. Ask three things, one after the other: **finished buildings, the kit, or a mix** (if a mix: which buildings are finished ones); go on to stage 2 (yes or no, what to change); smooth, voxel, or a switch in the settings.
3. Follow `GUIDE.md` 12 for the answer to the first question **before** any task of stage 2 is given out. Show the owner the new number of tasks, hours and MB.
4. Write the answers with date and wording into the table in `GUIDE.md` 1. If voxel is chosen, the quality table and the critic's pictures use it from now on.
5. Merge `world3d` into `main` only if the owner says so; the lab changes nothing in the game.

**Checks**
- `powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Full` on `world3d`: passes.
- The answers stand in `GUIDE.md`.
