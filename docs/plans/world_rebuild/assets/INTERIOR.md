# What there is to furnish a building

268 pieces for inside a building (9 of them plain, with nothing better yet), from every place in the game: houses, shops, streets, forts, crypts and mines. All 2345 models: `all.csv`. Pictures: `sheet_*.jpg`.

**The owner's rule (2026-12-29): a new building takes its pieces from this list first. Make a new model only when nothing here fits; recolour and resize before you make.**

1. `python tools/world3d/asset_list.py --find "bed"` (a thing, a room or a trade).
2. Nothing fits? Say so with what you looked at, make ONE sample and show it to the owner.
3. After the yes: a row in `interior.csv`, then `asset_scan.py` and `asset_list.py --write`. The test `asset list` fails while a model is not in the list.

Sizes are in tiles. "In a set script" is the call in `tools/world3d/sets/*.py`; houses of the kit name the id in `data/world3d/kit.json`. Take the light copy for rooms with many things.


## Beds

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `bed_m` | Carved bed | bedrooms, inns' rooms, any home | 1.3 x 1.4 x 1.1 | 1399 | `place('bed')` | Two tiles long; tint the blanket |
| `home_four_poster` | Four-poster frame and curtains | best bedrooms, castle, manor | 1.8 x 1.9 x 2.2 | 1364 | `place('home_four_poster')` | Stands round bed_m |
| `fa_cradle` | Cradle with a quilt | bedrooms, farmhouse | 0.7 x 0.9 x 0.9 | 960 | `bring('fa_cradle')` | Arched slats on rockers |

## Seats

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `chair_m` | Wooden chair | any table | 0.5 x 0.5 x 0.9 | 600 | `place('chair')` |  |
| `stool_m` | Bar stool | bars, workbenches, cells | 0.4 x 0.4 x 0.8 | 400 | `place('stool')` |  |
| `home_armchair` | Leather armchair | living rooms, studies, best bedrooms | 0.7 x 0.6 x 1.0 | 812 | `place('home_armchair')` |  |
| `fine_bench` | Bench with a back | halls, waiting rooms, chapels as a pew | 1.5 x 0.6 x 0.9 | 1396 (628) | `kit only` |  |
| `home_dining_bench` | Long bench | dining tables, taprooms, guard rooms | 1.5 x 0.3 x 0.5 | 316 | `place('home_dining_bench')` |  |
| `booth_m` | Booth: two benches and a table | taprooms | 1.8 x 2.3 x 1.1 | 1400 | `place('booth')` |  |
| `home_throne` | Royal throne | castle | 1.2 x 1.0 x 1.8 | 2274 | `place('home_throne')` |  |
| `cr_throne` | Stone throne | crypts, warrior halls | 1.7 x 1.6 x 2.2 | 2084 | `bring('cr_throne')` | Cold stone twin of the royal one, a different model |

## Tables and desks

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_dining_table` | Long dining table | kitchens, halls, guard rooms, reading rooms | 1.8 x 0.8 x 0.8 | 828 | `place('home_dining_table')` | Scales from 0.8 to 1.35 |
| `table_round_m` | Round table | taprooms, living rooms | 1.5 x 1.5 x 0.8 | 900 | `place('table_round')` |  |
| `table_gambling_m` | Gambling table with cards and coins | taprooms, guard rooms, fighting pit, brothel | 1.4 x 1.4 x 1.0 | 1600 | `place('table_gambling')` |  |
| `home_desk` | Writing desk with papers | studies, offices, reception | 1.1 x 0.6 x 1.0 | 696 | `place('home_desk')` |  |
| `home_nightstand` | Nightstand | bedrooms, wards | 0.5 x 0.5 x 0.6 | 488 | `place('home_nightstand')` |  |
| `home_washstand` | Washstand with mirror | bedrooms, wards, brothel | 0.7 x 0.7 x 1.7 | 618 | `place('home_washstand')` |  |
| `home_sideboard` | Carved sideboard, dressed | dining rooms, halls, landings | 1.9 x 0.6 x 1.3 | 2406 | `place('home_sideboard')` | Dark: brighten in candlelight |
| `home_map_table` | War table with map and figures | castle, barracks, guilds, shipwright's office | 1.9 x 1.1 x 1.1 | 1712 | `place('home_map_table')` |  |
| `small_table` | Plain small table | - | 0.9 x 0.9 x 0.8 | 184 | `kit only` | Plain, nothing better yet. No better small square table yet: keep it for small spots |
| `low_table` | Plain low table | - | 0.6 x 1.1 x 0.5 | 172 | `kit only` | Plain, nothing better yet. No better low table yet |

## Counters and bars

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `sn_bar_1` | Bar counter, one tile | taprooms, shops | 1.1 x 0.8 x 1.1 | 768 | `kit only` | One piece per length: sn_bar_2, sn_bar_3, sn_bar_4 |
| `sn_bar_2` | Bar counter, two tiles | taprooms, shops | 2.1 x 0.8 x 1.1 | 1028 | `kit only` |  |
| `sn_bar_3` | Bar counter, three tiles | taprooms, shops | 3.1 x 0.8 x 1.1 | 1288 | `kit only` |  |
| `sn_bar_4` | Bar counter, four tiles | taprooms, shops | 4.1 x 0.8 x 1.1 | 1548 | `kit only` |  |
| `bar_corner_m` | Bar corner | taprooms, shops | 1.3 x 1.3 x 1.1 | 1200 | `place('bar_corner')` |  |
| `sn_counter` | Shop counter | shops, bank, guild desks | 1.0 x 0.5 x 1.0 | 704 | `kit only` | sn_counter_2 is two tiles |
| `sn_counter_2` | Shop counter with scales | shops, bank | 2.0 x 0.5 x 1.4 | 1842 | `kit only` |  |
| `sn_goods_2` | Shop counter with ledger | shops, offices | 2.0 x 0.5 x 1.2 | 1209 | `kit only` |  |
| `dr_bar` | Swinging counter door | every counter | 0.7 x 0.3 x 1.1 | 680 | `bring('dr_bar')` | With dr_bar_frame |

## Shelves, cupboards and chests

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_wardrobe` | Wardrobe | bedrooms, dressing rooms, barracks | 1.1 x 0.6 x 1.8 | 496 | `place('home_wardrobe')` |  |
| `home_hutch` | Kitchen dresser with plates | kitchens, dining rooms | 1.0 x 0.5 x 1.8 | 1020 | `place('home_hutch')` |  |
| `home_wine_rack` | Wine rack | cellars, dining rooms, manor, brothel | 1.0 x 0.5 x 2.0 | 2414 | `place('home_wine_rack')` |  |
| `bookshelf_m` | Bookcase | studies, libraries, offices, any home | 1.6 x 0.7 x 1.9 | 1197 | `place('bookshelf')` |  |
| `sn_shelf_jars` | Tall shelf with jars and sacks | shops, pantries, alchemist | 1.0 x 0.4 x 2.2 | 1288 (708) | `kit only` |  |
| `sn_shelf_cloth` | Tall shelf with cloth and boxes | tailor, stores, linen rooms | 1.0 x 0.4 x 2.2 | 1132 | `kit only` |  |
| `sn_shelf_ropes` | Tall shelf with ropes and tools | stores, shipwright, stables | 1.0 x 0.4 x 2.2 | 1300 (715) | `kit only` |  |
| `shelf_bottles_m` | Wall shelf with bottles and books | taprooms, kitchens, alchemist | 0.9 x 0.5 x 0.9 | 1498 | `place('shelf_bottles')` | Hangs on a wall |
| `shelf_herbs_m` | Wall shelf with herbs and keys | kitchens, alchemist, hospital | 1.0 x 0.4 x 0.9 | 1493 | `place('shelf_herbs')` | Hangs on a wall |
| `shelf_plain_m` | Empty wall shelf | anywhere | 1.0 x 0.4 x 0.7 | 493 | `place('shelf_plain')` | Put small things on it |
| `sn_seeds` | Chest of small drawers | shops, alchemist, scribe | 1.0 x 0.6 x 1.6 | 852 | `kit only` |  |
| `home_jewel_case` | Case with jewels | bank vault, manor, castle treasury | 1.5 x 0.7 x 1.1 | 1674 | `place('home_jewel_case')` |  |
| `chest_m` | Iron-bound chest | bedrooms, any home | 0.9 x 0.7 x 0.6 | 700 | `place('chest')` | Your treasure chest, the light one |
| `fine_chest_shut` | Iron-bound chest, fine | treasuries, close views | 0.9 x 0.7 x 0.6 | 3099 (1238) | `kit only` | The same chest in more detail |
| `fine_chest_open` | Open chest | treasuries, stores | 0.9 x 0.9 x 1.0 | 3595 (1438) | `kit only` |  |

