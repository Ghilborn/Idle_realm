# How to make a building the owner says yes to

For whoever takes over the buildings. It holds everything needed to make a new building, outside and inside, at the quality of the approved taverns and castles. Read it once from top to bottom (15 minutes), look at the five pictures in `buildings/`, then start with part 3.

Newer than `GUIDE.md` section 7 and `SETS.md`: where they differ, this page holds. File formats and shaders stay in `GUIDE.md`.

## 1. The bar

| Approved | Script (`tools/world3d/sets/`) | Picture |
|---|---|---|
| Tavern with a great gable, T-shaped | `tavern_gable.py` | `buildings/tavern_gable.jpg` |
| Small L-shaped tavern | `tavern_corner.py` | `buildings/tavern_corner.jpg` |
| Garden tavern (with its longer terrace, 29 December), hearth tavern | `tavern_garden.py`, `tavern_hearth.py` | in the game |
| Castle, stepped | `castle_stepped.py` | `buildings/castle_stepped.jpg` |
| Castle, two corner towers | `castle_towers.py` | `buildings/castle_towers.jpg` |
| Castle, small, round a court | `castle_court.py` | `buildings/castle_court.jpg` |
| Farmhouse | `farmhouse_yard.py` | `buildings/farmhouse_yard.jpg` |
| Barn | `barn_porch.py` | `buildings/barn_porch.jpg` |
| Stables | `stables_yard.py` | `buildings/stables_yard.jpg` |

**Put your picture beside these before you show it.** If yours looks emptier, flatter, darker or more alike all over, it is not ready.

What makes these work, and what the refused ones lacked:

1. **Compact and full.** 30 to 45% of the floor cells hold something. Refused: "too much open space", "a bit too big", "bland and boring".
2. **Rooms with a purpose**, each with its own floor, wall and light. Refused: "lack of subrooms", "illogical decorations and layout".
3. **Furniture against the walls**, a clear way through the middle. Refused: "too much in middle of room and not against walls".
4. **Few repeats.** Refused, for ten buildings: "too many repeating assets".
5. **A shape with steps, wings or towers**, roofs at different heights. Refused: "one large rectangle".
6. **Real materials with depth**: stones, planks and beams that stand out of the wall, never a flat painted wall.
7. **Warm light from things you can see** (fires, candles, lanterns), darker corners, one brightest spot.

Never show a plain sketch of a new shape. The owner judges only the finished look.

## 2. The owner's rules

**How to work with the owner**
- One building at a time. One picture 1080 x 1920: street, ground floor, upstairs (`show_set.py --send`). Then wait for the yes. "Show me more varieties" is a yes to more shapes of the same building.
- With the picture: an honest score out of 10, its biggest weakness, and what is not tested. Short, plain words. No films, no PDF.
- Nothing goes into towns and nothing is pushed before the yes. Never more than five versions without an answer.
- Nothing refused is used again. Write every answer word for word into the newest `handover/<date>/OWNER_ANSWERS.md`.
- Only what was asked. "Show me upstairs" is not "make another building".

