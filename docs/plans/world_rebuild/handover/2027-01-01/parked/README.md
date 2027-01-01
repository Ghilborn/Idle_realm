# Parked: ready or half done, nothing of it in the game

Each changes how the world looks. Show the owner first.

## `desert_walls_on_baked_houses.patch`: baked houses in clay and sandstone
The owner wants the desert look back on the baked houses (S5-36; words in `../HANDOVER.md`, part 5, number 1). The stored light stays, only the surface pictures change, so nothing is baked again. **Ask first:** the owner has seen the trial picture and has not said yet whether it shall be this or flat roofs and domes (the second patch).

**How a house wears another wall.** Every corner of a model names its surface by a number (`GUIDE.md` 5.2: 0 plaster, 2 fieldstone, 3 castle stone, 4 sandstone, 5 adobe, 8 dark beams, 14 slate, 15 clay tile, 16 thatch, 17 shingle, 23 mortar). `skins` in `data/world3d/sets/<id>.json` says which number is drawn in place of which. `SetCatalogue.dress_for` picks a skin by place (`placement.json`: in the desert sandstone or adobe, half and half), `SetNode.wear` puts it on, if `SetLibrary.WORN` allows it. Wooden floors are replaced by one smooth clay floor, a file `<id>_<plan>_joined.res` made from the model.

**Steps**
1. `git apply` the patch (one file, `scripts/world3d/set_library.gd`). It lets the game wear `sandstone` too, lets a skin reach roofs, base and low walls, and gives grey stone the hue of sandstone, as the owner decided on 27 December ("hued the same as sandstone").
2. Give the house its skins, in its script (`S.skins` in `tools/world3d/sets/<id>.py`) **and** in its data, or the next bake takes them out again:
   ```
   "adobe":     {"0": 5, "1": 5, "8": 5, "14": 15, "16": 15, "17": 15},
   "sandstone": {"0": 4, "1": 4, "8": 4, "14": 15, "16": 15, "17": 15}
   ```
   The same lines fit every town building: 0 and 1 are plaster, 8 the beams, the rest roofs. Stone houses need no more, the hue does it.
3. `godot --headless --path . --script res://tools/world3d/join_floors.gd -- <id>` makes the clay floor, front and back (about 0.14 MB a side). Run it again after each new bake; a test asks for it. Castles need it too once `sandstone` is worn, or the game reports "no joined floors".
4. Look: `res://scenes/world3d_lab.tscn -- --set=lane_house --skin=adobe --open=0 --hour=13` (`--open=1 --hour=21` for the rooms).
5. In the running game: the desert city of world 7 at -157,-646.

**Seen in the test scene on 1 January** with `lane_house`, `store_wares`, `lane_tall`, `farmhouse_yard` (thatch), `smithy_hatch` (fieldstone), `barrack_yard` (castle stone) and `castle_court`: walls, roofs and rooms look right, the light fits.

**Not right yet**
- The beams stay as ridges under the clay, and the shape stays a gabled house: no flat roofs, courts or domes, as the approved desert homes of 30 December have them. That is the price of the new rooms. Tell the owner so when you show it.
- Corner stones and the tops of cut walls stay grey (layers 23 and 24; the hue covers 2, 3 and 21 only, in `set_lit.gdshader`), and boarded gables stay wood (9, 11).
- Thatch becomes tile pictures on a thatch shape; the ridge looks odd. The owner's word for the kit was "swap thatch for flat".
- With the patch the three clay taverns change too: their grey base becomes sandy and their slate roof stays, unless they get the same lines. They are approved as they are, so show one of them again, or leave them out.
- Not seen: blocky style, upstairs, a whole town, speed, the phone. The tests were not run.

**After the yes:** all town buildings, the test "at least three kinds on every home of clay" mended so that it counts most of the homes (it asks for more than five, and passes today), and a new test that no house in a desert town wears plaster.

## `desert_keeps_its_houses.patch`: if the owner wants flat roofs and domes
Two lines: in the desert a town takes only finished sets with a clay or sandstone skin; all others come from the kit in the desert look of 30 December, with flat roofs, courts and domes, but with the kit's rooms. Counted in world 7: 47 buildings in desert dress again, the green city unchanged.

## `hill_beside_waterfall.patch`
The rock of a fall ends in the open air at its sides; the hill should run into it. Off unless `--hugged=1`.
1. Bending the rock's ends back in its own model (`falls.py`) changed the approved water: dropped.
2. This patch changes only the land. With the slope starting at the rock's outer end (half + 1.0) the hill looks right, but a gap stays open on the left.
3. Starting nearer (half + 0.45, as the patch stands) closes the gap and stretches the pebbles into walls.
4. Not tried: half + 1.0, and the gap filled with stones of the fall's own kit (`WaterFalls.stones`). Look at it in world 7 at -745,174 (15:00) and -573,214 (11:00).

## Graveyards: only measured
The six heaviest places of the random check all show a graveyard: 463,000 to 778,000 triangles, up to 256 draws (`critic_meadow.md`). At -391,69 in world 7: 681,595 triangles, 157 draws; of them one crypt entrance 95,086, its terrace walls 82,008, 75 pieces of iron fence 58,950, shadows 209,638. Cheapest first: lighter models for the shadows, a simpler far version of fence and terrace walls, then the entrance.
