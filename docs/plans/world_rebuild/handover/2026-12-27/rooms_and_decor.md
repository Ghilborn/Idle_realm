# Rooms and decor, the fade, lighter shops, kerbs and busy streets: state on 27 December 2026

For somebody who has seen none of it. Branch `world3d`. Everything named here is in the repository; nothing is left in a clone, a patch or a project folder. "The owner" is the person whose game it is; words in quotation marks are the owner's.

| Piece | State | Commit | How to see it |
|---|---|---|---|
| Rooms, version 5 (home, smithy, store) | shown; the owner wants one more pass (point 7) | `2711c98e` | replaced by the draft below; `git show 2711c98e` |
| **Rooms, the pass after version 5** | **half done, off in the game** | the commit that adds this file | `--layout=9`, see 2 |
| List of all decor and furniture | done, 325 models | `c238ba49`, and this folder's `decor_catalogue/` | open the pictures |
| 47 good models made usable in houses | done | `c238ba49` | names `_m`, `fine_`, `out_` in `data/world3d/kit.json` |
| 27 new pieces and full inner walls | made, seen close up by the helper only | the commit that adds this file | `pictures/new_pieces_first_look.jpg` |
| Fade round the hero, version 5 | **approved** ("Fade approved as shown"), on | `5603f682` | always on |
| Opened houses lighter | done, on | `8a41ea92` | always on |
| Kerbs missing after a far jump, lighter streets | done, on | `b00b308e` | always on |
| Three busy streets over the limit | open, S2-22 | - | see 6 |

## 1. What the owner said (point 7 of 27 December, morning)

"rooms need work, some have a massive chair. I don't want half walls, it looks like you again created low poly versions of assets instead of using existing higher quality ones. In general they seem illogically placed and lack asthetic. Do one more pass on these. I have added new reference art for the residential home, blacksmith and general store to show layout examples."

Also valid for rooms:
- Point 2: "Make sure for all seating that a npc can actually get to the seat."
- Point 14: "There should be an extensive interior decorations kit to pull from and use. Rehue, resize etc to fit each theme."
- Point 3: "why did you recreate low poly crates etc. We have much better assets created no?"
- The standing rule: no work past version 5 of anything without the owner's feedback. The owner has now asked for exactly **one** more pass on the rooms. Finish it, show it beside the three reference pictures, then stop.

The reference pictures (home, smithy with bedroom, general store) are in `reference/` beside this file.

**How "half walls" was read:** the dark waist-high wooden partitions *inside* the rooms (`room_wall`, `room_door`). In the owner's pictures inner walls are as high as the room, or there are none. The outer walls toward the viewer are cut low in the pictures too, so those stay. Say this in the report, so that the owner can correct it.

**What was wrong in version 5:** one armchair model 1.2 high (`armchair`, "massive"); one low partition used everywhere; about a dozen plain copies (`yard_*` crates, sacks, barrels, logs, `chest`, `hearth`, `side_table`, `bench`, `settle`), a bookshelf standing in for a wardrobe, coal in a heap on the floor, bare middles.

## 2. The half-done pass

**Off in the game.** It only concerns towns of layout version 9, which no saved or new game gets yet. All rooms of versions 7 and 8 were compared by a number over every piece, and are unchanged (`tools/world3d/room_hash.gd`).

See it:
- In the game: start with `-- --layout=9` (a throwaway game).
- Pictures of real houses: `python3 tools/world3d/check_house.py house blacksmith general_store --seeds=5 --layout=9 --only=open_day,open_night --out=/tmp/rooms` (first `eval "$(tools/world3d/cloud/w3 env)"`). In the cloud take two worlds a run, more does not fit in two minutes.
- The plans as letters: `w3 godot --headless --script res://tools/world3d/room_plans.gd`.
- `pictures/rooms_draft_after_v5.jpg`: worlds 7 (above) and 9 (below), home, smithy, store. `pictures/rooms_v4_v5.jpg`: what the owner saw.

