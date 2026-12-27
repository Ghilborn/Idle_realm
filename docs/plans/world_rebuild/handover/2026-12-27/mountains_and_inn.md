# Mountains and coaching inn: state on 27 December 2026

Written when all work was paused, for somebody who has seen nothing. It covers points 8 (coaching inn) and 9 (mountains) of the owner's notes of this morning. Words in quotation marks are the owner's. Paths are from the root of the repository. Pictures, small tools and the Colab pictures lie in `mountains_and_inn/` beside this page.

## In short

| Piece | State | Commit | Switched on by |
|---|---|---|---|
| Mountains, version 6: one small section | **Approved.** Not spread, not solid | `7e6a024b` | `--mountains3d=6` |
| Mountains, version 5 | Turned down. Stays off; its placing code is the base for spreading version 6 | `ded8c472` | `--mountains3d=1` |
| Coaching inn `inn_coach`, version 5 | Shown, sent back with notes. Whole set is in the repository, off | `85ca13dd` (script first: `d95a2d22`) | `--samples=1` in a town of layout version 9, or in the lab |
| Coaching inn, version 6 | **Not begun as a build.** Horse, wagon and weight were measured, nothing was changed. The numbers are below | - | - |
| Second inn `inn_corner` | Not started | - | - |
| Four pictures for the owner's Colab | Ready, never run. Not needed since the approval | with this page | - |

Nothing of this work is only in a clone, a branch, a patch or a project folder any more.

## 1. Mountains (board S5-07)

### What the owner decided
- 26 December: "I want more jagged mountains, not plateaus with grass. More something like this reference art." The picture is `reference/9_mountains.png`.
- Version 5: "Mountains look ai generated. The rocks and peaks all appear to blend together. This needs serious rework".
- 27 December, version 6: "Mountains look good for now. Approved."

He was told version 6 scored 5 of 10 and that its rocks look soft. He approved it with that. "For now" may mean that he wants more later: keep the look, don't remake the pieces without asking.

### What version 6 is
Separate rocks with gaps between them, set by hand in a ring round a small meadow, with dark spruces.

| Piece (`assets/world3d/pieces/`) | Triangles near / far | Width x height x depth, units |
|---|---|---|
| `mk_peak_a` | 2,343 / 552 | 12.3 x 14.3 x 10.7 |
| `mk_buttress_a` | 2,106 / 413 | 9.1 x 10.1 x 10.5 |
| `mk_buttress_b` | 2,101 / 436 | 9.0 x 12.2 x 9.7 |
| `mk_outcrop_a` | 1,440 / 296 | 5.7 x 4.5 x 5.4 |
| `mk_boulder_a` to `d` | 285, 285, 227, 189 / 46, 47, 38, 31 | 2.1 down to 0.7 wide |
| `mk_rubble_a` | 261 / 45 | 2.0 wide |
| `tr_spruce_a` | 2,398 / 660 | - |

- Maker: `tools/world3d/pieces/rock_kit.py`; the spruce is `spruce()` in `trees_town.py`. The boulders start from single stones of the owner's rock piles. He has no cliff and no spruce model (every branch and the project files were searched by name).
- Drawing: `scripts/world3d/rock_section.gd`, `shaders/world3d/rock_kit.gdshader`, arrangement in `data/world3d/rock_section.json`, sizes in `mk_kit.json`.
- **The backs are open.** A rock may be turned by 20 degrees at most from facing the camera; a test holds this. Two shared pictures of 2048 and one grain picture of 1024.

### See it
`-- --view3d=1 --mountains3d=6 --seed=4242 --cell=875,-95` after the game's command. A picture with its cost:
`bash tools/world3d/shot_game.sh /tmp/m.png --seed=4242 --cell=875,-95 --mountains3d=6 --hour=14` (`--rockgrey=1`: rocks in plain grey).

### Measured at Medium, HUD off (limit 180,000 triangles, 120 draws)

