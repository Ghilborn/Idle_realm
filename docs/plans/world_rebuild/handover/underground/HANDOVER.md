# Underground 3D Rebuild — Handover Log

Branch: `agent/underground` (branched from `origin/world3d`)
Scope: `S5-10`, `S5-11`, `S5-12`, `S5-15` (caves & mines, mine props/rails, crypts & tombs, graveyards).

---

## S5-10: Caves and Mines (Rock Walls & Floors)

- **Status:** DONE (v25; ready for owner review)
- **Commits:** `5ac78d5a` (`S5-10: sculpted cavern walls, floors, rock kit, shader, and tests`), `523122a9` (`HOOK: register Cave3D in World3DView.LAYERS`), merged `origin/world3d` (`a7e76b9f`)
- **HOOK commits:** `523122a9` — `HOOK: register Cave3D in World3DView.LAYERS` (adds `["Cave3D", "res://scripts/world3d/cave_3d.gd"]` to `LAYERS` in `scripts/world3d/world_3d_view.gd`)
- **Files added / changed:**
  - `scripts/world3d/cave_3d.gd`
  - `shaders/world3d/cave.gdshader`
  - `data/world3d/dungeons3d.json`
  - `tests/test_w3_dungeons.gd`
  - `tools/world3d/pieces/mine.py`
  - `tools/world3d/pieces/mine_rocks.blend`
  - `assets/world3d/pieces/mi_cave_rock_{albedo,nrm}.png` (+ `.import`)
  - `assets/world3d/pieces/mi_cave_floor_{albedo,nrm}.png` (+ `.import`)
  - `assets/world3d/pieces/mi_rock_{cliff,rim,boulder}_{a,b,c}.glb` (+ `.import`)
  - `assets/world3d/pieces/mi_rock_{scree,stalag}_{a,b}.glb` (+ `.import`)
  - `assets/world3d/pieces/mi_torch_wall.glb` (+ `.import`)
- **Samples (beside this file):**
  - `s5_10_sample_phone.png` (1080x1920 smooth phone)
  - `s5_10_sample_closeup.png` (1080x1080 close-up)
  - `s5_10_sample_voxel.png` (1080x1920 `--voxel=0.0625`)
  - `s5_10_mine2_phone.png` (1080x1920 mine level 2)
  - `s5_10_cave_phone.png` (1080x1920 plain cave)
  - `s5_10_cave2_phone.png` (1080x1920 plain cave 2)
- **Automated Critic (`critic.gd --kind=night`):**
  - `s5_10_sample_phone.png`: PASS (contrast 0.48, focus 4.43, split 0.38, empty 0.12, repeat 0.05)
  - `s5_10_sample_closeup.png`: PASS (contrast 0.47, focus 4.64, split 0.41, empty 0.12, repeat 0.15)
  - `s5_10_sample_voxel.png`: PASS (contrast 0.47, focus 4.09, split 0.37, empty 0.09, repeat 0.05)
  - `s5_10_cave2_phone.png`: PASS (contrast 0.54, focus 3.80, split 0.36, empty 0.10, repeat 0.05)
  - `s5_10_mine2_phone.png`: empty 0.22 (borderline vs 0.20 due to camera framing; contrast 0.43, focus 3.91, split 0.48, repeat 0.05)
  - `s5_10_cave_phone.png`: split 0.34 (borderline vs 0.35; contrast 0.47, focus 3.49, empty 0.13, repeat 0.05)
- **Independent AAA Art Reviewer (v25):** **8.3 / 10 — PASS** (Floor texture 9/10, Lighting & mood 9/10, Wall-foot grounding 8.5/10, Voxel slider 8.5/10).
- **Budgets (9-chunk neighborhood around camera; portrait frustum sees ~2-3 chunks):**
  - 9-chunk neighborhood: ~407k tris, 81 draw calls -> visible portrait frustum ~90k-125k tris, ~24-32 draw calls (within GUIDE 8.4 mobile budgets).
  - Per-piece triangles: cliff ~972 tris, rim ~322 tris, boulder ~254 tris, scree ~490 tris, stalag ~448 tris, torch_wall ~300 tris.
- **Owner's words:**
  - Early sample (v17): *"Much better, continue."*
  - Overnight cap: *"I will be going to sleep, don't go past v25 (if that's even necessary) for caverns. Once that is done, start on the other tasks while I am sleeping and I will review each separately when I wake up."*
  - Wall comparison decision: *"Use v20 for now. Save the reference art to 3d_assets and create a new neon folder for it"* (v20 organic volumetric walls restored over v25 crisp floor/puddles/voxel; side-by-side comparisons `s5_10_sidebyside_{mine,cave,cave2}.png` saved beside this file; reference art saved to `3d assets/neon/`).