## Barrels, crates and sacks

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_cask_rack` | Two big casks on a rack | cellars, taprooms, stores | 1.4 x 0.9 x 1.0 | 1386 (762) | `place('home_cask_rack')` |  |
| `home_barrel_flour` | Open barrel of flour | kitchens, bakeries, stores | 0.6 x 0.6 x 0.7 | 288 | `place('home_barrel_flour')` |  |
| `home_barrel_grain` | Open barrel of grain | kitchens, stables, stores | 0.6 x 0.6 x 0.7 | 288 | `place('home_barrel_grain')` |  |
| `st_barrel` | Closed barrel | cellars, stores, docks, corners | 0.5 x 0.5 x 0.6 | 575 (175) | `bring('st_barrel')` | Set two or three together for a stack |
| `keg` | Small keg on its side | bars, on shelves | 0.2 x 0.3 x 0.2 | 468 | `bring('keg')` |  |
| `fine_crates` | Stack of crates with fruit | stores, shops, kitchens, warehouses | 1.5 x 1.0 x 1.2 | 7774 (1166) | `kit only` |  |
| `st_crate` | Single crate | stores, corners, warehouses | 0.5 x 0.5 x 0.5 | 272 (38) | `bring('st_crate')` |  |
| `fine_sacks` | Sacks, one open with grain | stores, kitchens, stables, barn | 1.1 x 0.9 x 0.7 | 5684 (1023) | `kit only` |  |
| `fine_one_sack` | One tied sack | corners, stores | 0.5 x 0.4 x 0.7 | 1582 | `kit only` |  |
| `sack` | Small tied sack | on crates and shelves | 0.4 x 0.3 x 0.5 | 420 | `bring('sack')` |  |
| `home_basket_fruit` | Basket of apples | kitchens, shops, dining rooms | 0.5 x 0.5 x 0.3 | 87 | `place('home_basket_fruit')` |  |
| `home_basket_grain` | Basket of grain | kitchens, stores | 0.5 x 0.5 x 0.2 | 108 | `place('home_basket_grain')` |  |
| `home_basket_greens` | Basket of greens | kitchens, shops | 0.5 x 0.5 x 0.3 | 87 | `place('home_basket_greens')` |  |
| `home_basket_roots` | Basket of roots | kitchens, stores | 0.5 x 0.5 x 0.3 | 87 | `place('home_basket_roots')` |  |
| `home_parcels` | Wrapped parcels | shops, warehouse, scribe | 0.7 x 0.6 x 0.4 | 240 | `place('home_parcels')` |  |

## Fire, cooking and washing

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `fireplace_m` | Stone fireplace | living rooms, halls, bedrooms, kitchens | 1.7 x 1.0 x 2.3 | 1797 | `place('fireplace')` |  |
| `home_stove` | Iron stove with pipe | kitchens, workshops, wards, small rooms | 1.0 x 1.0 x 1.9 | 826 | `place('home_stove')` |  |
| `st_cooking_pot_m` | Pot on a tripod over a fire | kitchens, shacks, camps | 1.0 x 1.1 x 1.3 | 1249 | `place('st_cooking_pot')` |  |
| `st_cauldron_m` | Bubbling green cauldron | alchemist, mages' guild | 0.9 x 1.6 x 1.5 | 1325 | `place('st_cauldron')` |  |
| `home_kitchen_table` | Kitchen table with food and pans | kitchens | 1.8 x 0.8 x 1.1 | 2262 | `place('home_kitchen_table')` |  |
| `fine_tub` | Wooden tub | kitchens, bath corners, fishmonger, laundry | 0.7 x 0.6 x 0.3 | 1120 (256) | `kit only` |  |
| `fine_bucket` | Bucket of water | kitchens, stables, washrooms | 0.4 x 0.3 x 0.5 | 684 (141) | `kit only` |  |

## Light

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `lantern_wall_m` | Wall lantern | every room | 0.2 x 0.2 x 0.6 | 893 | `place('lantern_wall')` |  |
| `torch_wall_m` | Wall torch | cellars, castle, jail, dungeons, forts | 0.1 x 0.2 x 0.7 | 299 | `place('torch_wall')` |  |
| `floor_light_m` | Standing candelabra | halls, chapels, manor, castle | 0.5 x 0.5 x 1.8 | 893 | `place('floor_light')` |  |
| `sn_lamp` | Green hanging lamp | over counters and worktables | 0.5 x 0.5 x 0.7 | 432 | `kit only` |  |
| `candle_stub` | Candle on a dish | every table, nightstands | 0.2 x 0.2 x 0.2 | 364 | `bring('candle_stub')` |  |
| `candles_brass` | Brass three-arm candlestick | dining tables, altars, sideboards | 0.3 x 0.2 x 0.5 | 684 | `bring('candles_brass')` |  |
| `fine_brazier` | Standing brazier with coals | halls, fighting pit, barracks, forts | 0.7 x 0.7 x 1.0 | 1760 (388) | `kit only` |  |
| `cr_candle_cluster` | Cluster of melted candles | chapels, brothel, mages' guild, crypts | 0.3 x 0.3 x 0.3 | 586 | `bring('cr_candle_cluster')` |  |

## On the walls

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `portrait_man_m` | Portrait of a nobleman | living rooms, halls, offices, taverns | 0.8 x 0.1 x 0.8 | 200 | `place('portrait_man')` |  |
| `portrait_woman_m` | Portrait of a noblewoman | living rooms, halls, bedrooms, taverns | 0.8 x 0.0 x 0.8 | 200 | `place('portrait_woman')` |  |
| `tapestry_m` | Woven tapestry | halls, castle, best bedrooms | 1.1 x 0.1 x 1.4 | 400 | `place('tapestry')` |  |
| `clock_m` | Wall clock | living rooms, offices, taprooms, shops | 0.2 x 0.2 x 0.8 | 400 | `place('clock')` |  |
| `skull_mounted_m` | Mounted horned skull | taprooms, rangers' guild, fighting pit | 0.5 x 0.2 x 0.7 | 500 | `place('skull_mounted')` |  |
| `shield_swords_m` | Shield with crossed swords | barracks, warriors' guild, castle, fort | 0.5 x 0.1 x 1.0 | 500 | `place('shield_swords')` |  |
| `home_coat_hooks` | Coats and hat on hooks | entrances, guard rooms, any home | 1.0 x 0.2 x 1.0 | 312 | `place('home_coat_hooks')` |  |
| `home_herb_rail` | Herbs, garlic and roots on a rail | kitchens, alchemist, hospital | 1.4 x 0.2 x 0.5 | 920 | `place('home_herb_rail')` |  |
| `home_key_board` | Board of keys | reception, jail, stables, bank | 1.1 x 0.2 x 0.8 | 932 | `place('home_key_board')` |  |
| `home_tool_wall` | Rail of tools and horseshoes | smithy, stables, workshops | 1.4 x 0.1 x 0.8 | 904 | `place('home_tool_wall')` |  |
| `sn_tongs` | Board of tongs and hammers | smithy | 0.8 x 0.2 x 0.9 | 272 | `kit only` |  |
| `sn_horseshoes` | Horseshoes on a beam | smithy, stables | 0.8 x 0.2 x 0.3 | 160 | `kit only` |  |

## Rugs, curtains and screens

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `carpet` | Red rug | living rooms, bedrooms, halls | 2.8 x 1.9 x 0.0 | 224 | `kit only` | Any size and tint |
| `home_hide_rug` | Animal hide | rangers' guild, bedrooms, taverns, by a fire | 2.0 x 1.3 x 0.1 | 190 | `place('home_hide_rug')` |  |
| `home_folding_screen` | Painted folding screen | bedrooms, wards, tailor, brothel | 1.0 x 0.2 x 1.6 | 258 | `place('home_folding_screen')` |  |
| `home_mirror` | Standing mirror | bedrooms, tailor, brothel | 0.8 x 0.5 x 1.6 | 963 | `place('home_mirror')` |  |
| `home_potted_tree` | Small tree in a blue pot | halls, landings, shops, living rooms | 0.5 x 0.5 x 1.3 | 1332 | `place('home_potted_tree')` |  |
| `dr_curtain` | Red curtain | bedrooms, stages, wards, alcoves | 1.3 x 0.3 x 2.4 | 690 | `bring('dr_curtain')` | dr_curtain_drawn is tied back |
| `dr_curtain_drawn` | Red curtain, tied back | bedrooms, stages, wards | 0.5 x 0.3 x 2.4 | 672 | `bring('dr_curtain_drawn')` |  |
| `flower_box` | Flower box | windowsills, outside | 0.7 x 0.4 x 0.4 | 90 | `kit only` | Plain |
| `fa_straw_mat` | Mat of plaited straw | farmhouse, shacks, kitchens | 1.2 x 1.9 x 0.0 | 152 | `bring('fa_straw_mat')` | Flat: walked over |

## Trade stations

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `sn_forge_m` | Forge | smithy | 1.7 x 1.1 x 2.2 | 1515 | `place('st_forge')` |  |
| `sn_smelter_m` | Smelter | smithy | 1.7 x 1.8 x 1.7 | 1604 | `place('st_smelter')` |  |
| `sn_anvil_m` | Anvil on a block | smithy | 0.8 x 0.6 x 0.9 | 342 | `place('st_anvil')` |  |
| `sn_bellows` | Bellows | smithy | 1.2 x 0.8 x 1.5 | 566 | `kit only` |  |
| `sn_quench_m` | Quenching trough | smithy | 0.9 x 0.6 x 0.8 | 230 | `place('st_quench')` |  |
| `home_grindstone` | Grindstone | smithy, barracks, carpenter | 0.7 x 0.5 x 1.0 | 582 | `place('home_grindstone')` |  |
| `st_alchemist_m` | Alchemist's bench | alchemist, mages' guild, hospital | 1.9 x 0.8 x 1.4 | 1856 | `place('st_alchemist')` |  |
| `st_enchanter_m` | Enchanter's bench | mages' guild | 1.9 x 0.9 x 1.5 | 2045 | `place('st_enchanter')` |  |
| `st_scribe_m` | Scribe's bench | scribe, bank, castle | 1.8 x 1.0 x 1.4 | 1448 | `place('st_scribe')` |  |
| `st_fletcher_m` | Fletcher's bench | bowyer, rangers' guild | 1.9 x 0.9 x 1.1 | 1792 | `place('st_fletcher')` |  |
| `st_loom_m` | Loom | tailor, farmhouse | 2.1 x 1.1 x 1.6 | 1188 | `place('st_loom')` |  |
| `st_spinning_m` | Spinning wheel | tailor, farmhouse, homes | 1.1 x 0.6 x 1.3 | 1164 | `place('st_spinning')` |  |
| `st_oven_m` | Bread oven with its wood and peel | taverns, castles, manors, kitchens | 1.9 x 1.3 x 2.1 | 1446 | `place('st_oven')` | New 30 December; in a set: craft.station_oven, with fire, light and hood |
| `st_flue_m` | Brick chimney of the bread oven | taverns, castles, manors, kitchens | 0.8 x 0.6 x 2.2 | 360 | `place('st_flue')` | New 30 December; stands behind the oven's dome, craft.station_oven(flue=height) |
| `st_quern_m` | Hand mill on a stand | kitchens, taverns, barns | 0.7 x 0.6 x 1.0 | 434 | `place('st_quern')` | New 30 December; craft.station_quern |
| `st_tanning_rack_m` | Tanner's rack with a laced hide | tailor, rangers' guild | 1.5 x 1.0 x 1.8 | 556 | `place('st_tanning_rack')` | New 30 December; craft.station_tanning |
| `st_cutting_table_m` | Tailor's cutting table | tailor | 1.8 x 0.9 x 1.0 | 1264 | `place('st_cutting_table')` | New 30 December; craft.station_cutting |
| `st_workbench_m` | Workbench with tools | carpenter, shipwright, any workshop | 1.8 x 0.9 x 1.0 | 1180 | `place('st_workbench')` |  |
| `home_wood_table` | Table with carved wares | carpenter | 2.0 x 0.7 x 1.0 | 2236 | `place('home_wood_table')` |  |
| `home_brew_table` | Potions and scales table | alchemist, hospital | 1.8 x 0.8 x 1.3 | 3248 | `place('home_brew_table')` |  |
| `yard_sawhorse` | Plain sawhorse with a log | - | 0.9 x 0.8 x 0.8 | 128 | `kit only` | Plain, nothing better yet. No better sawhorse yet |
| `yard_dye_vats` | Plain dye vats | - | 1.0 x 0.7 x 0.4 | 176 | `kit only` | Plain, nothing better yet. No better dye vats yet |
| `fa_churn` | Butter churn | kitchens, farmhouse | 0.4 x 0.4 x 1.2 | 166 | `bring('fa_churn')` |  |

## Goods on show

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_clothes_table` | Table of folded clothes | tailor, market rooms | 1.7 x 0.8 x 1.0 | 1564 | `place('home_clothes_table')` | The owner wants real outfit pieces |
| `home_wear_gown_table` | Table with a gown laid out, blouse, hat, shoes | tailor, market rooms | 1.9 x 1.1 x 1.0 | 3736 | `place('home_wear_gown_table')` | Outfit pieces of the game lying flat (30 December) |
| `home_wear_coat_table` | Table with doublet, breeches, tunic, boots | tailor, market rooms | 1.9 x 1.1 x 1.5 | 3894 | `place('home_wear_coat_table')` | Outfit pieces of the game lying flat (30 December) |
| `home_t2_armour_flat` | Plate armour laid out on red cloth | smithy, armoury, guilds | 1.9 x 1.1 x 1.1 | 4111 | `place('home_t2_armour_flat')` | Tier 2, all of it lying down (30 December) |
| `home_dress_form` | Red dress on a stand | tailor, brothel, castle dressing room | 0.8 x 0.6 x 1.6 | 1028 | `place('home_dress_form')` |  |
| `home_produce_table` | Table of baskets | provisioner, general store, market hall | 1.7 x 0.8 x 0.9 | 1335 | `place('home_produce_table')` |  |
| `home_fish_table` | Table of fish on ice | fishmonger | 1.9 x 0.9 x 0.9 | 1718 | `place('home_fish_table')` |  |
| `yard_cloth_bolts` | Bolts of cloth on trestles, plain | tailor | 0.9 x 0.5 x 0.5 | 124 | `kit only` | STILL USED; no better one yet |
| `home_plank_stack` | Stack of planks | carpenter, shipwright | 1.9 x 0.7 x 0.4 | 1134 | `place('home_plank_stack')` |  |
| `home_steel_bars` | Stack of steel bars | smithy, warehouse | 1.0 x 0.5 x 0.2 | 372 | `place('home_steel_bars')` |  |

