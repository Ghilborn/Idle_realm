# Idle Realm — Roadmap

Each milestone should end with something you can play-test. Tick items off as they're done, and update this file when plans change. Design details are in `design.md`.

The world in real 3D (branch `world3d`, since 2026-12-23) has a roadmap of its own: `docs/plans/world_rebuild/START.md` and `BOARD.md` there. The rework of the spells (2026-12-30) is task S5-22 of it.

## Milestone 1 — World and wandering hero ✅ done (2026-11-14)

- [x] Godot project set up for portrait mobile (720×1280, Mobile renderer, touch emulation).
- [x] Procedural world from a seed, generated in 16×16-tile chunks that load and unload around the hero.
- [x] Hero who wanders on their own with pathfinding; camera framed in the top 60% of the screen.
- [x] Placeholder HUD; tests plus a one-command check script (`tools/check.ps1`).

## Milestone 2 — Art, biomes and exploring ✅ done (2026-11-14), except shore tiles

- [x] Art packs: Flare hero + Yar outside tileset (CC-BY 3.0).
- [x] Soft transitions between grass, dirt, roads, cobbles and water (GroundBlend).
- [x] Four common biomes (grassland, forest, hills, swamp).
- [x] Fog of war (only explored land is drawn, with a darkened edge) and an Explore behaviour that heads into unrevealed areas.

## Milestone 2b — Starting town, danger and directions ✅ done (2026-11-14)

- [x] Distance rings removed. Danger (1–5) now comes from the biome.
- [x] Two rare biomes anywhere in the world: Deadwood (danger 4) and Stone Peaks (danger 5).
- [x] Procedural starting town at the origin: plaza spawn, streets, Bank, General Store, Provisioner, Blacksmith, Carpenter, Tailor, Healer, Warriors'/Mages'/Rangers' guilds, 5–10 houses. Buildings drawn in code.
- [x] Town NPCs (shopkeepers, guildmasters, guards, residents) with names, strolling around.
- [x] Exploring is random unless the North/East/South/West sliders on the Priorities tab say otherwise.

## Milestone 3 — Priority sliders, AI brain and personality ✅ done (2026-11-14)

- Priorities tab gains Explore, Gather (Mining, Lumberjacking), Combat and Build sliders (alongside direction). Combat and Build shown as "coming later".
- Utility AI (design §3.4): must-do rules, scored activities with targets, stickiness, softmax choice. "Why" line in the HUD.
- Hero memory of seen resources and places; hop-based long-distance travel; unreachable-target blacklist.
- Personality: 6 random traits from the 60 in `data/traits.json`, with intensities and conflicts; Character tab listing them.
- Working activities: Explore, Rest, Visit town, placeholder Mining and Lumberjacking (no items until milestone 4).
- Tests showing sliders and traits change behaviour (e.g. Curious explores more than Homebody).

## Milestone 3b — Adventure log and story acts (Progress Quest) ✅ done (2026-11-14)

- Adventure log tab: a narrated, timestamped feed of the hero's life with dry-witted flavour text, picked from data-driven templates (trait-aware, e.g. a Lazy hero "takes a well-earned nap").
- Story acts: Prologue → Act I → … unlocked by life milestones (tiles explored, first ore, first visit to a rare biome…), shown as a long progress bar with a small reward per act.

## Milestone 4 — Gathering, skills and rare procs ✅ done (2026-11-14)

- Mineable rock only in mountains (Hills, Stone Peaks) and random quarries; trees everywhere. Nodes run out and regrow (10 min).
- Same ore odds at every mineable spot; rare woods likelier in dangerous forests.
- Use-based skills in percent (max 100%), on a two-week active-use schedule; UO-style on-screen gain messages. Skills tab listing the full skill roster (design §5.1).
- Rare resource procs gated by skill thresholds (data-driven tables).
- Bag limited by weight; full bag -> bank trip. Bag tab with bank contents.

