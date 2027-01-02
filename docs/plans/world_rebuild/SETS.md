# The building sets

**How to make one: `BUILDINGS.md`**, which also lists what is approved and what is still to be made.

**No inns and no jeweler any more** (owner, 29 December 2026): `inn_coach`, `inn_corner` and `jeweler` below are not made, taverns have the beds. In the desert the style is settled (S5-30): courts, domes, lattice, striped shades, no stairs outside.

**What stands in towns now: the two tables in part 5, "Finished, with their final light" and "The further shapes", besides the taverns, castles, farmhouse, barns and stables (`BUILDINGS.md` 1).** Since 31 December 2026 every type of town building has approved finished sets. The rows of part 2 are the older briefs of December 23: a row whose name is not in those tables was never made, or was made as a house from the kit, which stands only where no finished set fits. In the desert only `desert_market` is still to be made (S5-32); the owner set the other desert sets and the desert shells aside.

The furniture, stations and decoration come from the owner's models first (`MODELS.md`). Each building has one bright focal light. Read `GUIDE.md` sections 5.1, 6 and 7 before making one.

## 1. Rules for every plan

- **Size** is frontage x depth in cells, walls included. The set decides its lot: the generator gives a building the lot its set needs, never the other way round.
- **A room must fit the phone.** Indoors the camera eases out until the room fits, at most to 22 cells of width plus depth. No single room may be larger than that (12 x 10 is the largest hall), and the focal light with its nearest seats should fit into 16 (9 x 7), the normal view. A bigger building is made of several rooms, each its own picture.
- **The outer row of cells is the wall row.** The drawn wall stands on its outer edge, 0.3 units thick. Along the north and west walls furniture stands *in* that row, against the wall; nobody walks there. Along the south and east walls that row holds only the low `stub` wall and the door.
- **Walking space.** Every cell path is at least one cell wide, two in front of the bar and between the door and the focal light. One cell stays free in front of every bench and counter.
- **Outline.** At least half the sets have a notch, bay, porch, tower, outside stair or lean-to. A plain box needs a reason.
- **Height.** Ground floor walls 2.6 in houses and trades, 3.2 in taverns, 4 to 6 in halls. The upper storey stands out 0.3 to 0.6 over the street where the style is timber.
- **Roof.** One dominant ridge (owner's rule: no second parallel ridge). Dormers, chimneys, a sag of 3 to 8 cm along the ridge, uneven eaves.
- **From outside** a set shows at night: one lit window or open door per 6 cells of frontage, one lantern by the door, smoke from the chimney of its hearth.
- **What must be inside** (rooms, furniture, stations, staff spots) comes from the type's entry in `data/settlement/building_types.json` and the owner's room rules (`GUIDE.md` 6.4). The table below gives the design, not the full parts list.
- **Open shop fronts, vines on walls and flower boxes are welcome** (owner, 2026-12-23; the older rule against them is gone). An open front still needs its low `stub` wall or counter, so the room stays readable.
- **Skins** change only the wall and roof layers, so one bake serves several materials: `plaster` (layer 0 or 1 over 8), `stone` (2), `castle` (3), `sandstone` (4), `adobe` (5, flat roofs only, so only on the desert sets and shells below), `log` (6), `brick` (7). **In the game since 31 December 2026: `adobe` only** (owner's picture 8), worn in desert towns by the three timber taverns: clay between the posts, and the floor boards joined to one smooth floor of clay on the same bake (`SetNode.wear`, `tools/world3d/join_floors.gd`; run that again after a new bake of such a set, a test asks for it). Look: `--set=tavern_gable --skin=adobe`. Logs, stone and brick are not worn: only the surface changes, not the shape, and the owner has approved none of them. **Next, on the owner's word of 31 December: adobe and sandstone for all houses of desert towns**, flat roof or not; steps and a tried patch: `handover/2027-01-01/parked/README.md`.

**Which skin where:** city by district (castle and guilds `castle` or `stone`, professions and market `plaster`, `stone`, `brick`, residential all three), villages and farms `log` and `plaster`, desert settlements `sandstone` and `adobe` with the desert sets and shells (until S5-36 is done: kit houses in sandstone and adobe, sets with the `sandstone` skin), mining towns `stone` and `log`.

## 2. The list

"Focus" is the one light the picture is built round. Letters in brackets are the stored-light group: A hearth-like fire, B lamps, C other colours. Task numbers say where the set is made.

### Taverns and inns (each with three dressings: poor, common, rich)

All of them, also the desert tavern: a small store room for casks and boxes, a bar closed on every side with a swinging door as high as the counter, booths tight in the corners, round and small tables in the middle (owner, 2026-12-24; `GUIDE.md` 6.4).

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `tavern_hearth` | 18 x 12 | 2 | Big stone hearth on the west wall (A), bar lamps (B) | The owner's picture of 2026-12-24: armchairs and a settle by the fire, two long tables, one big round table, three tables with four chairs, a booth in three corners and the turning stair in the fourth, bar along the north wall, kitchen and store room behind a half wall. Low walls under one big roof with dormers and a gable | Cooking pot over the fire, wall of lit bottles, beams with hanging mugs and herbs. The worked example is `tools/world3d/sets/tavern_hearth.py`; three guest rooms in the roof | S1-05 |
| `tavern_cellar` | 16 x 13 | 2 | Iron ring of candles over a sunken floor (B) and a corner oven (A) | Taproom two steps lower than the door, brick arches along the north wall, casks built into them, booths under the stairs | Low, dark, brick and copper; barrels as tables. The nearest to the Broken Barrel reference | S3-14 |
| `tavern_gallery` | 18 x 14 | 2 | Fire bowl in the middle of the hall (A) | Double-height hall 12 x 11, gallery round two sides seen from below, a small stage, bar on the west wall | Light rises through the smoke to the gallery; banners; musicians' corner | S3-14 |
| `tavern_garden` | 22 x 13 (17 x 13 until 2026-12-29) | 1 | Bread oven and bar lamps (A, B) | L-shaped: taproom on the west, open terrace with vines and string lanterns in the notch towards the street, as long as the house; the guest room at the east end behind the key desk | Half the seats are outside under lanterns. Used by towns at water and in the south | S3-14 |
| `tavern_gable` | 17 x 12 (T, 164 cells) | 2 | Stone hearth on the west wall (A), bar lamps (B) | Approved 2026-12-29. A wing along the back and a hall under one great gable to the street; three booths, a long table, two round tables; upstairs two guest rooms, a washroom and a landing |
| `tavern_corner` | 12 x 12 (L, 119 cells) | 2 | Stone hearth on the west wall (A), bar lamps (B) | Approved 2026-12-29. The small one: a hall with a tall gable, a lower wing to the east, a paved corner with a table between them; upstairs two guest rooms and a landing |
| `inn_coach` | 18 x 13 | 2 | Hearth with settles (A) | Taproom 10 x 9, reception desk with key board, wide coach arch at the east side, guest rooms above | Trunks, travelling cloaks, a painted map of the realm on the wall | S3-15 |
| `inn_corner` | 16 x 12 | 2 | Tiled stove (A) | Bay window at the street corner with the best table, kitchen north, guest rooms above | Boots drying round the stove, a cat on the window seat | S3-15 |

### Homes

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `house_cottage` | 8 x 7 | 1 | Cooking hearth (A) | One room, box bed in the back, porch in the south-east notch | Onions and pans over the fire, a child's toy cart | S3-16 |
| `house_jetty` | 9 x 8 | 2 | Hearth (A) | Upper storey stands out over the street on brackets | Laundry line, flower boxes under the windows | S3-16 |
| `house_gable` | 8 x 10 | 2 | Stove (A) | Narrow front, tall gable to the street, kitchen behind | A clerk's home: tidy, books, a clock-like astrolabe | S3-16 |
| `house_bay` | 10 x 8 | 2 | Table lamp in a bay (B) | Round bay at one corner | Sewing by the window, a cradle | S3-16 |
| `house_lean` | 9 x 8 | 1 and a loft | Hearth (A) | Lean-to workshop on the east side, ladder to the loft | Half-mended chair, tools, sleeping loft | S3-16 |
| `house_yard` | 11 x 9 | 1 | Hearth (A) | L round a small walled yard with a well and hens' coop | Yard lit by the kitchen window | S3-16 |
| `house_row` | 7 x 9 | 2 | Candle on a table (B) | Made to stand wall to wall with neighbours, no side windows | Steep stair, shelves to the ceiling | S3-16 |
| `house_long` | 12 x 8 | 1 | Long open hearth in the middle (A) | Low longhouse, thick roof almost to the ground, animals' end | Smoke hole with a shaft of light. Villages, cold hills | S3-16 |
| `shack_driftwood` | 6 x 5 | 1 | Oil lamp (B) | Crooked box of mixed planks, sailcloth roof patch | Nets, a hammock. Shores | S3-16 |
| `shack_lean` | 6 x 5 | 1 | Small brazier (A) | One slope of roof against a rock or wall | Pots catching drips | S3-16 |
| `shack_swamp` | 6 x 6 | 1 | Green glass lamp (C) | On stilts 0.6 high, three steps up | Drying frogs and roots, a mask | S3-16 |
| `villa_court` | 14 x 12 | 2 | Lamp over the courtyard fountain (B) | U round a small court open to the street | Tiles, citrus tree, reflected light from the basin | S3-17 |
| `villa_tower` | 12 x 11 | 2 | Marble fireplace (A) | Round stair tower at the north-west corner | Library wall, painted ceiling edge | S3-17 |
| `villa_terrace` | 13 x 11 | 2 | Chandelier (B) | Raised terrace with balustrade at the street | Long table laid for guests | S3-17 |
| `manor_hall` | 18 x 13 | 2 | Great fireplace (A) | Hall 10 x 10 in the middle, two wings | Portraits, antlers, a carpet running to the fire | S3-16 |
| `manor_moat` | 17 x 14 | 2 | Chandelier (B) | Corner turrets, small bridge over a dry ditch | Armour on stands, tall windows with moon shafts | S3-16 |
| `castle_stepped` | 26 x 18 (328 cells) | 2 | Throne (B), two fire bowls (A) | Approved 2026-12-29. Falls in steps from a tower at the back corner to a low gate house | 8 rooms below, 7 above | S3-18 |
| `castle_towers` | 26 x 18 (T, 366 cells) | 2 | The same | Approved 2026-12-29. Two corner towers, the gate house stands out in the middle between two courts | 8 rooms below, 8 above | S3-18 |
| `castle_court` | 21 x 18 (L, 246 cells) | 2 | The same | Approved 2026-12-29. The small one: a paved court to the street, a tall keep | 5 rooms below, 5 above | S3-18 |
| `castle` | 26 x 20 | 2 | Throne between two fire bowls (A) | Gatehouse, great hall 12 x 10, throne room 10 x 10, treasury, kitchen, barracks room; royal chambers above; cells below; four round towers | Red carpet from the gate to the throne, light falls in shafts, banners move | S3-18 |

### Trades

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `smithy_forge` | 13 x 10 | 1 and a loft | Coal forge, facing east (A) | Workshop 9 x 8 with a wide folding front, smelter in the north-west, anvil at the forge's front corner, shop counter east | Sparks, bellows, quench trough with steam, a wall of tongs, red light on iron | S2-08, S3-19 |
| `smithy_yard` | 12 x 11 | 1 | Forge under an open roof (A) | Forge hall open to a side yard with coal heap and horse-shoeing post; smelter against the back wall beside the forge, anvil at the forge's front corner | For villages and mining towns | S3-19 |
| `general_store` | 12 x 9 | 2 | Lamp over the counter (B) | Counter across the room, shelves to the ceiling, storeroom north | Hundreds of small things: jars, rope, lanterns, seed drawers | S2-08, S3-19 |
| `general_store_porch` | 10 x 9 | 1 | Pot-bellied stove (A) | Covered porch with barrels and a bench | Village version | S3-19 |
| `alchemist` | 11 x 9 | 2 | Cauldron with green-blue light (C) | Laboratory with a bay full of bottles, stair in the back corner; a free cell between cauldron and table | Coloured light through glass, dripping still, moths | S3-20 |
| `bank` | 13 x 11 | 2 | Tall lamp over the ledger desk (B) | Counting hall with grille, vault with round iron door in the north-west | Gold glints, marble floor, guard's stool | S3-21 |
| `barracks` | 14 x 11 | 2 | Brazier in the guard room (A) | Bunk room, guard room with table, weapon hall | Shields in rows, dice on a drum | S3-21 |
| `jail` | 12 x 11 | 1 | Torch at the guard's table (A) | Guard room, three cells with bars throwing long shadows, office | Bars' shadows on the floor are the picture | S3-21 |
| `bowyer` | 11 x 9 | 2 | Glue pot fire (A) | Long bench, staves along the back wall, small target at the end | Curled shavings, feathers, hanging bows | S3-22 |
| `carpenter` | 13 x 10 | 1 and a loft | Lamp over the workbench (B) | Workshop with open truss roof, timber rack outside | Shafts of dusty light by day, half-built boat rib or cart | S3-22 |
| `provisioner` | 11 x 9 | 1 | Lamp among hanging goods (B) | Shop floor open to the street, cellar hatch, sacks along the wall | The town's only food shop: loaves, cheese wheels, hams, dried fruit, bottles, travel packs | S3-23 |
| `fishmonger` | 11 x 9 | 1 | Lantern over the ice table (B) | Open front with a slanted table, wet floor | Wet floor mirrors the lantern, gulls outside | S3-23 |
| `tailor` | 11 x 9 | 2 | Tall window lamp (B) | Fitting corner with mirror and dais; loom and spinning wheel on the back walls of the room behind | Bolts of cloth as blocks of colour | S3-20 |
| `jeweler` | 10 x 9 | 2 | Magnifier lamp on the bench (B) | Small shop, bench in a bay, vault | A tiny bright place in a dark rich room | S3-25 |
| `scribe` | 10 x 9 | 2 | Candles on the writing desk (B) | Desk, wall of scrolls, reading nook under the stair | Paper everywhere, ink bottles, a sleeping owl | S3-25 |
| `hospital` | 14 x 11 | 2 | Moon-white crystal over the ward (C) and a hearth (A) | Ward with six beds, apothecary wall, office | Clean linen, herbs, calm light | S3-25 |
| `brothel` | 13 x 11 | 2 | Red paper lamps (C) | Parlour with alcoves, music corner, stair with a rail, curtained doors | Velvet, cushions, mirrors. Nothing explicit | S3-25 |
| `stables` | 14 x 11 | 1 and a loft | Lantern on the middle post (B) | Aisle with six stalls, tack room, hayloft | Hay dust, horses' warm shapes (horse from the owner's model or card) | S3-26 |
| `warehouse_stone` | 13 x 11 | 1 | Lantern at the scales (B) | Big doors, hoist, crates in high stacks, office box | Ropes and pulley in the roof light | S3-26 |
| `warehouse_small` | 10 x 9 | 1 | Hand lamp (B) | Also serves `storehouse` | Sacks and barrels | S3-26 |
| `trader_yard` | 15 x 13 | 1 | Fire basket in the yard (A) | Walled yard with a wagon, open sheds on two sides | Foreign carpets and jars, awnings | S3-26 |
| `shipwright` | 15 x 12 | 1 | Tar pot fire (A) | Slipway hall open to the water, boat on ribs | The ribs throw a cage of shadow | S3-23 |

### Halls

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `warriors_guild` | 16 x 13 | 2 | Two standing fire bowls by the ring (A) | Training hall 10 x 10 with sand ring, weapon hall, office, bunk room | Trophies, scarred posts, banners | S3-28 |
| `mages_guild` | 16 x 13 | 2 | Floating blue crystal (C) | Round library tower, laboratory, scribe and enchanter tables | Blue and gold light together, slowly turning rings | S3-28 |
| `rangers_guild` | 17 x 13 | 1 and a loft | Fire pit under a smoke hole (A) | Log hall with an archery lane open to the yard | Furs, maps, a living tree through the roof | S3-28 |
| `temple` | 13 x 18 | 1, very high | Altar candles (B) below a coloured round window (C) | Nave 11 x 10 with columns, choir, sacristy | Coloured light on the floor by day, a hundred candles by night | S3-29 |
| `fighting_pit` | 15 x 14 | 1 | Ring of torches over the pit (A) | Round pit 6 across, two steps lower, benches round it, betting desk, small bar | Everything outside the ring is dark | S3-36 |

### Farm

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `farmhouse_yard` | 12 x 9 (L, 94 cells) | 2 | Kitchen hearth in the hall (A), wall lamps (B) | Approved 2026-12-29. Thatch, field stone and boards; hall with hearth and long table, kitchen; upstairs the parents' room and the children's room | Vegetable bed, beans, cradle, spinning wheel | S3-30 |
| `barn_porch` | 13 x 10 | 1, high | Lantern (A) | Approved 2026-12-29. Great doors in a gabled porch, two horse stalls, pen, hay loft, workbench | Light through the gaps between boards; wagon and paddock outside | S3-30 |
| `stables_yard` | 14 x 11 | 1, high | Lantern (A) | Approved 2026-12-30. Log house with a gate wing: stalls for the game's horse, tack room, the stablemaster's corner, hay loft; paddock outside | Its log walls match themselves along their length, so the check allows a stronger repeat (`logs`) | S3-26 |
| `farmhouse_stone` | 11 x 9 | 1 and a loft | Kitchen hearth (A) | Big kitchen, bedroom, cellar hatch, porch | Bread on the table, seed bags, hens at the door | S3-30 |
| `farmhouse_log` | 12 x 8 | 1 | Hearth (A) | Long log house with a covered side | Village and forest version | S3-30 |
| `barn_red` | 14 x 11 | 1, high | Lantern (B) | Threshing floor, pens on both sides, hay | Light through the gaps between boards | S3-30 |
| `barn_small` | 10 x 9 | 1 | Lantern (B) | Pens and hay | Farmland edges | S3-30 |
| `shed` | 6 x 5 | 1 | None inside; one lantern outside (B) | Tools and wood | Fills corners of yards | S3-30 |

### The hero's homes (named after the deeds in `data/housing.json`)

These carry the rooms and stations of the deed they stand for; check `data/housing.json` for each.

| Set | Size | Storeys | Focus | What makes it special | Task |
|---|---|---|---|---|---|
| `home_cottage` | 9 x 8 | 1 | Hearth (A) | Small, whole, welcoming: the first home should feel earned | S5-20 |
| `home_log_cabin` | 11 x 9 | 1 and a loft | Stone hearth in a log wall (A) | Furs, trophy place over the fire | S5-20 |
| `home_stone_house` | 12 x 10 | 2 | Hearth (A) | Kitchen with oven, workbench corner | S5-20 |
| `home_villa` | 15 x 12 | 2 | Chandelier (B), hearth (A) | Court with basin, library | S5-21 |
| `home_tower` | 11 x 11, round | 4 | Hearth below (A), crystal above (C) | A round tower with a study at the top | S5-21 |
| `home_keep` | 18 x 15 | 3 | Great hearth (A) | Hall, armoury, battlements, banner of the hero's colour | S5-21 |

### The desert (owner, 2026-12-23: new models for the most visible buildings, a desert outside for the others)

**Since 2026-12-27 the owner's word on whole cities holds first:** sand on the ground, desert plants, adobe and sandstone; fieldstone houses, castles and castle walls as they are, only hued like sandstone; clay tile roofs stay, thatch becomes flat (`GUIDE.md` 1).

A material alone does not make a desert town: the shapes must change too. All of the new sets below have **flat roofs with a low wall round them** (or a dome); houses from the kit may keep clay tiles, thick walls with rounded corners, small deep windows with wooden lattices, round beam ends sticking out under the roof, wooden water spouts, awnings and reed mats, stairs outside. Skins `adobe` and `sandstone`. Inside: niches in the walls, carpets, low tables, clay lamps, coloured glass. Light: lamps behind lattices that throw patterns.

| Set | Size | Storeys | Focus | Plan and outline | What makes it special | Task |
|---|---|---|---|---|---|---|
| `desert_house_court` | 11 x 10 | 1 | Clay oven in the court (A) | L round a small walled court open to the street | Awning over the court, water jars, carpets on the wall | S5-30 |
| `desert_house_stair` | 9 x 8 | 2 | Hearth niche (A) | Outside stair along the east wall to a roof terrace | Beds and lanterns on the roof, peppers drying | S5-30 |
| `desert_house_dome` | 9 x 9 | 1 | Lamp hung in the dome (B) | Square room under a dome, two low side rooms | Star-shaped holes in the dome: spots of sun by day | S5-31 |
| `desert_house_tower` | 10 x 9 | 2 | Brazier (A) | Wind tower at the back corner | Tall narrow outline against the evening sky | S5-31 |
| `desert_villa` | 15 x 13 | 2 | Lamps round a basin (B) | Rooms round a court with pointed arches and a basin | Blue and white tiles, palms, light from the water on the arches | S5-31 |
| `desert_tavern` | 18 x 13 | 1 and a roof terrace | Big brass lamp over the bar (B), brazier (A) | Taproom 11 x 10 with the owner's full furniture list, shaded terrace to the street under striped cloth | Cushions round low tables, water pipes, a singer's carpet | S5-32 |
| `desert_temple` | 15 x 17 | 1, very high | Altar lamps (B) under a dome with coloured glass (C) | Dome 9 across, colonnade in front, two slim towers | Colour on the floor by day, a hundred lamps by night | S5-32 |
| `desert_market` (dropped by the owner, 1 January 2027: "No, remove entirely") | 17 x 12 | 1 | Row of hanging lamps down the middle (B) | Covered street: vaults with round holes, eight stalls in niches on both sides. Stands for `trader_yard` and `shop` | Shafts of dusty sun on heaps of spice, cloth and brass | S5-32 |

**Desert shells (S5-33).** `inn_coach`, `inn_corner`, the three guilds and `castle` keep their rooms and their light inside; only the outside is made again: roof, front walls, upper front (names in `GUIDE.md` 5.1, `shells`). All trades and homes stand from the kit in sandstone or adobe with desert add-ons (S5-30, S5-34).

Not used in desert settlements: the timber, row and long houses, shacks, manors, the green villas, taverns with pitched roofs, barns and farmhouses. `desert_villa` stands for manor and villa, `desert_temple` for chapel, the desert houses for shacks, farmhouses and miners' homes. `shipwright` keeps its shape with the `sandstone` skin.

## 3. Types without a row of their own

| Type | Drawn as |
|---|---|
| `shop` | `general_store_porch` |
| `workshop` | `carpenter` |
| `storehouse` | `warehouse_small` |
| `stable` | `stables` |
| `potter` | never placed (owner: no potter) |
| `outhouse` | a piece, not a set (`outhouse` in S2-11) |
| `plot_for_sale` | short grass, a sign and a fence made of pieces |

### Buildings that are no longer built (owner, 2026-12-23)

From layout version 9 on the generator never places these types. No set is made for them. Nothing in the game is lost: checked on 2026-12-23 against `data/settlement/services.json` and `data/shops.json`, no service or shop of the hero hangs on them.

| Type | Instead |
|---|---|
| `smelter` | **Every smithy has its own smelter**, in the city, in towns and in villages. A mining town or village gets `smithy_yard` |
| `armoury` | The racks in `barracks`, `warriors_guild` and `castle` |
| `baker`, `butcher`, `smokehouse` | Food and drink come from the `provisioner` and the taverns and inns |
| `weaver`, `dyer`, `tanner` | The `tailor` has the loom and the spinning wheel |
| `mason`, `cooper` | Nothing |
| `miners_hut` (and the lodge) | Miners live in ordinary homes: `house_long`, `house_lean`, `house_cottage` with the `stone` or `log` skin |
| `boat_shed` | Nothing; boats lie at the pier and at the `shipwright` |

Their entries stay in `data/settlement/building_types.json` for layouts of version 8 and older, until S5-27.

## 4. Lots

The new smallest lot per type is the smallest set for it plus the yard in this table. `SetCatalogue.min_footprint(type)` reads it from the set files, and for buildings from the kit from `sizes_v9` in `data/settlements.json`; nothing else may hold a second list.

| | Free cells to the street | Between neighbours | Behind |
|---|---|---|---|
| Market and professions | 0 to 1 | 1, or wall to wall for `house_row` | 2 |
| Residential | 1 to 2 (small front garden) | 1 to 2 | 3 |
| Guilds, temple, bank | 2 (steps, statues, trees) | 2 | 2 |
| Castle | 4 (forecourt) | 6 | 4 |
| Towns | 1 | 2 | 3 |
| Villages and farms | 2 | 3 | 4 |

For comparison, today: houses 4 x 4 to 7 x 7 (now 7 x 9 to 12 x 8), trades about 7 x 6 (now 10 x 9 to 13 x 10), guilds about 11 x 8 (now 16 x 13), castle 20 x 16 (now 26 x 20). Buildings cover about twice the ground, so the city grows: task S3-04 sets its new size.

## 5. Dressings

A dressing is the loose clutter (pieces on tables, shelves, walls, floor), placed by the seed at the set's `props` slots and lit by the probes. It costs no new bake.

| Dressing | Goods | Colours |
|---|---|---|
| `poor` | wooden bowls, sacks, patched cloth, one candle | brown, grey |
| `common` | clay mugs, bread, baskets, tools | warm brown, one red or blue |
| `rich` | glass, brass, books, fruit, fur | deep red, green, gold |
| `trade` | the goods of the trade on order | by trade |

Seasonal or quest dressings can be added later in the same way.

### Finished, with their final light (from 30 December 2026)

Pictures: `buildings/<set>.jpg`.

| Set | For | Size | Storeys | What it is |
|---|---|---|---|---|
| `light_temple` | temple | 13 x 18 | 1 | A cross-shaped church with a bell tower, altar, candle shrine, font, sacristy and the priest's room. |
| `larder_stall` | provisioner | 11 x 9 | 1 | Hams, bread and cheese, a store room with a cellar hatch, and a market stall outside. |
| `open_pit` | fighting_pit | 15 x 14 | 1 | No house, only fences. A sand ring with its own fence and gate, plank stands on two sides, a beer stall and a gambling table. |
| `board_shack` | shack | 7 x 7 | 1 | One room with a bed, stove, shelves, a chest, and a table with a chair and a stool. Cabbage patch and wood pile outside. |
| `sack_store` | storehouse | 10 x 9 | 1 | Casks, shelves, barrels, crates and sacks along the walls. |
| `tool_shed` | shed | 6 x 6 | 1 | Workbench, garden tools, a shelf and crates. |
| `smithy_hatch` | blacksmith | 12 x 10 | 2 | All in fieldstone now. Forge, bellows and smelter on the back wall, a table of swords, a table of armour, and three suits of armour on stands. |
| `store_wares` | general_store, shop | 12 x 9 | 2 | Goods along the walls, three larger tables in one row facing the same way, a counter open at one end. Two bedrooms upstairs. |
| `cloth_gable` | tailor | 11 x 9 | 2 | Tables of real clothes, dresses on stands, a mirror and folding screen, and a loom room with a spinning wheel. |
| `warehouse_hoist` | warehouse | 13 x 11 | 1 | Goods sorted along the walls, the middle free for the cart, and a clerk's room. |
| `brew_gable` | alchemist | 11 x 10 | 2 | Cauldron and benches along the walls, a table of potions, herb beds outside. A drying loft and a bedroom upstairs. |
| `fish_hatch` | fishmonger | 11 x 9 | 1 | A hatch open to the street, fish on ice, smoked fish on rails, and a cleaning station under them. |
| `lane_house` | house | 10 x 9 | 2 | Living room with hearth, a kitchen in its own room, and two bedrooms with doors upstairs. |
| `dance_hall` | brothel | 13 x 11 | 2 | A den for shady business: two gambling tables with cards and coins, a corner with water pipes and cushions under red hangings, a long bar with stools, and a small stage. No dancers. Three private rooms upstairs. |
| `heal_house` | hospital | 14 x 11 | 2 | A ward with screens between the beds and a free middle. Apothecary and healer's office in their own rooms, two quiet rooms upstairs, herb beds outside. |
| `quill_house` | scribe | 10 x 9 | 2 | Writing room and library downstairs, a bedroom and a reading room under the roof. |
| `star_library` | mages_guild | 16 x 13 | 2 | A library with a glowing circle of runes in the floor, and a laboratory in its own room. Upstairs a scriptorium, a study and a bedroom. |
| `trader_yard` | trader_yard | 15 x 13 | 1 | Carpets, spices and jars, the trader's own room, and a paved yard with awnings and a wagon your horse can pull. |
| `bow_gable` | bowyer | 11 x 9 | 2 | The target faces the room. The bowyer's bench along the wall, a bow being shaped on the horse in the middle, two tables of finished bows. |
| `timber_yard` | carpenter, workshop | 13 x 10 | 2 | Benches along the walls, a wheel in the making, planks and a grindstone, and a shop room with a table of wooden weapons. |
| `coin_house` | bank | 13 x 11 | 2 | One great counter with brass bars across the hall. The vault with chests and gold is reached only from behind it. Office and guards' room upstairs. |
| `jail_block` | jail | 12 x 11 | 1 | Three cells with bars and gates, chains and stocks. A guard room, the warden's room, and gallows outside. |
| `barrack_yard` | barracks | 14 x 11 | 2 | Fenced drill yard, indoor drill hall, armoury, weapons on the walls. Upstairs two dormitories with board walls between the beds, and a captain's room. |
| `arrow_lodge` | rangers_guild | 17 x 13 | 2 | An archery range with three targets, then a workshop with two display tables of bows, and the captain's office. The chests open into the room. |
| `hill_manor` | manor | 18 x 14 | 2 | Great hall, dining room with hearth, pantry, kitchen, and three bedrooms upstairs. |
| `ship_slip` | shipwright | 15 x 12 | 1 | A boat on the slip, a ship in its ribs in the yard, a drawing room, and everything else on the walls. |
| `sword_hall` | warriors_guild | 16 x 13 | 2 | The ring stands behind its own fence, with training dummies and weapons along the wall and an armoury in its own room. Upstairs the guild master's room and a bunk room. |
| `garden_villa` | villa | 14 x 12 | 2 | Large living room and kitchen. Upstairs a library and two separate bedrooms. An arbour over the garden table. |
| `villa_terrace` | villa | 13 x 11 | 2 | Your approved terrace villa. The oven, in pale stone, stands against the kitchen's low wall. |

### The further shapes (approved 30 and 31 December 2026)

Towns take each one as soon as its final light is in: `stages/stage_6.md` and the board say which are done. Pictures: `buildings/<set>.jpg`.

| Set | For | Size | Storeys | What it is |
|---|---|---|---|---|
| `archer_corner` | rangers_guild | 17 x 13 | 2 | the guild hall runs into the wing, the fletcher's room is closed off, targets stand in the angle. Beds upstairs. |
| `archer_hall` | rangers_guild | 17 x 13 | 2 | range, arrow store, workshop and the captain's office under one great thatched roof. Bunks, the captain's room and a loft upstairs. |
| `barn_corner` | barn | 13 x 11 | 1 | the doors in a wing at the end, the wagon in the angle. Pens, hay loft, a plough on the threshing floor and a workbench. |
| `barn_long` | barn | 16 x 9 | 1 | broadside to the street with the great doors in the long wall. Stall, pen, hay loft with ladder, and a grain store. |
| `barrack_corner` | barracks | 14 x 11 | 2 | the guard room in the wing, the fenced drill yard in the angle, the armoury closed off. Dormitories upstairs. |
| `barrack_long` | barracks | 15 x 9 | 2 | drill hall with a ring on the floor, armoury and guard room in their own rooms. Dormitories with board walls between the beds upstairs. |
| `bow_corner` | bowyer | 14 x 10 | 2 | the workshop in the wing, the shop behind it with the counter, a target in the angle. Bedrooms upstairs. |
| `bow_long` | bowyer | 15 x 8 | 2 | shop and workshop side by side in one long house, bows on the walls and arrows in stands. Bedrooms upstairs. |
| `brew_corner` | alchemist | 13 x 11 | 2 | the shop in the wing, the laboratory behind it, herb beds in the angle. Drying loft and bedroom upstairs. |
| `brew_long` | alchemist | 13 x 7 | 2 | laboratory with cauldron and benches, a shop with a counter, and a store in its own room. Drying loft and bedroom upstairs. |
| `cloth_hall` | tailor | 11 x 9 | 2 | shop, weaving room and a small laundry under one thatched roof. Bedrooms upstairs. |
| `cloth_tee` | tailor | 15 x 9 | 2 | the shop in the middle with its tables of clothes, the weaving room and a cloth store in their own rooms. Bedrooms upstairs. |
| `coin_hall` | bank | 13 x 11 | 2 | counter hall, vault behind its gate and a clerk's office under one roof. Offices and the guards' room upstairs. |
| `coin_tee` | bank | 17 x 11 | 2 | the counter hall in the middle behind columns, the vault behind its gate, a guards' stair in its own room. Offices upstairs. |
| `dance_long` | brothel | 13 x 11 | 2 | stage, bar and gambling tables on the left, counting room and doorman's room on the right, all with doors. Private rooms upstairs. |
| `dance_tee` | brothel | 17 x 11 | 2 | stage, bar and gambling tables in the middle, the counting room closed off, the stairs behind a door. Private rooms upstairs. |
| `farmhouse_corner` | farmhouse | 13 x 11 | 2 | the wing stands at the other end, the garden and the hens in the angle. One great living room, a kitchen, two closed bedrooms upstairs. |
| `farmhouse_long` | farmhouse | 16 x 8 | 2 | a longhouse. Kitchen, living room with hearth and the parents' bedroom in a row, two bedrooms and a weaving room upstairs. |
| `fish_corner` | fishmonger | 12 x 9 | 1 | the shop with its hatch in the wing, the store along the back, a boat in the angle. |
| `fish_long` | fishmonger | 13 x 8 | 1 | a shop with a wide hatch to the street, fish on ice, a cleaning station, and a store with nets in its own room. |
| `heal_corner` | hospital | 14 x 11 | 2 | the ward and the apothecary along the back, the healer's office in the wing, a large herb garden in the angle. Bedroom and quiet room upstairs. |
| `heal_hall` | hospital | 14 x 11 | 2 | waiting room, ward, apothecary, a linen room and a bed for the night watch, all with their own doors. Bedroom and two quiet rooms upstairs. |
| `jail_corner` | jail | 13 x 11 | 1 | three cells along the back, the guard room in the wing, the warden's room closed off, a yard in the angle. |
| `jail_long` | jail | 19 x 7 | 1 | three cells in a row, the guard room in the middle, the warden's room at the end. |
| `lane_corner` | house | 11 x 10 | 2 | the living room runs into the wing, the kitchen is a room of its own, a small garden in the angle. Two bedrooms upstairs. |
| `lane_tall` | house | 8 x 10 | 2 | a narrow house with its gable to the street. Living room with hearth in front, kitchen behind, two bedrooms under a steep roof. |
| `larder_corner` | provisioner | 12 x 10 | 1 | the shop runs into the wing, the store room is closed off, and a market stall stands in the angle. |
| `larder_long` | provisioner | 13 x 7 | 1 | counter with bread and hams behind it, tables of food, casks, and a store room with a cellar hatch. |
| `manor_corner` | manor | 18 x 14 | 2 | dining hall, pantry and kitchen in a row, a drawing room in the wing, a court in the angle. Three bedrooms and a gallery upstairs. |
| `manor_court` | manor | 18 x 14 | 2 | the drawing room in a wing at the west end and a wide garden court beside it. Dining hall, pantry, kitchen, three bedrooms and a gallery upstairs. |
| `pit_lane` | fighting_pit | 19 x 12 | 1 | a long ring for duels with a red corner and a blue one, plank stands along one side, a beer counter and a table of dice. |
| `pit_sunken` | fighting_pit | 17 x 12 | 1 | a round ring of logs with curved stands behind a palisade, a beer counter and a table of dice. |
| `quill_corner` | scribe | 14 x 11 | 2 | the writing room in the wing, a long library beside it, a statue in the angle. Two bedrooms upstairs. |
| `quill_long` | scribe | 14 x 9 | 2 | stair hall, writing room and library side by side in one long house. Bedroom and reading room upstairs. |
| `shack_corner` | shack | 9 x 8 | 1 | living room in the wing, a closed bedroom beside it, cabbages in the angle. |
| `shack_long` | shack | 9 x 6 | 1 | living room with stove and table, and a small bedroom of its own. |
| `shed_corner` | shed | 8 x 7 | 1 | a small board shed with a wing for the door. Workbench, garden tools, shelf and crates. |
| `shed_long` | shed | 8 x 5 | 1 | a long log shed with a thatched roof. Workbench, tools on the wall, shelf and crates. |
| `smithy_long` | blacksmith | 16 x 8 | 2 | the forge hall in the middle with a wide hatch to the street, a shop with swords and armour, and a store. Bedrooms upstairs. |
| `smithy_west` | blacksmith | 13 x 10 | 2 | the shop in the wing, the forge along the back with a wide hatch to the yard. Bedrooms upstairs. |
| `stables_long` | stables | 13 x 13 | 1 | one long log house with its gable to the street. Three stalls along the wall, a tack room and a feed store at the back, a paddock beside it. |
| `stables_tee` | stables | 16 x 11 | 1 | the great doors in a wing in the middle, five stalls along the back wall, a tack room at the end, and a paddock in the corner. |
| `star_corner` | mages_guild | 16 x 13 | 2 | library and rune circle in the wing, the laboratory closed off behind it. Study and bedrooms upstairs. |
| `star_west` | mages_guild | 16 x 13 | 2 | the hall with the rune circle in a wing in the west, library and laboratory along the back. Study and bedrooms upstairs. |
| `store_long` | storehouse | 12 x 7 | 1 | casks, jars, ropes, kegs and sacks along the walls, and a clerk's room. |
| `store_tee` | storehouse | 12 x 9 | 1 | the door in a wing in the middle, goods on all walls, the clerk's desk by the door. |
| `temple_corner` | temple | 13 x 18 | 1 | the altar in the wing, pews down the aisle, a garden in the angle. The priest's room and sacristy are closed off. |
| `temple_long` | temple | 16 x 8 | 1 | one long church, broadside to the street, with a bell tower. Altar at the end, candle shrine, font, and the priest's rooms behind it. |
| `timber_corner` | carpenter, workshop | 15 x 10 | 2 | the workshop in the wing, the shop beside it behind the timber yard. Bedrooms upstairs. |
| `timber_hall` | carpenter, workshop | 13 x 10 | 2 | a large workshop, a shop and a store for planks and logs under one thatched roof. Bedrooms upstairs. |
| `trader_corner` | trader_yard | 15 x 13 | 1 | the caravan drives in through the wing in the east. The yard with wagon, awnings and tea lies in the angle. |
| `trader_long` | trader_yard | 15 x 8 | 1 | one long store with striped awnings, carpets, jars and spices. The trader's room is closed off. |
| `villa_corner` | villa | 14 x 12 | 2 | the living and dining room runs into the wing, the kitchen is closed off, the arbour stands in the angle. |
| `villa_long` | villa | 16 x 9 | 2 | one great living room with hearth, books and dining table, and a kitchen. Bedrooms and a library upstairs. |
| `warehouse_corner` | warehouse | 14 x 11 | 1 | the great doors in the wing, the loft with bales in the main house, the clerk in a closed room. |
| `warehouse_long` | warehouse | 15 x 9 | 1 | great doors in the long wall, goods along the walls, a small loft, scales, and a clerk's room. |
| `wares_corner` | general_store, shop | 13 x 10 | 2 | the shop runs into the wing, with three tables in one row. The store room is closed off, an awning stands in the angle. |
| `wares_long` | general_store, shop | 13 x 9 | 2 | one long house. Counter with shelves behind it, tables of produce, cloth and carved wares, a store room beside. Bedrooms upstairs. |
| `ship_long` | shipwright | 16 x 14 | 1 | one deep hall with its gable and great doors to the water. The boat lies on the slip, the drawing corner stands open behind it, and the shipwright has a closed bedroom. A timber shed leans on the side wall, next to a ship in its ribs. |
| `ship_tee` | shipwright | 17 x 13 | 1 | the ship is being built inside the middle hall. A bedroom is in the west wing, the drawing office in the east wing. The finished boat stands on trestles in the yard. |
| `sword_long` | warriors_guild | 16 x 15 | 2 | the fenced ring in a deep hall, the stair hall and the guild's smithy behind it, and a fenced practice yard along the side. Upstairs a council room, the guild master's bedroom and a bunk room, all closed. |
| `sword_tee` | warriors_guild | 17 x 13 | 2 | a broad house with a gabled entrance. The ring is in the great hall, the smithy and the armour room have rooms of their own. Upstairs a council table, the guild master's bedroom and a bunk room. |
