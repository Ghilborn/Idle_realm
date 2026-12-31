> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# Effects, Weather & Bog/Oasis Underground — Handover

- **Branch:** `agent/effects-weather` (branched from `origin/world3d`, synced with `origin/world3d` at merge `c88ba260`)
- **Scope:** Job 1 (`S5-22` Spells & Blows), Job 2 (`S4-09` Weather), Job 3 (`S5-13` Swamp Cave & `S5-14` Corrupted Oasis)
- **Renderer Tested:** Godot 4.7.2 Vulkan **Forward Mobile**, `1080×1920`, MSAA 4x, Medium quality (`Quality3D` step 2)
- **Board Status:** `BOARD.md` and `board_state.json` were intentionally left untouched per brief.

> [!IMPORTANT]
> **Plan Update Needed for Next Agent (`docs/plans/world_rebuild/stages/stage_5.md`, task `S5-22`):**
> The owner explicitly directed: *"No, remove summon entirely and pass that onto agent at end to update plan."*
> The `summon` effect has been completely removed from `CombatFx`, `data/world3d/spells3d.json`, shaders, and unit tests. Please update `stage_5.md` (`S5-22`) to reflect the **7 approved spell effects** (`bolt`, `burst`, `ground_ring`, `beam`, `shield`, `rain`, `heal`).

---

## Summary of Status by Job

| Task | Deliverable | Owner Status | Notes |
| --- | --- | --- | --- |
| `S5-22` | **7 Reusable 3D Spell Effects** (`bolt`, `burst`, `ground_ring`, `beam`, `shield`, `rain`, `heal`) | **APPROVED** | Looks-only, `max_full_effects = 3`, zero leaked `LightGrid` lights |
| `S5-22` | `summon` effect | **REMOVED PER OWNER** | Deleted from code, data, shaders & tests; update `stage_5.md` |
| `S5-22` | Melee Blows (`weapon_trail`, `hit_sparks`, `fall_dust`) | **DEFERRED PER OWNER** | *"Remove melee effects, those come later"* — backend helpers remain implemented & unit-tested in `CombatFx` |
| `S4-09` | **Weather System** (`clear`, `cloudy`, `mist`, `rain`, `storm`, coastal water rings, daytime tree wind) | **APPROVED** | All 5 states, volumetric 3D mist, GPU raindrop rings, rigid-crown 3–5 s storm tree gusts & steady downwind chimney smoke |
| `S5-13` | **Swamp Cave** (room, entrance, up/down levels, 72×72 layouts & dead-end treasure chests) | **APPROVED** | Reuses approved cave walls & SwampKit models; missing model list below |
| `S5-14` | **Corrupted Oasis** | **PAUSED PER OWNER** | *"Leave this one for now."* Prototype room/shader/config/tests exist on branch; missing model list below |

---

## Job 1: Spells and Blows (`S5-22`)

### What Is Done (APPROVED)
- **Controller & Data:** `scripts/world3d/combat_fx.gd`, `data/world3d/spells3d.json`, `shaders/world3d/fx_vol_noise.png` (seamless 64³ 4-channel Perlin-Worley + Curl 3D fluid volume atlas), `assets/world3d/fx/fireball_burst_8x8.png` (GPU fluid flipbook).
- **7 Approved Reusable Effects** (all rendered at `render_priority < 1` so spells shine cleanly through `FrontLayer` transparent tree canopies, and all lights registered via `LightGrid.add/burn/tint/remove` with guaranteed cleanup):
  1. **Fire Bolt (`bolt`, v12 — APPROVED, `22c20f55`):** Blazing plasma core, trailing ribbon & ember wake, organic conical wall-rebound explosion without ground mark (`spell_bolt.gdshader`, `spell_trail.gdshader`, `spell_burst.gdshader`, `spell_smoke.gdshader`, `spell_sparks.gdshader`, `spell_ring.gdshader`).
  2. **Flamestrike / Pyroclastic Vortex (`burst`, v8 — APPROVED, `ece499ac`):** True 3D raymarched volumetric flame core (`spell_flamestrike.gdshader`) wrapped in sculpted counter-twisting 3D fire vortex ribbons (`spell_fire_ribbon.gdshader`), ground-up eruption, and ember lift.
  3. **Frost Nova (`ground_ring`, v4 — APPROVED, `83ac3036`):** Expanding frost ring (`spell_ground_ring.gdshader`) with 3D crystalline ice spikes (`spell_shards.gdshader`) that fracture and tumble apart into crumbling ice debris (`spell_ice_debris.gdshader`) instead of shrinking into the floor.
  4. **Lightning Strike (`beam`, v4 — APPROVED, `6e441744`):** Sky-to-ground forked lightning bolt (`spell_beam.gdshader`) with randomized 5–10° strike inclination, branching sub-arcs, and impact flare.
  5. **Mage Armour (`shield`, v3 — APPROVED, `83ac3036`):** Ultra-transparent Fresnel arcane barrier (`spell_shield.gdshader`) that remains attached to the Hero for its full duration.
  6. **Celestial Single Meteor (`rain`, v8 — APPROVED, `ece499ac`):** Compact Voronoi-faceted 3D incandescent asteroid (`spell_meteor_rock.gdshader`) with sculpted Mach-20 bow-shock hood & volumetric slipstream wake (`spell_rain_streak.gdshader`), impacting with upturned 3D cobblestone crater slabs (`spell_crater_slabs.gdshader`), compression shock dome (`spell_shock_dome.gdshader`), and volumetric lava fountain (`spell_meteor_impact.gdshader`).
  7. **Heal & Restoration (`heal`, v4 — APPROVED, `83ac3036`):** Braided ascending emerald-gold energy ribbons & motes (`spell_heal.gdshader`) with no distracting ground aura.
