# Stage 4: meadow and forest

**Result:** open country at the quality of the town: real trees and grass that move, streams, roads, weather, creatures lit like everything else, and pictures with a frame and a focal point.

There is no biome called forest in the game: the meadow has woods in it (`TREE` cells, noise `forest`). This stage makes both.

**State, 1 January 2027.** Built ahead of its turn on the owner's word ("Start a helper to work on phase 4 as well"). Woods, grass, hills and weather are done; trees, forest floor, roads, water, nights and plants are in with something left, which `BOARD.md` names. Rivers (S4-07) are in, with falls, great rivers and their mouths. S4-13 and S4-14 come at the very end.

**Side by side:** trees (S4-01, S4-02), ground cover (S4-04, S4-05) and water (S4-07) are independent. Creatures (S4-12) are out of this plan: the owner makes them a project of their own afterwards (28 December).

---

### S4-01 The tree maker grows up
needs: S3-35
owns: `tools/world3d/tree_maker.py`, `shaders/world3d/leaf.gdshader`
size: L
gate: -

**Goal** One tool that makes a believable tree of any kind in three levels of detail.

**Read first** Task S2-14 (its first version). `MODELS.md` (Joshua tree and palms as examples of what a good crown looks like).

**Steps**
1. Move the tree code of S2-14 into `tree_maker.py`: species file in, `.glb`s out. Settings: height, trunk (thickness, bend, roots), branch angle and levels, crown shape, leaf clump picture, colours, dead branches.
2. Leaf clump pictures: a branch with 20 to 40 leaves modelled once per species, rendered flat to colour, normal and alpha (256 px), packed in one 2048 atlas for all species.
3. Shade inside the crown: vertex colour darkens towards the middle and the underside (openness from `bake_piece.py`).
4. Level 1: 4,000 triangles; level 2: 1,000; level 3: two crossed pictures of the tree itself, rendered from the game's own angle with colour and normal, so it takes light like the real one. At the game's fixed camera angle level 3 is nearly perfect: use it for everything that is not within 10 units of the hero, a road or a clearing.
5. Wind as in S2-14, also for level 3 (the upper half sways).

**Checks**
- One oak as levels 1, 2 and 3 side by side, day and night: a reviewer has to look twice to tell 1 from 3 at zoom 1.4.

---

### S4-02 The trees of the realm
needs: S4-01
owns: `tools/world3d/species/*`, `assets/world3d/pieces/tr_*`, `data/world3d/pieces/trees.json`
size: L
gate: -

**Goal** The owner's four kinds of tree and a giant oak, each in three shapes.

**Read first** `reference_art/world/`. The tree frames the old view uses for the meadow (`TerrainArt`), only for which kinds grow where.

