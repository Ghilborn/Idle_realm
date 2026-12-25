# The owner's models

91 finished 3D models that the owner made with TRELLIS. **They are the first choice for every piece of furniture, station, prop and decoration.** Model something by script only when there is nothing here that fits, and say so in your proof.

- Where: `A:/IdleRealm/3d assets/Google Colab Assets/Outputs/` (sources), `Inputs/` (the pictures they came from). All 91 are on `main` and `world3d` since 2026-12-25 (the two palms as zips: `W3_MODELS=<folder with Desert/Palm Tree 1.glb>`). The light copies of all are ready in `tools/world3d/models_light/all.blend` with their pictures in `assets/world3d/library/models_{in,out,big}*`: nobody has to convert them again.
- Overview from the game's angle: `models.png` in this folder. 12 to a row, in the order of the tables below, without the two palms.
- They are far too heavy as they are (20,000 to 6.5 million triangles). `reference/model_in.py` turns each into a light copy that looks the same, in 2 to 10 seconds. `reference/proof/models_heavy_and_light.png` shows four of them, heavy behind, light in front.
- `reference/library_models.py` packs their pictures into three shared arrays, so a whole room of them costs one or two draw calls. `reference/proof/room_night.png` and `room_day.png`: 14 of them, 47 copies, in a test room in Godot with stored light: 24,440 triangles, 4 draw calls.

```bash
A:/Tools/blender/blender.exe -b --python tools/world3d/model_in.py -- "<source>.glb" build/world3d/models chair --height=0.95 --tris=600 --tile=256 --turn=-90
```

## What was learned (2026-12-23)

| Kind | What works |
|---|---|
| Solid things (chairs, tables, chests, stations, stone) | 250 to 1,800 triangles, one 512 tile, small ones 256. No visible loss |
| Cloth roofs, stalls full of goods | 2,500 triangles tear holes. 9,000 triangles and a 1024 tile are right |
| Spiky plants (Joshua tree) | 3,000 falls apart; 14,000 and a 1024 tile work. For many copies make the plant with the tree maker (S2-14) instead, with this model as the example |
| Palms | 6.5 million triangles and no picture: `--paint=palm` gives a brown trunk and green leaves. Three minutes and 7 GB each, alone |
| Goods without a stall | `--sheets=drop` takes away the flat slabs that TRELLIS leaves lying about |
| Dark slab under the model | Cut with `--floor=0.02` to `0.05`; written into the table where seen |
| Lying down | The two mine rails stand upright in the file: `--tilt=90` |
| Painted fire | Hearths, torches and campfires have painted flames. Put a real `flame` effect in front and the lamp in the set |
| `MODEL POOR` | More triangles than asked for (raise `--tris` by a third) or a badly used tile (raise `--tile`) |

"Front" is the side a model shows at `--turn=0`: S = towards the street, already right; E = needs `--turn=-90`. A question mark means: look at the sheet and set it.

**Done on 2026-12-25 (S1-23):** all 91 pass. Fronts set on the sheet: enchanter, scribe, spinning wheel, chest turned; both wagons have their shafts to the street. More triangles than the table says: `st_enchanter` 2,600, `wagon_empty` 6,000, `wagon_full` 6,500, `rock_debris` 2,400, `cage` 2,700, `campfire_lit` 2,200, `cactus_barrel` 5,000 (the exact numbers are in `tools/world3d/models.json`). `stall_a_goods` lies on the floor as a spread of goods, 2.2 long, without its stall. `rail_*` are laid flat.

## Rules

1. Real size comes from the table, measured against a person of 1.65. Never scale a model to fill a cell.
2. Pieces with a fixed place (bar, hearth, tables, booths, beds, stations, shelves, wall decoration, chairs) are part of the set and get stored light. Small loose things (mugs, plates, food, bottles) are props at slots with probe light, so they can change.
3. The same model beside itself: turn it, or tint it by up to 12%. Three equal chairs in a row are fine in a tavern; three equal bookshelves are not.
4. The order of ids in `tools/world3d/models.json` never changes; new ones go to the end. Baked sets remember layer numbers.
5. A model that looks wrong beside our own walls and floors is corrected with its tint, not by changing the source.
6. TRELLIS is MIT licensed and the pictures are the owner's. Add one line to `CREDITS.md` for the whole group in task S1-19 (ask the owner where the input pictures came from if it is not written there).

