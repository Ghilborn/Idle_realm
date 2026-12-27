# Villa (S3-17), timber house shapes and the two roof faults (S2-34)

Written 2026-12-27, evening (UTC), for branch `world3d`. For somebody who has seen nothing of it. Words in quotation marks are the owner's.
Pictures and the small tools named below lie beside this file in `villa_and_house_shapes/` (the handover folder is not imported by Godot).

## 1. At a glance

| Piece | State | Commit | Switch |
|---|---|---|---|
| Roof gap and stray beam, all house styles | Done, in the game | `3cc24bdc` | always on |
| Shapes on timber houses (overhang, bay, outside chimney, steps, attic windows, braces, rafter ends) | Done, in the game. Approved as version 5 | `68673dfb` | on; `--shapes=0` leaves them out |
| Villa with a street terrace, version 5 | Finished and baked, waits outside the towns | "S3-17: The sample villa ... version 5" (`de64b94`) | off: `"waits": true` in its json. `--samples=1 --layout=9` lets it stand |
| Raised terrace, steps that are walked up | Done, with a test | `0d5576d` | comes with the set |
| Villa, version 6: better furniture | **Half done.** The script stands, a quick picture was looked at, nothing is baked | "S3-17: The villa's better furniture, unfinished ..." | nothing to switch: the game still shows version 5 |

The 3D view itself is switched on with `--view3d=1` in every command below.

## 2. The owner's decisions

- On the faults and shapes: "Yes start on timber faults", then "so yes go ahead" to new shapes on the timber houses and both faults mended everywhere.
- On the villa (point 14 of his list of 27 December): "Villa looks good except for the low quality of decorations and furniture. Again make sure you are reusing assets where possible. There should be an extensive interior decorations kit to pull from and use. Rehue, resize etc to fit each theme."
- From the same list, applied to the villa too: "I don't want half walls", "it looks like you again created low poly versions of assets instead of using existing higher quality ones", "Make sure for all seating that a npc can actually get to the seat", lamps not "too white/bright" in the middle.
- Hard rule: "no work past v5 without getting my feedback or approval". His point 14 is that feedback, for ONE new version of the villa: version 6. Show it before any version 7.
- The version with the door at the back (for houses north or west of a street) waits until he has seen version 6.

## 3. The two roof faults (done)

- **Gap:** where a wing's eave met the crease of the main roof, a plain slope end was laid and one could look under the slates. Now a "valley end" piece with a lead strip lies there (`KitHouse._crease_at_gable`, `eave_beside`; pieces from `tools/world3d/kit/old_pieces.py`).
- **Beam:** the board under a gable's edge ran 0.255 too far and stuck out behind the corner post. It is cut at the post.
- Counted over 351 planned houses of worlds 1, 7 and 9: gap 22 before, 0 now; beam 269 before, 0 now. 35 boards are left long on purpose, where another roof goes on.
- Side effect: the shadow under every such board is one clean band now.
- Test: `tests/test_w3_houses.gd`. Pictures: `roof_gap_before_after.jpg`, `stray_beam_before_after.jpg`.

## 4. Shapes on timber houses (done)

- Code `scripts/world3d/house_shapes.gd`, shares and limits `data/world3d/kit/shapes.json`, models `tools/world3d/kit/shapes.py`, test `tests/test_w3_house_shapes.gd`. Each house's own dice decide; a shape is laid only where nothing stands in its way. The player's own houses (`home_*`) get none.
- Of 169 timber houses (three cities each in worlds 1, 7, 9): overhang 60, bay 54, outside chimney 17, steps 58, attic windows 46, braces 14, rafter ends 104; 15 houses have none.
- **Weight at Medium** (limits 180,000 triangles and 120 draws), heaviest street, seed 7, cell 57,-24: 182,231 without the shapes and 187,222 with them by day; 184,882 and 189,873 by night; 134 to 141 draws. It was over before the shapes. Later work (S2-22, `b00b308`) took 8,000 to 10,000 triangles off streets; **this street has not been measured again since.**
- Picture: `timber_street_before_after_1080x1920.jpg`.
- Not tried: a phone, an old save in the 3D view, a door leaf that opens over the steps, the other quality steps.
- To do, small: run `python3 tools/world3d/kit_unseen.py` (needs numpy, about a minute). The shape models are not in `data/world3d/kit/unseen.json` yet, so opened houses draw them whole. It costs triangles, not looks.
- Seen, not mended: small dark specks on slate roofs (older than this work); in one opened house a wall plant seemed to show inside the room.
- Fieldstone and log houses have no such shapes. The board's S2-34 names all styles, so it stays open for them; begin with one sample and the owner's yes.