**Rooms**
- Bedrooms are rooms of their own. Shops and trades have one for their keeper.
- Counters stand against walls or close a corner, never open at both ends in the middle of a floor; one continuous piece, with a swinging gate.
- Every seat, bed and station can be reached. Chests, targets and shelves face the room, never the wall.
- Every bedroom and side room is shut (30 December): its walls run on until they meet the next wall, without a gap, and are as high as the outer walls. Never low ones, upstairs too.
- Nothing stands in a doorway, before a door or on a stair. Nothing sticks in a wall. What leans has a wall behind it.
- Where the outer wall is cut away, its end and the ends of the inner walls are finished: a post (timber) or dressed stones. `House.inside()` does it; `again.wall_end()` for walls drawn by hand.
- No cats and no dogs, in any building.
- No iron fences inside. Cell bars only in the jail.
- Beds are big (`bed_m`, two cells long). Weapons and armour are the hero's own models, of tier 2; now and then one of tier 3, never tier 1 (30 December): the pieces `home_t2_...`.
- Workstations face south-east or south-west on a back wall, one of each per building; every smithy has its own smelter.
- **Which building has which station** (30 December). Smithy **and warriors' guild**: forge, bellows, anvil, smelter, quenching trough, grindstone, ore or coal bin. Every tavern, castle, manor and the terrace villa: a bread oven and a hand mill (`craft.station_oven`, `station_quern`). Manors: a pot over a fire too. Taverns: one keg is the ageing barrel. Tailor: loom, spinning wheel, tanning rack, cutting table. Bowyer: fletcher's table (there is no fletcher building). Carpenter: `workbench`. Farmhouse: loom, spinning wheel, pot.
- **Every smithy and warriors' guild always has forge, anvil and smelter** (30 December). Two stations: the hero smiths at the anvil (forge and anvil are the must-haves), and smelts at the smelter. Bellows, trough, grindstone and bins are trimmings.
- **Every loom and every spinning wheel has a chair before it** (30 December): `craft.seat(S, cell, way)`, a real `chair` in the cell next to the station, looking at it. A stool does not count: the game seats nobody on it. In the game the hero sits down on the ground floor only.
- **No building has the same crafting station twice** (30 December: "Make sure that no building has more than one of any of the crafting stations"): on all floors together, and no second workbench, scribe's or alchemist's table as mere decoration either. Use `home_desk`, `home_produce_table` or `home_map_table`.
- A piece that stands there already becomes a station with `craft.mark(S, <craft>, <tag>)`.
- Where there is an upstairs, show it. It holds bedrooms and private rooms, reached by the turning corner stair.
- The stair climbs along the west wall **towards the ridge** (30 December: "2nd floor stairs would show through roof"). `House.stair()` does it and writes the headroom (`head`); `set_fit.py` refuses less than 1.85.
- **The rooms upstairs lie under the roof, as in the approved taverns** (30 December: "I don't like those updated ones where there is a 3rd floor from the outside. I liked the tavern style where the walls were sloped on the 2nd floor to accomodate the roof"). From outside the house has one storey, a normal roof, gable windows and dormers; never a second row of straight walls. Inside, the walls upstairs come down with the slope and the slates over the eaves stay in the picture; every bedroom is still really closed. `House` does it by itself (`KNEE`: the outer walls go .35 above the upper floor). `setkit/eaves.py` then steps tall furniture away from the eaves, and takes out a lamp or picture with no wall left behind it. `set_fit.py` (ROOF) refuses a wall, a cupboard or anything else that reaches through the roof, and a door upstairs lower than 1.93: put doors near the ridge.
- An inner wall that meets an outer corner runs on in one line with it (`flush=True`; 30 December: "Interior walls don't line up with exterior").
- Clothes and armour on show are the hero's own outfit pieces, lying flat (30 December): `home_wear_gown_table`, `home_wear_coat_table`, `home_t2_armour_flat`.
- Water on a floor is `M.glass` lying flat: the game draws it wet. No rim round it ("Puddles look like carpet").
- A ring or a vault is shut: its gate stands closed in its doorway.

**Outside**
- No moss, no green on roofs. One dominant ridge; no second ridge beside it.
- Both sides of a roof are even: the eaves hang over equally far.
- The wagon fits the game's horse: `wagon_full` at scale 1.45. It is not a decoration for every yard: one at the trader's, one at the barn.
- Smithies are of fieldstone, gables too.
- Castles: all stone, roofs too, the same stone as the city walls, no round turrets, only chimneys on the roof. The throne, its carpet and the door in one line in the middle.
- Every roof edge has its finish all the way round, the far ones too ("Missing top part wall on back").
- Taverns can have log walls one day; no rule is set yet. Don't build it unasked.

**Which buildings**
- **Every approved type gets two more shapes, and its older drawn shapes leave the towns** (30 December: "Yes take out old and build 2 variations with different shapes. Do this for each building file once approved."). The two are shown and need their own yes. Old shapes: add the type to `RETIRED` in `plans/draw.py` and run `draw.py <type>_drawn <type>_wing_drawn`.
- The hero's homes get no more shapes, only their final light; the owner will come back to them (tower and keep: "3rd floor not accessible" stays for then).
- No inns (taverns are the inns, with 1 or 2 bedrooms), no jeweler, no village chapel. Jail and temple: one floor.
- Tests in towns and on the phone come together at the very end (29 December 2026).

## 3. The order of work

1. **Read the owner's words** about this building: part 11, then search `OWNER_ANSWERS.md` in every `handover/` folder. If the owner gave a picture, look at it first.
2. **Check that nobody has begun it**: `git branch -a`, `tools/world3d/sets/`, `board.py`.
3. **Think of the real thing.** Look up how such a house was laid out in the Middle Ages and in good role-playing games. Write one sentence: what is it for, who works and lives in it, what does a visitor see first?
4. **Draw the plan as text** (part 5): outline, rooms, doors, what stands where. It goes to the top of the script.
5. **Take the furniture from the catalogue** (part 4). List the pieces room by room before you write code.
6. **Write the script** from the nearest approved one (part 6).
7. **Look, fix, look** (part 8), three to six rounds.
8. **Check** (part 9): everything can be reached, the gate.
9. **Add what you made** to the catalogue.
10. **Commit, send the picture, wait.**
11. After the yes: **finish it** (part 10).