## Weapons and armour

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_blade_wall` | Row of swords on the wall | armoury, smithy, warriors' guild | 0.9 x 0.1 x 0.7 | 232 | `place('home_blade_wall')` |  |
| `home_spear_wall` | Spears on the wall | barracks, armoury, fort | 0.9 x 0.1 x 1.9 | 368 | `place('home_spear_wall')` |  |
| `sn_blades` | Standing sword rack | smithy, armoury, barracks | 1.0 x 0.4 x 1.3 | 432 | `kit only` |  |
| `arms_swords` | Table of blades on red cloth | armoury, smithy, castle | 1.9 x 1.0 x 0.9 | 3650 (1460) | `kit only` |  |
| `arms_armour` | Table of armour on red cloth | armoury, smithy | 1.9 x 1.0 x 1.4 | 2501 | `kit only` |  |
| `arms_figure` | Armour bust on a stand | smithy, armoury | 0.8 x 0.8 x 1.9 | 1016 | `kit only` |  |
| `home_suit_steel` | Suit of steel armour | armoury, barracks | 1.0 x 0.6 x 2.0 | 3142 | `place('home_suit_steel')` |  |
| `home_t2_suit_plate` | Suit of plate armour, tier 2 | castle, armoury, guard rooms | 1.0 x 0.6 x 2.0 | 3142 | `place('home_t2_suit_plate')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_suit_leather` | Suit of leather armour, tier 2 | rangers' guild, homes, armoury | 1.0 x 0.6 x 2.0 | 3144 | `place('home_t2_suit_leather')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_shield_wall` | Shield display, tier 2 | castle, guilds, guard rooms | 0.8 x 0.2 x 0.8 | 1412 | `place('home_t2_shield_wall')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_axe_wall` | Axes on the wall, tier 2 | armoury, fighting pit, guilds | 1.6 x 0.1 x 0.8 | 1848 | `place('home_t2_axe_wall')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_bow_wall` | Bows on the wall, tier 2 | bowyer, rangers' guild | 0.9 x 0.2 x 1.2 | 1916 | `place('home_t2_bow_wall')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_blade_wall` | Swords and daggers on the wall, tier 2 | smithy, armoury, back rooms | 1.0 x 0.1 x 0.9 | 1588 | `place('home_t2_blade_wall')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_spear_wall` | Spears and bardiches in a rail, tier 2 | guard rooms, armoury | 0.9 x 0.1 x 2.1 | 3080 | `place('home_t2_spear_wall')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_weapon_rack` | Weapon rack on the floor, tier 2 | guard rooms, homes, armoury | 1.0 x 0.3 x 1.8 | 2512 | `place('home_t2_weapon_rack')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_sword_table` | Table of swords on red cloth, tier 2 and one of 3 | smithy, armoury | 1.7 x 0.9 x 0.9 | 2916 | `place('home_t2_sword_table')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_bow_table` | Table of bows, tier 2 | bowyer, rangers' guild | 1.6 x 0.8 x 0.9 | 3180 | `place('home_t2_bow_table')` | Weapons on show are of tier 2 (30 December) |
| `home_t2_quiver` | Quiver, standing, tier 2 | bowyer, rangers' guild | 0.2 x 0.1 x 0.6 | 460 | `place('home_t2_quiver')` | Weapons on show are of tier 2 (30 December) |

## Training and the pit

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `training_dummy_m` | Training dummy | barracks, warriors' guild, fighting pit | 2.0 x 1.0 x 1.7 | 1195 | `place('training_dummy')` |  |
| `archery_target_m` | Archery target | barracks, rangers' guild, bowyer | 1.5 x 1.3 x 1.6 | 887 | `place('archery_target')` |  |
| `home_ring_rail` | Wooden ring fence | fighting pit, stables | 1.1 x 0.1 x 1.1 | 180 | `place('home_ring_rail')` | With home_ring_gate |
| `home_ring_gate` | Post for the ring's gate | fighting pit, stables | 0.1 x 0.1 x 1.1 | 60 | `place('home_ring_gate')` |  |
| `home_gate` | Wooden gate | fighting pit, stables, barn | 1.0 x 0.3 x 1.0 | 610 | `place('home_gate')` |  |
| `out_ring` | Whole wooden ring | fighting pit | 3.2 x 3.2 x 0.8 | 2400 | `kit only` |  |
| `out_ring_side` | One side of a wooden ring | fighting pit, stables | 1.0 x 0.2 x 0.8 | 400 | `kit only` |  |

## Jail and dungeon

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_cell_grille` | Cell bars in a wooden frame | jail | 1.1 x 0.2 x 2.1 | 398 | `place('home_cell_grille')` | Bars of a cell; no iron fences indoors |
| `home_cell_gate` | Cell gate in a wooden frame | jail | 1.0 x 0.8 x 2.1 | 418 | `place('home_cell_gate')` |  |
| `home_chains` | Wall chains | jail, dungeons | 1.2 x 0.2 x 1.0 | 1692 | `place('home_chains')` |  |
| `shackles_m` | Shackles with keys | jail, dungeons | 0.2 x 0.1 x 0.6 | 400 | `place('shackles')` |  |
| `home_stocks` | Stocks | jail, town square | 1.4 x 0.7 x 1.5 | 900 | `place('home_stocks')` |  |
| `home_gibbet` | Hanging cage on a post | jail, dungeons, square | 1.6 x 0.6 x 3.2 | 2784 | `place('home_gibbet')` |  |
| `cr_cage` | Hanging cage with a skull | jail, dungeons, mages' guild | 0.8 x 0.8 x 1.5 | 1176 | `bring('cr_cage')` |  |