## Milestone 5 — Combat and death ✅ built (2026-11-14), needs play-testing and docs

- Monsters by biome, scaled by the biome's danger level; automatic combat; loot tables.
- Swordsmanship, Defense, Healing (bandages).
- Death: corpse with all items, ghost respawn at the town healer or a shrine, automatic corpse run, decay timer.

## Milestone 6 — Points of interest ✅ done (2026-11-14)

- [x] Seeded, randomly scattered locations (one per 96x96 region, 55% chance), chosen by biome: cemeteries, forts, camps, huts, shrines, villages. Each rolls its own size and lays itself out procedurally; generated names.
- [x] Garrisons scale with size (skeletons, fort soldiers, brigands + a captain at big camps); huts, shrines and villages are safe and have residents. Discovered when seen; Sightseers etc. visit; shrines bless and are respawn points; Gossips hear rumours. Map display still to do (Map tab).
- [x] Code-drawn props: graves, fences, tents, campfires, altars, standing stones, palisades, crates.

## Milestone 7 — Dungeons and instanced locations ✅ done (2026-11-14)

- [x] One-time bosses (2026-11-14): dungeon bosses and camp captains never respawn. When the hero is ready for one, the game pauses and notifies the player; the battle starts when they open the game to watch, or after 12 real hours the hero retreats and tries again later. (Android phone notification to add in milestone 12.)

- [x] Entrances: a crypt under every cemetery, plus cave, mine and tomb locations. Mine and cave walls are mineable.
- [x] 1-3 procedurally generated levels per dungeon (rooms + corridors + loops), stairs between levels, boss and boss chest on the last level, 1-3 chests per level (locked ones need Lockpicking). Levels live in their own far-off part of the grid ("dungeon space"); the hero routes through entrances and stairs automatically. Darkened view underground.
- Dungeon types with their own tilesets and monster families; danger set by the dungeon and its depth.
- [ ] Proper dungeon art (currently dirt floors and stone-block walls from the outdoor tileset).

## Milestone 8 — Manual control

- Take Control button, virtual joystick, tap-to-move/attack/gather, hand control back to the AI.

## Milestone 9 — Town services, economy and crafting ✅ done (2026-11-14)

- [x] Town runs: the hero visits the Blacksmith, Carpenter, Tailor, General Store, Provisioner, Healer and Bank in turn, selling to whoever pays best, buying gear upgrades and bandages, healing, and banking the rest (personality changes prices and how much is sold, banked or spent). Begging when broke.
- [ ] Guild membership and services; NPC quests (Progress Quest style).
- [x] Gear made of materials (Copper..Voidstone, Pine..Heartwood, cloth, leather) that set its strength and value, shown on the hero's sprite. Blacksmithing, Carpentry, Tailoring recipes at the town workshops; Craft slider; Appraisal and Begging skills.

## Milestone 10 — Housing deeds ✅

- [x] Deeds in **size categories** (Small, Medium, Large, Grand, Castle). Each category can hold any number of deeds (data/housing.json); today: Cottage or Log Cabin, Stone House, Villa, Tower, Keep. Each hero settles on a favourite per category (Artisan, Thrifty and Hoarder tastes, otherwise a seeded preference).
- [x] Deeds are **bought from the Carpenter**, unless the hero's **Carpentry** (wooden houses) or **Masonry** (stone and plaster) has reached the deed's level; then they can build it themselves from logs and ore. New Masonry skill rises while mining with the Build slider on, and while building.
- [x] Plot finding: open flat land outside towns, locations and quarries, with a clear margin (a few trees get cleared). Personality chooses where: Homebodies near town, Loners and Wanderers far out, Thrill-seekers don't mind danger.
- [x] The house is built into the world (blocks movement, drawn like town buildings, its own sign) and is a safe zone and a respawn point. Storage for what the hero keeps; faster resting at home.
- [x] Furniture: bed (rest), storage chests (space), trophy rack. **Crafting stations** must be built or bought before crafting at home (Forge and Anvil from the Blacksmith; Carpentry Bench and Loom from the Carpenter), and each deed has a limited number of station slots.
- [x] Upgrading: a bigger deed replaces the house; storage and furniture carry over.
- [x] Land (owner 2026-12-20): houses only on a fenced plot of land bought outside the city (wood fence, a gate at the door), starting with a Log Cabin; more land bought a strip at a time (Home tab button, or when a bigger house needs it), the fence moved out; no player houses in the city; saves v16 move city houses out onto free land. Next: gardens and fields on the land (farming).
- [x] Build slider on; Home tab (house, perks, furniture, storage, progress toward the next deed). `--house=villa` developer option; `tools/sim_house.gd` soak test.