## 4. The catalogue

**`docs/plans/world_rebuild/assets/INTERIOR.md`** lists every piece there is for inside a building, with size, triangles, rooms and the call that places it. `sheet_1.jpg` to `sheet_6.jpg` show them all. Behind it: `interior.csv` (the list you edit) and `all.csv` (every model in the game).

```
python tools/world3d/asset_list.py --find "chair"      a thing, a room ("bedroom") or a trade
```

Order of choice:
1. A piece of the catalogue as it is.
2. The same piece, recoloured (`tint`) and resized (`scale` 0.7 to 1.25).
3. Something the kit's scripts draw (`setkit/furniture.py`, `clutter.py`, `outside.py`, `castle.py`; listed at the end of `INTERIOR.md`).
4. Only then a new model.

### Every new asset made for a building goes into the catalogue

No exceptions, also when it began as a few lines in one building's script: anything another building could use gets a model and a row. It is part of making the asset, not of tidying up later.

1. Draw it in a script in `tools/world3d/pieces/`. Smallest example: `castle_in.py` (four pieces, 30 lines). One collection `piece_<id>` each, standing on height 0 round the origin, its front to the south. It must wear the pictures of the library (`M.oak`, `M.cloth` ...) or the owner's models, and have real depth: no boards and boxes in one colour. Under 1,500 triangles, small things under 400.
2. Put the function that draws it into the setkit, so scripts can draw it in any size.
3. Make the files:
   ```
   blender -b --python tools/world3d/pieces/<file>.py
   blender -b build/world3d/pieces/<file>.blend --python tools/world3d/bake_piece.py -- assets/world3d/pieces
   godot --headless --path . --import
   ```
4. A row in `assets/interior.csv`: `kind,id,name,rooms,status,instead,note` (status `use`).
5. Write the list again and check it:
   ```
   <Blender's python> tools/world3d/asset_scan.py build/audit/scan.json
   python tools/world3d/asset_list.py --write build/audit/scan.json
   python tools/world3d/asset_list.py --check          must say ASSET LIST PASS
   ```
   The test "world3d: asset list" fails while a model is missing from it.
6. Say in your message to the owner which pieces are new, and look at each close up beside the owner's models first.

Something made by hand by the owner or another agent arrives the same way: file, row, list, check.

## 5. The plan

**Coordinates.** One cell is one tile. x runs east, z runs south, h is up. The street is south. A building is `W` x `D` cells; cell (x, z) covers x to x+1. The camera looks from the south-east and never turns. So the viewer sees **the south and east faces from outside, and the room sides of the north and west walls**.

- **Outer cells are the wall.** The drawn face of the outer north and west wall lies at 0.30. Furniture against it stands in that row (its cell is row 0 or column 0). An inside wall takes one cell; its face lies about 0.72 into it, so furniture there stands 0.4 to 0.6 inside the room's first cell.
- **The plan as rows**, one letter per cell: `#` wall, `.` floor, a space for open ground outside the house. Doorways are `.` in a wall row.
- **Size.** Small house 9 x 8 to 12 x 10, tavern 12 x 12 to 18 x 12, castle 21 x 18 to 26 x 18. Limits per type: `data/settlements.json`. When in doubt, smaller.
- **Rooms** 4 to 7 cells wide, 4 or 5 deep. A wall 2.4 high hides about 3 units behind it: a room behind another needs its best things on its north wall and its middle, and at least 5 cells of depth if it matters. Put the most important room where nothing stands in front of it.
- **Outline**: L, T, U, steps, a wing, a tower that stands 0.3 proud. Let it fall from north-west to south-east or open a court to the street, so no wing hides another. Give the free corner paving, tubs, a bench, small trees.
- **Heights**: ground floor 3.2 in halls and taverns, 2.6 in houses. At least two roof heights.
- **Ways**: one free cell to every seat and in front of every station, two between door and focus.
- **Doors**: `S.room_door((wall cell), (cell inside))` for every doorway, and the same cell set to `.` in the rows.

What to decide per room: floor, wall dress, one large thing, two to four things along the walls, a rug, two or three things on the walls, small things on every table, one light you can see. Example, the council room: oak boards; oak panels under lime; map table with four armchairs; bookshelf, sideboard, globe, potted tree; rug in blue and gold; painting and two banners; goblets and wine; chandelier and two wall lamps.

