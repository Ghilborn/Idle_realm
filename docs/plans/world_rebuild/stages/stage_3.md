# Stage 3: a whole town from any seed

**Result:** every city, town and village the generator makes is built from our sets, on bigger lots, planned light first. Old saves move over. The critic has judged random towns. The new view becomes the default.

**This is the big one.** Two streams run side by side: the generator (S3-01 to S3-13, one agent after the other, because they share files) and the sets (S3-14 to S3-30, two agents, one baking at a time). Stand-ins and the final checks close the stage.

S3-24 and S3-27 were dropped together with their buildings (owner, 2026-12-23).

**The owner's choice (2026-12-25): a mix** (`GUIDE.md` 12). Finished sets: taverns, inns, villas, castle, guilds, temple (S3-14, S3-15, S3-17, S3-18, S3-28, S3-29). All other buildings come from the kit: their tasks no longer make sets but the way the generator furnishes them (S3-37 first, then S3-16, S3-19 to S3-23, S3-25, S3-26, S3-30, S3-36). New tasks: S3-36, S3-37.

**State, 1 January 2027.** All town buildings are approved finished sets by now, more than the mix planned (`GUIDE.md` 12), and have their final light (stage 6). Open: S3-33 to S3-35, at the very end.

**Every new building or room is checked in both styles**, smooth and at block size 0.0625 (`GUIDE.md` 8.1).

**Started before the test street (owner, 2026-12-27: "Keep working on those and then start with phase 3 while you wait for my approval on those"):** the tasks that waited only on S2-23 no longer do. The test street itself (S2-18 to S2-23) stays open and comes after the owner's answers. What needs his yes in this stage still waits for it.

**State, 30 December 2026.** Generator, streets, light, lamps, gates, square, yards and villages are done. The buildings (S3-14 to S3-30, S3-36) are made by the building agent on the owner's PC, one at a time (`BUILDINGS.md`); what it says there about a building is newer than the task below. Then come S3-33 to S3-35.

**No inns and no jewelers** (owner, 29 December): S3-15 and the jeweler of S3-25 are not made any more; taverns have the beds.

**The generator's files** are `settlement_layout.gd` and `data/settlements.json`. Only one agent may hold them at a time; the board enforces it.

**All changes to layouts are for layout version 9.** Worlds of version 8 and older must come out exactly as before: the check for that is part of every generator task.

**A new set carries `"since": 9` in its json** until the owner has said yes to it in the towns of today: without it every city of version 8 with the 3D view takes it at once (`SetCatalogue.place_in`).

---

### S3-01 Layout version 9 and its lots
needs: -
owns: `scripts/world/settlement/building_shape.gd`, `scripts/world/settlement/settlement_layout.gd`, `scripts/world/world_cache.gd`, `tests/test_w3_layout.gd`
size: M
gate: -

**Goal** A new layout version with bigger lots: from the set where a type has one, from a table for all others.

**Read first** `BuildingShape` (`CURRENT`, `layout_version`, `set_layout_version`). `SettlementLayout.min_footprint`, `fits_footprint`, `_place_sized`, `_make_shapes`. `WorldCache` (`WORLD_SCRIPTS`, `DATA_IGNORED`, `_hash_of_data`). `SETS.md` 4.

