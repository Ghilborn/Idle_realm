# Idle Realm — project rules for Claude Code

A top-down 2D idle RPG for Android, built in Godot. The full design is in `docs/design.md`; the milestone plan is in `docs/roadmap.md`. Read both before starting new work, and update them when a decision changes.

## Engine and tools

- Godot **4.7.2** standard build (not .NET), at `C:\Godot\`.
  - Use the console build for all command-line runs: `C:\Godot\Godot_v4.7.2-stable_win64_console.exe`.
- Language: **GDScript only**, with static typing wherever practical (`var x: int`, `-> void`).
- Renderer: **Mobile**. Avoid features the Mobile/Compatibility renderers don't support.
- Git: branch `main`, identity set in this repo's config. Remote `origin` is the **public** GitHub repo `Ghilborn/Idle_realm` (default branch `main`); push only when the owner asks. Run `tools/check.ps1` before committing, and commit after each finished milestone or fix.

## Target platform

- Android phone, **portrait**, base resolution **720×1280** (stretch mode `canvas_items`, aspect `expand`).
- **Touch only:** every action must work by tap or by the on-screen joystick. No keyboard shortcuts, hover or right-click required (keyboard is fine as an extra for PC testing).
- Development and play-testing happen on Windows first; Android export comes later (see roadmap).

## Code conventions

- Folders: `scenes/` (.tscn), `scripts/` (by area: `world/`, `hero/`, `ui/`, …), `data/` (balancing data), `tests/`, `tools/`, `docs/`.
- **Data-driven balancing:** numbers such as noise thresholds, speeds, skill curves, drop rates and recipes live in JSON files under `res://data/`, not hard-coded in scripts.
  - Android export presets must include `*.json` in the non-resource include filter.
- Keep game logic separate from presentation where possible, so it can be tested headless. Logic classes extend `RefCounted`; nodes call into them.
- Gameplay nodes expose a `step(delta)` method called from `_process`/`_physics_process`, so tests can drive them deterministically.
- Randomness that must be repeatable (world generation) is derived from the world seed, never from the global RNG.
- Original content only: no names, art, maps or text copied from Ultima Online or any other game.

## Checking your work (required after every change)

Run from the project root:

```bash
powershell -ExecutionPolicy Bypass -File tools\check.ps1
```

This (1) imports the project, (2) runs the test suite in `tests/run_tests.gd`, and (3) boots the main scene headless for a few hundred frames. It fails on any test failure or script error. Fix every failure before reporting back. Add or update tests for any new game logic.

- Default = **fast check**: imports, runs every test that took under 60 s last time plus the slow ones whose code mentions a file changed since `main` (listed in the output, as are the skipped ones), and boots. `-Full` runs every test (do this before a milestone commit or merge; about 30 min); `-Quick` runs every test without the boots; `-Only "a,b"` some tests.
- Tests share worlds through `WorldCache.shared(seed, cfg)` (a per-run cache folder, `IDLEREALM_TEST_CACHE`, cleared each run; filled by `tools/warm_test_cache.gd` and by each long test as it ends). Use it instead of `WorldGenerator.new` in tests, except where a test compares worlds or checks the work of making one (`COLD_TEST_WORDS` in `run_tests.gd` lists those tests by name; a second world of the same seed in one test is always made from nothing).
- Every Godot process of the check has a timeout (`-TimeoutMin`, 40). Test times are kept in `tests/test_times.txt` (rewritten by a run; it decides the sharding and which tests are slow).

To open the game in a window for the user to play-test:

```bash
C:\Godot\Godot_v4.7.2-stable_win64.exe --path A:\IdleRealm
```

## Assets

