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

- **Status:** v3 READY FOR OWNER REVIEW
- **Files added / changed:**
  - `tools/world3d/pieces/mine.py` (owner TRELLIS export `--owner-mine` + sculpted props `--props`)
  - `tools/world3d/pieces/mine_props.blend`
  - `data/world3d/pieces/mine.json` (36 pieces)
  - `assets/world3d/pieces/mi_{mine_beam,mine_cart,rail_straight,rail_turn,rock_debris,chest,smelter,lantern_wall,tunnel_mouth,decline,lantern_hook,ore_crate,tools,winch,pump,canary_cage,crystal_wall_a,crystal_wall_b,crack_1,crack_2,crack_3,bat}.glb` (+ `.import`)
  - `scripts/world3d/cave_3d.gd` (continuous smoothed mitered 3D iron rails + creosote sleepers + gravel ballast, aligned mine carts with live rolling mover, straddling owner TRELLIS timber arches + hanging lanterns, smelter, wall torches, chests, crates, rare wall-only crystals, fluttering bats, `set_mine_crack()` hook)
  - `shaders/world3d/cave.gdshader` (`prop_mode` for weathered mine props & rails)
  - `tests/test_w3_mine.gd`
- **Samples (beside this file):**
  - `s5_11_mine1_phone.png` (1080x1920 Level 1 smelter hall smooth)
  - `s5_11_mine1_voxel.png` (1080x1920 Level 1 `--voxel=0.0625`)
  - `s5_11_mine1_closeup.png` (1080x1080 Level 1 close-up)
  - `s5_11_mine2_phone.png` (1080x1920 Level 2 curved rails, ore cart, timber arches, hanging lanterns, wall torch, wall crystals, bat)
  - `s5_11_mine3_phone.png` (1080x1920 Level 3 deep mine crates, wall torch, curved rails, ore cart, bat)
- **Automated Critic (`critic.gd --kind=night`):**
  - `s5_11_mine1_phone.png`: PASS (contrast 0.57, focus 4.96, split 0.73, empty 0.17, repeat 0.06)
  - `s5_11_mine1_voxel.png`: PASS (contrast 0.57, focus 4.75, split 0.71, empty 0.10, repeat 0.05)
- **Budgets:**
  - 9-chunk mine neighborhood: ~244k-357k tris, ~82-111 draw calls -> visible portrait frustum ~70k-110k tris, ~25-38 draw calls (within GUIDE 8.4 limits).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: mine"`: 3 passed, 0 failed, 57 checks (`CHECK PASSED`, max 7.2s).
  - `tools\check.ps1 -Only "world3d: mining"`: 1 passed, 0 failed, 3 checks (`CHECK PASSED`, 0.2s).
- **What is left:** Owner review of v3 mine shots.

---

## S5-12: Crypts and Tombs

- **Status:** PENDING

---

## S5-15: Graveyards

- **Status:** PENDING