## Chapel and great hall

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `home_altar` | White altar with candles | temple, castle chapel | 1.9 x 0.8 x 1.3 | 1453 | `place('home_altar')` |  |
| `ca_canopy` | Red canopy with gold hem, for a throne | castle, great hall, best bed | 2.7 x 1.2 x 2.9 | 1049 | `bring('ca_canopy')` | Also setkit/castle.py canopy(), any size; stands against a wall |
| `ca_banner` | Long red banner with a gold crown | castle, forts, guild halls, gates | 1.3 x 0.1 x 2.1 | 197 | `bring('ca_banner')` | Also setkit/castle.py banner(), any size and colour (blue in the council room) |
| `ca_chandelier` | Great iron chandelier with twelve candles | castle, halls, temple, tavern | 1.8 x 1.7 x 1.6 | 1388 | `bring('ca_chandelier')` | Also setkit/castle.py chandelier() with its lamp |
| `ca_dais` | Three wide stone steps | throne, altar, stage | 4.5 x 2.8 x 0.4 | 954 | `bring('ca_dais')` | Also setkit/castle.py dais(), any size |
| `home_lectern` | Lectern with an open book | temple, mages' guild, scribe | 0.7 x 0.5 x 1.2 | 464 | `place('home_lectern')` |  |
| `home_column` | Stone column | temple, castle | 0.6 x 0.6 x 2.1 | 1570 | `place('home_column')` |  |
| `home_column_banner` | Column with a red banner | castle, warriors' guild | 0.6 x 0.6 x 2.1 | 2050 | `place('home_column_banner')` |  |
| `home_globe` | Globe | studies, mages' guild, castle, shipwright's office | 0.6 x 0.6 x 1.1 | 752 | `place('home_globe')` |  |
| `home_stage` | Stage with red curtains | taverns, brothel | 2.1 x 1.6 x 1.5 | 1752 | `place('home_stage')` |  |
| `out_flag` | Flag on a pole | castle, barracks, fighting pit | 1.3 x 0.7 x 2.1 | 398 | `kit only` |  |
| `cr_altar` | Dark altar with red cloth | crypts, mages' guild cellar | 1.4 x 0.9 x 1.0 | 748 | `bring('cr_altar')` |  |
| `cr_angel_statue` | Angel statue | temple, crypts | 0.8 x 0.8 x 1.6 | 2159 | `bring('cr_angel_statue')` |  |
| `st_statue_knight` | Knight statue | castle, warriors' guild, square | 1.3 x 1.3 x 2.8 | 1952 (444) | `bring('st_statue_knight')` | Made for outdoors, fits big halls |
| `st_statue_scholar` | Scholar statue | mages' guild, castle, square | 1.3 x 1.3 x 2.9 | 2153 (481) | `bring('st_statue_scholar')` | Made for outdoors, fits big halls |
| `cr_floor_medallion` | Round floor ornament | temple, mages' guild, castle | 1.8 x 1.8 x 0.0 | 728 | `bring('cr_floor_medallion')` |  |