## Milestone 11 — Saving and offline progress ✅

- [x] Autosave every minute and whenever the game is closed, paused or loses focus (`user://save.dat`, written safely via a temp file). Loading restores the seed, explored map, house and cleared land, dungeon chests and beaten bosses, depleted rocks and trees, and the whole hero: personality, skills, bag, bank, gold, gear, sliders, stats, story act, adventure log, memory of places and resource spots, house storage and furniture, and any corpse.
- [x] Offline progress at half speed with no cap, simulated in ticks: each tick the hero does an activity chosen by the sliders and personality. Gathering rolls real swings (rare finds and skill gains follow the normal rules), exploring reveals real map on a wandering walk, and fights come from the combat maths against monsters the hero can beat (no deaths offline). Town runs (selling, banking, crafting, deeds, furniture) happen when the bag fills and every two hours; a waiting deed gets placed.
- [x] "While you were away…" panel: time away, skill gains, gathered goods, rare finds, kills, tiles explored, items crafted, gold, and a new house if one was built. Coming back to a paused app (Android) catches up the same way.
- [x] Boss battles across restarts: reopening the game within the 12 hours counts as coming to watch (the hero goes straight back to the boss); after 12 hours it counts as a retreat, and the rest of the time is normal offline progress.
- [x] After any retreat, coming back shows a "Return to the boss" button: the hero walks back at normal speed and the battle starts as soon as they arrive (no second wait). "Not now" leaves it; the hero still retries on their own later. `--demo=retreat` shows it.
- [x] Developer options: `--offline=`, `--new`, `--nosave`, `--save-file=`, `--away=`. The boot check now loads its own save and catches up two pretend hours.

## Milestone 12 — Android (in progress)

- [x] Toolchain in `A:\Tools`: JDK 17 (Temurin 17.0.21), Android SDK command-line tools with platform-tools, build-tools 35.0.1 and Android 35; Godot 4.7.2 export templates; debug keystore. (Blender 5.3 also installed at `A:\Tools\blender` for future art work.)
- [x] Phone-ready project: HUD fits the display safe area (notches, system bars), app icon, ETC2/ASTC textures, saves on the back button, portrait only, Android 7.0+ (arm64).
- [x] Android export preset and `tools/build_android.ps1` → `build/IdleRealm.apk` (debug, ~31 MB) and `build/IdleRealm-test.apk` (release mode, test-key signed, ~29 MB; the one to install).
- [ ] Test on a real phone: performance, battery, text size, touch targets, save on pause/resume, offline catch-up.
- [ ] Boss-ready phone notifications (needs a local-notification plugin).
- [ ] Release signing key and a Play Store build (AAB) when it's time to share publicly.

## Later