## 5. The villa

13 x 11 cells, two storeys: hall with a long laid table under a chandelier, kitchen, turning stair; upstairs library, gallery, two bedrooms; outside a terrace 0.56 over the street with a balustrade and steps.

### Version 5 (what the game shows)
- Files: `assets/world3d/sets/villa_terrace/`, `data/world3d/sets/villa_terrace.json`. Its script is `git show 0d5576d:tools/world3d/sets/villa_terrace.py` (or `git log` on that file, the commit before the one named unfinished).
- Own score 8 of 10, the garden tavern 8.5. `check_set.py villa_terrace`: GATE PASS on every line, front plan only.
- 40,805 triangles without the upper rooms (limit 60,000), 10,338 upstairs (15,000), 20,837 from outside (22,000), 7 parts from outside (8), 21 lamps in the json.
- `"waits": true` (read by `SetCatalogue.ids_for`) keeps a sample out of the towns of every layout. After the owner's yes take out `waits`, here and in the script. `"since": 9` then lets only new towns (layout 9) take it.
- With the villa allowed in, two tests failed: "what stands where in the new towns" (it has no back plan) and "a light plan shows one strong light in most views" (cause not found). With `waits` they pass. Expect them again on the day it is switched on.

### The raised terrace (done)
- `SetNode.raised()` reads `"raised"` of a set's json (0.1 if there is none). `"steps"` and `"steps_wide"` say how high feet stand on the way up; `SetNode.step_up` is asked by `World3DView.place_of`. Test: "a raised set is climbed by its steps", for streets to the south and to the east.
- Seen in the running game (seed 7, layout 9, front cell 40,-5): the terrace stands high, the hero climbs from 0 to 0.56 without a jump in the wrong place and walks in. That place lies behind the castle wall; take a villa of seed 1 for pictures.
- `tools/lab_low.gd` lifts the house by itself. It was written before `raised()` was read: check that nothing is lifted twice, else use the lab without it.

### Version 6 (half done)
Script `tools/world3d/sets/villa_terrace.py`. It runs and makes the whole house. **Architecture, roof, floors and chandelier are meant to stay as in version 5.** Only two quick Blender pictures were looked at: `villa_v6_unfinished_ground_floor.jpg` and `villa_v6_unfinished_upstairs.jpg`. They already look clearly better than version 5.

| In version 5, made new and too plain | In version 6 |
|---|---|
| White kitchen cupboards, grey plates | Two carved fronts of the owner's bar (`bar_straight`) with an oak top; bowls, jugs, basket |
| Sideboard | Carved bar fronts, marble top, brass candles, flowers, wine |
| Wardrobes | Built from the same carved panels |
| Bedroom doors like boards | The game's panelled door (`dr_panelled`) |
| Settles, stone bench, gallery bench | The carved bench of the owner's booth, cushions dyed |
| Kitchen table | The table of the owner's booth |
| Plain wall shelves | `shelf_bottles`, `shelf_herbs` |
| Barrel, crate, sacks | `st_barrel`, `st_crate`, `sack`, and `wood_pile` |
| Pot of the set kit | The kettle of the owner's `st_cooking_pot` |
| Host's armchairs, plain chairs | The owner's `chair`, a hand larger at the table's ends, stuffed seats |
| Goblets, candle stands, bread, fruit by script | `goblet`, `candles_brass`, `wine`, `bread`, `apples`, `cheese`, `flowers`, `basket`, `bowl`, `jug` |
| Wall lamps, sconce | The owner's `lantern_wall` |
| Desk, small tables upstairs | `st_scribe` as writing desk, `table_round` |
| Chest | The owner's `chest` at the foot of each bed |
| Beds all alike | The owner's `bed`, covers dyed |
| Wire chairs and small table outside | `table_round` and `chair` |
| Clipped balls and cones, plain urns | Small fruit trees in pots, fluted urns with roses |
| Vase on a pillar | `floor_light` |
| Half walls between the bedrooms | Full height at the back wall, sloping down towards the viewer |
| Plain rugs | Redrawn with a border, medallions and fringe |

