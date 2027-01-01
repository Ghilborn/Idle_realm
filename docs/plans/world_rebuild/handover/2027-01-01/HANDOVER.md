# 3D world rebuild: hand-over of 1 January 2027

The first thing a new coordinator reads. It replaces the hand-over of 30 December. The state is that of `world3d` at 0841327d, checked against the owner's recorded answers and the notes of every helper; the towns were counted in the game at 55000c1d, a few hours earlier. **Done** means: on GitHub and approved by the owner. Times are UTC-7. The owner's newest words: `OWNER_ANSWERS.md` beside this page. Pictures of what was approved since 30 December: `approved/`.

## 1. Where it stands

| Stage | Done | What it still needs |
|---|---|---|
| 1 Tavern on the phone | 23 of 23 | |
| 2 One real street | 42 of 42 | |
| 3 Whole towns | 32 of 35 | Speed, random check, the owner's walk (S3-33 to S3-35), all at the end |
| 4 Meadow and forest | 4 of 13 | 8 have an approved part in: small rests, then S4-13 and S4-14 |
| 5 Everything else | 14 of 35 | Part 3 below |
| 6 Final light of the buildings | 107 of 108 | S6-108, the last look: **nobody has done it yet** |

222 of 256 tasks are done.

**What players see:** still the old view. The 3D view is a setting that is off (`view3d`); new towns come only with layout version 9 (`--view3d=1 --layout=9`; the game's own number is still 8). Both become the default with S3-35, after the owner's yes to the whole. So nothing of this rebuild reaches a player before that.

**Your first hour:** read part 2 and 3, look at `approved/`, run the game once as in part 6, then tell the owner what you would start with and ask.

## 2. Who did what, and who still works

All cloud helpers of the last coordinator have stopped. Their work is on `world3d`; nothing of theirs is left over but the tries in `parked/`.

| Who | What they made | State |
|---|---|---|
| Countryside | Plants, dense wood, nights, oases, docks, ponds, sea and beach, ruins, rivers, waterfalls, mouths of rivers | Done. Left: part 3 |
| Square, gates, villages | City gates, market square, villages, desert homes and trades, camps, hero's traces, beside the roads, watch mode | Done |
| Town speed | People and stalls far away, shadows, game logic, textures (c0547089) | Parts 1 to 4 done. Left: part 3, speed |
| Spells | The twelve spells (c8110db6, 2260a0fb) | Done |
| Plan and boards; hand-over | The board, the plan, this folder | Done |
| All of them, as `bake-1` to `bake-5` | The final light of the buildings, with the building agent | All 107 are done |
| Underground agent (`agent/underground`) | Caves, mines, crypts, graveyards, entrances | In since 28 December as one commit, ea89dcb5. Git shows 56 commits as missing; they are not. Don't merge the branch |
| Effects and weather agent (`agent/effects-weather`) | Weather, fire, smoke | Fully in |
| **Building agent on the owner's PC** (claims as `buildings`) | Every building and its rooms | **Still working, for the owner alone.** It bakes no more. It now makes a new desert dungeon |

**The building agent.** The owner: "You can also stop reading out to the building agent. I am managing them", and on the desert dungeon: "Another agent is working on this, leave it out." Don't contact it, don't touch its claims, its dungeon or its worktree. What lies only on the owner's PC can be pushed only by that agent: if the owner misses something there, say so to the owner.

**Branches left alone:** `claude/project-thread-2e40ch` (eight commits with crop models of 20 December) and the crops in the game: the owner makes them again, "Leave this." `claude/project-thread-xtayhf` (shop signs of 19 December): older than what is in. All other branches are merged; `main` is in up to 06b99bcf. Before the end, look again whether `main` has moved.

## 3. All open items

### First
| What | Task | Note |
|---|---|---|
| **The last look at the baked buildings:** full tests, a walk through a town | S6-108 | **Nobody has done it.** It was meant for the building agent, who bakes no more and works for the owner alone; so it is your first job, unless the owner says that agent does it. Part 4 and 5 |
| **Desert towns in clay and sandstone:** ask, then one home and one shop | S5-36 | The owner wants the desert look back, on the baked houses. Show these first, in the game: part 5, number 1 |

### Yours, free to start
One sample as a picture, the owner's yes, then the rest. The order is the owner's.

| What | Task | Note |
|---|---|---|
| Covered market of the desert | S5-32 | "Just include covered markets for next agent." Only the market: not the villa, tavern, temple, or desert outsides for guilds and castles. `desert_market` in `SETS.md` |
| Hill beside the rock of a waterfall | S4-07 | Three tries, none good: `parked/README.md` |
| Ore rocks above ground that glint and shrink; light patches under crowns by day | S4-05, S4-11 | |
| Felled trees leave a stump and tip over; young, old and autumn trees | S4-02 | |
| Bridges, carts and traders on the roads | S4-06 | Wide rivers are crossed at shallows only (the owner's word), so a bridge needs a new yes |
| By day in the country: sun shafts, butterflies, birds, deer | S4-10 | |
| Swamp: every `bog_` name of the generator has a piece; then the swamp as a signature place | S5-02, S5-03 | |
| Desert: moving sand, dust devils, sandstorm, heat shimmer | S5-04 | |
| The hollow that a mined rock leaves in a mountain | S5-07 | No snow caps |
| The hero's boat in 3D with wake, oars and lantern; line and float | S5-09 | |
| Hero: leaves kicked up, finds that shine, light at a new level, ghost look | S5-23 | |
| The small wagon in the yards (`st_wagon_empty`, `yards.json`) is still the old size; the owner's is 1.45 times bigger | S3-11 | When it is in, `"least": 1.45` in `market.json` can go and `st_market_wagon*` is baked again |

### Waits for the owner to bring it up
| What | Task |
|---|---|
| The hero's homes are approved and baked, but stay shut (`waits`): "For the heros buildings, don't bother with variations and only do a light bake. I want to revisit this system later." With them wait the hero's land, furniture to buy and the poses | S5-18 to S5-21, S5-24 |
| Crops | S5-17 |
| Corrupted oasis and Sunken Maw: set aside; the new desert dungeon is the building agent's | S5-14 |
| Heal stays as it is, whatever the Magery: "Leave it for now." | S5-22 |
| Desert villa, desert tavern, desert temple, desert outsides: set aside | S5-31, S5-33 |

### At the very end, in this order
1. **Speed** (S3-33, S5-26, S4-01). Goal at Medium: 180,000 triangles and 120 draws in a view.
   - House shadows, simpler: the owner said yes, **pictures before and after first**. `KitHouse._shade` (37,000 triangles on one square) and, for opened buildings, `SetNode`: an opened hospital throws 73,000 triangles of shadow; a coarse copy, as when it is closed, would do.
   - Graveyards, 463,000 to 778,000 triangles, measured in `parked/README.md`. Forts up to 335,000. Mountain beside a mine 263,000. Opened castles 94,000 inside.
   - Trees have one version only: far versions (S4-01). Crops. Squares still need 118 to 133 draws.
   - Tools: `tools/world3d/weigh.sh --parts=1 --nodes=1 --script=1`; numbers in `measurements.md`.
2. **Random checks:** 120 street corners (S3-34), the country again now that the great rivers are in (S4-13), the swamp (S5-03), 400 of the whole world (S5-28).
3. **Full tests** with the newest `main` merged in.
4. **The owner's phone test.** The last one was 28 December: Pixel 8, Medium, 17 to 21 frames a second, the goal is 30. **Nothing made since then has been on a phone**, neither the baked buildings nor the rivers nor the spells. Play once through renting and selling at the hero's market stall too.
5. **The owner's walk and final yes:** towns (S3-35), country (S4-14). Then the 3D world becomes the game and goes into `main`. That push to `main` needs the owner's own word.
6. **The old art leaves** (S5-27, the list is shown first), **release** (S5-29).

## 4. How the baked buildings work in the game

**What one is.** A finished building ("set") is a house with its rooms, furniture, lamps and light in one. `SetCatalogue` (`scripts/world3d/set_catalogue.gd`) offers a town every set that fits the type, the size of the lot and the side of its door; only if none fits, the kit builds one (`KitHouse`). `SetNode` shows it, opens it when the hero comes near, and runs its lamps by the hour.

| File | What for |
|---|---|
| `assets/world3d/sets/<id>/<id>_front.glb`, `_a.png`, `_b.png`, `_m.png`, `.json`, and the `.import` beside each | Model, lamp light, daylight, both for the mirrored house, numbers. The first shape of each type also has `_back` |
| `data/world3d/sets/<id>.json` | Rooms, doors, furniture to use, lamps, `waits`, `skins`, `since` |
| `tools/world3d/sets/<id>.py` | The script that makes it |
| `docs/plans/world_rebuild/buildings/<id>.jpg` | The picture the owner approved |

**Open or shut.** `"waits": true` keeps towns from using it. `bake.py finish` switches it off when the light is in. Only the six `home_*` stay shut, on purpose. To see a shut one: `--samples=1`. `"since": 9` keeps sets out of towns of older saves.

**Sides.** First shape of a type: doors to all four sides (`_back`). All further shapes: door to the south or east only ("Yes, front version only for the new shapes."), so a lot with its door to the north or west has fewer shapes to choose from.

**Walls for other towns (`skins`).** Almost every set wears only `plaster`, which means: as it was baked. Three taverns also wear clay (`adobe`) in the desert, with a floor made by `tools/world3d/join_floors.gd`, to be run again after a new bake of `tavern_corner`, `tavern_gable` or `tavern_hearth`. Castles have `sandstone` in their data, but the game does not put it on yet (`WORN` in `set_library.gd` holds `adobe` only). How every other house gets desert walls: part 5, number 1.

**Colours of furniture.** A building's furniture shares large picture sheets (`TWINS` in `scripts/world3d/set_library.gd`). Crates, sacks, chests and benches came out in wrong colours until 31 December; mended for all in 197ab1a2 without a new bake.

**Bake one again** when its script changed: `BAKING.md`, `bake.py batch --as NAME --task S6-...`, then `finish`. 10 to 45 minutes of machine time. **Lamps only** (`build_set.py --lamps`): for changes of lamps and dark spots, if the shape stayed the same. Change a shape only after the owner's word. Batches of three houses with two sides at most: background commands in the cloud end after two hours.

**What the helpers found while baking.**
- "Lamps only" mostly fails on a cloud machine for a house that was baked on the PC ("base lies elsewhere": Blender packs the light picture differently there). `bake.py` then bakes the whole house by itself, 30 to 45 minutes for two sides in place of about half. A house baked twice in the cloud packs the same.
- The 34 two-storey houses were baked again and their walls by the stairs are lit. Not all were looked at from every side: the sheet of `bake.py` shows the front only. For most houses the back was looked at at night too. For these, which have a back, the board doesn't say so: `smithy_hatch`, `store_wares`, `lane_house`, `quill_house`, `star_library`, `barrack_yard`, `home_stone_house`, `villa_terrace`, `farmhouse_yard`. Look at them in S6-108 (test scene, `--side=N`).

**Accepted, don't mend:** one board under the top step stays black at night, seen from the back ("That's fine, leave it"); light pictures filled to 28 to 34 %; one bright dot at a cut edge.

**Size.** The folder of sets is 1,326 MB in the repository. The estimate for the finished game is about 1.25 GB, inside the 1.1 to 1.3 GB the owner agreed to on 23 December; asked about 1.8 GB, the owner chose front sides only for the new shapes.

**What towns still need from them** (S6-108 and the end):
1. The last look: `check_set.py --all --no-critic --quiet`, the whole suite, a walk through towns of world 7 and 9 by day and night. Until now each building was looked at alone, never a whole town of them.
2. The brothel's upstairs door, the desert towns and the repeats: part 5.
3. The old station pictures (layers 11 to 20 of `models_in`) can go, once no set uses them.
4. Shadows and the phone: part 3, at the end.

## 5. Known faults

1. **Desert towns are built of green-country houses: your first job after the last look (S5-36).** Counted on 31 December in the game's own town generator (world 7, layout 9, the desert city at -157,-646): since the shapes got their light, 54 of 61 buildings are finished sets, and 52 of them stand there in timber and plaster. On 30 December 45 wore the approved desert look (S5-30, S5-34); now 6 do. Castles stand there grey too: their data names `sandstone`, but the game puts on `adobe` only. No test sees it.
   - **The owner, 31 December:** "Yes bring them back, the building agent should have noted how to swap the building walls and floor for sandstone and adobe using the existing baked versions." and "It should be good the desert tavern was made".
   - **Our reading:** the baked houses stay, with their new rooms and their light, and wear clay or sandstone in the desert, as the three taverns do. No new bake.
   - **Tried on 1 January, it works:** on two town houses, a shop, a farmhouse, a smithy and the barracks, looked at in the test scene only. How to do it, the patch and what is not right yet: `parked/README.md`, first part.
   - **Open question, ask the owner before you start.** The trial picture was shown on 1 January (the owner has it; it is not on GitHub before a yes), no answer yet: should all desert homes and shops look like the trial, or have flat roofs and domes?
     1. **Like the trial:** the baked houses in clay or sandstone with clay tile roofs. They keep the new rooms, but stay gabled houses, and the old beams show as ridges under the clay. Our suggestion, with the ridges smoothed out if that can be done.
     2. **Flat roofs and domes:** the homes and shops approved on 30 December (`approved/desert_homes.jpg`, `approved/desert_trades.jpg`), with the kit's older rooms: `parked/desert_keeps_its_houses.patch`.
   - **Order, if it is the first:** one home and one shop, clay and sandstone, outside and inside, in a desert town of the running game, as pictures to the owner. Only after that yes all others.
2. **Brothels:** in `dance_hall`, `dance_long` and `dance_tee` one bedroom upstairs has no way in by the floor plan. The game says: door [7,2]-[8,2] (`dance_tee`: [11,2]-[12,2]) "is not between two rooms". In the script the door's place (2) lies outside its piece of wall (0 to 2). Look whether the wall is drawn closed; if so, the house needs a new bake. All other buildings read without a fault.
3. **Repeats.** The home city of world 7 has 19 town houses of three shapes (`lane_house` 9, `lane_tall` 8, `lane_corner` 2), and nearly every shack is `board_shack`, because further shapes have doors to the south and east only. The approved wall styles of the kit (fieldstone, logs and so on) are seen only at a city's edge. The four farmhouses and four barns there are still the kit's, not the approved sets; villages do take the sets.
4. **Tests that fail without your doing:** the last full run was on 31 December with the great rivers: 623 of 626 passed. The three that failed fail without the rivers too: "homes show who lives in them", "the kit tavern opens like a set" (its hanging sign: 9 meshes, limit 8) and "nothing leans on a wall". After that the last 13 buildings got their light (each passed the gate and the building tests) and this hand-over came in. **The whole suite has not run with all 107 buildings in:** that is part of S6-108.
5. Small things: a tiny black spot in the canvas of the owner's tent (`st_tent`); coloured dots of one pixel in an oak's crown at night; a bog hut's lit window stays when its roof turns see-through (cell 464,24); one lamp in world 7 at (169,154) stands wrong.
6. **Never tried:** old saves with a bandit camp get the new camp when they load; renting the hero's market stall and selling for a week.

## 6. Good to know

- **Start the game's new world:** `godot --path . -- --view3d=1 --layout=9 --seed=7`. Switch one thing off to compare: `--brooks=0 --mouths=0 --ponds=0 --shore3d=0 --surf3d=0 --oasis3d=0 --docks3d=0 --wood3d=0 --wildnight=0 --herofx=0 --camps=0 --desertshapes=0 --desertcity=0 --mountains3d=0 --walls3d=0 --wake=0`. `--watch=5` starts watch mode after 5 seconds.
- **Places to look at** (world 7, `--cell=`): waterfall -289,113; tall fall -745,174; mountain start -573,214; oasis -273,-241; docks 78,-57; dense wood -346,214; desert city -157,-646; graveyard -391,69.
- **The board** is changed only with `board.py` (`W3_SHARED=1` puts each change on GitHub). `[+]` means: a part is approved and in, the last column says what is left.
- **Set-aside tasks stand in the way of the finish on paper:** S5-27 (the old art leaves) needs S5-14, S5-21 and S5-24, which the owner set aside or keeps for later. When the time comes, ask the owner and use `claim --early "the owner's words"`.
- **Showing pieces.** The owner answered best on a page with one picture for each piece, a choice approved or no, and a text box; moving things as a short looping animation at game speed beside the picture. One page for each subject.
- **Clone** with `--filter=blob:none` and without `--depth`: fetches into a shallow clone hang. The repository's set-up for cloud machines: `HELPER.md`. The owner allowed Godot, Blender and a graphics driver there ("Yes, for all helpers").
- **Waiting.** Start long work in the background, one silent wait of 15 minutes (30 for a batch), then look once. Two pictures rendered side by side take ten times as long as one after the other.
- **Not on GitHub, and not needed:** the last coordinator's review pages, older and refused versions of pictures, and the animations. Every approved version is in `approved/` or `buildings/`.