| View | Triangles | Draws |
|---|---|---|
| Version 6, day | 160,553 | 107 |
| Version 6, night | 166,659 | 117 |
| Same place without it | 153,771 | 74 |
| Version 6, zoomed out (`--zoom=0.5`) | 245,262 | 167 |
| Same, without it | 274,412 | 132 |

The section also takes away trees and grass that stood there, so the difference is not its own cost. Reckoned, not measured: a whole mountain picture zoomed out costs about 55,000 triangles and 30 to 40 draws in far meshes and shadows. Draws are the tighter limit.
The mine view at 736,57 had 247,640 and 115 without any mountain on 27 December, before later changes to trees and streets: it was over on triangles by itself. Measure it again first.

### Known faults of version 6
Shapes a little swollen; hair-like smears on some shoulders; a few pure black gaps; rock meets grass in a bare line in places; spruces greener than in the reference; zoomed out, meadow shows behind the rocks at the upper corners. The beige rock of the mine and cave mouths doesn't match the grey. The mouths belong to the agent on `agent/underground`.

### What stands in the way of switching it on
1. **It is one hand-set place in an open meadow.** The game doesn't know these rocks, so the hero walks through them.
2. The game's own mountains are the cells `Tile.ROCK`. They already stop everybody and are mined at their faces. So **solidity comes for nothing if every rock's foot stays on `Tile.ROCK` cells.**

### How I meant to spread it (nothing of this is begun)
1. **Take the placing of version 5, with the pieces of version 6.** `scripts/world3d/mountains_3d.gd` already has: how deep a cell lies in the rock (`_depth`), the climb of the ground under the rocks (`rise_at`), two staggered grids of sites (`_site`: crags inside, small things at the foot), the check that a foot stands on rock (`_stand`), loading by chunk, near and far meshes, shadows by far meshes, and the niche for mouths (`_in_niche`). Only its pieces, material and numbers (`data/world3d/mountains.json`) are version 5's.
   - Give `mk_kit.json` what `_stand` asks for: `high`, `wide`, `deep` and `hides` (the points that reach furthest up in the picture). `rock_kit.py` writes the file.
   - Limit the turn to 20 degrees; use mirroring, scale and `tall` for variety.
   - Wider spacing than version 5 and fewer pieces: these rocks are two to three times as big, and the gaps between them are what the owner approved. Order from the meadow inwards: rubble and boulders, outcrops, buttresses, peaks.
   - Drop the ledges with turf. The ground between the rocks is dark rock.
2. **Nothing hides ground where somebody walks:** `allowed()` keeps each crest under the camera's line from the mountain's far edge. The test "no crag, spur or stone hides open ground" does this for version 5; run it on the new pieces. A narrow mountain can carry no tall peak because of this.
3. **Solid:** feet on `Tile.ROCK` only. Boulders out in the meadow either stay under knee height or need their cells blocked (then `NavGrid.of(gen).invalidate(rect)`, see `CLAUDE.md`). I would keep them on rock cells first.
4. **Mines and caves:** keep the niche, then check on foot, by a path search, that every mouth can be reached (extend `tests/test_w3_mountains.gd`, "every cave and mine opens in a mountainside"). Look at the mine 736,57 and a cave of seed 4242.
5. **Mining:** `refresh()` clears and rebuilds a chunk when a rock is mined away. Try it with a hero at work: ore faces must stay reachable and visible.
6. **Weight:** measure at 776,-59 (mountain foot), 736,57 (mine), a wide range, and zoomed out, day and night, each beside the same view with the mountains off.
7. **Then** make it the default (`wanted()` in both classes), remove the hand-set section, and show the owner a 1080 x 1920 picture from the running game beside his reference. Desert mountains need a sandstone tint; ask before switching those on.

This spreads an approved look, so I would not count it as version 7. If the pieces themselves change, that is version 7 and needs his word first.

### Not tested
A phone, frame rate, loading time, walking along it, other hours than 14 and 22, weather, desert, other seeds, the change from near to far while zooming.

