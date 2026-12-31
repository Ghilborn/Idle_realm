> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# World rebuild: handover of 27 December 2026

**Newer than this page:** the owner answered a review page in the evening of 27 December. Read `OWNER_ANSWERS.md` beside this file first; it settles most of section 6. All helpers are gone; one session does the work.

For the next coordinator, on branch `world3d`. All work is paused on the owner's word. This page replaces `../HANDOVER.md` of 26 December wherever the two differ. Words in quotation marks are the owner's. Times are UTC-7.

**How to read this folder**

| File | What it holds |
|---|---|
| `HANDOVER.md` (this page) | The whole picture: the owner's notes, decisions, plan, order of work, rules |
| `coordinator_thread.md` | Town generator, light plan, yards, sandstone, gables, hedges, the board |
| `desert_and_tavern.md` | Desert street and plants, garden tavern, wall plants, floating things |
| `rooms_and_decor.md` | Furnished rooms, the list of all decor models, the fade, lighter streets |
| `mountains_and_inn.md` | Mountains, coaching inn, wagon |
| `villa_and_house_shapes.md` | Villa, timber house shapes, two roof faults |
| `decor_catalogue/` | Every decor model there is, on picture sheets, with a table of which to use instead of which |
| `coordinator_tools/`, `parked/`, `mountains_and_inn/`, `villa_and_house_shapes/` | Small tools, half-done pieces and pictures that the helper files name |
| `reference/` | The owner's reference pictures of this morning (points 1 and 7) and for the mountains (point 9) |
| `pictures/` | What the owner was shown and judged this morning; the number is the point it belongs to |

The five helper files were written by the helpers when they stopped, and are the source for commits, commands and measurements. Section 3 sums them up, and stands in for the sixth (adobe and castle), which was not written.

## 1. Where the plan stands

The plan has five stages (`../../START.md`, `../../stages/`, `../../BOARD.md`).

| Stage | What it is | State |
|---|---|---|
| 1 | One tavern in real 3D, proven on the phone | Done and approved |
| 2 | Towns and streets: houses, trees, ground, street things | Nearly done. Left: the owner's yes to adobe and castle houses, then the test street (S2-18 to S2-23), which is tried on the phone and needs a yes |
| 3 | Whole towns from any seed, bigger lots, special buildings, old saves moved in | Started on 26 December, 23:13, on the owner's word, before stage 2 has closed. The generator part is well on; single buildings exist as samples |
| 4 | Meadow and forest, water, weather, creatures | Not started. Needs its own yes |
| 5 | Desert, swamp, coast, mountains, docks, dungeons, the hero's land, fighting, release | Not started as a stage. Two parts were brought forward by the owner: mountains (S5-07) and desert cities (S5-36, S5-05) |

**In the game's 3D view now, approved:** tavern `tavern_hearth`; hills, sea, swamp; town paving, grass and kerbs; timber, fieldstone, log and sandstone houses; house shapes on timber houses (bay windows, overhanging floors, outside chimneys); street things; townsfolk; oak, birch, pine, willow and bushes; hedges (version 3); plants at house walls (version 4); the smooth fade round the hero (version 5); nothing floating in towns; the gable fix with its turned roofs; the kerb fix after far jumps.

**Made, on `world3d`, switched off:** town layout version 9 (bigger lots, streets, city of 280 cells with wall radius 88), light plan and yards (version 6), furnished rooms, garden tavern (version 5), coaching inn (version 5), villa (version 5), mountain section (version 6), desert street (version 5). **Made, but not on GitHub:** adobe and castle houses, castle wall, gate and tower. Section 3 has the commits; the helper files say how to switch each one on.

## 2. The owner's notes of this morning, word for word

At 05:51 the owner was sent a numbered list, with numbers 14 and 15 after it, and answered it at 06:35. Each point below gives the note first, then what was asked, the pick that "as you recommend" refers to where that matters, and what has to be done. Section 3 says how far each one got before the pause.

### 1. Desert plants
> "I want you to start from scratch on the desert plants. My original models were bad. The are new reference sheets to work from attached"