- **Limits & Rules:** `max_full_effects = 3` enforced in `CombatFx`; zero changes to combat damage, mana, or game rules.
- **Deferred:** Melee Blows (`weapon_trail`, `hit_sparks` across 6 materials, `fall_dust`) are implemented and unit-tested in `CombatFx`, but visually deferred per owner instruction.

### Approved Spell Pictures (`pictures/`)
- Fire Bolt v12: [fire_bolt_v12_fly.png](pictures/fire_bolt_v12_fly.png), [fire_bolt_v12_impact.png](pictures/fire_bolt_v12_impact.png)
- Flamestrike v8: [spell_burst_v8_peak.png](pictures/spell_burst_v8_peak.png), [spell_burst_v8_closeup.png](pictures/spell_burst_v8_closeup.png)
- Frost Nova v4: [spell_ground_ring_v4_peak.png](pictures/spell_ground_ring_v4_peak.png), [spell_ground_ring_v4_shatter.png](pictures/spell_ground_ring_v4_shatter.png)
- Lightning Strike v4: [spell_strike_v4_peak.png](pictures/spell_strike_v4_peak.png), [spell_strike_v4_angle1.png](pictures/spell_strike_v4_angle1.png)
- Mage Armour v3: [spell_shield_v3_peak.png](pictures/spell_shield_v3_peak.png)
- Celestial Single Meteor v8: [spell_meteor_v8_descent.png](pictures/spell_meteor_v8_descent.png), [spell_meteor_v8_peak.png](pictures/spell_meteor_v8_peak.png)
- Heal & Restoration v4: [spell_heal_v4_peak.png](pictures/spell_heal_v4_peak.png)

---

## Job 2: Weather (`S4-09`)

### What Is Done (100% APPROVED)
- **Controller & Data:** `scripts/world3d/weather_3d.gd`, `data/world3d/weather.json`, registered in `World3DView.LAYERS` (`scripts/world3d/world_3d_view.gd`) with `SkyClock` lighting dimming and deterministic seed/day/slot/biome scheduling. Looks-only: zero effect on gameplay rules.
- **All 5 Approved States + Tree Wind:**
  - **Clear (`weather_clear_v5_peak.png`):** Dry daytime baseline, calm breeze.
  - **Cloudy (v6 — APPROVED, `53571a30`):** C2-continuous quintic domain-warped cumulus shadow field in `ground.gdshader` casting large, smooth sweeping cloud shadows across sunlit streets with zero blockiness.
  - **Mist (v5 — APPROVED, `aaaa34e2`):** Fullscreen 3D world-space volumetric raymarched height-fog pass (`shaders/world3d/fx_weather_mist.gdshader`, **2 tris / 1 draw call**) reconstructing opaque surface depth, marching 6 steps through our 64³ 3D curl-noise volume (`fx_vol_noise.png`) above `Ground3D` `heights`, and wrapping street lamps in true 3D spherical Mie-scattering amber halos (`render_priority = 2` so foreground `FrontLayer` trees blend naturally).
  - **Rain & Coastal Water Rings (v5 — APPROVED, `aaaa34e2`, `cc4dcbb5`):** Wet dark-mirror streets reflecting warm street lamps (`ground.gdshader`), wet outdoor roof sheen (`set_lit.gdshader`), world-space lit 3D rain streaks (`fx_rain.gdshader`), terrain-hugging pavement splashes (`fx_rain_splashes.gdshader`), and a 3-layer procedural GPU raindrop ripple layer (`15–30 cm` concentric rings) directly in `water.gdshader` (**+0 extra draws / +0 extra tris**).
  - **Storm (v7 — APPROVED, `bb76e09a`, `1307ee15`):** Edge-to-edge driving rain (`22×11.5×22` volume, `1,350` streaks + `240` splashes at Medium), crisp double-peak electric blue-white lightning flashes, steady downwind shredding chimney smoke (`fx_plume.gdshader`), exterior hanging shop signs (`kit_house.gd` + `set_lit.gdshader`) swinging rigidly on their iron mounting bars, and traveling 3–5 s held & shaking rigid-crown tree gusts (`leaf.gdshader` + `FrontLayer.with()` wind margin `grow(1.6)`).
  - **Daytime Tree Wind (v2 — APPROVED, `355998e8`):** Calm elastic cantilever bend in `leaf.gdshader` preserved untouched for non-storm weather.