**What stands:**
- `scripts/world/settlement/interior_layout.gd`: the bedroom goes in the corner toward the viewer, so that its walls are *behind* it (`_corner_room`; sizes in the plan's `"corner"`); rooms are otherwise open to each other (`_open_rooms`; the plan's `"shut"` names rooms that keep walls); things placed by each other (`_beside`: nightstand at the head of the bed, chest at its foot, bench along the table, chair at the desk, armchair near the bookshelf); low things along the front (`_front_worth`); `"tag@N"` or `"tag@W"` prefers a wall.
- `data/world3d/furnish/house.json`, `blacksmith.json`, `general_store.json`: the three layouts after the pictures. `"sides"` says what hangs on which wall, in order (`KitHouse._hang_sides`, `Furnish.on_sides`).
- `data/world3d/kit.json`, block `"new"`: which model stands for which tag in houses of layout 9, with `scale`, `hue` (three factors, to recolour; not used yet) and `fire` (where a fireplace burns).
- `scripts/world3d/kit_house.gd`: full inner walls (`_put_walls`), several picture arrays in one part, the above.
- New pieces: `tools/world3d/fine/home.py` (shapes and paint), baked with `fine/bake.py -- home` and `-- trade` (about 5 and 6 minutes), put into the game with `tools/world3d/pieces/home_in.py` (its head lists the commands). Two tiles, array `models_home`. They exist because the search of all branches found no model for them: wardrobe, cupboard with plates, washstand with mirror, nightstand, small leather armchair, desk, coat hooks, trestle table, bench, herbs and sausages on a rail, grindstone, iron stove, cask rack, four baskets, produce table, barrels of grain and flour, smith's bench, tool rack, blade rack, spear rack, coal bin, steel bars, parcels. All else is the owner's own or an approved piece.

**Measured** (worlds 7 and 9, `check_house.py`, limit 40,000 triangles opened):

| | world 7 | world 9 |
|---|---|---|
| home | 28,425 | 24,109 |
| smithy | 39,118 | 31,008 |
| store | 36,270 | **44,338, over** |

In all six: every piece has a model, one main light a room, every seat, bed and station can be walked to, the picture check on contrast and repetition passes.

**Tests run on it, all passed (13):** `w3 test "furnish,composed room,clutter is,older worlds,numbers are fresh,all its kit pieces"` and `w3 test "seat,forge rules,nobody sees,kit tavern"`. **Not run:** the full suite, other building types, worlds other than 7 and 9 for pictures, upper floors, blocky look, anything on a phone.

**Known faults, seen in the pictures:**
1. Smithy of world 7: no corner bedroom; two beds and several wardrobes stand along the hall. It took the emergency layout ("hall", all stations in one room), which puts the upper rooms' furniture on the ground floor. Give the emergency layout the plan's own rooms.
2. Home of world 7: too small for a corner bedroom, the bed stands in the hall. Decide a smaller corner (3 by 3) or keep it.
3. The owner's bookshelf comes out almost black. Use `hue`, or put it nearer a light.
4. The cupboard beside the fire is burnt orange by it. Move it a cell away or lower the fire of the room.
5. The fireplace's chimney ends as a stub below the wall's top, as in version 5.
6. The store of world 9 is over the limit; `sn_shelf_*` has 1,300 triangles a cell. Fewer shelves, or a lighter copy.
7. The front halves of the big floors are still bare compared with the pictures; the kitchen table and the row along the front rarely find a place.
8. The inner wall toward the viewer can hide the hero who stands behind it. `shaders/world3d/set_lit.gdshader` has `hole` for houses; planned: use it for the part `in_walls` with a small circle (about 1.6) when the hero is inside.
9. Full walls exist in one look (boards and plaster) for every house style.