## Stable, barn and boat shed

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `out_stall` | Horse stall with feed | stables, barn | 1.0 x 1.9 x 1.3 | 4233 (2328) | `kit only` |  |
| `out_trough_feed` | Feeding trough | stables, barn | 0.7 x 1.5 x 0.8 | 1388 (312) | `kit only` |  |
| `out_trough_water` | Water trough | stables, barn | 1.4 x 0.8 x 0.5 | 1378 (316) | `kit only` |  |
| `out_hay_bale` | Hay bale | stables, barn | 0.8 x 1.1 x 0.6 | 1250 (561) | `kit only` |  |
| `out_hay_stack` | Heap of hay | stables, barn, shack | 1.2 x 1.2 x 1.4 | 1195 (657) | `kit only` |  |
| `home_saddle` | Saddle on a stand | stables, rangers' guild | 0.8 x 0.8 x 1.4 | 1815 | `place('home_saddle')` |  |
| `fine_barrow` | Wheelbarrow | stables, barn, workshops | 1.9 x 0.7 x 0.9 | 2730 (1228) | `kit only` |  |
| `fine_boat` | Small boat on props | shipwright | 2.9 x 1.4 x 0.8 | 4606 (636) | `kit only` |  |
| `out_net_pile` | Heap of nets | fishmonger, shipwright, warehouse | 1.3 x 1.1 x 0.3 | 1696 (848) | `kit only` |  |
| `st_net_rack` | Net on a drying rack | fishmonger, shipwright | 2.0 x 0.9 x 1.6 | 3158 (701) | `bring('st_net_rack')` |  |
| `out_rope_bundle` | Coil of rope | shipwright, warehouse, stables | 0.7 x 0.8 x 0.3 | 1704 (681) | `kit only` |  |