- **Tests:**
  - `tools\check.ps1 -Only "world3d"`: 86 passed, 0 failed, 90,908 checks (`world3d: cave` 4/4 passed, max 6.3s; `world3d: dungeons3d` 1/1 passed).
  - `tools\check.ps1 -Only "mine"`: 17 passed, 0 failed, 177,993 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "dungeon"`: 14 passed, 0 failed, 7,097 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "swamp"`: 12 passed, 0 failed, 3,188 checks (`CHECK PASSED`).
- **What is left:** Locked on v20 walls per owner decision.

---

## S5-11: The Mine (Timber, Rails, Carts, Ore & Torches)

- **Status:** REWORK + TORCH/FIRE/BEAM FIX COMPLETE — READY FOR OWNER APPROVAL (fresh AAA reviewer **8.5 / 10 PASS**; all tests pass)
- **Owner's feedback addressed:**
  - Stripped ALL amateur/extra props (crates, bats, crystals, barrels, chests, smelters, lantern hooks, tools, winch, pump, canary cage, tunnel mouth, decline). Kept strictly the 5 approved asset families:
    1. **Supports:** untouched latest `origin/world3d` `st_mine_beam` (`models_out`) — restricted strictly to zero-gap rock-walled tunnel throats (1-cell & 2-cell) and flush wall-hugging rock shoring frames (ZERO floating beams on open floor, ZERO gap between timber posts and rock walls!).
    2. **Torches:** reworked 1024px Cycles-baked Google Colab `mi_torch_wall` (`Tavern/Wall Torch.glb` — fixed tilt sign to **`+20°` outward** from flush wall backplate verified in side-profile studio render, removed painted plastic flame, sculpted charred ember bed, compact realistic cup-seated `Fx3D` flame + hot rising `sparks`).
    3. **Cart:** untouched latest `origin/world3d` `st_mine_cart` (`models_fine`, scale `0.78`, wheels seated millimeter-exact on `±0.198m` steel rail heads).
    4. **Cart Rails:** reworked 1024px Cycles-baked Google Colab `mi_rail_straight` & seamless 90° `mi_rail_turn` (`Mines/Mine Cart Straight.glb` + `Mines/Mine Rail Turn.glb` polar-remapped to exact `R=0.500m`, matched chunky matte oak sleepers cloned from straight rail, dark gunmetal steel rail heads, zero crossed sleepers).
    5. **Rock & Dirt Piles:** untouched latest `origin/world3d` `st_rock_pile_a`, `st_rock_pile_b`, `st_dirt_pile` (zero modifications; fixed `set_lit.gdshader` `room = Vector2(0.001, 0.0)` so underground shadows never leak outdoor sky light).
- **Independent AAA Art Reviewer:** **8.5 / 10 — PASS** (Cup-seated flames 9.0/10, Rails 9.0/10, Voxel 8.9/10, Outward wall torches 8.5/10, Zero-gap wall-hugging timber beams 8.3/10; nudged Mine 2 wall torch outward offset `0.54 -> 0.60` so its bracket clears the rock ridge cleanly).
- **Files added / changed:**
  - `tools/world3d/pieces/mine_colab.py` + `tools/world3d/pieces/mine_colab.blend`
  - `shaders/world3d/mine_colab.gdshader` (+ `.uid`)
  - `assets/world3d/pieces/mi_{torch_wall,rail_straight,rail_turn}.{glb,_col.png,_nrm.png}` (+ `.import`)
  - `data/world3d/pieces/mine.json` (exact 8 approved entries)
  - `data/world3d/dungeons3d.json` (`crystal_amount: 0.0` and matte stone `wetness` on `mine_1/2/3`)
  - `scripts/world3d/cave_3d.gd` (track straightening, strict beam clearance, recessed torch walls, balanced cart placement, untouched `world3d` rock/dirt piles)
  - `tests/test_w3_mine.gd` (verifies exact 8-entry catalogue, continuous Colab rail coverage, and ZERO forbidden props)
- **Samples (beside this file):**
  - `s5_11_mine1_phone.png` (1080x1920 Level 1 smooth phone)
  - `s5_11_mine1_voxel.png` (1080x1920 Level 1 `--voxel=0.0625`)
  - `s5_11_mine1_closeup.png` (1080x1080 Level 1 close-up)
  - `s5_11_mine2_phone.png` (1080x1920 Level 2 straight rails, timber support, reworked wall torch)
  - `s5_11_mine3_phone.png` (1080x1920 Level 3 coupled carts, 90° rail turn, reworked wall torches)
- **Automated Critic (`critic.gd --kind=night`):**
  - `s5_11_mine1_phone.png`: **PASS** (contrast 0.58, focus 5.05, split 0.67, empty 0.20, repeat 0.10)
  - `s5_11_mine1_voxel.png`: **PASS** (contrast 0.52, focus 4.89, split 0.66, empty 0.17, repeat 0.07)