- **Isometric** view: 64×32 diamond ground tiles (`TILE_LAYOUT_DIAMOND_DOWN`), camera zoom 1.0. Tall things (trees, rocks, characters) are Y-sorted children of `WorldMap` with their feet on the cell centre.
- Sheets stay <= 4096 px (test "tile sheets"): terrain.png holds grid rows 0-31 and `terrain_2.png` rows 32-38 (atlas source `TerrainArt.SOURCE_B`; always address ground tiles through `TerrainArt.put_ground` / `sheet_source` / `sheet_cell`); `tall_grass.png` and `swamp_reeds.png` are two blocks of slots side by side (`TerrainArt.fold_tall`). Blender tools use `C.load_terrain` / `C.save_terrain` / `C.fold_slots`; one-off repack: `tools/split_sheets.gd`.
- Terrain art: `scripts/world/terrain_art.gd` maps world tiles to atlas coords in Yar's tileset (64×64 grid cells, base diamond in the bottom 32 px).
- Hero art: `scripts/hero/hero_sprites.gd` stacks Flare hero layer sheets (8 rows = directions W,NW,N,NE,E,SE,S,SW; 32 columns of 128×128 frames) into `SpriteFrames` named `<anim>_<dir>`. Appearance is set in `data/hero.json`.
- Third-party files live in `assets/third_party/<pack>/`, never edited in place.
- The game starts at the splash (scenes/splash.tscn), then the menu (scenes/menu.tscn); the Session autoload carries the chosen character into scenes/main.tscn. Character saves live in user://characters/. Any command-line option skips straight into the game; `--menu`, `--menu=create`, `--menu=characters` open the menus.
- Start-up caches: the world cache (`WorldCache`, `<save>.world`) also holds the home city's layout, relief and service walk fields. Its key hashes the data files not listed in `DATA_IGNORED` and the scripts in `WORLD_SCRIPTS`: a new script that shapes cached data must be added there, and a data file may only be ignored if it can't change what is cached. Composed voxel sprite sheets are kept in `user://looks/` (`HeroSprites.disk_cache`; bump `DISK_VERSION` when composing changes). Load timing: `tools/prof_load.gd`.
- Opening and arriving: before the loading screen lifts, and behind every far jump or death fade (`DeathFade`, `Hero.fade_gate` / `veiled`), `WorldMap.finish_view` draws all the screen can show. A start away from the home city loads its art during play (`CityArtLoader`; PropArt and BuildingKit are written by the main thread only). Loading a save takes up the saved plan and holds new decisions for a few seconds (`Hero.settle`).
- Teleport screen: far jumps (waystone, Teleport) go through `TeleportScreen` (`scripts/ui/teleport_screen.gd`); death keeps the black `DeathFade`. Art in `assets/ui/teleport/` (turning vortex: `shaders/teleport_vortex.gdshader`, whose oval must match the render). Re-make: `blender -b --python tools/blender/portal_forest.py -- <scene.png> 24` (about 10 min; needs ~8 GB RAM, it stops itself past its face limit), then `python tools/blender/portal_screen_ui.py <scene.png> assets/ui/teleport`.
- Work and rest: smelting and crafting go one piece at a time (`smelt_seconds` / `craft_seconds` in `data/recipes.json`, `Hero._make_step`); a mining swing yields one ore kind; at home with a bed the hero lies down, and at night sleeps to morning (`Hero.sleep_gate`). Death leaves everything on the corpse (gear in `Corpse.worn`, bag, gold); the hero comes back with 5 bandages. Scarce ore comes in piles of 1-2 (`rare_units_per_find`). Timid animals are hunted with a bow only. Miners in caves wear `miner_<outfit>` layers (townsfolk clothes with a mine animation, `Npc.miner_clothes`). A phone game left under 10 minutes reopens straight into play (`Session.take_resume`). Meadow grass sheet: after re-rendering run `python tools/shorten_tall_grass.py`.
- Developer launch options go after `--`: `--seed=12345` (fixed world), `--start-biome=grassland|forest|hills|swamp|deadwood|peaks`, `--tab=character` (open a HUD tab), `--start=mountain` (the nearest mountain face to mine), `--start=cemetery|fort|camp|hut|shrine|village` (start at that location, fully revealed), `--start=blacksmith|bank|healer|...` (start inside a town building, to see the cut-away interior), `--start=barn|stables|farmhouse` (start by a farm building), `--start=crypt|cave|mine|tomb` (start inside a dungeon), `--start=mine:N|cave:N` (start at level N of the nearest mine or cave: caves and mines have tunnels, no stairs), `--start=stairs` (half way up the nearest indoor stair flight), `--demo=boss` (start a boss event at once), `--demo=retreat` (one that has already timed out, showing the Return to the boss offer), `--demo=heights` (a height-level test patch just outside the city: a level-1 terrace with a ramp, a level-2 plateau up stairs, cliffs; the hero walks up and down it, or stands still with `--at=top|foot|terrace|ramp|stairs|behind`), `--female=1`, `--wear=steel_armor:iron_ore,plate_legs:copper_ore` (wear these pieces only), `--house=cottage|log_cabin|stone_house|villa|tower|keep` (start with that house next to you). Housing soak test: `Godot --headless --path . --script res://tools/sim_house.gd -- --hours=3 --seed=7`. Mining trace (where ore goes, town trips, repairs): `tools/sim_miner.gd -- --hours=1 --seed=7`. Time-away timing: `tools/sim_away.gd -- --hours=2 --seed=7 [--nomonsters]`. Mountain overview map: `tools/map_mountains.gd -- --seed=7`. Run a few tests only: `Godot --headless --path . --script res://tests/run_tests.gd -- --only=text`. Also `--start=shore`, `--zoom=0.4`. Saving: normal launches load and autosave `user://save.dat`; any developer option above plays a throwaway game that neither loads nor saves. `--new` starts over, `--nosave` skips saving, `--offline=3600` shows the "While you were away" summary for a fresh game, `--save-file=x.dat` and `--away=7200` test loading. When adding hero or world state, add it to `scripts/core/save_game.gd` (and bump `SaveGame.VERSION` if old saves can no longer load).
- Height levels 0-3 (roadmap 14.2): `WorldGenerator.relief_at/height_at/can_step` read a `HeightProvider` (none = flat world); rules and packing in `scripts/world/heights.gd`, tunables in `data/heights.json`. Anything that moves an actor between cells or treats cells as "next to each other" must use `can_step` / `relief_allows`, not just `is_walkable`. Walkers draw through `Walker.visual` (lifted by the ground's height); add their child nodes there, not to the walker itself.
- The hero's decisions live in `scripts/hero/brain.gd` (design §3.4); personality in `personality.gd` + `data/traits.json`. When a milestone adds a system that traits refer to, bump `Personality.CURRENT_MILESTONE` so those traits start to matter, and add a behaviour test.
- Settlement interiors in play (roadmap 14.4): `Interiors` (`gen.interiors`, `scripts/world/settlement/interiors.gd`) turns a streamed building's `InteriorLayout` into tile overrides, closed edges (room walls, stair sides, night locks) and stair lift; pathing honours them through `relief_allows` and `GridPathfinder`. Night locks keep out only the hero and monsters: townsfolk (`Walker.obeys_locks` false) pass them. Doors are `DoorNode`s, the inside is drawn by `InteriorView` while the hero is in.
- Settlement buildings are drawn from the modular kit by `BuildingKit` (`scripts/world/building_kit.gd`: building dict -> pieces; district -> material set and roof spans in `data/building_kit.json`), with the placeholder box only when a piece is missing. City walls use the fort sheet through `WallBlock`. Tests: `--only="building kit"`.
- Pathfinding at scale (14.5): `GridPathfinder` reads regions from `NavGrid` (per-chunk cache); anything that changes walkability must call `NavGrid.of(gen).invalidate(rect)` or emit `Interiors.changed`. Townsfolk ask `PathQueue` for paths and run on `TownsfolkSchedule` off screen; the hero stays synchronous. Profile: `tools/prof_nav.gd -- --seed=7 [--all --crowd=4] [--noview]`; any run: `--nocache`.
- Town services (14.6): gameplay asks for a service, never a building id: `hero.service_building("bank")` or `SettlementTown.find_service(gen, service, from)` (nearest by walking, open now; the village first, else the city). Services map to catalogue tags in `data/settlement/services.json`. `building_named` is only for town setup (staff, routines), the castle and dev options. Skip townsfolk away on an off-screen trip with `Hero.npc_here(n)`.
- City house plots (14.7): `CityPlots` (`scripts/economy/city_plots.gd`, prices in `data/city_plots.json`) reads the settlement's for-sale lots; `Housing.choose_site` / `site_ok` place a deed on a city plot (bought on arrival, `hero.city_plot`) or in the wilds. When the save format changes, bump `SaveGame.VERSION` and add a step to `SaveGame.migrate` (world-dependent parts check `migrated_from` in `restore_world` / `restore_hero`).
- City staff (14.9): `SettlementTown` staffs buildings from their catalogue roles on the interior layout's spots, tuned in `data/settlement/roles.json` (budget, shifts, live-in, the watch); `town.staff_at(b)` lists a building's staff; shift schedules are planned in `TownsfolkSchedule._plan_shift`.
- Riding in town (14.8): inside the city wall a mounted hero keeps to `SettlementTown.rideable` cells (`ride_path`) and ties the horse at `post_for(goal)` (`horse.where == "post"`); `Hero._horse_stop` decides tie / untie / Stables / fetch. Anything that moves a mounted hero inside the wall must go through `_travel` so the ride stays on main streets.
- World placement (14.10): `WorldSites` (`gen.sites`, `scripts/world/world_sites.gd`, tuned in `data/world_sites.json`) plans the extra cities and village kinds. Extra cities are POIs of type `city` (laid out on first use); use `Pois.is_settlement(p)` for "village or city". Overview picture: `tools/map_world_sites.gd -- --seed=7`.
- Town shapes (towns v2, `docs/plans/towns_v2.md`): `TownShapes` (`scripts/world/town_shapes.gd`, tuned in `data/world_sites.json` `towns.shapes`) picks trader, crossroads, tjunction, yjunction, lakefront or mining from the site near each slot (road junctions, a straight lake shore, a mountain foot); the plan carries `shape`, `fwd`, `side`, `dry_center`, `join`; `SettlementLayout.town_data` merges `data/settlements.json` `town_shapes` into the town tier. Town POIs are type `"town"`. Pictures: `tools/map_settlement.gd -- --tier=town --site=world --seed=9 --pick=<shape> --area=5000`; list: `tools/list_towns.gd`. Tests: `--only=towns`.
- Open cities (layout version 5, plan and owner decisions in `docs/plans/open_cities.md`): ~70 buildings, one per trade, one hero plot, curved streets with kerbed planted islands (`island_shape.gd`, `island_curve.gd`, `island_kerb.gd`). Layout version 4 must stay unchanged for old saves.
- Roofs of city buildings (layout 5): `RoofPlan` (`scripts/world/roof_plan.gd`, config `roofs` in `data/building_kit.json`) plans ONE dominant ridge (owner rule: no second parallel ridge of any length) on the sheets `roofs_{steep,shallow}{,_thatch,_shingle}` (`tools/blender/kit3_roofset.py`). After changing the planner rebuild `data/roof_ok.json` with `tools/roof_ok_table.gd` (~35 min; a test fails when it is stale) and look for holes with `tools/roof_cover.gd -- --seed=7 --variants=3 --pokes`. Dev: `--start=fountain`, `--start=sidN --outside=corner`, `--cell=x,y`.
- Saves from before layout 5 are migrated by `SaveGame.VERSION` 4 (backup in `user://backups/before_v4/`).
- Things that walk (hero, NPCs, later monsters) extend `Walker` (`scripts/actors/walker.gd`) and are children of `WorldMap`. Share sprite sheets via `HeroSprites.build_cached()`; townsfolk only need `WALK_ONLY_COLUMNS`.
- The home city (a procedural `Settlement`, `scripts/world/settlement/`, tuned in `data/settlements.json`; its site sampled from the world by `SiteSampler`) overrides terrain inside its site; villages are settlements too. Until roadmap 14.6 the game reads them through `SettlementTown` (the old town API: `building_named(old id)` via the catalogue's aliases, `spawn_cell`, `plaza`, `gates`, `exits`, ...); townsfolk are in `data/settlement/townsfolk.json`. Building, prop, wall and NPC nodes of the city stream in per chunk (`SettlementStreamer`). Buildings are placeholder boxes (`Building` with "placeholder"), walls `WallBlock`s, until the new kit (14.11). City layout picture: `tools/map_settlement.gd -- --seed=7 --site=world`.
- To render screenshots at full 720×1280, temporarily create `override.cfg` setting `window/size/window_width_override=0` and `window_height_override=0`, run with `--resolution 720x1280 --write-movie <dir>\f.png --fixed-fps 30 --quit-after 200`, then delete `override.cfg`.
- Every third-party asset must have a license that allows public release (prefer CC0) and be listed in `CREDITS.md`.

## Android builds

- `powershell -ExecutionPolicy Bypass -File tools\build_android.ps1` builds `build\IdleRealm.apk` (debug-signed, for testing). The export preset is "Android" in `export_presets.cfg` (no Gradle build).
- Toolchain lives in `A:\Tools`: `jdk17`, `android-sdk` (build-tools 35.0.1, platform 35). Godot's editor settings point at both; Android export templates are installed for 4.7.2. Blender 5.3 is at `A:\Tools\blender\blender.exe`.
- Android needs ETC2/ASTC texture import (on in project.godot). Keep `tests/`, `tools/`, `docs/` and the old Flare hero sheets (`assets/third_party/flare_hero/`, replaced by our renders) out of the export.

## Art pipeline (Blender)

- Blender 5.3 at `A:\Tools\blender\blender.exe`. All art is original and procedural. No fixed reference style (not limited to Ultima Online): each art task's look comes from reference images the owner supplies when it is planned (ask for them; see the `create_art_assets` skill). Fixed technical frame: pre-rendered isometric, light from the upper left.
- `blender -b --python tools/blender/render_terrain.py -- A:/IdleRealm/assets/rendered/terrain.png <work dir> [name filter]` renders the terrain sheet (~2 min on the GPU, supersampled 2x). Cells match `TerrainArt`; trees use the roomier slots in `TerrainArt.RENDERED_TREES`; streets/roads in row 8, columns 10-15.
- `render_items.py -- A:/IdleRealm/assets/rendered/items [name]` renders item icons (`ItemIcons`), `render_materials.py -- A:/IdleRealm/assets/rendered/materials` renders building wall/roof textures.
- Shared camera, lights and material helpers are in `tools/blender/common.py`. After re-rendering, run Godot `--import` (check.ps1 does) so the game picks up the new PNGs.
- `render_characters.py -- A:/IdleRealm/assets/rendered/characters <work dir> [job ...] [--rows=6,3]` renders old-style 8 x 32 character sheets (128 px frames, feet at (64, 98)). The bodies (`clothes leather_armor steel_armor`), heads (`male_head1-3`), weapons (`dagger mace pickaxe fishing_rod ...`) and monsters (`skeleton bog_ghoul goblin_shaman`) are now voxel layers in `assets/rendered/layers/` (their old `characters/` sheets were deleted so no PNG goes over 4096 px; do not re-render them there). Only `goblin`, `deadwood_revenant` and `stone_warden` still have a `characters/<name>.json` (scale). `HeroSprites.has_layer` picks `layers/` first. `--rows=` renders only some directions.
- The hero (male/female) is the 146-voxel model in `tools/blender/hero_base/` (`build.py` bodies, `outfits.py` a simple stand-in outfit per armour look, `models.py` hair, `rig.py` cuts it onto the joint rig), rendered to `assets/rendered/layers/hero_{m,f}_{base,clothes,leather_armor,steel_armor}` and `hero_{m,f}_hair_*` (always set `KIT_ART_SCALE=1`): `KIT_ART_SCALE=1 blender -b --python tools/blender/render_layers.py -- A:/IdleRealm/assets/rendered/layers <work dir> hero_m_base ...` (~15 min per layer). The bodies are bald, hair is its own layer (`Hero.HAIR_LAYERS`). The old `clothes` / `male_head1` / `npc_*` sheets are only a fallback.
- Hero clothing (per piece, `create_clothes_art` skill): garments in `tools/blender/hero_base/pieces.py` and `pieces_armor.py`, layers `hero_{m,f}_<piece>`; items in `data/gear.json` (`look`, `covers`), stacking in `scripts/hero/hero_look.gd`, tints per slot by marker alpha. Overview of outfits as drawn in game: `Godot --path . --resolution 1620x920 --script res://tools/outfit_gallery.gd`. Black frames in a sheet: `render_layers.py ... --fix <layer>`.
- People (townsfolk, hair, skin): whole outfits per sex in `tools/blender/hero_base/npc.py` (bald), hair styles in `hairs.py`; layers `townsfolk_<outfit>_{m,f}`, `townsfolk_head_<hat>`, shared hair `hero_{m,f}_hair_<style>[_hat]`. Colour zones are alpha markers: 254 main dye, 253 second dye, 252 leather, 248 skin, 247 hair (the hero base and hair too). Who wears what, and all colours and styles (also offered at character creation), are in `data/looks.json`, read by `PeopleLook` (`scripts/actors/people_look.gd`); hair and headgear are child sprites of the body. Re-mark existing sheets: `render_layers.py ... --remark <layer>`; after any new or re-marked sheet run `tools/blender/seal_markers.py -- <layers dir> <layer ...>` (else colour fringes on the outline). Overview: `Godot --path . --resolution 1760x1180 --script res://tools/people_gallery.gd`. Dev: `--look=braid:c9a35c:6f4128` (hair style, hair, skin).
- Character sheets import as lossy WebP (their `.import` files) to keep the APK small.
- Building kit (roadmap 14.11): `tools/blender/kit_render_all.sh` renders the modular kit sheets to `assets/rendered/buildings/` (`<sheet>.png` + `<sheet>.json` index, about 20 min on the GPU); the spec is `docs/art/building_kit.md`. After an import adds a new sheet, run `python tools/blender/kit_imports.py` (Blender's Python) to set its `.import` to lossy WebP.
- Texture size limit: no exported texture over **4096 px** on a side (phone GPUs; `scripts/core/texture_sizes.gd`, listing: `Godot --headless --script res://tools/texture_sizes.gd`, test "tile sheets"). Wave-2 leftovers are on `TextureSizes.ALLOW_8192` (8192 at most). `assets/rendered/grass.png` is folded 32 cells to a row in index order: always address it through `TerrainArt.grass_cell(index)`; the sway shader tests the linear index (`still_from`). Composers read/write it through `common.load_grass` / `save_grass` (strip in memory, folded on disk). Every `GroundBlend` kind number must be unique (test).
- Ground blending: `GroundBlend` (in-game, no art needed) draws ragged soft fringes where grass, dirt, roads, cobbles and water meet, from each kind's first atlas tile.
- Coasts: `GroundBlend.shore` draws one smooth line through water, land and banks (a blend of the nine cells round each pixel); grass over a bank is `TURF`, the same way. Banks are sand in open country (`TerrainArt.SAND_BIOMES`), pebbles elsewhere. Tiles: `render_ground.py ... --only=shore_sand,shore_pebble,fallen_log`, then `terrain_compose.py`.
- **Never change a TileSet while playing** (adding a source or tile makes every layer rebuild: a stutter). Fringes go into pages made beforehand (`GroundBlend.tile_for` / `flush`, drawn on worker threads when `threaded`).
- Frame times: `Godot --path . --resolution 720x1280 --script res://tools/prof_frames.gd -- --seed=7 --secs=40`. Work that takes over ~5 ms goes on a worker thread or a little a frame: `Roads.prelink_step`, `Pois.village_ready`, the streamer's `_lay_out`, `Hud.refresh_step` (only the open tab, one part a frame). New worker jobs must be joined in `main.gd` `_exit_tree`, or closing the game can crash.

## Usage limits and agent hand-offs

- For all multi-agent work: when the 5-hour usage window is close to its limit, pause every agent at a safe point rather than letting it be cut off mid-edit. A safe point means:
  - files parse;
  - no Godot, check.ps1 or Blender run is left going;
  - nothing is committed or reverted.
- Each agent writes a short hand-off note before it stops. Notes go in the session scratchpad as `handoff_<area>.md`, or in `docs/plans/` if they must outlive the session. A note covers:
  - what is done;
  - which files are modified and their state;
  - what is left;
  - the exact next command or step;
  - any decisions or numbers it would otherwise have to re-derive.
- When the window resets, resume the same agents with SendMessage, pointing them at their note, rather than starting new ones.
- To keep the resumed work cheap:
  - the agent starts from the note and `git diff` of its own files, not a fresh read of the codebase;
  - it re-runs only the narrow `--only=` tests it needs;
  - long runs (check.ps1 about 7 min, Blender renders) go in the background, logging to a file, and are only grepped.
- If an agent is cut off by the limit before it can write a note, the coordinator resumes it with a message saying where it stopped (from its last report or the working tree).