## Fuel, tools and housework

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `fine_log_stack` | Rack of firewood | by any fire, kitchens | 1.5 x 0.9 x 0.8 | 2428 (1019) | `kit only` |  |
| `out_wood_pile` | Low pile of firewood | by any fire, sheds | 1.3 x 0.9 x 0.5 | 1408 (318) | `kit only` |  |
| `home_coal_bin` | Bin of coal | smithy, kitchens, cellars | 1.0 x 0.8 x 0.5 | 240 | `place('home_coal_bin')` |  |
| `sn_coal` | Coal box with shovel | smithy | 1.0 x 0.9 x 1.1 | 778 | `kit only` | The smithy's own |
| `fine_ore_heap` | Heap of ore | smithy, warehouse, mines | 1.5 x 1.5 x 0.6 | 1768 (405) | `kit only` |  |
| `fine_broom` | Broom | corners anywhere | 0.4 x 0.5 x 1.4 | 366 (81) | `kit only` |  |
| `fine_ladder` | Ladder | barn, stores, workshops | 0.5 x 0.7 x 2.4 | 1684 (386) | `kit only` |  |
| `sn_ladder` | Shop ladder on a rail | shops, libraries | 1.0 x 0.7 x 2.2 | 228 | `kit only` | With sn_ladder_rail |
| `fine_laundry` | Washing on a line | yards, wash houses | 2.7 x 0.9 x 2.0 | 3202 (722) | `kit only` |  |
| `yard_drying_hides` | Plain drying hides | - | 1.0 x 0.1 x 1.6 | 52 | `kit only` | Plain, nothing better yet. No better one yet |
| `yard_chopping_block_out` | Plain chopping block | - | 0.8 x 0.7 x 0.8 | 192 | `kit only` | Plain, nothing better yet. No better one yet |

## Small things for tables and shelves

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `mug_full` | Full mug | tables, bars | 0.2 x 0.1 x 0.2 | 444 | `bring('mug_full')` |  |
| `mug_empty` | Empty mug | tables, bars, shelves | 0.2 x 0.1 x 0.1 | 144 | `bring('mug_empty')` |  |
| `goblet` | Gold goblet with wine | castle, manor, altars | 0.1 x 0.1 x 0.1 | 352 | `bring('goblet')` |  |
| `jug` | Clay jug | tables, washstands, kitchens | 0.2 x 0.3 x 0.2 | 300 | `bring('jug')` |  |
| `wine` | Bottle of wine | tables, bars, shelves | 0.1 x 0.1 x 0.3 | 154 | `bring('wine')` |  |
| `bottle_wicker` | Bottle in wicker | tables, bars, shelves | 0.2 x 0.2 x 0.4 | 244 | `bring('bottle_wicker')` |  |
| `bowl` | Empty bowl | tables, kitchens | 0.2 x 0.2 x 0.1 | 168 | `bring('bowl')` |  |
| `bowl_stew` | Bowl of stew | tables | 0.3 x 0.2 x 0.1 | 384 | `bring('bowl_stew')` |  |
| `plate` | Wooden plate | tables, dressers | 0.3 x 0.3 x 0.0 | 160 | `bring('plate')` |  |
| `plate_chicken` | Roast chicken | tables, kitchens | 0.4 x 0.4 x 0.1 | 612 | `bring('plate_chicken')` |  |
| `plate_pork` | Pork chops | tables, kitchens | 0.4 x 0.4 x 0.1 | 452 | `bring('plate_pork')` |  |
| `platter_pig` | Roast pig on a platter | feasts, castle, taverns | 0.7 x 0.4 x 0.2 | 1070 | `bring('platter_pig')` |  |
| `bread` | Loaf of bread | tables, kitchens, bakery | 0.3 x 0.1 x 0.1 | 230 | `bring('bread')` |  |
| `basket` | Basket of rolls | tables, kitchens, bakery | 0.3 x 0.3 x 0.2 | 430 | `bring('basket')` |  |
| `cheese` | Cheese on a board | tables, kitchens, provisioner | 0.3 x 0.3 x 0.1 | 259 | `bring('cheese')` |  |
| `apples` | Plate of apples | tables, sideboards | 0.3 x 0.3 x 0.2 | 594 | `bring('apples')` |  |
| `flowers` | Vase of flowers | tables, sideboards, bedrooms | 0.3 x 0.2 x 0.3 | 490 | `bring('flowers')` |  |
| `books` | Pile of books | desks, nightstands, shelves | 0.3 x 0.2 x 0.1 | 431 | `bring('books')` |  |
| `map` | Rolled map | desks, war tables, shipwright | 0.5 x 0.3 x 0.0 | 128 | `bring('map')` |  |
| `coins` | Coins | bank, gambling tables, desks | 0.2 x 0.1 x 0.0 | 450 | `bring('coins')` |  |
| `cards` | Playing cards | taprooms, guard rooms | 0.3 x 0.2 x 0.0 | 36 | `bring('cards')` |  |
| `dice` | Dice and cup | taprooms, guard rooms | 0.2 x 0.1 x 0.1 | 198 | `bring('dice')` |  |
| `rag` | Folded cloth | bars, wards, kitchens | 0.2 x 0.2 x 0.0 | 100 | `bring('rag')` |  |
| `cloak` | Cloak on a hook | walls, entrances | 0.5 x 0.1 x 0.9 | 870 | `bring('cloak')` |  |
| `lute` | Lute | taprooms, living rooms, brothel | 0.6 x 0.2 x 0.1 | 394 | `bring('lute')` |  |
| `cat` | Sleeping cat | by any fire, living rooms, barn | 0.3 x 0.4 x 0.2 | 459 | `bring('cat')` |  |
| `fa_ham` | Ham in its net | kitchens, larders, butcher | 0.2 x 0.2 x 0.5 | 86 | `bring('fa_ham')` | Hangs: its top is where the hook is |

