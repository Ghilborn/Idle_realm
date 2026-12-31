> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# Underground 3D Rebuild — Handover Log

Branch: `agent/underground` (branched from `origin/world3d`)
Scope: `S5-10`, `S5-11`, `S5-12`, `S5-15` (caves & mines, mine props/rails, crypts & tombs, graveyards).

---

## S5-10: Caves and Mines (Rock Walls & Floors + Unified Mountains v6 Cave Walls & Carved Portals)

- **Status:** FULLY APPROVED BY OWNER (Mountains v6 unified cave walls + carved Mountains v6 `up`/`down` portals with low-angle natural volumetric sunlight `v21`, commit `576660eb`)
- **Commits:** `5ac78d5a`, `523122a9` (`HOOK: register Cave3D in World3DView.LAYERS`), `576660eb` (`S5-10/S5-11: Mountains v6 cave walls and carved interior up/down portals with volumetric daylight`)
- **Owner's latest feedback addressed (`v21` APPROVED):**
  - Unified Caves to use the exact same **Mountains v6 (`mk_*`)** sculpted granite rock walls, broken foreground rims, and wall-foot talus as Mines (~30% lighter geometry: ~61–64k tris, 15–19 draw calls per active chunk).
  - Rebuilt Cave interior `up` (surface exit on L1, rising earthen ascent trail on L2+) and `down` (sloping-down earthen descent trail into subterranean darkness) doorways 100% from widened, ground-rooted Mountains v6 granite rock jaws (exact SW/SE diagonal reflection, zero stairs, open floors).
  - Replaced flat portal cards/floor overlays with natural low-angle volumetric sunlight beams (`PORTAL_SUNBEAM_SHADER` modes `11`/`12`) + real PBR `LightGrid` outdoor daylight pools (`flame = 2.40`) over real textured cave floor, verified in both smooth and `--voxel=0.0625` modes.
  - Added full-level 3D isometric diorama overview (`layout_v3_3d_cave_1.png`) and approved interior exit renders (`interior_v21_cave_*.png`).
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

## S5-11: The Mine (Mountains v6 Rock Kit + Timber, Rails, Carts, Ore & Torches)

