## Paused 2026-12-24 (evening; 05:28 UTC on 2026-12-25)

Owner: "Pause work and update tracking document". **Build nothing until the owner says to go on.** This part is written by hand in `PAUSED.md` and shown here by `board.py`; delete that file when work goes on.

**Where it stands:** 149 tasks: 44 done, 11 half done, 94 not begun. Stage 1 is finished (23 of 23). Stage 2: 21 of 42 done.

**Since then, alone in the main channel, at the owner's word ("You work solo from now on"):** the market stalls are done: empty, full, without a roof, and the hero's own with flags (`tools/world3d/pieces/stalls.py`); `st_stall_c_full` is no longer used in the game. The remaining townsfolk (S2-13) are made too: all 43 looks of `data/looks.json` with `tools/world3d/crowd.sh`, at the owner for a look; `tools/world3d/folk_look.gd` pictures them. Everything else stays paused.

### Finished

- **Stage 1:** the tavern (one floor, inside approved, must stay exactly as it is), all 91 of the owner's models light enough for the phone, sets, light, hours, quality steps, the lab app.
- **Stage 2, in the running game's 3D view (off by default):** town paving, grass tile, curb, timber houses in fine relief with doors and windows, smithies and stores with their stations, daylight and night, walking in, roofs that open, block size, picture memory 349 MB on the owner's phone (limit 400).
- **Tests:** the whole suite passed 421 of 422 at 05:25 UTC; "foraging: plants are repeatable" fails on `main` too. What was pushed after 05:08 UTC (S2-32's last faces and the insides of kit houses, S2-37's trees and street things in the game) has **not** been through the whole suite.

### Half done

"Parked" is the project's shared folder, `world3d/parked/<task>/`: a patch and a `README.md` that says how to go on. All first patches were checked against today's `world3d` and still apply; nothing of them is on GitHub.

| Task | Who | What is there | Parked | Next step |
|---|---|---|---|---|
| S2-16 Things over the world | helper-houses | Names, bars, words and spells follow the 3D heads; the approved tavern stands in the town. Four new tests pass | S2-16 | Patch, whole suite, a fishing picture, push |
| S2-39 The kit's look | helper-kit | Timber set pushed. Fieldstone house, round two with its thatch, made but not tested, **not shown yet** | S2-39 | Finish the corner stone, new picture, owner's yes; then log, sandstone, adobe, castle stone, one sample each |
| S2-29 Trees | helper-trees | The oak shown to the owner is pushed. The polished one gets 7 of 10 from reviewers, the goal is 8, **not shown yet** | S2-29 (patch 1, then 2) | Taller uneven crown, softer sunlit leaves, calmer bark; review; show. No other tree before the yes |
| S2-38 Ground tiles | helper-ground | Paving and grass pushed. Dirt in two shades, raised grass edge, standing long grass made and shown | S2-38 | After the owner's answers: patch, import, tests, running game, push; then sand |
| S2-13 Townsfolk | helper-view | The blacksmith is in the game and shown | S2-13 (not run) | Skin and hair as in the old pictures, sitting; the other 13 after the yes |
| S2-11 Street things | helper-catalogue | Ten pieces pushed and shown | nothing | After the yes: the owner's other models, then the scripted ones, shop signs |
| S2-35 Doors and windows | helper-catalogue-b | All six styles pushed; timber seen by the owner | nothing | Judge them in each style's sample house (S2-39) |
| S2-32 Library | helper-tavern-b | All faces and the insides of kit houses pushed | nothing | A review, and the owner's yes to log, adobe and castle stone on their sample houses |
| S2-42 Smithy and store furnished | helper-tavern | Bellows, trough, coal, swords, ladder written, not run | S2-42 | Two numbers into the test, tests, `check_house.py --layout=9`, review, push |
| S2-37 The corner | helper-light | Trees and street things stand in the running game; a corner set by hand, `--corner=1`, **not shown yet** | S2-37 (not run) | After the oak's yes: six pictures, review, show |
| S2-40 Room on the phone | helper-view | One frame brake instead of two, and the phone test, pushed | nothing | The figures from the owner's phone, then cut what costs most |

S2-21 (quality steps in the game) is not claimed, but a first script for it lies in `parked/S2-21`, never run.

### Waits for the owner

1. **Longer grass with the raised edge:** put it in?
2. **Soil:** light tan or dark brown? (Suggested: light tan)
3. **Street things:** shall the rest look like the stall, well and barrels?
4. **Townsfolk:** shall the other 13 be made like the blacksmith?
5. **Phone:** one run of "Find out (4 min)" in the lab app, then Copy.

Comes to them later: the fieldstone house, the polished oak, the corner. Before stage 3: one floor for the other taverns and inns too?

### Order when work goes on

1. The whole suite on `world3d` as it is, because the last pushes have not been through it.
2. S2-16 (S2-21 waits for its files), then S2-42.
3. What the owner answered: S2-38, S2-11, S2-13, S2-40.
4. To show: S2-39 fieldstone, S2-29 oak. With the oak's yes S2-37, the corner.
5. Then S2-21, S2-34, S2-05, S2-17, S2-19, S2-36, and the test street S2-18, S2-20, S2-22, S2-23.

Each helper keeps its claim. If one is gone: `w3 release <task>`, claim it under a new name, read the last note (`w3 show <task>`) and the README in its parked folder.

### The owner's words of 2026-12-24, in order

- Homes: "A mix". Smooth or blocky: "3", then "Make it a slider".
- "Feel free to enlist more helpers for this work. Just ensure you create a simplified start to plan so they don't need to reread everything and download everything unless irs necessary"
- "Keep only oak, birch, hedge and bush. Add pine instead of cyprus, and willow instead of linden. All trees need much more work"
- "Buildings with bricks seem to have random lines for the brick outlines that don't look correct. I want actual 3d bricks that are combined into walls"
- "I liked the paved ground tiles from the existing game. I don't want any other paving currently. I would like to see each ground tile as they are created. So far the trees are very low quality, I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur."
- "Also find the stairs from the previous building kit and recreate that look." "In general the previous kit had a good look to them, they just weren't 3d"
- "Stairs approved. Paving approve, make sure there is a curb along town roads"
- "1 yes, 2 yes, 3 fine relief": the grass tile, the curb along all town roads, the houses' finish
- "Another polishing pass on the oak"
- On the dirt tiles: "Change the dirt", then "Color only. I want grass to look like it has more height than the dirt, it would add depth", then "Also note how my current grass has height and patches of longer grass."
- "Pause work and update tracking document"

They also asked for a short update every hour while work runs; it is switched off for the pause and goes on with the work.

What they mean for the work stands in `GUIDE.md` section 1.

---
