# Stage 5: everything else

**Result:** the whole world in the new look: swamp, desert, coast, mountains, docks, all dungeons and locations, the hero's own land and homes, fighting and magic; watch mode; old phones served; the old 2D art gone; a release build.

**State, 1 January 2027.** Much was built ahead of its turn on the owner's word ("If you or the helper finish phase 3 & 4 tasks you can work on phase 5"); `BOARD.md` says what is done and what is left. The corrupted oasis (S5-14) and the Sunken Maw above it are set aside; another agent makes a new desert dungeon for the owner. Of the desert buildings only the covered market (S5-32) is still wanted.

**Order:** the groups are independent of each other. The owner chose which comes first in S4-14. Inside a group go by number. S5-35 was dropped with the owner's choice of a mix (2026-12-25): its six halls went into S5-33, the rest into S5-34.

| Group | Tasks |
|---|---|
| Swamp | S5-01, S5-02, S5-03, S5-13 |
| Desert | S5-04, S5-05, S5-14, S5-30 to S5-34, S5-36 (buildings and cities) |
| Coast and docks | S5-06, S5-08, S5-09 |
| Mountains and underground | S5-07, S5-10, S5-11, S5-12 |
| Locations | S5-15, S5-16 |
| The hero's land | S5-17, S5-18, S5-19, S5-20, S5-21 |
| Fighting and magic | S5-22, S5-23, S5-24 |
| Finish | S5-25 to S5-29 |

---

### S5-01 Swamp ground and black water
needs: S4-14
owns: `shaders/world3d/swamp.gdshaderinc`, `data/world3d/biomes/swamp.json`
size: M
gate: -

**Goal** Still, dark water between islands of mud, with light lying on it.

**Read first** Tasks S2-04, S4-07. `reference_art/swamp/`. Kinds SWAMP_WATER, SWAMP_BANK, and the tile `MARSH`.

**Steps**
1. Swamp water: nearly black, mirror-still, patches of duckweed that drift apart round walkers, slow bubbles, oily colour at the edge. Lamp streaks are long and sharp here.
2. Ground: mud 37 with wet shine, sunken footprints that fill, tufts.
3. Air: green-grey sky colour by day, mist always (low, 0.6 high), exposure one step darker than the meadow. Values in `biomes/swamp.json`; blend to neighbours over 12 cells.

**Checks**
- Four pictures (day, dusk, night, rain): critic and reviewer PASS.

---

### S5-02 What grows in the swamp
needs: S5-01, S4-02
owns: `tools/world3d/pieces/swamp.py`, `assets/world3d/pieces/sw_*`, `data/world3d/pieces/swamp.json`
size: L
gate: -

**Goal** Twisted trees, reeds, giant mushrooms, glowing plants.

**Read first** `MODELS.md`: the owner has input pictures for a bioluminescent plant, cat tails, a mushroom patch and three mushroom trees. **Look first whether the models exist by now** in `3d assets/Google Colab Assets/Outputs/Swamp/`; if so, use them. If not, ask the coordinator whether the owner wants to make them. `scripts/world/swamp_glow.gd`.

**Steps**
1. Dead willow and cypress with roots in the air and hanging moss (three each, tree maker), reeds and cat tails, lily pads, fallen trunks, bones.
2. Mushroom trees in three kinds and mushroom patches; glowing reeds and mushrooms (glow C, and a lamp in the grid for one in five, at most 6 in view).
3. The `kind`s of the generator: `bog_plank_walkway`, `bog_skull_sludge` and the other `bog_*` names each get a piece.

**Checks**
- Sheet by day and night; no `kind` without a piece in swamp chunks of three seeds.

---

### S5-03 The swamp as a signature place
needs: S5-02
owns: `data/world3d/shots.json`, `data/world3d/scatter.json`, `docs/plans/world_rebuild/critic_swamp.md`
size: M
gate: owner

**Goal** The swamp picture of the proposal, and a swamp that is always beautiful to be lost in.

**Read first** `index.html`, the swamp. Task S3-34.