- Day/night cycle ("M13"; turns on the Early Riser and Night Owl traits).
- Balancing simulator ("simulate N hours"), more skills and biomes, pets/hirelings, sound and music, heroine sprites for female NPCs, Google Play release.
- **Magery and travel** (idea): a Magery skill with Recall and Gate Travel. Runestones (blank runes bought from a mage shop, "marked" at a spot) let the hero recall home, to town, or to marked dungeon entrances and quarries; Gate opens a two-way portal. The world already supports teleporting the hero and routing through portals, so this slots in as new brain options ("recall home to unload", "recall to the marked mine") weighed against walking time.
- **Sailing boats** (owner, 2026-12-08): the harbour cogs and rowboats (docs/plans/docks.md, moored and bobbing now) sail in and out, or a ferry carries the hero between harbours.
- **Skill cap decision (open):** every skill to 100%, or a total cap (e.g. 700%) with skills drifting down to make room, UO style. To decide later.

## Milestone 12b — Play-test round 1 (from the first phone build)

- [x] White bottom-left work lines while gathering ("Chopped 1 Logs.", "You fail to chop any useful wood.").
- [x] The home town always sits on dry land; after time away the hero is found at home or in town, not frozen in place.
- [x] Offline fights are rarer (finding a fair fight takes time) and the summary lists kills by monster type, their loot and any treasure.
- [x] Named magic items (data/magic.json): fixed names with bonus rolls; placeholders Miner's Gloves, Woodsman's Axe, Vanquishing Longsword (+5% to their skill). Never sold or worn without the player's say-so (Bag tab: Equip / Sell / Take off). New gear slots: hands, head, feet, back, waist, ring, neck, wrist.
- [x] Strength, Dexterity, Intelligence (data/stats.json): 80 at creation, raised by use, 100 each / 225 total. Health, carrying, damage, stamina, attack speed, mana.
- [x] Gathering tools: no hatchet, no chopping; no pickaxe, no mining. Heroes without one fight (or beg) for the gold and buy it.
- [x] New hero: 146-voxel male and female bases (bald, hair as its own layer, underwear when unarmoured) with simple stand-in outfits for cloth, leather and plate; the create screen shows the chosen build. Next: real per-item equipment layers.
- [x] Skunk Season Games splash, main menu, character list (one save and world per character), character creation with classes (Explorer, Fighter, Mage, Lumberjack, Miner, Carpenter, Blacksmith, Tailor) or Custom (3 skills, 50%), stats and personality preview.
- [x] Status bars: health, stamina, mana, weight.
- [x] Sprites for the axe and mace.
- [ ] More named magic items; magic for Mages.

## Milestone 13a — World and art pass (overnight)

- [x] Towns laid out like medieval market towns: main roads meet at a market square (well, stalls), lanes branch off, buildings front the streets with gardens behind, fields outside; civic buildings by the square, smithy and carpenter out on a main road. Villages use the same generator, smaller.
- [x] Roads and paths across the world: main roads between the home town and villages, paths to dungeons, forts, shrines, cemeteries and huts; routed around lakes and hills (A* on the natural land), deterministic.
- [x] Map tab: diamond map of everything explored (biomes, water, woods, roads, buildings) with markers for the town, home, discovered places and the hero; pan and zoom.
- [x] Circle of transparency (setting on the Hero tab).
- [x] Pre-rendered art from Blender (`tools/blender/`), classic isometric style with a darker edge: terrain sheet (seamless grass/dirt/wet grass/water, cobbled streets, country roads, oaks, pines, dead trees, boulders, crags, cliff blocks, waterfalls, bushes, ferns, logs), item icons, building wall and roof materials.
- [x] Bag tab: paperdoll with ten equipment slots, backpack and bank as picture grids, item details with Equip / Sell / Take off.
- [ ] Next art steps: buildings fully pre-rendered; dungeon tiles; more monster kinds.

## Milestone 13b — Art detail and characters (from the morning review)

- [x] More detail: supersampled terrain, tufted grass with flowers, leaf-cluster canopies and furrowed bark, star-tipped pine tiers; uneven, pitted stone and layered thatch on buildings.
- [x] Ground kinds blend into each other with ragged soft edges (roads no longer look blocky).
- [x] No darkness around the hero: everything nearby is drawn; exploration fills the Map tab and a new minimap.
- [x] Characters and monsters rendered in Blender (8 directions, all animations): three outfits, three heads, nine weapons including the axe and mace; goblins, shamans, skeletons, ghouls, revenants and stone wardens have their own bodies.
- [ ] Try it all on the phone.