- **Status:** FULLY APPROVED BY OWNER (Mountains v6 mines + reviewer polish, recessed SW & SE flush-mountain cave/mine entrances `f71fc8e4`, carved interior `up`/`down` timbered adit portals `576660eb`, isolated `HOOK:` commit `4a00f13d`)
- **Commits:** `f71fc8e4` (`S5-11: recessed cave and mine mountain entrances (SW and SE) with oak adit portal`), `576660eb` (`S5-10/S5-11: Mountains v6 cave walls and carved interior up/down portals with volumetric daylight`), `4a00f13d` (`HOOK: disable legacy st_cave stand-ins in data/world3d/things.json for PoiLayer entrances`)
- **Follow-up owner requests approved:**
  - **Exterior Above-Ground Cave & Mine Entrances (SW `+Z` & SE `+X` facings — `scripts/world3d/poi_layer.gd`, `tools/world3d/pieces/mine_portal.py`/`.blend`, `assets/world3d/pieces/mi_adit_frame.glb/_col.png/_nrm.png`):**
    - Natural flush-in-mountain cave clefts (+50% larger, 100% ground-rooted Mountains v6 rocks, zero dome protrusion, zero floating rocks, both SW & SE facings).
    - Traditional recessed mine adit entrances (+50% larger, dead-vertical 90° 1024px Cycles PBR oak portal `mi_adit_frame.glb` with full unobstructed `3.64m` cap beam, 2 front `st_brazier` bowls, owner's 3D smelter `sn_smelter_m.glb`, seamless curved steel rails, 4 deterministic yard variants, both SW & SE facings).
    - Isolated `HOOK:` commit `4a00f13d` disables legacy protruding `st_cave` entries in `data/world3d/things.json` (`"cave_mouth": []`, `"mine_entrance": []`).
  - **Interior Mine `up` & `down` Portals (`v21` APPROVED — `scripts/world3d/cave_3d.gd`):**
    - Recessed `mi_adit_frame.glb` timber portal with continuous unobstructed steel rails & dark wooden ties running straight into the drift (zero light smear over rails; `base_fy`-anchored throat floor so pitched rails sit flush with zero vertical step), camera-visible flanking wall torch, realistic sunlit outdoor vista + subtle golden sunbeam on L1 exit (`up`), pitch-black subterranean drift on L1 `down` and L2 `up`, verified in smooth & `--voxel=0.0625`.
  - **Approved follow-up samples (beside this file):** `mouth_5x_v2_cave_1.png`, `mouth_5x_v3_mine_1.png`, `mouth_se_v2_cave_phone.png`, `mouth_se_v2_mine_phone.png`, `mouth_se_v2_mine_closeup.png`, `interior_v21_mine_l1_up_{phone,close,voxel}.png`, `interior_v21_mine_l1_down_close.png`, `interior_v21_mine_l2_up_close.png`, `layout_v3_3d_mine_1.png`.
- **Owner's feedback addressed:**
  - **Mountains v6 (`mk_*`) Underground Rock Upgrade:** Replaced procedural mine rock walls/rims with the owner-approved Mountains v6 rock kit merged from `origin/world3d` (`7e6a024b`: `mk_outcrop_a`, `mk_buttress_a`, `mk_buttress_b`, `mk_boulder_a..d`, `mk_rubble_a`, plus left-right mirrored `~` variants via `Mountains3D.mesh_of`), driven by a dedicated underground PBR shader (`shaders/world3d/cave_rock_kit.gdshader`) that reuses `mk_rock_n.png`, `mk_rock_c.png` (with outdoor green moss neutralized for subterranean granite), and view-aligned `mk_grain.png` with directional-gradient `LightGrid` warm torchlight, cool slate cavern ambient, pure-black void caps/backing above ~1.5-cell back walls, and exact `--voxel=0.0625` parity. Caves (`is_mine == false`) remain locked on owner-approved v20 walls.
  - **Reviewer Polish Pass Applied:** Masked cool ambient & rail sheen strictly by wall-occluded local `LightGrid` luminance (`cave_rock_kit.gdshader`, `mine_colab.gdshader`) to black out distant disconnected upper-void corridors & rails in Mine 2/3, removed Mine 3 lower-crevice orange `lava_glow` slivers, made upper-wall `void_fade` strictly monotonic with height, tightened `mk_*` yaw within ±20° of camera azimuth (`rock_section.json`), swapped inside corners to ribbed `mk_outcrop_a`, and toned down Mine 2 peak highlights (`alb 0.80`, highlight roll-off `0.38`).
  - **Strict 5-Family Asset Purity Preserved** (zero crates, bats, crystals, barrels, chests, smelters, etc.):
    1. **Supports:** untouched latest `origin/world3d` `st_mine_beam` (`models_out`) — restricted strictly to zero-gap rock-walled tunnel throats (1-cell & 2-cell) and solid-backed wall-hugging shoring frames.
    2. **Torches:** reworked 1024px Cycles-baked Google Colab `mi_torch_wall` (`+20°` outward tilt, flush granite backing on both South and East walls, compact cup-seated `Fx3D` flame + subtle `sparks`).
    3. **Cart:** untouched latest `origin/world3d` `st_mine_cart` (`models_fine`, scale `0.78`, wheels locked on `±0.198m` steel rail heads).
    4. **Cart Rails:** reworked 1024px Cycles-baked Google Colab `mi_rail_straight` & seamless 90° `mi_rail_turn` (dark gunmetal steel rail heads, matched matte oak sleepers, zero broken tracks).
    5. **Rock & Dirt Piles:** untouched latest `origin/world3d` `st_rock_pile_a`, `st_rock_pile_b`, `st_dirt_pile` (`room = Vector2(0.001, 0.0)` so underground shadows never leak outdoor sky light).
- **Files added / changed:**
  - `shaders/world3d/cave_rock_kit.gdshader` (+ `.uid`) — underground Mountains v6 rock shader
  - `tools/world3d/pieces/mine_colab.py` + `tools/world3d/pieces/mine_colab.blend`
  - `shaders/world3d/mine_colab.gdshader` (+ `.uid`)
  - `assets/world3d/pieces/mi_{torch_wall,rail_straight,rail_turn}.{glb,_col.png,_nrm.png}` (+ `.import`)
  - `data/world3d/pieces/mine.json` (exact 8 approved entries)
  - `data/world3d/dungeons3d.json` (`crystal_amount: 0.0` and matte stone `wetness` on `mine_1/2/3`)
  - `scripts/world3d/cave_3d.gd` (Mountains v6 `_plan_mine_mountain_rocks` 3-piece non-repeating wall cycle, pure-black void caps/backing on mines, `INSTANCE_CUSTOM` packing, flush torch/beam placement, track straightening, strict beam clearance, untouched `world3d` carts & rock/dirt piles)
  - `tests/test_w3_mine.gd` (whitelists `mk_*`/`mk_*~` + approved S5-11 props, verifies continuous Colab rails & zero forbidden props)
  - `tests/test_w3_dungeons.gd` (verifies `violations == 0` walkable-cell encroachment across all 20 cave & Mountains v6 mine layouts)
- **Samples (beside this file):**
  - `s5_11_mine1_phone.png` (1080x1920 Level 1 smooth phone — Mountains v6 walls + broken boulder front rim + cart/rails/torches)
  - `s5_11_mine1_voxel.png` (1080x1920 Level 1 `--voxel=0.0625` parity)
  - `s5_11_mine1_closeup.png` (1080x1080 Level 1 close-up — flush wall torches, zero-gap tunnel & wall-shoring beams, cart on curved rail)
  - `s5_11_mine2_phone.png` (1080x1920 Level 2 asymmetric granite cliff wall, flush wall torch, straight steel rails)
  - `s5_11_mine3_phone.png` (1080x1920 Level 3 deep basalt cliff bend, coupled carts, 90° rail turn, flush torch, broken front rim)
- **Automated Critic (`critic.gd --kind=night`):**
  - `s5_11_mine1_phone.png`: **PASS** (contrast 0.58, focus 5.06, split 0.64, empty 0.19, repeat 0.05)
  - `s5_11_mine1_voxel.png`: contrast 0.54, focus 4.92, split 0.66, empty 0.21 (borderline 0.01 vs 0.20), repeat 0.06
  - `s5_11_mine2_phone.png`: contrast 0.60, focus 4.79, split 0.65, empty 0.25, repeat 0.08
  - `s5_11_mine3_phone.png`: contrast 0.58, focus 5.66, split 0.63, empty 0.44 (narrow corridor in void), repeat 0.07
- **Independent AAA Art Reviewer (Mountains v6 v5):** **8.2 / 10 — PASS** (~8.8/10 on Mine 1 phone/close-up/voxel; Asset Purity 9.0/10, Wall Torches & Fire 8.8/10, Supports & Rails/Carts 8.6/10, Lighting/Voxel 8.2/10, Rock Walls 7.3/10; optional polish noted for owner: darken distant adjacent-corridor ambient in Mine 2/3 upper void, trim high rock crest above Mine 3 right torch, and add lower-foreground dressing in Mine 2).
- **Budgets:**
  - Full multi-chunk mine sample (~12 loaded chunks): 316k–810k total tris, 81–179 draw calls -> visible phone frustum (~1.5–2 chunks) ~95k–135k tris, ~25–35 draw calls (within GUIDE 8.4 limits).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: mine"`: 3 passed, 0 failed, 32 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "world3d: mining"`: 1 passed, 0 failed, 3 checks (`CHECK PASSED`).
  - `tools\check.ps1 -Only "world3d: cave"`: 4 passed, 0 failed, 11 checks (`CHECK PASSED`, 0 encroachment violations across 20 layouts).
- **What is left:** None — S5-11 (mine interiors, interior exits, and SW/SE mountain entrances) fully approved by owner.

---

## S5-12: Crypts and Tombs

- **Status:** FULLY APPROVED BY OWNER (Main rooms v14 `11930bd1`, wall-embedded Stairs Up + sunken wrought-iron Stairs Down v7 `6195067a`, branching side-wing & dead-end treasure vault layout overhaul `825cbe63`)
- **Branching Crypt Layout Overhaul (`HOOK:` commit `825cbe63` in `scripts/world/dungeons.gd` — APPROVED):**
  - Replaced single-route linear crypt room chaining with a compact main spine (`UP` -> grand vaulted halls -> `DOWN` / `Boss Chamber`), **2–3 branching side chambers**, **1 optional shortcut loop** (never bridging dead-end vaults), and **3–4 dedicated single-entry dead-end treasure vaults** (including multi-room side spurs), with treasure chests placed inside the dead-end treasure vaults (plus the boss chest in the open Boss Chamber).
  - Samples beside this file: `crypt_branch_v2_3d_a1.png`, `crypt_branch_v2_2d_a1.png`, `crypt_branch_v2_3d_aboss.png`, `crypt_branch_v2_2d_aboss.png`.
- **Owner's feedback addressed:**
  - **Main Rooms & Both Crypt Exits (APPROVED):** *"Approved"* on v14 main rooms; *"Approved. Continue with cemetary"* after reviewing v7 wall-embedded Stairs Up (with flanking braziers, no statues) and sunken wrought-iron Stairs Down.
  - **Wall-Embedded D2R Crypt Exits (v7, exact crypt wall width/thickness & height, flanked by braziers):**
    - **Wall-Embedded Stairs Up (`cr_d2_stairs_up`):** Deterministically locates a solid 3-tile North (or West fallback) back-wall bay (`Crypt3D.up_wall_portal(lay)`) in the arrival room and replaces those 3 wall tiles with a flush `3.00m` gothic archway wall matching `fieldstone_wall_a`'s exact thickness (`0.269m`, `z = -0.218..+0.051`), exact `2.20m` height, and exact `1.96..2.18m` top black void fade (`wall_exit_material()`), with 3D coursed stone masonry wings framed by repo `fieldstone_corner` quoins, a soaring protruding voussoir archway & keystone opening into a deep barrel-vaulted exit tunnel recessed straight THROUGH the wall (`10` chiseled stone steps rising from the room floor up through the wall into dark exit shadow), sleek sloped/raked stone wing balustrades & clean stone newel posts (no pedestal statues), flanked symmetrically on both sides by blazing wall-side `st_brazier` fire bowls (`brazier_lights` + `Fx3D` flames/sparks), and clean SE pillar clearance.
    - **Stairs Down (`cr_d2_stairs_down`):** Watertight rectangular pit cut cleanly through the 3D beveled flagstone floor (zero exterior gaps), lined with deep coursed-stone shaft walls (`y = 0..-1.55m`), 7 descending chiseled stone steps with overhanging tread noses leading down into a recessed dark stone-arched subterranean tunnel doorway, crowned by a 3-sided dressed stone parapet curb with overhanging coping, dark forged wrought-iron `st_fence_iron` railings (`owner_iron_material()`), 4 centered `castlestone_pier` corner finial piers, and flanking warm candlelight spilling down the steps.
  - **Flush +30% Monumental `2.20m` 3D Fieldstone & Castlestone Brick Walls:** Grand Halls & Catacombs use untouched 191-tri `assets/world3d/kit/fieldstone_wall_a..d` (`WALL_Y_SCALE = 0.898` -> `2.200m`) + `fieldstone_plinth_a..b` + `fieldstone_corner` pilasters + `fieldstone_parapet/stub` rims; Boss Chambers use dressed `castlestone_wall_a..d` (`WALL_Y_SCALE_CASTLE = 0.917` -> `2.201m`) + `castlestone_plinth_a..b` + `castlestone_corner` + `castlestone_stub/pier` with `skin[3] -> 79` (`face_castle`) and `skin[2,24,27] -> 64` (`face_stone`) in `shaders/world3d/crypt_stone.gdshader`. Recessed `cr_wall_niche_bones` and `cr_wall_grille` sit at exact `2.20m` height (`Y = 1.30`, flush depth `Z = 0.56`) with matching `1.96–2.18m` void fade in `mine_colab.gdshader` — zero height step or notch.
  - **3D Interlocking Flagstone & Castle/Fieldstone Brick Floors:** True 3D raised, 4-side-beveled 2×2-cell interlocking medieval flagstones and fieldstone/castle bricks built directly from `library` `face_stone` (64) & `face_castle` (79) over dark recessed mortar (`y = 0.004`), plus matching sculpted castle-stone `cr_floor_medallion`.
  - **Real Warm Light Source for Every Ground Candle:** Removed stray unlit candle clutter; every placed `cr_candle_cluster` emits its own real localized warm `LightGrid` light (`candle_lights` registered live on `view.grid` in `Crypt3D` with clean `free_chunk`/`shift` lifecycle) + delicate flickering wick flame — zero dark candles.
  - **Symmetrical Structural Support Pillar Grid:** Completed clean load-bearing colonnade grids (`0.84` slender XZ, `2.13m` tall) in large rooms (`>= 8×8`) so columns align structurally.
  - **Continuous Gothic Archway Subroom Walls (Non-Boss Large Rooms Only):** ~50% of large non-boss halls (`>= 9×9`, strictly skipped in boss rooms!) subdivide inner chapels & galleries with continuous repeating pointed gothic cloister arcades (`~1.00–1.14m` openings, +30% wider than v11, skinny `0.20m` carved stone piers, coursed `crypt` ashlar stone layer 42, stepped plinths, moulded capitals, voussoirs, keystones, and top stone coping).
- **Files added / changed:**
  - `shaders/world3d/crypt_stone.gdshader` (+ `.uid`)
  - `shaders/world3d/mine_colab.gdshader` (added optional `shadow_floor = 0.0` & `fade_top = 0.0` uniforms — zero effect on mines)
  - `scripts/world3d/crypt_3d.gd`
  - `tests/test_w3_crypt.gd`
- **HOOK commit:** `3842ce5f` (`HOOK: register Crypt3D in World3DView.LAYERS` — isolated 1-line commit in `scripts/world3d/world_3d_view.gd`)
- **Samples (beside this file):**
  - `s5_12_crypt_hall_phone.png` (1080x1920 Grand Hall smooth phone — continuous narrow pointed gothic cloister arcade with skinny stone piers, flush 2.20m brick/ossuary wall, lit floor medallion candle)
  - `s5_12_crypt_hall_closeup.png` (1080x1080 Grand Hall overview — repeating narrow gothic arch subroom walls separating warm candle-lit tomb chapel from cool nave)
  - `s5_12_crypt_hall_voxel.png` (1080x1920 `--voxel=0.0625` block-size parity)
  - `s5_12_crypt_boss_phone.png` (1080x1920 Boss Chamber — open royal castlestone vault with zero subrooms, flush 2.20m walls, knight statue, brazier, throne, lit medallion candle)
  - `crypt_exits_v7_up.png` / `crypt_exits_v7_up_alt.png` / `crypt_exits_v7_up_voxel.png` (1080x1080 Smooth & `--voxel=0.0625` wall-embedded D2R gothic Stairs Up flanked by blazing `st_brazier` bowls, zero pedestal statues)
  - `crypt_exits_v7_down.png` (1080x1080 Smooth D2R sunken wrought-iron Stairs Down pit)
  - **Screen-Facing Pillar & Archway Wall Torches + Unobstructed Wall-Only Braziers:** Mounted existing `mi_torch_wall` sconces flush on selected structural grid pillars & gothic archway piers with a strict `fwd.x + fwd.z > 0.5` camera-facing check (zero rear-facing torches on walls, pillars, or piers); restricted all `st_brazier` placements strictly to unobstructed camera-facing North/West back walls (never along South/East front walls and never behind interior archway divider walls).
  - **Existing `Ground3D` `STONE_FLOOR` Ground Tiles Reused:** Removed `Crypt3D`'s custom procedural floor overlay over walkable cells so Idle Realm's real sculpted `Ground3D` `STONE_FLOOR` (`tiles_albedo/shape/stone`) shines cleanly through every crypt room (with `Crypt3D` keeping only pure-black void caps outside walls and raising `cr_d2_stairs_down` cleanly above `y = 0.0` so it never clips with `Ground3D` in-game).
  - **Budgets:**
  - 9-chunk crypt neighborhood: 141,027 tris / 121 draw calls (Grand Hall) and 211,148 tris / 148 draw calls (Boss Chamber) -> visible portrait frustum ~55k–84k tris, ~30–40 draw calls (within GUIDE 8.4 phone limits).
- **Tests:**
  - `tools\check.ps1 -Only "world3d: crypt"`: 2 passed, 0 failed, 82 checks (`CHECK PASSED`).
- **What is left:** None — S5-12 fully approved by owner.

---

## S5-15: Graveyards

- **Status:** FULLY APPROVED BY OWNER (`v22`, commit `6d8e78d7`; *"Approved. Push all to github. Confirm the branch before pushing"*)
- **Owner's feedback addressed:**
  - *"The graveyard and crypt entrance still feel low quality. Continue to improve upon the visuals. Also make sure you are reusing existing ground tiles for the crypt and graveyard."*
  - *"Much better, work on where the light posts go, they don't seem logically placed. Also trees seem to be clipping through he graveyard assets, I.e. the attached image. It also appears tombstones and assets are placed on the pathways, which they shouldn't be."*
  - *"Better pole lanterns placement, but they need to be along pathways only. Remove the graveyard trees and their data/files. I will add trees later"*
  - *"Continue. Also ensure that there are actual heigh changes. There are stairs currently but they all are on flat ground"*
  - *"The raised plateaus are all separated and too small. they should generally be connected. Use the reference art as a good example of how the heights should work."*
  - **Connected 3-Tier Hillside Plateaus Matching Reference Art (`scripts/world3d/poi_layer.gd`, `_build_connected_plateaus`):**
    - Replaced isolated small rectangles with a true road-aware 2D connected plateau heightfield (`tier_grid`: Tier 0 = `0.00m`, Tier 1 = `+0.64m`, Tier 2 = `+1.28m`) smoothed via morphological cleanup and small-island removal (`< 18` cells) so every plateau forms a broad, sweeping, continuous hillside tier (only 2 pooled draw calls: `RaisedTerraceWalls` + `RaisedTerraceLawns`):
      - **Lower Level (`0.00m`):** Foreground entrance yard, dirt pathways (`Tile.ROAD`), and the Cathedral Terrace's `2.1m`-clear stair landing aprons.
      - **Broad Connected Middle Plateau (`+0.64m`):** Sweeping continuous West/mid-left and East/South-East terraces with long unbroken 3D fieldstone retaining walls, wrought-iron railings, and wide `2.4m` embedded 4-step bullnose staircases climbing `0.00m -> +0.64m`.
      - **Massive Connected Upper Ridge (`+1.28m`):** One unbroken rear hillside spanning the entire North & North-East backdrop behind the Cathedral, accessed by twin wide `2.4m` staircases climbing `+0.64m -> +1.28m` (matching the reference art's twin rear staircases).
    - All mausoleums, tombstones, statues, sarcophagi, grass tufts, crows, and perimeter fences sit cleanly at unified `_ground_y(pt)` (`elev_fn + tier * 0.64`).
  - **Pathway-Only Pole Lanterns (`st_street_light`, `scripts/world3d/poi_layer.gd`):**
    - Removed East/West open-grass cathedral side-staircase lanterns and restricted every single pole lantern strictly to the green grass verge (`0.45–0.92m` outside the edge of continuous `Tile.ROAD` pathways, verified via live `path_fn` checking `Tile.ROAD` only, never water/marsh or open grass), `>= 1.1m` clear of stairs, `>= 0.35m` clear of walls/mausoleums, and `>= 6.8m` apart — with every wrought-iron arm & glowing lantern curving directly out over the dirt pathway.
  - **Complete Graveyard Tree Removal:**
    - Removed all `SwampKit.dead_tree` placement/rendering & `dead_tree_material()` from `scripts/world3d/poi_layer.gd`.
    - Deleted `assets/world3d/pieces/gy_dead_tree_a.glb{,.import}` and `assets/world3d/pieces/gy_dead_tree_b.glb{,.import}`.
    - Removed `_build_gnarled_dead_tree` and `Mat_DeadBark` from `tools/world3d/pieces/graveyard.py`, removed `gy_dead_tree_a`/`gy_dead_tree_b` from `data/world3d/pieces/graveyard.json`, and updated `tests/test_w3_graveyard.gd`.
  - **Unified Master Clearance & Road Avoidance (`scripts/world3d/poi_layer.gd`):**
    - Passed live `road_fn` (`world.view_tile(c) in [ROAD, WATER, MARSH]` + `poi["cells"]` roads + `paved_cells`) with generous verge buffers into `PoiLayer.build_cemetery_node()` so **ZERO tombstones, statues, sarcophagi, braziers, walls, lanterns, or mausoleums** ever land on a dirt pathway (`Tile.ROAD`), and retaining walls automatically open clean pier-flanked archways wherever they cross a road.
  - **Existing `Ground3D` Ground Tiles Reused Everywhere (Graveyard + Raised Cathedral Plaza + Crypts):**
    - Removed `GraveyardGround` (`YARD_GROUND_SHADER`) and `FlagstoneAvenue` completely from `PoiLayer` so Idle Realm's real **`Ground3D` + `Grass3D`** layer renders authentic sculpted `lawn`, `soil`, `path`, `town` ground tiles and live 3D grass blades beneath the entire cemetery.
    - The raised Cathedral Forecourt Plaza (`CathedralPlazaGround`) directly reuses Idle Realm's exact existing **`town` stone ground tile arrays** (`assets/world3d/ground/tiles_shape.png`, `tiles_albedo.png`, `tiles_stone.png`, `Ground3D._hues()`) with subtle architectural contact AO, moss in perimeter curb joints, directional GPU shadows, warm fire/emerald-mist `LightGrid` response, and exact `--voxel=0.0625` blocky stone-joint parity.
  - **Sculpted Gothic Cathedral (`gy_crypt_entrance.glb`, 95,086 tris, 1 draw-call primitive) — Zero LEGO Boxes, Zero Traffic Cones:**
    - Built with a dedicated `castle_house.py`-grade **`_HewnLibraryBuilder`** producing irregular chipped-corner hand-hewn fieldstone blocks (`face_stone`) with deep per-vertex mortar-joint ambient occlusion (`1.12` upper lip -> `0.34..0.46` mortar joint skirts), leaning stone faces, moody weathered gothic charcoal-grey stone palette matching `st_mausoleum`, and organic damp/mossy weathering concentrated in lower mortar joints.
    - Sculpted crocketed gothic spires (lancet-slit turret lanterns, 4 pointed triangular stone gablets/wimpergs, flush raised stone spire ribs, 3 tiers of gothic crocket lugs & trefoil finials), carved front-gable **rose oculus medallion** & pointed blind lancet arcade, 4 concentric chiseled-voussoir archivolts with progressive depth AO & drip-mold corbel stops, true curved 2-tier multi-voussoir flying buttresses, stone Y-tracery lancet side windows, watertight 13×18 overlapping weathered charcoal-slate roof (`face_slate`) with trefoil stone ridge cresting, and heavy V-grooved framed dark-oak doors (`-128°` / `+132°` wide open) with riveted fleur-de-lis wrought-iron hinge straps & escutcheon pull rings.
  - **Sculpted Gothic Terrace, Pierced Balustrades & Bullnose Stairs (`gy_cathedral_terrace.glb` 26,433 tris + `gy_outer_stairs.glb` 5,040 tris, built in Blender):**
    - Hewn-fieldstone chipped-corner retaining walls, weathered overhanging coping, **sculpted gothic vase-profile stone balusters bridged by pointed mini-arches**, multi-course hewn newel piers with pyramid finials, and weathered overhanging bullnose stairs with dark recessed risers.
  - **Reused Existing City Pole Lanterns (`st_street_light`):** All cemetery pathway lanterns reuse `st_street_light` (`PieceLayer.skin("models_out")`) alongside `st_mausoleum`, `st_tomb_round`, `st_tomb_cross`, `st_fence_iron`, `st_fence_iron_open`, `st_statue_knight`, `st_statue_scholar`, `st_brazier`, and `st_rock_pile_a/b`.
- **Files added / changed:**
  - `scripts/world3d/poi_layer.gd`
  - `scripts/world3d/crypt_3d.gd` (reuses `Ground3D` `STONE_FLOOR` directly; clean `cr_d2_stairs_down` above `y = 0.0`)
  - `shaders/world3d/graveyard_pbr.gdshader` (+ `.uid`)
  - `tools/world3d/pieces/graveyard.py` + `tools/world3d/pieces/graveyard.blend`
  - `assets/world3d/pieces/gy_crypt_entrance.glb`, `gy_cathedral_terrace.glb`, `gy_*.glb` (+ `.import`; `gy_dead_tree_*` & `gy_outer_stairs` deleted)
  - `data/world3d/pieces/graveyard.json`
  - `tests/test_w3_graveyard.gd`
- **HOOK commit:** `HOOK: register PoiLayer in World3DView.LAYERS` (isolated 1-line commit in `scripts/world3d/world_3d_view.gd`, preserved across `origin/world3d` merges)
- **Samples (beside this file):**
  - `gy_v22_day_wide.png` (1600x900 4× connected 3-tier hillside necropolis overview matching reference art elevation flow — `0.00m / +0.64m / +1.28m` sweeping connected plateaus, twin rear staircases, pathway-only pole lanterns, zero trees)
  - `gy_v22_closeup.png` (1080x1080 close-up on cathedral, cobblestone plaza, wide East stair aisle & twin rear stepped terraces)
  - `gy_v22_night_phone.png` (1080x1920 midnight smooth phone portrait with matching `Ground3D` moonlit connected plateau lawns)
  - `gy_v22_night_voxel.png` (1080x1920 midnight `--voxel=0.0625` block-size parity)
  - `gy_v22_day_phone.png` (1080x1920 afternoon phone portrait)
  - `crypt_g3d_v17_hall_phone.png` / `crypt_g3d_v17_hall_closeup.png` (Crypt reusing real `Ground3D` `STONE_FLOOR` ground tiles)
- **Budgets:**
  - Full 4× (~38×38m) connected 3-tier necropolis POI: 720,035 total tris across entire 4-quadrant necropolis (visible phone portrait frustum ~110k–145k tris), **34 draw calls**, 8 lights (2 cathedral glow + 6 pathway pole lanterns).
- **Tests (final post-merge verification after `origin/world3d` merge `07ff7429`):**
  - `tools\check.ps1 -Only "world3d"`: **187 passed, 0 failed, 183,385 checks** (0 test failures; upstream headless renderer exit notice in `ambient_life.gd`/`test_w3_town.gd`).
  - `tools\check.ps1 -Only "dungeon"`: **15 passed, 0 failed, 9,302 checks** (`CHECK PASSED`).
  - `tools\check.ps1 -Only "swamp"`: **12 passed, 0 failed, 3,190 checks** (`CHECK PASSED`).
  - `tools\check.ps1 -Only "mine"` + direct underground suites: **24/24 passed** (`world3d: mine` 3/3, 32 checks; `world3d: interior` 1/1, 12 checks; `world3d: PoiLayer` 2/2, 15 checks; `world3d: cave` 4/4, 11 checks; `world3d: crypt` 2/2, 84 checks; all `mines:` gameplay tests passed, 178,124 checks).
- **What is left:** None — all four tasks (`S5-10`, `S5-11`, `S5-12`, `S5-15`) plus owner follow-up work (SW/SE flush-mountain cave & mine entrances, unified Mountains v6 cave walls, carved interior `up`/`down` portals with volumetric daylight, and branching crypt layouts with dead-end treasure vaults) are 100% owner-approved, merged with `origin/world3d`, verified, and pushed to `agent/underground`.
