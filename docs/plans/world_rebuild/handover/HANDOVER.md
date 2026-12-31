> **History.** The newest hand-over is named at the top of `docs/plans/world_rebuild/START.md`. Do not start from it.

# World rebuild: handover to a new coordinator

Written 2026-12-26, 13:45 (UTC-7), for branch `world3d` at `1743aac`. It records where the work stands and what the owner has said since the last rows in `GUIDE.md` section 1. Where this page and an older document differ on a decision of 25 or 26 December, this page is the newer one. Words in quotation marks are the owner's.

## 1. What is where

| What | Where |
|---|---|
| All finished work of the rebuild | branch `world3d`. Never push to `main`, never by force, no pull requests |
| Insides of caves and mines, crypts, graveyards (another agent's work) | branch `agent/underground` at `389abbc`, its log in `docs/plans/world_rebuild/handover/underground/HANDOVER.md` on that branch. **Not merged** |
| Plan, board, rules | `docs/plans/world_rebuild/`: `START.md`, `GUIDE.md`, `BOARD.md` (made by `board.py`), `HELPER.md`, `stages/` |
| Unfinished work that is in no build | `docs/plans/world_rebuild/handover/parked/`, each folder with a README |
| The owner's reference art of 25 December | `docs/plans/world_rebuild/handover/references/` |
| Latest pictures shown to the owner | `docs/plans/world_rebuild/handover/pictures/` |
| The owner's own models | `3d assets/Google Colab Assets/Outputs/` (`MODELS.md` lists the first 91) |

`main` has commits that came after the last merge into `world3d` (S2-24 took `da298b7`): among them weapons in four tiers (`02de516`), the remaining Colab models, mushroom trees and palms. Check with `git log origin/world3d..origin/main` on a full clone.

A fix for the hero's sliding feet (walk and run) was made on the owner's PC in a separate session. When this was written it was only a local commit there, on no branch on GitHub. Ask the owner.

## 2. State of the work

**Approved by the owner and in the game (3D view):**
- Tavern `tavern_hearth`, inside and out. Its inside stays exactly as approved.
- Hills, ledges, sea, beaches, swamp with glowing mushrooms, bog huts, dark brown soil.
- Town paving, grass, curbs along town roads, flower beds in towns and villages.
- Timber, fieldstone and log houses, straw and slate roofs, doors and windows. Doors and porches stay clear (one rule, one test).
- Oak, birch, pine, willow, bushes.
- All street things (S2-11): "All street assets approved" (26 December). The owner's own fences, chest that opens, mine cart, dirt pile, rock piles, support beam, street light.
- Townsfolk look: "Happy with them".

**Shown, waiting for the owner's answer.** Ask again only if the owner doesn't bring it up:
1. **Hedge** (S2-29): sample scored 7.5 of 10 by its maker. Question: finish in this look, with corners and gate gaps? Work in `parked/hedges`.
2. **Mountain** (S5-07): one sample, on `world3d`, drawn only with `--mountains3d=1`. A reviewer gave 6.5 of 10. Question: finish in this look, with the cave and mine mouths cut into the cliff? Known faults in section 4.
3. **Underground branch**: suggested to merge the caves (S5-10) and send mine fittings, crypts and graveyards back for another round. Not answered.
4. **Transparency circle** round the hero (radius about 4.5 units), shown 25 December. Not answered.
5. **One phone run** of "Find out (4 min)" in the lab (S2-40), for the speed figures. The owner also said: "We already did a speed test recently. Just continue working on phase 2". Don't press for it.

**Not started:** wealthy stone (sandstone), adobe and castle houses, one sample each (S2-39); then S2-34, S2-36, S2-05, S2-17 to S2-20, S2-22, S2-23. Stage 3 needs its own yes. Before stage 3, ask whether the other taverns and inns have one floor too.

## 3. What the owner has decided since 25 December

**Quality**
- "This needs to be a AAA game". "Make them AAA $100 worthy game assets" means quality, not buying assets.
- Every sample is looked at close up beside the owner's own models before it is shown. Aim: 8 of 10 from a fresh reviewer. At most two rounds, then show it with its honest score.
- One piece is made and shown first; nothing spreads before the yes.
- Look for the owner's own model, or an approved piece, before making anything new. A second pole lantern was made by mistake and taken out again.
- Pictures are 1080 x 1920. "Don't film it. Just move on with the work".

**World**
- "Rolling hills with some rocky ledges (max hero height)"; heights vary, "some up to house height", more round mountains. "Towns flat". The hero walks "Over every hill, slower uphill"; cliffs block.
- "There are no saves", so the land may change freely. If it is too heavy: "Allow 30 frames".
- Meadow flowers and rocks: "Only a few." Paths: "Use existing system."
- Swamp: "Dark and eerie, rotting.", glow "Mostly blue and green with some purple and amber", "Always dim and misty", "Mostly mushrooms, a few dead trees", "Lanterns, bog huts, portions of boardwalk."
- "I want hero moving through the world to create movement. Such as grass being pushed aside, ripples in water etc."
- Caves and mines open only against a mountain (checked at 87 places; the swamp grotto is the one exception). The rule in `pois.gd` is live.

**Towns**
- "I liked the paved ground tiles from the existing game. I don't want any other paving currently." "make sure there is a curb along town roads".
- "Lamposts need to be on a curb or against a wall, they shouldn't just be randomly in the middle of the street."
- "I want actual 3d bricks that are combined into walls."
- "Street signs were looking good, just do a quick polish": their design stays.
- The owner's Colab fences replace the scripted wood and iron ones.
- Rock debris stays out of the game. No pale rings round ore heaps. Ore yards stand on packed mud. The underground branch still uses rock debris inside mines: take it out when merging.
- "Leave cave mouth and mine mouth for now."

**Plants**
- "Keep only oak, birch, hedge and bush. Add pine instead of cyprus, and willow instead of linden." "I want visible leaves". Willow with "long hanging branches", pine with branches and needles, not sheets.

**Working**
- Several helpers at once are fine. Watch the plan's weekly usage and tell the owner when it runs short. For the week that ends Monday 28 December, 06:00: "Don't go past 96%". It stood at 93% when this was written.

## 4. Known faults and open ends

- **Mountain sample:** triangles and draws at Medium: cave view 176,000 and 72, mine view 234,000 and 100, wide view 471,000 and 144. The limit is 180,000 and 120, so it needs lighter far pieces. A gap and a dark slit near the cave, a smeared strip of grass and sooty undersides near the mine; the mouths' rock is browner and softer than the cliff. Not tried: night, weather, desert mountains, blocky look, mined rock. The board shows S5-07 as open because its claim waits for S4-14 and S4-08.
- **Groves** sit at 179,000 triangles at Medium, with nothing to spare. Never tried on a phone.
- **Shop signs** show only where a shop's door faces the camera.
- **Scores under 8** among the approved street things: ore heap, standing stone, net rack, wheelbarrow, washing line and gallows 6, fishing boat 5.5, low wall and bucket 6.5.
- **Tests.** Last whole suite: `a7e76b9`, 454 passed, 0 failed. Since then only the areas touched were run. **Run the whole suite first.** Known: "startup stays within budget" fails on a cold start (#232); "plants are repeatable"; `tests/test_w3_lamps.gd:150` can end the hero's torch test early in a whole run (cure: `is_instance_valid`); a partial clone fails tests that need art it didn't fetch.
- **Townsfolk (S2-13):** the first light body is in; skin and hair colours, sitting, walking speed and the other 13 looks are open. Untested patch in `parked/S2-13`.
- **Board:** several tasks are still claimed under helper names of the old coordinator (S2-11, S2-13, S2-29, S2-35, S2-37, S2-38, S2-39). S2-11 is approved and can be closed with `approve`. Read each last note, then `release` or carry on. Old notes that say PAUSED no longer pause anything.
- S2-38's note still asks about soil and long grass: both are settled, dark brown soil and standing grass are in the game.

## 5. Suggested order

1. Whole test suite on `world3d`, then tidy the board.
2. Get the owner's answers on hedge, mountain and the underground merge.
3. Merge `agent/underground` as answered. A trial merge at `1743aac` gave no conflicts in git; that says nothing about whether it runs. Three commits named HOOK add lines to `LAYERS` in `scripts/world3d/world_3d_view.gd`. Take out the rock debris, check it against the Medium limits, run the whole suite.
4. Finish the hedges.
5. Wealthy stone house, as a sample.
6. Mountains: lighter far pieces, the faults above, the mouths, then spread.
7. The rest of stage 2, up to the test street and the owner's look at it (S2-23).

## 6. Rules that are easy to break

- The repository is public: no names, mail addresses or personal paths in files or commits.
- Only one coordinator at a time. Helpers read `HELPER.md` and get one task each.
- Change `BOARD.md` and `board_state.json` only through `board.py` or `w3`.
- New art must look right smooth and blocky (`--voxel=0.0625`).
- Tell the owner plainly what wasn't tested or tried.
