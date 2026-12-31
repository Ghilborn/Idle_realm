# World rebuild: task board

Made by `board.py`; do not edit by hand. The instructions are in `GUIDE.md` and `stages/`.

**77 of 148 done**, 1 claimed, 0 waiting for the owner, 1 blocked. About 68 hours of work left.

`[x]` done, `[~]` claimed, `[?]` waiting for the owner, `[!]` blocked, `[ ]` open (ready when everything it needs is done)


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

## Stage 3 (12 of 35 done)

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
| [ ] | S3-09 | Walls, gates and towers **ready** | L | S2-11 | - | the corner gate is in (a2c8d233, approved by the owner). Left: the weight of the castle quarter |
| [ ] | S3-10 | The square (owner approves) **ready** | L | S2-11, S3-06 | - | 12 to 15 stalls at any angle towards the fountain, six shapes, six colours, a merchant at each, the hero's own under flags, empty at night, a minstrel under a lamp: in and approved by the owner 2026-12-30 (`--only=market`, `data/settlement/market.json`). Left: the budget (229,000 to 273,000 triangles, 138 to 167 draws at Medium in the busiest corners), the paving in rings; the wagon of the yards (`st_wagon_empty`, 4 x 2 cells) is still the small one, the market's is 1.45 times as big (`least`) |
| [!] | S3-11 | Yards and gardens | M | S3-03, S2-11, S2-14 | gen-stage3 | Weight 28 Dec, 12 city views of seed 7 at noon, Medium: 94,000 to 205,000 triangles, 78 to 126 draws. Over the |
| [x] | S3-12 | Lamps with a daily life | M | S3-05, S3-06 | coordinator | done, commit 3846320c: Lamplighter's round and SetLayer.evening tested (test_w3_lamps, test_w3_town); seven pi |
| [ ] | S3-13 | Villages, farmland and lanes **ready** | L | S3-04, S2-14, S1-23 | - | tavern guests at tables (DinerPose), boards and lanterns off the road: in and approved by the owner 2026-12-30 (`--only=villages`). Left: the budget (a full tavern: 218,000 triangles, 168 draws at Medium) |
| [~] | S3-14 | Three more taverns | XL | S1-23 | desert-helper | Owner, 27 Dec evening, garden tavern version 6: 'Make sure counter looks like one continuous piece. This goes  |
| [ ] | S3-15 | Two inns **ready** | L | S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-16 | Homes, shacks and manors **ready** | L | S3-37, S1-23 | - | given back: Left as noted |
| [ ] | S3-17 | Three villas **ready** | L | S1-23 | - | given back: work paused by the owner, see the note |
| [ ] | S3-18 | The castle **ready** | XL | S1-23 | - | given back: approved and in the game on this PC; the end tests are left |
| [ ] | S3-19 | Smithies and stores **ready** | M | S3-37, S2-08 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-20 | Alchemist and tailor **ready** | M | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-21 | Bank, barracks, jail **ready** | L | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-22 | Bowyer and carpenter **ready** | M | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-23 | Provisioner, fishmonger, shipwright **ready** | L | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-25 | Jeweler, scribe, hospital, parlour house **ready** | L | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-26 | Stables, warehouses, trader's yard **ready** | L | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-28 | The three guilds **ready** | XL | S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-29 | The temple **ready** | L | S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-30 | Farmhouses, barns, shed **ready** | M | S3-37, S1-23 | - | given back: Waits for the owner, 29 Dec |
| [ ] | S3-36 | The fighting pit **ready** | S | S3-37 | - | given back: Waits for the owner, 29 Dec |
| [x] | S3-37 | How the generator furnishes a room | L | - | fade-helper | done, commit c4cbbc45: tests: older worlds' rooms unchanged (hash of seeds 7, 9), 40 buildings of version 9: o |
| [x] | S3-31 | Trips, quests and maps in the new city | M | S3-07 | coordinator | done, commit c6d5d6e5: tests/test_w3_places.gd in worlds 7 and 9: quests, trips, map and start places; all of  |
| [x] | S3-32 | Stand-ins for what is not made yet | L | S2-04, S2-12, S3-08 | coordinator | done, commit e691af7f: Walk through all kinds of places, 18 pictures, nothing missing once the pier was made ( |
| [ ] | S3-33 | A full town at full speed | L | S3-10, S3-11, S3-12, S3-13, S3-32 | - |  |
| [ ] | S3-34 | The art critic walks the world | L | S3-33, S3-14, S3-15, S3-16, S3-17, S3-18, S3-19, S3-20, S3-21, S3-22, S3-23, S3-25, S3-26, S3-28, S3-29, S3-30, S3-31, S3-09, S3-36 | - |  |
| [ ] | S3-35 | The new world becomes the game (owner approves) | M | S3-34 | - |  |

## Stage 4 (0 of 13 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [ ] | S4-01 | The tree maker grows up | L | S3-35 | - |  |
| [ ] | S4-02 | The trees of the realm | L | S4-01 | - |  |
| [ ] | S4-03 | Woods by the thousand | L | S4-02 | - | dense woods are in and approved by the owner 2026-12-30: a giant oak, birch rims, fewer trees (WoodLayer, `--wood3d=0` = off): 130,000 to 174,000 triangles at Medium; not tried on a phone |
| [ ] | S4-04 | Grass you wade through | L | S3-35 | - |  |
| [ ] | S4-05 | The forest floor | M | S4-03 | - | fallen leaves, trunk, boughs, stumps, brambles: in and approved by the owner 2026-12-30 (WoodLayer) |
| [ ] | S4-06 | Roads, bridges and waystones | L | S3-35 | - | what stands beside the roads (shrine, milestone, signpost, stone) is in and approved by the owner 2026-12-30 (WaysideLayer, `--only=beside`); bridges and waystones are open |
| [ ] | S4-07 | Water | L | S3-35 | - | ponds with blue water, stones on the bed and plants at the edge are in (owner yes, 30 December); the open sea too (S5-06); left: lakes and rivers |
| [ ] | S4-08 | Heights in the country | L | S4-05 | - |  |
| [ ] | S4-09 | Weather | M | S4-04, S4-07 | - |  |
| [ ] | S4-10 | Light and life in the wild | M | S4-03, S4-04 | - | moonlit nights with fireflies outside the towns: in and approved by the owner 2026-12-30 (WildNight, `--wildnight=0` = off) |
| [ ] | S4-11 | Things to gather | M | S4-04 | - | all twelve wild plants stand in the world (owner yes, 30 December); left: look at them once more when the meadow is judged |
| [ ] | S4-13 | The meadow is judged | L | S4-05, S4-06, S4-08, S4-09, S4-10, S4-11 | - |  |
| [ ] | S4-14 | The owner walks in the forest (owner approves) | S | S4-13 | - |  |

## Stage 5 (0 of 35 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [ ] | S5-01 | Swamp ground and black water | M | S4-14 | - |  |
| [ ] | S5-02 | What grows in the swamp | L | S5-01, S4-02 | - |  |
| [ ] | S5-03 | The swamp as a signature place (owner approves) | M | S5-02 | - |  |
| [ ] | S5-04 | Desert: dunes and wind | L | S4-14 | - |  |
| [ ] | S5-05 | Oases, ruins and desert plants (owner approves) | L | S5-04 | - | oases with camps, desert plants and all five ruins, each sunk at its own angle: in and approved by the owner 2026-12-30 (OasisLayer, `--only=oasis`; `--oasis3d=0` = off); 169,000 to 181,000 triangles at Medium |
| [ ] | S5-30 | The desert style: add-ons for the kit, on two homes (owner approves) | L | S4-14 | - | in and approved by the owner 2026-12-30 (DesertShapes, `--only=desert`; `--desertshapes=0` = off); no stairs outside (their word); not tried on a phone |
| [ ] | S5-31 | Dome house, tower house and the desert villa | L | S5-30 | - |  |
| [ ] | S5-32 | Desert tavern, temple and covered market | XL | S5-30 | - |  |
| [ ] | S5-33 | Desert shells for inns, guilds and castle | XL | S5-30 | - |  |
| [ ] | S5-34 | Desert trades and city walls from the kit | L | S5-30 | - | the trades are in and approved by the owner 2026-12-30 (types in data/world3d/desert_shapes.json); not tried on a phone |
| [ ] | S5-36 | Desert cities (owner approves) | L | S5-05, S5-31, S5-32, S5-33, S5-34 | - |  |
| [ ] | S5-06 | Beach and surf | L | S4-14 | - | in and approved by the owner 2026-12-30: open sea, breakers, sand that slopes down into the water, kelp, driftwood, shells (Water3D, Ground3D._shore, StrandLayer; `--surf3d=0` = off); not tried on a phone; a chunk at the coast takes about twice as long to build (S5-26) |
| [ ] | S5-07 | Mountains | XL | S4-14, S4-08 | - |  |
| [ ] | S5-08 | The docks (owner approves) | L | S5-06, S2-11 | - | piers with boats, a ramp, a gate and a quay: in and approved by the owner 2026-12-30 (Pier3D, `--only=pier`; `--docks3d=0` = the old one); not tried on a phone |
| [ ] | S5-09 | Sailing and fishing | M | S5-08 | - |  |
| [ ] | S5-10 | Caves and mines: rock from inside | XL | S4-14 | - |  |
| [ ] | S5-11 | The mine as a signature place (owner approves) | L | S5-10, S1-23 | - |  |
| [ ] | S5-12 | Crypts and tombs | L | S5-10 | - |  |
| [ ] | S5-13 | Bog cave and swamp grotto | L | S5-10, S5-02 | - |  |
| [ ] | S5-14 | The corrupted oasis below | L | S5-10, S5-05 | - |  |
| [ ] | S5-15 | Graveyards | L | S4-14, S1-23 | - |  |
| [ ] | S5-16 | Forts, camps and small places | L | S5-15, S3-09 | - | bandit camps are in and approved by the owner 2026-12-30 (`--only=camp`; `--camps=0` = off); forts are over the budget, the small places are open |
| [ ] | S5-17 | The hero's fields | M | S4-04, S4-14 | - |  |
| [ ] | S5-18 | The hero's land | M | S5-17 | - |  |
| [ ] | S5-19 | Furniture you can buy | L | S1-23, S4-14 | - |  |
| [ ] | S5-20 | The first three homes | L | S5-19, S5-18 | - |  |
| [ ] | S5-21 | Villa, tower and keep | XL | S5-20 | - |  |
| [ ] | S5-22 | Blows and spells | L | S4-14 | - |  |
| [ ] | S5-23 | The hero's own light and traces | M | S4-14 | - | prints, hoof prints, dust and wet feet are in and approved by the owner 2026-12-30 (HeroFx, `--only=traces`); not tried on a phone |
| [ ] | S5-24 | Every pose in the right place | L | S5-20, S3-05 | - |  |
| [ ] | S5-25 | Watch mode | M | S4-14, S3-35, S4-10 | - | in and approved by the owner 2026-12-30: no zoom, no photo button (their word), starts after 40 s (WatchMode, `--only=watch`); heat and battery of a phone not measured |
| [ ] | S5-26 | Older phones and the size of the game | L | S4-14 | - |  |
| [ ] | S5-27 | The old art leaves (owner approves) | L | S5-03, S5-36, S5-05, S5-07, S5-08, S5-09, S5-11, S5-12, S5-13, S5-14, S5-16, S5-21, S5-22, S5-23, S5-24 | - |  |
| [ ] | S5-28 | The whole world is judged | L | S5-27, S5-25, S5-26, S5-15, S5-10 | - |  |
| [ ] | S5-29 | Release (owner approves) | M | S5-28 | - |  |