## 6. The script

A building is one Python file `tools/world3d/sets/<id>.py`. Start from the nearest approved one:

| You need | Start from |
|---|---|
| A house or shop of plaster and timber with a pitched roof | `tavern_corner.py` |
| The same with a big gable and a wing | `tavern_gable.py` |
| A terrace, vines, an open side | `tavern_garden.py` |
| Stone, battlements, many rooms | `castle_towers.py` (the shortest) |
| Another shape of a finished building | `rooms_of()` and `moved()`, see below |

```python
from setkit import *
S = Set('my_house', W, D, 2, seed=29, storey=3.2, height=8.0, types=['bowyer'], plan=plan, res=1536)
S.info['since'], S.info['waits'] = 9, True          # no town takes it before the owner's yes
S.solid = [list(r) for r in rows];  S.set_door(10, 17, (10, 16))
S.room('kitchen', (1, 6, 5, 10));  S.room_door((6, 8), (7, 8))
with part('in_furniture'):                          # everything is made inside a part
    place('home_wardrobe', 3.9, 0, 12.1, 'S')       # model, x, h, z, the way its front looks (S E N W or degrees)
    S.piece('wardrobe', (3, 12), (1, 1), 'S')       # and its cells in the plan: never forget one of the two
S.focal = [x, h, z]                                 # the brightest spot, beside a fire
```

**Part names decide when a thing is seen** (`scripts/world3d/set_node.gd`):

| Name | Street | Ground floor open | Upstairs open |
|---|---|---|---|
| `base...`, `stub...` | yes | yes | yes |
| `front...` | yes | no | yes |
| `up_front...`, `roof_0...` | yes | no | no |
| `in_...` | no | yes | no |
| `up_in_...` | no | no | yes |

`stub` is the cut foot of the outer wall round the open rooms, 0.3 high. Walls in front of the open rooms belong to `front`, those that stay behind belong to `in_walls`.

**Tools of the kit** (`tools/world3d/setkit/`)
- `build.py`: `beam obox flat lathe tube rock stones stone_block planks flags plaster timber_wall window slope ridge door_leaf`. `flat` drops faces that look away from the camera; its corners run anticlockwise seen from the front.
- `models.py`: `place(...)` for all catalogue models. `models.LESS.update(home_desk=.5)` thins a model to that share of its triangles.
- `bring.py`: `bring('dr_curtain', x, h, z, turn, scale)` for pieces that wear the library's own surfaces. If `place` says "wears more than one picture", use this one.
- `furniture.py`, `clutter.py`, `outside.py`: booths, tables, benches, shelves; candles, rugs, jars, herbs, pictures, coats, hearth fire, lanterns; wall lamps, chimneys, steps, tubs, leaves.
- `castle.py`: `wall()` and `room_walls()` (whole inner walls in `stone`, `plaster` or `panel`), `doorway`, `arch`, `battlements`, `lancet`, `slit`, `buttress`, `gate_bay`, `shell()` (the whole outside from a list of runs), `flat_roof`, `canopy`, `banner`, `chandelier`, `dais`. The walls serve any building, not only castles.
- `farm.py`: `thatch` (a soft coat of straw, not rows; let two roofs run into each other), `thatch_ridge`, `verge`, `boards` (a gable of real boards), `churn`, `cradle`, `ham`, `mat`, `cabbage`; for barns and stables `board_wall`, `great_door`, `stall_side`, `hay_rack`, `hurdle`, `rail_fence`, `litter`, `plough`, `hay_fork`, `scythe`. Hay from the catalogue (`out_hay_bale`, `out_hay_stack`) comes out grey by `bring` unless it is given `wear=M.hay...`.

**More shapes of a finished building.** Keep every room in a function of its own (`kitchen(S)`, `up_bath(S)`). Then a new shape is short: load the rooms with `rooms_of('castle_stepped')`, put them where you want with `with k.moved(S, dx, dz): kitchen(S)`, write new rows, walls, floors and outside. `castle_towers.py` and `castle_court.py` were made that way. Change more than the outline: another order of rooms, one or two new rooms, another roofline.

## 7. How it gets its look

**Walls and floors**
- A different floor for each kind of room: boards for living rooms, warm flagstones for kitchens, dark ones for guards and stores, light and dark slabs for halls.
- Wall dress by room: hewn stone for halls and guards, lime over a stone foot for kitchens and bedrooms, oak panels under lime for studies and dining rooms. Tint the lime a little per room (blue for the child, warm for the master, green for the bath).
- Stones warm in lamplight (`castle.ASH`), a shade greyer outside. Dressed pale stone round doors, arches, corners and wall tops: these light edges draw the shape.
- Tone changes only within the hue of the material.