## Indoor: array `models_in`, 512 a tile

| Source (Outputs/...) | Id | Real size | Triangles | Tile | Front | Use |
|---|---|---|---|---|---|---|
| Tavern/Tavern Fireplace | `fireplace` | height 2.3 | 1800 | 512 | S | every hearth with a chimney breast |
| Tavern/Bar Counter Straight 1x1 | `bar_straight` | height 1.1 | 1200 | 512 | E | `bar_counter`, shop counters |
| Tavern/Bar Counter Corner - 1x1 | `bar_corner` | height 1.1 | 1200 | 512 | ? | bar ends and turns |
| Tavern/Tavern Booth | `booth` | height 1.1 | 1400 | 512 | S | booths |
| Tavern/Round Table 2x2 | `table_round` | height 0.8 | 900 | 512 | any | taverns, halls, villas |
| Tavern/Round Gambling Table 2x2 | `table_gambling` | height 0.8 | 1600 | 512 | any | taverns, fighting pit, barracks |
| Tavern/Bed | `bed` | height 1.15 | 1400 | 512 | S | every bed |
| Tavern/Bookshelf | `bookshelf` | height 1.9 | 1200 | 512 | S | scribe, guilds, villas, homes |
| Tavern/Wall Shelf - Bottles Books | `shelf_bottles` | height 0.9 | 1500 | 512 | S | back bar, alchemist, kitchens |
| Tavern/Wall Shelf - Keys Herbs | `shelf_herbs` | height 0.9 | 1500 | 512 | S | inns, healer, kitchens |
| Tavern/Wall Shelf | `shelf_plain` | height 0.7 | 500 | 512 | S | shops, with our own goods on it |
| Stations/Alchemist Station (Clean up floor) - 2x1 | `st_alchemist` | long 1.9 | 1800 | 512 | S, floor 0.03 | `alchemist_table` |
| Stations/Cauldron Station - 1x1 | `st_cauldron` | height 1.5 | 1600 | 512 | S | cauldron |
| Stations/Cooking Pot (Clean up floor) - 1x1 | `st_cooking_pot` | height 1.3 | 1200 | 512 | any, floor 0.03 | cooking spot, camps |
| Stations/Enchanters Station - 2x1 | `st_enchanter` | long 1.9 | 1800 | 512 | S | mages' guild |
| Stations/Fletchers Station - 2x1 | `st_fletcher` | long 1.9 | 1800 | 512 | S | bowyer, rangers' guild |
| Stations/Forge - 2x1 | `st_forge` | height 2.2 | 1800 | 512 | E | forge |
| Stations/Loom Station - 2x1 | `st_loom` | height 1.6 | 1800 | 512 | S | tailor |
| Stations/Scribes Station - 2x1 | `st_scribe` | long 1.8 | 1800 | 512 | S | scribe, bank ledger desk |
| Stations/Smelter - 2x1 | `st_smelter` | height 1.7 | 1800 | 512 | S, floor 0.03 | every smithy |
| Stations/Spinning Wheel Station - 1x1 | `st_spinning` | height 1.3 | 1400 | 512 | ? | tailor |
| Stations/Training Dummy - 1x1 | `training_dummy` | height 1.7 | 1200 | 512 | ? | warriors' guild, barracks |
| Stations/Archery Target Station - 1x1 | `archery_target` | height 1.6 | 900 | 512 | S, floor 0.03 | rangers' guild, bowyer |
| Misc/Treasure Chest | `chest` | long 0.95 | 700 | 512 | ? | chests, vaults, dungeons |
| Tavern/Wooden Chair | `chair` | height 0.95 | 600 | 256 | E | chairs |
| Tavern/Bar Stool | `stool` | height 0.75 | 400 | 256 | any | stools |
| Tavern/Glass Mug - Empty | `mug_empty` | height 0.2 | 250 | 256 | any | prop |
| Tavern/Glass Mug - Full | `mug_full` | height 0.2 | 250 | 256 | any | prop |
| Tavern/Wooden Plate | `plate` | long 0.35 | 150 | 256 | any | prop |
| Tavern/Pork Chop Plate | `plate_pork` | long 0.38 | 400 | 256 | any | prop |
| Tavern/Roast Chicken Plate | `plate_chicken` | long 0.45 | 700 | 256 | any | prop |
| Tavern/Roast Pig Platter | `platter_pig` | long 0.7 | 700 | 256 | any | prop, feasts |
| Tavern/Wicker Wine Bottle | `bottle_wicker` | height 0.4 | 300 | 256 | any | prop |
| Tavern/Carpet | `carpet` | long 3.0 | 60 | 256 | any | rugs, tinted |
| Tavern/Indoor Floor Light | `floor_light` | height 1.8 | 900 | 256 | any | candle stands (lamp B) |
| Tavern/Mounted Skull | `skull_mounted` | height 0.7 | 500 | 256 | S | walls |
| Tavern/Portrait Nobleman | `portrait_man` | height 0.8 | 200 | 256 | S | walls |
| Tavern/Portrait Noblewoman | `portrait_woman` | height 0.8 | 200 | 256 | S | walls |
| Tavern/Shield Crossed Swords | `shield_swords` | height 1.0 | 500 | 256 | ? | walls |
| Tavern/Wall Clock | `clock` | height 0.8 | 400 | 256 | ? | inns, bank, villas |
| Tavern/Wall Lantern | `lantern_wall` | height 0.6 | 500 | 256 | S | every wall lantern (lamp B) |
| Tavern/Wall Shackles Keys | `shackles` | height 0.6 | 300 | 256 | ? | jail, dungeons |
| Tavern/Wall Tapestry | `tapestry` | height 1.4 | 400 | 256 | S | halls, inns |
| Tavern/Wall Torch | `torch_wall` | height 0.7 | 300 | 256 | ? | castles, jail, dungeons (lamp A) |