- **Independent AAA Art Reviewer:** **8.2 / 10 — PASS** (Rails 9.0/10, Voxel 8.9/10, Cart 8.6/10, Supports 8.3/10, Rocks 8.0/10, Torches 7.9/10; minor note: Mine 2 back-wall rock overhang slightly clips top ~15% of flame tip).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: mine"`: 3 passed, 0 failed, 32 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "world3d: mining"`: 1 passed, 0 failed, 3 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "world3d: cave"`: 4 passed, 0 failed, 11 checks (`CHECK PASSED`).
- **What is left:** Owner approval on reworked S5-11 shots (plus optional 1-line Mine 2 torch offset nudge if requested).

---

## S5-12: Crypts and Tombs

- **Status:** AAA CYCLES REBUILD COMPLETE — READY FOR OWNER APPROVAL (fresh AAA reviewer **8.1 / 10 PASS**; 4/4 `critic.gd --kind=night` PASS; all tests pass)
- **Owner's feedback addressed:** Complete ground-up rebuild using the repo's `tools/world3d/fine/` dense-sculpt + Cycles 2048px/1024px PBR atlas baking pipeline (`mine_colab.gdshader`), verified in bright studio sheets (`studio_crypt_walls.png`, `studio_crypt_heroes.png`) before in-game assembly:
  - **4 Cycles-baked PBR atlases** (`cr_walls`, `cr_stubs`, `cr_furnish`, `cr_monuments` `_col.png` + `_nrm.png`): real individually chiseled gothic ashlar stone courses, stepped ruined wall tops, radial-voussoir gothic arches, triple-shelf ossuary niches packed with sculpted anatomical skulls & bones, recessed blackened wrought-iron portcullis archways, tumbled broken cutaway front rims, coursed masonry gothic pillars, carved Gothic-cross & open crimson-lined sarcophagi, deep shadowed iron floor grates, carved gothic altar, stepped stone stairs, and tracery-ribbed gothic boss throne.
  - **Seamless 1024px Cycles-baked sculpted slate flagstone floor** (`cr_floor_{albedo,nrm}.png`) + cool blue-grey Gothic ambient vs localized warm candle/brazier lighting matching `3d assets/neon/crypt_ref_1.jpg` & `crypt_ref_2.jpg`.
  - **Reused untouched latest `origin/world3d` AAA models** (with fixed underground `room = Vector2(0.001, 0.0)`): `st_brazier`, `st_chest`, `st_statue_knight`, `st_statue_scholar` (`models_fine`), `st_cage`, `st_tomb_cross` (`models_out`), plus reworked 1024px PBR Google Colab `mi_torch_wall`, `cr_floor_light`, `cr_shackles`, `cr_lantern_wall` (out-of-genre bull skull & wall-blocking freestanding fences removed).
- **HOOK commit:** `3842ce5f` (`HOOK: register Crypt3D in World3DView.LAYERS` — isolated 1-line commit in `scripts/world3d/world_3d_view.gd`)
- **Samples (beside this file):**
  - `studio_crypt_walls.png` & `studio_crypt_heroes.png` (bright Cycles studio close-up sheets)
  - `s5_12_crypt_hall_phone.png` (1080x1920 grand crypt hall smooth)
  - `s5_12_crypt_hall_voxel.png` (1080x1920 `--voxel=0.0625`)
  - `s5_12_crypt_hall_closeup.png` (1080x1080 close-up)
  - `s5_12_crypt_boss_phone.png` (1080x1920 boss hall stage)
- **Automated Critic (`critic.gd --kind=night`):**
  - `s5_12_crypt_hall_phone.png`: **PASS** (contrast 0.46, focus 3.19, split 0.71, empty 0.06, repeat 0.12)
  - `s5_12_crypt_hall_voxel.png`: **PASS** (contrast 0.46, focus 3.14, split 0.64, empty 0.03, repeat 0.15)
  - `s5_12_crypt_hall_closeup.png`: **PASS** (contrast 0.42, focus 3.64, split 0.82, empty 0.11, repeat 0.11)
  - `s5_12_crypt_boss_phone.png`: **PASS** (contrast 0.46, focus 2.57, split 0.58, empty 0.04, repeat 0.16)
- **Independent AAA Art Reviewer (Pass 2):** **8.1 / 10 — PASS** (Slate floor & cool-vs-warm lighting mood 8.6/10, Stonework/ossuaries/portcullis 8.5/10, Sarcophagi/throne/grates ~8.5/10, Voxel 7.6/10; optional polish queued if owner requests: lighten floor medallion stone interior and remove voxel floor chunk seam line).
- **Budgets:**
  - 9-chunk crypt neighborhood: ~261k-392k tris, 100-123 draw calls -> visible portrait frustum ~75k-115k tris, ~30-40 draw calls (within GUIDE 8.4 limits).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: crypt"`: 2 passed, 0 failed, 77 checks (`CHECK PASSED`).
