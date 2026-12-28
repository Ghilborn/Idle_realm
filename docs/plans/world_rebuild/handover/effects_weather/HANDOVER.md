# Effects & Weather Handover (Branch `agent/effects-weather`)

**Status:** Waiting for owner approval on **Job 1 first sample (fire bolt at night, v5)** and **Job 2 first sample (rain at night in a town street, v5)**. Nothing has been spread to the live `World3DView` or other spells/weathers yet. **Job 3 (Swamp Cave & Corrupted Oasis)** has not started and is held until the underground work is merged into `world3d`.

---

## 1. What Is Done

### Job 1 — Spells and Blows (`S5-22`, First Sample: Fire Bolt at Night, v5)
- **`data/world3d/spells3d.json`**: Data-driven configuration defining the 8 reusable effect archetypes (`bolt`, `burst`, `ground_ring`, `beam`, `shield`, `rain`, `summon`, `heal`), spell color/timing mappings, combat hit-spark material presets, fall-dust settings, and the concurrency caps (`max_full_effects = 3`, `compact_scale = 0.58`, `max_lights = 8`).
- **`scripts/world3d/combat_fx.gd`** (`class_name CombatFx extends WorldLayer3D`):
  - Full v5 fire bolt implementation with sculpted 3-shell volumetric comet head (silky noise-feathered boiling plasma nucleus, roaring domain-warped flame mantle, wispy outer flame tongues), dynamic crossed 3D fire-and-smoke ribbon wake, atmospheric scatter halo, 56 velocity-stretched swirling embers / impact starburst sparks (`MultiMesh`), and ground under-glow transitioning into a charred scorch crater with cooling magma cracks on impact.
  - Uses existing lighting (`LightGrid.add`, `move`, `burn`, `tint`, `remove`, plus `FireLight` flicker/shake). Flares on impact and always removes its light when finished or cleared.
  - Enforces max 3 concurrent full-size effects (4th+ spawns compact), deterministic hash seeds, `shift()` support for moving `Iso3D.origin`, and cached materials (zero runtime shader compilation).
  - Visuals only: no gameplay, damage, or combat rule changes.
- **`shaders/world3d/spell_bolt.gdshader`**, **`spell_trail.gdshader`**, **`spell_glow.gdshader`**, **`spell_sparks.gdshader`**, **`spell_ground.gdshader`**: Premultiplied-alpha and additive Mobile-renderer shaders with `w3_voxel` support.
- **`tests/test_w3_combat_fx.gd`**: 4 headless tests covering `spells3d.json` schema, flight/impact lifecycle and zero leaked `LightGrid` lights, max-3 full-size cap, and origin `shift()`/`clear_effects()`.

### Job 2 — Weather (`S4-09`, First Sample: Rain at Night in a Town Street, v5)
- **`data/world3d/weather.json`**: Data-driven presets for `clear`, `cloudy`, `mist`, `rain`, `storm`, deterministic biome weights, `town_evening_rain_chance = 0.20` (one evening in five), 5-game-minute transition time, 60 s wet-up / 180 s dry-down timings, 0.15 s storm lightning flash config, and per-quality streak/splash counts.
- **`scripts/world3d/weather_3d.gd`** (`class_name Weather3D extends WorldLayer3D`):
  - World-space lit 3D cinema rain streaks (`MultiMesh`, 3 depth tiers with gust-angle scatter; cool silver-blue in moonlight, golden-lit inside `LightGrid` street-lamp cones).
  - Pavement-and-water-masked raindrop splash rings (`MultiMesh` reading `Ground3D` `heights` and `map` so splashes hug wet cobblestones and never float on grass/flowers).
  - Low drifting rain haze catching street-lamp light from `w3_grid` while parting around `w3_hero`.
  - Drives `w3_wind` global (moving trees, bushes, hedges, and grass), `Ground3D` `rain` wetness and `cloud_shadow` uniforms, `Water3D` raindrop rings, and `SkyClock` dimming + storm lightning flash.
  - Visuals only: no gameplay rule changes.
- **`shaders/world3d/fx_rain.gdshader`**, **`fx_rain_splashes.gdshader`**, **`fx_weather_mist.gdshader`**.
- **`tests/test_w3_weather.gd`**: 4 headless tests covering `weather.json`, deterministic seed/day/slot/biome picking (including town evening rain rate), wetness rise/slow-dry + wind scaling, and storm sky dimming + 0.15 s lightning flash.

### Sample Harness
- **`tools/world3d/sample_effects_weather.gd`**: Reproducible capture and exact same-scene OFF-vs-ON Medium-tier cost probe script on the live 3D game (`1080x1920`, step 2 Medium).

---

## 2. Sample Pictures, Critic Scores & Honest Assessment (v5)

Pictures saved in `docs/plans/world_rebuild/handover/effects_weather/pictures/`:

| Sample | Files | `critic.gd --kind=dusk` | Honest Score | Biggest Weakness |
|---|---|---|---|---|
| **Job 1: Fire Bolt at Night (v5)** | `fire_bolt_v5_fly.png`, `fire_bolt_v5_impact.png`, `fire_bolt_v5_closeup.png`, `fire_bolt_v5_impact_closeup.png` | **PASS** (fly: `0.43 / 4.51 / 0.81 / 0.08 / 0.11`; impact: `0.53 / 4.95 / 0.68 / 0.08 / 0.12`) | **8.4 / 10** | Close-up reveals the back edge of the flame-and-smoke ribbon ends slightly abruptly rather than feathering into a longer wispy curling smoke tail, and the nose still shows a slight pointed cone silhouette; easy shader/ribbon taper fix once approved. |
| **Job 2: Rain at Night in a Town Street (v5)** | `rain_street_v5_on.png`, `rain_street_v5_off.png`, `rain_street_v5_closeup.png` | `0.40 / 5.09 / 0.94 / 0.10 / 0.08` (contrast/focus/split/repeat all strong PASS; `empty` sits at `0.101` vs `0.100` due to dark unlit foreground roof tiles) | **8.9 / 10** | Roof tiles do not yet have wet specular sheen or dripping eave streaks (only ground/cobbles are wet so far), and hanging shop signs in `kit_house.gd` do not yet sway with `w3_wind` (only trees, bushes, hedges, and grass sway). |

---

## 3. Medium-Tier Cost Report (OFF vs ON, Same Frozen Scene)

Measured via `RenderingServer` at quality step 2 (`Medium`), `1080x1920`, seed `7`, cell `(15, -13)` (dense market square, HUD hidden):

| Effect | Scene OFF (tris / draws) | Scene ON (tris / draws) | Pure Effect Delta (tris / draws) |
|---|---:|---:|---:|
| **Fire Bolt — Mid-Flight (v5)** | 210,796 / 129 | 211,826 / 133 | **+1,030 tris / +4 draws** |
| **Fire Bolt — Impact (v5)** | 206,592 / 129 | 207,622 / 133 | **+1,030 tris / +4 draws** |
| **Rain at Night — Full Town Street (v5)** | 210,796 / 129 | 211,814 / 132 | **+1,018 tris / +3 draws** |

*Note on scene total:* The untouched baseline at market square cell `(15, -13)` already sits at `210,796` tris / `129` draws with both effects OFF; both new effects themselves are ultra-light (~1,020 tris and 3–4 draws each — under 0.6% of the 180,000-triangle budget and under 3.4% of the 120-draw budget).

---

## 4. Files Changed Outside Owned Paths

- **`shaders/world3d/ground.gdshader`** (committed in its own dedicated small commit):
  - Added `global uniform vec4 w3_wind` and `uniform float cloud_shadow = 0.0`.
  - Upgraded the `rain > 0.0` branch with dual-scale organic street puddles, procedural raindrop ripples inside puddles, and 3-tap dark-mirror liquid-gold street-lamp reflections.
  - Zero behavior change when `rain == 0.0` and `cloud_shadow == 0.0`.

No forbidden files (`cave_3d.gd`, `crypt_3d.gd`, `poi_layer.gd`, `piece_layer.gd`, `lamp_keeper.gd`, `light_grid.gd`, `place_fires.gd`, `street_test.gd`) were modified. `world_3d_view.gd` was intentionally left untouched until owner approval.

---

## 5. Tests & Automated Checks Run

- `tools/check.ps1 -Only "spells3d,fire bolt,combat effects,CombatFx,weather.json,weather choice,rain raises,storm dims"`: **PASS** (8 tests passed, 0 failed, 40 checks).
- `tools/check.ps1 -Base origin/world3d` (affected check): 308 of 310 tests passed (375,649 checks) + clean main scene boot & save reload; the 2 unrelated tests that tripped under 8-process load (`world3d: the houses of the town stand, open for the hero and shut behind him` and `placement: startup stays within budget, no extra city laid out`) both passed cleanly on isolated re-run (2 passed, 0 failed, 57 checks).

---

## 6. Plainly: What Was NOT Tested

- **Real Pixel 8 hardware timing (FPS / GPU ms / thermal)**: Only rendered and measured on desktop Vulkan Forward Mobile (`NVIDIA GeForce GTX 1050 Ti`); real Pixel 8 frame times were not measured.
- **Blocky mode (`--voxel=0.0625`) visual renders**: Shader support (`w3_voxel`) is written in `spell_bolt.gdshader`, `spell_trail.gdshader`, and `spell_ground.gdshader`, but blocky screenshots were not yet captured.
- **Remaining 7 spell archetypes & weapon blows (`burst`, `ground_ring`, `beam`, `shield`, `rain`, `summon`, `heal`, weapon trails, material sparks, fall dust)**: Held pending owner approval of the v5 fire bolt sample.
- **Remaining 4 weather kinds & daytime cloud shadows / storm lightning renders (`clear`, `cloudy`, `mist`, `storm`) and 30-shot sheet**: Headless state/timing logic is unit-tested, but visual renders are held pending owner approval of the v5 night rain sample.
- **Hanging sign wind sway & wet roof sheen**: Not yet wired into `set_lit.gdshader` / `kit_house.gd` (would touch shared building shader; deferred until after first-sample approval).
- **Job 3 (Swamp Cave & Corrupted Oasis)**: Not started; waiting for underground work to land in `world3d`.
