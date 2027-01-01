# World rebuild: task board

Made by `board.py`; do not edit by hand. The instructions are in `GUIDE.md` and `stages/`.

**How to read it** (30 December 2026). Speed, the phone and random checks of whole regions come at the very end by the owner's word (S3-33, S3-34, S4-13, S5-26, S5-28), so they keep no other task open. The buildings (S3-14 to S3-30, S3-36) are the building agent's on the owner's PC. **Their final light is stage 6 (31 December): one task for each building, open to every helper, guide `BAKING.md`.** All open items in one list: the same hand-over, part 3.

**177 of 256 done.** Of the other 79, 15 have a part that the owner approved and that is on GitHub (`+`), and 64 have no such mark (a guess: 30 hours). Claimed now: 13. Waiting for the owner: 0. Blocked or set aside: 5.

`[x]` done: on GitHub and approved. `[+]` a part is approved and in, the last column says what is LEFT. `[~]` claimed (`[~+]` with a part in), `[?]` waiting for the owner, `[!]` blocked or set aside, `[ ]` open (ready when everything it needs is done).


## Stage 1 (23 of 23 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S1-01 | Branch, folders and shader globals | S | - | cloud-a | done, commit 5b2cd21: Linux cloud machine, Godot 4.7.2, stand-in for check.ps1: import clean; 376 tests, 374 p |
| [x] | S1-02 | The texture library | L | S1-01 | cloud-a | done, commit 57b7519: SEAMS OK 64; BRIGHTNESS OK; Godot loads 64 layers of 512; fresh reviewer (Opus) names 16 |
| [x] | S1-03 | The set kit | L | S1-01 | cloud-a | done, commit 57b7519: both plans of tavern_hearth are built only with setkit; sunk() and walk() print no NOTE; |
| [x] | S1-04 | The bake tools and one command to build a set | M | S1-01 | cloud-a | done, commit 57b7519: BAKE OK toy 49%, tavern front 35%, back 35%; front 1380 s, back 1393 s at 1536 px, 64 sa |
| [x] | S1-19 | The owner's models, made light | L | S1-01 | cloud-a | done, commit 57b7519: MODEL OK 31 of 31 models_in; ARRAY OK; SHEET OK; Godot loads 64 layers; reviewer: none l |
| [x] | S1-23 | The other 60 models, made light | M | S1-19 | cloud-a | done, commit 6fe558d0: MODEL OK 91 of 91 (60 new, both palms: they came without a picture and are coloured by  |
| [x] | S1-05 | The tavern (owner approves) | XL | S1-02, S1-03, S1-04, S1-19 | cloud-a | approved by the owner: "After making those listed fixes then, phase 2 is approved." |
| [x] | S1-06 | The set gate and the critic | M | S1-04 | cloud-a | done, commit 57b7519: GATE PASS toy and tavern_hearth; three broken copies fail with the right line; critic: F |
| [x] | S1-07 | The tavern baked | M | S1-05, S1-06 | cloud-a | done, commit 57b7519: GATE PASS tavern_hearth, 30 lines, both plans, light 1536, map 35% used; 6.9 MB a plan a |
| [x] | S1-08 | Sets in Godot | L | S1-01, S1-04 | cloud-a | done, commit 57b7519: check.py --only world3d passes; the toy and the tavern open and close, S and E |
| [x] | S1-09 | The lab scene | M | S1-08 | cloud-a | done, commit 57b7519: check.py --only world3d passes; lab shows toy, both taverns, hours, dressings, people |
| [x] | S1-10 | The hours of the day | M | S1-09 | cloud-a | done, commit 57b7519: sky clock tests pass; pictures at 0, 6, 12, 18, 22 h |
| [x] | S1-11 | The light grid | M | S1-09 | cloud-a | done, commit 57b7519: light grid tests pass; lamps of the room reach street and people |
| [x] | S1-12 | The hero inside the light | L | S1-08, S1-10 | cloud-a | done, commit 57b7519: six hero looks before and after: 0.0% of pixels differ; 18 hero tests pass; reviewer: co |
| [x] | S1-13 | Fire, smoke and dust | M | S1-09 | cloud-a | done, commit 57b7519: flame, embers, smoke, dust, candles in the lab; go out by day and when closed |
| [x] | S1-14 | Dressing the tavern | M | S1-08, S1-07 | cloud-a | done, commit 57b7519: 30 goods, 42-50 calls for the room without people; reviewer named poor, common, rich cor |
| [x] | S1-15 | Quality steps and measuring | M | S1-10, S1-11 | cloud-a | done, commit 57b7519: draw calls Low 152, Med-Low 145, Med 187; six steps switch live; speeds need the phone ( |
| [x] | S1-16 | Walking in | M | S1-12, S1-13, S1-14 | cloud-a | done, commit 57b7519: show runs 25 s; hero, barmaid, guests walk and sit; about 198 calls |
| [x] | S1-20 | Kit pieces for one tavern | L | S1-02, S1-03, S1-04, S1-19 | cloud-a | done, commit 57b7519: 63 pieces, 35 ids of the generator, all with a model; floor bake fault fixed |
| [x] | S1-21 | The kit tavern stands | XL | S1-20, S1-08, S1-09, S1-10, S1-11, S1-13, S1-14 | cloud-a | done, commit 57b7519: test_w3_kit passes; --swaps OK, no leak in 22 changes; same room as tavern_hearth |
| [x] | S1-22 | Side by side | M | S1-16, S1-21 | cloud-a | done, commit 57b7519: compare.md; blind 36 of 36 for the finished tavern; critic night: A pass, B repeat 0.20 |
| [x] | S1-17 | On the owner's phone | M | S1-15, S1-16, S1-22 | cloud-a | done, commit ef51d43: Owner's Pixel 8: six steps, both taverns, 12 and 22 h, in measurements.md; heat run, scr |
| [x] | S1-18 | The owner decides (owner approves) | S | S1-17 | cloud-a | approved by the owner: "A mix / 3 / Make it a slider / After making those listed fixes then, phase 2 is approv |

## Stage 2 (42 of 42 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S2-24 | The newest main comes in | S | S1-18 | cloud-a | done, commit c39eafa: merge of main da298b7; stow and off hand in ActorRig; whole suite 382 of 383, plants rep |
| [x] | S2-25 | The people's pictures take less memory | L | S2-24 | cloud-a | done, commit c39eafa: lab at Ultra 1,465 -> 240 MB of textures; files 233 -> 247 MB; six pairs blind (Opus): c |
| [x] | S2-26 | What the reviewers found | M | S1-18 | helper-tavern | done, commit 693545b: Commit 693545b. check_set.py tavern_hearth: GATE PASS, both plans (54018 and 53343 trian |
| [x] | S2-01 | The 2D world stops drawing | M | S1-18 | helper-2d-off | done, commit 3f40478: w3 test world3d,town,stream,interior,mines,waystation,nav with the building art fetched: |
| [x] | S2-02 | The new view beside the game | L | S2-01 | helper-view | done, commit 09d2504a: Commit 09d2504a. w3 test world3d on the merged world3d: 31 of 31. w3 test loading,telep |
| [x] | S2-03 | Far places and upper floors | M | S2-02 | helper-view | done, commit 4bad0365: w3 test world3d: 43 of 43 (new: upstairs is above, 20 cells and two floors; moving the  |
| [x] | S2-04 | The ground | L | S2-01 | helper-ground | done, commit ea4bf51: Commit ea4bf51. w3 test ground on the merged world3d: 13 of 13 (four new in tests/test_w |
| [x] | S2-05 | A street worth walking on | M | S2-04, S1-14, S2-37 | coordinator | done, commit 01fe0ba1: Owner's review page, 27 Dec, 22:29: 'Mark everything now indicated no in this document  |
| [x] | S2-06 | Lamps and walls for the light grid | M | S2-02, S1-11 | helper-houses | done, commit 6f269fe: Commit 6f269fe. w3 test world3d on the merged branch: 46 of 47, the one failure was my n |
| [x] | S2-07 | The catalogue: finished buildings first, the kit second | L | S1-18, S1-07, S1-08 | helper-catalogue | done, commit 3b6772b: w3 test world3d,interior on 3b6772b (after the merge with S2-14's first push): 20 passed |
| [x] | S2-08 | The stations of smithy and store | M | S1-18, S1-23 | helper-tavern | done, commit 7d03ed9: 7d03ed9. w3 test world3d 47 passed, 2 failed, the two that also fail without it (walker  |
| [x] | S2-09 | Kit pieces: timber whole, and fieldstone | XL | S1-18, S1-20 | helper-kit | done, commit f2e7055: ids.sh over ten worlds (1-9, 12; 413 timber and 238 fieldstone houses): 248 + 258 ids, n |
| [x] | S2-10 | Kit pieces: log, castle stone, sandstone, adobe | XL | S2-09 | helper-kit | done, commit 60064749: Six styles stand and pass their tests (its own proof of 02:39). A fresh reviewer still  |
| [x] | S2-11 | Things that stand in a street | L | S1-18, S1-14, S1-23 | helper-catalogue | done, commit dd0656cd: Closed by the coordinator, 2026-12-26: the owner, 26 Dec: 'All street assets approved'. |
| [x] | S2-12 | Everybody has a body | M | S2-02, S1-12, S2-25 | helper-view | done, commit b49dfbc0: w3 test world3d: 33 of 33 (two new: every walker gets a body and loses it, with 30 anim |
| [x] | S2-13 | Townsfolk in 3D | L | S2-12 | helper-folk | done, commit b601f7e7: Bodies for all 43 looks are in since b601f7e7 and the owner approved them ('Happy with  |
| [x] | S2-14 | Street trees and hedges | L | S1-18, S1-03 | helper-trees | done, commit c17e179: Pushed c17e179. trees_town.py gives the same 18 files twice (md5), with plain Python and |
| [x] | S2-28 | Everyone finds a seat in a booth | S | S2-07 | helper-catalogue | done, commit 2282f76: w3 test world3d,interior,tavern,squares,roles on 2282f76: 37 passed, 1 failed (fort kit, |
| [x] | S2-29 | The trees made again (owner approves) | L | S2-14 | helper-hedges | approved by the owner: "Make solid, 1 more pass on all hedges to make leaves more separeted and realistic. The |
| [x] | S2-30 | The doors | S | S1-18, S1-03 | helper-catalogue | done, commit fcfc4eb: fcfc4eb. Seven kinds (15 pieces, 336 KB), each leaf 224 to 288 triangles; 3 new tests pa |
| [x] | S2-31 | The previous kit in real 3D: stairs, then one house (owner approves) | L | S2-09 | helper-kit | approved by the owner: "Stairs approved. / 3 fine relief" |
| [x] | S2-32 | The library made again (owner approves) | L | S1-18 | coordinator | approved by the owner: "Flat roof of stone houses in bricks approved, 27 December; the walls had no remark" |
| [x] | S2-33 | Daylight and night outdoors | M | S1-18 | helper-light | done, commit baf4e2c: Second round pushed: night calm and grey (light.json, MOON_GREY 0.62, grass greyed by mo |
| [x] | S2-34 | Houses with a shape | L | S2-39 | coordinator | done, commit 01fe0ba1: Owner's review page, 27 Dec, 22:29: 'Mark everything now indicated no in this document  |
| [x] | S2-35 | The doors, a second look (owner approves) | S | S2-30 | coordinator | approved by the owner: "Doors look good; the steps at the timber door approved, 27 December" |
| [x] | S2-36 | Green at the foot of walls | M | S2-29, S2-37 | coordinator | done, commit 01fe0ba1: Owner's review page, 27 Dec, 22:29: 'Mark everything now indicated no in this document  |
| [x] | S2-38 | The ground tiles, one by one (owner approves) | L | S2-04 | coordinator | approved by the owner: "Yes (tapped on the review page for the dunes, version 5, 28 December)" |
| [x] | S2-42 | A smithy and a store with everything in its place | M | S2-08, S2-15 | helper-tavern | done, commit 450664f5: Tests: tests/test_w3_stations.gd (old rooms of versions 5 and 8 the same for seeds 7 an |
| [x] | S2-37 | One corner of the world (owner approves) | S | S2-31 | helper-houses | approved by the owner: "Yes (phase 2 review page, 27 December 2026)" |
| [x] | S2-39 | The kit in the approved look: timber whole, then the other styles (owner approves) | XL | S2-31 | helper-sandstone | approved by the owner: "All six styles: castle roof all stone, stone roofs in brick and the desert look approv |
| [x] | S2-40 | Room for a street on the phone | L | S2-25 | coordinator | done, commit 64bfed20: "Yes, close phase 2 and move speed to the end" (owner, 28 December). NOT reached: 17 to |
| [x] | S2-41 | A curb along the town roads (owner approves) | M | S2-04 | helper-light-b | approved by the owner: "2 yes (Curb: use it along all town roads?), 2026-12-25" |
| [x] | S2-27 | Any house from the kit | L | S2-07, S2-09 | helper-houses | done, commit 20bc093: Commit 20bc093. check_house.py house blacksmith general_store --seeds=5: HOUSE PASS (15  |
| [x] | S2-15 | Houses in the running game | L | S2-02, S2-06, S2-07, S2-27 | helper-houses | done, commit c9ff0cf: Commit c9ff0cf. w3 test world3d on the pushed state: 53 passed, 0 failed, 4 of them new  |
| [x] | S2-16 | Things drawn over the world | M | S2-12, S2-15 | helper-houses | done, commit d6bc8bc: Commit d6bc8bc. Tests on the merged state (39fc36e + S2-42): world3d 69 of 69, and taver |
| [x] | S2-17 | Doors | M | S2-15, S2-35 | coordinator | done, commit 01fe0ba1: Owner's review page, 27 Dec, 22:29: 'Mark everything now indicated no in this document  |
| [x] | S2-18 | The test street | M | S1-18, S2-07, S2-08, S2-25, S2-27, S2-32, S2-34, S2-37, S2-39, S2-40, S2-42 | coordinator | done, commit 64bfed20: "Yes, close phase 2 and move speed to the end" (owner, 28 December). No separate test s |
| [x] | S2-19 | Life in the street | M | S1-18, S2-18, S2-11, S2-29, S2-36 | coordinator | done, commit 64bfed20: "Yes, close phase 2 and move speed to the end" (owner, 28 December). Leaves, moths, spa |
| [x] | S2-20 | Pictures of places, and the day limits | M | S1-18, S2-18 | coordinator | done, commit 64bfed20: "Yes, close phase 2 and move speed to the end" (owner, 28 December). tools/world3d/shot |
| [x] | S2-21 | Quality steps in the game | M | S2-04, S2-15, S1-15 | helper-houses | done, commit 410f0ae: Pushed as the commit named S2-21 above this one. Tests: world3d 73 of 73, and setting, h |
| [x] | S2-22 | The street on the phone | M | S2-13, S2-17, S2-19, S2-20, S2-21 | coordinator | done, commit 64bfed20: "Yes, close phase 2 and move speed to the end" (owner, 28 December). Measured on the ph |
| [x] | S2-23 | The owner sees the street (owner approves) | S | S2-22 | coordinator | approved by the owner: "Yes, close phase 2 and move speed to the end" |

## Stage 3 (32 of 35 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S3-01 | Layout version 9 and its lots | M | - | gen-stage3 | done, commit bece1697: w3 test old layouts, lots are big enough, settlement, interior: pass; seed 7 at the siz |
| [x] | S3-02 | Which building stands where | L | S3-01 | gen-stage3 | done, commit 5860149c: w3 test old layouts, lots, what stands where, tavern, cache: 17 pass; no kit piece miss |
| [x] | S3-03 | Streets for bigger buildings | XL | S3-02 | gen-stage3 | done, commit 0286264d: Streets on uneven lines, long blocks, one lot in nine green; wall radius 88: every trad |
| [x] | S3-04 | A bigger city | L | S3-03 | gen-stage3 | done, commit 2c746def: Site 280, wall 88 (the plan expected 300 to 330 and 95 to 110). Worlds 1-9 and 12: ever |
| [x] | S3-05 | Living in the new buildings | L | S3-02 | coordinator | done, commit 01fe0ba1: tests/test_w3_living.gd in worlds 7, 9, 12, 3 (W3_SEED); sim_flipflop 2 h layout 9 with |
| [x] | S3-06 | Light first | L | S3-04 | coordinator | done, commit 0016433b: Owner, 27 Dec evening, on where the lights stand at night, version 7: Yes. 356 picked t |
| [x] | S3-07 | Old saves move in | M | S3-05, S3-06 | coordinator | done, commit 3846320c: tests/test_w3_save.gd: land under the new city moves with house, goods and crops; land  |
| [x] | S3-08 | A town inspector | M | S3-05 | coordinator | done, commit 01fe0ba1: town_check on 30 settlements in 224 s: models, overlap, doors, repeats, light, yards, t |
| [x] | S3-09 | Walls, gates and towers | L | S2-11 | coordinator | done, commit a2c8d233: Gates: 90 test cities, each gate has its arch and two towers, no road breaks through a  |
| [x] | S3-10 | The square (owner approves) | L | S2-11, S3-06 | coordinator | approved by the owner: "Push the square" |
| [x] | S3-11 | Yards and gardens | M | S3-03, S2-11, S2-14 | coordinator | done, commit 9cebf892: Yards version 6, 17 kinds, approved on the review page of 27 December. Weight (up to 25 |
| [x] | S3-12 | Lamps with a daily life | M | S3-05, S3-06 | coordinator | done, commit 3846320c: Lamplighter's round and SetLayer.evening tested (test_w3_lamps, test_w3_town); seven pi |
| [x] | S3-13 | Villages, farmland and lanes | L | S3-04, S2-14, S1-23 | coordinator | done, commit 5717b35d: Fields, trails, windmill and scarecrow approved 28 December, guests at tables, notice b |
| [x] | S3-14 | Three more taverns | XL | S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): tavern_garden, tavern_ga |
| [x] | S3-15 | Two inns | L | S1-23 | buildings | done, commit 940e988c: Out of the game: "Let's remove inns from the game and taverns will serve as the inn as  |
| [x] | S3-16 | Homes, shacks and manors | L | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): lane_house, board_shack, |
| [x] | S3-17 | Three villas | L | S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): garden_villa and villa_t |
| [x] | S3-18 | The castle | XL | S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): castle_court, castle_ste |
| [x] | S3-19 | Smithies and stores | M | S3-37, S2-08 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): smithy_hatch and store_w |
| [x] | S3-20 | Alchemist and tailor | M | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): brew_gable and cloth_gab |
| [x] | S3-21 | Bank, barracks, jail | L | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): coin_house, barrack_yard |
| [x] | S3-22 | Bowyer and carpenter | M | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): bow_gable and timber_yar |
| [x] | S3-23 | Provisioner, fishmonger, shipwright | L | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): larder_stall, fish_hatch |
| [x] | S3-25 | Jeweler, scribe, hospital, parlour house | L | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): quill_house, heal_house, |
| [x] | S3-26 | Stables, warehouses, trader's yard | L | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): stables_yard, warehouse_ |
| [x] | S3-28 | The three guilds | XL | S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): sword_hall, star_library |
| [x] | S3-29 | The temple | L | S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): light_temple, lit and op |
| [x] | S3-30 | Farmhouses, barns, shed | M | S3-37, S1-23 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): farmhouse_yard, barn_por |
| [x] | S3-36 | The fighting pit | S | S3-37 | buildings | done, commit 940e988c: Approved by the owner on the review page (30 and 31 December): open_pit, lit and open f |
| [x] | S3-37 | How the generator furnishes a room | L | - | fade-helper | done, commit c4cbbc45: tests: older worlds' rooms unchanged (hash of seeds 7, 9), 40 buildings of version 9: o |
| [x] | S3-31 | Trips, quests and maps in the new city | M | S3-07 | coordinator | done, commit c6d5d6e5: tests/test_w3_places.gd in worlds 7 and 9: quests, trips, map and start places; all of  |
| [x] | S3-32 | Stand-ins for what is not made yet | L | S2-04, S2-12, S3-08 | coordinator | done, commit e691af7f: Walk through all kinds of places, 18 pictures, nothing missing once the pier was made ( |
| [ ] | S3-33 | A full town at full speed **ready** | L | S3-10, S3-11, S3-12, S3-13, S3-32 | - |  |
| [ ] | S3-34 | The art critic walks the world | L | S3-33, S3-14, S3-15, S3-16, S3-17, S3-18, S3-19, S3-20, S3-21, S3-22, S3-23, S3-25, S3-26, S3-28, S3-29, S3-30, S3-31, S3-09, S3-36 | - |  |
| [ ] | S3-35 | The new world becomes the game (owner approves) | M | S3-34 | - |  |

## Stage 4 (4 of 13 done, 8 more in part)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [+] | S4-01 | The tree maker grows up | L | S3-35 | - | LEFT: far versions of a tree (levels 2 and 3; every tree has one level today: part of the speed work) and autumn colours. The tool is tools/world3d/pieces/trees_town.py, not tree_maker.py |
| [+] | S4-02 | The trees of the realm | L | S4-01 | - | LEFT: a felled tree leaves no stump and does not tip over; young, old and autumn looks of each kind. In: oak, birch, pine, willow, the giant oak, ferns, brambles, hazels, stumps and trunks of the wood |
| [x] | S4-03 | Woods by the thousand | L | S4-02 | coordinator | done, commit 6cef2249: WoodLayer (--wood3d=0 = off): a giant oak, birch rims, 130,000 to 174,000 triangles at  |
| [x] | S4-04 | Grass you wade through | L | S3-35 | coordinator | done, commit 39fc36e: Grass3D: lawn, meadow and tall grass, wind, blades bend at the hero's legs, few flowers  |
| [+] | S4-05 | The forest floor **ready** | M | S4-03 | - | LEFT: boulders that show their ore and shrink as they are mined; patches of moving light under the crowns by day. In: litter, fallen trunk, boughs, stumps, brambles |
| [+] | S4-06 | Roads, bridges and waystones | L | S3-35 | - | LEFT: bridges (none is made; a ford or stepping stones come with the rivers), carts and traders on the road. In: shrine, milestone, signpost, standing stones (WaysideLayer, --only=beside), the waystone's arch (da427545, 'Waystone gate: Yes') |
| [~+] | S4-07 | Water | L | S3-35 | countryside | LEFT: the mouths of the great rivers; the wide rivers with current are approved but end in the sea, so they wait for the mouth; the hill beside the falls' rock |
| [x] | S4-08 | Heights in the country | L | S4-05 | coordinator | done, commit 39fc36e: Rolling hills, rocky ledges, sunken water, slower uphill (the owner's 14 answers of 25 D |
| [x] | S4-09 | Weather | M | S4-04, S4-07 | coordinator | done, commit 98c949e8: Weather3D: clear, cloudy, mist, rain, storm, tree wind, rings on water; tests/test_w3_w |
| [+] | S4-10 | Light and life in the wild **ready** | M | S4-03, S4-04 | - | LEFT: by day: sun shafts through the crowns, butterflies, birds and deer in the country (AmbientLife has leaves, moths and town pigeons only). In: moonlit nights with fireflies (WildNight, --wildnight=0 = off) |
| [+] | S4-11 | Things to gather **ready** | M | S4-04 | - | LEFT: ore rocks above ground with a glint by kind that shrink as they are mined (as S4-05). In: all twelve plants (the first three: 'Wild berries: Yes'), fishing spots ('Fishing: Yes', 16410a7b) |
| [+] | S4-13 | The meadow is judged | L | S4-05, S4-06, S4-08, S4-09, S4-10, S4-11 | - | LEFT: a second random check after the sea mouths and wide rivers; graveyards weigh 463,000 to 778,000 triangles; the phone test comes at the very end. In: 139 random places judged (critic_meadow.md), five faults mended |
| [ ] | S4-14 | The owner walks in the forest (owner approves) | S | S4-13 | - |  |

## Stage 5 (13 of 35 done, 7 more in part)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S5-01 | Swamp ground and black water | M | S4-14 | coordinator | done, commit 96d32bea: Ground, water's edge, mist and dim light stand in the swamps of the 3D view; tests/test |
| [+] | S5-02 | What grows in the swamp | L | S5-01, S4-02 | - | LEFT: a check that every bog_ name of the generator has a piece was never recorded. In: the owner's mushroom trees, dead trees, reeds, lily pads, glowing plants, boardwalks, lanterns, bog huts (SwampLayer, SwampKit) |
| [ ] | S5-03 | The swamp as a signature place (owner approves) | M | S5-02 | - |  |
| [+] | S5-04 | Desert: dunes and wind | L | S4-14 | - | LEFT: moving sand, dust devils, sandstorm and heat shimmer: nothing of it was found in the code |
| [x] | S5-05 | Oases, ruins and desert plants (owner approves) | L | S5-04 | coordinator | approved by the owner: "Push both" |
| [x] | S5-30 | The desert style: add-ons for the kit, on two homes (owner approves) | L | S4-14 | coordinator | approved by the owner: "Approved: 9. Desert homes" |
| [!] | S5-31 | Dome house, tower house and the desert villa | L | S5-30 | - | BLOCKED: UNCLEAR who makes it and when: it is a building, but the building agent's list (BUILDINGS.md part 11) does not name it. The owner says |
| [!] | S5-32 | Desert tavern, temple and covered market | XL | S5-30 | - | BLOCKED: UNCLEAR who makes it and when: it is a building, but the building agent's list (BUILDINGS.md part 11) does not name it. The owner says |
| [!] | S5-33 | Desert shells for inns, guilds and castle | XL | S5-30 | - | BLOCKED: UNCLEAR who makes it and when: it is a building, but the building agent's list (BUILDINGS.md part 11) does not name it. The owner says |
| [x] | S5-34 | Desert trades and city walls from the kit | L | S5-30 | coordinator | done, commit 2f08c99: Types in data/world3d/desert_shapes.json; 13 kinds of goods outside the shops. City wall |
| [+] | S5-36 | Desert cities (owner approves) | L | S5-05, S5-31, S5-32, S5-33, S5-34 | - | LEFT: the desert villa, tavern, temple, market and shells (S5-31 to S5-33), then the owner's yes to a whole desert city and village. In: sand, desert plants, sandstone hue, desert homes and trades in every desert city (--desertcity=0 = off) |
| [x] | S5-06 | Beach and surf | L | S4-14 | coordinator | done, commit 2cbc4260: Open sea, breakers, sand that slopes into the water, kelp, driftwood, shells (Water3D,  |
| [+] | S5-07 | Mountains | XL | S4-14, S4-08 | - | LEFT: the owner's word on snow caps; the hollow a mined rock leaves; weight beside a mine (263,511 triangles without any mountain). In: the mountains everywhere, the new entrances of caves and mines ('FULLY APPROVED' in the underground hand-over, ea89dcb5). Springs out of mountains come with S4-07 |
| [x] | S5-08 | The docks (owner approves) | L | S5-06, S2-11 | coordinator | approved by the owner: "Approved: 5. Docks" |
| [+] | S5-09 | Sailing and fishing **ready** | M | S5-08 | - | LEFT: the boat the hero takes out is not drawn in 3D; its wake, oars and lantern; line and float are drawn flat |
| [x] | S5-10 | Caves and mines: rock from inside | XL | S4-14 | coordinator | done, commit ea89dcb5: Merged on 28 December as ea89dcb5 (one commit, so git does not show agent/underground a |
| [x] | S5-11 | The mine as a signature place (owner approves) | L | S5-10, S1-23 | coordinator | approved by the owner: "Yes, bring it in" |
| [+] | S5-12 | Crypts and tombs **ready** | L | S5-10 | - | LEFT: UNCLEAR: 19 of the 38 pieces in crypt.json (walls, stubs, furniture, monuments) still come from the sheet the owner refused on 28 December; 13 were made again. The rooms got their yes on 29 December with both in. Ask the owner whether that yes covers the 19 |
| [x] | S5-13 | Bog cave and swamp grotto | L | S5-10, S5-02 | coordinator | done, commit 98c949e8: Swamp cave approved (SwampCaveLayer, 72 x 72 cells, three levels); the grotto's entranc |
| [!] | S5-14 | The corrupted oasis below | L | S5-10, S5-05 | - | BLOCKED: Set aside by the owner, 29 December: 'Let's stop work on the corrupted oasis. I am going to rethink that whole dungeon.' The same for the Sunken Maw above ground |
| [x] | S5-15 | Graveyards | L | S4-14, S1-23 | coordinator | done, commit ea89dcb5: Merged on 28 December as ea89dcb5 (one commit, so git does not show agent/underground a |
| [x] | S5-16 | Forts, camps and small places | L | S5-15, S3-09 | coordinator | done, commit e2fb800: Forts approved 29 December (3e6a2034), wreck, camps (--only=camp, --camps=0 = off); ever |
| [!] | S5-17 | The hero's fields | M | S4-04, S4-14 | - | BLOCKED: The owner makes the crops again in a farming update of their own (28 December). In for villages: fields version 3 and scarecrow, approved. Start: branch claude/farming-plants-handover |
| [ ] | S5-18 | The hero's land | M | S5-17 | - |  |
| [ ] | S5-19 | Furniture you can buy | L | S1-23, S4-14 | - |  |
| [ ] | S5-20 | The first three homes | L | S5-19, S5-18 | - |  |
| [ ] | S5-21 | Villa, tower and keep | XL | S5-20 | - |  |
| [x] | S5-22 | Blows and spells (owner approves) | L | S4-14 | spells | approved by the owner: "Approved: 1. Flamestrike, 2. Fireball, 3. Blink, 4. Frost Wave, 5. Glow. No: none (31  |
| [+] | S5-23 | The hero's own light and traces | M | S4-14 | - | LEFT: leaves kicked up, found things that shine, light when he gains a level, ghost look after death. In: prints, hoof prints, dust, wet feet (HeroFx, --only=traces, --herofx=0 = off) |
| [ ] | S5-24 | Every pose in the right place | L | S5-20, S3-05 | - |  |
| [x] | S5-25 | Watch mode | M | S4-14, S3-35, S4-10 | coordinator | done, commit f167b21: WatchMode (--only=watch): starts after 40 s or from the eye button, no zoom and no photo |
| [~] | S5-26 | Older phones and the size of the game | L | S4-14 | town-speed | Under way since 30 December for what every town shares: 1 people and stalls far away, 2 shadows, 3 game logic, 4 textures. Savings nobody can see go up after full tests, anything that looks different is shown to the owne |
| [ ] | S5-27 | The old art leaves (owner approves) | L | S5-03, S5-36, S5-05, S5-07, S5-08, S5-09, S5-11, S5-12, S5-13, S5-14, S5-16, S5-21, S5-22, S5-23, S5-24 | - |  |
| [ ] | S5-28 | The whole world is judged | L | S5-27, S5-25, S5-26, S5-15, S5-10 | - |  |
| [ ] | S5-29 | Release (owner approves) | M | S5-28 | - |  |

## Stage 6 (63 of 108 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S6-001 | Final light: `warehouse_hoist` (Warehouse) | S | - | buildings | done, commit 7988e162: light picture well in use; pictures of the game looked at by day, night and upstairs; g |
| [x] | S6-002 | Final light: `light_temple` (Temple) | S | - | buildings | done, commit 47aedffe: light picture 40/41% in use; pictures of the game looked at by day, night and upstairs; |
| [x] | S6-003 | Final light: `larder_stall` (Provisioner) | S | - | buildings | done, commit 47aedffe: light picture 41/42% in use; pictures of the game looked at by day, night and upstairs; |
| [x] | S6-004 | Final light: `open_pit` (Fighting pit) | S | - | buildings | done, commit 47aedffe: light picture 52/53% in use; pictures of the game looked at by day, night and upstairs; |
| [x] | S6-005 | Final light: `board_shack` (Shack) | S | - | buildings | done, commit 47aedffe: light picture 62/61% in use; pictures of the game looked at by day, night and upstairs; |
| [x] | S6-006 | Final light: `sack_store` (Storehouse) | S | - | buildings | done, commit 47aedffe: light picture 51/52% in use; pictures of the game looked at by day, night and upstairs; |
| [x] | S6-007 | Final light: `tool_shed` (Shed) | S | - | buildings | done, commit 47aedffe: light picture 60/61% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-008 | Final light: `smithy_hatch` (Smithy) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-009 | Final light: `store_wares` (General store) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-010 | Final light: `cloth_gable` (Tailor) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-011 | Final light: `brew_gable` (Alchemist) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-012 | Final light: `fish_hatch` (Fishmonger) | S | - | buildings | done, commit 428bd36a: light picture 47/46% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-013 | Final light: `lane_house` (Town house) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-014 | Final light: `dance_hall` (Brothel) | S | - | buildings | done, commit 428bd36a: light picture 34/34% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-015 | Final light: `heal_house` (Hospital) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-016 | Final light: `quill_house` (Scribe) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-017 | Final light: `star_library` (Mages' guild) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-018 | Final light: `trader_yard` (Trader yard) | S | - | buildings | done, commit 51bcc4aa: light picture 41/41% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-019 | Final light: `bow_gable` (Bowyer) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-020 | Final light: `timber_yard` (Carpenter) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-021 | Final light: `coin_house` (Bank) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-022 | Final light: `jail_block` (Jail) | S | - | buildings | done, commit 51bcc4aa: light picture 41/42% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-023 | Final light: `barrack_yard` (Barracks) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-024 | Final light: `arrow_lodge` (Rangers' guild) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-025 | Final light: `garden_villa` (Villa) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-026 | Final light: `hill_manor` (Manor) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-027 | Final light: `ship_slip` (Shipwright) | S | - | buildings | done, commit 5c39b3ba: light picture 41/42% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-028 | Final light: `sword_hall` (Warriors' guild) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-029 | Final light: `home_cottage` (Hero's cottage) | S | - | buildings | done, commit 2670d025: light picture 52/53% in use; pictures of the game looked at by day, night and upstairs; |
| [ ] | S6-030 | Final light: `home_log_cabin` (Hero's log cabin) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-031 | Final light: `home_stone_house` (Hero's stone house) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-032 | Final light: `home_tower` (Hero's tower) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-033 | Final light: `home_villa` (Hero's villa) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-034 | Final light: `home_keep` (Hero's keep) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-035 | Final light: `tavern_corner` (Corner tavern) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-036 | Final light: `tavern_hearth` (Hearth tavern) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-037 | Final light: `tavern_gable` (Gable tavern) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-038 | Final light: `tavern_garden` (Garden tavern) | S | - | buildings2 | done, commit 940e988c: light picture 34/34% in use; pictures of the game looked at by day and night; gate as a |
| [ ] | S6-039 | Final light: `villa_terrace` (Terrace villa) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-040 | Final light: `farmhouse_yard` (farmhouse yard) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-041 | Final light: `barn_porch` (barn porch) | S | - | buildings | done, commit 03e7122b: light picture 42/43% in use, 24 min; gate and 14 building tests passed. Looked: all roo |
| [x] | S6-042 | Final light: `stables_yard` (Stables) | S | - | bake-1 | done, commit 93eb77f8: light picture 40/39% in use, 34 min; gate and 14 building tests passed. Looked: Same ho |
| [ ] | S6-043 | Final light: `castle_court` (Castle, court) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-044 | Final light: `castle_stepped` (Castle, stepped) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-045 | Final light: `castle_towers` (Castle, towers) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-046 | Final light: `archer_corner` (Rangers' guild, corner) | S | - | bake-4 | done, commit 868bb3c9: light picture 35% in use, 16 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-047 | Final light: `archer_hall` (Rangers' guild, one hall) | S | - | bake-2 | done, commit 4052d7d0: light picture 34% in use, 18 min; gate and 14 building tests passed. Looked: Baked with |
| [x] | S6-048 | Final light: `barn_corner` (Barn, corner) | S | - | bake-3 | done, commit 87cac230: light picture 43% in use, 16 min; gate and 14 building tests passed. Looked: Same barn, |
| [x] | S6-049 | Final light: `barn_long` (Barn, long) | S | - | buildings | done, commit 03e7122b: light picture 43% in use, 12 min; gate and 14 building tests passed. Looked: all rooms, |
| [x] | S6-050 | Final light: `barrack_corner` (Barracks, corner) | S | - | bake-4 | done, commit 868bb3c9: light picture 34% in use, 17 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-051 | Final light: `barrack_long` (Barracks, long) | S | - | bake-3 | done, commit db9b5a7f: light picture 35% in use, 20 min; gate and 14 building tests passed. Looked: Barracks,  |
| [ ] | S6-052 | Final light: `bow_corner` (Bowyer, corner) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-053 | Final light: `bow_long` (Bowyer, long) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [ ] | S6-054 | Final light: `brew_corner` (Alchemist, corner) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-055 | Final light: `brew_long` (Alchemist, long) | S | - | bake-4 | done, commit 868bb3c9: light picture 39% in use, 15 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-056 | Final light: `cloth_hall` (Tailor, one hall) | S | - | bake-3 | done, commit db9b5a7f: light picture 41% in use, 18 min; gate and 14 building tests passed. Looked: Barracks,  |
| [ ] | S6-057 | Final light: `cloth_tee` (Tailor, gable in the middle) **ready** | S | - | - | sent back: Lamps only (the owner, 31 December: bake the finished two-storey houses again): the walls by the stairs are black at night. bake.py update, then batch, look, finish as usual; the script bakes only the lamps by |
| [x] | S6-058 | Final light: `coin_hall` (Bank, one hall) | S | - | buildings | done, commit 7b3ac696: light picture 33% in use, 15 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-059 | Final light: `coin_tee` (Bank, gable in the middle) | S | - | bake-4 | done, commit 868bb3c9: light picture 32% in use, 17 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-060 | Final light: `dance_long` (Brothel, one hall) | S | - | bake-2 | done, commit 4052d7d0: light picture 33% in use, 20 min; gate and 14 building tests passed. Looked: Baked with |
| [x] | S6-061 | Final light: `dance_tee` (Brothel, gable in the middle) | S | - | bake-3 | done, commit db9b5a7f: light picture 32% in use, 22 min; gate and 14 building tests passed. Looked: Barracks,  |
| [x] | S6-062 | Final light: `farmhouse_corner` (Farmhouse, corner) | S | - | buildings | done, commit 7b3ac696: light picture 38% in use, 15 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-063 | Final light: `farmhouse_long` (Farmhouse, long) | S | - | bake-1 | done, commit f4b60dba: light picture 38% in use, 22 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-064 | Final light: `fish_corner` (Fishmonger, corner) | S | - | buildings | done, commit 5451ce70: light picture 46% in use, 12 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-065 | Final light: `fish_long` (Fishmonger, long) | S | - | bake-3 | done, commit a542c0ea: light picture 44% in use, 16 min; gate and 14 building tests passed. Looked: Fishmonger |
| [x] | S6-066 | Final light: `heal_corner` (Hospital, corner) | S | - | buildings | done, commit 7b3ac696: light picture 37% in use, 14 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-067 | Final light: `heal_hall` (Hospital, one hall) | S | - | bake-1 | done, commit f4b60dba: light picture 35% in use, 22 min; gate and 14 building tests passed. Looked: Baked agai |
| [x] | S6-068 | Final light: `jail_corner` (Jail, corner) | S | - | bake-3 | done, commit a542c0ea: light picture 41% in use, 17 min; gate and 14 building tests passed. Looked: Fishmonger |
| [x] | S6-069 | Final light: `jail_long` (Jail, long) | S | - | buildings | done, commit 5451ce70: light picture 42% in use, 12 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-070 | Final light: `lane_corner` (Town house, corner) | S | - | buildings | done, commit 7b3ac696: light picture 41% in use, 13 min; gate and 14 building tests passed. Looked: As approve |
| [x] | S6-071 | Final light: `lane_tall` (Town house, tall) | S | - | bake-4 | done, commit 5c8819b8: light picture 43% in use, 14 min; gate and 14 building tests passed. Looked: Walls by t |
| [x] | S6-072 | Final light: `larder_corner` (Provisioner, corner) | S | - | bake-4 | done, commit 237ba70e: light picture 42% in use, 13 min; gate and 14 building tests passed. Looked: Shop and s |
| [x] | S6-073 | Final light: `larder_long` (Provisioner, long) | S | - | bake-4 | done, commit 237ba70e: light picture 41% in use, 13 min; gate and 14 building tests passed. Looked: Shop and s |
| [x] | S6-074 | Final light: `manor_corner` (Manor, corner) | S | - | bake-4 | done, commit 5c8819b8: light picture 31% in use, 19 min; gate and 14 building tests passed. Looked: Walls by t |
| [~] | S6-075 | Final light: `manor_court` (Manor, garden court) | S | - | bake-1 | Baked by bake-1 in 25 min, light picture 32% in use. Checks fine; not looked at yet |
| [x] | S6-076 | Final light: `pit_lane` (Fighting pit, long) | S | - | bake-4 | done, commit fbd52974: light picture 52% in use, 9 min; gate and 14 building tests passed. Looked: Ring, stand |
| [x] | S6-077 | Final light: `pit_sunken` (Fighting pit, sunken) | S | - | bake-1 | done, commit 2de3b1db: light picture 47% in use, 13 min; gate and 14 building tests passed. Looked: Ring, stan |
| [x] | S6-078 | Final light: `quill_corner` (Scribe, corner) | S | - | bake-3 | done, commit db9b5a7f: light picture 36% in use, 19 min; gate and 14 building tests passed. Looked: Barracks,  |
| [~] | S6-079 | Final light: `quill_long` (Scribe, long) | S | - | bake-3 | Baked by bake-3 in 19 min, light picture 36% in use. Checks fine; not looked at yet |
| [x] | S6-080 | Final light: `shack_corner` (Shack, corner) | S | - | bake-3 | done, commit 8efe4eaa: light picture 55% in use, 13 min; gate and 14 building tests passed. Looked: Two shacks |
| [x] | S6-081 | Final light: `shack_long` (Shack, long) | S | - | bake-3 | done, commit 8efe4eaa: light picture 58% in use, 13 min; gate and 14 building tests passed. Looked: Two shacks |
| [x] | S6-082 | Final light: `shed_corner` (Shed, corner) | S | - | bake-3 | done, commit 8efe4eaa: light picture 57% in use, 13 min; gate and 14 building tests passed. Looked: Two shacks |
| [x] | S6-083 | Final light: `shed_long` (Shed, long) | S | - | bake-3 | done, commit 3297a6a7: light picture 62% in use, 12 min; gate and 14 building tests passed. Looked: Long shed  |
| [~] | S6-084 | Final light: `smithy_long` (Smithy, long) | S | - | bake-3 | Baked by bake-3 in 21 min, light picture 33% in use. Checks fine; not looked at yet |
| [x] | S6-085 | Final light: `smithy_west` (Smithy, corner) | S | - | bake-4 | done, commit 58f821a3: light picture 37% in use, 17 min; gate and 14 building tests passed. Looked: Walls by t |
| [x] | S6-086 | Final light: `stables_long` (Stables, long) | S | - | bake-3 | done, commit 3297a6a7: light picture 41% in use, 16 min; gate and 14 building tests passed. Looked: Long shed  |
| [x] | S6-087 | Final light: `stables_tee` (Stables, T-shaped) | S | - | bake-1 | done, commit a2ff1698: light picture 42% in use, 19 min; gate and 14 building tests passed. Looked: Same rooms |
| [~] | S6-088 | Final light: `star_corner` (Mages' guild, corner) | S | - | bake-3 | Baked by bake-3 in 19 min, light picture 35% in use. The gate also says: FAIL critic  open_night.png contrast 0.64 focus 3.91 split 0.32 empty 0.12 repeat 0.13 no warm against cool |
| [~] | S6-089 | Final light: `star_west` (Mages' guild, wing in the west) | S | - | bake-4 | Baked by bake-4 in 16 min, light picture 36% in use. The gate also says: FAIL critic  open_night.png contrast 0.62 focus 3.84 split 0.31 empty 0.12 repeat 0.12 no warm against cool |
| [x] | S6-090 | Final light: `store_long` (Storehouse, long) | S | - | bake-2 | done, commit f7cd8aba: light picture 47% in use, 12 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-091 | Final light: `store_tee` (Storehouse, T-shaped) | S | - | bake-2 | done, commit f7cd8aba: light picture 49% in use, 12 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-092 | Final light: `temple_corner` (Temple, corner) | S | - | bake-2 | done, commit f7cd8aba: light picture 40% in use, 13 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-093 | Final light: `temple_long` (Temple, long) | S | - | bake-2 | done, commit f7cd8aba: light picture 45% in use, 13 min; gate and 14 building tests passed. Looked: Same house |
| [~] | S6-094 | Final light: `timber_corner` (Carpenter, corner) | S | - | bake-1 | claimed by bake-1 |
| [~] | S6-095 | Final light: `timber_hall` (Carpenter, one hall) | S | - | bake-3 | claimed by bake-3 |
| [x] | S6-096 | Final light: `trader_corner` (Trader's yard, corner) | S | - | bake-1 | done, commit a2ff1698: light picture 39% in use, 19 min; gate and 14 building tests passed. Looked: Same rooms |
| [x] | S6-097 | Final light: `trader_long` (Trader's yard, long store) | S | - | bake-1 | done, commit a2ff1698: light picture 44% in use, 18 min; gate and 14 building tests passed. Looked: Same rooms |
| [~] | S6-098 | Final light: `villa_corner` (Villa, corner) | S | - | bake-2 | Baked by bake-2 in 18 min, light picture 36% in use. Checks fine; not looked at yet |
| [~] | S6-099 | Final light: `villa_long` (Villa, long) | S | - | bake-2 | Baked by bake-2 in 16 min, light picture 36% in use. Checks fine; not looked at yet |
| [x] | S6-100 | Final light: `warehouse_corner` (Warehouse, corner) | S | - | bake-2 | done, commit e14325cd: light picture 42% in use, 13 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-101 | Final light: `warehouse_long` (Warehouse, long) | S | - | bake-2 | done, commit e14325cd: light picture 41% in use, 13 min; gate and 14 building tests passed. Looked: Same house |
| [~] | S6-102 | Final light: `wares_corner` (General store, corner) | S | - | bake-2 | Baked by bake-2 in 16 min, light picture 37% in use. Checks fine; not looked at yet |
| [~] | S6-103 | Final light: `wares_long` (General store, long) | S | - | bake-2 | claimed by bake-2 |
| [x] | S6-104 | Final light: `ship_long` (Shipwright, long boathouse) | S | - | bake-2 | done, commit e14325cd: light picture 40% in use, 13 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-105 | Final light: `ship_tee` (Shipwright, three wings) | S | - | bake-2 | done, commit e14325cd: light picture 39% in use, 15 min; gate and 14 building tests passed. Looked: Same house |
| [x] | S6-106 | Final light: `sword_long` (Warriors' guild, long hall) | S | - | bake-2 | done, commit 4052d7d0: light picture 32% in use, 21 min; gate and 14 building tests passed. Looked: Baked with |
| [x] | S6-107 | Final light: `sword_tee` (Warriors' guild, entrance bay) | S | - | bake-2 | done, commit 4052d7d0: light picture 32% in use, 21 min; gate and 14 building tests passed. Looked: Baked with |
| [ ] | S6-108 | All buildings are lit: the last look | M | 107 tasks, S6-001 to S6-107 | - |  |