**Next steps, in order:** 1. mend faults 1, 4, 5, 6, 8. 2. Fill the floor as in the three pictures, look at five worlds a type. 3. A test that every piece with the role "seat" in a layout 9 house has a free cell from which it can be reached, over 20 buildings (`tests/test_w3_seats.gd` has the one for today's worlds; `check_house.py` checks "reach" already). 4. If the kit pieces changed: `kit_numbers.gd`, then `tools/world3d/kit_unseen.py` (not rerun for the 29 new pieces: they are drawn whole, so a few triangles can still be won). 5. One sheet a room beside the owner's picture, with an honest score. 6. Note on S3-19, show the owner, stop. Only after a yes: the same walls and models for the other building types, and layout version 9 for new games.

## 3. The decor list

`decor_catalogue/`: 13 picture sheets, `list.csv` (id, group, size in units, triangles, picture array, path, branch), `README.md` with a table "do not use, use instead". 325 models: 36 of the owner's indoor models, 6 of the outdoor ones, 15 finely made things, 20 pieces of house and tavern furniture, 17 for smithy and store, 25 plain yard pieces, 35 signs, 30 small things, 70 for street and yard, 20 weapons and tools, and 51 for crypt, mine and graveyard that are only on branch `agent/underground`.

How to use it: look at the sheets before making anything. In a kit house name the model in `kit.json`. Outside one, `SetLibrary.set_material(array)`. To redraw: `tools/world3d/decor_catalogue.gd` (pictures) and `tools/world3d/decor_sheets.py` (sheets).

Left to do: the 27 new pieces are not on the sheets yet; the crypt and graveyard models (candle stands, shelves, urns) are not in `world3d`.

## 4. The fade round the hero

Approved and on; nothing is open. What stands before the hero is drawn into a picture of its own and laid over the world once, so it looks the same however many trees are in the way (`scripts/world3d/front_layer.gd`, `shaders/world3d/front_layer.gdshader`, `see_through.gdshaderinc`: `FRONT_LEFT` 0.20, `FRONT_SHADE` 0.36). It fades trees, great mushrooms, dead trees and huts. Houses keep their own opening. Memory: 24 bytes a point, about 30 to 38 MB on a phone at Medium, given back 10 seconds after nothing stands before him. Ruled out: a smaller colour format, reading the engine's own depth. Never measured on a phone.

## 5. Lighter shops and the kerbs

- `8a41ea92`: opened houses leave out what nobody sees (backs, and what a model hides of itself: `data/world3d/kit/unseen.json`, made by `kit_unseen.py`). The big shops lost a quarter to a third.
- `60caf455`: every new smithy has forge, anvil and smelter in all 261 shapes; the lamps of today's bowyers and mages' guilds are back in place.
- `b00b308e`: kerbs were missing after a far jump, because land at the edge gets a rough first pass without kerbs and the view called it ready. Now a town shows only when its kerbs lie. In the same commit shadows, stalls, kerbs and lawns lost what nobody sees.
- A trap: never call `surface_get_arrays` on a mesh from a worker thread; runs without a window hang.

## 6. Busy streets (S2-22)

The limit at Medium is **180,000 triangles and 120 draws**. World 7, home city, 1080x1920, 11 h, HUD off, after `b00b308e`: cells 24,30, 50,4 and 50,-28 have 190,000 to 195,000. A guard who walks through adds 11,000, so measure several times and let the street settle first (`tools/world3d/shot_game.sh --parts=1` lists what costs how much). Tried and dropped: hidden faces of closed houses (300 a house), leaving out a horse at the edge (a pixel of it is seen). No detail may be cut without the owner. The board refuses notes on S2-22 while tasks before it are open, so the numbers stand in its text in `stages/stage_2.md`.

## 7. Open questions for the owner

None blocks the next step. When the rooms are shown: is the reading of "half walls" right, and may the full-wall look go to all other buildings?

## 8. Board

S3-37 done. S3-19 is given back, with a note, so that the next helper can claim it. S2-41 done. S2-22 open.
