# 3D world rebuild: hand-over of 29 December 2026

Newer than `../2026-12-27/HANDOVER.md`; that one stays true for everything not named here. Branch `world3d`. Tasks: `../../BOARD.md`.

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
| Joints of floors and flat stone roofs without dots | `kit_house.gd`, `tools/world3d/kit/calm_bricks.py` | the patch runs once per bake |

## New words in a room plan

`lengthwise` (beds in rows), `around` (a ring round a piece), `row_twice` (a second line of tables), `biggest` (that room gets the largest place), `instead` and `once` (which rooms a type swaps or has a single time), `hall_full` (a hall that is furnished even without its stations). A castle's cells and barracks room became a storeroom and an armoury: no script asks for the old names, quests must not either.

## What comes next, in this order

1. Read the owner's answers on the review page. A yes: push that piece. A no: the owner's words open the next version.
2. After a yes to the crypt samples: the other 34 `cr_*` pieces the same way (`data/world3d/pieces/crypt.json`).
3. Castle: columns or inner walls in the great hall. City square: lamps under the fountain's rim, stalls closed at night.
4. The rest of phase 3 on the board: S3-09, 14, 15 (`inn_coach` version 5 waits, `inn_corner` not begun), 16, 17 (villa version 6 half done), then the closing tasks S3-33 to 35.
5. Phases 4 and 5.
6. Speed, then the phone app.

## Known faults, not fixed

- "The houses of the town stand" fails right after "a name does not hang over the roof" (`--pick=542,543`). "Startup stays within budget" fails when run alone.
- Over 180,000 triangles: graveyard, rails in the mine without a light version, streets at dusk, corn and cabbage fields, one village square of three.
- Climbing plants show through inside walls when a house is cut open. Mine lamps without a drawn torch on low walls. Windows of the windmill are dark at night. About a second of road search after a long jump.
- Sets `inn_coach` and `villa_terrace` show wrong pictures on hay bales, trough and wood pile until they are baked again.
- 5 of 31 homes have the bed in their one open room; 2 of 12 in world 7 have no cabinet that faces south-west.

## Still unanswered by the owner

Snow caps on mountains (S5-07), the six outdoor models, the low walls round opened buildings.