## From the crypts and mines, at home in cellars and ruins

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `cr_urns` | Clay urns, one broken | cellars, temple, crypts | 0.5 x 0.5 x 0.5 | 710 | `bring('cr_urns')` |  |
| `cr_bones` | Skull and bones | jail, dungeons, crypts | 0.5 x 0.4 x 0.2 | 569 | `bring('cr_bones')` |  |
| `cr_cobweb` | Cobweb | cellars, attics, shack, crypts | 0.4 x 0.4 x 0.6 | 204 | `bring('cr_cobweb')` |  |
| `cr_rubble` | Heap of broken stone | cellars, ruins, crypts | 0.7 x 0.7 x 0.3 | 285 | `bring('cr_rubble')` |  |
| `cr_chandelier_fallen` | Fallen iron chandelier | ruins, crypts | 0.9 x 0.8 x 0.3 | 1348 | `bring('cr_chandelier_fallen')` | Hung up it could light a hall: not tried |
| `cr_floor_grate` | Iron floor grate | cellars, jail, fighting pit | 1.0 x 1.0 x 0.1 | 324 | `bring('cr_floor_grate')` |  |
| `cr_wall_grille` | Barred stone arch | jail, crypts | 1.1 x 0.5 x 1.9 | 2128 | `bring('cr_wall_grille')` |  |
| `cr_wall_alcove` | Stone alcove with candles | temple, crypts | 1.1 x 0.5 x 1.9 | 2078 | `bring('cr_wall_alcove')` |  |
| `cr_wall_niche_bones` | Bone niche | crypts | 1.1 x 0.5 x 1.9 | 2896 | `bring('cr_wall_niche_bones')` |  |
| `cr_sarcophagus` | Tomb with a stone figure | temple crypt, crypts | 1.4 x 0.8 x 0.9 | 1656 | `bring('cr_sarcophagus')` | cr_sarcophagus_open is broken open |
| `cr_sarcophagus_open` | Broken tomb | crypts | 1.5 x 1.2 x 0.7 | 1848 | `bring('cr_sarcophagus_open')` |  |
| `mi_canary_cage` | Plain bird cage | - | 0.3 x 0.3 x 0.5 | 204 | `bring('mi_canary_cage')` | Plain, nothing better yet. Plain colours, used nowhere |
| `mi_winch` | Plain winch | - | 1.2 x 0.8 x 1.0 | 1256 | `bring('mi_winch')` | Plain, nothing better yet. Plain colours, used nowhere |
| `mi_pump` | Plain pump | - | 0.5 x 0.9 x 1.1 | 800 | `bring('mi_pump')` | Plain, nothing better yet. Plain colours, used nowhere |
| `st_mine_beam` | Timber mine frame | mines, cellars | 2.6 x 0.8 x 2.6 | 1499 (673) | `bring('st_mine_beam')` |  |
| `st_mine_cart` | Mine cart with ore | mines, smelting yards | 1.5 x 0.8 x 1.0 | 5000 (2099) | `bring('st_mine_cart')` |  |
| `st_rock_pile_b` | Pile of stones | mines, ruins, cellars | 1.4 x 1.6 x 0.5 | 4800 (1915) | `bring('st_rock_pile_b')` |  |

## Your hero's weapons and tools, for racks and walls

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `sword_t1` | Sword | armoury, walls, racks | 0.3 x 0.1 x 0.9 | 6264 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `battle_axe_t1` | Battle axe | armoury, walls | 0.3 x 0.1 x 0.8 | 1768 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `bardiche_t1` | Bardiche | armoury, barracks | 0.2 x 0.1 x 1.7 | 4080 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `mace_t1` | Mace | armoury, walls | 0.2 x 0.2 x 0.7 | 2232 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `spear_t1` | Spear | armoury, barracks | 0.1 x 0.1 x 2.6 | 3860 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `dagger_t1` | Dagger | tables, armoury | 0.1 x 0.0 x 0.3 | 3936 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `bow_t1` | Bow | bowyer, rangers' guild | 0.3 x 0.1 x 1.4 | 2970 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `quiver_t1` | Quiver of arrows | bowyer, rangers' guild | 0.2 x 0.1 x 0.6 | 1598 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `quarterstaff_t1` | Quarterstaff | guilds, corners | 0.1 x 0.0 x 2.2 | 748 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `magic_staff_t1` | Magic staff | mages' guild | 0.1 x 0.1 x 2.0 | 4952 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `wand_t1` | Wand | mages' guild, tables | 0.1 x 0.0 x 0.3 | 2220 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `spellbook_t1` | Open spellbook | mages' guild, lecterns | 0.4 x 0.3 x 0.2 | 444 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `spell_focus_t1` | Spell crystal | mages' guild, tables | 0.1 x 0.1 x 0.1 | 164 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `plate_shield_t1` | Plate shield | armoury, walls | 0.6 x 0.1 x 0.9 | 5436 | `kit only` | Four looks, _t1 (crude) to _t4 (divine) |
| `wooden_shield` | Wooden shield | barracks, walls | 0.6 x 0.3 x 0.6 | 644 | `kit only` |  |
| `smith_hammer` | Smith's hammer | smithy, workbenches | 0.2 x 0.1 x 0.4 | 650 | `kit only` |  |
| `pickaxe` | Pickaxe | smithy, stores, mines | 0.5 x 0.1 x 0.8 | 650 | `kit only` |  |
| `wood_axe` | Wood axe | by firewood, carpenter | 0.2 x 0.1 x 0.7 | 650 | `kit only` |  |
| `fishing_rod` | Fishing rod | fishmonger, corners | 0.2 x 0.1 x 2.0 | 650 | `kit only` |  |

## Stable, barn and boat shed

| Id | What it is | Rooms | Width x depth x height | Triangles (light copy) | In a set script | Note |
|---|---|---|---|---|---|---|
| `fa_plough` | Plough | barn, farm yards | 2.3 x 0.6 x 0.9 | 316 | `bring('fa_plough')` | Rests on the ground |
| `fa_hay_fork` | Hay fork | barn, stables, shed | 0.3 x 0.0 x 1.7 | 58 | `bring('fa_hay_fork')` | Leans: put it against a wall |
| `fa_scythe` | Scythe | barn, shed | 0.7 x 0.1 x 1.5 | 58 | `bring('fa_scythe')` | Hangs on a wall, blade down |
| `fa_hurdle` | Hurdle of woven twigs | barn, stables, folds | 0.9 x 0.1 x 1.0 | 432 | `bring('fa_hurdle')` | Side of a pen, .9 long |
| `fa_hay_rack` | Hay rack for a wall | barn, stables | 0.4 x 1.5 x 0.8 | 180 | `bring('fa_hay_rack')` | Hangs on the west wall |
| `fa_stall_side` | Side of a horse's stall | barn, stables | 3.6 x 0.2 x 1.5 | 208 | `bring('fa_stall_side')` | 3.5 long with its post; stalls 2.2 wide |

## Do not use: the same model again, or a plain one that has a better

