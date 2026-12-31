> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Only "Left on the castles" and the parts on rooms and hand-drawn plans still matter, for the buildings.

# 3D world rebuild: hand-over of 29 December 2026

Newer than `../2026-12-27/HANDOVER.md`; that one stays true for everything not named here. Branch `world3d`. Tasks: `../../BOARD.md`.

## Newest state (29 December, evening): read this first

The owner now approves **one building at a time**, from one picture, in the finished look of the approved taverns. How it is done: `../../BUILDINGS.md`. The three castles are approved; the owner picks the next building. Tests come together at the very end. All of it was pushed to `world3d` on 29 December at the owner's word ("push all", "skip the check"): the project check has not run on it, and it holds rooms the owner has not approved yet. The newest four commits of `main` (weapon tiers, palms and mushroom trees, the hero's gait) were merged in the same evening: `Hero3DSprite`'s changes went into `ActorRig`, which both views share; the 3D view keeps its own pacing (`ActorLayer._step_by_pace`).

- **Finished and approved:** taverns `tavern_gable` (T) and `tavern_corner` (small L): both plans, final light, allowed in towns. `tavern_garden` has its longer terrace. `tavern_hearth`: in use at the owner's word. Inns are gone, taverns are the inns.
- **Castles** `castle_stepped`, `castle_towers`, `castle_court`: approved, thinned to the limits (`castle.LARGER`, `LESS`), final light. Cities of layout version 9 pick one by dice and always turn its gate to the south, so there is no back plan (`SettlementLayout._paint_anchors`; test "a finished castle"). The two old drawn castles are gone.
- **Board:** S3-18, S4-09, S5-13 and S5-22 still read "open" (the last three cannot be claimed before the tasks they need); what they made is approved and in the game.
- **Left on the castles** (`check_set.py <id>`; none of it shows in the picture): all three seen in the lab by day and night (street, ground floor, upstairs), everything within reach, no import errors; the light map is used 30 to 34% (35 wanted); `castle_towers` has 36,923 triangles upstairs (36,000); no fire within 2 units of the throne; the gate still asks for the old castle's `great_hall`, `storeroom`, `banner` and `bunk` (the small `castle_court` also has no treasury, strongbox or weapon rack: approved so). `castle_court` was seen in a running city (seed 7); the other two were not. A folding screen with an angle for a side had stopped the whole 3D view there: fixed, and test "a finished castle" now looks for it.
- **A part of a set may have 256 surfaces at most in Godot, and each is a draw.** The export made one for every tint and `castle_towers` lost three. `tools/world3d/one_surface.py` joins them without loss; `build_set.py` now does it after every bake. The four taverns were baked before that (up to 158 a part): run it on them when speed is worked on.
- **Merged from `agent/effects-weather`** (owner: "yes bring in spells weather and swamp"): the weather runs in the game; spells of the game are now shown by `CombatFx` (`CombatFx.cast`, called by `SpellFx.spawn`; kinds not in `CombatFx.SHOWN` stay drawn as before: flashes, smoke, the boss's own blows); the swamp cave's levels are built by `SwampCaveLayer` in place of `Cave3D`. Look: `--demo=spells`, `--start=bog_cave`. Not measured on the phone. The knock-back spell wears the frost ring in blue, spikes and all: ask the owner. The oasis (`BogOasis3D.build_corrupted_oasis_room`) is on hold and used by nothing.
- **More shapes are cheap now:** `castle_towers.py` and `castle_court.py` load the rooms of `castle_stepped.py` (`rooms_of`), put them elsewhere with `k.moved(S, dx, dz)`, and get walls and outside from `k.room_walls`, `k.shell`, `k.flat_roof`, `k.gate_bay`.
- **New castle kit** `tools/world3d/setkit/castle.py` (walls, arches, battlements, lancets, buttresses, canopy, banner, chandelier, dais) and `setkit/bring.py`. Four new pieces in the asset list: `ca_canopy`, `ca_banner`, `ca_chandelier`, `ca_dais` (`pieces/castle_in.py`).
- `setkit/models.py` can now also place `arms_*` and the small goods, and thins any model named in `LESS` (each set adds its own).
- **At the end:** towns with the four taverns, the full check, speed on the phone, then push what is approved.

## Where it stands

- **Phases 1 and 2 are closed** by the owner. Speed on phones (triangles, draws, the new app) was moved to the end of the whole work.
- **Phase 3**: see the board. Everything built on the night of 28 to 29 December is **local until the owner says yes on the review page** ("Phase 3 review").
- **Phase 4**: creatures (S4-12) are out of the plan. Weather is started in branch `agent/effects-weather`: look there before S4-09.
- **Phase 5**: caves, mines and crypts are merged; the branch `agent/underground` itself is not ours. The hero's fields: look at branch `claude/farming-plants-handover` first. The owner redoes the crops in a farming update.

## What the owner decided (28 December), word for word where it matters

- "Those models are pretty low quality, if you can clean them up to our new standard." Six outdoor models made new; no answer yet.
- "Don't allow birds to land in a planted field." Done.
- Fields version 3 approved; "fields should be possible to be bigger and more square". Trails run between them.
- "Villages should be almost entirely surrounded by fields"; "tavern + 1-2 buildings and then 2-3 farm houses out around the fields"; one notice board, in the square; no chapel.
- Windmill approved for every village, one on each main road, next to a wheat field. Scarecrow version 2 approved.
- "This one tile lake shouldn't be possible." Fixed.
- Opened buildings show a low wall round their edge.
- The first farmhouse, barn and hall pieces were refused ("extremely low quality"), and so was the whole sheet of crypt pieces and of small things: "All assets in this sheet need work as well." Nothing refused may be used again.
- "Remove the single pillars from the crypt." No snow in the weather.

## What was built that night, waiting for the owner

| What | Where | Weak spot |
|---|---|---|
| Rooms of 30 kinds of building | `tools/world3d/furnish_types.py` writes `data/world3d/furnish/`; laid out by `interior_layout.gd` | large halls still bare; storehouse and trader's yard never seen standing |
| 30 small things for tables | `tools/world3d/fine/small.py` | |
| Altar, throne, mirror, dress, fish table, planks | `tools/world3d/fine/hall.py` | the dress is plain |
| Four crypt samples: tomb, angel, pillar, alcove | `tools/world3d/fine/tomb.py` (not in the game) | |
| Lanterns at the mouth of village lanes | `town_dressing.gd` | |
| Eight ways of living in ordinary homes | plan key `ways` in `furnish/house.json`, `InteriorLayout.way_of` | two plainer ones have bare floor |
| Fountain lit at night, stalls take their wares in one after another | `piece_layer.gd`, test "the market takes its wares in" | dark between the lamps |
| Three of twelve plants to gather | `forage_layer.gd`, `fine/wild.py` | berry leaves dark; picking one not seen in a picture |
| Beach wreck, gate of light in the waystone's ring | `fine/wreck.py`, `shaders/world3d/portal.gdshader`, `waystones.gd` | the gate is flat from the side |
| Forts with the approved wall, towers and gate | `fort_shape.gd`, `Pois._layout_fort` | up to 335,000 triangles, 227 draws |
| Mouth of the swamp grotto; desert cave mouths in sandstone; desert trails as sand | `poi_layer.gd`, `ground_3d.gd` | plank path is jumbled |
| The Sunken Maw above ground | `maw_3d.gd` | lava like marbled liquid |
| The hero's six homes furnished with what he has bought | `home_rooms.gd` | the hero walks through his table; tall houses show two floors only; forge, bench, loom and trophy rack placed by the test but not seen in a picture |
| Castle inside in stone, columns with banners along the carpet, laid tables, up to 11 lamps in a hall | `fine/castle.py`, `kit_house.gd` (`_dress_stone`), `kit_light.gd` (`most_of`), layer 8 of `models_home` | the guards' side has open floor |
| Fishing: the rod points over the water, the line hangs from its tip (also in the 2D game) | `actor_rig.gd` (`ROD_OUT`), `fishing_line.gd` | line and float are drawn flat |
| Joints of floors and flat stone roofs without dots | `kit_house.gd`, `tools/world3d/kit/calm_bricks.py` | the patch runs once per bake |

## New words in a room plan

`lengthwise` (beds in rows), `around` (a ring round a piece), `row_twice` (a second line of tables), `biggest` (that room gets the largest place), `instead` and `once` (which rooms a type swaps or has a single time), `hall_full` (a hall that is furnished even without its stations). A castle's cells and barracks room became a storeroom and an armoury: no script asks for the old names, quests must not either.

## What comes next, in this order

1. Read the owner's answers on the review page. A yes: push that piece. A no: the owner's words open the next version.
2. After a yes to the crypt samples: the other 34 `cr_*` pieces the same way (`data/world3d/pieces/crypt.json`).
3. More for the castle if the owner asks: the guards' side of the hall.
4. The rest of phase 3 on the board: S3-09, 14, 15 (`inn_coach` version 5 waits, `inn_corner` not begun), 16, 17 (villa version 6 half done), then the closing tasks S3-33 to 35.
5. Phases 4 and 5.
6. Speed, then the phone app.

## Good to know

- Local commits after `ea53375d` on `w3-lights` hold all of this. `git log origin/world3d..HEAD` lists them.
- The board refuses a claim, and so a note, while an earlier task is open. That is why S4-06, S4-11, S5-06, S5-13, S5-14, S5-16 and S5-19 to S5-21 look untouched there: samples of them are in the table above.
- Roads cross no river near the city in worlds 4, 7, 9 and 12: a bridge can wait.
- Pictures of him at work: `--do=mining|lumberjacking|fishing|drink`.
- The rooms below the swamp grotto and the Sunken Maw, the spells and the weather belong to the agent of branch `agent/effects-weather`. Do not make them twice.
- Never leave a script with `class_name` in `build/`: Godot takes it for the game's own. A new `class_name` script needs `--import` before the game knows it.
- Land the hero buys is made level by `RollingHills.forget()`. Without it the hill stands over the floors of his house.
- Pictures of his house: `shot_game.gd` with `--house=<kind> --garden=1 --inside=1`; `--inside=2` keeps him downstairs (short `--wait`).

## Known faults, not fixed

- "The houses of the town stand" fails right after "a name does not hang over the roof" (`--pick=542,543`). "Startup stays within budget" fails when run alone.
- Over 180,000 triangles: graveyard, rails in the mine without a light version, streets at dusk, corn and cabbage fields, one village square of three.
- Climbing plants show through inside walls when a house is cut open. Mine lamps without a drawn torch on low walls. Windows of the windmill are dark at night. About a second of road search after a long jump.
- Sets `inn_coach` and `villa_terrace` show wrong pictures on hay bales, trough and wood pile until they are baked again.
- 5 of 31 homes have the bed in their one open room; 2 of 12 in world 7 have no cabinet that faces south-west.

## Still unanswered by the owner

Snow caps on mountains (S5-07), the six outdoor models, the low walls round opened buildings.

## Rooms from sets (29 December, after the refusal; not yet approved; pushed on 29 December)

- `scripts/world/settlement/room_sets.gd` (`RoomSets`): wall lines, straight rows of tables, counter closed by a turn and a gate, low things along the front. Called by `InteriorLayout._compose_room` when a room plan has `"sets"`.
- What each room holds: `tools/world3d/furnish_sets.py` (laid over `furnish_types.py`; run `python tools/world3d/furnish_types.py`). `INSTEAD` turns small leftover rooms into the main room, `"merge"` joins rooms of one kind that touch (`InteriorLayout._merge_rooms`), `MORE` gives barns and stables an earth floor (`floor_earth`) and log walls (`finish: log`, only where the house is log).
- Eleven new shared pieces: `tools/world3d/fine/rooms.py` (tiles `rooms_a`, `rooms_b` = layers 9 and 10 of `models_home`).
- Still open: bank with two counters in two separate wings, hero's homes (chests, his weapons on the walls, figures in armour), horses in the stalls, every floor in pictures, tests for `RoomSets`.

## Added on 29 Dec, late morning

- (Pushed since, on 29 December at the owner's word; still not approved.) The review page asks for 29 buildings one by one (every floor), the hero's homes, gate, grotto, crypt, square at night, fishing, food, berries, and whether more buildings should have an upstairs.
- Owner, 29 Dec: no iron fences inside (jail cells have stone walls, crypt rooms rubble; the railing round the crypt's stair pit is still iron); melee attack animations are out of the plan (hit sparks, dust and shake stay); the corrupted oasis is stopped (`origin/agent/effects-weather` also carries oasis work: ask before merging).
- Rooms: plans in `tools/world3d/furnish_sets.py` (run `furnish_types.py`), laid out by `room_sets.gd`; `InteriorLayout._upper_wings` fills the wings upstairs; the tavern's plan is laid over its old one (`"after"`). `check_house.gd` allows 100000 triangles for a hall (the castle's upper floor needs 94000).
- Crypt pieces: `tools/world3d/fine/tomb.py`, then `tools/world3d/pieces/crypt_fine_in.py`. Rooms draw 154-207 calls (goal 120), the hero's homes about 145 and 195-210 thousand triangles (goal 180): to be brought down with the speed work at the end.
- Fishing: `Hero._open_water` picks where the float lands.
- Upstairs: 16 of 59 buildings in world 7 and 18 of 65 in world 12 have one. Which types get one, and why inns do not, was not looked into.
- Tests: the room, crypt, kit, seat, bed, staff and waystone groups pass (23506 checks). The affected check and the full check have not been run on this work. Not looked at: rooms at night, staff walking behind the closed counters, the phone.

## The approved tavern

It is the finished set `tavern_hearth` (`assets/world3d/sets/`, script `tools/world3d/sets/tavern_hearth.py`; picture `build/audit/img/set_tavern_hearth_in.png`). It is the bar for every room: side rooms behind timber frames and half walls, a clear way through, a group round the hearth on a rug, few pieces twice. The rooms refused on 29 Dec came from the generator (`furnish/*.json`). Other finished sets that wait as samples: `inn_coach`, `villa_terrace`, `tavern_garden`.

## Hand-drawn plans (started 29 Dec midday, after the second round of answers)

Idea: each refused building gets a drawn ground plan of a fixed size in `data/world3d/sets/<id>.json` like a finished set, but with `"kit": true`: `SetCatalogue.layout_of` answers for the rooms, `SetLayer` lets `KitHouse` draw it. One drawing is written as text and turned into the json by a tool (`tools/world3d/plans/`). North and west walls are the tall ones, so furniture stands along those; rooms at the front only get a low wall. The door on the other side ("back") uses the same drawing with the other door. The review pictures of 29 Dec morning showed taverns from the generator; in the towns of layout 9 the tavern is `tavern_hearth`.

## Second round, 29 December midday (pushed on 29 December, waiting for the owner)

- All rooms are drawn by hand in `tools/world3d/plans/book.py` (27 buildings, nine with a second floor; `draw.py` writes and checks them). See them: `check_house.gd -- --type=<id>_drawn --seeds=0`.
- New pieces: `tools/world3d/fine/trades.py` (tile show_a, layer 14 of models_home): tables with bows, wooden arms, clothes; chains, stocks, cell bars and gate, stage, rail fence. Big barn doors in `pieces/home_in.py`.
- `home_gate.glb` must not be rebuilt by `stead_in.py`: the waystone's gate has taken the name of its model file (git checkout it).
- `KitHouse.ROOM_WALLS`: rooms with walls of their own (cells, ring). `open_air` in a plan: no house, a fence (the fighting pit). `barn_door`, `floor`, `style` per plan.
- The hero's homes: `HomeRooms.DRAWN`; one fire each; walls between rooms are real (`Interiors.home_walls`).
- Street lamps reach further (`LampKeeper.STREET_FURTHER/WIDER`). Swamp grotto: only two fires beside the way in, mud path (`Pois._layout_swamp_grotto`).
- Castle opened: 94k triangles (limit of check_house 40k): for the speed work.
- Shapes: `tools/world3d/plans/wings.py` makes a second shape (`<type>_wing_drawn`: L, T, cross) of 27 plans; `SetCatalogue.choices` lets towns pick. Bodies deeper than 12 cells need `castlestone` (flat roof).
- Crypt rooms: `Dungeons.CRYPT_ROOMS` (tomb, chapel, burial, prison, bones); wall niches only where nothing stands before them.
- Review page, round three (ids v3-...): created 29 December 12:46, 34 entries. Approved in round two and free to go on: waystone gate, fishing, food and drink, berries (so the other nine wild plants may be made).
- Affected check started 12:43: `build/audit/check_v3.log`. A real town with the new shapes has not been looked at yet.

## Evening of 29 December: the farmhouse

- Only taverns and castles are approved (the owner's newest word). Everything else is made again, one at a time.
- `farmhouse_yard` (`tools/world3d/sets/farmhouse_yard.py`, new kit file `setkit/farm.py`): version 1 approved ("Yes approved"); `waits` stays true until part 10 of `BUILDINGS.md` is done. REACH PASS, gate PASS without light and critic. Not made yet: back plan, final light, pictures in the engine.
- `fa_churn`, `fa_cradle`, `fa_ham`, `fa_straw_mat` are in the game and the asset list. The barn's pieces still have to go in: `blender -b --python tools/world3d/pieces/farm_in.py -- <names>`, then `bake_piece.py`, import, rows, list.
- `barn_porch` (13 x 10, one floor, front plan only): version 1 approved ("The barn is a yes"); back plan and final light to do. REACH PASS (32% filled), gate PASS without light and critic. Two stalls of 3.5 x 2.2, tried with the real horse model at the largest breed. The horses in the picture were put there for the picture; the building has none.
- New pieces for the barn, also in `farm_in.py`: `fa_plough`, `fa_hay_fork`, `fa_scythe`, `fa_hurdle`, `fa_hay_rack`, `fa_stall_side`.
- `castle_court` had no rooms in cities made without the 3D view (four tests of the seed 7 city): its door lies inside its ground. `Settlement._door_in_court` now lets such a building keep its finished plan always. The four tests pass.
- Castles: a tighter light map (margin 2.5 for 3.0) was tried and left out: lamp light leaked onto the wall tops at night. `castle_stepped` and `castle_court` keep their old light; `castle_towers` is baked again with the old margin because its upstairs is thinner (35,922 triangles).