### Measured Forward Mobile Costs (Medium Quality, `1080×1920`, MSAA 4x)
| State | Total Triangles | Total Draw Calls | Delta vs Clear OFF |
| --- | ---: | ---: | --- |
| Clear Daytime Baseline (OFF, 13.5h) | 203,893 | 120 | baseline |
| Cloudy v6 (13.5h) | 203,891 | 121 | +0 tris / +1 draw |
| Mist v5 (Dusk 19.3h, lamps on) | 212,890 | 127 | +8,997 tris / +7 draws (mist pass itself: 2 tris / 1 draw) |
| Rain v5 (Night 22.0h) | 208,863 | 129 | +4,970 tris / +9 draws |
| Storm v7 (Night 22.0h, 1,350 streaks) | 209,055 | 128 | +5,162 tris / +8 draws |
| Coastal Shore Rain + Water Rings v5 (16.5h) | 103,187 | 81 | +0 extra draws / +0 extra tris for water rings |

*(Note: The town plaza scene baseline itself sits around ~204k tris / 120 draws at Medium before weather; the owner explicitly waived the Pixel 8 180k total triangle cap during visual iteration, while Weather itself adds only +1 to +9 draws and +0 to +5.2k tris in rain/storm.)*

### Approved Weather Pictures (`pictures/`)
- Clear baseline: [weather_clear_v5_peak.png](pictures/weather_clear_v5_peak.png)
- Cloudy v6: [weather_cloudy_v6_peak.png](pictures/weather_cloudy_v6_peak.png)
- Volumetric Mist v5: [weather_mist_v5_peak.png](pictures/weather_mist_v5_peak.png), [weather_mist_v5_closeup.png](pictures/weather_mist_v5_closeup.png)
- Night Rain v5 & Coastal Water Rings v5: [weather_rain_v5_peak.png](pictures/weather_rain_v5_peak.png), [weather_water_rings_v5_peak.png](pictures/weather_water_rings_v5_peak.png), [weather_water_rings_v5_closeup.png](pictures/weather_water_rings_v5_closeup.png)
- Storm v7: [weather_storm_v7_dark.png](pictures/weather_storm_v7_dark.png), [weather_storm_v7_peak.png](pictures/weather_storm_v7_peak.png), [weather_storm_v7_closeup.png](pictures/weather_storm_v7_closeup.png)
- Daytime Tree Wind v2: [tree_wind_day_v2.png](pictures/tree_wind_day_v2.png)

---

## Job 3: Swamp Cave (`S5-13`) and Corrupted Oasis (`S5-14`)

### Swamp Cave (`S5-13`) — APPROVED
- **Implementation:** `scripts/world3d/bog_oasis_3d.gd`, `data/world3d/pieces/bog.json`, `shaders/world3d/bog_moss_rock.gdshader`, `shaders/world3d/bog_wood.gdshader`, `shaders/world3d/bog_gas.gdshader`, `shaders/world3d/swamp_grotto_floor.gdshader`, `shaders/world3d/swamp_wall_moss.gdshader`, `shaders/world3d/underground_tint.gdshader`.
- Reuses approved Mountains v6 / cave rock walls and SwampKit flora/mushrooms/trees (no new detailed sculpted models).
- Features damp trodden mud/earthen floor, mossy dark charcoal-slate cavern walls, bioluminescent cyan-teal & purple mushroom clusters, bubbling bog pools with rising green miasma gas, crooked plank boardwalks, Blair Witch-style timber/twig charms, warm candle/brazier + emerald witchfire `LightGrid` contrast, surface entrance & up/down level portals, and **doubled 72×72 multi-room layouts** (`4fe2ec03` in `data/dungeons.json` + `scripts/world/dungeons.gd`, `c841cf14` 3D treasure chests in dead-end alcoves).