| Id | What it is | Use | Why | Note |
|---|---|---|---|---|
| `straw_bed_m` | "Straw bed" | `bed_m` | the same model | Only a tinted copy: there is no real straw bed yet |
| `bunk_m` | "Bunk" | `bed_m` | the same model | Only a tinted copy: there is no real bunk bed yet |
| `sick_bed_m` | "Sick bed" | `bed_m` | the same model | Only a tinted copy: there is no real hospital cot yet |
| `armchair` | Plain armchair | `home_armchair` | better or finer |  |
| `settle` | Plain settle | `fine_bench` | better or finer |  |
| `bench` | Plain bench | `home_dining_bench` | better or finer |  |
| `yard_tavern_bench` | Plain bench with a mug | `home_dining_bench` | better or finer |  |
| `side_table` | Plain table | `home_dining_table` | better or finer |  |
| `long_table` | Plain long table | `home_dining_table` | better or finer | Still the long board of the taverns outside |
| `bar_m` | Bar counter block | `sn_bar_1` | better or finer | Shows a joint at every tile; counters are one piece |
| `bar_gate` | Plain counter gate | `dr_bar` | better or finer |  |
| `chest` | Plain chest | `chest_m` | better or finer |  |
| `shelf` | Plain shelf | `sn_shelf_jars` | better or finer |  |
| `cask` | Two casks, plain | `home_cask_rack` | better or finer |  |
| `barrel` | Plain barrel | `st_barrel` | better or finer |  |
| `yard_barrels_1` | Plain barrel | `st_barrel` | better or finer | Same shape as "barrel" |
| `yard_barrels_2` | Two plain barrels | `st_barrel` | better or finer |  |
| `yard_barrels_3` | Three plain barrels | `st_barrel` | better or finer | STILL USED in new workshops, castle and warehouse |
| `yard_keg_stack` | Plain stacked kegs | `home_cask_rack` | better or finer |  |
| `mi_ore_crate` | Crate of ore | `fine_ore_heap` | better or finer | Plain colours, used nowhere |
| `crate` | Plain crate with sack | `st_crate` | better or finer |  |
| `yard_crates_1` | Plain crate | `st_crate` | better or finer |  |
| `yard_crates_2` | Two plain crates | `fine_crates` | better or finer |  |
| `yard_crates_3` | Three plain crates | `fine_crates` | better or finer |  |
| `st_sack` | Tied sack | `fine_one_sack` | better or finer | A second sack of the same kind |
| `yard_sacks_1` | Plain sack | `fine_one_sack` | better or finer |  |
| `yard_sacks_2` | Two plain sacks | `fine_sacks` | better or finer |  |
| `yard_sacks_3` | Three plain sacks | `fine_sacks` | better or finer |  |
| `hearth` | Plain hearth | `fireplace_m` | better or finer |  |
| `gy_candles` | Three candles on stone | `cr_candle_cluster` | better or finer |  |
| `mi_torch_wall` | Wall torch, second version | `torch_wall_m` | better or finer | The mines' own; indoors use torch_wall_m |
| `lantern` | Plain lantern | `lantern_wall_m` | better or finer |  |
| `candles` | Plain candles | `cr_candle_cluster` | better or finer |  |
| `mi_lantern_hook` | Plain hanging lantern | `lantern_wall_m` | better or finer | Used nowhere |
| `yard_herbs_hanging` | Plain hanging herbs | `home_herb_rail` | better or finer | STILL USED in the kitchens of new homes |
| `yard_anvil_out` | Plain anvil on a stump | `sn_anvil_m` | better or finer |  |
| `yard_quench_barrel` | Plain water barrel | `sn_quench_m` | better or finer |  |
| `mi_smelter` | Smelter | `sn_smelter_m` | the same model | Used nowhere |
| `home_bow_table` | Table of bows and arrows | `home_t2_bow_table` | better or finer |  |
| `yard_glow_bottles` | Plain crate of bottles | `shelf_bottles_m` | better or finer |  |
| `home_axe_wall` | Axes on the wall | `home_t2_axe_wall` | better or finer |  |
| `home_bow_wall` | Bows on the wall | `home_t2_bow_wall` | better or finer |  |
| `home_shield_wall` | Shield display | `home_t2_shield_wall` | better or finer |  |
| `home_suit_plate` | Suit of plate armour | `home_t2_suit_plate` | better or finer |  |
| `home_suit_leather` | Suit of leather armour | `home_t2_suit_leather` | better or finer |  |
| `fw_shield` | Shield with crossed swords | `shield_swords_m` | the same model | The forts' copy |
| `fw_tapestry` | Woven tapestry | `tapestry_m` | the same model | The forts' copy |
| `home_t2_armour_table` | Armour on stands on red cloth, tier 2 | `home_t2_armour_flat` | better or finer | Weapons on show are of tier 2 (30 December) |
| `mi_dummy` | Training dummy | `training_dummy_m` | the same model |  |
| `mi_target` | Archery target | `archery_target_m` | the same model |  |
| `out_cell_bars` | Iron fence | `home_cell_grille` | better or finer | Never indoors (your rule) |
| `yard_hay_bales` | Plain hay bales | `out_hay_bale` | better or finer |  |
| `yard_trough_out` | Plain trough | `out_trough_water` | better or finer |  |
| `yard_coal_heap` | Plain heap of coal | `home_coal_bin` | better or finer | STILL USED in new smithies |
| `yard_log_pile` | Plain pile of logs | `fine_log_stack` | better or finer |  |
| `yard_tool_rack_out` | Plain tool rack | `home_tool_wall` | better or finer |  |
| `mi_tools` | Plain tools | `home_tool_wall` | better or finer | Used nowhere |
| `cr_torch_wall` | Wall torch | `torch_wall_m` | the same model | The crypts' copy |
| `cr_lantern_wall` | Wall lantern | `lantern_wall_m` | the same model | The crypts' own picture of the same lantern |
| `cr_floor_light` | Standing candelabra | `floor_light_m` | the same model | The crypts' own picture of the same one |
| `cr_skull_mounted` | Mounted horned skull | `skull_mounted_m` | the same model | The crypts' own picture of the same one |
| `cr_shackles` | Shackles with keys | `shackles_m` | the same model | The crypts' own picture of the same ones |
| `cr_chest` | Iron-bound chest | `chest_m` | the same model | Used nowhere |
| `cr_iron_rail` | Iron railing between stone posts | `home_cell_grille` | better or finer | Iron fence: never in houses (your rule) |
| `mi_chest` | Iron-bound chest | `chest_m` | the same model | Used nowhere |
| `mi_lantern_wall` | Wall lantern | `lantern_wall_m` | the same model | Used nowhere |

## Made in the script, not a file

Finished buildings also have pieces that Python draws. Call them, don't write them again.

| Where | What |
|---|---|
| `setkit/furniture.py` | bar counter in one piece with its swinging gate, booth, round and long tables, benches, kegs, barrels, crates, sacks, shelves, chest, plank door |
| `setkit/clutter.py` | bottles, jars, candles, candle ring, mug row, hanging herbs, coat, picture, hanging lantern, string of lights, any rug, fire, smoke, dog |
| `setkit/outside.py` | wall lantern with its light, chimney, tub, vine, steps |
| `sets/tavern_garden.py` | domed bread oven, stew on a hearth, blue painted dresser and boards, copper bar lamps, blue rug, loaves, bread basket, climbing vines, grapes, flower pots, orange tree, arched glass doors |
| `sets/tavern_hearth.py` | great hearth, L-shaped corner stair with a cupboard under it, bar with lit bottles, guest rooms with timber walls |
| `sets/villa_terrace.py` | dining chairs, china, brass candlesticks, chandelier, curtains, panelled walls, carved sideboard, kitchen worktable and cupboard, stair with newel posts, urns, roses, garden table (waits for the owner's yes) |