**Furniture**
- Beds, shelves, wardrobes, hearths on north and west walls. Tables and rugs in the middle, still leaving the way free.
- Turn chairs a few degrees, vary tint and scale by 5 to 10%. Never two of the same large thing side by side, except bookshelves, benches and beds in a guard room.
- Something on every table and shelf. A rug under the main group. Something at eye height on every wall longer than 3 cells: banner, tapestry, painting, tool rack, shelf, hooks.
- One thing that tells a story: coins on the treasury floor, a cat by the fire, armour half cleaned.

**Light** (power in the script; the drawn flame and its lamp belong together)

| | Power |
|---|---|
| Hearth (`clutter.hearth_fire`) | 420 to 620 |
| Chandelier | 90 to 150, in castles doubled |
| Wall lamp | 24 to 30, in castles x 1.7 |
| Candle on a table | 22 to 34 |
| Soft fill, one per room, at h 2.2, size 0.9, `note=False` | 110 to 210 |

A room without its fill looks black in the picture; with too much of it, it looks flat. One lamp of group A (a fire) stands within 2 units of `S.focal` and is the strongest noted lamp.

**Outside**
- Big parts first: a low front, a high middle, a tower. Then what stands out: gate bay, buttresses, ledge between the storeys. Then openings: small lit slits below, larger windows above. Then banners, torches, tubs, small trees, benches, a statue.
- One warm spot at the door: two torches or a lantern.
- A roof without a break looks empty: change its height or let a chimney, tower or gable cut it.

**Upstairs**
- Its own floor over the ground floor's rooms, whole walls about 2.4 high, the cut outer wall 0.3 high all round.
- Nothing in front may stand higher than the upper floor plus 0.4, or it hides the rooms.
- Stair in the north-west corner (`tavern_hearth.stair`, as `castle_stepped.stair_kit` borrows it), a rail round the hole (`stairhead`).

## 8. Looking at it

```
python tools/world3d/show_set.py <id>                          draft of all three views, about a minute
python tools/world3d/show_set.py <id> --views=open_day --keep  one view, without making it again
python tools/world3d/show_set.py <id> --send                   the picture for the owner: build/world3d/<id>/send.png
```
`--wide` is how many tiles fit across, `--at=x,h,z` the middle. At most two Blenders at once. Look at the time of the picture: a script with a mistake leaves the old one lying there.

Ask at every look, in this order:
1. Can I say in two seconds what each room is?
2. Is there an empty stretch of floor or wall wider than 3 cells?
3. Does the eye go to the focus first?
4. Is a room too dark to read, or is everything equally bright?
5. Do I see the same piece three times?
6. Does anything float, stick through a wall or face the wrong way?
7. Gaps: carpets under arches, wall tops at every corner and on the far sides, the floor's edge, light through a corner.
8. From the street: is the outline interesting, is there a break in every long wall and roof?
9. Beside the approved pictures: which one looks more expensive? Why?

Then check it against part 2 and part 11 once more.

## 9. Checks

```
python tools/world3d/build_set.py <id> --data --plan=front     writes data/world3d/sets/<id>.json
python tools/world3d/set_reach.py <id>                         REACH PASS: every seat, bed and room, both floors
python tools/world3d/set_fit.py <id>                           FIT PASS: rooms shut, doorways and stairs free, nothing in walls or in each other, brooms have a wall, nothing hangs in the air or above the walls, no pets
GODOT=<godot console> python tools/world3d/check_set.py <id> --no-bake --no-critic
```
`check_set.py` also names rooms and stations the type must have (`data/settlement/building_types.json`), things standing in each other and things in the front row.

**What the phone allows** (`check_set.py`, by size of the stored light)

| `res` | Ground floor and outside | Upstairs rooms | Of it from outside | Parts from outside |
|---|---|---|---|---|
| 1536 | 60,000 triangles | 20,000 | 22,000 | 8 |
| 2048 | 90,000 | 30,000 | 22,000 | 8 |
| castles (2048) | 90,000 | 36,000 | 28,000 | 10 |

A castle stands once in a city and fills the screen by itself, so it may have more outside and upstairs.

The heavy things: `blender -b --python tools/world3d/set_weight.py -- <id>`. A stone made by `stones` costs about 10 triangles. To save: `LESS` for models seen small (0.3 to 0.6 is not seen), larger stones and flags (`castle.LARGER` scales all castle stones), plaster or panels in place of stone, no hidden faces. A first picture may be over the limit; a finished building may not.