- Sheets, each with front, back and side: `reference/1_joshua_tree_tall.jpg`, `1_joshua_tree_three_heads.jpg`, `1_cactus_tall.jpg`, `1_agave.jpg`, `1_cactus_barrel.jpg`, `1_prickly_pear.jpg`.
- Do not improve the old models further (that was the owner's wish the evening before; this note replaces it). New pieces, own version count, stop at 5 at the latest.
- Show each beside its sheet, close up and in the desert street.
- About the street itself: "The desert looks good so far, I don't mind the yellow. Continue down that path" (26 December). No other remark this morning, and **no yes yet to putting the desert look into all desert cities**.

### 2. Garden tavern
> "roof tiles could be slightly smaller but need to have a 3d look. Rotate the booth in top corner. Make sure for all seating that a npc can actually get to the seat."

- One new version, then show it. "All seating" is read as every building with seats: tavern, inn, villa, rooms. Test it by walking an NPC to each seat.

### 3. Adobe house
> "Adobe roof is fine. For the roof decorations, why did you recreate low poly crates etc. We have much better assets created no? If we don't have enough desert theme decorations make them high quality."

- Keep the roof. Replace the decorations with good existing models; make missing desert ones in high quality.
- The owner asked a question and is owed a plain answer: see section 3.

### 4. Castle house
> "Remove the turret. Just make the roof stone, no wood."

### 5. Yards and gardens
> "What's the limit they go over. The yards have to much repeating decorations and patterns."

- Answered at 06:36: 180,000 triangles and 120 draws a screen at Medium. The yards reached up to 215,000 and 122; the garden streets were over without yards too.
- One new version with more variety, from the good models, then show it.

### 6. Light plan
> "Center of light source to white/bright. Dim centers a bit and do another round to improve the lighting."

- One new version, then show it. Include the fix for the door in seed 7 that has no room for its light once the coaching inn stands there.

### 7. Furnished rooms
> "rooms need work, some have a massive chair. I don't want half walls, it looks like you again created low poly versions of assets instead of using existing higher quality ones. In general they seem illogically placed and lack asthetic. Do one more pass on these. I have added new reference art for the residential home, blacksmith and general store to show layout examples."

- Layout examples: `reference/7_home_and_blacksmith_layout.jpg`, `reference/7_general_store_layout.jpg`. They carry the words "Version 5" as a title only.
- One more pass, then show each room beside its picture.
- **Unclear:** "half walls". The owner's own pictures cut the front walls low, so this may mean low walls inside the rooms. Say how you read it when you show the rooms.

### 8. Coaching inn
> "The wagon feels small. A horse should be able to got in stirrups and pull it. Then make sure the coaching inn entrance size would allow it to enter."

- A horse must fit in the shafts at its real size; the arch and yard must let horse and wagon in. Test it.
- The pick on the list was one more version for weight and the dark yard: include both, and the faults the helper named.

### 9. Mountains
> "Mountains look good for now. Approved."

- This approves **version 6**, the separate rocks shown beside `reference/9_mountains.png`. Version 5 (`--mountains3d=1`) was turned down before that: "look ai generated. The rocks and peaks all appear to blend together."
- What was approved is one small section. Next: spread it over the game's mountains, make the rocks solid, keep mines and caves reachable, keep to the phone limits, then switch it on and show a picture from the running game.

### 10 to 13
> "as you recommend."

| Point | The pick the owner accepted |
|---|---|
| 10 Turned roofs | "I'd keep them." The turned roofs stay |
| 11 Villages | "today's worlds have none. I'd bring them back." Behind the switch first (S3-13) |
| 12 Townsfolk | The hero and townsfolk may use the new shops, beds, seats and locks (S3-05). The dropped remake of the townsfolk's bodies stays dropped |
| 13 Busy streets | "I'd test on your phone before cutting detail." Cut nothing yet; prepare a test of the busiest streets for the owner's Pixel 8 |

### 14. Villa
> "Villa looks good except for the low quality of decorations and furniture. Again make sure you are reusing assets where possible. There should be an extensive interior decorations kit to pull from and use. Rehue, resize etc to fit each theme."

- Suggested on the list and not objected to: raise the terrace properly in the running game. A version with its door at the back was asked about by the helper, and waits until the owner has seen the next one.

### 15. Castle wall, gate and tower
> "gate and Tower look good. Not sure why the castle is blocking half the gate."

- Look approved in words for gate and tower; the wall got no remark. Keep the way through the gate clear.
- Suggested on the list and not objected to: mend the castle gates that stay an open gap (seen in seeds 1 and 3), and bring the castle quarter under the limit **before** castle houses, walls and gate are switched on.

### Messages after the notes
- "You can continue working with all helpers. use my Claude code usage."
- "Make sure all work is push to GitHub"
- "Make sure mountains are pushed immediately and tell me what branch" (done: `7e6a024b`)
- 07:02: "Pause work once all helpers have reached a safe spot." This page and the prompt were asked for in the same message.

**The thread through points 3, 7 and 14:** reuse good models. A list of every decor model there is was made for this; see section 3 and `rooms_and_decor.md`. Read it before you model or place any prop.

## 3. What the helpers did with it before the pause

All six helpers stopped on 27 December between 11:12 and 11:30 (the five-hour limit of the owner's plan had halted them from about 07:06 to 11:10). Everything they had is on `world3d`, **except the adobe and castle houses, castle wall, gate and tower**: the owner stopped all work at 11:30, before that helper had pushed. **Nobody ran the whole test suite, and nothing was tried on a phone.** The scores are the makers' own.

| Point | Where it stands | Commit | Seen by the owner? |
|---|---|---|---|
| 1 Desert plants | All six modelled new from the sheets, **version 3 of 5**, about 8 of 10. Parked, not in the game | `509e035d` | **Yes, evening:** only the Joshua tree's leaves bigger |
| 2 Garden tavern | **Version 6 modelled, not baked.** Smaller hollow clay tiles, booth turned, 44 seats with a free way on the plan. The game's sample is still version 5 | `509e035d`, `ca8fa211` | **Yes, evening** (preview of version 6): counter in one piece |
| 3 Adobe house | Version 5 exists. The better roof decorations are **not begun** | **Not on GitHub**, see below | Version 5 only |
| 4 Castle house | Version 5 exists. No turret and an all-stone roof: **not begun** | **Not on GitHub**, see below | Version 5 only |
| 5 Yards | **Version 6 made**, 17 themes in five enclosures. 8 of 10. **Heaviest new street 256,010 triangles and 159 draws at night** (limits 180,000 and 120) | `9cebf892` | **Approved, version 6.** Weight still to come down |
| 6 Light plan | **Version 7 made** on the owner's word ("fix the noted weak spots on lights"): lamplit grass stays green, water glitters instead of being lit like a floor, things beside a brazier keep their colour. 5 of 8 night pictures pass: the garden at 53,-5 and 50,-9 (same yard) passed in version 6 and is now just under the contrast mark, -42,55 failed before too. Pictures `lights_v6_v7_1080x1920.jpg`, `lights_v7_eight_views.jpg` | branch `world3d` | **Shown, waits for the owner.** No version 8 without their word. **Fire (27 Dec, on the owner's words and their torch GIF):** `scripts/world3d/fire_light.gd` is the one rule for every fire of the 3D view. Strength beats 2 to 4 times a second (open fires spread 0.17, which the grass shows as about 0.10, as the GIF; lanterns, windows and candles within 5%), the pool's radius moves by 5%, only shadows shift, nothing runs along the ground, magic stays calm. Braziers have a real flame (`shaders/world3d/fx_fire.gdshader`, `Fx3D` "fire"): tongues with depth, a see-through sheet at the front rim, drastically thinner with height, one draw; their iron stays black (`own_fire` in `set_lit`). **Street lamps** hold a small flame behind their glass (`halo.gdshader`, approved by the owner). The full test run on this state was stopped before its end on the owner's word: not all tests have passed on it. **Shadows from lamps** have true lengths: the grid's wall map holds the height of hedges, bushes, fences, props and tree trunks (`LightGrid.set_walls` `highs`), each lamp its own height; a brazier's light stands a little over a hedge's top, so the hedge's shadow has an end and is seen as one (the owner chose that picture, `hedge_shadow_chosen.jpg`). **Nights are much darker** (`light.json`) and open fires reach 1.9 times as far, fading exponentially. `critic.gd --kind=night` was tuned for the brighter nights and now calls 5 of 8 views too flat. Open: campfires, torches and hearths still have the old flame; all windows of one house flicker together **Phase 2 (27 Dec, owner's words):** the new flames burn in every light source of the 3D view (campfire, torch, candle, hearth, forge, wall and swamp lanterns; `Fx3D.make("flame", at, size)` picks by size, so `agent/underground` gets them when merged). Everything in `street.json` and all props stop lamp light (`LampKeeper.stops_lamps`). People, enemies and animals throw shadows from lamps, reckoned in `light_grid.gdshader` from where they stand (the 16 nearest; sizes `wide` and `tall` in `data/world3d/actors.json`). A carried torch pales beside a stronger lamp (`PALE`). The great mushrooms and small glowing plants light the ground in their own colours (`SwampLayer.SHINE`, `GLOW_AT`; `LightGrid.stand` lets them through their own stem). Not tried on a phone; full suite not run on it; the swamp has far more triangles than the budget. |
| 7 Rooms | The pass after version 5 is **half done**, off. Full walls round the bedroom, no low ones, armchair swapped, 27 new pieces for things that had no model | `b5937f2d` | No, and not ready to be judged |
| 8 Coaching inn | Version 6 **only measured**, nothing built | `34956901` | Version 5 only |
| 9 Mountains | Version 6 approved, one section. Spreading and solid rocks **not begun**; the way is written down | `7e6a024b` | Yes, approved |
| 10 Turned roofs | Stay. Nothing to do | `f6d2c2c5` | Yes |
| 11 Villages | Allowed, **not begun**; plan in `coordinator_thread.md` 6 | - | - |
| 12 Living in the new city | **Half done:** every bed, seat, shop and stair can be walked to in world 7. The hero has not lived there for hours | `9cebf892` | - |
| 13 Busy streets | Speed test written: two buttons under Menu, Settings. The buttons themselves were never tried, nor a phone | `9cebf892`, `b32aa7ea`, `8e94ee79` | No |
| 14 Villa | Version 6 **half done** (script, not baked): most plain furniture swapped for the owner's models. The raised terrace is done, with a test | `a6a440b8`, `54a1d840` | Version 5 only |
| 15 Wall, gate, tower | Version 3 exists. Open gaps, clear way and the weight of the quarter: **not begun** | **Not on GitHub**, see below | **All three approved in looks** |

**What the next helper must know, point by point**
- **1:** still to mend: the prickly pear's pads break up from the side, the agave needs more lower leaves. Then put them into the game, take out the old ones, show each beside its sheet.
- **2:** bake (about 14 minutes), then walk an NPC to every seat in the running game. That is what was asked, and it has not been done for any building.
- **3, 4 and 15:** the pieces are one patch on `bad053e9` with a README, in `adobe_castle_wall_gate.zip`, which came with the prompt (not in the repository). The helper had merged them with the newest `world3d` and switched them off in its own clone, and one test complained after the merge. First job: apply the patch, mend that test, push it switched off. Older parked folders are superseded. There is no `adobe_and_castle.md`; this is its place.
  - Next for adobe: swap the roof decorations for the good models. Next for the castle house: remove the turret, stone roof.
  - **Why the castle blocked half the gate:** the helper found that only its test picture put the castle that close. Real gates have at least 4 free cells.
  - Castle gates in seeds 1 and 3 stay an open gap; that is decided in `settlement_layout.gd`. The arch fades unevenly over the hero.
  - Weight of the castle quarter without the walls: 183,820 by day, 194,640 by night, and the walls add 8,200. Best saving found: the fade draws shadows again whenever something fades, about 21,000 at the inside corner.
- **5 and 6:** both have used the one new version that the notes opened. No version 7 before the owner has looked. Weak: grass near a light turns yellow-green; flower bushes outside the yards still repeat; the lamppost for the door in seed 7 was not tried with the inn standing. (Later on 27 December, lights version 7: the grass is mended. With the inn standing, cities of seeds 7-11 have room for every strong door light; the door at 120,94 only gets a weak one, a stronger light is near.)
- **7:** the smithy of world 7 fell into the emergency layout, the small home has no bedroom corner, some floors are bare, the bookshelf is nearly black, one store has 44,338 triangles (limit 40,000).
- **8:** the wagon's shafts are 0.56 apart and too low, the largest horse is 0.61 wide. The arch is wide enough (3.44), its crown of 2.72 is too low: about 3.2 is needed.
- **9:** use the placing code of version 5 with the pieces of version 6, feet only on rock cells.
- **14:** one bench nobody can reach, 22,502 triangles from outside (limit 22,000), 9 parts (limit 8).

**The owner's question, "why did you recreate low poly crates etc."** On the adobe roof its maker used the thin copies meant for the phone: a crate of 38 triangles where the good one has 272. In the rooms and the villa, plain crates, barrels, sacks, benches, chests and hearths had been made by script for the building kit. The better models were in the project, but 47 of them were not reachable for a kit house, and nobody had a list to look them up in. Both are mended: `decor_catalogue/` shows 325 models with a table "do not use, use instead", and the 47 can be used in every house since `c238ba49`.

**"Half walls" (point 7)** was read as the waist-high partitions *inside* the rooms. The outer walls toward the viewer stay cut low, as in the owner's pictures. The owner has not confirmed this.

**The board** (`BOARD.md`) says less than the truth in places, because it refuses notes on tasks that wait for others. `coordinator_thread.md` section 9 has the true state of every task.


## 4. The owner's decisions since the last handover

Not repeated here: the decisions up to 26 December in `../HANDOVER.md` section 3 and in `../../GUIDE.md` section 1.

**Ways of working**
- **Hard rule:** "no work past v5 without getting my feedback or approval." Feedback opens the next version, not five more, unless the piece starts from scratch.
- "Double check if something has been started before assigning it. Assume the handover isn't complete." Search every branch, the parked folders and the board first.
- At most six helpers: "Limit it to 6."
- Models: "opus 5.6 high for all 3d modelling work and you decide which model and effort level to use for other helpers".
- One helper sets up, the others start from a guide (`../../SHARED_MACHINE.md`).
- Caves, mines and crypts belong to another agent (`agent/underground`). Don't merge or change that branch.

**Look and world**
- Mountains: "I want more jagged mountains, not plateaus with grass."
- Fade: "I want the fade to look the same regardless of how many trees or assets are in the way." Version 5: "Fade approved as shown."
- Hedges: "Make solid, 1 more pass", then "Hedges approved".
- "Wall plants approved as is."
- Castle: "Are the Castle walls and castles different stones? I want them made from the same stones."
- Sandstone houses into the game, leftover gables fixed on the other styles: "Yes, do both".
- New shapes on timber houses and both roof faults everywhere: "yes go ahead".
- Desert cities: "Yes, sand, desert plants, adobe, sandstone and then fieldstone/castles/castle walls that are the same as normal ones but hued the same as sandstone", and "keep clay tile roofs and swap thatch for flat". A sample street first; nothing in the game's desert cities before the yes.
- "Yes fix floating houses (and city walls, decorations, plants etc)."
- "Leave the townfolk, walking and speed work. Move on". "Groves are done."
- The street corner (S2-37) is judged with the test street: "Do street corners with #5" (the test street).

## 5. The plan for the rest

This is the order the outgoing coordinator meant to follow. The owner has seen the parts, not this order as a whole.

### Step A: finish the round the owner opened this morning
Up to six helpers side by side, each with the files the last one held.
1. **First show the owner lights version 6 and yards version 6** (`pictures/lights_v5_v6_1080x1920.jpg`, `pictures/yards_v6_1080x1920.jpg`). Both are finished and wait only for a look. The decor list that points 3, 7, 8 and 14 draw on is made.
2. **Rooms** (7), **villa** (14), **adobe roof** (3): swap the plain things for the good ones.
3. **Desert plants** (1) from the new sheets; **garden tavern** (2).
4. **Castle house** (4), then **gate and gap** (15) together with whoever holds the town layout, then the castle quarter's weight.
5. **Light plan** (6) and **yards** (5): nothing to build before the owner has looked.
6. **Coaching inn** with horse and wagon (8). **Mountains** (9): solid rocks, then spread.
7. Show everything in **one numbered list** with a picture, version, honest score and biggest weakness for each. The owner answers by number.

### Step B: put in what is approved
Adobe and castle houses, castle walls and gate, tavern, inn, villa, rooms, desert street, each only after its yes. After a yes in a town of today, its `"since"` or `"waits"` mark comes off as its helper file says.

### Step C: close stage 2
1. A test on the owner's Pixel 8 of the busiest streets (13; the test is in the game's menu, steps in `coordinator_thread.md` 5), with the fade (about 10 to 25 more draws and 30 MB) and the new house shapes in it. Decide only then between simpler people, thinner flower beds or a higher limit.
2. Plants, doors (S2-17, S2-35) and what is left on the board.
3. The test street with the street corner in it (S2-18 to S2-23), on the phone, then the owner's yes.

### Step D: go on with stage 3
1. S3-05, living in the new buildings (12), half done. The rest of the stage leans on it.
2. S3-13, villages, farmland and lanes (11), behind the switch.
3. S3-08 town inspector, S3-12 lamps with a daily life.
4. S3-09 what is left of walls, gates and towers.
5. S3-10 the square: needs the owner's yes on a sample.
6. Buildings: the other two taverns, second inn, two more villas, castle, three guilds, temple and chapel as finished sets; homes, shops and trades from the kit. S3-16 (homes) waits for the yes to the rooms.
7. S3-07 old saves move in. Not before S3-05 and S3-06 are settled. Test with copies only.
8. S3-31 to S3-34, then **S3-35: the new world becomes the game.** That is the owner's big yes.

### Step E: stages 4 and 5
Each needs its own yes to start. Mountains and desert cities continue as the owner brought them forward. Desert cities in full (S5-30 to S5-36) follow the yes to the sample street.

## 6. Questions that are open

1. May the desert look go into all desert cities, once the new plants are in?
2. What does the owner mean by "half walls" (point 7)? Show your reading.
3. Is the castle wall itself fine (point 15 names only gate and tower)?
4. Which way to lighten the busy streets, after the phone test (point 13).
5. S2-35, the doors: the board wants a yes in words before S2-17 can close.
6. S2-32, the library faces, still stands as waiting for the owner on the board.
7. A fix for the hero's sliding feet was made on the owner's PC on or before 26 December. On 26 December it was on no branch on GitHub. Ask.
8. `main` was three commits ahead of `world3d` on 26 December (weapon tiers, mushroom trees and plants, palms). Check, and ask before merging.
9. Lights version 6 and yards version 6: are they right?
10. May a test build for the phone be made in the cloud and handed out as a public GitHub release, or does the owner build it on the PC?
11. Coaching inn: is it enough that the wagon drives straight into the yard? There is no room to turn it round.
12. Garden tavern: should the terrace have a gate of its own to the street?
13. Mountains in the desert: the same rocks in sandstone colours? And should mine and cave mouths become grey? Their rock belongs to another agent.
14. The owner may bring rock models from Colab later. Four input pictures and steps were made for that on 27 December; with the mountains approved, nothing waits on them.

## 7. Known weak spots

- **No new piece of 26 or 27 December has been tried on a phone.**
- **The whole test suite has not been run since `a7e76b9`** (454 passed). A run on 26 December was stopped on the owner's word at 159 of 462, none failed. Since then each helper ran the tests for its own area. Run the whole suite before anything is switched on for good.
- **Weight at Medium** (limit 180,000 triangles, 120 draws), last measured in the night to 27 December: timber street seed 7, 57,-24: 176,420 by day and 176,590 by night, 188,654 with a guard in view; 24,30: 194,704; 50,4: 194,102; 50,-28: 190,311; these take 125 to 145 draws. The new city of layout 9 with yards version 6: up to 256,010 triangles and 159 draws at night at 1,61. Castle quarter 183,820 by day and 194,640 by night, and the new walls add about 8,200. Garden streets with yards version 5 up to 215,000.
- `check_house.py bowyer` fails its night-room check in worlds 1, 3, 4 and 7. The floor pattern is just over its limit; the floors are approved, so they were left alone.
- One of 111 houses keeps its leftover gable (a timber manor of three parts in world 12).
- 28 things in the towns checked still float, down from about 1,480.
- Counting right after a far jump gives up to 80 draws too many. Wait for the street to settle.

## 8. Rules that are easy to break

- Push only to `world3d`. Never to `main`, never by force, no pull requests.
- The repository is public: no names, mail addresses or personal paths, in files, pictures or commits.
- One sample of anything new, looked at close up beside the good models, then shown as a 1080 x 1920 picture with an honest score. Nothing spreads before the yes.
- Number every version and stop at 5 until the owner has looked.
- Existing models first. Recolour and resize before you make anything.
- `settlement_layout.gd` and `settlements.json` have one holder at a time. Rebuild `numbers.res` after every pull that touches the kit; run `tools/world3d/kit_unseen.py` when models or numbers change.
- Worlds of layout version 8 and older must come out exactly as before.
- Everything new must look right smooth and blocky (`--voxel=0.0625`).
- Change the board only through `board.py` or `w3`.
- No films. Say plainly what wasn't tested.
