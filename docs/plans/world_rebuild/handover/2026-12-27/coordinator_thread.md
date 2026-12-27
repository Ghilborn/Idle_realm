# Town generator, light plan, yards, living in the city, phone test, villages: state on 27 December 2026

Written when all work was paused, for somebody who has seen nothing. It covers points 5, 6 and 10 to 13 of the owner's notes of that morning, the finished work on sandstone, gables and hedges, and where every item of the board stands (section 9). Words in quotation marks are the owner's. Paths are from the root of the repository, tasks (S3-06 and so on) are in `docs/plans/world_rebuild/stages/`, times are UTC.

## 1. In short

| Piece | State | Commit | Switched on by |
|---|---|---|---|
| Town layout version 9: bigger lots, streets, city of 280 cells (S3-01 to S3-04) | Done, off | `bece1697`, `5860149c`, `0286264d`, `2c746def` | `--layout=9` (a throwaway world, never saved) |
| Light plan (S3-06), **version 6** | Made, **not yet judged by the owner** | `9cebf892` | comes with `--layout=9` |
| Yards and gardens (S3-11), **version 6** | Made, **not yet judged by the owner** | `9cebf892` | comes with `--layout=9` |
| Living in the new city (S3-05) | **Half done:** the test exists and passes in one world; nothing in the game had to change so far | `9cebf892` | `--layout=9` |
| Speed test of the busiest streets for the owner's phone (point 13, S2-22) | Written, run once on the lab computer. **Never on a phone** | `9cebf892`, `b32aa7ea`, `8e94ee79` | in the game: tab Menu, Settings; on a PC `--view3d=1 --streets=8` or `9` |
| Villages (S3-13) | **Allowed, not begun.** Plan in section 6 | - | - |
| Turned roofs (point 10) | Stay, by the owner's word | `f6d2c2c5` is the switch | `data/world3d/things.json` `turned_roofs`; an empty list brings the old roofs back |
| Sandstone houses, gable fix, hedges | Approved and in the game's 3D view | `2a5c830e`, `5ade04bd`, `23c021be` + `924bb023` | on |

The game's own towns are still layout version 8 (`BuildingShape.CURRENT`), and they come out exactly as before: a test holds their hashes.

Nothing of this work is only in a clone, a branch or a project folder. Pictures: `pictures/lights_v5_v6_1080x1920.jpg`, `pictures/lights_v6_twelve_views.jpg`, `pictures/yards_v6_1080x1920.jpg`.

**Next steps, in order**
1. Show the owner lights version 6 and yards version 6. Both used the one new version that the notes opened: **no version 7 without the owner's word.**
2. Get the phone figures (section 5), before anything is cut.
3. Finish S3-05 (section 4).
4. Villages (section 6).
5. Then by the board: S3-08, S3-12, and S3-10 with a sample and the owner's yes. Not S3-07 and not S3-35.

## 2. Light plan, version 6 (point 6, board S3-06)

> "Center of light source to white/bright. Dim centers a bit and do another round to improve the lighting."

**What it does.** `scripts/world/settlement/light_plan.gd` walks the streets of a new town and puts one strong light in nearly every screen: a tavern, inn, smithy or temple door, a gate, else a brazier or a lamppost at the corner of a house. Weak street lamps fill in where no light is within 9 cells. The numbers are in `data/settlement/light_plan.json`, its `about` line explains each. `StreetLamps._strong` and `_as_planned` set the lights down, `LampKeeper` lights them.

**What changed from version 5**
- The strong lights have a power of 1.3 instead of 4.5, reach 1.35 times as far, and the bright middle is 0.40 of the reach instead of a small hot spot. Colour (1.0, 0.66, 0.33). The strongest weak lamp has 0.8. A first try inside version 6 with power 2.3 was measured and was **not** darker, so it was dropped before it was shown.
- A door that has no green beside it for its brazier now gets a lamppost at the nearest corner of a house. This is meant for the case that the coaching inn helper found in world 7. **It was not tried with the inn standing**: do that when the inn comes back (`--samples=1`).

**Measured**

| | Version 5 | Version 6 |
|---|---|---|
| Views with exactly one strong light | 91.2% over ten worlds (88.7 to 94.8) | 88.7, 94.8, 89.7% in worlds 1, 2, 3. The places were not changed |
| Night pictures that pass the critic, of twelve places in world 9 | 9 | 10 |
| Share of the screen brighter than 180 of 255, at the street corner 3,-45 | 0.97% | 0.55% |