## Milestone 13c — Play-test round 2

- [x] 30% slower walking and animation; half as many gathering swings, each finding twice as much.
- [x] No chopping or fishing inside towns and villages (owner 2026-12-08: rock may be mined anywhere, city land included); mined-out rocks vanish until they regrow.
- [x] Smelting (UO style): ore becomes ingots at a forge using Mining; Blacksmithing uses ingots; spare ingots sold when gold is short.
- [x] Tool wear: pickaxes and hatchets break after 150 swings; the Blacksmith repairs worn ones.
- [x] The hero holds a pickaxe while mining and a hatchet while chopping.
- [x] Detailed trade log and "While you were away" summary (what was forged and what became of it, banked goods, skills and where they were trained).
- [x] Time away no longer ends in town; the hero carries on where they were.
- [x] HUD: labelled Health / Stamina / Mana; skill percentages and total; Bag details panel under the paperdoll, also for banked items.
- [x] Buildings: 2.8x taller storeys, bigger footprints, walkable interiors with shopkeepers inside, cut away when the hero walks in; gable, hipped, jettied, flat (battlements) and spire roofs, towers, chimneys, awnings.
- [ ] Garden crops and fences behind a building can draw over its back wall when it is cut away.
- [x] Furniture inside every shop and house (placeholders drawn in code).

## Milestone 13d — A proper town

- [x] Furnished interiors: forge, anvil and tool rack at the smithy; counters and strongboxes at the bank; shelves, crates and sacks in the shops; workbench and lumber at the carpenter's; loom and cloth at the tailor's; beds and a cauldron at the healer's; weapon racks, dummies, bookshelves and targets in the guilds; beds, tables and hearths in houses.
- [x] L- and U-shaped houses (wings on one or both sides).
- [x] A stone town wall with towers and gatehouses where the main roads leave.
- [x] Farmland outside the walls: fenced pastures with cattle or sheep, farmhouses and barns, chickens, stables with horses by a gate, fields of crops, farmers.
- [x] Half as many monsters in the wilds.
- [ ] Real art for furniture, walls, gates and animals (all placeholders).

## Milestone 14 — Procedural cities and villages (started 2026-11-18)

Design: §6.1a. Each step passes `tools/check.ps1` and is committed on its own.

- [x] Research (medieval morphology, RPG city design, procedural techniques) and owner interview.
- [x] 14.0 Layout generator + 2D mock-ups (`SettlementLayout`, `tools/map_settlement.gd`); owner review rounds.
- [x] 14.1 Settlement service and building-type catalogue (`data/settlement/building_types.json`: rooms, furniture, roles, services, old-id aliases; `Settlement`: cell_info, building_for_alias, service_nearest, spawn_cell).
- [x] 14.2 Height levels 0–3: per-cell height, cliff/ramp/stairs edges, `can_step`, pathfinder, raised drawing and Y-sort (`Heights`, `HeightProvider`/`HeightPatch`, `HeightArt`, `data/heights.json`, `--demo=heights`; mock-ups in `docs/mockups/heights/`).
- [x] 14.3 City replaces the old town: sites sampled from the world (`SiteSampler`: water, rock, hills from the height noise), terrain and heights from the layout (`SettlementRelief`: ramps on the lower side of street level changes), the old town API kept by `SettlementTown` (aliases, simple one-room interiors, old furniture rules, townsfolk in `data/settlement/townsfolk.json`), buildings/props/walls/NPCs streamed per chunk (`SettlementStreamer`), placeholder boxes for buildings and walls, raised tops drawn as Y-sorted `HeightArt` nodes (fixes the terrace drawing order); `town.gd` deleted. Screenshots: `docs/mockups/city_ingame/`.
- [x] 14.3b Density pass (2026-11-19):
  - Minimum footprints per type; buildings grow to fill blocks; leftover ground is mud.
  - Main streets take straight runs along the grid, choosing the L/Z shape with the most frontage (`street_snap`); wards and side streets follow a `ward_grid`.
  - Land value (`land_value`): main-street frontage is 97–100% built, and mud rises with distance.
  - Porches (walkable `porch` cells) fill stepped wedges in front of doors.
  - 45° buildings were tried and dropped: fronts on screen-vertical diagonals are edge-on (see docs/plans/settlement_8dir.md, docs/mockups/art/kit_diagonal.png).
  - Known gaps:
    - Fixed: InteriorLayout's "bedroom without bed" on small footprints (stair holes counted as floor; layouts now retry with derived seeds, manors back to 8×7) and corner doors into enclosed pockets (doors only on reachable fronts).
    - Mountain cities: some side-street doors at height 2 can't be reached (relief / `_connect_terraces` gap; excluded from the tests).
    - Optional rooms are dropped on tight lots; sign boards and shaded roof faces may read too dark (judge in game).