## Outdoor: array `models_out`, 512 a tile

| Source | Id | Real size | Triangles | Tile | Notes and use |
|---|---|---|---|---|---|
| Farm/Feeding Trough | `trough_feed` | long 1.6 | 600 | 512 | farms, stables |
| Farm/Water Trough | `trough_water` | long 1.6 | 700 | 512 | farms, stables, inns |
| Farm/Hay Bale | `hay_bale` | long 1.0 | 500 | 512 | farms, stables |
| Farm/Hay Stack | `hay_stack` | height 2.2 | 1200 | 512 | fields |
| Farm/Wood Fence | `fence_wood` | long 1.6 | 400 | 256 | fields and the hero's land |
| Farm/Wood Pile | `wood_pile` | long 1.3 | 900 | 512 | every house and camp |
| Farm/Windmill Blades | `mill_blades` | long 6.5 | 1200 | 512 | turns slowly on the tower |
| Graveyard/Cage | `cage` | height 2.0 | 1800 | 512 | graveyard, camps, jail |
| Graveyard/Fence | `fence_iron` | long 2.0 | 900 | 512 | graveyard, manors |
| Graveyard/Fence2 | `fence_iron_gate` | long 2.6 | 1200 | 512 | its box is square: check for stray bits |
| Graveyard/Tombstone | `tomb_round` | height 1.2 | 500 | 512 | graveyard |
| Graveyard/Tombstone2 | `tomb_cross` | height 1.6 | 600 | 512 | graveyard |
| Market/Market Banner Flag | `flag_market` | height 3.2 | 400 | 256 | waves in the wind |
| Outdoor Decorations/Outdoor Street Light | `street_light` | height 2.9 | 900 | 256 | every street lamp (lamp in the grid) |
| Outdoors/Lit Campfire | `campfire_lit` | long 1.2 | 1400 | 512 | camps; add `flame` |
| Outdoors/Unlit Campfire | `campfire_out` | long 1.2 | 900 | 512 | left camps |
| Docks/Fishing Net Pile | `net_pile` | long 1.2 | 900 | 512 | docks, shacks |
| Docks/Rope Bundle | `rope_bundle` | long 0.8 | 900 | 512 | docks, boats, mines |
| Beach/Shell, Shell2, Starfish | `shell_a`, `shell_b`, `starfish` | long 0.3 | 250 | 256 | beaches, 1.5 times real size so they can be seen |
| Desert/Barrel Cactus | `cactus_barrel` | height 0.8 | 1500 | 512 | desert |
| Desert/Cactus | `cactus_tall` | height 2.4 | 900 | 512 | desert |
| Desert/Desert Skull | `skull_desert` | long 0.9 | 800 | 512 | desert |
| Mine/Dirt Pile | `dirt_pile` | long 1.8 | 500 | 512 | mines, building sites |
| Mine/Rock Debris | `rock_debris` | long 1.6 | 900 | 512 | mines, caves, mountains |
| Mine/Rock Pile | `rock_pile_a` | long 1.6 | 600 | 512 | the same |
| Mine/Rock Pile 2 | `rock_pile_b` | long 1.6 | 700 | 512 | floor 0.05 |
| Mine/Wooden Mine Support Beam | `mine_beam` | height 2.6 | 500 | 512 | tunnels, mine mouths |
| Mines/Mine Cart | `mine_cart` | long 1.5 | 1500 | 512 | mines, mining towns |
| Mines/Mine Cart Straight | `rail_straight` | long 1.0 | 500 | 256 | is a rail, not a cart; tilt 90 |
| Mines/Mine Rail Turn | `rail_turn` | long 1.0 | 600 | 256 | tilt 90 |