The two that fail: -52,-44 ("too flat", the light is hidden behind trees) and -52,18 ("a pattern repeats", roof tiles).

**Known faults**
- Grass in a warm pool turns yellow-green.
- A light at the shore lights the water like a floor.
- What stands right beside a brazier can still look pale.
- Laying out a new city takes about 2 to 2.5 seconds longer with the plan (4 to 5 seconds in all on the lab computer, on a worker thread). Not measured on the phone.
- Braziers are stand-ins until the square (S3-10) and shrines exist.

**Honest score** by its maker: 8 of 10. Weakest point: the yellow-green grass.

**Tools:** `coordinator_tools/light_score.gd -- --seeds=1,2 [--set=key:value]` (score of the plan), `coordinator_tools/brightness.py DIR_A DIR_B` (how bright the centres are; edit the list of pictures in it), `tools/world3d/critic.gd -- --kind=night PICTURES`.

## 3. Yards and gardens, version 6 (point 5, board S3-11)

> "What's the limit they go over. The yards have to much repeating decorations and patterns."

**What it does.** `scripts/world/settlement/town_yards.gd` chooses, before trees are planted, which houses get a yard: only where the camera sees at least 60% of it. `data/world3d/yards.json` says what stands in it. Everything is a piece that the owner has approved; nothing was modelled.

**What changed from version 5**
- 17 themes instead of three lists: washing, hens, flowers, well, herbs, statue, firewood, privy, wagon, cart, smithy, timber, stable, shooting, boats, fish, soldiers. The type of house decides which ones may be chosen.
- Five enclosures instead of one: wooden fence, the approved hedge, low stone wall, iron fence, or none. An iron or stone one has a gap instead of a gate.
- A yard takes the theme and the enclosure that no yard within 60 cells has; if all are taken, the one that is farthest away.
- Things stand in small groups with their own turn and size (barrel with bucket and broom, crates with a sack, straw bales in threes), each at most once, a few twice.
- Yards are less full (a third of the ground instead of half).

**Measured:** 22 to 29 yards in a city of 58 lots, 390 to 510 things with the fence pieces. Triangles and draws at Medium (limits 180,000 and 120), world 9:

| Cell | Triangles | Draws |
|---|---|---|
| 47,20 (bowyer) | 200,196 | 104 |
| -46,70 | 167,551 | 109 |
| 76,24 | 117,916 | 93 |
| -16,53 | 146,379 | 110 |
| 50,-9 | 212,804 | 128 |
| 1,61 at night | **256,010** | **159** |
| -52,65 at night | 206,444 | 120 |

The counts are from right after arriving, which can be up to 80 draws too high. The owner was told the limit and said to cut nothing yet.

**Known faults**
- "Shooting" has no target: `archery_target_m` is an indoor model whose picture array (`models_in`, about 22 MB) is not loaded outdoors. Laying it into `models_out` would solve it.
- The flower bushes on open grass outside the yards come from `SettlementPlanting` and still repeat. They were not part of this version. If the owner still sees a pattern, look there first.
- The day critic says "no warm against cool" on all five pictures. It says so of most day views of green streets.
- Yards of the desert cities were not looked at.

**Honest score** by its maker: 8 of 10. Weakest point: two washing yards can still be seen in one walk, though never side by side.

**Tests:** `tests/test_w3_yards.gd` (no door or ground shut in; version 8 has none). **Tool:** `coordinator_tools/yard_list.gd -- --seeds=9` lists every yard with its theme.

## 4. Living in the new city (point 12, board S3-05)

The owner allowed it with "as you recommend". The dropped remake of the townsfolk's bodies (S2-13) stays dropped; its code is kept as `parked/townsfolk_sample_code.patch` (base `e8cfd4cc`, without the baked bodies) only so that nothing is lost. **Don't pick it up.**

**Done:** `tests/test_w3_living.gd`, world 7, version 9, three tests, all pass:
1. Every seat, bed, bench, counter, stair and place of work can be walked to from the house's door: 61 houses, 239 seats, 103 beds, 950 pieces, 20 stairs, 155 places of work. This test takes 35 to 40 seconds.
2. The tests of today's city hold in the new one: every service is there, doors lock at night, places open at night have staff, gates have guards.
3. 40 townsfolk through 24 hours off the screen, nobody ends in a wall; the hero finds a way to every service, inside to the counter or bench.