- [x] 14.4 Interiors: lazy multi-room interior generator, furniture rules, stateful doors (night locks), per-room cut-away, physical stairs to upper floors.
  - In game (docs/plans/14_4_ingame.md): `Interiors` turns a streamed building's layout into walk data (furniture, room walls, stair flight, night locks); `DoorNode`s open for walkers and lock shops and homes at night (to the hero and monsters only: townsfolk have keys); `InteriorView` draws furniture, room walls and stairs with a per-room cut-away; the flight's top step leads to the upper floor. Left: SettlementTown to furnish from the layout (seats, NPC spots) instead of its old lists; the upper floor is still the old plain room; village townsfolk spots aren't protected from furniture.
- [x] 14.5 Pathfinding at scale: cached per-chunk nav grids, budgeted path queue, off-screen NPCs on schedules.
  - `NavGrid` caches per-chunk cost/relief/wall data (paths identical; dropped on `Interiors.changed`, structure changes, provider swap); `PathQueue` serves townsfolk paths within a per-frame budget (`data/nav.json`); off-screen townsfolk follow `TownsfolkSchedule` without pathing and stream in where their day took them. Plan: docs/plans/14_5_nav.md. `tools/prof_nav.gd`: city path time 16.6 → 1.7 ms per second, p95 58 → 10 ms.
  - Left: warm the city's lazy caches at load (first chunk costs 0.9–6 s); resumable searches for big regions.
- [x] 14.6 Move building-id consumers (economy, brain, crafting, housing, quests, offline progress, HUD, `--start`) to `service_nearest`; flip-flop and sim checks.
  - `SettlementTown.service_nearest(service, from, {interiors, reachable})` and `find_service(gen, …)` (village first, else the city); service ids in `data/settlement/services.json`; nearest by walk field, locked doors skipped. Plan: docs/plans/14_6_services.md.
  - Left: only the main building of each role is staffed; town-run stops keep a fixed order; a Stables fetch repeat seen once in the flip-flop sweep (seed 1 archer), unconfirmed as new.
- [x] 14.7 Save migration (VERSION 2, keep progress, city spawn, fresh plot offer); city house plots for sale.
  - `SaveGame.migrate` 1→2 drops old-town plot choices, the stable and structures inside the city; the hero wakes at the spawn; an old house that no longer fits is refunded (storage to the bank, furniture paid back, deed back in the bag). `CityPlots` prices the layout's for-sale lots from `data/city_plots.json` (land value); the brain buys one on arrival and builds there; Loners keep to the wilds. Plan: docs/plans/14_7_saves.md.
  - Left: crafted-deed and poor heroes fall back to the wilds; the house door is always on +y; raised-plot houses not looked at in game; `--house=` still places in the wilds.