Still made new: laid cloth and plates, cushions, washstand with mirror, rugs, urns, chandelier. The whole decor kit with pictures is in the shared catalogue of the rooms task (S3-19); its names that end in `_m` or begin with `fine_` are the good ones.

**Known faults of version 6 as it stands (from the script's own count and the pictures):**
1. "nobody reaches the seat bench at [0, 4]": the bench under the west window of the hall.
2. 22,502 triangles from outside, limit 22,000; 9 parts from outside, limit 8 (`base_m` is the new one).
3. Upstairs 14,790 of 15,000: nearly full. All else about 48,100 of 60,000.
4. A piece of the hall's furniture sinks 0.12 into the west wall near (1.0, 0.9, 5.8).
5. In the ground floor picture the bench on the terrace and the chandelier are very bright or crowded; the chandelier's middle still looks white. The black panels low on the bedrooms' walls look like holes.
6. The big grey beam across the upstairs picture is only the camera cutting through the roof's edge.

**Next steps, in order**
1. Mend the five faults. Look with `tools/make.sh`, then `tools/look.sh NAME PARTS x,h,z WIDE`, or `python3 tools/world3d/build_set.py villa_terrace --plan=front --quick`.
2. Bake: `tools/full.sh` (about 18 minutes on 4 cores; writes the json, cleans, imports). See that the new json still has `waits`, `since`, `raised`, `steps`, `steps_wide`.
3. `python3 tools/world3d/check_set.py villa_terrace` must print GATE PASS; then the blocky look (`--voxel=0.0625`).
4. In the running game: `bash tools/world3d/shot_game.sh OUT.png --layout=9 --samples=1 --seed=1 --hour=14,22 --cell=x,y`. `tools/climb.gd` (started like `shot_game.gd`, see `climb.sh`, whose path to it must be changed) finds the villa, asks the pathfinder for every seat and walks the hero up the steps. The seat part was written but **has never run to the end**: check its answers by hand once.
5. `w3 test world3d`, commit, push.
6. Pictures at 1080 x 1920: version 5 beside version 6, close-ups, day and night, in the running game. Show them with an honest score and wait for the owner.
7. After his yes: back plan (door to the north), take out `waits`, the two tests of layout 9, then the villas `villa_court` and `villa_tower` of S3-17, one sample at a time.

## 6. Tests

- On the commit with the raised terrace: `w3 test world3d` 141 passed, 0 failed. (It prints "CHECK FAILED" after that because of objects left over at exit; that is normal.)
- Not run: the whole suite (`check.ps1 -Full`), an Android build, anything on a phone.

## 7. Good to know

- "Illegal instruction" when the game draws in the cloud: a shader cache from a machine with another processor. Move `~/.cache/mesa_shader_cache` away.
- `numbers.res` is never merged by hand: `w3 godot --headless --script res://tools/world3d/kit_numbers.gd` makes it anew.
- After every start of Godot: `git checkout -q -- project.godot`.
- Kerbs that were missing after a far jump, seen during this work, were mended by S2-41 (`b00b308`).

## 8. Open questions for the owner

None now. The next one comes with the pictures of version 6: may this villa go into the new towns?