## Large: array `models_big`, 1024 a tile (16 at most)

| Source | Id | Real size | Triangles | Notes and use |
|---|---|---|---|---|
| Market/Market Stall - Empty | `stall_a` | height 2.5 | 5000 | market |
| Market/Market Stall - Items | `stall_a_goods` | as it fits `stall_a` | 4000 | floor slab: cut |
| Market/Market Stall 2 - Empty | `stall_b` | long 2.6 | 4000 | market without a roof |
| Market/Market Stall 3 - Empty | `stall_c` | height 2.5 | 7000 | market |
| Market/Market Stall 3 - Full | `stall_c_full` | height 2.3 | 9000 | market, tested |
| Market/Market Stall 3 - Items | `stall_c_goods` | height 2.5 | 9000 | market |
| Farm/Windmill Tower | `mill_tower` | height 7.5 | 4000 | the landmark of farmland |
| Graveyard/Mausoleum | `mausoleum` | height 4.0 | 4500 | graveyard, crypt entrance |
| Outdoor Decorations/Town Message Board | `message_board` | height 2.3 | 2000 | every town square |
| Outdoors/Tent | `tent` | long 2.6 | 1500 | camps |
| Trade/Trade Wagon - Empty | `wagon_empty` | long 4.0 | 3500 | roads, trader's yard; check the front |
| Trade/Trade Wagon - Full | `wagon_full` | long 4.0 | 4000 | the same |
| Desert/Joshua Tree | `joshua` | height 3.2 | 14000 | a few near the camera only |
| Desert/Palm Tree 1, Palm Tree 2 | `palm_a`, `palm_b` | height 5.5 | 14000 | see above |

## Pictures without a model yet

In `Inputs/` but not in `Outputs/`: Desert: Fern, Prickly Pear. Market: Market Stall 2 - Front. Swamp: Bioluminescent Plant, Cat Tails, Mushroom Patch, Mushroom Tree 1, 2 and 3. Whenever the owner adds a model, the coordinator adds a line here and `model_in.py` does the rest.

## Wanted: what would help most

The owner makes models quickly. These are the pieces used most often in the plan that have no model. The plan does not wait for them: an agent makes a plain one by script, and a model replaces it later under the same id.

1. **Everywhere:** barrel, crate, sack pile, bucket and broom, well, wooden bench, hand cart, signpost, flower tub, laundry line.
2. **Homes and kitchens:** kitchen table with food, cradle, wardrobe, washstand, cupboard with crockery, tiled stove, bread oven.
3. **Shops:** shop counter with scales, rack of clothes, bolts of cloth, armour stand, weapon rack, jars and seed drawers, hanging hams, fish table.
4. **Trades:** anvil on a block, bellows, quench trough, carpenter's bench, potion bottles, trellis with a vine, flower box.
5. **Halls:** throne, banner stand, fire bowl, altar with candles, statue, chandelier, jail bars.
6. **Outdoors:** town fountain, rowing boat, fishing cog, crane, oak, birch, pine, willow, boulders, bush, stone bridge.
7. **Dungeons:** sarcophagus, stalagmite group, ore veins, brazier, spider web, crystal cluster.

Good source pictures: one object, plain background, seen from slightly above at an angle, soft even light, no cast shadow, no floor.