- [x] 14.8 Street classes, main-street riding, hitching posts, horse brain changes.
  - Ridden only on main streets, plazas, gates and bridges inside the wall (`SettlementTown.rideable` / `ride_path`); bound elsewhere in town the hero ties the horse at the post with the shortest walk (`post_for`), walks, and unties it on leaving the city's land; the Stables only for a long stay or a night in town (`data/horses.json` "hitching"). Tied townsfolk horses at 30% of posts. Plan: docs/plans/14_8_streets.md. Also fixed: HorseMount legs drawn outside `_draw`; `should_switch` no longer lets a candidate override a standing must-do rule.
  - Left: villages and extra cities (horse led on foot); Stables trips not routed via a post; a few trades far from any main street; moving townsfolk riders.
- [x] 14.9 NPC roles and schedules per building (castle court, guards, slums staff).
  - Staff for every workplace from the catalogue roles on the layout's spots, day/night/all-day shifts, live-in or a house nearby, the tavern in the evening; the watch at gates, walls and market; castle court; slum night shift (`data/settlement/roles.json`, plan docs/plans/14_9_roles.md). Seed 7: 208 townsfolk; path time 1.6 ms per second with all simulated.
  - Left: upper-floor work spots; villages; gameplay for the brothel, pits, jail and court.
- [x] 14.10 World placement: rare cities, common villages, sites sampled from terrain (docks, mine).
  - `WorldSites` (`data/world_sites.json`): 1280-tile regions, 35% get a city, sites scored from land, water and rock, ≥850 apart, none within 1400 of home (home city unchanged). Extra villages in empty regions; village kinds fishing, mining, farming or crossroads from the land, with their own buildings. Lazy per region, startup unchanged. Extra cities are `city` POIs streamed by their own `SettlementStreamer` via `PoiManager`; `find_service` uses the nearest city. Plan: docs/plans/14_10_placement.md; picture: docs/mockups/world_sites.png.
  - Left: lay extra cities out off the main thread (about 3 s hitch); city kinds shaping districts; highways; scouting (`orders.gd`) counts only villages as towns.
- [x] 14.12 Open cities (2026-11-25): ~70 buildings, one per trade, stores round the market, curved streets and planted kerbed islands, animated fountain, single-ridge planned roofs, continuous city walls, one upgradable hero plot, saves v4. Decisions: docs/plans/open_cities.md.
  - Left: Z / plus / offset-wing floor plans, per-wing heights, corner turret and octagon bay, water gate art, old roofs on villages and farmland.
- [ ] 14.11 Art: research medieval architecture, then a new modular kit through `create_art_assets` (spec → stills → owner approval → full renders).
  - Kit rendered (768 pieces). In game: settlement buildings and the city walls draw with the kit (`BuildingKit`, `data/building_kit.json`, plan docs/plans/14_11_ingame.md), the placeholder box as fallback. Left: jetties, porches, balconies, gate passage pieces, water gates, kit furniture in `InteriorView`; city walls are tall next to 1-storey houses.

## Hero clothing, piece by piece ✅ built (2026-11-24), needs play-testing

- [x] Traveller, Mage, Noble, leather and plate pieces for both sexes (50 layers), mix and match, tinted per piece by ore or leather.
- [x] Items, recipes, shops, loot and starting gear for every piece; old saves keep their armour value.
- [ ] Capes, item icons and more hats (waiting for reference images); weapons restyle (reference saved); leather types and colours.

## Townsfolk clothing, hair and skin ✅ built (2026-11-24), needs play-testing

- [x] 22 whole outfits (both sexes), headgear, 4 hair styles per sex; cloth, leather, hair and skin coloured at random, the same each visit (`data/looks.json`). Trades without an outfit of their own share the nearest.
- [x] Character creation offers hair style, hair colour and skin; saved with the hero.