**Steps**
1. Oak, birch, pine, willow (at water) as made in S2-29 (the owner's list, 2026-12-25), and a giant old oak (one per many screens, rank 2 landmark with a hollow). Each young, grown and old, autumn tint as a second colour set.
2. Undergrowth: hazel bush, fern, bramble, young trees, ivy and vines (also as pieces for walls and arbours).
3. Stump and fallen trunk per kind; the state "chopped" of `ResourceNodes` shows the stump, a young tree while it grows back, and the falling itself (tips over in 1.2 s, dust, gone).

**Checks**
- Sheet of all trees, day, golden hour, night; reviewer PASS.

---

### S4-03 Woods by the thousand
needs: S4-02
owns: `scripts/world3d/scatter_3d.gd`, `data/world3d/scatter.json`
size: L
gate: -

**Goal** Thousands of trees and plants for a few dozen draw calls, placed like a painter would.

**Read first** `WorldMap._draw_cell` (what the old view put on `TREE`, `ROCK`, `TALL_GRASS` cells). `ResourceNodes`.

**Steps**
1. Per chunk and level one `MultiMesh` per species, filled on a worker thread from the cells and the seed; place, turn, size (plus or minus 15%), tint.
2. A `TREE` cell carries a tree with its trunk near the middle of the cell (shift at most 0.25): the simulation chops exactly that cell.
3. Composition rules in `scatter.json`: species in groves by slow noise (not mixed at random); tall trees at the lower left and right of clearings and along the south side of roads, where they frame the picture; low bushes on the north side; edges of woods go down in steps: tree, young tree, bush, grass.
4. Decoration on free cells between trees (roots, ferns, stones, mushrooms), never on a cell the simulation calls walkable and busy (roads, paths).
5. Levels by distance to the hero with a short dither change; crowns in front of the hero dissolve (S2-14).
6. Shadows: trees cast into the sun's shadow map only within 14 units; further off a soft dark spot in the ground's openness channel.

**Checks**
- Dense wood at zoom 1.0: under 60 draw calls for trees and plants, 250,000 triangles; walking has no frame over 25 ms.

---

### S4-04 Grass you wade through
needs: S3-35
owns: `scripts/world3d/grass_3d.gd`, `shaders/world3d/grass.gdshader`
size: L
gate: -

**Goal** Living grass with flowers, bending in the wind and round feet.

**Read first** `GUIDE.md` 8.5 (density per step). `data/sway.json` (what the owner liked about the old sway). The skill `create_ground_assets` (colours of the approved grass, not its method).

**Steps**
1. Blades: tufts of 5 bent blades (15 triangles), `MultiMesh` per chunk of 8 x 8 cells, at most 9,000 tufts on the screen at 100%. Only cells of kind GRASS, MEADOW, BLOOM, TURF, OASIS_TURF; none on roads, yards, streets, under big trees.
2. The colour comes from the ground under the tuft (same noise and layers), darker at the foot, lighter at the tip, so grass and ground are one thing.
3. Three heights: short lawn, meadow (0.35), long grass (0.8, cells `TALL_GRASS`).
4. Wind: the same `w3_wind` as the trees plus slow waves running over the meadow.
5. Feet: up to 8 walkers near the hero press the grass away (their places as a small uniform array); it rises again over a second.
6. Flowers in patches of one or two kinds per 20 cells, not sprinkled evenly.
7. Light: sky, sun with light through the blade, light grid.

**Checks**
- Meadow at noon, golden hour and night with a torch: critic day and night PASS; `repeat` at most 0.15.
- 100% density costs under 2.5 ms on the flagship (`PerfProbe`).

---

### S4-05 The forest floor
needs: S4-03
owns: `shaders/world3d/ground.gdshader`, `data/world3d/ground.json`, `tools/world3d/pieces/forest.py`, `assets/world3d/pieces/fo_*`
size: M
gate: -

**Goal** Under trees it is dark, soft and full of small things.

**Read first** Task S2-04.

**Steps**
1. The ground shader turns turf into leaf litter 35 and forest floor 36 by tree density (a channel of the kinds map), with roots near trunks.
2. Pieces: `fallen logs`, boulders in three sizes (moss on the north side is allowed on rocks in woods, not on roofs), mushroom groups, root plates, ant hill, deer path, standing stone.
3. (Out, 1 January 2027. The owner: "I don't want ore rocks. Remove this work". No ore rocks above ground.)
4. Light patches: the crown's shadow moves over the floor by day (a scrolling noise in the sun's light where trees are dense).

**Checks**
- Three pictures in dense wood, day; critic and reviewer PASS.

---

### S4-06 Roads, bridges and waystones
needs: S3-35
owns: `shaders/world3d/ground.gdshader`, `tools/world3d/pieces/roads.py`, `assets/world3d/pieces/rd_*`, `data/world3d/pieces/roads.json`, `scripts/world3d/road_layer.gd`
size: L
gate: -

**Goal** Roads that invite you to follow them.

**Read first** `scripts/world/roads.gd`, `waystones.gd`. `reference_art/roads/`. The road kinds in `GroundBlend`.

**Steps**
1. Trade road: worn setts in the middle, earth and grass from the sides, two wheel ruts, puddles. Lane: earth with a grass strip in the middle. Both with soft, wandering edges (the kinds map gives cells; the shader wanders).
2. Pieces: stone bridge (one and two arches), wooden bridge, ford stones, milestone, signpost with arms towards real places, roadside shrine with a candle (rank 2 light), broken wagon, `wagon_full` with a trader now and then, fence bits, `street_light` within 30 cells of a gate.
3. Waystone: tall stone with runes that glow (group C) and slow motes; the portal effect for teleporting.
4. Every 25 to 40 cells of road one point of interest or light, from the seed, chosen with the light plan's rule of one focal point per view.

**Checks**
- Six road pictures incl. bridge, crossing, shrine at night: critic and reviewer PASS.

---

### S4-07 Water
needs: S3-35
owns: `scripts/world3d/water_3d.gd`, `shaders/world3d/water.gdshader`, `data/world3d/water.json`
size: L
gate: -

**The owner's words, 30 December.**
- Rivers: "Since we added a height map to the world, water should travel downhill, potentially even having waterfalls." "Water can also run out of mountains."
- Waterfall, version 1: "The waterfall looks very poor, I want you to really put effort into it". Version 2: "Soften and push" (soften the hard cliff edge in the grass and the glassy top of the broad fall, then full tests, then GitHub).
- Ponds: no trees in the water, greenery and rocks close to the edge, rocks under water in groups of varying size, no reflections ("I don't like that water look"), the blue water (C).