**Not done**
- The hero's own life in a new city. `tools/sim_flipflop.gd` has no `--layout` yet: copy the two lines from `tools/sim_life.gd`. Then two hours, looking for loops (skill `flip-flop`).
- How sitting and lying looks in the new rooms: height and direction from the set's plan or from `kit.json` `seat`.
- Taps on stations, sleeping at the inn, guild practice in the running game.
- Other worlds than 7, and towns.
- A walker on screen going to each seat. The owner asked for exactly that: "Make sure for all seating that a npc can actually get to the seat." Test 1 answers it for the way, not for the pose.
- `Hero.piece_stand` takes its shift from the flat picture kit. The plan asks for it from the set's furniture entry.

`interior_layout.gd`, `furnish.gd` and `data/world3d/furnish/` were held by the rooms helper. Agree before you change them.

## 5. The busiest streets on the owner's phone (point 13)

> "10-13 as you recommend." The pick was: "I'd test on your phone before cutting detail."

**What is ready.** `scripts/world3d/street_test.gd`. In the game: tab **Menu**, **Settings**, under "New 3D world" there are two buttons, **Test today's towns** and **Test the new towns**. They show only when the game was started with the 3D world on. The game is saved first, then a world of its own opens that is never saved. The hero walks to and fro at each of four places, at noon and at 22 h, ten seconds each. At the end the figures stand on the screen, with **Copy the figures** and **Back to the menu**. About three minutes with loading, a guess.

Places: `StreetTest.PLACES`. Today's towns: world 7 at 21,-13, -14,16, 24,30 and the thick grove -222,252. New towns: world 9 at 1,61, 50,-9, 3,-45 and -57,-4. The castle quarter is not among them: add its cell when castle houses and walls come in.

**What was tried:** `--streets=8` on the lab computer, with three places (24,30 was added later). It ran to the end and printed all lines: 122,000 to 203,000 triangles and 110 to 156 draws. **Not tried:** the two buttons, the way back to the menu, the new towns, a phone.

