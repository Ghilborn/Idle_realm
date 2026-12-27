# Desert, desert plants, garden tavern, wall plants, floating things

State on 27 December 2026, 11:30 (UTC-7). Work is paused on the owner's word. Branch `world3d`. Words in quotation marks are the owner's. Tasks on the board: S2-36, S5-36 (sample only), S3-14.
The pictures and parked pieces lie in `parked/` in this folder. `w3` is `tools/world3d/cloud/w3`.

## 1. In short

| Piece | State | Version | Switch | Owner |
|---|---|---|---|---|
| Plants at house walls (S2-36) | done, on in every town | 4 | `things.json`, on | "Wall plants approved as is." |
| Nothing floats | done, on | | always on | "Floating looks good." |
| Desert street (S5-36) | sample, done | 5 of 5 | `--desertcity=1`, off | likes the direction; no yes yet for all desert cities |
| Desert plants, old models improved | sample, turned down | 5 | shown with `--desertcity=1` | "start from scratch ... My original models were bad" |
| Six new desert plants from his sheets | half done, not in the game | 3 of 5 | none, parked | has not seen them |
| Garden tavern, version 5 | sample, done, baked | 5 | `"waits": true`, shown with `--samples=1` or in the lab | gave the notes of section 4 |
| Garden tavern, version 6 | half done: modelled, not baked | 6 | none | has not seen it. Show it before any further version |

## 2. Plants at house walls, and nothing floats

- **Wall plants:** commit 3d233a3d. Code `scripts/world3d/wall_green.gd`. None on bare sand, in lanes one cell wide, or before doors and porches.
- **On the board** S2-36 still reads open although it is done and approved: `w3` refuses the claim while S2-37 is open. Close it with S2-37. S5-36 is open too, for the same reason: only its sample exists.
- **Floating:** commit 02330585. Cause: the crater of the corrupted oasis was planned under desert cities, and things took their height from the plan, not from the drawn ground. Now `World3DView.foot_at` gives the height; `pois.gd` keeps the crater away from towns; walls reach 0.9 below ground (`grey_3d.gd`).
- **Counted in the running game,** worlds 1, 7 and 9, about 140 places: about 1,480 things over the ground before, 28 after (most by 0.13; one fishing boat, one tree, one chest and a kerb at a swamp city by more). Tests in `tests/test_w3_land.gd`: "nothing in a town floats..." and "houses, stalls and plants stand on the ground as it is drawn...".
- **Known:** a smelter in world 9 stands against a natural rock.

## 3. Desert street and desert plants (his point 1)

### His decisions
- "Yes, sand, desert plants, adobe, sandstone and then fieldstone/castles/castle walls that are the same as normal ones but hued the same as sandstone."
- "For desert cities yes keep clay tile roofs and swap thatch for flat."
- "The desert looks good so far, I don't mind the yellow. Continue down that path."
- 27 December: "I want you to start from scratch on the desert plants. My original models were bad. The are new reference sheets to work from attached".

### Our own picks, told to him, not answered one by one
Slate and shingle roofs become clay tile; timber houses adobe; log houses sandstone; no lawns, leafy trees or green wall plants in desert cities.

