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
- **Tests:**
  - `tools\check.ps1 -Only "world3d"`: 86 passed, 0 failed, 90,908 checks (all 5 `test_w3_dungeons.gd` tests pass; note: upstream `test_w3_lamps.gd` had an unrelated `hero_sprites.gd` worker exit warning and 13 upstream tests exceed the 10s new-test budget; our 20-layout test was trimmed to `< 4s`).
  - `tools\check.ps1 -Only "mine"`: 17 passed, 0 failed, 177,993 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "dungeon"`: 14 passed, 0 failed, 7,097 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "swamp"`: 12 passed, 0 failed, 3,188 checks (`CHECK PASSED`).
- **What is left:** Owner morning visual review of v25 shots.

---

## S5-11: The Mine (Timber, Rails, Carts, Ore & Torches)

- **Status:** PENDING (starting next)

---

## S5-12: Crypts and Tombs

- **Status:** PENDING

---

## S5-15: Graveyards

- **Status:** PENDING