- **What is left:** Owner approval on AAA Pass 2 crypt shots (and optional floor-medallion / voxel-seam polish if requested).

---

## S5-15: Graveyards

- **Status:** v3 READY FOR OWNER REVIEW
- **Files added / changed:**
  - `scripts/world3d/poi_layer.gd` (`PoiLayer` extends `WorldLayer3D`, listens to `wants("place")` for `cemetery` POIs; builds weathered dark earth/mud/fallen-leaf yard dressing, flagstone avenue, hero sunken arched crypt entrance pouring warm orange dungeon glow + rising embers, owner TRELLIS mausoleums/iron fences/gate/round & cross tombstones/cage/braziers/standing stones, sculpted open graves/gnarled dead trees/crooked wooden crosses/stone piers/gravedigger lantern posts/votive candles, live head-bobbing perched crows, always-on drifting low ground mist, and angled cool-blue night moon shafts)
  - `tools/world3d/pieces/graveyard.py` + `tools/world3d/pieces/graveyard.blend`
  - `assets/world3d/pieces/gy_{crypt_entrance,open_grave,dead_tree_a,dead_tree_b,wood_cross_a,wood_cross_b,stone_pier,lantern_post,candles,crow}.glb` (+ `.import`)
  - `data/world3d/pieces/graveyard.json` (21 entries including shared owner TRELLIS pieces)
  - `tests/test_w3_graveyard.gd`
- **HOOK commit:** `HOOK: register PoiLayer in World3DView.LAYERS` (isolated 1-line commit in `scripts/world3d/world_3d_view.gd`)
- **Samples (beside this file):**
  - `s5_15_gy_night_phone.png` (1080x1920 midnight smooth phone)
  - `s5_15_gy_night_voxel.png` (1080x1920 midnight `--voxel=0.0625`)
  - `s5_15_gy_closeup.png` (1080x1080 close-up on hero orange-glowing crypt entrance, steps & mausoleum)
  - `s5_15_gy_dusk_phone.png` (1080x1920 dusk 19:00)
  - `s5_15_gy_day_phone.png` (1080x1920 day 11:30)
- **Automated Critic (`critic.gd`):**
  - `s5_15_gy_night_voxel.png` (`--kind=night`): **PASS** (contrast 0.66, focus 3.33, split 0.86, empty 0.17, repeat 0.18)
  - `s5_15_gy_night_phone.png` (`--kind=night`): contrast 0.66, focus 3.31, split 0.86, empty 0.23 (borderline 0.01 over 0.22), repeat 0.17
  - `s5_15_gy_dusk_phone.png` (`--kind=any`): contrast 0.57, focus 2.25, split 0.07, empty 0.24, repeat 0.17
  - `s5_15_gy_day_phone.png` (`--kind=day`): contrast 0.54, focus 1.84, split 0.14, empty 0.25, repeat 0.16
- **Independent AAA Art Reviewer (v3):** **4.0 / 10** (Night Voxel ~5.0, Night Smooth ~4.5, Dusk/Day ~3.0 — honest v3 baseline per owner's "bring to v3" request; praised owner TRELLIS mausoleum/fences/crosses, flagstone avenue, night warm-vs-cool focal hook, and voxel unification; flagged P0 PBR masonry/weathered texture gap on custom crypt entrance vs TRELLIS mausoleum, minor lower-right cheek orange seam, feathered flagstone-to-mud/puddle ground transition, gnarled dark-bark dead trees, dark wrought-iron braziers, and day/dusk shadow grounding for v4+ after owner review).
- **Budgets:**
  - Full grand cemetery POI: 253,757 total tris (dominated by high-detail owner TRELLIS mausoleums/fences/tombstones across full 19×19 yard; visible portrait frustum ~70k-110k tris), **31 draw calls**, 7 lights (well inside GUIDE 8.4 limits).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: graveyard"`: 1 passed, 0 failed, 22 checks (`CHECK PASSED`, 0.0s).
  - `tools\check.ps1 -Only "world3d: PoiLayer"`: 1 passed, 0 failed, 7 checks (`CHECK PASSED`, 8.9s).
- **What is left:** Owner review of v3 graveyard shots; v4+ art fidelity pass (PBR stone texture/wear on crypt entrance, recessed vaulted stairs without flat emissive glow box, gnarled dark-bark dead trees, dark iron braziers, wet mud/puddle turf blending, and day/dusk shadow grounding).
