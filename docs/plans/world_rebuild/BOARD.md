# World rebuild: task board

Made by `board.py`; do not edit by hand. The instructions are in `GUIDE.md` and `stages/`.

## Paused 2026-12-24 (evening; 05:28 UTC on 2026-12-25)

Owner: "Pause work and update tracking document". **Build nothing until the owner says to go on.** This part is written by hand in `PAUSED.md` and shown here by `board.py`; delete that file when work goes on.

**Where it stands:** 149 tasks: 44 done, 11 half done, 94 not begun. Stage 1 is finished (23 of 23). Stage 2: 21 of 42 done.

### Finished

- **Stage 1:** the tavern (one floor, inside approved, must stay exactly as it is), all 91 of the owner's models light enough for the phone, sets, light, hours, quality steps, the lab app.
- **Stage 2, in the running game's 3D view (off by default):** town paving, grass tile, curb, timber houses in fine relief with doors and windows, smithies and stores with their stations, daylight and night, walking in, roofs that open, block size, picture memory 349 MB on the owner's phone (limit 400).
- **Tests:** the whole suite passed 421 of 422 at 05:25 UTC; "foraging: plants are repeatable" fails on `main` too. What was pushed after 05:08 UTC (S2-32's last faces and the insides of kit houses, S2-37's trees and street things in the game) has **not** been through the whole suite.

### Half done

"Parked" is the project's shared folder, `world3d/parked/<task>/`: a patch and a `README.md` that says how to go on. All first patches were checked against today's `world3d` and still apply; nothing of them is on GitHub.

| Task | Who | What is there | Parked | Next step |
|---|---|---|---|---|
| S2-16 Things over the world | helper-houses | Names, bars, words and spells follow the 3D heads; the approved tavern stands in the town. Four new tests pass | S2-16 | Patch, whole suite, a fishing picture, push |
| S2-39 The kit's look | helper-kit | Timber set pushed. Fieldstone house, round two with its thatch, made but not tested, **not shown yet** | S2-39 | Finish the corner stone, new picture, owner's yes; then log, sandstone, adobe, castle stone, one sample each |
| S2-29 Trees | helper-trees | The oak shown to the owner is pushed. The polished one gets 7 of 10 from reviewers, the goal is 8, **not shown yet** | S2-29 (patch 1, then 2) | Taller uneven crown, softer sunlit leaves, calmer bark; review; show. No other tree before the yes |
| S2-38 Ground tiles | helper-ground | Paving and grass pushed. Dirt in two shades, raised grass edge, standing long grass made and shown | S2-38 | After the owner's answers: patch, import, tests, running game, push; then sand |
| S2-13 Townsfolk | helper-view | The blacksmith is in the game and shown | S2-13 (not run) | Skin and hair as in the old pictures, sitting; the other 13 after the yes |
| S2-11 Street things | helper-catalogue | Ten pieces pushed and shown | nothing | After the yes: the owner's other models, then the scripted ones, shop signs |
| S2-35 Doors and windows | helper-catalogue-b | All six styles pushed; timber seen by the owner | nothing | Judge them in each style's sample house (S2-39) |
| S2-32 Library | helper-tavern-b | All faces and the insides of kit houses pushed | nothing | A review, and the owner's yes to log, adobe and castle stone on their sample houses |
| S2-42 Smithy and store furnished | helper-tavern | Bellows, trough, coal, swords, ladder written, not run | S2-42 | Two numbers into the test, tests, `check_house.py --layout=9`, review, push |
| S2-37 The corner | helper-light | Trees and street things stand in the running game; a corner set by hand, `--corner=1`, **not shown yet** | S2-37 (not run) | After the oak's yes: six pictures, review, show |
| S2-40 Room on the phone | helper-view | One frame brake instead of two, and the phone test, pushed | nothing | The figures from the owner's phone, then cut what costs most |

S2-21 (quality steps in the game) is not claimed, but a first script for it lies in `parked/S2-21`, never run.

### Waits for the owner