## 10. After the yes

1. Note the owner's words and take what they criticise first.
2. Bring it under the limits above. Compare the picture before and after: the look must not change.
3. **Back plan, only for the first building of a type** (the owner, 30 December: "Yes, front version only for the new shapes."): further shapes say `S.info['front_only'] = True` in the script; `build_set.py` then makes no back plan and towns use them with the door to the south or east only. The first building of a type always needs one: the same house with its door in the north wall (`plan == 'back'`; see `BACK` in `tavern_corner.py`). Castles have none: cities always turn their gate to the south.
4. **Final light**, about 13 minutes per plan (25 for a castle), in the background, one at a time:
   `python tools/world3d/build_set.py <id> --bake --clean --data`. `--clean` takes specks of firelight off the outside; leave it out when a fire burns outside.
5. The whole gate: `check_set.py <id>` without the two `--no-`.
6. In the real engine, day and night, all three views, both plans:
   `godot --path . --audio-driver Dummy --resolution 1000x860 res://scenes/world3d_lab.tscn -- --set=<id> --side=S --open=0 --hour=22 --shot=<absolute path>.png --seconds=1` (`--open=0|1|up`, `--side=S|N`; `--people=0` with `up`).
7. Set `waits` to False in the script and give `S.skins` (which wall materials it may wear), write the data again. Towns now pick among all finished sets of the type that fit, by dice. Add the row in `SETS.md` and the picture in `buildings/`.
   Then take the type's older drawn shapes out and build two more shapes (part 2, Which buildings).
8. Commit. Push only approved work, only to `world3d`.

## 11. What is still to be made

**State, 30 December, evening:** the owner answers on the review page (collection `answers`, ids `<set>-v<version>`).