**How to get it onto the phone** (on the owner's PC, where the Android tools are):
1. `git pull` on `world3d`.
2. `powershell -ExecutionPolicy Bypass -File tools\build_android.ps1` makes `build\IdleRealm.apk` and `build\IdleRealm-test.apk`. The second is the faster one: use it for figures.
3. Copy the file to the phone and open it, or `adb install -r build\IdleRealm-test.apk`.
4. Start the game, tab Menu, Settings, switch "New 3D world" on, close the game and start it again, then run both tests and copy the figures.

A build from the lab computer needs the Android tools and export templates there, and handing it out as a GitHub release is public. Both need the owner's yes. Earlier builds were handed out as releases; the last one, of 25 December, had 626 MB.

**What to do with the figures:** write them into `measurements.md`. Targets are in `GUIDE.md` 8.4. Only then offer the choice between simpler passers-by (each group is about 18 draws and 33,000 triangles), thinner flower beds or a higher limit. "Allow 30 frames" was the owner's word for heavy land.

## 6. Villages (point 11, board S3-13): the plan, nothing built

Villages were taken out with the three-biome overhaul in November: `Pois._extra_roll` and `Pois._extra_village_site` return nothing, `data/pois.json` has no type `village`, `data/world_sites.json` `villages.extra_chance` is 0 and `extra_biomes` is empty. The rest of the code still stands: `Pois.village_ready`, `_land_ahead`, `_layout_village`, `WorldSites.village_kind`, `village_name`, `village_tier_overrides`, `SettlementTown.make_village`, `SettlementLayout._run_village`. The old bodies of the two functions are not in the repository's history that can be fetched, so write them anew.

1. **Only for layout version 9:** a block of its own in `world_sites.json` (chance, biome `meadow`, distances), so that version 8 worlds keep their hashes. `Pois._generate` reads `types[type]`: give it an empty entry for `village`.
2. **Where:** one region is 96 cells. A village of new houses needs a site of about 104, so it overlaps its neighbours: take the spot only if every location of the eight regions round it is farther than half the site plus 16, no city or town is near (`_near_city`), and no other village within 150 has a higher dice. Keep the dice free of hidden state: `tests/test_placement.gd` asks in two orders.
3. **What:** eight to fourteen houses round a green with a pond, well or big tree, one inn or tavern, a chapel, dirt lanes, hedges and wooden fences. Today a version 9 village comes out with **four buildings** on a site of 80 (`settlements.json` `tiers.village`, `village_v9`, `sizes_v9`): site, `home_radius` and number of homes must grow. The chapel stands for `temple` until S3-29 makes one.
4. `mining` villages ask for `smelter` and `miners_hut`, which version 9 no longer places (`not_placed_v9`): change their `extra`.
5. The light plan and the yards should run for villages too; both are tuned for cities.
6. **Crops, scarecrow and windmill are new art:** one sample and the owner's yes first. Do villages without fields before that.
7. Tests: ten worlds have villages, version 8 has none, nothing stands in water or a mountain, the inn can be reached.

## 7. The town generator, for whoever takes `settlement_layout.gd`

**One holder at a time** for `settlement_layout.gd` and `data/settlements.json`. The last holder has let go of both.

- Version 9 starts at `SettlementLayout.NEW_LOTS`. Sizes: `settlements.json` `sizes_v9` and `yards_v9`; city: `city_v9`; which building stands where: `data/world3d/placement.json`.
- City: site 280, wall radius 88, 31 or 32 homes, every trade and a pier in worlds 1 to 9 and 12. The plan expected 300 to 330 and 95 to 110: not needed.
- Desert cities: adobe, sandstone, sandstone-coloured fieldstone, castle; no timber and no log.
- A script or data file that shapes a town must be in the world cache's key: scripts in `WorldCache.WORLD_SCRIPTS`; data files are in it unless they are in `DATA_IGNORED`.
- A finished set stands in a town of its version by `"since"`, and `"waits": true` keeps it out before the owner's yes; `--samples=1` lets it stand.
- **If the garden tavern is approved:** add 17 x 13 for a tavern to `sizes_v9`, and a rule for guests on an open terrace in `Building.hidden_indoors`.
- **For the castle gates (point 15):** the gaps that stay open and a clear way through the gate are decided here (`_run_walled`, `_build_walls`, `gate_cells`) and in `adobe_and_castle.md`. Nothing was changed for it.
- `check_house.py bowyer` fails its night room check in worlds 1, 3, 4 and 7, with and without this work.
- Gables: 110 of 111 lone ones are gone; the timber manor of three parts in world 12 at 200,762 can't be turned.

## 8. Tests and commands

**Run on the pushed state or right before it, all passed:** light plan, yards, the three living tests, lampposts, lamps and the light grid, composed rooms' lights, world cache, old layouts, hud, menu and session tests; the game starts headless without an error.
**Not run:** the whole suite. It was stopped on the owner's word on 26 December at 159 of 462, none failed. Also not run: two hours of the hero in a new city, anything on a phone, the blocky look (`--voxel=0.0625`) of lights and yards version 6, new towns (not cities) with the new yards.

```bash
eval "$(tools/world3d/cloud/w3 env)"        # $GODOT; set-up: docs/plans/world_rebuild/SHARED_MACHINE.md
IDLEREALM_TEST_CACHE=/tmp/tc/a "$GODOT" --headless --path . --script res://tests/run_tests.gd -- "--only=light plan,yard,in the new city"
bash tools/world3d/shot_game.sh OUT.png --seed=9 --layout=9 --cell=3,-45/47,20 --hour=23 --hero=0     # 60 to 90 s for the first place
"$GODOT" --headless --path . --script res://docs/plans/world_rebuild/handover/2026-12-27/coordinator_tools/yard_list.gd -- --seeds=9
W3_SHARED=1 python3 docs/plans/world_rebuild/board.py show S3-06     # W3_SHARED=1: the board on GitHub, not only this copy
```

After `--import` run `git checkout -- project.godot`. Two pictures at once are the most for 4 processor cores and 15 GB of memory.

## 9. Where every board item stands

The board (`BOARD.md`) is up to date for S3-05, S3-06, S3-11 and S3-13. Where it says less than the truth, the last column says what is true.

### Stage 2, towns and streets
**Done:** S2-01 to S2-04, S2-06 to S2-16, S2-21, S2-24 to S2-31, S2-33, S2-41, S2-42.

| Task | Board | What is true |
|---|---|---|
| S2-05 A street worth walking on | open | Waits for the corner (S2-37). Most of it came with other tasks |
| S2-17 Doors | open | Swinging doors were finished in `a3960995`. The board wants S2-35 closed first |
| S2-18 Test street, S2-19 Life in it, S2-20 Pictures and day limits | open | Not started. Need S2-34, S2-37, S2-39, S2-40 |
| S2-22 The street on the phone | open | Not started. The speed test of section 5 is its tool |
| S2-23 The owner sees the street | open | The owner's yes that closes stage 2 |
| S2-32 The library made again | waits for the owner | All pushed, only the review is open |
| S2-34 Houses with a shape | open | Timber shapes and both roof faults are in the game (`68673dfb`, `3cc24bdc`). See `villa_and_house_shapes.md` |
| S2-35 The doors, a second look | open | Pushed. Needs the owner's yes in words; can be asked with the adobe and castle houses |
| S2-36 Green at the foot of walls | open | **Finished, approved and in the game** (`3d233a3d`, "Wall plants approved as is."). The board refuses to close it before S2-37 |
| S2-37 One corner of the world | waits for the owner | "Do street corners with #5": it is judged with the test street |
| S2-38 Ground tiles, one by one | open | Soil, long grass and beaches are in. Look whether any ground kind lacks a yes, then close |
| S2-39 The kit in the approved look | claimed | Timber, fieldstone, log and sandstone are in the game. Adobe and castle wait for their next version (`adobe_and_castle.md`). The claim is of a helper who is gone |
| S2-40 Room for a street on the phone | blocked | Paused by the owner; its lab has a four minute test that never ran on the phone |

### Stage 3, whole towns
| Task | State |
|---|---|
| S3-01 to S3-04 Layout 9, buildings, streets, city | Done, behind `--layout=9` |
| S3-05 Living in the new buildings | Half done, section 4 |
| S3-06 Light first | Version 6 waits for the owner's look |
| S3-07 Old saves move in | Not to start before S3-05 and S3-06 are settled |
| S3-08 A town inspector | Not started, needs S3-05. The checks of `test_w3_living.gd` are a beginning |
| S3-09 Walls, gates and towers | A wall, gate and tower exist as a sample, see `adobe_and_castle.md` |
| S3-10 The square | Not started; one sample, then the owner's yes |
| S3-11 Yards and gardens | Version 6 waits for the owner's look |
| S3-12 Lamps with a daily life | Not started, needs S3-05 |
| S3-13 Villages, farmland, lanes | Allowed, not begun, section 6 |
| S3-14 Three more taverns | Garden tavern, see `desert_and_tavern.md`; the other two not started |
| S3-15 Two inns | Coaching inn, see `mountains_and_inn.md`; second inn not started |
| S3-16 Homes, shacks, manors | Waits for the owner's yes to the rooms |
| S3-17 Three villas | One sample, see `villa_and_house_shapes.md` |
| S3-18 The castle, S3-28 Guilds, S3-29 Temple and chapel | Not started |
| S3-19 Smithies and stores | Rooms, one more pass asked, see `rooms_and_decor.md` |
| S3-20 to S3-23, S3-25, S3-26, S3-30, S3-36 Other trades, farms, fighting pit | Not started; they follow the yes to the rooms |
| S3-37 How a room is furnished | Done in the generator; its look is judged with S3-19 |
| S3-31 to S3-34 Trips and maps, stand-ins, full town at speed, the critic's walk | Not started |
| S3-35 The new world becomes the game | The owner's big yes. Don't start |

### Stages 4 and 5
Nothing started as a stage. Brought forward by the owner: mountains (S5-07, version 6 approved, `mountains_and_inn.md`) and desert (S5-05, S5-36, `desert_and_tavern.md`). Caves, mines, crypts and graveyards (S5-10 to S5-12, S5-15) belong to the branch `agent/underground`: don't touch it.

## 10. Open questions for the owner

1. Lights version 6: like this?
2. Yards version 6: enough variety?
3. Figures from the phone (section 5), or may a test build be made on the lab computer and handed out on GitHub?
4. S2-35: are the doors approved?
5. Villages: a sample of crops and a windmill, when it is their turn.

## 11. The owner's words that bind this work

- "Make that a hard rule, no work past v5 without getting my feedback or approval."
- "Leave the townfolk, walking and speed work. Move on" (26 December). Since then the hero and townsfolk may *use* the new buildings; their bodies and gait stay as they are.
- "Hedges approved": no more changes.
- "Groves are done."
- Street lamps: "on a curb or against a wall", never before a window or door.
- "make sure there is a curb along town roads".
- Desert cities: "Yes, sand, desert plants, adobe, sandstone and then fieldstone/castles/castle walls that are the same as normal ones but hued the same as sandstone".
- "Double check if something has been started before assigning it. Assume the handover isn't complete."
- At most six helpers in all.