### Approved Swamp Cave Pictures (`pictures/`)
- Room v21 (with 3D hero): [swamp_cave_v21_phone.png](pictures/swamp_cave_v21_phone.png), [swamp_cave_v21_closeup.png](pictures/swamp_cave_v21_closeup.png)
- Entrance & Up/Down Levels: [swamp_cave_entrance.png](pictures/swamp_cave_entrance.png), [swamp_cave_down.png](pictures/swamp_cave_down.png), [swamp_cave_up.png](pictures/swamp_cave_up.png)
- 72×72 Multi-Room Layouts & Dead-End Treasure Chest: [swamp_cave_layout_l1.png](pictures/swamp_cave_layout_l1.png), [swamp_cave_layout_l3_boss.png](pictures/swamp_cave_layout_l3_boss.png), [swamp_cave_deadend_chest.png](pictures/swamp_cave_deadend_chest.png)

### Corrupted Oasis (`S5-14`) — PAUSED PER OWNER
- Prototype builder (`BogOasis3D.build_corrupted_oasis_room`), config (`data/world3d/pieces/corrupted.json`), shader (`shaders/world3d/oasis_water.gdshader`), and unit test (`test_w3_bog_oasis.gd`) exist on the branch, paused at v22 per owner (*"Leave this one for now."*).

### Missing Models Inventory (from `bog.json` & `corrupted.json`)
- **Swamp Cave (`S5-13`):**
  - Dedicated Blair Witch hanging stick-effigy, bone-chime & tattered-banner rack models (currently composed from simple lashed twig/plank primitives & tattered cloth strips).
  - Rotting bog plank walkway / marsh bridge piece (`bog_plank_walkway`, currently composed from simple crooked plank primitives).
  - Dedicated hanging swamp cave wall-root curtains & fallen hollow mossy logs (currently reusing `SwampKit.dead_tree` arches & tilted trunks).
- **Corrupted Oasis (`S5-14`):**
  - Dedicated translucent jagged ruby-crimson crystal wall clusters (currently reusing blood-crimson shaded `mi_crystal_wall_a/b`).
  - Gnarled leafless desert dead-tree root cluster without hanging moss wisps (currently reusing dark-tinted `SwampKit.dead_tree`).
  - Giant weathered desert beast ribcage & scattered canyon bones (currently reusing `cr_bones` & `de_skull`).
  - Sculpted sandstone canyon ceiling overhang arch pieces (currently cast via overhead shadow-only canyon rim slabs).

---

## Files Changed Outside Our Own (Dedicated Shared-File Commits)

Every shared-file change was isolated in its own small commit. **Zero forbidden files** (`cave_3d.gd`, `crypt_3d.gd`, `poi_layer.gd`, `piece_layer.gd`, `lamp_keeper.gd`, `light_grid.gd`, `place_fires.gd`, `street_test.gd`, `BOARD.md`, `board_state.json`) were modified by any commit on this branch.