- **Approved, wait only for final light, engine pictures and the finishing of part 10:** stables_yard, stables_long, warehouse_hoist, larder_stall, barrack_yard, light_temple, open_pit, board_shack, sack_store, tool_shed, barn_long, barn_corner, trader_yard, fish_hatch, jail_block, arrow_lodge, brew_gable, garden_villa, hill_manor, lane_house, star_library, store_wares, bow_gable, cloth_gable, coin_house, dance_hall, heal_house, quill_house, smithy_hatch, timber_yard; the hero's homes (home_cottage, home_log_cabin, home_stone_house, home_villa, home_tower, home_keep: light only, no other shapes).
- **Everything on the page is approved** (30 December, 16:20): also ship_slip, sword_hall, stables_tee, farmhouse_long, farmhouse_corner and all 52 new shapes.
- **The final light runs** since 30 December, 20:01 (the owner: "Yes, start baking the approved buildings"; "Okay it's fine, I'll remove them later if needed. Start baking": all shapes stay). `bash build/audit/bakeq.sh` works through `build/audit/queue.txt` (102 buildings, about 30 hours), log `build/audit/bakeq.log`, one `DONE <id>` line each; start it again and it goes on where it stopped; `touch build/audit/stop_bakes` ends it before the next plan. `bash build/audit/wake.sh 3` sleeps and ends after 3 hours, or when a bake failed, stalled or the queue is finished. Every plan was brought under the limits first (small things thinned with `models_.LESS`; `core.few_parts()` puts both roofs in one part when a house has more than 8 outside); only `tavern_garden` is over (28,500 outside), as it was when approved.
- **Finished (part 10 done, towns take them):** see the table "Finished, with their final light" at the end of `SETS.md`. `python build/audit/finish.py <ids>` does it for lit buildings (waits off, data, row, picture, the type's drawn shapes retired), then gate and tests 214-218, 224, 398, 405-410, 485. `smithy_hatch` fills only 32% of its light picture (the check wants 35); it looks right.
- **The crafting stations are new** (30 December, evening; the owner: "do a better version of each"): forge, anvil, smelter, quenching trough, cooking pot, cauldron, oven, hand mill, loom, spinning wheel, tanning rack, cutting table, workbench, fletcher's, alchemist's, enchanter's and scribe's bench. The old bellows stay (his wish). Modelled in `tools/world3d/fine/stations.py` and `stations_b.py`: `blender -b --python tools/world3d/fine/bake.py -- new_<name>` makes model and picture, `models_patch.py` puts them into `models_light/all.blend` and `models_in` as `st_<name>` (layers 29 to 45; the old ones keep 11 to 20 until every lit building was lit again). In a set: `own(S, 'st_anvil', ...)`, `craft.station_oven/quern/tanning/cutting`. The game's own copies: `pieces/owners_in.py`, `pieces/stations.py`.
- **Two new shapes for every approved type**, version 1: `<type>_long`, `_corner`, `_tee`, `_hall`, `_west`, `_court`, `_tall`, `pit_sunken`, `pit_lane` (56 of them, all on the review page with a picture; the first 52 are approved). The last four (30 December, late evening: shipwright `ship_long`, `ship_tee`; warriors' guild `sword_long`, `sword_tee`) are on the page and **wait for the owner's yes**; after it they go to the end of `build/audit/queue.txt` for their final light. The hero's houses get none.
- **Final light** for the 35 approved ones is made in the evening and night of 30 December, one by one. Then for each: engine pictures looked at, `waits` off, row in SETS.md, picture in `buildings/`, old shapes of its type into `RETIRED` (`plans/draw.py`).
- **The light is worked out at 1536 and kept at 1024** (`shrink()` in `build_set.py`): no difference in the engine's pictures of the stables. A finished building then takes 8 MB in the game and 16 MB in the repository, before 13 and 31.
- Two inner walls in one line (`('x', 7, 0, 2, ..), ('x', 7, 2, 6, ..)`) are cut where they meet (`House._span`); overlapping they were drawn black.
- `with k.moved()`: put the moved room down before other pieces that stand where it was in its old place, or its cells count as taken.
- FIT, REACH and GATE pass for all of these, from both sides. The first building of each type has a back plan; nobody has looked at pictures of the back.
- **No third storey outside** (the owner): `setkit/again.py` gives every house its knee wall of .35 and a roof that starts there, `setkit/eaves.py` moves or lowers what stands under the slope. Never pass `upper=` to a `House`. With the gable to the street over the whole width (`ZB=0`) the stair climbs along the north wall.
- `k.moved()` takes the rooms along with the furniture: a finished building's rooms can be set down in another shell, whole cells only.
- Buildings already approved and baked still show pets, the small wagon and old weapons until they are baked again: farmhouse_yard, barn_porch, tavern_corner, tavern_gable, castle_stepped, castle_towers, villa_terrace.

State of 29 December 2026. The words are the owner's.

| Building | Said about the refused one |
|---|---|
| Manor | Needs subrooms, bed should be in a bedroom |
| Villa | Needs subrooms. Separate bedroom |
| Farmhouse (`farmhouse_yard.py`, version 1 approved 29 December, finished 30 December) | Needs subrooms; a really bad layout and decorations |
| Alchemist | Cauldron along walls. Too many repeating assets |
| Tailor | Large display tables with clothes, spinning wheel |
| Bowyer | Target is facing towards wall, needs display tables with bows, no melee weapons. Subroom for bedrooms |
| Carpenter | Stations along wall, too many repeating assets. Display table with wood weapons |
| Provisioner, fishmonger, scribe | Too many repeating assets, subroom for bedroom |
| Shipwright | The same; too much in middle of room and not against walls |
| Bank | Subroom for chests like a vault, accessed behind one large counter |
| Barracks | It's just all beds, need training area, subrooms for bedrooms, more weapons on walls |
| Hospital | Looks like a barracks, need subrooms, less clutter in middle of room |
| Brothel | Similar to a tavern with a dancing stage and subrooms |
| Warehouse | Too many repeating assets, too much clutter in middle of room |
| Warriors' guild | Too much clutter in middle, fighting area not closed off, needs training dummies and training area |
| Mages' guild | Too many repeating assets, subroom for bedroom |
| Rangers' guild | Too many repeating assets, chests opening toward wall. Display tables with ranged weapons |
| Shack | Needs seating, a chest |
| Hero's cottage, stone house | Doesn't need 2 chimneys, layout doesn't make sense |
| Hero's tower, hero's keep | Needs subrooms, better layout; more chests and storage, weapons on walls, mannequins with armour |
| Barn, stables | Large barn door, log or plank walls, horse stalls, dirt ground, tables against the wall. "Make sure stalls are big enough for the horse model": it stands 2.6 long, 2.7 walking, .6 wide, 2.0 high (largest breed), so a stall is 3.5 deep and 2.2 wide, and no beam over it |
| Jail | One floor. Cells, cages, chains |
| Temple | One floor. Too many repeating assets, needs subrooms |
| Fighting pit | An open air pit with fences, no house |
| Smithy, general store | Made again in the finished look; words of 28 December in `handover/2026-12-27/OWNER_ANSWERS.md` |

**Only the taverns, the castles, the farmhouse and the barn (`barn_porch.py`) are approved** (the owner, 29 December, evening: "Barn stables and all others that are not the taverns and castles are not approved. We will be working through them all one at a time."). An older yes to one of the others no longer counts. The owner picks which comes next: ask. (In the night of 29 December the owner lifted the wait between two buildings: every remaining type got a version 1. **All of these wait for their own yes**; none has its final light, a back plan, or was seen in the engine.)

| Waits for the owner's yes | Script |
|---|---|
| Stables | `stables_yard` |
| Warehouse, storehouse | `warehouse_hoist`, `sack_store` |
| Trader yard | `trader_yard` |
| General store, provisioner, fishmonger | `store_wares`, `larder_stall`, `fish_hatch` |
| Smithy, carpenter, bowyer, shipwright | `smithy_hatch`, `timber_yard`, `bow_gable`, `ship_slip` |
| Tailor, alchemist, scribe | `cloth_gable`, `brew_gable`, `quill_house` |
| Jail, barracks | `jail_block`, `barrack_yard` |
| Hospital, bank, temple | `heal_house`, `coin_house`, `light_temple` |
| Brothel, fighting pit | `dance_hall`, `open_pit` |
| Warriors', mages', rangers' guild | `sword_hall`, `star_library`, `arrow_lodge` |
| Shack, town house, villa, manor | `board_shack`, `lane_house`, `garden_villa`, `hill_manor` |
| Hero's cottage, log cabin, stone house, villa, tower, keep | `home_cottage`, `home_log_cabin`, `home_stone_house`, `home_villa`, `home_tower`, `home_keep` |
| Shed | `tool_shed` |

The hero's tower and keep have two floors to walk in; the old plan said four and three. The parts outside above them are only seen from the street.

**No new kit** (the owner, 29 December: "I already have a kit like that"). `setkit/again.py` draws a new house from the approved farmhouse, barn, tavern and castle parts: `House` (walls, floors, stair, roofs, upper rooms, windows) and `Fort` (cut stone, battlements). Start from the set nearest to what you need and change its plan.

## 12. Mistakes already made

| You see | Because | Do |
|---|---|---|
| Black patches where two walls or battlements cross | Two faces in the same plane | Move one by 0.014 |
| A sliver of orange light at an outer corner | A gap between two outside faces | Let one run 0.3 further |
| Orange light through the roof | Boards facing down were dropped | Put a closed face under the slates |
| Orange specks on the roof at night | Room light in the margins of the stored light | `--clean` (since 30 December also the thin lines along the edges of boards on a dark gable) |
| "MAX_MESH_SURFACES" at the import, stones missing | A part with more than 256 tints | `one_surface.py` (part of `build_set.py --bake` since 29 December) |
| A model hangs through a wall | Scale over 1.1 in a corner | Make it smaller, look from outside too |
| "wears more than one picture" | It uses the library's surfaces | `bring()` in place of `place()` |
| A tool rail or coat hooks float outside the house | `home_tool_wall`, `home_herb_rail`, `home_key_board` and `home_coat_hooks` carry their own height, and their back lies 0.5 behind their middle | Place them at the wall's face + 0.5, h about 0.3 |
| A room nobody reaches | Furniture or a bench in front of the doorway, on either side | `set_reach.py`, then move it |
| A rail of horseshoes floats above a wall; the last stall has no post for its bar | A `bring()` piece keeps the height it was baked at: its h is added to that. The bar was drawn to the front wall that is cut away | `set_fit.py` HANG (30 December); draw a post at both ends of every bar |
| A thin line of light in the inner corner of an L-shaped house or over a window | The two walls stop short of each other; the hole in the lime is larger than the frame | `House.nook` and the lintel in `House.hole` (30 December) |
| Two bedrooms run into each other upstairs, or a chest stands half a metre off its place | `set_reach.py` looks at the plan, not at the drawn walls; the chests' models stood beside their own middle | `set_fit.py` looks at what is drawn (30 December) |
| A black hole in a corner cut out of the house | Those cells are not marked as open ground | A space in the rows |
| An empty front in the open view | The wall of the front stands in `in_` | Put it into `front` |
| A change to one building changes another | They share its rooms or the kit | Render the others again before you commit |

## 13. Before you hand over

- Commits end with the line the project uses; no names, mail addresses or personal paths in files or pictures: the repository is public.
- Reference pictures from the owner stay out of git.
- `handover/<newest>/HANDOVER.md` says which building is where, what waits for a yes, and the next command.