## 2. Coaching inn (board S3-15)

### What the owner said about version 5
> "The wagon feels small. A horse should be able to got in stirrups and pull it. Then make sure the coaching inn entrance size would allow it to enter."

"Stirrups" is read as the shafts. He also accepted one more version for the weight and the dark yard. From his other points of the same morning these hold here too: every seat must be reachable, no low walls inside rooms, no plain copies of things that exist in better quality, things placed with sense.

### What version 5 is
18 x 13 cells. Stone ground floor, timber upper floor that is only an outside, one floor to walk in. Taproom, closed bar, kitchen, store room, reception desk, two guest rooms with the owner's bed, a yard with his wagon behind two arches. Score 7.5 of 10 (its maker: 7).

Files: `tools/world3d/sets/inn_coach.py` (the source), `data/world3d/sets/inn_coach.json` (written by it; `"since": 9` keeps it out of today's towns, `"waits": true` out of every town until the yes), `assets/world3d/sets/inn_coach/`, `tests/test_w3_inn.gd`.

### See it
- Lab: `w3 shot inn --set=inn_coach --open=1 --hour=22` writes `/tmp/inn.png`; without `--open=1` closed.
- In a town: layout version 9 with `--samples=1`, `--start=inn`. After the yes: take `S.info['waits']` out of the script and the line out of the json.
- With a horse beside it: `mountains_and_inn/tools/lab_with_horse.gd` (options at its top; copy it out of `docs/` first, Godot ignores that folder). It was written just before the pause and never proven.

### Measured for version 6
**The game's horse** (`assets/hero3d/horse/horse.glb`, standing, in units, by `tools/measure_horse.gd`):

| Breed | Length with tail | Width | Height |
|---|---|---|---|
| Pony | 2.60 | 0.49 | 1.70 |
| Riding horse | 2.92 | 0.55 | 1.90 |
| Destrier | 3.23 | 0.61 | 2.11 |

Destrier: belly from 0.88 up, elbow at 0.95, chest bone at 1.42. The lab scales its actors slightly (a factor of 1.055 stands in `lab_with_horse.gd`): check the horse against the hero in the running game before you trust the last centimetres.

**The owner's wagon** (`wagon_empty`, 6,000 triangles, one piece, by `tools/measure_wagon.py`), at its present size: 4.00 long, 1.43 wide, 2.25 high with its cover. The body takes about 2.4 of the length, the shafts 1.6.
- **The shafts are the fault.** They stand 0.56 apart on the outside, narrower than the destrier (0.61), and slope from 0.39 down to 0.08 above the ground, while a horse needs them at about 0.95.

**The street arch now:** 3.44 wide, 1.36 to its spring and 2.72 at the crown. The upper floor lies over it at 3.2.

### How I meant to build version 6 (reckoned, not tried)
1. **Wagon** about 1.25 to 1.3 times as big: 1.8 to 1.9 wide, 2.8 to 2.9 high, a body of about 3.1. **Shafts made anew from his own geometry**, not scaled with the rest: about 0.75 apart inside, 0.95 high at the horse, about 2.3 long, held up by a prop when no horse stands there. Horse and wagon together are then about 6 long.
2. **Arch:** the width is enough (1.9 of wagon plus 0.35 on each side). The height is not: the crown must rise to about 3.2 or more, and the curve must clear the cover at its sides. So the wing's upper floor has to go up by about half a unit, or the arch becomes flatter and squarer. Try the second first; it leaves the house's lines alone.
3. **Test:** move the box of horse and wagon from the street through the arch to its place, and find no wall, pier, lamp, post or gallery in it. The yard's inside is about 5 x 9 cells, so it goes straight in; turning round is not possible in it. Say so to the owner.
4. **Seats:** `tests/test_w3_inn.gd` checks a way to every seat on all four sides. Make it ask for a free neighbouring cell too, and turn any booth that opens to a wall.
5. **Decoration:** go through every scripted thing (high settle, trunks, hat box, key board, map, runner, crockery shelf, small table, armchair, low settle, barrels, crates, sacks, lanterns, cloaks) with the decor list and its "do not use, use instead" table (`rooms_and_decor.md`). Replace what has a better one.
6. **Half walls:** guest rooms and kitchen have waist-high partitions. The owner turned these down for the rooms. Full walls to the north and west, posts or nothing where the camera looks in.
7. **Faults to mend:** yard lamp doesn't glow; front half of the taproom sparse and dark; thin wooden slivers through the low stone wall; stubs of the arch's piers like loose blocks when open; first guest room hidden behind the high settle; trough sunk into the yard wall; open street door of the back plan an empty frame; grey floor flat by day; dark blotches on the plaster.
8. Bake both plans, run the gate, take pictures closed and open, day and night, and show it. One version, then stop.

### Weight of version 5

| | Front plan | Back plan | Limit |
|---|---|---|---|
| Triangles | 52,966 | 51,153 | 60,000 |
| From outside | 21,143 | 20,333 | 22,000 |
| Parts from outside | 8 | 7 | 8 |

In a town of layout version 9 at Medium, night, HUD off (limit 180,000 and 120):

| When | Outside | Inside |
|---|---|---|
| First count, seed 1 | 176,938 / 131 | 204,480 to 211,990 / 144 to 149 |
| Second count, after lighter streets came in | 151,559 / 128 (seed 1) | 172,654 / 125 (seed 7) |

So the triangles now fit in these two views, and the **draws** are what is left. By layer, inside, second count: finished buildings 55 draws and 93,546 triangles, people 42 and 61,442, street things 12 and 17,190, ground 7. Outside: street things 37 and 46,155, people 34 and 23,394, buildings 30 and 66,163. The share is found by hiding one layer at a time and is off by up to about 6,000 triangles.

### Gate and tests
- `check_set.py inn_coach`: every line passes but one in each plan, **"front row booth at [11, 10]"**. The booth stands in the house's own front corner, which the owner's rule allows; the gate only knows the corners of the whole lot, and the yard lies beyond. Teach the gate about yards, or move the booth.
- Tests on `c238ba49`, 27 December: mountains 14 passed, inn and rooms 4 passed, none failed. The last whole run of the 3D tests with both pieces: 141 passed, 0 failed (before the villa and the decor models came in). "CHECK FAILED" after "0 failed" comes from lines about leaked resources when Godot closes; it does so without this work too.
- **With the inn standing in a town (`--samples=1`, or without its `waits`), the light plan's test fails in seed 7:** no room for the light of a door at 120,94. It belongs to the next round of the light plan (point 6).
- The whole test suite was not run.

### Not tested
A phone, the game by day, the blocky look in the running game, patrons walking to their seats, the wagon with a horse.

## 3. The Colab pictures
`mountains_and_inn/colab_inputs_mountain/`: cliff, outcrop, boulder and spruce, cut from the owner's reference, 1024 x 1024 with a clear background, with `STEPS.md`. They were made when version 6 seemed too weak. Nothing waits on them. If the owner ever wants sharper rocks, this is the way I would suggest: rock shaped by script came out like wax (version 5), like crystals (first shapes of version 6) and a little like dough (version 6).

## 4. Next steps, in order
1. Inn version 6 as in section 2, then show it.
2. Mountains: placing of version 5 with the pieces of version 6, then solid feet, mouths, mining, weight.
3. Switch the mountains on and show a picture from the running game.
4. After the yes to the inn: take its `waits` off for towns of layout version 9, then `inn_corner`.

## 5. Questions for the owner
1. May the desert's mountains have the same rocks in sandstone colours?
2. Should the mine and cave mouths become grey like the mountains? Their rock is another agent's.
3. Is it enough that the wagon drives straight into the yard, or must it be able to turn round there?

## 6. The pictures here
`mountain_v6_*` (approved), `mountain_v5_mine` (turned down; shows how the mine sits in its niche), `inn_coach_v5_*` (what the owner judged).