1. **Longer grass with the raised edge:** put it in?
2. **Soil:** light tan or dark brown? (Suggested: light tan)
3. **Street things:** shall the rest look like the stall, well and barrels?
4. **Townsfolk:** shall the other 13 be made like the blacksmith?
5. **Phone:** one run of "Find out (4 min)" in the lab app, then Copy.

Comes to them later: the fieldstone house, the polished oak, the corner. Before stage 3: one floor for the other taverns and inns too?

### Order when work goes on

1. The whole suite on `world3d` as it is, because the last pushes have not been through it.
2. S2-16 (S2-21 waits for its files), then S2-42.
3. What the owner answered: S2-38, S2-11, S2-13, S2-40.
4. To show: S2-39 fieldstone, S2-29 oak. With the oak's yes S2-37, the corner.
5. Then S2-21, S2-34, S2-05, S2-17, S2-19, S2-36, and the test street S2-18, S2-20, S2-22, S2-23.

Each helper keeps its claim. If one is gone: `w3 release <task>`, claim it under a new name, read the last note (`w3 show <task>`) and the README in its parked folder.

### The owner's words of 2026-12-24, in order

- Homes: "A mix". Smooth or blocky: "3", then "Make it a slider".
- "Feel free to enlist more helpers for this work. Just ensure you create a simplified start to plan so they don't need to reread everything and download everything unless irs necessary"
- "Keep only oak, birch, hedge and bush. Add pine instead of cyprus, and willow instead of linden. All trees need much more work"
- "Buildings with bricks seem to have random lines for the brick outlines that don't look correct. I want actual 3d bricks that are combined into walls"
- "I liked the paved ground tiles from the existing game. I don't want any other paving currently. I would like to see each ground tile as they are created. So far the trees are very low quality, I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur."
- "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d"
- "Stairs approved. Paving approve, make sure there is a curb along town roads"
- "1 yes, 2 yes, 3 fine relief": the grass tile, the curb along all town roads, the houses' finish
- "Another polishing pass on the oak"
- On the dirt tiles: "Change the dirt", then "Color only. I want grass to look like it has more height than the dirt, it would add depth", then "Also note how my current grass has height and patches of longer grass."
- "Pause work and update tracking document"

They also asked for a short update every hour while work runs; it is switched off for the pause and goes on with the work.

What they mean for the work stands in `GUIDE.md` section 1.

---

**44 of 149 done**, 9 claimed, 1 waiting for the owner, 1 blocked. About 95 hours of work left.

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