### The street: what is there
- Commits 2db12f96, c2fc80cb, 1656a5f5. Off everywhere; `--desertcity=1` turns it on. With it: `bash tools/world3d/shot_game.sh OUT.png --seed=7 --cell=-121,-581 --hour=11,22 --desertcity=1 --hole=0`. Castle: `--cell=-127,-641 --zoom=0.7`.
- `scripts/world3d/desert_city.gd` and `data/world3d/desert_city.json`: house styles, flat roofs, the hue (measured in the sandstone's picture), ground kinds, which plant grows where. The tint is in `set_lit.gdshader`; no model is copied.
- Medium: 104,490 triangles and 100 draws by day, 106,962 and 102 by night (limits 180,000 and 120). Castle view 109,584 and 108.
- Blocky look (`--voxel=0.0625`) checked: holds; the joints of the street stones get fainter.
- Pictures: `parked/desert_street_v5/`.

### The street: faults and gaps
- 5 of 8 fieldstone houses in the city looked at keep a pitched clay roof: their shape can't take a flat one.
- Adobe and castle houses in the pictures are the old ones.
- Hedges are not handled in desert places without a wall. A small dark triangle lies on the sand near cell (-107,-569), cause not found.
- After a far jump kerbs were missing at the picture's rim; b00b308e of another thread mends that, not looked at again here.
- Not tried on a phone. Not decided: the look in all desert cities.

### The six new plants: half done
- Script: `tools/world3d/pieces/desert_sheets.py`, with colour samples from his sheets in `desert_sheets/`. It uses none of the old models. It gives the same pictures and list on every run (checked).
- Built pieces of version 3: `parked/desert_plants_v3/` (12 GLBs, two pictures, `desert_plants.json`). Compared with the sheets: `beside_the_sheets_v3.jpg` (each pair: sheet left, model right; below: game scale, fine and light).
- Tall Joshua tree, three-headed one, tall cactus, agave, barrel cactus, prickly pear.

| Piece | Triangles | Light level |
|---|---|---|
| de_joshua | 6,282 | 2,658 |
| de_joshua_b | 3,512 | 1,321 |
| de_cactus_tall | 2,610 | 1,190 |
| de_agave | 1,508 | 416 |
| de_cactus_barrel | 2,164 | 908 |
| de_prickly_pear | 2,867 | 1,237 |

- My look at version 3: near the sheets in outline and colour, about 8 of 10, no reviewer. Weak: the pear's pads break up from the side; the agave's lower leaves are thinner and fewer than on the sheet; the barrel's flowers are paler and flatter; the heads of the small Joshua tree run into each other.
- **Not in the game yet.** Never seen in Godot, by night or in blocky.

### Next steps
1. One more version for the four faults above (version 4), then one for the game (5). No sixth without him.
   `w3 blender tools/world3d/pieces/desert_sheets.py -- --out=DIR`, then `tools/world3d/cloud/blender DIR/desert_plants.blend --python tools/world3d/bake_piece.py -- DIR --spp=48`. About 2 minutes. `parked/desert_plants_v3/compare/` holds the scripts that lay model and sheet side by side (set WORK and REPO in them; they want the sheets of `reference/` saved as r0.jpg to r5.jpg in the order tall Joshua, three heads, tall cactus, agave, barrel, pear).
2. Put them in: copy the GLBs to `assets/world3d/pieces/` and the pictures over `assets/world3d/library/models_desert2_*.png`. In both `.import` files set `slices/horizontal` to 4 (it is 2: the new strip has four layers). Take the entries of `desert_plants.json` into `data/world3d/pieces/desert.json`.
3. In `desert_city.json` take out `de_cactus_tall_b` and `de_cactus_barrel_b` (the old second shapes) and add `de_agave` and `de_prickly_pear` to the kerb rows, the beds and the open sand. Delete the old GLBs and `desert_plants.py`.
4. `w3 import`, `git checkout project.godot`, `w3 test --jobs=2 "world3d,desert city"`, pictures by day, night and blocky.
5. Show him each plant beside its sheet, close up and in the street. Ask whether the look goes into all desert cities.

His palms (`Palm Tree - 1 first.glb`, `Palm Tree - 2 hq.glb` on `main`) and the skull stay; he said nothing against them. Made by `tools/world3d/pieces/desert.py`.

## 4. Garden tavern (his point 2, S3-14)

> "roof tiles could be slightly smaller but need to have a 3d look. Rotate the booth in top corner. Make sure for all seating that a npc can actually get to the seat."

### Version 5: what he saw
- 17 x 13, one floor, bread oven, bar, terrace with vines and lanterns. Commit 44828251 for the script; the baked set is in `assets/world3d/sets/tavern_garden/`, its plan in `data/world3d/sets/tavern_garden.json`. `"waits": true` keeps every town from taking it; `--samples=1` lets it stand.
- 51,591 triangles, 21,963 from outside, 8 parts, gate PASS (front plan only). Pictures in `parked/tavern_garden_v5/`.
- See it: `w3 shot a --set=tavern_garden --open=1 --hour=22`.

### Version 6: half done
The script `tools/world3d/sets/tavern_garden.py` is version 6. The set in the game folder is still version 5: a bake replaces it. Quick looks, not baked: `parked/tavern_garden_v6/look_*.jpg`. Its plan: `parked/tavern_garden_v6/tavern_garden.json`.
- **Roof:** hollow round clay tiles laid as on the sandstone houses, 0.405 wide instead of 0.54, ragged ends at the eaves, ridge caps.
- **Booth:** in the top corner it opens to the room (south). The oven moved 0.76 east.
- **Seats:** 44, of them 16 outside; on the plan every one has a free way from the street door (`python3 seats.py <plan json>` prints each). The long terrace table has a free row on both sides. **Not done:** walking an NPC to each in the running game, which is what he asked for.
- **Reused:** barrels, crates, sacks, benches, bread, basket, jug, cooking pot now come from finished models. `/mnt/project-files/world3d/decor_catalogue` (made by the rooms thread) lists 325 more.
- **Weight:** about 58,250 triangles of 60,000, about 25,800 from outside. The gate's limit is 22,000; `GUIDE.md` 6.3 allows 30,000 for a hall of stone, and the gate doesn't know that.
- **Where it stopped:** the full bake was started at 14:04 UTC and cut off. Just before, the work was on the light map: the gate wants 35% of it filled, and the helper was trying seeds with `map_fill.py`. No result is known.

### Next steps
1. `python3 tools/world3d/build_set.py tavern_garden --plan=front --bake --data --no-import` (about 14 minutes, run it detached). Then the script itself with `--clean`, then `w3 import`, then `check_set.py tavern_garden`. If the light map is under 35%, try another seed or put small parts into fewer pieces.
2. Walk an NPC to every seat (`tests/test_w3_seats.gd` shows how for `tavern_hearth`; make the test run over all sets with seats). His note says "all seating": inn, villa and furnished rooms too.
3. Pictures closed and open, day and night, the roof near, the corner booth, people on all seats (`guests.gd`). Show him version 6 and wait.
4. After his yes: the back plan; the size 17 x 13 for a tavern in `sizes_v9` of `data/settlements.json` (without it the test "lots are big enough" fails once `waits` is gone); a rule for open cells, because `Building.hidden_indoors` hides guests on the terrace while the house is closed.

The other two taverns of S3-14 (`tavern_cellar`, `tavern_gallery`) are not started. Not asked yet: whether they have one floor too.

## 5. Tests

- 27 passed, 0 failed on the last state ("lots are big enough, set, desert city, seat, floats"). `w3 test` prints CHECK FAILED for leaks at closing; go by "N passed, 0 failed".
- The whole `world3d` group last ran at 07:50 UTC: 120 passed, 2 failed. One was the tavern's lot, now kept out by `waits`; the other a smithy without a smelter, mended by 60caf455 as its thread says.
- Not run: the whole suite. Nothing here was tried on a phone.

## 6. Questions for him

1. After the new plants: does the desert look go into all desert cities?
2. The terrace has no gate of its own to the street. Should it?