**Steps**
1. Leave `CURRENT` at 8 until S3-07. Tests and `--layout=9` (new developer option) switch with `BuildingShape.set_layout_version(9)`.
2. `min_footprint`: from version 9 on return `SetCatalogue.min_footprint(type)` plus the yard of `SETS.md` 4 (put that table into `data/settlements.json` under `yards_v9`). A type without a set takes its size from a new table `sizes_v9` in `data/settlements.json`: smallest and largest frontage and depth, from the sizes in `SETS.md` 2; the seed picks between them. Types without a row of their own: `SETS.md` 3. Versions up to 8 are untouched.
3. `_make_shapes` skips buildings with a set (the set has the shape) and works on for those from the kit, at the new sizes.
4. `WorldCache`: add `../world3d/set_catalogue` to `WORLD_SCRIPTS` (check how the path is built there), and hash the files of `data/world3d/sets/` too; no other file of `data/world3d/` may be hashed, or every light change would throw the caches away.
5. Tests: `world3d: old layouts stay the same` (hash of all building rects for seeds 7 and 9, version 8, equals the number written into the test before your change), `world3d: lots are big enough` (version 9: every lot at least the set or the table's smallest size, plus yard).

**Checks**
- `check.ps1 -Only "world3d,settlement"` passes.
- `tools/map_settlement.gd` pictures for seed 7, versions 8 and 9.

---

### S3-02 Which building stands where
needs: S3-01
owns: `scripts/world/settlement/settlement_layout.gd`, `data/settlements.json`, `data/world_sites.json`, `scripts/world3d/set_catalogue.gd`, `data/world3d/placement.json`, `tests/test_w3_layout.gd`
size: L
gate: -

**Goal** Every building of version 9 carries a side and a dressing, and either a set with a skin or a kit style.

**Read first** Task S2-07. `SETS.md` 1 (skins by district) and 3. How `Settlement` turns layout buildings into dictionaries (`building_dict` of S2-07 must match).

**Steps**
1. When a building's type and lot are fixed and `SetCatalogue.has(type)`: choose among `SetCatalogue.ids_for(type)` the sets that fit; leave out sets whose `biomes` do not fit; prefer one not used within 40 cells; by seed. Write `set`, `side`, `skin`, `dress`, and the building's rect = the set's size on that side, placed on the lot with the yard of its district (front line on the street, `porch_back` as today). All other types keep the kit's own choice of style and shape, at the size of S3-01.
2. **Dropped types** (`SETS.md` 3): add a list `not_placed_v9` to `data/settlements.json` with the twelve types there and `potter`. In version 9 leave them out wherever types are listed: `districts.*.types`, `smelly_types`, `required`, `plaza_ring`, the `core` and `home_types` of the village kinds, and `data/world_sites.json`. A `smelter` in a core or in `required` becomes a `blacksmith`, once per settlement; `miners_hut` becomes `house`. Do not fill the freed lots with other trades: the buildings are bigger, so the city may have fewer.
3. `placement.json`: weights per district and settlement kind (villages: log and cottage types; desert: kit houses in sandstone and adobe, sets with the `sandstone` skin for now, the real desert buildings come in S5-36; rich districts: `rich` dressing).
4. The door must reach the street: the cell before the door is a street or yard path cell; the path is painted from the door to the street.
5. Narrow homes may touch each other in rows; give each run of three or more one chimney line and different kit styles.
6. The rest of the lot is the yard: mark its cells with a yard kind (garden, work yard, storage) for S3-12.
7. Test on seeds 7, 9 and 12, for city, town and village: each building of a finished type has a set that exists, and every other has all its kit pieces; no two rects overlap; each door reaches the main street on foot; none of the dropped types stands anywhere; every smithy has a smelter; every service in `data/settlement/services.json` is found; landmarks (castle, temple, bank, guilds, tavern, inn) are all there.

**Checks**
- Tests pass, and the version 8 hash test still does.
- A picture per tier with `tools/map_settlement.gd`, sets written into the rects.

---

### S3-03 Streets for bigger buildings
needs: S3-02
owns: `scripts/world/settlement/settlement_layout.gd`, `scripts/world/settlement/lot_splitter.gd`, `data/settlements.json`, `tests/test_w3_layout.gd`
size: XL
gate: -

**Goal** Cities, towns and villages that look planned at the new size: streets with frontages, corners, gaps and yards.

**Read first** `docs/plans/open_cities.md`, `docs/plans/towns_v2.md` (owner's decisions, still valid). `SettlementLayout._place_open_lots`, `_open_plan`, `_open_try`, `_cut_streets`, `_route_main_streets`, `_place_lots`. `LotSplitter.try_place`, `frontage`.

**Steps**
1. Measure first: with version 9 and today's city size, how many buildings find a lot (today's ~70 less the dropped trades of `SETS.md` 3) (seeds 7, 9, 12, 21)? Write the numbers down.
2. Blocks: streets every 24 to 32 cells instead of today's spacing, so a block holds two rows of sets plus yards. Main streets 5 wide, side streets 3, alleys 2 between some neighbours. Use the settings in `data/settlements.json`, version 9 only.
3. Front line: buildings of the market and the main street stand on it; residential ones step back 0 to 2 cells at random. Corners first: a set with a corner bay or tower goes to a corner.
4. Order of placing: castle, temple, bank, guilds, then taverns, inns and smithies at the places the light plan wants (S3-06 gives them; until then on the square and main street), trades, homes last.
5. Leave about one lot in nine empty as garden, orchard, tree court or market corner. Dense but never a grid.
6. Towns (six shapes) and villages in the same way with their own yards.
7. Keep the time to make a city within 1.5 times of today (`tools/prof_gen.gd`).

**Checks**
- All required trades and landmarks are placed for ten seeds. Homes: at least 28 per city.
- Tests pass, version 8 unchanged.
- Three map pictures (city seed 7, crossroads town, village) for the coordinator, who shows them to the owner for information.

**Traps** Do not chase a count by shrinking yards: say if the city needs more ground, S3-04 gives it.

---

### S3-04 A bigger city
needs: S3-03
owns: `data/settlements.json`, `scripts/world/settlement/site_sampler.gd`, `scripts/world/settlement/fortifications.gd`, `scripts/world/world_sites.gd`, `tests/test_w3_layout.gd`
size: L
gate: -

**Goal** Room for the new lots without breaking the world round the city.

**Read first** `site` (240) and `wall_radius` (80) in `data/settlements.json` and every place that reads them. `SettlementLayout.site_size_for`. Roads joining at the gates. `town_margin` in `data/pois.json`, `town_grassland_radius` in `data/world_gen.json`.

**Steps**
1. From S3-03's numbers set the wall radius (expected 95 to 110) and the site (expected 300 to 330) for version 9 so all buildings fit with the wished gaps. Towns and villages the same way.
2. Everything that keeps a distance from the city must use the new size in version 9: locations, villages, farmland, resource nodes, the hero's land, docks.
3. Walking distances grow. Measure with `tools/sim_life.gd` or `tools/sim_miner.gd` how much more time a hero spends walking in town, version 8 against 9. If it is more than 25%, move the services the hero uses most (bank, smith, store, tavern) nearer to the square instead of making him faster.
4. Memory and time: `tools/prof_gen.gd` and `tools/prof_nav.gd` before and after.

**Checks**
- Ten seeds: gates joined to roads, no building in water, docks still at the shore.
- The tables of steps 3 and 4 in the proof. Tests pass; version 8 unchanged.

---

### S3-05 Living in the new buildings
needs: S3-02
owns: `scripts/world/settlement/interiors.gd`, `scripts/world/settlement/settlement_town.gd`, `scripts/actors/townsfolk_schedule.gd`, `scripts/hero/hero.gd`, `tests/test_w3_interiors.gd`
size: L
gate: -

**Goal** Hero and townsfolk use the rooms of finished sets and kit houses as they used the old ones.

**Read first** Task S2-07. Who reads interior layouts: `Interiors`, `SettlementTown.staff_at`, `TownsfolkSchedule._plan_shift`, `Hero.piece_stand`, `Hero.service_building`, `_free_seat`, `_station_face`, `Upstairs`. `data/settlement/roles.json`.

**Steps**
1. Go through those readers with a version 9 city and fix what assumes a rectangle, a wall row or a kit picture. `Hero.piece_stand` takes its shift for a set's piece from the plan (`stand` and `seat` values in the set's furniture entry), not from `BuildingKit`.
2. Night locks, `open_at_night`, taps on stations, sleeping at the inn, guild practice, shopping: one by one through the test list below.
3. Sitting and lying: the set's furniture entry, and for the kit `kit.json` (`seat`: height, direction, shift), says where the seat or bed is, so the 3D actor sits on it, not in it.
4. Test `world3d: a day in the new city`: seed 7, version 9, headless, 24 game hours of 40 townsfolk and the hero with priorities that send him to bank, smith, store, tavern, inn, healer and guild: each service is used at least once, nobody stands in a wall, nobody is stuck for more than 60 s.