**Steps**
1. Composition: plank ways lead the eye; every view has one light (lantern on a post, glowing plants, the witch's hut `shack_swamp`, wisps).
2. `--random=80 --where=swamp`, rounds as in S3-34. Phone numbers.
3. Send the owner four pictures and a recording.

**Checks**
- 90% critic PASS; reviewer at most one bad in 16; budgets met.

---

### S5-04 Desert: dunes and wind
needs: S4-14
owns: `scripts/world3d/dunes_3d.gd`, `shaders/world3d/desert.gdshaderinc`, `data/world3d/biomes/desert.json`
size: L
gate: -

**Goal** Dunes with sharp crests, ripples and moving sand; hot days, blue nights.

**Read first** `scripts/world/desert_dunes.gd` (`dune_height`, `dune_normal`, `crater_depth_at`, `scorch_weight_at`), `dune_mesh_view.gd`. `data/desert.json`. `reference_art/desert/`.

**Steps**
1. The ground mesh in the desert has 4 x 4 quads per cell and takes its height from `dune_height` (levels to units as in S4-08). Calculate on a worker thread per chunk.
2. Shader: ripples along the wind, steeper sides smooth, sparkle at low sun, colour from pale gold to rust by height; footprints of walkers that the wind fills (a small picture round the hero).
3. Wind: sheets of sand running over the crests, dust devils, heat shimmer by day (quality High and up), sandstorm as the desert's storm.
4. Light: strong sun, short warm bounce; night with a big cold moon and stars on the edge of the screen.

**Checks**
- Noon, golden hour, night, storm: critic and reviewer PASS. Hero, taps and shadows sit right on slopes.

---

### S5-05 Oases, ruins and desert plants
needs: S5-04
owns: `tools/world3d/pieces/desert.py`, `assets/world3d/pieces/de_*`, `data/world3d/pieces/desert.json`, `data/world3d/shots.json`
size: L
gate: owner

**Owner's answers, 27 December, evening:** New plants, version 3: only the Joshua tree's leaves get bigger ("Increase size of Joshua tree leaves only"). The others had no remark.

**Goal** The desert's signature: an oasis at dusk with lanterns in the palms.

**Read first** `MODELS.md`: `cactus_barrel`, `cactus_tall`, `skull_desert`, `joshua`, `palm_a`, `palm_b`. `scripts/world/desert_oases.gd`, the ruins kinds, corrupted oasis props.

**Steps**
1. Plants from the owner's models; palms and Joshua trees for the distance from the tree maker with the models as examples; prickly pear, dry bush, agave.
2. Ruins in sandstone (layer 4): columns, broken walls, half-buried statue, gate, stairs into the sand; `standing stones`.
3. Oasis: clear turquoise water, green edge, tents (`tent`), carpets, lanterns; caravan with wagons.
4. Corrupted oasis above ground: black glass crater, purple cracks (glow C), dead palms.
5. `--random=80 --where=desert`; four pictures and a recording to the owner.

**Checks**
- 90% critic PASS; every desert `kind` has a piece; budgets met.

---

### S5-30 The desert style: add-ons for the kit, on two homes
needs: S4-14
owns: `tools/world3d/setkit/desert.py`, `tools/world3d/kit/desert_kit.py`, `assets/world3d/kit/ds_*`, `data/world3d/kit/desert.json`, `scripts/world3d/kit_house.gd`
size: L
gate: owner

**Closed 30 December** ("Approved: 9. Desert homes"): courts, domes and vaults with coloured glass that burn all night, lattice, striped shades, painted doors. "Don't do outdoor stairs." As built: `DesertShapes`, `data/world3d/desert_shapes.json`, `tools/world3d/kit/desert_kit.py`.

**Goal** The look of desert buildings, settled with the owner on two homes before all others follow it.

**Read first** `SETS.md`, The desert. `GUIDE.md` 6. `reference_art/desert/` (land, ruins, no houses). The kit's sandstone and adobe walls (S2-10).

**Steps**
1. The coordinator asks the owner for one or two reference pictures of desert houses or streets. If none come, go on with `SETS.md` and say so.
2. Add-ons in `setkit/desert.py`, for the kit and for finished sets alike: flat roof with uneven low wall, dome, vault, rounded corner, beam ends, lattice window (its holes are real), awning (cloth that sags and moves), pointed arch, wall niche, outside stair, reed mat, clay lamp, water spout.
3. `KitHouse` puts them on by seed when the building is a desert one: at least three different ones per house, never on a walked cell.
4. Two homes: `desert_house_court` (small walled court with an awning) and `desert_house_stair` (outside stair to a roof terrace).
5. Four pictures (noon, dusk, night closed, night open) of each to the owner. Change until the owner says yes; then write what was settled into `SETS.md`.

**Checks**
- `check_house.py --desert house --seeds=5`: HOUSE PASS, smooth and blocky. A fresh reviewer names "desert" without being told. The owner's yes.

---

### S5-31 Dome house, tower house and the desert villa
needs: S5-30
owns: `tools/world3d/sets/desert_villa.py`, `data/world3d/sets/desert_villa.json`, `assets/world3d/sets/desert_villa/*`, `tools/world3d/kit/desert_homes.py`, `assets/world3d/kit/dh_*`
size: L
gate: -

> **Set aside by the owner, 31 December: "Just include covered markets for next agent."** Do not work on it.

**Goal** Two more shapes of desert home from the kit, and `desert_villa` as a finished set.

**Read first** S5-30 as built. `SETS.md`, The desert.

**Steps**
1. From the kit: `desert_house_dome` (square room under a dome with star-shaped holes: spots of sun by day) and `desert_house_tower` (wind tower at the back corner, so it never hides the room).
2. `desert_villa` by the whole recipe of `GUIDE.md` 7: its basin uses the water of S3-10 and its court has no roof (cells `.` in `solid`). Models: `carpet`, `chest`, `bed`, `lantern_wall`, `floor_light`.
3. Put all four homes side by side as black shapes: a reviewer must tell them apart.

**Checks**
- `check_set.py desert_villa`: GATE PASS; `check_house.py --desert house --seeds=8`: HOUSE PASS; both smooth and blocky. Critic and reviewer PASS.

---

### S5-32 Desert tavern, temple and covered market
needs: S5-30
owns: `tools/world3d/sets/desert_tavern.py`, `data/world3d/sets/desert_tavern.json`, `assets/world3d/sets/desert_tavern/*`, `tools/world3d/sets/desert_temple.py`, `data/world3d/sets/desert_temple.json`, `assets/world3d/sets/desert_temple/*`, `data/world3d/furnish/desert_market.json`
size: XL
gate: -

> **Dropped by the owner, 1 January 2027 (local time): "No, remove entirely".** No covered market, no desert tavern, no desert temple. Do not work on it.

**Only the covered market** (owner, 31 December: "Just include covered markets for next agent."). No desert tavern and no desert temple: skip steps 1 to 3. Two things have changed since this was written: trader's yards and shops are finished sets now (`trader_yard`, `store_wares` and their further shapes), so the market needs a place of its own on the square or in place of a trader's yard, in desert cities only; and it may be a finished set like the others (`BUILDINGS.md`) in place of a house from the kit, if that looks better. One picture to the owner first.

**Goal** `desert_tavern`, `desert_temple`, `desert_market` from `SETS.md`: the three places a desert city is remembered by.

**Read first** `GUIDE.md` 6.4 (the taproom rule holds here too: 3 booths, 2 round tables with 4 chairs each, bar with 4 stools, seats for 8). `tavern_hearth.py`, the temple of S3-29. `SETS.md`, The desert.

**Steps**
1. For tavern and temple the whole recipe of `GUIDE.md` 7. Commit after each.
2. `desert_tavern`: owner's models `bar_straight`, `bar_corner`, `stool`, `table_round`, `chair`, `booth`; low tables and cushions are extra seats on the terrace.
3. `desert_temple`: same services and staff spots as `temple` (`building_types.json`); coloured glass is group C, driven by the sun's height as in S3-29.
4. `desert_market` comes from the kit (vaults and arches of S5-30): niches filled from the owner's `stall_*` goods and scripted heaps of spice; types `trader_yard` and `shop`, so check both entries of `building_types.json`.

**Checks**
- `python tools/world3d/check_set.py desert_tavern desert_temple`: GATE PASS for each; `check_house.py --desert trader_yard`: HOUSE PASS; both smooth and blocky. Critic and reviewer PASS.

---

### S5-33 Desert shells for inns, guilds and castle
needs: S5-30
owns: `tools/world3d/sets/shells/inn_coach_desert.py`, `data/world3d/sets/inn_coach.json`, `assets/world3d/sets/inn_coach/*_desert*`, `tools/world3d/sets/shells/inn_corner_desert.py`, `data/world3d/sets/inn_corner.json`, `assets/world3d/sets/inn_corner/*_desert*`, `tools/world3d/sets/shells/warriors_guild_desert.py`, `data/world3d/sets/warriors_guild.json`, `assets/world3d/sets/warriors_guild/*_desert*`, `tools/world3d/sets/shells/mages_guild_desert.py`, `data/world3d/sets/mages_guild.json`, `assets/world3d/sets/mages_guild/*_desert*`, `tools/world3d/sets/shells/rangers_guild_desert.py`, `data/world3d/sets/rangers_guild.json`, `assets/world3d/sets/rangers_guild/*_desert*`, `tools/world3d/sets/shells/castle_desert.py`, `data/world3d/sets/castle.json`, `assets/world3d/sets/castle/*_desert*`, `tools/world3d/bake_set.py`, `tools/world3d/build_set.py`, `scripts/world3d/set_node.gd`, `tests/test_w3_sets.gd`
size: XL
gate: -

> **Set aside by the owner, 31 December: "Just include covered markets for next agent."** Do not work on it.

**No inns any more** (owner, 29 December): `inn_coach` and `inn_corner` get no shell. There are three castles now, not one.

**Goal** An outside for the desert on buildings whose rooms stay as they are.

**Read first** `GUIDE.md` 3.5, 5.1 (`shells`). `bake_set.py`: how the closed state is baked. Task S1-08 (`SetNode`).

**Steps**
1. `build_set.py <id> --shell=desert`: loads the finished set's .blend (made again from its script), removes `roof_*`, `front*`, `up_front*`, runs `sets/shells/<id>_desert.py`, which builds the new parts under the same names with `setkit/desert.py`, and bakes **only these parts** at 512 with the whole building standing. Output `<id>_<plan>_desert.glb` and `_a`, `_b`, `_m`.
2. Door, windows and open fronts stay in the same cells; the spills and lamps outside too. The inside light is not baked again: do not add a window where there was none.
3. `check_set.py <id> --shell=desert`: same part names, same doors, at most 10,000 triangles, nothing stands beyond the set's cells by more than 0.6.
4. `SetNode` takes the shell's parts when the building has `shell: "desert"`. The stub walls and back walls only change their skin. Test: `world3d: a shell opens and closes like the set`.
5. Shells for: `inn_coach`, `inn_corner`, `warriors_guild`, `mages_guild`, `rangers_guild`, `castle`. Each needs its own idea, not only a flat top: a corner tower, a dome, a roof terrace, a big awning, an arcade. `castle`: battlements stay, the four towers get domes, the great hall a flat roof with a line of pointed windows; at most 20,000 triangles, light 1024. `mages_guild`: a blue-tiled dome. `rangers_guild`: palms instead of the tree through the roof.

**Checks**
- `check_set.py ... --shell=desert` GATE PASS for all six; hero walks in and out of two of them in the game.
- One sheet with all six at noon and at night; reviewer PASS.

---

### S5-34 Desert trades and city walls from the kit
needs: S5-30
owns: `data/world3d/kit/desert_types.json`, `tools/world3d/pieces/fort_desert.py`, `assets/world3d/pieces/fwd_*`
size: L
gate: -

**Goal** Every trade in a desert town looks like one from outside, with its own idea, and the city wall fits.

**Read first** S5-30 as built. `SETS.md`, The desert. `tools/world3d/pieces/fort.py` (S3-09).

**Steps**
1. `desert_types.json`: per type which add-ons and which roof (corner tower, dome, roof terrace, big awning, arcade), for all types that come from the kit. Rooms stay as they are; niches, carpets and clay lamps come in as clutter.
2. Wall pieces of S3-09 with the `sandstone` skin and a gate with a pointed arch.

**Checks**
- `check_house.py --desert` on every type, three seeds: HOUSE PASS, smooth and blocky. One sheet with all types at noon and at night: no two trades alike; reviewer PASS.

---

### S5-36 Desert cities
needs: S5-05, S5-34
owns: `scripts/world/settlement/settlement_layout.gd`, `data/settlements.json`, `data/world3d/placement.json`, `scripts/world3d/set_catalogue.gd`, `tests/test_w3_layout.gd`
size: L
gate: owner

**Owner's answers, 27 December, evening:** The desert look goes into all desert cities ("Yes"), once the plants are in.

**Broken since 31 December:** with the final light of the town buildings, green-country houses took the place of the approved clay and sandstone houses in every desert town (counted: 52 of 61 buildings in the desert city of world 7). The owner, 31 December: "Yes bring them back, the building agent should have noted how to swap the building walls and floor for sandstone and adobe using the existing baked versions." So the baked houses wear clay and sandstone there, on the light they have. Steps and a tried patch: `handover/2027-01-01/parked/README.md`. **Ask first (open on 1 January):** gabled houses like the trial, or flat roofs and domes with the older rooms. One home and one shop go to the owner first, in the running game.

**Goal** Every city, town and village that lies in the desert is built from desert buildings.

**Read first** Task S3-02 (as built), S3-11 (yards), `SETS.md`, The desert. How `WorldSites` places settlements (it does not look at the biome except for danger).

**Steps**
1. A settlement is a desert settlement when more than half of the cells of its site lie in the desert biome (sample every 8 cells). Decided once, kept in the layout (`climate: "desert"`).
2. For these, `SetCatalogue.ids_for(type)` gives the sets with `biomes: ["desert"]` and those with a desert shell (`shell: "desert"` written into the building); all others stand from the kit in sandstone or adobe with the add-ons of S5-30 and S5-34; the stand-ins from `SETS.md`. Roofs (owner, 2026-12-27): clay tile roofs stay as they are, thatch becomes flat; shingles and slate the owner has not named (until the owner says otherwise: clay tile). Fieldstone houses, castles and castle walls are the approved ones, tinted to the hue of sandstone by the material. Left out by our reading of the owner's words, not said outright: timber and log houses, lawns, leafy trees and hedges, and the green at the foot of the walls (S2-36).
3. Streets of packed sand and sandstone slabs (ground kinds 32, 21 with a sand tint), palms and cloth over narrow lanes for shade, well or basin as focal point, date palms and pots in the yards, no lawns.
4. This changes only desert settlements. Buildings differ in size, so lots differ: raise the layout version by one and move saves as in S3-07.
5. If fewer than one in ten worlds has a desert settlement within 3,000 cells of the start, tell the coordinator: the owner may want one placed on purpose. Count with ten seeds.
6. Four pictures of a desert city and one of a desert village to the owner.

**Checks**
- `town_check.gd` on three desert settlements PASS. A world without a desert settlement is unchanged.
- `shots3d.gd -- --random=40 --where=desert_town`: 90% critic PASS. The owner's yes.

---

### S5-06 Beach and surf
needs: S4-14
owns: `shaders/world3d/water.gdshader`, `tools/world3d/pieces/coast.py`, `assets/world3d/pieces/co_*`, `data/world3d/pieces/coast.json`
size: L
gate: -

**Goal** Waves that roll up the sand and leave it wet.

**Read first** Task S4-07. `CoastField.field_of`. `MODELS.md`: shells, starfish, nets, rope. `scripts/world/pois.gd` for the shipwreck.

**Steps**
1. Surf from the distance to the shore: a foam line that runs up and back every 5 to 7 s, thin water film on the sand, wet sand 33 that dries, second line of breakers further out.
2. Pebble shore away from sandy biomes, rocks with foam round them, tide pools, seaweed, driftwood, `shell_a`, `shell_b`, `starfish`, gulls, crabs.
3. Shipwreck: a broken cog in three parts with a lantern still burning inside (rank 1 light), torn sails that move.

**Checks**
- Day, golden hour, night with moon path on the sea; critic and reviewer PASS.

---

### S5-07 Mountains
needs: S4-14, S4-08
owns: `scripts/world3d/mountains_3d.gd`, `shaders/world3d/mountain3d.gdshader`, `tools/world3d/pieces/mountain.py`, `assets/world3d/pieces/mo_*`
size: XL
gate: -

**Owner's answers, 27 December, evening:** Desert mountains are the same rocks in sandstone colours. The entrances of mines and caves were built new in the rock of the mountains and approved (28 December, `handover/underground/HANDOVER.md`, S5-11).

**Built ahead of its turn (27 December):** version 6 is approved ("All mountains should be v6, with mountains in desert being same but sandstone hue"), stands everywhere and is on; `--mountains3d=0` leaves it out. `Mountains3D` sets rocks in three grids: crags, foot, and gaps (a rock wherever the bare slope would be seen). **No snow caps** (owner, 31 December: "No snow"). The hollow a mined rock leaves is in (`MinedHollows`, `--hollows=0` leaves it out; version 2, owner, 1 January: "Mined hollows approved as is"). Open: the weight beside the mine (seed 4242, cell 736,58: 263,511 triangles without any mountain).

**Goal** Real massifs: cliffs, ledges, scree, snow, that open where the hero walks and mines.

**Read first** `scripts/world/mountains.gd` (`height`, `zone`, `is_rock`, `nearest_rock`), `mountain_mesh.gd`. `reference_art/world/`.

**Steps**
1. Per chunk a height mesh of 4 x 4 per cell from `Mountains.height`, made steep in terraces with a rock pattern (sharp faces, not soft hills), on a worker thread, kept in a cache; level 2 with a quarter of the triangles further off.
2. Shader: cliff 40 on steep parts (projected from three sides), scree 38 at the foot, grass on ledges, snow by height with a soft, wind-shaped edge; wet streaks.
3. Ledges and paths the hero uses are flat where `is_rock` is false. Rock that hides the hero dissolves in a circle round him.
4. Rocks that are mined away (`WorldMap.remove_rock`, `restore_rocks`) leave a hollow: rebuild only that chunk, in the background.
5. Pieces: boulders, spires, dead pines, ice, eagle's nest, waterfall (moving sheet, mist, light), mine mouths with `mine_beam`, `rail_straight`, lantern.
6. `--start=mountain` pictures; a view up a valley with mist behind each ridge for depth.

**Checks**
- Day, golden hour, night, snow; critic and reviewer PASS. Rebuilding a mined chunk: no frame over 25 ms.

---

### S5-08 The docks
needs: S5-06, S2-11
owns: `scripts/world3d/dock_layer.gd`, `tools/world3d/pieces/docks.py`, `assets/world3d/pieces/dk_*`, `data/world3d/pieces/docks.json`
size: L
gate: owner

**Goal** The harbour of the proposal: signature place.

**Read first** `docs/plans/docks.md` (owner's decisions: one big pier, rowboats and cog bobbing). `SettlementWaterfront.build_pier`, `DockView` (`DECK_PX`). `reference_art/docks/`. `MODELS.md`: `net_pile`, `rope_bundle`.

**Steps**
1. Pier of bent, uneven planks on posts with weed at the water line, 0.45 above the water; the deck height for walkers as before (`DECK_PX` turned into units).
2. Cog with furled sails and rigging, three rowboats, crane with a load, barrels, crates, nets on racks, fish on lines, bollards, ladders, lanterns every 6 cells whose streaks lie on the water.
3. Boats bob and pull on their ropes; water slaps at posts (foam ring); fog horn of light: the lighthouse or beacon as rank 1 focal point.
4. The harbour sets (`shipwright`, `fishmonger`) face it.

**Checks**
- Morning mist, noon, golden hour, night: critic and reviewer PASS; the owner's yes.

---

### S5-09 Sailing and fishing
needs: S5-08
owns: `scripts/world3d/boat_3d.gd`, `scripts/world3d/fishing_3d.gd`
size: M
gate: -

**Goal** The hero sails and fishes in the new world.

**Read first** `scripts/hero/sailing.gd`, `boat.gd`, `fishing.gd`, `fishing_line.gd`, `fishing_show.gd`, `fish_cast.gd`.

**Steps**
1. The boat as a model that follows the 2D boat node: heel, bob, wake (a strip that fades), oars or sail; the hero sits in it.
2. Rod from the hero's items, line from its tip to the float in 3D, float and rings, the fight with splashes, fish jumping, the catch in hand. The show's 2D banner stays.
3. Night fishing: a lantern on the boat with its streak.

**Checks**
- A full catch from pier, shore and boat, recorded at 5 pictures a second: line and rod tip together in each picture. Fishing tests pass.

---

### S5-10 Caves and mines: rock from inside
needs: S4-14
owns: `scripts/world3d/cave_3d.gd`, `shaders/world3d/cave.gdshader`, `data/world3d/dungeons3d.json`, `tests/test_w3_dungeons.gd`
size: XL
gate: -

**Built ahead of its turn, approved, in `world3d` since 28 December** (ea89dcb5). What was approved: `handover/underground/HANDOVER.md`.

**Goal** Tunnels and caverns with organic walls, made for any generated layout.

**Read first** `scripts/world/mine_layout.gd`, `dungeons.gd` (`tile_at`, `style_at`, `is_cave_rim`), `mine_walls.gd`. The owner's mine decisions in `docs/plans/` (organic caverns, walk-in entrance, sloping tunnels, caves share walls). `reference_art/dungeons/`.

**Steps**
1. Walls are made in code, not from pieces: take the floor cells, smooth their outline into a wavy line (two octaves of noise, never eating into a walkable cell's middle), raise the wall 2.6 to 3.4 on the north and west sides, with an overhang and rough faces; on the south and east sides only a rim of 0.4 (cut open to the camera). Per chunk on a worker thread.
2. The rock's top beyond the wall fades to black within 2 cells: the room floats in darkness and frames itself.
3. Shader: rock 41 from three sides, wet shine, cracks, veins by the level's ore, darker upwards.
4. Openness per vertex from the distance to walls. The floor: ground shader with dirt, gravel, puddles.
5. Light: almost no sky (0.02). Everything lives from the grid: torches, lanterns, crystals, the hero's lamp. One focal light per cavern (light plan's rules), so place lamps by the layout's caverns and tunnels.
6. Heights: tunnels slope by 0.05 per cell where the layout says "down"; mine and cave mouths are walk-in.
7. Test: for 20 layouts no wall vertex stands over a walkable cell's inner 60%, and walls close without a gap.

**Checks**
- Six pictures of two mines and two caves; critic night PASS, reviewer PASS. A level appears behind the fade in time.

---

### S5-11 The mine as a signature place
needs: S5-10, S1-23
owns: `tools/world3d/pieces/mine.py`, `assets/world3d/pieces/mi_*`, `data/world3d/pieces/mine.json`
size: L
gate: owner

**Built ahead of its turn, approved, in `world3d` since 28 December** (ea89dcb5). What was approved: `handover/underground/HANDOVER.md`.

**Goal** Lantern light on wet rock, rails, ore that glints: the mine of the proposal.

**Read first** `MODELS.md`, mine models. `scripts/world/mine_props.gd`, `data/mine_layout.json`.

**Steps**
1. The owner's `mine_beam`, `mine_cart`, `rail_straight`, `rail_turn`, `rock_debris`, `rock_pile_a`, `rock_pile_b`, `dirt_pile`, `rope_bundle`, `chest`; by script lanterns on hooks, ladders, winch, water pump, crates of ore, tools, canary cage, crystal clusters (glow C), stalagmites, bats that flutter up.
2. Rails follow the layout's track; carts stand on them; one rolls now and then.
3. Mining: rock faces crack in three steps, chips and sparks, ore pops out, the wall gets its hollow.
4. Deeper levels change: dry timber, wet stone, crystals, hot rock with lava glow.
5. Four pictures and a recording of the hero mining to the owner.

**Checks**
- Critic night PASS for 20 random mine views at 90%; budgets met; the owner's yes.

---

### S5-12 Crypts and tombs
needs: S5-10
owns: `scripts/world3d/crypt_3d.gd`, `tools/world3d/pieces/crypt.py`, `assets/world3d/pieces/cr_*`, `data/world3d/pieces/crypt.json`
size: L
gate: -

**Built ahead of its turn, approved, in `world3d` since 28 December** (ea89dcb5). What was approved: `handover/underground/HANDOVER.md`.

**Settled, 31 December:** the 19 pieces that still come from the older sheet count as approved with the rooms ("rest have been approved already."). Nothing is left.

**Goal** Built underground halls: old stone, candles, dust.

**Read first** `scripts/world/dungeon_kit.gd`, `dungeons.gd` (`_dress_boss_chamber`, `_dress_grand_hall`, wall kinds `wall_arch`, `wall_torch`). `MODELS.md`: `torch_wall`, `shackles`, `chest`, `cage`, `floor_light`.

**Steps**
1. Wall pieces on the grid in layer 42: plain (3), arch, niche with bones, torch, pillar, door, grille, broken; low rims on the camera's side; floor slabs with worn middle, blood-free.
2. Sarcophagi, urns, candles in groups, webs, statues, chandelier on the floor, altar, throne of the boss.
3. Boss halls get a stage: a ring of light, the throne in the axis, darkness round it.
4. Every prop `kind` of crypts has a piece.

**Checks**
- 20 random crypt views: 90% critic PASS; reviewer PASS on 6.

---

### S5-13 Bog cave and swamp grotto
needs: S5-10, S5-02
owns: `tools/world3d/pieces/bog.py`, `assets/world3d/pieces/bo_*`, `data/world3d/pieces/bog.json`
size: L
gate: -

**Goal** Under the swamp: roots, slime, green light.

**Read first** `BogKit` and the kinds starting with `bog_` in `scripts/world/pois.gd` and `poi_manager.gd`, `Dungeons._build_swamp_cave_layout`.

**Steps**
1. Cave walls (S5-10) with the bog look: mud 37 and roots, dripping slime, glowing fungus, black pools with streaks, plank ways, skulls, the witch's cauldron (`st_cauldron`).
2. Entrance above ground: a mouth of roots with green light inside.
3. Boss place with its own light.

**Checks**
- As S5-12, for the bog cave and the grotto.

---

### S5-14 The corrupted oasis below
> **Set aside by the owner, 29 December: the whole dungeon is being rethought. Do not work on it.** On 31 December: "Another agent is working on this, leave it out."

needs: S5-10, S5-05
owns: `tools/world3d/pieces/corrupted.py`, `assets/world3d/pieces/cx_*`, `data/world3d/pieces/corrupted.json`
size: L
gate: -

**Goal** The desert dungeon and the wendigo's arena: red and violet light on black glass.

**Read first** `corrupted_oasis` in `data/dungeons.json`, `Dungeons._build_corrupted_oasis_layout`, `reference_art/desert_dungeon/`, `Lighting` style value.

**Steps**
1. Sandstone halls half swallowed by black crystal; cracks that pulse (glow C), floating shards, sand falling through the ceiling in light shafts.
2. The arena: round, one huge light behind the boss; claw marks and ground cracks when it strikes (hook for S5-22).

**Checks**
- As S5-12, plus a recording of the boss fight (`--start=wendigo_boss`).

---

### S5-15 Graveyards
needs: S4-14, S1-23
owns: `tools/world3d/pieces/graveyard.py`, `assets/world3d/pieces/gy_*`, `data/world3d/pieces/graveyard.json`, `scripts/world3d/poi_layer.gd`
size: L
gate: -

**Built ahead of its turn, approved, in `world3d` since 28 December** (ea89dcb5). What was approved: `handover/underground/HANDOVER.md`.

**Goal** A graveyard at midnight that makes you slow down.

**Read first** `scripts/world/cemetery_kit.gd` (its plan of rows, paths, buildings). `MODELS.md`: graveyard models.

**Steps**
1. `mausoleum`, `tomb_round`, `tomb_cross`, `fence_iron`, `fence_iron_gate`, `cage` from the owner; by script open graves, dead tree, crooked wooden crosses, candles, lantern of the gravedigger, crypt stairs, crows.
2. Ground mist always, moon shafts, one warm lantern against much blue: the split of the critic should be high here.
3. `PoiLayer`: makes the 3D side of all locations from the item signals of S2-01 (`PoiManager`); this task writes it for the next ones too.

**Checks**
- Day, dusk, night with mist; critic and reviewer PASS.

---

### S5-16 Forts, camps and small places
needs: S5-15, S3-09
owns: `tools/world3d/pieces/camps.py`, `assets/world3d/pieces/ca_*`, `data/world3d/pieces/camps.json`, `scripts/world3d/poi_layer.gd`
size: L
gate: -

**Goal** Every location type of `data/pois.json` in the new look.

**Read first** `fort_kit.gd`, `camp_kit.gd`, `poi_manager.gd`. `MODELS.md`: `tent`, `campfire_lit`, `campfire_out`, `chest`, `st_cooking_pot`, `wagon_empty`, `flag_market`.

**Steps**
1. Forts from the wall pieces of S3-09 in a ruined and a manned version: palisade, watch tower, weapon racks, banners.
2. Bandit and goblin camps: tents round a fire (rank 1), loot, cooking pot, cages, skull poles, lookout.
3. Shrines, standing stones, huts, ruins, hidden treasures: go through `types` in `data/pois.json` and tick off each one in the proof.

**Checks**
- One picture per type, day and night; critic and reviewer PASS; no `kind` without a piece for five seeds.

---

### S5-17 The hero's fields
needs: S4-04, S4-14
owns: `scripts/world3d/farm_layer.gd`, `tools/world3d/pieces/crops.py`, `assets/world3d/pieces/cp_*`, `data/world3d/pieces/crops.json`
size: M
gate: -

**Set aside, the owner's own work:** the crops are made again in a farming update (28 December); on 31 December: "Leave this." Don't touch the crops or their branches. The villages' fields (version 3) and the scarecrow are approved and in.

**Goal** You see your farm grow.

**Read first** `scripts/economy/farming.gd`, `data/farming.json`, `scripts/world/farm_view.gd` (`_state_key`, `rebuild`).

**Steps**
1. Every crop in five stages (sprout, young, grown, ripe, cut), ripe ones with a clear colour; fruit trees (apple, peach, date palm, banana) with blossom, fruit and bare states, 2 x 2 cells.
2. Beds with furrows, wet after watering; scarecrow, tools, basket. Harvest shows the plant bend and the fruit fly to the hero.
3. Rebuild only cells that changed.

**Checks**
- `--house=log_cabin --farm=1|trees|desert`: pictures of all stages; farming tests pass.

---

### S5-18 The hero's land
needs: S5-17
owns: `scripts/world3d/land_layer.gd`, `data/world3d/pieces/land.json`
size: M
gate: -

**Waits for the owner** with the hero's homes (S5-20): "I want to revisit this system later."

**Goal** A place that is yours at first sight.

**Read first** `scripts/economy/land.gd` (`fence_cells`, `gate`, `lay_fence`). The rule in `CLAUDE.md` about short grass and the garden well.

**Steps**
1. `fence_wood` round the lot with corner posts and a gate with a lantern and the hero's sign; it grows with the land. Better fences with better homes (stone wall, hedge, iron).
2. Short lawn, path from gate to door, garden well, flower bed, `wood_pile`, bench under a tree, horse post, message box.
3. A light plan for the lot: window, gate lantern, well lamp.

**Checks**
- Smallest and largest lot in grass, sand and wood; land tests pass.

---

### S5-19 Furniture you can buy
needs: S1-23, S4-14
owns: `scripts/world3d/home_furniture.gd`, `tools/world3d/pieces/home.py`, `assets/world3d/pieces/ho_*`, `data/world3d/pieces/home.json`
size: L
gate: -

**Goal** Every piece in the furniture list of `data/housing.json` as a 3D piece, worth its price.

**Read first** `Housing.furniture_list`, `_furnish_inside`, `sync_props`, `piece` sizes. `MODELS.md`: beds, tables, shelves, chests, stations, trophies.

**Steps**
1. Match the list with the owner's models; make the rest by script. Three quality looks by tint and trim where the game has tiers.
2. Placed pieces are lit by the home's probes and by the light grid; a bought lamp is a real lamp in the grid.
3. Trophies (fish, `skull_mounted`) on the walls, chests that open.

**Checks**
- Sheet of all pieces with names; `tools/sim_house.gd -- --hours=3 --seed=7` runs clean.

---

### S5-20 The first three homes
needs: S5-19, S5-18
owns: `data/housing.json`, `data/land.json`, `scripts/economy/land.gd`, `scripts/economy/housing.gd`, `scripts/core/save_game.gd`, `data/world3d/kit/homes.json`, `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `tests/test_w3_homes.gd`
size: L
gate: -

**Made and shut (31 December).** All six homes are approved, modelled as finished sets (`home_cottage`, `home_log_cabin`, `home_stone_house`, `home_villa`, `home_tower`, `home_keep`) and have their final light; `waits` stays True. The owner: "For the heros buildings, don't bother with variations and only do a light bake. I want to revisit this system later." So the rest of this task (sizes in `data/housing.json`, lots, furniture, old saves) waits until the owner brings it up. Tower and keep have two floors to walk in.

**Goal** Cottage, log cabin and stone house, bigger, with rooms the player furnishes.

**Read first** `SETS.md`, the hero's homes. `data/housing.json` (`size`, `stories`, `station_slots`), `Housing.choose_site`, `Land.needed`, `Land.first_size` (18 x 18 today).

**Steps**
1. New sizes in `data/housing.json` from `SETS.md`; `Land` works out the larger lots by itself: check that the first lot grows to about 22 x 22 and what that does to the price; keep the total price of land and house within 10% of today.
2. From the kit (S2-27) in the styles they have today (timber, log, fieldstone), **without** movable furniture: only hearth, walls, stairs, built-in shelves, and three or four new pieces of their own (a carved door, a trophy place, a kitchen with oven). Free cells are places for bought pieces (`Housing.indoor_spots`).
3. A save step (next `SaveGame.VERSION`): owned homes change to the new size; the land grows for free if it must; furniture keeps its place or moves to a free one; nothing is lost.
4. Building the house shows three steps: frame, walls, roof.

**Checks**
- `check_house.py` HOUSE PASS for each, smooth and blocky; tests of land and housing pass; a save with each home loads with all furniture.

---

### S5-21 Villa, tower and keep
needs: S5-20
owns: `tools/world3d/sets/home_villa.py`, `data/world3d/sets/home_villa.json`, `assets/world3d/sets/home_villa/*`, `tools/world3d/kit/*`, `assets/world3d/kit/*`, `data/world3d/kit.json`, `data/world3d/kit/homes.json`
size: XL
gate: -

**Made and shut (31 December).** All six homes are approved, modelled as finished sets (`home_cottage`, `home_log_cabin`, `home_stone_house`, `home_villa`, `home_tower`, `home_keep`) and have their final light; `waits` stays True. The owner: "For the heros buildings, don't bother with variations and only do a light bake. I want to revisit this system later." So the rest of this task (sizes in `data/housing.json`, lots, furniture, old saves) waits until the owner brings it up. Tower and keep have two floors to walk in.

**Goal** The three homes worth dreaming of.

**Read first** As S5-20.

**Steps**
1. `home_villa` is a finished set (villas are finished ones, owner 2026-12-25) by the recipe of `GUIDE.md` 7, without movable furniture. Tower and keep come from the kit in castle stone, as S5-20, with new pieces. The tower is round: `solid` is a circle of cells, walls are made of curved kit pieces, stairs run along the wall; four floors as today that open one by one (names `up2_in_*`, `up3_in_*` in `GUIDE.md` 3.5).
2. The keep has three floors as today, battlements the hero can walk on, a banner in his colour, a hall for trophies.

**Checks**
- As S5-20.

---

### S5-22 Blows and spells
needs: S4-14
owns: `scripts/world3d/combat_fx.gd`, `shaders/world3d/spell_*.gdshader`, `assets/world3d/fx/sp_*`, `data/world3d/spells3d.json`, `data/spells.json`
size: L
gate: owner

**Done, 31 December:** all twelve spells are approved and in (c8110db6, 2260a0fb). Teleport is called Blink. Heal does not grow with Magery ("Leave it for now."). The reviews word for word: `handover/2027-01-01/OWNER_ANSWERS.md`.

**The owner's specification, 30 December 2026, word for word.** It replaces the earlier steps of this task.

> Let's reduce spells to just these for now.
>
> Fireball: uses current fireball animation.
> Lightning: uses the current lightning from sky animation.
> Flamestrike: new - a fire whipping animation that attacks enemies in an horizontal arc.
> Frost Nova: uses current ice ring animation.
> Chain lightning: fires a single bolt of lightning from hands at enemies.
> Frost wave: launches a blue icey wave towards enemies, freezing ground behind it.
> Poison: launch green poison gas cloud at enemy.
> Heal: uses current heal animation
> Cure: an orange version of heal animation.
> Mage armor: bubble
> Glow: a floating blue orb that emits light
> Teleport: create a new animation.
>
> For the spells that use an existing animation, improve the visual look of the animation. I want considerable effort going into making these look very visually striking.

**Goal** Twelve spells, each with a look of its own, and every one a lamp in the grid.

**Done on 31 December 2026.** All twelve have the owner's yes and are on GitHub: Lightning, Chain Lightning, Frost Nova, Poison, Heal, Cure and Mage Armour in their second version (commit c8110db), Flamestrike, Fireball, Blink, Frost Wave and Glow in their third, together with the cut to twelve. Each spell has a script of its own in `scripts/world3d/spells/` (`SpellShow`), its parts fly in one draw (`SpellMotes`), what gathers in the hand is `charge.gd`. The owner's changes on the way: "Rename teleport blink", no ground aura and no portal for it; Frost Nova "can be a ring of floating ice that shoots out from hero"; Mage Armour and Glow smaller; Fireball stays the earlier one, polished. Pictures and moving samples are made with `tools/world3d/spell_studio.gd`, the drawn parts with `tools/world3d/spell_textures.py`. Weak spots named to the owner and accepted: Frost Wave keeps one shape while it rolls; Fireball's burst looks a little flat. Not tested on a phone (S5-26). Open: whether Heal grows now that Greater Heal is out.

**What is on GitHub before the rework** (approved 29 December, merged as 98c949e8): 16 spells on seven effects of `CombatFx` (`SHOWN` says which game effect takes which look). A meteor and a blizzard are built too, but no spell uses them.

| Spell (id) | Today | Now asked |
|---|---|---|
| Fireball (`fireball`) | fire bolt | same animation, far more striking |
| Lightning (`lightning`) | bolt from the sky | same animation, far more striking |
| Frost Nova (`frost_nova`) | ice ring | same animation, far more striking |
| Heal (`heal`) | green and gold ribbons | same animation, far more striking |
| Mage Armour (`mage_armour`) | bubble | same animation, far more striking |
| Cure (`cure`) | the same green as Heal | the Heal animation in orange, far more striking |
| Flamestrike (`flamestroke`) | fire column | **new:** a whip of fire that hits foes in a horizontal arc |
| Chain Lightning (`chain_lightning`) | one strike from the sky per foe | **new:** one single bolt from the hands at the foes |
| Frost Wave (no id yet) | not in the game | **new spell:** a blue wave of ice towards the foes that freezes the ground behind it |
| Poison (`poison`) | fire column in green | **new:** a green cloud of gas thrown at the foe |
| Glow (`glow`) | flat green orb of the 2D game | **new:** a floating blue orb that gives light |
| Teleport (`teleport`, now Blink, `blink`) | flat flash of the 2D game | **new** animation |

**Out for now, in a way that lets them come back:** Lightning Bolt (`lightning_bolt`), Hex (`hex`), Knock Back (`knock_back`), Flame Wall (`flame_wall`), Greater Heal (`greater_heal`).

**Read first** `data/spells.json`, `scripts/magic/spells.gd`, `scripts/magic/spell_fx.gd`, `CombatFx`, `handover/effects_weather/HANDOVER.md` (how the seven effects are made).

**Steps**
1. Cut the list to the twelve. Look at everything that names a spell: scrolls that drop, spells a saved hero already knows, the hero's choice in a fight, the Spells tab, tests. A saved hero who knows a spell that is out must load without a fault.
2. Frost Wave needs rules of its own (Magery, mana, damage, freezing): take them from the spells there are and show the owner the numbers. Flamestrike hits in an arc and Chain Lightning with one bolt: say what that changes in a fight.
3. Make the six new looks, then the better look of the other six. Each has a bright core, a shape, a trail, a mark on the ground where it fits, and a lamp that flares and dies.
4. At most three full-size effects at once; more are drawn small. Monsters' bolts (the fire bolt in other colours) keep working.
5. Show the owner one 1080x1920 picture for each spell, six and six, with an honest score. Nothing goes on GitHub before the yes.
6. After the yes: the full tests, the push, `docs/design.md` 5.2.

**Still valid from before:** no summon, no melee attack animations and no weapon trails (owner, 29 December). Hit sparks, dust and a small screen shake are built in `CombatFx`; the owner said of the melee effects "those come later". Damage numbers stay 2D.

**Checks**
- Every spell at its brightest moment, by day and at night: the owner's yes. `tests/test_w3_combat_fx.gd` and the magic tests pass, no lamp is left behind. A boss fight on the phone within budget: S5-26.

---

### S5-23 The hero's own light and traces
needs: S4-14
owns: `scripts/world3d/hero_fx.gd`, `scripts/world3d/actor_3d.gd`
size: M
gate: -

**Goal** The hero belongs to the world in every situation.

**Read first** `hero.gd` where `Lighting.add` is called (own light, torch, trinket, glow, weapon). `TorchFlame`, `SpellAura`, `FoundFlourish`, `ItemPopup`.

**Steps**
1. Torch in the hand with flame, embers and grid lamp; glowing weapon, trinket and wisp as small lamps; level-up light; ghost look after death.
2. Footprints in sand, mud and snow; dust when running; wet feet; leaves kicked up; ripples in water.
3. Found things shine on the ground until they are picked up.

**Checks**
- One picture per case (12), reviewer PASS.

---

### S5-24 Every pose in the right place
needs: S5-20, S3-05
owns: `scripts/world3d/actor_rig.gd`, `data/world3d/poses.json`
size: L
gate: -

**Goal** No floating, no hands in the air, at any station, seat, bed, horse or boat.

**Read first** `Hero.piece_stand`, `_hold_hammer`, `_apply_sit_pose`, `sleep_figure.gd`, the clips in `assets/hero3d/anim_f.glb` and `anim_m.glb`.

**Steps**
1. List every activity of the hero and the townsfolk with its place, clip and tool, melee attacks left out (the owner took their animations out of the plan, 29 December). Missing clips go on a list for the owner (they make the animations) with the best stand-in meanwhile.
2. `poses.json`: per station and seat the exact standing point, turn, height and hand target; small corrections with two-bone reach for hands on hammer, spindle, rod, reins.
3. A test walk visits every station in one run and takes a close picture of each.

**Checks**
- The sheet of all activities, male and female: reviewer PASS on each, or the clip is on the owner's list.

---

### S5-25 Watch mode
needs: S4-14, S3-35, S4-10
owns: `scripts/world3d/watch_mode.gd`, `scripts/ui/hud.gd`, `data/world3d/watch.json`
size: M
gate: -

**Closed 30 December** ("Approved: 11. Watch mode"). The owner's words change steps 1 and 3: "I don't want the zoom part and I don't want the camera icon". After 40 seconds, or from the eye button, buttons and names fade; the camera never zooms and no picture is saved.

**Goal** An idle game you leave open because it is beautiful.

**Read first** `index.html`, watch mode. `GUIDE.md` 6.1.

**Steps**
1. After 40 s without a touch (or from a button) the HUD fades to a thin line; the camera composes: the hero at a third of the picture, the focal light at another, slow easing (at most 0.6 units a second), a little zoom between 1.0 and 1.8 by scene (close when he works or sits by the fire, wide when he travels).
2. 30 frames a second in this mode, light grid at 20: the phone stays cool.
3. A tap brings everything back at once. A small "photo" button saves the picture without the HUD.
4. Settings: on, off, after how long.

**Checks**
- Ten minutes of watching: 20 pictures at random moments, critic PASS for 16. Heat and battery on the phone against normal play in `measurements.md`.

---

### S5-26 Older phones and the size of the game
needs: S4-14
owns: `data/world3d/quality.json`, `scripts/world3d/quality_3d.gd`, `export_presets.cfg`, `docs/plans/world_rebuild/measurements.md`
size: L
gate: -

**Owner, 28 December:** "close phase 2 and move speed to the end". This task now also holds what S2-40 (room on the phone), S2-22 (the street on the phone) and S3-33 (the town on the phone) left open. Start from the last Pixel 8 run at Medium in `measurements.md`: 17 to 21 frames a second, the goal is 30 steady; the app's speed test (`StreetTest`) lists what each part costs. 
**Started ahead of the end, 30 December** ("Yes, start on 1 to 4"), for what every town shares: 1. simpler people and stalls far away, fewer parts to draw; 2. fewer and simpler shadows; 3. people out of view think and move less often; 4. smaller textures where nobody sees it. A saving nobody can see goes on GitHub after the full tests; anything that looks different is shown to the owner first. The buildings' share and 5., the phone test, come at the very end.

**Parts 1 to 4 are in** (31 December, c0547089; numbers in `measurements.md`): squares from 229,000 to 273,000 triangles down to 164,000 to 194,000. The table below is from before. **Left, all at the end:** shadows of houses (`KitHouse._shade`) and of opened finished buildings (`SetNode`), simpler; the owner said "Yes do this", with pictures before and after first. Then graveyards, forts, far trees, crops, and the phone test.

**Known to be too heavy** (Medium; goal 180,000 triangles, 120 draws):

| Place | Triangles | Draws |
|---|---|---|
| Graveyard | 685,000 to 744,000 | |
| Forts | up to 335,000 | 227 |
| Market square | 229,000 to 273,000 | 138 to 167 |
| Mountain beside a mine (seed 4242, cell 736,58) | 263,511 | |
| Yards at night | up to 256,010 | 159 |
| A full tavern in a village | 218,000 | 168 |
| Castle quarter, gate at night | 212,746 | |
| Waterfalls (not on GitHub yet) | 167,000 to 203,000 | 98 to 125 |
| Oases | 169,000 to 181,000 | |

Also: opened castles (94,000 triangles inside), crypt rooms (154 to 207 draws), rails in mines without a light version, streets at dusk, parts of the four taverns with up to 158 surfaces (`tools/world3d/one_surface.py`), a chunk at the coast that takes about twice as long to build. Nothing made on 29 and 30 December has been on a phone. Watch mode: heat and battery.

**Goal** Low and Medium are a good game too, and the download is as small as it can be.

**Read first** `GUIDE.md` 8.4, 8.5. All measurements so far.

**Steps**
1. Ask the owner for an older phone (five or six years). Without one say so in the proof and use the weakest device at hand.
2. Measure Low, Med-Low, Med in the worst places of each biome. Cut in this order: grass, mist, second ground scale, MSAA, people's detail, prop count. Never the stored light.
3. Textures for weak phones: the import makes smaller sizes; load them one mipmap down on Low (`texture mipmap limit` per step) and compare memory.
4. Size (table in `GUIDE.md` 8.4): list the 30 largest files of the build. In this order, each with a before and after picture: (a) light pictures of halls at 1024 instead of 1536 (about 80 MB); (b) `meshes/generate_lods` and `meshes/create_shadow_meshes` off in the import of sets (22% smaller, measured on the test room: about 45 MB; the camera's distance never changes, so the spare levels are hardly used; check the shadow pass time); (c) base parts shared by the front and back plan (perhaps 30 MB). Vertices are compressed on import already. Pictures as lossy WebP would be smaller in the file but take four to eight times the memory on the phone: not for light pictures.
5. The store's limit for a first download is 200 MB for the main part: plan with the coordinator what goes into extra packs (biomes, dungeons) and how the game asks for them. Building that delivery is a task of its own, only after the owner's yes.

**Checks**
- 30 steady on the oldest phone at hand on its own step; the size table before and after.

---

### S5-37 Fish in every water
needs: S5-08, S5-09
owns: `scripts/world3d/fish_life.gd`, `assets/world3d/fish/*`, `data/fishing.json`, `tools/world3d/fish/*`
size: XL
gate: owner

**The owner, 1 January 2027 (local time), word for word:** "Also include tasks for ocean which is to remodel all fish better and add fish to rivers, streams, swamps, ponds lakes and ocean shorelines, and oasis and any other water I missed."

**Goal** Every fish of the game is a fine model, and every water has living fish in it.

**Read first** `data/fishing.json` (30 kinds and where each is caught), S5-09 as built (`Fishing3D`), S5-08 and S4-07 (the waters), the asset list (`asset_list.py --find fish`).

**Steps**
1. One sample first: one fish as a model in the hand and as a shoal in one water, by day, as a short loop. Nothing spreads before the owner's yes.
2. All 30 kinds of `data/fishing.json` as models: caught, in the bag's picture, and light ones for the shoals.
3. Living fish in every water: river, stream, swamp, pond, lake, sea shore, oasis, harbour, pool of a waterfall, water in caves, open sea. Each water has the kinds that are caught there. They swim under the surface, keep off the hero and his float, and now and then one jumps. Only to be looked at: the rules of fishing stay.
4. They cost no more than 3,000 triangles and 2 draws in a view at Medium.

**Checks**
- One picture of each kind of water, a loop of a shoal, the owner's yes. Fishing tests pass. A test counts that every kind has a model and every water has fish.

---

### S5-38 Calm animals to hunt
needs: S5-10
owns: `scripts/world3d/game_animals.gd`, `assets/world3d/animals/*`, `data/monsters.json`, `tests/test_w3_game_animals.gd`
size: XL
gate: owner

**The owner, 1 January 2027 (local time), word for word:** first "Skip birds and deer.", then, which replaces it: "You can add back in the deer and bird's, and also add moose for swamps and oryx for desert. These are huntable, non aggressive animals." Then, which settles the kinds: "Do wild turkeys for meadows, duck as suggested in swamps and vultures in deserts." and "Actually do goats in desert not oryx".

**Goal** Deer; moose and ducks in the swamps; wild turkeys in the meadows; goats and vultures in the desert; all in 3D. They can be hunted, flee, and never attack.

**Read first** `data/monsters.json` (`deer` and `moose` are there as timid animals with flat pictures; goats, turkeys, ducks and vultures are new). No oryx, the rule in `CLAUDE.md` that timid animals are hunted with a bow only, the horse (`scripts/hero/horse_3d.gd`) as the way a rigged animal is done here.

**Steps**
1. One sample first: the deer, standing, grazing and running, as a short loop at the game's speed.
2. Then moose and ducks (swamps), goats and vultures (desert), wild turkeys (meadows). The birds stand on the ground or swim and fly up when somebody comes near.
3. The new kinds get rows of their own in the game's data: where they live, what they give, how far they see. Put the numbers to the owner.

**Checks**
- The owner's yes to each animal. Tests: none of them ever attacks; each is found in its country; the hunt works to the end.

---

### S5-39 A new show for a rare find
needs: S5-23
owns: `scripts/hero/found_flourish.gd`, `scripts/world3d/found_show.gd`
size: M
gate: owner

**The owner, 1 January 2027 (local time), word for word:** "Yes leave it out, but let's rework the rare item find animation." (Left out for good: things on the ground that shine.)

**Goal** The moment of a rare find looks like one in a finished 3D game.

**Read first** `scripts/hero/found_flourish.gd` (a flash, sparkles and the item over the hero, flat) and who calls it; the spells (`scripts/world3d/spells/`) for light and motes.

**Steps**
1. One sample first as a short loop at the game's speed, for one ore and one caught trophy: the item itself in 3D, its light on the hero and the ground.
2. After the yes every rare find uses it, in the colour of the find. The flat one leaves.

**Checks**
- The owner's yes. No lamp is left behind; the tests of finds pass.

---

### S5-27 The old art leaves
needs: S5-03, S5-36, S5-05, S5-07, S5-08, S5-09, S5-11, S5-12, S5-13, S5-14, S5-16, S5-21, S5-22, S5-23, S5-24
owns: `scripts/world/*`, `assets/rendered/*`, `tools/blender/*`, `tests/*`, `CLAUDE.md`, `scripts/world3d/stand_ins.gd`
size: L
gate: owner

**Goal** One world, one renderer, less to look after.

**Read first** `--standins=1` over the whole world. `Grep` for every class that only draws.

**Steps**
1. `--standins=1` must list nothing in 200 random places of all kinds. What is left is made first.
2. Make a list of files that only served the old view (sheets, kits, their scripts, tests, tools) and of files that look like it but are still used (icons, HUD, menus, cards for creatures without a model, map colours). Show the owner the list with sizes and ask before deleting anything.
3. After the yes: tag the last state (`git tag old-view-last`), then delete in small commits, each with a passing check: view code, sheets, tests, tools.
4. Remove the setting for the old view. Update `CLAUDE.md`, `docs/design.md`, `docs/roadmap.md`, `CREDITS.md`.

**Checks**
- `check.ps1 -Full` passes. The build starts and is smaller by the size of the list.

---

### S5-28 The whole world is judged
needs: S5-27, S5-25, S5-26, S5-15, S5-10, S5-37, S5-38, S5-39
owns: `docs/plans/world_rebuild/critic_world.md`, `data/world3d/shots.json`
size: L
gate: -

**Goal** Nothing ugly anywhere.

**Read first** Task S3-34.

**Steps**
1. `--random=400` over all biomes, dungeons, locations and interiors, five seeds, all hours and weathers. Rounds as in S3-34.
2. Two hours of a hero living alone (`tools/sim_life.gd` style, but with the view on), a picture every minute: look at all 120 on sheets.
3. All tests, both long simulations, memory after two hours, start-up time.

**Checks**
- 92% critic PASS; reviewers at most one bad in 24; no error in the log; memory flat over two hours.

---

### S5-29 Release
needs: S5-28
owns: `docs/roadmap.md`, `docs/plans/world_rebuild/measurements.md`, `README.md`
size: M
gate: owner

**Goal** The owner holds the finished game.

**Read first** `GUIDE.md` 10.

**Steps**
1. Full check on `main`. Android build for release, installed on the owner's phone.
2. Send: 16 pictures of the world, a two-minute recording, all measurements against the targets, what was left out and why.
3. After the yes: tag the version; push only if the owner says so. Close the board.

**Checks**
- The owner's words stand in `GUIDE.md` 1. `board.py list --state open` prints nothing.