**Rivers, as built** (LandBrooks, RiverLayer, WaterFalls, BrookDress; `--brooks=0` = off; the falls come from `tools/world3d/pieces/falls.py`): a spring in the hills or out of a mountain, a stream that only runs downhill and widens, falls at ledges (broad, low, in steps, out of a mountain), an end in a pond. 55 rivers in the test world, 34 with a fall; nobody is cut off (wading, stepping stones). Since 31 December great rivers with a current run into the sea too (crossed at shallows only, the owner's word; `--mouths=0` = off; fbeae279), and the hero leaves a wake instead of circles (447ad904). Left: the hill beside the rock of a fall (three tries: `handover/2027-01-01/parked/README.md`); waterfall screens draw 160,000 to 202,000 triangles and 105 to 127 draws; `wf_tall` is built, but no place in the test world is high enough for it.

**Goal** Ponds, rivers and the sea that catch the light. At night the most beautiful surface in the game.

**Read first** `scripts/world/coast_field.gd` (`field_of`, `mask_for`: a smooth shoreline already exists), `water_system.gd`, `data/water.json`. `reference_art/water/`. The owner's water notes in the skill `create_ground_assets`.

**Steps**
1. One surface mesh per chunk with water, 0.22 below the ground, cut by the shore field in the shader. The ground goes down under it: 0.1 at the edge to 1.2 in deep water (vertex height from the distance to the shore).
2. Colour by depth: clear at the edge (the bed is visible), then green-blue, then dark. Kinds: pond, river (flows along `water_system`'s direction), sea (waves), swamp (S5-01), oasis.
3. Ripples from two scrolling normal pictures; a foam line at the shore that comes and goes; rings round wading walkers, rain rings.
4. Reflection by quality step: flat; sky colour by angle; **lamp streaks** (sample the light grid at four places away from the camera and stretch them along the screen's vertical, broken by the ripples: long gold streaks under a lantern); true mirror (Ultra: a second small camera under the water at half size, near things only).
5. Reeds, water lilies, stones and jetties at the edges, from `scatter.json`.
6. Wading and swimming people are cut at the water line by depth, no 2D clip needed.

**Checks**
- Pond, river, sea at noon, golden hour, and at night with a lantern: critic and reviewer PASS. Each quality step once.
- Cost on the flagship under 1.5 ms for a full screen of water.

---

### S4-08 Heights in the country
needs: S4-05
owns: `scripts/world3d/relief_3d.gd`, `scripts/world3d/ground_3d.gd`, `tools/world3d/pieces/cliffs.py`, `assets/world3d/pieces/cl_*`
size: L
gate: -

**Goal** The height levels 0 to 3 look like land, not like steps.

**Read first** `scripts/world/heights.gd`, `data/heights.json`, `WorldGenerator.relief_at`, `can_step`. Developer option `--demo=heights`.

**Steps**
1. Each level is 1.0 unit high in 3D (check that `Heights`' pixel lift agrees with 39.19 px per unit; use its value). Slopes and ramps are smooth ground; where `can_step` is false stands a cliff.
2. Cliff pieces (layer 40) for every edge and corner case, three variants, with grass hanging over the rim, fallen stones at the foot; roots and small ledges.
3. Stairs in rock and wooden ramps where the generator puts them.
4. Actors, props, trees and the light grid's walls use the height.

**Checks**
- `--demo=heights`: hero, shadow, taps and speech right on every level; pictures of six edge cases without a gap.

---

### S4-09 Weather
needs: S4-04, S4-07
owns: `scripts/world3d/weather_3d.gd`, `data/world3d/weather.json`, `shaders/world3d/fx_*.gdshader`
size: M
gate: -

**Closed 30 December:** all five kinds approved, on GitHub since 29 December (`handover/effects_weather/HANDOVER.md`).

**Goal** Five kinds of weather that change the light, for the eye only.

**Read first** `GUIDE.md` 5.5. Task S1-10.

**Steps**
1. Clear, cloudy, mist, rain, storm (no snow: owner, 28 December). Chosen from the seed, day, hour and biome; changes take five game minutes. No effect on the game's rules.
2. Rain: 300 streaks near the camera in one mesh, rings on water and puddles, wetness of ground and roofs rises over a minute and dries slowly. Lamps mirror in wet streets: this is the best night picture of the town, so it should rain there one evening in five.
3. Mist: two or three large soft planes with slow noise, thicker over water, lit by the sky and the grid; it hides the far edge of the picture.
4. Storm: wind to double, lightning as a 0.15 s sky flash, dark clouds' shadow.
5. Cloud shadows: a slow noise in the sun's light over the whole land.

**Checks**
- The same six places in all five kinds: 30 pictures on a sheet, critic PASS for at least 26.

---

### S4-10 Light and life in the wild
needs: S4-03, S4-04
owns: `scripts/world3d/ambient_life.gd`, `scripts/world3d/wild_lights.gd`, `data/world3d/ambient.json`
size: M
gate: -

**The owner, 1 January 2027 (local time):** "Skip birds and deer." here; they come as animals to hunt in S5-38. Left in this task: sun shafts and butterflies by day.

**Goal** Rule 1 and rule 7 also hold where nobody lives.

**Read first** Tasks S3-06 and S2-19.

**Steps**
1. `WildLights`: for each area of 24 x 24 cells one focal point from the seed: a moonlit clearing (a cool pool of light with fireflies), glowing mushrooms, a camp's fire, a shrine, a lit window far off, the old oak with a lantern, sun shafts by day. Between them darkness.
2. The hero carries his own light (torch, lantern): warm, reaching 5 units; it is always one of the lights of a night view.
3. Sun shafts through crowns by day and moon shafts at night where a clearing meets the wood (`shaft`, 3 to 5 per clearing).
4. Life: butterflies, dragonflies at water, birds that fly up, deer that look up and run (view only, far from the hero), falling leaves, fireflies, owls' eyes.

**Checks**
- 24 random night pictures in the meadow: critic PASS for 18 or more.

---

### S4-11 Things to gather
needs: S4-04
owns: `scripts/world3d/forage_layer.gd`, `tools/world3d/pieces/forage.py`, `assets/world3d/pieces/pl_*`, `data/world3d/pieces/forage.json`
size: M
gate: -

**Goal** The 12 wild plants, fishing spots and ore, recognisable at a glance.

**Read first** `data/foraging.json`, `scripts/world/foraging.gd`, `forage_view.gd` (`visible_spots`). `docs/plans/gathering-crafting-system-v8.md`.

**Steps**
1. Twelve plants, each with its own outline and one strong colour, 400 triangles, a faint glint so the player finds it. No grass within half a unit.
2. Picked: a short pop and a bare patch, then regrowth.
3. (Out, 1 January 2027: no ore rocks above ground, the owner's word.)

**Checks**
- Sheet of all plants and ores with names; a reviewer who has read `foraging.json` tells them apart.

---

### S4-13 The meadow is judged
needs: S4-05, S4-06, S4-08, S4-09, S4-10, S4-11
owns: `data/world3d/shots.json`, `docs/plans/world_rebuild/critic_meadow.md`, `data/world3d/scatter.json`
size: L
gate: -

**First check done, 31 December:** 139 random places (`critic_meadow.md`), five faults mended and approved (8924f552). Left: a second check now that the great rivers are in; graveyards, 463,000 to 778,000 triangles (measured: `handover/2027-01-01/parked/README.md`); the phone, at the very end.

**Goal** The same proof as for the town, in the country.

**Read first** Task S3-34.

**Steps**
1. `shots3d.gd -- --random=120 --where=meadow`: half in woods, a quarter on roads, a quarter at water; day, golden hour, night, three kinds of weather.
2. Work on causes as in S3-34, at most three rounds, until 90% pass and a reviewer finds at most one bad picture in 24.
3. Measure on the phone: dense wood, meadow with full grass, river in rain; a ten-minute walk.

**Checks**
- Figures in `critic_meadow.md`; the table in `measurements.md`; budgets of 8.4 met on the flagship.

---

### S4-14 The owner walks in the forest
needs: S4-13
owns: `docs/plans/world_rebuild/measurements.md`
size: S
gate: owner

**Goal** A yes for the last and longest stage.

**Read first** `GUIDE.md` 10.

**Steps**
1. `check.ps1 -Full`; merge `world3d` into `main` after the yes.
2. Send: 8 pictures (clearing by moonlight, road with shrine, river in rain, long grass with hero, old oak, dense wood by day, storm, camp fire), a one-minute recording, phone numbers, time and usage against the plan.
3. Ask which of the places of stage 5 come first: swamp, desert, coast and docks, mountains and mines, or the hero's home. Set the order on the board with notes.

**Checks**
- Full check passes. The owner's answers stand in `GUIDE.md` 1.