| Commit | Shared Files Changed | Purpose |
| --- | --- | --- |
| `5b40e06f` | `shaders/world3d/ground.gdshader` | Wet street puddle ripples, lamp mirror reflections & `cloud_shadow` uniform |
| `bbd5e10d` | `project.godot`, `shaders/world3d/set_lit.gdshader` | Added `w3_rain` shader global and wet outdoor roof sheen |
| `355998e8` | `shaders/world3d/leaf.gdshader` | Cantilever Daytime Tree Wind v2 bend without vertex warping |
| `4fe2ec03` | `data/dungeons.json`, `scripts/world/dungeons.gd` | Doubled `bog_cave` to 72×72 with tunnels, side rooms & dead-end chest alcoves |
| `cc621c75` | `scripts/world3d/kit_house.gd`, `scripts/world3d/world_3d_view.gd`, `shaders/world3d/ground.gdshader`, `shaders/world3d/set_lit.gdshader` | Registered `Weather3D` in `World3DView.LAYERS`, separated exterior hanging shop signs (`_hang_signs` + `sign_sway`), dew puddle evaporation threshold |
| `cc4dcbb5` | `shaders/world3d/ground.gdshader`, `shaders/world3d/water.gdshader`, `shaders/world3d/leaf.gdshader`, `shaders/world3d/set_lit.gdshader` | Smooth cumulus clouds, 3-layer GPU raindrop rings on water (`w3_rain`), storm gust upgrades |
| `53571a30` | `scripts/world3d/front_layer.gd`, `shaders/world3d/ground.gdshader`, `shaders/world3d/leaf.gdshader`, `shaders/world3d/set_lit.gdshader` | Full-range cumulus shadow sweep, rigid-crown tree tilt rotation, `FrontLayer.with()` wind margin `grow(1.6)` |
| `1307ee15` | `shaders/world3d/fx_plume.gdshader`, `shaders/world3d/leaf.gdshader`, `shaders/world3d/set_lit.gdshader` | Steady downwind shredding chimney smoke & traveling 3–5 s shader-local storm gusts |

---

## Automated Tests Run & Verified

- `tests/test_w3_combat_fx.gd` (`--only="world3d: CombatFx"`): **6/6 PASS (83 checks)** — verifies `spells3d.json` (7 reusable kinds, 6 hit materials), Fire Bolt flight/impact/light cleanup, full lifecycle for all 7 kinds with 0 leaked lights, melee helper lifecycle, `max_full_effects = 3` cap, shift/shake/hit-stop.
- `tests/test_w3_weather.gd` (`--only="world3d: weather"`): **5/5 PASS (20 checks)** — verifies `weather.json` 5 states, deterministic seed/day/slot/biome picking, wetness buildup & slow drying, storm sky dimming & lightning flash, and distinct 5-state presets + `trigger_lightning()`.
- `tests/test_w3_bog_oasis.gd` + affected `corrupted oasis` dungeon check (`bog.json`, `Swamp Cave`, `Corrupted Oasis`): **5/5 PASS (327 checks)** — verifies config & missing-model lists (4 checks), Swamp Cave room + portals + layouts with 0 leaked lights (17 checks), and Corrupted Oasis 3-level dungeon + pulsing 3D lights & cleanup (306 checks).
- Affected regression suites verified earlier after shared edits (`kit_house.gd`, `world_3d_view.gd`):
  - `--only="world3d: house"`: **11/11 PASS (2,902 checks)**
  - `--only="world3d: the 3D view"`: **1/1 PASS (576 checks)**

---

## Plainly What Was Not Tested

1. **Physical Pixel 8 Android Hardware Performance / Thermals:** All visual captures and triangle/draw measurements were taken on desktop Vulkan Forward Mobile (GTX 1050 Ti, `1080×1920`, MSAA 4x, Medium quality). Live on-device Pixel 8 frame-time profiling and shader warm-up stutters were not tested.
2. **Live Combat Integration Wiring for `CombatFx`:** `CombatFx` and all 7 approved spell shaders were verified through dedicated showcase harnesses (`capture_spells_showcase.gd`, `sample_effects_weather.gd`) and headless unit tests (`test_w3_combat_fx.gd`), not wired into live combat casts in `scripts/magic/spell_fx.gd` or `scripts/combat/move_fx.gd` during active real-time fights.
3. **Melee Blows Visual Review:** Visually deferred per owner (*"Remove melee effects, those come later"*); only headless unit lifecycle tests were run for weapon trails, material hit sparks, and fall dust.
4. **Corrupted Oasis (`S5-14`) Visual Sign-Off & Entrances/Layouts:** Paused at v22 per owner (*"Leave this one for now."*).
5. **Multi-Hour Real-Time Weather Transitions Across All Biomes:** Deterministic weather scheduling, 5-game-minute smooth blending, 60 s wetting / 180 s drying curves, and storm lightning intervals were verified via headless unit tests (`test_w3_weather.gd`), while visual captures inspected forced states (`clear`, `cloudy`, `mist`, `rain`, `storm`, and coastal shoreline `water_rings`).
6. **Full Unfiltered Test Suite (`tools/check.ps1`):** Targeted affected `world3d` suites (`CombatFx`, `weather`, `bog/Swamp Cave/Corrupted Oasis`, `house`, `the 3D view lies under the 2D one`) were run and passed; unrelated 2D simulation/economy tests were not run.
