# World rebuild: the project guide

This guide takes Idle Realm's world from flat 2D pictures to real 3D sets with film-like light, at the quality shown in the proposal (`index.html` in this folder). It is written for agents who did not take part in the planning. Follow it as written. Where it gives a number, a name or a formula, use it; do not work it out again.

**New here? Open `START.md` first.** It says which document and which sections you need for your work. Only the coordinator reads this guide from end to end.

---

## 1. What we are building

**The goal.** Every screen should look like a designed picture: one warm light that wins, cool darkness round it, real depth, things that move. The owner's words: a AAA game of 2027 that justifies $100, that also runs on a phone.

**The idea in five lines.**
1. The simulation stays: world generator, pathfinding, hero brain, economy, quests, saves, tests.
2. The picture is replaced: real 3D models under the same isometric camera, in Godot's Mobile renderer.
3. The expensive light is worked out in Blender beforehand, in separate layers (fires, sky, sun), and mixed live on the phone.
4. A mix (owner, 2026-12-25): taverns, inns, guilds, temple, castle and villas are designed sets that the generator places; homes, trades and all others are put together from new 3D kit pieces (section 12).
5. The generator plans light first: one bright focal point per view, then the buildings round it.

**Decided by the owner. Do not reopen these.**

| Date | Decision |
|---|---|
| 2026-12-23 | Real 3D sets with stored light. Realistic, painterly look like the tavern references |
| 2026-12-23 | A voxel look should be possible if it can be done; it is not a hard rule. It is a switch in the shader (section 5.2) |
| 2026-12-23 | Aim at the latest flagship phones and show cutting-edge graphics. Scale down for older phones where possible |
| 2026-12-23 | Building lots may change size. Today's are probably too small |
| 2026-12-23 | **The old building kit is abandoned** (changed on 2026-12-25: its look is the model again, see below). New models throughout. Nothing in the existing system or art may limit how good a building looks |
| 2026-12-23 | **The owner's TRELLIS models (furniture, stations, market, farm, graveyard, mine, desert and more) are used wherever possible** (`MODELS.md`) |
| 2026-12-23 | **Dropped buildings:** smelter, armoury, mason, cooper, miners' lodgings, baker, butcher, smokehouse, weaver, dyer, tanner, boat shed (`SETS.md` 3). Every smithy has its own smelter. Food and drink come from the provisioner and the taverns |
| 2026-12-23 | Open shop fronts, vines and flower boxes are allowed. This replaces the older rules against them in `CLAUDE.md` |
| 2026-12-23 | Eight house designs are enough for the ordinary cities |
| 2026-12-23 | **Desert cities:** eight new sets (four homes, villa, tavern, temple, covered market) and a desert outside for 27 others (`SETS.md`, The desert). Skins alone do not count as a desert building |
| 2026-12-23 | **Stage 1 builds the tavern two ways, as a finished building and from 3D kit pieces, and the owner compares both on the phone** (S1-20 to S1-22, section 12). Until that choice the plan stands as written, for finished buildings |
| 2026-12-23 | A finished game of 1.1 to 1.3 GB is fine (section 8.4) |
| 2026-12-23 | The owner makes the remaining hero models, outfits, the horse and the enemies. No task here models them |
| 2026-12-24 | **Stage 1 is approved.** Owner: "You are the coordinate, phase 1 approved." The branch `world3d` may be pushed to `origin` ("yes push to world3d"); `main` may not |
| 2026-12-24 | **The tavern's look is approved, and stage 2 with it, once the listed fixes are in.** Owner: "After making those listed fixes then, phase 2 is approved." The fixes: glow, bottles, bare floor, no dog, booths along the walls and tight in the corners, round and small tables in the middle, no casks in walls or loose boxes on the floor, a small store room in every tavern, a bar closed on all sides with a swinging counter-high door. A fresh reviewer found all of them in the pictures. The choice of S1-18 is still open, so the tasks of stage 2 that section 12 changes wait for it |
| 2026-12-24 | **The tavern's layout** follows the owner's own picture: seats by the fire, two long tables, a big round table, three tables with four chairs round the kitchen, a booth in each corner, the bar, kitchen and store room as they were |
| 2026-12-24 | **`tavern_hearth` has one floor for now.** Owner: "Just go with the single story for now. It's unlikely that the characters would ever go upstairs anyways." The outside stays, roof windows included. The finished guest rooms in the roof and their stair wait behind `--rooms` in `tools/world3d/sets/tavern_hearth.py`. Before stage 3 the coordinator asks whether the other taverns and inns, planned with upper floors in `SETS.md`, should have one floor too |
| 2026-12-29 | **No inns and no jewelers in new towns; taverns have the beds.** Owner: "Taverns should generally have 1-2 bedrooms as part of the layout and for taverns with an upstairs the upstairs will be the bedrooms." `tavern_hearth` has its three guest rooms in the roof again (this replaces the row above), reached by the turning stair in the back corner; `tavern_garden` gets a small wing with one or two bedrooms |
| 2026-12-25 | **S1-18: a mix.** Owner: "A mix", to the choice as it was put to them: "taverns, inns, guilds, temple, castle and villa are finished ones, and homes and shops come from the kit. About 900 to 1,050 MB". The plan was changed for it the same day (section 12) |
| 2026-12-25 | **Smooth to blocky is a slider in the settings.** Owner: first "3" (players choose in the settings, and every new building is checked in both styles), then "Make it a slider": the block size, far left smooth, further right blockier. It is apart from the character quality slider (S2-21). That it starts on smooth is our suggestion, told to the owner. People, animals and enemies stay smooth |
| 2026-12-25 | **The trees of the towns:** oak, birch, pine, willow, hedge and bush. Owner: "Keep only oak, birch, hedge and bush. Add pine instead of cyprus, and willow instead of linden. All trees need much more work". The oak is made first and shown (S2-29) |
| 2026-12-25 | **Walls are laid from real stones and bricks.** Owner: "Buildings with bricks seem to have random lines for the brick outlines that don't look correct. I want actual 3d bricks that are combined into walls". Holds for kit and finished buildings alike (section 6.2; S2-31, S2-39) |
| 2026-12-25 | **Outdoors looks like the previous building kit (kit v3), in real 3D.** Owner: "In general the previous kit had a good look to them, they just weren't 3d". "Also find the stairs from the previous building kit and recreate that look." This takes the place of the row of 2026-12-23 that gave the old kit up: its design, sizes and colours are the model now; its flat pictures are still not used |
| 2026-12-25 | **One paving: the existing game's.** Owner: "I liked the paved ground tiles from the existing game. I don't want any other paving currently." |
| 2026-12-25 | **Samples first.** Owner: "I would like to see each ground tile as they are created." The same goes for each kind of house piece, door and tree: one is made, the owner sees it, and nothing spreads before the yes (section 6.6) |
| 2026-12-25 | **Leaves can be seen one by one** at the game's normal zoom. Owner: "So far the trees are very low quality, I want visible leaves. This needs to be a AAA game and so far the world outside of the tavern looks very amateur." |
| 2026-12-25 | **Approved: the stairs of the old kit in real 3D** (S2-31, second pictures) **and the town paving** (S2-38). Owner: "Stairs approved. Paving approve, make sure there is a curb along town roads". The curb is S2-41 and holds for every town road |
| 2026-12-25 | **Approved: the grass tile** for lawns and meadows, **the curb** along all town roads, and **"fine relief" for all houses.** Owner: "1 yes, 2 yes, 3 fine relief", to the choice between one calm colour a piece (A) and the old kit's shapes and colours with modelled faces of stone, plaster and timber (B). Fine relief is B (S2-39) |
| 2026-12-25 | **Grass stands higher than dirt, and has patches of longer grass** as in the existing game. Owner, on the dirt tiles: "Color only. I want grass to look like it has more height than the dirt, it would add depth"; "Also note how my current grass has height and patches of longer grass." (S2-38). The oak gets another polishing pass before other trees start (S2-29) |
| 2026-12-25 | **The pause of 05:28 to 21:00 UTC is over.** Owner: "Just continue working on phase 2". No phone speed test is needed for it. "PAUSED" in a board note from before then no longer holds; the rest of the note does (what is done, what is open, the folder with the parked work, the next step) |
| 2026-12-25 | **The townsfolk of S2-13 are approved.** Owner: "Happy with them". **The other street things match the stall, well and barrels** (S2-11). Owner: "Yes, match them" |
| 2026-12-25 | **Not answered yet; the coordinator asks:** the raised edge and longer grass of S2-38, soil light tan or dark brown (light tan is suggested). To be shown before they spread: the fieldstone house (S2-39), the polished oak (S2-29), then the corner (S2-37) |
| 2026-12-27 | **The hedges are approved** as they stand in the game: version 3, solid, with gaps at roads. Owner: "Hedges approved". No more changes to them |
| 2026-12-27 | **No work past version 5 of anything without the owner's feedback or approval.** Owner: "Make that a hard rule" (`HELPER.md`) |
| 2026-12-27 | **The new sandstone houses go into the game** (version 5), and the lone gable is fixed on the other styles too, their look otherwise unchanged. Owner: "Yes, do both". Who plans which roofs: `KitHouse.JOINED`. The clay tiles are sandstone's; adobe keeps its old ones (`pantile_*`) |
| 2026-12-27 | **Desert cities:** sand ground, desert plants, houses of adobe and sandstone; fieldstone houses, castles and castle walls are the approved ones with the hue of sandstone (a tint, not copies). **Clay tile roofs stay, thatch becomes flat.** Owner: "Yes, sand, desert plants, adobe, sandstone and then fieldstone/castles/castle walls that are the same as normal ones but hued the same as sandstone", "For desert cities yes keep clay tile roofs and swap thatch for flat". It takes the place of "no pitched roof" in S5-36 and `SETS.md`. A sample street comes first; nothing changes in the game before the owner's yes |
| 2026-12-27 | **Nothing may float.** Owner: "Yes fix floating houses (and city walls, decorations, plants etc)" (`stages/stage_5.md`, S5-36; tests "nothing in a town floats" and "stand on the ground as it is drawn") |
| 2026-12-27 | **Stage 3 starts while finished work waits for the owner's approval**, with six helpers at most. Owner: "Limit it to 6. Keep working on those and then start with phase 3 while you wait for my approval on those". Its tasks no longer wait on the test street (S2-23), which comes after the approvals |
| 2026-12-27, evening | **Answers to the review page** (all of them, word for word, with what follows: `handover/2026-12-27/OWNER_ANSWERS.md`). The rows below are the ones that last |
| 2026-12-27 | **Approved:** light from the mushrooms; yards and gardens version 6 (their weight still has to come down); where the lights stand at night, version 7; the desert look for all desert cities; the look of the castle wall; the look of the doors |
| 2026-12-27 | **Castles have no turret, and castle roofs are all stone. Flat stone roofs are laid of bricks.** Owner: "I didn't approve castle roof, I don't like the turret and I want the roof all stone.", "Stone roof should be bricks not whatever that is" |
| 2026-12-27 | **Every counter looks like one continuous piece**, wherever one is used. Owner: "This goes for all uses of counters" |
| 2026-12-27 | **Rooms look like the owner's three pictures** (`handover/2026-12-27/reference/7_*.jpg`): full walls at the back and between rooms, only the outer walls toward the viewer cut low. No half walls inside. Full inside walls in all buildings: "Yes, everywhere" |
| 2026-12-27 | **The horse must fit between the wagon's shafts at its real size**, and the inn's arch must let that wagon in. Driving straight in is enough. The garden tavern's terrace gets no gate of its own |
| 2026-12-27 | **Desert mountains are the same rocks in sandstone colours. Mine and cave mouths turn grey and are built new.** Owner: "They need a full rebuild for new overhaul quality. Need to justify a $100 game" |
| 2026-12-27 | **Caves, mines, crypts and graveyards stay apart** on `agent/underground`: "No. Other agent is still working" |
| 2026-12-27 | **From `main` only the weapon tiers and the fix for the sliding feet come over.** No new trees, mushroom trees or plants |
| 2026-12-27, late | **Approved:** the garden tavern version 6 and the counters in the shops. City and castle walls are switched on. The mountains are version 6 everywhere, in sandstone in the desert ("All mountains should be v6"), and on |
| 2026-12-27 | **The coordinator makes all models.** Owner: "None. You do all". The order: walls first. A test build for the phone goes to GitHub "as private draft" |
| 2026-12-28 | **Underground is in `world3d`** ("Yes, bring it in"). Its fires keep the rules of the towns through `PlaceFires` (`scripts/world3d/place_fires.gd`): a lamp and its flame flicker together, solid things throw shadows, lanterns are out by day. No single pillars in crypts, no snow in the weather |
| 2026-12-28 | **Phase 2 is closed, and the speed work moves to the end.** Owner: "Yes, close phase 2 and move speed to the end". No phone speed run holds a task up before S5-26, which does all of it (S2-40, S2-22 and the phone part of S3-33). Triangles and draws of every new piece are still counted when it is made |
| 2026-12-28 | **No chapel in villages. Creatures (S4-12) are out of this plan.** Owner: "hold off on the creatures for phase 4. You can remove that. I'm going to be doing that as a separate project afterwards." Animals and enemies stay as they are until then. After that: finish phase 3 |
| 2026-12-29 | **Melee attack animations are out of this plan** (S5-22, S5-24). Owner: "Remove the melee attack animations from plan" |
| 2026-12-29 | **The corrupted oasis is set aside**, above ground and below (S5-14). Owner: "Let's stop work on the corrupted oasis. I am going to rethink that whole dungeon." The burnt version is parked on the local branch `w3-maw-parked` |
| 2026-12-29 | **No iron fences inside.** Cells of a jail have stone walls and a door; no railings in the rooms of a crypt |
| 2026-12-29 | **Every building is shown to the owner on its own**, every floor of it, before it spreads |
| 2026-12-29 | **New art goes on GitHub only after the owner's yes to it.** Owner: "From now on ask me again before you push new art" |
| 2026-12-29 | **Stages 4 and 5 may be worked on while stage 3 is open.** Owner: "Start a helper to work on phase 4 as well", "If you or the helper finish phase 3 & 4 tasks you can work on phase 5" |
| 2026-12-30 | **The buildings are the owner's and the building agent's.** Owner, to the coordinator: "You can also stop reading out to the building agent. I am managing them" |
| 2026-12-30 | **No polling while something renders.** Owner: "Make sure those helpers aren't polling during rendering, have them set zero token timers at 15 minute intervals for normal rendering and 30 minute for batch rendering. Usage is going too fast" (`HELPER.md`) |
| 2026-12-30 | **Rivers run downhill, with waterfalls, also out of mountains** (S4-07) |
| 2026-12-30 | **The speed work starts for what all towns share**, four parts of it (S5-26). Owner: "Yes, start on 1 to 4". The buildings' share and the phone test stay at the end |
| 2026-12-30 | **Twelve spells for now**, each with its own striking look (the owner's list word for word: `stages/stage_5.md`, S5-22) |
| 2026-12-31 | **Helpers may bake the approved buildings.** Owner, to the building agent: "create a task board so that other helpers can help you with the baking." Stage 6 of the board, guide `BAKING.md`. Their design stays the owner's and the building agent's |
| 2026-12-30 | **All buildings are approved**, with every further shape. Each type's first shape has doors to all sides; of further shapes: "Yes, front version only for the new shapes." Towns use finished sets for every type now (section 12) |
| 2026-12-30 | **The hero's homes get their light and stay shut.** Owner: "For the heros buildings, don't bother with variations and only do a light bake. I want to revisit this system later." (S5-18 to S5-21) |
| 2026-12-31 | **Anything that moves is shown as a short looping animation** beside its picture, one review page for each subject. Owner: "Please add gif animations to the review doc", "Can you show the spell review separatly". It replaces the older "no films" for reviews |
| 2026-12-31 | **Wide rivers are crossed at shallows only.** Owner: "Approve, cross at shallows only" (S4-07). Lakes need no river out of them: "That's fine if they don't" |
| 2026-12-31 | **The hero's wake is no set of circles.** Owner: "they look like boring circles"; the new ripples are approved for creek, wide river and swamp |
| 2026-12-31 | **Twelve spells are approved and in; Teleport is called Blink.** Owner: "Rename teleport blink" (S5-22). Heal does not grow with Magery: "Leave it for now." |
| 2026-12-31 | **One board under the top step stays black at night from the back.** Owner: "That's fine, leave it". Not a fault |
| 2026-12-31 | **Simpler house shadows in the speed work at the end: yes, before and after shown first.** Owner: "Yes do this" (S5-26) |
| 2026-12-31 | **No snow on the mountains**, as there is none in the weather. Owner: "No snow" (S5-07) |
| 2026-12-31 | **The 19 older crypt pieces and the six outdoor models of 28 December count as approved.** Owner: "rest have been approved already." (S5-12, S3-13) |
| 2026-12-31 | **Of the desert buildings only the covered market is still made.** Owner: "Just include covered markets for next agent." Desert villa, tavern, temple and the outsides for halls and castles are set aside (S5-31 to S5-33) |
| 2026-12-31 | **The new desert dungeon is another agent's.** Owner: "Another agent is working on this, leave it out." (S5-14). The crops stay the owner's: "Leave this." (S5-17) |
| 2026-12-31 | **Desert towns get their clay and sandstone back, on the baked houses:** other walls and floors on the light that is there, no new bake. Owner: "Yes bring them back, the building agent should have noted how to swap the building walls and floor for sandstone and adobe using the existing baked versions." **Still open (1 January):** gabled like the trial, or flat roofs and domes with the older rooms; ask first. One home and one shop are shown before the rest (S5-36) |
| 2026-12-31 | **The rebuild goes to a new agent** once all buildings have their light. Hand-over: `handover/2027-01-01/` |
| 2027-01-01 | **Desert homes and shops have flat roofs and domes**, as approved on 30 December, with the kit's older rooms. Owner: "Flat roofs", to the choice between gabled houses like the trial and "Flat roofs and domes: the homes you approved on December 30, pictured here, but with the older rooms". It answers the row of 31 December above: the baked green-country houses leave the desert. One home and one shop are shown in the game before the rest (S5-36) |
| 2027-01-01 | **The building agent has finished.** Owner: "the building agent has finished its work and baked all of the buildings with new light. Double check what else needs to be done to finish up the building work as well." The buildings keep their shape, furniture, colours and lamps: "Change no shape, furniture, colour or lamp of them without my word." |
| 2027-01-01 | **Up to four helpers** finish the rebuild with the coordinator. Owner: "You can also enlist up to 4 agents to help you finish off this rebuild." At 98% of the week's usage the work stops and plan, board and hand-over are brought up to date |
| 2027-01-01 | **The hill beside the rock of the waterfalls is approved** (version 4). Owner: "Waterfalls approved". `--fallhill=0` = off. Its weight (207,372 triangles in the view with two falls) belongs to the speed work at the end (S4-07) |
| 2027-01-01 | **Desert towns: sloped clay tiles are fine, castles become sandstone by changing their hue, and the rooms have to be the baked ones.** Owner, to version 1 of a home and a shop with the kit's older rooms: "Sloped clay tiles are fine. Also yes on making castle sandstone. It can just be rehued like the walls. For the rooms, i.e. that is not the new naked version", "Baked". So version 1 is not used; version 2 shows baked rooms (S5-36) |
| 2027-01-01 | **No ore rocks above ground.** Owner: "I don't want ore rocks. Remove this work". The trial is not used and nobody makes them again (S4-05 step 3, S4-11 step 3). Ore inside mines and mountains is not meant |
| 2027-01-01 | **The hero's boat is approved** (version 1): the harbour's boat with oars, wake and lantern; he rows, steers and fishes from it. Owner: "Approve the boat". Known and accepted: the sail stays full while he rows. `--boat3d=0`, `--fishing3d=0` = off (S5-09) |
| 2027-01-01 | **Felled trees are approved: birch, oak, pine, willow, palms, Joshua trees and dead swamp trees tip over. Mushroom trees cannot be chopped, and every stump fades out.** Owner: "Approve felled trees", "Mushroom trees are not choppable. The rest look good. Also have stump fade out" (S4-02) |
| 2027-01-01 | **Young, old and autumn trees are approved** (version 1). Owner: "Autumn colors approved" (S4-02) |
| 2027-01-01 | **The trader on the road is approved; horse and canopy get random colours.** Owner: "Trader approved, just make sure there are random colors assigned to the horse and wagon canopy" (S4-06). The bigger wagon in the yards: "Yard wagon is good" (S3-11) |
| 2027-01-01 | **Fishing with the 3D line and float is approved, and the hero has to cast again after each catch.** Owner: "Fishing animation is good, make sure hero has to recast after catching something" (S5-09) |
| 2027-01-01 | **Desert towns, version 2, are approved**: the desert look of 30 December outside, the baked rooms inside. Owner: "Desert buildings look good too" (S5-36). Rooms in sandy colours are not decided yet: a temple is shown first |
| 2027-01-01 | **Home designs may repeat, their outside may not.** Owner: "Repeat house designs is fine, just make sure the exterior style and roof vary." No new shapes: the three homes of the towns wear other walls and other roofs. The farms outside the towns get the approved farmhouses and barns: "Do both". One sample of each is shown first (S6-108) |
| 2027-01-01 | **No sunbeams and no kicked-up leaves, for good.** "Remove sunbeams from game, remove kicked leaves." Never build shafts of sun again (S4-10), nor leaves that fly up under his feet (S5-23). The light patches on the forest floor and the stored light in the houses are not meant |
| 2027-01-01 | **Butterflies are approved** (S4-10, `WildDay`): "Butterflies approved." |
| 2027-01-01 | **Farms:** approved farmhouses and barns outside the towns, the wagon at full size beside the barn: "The wagon needs to face away from the house as well", "Fill the bare grass too" (S6-108, `BarnWagon`, `--farmsets=0` = off; the filled land is a sample) |
| 2027-01-01 | **The varied homes are approved and stand in every town.** "Varied Street is approved" (S6-108, `HomeCoat`, `--homecoats=0` = off) |
| 2027-01-01 | **No covered market in the desert, for good.** "No, remove entirely" (S5-32). This replaces "Just include covered markets for next agent." |
| 2027-01-01 | **Desert buildings:** sand walls inside, clay tiles on the roofs, no timber beams outside. "Keep sand walls and clay tiles, no beams" (S5-36) |
| 2027-01-01 | **Fishing from the shore:** "Fishing recast looks good. The hero is standing in the water casting parallel to.shore though, they should stand on dry land and cast out away from shore" |
| 2027-01-01 | **Mined hollows (version 2) and the light through the leaves (version 1) are approved.** "Mined hollows approved as is"; "Light: like this" |
| 2027-01-01 | **Left out for good:** the light when the hero gains a level, the ghost look after a death, things on the ground that shine (S5-23): "also leave out level up, and the ghost look"; "Yes leave it out" |
| 2027-01-01 | **Fish (S5-37):** "remodel all fish better and add fish to rivers, streams, swamps, ponds lakes and ocean shorelines, and oasis and any other water I missed." |
| 2027-01-01 | **River, lake, swamp and oasis fish are approved** (S5-37), with far fewer in the water than in the clips, at most 6 in view: "All approved, I assume the number of fish in each body of water would be much less in game" |
| 2027-01-01 | **Calm animals (S5-38):** "You can add back in the deer and bird's, and also add moose for swamps and oryx for desert. These are huntable, non aggressive animals." The kinds: "Do wild turkeys for meadows, duck as suggested in swamps and vultures in deserts."; "Actually do goats in desert not oryx". This replaces "Skip birds and deer" of the same evening |
| 2027-01-01 | **The rare find gets a new animation (S5-39):** "let's rework the rare item find animation" |

**What "the old system may not limit us" means in practice**
- Never load, trace, project or copy `assets/rendered/buildings*`, `kit4/`, the terrain sheets, prop sheets or `BuildingKit` output into the new world.
- **The source of kit v3 is the model for everything built outdoors** (owner, 2026-12-25): `tools/blender/kit3_*.py`, `docs/art/building_kit_v3.md`, `docs/art/style_v3_palette.json`. Take shapes, proportions, stone and slate sizes and colours from there and build them as real geometry. Its rendered pictures are for comparing, not for use. No new style beside it.
- One exception, for the buildings that come from the kit: `BuildingKit.assemble` may be used for its **list of pieces** (which piece stands where). The pictures may not; every piece is modelled new.
- A set may have any outline (L, round tower, courtyard, overhanging floors), any height, any roof. Its cells are a mask, not a rectangle (section 5.1).
- If a rule in the old code stops a better building, change the code behind layout version 9 and say so in your report. Two things do stay fixed: the camera angle (2D overlays and taps depend on it) and the cell grid people walk on.
- Building shells (walls, roofs, stairs, doors) are made new by our set kit. Furniture, stations and props come from the owner's models first, from our scripts second.
- The owner's rules about what a room must hold (section 6.4) are about the game, not the old art. They stay.

**Not part of this plan**
- Modelling the hero, outfits, hair, horse or enemies. The plan only builds the sockets they plug into (section 5.6).
- New gameplay, new quests, balance changes, a new engine.
- Copying any other game's names, maps, art or layouts. The references show the quality to reach, not designs to copy.

---

## 2. How to work

### 2.0 Starting an agent

`START.md` has the roles, what each one reads, and one-line prompts for each. One session is the coordinator and starts the builders and reviewers. Nothing starts before the owner has said yes to the stage; the coordinator writes that yes into the table in section 1.

### 2.1 Taking a task

Always use the main checkout's board, also from a worktree:

```bash
python A:/IdleRealm/docs/plans/world_rebuild/board.py next
python A:/IdleRealm/docs/plans/world_rebuild/board.py claim S1-04 --as opus-a
```

1. Run `next`. Take the first task it lists unless the coordinator gave you another.
2. `claim` it with a name that is only yours. If it says REFUSED, somebody has it or it is not ready: pick another. Never work on a task you did not claim.
3. Read the task, then every file under its **Read first**. Read only the parts named.
4. Work through **Steps** in order.
5. Run every line of **Checks**. A check that fails is not a detail to mention; fix it or block the task.
6. Commit on your task branch, then report:

```bash
python A:/IdleRealm/docs/plans/world_rebuild/board.py done S1-04 --commit abc1234 --proof "bake gate: BAKE OK 53%; check.ps1: 214 passed 0 failed"
```

   A task that the owner asked for although one it needs is open: `claim S5-22 --as NAME --early "the owner's words"`. A part that is approved and on GitHub while the task has more to do: `part S4-07 --commit HASH --words "..." --left "what is still to do"`; the board shows it as `[+]`.
7. Tasks marked `gate: owner` then wait in `review`. Send the owner the pictures the task names and ask for a yes or no. Only when the owner has answered: `approve S1-05 --words "looks great, go"`. Never approve with your own words.
8. Write a `note` at least every hour of work and before any long render. If you stop, `release` or `block` with the reason and the exact next step.

### 2.2 Branches and files

- One integration branch: `world3d`, made from `main` in task S1-01. Every task gets its own branch from it: `w3/s1-04-bake-tools`, in its own worktree.
- Touch only the files under your task's **owns**, plus tests for them. If you must change another file, write a `note` first, keep the change small and say so in the proof.
- The coordinator merges finished task branches into `world3d` and runs the check there. `world3d` goes into `main` only at the end of a stage, after the owner's yes.
- Push only when the owner asks. `origin` is a public repository.
- The main checkout holds uncommitted work of the owner (heroes, outfits). Never commit, stash, reset or clean it.
- The board files (`BOARD.md`, `board_state.json`) are committed by the coordinator only, in the main checkout, together with each merge.
- The owner's models lie in `A:/IdleRealm/3d assets/`, which git ignores. Read them there from every worktree; change nothing in it.

### 2.3 Standing rules

- **Only what the task says.** No extra tests, tools, renders, refactors or fixes. Something worth doing that is not in your task goes into a `note`.
- **Cheap first.** Look at a quick picture before a slow one: a small Workbench or 16-sample render, then the full bake. No bake above 256 pixels before the quick one looks right.
- **Numbers live in `data/world3d/*.json`**, not in scripts. Typed GDScript. Logic classes extend `RefCounted` and can run headless; nodes only show things.
- **`step(delta)`** on every node that moves something, called from `_process`, so tests can drive it.
- **Random choices come from the world seed** (`hash([seed, what, cell])`), never from the global generator.
- **Never change a shader's code, a TileSet or a material's shader while playing.** It stutters. Change uniforms.
- **Loading during play** goes through `ResourceLoader.load_threaded_request` or a worker thread, with at most 4 ms of main-thread work a frame.
- **Licences.** All art here is made by our own scripts, or by the owner with TRELLIS or Meshy. Nothing downloaded without the owner's yes and a line in `CREDITS.md`.
- **Private data.** Never put the owner's name, address or paths under their user folder into files, commits or web requests.

### 2.4 Running things

Godot (console build) is `C:\Godot\Godot_v4.7.2-stable_win64_console.exe`, Blender is `A:\Tools\blender\blender.exe`, Python with numpy is `A:\Tools\blender\5.3\python\bin\python.exe`. The system `python` has no numpy or PIL.

| What | Command (Git Bash, from the project root) |
|---|---|
| Affected check, before every commit | `powershell -ExecutionPolicy Bypass -File tools\\check.ps1` |
| Only our tests, while working | `powershell -ExecutionPolicy Bypass -File tools\\check.ps1 -Only "world3d"` |
| Full check, at the end of a stage and before any push | `powershell -ExecutionPolicy Bypass -File tools\\check.ps1 -Full` (about 23 minutes, 13 GB of memory: nothing heavy beside it) |
| The lab scene (from S1-09) | `<godot> --path . res://scenes/world3d_lab.tscn` |
| The game with the new view (from S2-02) | `<godot> --path . -- --view3d=1 --seed=7 --start=tavern --nosave` |
| Pictures of places (from S2-20) | `<godot> --path . --resolution 720x1280 --script res://tools/world3d/shots3d.gd -- --set=stage2` |
| Android build | `powershell -ExecutionPolicy Bypass -File tools\\build_android.ps1` |

- This PC has 16 GB of memory, an 8-core Ryzen 1700 and a GTX 1050 Ti with 4 GB. Run at most **one** Blender bake or one full check at a time, never both. Two headless Godot runs side by side are fine.
- The NVIDIA driver is 566.36, too old for Blender's fast OptiX mode. Until the owner updates it, Cycles bakes on the processor. Task S1-04 measures how long a bake takes; plan long bakes for the background.
- **In the cloud** (Linux, no graphics chip; used for stage 1 on 2026-12-24): Blender as the `bpy` module behind a small `blender` script, Godot 4.7.2 under `xvfb-run`, both named by the environment variables `BLENDER` and `GODOT`. Everything runs there except true speeds and the phone.
- Any command likely to take over two minutes runs in the background, writing to a log you grep.
- `build/` is huge: never list it recursively or sort it by date. Write to known paths in `build/world3d/`.

### 2.5 Usage

The owner pays for the usage. Before starting a batch of agents, the coordinator checks the weekly figure: no new work past 98% (owner, 29 December), and the owner is asked before a stage starts. Give each agent one task, this guide and the task text; do not make it read the whole code base.

### 2.6 Roles

- **Coordinator** (one): keeps the board, merges, runs the check on `world3d`, talks to the owner, commits the board.
- **Builders** (up to three at once on this PC, only one of them baking or converting models): one task each.
- **Reviewer** (a fresh agent, for every set and every owner gate): has not seen the work. Looks only at the pictures and section 6, and answers PASS or a list of faults. The builder fixes; the reviewer looks again. At most three rounds, then the coordinator decides.

---

## 3. How it fits together

```
 SIMULATION (stays)                      NEW VIEW (scripts/world3d/)                     ART (made by tools/world3d/)
 WorldGenerator, Interiors,  --signals-> World3DView                                     texture library (64 layers)
 SettlementLayout, Hero, Npc,            |- CameraRig3D    over the 2D camera              set kit -> set scripts -> .blend
 Monster, Walker, WorldMap               |- Ground3D       one surface, no tiles            bake_set.py  -> stored light
   (still loads chunks,                  |- SetLibrary/SetNode  buildings, stored light     bake_piece.py -> small pieces
    no longer draws)                     |- Pieces3D       walls, fences, props
 Camera2D, HUD, speech, numbers          |- Scatter3D      grass, trees, flowers
   (2D, drawn on top of the 3D)          |- Water3D, Relief3D, Mountains3D
                                         |- Actor3D        a body per walker (model or card)
                                         |- LightGrid      live flames on a map of walls
                                         |- SkyClock       hour -> colours -> shader globals
                                         |- Fx3D, Quality3D, PerfProbe
```

### 3.1 The view beside the game

- The 2D `WorldMap` keeps running as the game's logic: it loads chunks, answers `is_walkable`, sends `cells_revealed` and `chunk_loaded`. In the new view its `draws` flag is false: no tiles, no building pictures.
- `World3DView` (a `Node3D`, child of Main) listens and builds the 3D side. It never tells the simulation anything.
- Godot draws the 3D world first and 2D nodes on top. The 3D camera is placed exactly over the 2D camera, so every 2D thing we keep (speech, damage numbers, item pop-ups, the HUD, tap handling) lines up without changes. This was tested: the two agree to 0.001 pixel.
- Switch: `Settings` key `view3d` and the option `--view3d=1`. Off by default until task S3-35. Both views must keep working until S5-27 removes the old one.

### 3.2 Space: one file does it

`reference/iso3d.gd` (class `Iso3D`) is the only place that turns cells, pixels and 3D units into each other.

| Fact | Value |
|---|---|
| 1 cell | 1 unit |
| Cell (x, y) | 3D (x + 0.5, height, y + 0.5) minus `Iso3D.origin` |
| Camera | orthographic, rotation (-30, 45, 0) degrees |
| Size of a unit | 45.2548 2D pixels across, 39.1918 per unit of height |
| Screen directions | +x goes right and down, +y goes left and down |
| Faces you can see | the +x side (east), the +z side (south) and tops. Never the north or west side |
| A person | 1.65 units tall |
| What the phone shows | At the game's normal zoom a screen is 15.75 units wide, measured as width plus depth (a room of 9 x 7). Indoors the camera eases out to at most 22 (12 x 10) |
| A storey | 2.14 units (84 pixels) in ordinary buildings; a hall may be higher |

**The moving origin.** Upper floors lie 150,000 cells west and dungeons far out too. Numbers that big lose precision and models shake. `Iso3D.origin` moves to the hero when they are more than 512 cells from it; `World3DView` then shifts all its children by the difference in the same frame. Always subtract the origin in whole cells before turning anything into a float.

**Upper floors.** `Upstairs.locate(cell)` returns `{world, floor}`: the cell on the ground plan and the storey. The 3D place of someone upstairs is that ground-plan cell at `floor * storey height`.

### 3.3 Light: four sources, added up

| Source | Where it comes from | Covers |
|---|---|---|
| Stored light | baked per set: fire A (hearth), B (lamps), C (other), sky, sun bounce, sun direct | everything fixed in a set |
| Live sun or moon | one `DirectionalLight3D` with shadows; replaces the stored sun-direct layer where it is on | everything, on Medium quality and up |
| Light grid | live flames ray-marched on a 128 x 128 map of the ground; walls stop them | torches, spells, campfires, lamplight spilling out of doors |
| Probes | the stored light in the air of each set, six directions, two heights | people, animals and movable props inside sets |

The mix is one line: `colour = surface x (fireA*A + fireB*B + fireC*C + sky*S + sun*(bounce + direct if no live sun) + grid)`. Changing the hour, snuffing a lamp or letting a hearth die means changing one colour. No Godot `OmniLight3D` or `SpotLight3D` anywhere: the Mobile renderer allows 8 of each per mesh and they cost far more.

**Never put a set's own inside lamps into the light grid.** They are stored already and would be counted twice. A set's grid lamps are only its *spills*: one lamp 0.4 units inside each open door and lit window.

### 3.4 Facings: one set, four doors

- A set is built in its own space: x from 0 to `w` along the street, z from 0 to `d`, street side at the highest z.
- Two plans per set: **front** (door in the south wall) and **back** (door in the north wall, same room, furniture still against the north and west walls, which are always the tall visible ones).
- South = front plan as it is. East = front plan with x and z swapped. North = back plan. West = back plan swapped. The swap is `Basis(Vector3(0,0,1), Vector3(0,1,0), Vector3(1,0,0))`. Godot turns the faces the right way round by itself; tested.
- `bake_set.py` bakes the sun twice for that, once swapped, and writes it as `<name>_m.png`. Fire and sky are shared.
- Writing must not be swapped: signs and banners with letters are separate pieces.

### 3.5 Taking a building apart

The name of each part says when it shows:

| Part name | Shown |
|---|---|
| `base*` | always (foundation, steps, back walls' outer faces) |
| `stub*` | always (the low wall that stays in front) |
| ending in `_m`, `_o`, `_b` | same rule as the name before it; the part uses the owner's models from the array `models_in`, `models_out` or `models_big` |
| `front*` | from outside, and under the rooms when the hero is upstairs; dissolves when the hero is on the ground floor |
| `roof_0` … `roof_9` | from outside; dissolves row by row, 0.05 s apart, from the front eave to the ridge |
| `in_*` | when the hero is on the ground floor |
| `up_front*`, `up_base*` | the upper storey from outside; dissolves with the front |
| `up_in_*` | when the hero is upstairs (the ground floor then hides). Only the hero's tower and keep have more floors: `up2_in_*`, `up3_in_*`, `up2_front*` and so on (S5-21) |

Dissolving is the shader's `dissolve` value going from 0 to 1 over 0.45 s; at 1 the part is hidden. Other buildings standing in front of the hero's room dissolve to 0.85 the same way.

---

## 4. The reference code

Everything in `reference/` ran on this PC on 2026-12-23 with Godot 4.7.2 (Mobile renderer) and Blender 5.3. `reference/proof/proof.png` shows the result: two copies of a toy room (one swapped), night, day, roof on and off, stored and live sun, voxel look.

| File | Goes to | Tested |
|---|---|---|
| `iso3d.gd` | `scripts/world3d/iso3d.gd` | camera agrees with the 2D view to 0.0005 px, heights to 0.0003 px |
| `set_lit.gdshader` | `shaders/world3d/set_lit.gdshader` | stored light, live sun, swap, dissolve, glow layers, voxel look, `stored = false` pieces. `use_skin` compiles but was not looked at |
| `light_grid.gdshader` | `shaders/world3d/light_grid.gdshader` | light through a door, stopped by walls two texels thick |
| `w3_actor.gdshaderinc` | `shaders/world3d/w3_actor.gdshaderinc` | people lit by probes |
| `set_probes.gd` | `scripts/world3d/set_probes.gd` | about 50 microseconds a reading on this PC. The swapped reading compiles but was not looked at: check it in S1-08 |
| `bake_set.py` | `tools/world3d/bake_set.py` | eight channels, denoising, probes, export; toy room at 256 px and 24 samples in 8 s. The upper-floor state (`up_in_*`) was not exercised |
| `bake_piece.py` | `tools/world3d/bake_piece.py` | openness baked into vertex colours |
| `model_in.py` | `tools/world3d/model_in.py` | 21 conversions of 17 models, 2 to 10 seconds each (`MODELS.md`) |
| `library_models.py` | `tools/world3d/library_models.py` | 14 models in 8 layers, shown in Godot (`proof/room_night.png`). The 1024 array was not run |
| `critic.gd` | `tools/world3d/critic.gd` | both tavern references and the demo pass, today's inn fails |
| `library_import.txt` | beside each library picture as `<name>.png.import` | the same importer settings loaded 16 layers from a 4 x 4 picture; ours are 8 x 8 |

`proof/room.py` and `t2.gd` build a small tavern room from the owner's models: 24,440 triangles, 4 draw calls, a bake of 1024 px with 24 samples in 80 seconds on this PC.

To see it run: copy `reference/*` and `reference/proof/*` into an empty folder outside the project, make the toy with `toy.py`, bake it with `bake_set.py -- <folder> toy --res=256 --spp=24`, run `--import` once, then open `t.tscn`. `library_import.txt` and `sheet.gd` are not needed for that.

**Shader globals.** The shaders need these in `project.godot`. Without them nothing compiles:

```ini
[shader_globals]

w3_sky={"type": "vec3", "value": Vector3(0.35, 0.42, 0.55)}
w3_sun={"type": "vec3", "value": Vector3(1.3, 1.15, 0.9)}
w3_sun_dir={"type": "vec3", "value": Vector3(0.45, -0.77, 0.45)}
w3_live_sun={"type": "float", "value": 0.0}
w3_voxel={"type": "float", "value": 0.0}
w3_grid_rect={"type": "vec4", "value": Vector4(0, 0, 0.05, 1)}
w3_grid={"type": "sampler2D", "value": ""}
```

---

## 5. Formats

### 5.1 A set

Source: `tools/world3d/sets/<id>.py` (the script is the source; the .blend is thrown away). Result in `assets/world3d/sets/<id>/`:

```
<id>_front.glb   <id>_front_a.png  <id>_front_b.png  <id>_front_m.png  <id>_front.json
<id>_back.glb    <id>_back_a.png   <id>_back_b.png   <id>_back_m.png   <id>_back.json
```

`_a` = fire A, B, C. `_b` = sky, sun bounce, sun direct. `_m` = the same as `_b` for the swapped placement. Values are stored as `sqrt(light / range)`; the ranges are in the json.

One file per set, `data/world3d/sets/<id>.json`, so that agents never edit the same file. All cells in the set's own space, (0, 0) at the north-west corner, y growing towards the street:

```json
"tavern_hearth": {
  "types": ["tavern"], "size": [18, 12], "stories": 2, "storey": 2.6, "height": 7.4,
  "solid": ["##################", "#................#", "..."],
  "front": {
    "door": [8, 11], "inside": [8, 10],
    "floors": [ { "rooms": [ {"type": "taproom", "cells": "auto", "public": true} ],
                  "doors": [], "stairs": {"cells": [[16, 1], [16, 2], [15, 2]], "foot": [15, 3], "landing": [15, 1], "dir": "N", "turn": "W"},
                  "furniture": [ {"tag": "bar_counter", "cell": [4, 1], "size": [5, 1], "facing": "S", "role": "workstation", "use": [5, 2], "staff": [5, 0]} ] } ]
  },
  "back": { "door": [8, 0], "inside": [8, 1], "floors": [] },
  "lamps": [ {"group": "A", "at": [1.2, 0.8, 4.0], "colour": "ff9a4d", "power": 1.6, "flicker": 0.16, "always": true},
             {"group": "B", "at": [6.0, 2.1, 6.0], "colour": "ffc27a", "power": 1.2, "flicker": 0.05} ],
  "spills": [ {"at": [8.5, 0.5, 11.4], "reach": 5.0, "colour": "ffb066", "power": 1.4} ],
  "fx": [ {"kind": "flame", "at": [1.0, 0.4, 4.0], "size": 0.5}, {"kind": "chimney_smoke", "at": [0.4, 7.6, 4.0]} ],
  "props": [ {"slot": "table_top", "at": [6.2, 0.85, 7.1]} ],
  "sign": [9.6, 2.9, 12.1],
  "skins": { "plaster": {}, "stone": {"0": 2, "1": 2} },
  "dress": ["poor", "common", "rich"],
  "focal": [1.2, 0.8, 4.0]
}
```

- `solid`: one string per row. `#` wall, `.` floor, ` ` (space) not part of the building (a notch, a yard). This is what frees buildings from rectangles.
- `floors` uses the same words as `InteriorLayout`'s result (see the comment at the top of `scripts/world/settlement/interior_layout.gd`), so the hero, the staff and the patrons need no changes. `SetCatalogue.layout_of(building)` turns it into that exact dictionary in world cells, swapped where needed.
- Furniture tags, rooms and stations must satisfy `data/settlement/building_types.json` for the type.
- `skins`: library layer to draw instead, per look. One bake serves plaster, stone and log versions.
- Heights in `lamps`, `fx`, `props`: units above the ground, y up.
- `biomes` (left out = everywhere but the desert): where the set may stand, for example `["desert"]`.
- `shells`: other outsides of the same building, for example `["desert"]`. A shell is `<id>_<plan>_desert.glb` with new `roof_*`, `front*`, `up_front*` parts and its own three light pictures (512). `SetNode` loads it in place of those parts when the building carries `shell: "desert"`; everything else of the set is shared. Made in S5-33.

### 5.2 The texture library

One material for the whole world. `assets/world3d/library/library_albedo.png` and `library_nrm.png`: 4096 x 4096, 8 x 8 tiles of 512 px, each tile seamless. Colour in the first; normal x, normal y, roughness, cavity in the second. A mesh names its layer in the alpha of its vertex colour (`(layer + 0.5) / 64`), written by the bake tools from the material's `layer` property. UVs are in units: the texture repeats every `span` units.

| Layers | Use |
|---|---|
| 0-7 | walls: 0 cream plaster, 1 ochre plaster, 2 fieldstone, 3 castle stone, 4 sandstone, 5 adobe, 6 logs, 7 brick |
| 8-13 | wood: 8 dark oak beam, 9 oak, 10 floor planks, 11 weathered planks, 12 polished table wood, 13 bark |
| 14-19 | roofs: 14 slate, 15 clay tile, 16 thatch, 17 wood shingle, 18 flat roof, 19 hay |
| 20-27 | paving: 20 cobbles, 21 flagstone, 22 terracotta, 23 mortar, 24 rough stone, 25 marble, 26 gravel, 27 brick paving |
| 28-39 | ground: 28 turf, 29 lush grass, 30 dirt, 31 mud, 32 sand, 33 wet sand, 34 pebbles, 35 leaf litter, 36 forest floor, 37 swamp mud, 38 scree, 39 corrupted earth |
| 40-43 | rock: 40 cliff, 41 cave, 42 crypt block, 43 mountain |
| 44-49 | cloth: 44 leather, 45 woven cloth, 46 carpet, 47 canvas, 48 rope, 49 straw |
| 50-55 | 50 iron, 51 brass, 52 copper, 53 glass, 54 clay pot, 55 wax and bone |
| 56-59 | leaves: 56 broad leaves, 57 needles, 58 crops, 59 flowers |
| 60 | dark window glass |
| 61-63 | glows with fire A, B, C (flames, lit windows) |

The owner's models use the same shader with three other picture pairs in place of the library: `models_in` and `models_out` (61 tiles of 512 each) and `models_big` (16 tiles of 1024). Each is about 22 MB a picture on the phone. A part holds geometry of one array only, which is why such parts end in `_m`, `_o` or `_b`.

Neutral-ish colours: the vertex tint does the variety. Rules for each tile are in task S1-02. **Voxel look:** `w3_voxel` = 0 is off; 0.0625 draws every surface as small blocks. It is the block size slider of the settings (S2-21); stops 0, 0.03, 0.0625, 0.125. It needs no second bake or download. Outlines stay smooth; that is expected.

### 5.3 Pieces and props

Things placed many times or movable: no light map of their own. Script `tools/world3d/pieces/<group>.py`, baked by `bake_piece.py`, result `assets/world3d/pieces/<id>.glb`, listed in `data/world3d/pieces/<group>.json`. Most are the owner's models:

```json
"barrel": {"size": [1, 1], "blocks": true, "layer_tint_vary": 0.12, "lamp": null, "lod": [900, 200]}
```

Outdoors a piece takes sky, sun and light grid. Inside a set it takes the probes, read once when placed and again when the hour or a fire changes.

### 5.4 Ground kinds, `data/world3d/ground.json`

Kind (the number `TerrainArt.ground_kind(gen, cell, tile)` returns, plus street kinds) to: library layer, second layer for patches, span, how strongly it climbs over its neighbours (`rank`), wetness, grass density.

### 5.5 Hours, `data/world3d/light.json`

Key moments through the day (dawn 5:30, morning 8:00, noon 12:00, afternoon 16:00, golden 18:30, dusk 19:45, night 22:00, deep night 1:00), each with sky colour, sun colour, sun direction, lamp strength, mist, exposure and the colour grade. `SkyClock` blends between neighbours. The sun and the moon stand in the south-west all day: walls that face the lower left are lit, shadows fall to the right. `inside` holds the older numbers for the rooms of finished sets, whose sun is stored (`indoors` in `set_lit`). Biomes and dungeon styles multiply these.

### 5.6 The owner's models: the sockets

`data/world3d/actors.json` says how each walker is drawn:

```json
"hero":        {"body": "hero3d"},
"townsfolk":   {"body": "hero3d", "crowd": true},
"wolf":        {"body": "card"},
"draugr":      {"body": "model", "glb": "res://assets/actors3d/draugr.glb", "height": 1.8,
                "anims": {"stance": "Idle", "walk": "Walk", "run": "Run", "slash": "Attack", "die": "Death"}}
```

- `card`: the old sprite, standing upright in the 3D world. **Everything works as a card from stage 2 on**, so no missing model ever stops us.
- `model`: any `.glb` with a skeleton and clips. The owner drops the file in, adds this entry, done. Contract for the owner's files: feet at the origin, facing +z, Y up, height in units or given by `height`, one skeleton, clips named or mapped as above, at most 60,000 triangles (crowd copies are made by our script), textures at most 2048.
- `hero3d`: the existing hero models, outfits, hair and items under `assets/hero3d/`.

---

## 6. The look

### 6.1 Seven rules for every picture

1. **One light wins.** Squint: exactly one bright warm place, and the eye goes there first. Two or three weaker pools at most.
2. **Warm against cool.** Fire is orange (about `ff9a4d`), night is blue (about `2a3c6e`), day shade is blue-grey. Never light everything the same.
3. **Dark edges.** The outer fifth of the screen is darker than the middle: trees, a roof, shadow. The eye must not fall out of the picture.
4. **Bent, chipped, uneven.** No perfectly straight beam, no two equal stones, no flat roof line. Wood sags 1-3 cm, stones differ by 20-40%, boards end at different lengths.
5. **Things in use.** A mug is half full, a stool is pushed back, a coat hangs by the door. Clutter tells who lives here.
6. **Big, middle, small.** Each view has a large shape (roof, tree), middle shapes (tables, carts) and small detail (bottles, leaves), roughly 60 / 30 / 10.
7. **Something moves.** Flame, smoke, leaves, water, cloth or people, within three seconds, in every view.

### 6.2 Material rules (from the owner)

- One material keeps one hue. Light and dark vary, the hue does not. No moss or green patches on roofs.
- Grain and joints look like the real thing: planks run along the beam, slates overlap downhill, stones sit in courses.
- No visible tiling and no pattern the eye can pick out.
- **No painted joints on anything built** (owner, 2026-12-25). Walls, footings, chimneys, hearths, arches, battlements, kerbs and steps are laid from modelled stones or bricks (`stones()` in the set kit): bevelled, staggered, in level courses, running on round corners, in a layer without lines. The street's paving is the existing game's and the only one (S2-38).
- The bar for every review: "would this stand, as it is, in a finished game of $100, beside our references?" A list of faults that is empty is not enough (the owner rejected trees and walls that had passed one).

### 6.3 Budgets for one set

| | Small house | Trade | Tavern, hall, castle |
|---|---|---|---|
| Triangles, all parts but `up_in_*` | 14,000 | 30,000 | 60,000 (castle 90,000) |
| Triangles of `up_in_*` (never drawn together with the ground floor; a third since 2026-12-29, for furnished rooms with full walls) | 4,600 | 10,000 | 20,000 (castle 30,000) |
| Triangles seen from outside | 6,000 | 10,000 | 22,000 |
| Stored light size | 512 | 768 | 1536 (castle 2048) |
| Parts (draw calls) from outside | 4 | 5 | 8 |
| Fire lamps in the bake | 1-3 | 3-6 | 8-20 |

Buildings of stone or brick may show more from outside, for their modelled stones (10 triangles each): 14,000 a house, 16,000 a trade, 30,000 a hall, 45,000 the castle. At Medium the stones are flat fronts, a fifth of that.

### 6.4 The owner's room rules

- Furniture stands flush against the north and west walls, never against a front wall. The cells in front of a bench stay open.
- One of each trade station per building. A forge faces south or east, its back on the wall, its anvil at a front corner. An oven only against a back wall.
- **Taverns (2026-12-24):** booths and benches stand along the walls and go right up into the corners; round and small tables stand in the middle. For booths the front corners are allowed too. Every tavern has a small store room, and all casks, boxes and sacks are in it. The bar is closed on every side; the keeper goes in by a swinging door as high as the counter. No low wall stands free in the room. No dog.
- **Rooms in the roof (2026-12-24):** where the outside looks like one storey under a big roof, the guest rooms are small rooms under sloping ceilings, each behind a dormer or gable window; behind a lit window is a lit room. `tavern_hearth.py` shows how: `upstairs()`. Their walls go up to the slope (the owner: never a low inside wall).
- A tavern taproom holds at least 3 booths, 2 round tables with 4 chairs each, a bar with 4 stools, a hearth, casks and seats for 8 patrons.
- Two-storey buildings have the turning L-shaped stair in a back corner, flush on the walls. A tavern on one floor needs no guest rooms; `check_set.py` knows that.
- No potter, no kiln. One big pier per harbour. Settlements are flat.
- Every blacksmith, also in towns and villages, has a forge, an anvil and a smelter in the building.
- The tailor has the loom and the spinning wheel.

### 6.5 What failed before: do not do it again

Even daylight on everything; rooms filled by placement rules; voxel ground under smooth people under drawn roofs; one paving pattern to every edge of the screen; bare walls; square empty rooms.

---

### 6.6 Samples: how anything new gets into the world (owner, 2026-12-25)

0. **Is it there already?** (owner, 2026-12-29) Search `assets/INTERIOR.md` (`asset_list.py --find`) and, with a model in hand, `asset_scan.py --near FILE.glb`. New buildings take from that list first; a new piece needs a reason why none of it fits, and a row in `assets/interior.csv` once it is approved.
1. One thing is made: one tile, one flight of steps, one door, one house, one tree. Beside it stands the old game's picture of the same thing, from the same angle, when there is one.
2. You look at it yourself at phone size (720 x 1280, zoom 0.7 and 1.0), by day and by night, beside the tavern. It must not look poorer than the tavern.
3. A fresh reviewer holds it against that and against `reference_art`. The reviewer's PASS is not the yes: two things that passed were turned down by the owner on 2026-12-25.
4. The owner sees it alone. Their words go into `w3 note`, as they were written.
5. Only after the yes: its variants, other styles, and use in the world.

## 7. The set recipe

**Newer: `BUILDINGS.md`** (29 December 2026). It holds the owner's latest rules and the way the approved taverns and castles were made. Where the two differ, it wins.

Follow this for every set in `SETS.md`. The worked example is `tools/world3d/sets/tavern_hearth.py` (task S1-05).

1. **Read the brief** in `SETS.md` and the type's entry in `data/settlement/building_types.json` (rooms, furniture, stations, roles).
2. **Draw the plan as text** first: the `solid` rows and a second map with one letter per piece of furniture. Check by hand: door to every seat and every `use` cell is walkable, back walls carry the furniture, nothing in the front row. Write it as the comment at the top of the script.
3. **Look through `MODELS.md`** and note which of the owner's models serve this set. They come before anything made by script.
4. **Write the set script** with the set kit (`tools/world3d/setkit/`). Order: base and floor, back walls, structure (posts, beams), the focal light and what holds it, big furniture, middle, clutter, front walls, upper storey, roof, outside dressing. Fixed random seed per set.
5. **Quick look** (about a minute): `python tools/world3d/build_set.py <id> --plan=front --quick` gives four pictures in `build/world3d/<id>/`: closed by day, closed at night, open by day, open at night, 540 x 960 at the game's angle.
6. **Check the look** against section 6.1 and the brief, then run the critic: `critic.gd -- --kind=night <open night picture>`. Fix and repeat step 5 until both are right. Expect three to six rounds.
7. **A fresh reviewer** looks at the four pictures. Fix what it finds.
8. **Back plan:** move the door to the north wall, keep the room. Quick look again.
9. **Full bake** of both plans in the background: `python tools/world3d/build_set.py <id> --bake`. It must end in `BAKE OK` twice.
10. **Data:** the script writes its own file in `data/world3d/sets/` (`--data`). Never type cells into the json by hand.
11. **Gate:** `python tools/world3d/check_set.py <id>` must print PASS on every line (section 8.2).
12. **Blocky too:** the open and closed night pictures again with `--voxel=0.0625`; thin things (rails, lattices, ropes, signs) must not fall apart.
13. **In the game:** `--view3d=1 --start=<type> --nosave`, one picture closed, one open, day and night. These go into the proof.

**Time.** Planning guess, not measured: a finished set takes an agent about two hours, a kit style about two, furnishing a type a quarter of an hour, plus the bakes. Task S2-10 replaces this with a measured figure.

---

## 8. Checks

### 8.1 The picture critic

`<godot> --headless --path . --script res://tools/world3d/critic.gd -- --kind=night picture.png ...`

| Figure | What it means | Rooms (`night`) | Street by day (`day`) | Street at night (`dusk`) | Open land by day (`wild`), at night (`wild_night`) |
|---|---|---|---|---|---|
| contrast | darkest to brightest | at least 0.42 | at least 0.45 | at least 0.32 | at least 0.36, 0.36 |
| focus | how far the brightest spot beats the average | at least 2.3 | at least 1.8 | at least 2.5 | at least 1.48, 3.0 |
| split | bright parts warmer than dark parts | at least 0.35 | (not judged) | at least 0.30 | (not judged), at least 0.25 |
| empty | share of the picture with nothing in it | at most 0.20 | at most 0.10 | at most 0.10 | at most 0.70, 0.35 |
| repeat | how much the detail repeats itself | at most 0.20 | at most 0.28 | at most 0.20 | at most 0.15 |

**All important places at once:** `python tools/world3d/shots3d.py` (sets in `tools/world3d/shots.json`: `stage2`, `stage2_other`, `rooms`) takes the standard pictures in one start of the game, puts them on one sheet and says PASS or FAIL for each: the critic, 180,000 triangles, 120 draws. The limits out of doors were set on 2026-12-28 from what the owner approved and what was sent back (`critic.gd` names the pictures).

Measured on 2026-12-23: Firefly's Rest 0.50 / 3.11 / 0.48 / 0.00 / 0.07, Broken Barrel 0.51 / 3.46 / 0.71 / 0.00 / 0.07, the demo tavern 0.61 / 5.22 / 0.52 / 0.05 / 0.09. A pass is needed, not enough: the critic cannot see ugly.

**Both styles.** Every new building, room and piece is judged smooth (`w3_voxel` 0) and blocky (0.0625, the middle of the slider): the critic on both, and the reviewer gets both sheets and one picture at 0.125. `repeat` may be 0.05 higher when blocky.

### 8.2 The set gate (`check_set.py`, made in S1-06)

PASS or FAIL per line: both plans baked and `BAKE OK`; triangles, light size and parts within 6.3; every material has a layer; no name outside the table in 3.5; `solid` matches the size; door and inside cell open; every seat, use and staff cell reachable from the door; every piece and station the building type requires is there once; no furniture in the front row; at least one lamp in group A or C that is the `focal`; the open night picture passes the critic.

### 8.3 Tests

New tests go into the file for their area, `tests/test_w3_<area>.gd` (core, sets, light, view, layout and so on; the task names it), registered in `tests/run_tests.gd` as the other files are, with names starting `world3d:`. They run headless: no pictures, no shaders. Under 10 seconds each. Use `WorldCache.shared(seed, cfg)` for worlds.

### 8.4 Budgets on the phone

Measured by `PerfProbe` (S1-15) on the owner's phone, after two minutes of play in the place, at Ultra unless the tier is named.

| | Flagship, Ultra | Flagship, High | Older phone, Medium |
|---|---|---|---|
| Frame rate | 60 steady | 60 steady | 30 steady |
| Graphics time a frame | under 12 ms | under 10 ms | under 26 ms |
| Script time a frame | under 4 ms | under 4 ms | under 8 ms |
| Draw calls | 250 | 200 | 120 |
| Triangles | 600,000 | 450,000 | 180,000 |
| Texture memory | 400 MB | 350 MB | 200 MB |
| Longest frame while walking | 25 ms | 25 ms | 50 ms |

**Size of the game.** Estimated on 2026-12-23 from measured files (test room imported as for a phone: 41 bytes a triangle, 0.70 MB for a light picture of 1024 with ordinary compression, 1.40 MB with fine) and the budgets of 6.3:

| Part | MB in the APK |
|---|---|
| 14 finished sets: 4 taverns, 2 inns, 3 villas, 3 guilds, temple, castle (two plans; the tavern measured 14 MB, the castle counted twice) | 220 |
| 3 desert sets (tavern, temple, villa) and 6 desert shells | 60 |
| Kit pieces in six styles with desert add-ons (63 pieces measured 0.8 MB; about 1,100 models) | 35 |
| Texture library and the three model arrays | 135 |
| Small pieces, trees, plants, effects | 65 |
| Engine, code, menus, icons | 40 |
| Heroes and outfits as they are today | 240 |
| Outfits, horse and creatures still to come from the owner | 150 to 320 (a guess: 5 to 8 MB each) |
| **Together** | **about 930 to 1,100** |

This is the table for the owner's mix, worked out again on 2026-12-25; as finished buildings only it was 1,150 to 1,300 MB. The outfits stay at 240 MB when their pictures are imported as S2-25 says (tried on 18 of them: 0.13 MB a file, today 0.12).

Fine compression for the light pictures would add about 70 MB. The largest single build so far was 308 MB (5 December); one made from today's files would be about 580 MB, mostly outfits and 2D sprites that S5-27 removes. **Above 1.3 GB the coordinator asks the owner before going on.** Where to save: S5-26.

"Steady" means 95% of frames in time. These are targets; stage 1 is the first real measurement. If the phone cannot reach them, the coordinator tells the owner before stage 2. The first measurement on the owner's phone is in `measurements.md`: speed close, texture memory four times too high (S2-25).

### 8.5 Quality steps (extends `Settings.QUALITY_TIERS`)

| | Low | Med-Low | Med | Med-High | High | Ultra (new) |
|---|---|---|---|---|---|---|
| World resolution | 55% | 62% | 80% | 85% | 100% | 100% |
| ... when the game is slow, never below | 55% | 55% | 80% | 80% | 85% | 85% |
| Live sun shadow | off | off | 1024 | 2048 | 2048 soft | 4096 soft |
| Light grid | 64, 10 a second | 64, 15 | 96, 20 | 128, 30 | 128, 60 | 192, 60 |
| Grass | none | 25% | 75% | 90% | 100% | 150% |
| Mist, sun shafts | off | off | mist | mist | both | both |
| Water | flat colour | flat | sky tint | sky tint | lamp streaks | true mirror |
| Smoothing (MSAA) | off | off | 2x | 2x | 4x | 4x |
| Edges smoothed once more (SMAA) | off | off | on | on | on | on |
| Frames a second | 30 | 30 | 30 | 60 | 60 | 60 |

Low was 24 until the phone showed that a screen of 60 pictures a second turns 24 into 20. The stored light is the same on every step: it carries the look.

---

## 9. When something looks wrong

| You see | Cause | Do this |
|---|---|---|
| Holes or shreds in a converted model | too few triangles for thin cloth or leaves | `MODELS.md`, first table |
| A model lies on its side, floats or has a dark plate under it | see its row in `MODELS.md` | `--tilt=90`, `--floor=0.03`; stray bits far away make its box too big: delete loose parts smaller than 1% |
| Everything black in Godot | shader globals missing, or `fire_*`, `w3_sky` never set | section 4; set the uniforms from `SkyClock` |
| A set is one flat colour | the vertex colour did not come through | the glb must hold `COLOR_0`: export with `export_vertex_color='ACTIVE'`, `active_color` set |
| Wrong textures on a set | layer number off by one | layer = `floor(alpha * 64)`, alpha = `(layer + 0.5) / 64` |
| Black bands on top of low walls | that part was baked while another stood on it | name it `stub*` (baked with the front off) |
| Dark blotches at corners | two boxes share the same face, or a wall ends inside another | leave a 2 mm gap or let them overlap by 2 cm, never flush |
| Light blotchy | too few samples, or denoising is off | 64 samples and denoising; 128 for halls |
| Light leaks through a wall in the grid | wall thinner than 2 texels on the grid | draw walls at least 0.3 units thick on the wall map |
| Outside walls glow from within | inside lamps were put into the grid | only `spills` go into the grid (3.3) |
| Ground outside lit twice by day | live sun and stored sun both on | `w3_live_sun` must be 1 exactly when the `DirectionalLight3D` shows |
| Models shake far from town | origin not moved | 3.2; subtract whole cells first |
| 3D and 2D drift while the camera glides | camera read before it moved | take the middle of the screen from `get_viewport().get_canvas_transform().affine_inverse() * (visible size / 2)` in `_process`, with `process_priority` of the view at 100 (after hero and camera) |
| A sprite card leans or sinks into a wall | it faces the camera fully | a card stands upright, turned 45 degrees, its height stretched by 1.1547 |
| Fires hardly glow | the Mobile renderer cuts light above 2.0 | keep the brightest surface about 1.6, raise glow instead |
| Text on a sign is mirrored | the sign is part of a swapped set | make it a piece, place it at `sign` |
| Import takes no notice of the library's settings | an `.import` file from before is in the way, or another file in the folder fails | delete that `.import`, fix the failing file, run `--import` again |
| `smart_project` gives one giant island | everything is one smooth mesh | mark parts as separate objects before joining; `BAKE POOR` tells you |
| Blender: "Object has been removed" | a joined object is used again | keep names or collections, not objects |
| Stutter when a building appears | textures loaded on the main thread | `load_threaded_request`, then add one part a frame |

---

## 10. Stages at a glance

| Stage | Result | Ends when |
|---|---|---|
| 1 | One tavern in the engine, on the owner's phone, built two ways (finished, and from kit pieces), smooth and voxel | the owner has chosen between them and says yes to the look, and the frame rate is measured |
| 2 | One real street in the running game with the new view | the owner says yes; budgets hold outdoors |
| 3 | A whole generated town from any seed, light first; the new view becomes the default | the owner says yes; the full check passes |
| 4 | Meadow and forest at full quality with weather | the owner says yes |
| 5 | Swamp, desert, coast, mountains, dungeons, locations, effects; old art removed; all phones | the owner says yes; release build |

The game stays playable the whole time. A stage does not start before the owner has said yes to the one before it; the owner lifted that for stages 3, 4 and 5 (section 1). The closing yes of each stage is still to come: S3-35, S4-14, S5-29.

## 11. Changing this guide

If a step is wrong, write a `note` on your task saying what and why, and do the step the way that works. The coordinator changes this file and the stage file in the same commit. Never leave the guide saying something that is no longer true.

## 12. The owner's choice: a mix, and what it changed

The owner chose a mix on 2026-12-25 (section 1). `SetCatalogue` is asked first, `KitHouse` second, for every building: one type at a time can move from the kit to a finished set later, by adding the set's files.

**As it is since 31 December 2026:** every type of town building has moved. The owner approved finished sets for all of them, three shapes for most (`SETS.md`, the two tables "Finished" and "The further shapes"). The kit builds a house only where no finished set fits the lot and the side of its door (further shapes have doors to the south and east only). Inns and the jeweler are out of the game; the hero's homes are finished but shut. How sets work in the game: `handover/2027-01-01/HANDOVER.md`, part 4. The table and the list below show what was planned on 25 December.

| Finished sets | From the kit |
|---|---|
| taverns, inns, villas, castle, the three guilds, temple | homes, shacks, manors, all trades, bank, barracks, jail, hospital, fighting pit, stables, warehouses, farm buildings, the hero's homes except the villa |
| desert: tavern, temple, villa; a desert shell for inns, guilds, castle | desert: everything else, with the add-ons of S5-30 |

The owner named taverns, inns, guilds, temple, castle and villa as finished, homes and shops as kit. Buildings that fit neither word (manor, bank, barracks, jail, hospital, fighting pit, farm) were put with the kit by us, the cheaper way; any of them can be made a finished set if the owner wishes.

What was changed in the stage files:

| Tasks | Now |
|---|---|
| S2-07, S2-15, S2-27 (new) | `SetCatalogue` for finished sets, `KitHouse` for every other building, straight from `BuildingKit.assemble` and `InteriorLayout` |
| S2-08, S2-09, S2-10 | Stations of smithy and store; kit pieces for all six styles |
| S3-01, S3-02, S3-05 | Lots from the set or from a table of sizes; a set or a kit style for each building; both furnished kinds lived in |
| S3-37 (new), S3-16, S3-19 to S3-23, S3-25, S3-26, S3-30, S3-36 (new) | How the generator furnishes a room, then one task per group of trades |
| S3-14, S3-15, S3-17 (villas), S3-18 (castle), S3-28, S3-29 | Finished sets, as before |
| S5-20, S5-21 | The hero's homes from the kit at their new sizes; the villa is a finished set |
| S5-30 to S5-34 | Desert add-ons for the kit; three finished desert sets; shells for six halls. S5-35 was dropped, its work lies in S5-33 and S5-34 |

New besides: S2-24 (the newest `main`), S2-25 (texture memory, before the street), S2-26 (faults the reviewers found).

What did not change: ground, streets, light grid, hours, weather, water, trees, props, the owner's models, people and creatures, quality steps, dungeons, the moving over to the new view, the removal of the old art, bigger lots, the dropped buildings, a smelter in every smithy, open fronts, vines and flower boxes, desert cities.