## Stage 2 (21 of 42 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [x] | S2-24 | The newest main comes in | S | S1-18 | cloud-a | done, commit c39eafa: merge of main da298b7; stow and off hand in ActorRig; whole suite 382 of 383, plants rep |
| [x] | S2-25 | The people's pictures take less memory | L | S2-24 | cloud-a | done, commit c39eafa: lab at Ultra 1,465 -> 240 MB of textures; files 233 -> 247 MB; six pairs blind (Opus): c |
| [x] | S2-26 | What the reviewers found | M | S1-18 | helper-tavern | done, commit 693545b: Commit 693545b. check_set.py tavern_hearth: GATE PASS, both plans (54018 and 53343 trian |
| [x] | S2-01 | The 2D world stops drawing | M | S1-18 | helper-2d-off | done, commit 3f40478: w3 test world3d,town,stream,interior,mines,waystation,nav with the building art fetched: |
| [x] | S2-02 | The new view beside the game | L | S2-01 | helper-view | done, commit 09d2504a: Commit 09d2504a. w3 test world3d on the merged world3d: 31 of 31. w3 test loading,telep |
| [x] | S2-03 | Far places and upper floors | M | S2-02 | helper-view | done, commit 4bad0365: w3 test world3d: 43 of 43 (new: upstairs is above, 20 cells and two floors; moving the  |
| [x] | S2-04 | The ground | L | S2-01 | helper-ground | done, commit ea4bf51: Commit ea4bf51. w3 test ground on the merged world3d: 13 of 13 (four new in tests/test_w |
| [ ] | S2-05 | A street worth walking on | M | S2-04, S1-14, S2-37 | - | given back: Waits for the owner's yes to the corner (S2-37); the ground tiles are S2-38 |
| [x] | S2-06 | Lamps and walls for the light grid | M | S2-02, S1-11 | helper-houses | done, commit 6f269fe: Commit 6f269fe. w3 test world3d on the merged branch: 46 of 47, the one failure was my n |
| [x] | S2-07 | The catalogue: finished buildings first, the kit second | L | S1-18, S1-07, S1-08 | helper-catalogue | done, commit 3b6772b: w3 test world3d,interior on 3b6772b (after the merge with S2-14's first push): 20 passed |
| [x] | S2-08 | The stations of smithy and store | M | S1-18, S1-23 | helper-tavern | done, commit 7d03ed9: 7d03ed9. w3 test world3d 47 passed, 2 failed, the two that also fail without it (walker  |
| [x] | S2-09 | Kit pieces: timber whole, and fieldstone | XL | S1-18, S1-20 | helper-kit | done, commit f2e7055: ids.sh over ten worlds (1-9, 12; 413 timber and 238 fieldstone houses): 248 + 258 ids, n |
| [x] | S2-10 | Kit pieces: log, castle stone, sandstone, adobe | XL | S2-09 | helper-kit | done, commit 60064749: Six styles stand and pass their tests (its own proof of 02:39). A fresh reviewer still  |
| [~] | S2-11 | Things that stand in a street | L | S1-18, S1-14, S1-23 | helper-catalogue | PAUSED by the owner, 2026-12-25: "Pause work and update tracking document". DONE and pushed (last commit 792b0 |
| [x] | S2-12 | Everybody has a body | M | S2-02, S1-12, S2-25 | helper-view | done, commit b49dfbc0: w3 test world3d: 33 of 33 (two new: every walker gets a body and loses it, with 30 anim |
| [~] | S2-13 | Townsfolk in 3D | L | S2-12 | helper-view | PAUSED by the owner. DONE and pushed (3b1ee5a7, c90617ac; 49 world3d tests pass): lod_actor.py, Crowd, the bla |
| [x] | S2-14 | Street trees and hedges | L | S1-18, S1-03 | helper-trees | done, commit c17e179: Pushed c17e179. trees_town.py gives the same 18 files twice (md5), with plain Python and |
| [x] | S2-28 | Everyone finds a seat in a booth | S | S2-07 | helper-catalogue | done, commit 2282f76: w3 test world3d,interior,tavern,squares,roles on 2282f76: 37 passed, 1 failed (fort kit, |
| [~] | S2-29 | The trees made again (owner approves) | L | S2-14 | helper-trees | PAUSED by the owner, 2026-12-25; the claim stays. The owner's answer on the oak: another polishing pass; no ot |
| [x] | S2-30 | The doors | S | S1-18, S1-03 | helper-catalogue | done, commit fcfc4eb: fcfc4eb. Seven kinds (15 pieces, 336 KB), each leaf 224 to 288 triangles; 3 new tests pa |
| [x] | S2-31 | The previous kit in real 3D: stairs, then one house (owner approves) | L | S2-09 | helper-kit | approved by the owner: "Stairs approved. / 3 fine relief" |
| [?] | S2-32 | The library made again (owner approves) | L | S1-18 | helper-tavern-b | PAUSED by the owner 2026-12-25 05:30Z. All pushed: eleven sculpted faces, among them log, adobe and castle sto |
| [x] | S2-33 | Daylight and night outdoors | M | S1-18 | helper-light | done, commit baf4e2c: Second round pushed: night calm and grey (light.json, MOON_GREY 0.62, grass greyed by mo |
| [ ] | S2-34 | Houses with a shape | L | S2-39 | - |  |
| [~] | S2-35 | The doors, a second look (owner approves) | S | S2-30 | helper-catalogue-b | PAUSED by the owner, 2026-12-25. DONE and pushed (d8414c43): all doors and windows of the six styles, each wit |
| [ ] | S2-36 | Green at the foot of walls | M | S2-29, S2-37 | - |  |
| [~] | S2-38 | The ground tiles, one by one (owner approves) | L | S2-04 | helper-ground | PAUSED by the owner 2026-12-25 ('Pause work and update tracking document'); claim kept. DONE and pushed: town  |
| [~] | S2-42 | A smithy and a store with everything in its place | M | S2-08, S2-15 | helper-tavern | PAUSED by the owner 2026-12-25 05:30Z, claim kept by helper-tavern. Written but not yet tested, nothing of it  |
| [~] | S2-37 | One corner of the world (owner approves) | S | S2-31 | helper-light | PAUSED by the owner, 2026-12-25. Claim kept. DONE (62c35cc): PieceLayer puts oaks, bushes, stalls and rails in |
| [~] | S2-39 | The kit in the approved look: timber whole, then the other styles (owner approves) | XL | S2-31 | helper-kit | PAUSED by the owner 2026-12-25 05:29Z, claim kept. DONE and pushed (e827731): the whole timber set in fine rel |
| [!] | S2-40 | Room for a street on the phone | L | S2-25 | helper-view | PAUSED by the owner. DONE and pushed (ad41bb35): one frame brake instead of two, the 'Find out (4 min)' test.  |
| [x] | S2-41 | A curb along the town roads (owner approves) | M | S2-04 | helper-light-b | approved by the owner: "2 yes (Curb: use it along all town roads?), 2026-12-25" |
| [x] | S2-27 | Any house from the kit | L | S2-07, S2-09 | helper-houses | done, commit 20bc093: Commit 20bc093. check_house.py house blacksmith general_store --seeds=5: HOUSE PASS (15  |
| [x] | S2-15 | Houses in the running game | L | S2-02, S2-06, S2-07, S2-27 | helper-houses | done, commit c9ff0cf: Commit c9ff0cf. w3 test world3d on the pushed state: 53 passed, 0 failed, 4 of them new  |
| [~] | S2-16 | Things drawn over the world | M | S2-12, S2-15 | helper-houses | PAUSED on the owner's word. Done, not pushed: names, bars, words, numbers and spells follow the 3D head; no na |
| [ ] | S2-17 | Doors | M | S2-15, S2-35 | - |  |
| [ ] | S2-18 | The test street | M | S1-18, S2-07, S2-08, S2-25, S2-27, S2-32, S2-34, S2-37, S2-39, S2-40, S2-42 | - |  |
| [ ] | S2-19 | Life in the street | M | S1-18, S2-18, S2-11, S2-29, S2-36 | - |  |
| [ ] | S2-20 | Pictures of places, and the day limits | M | S1-18, S2-18 | - |  |
| [ ] | S2-21 | Quality steps in the game **ready** | M | S2-04, S2-15, S1-15 | - |  |
| [ ] | S2-22 | The street on the phone | M | S2-13, S2-17, S2-19, S2-20, S2-21 | - |  |
| [ ] | S2-23 | The owner sees the street (owner approves) | S | S2-22 | - |  |

## Stage 3 (0 of 35 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [ ] | S3-01 | Layout version 9 and its lots | M | S2-23 | - |  |
| [ ] | S3-02 | Which building stands where | L | S3-01 | - |  |
| [ ] | S3-03 | Streets for bigger buildings | XL | S3-02 | - |  |
| [ ] | S3-04 | A bigger city | L | S3-03 | - |  |
| [ ] | S3-05 | Living in the new buildings | L | S3-02 | - |  |
| [ ] | S3-06 | Light first | L | S3-04 | - |  |
| [ ] | S3-07 | Old saves move in | M | S3-05, S3-06 | - |  |
| [ ] | S3-08 | A town inspector | M | S3-05 | - |  |
| [ ] | S3-09 | Walls, gates and towers | L | S2-23, S2-11 | - |  |
| [ ] | S3-10 | The square (owner approves) | L | S2-11, S3-06 | - |  |
| [ ] | S3-11 | Yards and gardens | M | S3-03, S2-11, S2-14 | - |  |
| [ ] | S3-12 | Lamps with a daily life | M | S3-05, S3-06 | - |  |
| [ ] | S3-13 | Villages, farmland and lanes | L | S3-04, S2-14, S1-23 | - |  |
| [ ] | S3-14 | Three more taverns | XL | S2-23, S1-23 | - |  |
| [ ] | S3-15 | Two inns | L | S2-23, S1-23 | - |  |
| [ ] | S3-16 | Homes, shacks and manors | L | S3-37, S1-23 | - |  |
| [ ] | S3-17 | Three villas | L | S2-23, S1-23 | - |  |
| [ ] | S3-18 | The castle | XL | S2-23, S1-23 | - |  |
| [ ] | S3-19 | Smithies and stores | M | S3-37, S2-08 | - |  |
| [ ] | S3-20 | Alchemist and tailor | M | S3-37, S1-23 | - |  |
| [ ] | S3-21 | Bank, barracks, jail | L | S3-37, S1-23 | - |  |
| [ ] | S3-22 | Bowyer and carpenter | M | S3-37, S1-23 | - |  |
| [ ] | S3-23 | Provisioner, fishmonger, shipwright | L | S3-37, S1-23 | - |  |
| [ ] | S3-25 | Jeweler, scribe, hospital, parlour house | L | S3-37, S1-23 | - |  |
| [ ] | S3-26 | Stables, warehouses, trader's yard | L | S3-37, S1-23 | - |  |
| [ ] | S3-28 | The three guilds | XL | S2-23, S1-23 | - |  |
| [ ] | S3-29 | Temple and chapel | L | S2-23, S1-23 | - |  |
| [ ] | S3-30 | Farmhouses, barns, shed | M | S3-37, S1-23 | - |  |
| [ ] | S3-36 | The fighting pit | S | S3-37 | - |  |
| [ ] | S3-37 | How the generator furnishes a room | L | S2-23 | - |  |
| [ ] | S3-31 | Trips, quests and maps in the new city | M | S3-07 | - |  |
| [ ] | S3-32 | Stand-ins for what is not made yet | L | S2-04, S2-12, S3-08 | - |  |
| [ ] | S3-33 | A full town at full speed | L | S3-10, S3-11, S3-12, S3-13, S3-32 | - |  |
| [ ] | S3-34 | The art critic walks the world | L | S3-33, S3-14, S3-15, S3-16, S3-17, S3-18, S3-19, S3-20, S3-21, S3-22, S3-23, S3-25, S3-26, S3-28, S3-29, S3-30, S3-31, S3-09, S3-36 | - |  |
| [ ] | S3-35 | The new world becomes the game (owner approves) | M | S3-34 | - |  |

## Stage 4 (0 of 14 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [ ] | S4-01 | The tree maker grows up | L | S3-35 | - |  |
| [ ] | S4-02 | The trees of the realm | L | S4-01 | - |  |
| [ ] | S4-03 | Woods by the thousand | L | S4-02 | - |  |
| [ ] | S4-04 | Grass you wade through | L | S3-35 | - |  |
| [ ] | S4-05 | The forest floor | M | S4-03 | - |  |
| [ ] | S4-06 | Roads, bridges and waystones | L | S3-35 | - |  |
| [ ] | S4-07 | Water | L | S3-35 | - |  |
| [ ] | S4-08 | Heights in the country | L | S4-05 | - |  |
| [ ] | S4-09 | Weather | M | S4-04, S4-07 | - |  |
| [ ] | S4-10 | Light and life in the wild | M | S4-03, S4-04 | - |  |
| [ ] | S4-11 | Things to gather | M | S4-04 | - |  |
| [ ] | S4-12 | Creatures and the sockets | L | S3-35 | - |  |
| [ ] | S4-13 | The meadow is judged | L | S4-05, S4-06, S4-08, S4-09, S4-10, S4-11, S4-12 | - |  |
| [ ] | S4-14 | The owner walks in the forest (owner approves) | S | S4-13 | - |  |

## Stage 5 (0 of 35 done)

| | Task | What | Size | Needs | Who | Last word |
|---|---|---|---|---|---|---|
| [ ] | S5-01 | Swamp ground and black water | M | S4-14 | - |  |
| [ ] | S5-02 | What grows in the swamp | L | S5-01, S4-02 | - |  |
| [ ] | S5-03 | The swamp as a signature place (owner approves) | M | S5-02 | - |  |
| [ ] | S5-04 | Desert: dunes and wind | L | S4-14 | - |  |
| [ ] | S5-05 | Oases, ruins and desert plants (owner approves) | L | S5-04 | - |  |
| [ ] | S5-30 | The desert style: add-ons for the kit, on two homes (owner approves) | L | S4-14 | - |  |
| [ ] | S5-31 | Dome house, tower house and the desert villa | L | S5-30 | - |  |
| [ ] | S5-32 | Desert tavern, temple and covered market | XL | S5-30 | - |  |
| [ ] | S5-33 | Desert shells for inns, guilds and castle | XL | S5-30 | - |  |
| [ ] | S5-34 | Desert trades and city walls from the kit | L | S5-30 | - |  |
| [ ] | S5-36 | Desert cities (owner approves) | L | S5-05, S5-31, S5-32, S5-33, S5-34 | - |  |
| [ ] | S5-06 | Beach and surf | L | S4-14 | - |  |
| [ ] | S5-07 | Mountains | XL | S4-14, S4-08 | - |  |
| [ ] | S5-08 | The docks (owner approves) | L | S5-06, S2-11 | - |  |
| [ ] | S5-09 | Sailing and fishing | M | S5-08 | - |  |
| [ ] | S5-10 | Caves and mines: rock from inside | XL | S4-14 | - |  |
| [ ] | S5-11 | The mine as a signature place (owner approves) | L | S5-10, S1-23 | - |  |
| [ ] | S5-12 | Crypts and tombs | L | S5-10 | - |  |
| [ ] | S5-13 | Bog cave and swamp grotto | L | S5-10, S5-02 | - |  |
| [ ] | S5-14 | The corrupted oasis below | L | S5-10, S5-05 | - |  |
| [ ] | S5-15 | Graveyards | L | S4-14, S1-23 | - |  |
| [ ] | S5-16 | Forts, camps and small places | L | S5-15, S3-09 | - |  |
| [ ] | S5-17 | The hero's fields | M | S4-04, S4-14 | - |  |
| [ ] | S5-18 | The hero's land | M | S5-17 | - |  |
| [ ] | S5-19 | Furniture you can buy | L | S1-23, S4-14 | - |  |
| [ ] | S5-20 | The first three homes | L | S5-19, S5-18 | - |  |
| [ ] | S5-21 | Villa, tower and keep | XL | S5-20 | - |  |
| [ ] | S5-22 | Blows and spells | L | S4-14, S4-12 | - |  |
| [ ] | S5-23 | The hero's own light and traces | M | S4-14, S4-12 | - |  |
| [ ] | S5-24 | Every pose in the right place | L | S5-20, S3-05 | - |  |
| [ ] | S5-25 | Watch mode | M | S4-14, S3-35, S4-10 | - |  |
| [ ] | S5-26 | Older phones and the size of the game | L | S4-14 | - |  |
| [ ] | S5-27 | The old art leaves (owner approves) | L | S5-03, S5-36, S5-05, S5-07, S5-08, S5-09, S5-11, S5-12, S5-13, S5-14, S5-16, S5-21, S5-22, S5-23, S5-24 | - |  |
| [ ] | S5-28 | The whole world is judged | L | S5-27, S5-25, S5-26, S5-15, S5-10 | - |  |
| [ ] | S5-29 | Release (owner approves) | M | S5-28 | - |  |