**Checks**
- `check.ps1` (affected) passes with version 8, and the new tests with version 9.
- The flip-flop test (`tools/sim_flipflop.gd`, skill `flip-flop`) for 2 hours, version 9: no loops.

---

### S3-06 Light first
needs: S3-04
owns: `scripts/world/settlement/light_plan.gd`, `scripts/world/settlement/settlement_layout.gd`, `data/settlement/light_plan.json`, `tests/test_w3_light_plan.gd`
size: L
gate: -

**Owner's answers, 27 December, evening:** **Done.** Version 7 approved ("Yes"), with the living flames, the shadows of things and the mushroom light. Still open from the same review: the shadows of the hero, townsfolk and enemies.

**Goal** The idea that makes the generated world look composed: the generator plans where the eye goes, then puts buildings and lamps there.

**Read first** `GUIDE.md` 6.1, 3.3. `SETS.md` 1 (what a set shows at night). Task S3-03 step 4.

**Steps**
1. `LightPlan` works on the street network before lots are filled. It walks every street in steps of 8 cells; each step is a **view** of 16 by 28 cells (what the phone shows, turned to the screen's axes).
2. For each view choose one **focal point**: a tavern door, forge, shrine, fountain with lamps, market fire, gate, big tree with lanterns. Two neighbouring views may share one. Between two focal points along a street lie 14 to 22 cells.
3. Give each focal point a rank 1 to 3. The square has the only rank 1. Weaker lights (lit windows, wall lanterns) keep 5 cells away from a rank 1 or 2 light and reach at most 40% of its strength.
4. **Dark on purpose:** each view has at least one stretch of 5 cells of street without a lamp, and something tall and dark (tree, wall, roof) in the lower corner nearest to the camera where possible.
5. Hand the wishes to the lot placing: "a tavern or inn door near cell X", "smithy near Y". If no such type is left, place a piece (brazier, shrine, lantern tree, well with lamp).
6. Then place street lamps (`street_light`) only where a view still lacks its minimum: every street cell is within 9 cells of some light.
7. `score(view) -> Dictionary`: number of focal points, distance to the second strongest, share of dark cells. The layout takes the best of three tries per street by total score.
8. Test: for ten seeds, 90% of the views have exactly one focal point of rank 1 or 2, none has more than three lights of the same strength.

**Checks**
- Test passes. A debug picture of the plan over the city map (`tools/map_settlement.gd` with `--light`).
- Night pictures of 12 random views of one city with stand-in lamps: critic PASS for at least 9.

---

### S3-07 Old saves move in
needs: S3-05, S3-06
owns: `scripts/core/save_game.gd`, `scripts/world/settlement/building_shape.gd`, `scripts/economy/land.gd`, `tests/test_w3_save.gd`
size: M
gate: -

**Goal** Every existing character wakes up in the new city with everything he owns.

**Read first** `SaveGame.migrate`, the step from 9 to 10 (new layouts were moved in there before) and `restore_world`, `_migrate_world_v1`. `Land.migrate`.

**Steps**
1. `BuildingShape.CURRENT` = 9. `SaveGame.VERSION` = 17 with a step 16 to 17 built like 9 to 10: `layout_from`, `plot_cache` and the horse's stable erased, `layout_version` 9. The backup folder comes by itself.
2. The city is bigger now: a hero's land, house, farm, tied horse or dropped things that lie inside the new site must move. Land: use the way `Land.migrate` finds a new place, keep size, paid cells, fence, crops with their ages, furniture and stored goods. Tell the player once in the adventure log.
3. The hero himself, if he stands in a wall or on the old city's ground: to the nearest free street cell. Current orders and paths are dropped.
4. Tests with real old saves: make three with version 8 now (new hero; hero with land and crops beside the city; hero in a dungeon) and keep them small in `tests/data/`. After loading: gold, bag, bank, gear, skills, land size, crops and house equal; hero can walk to bank and home.

**Checks**
- Tests pass; loading twice changes nothing the second time.
- The coordinator loads a **copy** of the owner's newest save (never the original): counts of items and gold before and after are equal.

---

### S3-08 A town inspector
needs: S3-05
owns: `tools/world3d/town_check.gd`
size: M
gate: -

**Goal** One command that says what is wrong with a generated settlement.

**Read first** `GUIDE.md` 8. The tests of S3-02 to S3-06.

**Steps**
1. `town_check.gd -- --seeds=7,9,12 [--tier=city|town|village]` prints PASS or FAIL per rule: every building has a set whose files exist or all its kit pieces; no overlap; doors reach the main street; services all reachable in under 60 s of walking from the square; every set used at most twice per city (homes three times); light plan's score; number of props without a piece; trees not in streets.
2. It also counts per view what the phone will have to draw (sets, triangles seen from outside, pieces, lamps) and prints the worst five views.
3. Under one minute for three cities.

**Checks**
- Runs on ten cities, ten towns and ten villages; the list of faults goes to the board as notes on the tasks they belong to.

---

### S3-09 Walls, gates and towers
needs: S2-11
owns: `tools/world3d/pieces/fort.py`, `data/world3d/pieces/fort.json`, `assets/world3d/pieces/fw_*`, `scripts/world3d/wall_layer.gd`
size: L
gate: -

**Closed 30 December** ("Yes, push the gates"); the weight of the castle quarter went to S5-26.

**Owner's answers, 27 December, evening:** "Wall looks good." Gate and tower were approved in the morning. The sample was merged on branch `w3-lights`, and on since the owner's yes of the same night (`--walls3d=0`: without). Left: the gates that stay open gaps, and the weight of the castle quarter.

**Goal** City walls that look built, in one language with the castle and the forts.

**Read first** `scripts/world/settlement/fortifications.gd`, `wall_block.gd` (which cells and runs exist). `reference_art/cities/`. The `castlestone` note in the project's `CLAUDE.md`.

**Steps**
1. Pieces on the cell grid: wall straight (three variants), corner in and out, end, stairs up, battlement walk, round and square tower, gatehouse with raised portcullis (two sizes), arrow slits with light, wooden hoarding, banner, buttress. Library layer 3. Height 3.4, towers 5.5, gatehouse 6.
2. `WallLayer` turns the streamer's wall items into runs and picks pieces: no two equal variants side by side, towers every 14 to 20 cells and at corners.
3. Walls dissolve in front of the hero like houses. The wall walk has no use yet.
4. Torches (`torch_wall`) at gates, one lit slit per tower. Gate = rank 2 focal point.

**Checks**
- Pictures from outside and inside at a gate, a corner and a tower, day and night: critic and reviewer PASS.
- The whole city wall in view: at most 12 draw calls.

---

### S3-10 The square
needs: S2-11, S3-06
owns: `scripts/world3d/square_layer.gd`, `tools/world3d/pieces/square.py`, `assets/world3d/pieces/sq_*`, `data/world3d/pieces/square.json`, `scripts/world/settlement/settlement_layout.gd`
size: L
gate: owner

**Closed 30 December** ("Push the square"), version 4. Where it differs from the steps the owner's words hold: 12 to 15 stalls in six shapes at any angle towards the fountain, a merchant at each, the hero's rentable stall under flags; at night the stalls are empty, no cloth over them; the paving is the game's own, not laid in rings. As built: `scripts/world/settlement/town_market.gd`, `data/settlement/market.json`, `tools/world3d/pieces/stalls_more.py`. Its weight went to S5-26.

**Goal** The town square of the proposal: the first signature place outdoors.

**Read first** `index.html`, section on the square. `reference_art/cities/`, `reference_art/town_ground/`. `SettlementLayout._plant_plaza_islands`, `_plant_market_islands`, `_arc_island`.

**Steps**
1. The paving is a design, not a pattern: the one paving of the game (S2-38) laid in rings round the fountain, worn paths, gutters; no other stone (owner, 2026-12-25). Drawn in the ground shader from the plaza's middle and radius.
2. Fountain: three tiers, moving water (scrolling bump and sparkle), lamps under the rim, coins. Rank 1 light with four lamp posts.
3. Market corner: 6 or 7 stalls from the owner's `stall_*` models in a loose bow, not a row; cloth in three tints; goods by the trade. Shoppers in front, sellers behind.
4. `message_board`, benches, two big trees with lanterns, pigeons, a musician's spot, the gallows at the edge towards the castle, planted islands with kerbs.
5. By day busy, by night stalls closed (canvas down), four lamps and the fountain.
6. Pictures at 8, 13, 19 and 22 o'clock to the owner.

**Checks**
- Critic PASS on all four. Budget of 8.4 with 25 people on the square.

---

### S3-11 Yards and gardens
needs: S3-03, S2-11, S2-14
owns: `scripts/world3d/yard_layer.gd`, `data/world3d/yards.json`
size: M
gate: -

**Owner's answers, 27 December, evening:** Version 6 approved ("Yes"). The look stays; its weight went to S5-26 (closed 30 December).

**Goal** What stands round a house tells who lives there, and fills the gaps between buildings.

**Read first** Task S3-02 step 5. `SETS.md` 4.

**Steps**
1. Yard kinds with lists of pieces and rules, by seed: front garden (fence, two beds, path stones, bench), kitchen garden (rows, scarecrow), work yard per trade (coal heap and scrap, timber stack, barrels, hides on frames, hay and `trough_water`), courtyard (well, laundry), storage (crates, `wood_pile`, cart), orchard (four to nine trees), chapel garden.
2. Leave a clear path of one cell from door to street and from the back door to the yard. Pieces that block must be known to the simulation: hand their cells to the layout (blocking cells), not only to the view.
3. Fences follow the lot's edge with a gate at the path.

**Checks**
- `town_check.gd`: no door blocked in ten seeds. Pictures of six yards; reviewer PASS.

---

### S3-12 Lamps with a daily life
needs: S3-05, S3-06
owns: `scripts/world3d/lamp_keeper.gd`, `scripts/world3d/set_layer.gd`, `data/settlement/light_plan.json`
size: M
gate: -

**Goal** The town's light changes through the evening the way people live.

**Read first** Task S2-15 step 5. `TownsfolkSchedule`. `data/settlements.json` (`open_at_night`).

**Steps**
1. Per building a small state from its people: awake, working, asleep, away. Windows follow: kitchen light at supper, bedroom at ten, dark after eleven, smithy and tavern kitchens early in the morning.
2. The light plan's focal points of rank 1 and 2 never go out before midnight, and one in three stays all night (taverns, gate, shrine).
3. A lamp lighter: street lamps go on one after the other along the street within ten game minutes at dusk.
4. The storey above glows softly when people are upstairs.

**Checks**
- Eight pictures of one street from 17 to 5 o'clock. From 20 to 24 the critic passes; from 1 to 4 at least `focus` and `split`.

---

### S3-13 Villages, farmland and lanes
needs: S3-04, S2-14, S1-23
owns: `scripts/world3d/farmland_layer.gd`, `tools/world3d/pieces/farm.py`, `assets/world3d/pieces/fa_*`, `data/world3d/pieces/farm.json`, `scripts/world/settlement/settlement_layout.gd`
size: L
gate: -

**Closed 30 December** ("Approved: 8. Villages"). The owner's words of 28 and 30 December replace steps 1 and 2: a tavern, one or two buildings and two or three farmhouses round a small square of earth, fields almost all round, one windmill on each main road. The crops themselves are the owner's farming update (S5-17).

**Goal** Villages and the farms along the roads.

**Read first** `SettlementLayout._road_farms`, the village kinds in `data/world_sites.json`. `MODELS.md`: farm models.

**Steps**
1. Village plan for version 9: 8 to 14 sets loosely round a green with a pond, well or big tree as focal point; lanes of dirt; hedges and `fence_wood`; one inn. No chapel (owner, 28 December).
2. Fields: furrows in the ground shader, crops as `MultiMesh` rows in four growth stages (wheat, cabbage, flax, pumpkin), scarecrow, `hay_stack`, `hay_bale`, wagon.
3. The windmill (`mill_tower` + `mill_blades`, turning slowly) as landmark of one farm in three, visible from the road.
4. Barns and farmhouses from the kit, furnished in S3-30.
5. Night: one lit farmhouse window far off, a lantern at the lane's mouth, otherwise dark.

**Checks**
- `town_check.gd --tier=village` on ten seeds PASS. Pictures of three villages and one farm, day and dusk; critic and reviewer PASS.

---

### S3-14 Three more taverns
needs: S1-23
owns: `tools/world3d/sets/tavern_cellar.py`, `data/world3d/sets/tavern_cellar.json`, `assets/world3d/sets/tavern_cellar/*`, `tools/world3d/sets/tavern_gallery.py`, `data/world3d/sets/tavern_gallery.json`, `assets/world3d/sets/tavern_gallery/*`, `tools/world3d/sets/tavern_garden.py`, `data/world3d/sets/tavern_garden.json`, `assets/world3d/sets/tavern_garden/*`
size: XL
gate: -

**Owner's answers, 27 December, evening:** Garden tavern, version 6: the counter must look like one continuous piece, in every building that has one. The terrace gets no gate of its own.

**Goal** `tavern_cellar`, `tavern_gallery`, `tavern_garden` from `SETS.md`, finished and in the game.

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - The owner's rules for a taproom hold for all three (`GUIDE.md` 6.4).
   - `tavern_cellar`: the floor lies 0.5 lower than the street; steps inside the door; brick arches (layer 7) with casks built in; copper lamps; barrels as tables. Compare with the Broken Barrel picture in `reference_art/tavern/`.
   - `tavern_gallery`: the gallery hangs over the north and west side only, so it never hides the hall; the fire bowl's smoke hole gives a `shaft` by day.
   - `tavern_garden`: the terrace is part of the set (its cells are `.` in `solid` with no roof over them); string lanterns are group B.
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py tavern_cellar tavern_gallery tavern_garden`: GATE PASS for each, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-15 Two inns
needs: S1-23
owns: `tools/world3d/sets/inn_coach.py`, `data/world3d/sets/inn_coach.json`, `assets/world3d/sets/inn_coach/*`, `tools/world3d/sets/inn_corner.py`, `data/world3d/sets/inn_corner.json`, `assets/world3d/sets/inn_corner/*`
size: L
gate: -

**Owner's answers, 27 December, evening:** Coaching inn: the wagon grows until the horse fits between its shafts, then the arch is made for that size. Driving straight in is enough; no room to turn is needed.

**Goal** `inn_coach`, `inn_corner` from `SETS.md`, finished and in the game.

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - Both need guest rooms upstairs with beds (`bed`), a reception desk and `shelf_herbs` with the keys behind it.
   - `inn_coach`: the arch at the east side is open to the yard and wide enough for `wagon_empty`.
   - `inn_corner`: is for street corners: the bay looks at both streets.
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py inn_coach inn_corner`: GATE PASS for each, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-16 Homes, shacks and manors
needs: S3-37, S1-23
owns: `data/world3d/furnish/house.json`, `data/world3d/furnish/shack.json`, `data/world3d/furnish/manor.json`
size: L
gate: -

**Owner's answers, 27 December, evening:** Rooms: the owner's three pictures (`handover/2026-12-27/reference/7_*.jpg`) are the goal. Full walls at the back and between rooms, only the outer walls toward the viewer cut low.

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows "Homes" without the villas and the castle: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - Eight ways of living for `house`, taken from the eight homes of `SETS.md` (cottage, clerk, sewing room, workshop, hens, row house, longhouse, laundry): the seed picks one.
   - A bed for everyone who lives there (`building_types.json`, roles), a hearth or lamp, a table.
   - Shacks: crooked on purpose; nets, a hammock, pots that catch drips. Manors: hall with a great fireplace, portraits, a carpet that runs to the fire.
   - In mining towns `house` holds picks, lamps and ore samples; the miners' lodgings were dropped as a type.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py house shack manor --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-17 Three villas
needs: S1-23
owns: `tools/world3d/sets/villa_court.py`, `data/world3d/sets/villa_court.json`, `assets/world3d/sets/villa_court/*`, `tools/world3d/sets/villa_tower.py`, `data/world3d/sets/villa_tower.json`, `assets/world3d/sets/villa_tower/*`, `tools/world3d/sets/villa_terrace.py`, `data/world3d/sets/villa_terrace.json`, `assets/world3d/sets/villa_terrace/*`
size: L
gate: -

**Owner's answers, 27 December, evening:** Full inside walls here too ("Yes, everywhere").

**Goal** `villa_court`, `villa_tower`, `villa_terrace` from `SETS.md`, finished and in the game.

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - Villas: use `floor_light`, `portrait_man`, `portrait_woman`, `clock`, `carpet`, `bookshelf`. Polished floors: roughness 0.35, so the lamp shows in them.
   - `villa_court`: the court is part of the set; the basin's water uses the fountain's shader of S3-10 (or a still one until then).
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py villa_court villa_tower villa_terrace`: GATE PASS for each, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-18 The castle
needs: S1-23
owns: `tools/world3d/sets/castle.py`, `data/world3d/sets/castle.json`, `assets/world3d/sets/castle/*`
size: XL
gate: -

**Owner's answers, 27 December, evening:** No turret, and the roof all of stone.

**Goal** `castle` from `SETS.md`, finished and in the game.

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - The castle is the largest set: build it as four files that are baked apart (gatehouse and court, great hall with throne room, wing, upper floor) if one light picture of 2048 is not enough; the catalogue may join them (`"parts_of"`).
   - Throne room: carpet to the throne, two fire bowls, tall windows with moon shafts, banners that move, `shield_swords`, `tapestry`. It is the picture for the king's audience.
   - Dungeon cells: `cage`, `shackles`, `torch_wall`.
   - Keep every room the old castle had (`building_types.json`): quests send the hero to them.
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py castle`: GATE PASS for each, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-19 Smithies and stores
needs: S3-37, S2-08
owns: `data/world3d/furnish/blacksmith.json`, `data/world3d/furnish/general_store.json`
size: M
gate: -

**Owner's answers, 27 December, evening:** Same as S3-16: the smithy and the store are made after the owner's pictures of them.

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `smithy_forge`, `smithy_yard`, `general_store`, `general_store_porch`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - The pieces are there (S2-08). City smithies with a folding front, village ones with the forge hall open to the yard. Every smithy has forge, smelter and anvil (owner).
   - Village stores: a stove in the middle, bench and barrels on the porch.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py blacksmith general_store --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-20 Alchemist and tailor
needs: S3-37, S1-23
owns: `data/world3d/furnish/alchemist.json`, `data/world3d/furnish/tailor.json`
size: M
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `alchemist`, `tailor`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `alchemist`: `st_alchemist`, `st_cauldron` with green-blue light, one free cell between them, `shelf_bottles`.
   - `tailor`: the only cloth trade of the town, so it has `st_loom` and `st_spinning`, wool baskets, mirror, bolts as blocks of colour.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py alchemist tailor --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-21 Bank, barracks, jail
needs: S3-37, S1-23
owns: `data/world3d/furnish/bank.json`, `data/world3d/furnish/barracks.json`, `data/world3d/furnish/jail.json`
size: L
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `bank`, `barracks`, `jail`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `bank`: grille with counters, `st_scribe` as ledger desk, round vault door, `chest`s with gold glints, marble (25).
   - `barracks`: bunks for all guards, `table_gambling`, `training_dummy`, shields in rows.
   - `jail`: bars between lamp and floor; the light grid throws their shadows; `shackles`, straw.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py bank barracks jail --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-22 Bowyer and carpenter
needs: S3-37, S1-23
owns: `data/world3d/furnish/bowyer.json`, `data/world3d/furnish/carpenter.json`
size: M
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `bowyer`, `carpenter`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `bowyer`: `st_fletcher`, `archery_target`, staves along the back wall.
   - `carpenter`: big bench, timber rack, half-built cart; `shaft`s of dusty light by day.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py bowyer carpenter --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-23 Provisioner, fishmonger, shipwright
needs: S3-37, S1-23
owns: `data/world3d/furnish/provisioner.json`, `data/world3d/furnish/fishmonger.json`, `data/world3d/furnish/shipwright.json`
size: L
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `provisioner`, `fishmonger`, `shipwright`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `provisioner`: the only food shop: loaves, cheese, hams and sausages, bottles, sacks; hanging goods round the lamp. No blood and no carcasses.
   - `fishmonger`: open front, wet floor with roughness 0.2; fish on ice; `net_pile`, `rope_bundle`.
   - `shipwright`: stands at the water, one side open to a slip with a boat on ribs. Check with `Waterfront` which sides are placed at the shore.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py provisioner fishmonger shipwright --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-25 Jeweler, scribe, hospital, parlour house
needs: S3-37, S1-23
owns: `data/world3d/furnish/jeweler.json`, `data/world3d/furnish/scribe.json`, `data/world3d/furnish/hospital.json`, `data/world3d/furnish/brothel.json`
size: L
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `jeweler`, `scribe`, `hospital`, `brothel`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `scribe`: `st_scribe`, `bookshelf`s, scroll wall, nook under the stair.
   - `hospital`: six `bed`s, white linen, cool white crystal lamp, `shelf_herbs`.
   - `brothel`: a parlour with velvet, lamps, music and curtains. Nothing explicit, no figures on walls beyond the owner's portraits.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py jeweler scribe hospital brothel --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-26 Stables, warehouses, trader's yard
needs: S3-37, S1-23
owns: `data/world3d/furnish/stables.json`, `data/world3d/furnish/warehouse.json`, `data/world3d/furnish/trader_yard.json`
size: L
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows `stables`, `warehouse_stone`, `warehouse_small`, `trader_yard`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `stables`: stalls with floor space for the owner's horse (2.4 x 1), `trough_feed`, `trough_water`, `hay_bale`. The stable services of the game (`Horses`) need the same spots as before.
   - Warehouses: stacks up to 2.4 high along the back walls, hoist, `st_scribe` in the office box.
   - `trader_yard`: `wagon_full` in the yard, sheds on two sides, fire basket.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py stables warehouse trader_yard --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-28 The three guilds
needs: S1-23
owns: `tools/world3d/sets/warriors_guild.py`, `data/world3d/sets/warriors_guild.json`, `assets/world3d/sets/warriors_guild/*`, `tools/world3d/sets/mages_guild.py`, `data/world3d/sets/mages_guild.json`, `assets/world3d/sets/mages_guild/*`, `tools/world3d/sets/rangers_guild.py`, `data/world3d/sets/rangers_guild.json`, `assets/world3d/sets/rangers_guild/*`
size: XL
gate: -

**Goal** `warriors_guild`, `mages_guild`, `rangers_guild` from `SETS.md`, finished and in the game.

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - Guildmaster, trainers and practice spots as in `building_types.json` and `data/life.json` (training).
   - `warriors_guild`: sand ring 5 across, `training_dummy` x 3, two fire bowls, trophies, `shield_swords`.
   - `mages_guild`: round library tower with `bookshelf`s bent round it (made of narrow straight ones), floating crystal (group C) with slowly turning rings, `st_enchanter`, `st_scribe`.
   - `rangers_guild`: log hall, lane with two `archery_target`s open to the yard, a living tree through the roof.
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py warriors_guild mages_guild rangers_guild`: GATE PASS for each, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-29 The temple
needs: S1-23
owns: `tools/world3d/sets/temple.py`, `data/world3d/sets/temple.json`, `assets/world3d/sets/temple/*`
size: L
gate: -

**Goal** `temple` from `SETS.md`, finished and in the game. Villages get no chapel (owner, 28 December).

**Read first** `SETS.md` 1 and the rows of these sets. `GUIDE.md` 6 and 7. `MODELS.md`. The script of the finished set that is most like them. `reference_art/` folders that fit the trade.

**Steps**
1. For each set the whole recipe of `GUIDE.md` 7, one set after the other. Commit after each; if you have to stop, `release` with the names of the finished ones.
2. Notes:
   - `temple`: the nave is 5.5 high; a round window over the altar throws coloured light on the floor by day (bake it into group C and drive C with the sun's height); a hundred small candles are one mesh.
3. Look at all sets of this task on one sheet, closed and open, at night: each must have its own light and colour. Two that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_set.py temple`: GATE PASS, smooth and blocky.
- Night critic PASS and a fresh reviewer's PASS for each; the sheet in the proof.
- `check.ps1 -Only "world3d"` passes.

---

### S3-30 Farmhouses, barns, shed
needs: S3-37, S1-23
owns: `data/world3d/furnish/farmhouse.json`, `data/world3d/furnish/barn.json`, `data/world3d/furnish/shed.json`
size: M
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, rows "Farm": focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - Barns: threshing floor, pens with straw, `hay_bale`, `hay_stack`, `trough_feed`, slits in the walls that let sun through.
   - Farmhouses: seeds and tools near the door, bread on the table.
   - `shed`: closed, no inside view needed.
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py farmhouse barn shed --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-36 The fighting pit
needs: S3-37
owns: `data/world3d/furnish/fighting_pit.json`
size: S
gate: -

**Goal** The generator furnishes these rooms so that each could be a designed picture: one focal light, no empty corner, the trade told by its things.

**Read first** S3-37 as built. `SETS.md`, row `fighting_pit`: focus and "what makes it special" are the brief. `GUIDE.md` 6. `MODELS.md`.

**Steps**
1. One file per type in `data/world3d/furnish/`: focal light and what holds it, what stands along the walls, in the middle and in the corners, clutter by trade, one thing nobody else has.
2. Models the kit still lacks: the owner's first, else small ones by script into `tools/world3d/pieces/`, at most eight new ones a type.
3. Notes:
   - `fighting_pit`: the pit lies 0.8 lower; torches in a ring; benches in steps; everything outside the ring dark. Fights use the same cells as before (`arena`).
4. Look at five seeds of each type on one sheet, closed and open, at night. Two types that look alike: change the weaker one.

**Checks**
- `python tools/world3d/check_house.py fighting_pit --seeds=5`: HOUSE PASS for each, smooth and blocky.
- A fresh reviewer names each trade from its open picture and says PASS.

---

### S3-37 How the generator furnishes a room
needs: -
owns: `scripts/world/settlement/interior_layout.gd`, `scripts/world3d/furnish.gd`, `data/world3d/furnish/_common.json`, `tests/test_w3_furnish.gd`
size: L
gate: -

**Owner's answers, 27 December, evening:** Full inside walls in all buildings ("Yes, everywhere"), once the rooms have their yes.

**Goal** The rules that make a generated room look composed, written once, so the tasks per trade only fill in files.

**Read first** The comment at the top of `interior_layout.gd` and `generate`. `GUIDE.md` 6.1, 6.4. `tavern_hearth`'s plan: why it works (light at the end of the view, furniture in groups, nothing along the front).

**Steps**
1. For layout version 9 and types without a set, `generate` reads `data/world3d/furnish/<type>.json`; no file means as today. Versions up to 8 come out exactly as before.
2. Order: focal light on a back wall in the longest view from the door; the main group within 3 cells of it; stations; walls filled from the back corner; every corner holds something tall; the walking lane; small things last.
3. Rules that `GUIDE.md` 6.4 gives for rooms hold (store rooms, closed counters, seats tight in corners).
4. Clutter (`Furnish`) is view only: small things on tables, shelves and walls by seed and dressing, not in the simulation.
5. Tests: old versions unchanged (hash, seeds 7 and 9); each room of version 9 has one focal light, no corner empty, all seats and stations reachable, on ten seeds.

**Checks**
- Tests pass. `check_house.py house general_store --seeds=5` before and after on one sheet: a fresh reviewer prefers the new rooms.

---

### S3-31 Trips, quests and maps in the new city
needs: S3-07
owns: `scripts/ui/map_view.gd`, `scripts/quests/*`, `scripts/dev/*`, `scripts/main.gd`, `tests/run_tests.gd`
size: M
gate: -

**Goal** Everything that names a building or a place in the city still works.

**Read first** `Grep` for `building_named`, `service_building`, `spawn_cell`, `plaza` in `scripts/`. The `--start=` options in `main.gd`.

**Steps**
1. Quests that send the hero to a building or person: run each once in version 9 with the quest developer options; fix targets that lie in walls or are missing.
2. The map screens show the new city: footprints from `solid`, icons at doors.
3. All `--start=<building>` options find their building and stand the hero in front of the focal light.
4. Tests of the old suite that count on version 8 sizes: give them version 8 explicitly when they test old layouts, else update the numbers. List each changed number with its reason.

**Checks**
- `check.ps1 -Full` passes on `world3d`.

---

### S3-32 Stand-ins for what is not made yet
needs: S2-04, S2-12, S3-08
owns: `scripts/world3d/stand_ins.gd`, `data/world3d/stand_ins.json`
size: L
gate: -

**Goal** The hero can walk anywhere in the new view, long before stages 4 and 5 are done.

**Read first** `GUIDE.md` 1 (old art is not wanted in the new world: stand-ins are for the time in between only; S5-27 removes them).

**Steps**
1. Ground of all biomes works since S2-04. Water: a flat plane 0.25 below the ground, dark, with sky colour.
2. Trees, rocks, plants, props without a piece: the old sprite as an upright card (like `ActorCard`), lit by sky and grid.
3. Mountains: the height field of `Mountains.height` as chunk meshes with layer 43, steep parts 40. Dunes: `DesertDunes.dune_height` on the ground mesh.
4. Buildings without a set stand from the kit anyway (S2-27), also the hero's homes until S5-20 and the finished types until their set is done. Furniture without a model: the old picture as a card.
5. Dungeons: floor from the ground shader, walls as plain blocks 2 units high with layer 41, 42 or 43, dark sky, lamps from their props. It already gets the light grid, so it looks decent.
6. Every stand-in is counted; `--standins=1` lists what is on the screen, so stages 4 and 5 can see what is left.

**Checks**
- A walk through every biome, one cave, one crypt, one mine, a harbour and the hero's house without an error, and nothing invisible that blocks. Twelve pictures.

---

### S3-33 A full town at full speed
needs: S3-10, S3-11, S3-12, S3-13, S3-32
owns: `scripts/world3d/*`, `docs/plans/world_rebuild/measurements.md`
size: L
gate: -

**Owner, 28 December:** speed comes at the end. The runs on the phone are part of S5-26; here only triangles, draws, loading and memory on the PC.

**Goal** The budgets of 8.4 in the worst place of the worst town.

**Read first** `measurements.md`. `GUIDE.md` 8.4. Task S3-08 step 2 (the worst views).

**Steps**
1. On the phone: the three worst views, a walk across the city by day and at night, ten minutes of the hero living his life; Ultra, High and Medium.
2. Look for the usual causes: too many different materials, sets drawn that no one sees (cull by the screen rectangle including height), shadows of far things, crowds, transparent layers, uploads of the kinds map.
3. Loading: a city block appears without a frame over 25 ms; memory after a walk through the whole city stays under the budget; starting the game takes at most 1.3 times as long as today.
4. Merge small sets' library textures only if draw calls are the problem.

**Checks**
- The table for the town in `measurements.md`: flagship columns met. Medium at 30 steady on this PC's GTX 1050 Ti at a third of its power is not a measurement: say "not measured" if no older phone is at hand.

---

### S3-34 The art critic walks the world
needs: S3-33, S3-14, S3-15, S3-16, S3-17, S3-18, S3-19, S3-20, S3-21, S3-22, S3-23, S3-25, S3-26, S3-28, S3-29, S3-30, S3-31, S3-09, S3-36
owns: `tools/world3d/shots3d.gd`, `data/world3d/shots.json`, `docs/plans/world_rebuild/critic_town.md`
size: L
gate: -

**Goal** No ugly corner in a random town.

**Read first** Tasks S2-20 and S3-08.

**Steps**
1. `shots3d.gd -- --random=120 --seeds=101,202,303 --where=town`: random street cells and random rooms, half by day and half at night, one in four blocky (`--voxel=0.0625`), judged by the critic, the worst 12 on one sheet.
2. Sort the failures by cause (no focal light, empty corner, repeated pattern, flat day light, a set that is weak). Fix the cause in the generator or the set, never the single picture.
3. A fresh reviewer looks at 24 pictures chosen at random (not the worst): marks each good, fine or bad, with one reason.
4. Repeat until at least 90% pass the critic and the reviewer finds at most one bad in 24. At most three rounds; what is left goes into `critic_town.md` with cause and cost.
5. The random run becomes a tool for stages 4 and 5 (`--where=meadow|forest|desert|...`).

**Checks**
- The figures of the last round in the proof and in `critic_town.md`.

---

### S3-35 The new world becomes the game
needs: S3-34
owns: `scripts/core/settings.gd`, `project.godot`, `docs/roadmap.md`, `docs/design.md`, `CLAUDE.md`
size: M
gate: owner

**Goal** The owner sees the town, and the new view is what the game shows.

**Read first** `GUIDE.md` 10.

**Steps**
1. `check.ps1 -Full` on `world3d` with the newest `main` merged in.
2. Send the owner: 8 pictures (square, tavern street at dusk, smithy, castle hall, market by day, village, farm, a random corner), a one-minute recording, the phone numbers, what is still a stand-in, time and usage of stage 3 against the plan.
3. After the yes: `view3d` defaults to true; the old view stays reachable in the settings until S5-27. Merge into `main`.
4. Update `docs/roadmap.md`, `docs/design.md` and the sections of `CLAUDE.md` about buildings, tiles and lights: say what is new, what is on its way out, where this guide is.
5. Build the Android version for the owner. Push only if the owner asks.

**Checks**
- Full check passes on `main` after the merge. The owner's words stand in `GUIDE.md` 1.
