# Trade station art redesign (started 2026-12-05)

Status: **paused until the owner adds references** in `reference_art/stations/<trade>/`
(blacksmith, carpenter, tailor, cook, alchemist, warriors_guild, scribe, enchanter).
Ask what to take from each (shapes, materials, palette, lighting) before tier 1.

## Decisions (owner)
- Animation: **short loops** (4-8 frames) for forge, smelter, oven, cooking pot, cauldron, enchanter table
  (fire / bubbling / pulsing runes), plus additive glow sprites for dusk. Other stations static.
- **Footprints: redesign** (bigger signature pieces). Proposal to confirm: forge+anvil one 3x2 piece,
  smelter 2x2, carpenter bench 3x1/3x2, fletching 2x1, tanning rack 2x1, spinning wheel 1x1,
  leather bench 2x1, loom 2x2, pot 1x1, oven 2x1, cauldron 1x1, alchemist table 2x1,
  dummy 1x1, scribe table 2x1, enchanter table 2x1. Needs `data/settlement/furniture.json` + layout updates.
- Order: **Blacksmith first** (forge+anvil, smelter), tier 1 stills, then trade by trade.
- Pieces (17): forge+anvil (one shared asset), smelter; carpenter bench, fletching bench; tanning rack,
  spinning wheel, leather workbench, loom; cooking pot, oven; cauldron, alchemist table; training dummy;
  scribe table; enchanter table (crystals, glowing runes; rune colour to confirm).
- Open: 4 diagonal facings vs 8 (proposed 4); animation loops confirmed.

## Smith's hammer (owner request)
- New equippable item; the hero swings it with the **attack animation** while working the forge/anvil
  (`Hero._make_step`, `work(seconds, "swing", ...)`), holding it via `_hold_tool` / the weapon layer.
- Sold by the blacksmith (`data/shops.json` blacksmith `sells`) and general store if wanted.
- Needs: item def (`data/gear.json` weapon `smith_hammer`, or tool in `data/items.json`), layer art
  (`weapon_models.py`, `render_layers.py` VOX_METAL_WEAPONS, `hero_anims.py` WEAPON_ANIM, `HeroSprites.WEAPON_ANIM`),
  icon (`render_items.py`), combat entry if it is a weapon (`data/combat.json`), test update (`run_tests.gd` ~7560).
- **Decided (owner):** a **bag tool** held while smithing like the pickaxe, and **required** (must own one to
  smith; bought at the blacksmith). Needs: starter blacksmiths get one (`data/archetypes.json`), the brain buys
  one when missing (like `brain.gd` ~831 for pickaxe), `has_tool`/`tool_id` kind "smithing", `data/resources.json`
  tools map, offline/ledger paths, tests. Old saves without one buy one on first need.

## References received (2026-12-05)
`reference_art/stations/blacksmith/forge_anvil_ref.jpg` (stone chimney forge on a flagstone base, glowing arched
hearth and coals, anvil on a log stump), `smelter_ref.jpg` (round brick furnace with crucible of molten metal, tongs),
`reference_art/stations/carpenter/workbench_ref.jpg` (dark worn plank bench, vice, tool rack, shavings, planks below).
Common look: dark weathered materials, warm orange fire as the only bright accent, each piece sits on its own
cracked flagstone/plank base with debris, chunky blocky voxel detail.

## Footprints decided (owner, 2026-12-05)
- **All workbenches are 2x1** (carpenter, fletching, leather, alchemist/scribe/enchanter tables follow the same rule unless told otherwise).
- **Forge 2x2 plus a separate attached 1x1 anvil** (shared asset of two parts: the hero stands right at the anvil).
- Smelter: 2x2 (proposed, unconfirmed). Bases: small debris/flagstone patch blending into the floor (proposed).

## More references and decisions (2026-12-05)
Saved under `reference_art/stations/`: carpenter/fletching_bench, tailor/{tanning_rack,spinning_wheel,loom,leather_bench},
cook/oven, alchemist/{cauldron,table}, scribe/scribe_table, enchanter/enchanter_table.
- Tanning rack 2x1, spinning wheel 2x1 (2 animation frames), loom 2x1, leathersmith bench 2x1, oven 2x1, cauldron 1x1,
  alchemist/scribe/enchanter tables 2x1 (workbench rule), fletching bench 2x1.
- Cooking pot: reuse the existing campfire (`kit3_camp.py` `campfire`, tripod + kettle).
- Training dummy: reuse the existing art but improve it.
- Tier 1 for the blacksmith set rendered to build/stations_t1/ (awaiting owner feedback before tier 2).
- Looks: cooler/darker tailor and scribe woods; enchanter table has blue/violet glowing runes and crystal
  (the reference's colour: blue crystal, purple and white rune stones); cauldron has a swirling red brew; oven is a clay dome
  with a lit grated door.

## Rendering recipe for stations (2026-12-05)
Env switches (stations only, off by default so the town kit is unchanged), run from the repo root:
`KIT3_RICH=1 KIT3_GV_DIV=1.5 KIT3_FIRE_CELL=0.2 KIT3_FIRE_LIFT=0.1 KIT3_FIRE_BOOST=2 blender -b --python tools/blender/kit3_render.py -- stations build/stations_t2 --samples=32 --noshadow`
- `KIT3_GV_DIV=1.5`: chunky voxels (about 2 sheet px). `KIT3_RICH=1`: bevelled voxel edges, ambient-occlusion grime in crevices, bright worn edges.
- `KIT3_FIRE_*`: more and stronger fire lamps in the glow pass (firelight on the stone).
- `kit3_stations.blocks`: recessed joints, blocks inset by different depths, chipped corners, soot, warm tint near the fire.
- Preview board: `DUSK=1 python tools/blender/stations_montage.py <dir> <out.png> forge_set=<ref> ...` (dusk = day sprite darkened + glow, as in game).
- Known gaps: coals are big flat lumps, molten surface/crucible rim read flat, wood and tools still plain, no props like debris on the ground (no bases by owner decision).

## Status 2026-12-05 (look-and-fix loops)
- Tools: `tools/blender/stations_loop.sh <piece> <n>` renders one piece and draws a board against its reference
  (lattice-registered for forge_set / smelter / carpenter_bench_E via `stations_lattice.py`; bounding-box fit for the others via
  `stations_fit.py`; refs and boxes in `tools/blender/stations_refs.json`). `stations_stack.py` stacks boards.
- Builders: `kit3_stations.py` (forge, anvil, smelter, carpenter bench; `blocks`, `wood_box`, `coal_heap`, `molten`, saws) and
  `kit3_stations2.py` (fletching bench, tanning rack, spinning wheel + 2nd frame, loom, leather bench, oven, cauldron,
  alchemist/scribe/enchanter tables).
- Passes done: forge+anvil 9, smelter 8, carpenter bench 5 (target was 10 each); the ten new pieces 1-2 each.
- Still to do: 6-frame fire loops and the other facings (tier 2), glow/shadow sprites for the new pieces, cooking pot (reuse campfire),
  training dummy improvement, the smith's hammer item and `data/settlement/furniture.json` footprints.

## Status 2026-12-06 (more look-and-fix passes)
- Owner asked for 15 passes per piece, blacksmith +5. Reached so far: oven 6, cauldron 5, scribe table 6, enchanter table 5
  (others unchanged: forge+anvil 9, smelter 8, bench 5; fletching, tanning rack, loom 2; leather bench, alchemist table 1; spinning wheel 1-2).
- Fixes this round: oven dome in 0.1-high clay courses (smooth steps), mouth no longer filled with soot (fire now visible),
  stone arch; cauldron tripod taller/thicker, pot smaller, rings; desks (scribe, enchanter) turned and mirrored to the reference
  (cabinet left, slope high at the back, tall back board; `mirror_y` in kit3_stations2.py); slope formulas fixed in `desk_base`.
- Still open: rune circle blotchy (voxel size vs ring width), legs of the tripod stair-stepped, everything else on the earlier list.

## Status 2026-12-06 (15 passes each)
All 13 render ids (forge+anvil, smelter, carpenter bench, fletching bench, tanning rack, spinning wheel (+2nd frame, same builder),
loom, leather bench, oven, cauldron, alchemist/scribe/enchanter tables) have had 15 look-and-fix passes (boards in `build/stations_t2/<piece>_<n>.png`).
Note: later passes were small tweaks (proportion, colour, clutter); some boards were not looked at between passes.
Still open: fire/liquid loops, other facings, glow/shadow sprites for the new pieces, cooking pot (campfire reuse), training dummy,
smith's hammer item, furniture.json footprints, Godot integration.

## Critique vs references, 2026-12-06 (after 15 passes each) and the plan to close the gap
Root causes shared by every piece:
1. **Lighting/material**: refs are painted, with a warm key, soft AO and varied surface texture; ours are flat Cycles + bevel with one tone per material. Fix: per-material albedo noise at 2-3 scales, a stronger AO/cavity pass, rim light, warm bounce near fire, subtle colour break-up (stains, wear, dust).
2. **Curves and diagonals**: voxels staircase on rods, domes, tripods, wheels. Fix: build curved parts as smooth Blender meshes (curve/lathe/bevelled boxes) rendered in the same scene, or voxelize at 2x finer just for those parts; keep the chunky look for flat blocks.
3. **Clutter scale**: tiny props (nails, shavings, tools) fall under a voxel. Fix: model them 1.5-2x oversize and in higher contrast, or paint them as decals on the top face.
4. **Missing floor patch**: the refs sit on cracked flagstone/planks; owner said no bases, so ground contact must come from a soft contact shadow + debris only.
5. **Unlooked boards**: several late passes were not viewed; redo a viewed pass per piece.

Per piece (what is wrong, then steps):
- **Forge + anvil**: good silhouette, arch and glow. Gaps: chimney cap is a flat grey slab (ref: tapered, slightly bulging stack with a vent), stone is uniform grey (ref has big irregular blocks, soot streaks up the flue, warm orange wash on the front), anvil is a flat grey wedge and the horn is a stair-stepped point; stump has no log texture. Steps: taper the flue with 3 setbacks and a rim, add two soot gradients, vary block sizes (0.3-0.5) and a darker mortar, rebuild anvil as a smooth mesh with horn, waist, base and highlight, add bark ring and cracks to the stump, rework coal pile into discrete glowing lumps.
- **Smelter**: right ring height and glowing pot; but the wall is a flat band with vertical streaks, no visible bricks at this scale, pot is a lighter pattern than the molten pool, tongs are a stair-stepped line. Ref has a tall readable brick course, dark iron pot rim and a blackened furnace mouth. Steps: use brick courses 0.14 tall with running bond and a dark mortar line, render bricks on the front with jitter, thicken and darken the pot, mesh-model tongs, add glowing crack lines on the ring.
- **Carpenter bench**: shape OK, but ours is much more vertical and the top reads as striped planks; the ref bench is lower, with a thick solid top, split planks stored under it and a sawdust floor. Steps: lower the legs, make the top a few wide boards with obvious end grain, move the tool rack lower and wider, bring the plank store forward, put the vice on the near corner, replace the saws with a mesh saw, scatter oversize shavings.
- **Fletching bench**: correct layout and palette. Gaps: rack is stiff boxy frames (ref: a scrolled base and tall curving bows), bows are blocky, bowls look like grey puffballs, drawers are plain, the crossbow and arrows are hard to read. Steps: model the bows as bent mesh arcs, bowls as lathe meshes with feather fans, add a scrolled base, drawer fronts with panels and handles, 12 arrows in a visible bundle.
- **Tanning rack**: frame, hide and tub are present. Gaps: the hide is flat and pixel-blotched (ref: fur edges, red flesh patches, lace loops), frame is too wide/low, ref has a rope coil, stacked leather and stool nearby but ours are small blocks. Steps: make the hide a displaced mesh with a ragged outline and seven loops of lacing, steepen the frame, make a proper barrel with hoops, enlarge the leather stack and stool.
- **Spinning wheel**: the wheel is split in two arcs, the spokes are missing in the board, frame and wheel read as separate. Ref: one big spoked wheel on the left, a slim A-frame, a flyer on top, a treadle plank. Steps: build the wheel as a torus rim + 10 round spokes mesh, rebuild the frame with angled legs, add the flyer and bobbin, a wool tuft on the distaff in warm grey, treadle with a pitman rod; second frame turns the same wheel.
- **Loom**: strongest of the set after the oven; gaps are colour (ours bright red, ref near black with gold filigree), warp threads read as stripes, the woven cloth is a plain chequer, the trim is gold blobs. Steps: darken to near-black with warm highlights, finer warp with a soft alpha-like gradient, a tapestry with a figure pattern, carved posts with scroll tops, a thin gold inlay line.
- **Leather bench**: right size but the top still looks like a wooden shelf with grey blocks; the ref has an ornate carved bench with a draped hide, row of knives, punch tools, spools. Steps: darker carved panels with relief, drape a smooth tan hide over the edge (mesh), a clear knife set, two punch racks with brass tips, spools in leather colours, rope coil and bag on the floor if the footprint allows.
- **Oven**: close in tone and silhouette. Gaps: dome shows stepped terraces (ref: smooth with irregular stone patches), mouth is dark and the fire small, stone arch lacks size, log shelf is a box. Steps: make the dome a smooth mesh with a noisy stone-patch texture, enlarge the mouth and fire (animated later), thicker arch and iron frame with grate, a proper log shelf with split logs.
- **Cauldron**: pot, fire and table are all there but the tripod legs are staircases, the brew is an orange blob (ref: red swirl), the pot is too small and slab-sided. Steps: mesh-model the pot with banded ribs and handles, a spiral brew texture + glow, tripod from three bent iron mesh legs with the gothic arch on top, stone ring with chunky rocks and bright embers, bottles and a book/mortar on the table.
- **Alchemist table**: layout correct; the top is brown instead of dark stone, the iron arch is a plain gantry, flasks are blue-grey blobs, parchment is yellow blocks. Steps: stone top with chips and stains, an ornate arch with finials and hanging flasks (glass mesh), round-bottom flasks with coloured liquid, aged parchments with writing marks, a candle and skull, a carved front.
- **Scribe table**: orientation and slope now correct; gaps are the green felt stripes (ref: smooth dark-green felt), floating-looking candles, thin trestle and tiny book. Steps: smooth the slope with a mesh top, big open book and scroll, quills and inkwell in a box, candle holders with warm light, carved cabinet panels and a bracket leg.
- **Enchanter table**: orientation matches; the rune circle is a blotch, the slope has stripes, the crystal is a pale egg. Steps: draw the rune circle as a flat decal texture with glow, a faceted crystal on a tripod, scattered stones as smooth cabochons, glowing runes on a dark top, the carved base like the scribe table.
Not started: cooking pot (reuse campfire), training dummy.
Recommended order: set up the shared material/lighting upgrade first (one change, all pieces), then smooth-mesh parts for curved props, then re-run a viewed look-and-fix loop per piece starting with spinning wheel, cauldron, forge anvil, smelter.

## Status 2026-12-06 (shared material upgrade, step 1 of the critique plan)
- `kit3_render.py` RICH shader (stations only, `KIT3_RICH=1`): added world-position grain (fine `KIT3_GRAIN`=22 + broad noise, 0.72-1.25 brightness) and a height gradient (0.6 at the floor to 1.0 at 0.5 up) that multiplies the base colour before AO/edge wear. All 15 pieces re-rendered to `build/stations_all/` (contact.png).
- Result: surfaces read as worn wood/stone instead of flat tone; the floor-contact darkening gives a little grounding. Still open: smooth meshes for curved parts (step 2), then viewed per-piece loops (step 3: spinning wheel, cauldron, anvil, smelter first). Rim light / warm bounce not done yet.
- Step 2 started: spinning wheel was split into two arcs because its sampling box (z to 1.5) clipped the wheel (top at 1.58). Box now to 1.65, rim/spokes thicker: full wheel with 8 spokes. Board build/stations_t2/spinning_wheel_16.png. Next: cauldron, anvil, smelter.
- Cauldron pass 16: tripod legs thinned (0.05, base radius 0.62) so the pot reads as the main shape; brew colour shaded along the swirl. Legs are still stair-stepped (voxel limit): a smooth-mesh tripod is the remaining fix.

## Tier 1 full redesign (owner request 2026-12-06)
Owner: not happy with passes 1-16; redesign every tier 1 station at DOUBLE sheet width/height with the SAME voxel size in sheet px, matching the reference (materials, table props, proportions, colour).
- Mechanism: `KIT3_S2=4` (art scale 4.0, `kit3_pieces.S2` now reads it) + `KIT3_GV_DIV=3` (voxel half the world size = same px). Loop: `sh tools/blender/stations_loop4.sh <piece> <n>` (also finer bevel/AO/grain). Sheets must then carry "scale": 4.0 (drawn at 1/4 in game), to wire later.
- Rebuilt so far: spinning_wheel (bench on 3 turned legs, 10-spoke grooved wheel, mother-of-all with flyer/bobbin, distaff, treadle, stool with yarn ball and spindle, oil can, wisps). Next: forge+anvil, smelter, carpenter bench, fletching, tanning rack, loom, leather bench, oven, cauldron, alchemist, scribe, enchanter.
- Tier 1 redesign, session 2: cauldron (pot with ribs, boulders, slim tripod); forge: slab cap and floating lintel removed, taller narrower chimney (top 2.78), wider/lighter orange stump; smelter: front wall cut low so the inside shows, smaller offset crucible with spout, wider inner ring. `stations_lattice.py` now honours KIT3_S2. Open: forge hearth opening too narrow vs ref, coals still blocky cubes (coal_heap cell size at 1/132u), anvil horn spike, smelter brick courses.
- Tier 1 redesign, session 3 (all 13 ids touched): carpenter bench (chunky legs, short central saw rack), fletching (thin legs, brass pulls, rope coils), tanning rack (thicker ragged hide, 26 edge cords), loom (frame no longer red), oven (smooth dome, patches, simple stack), scribe (papers, scroll, seal, bigger book), enchanter (thin gold rune lines, dark faceted crystal), leather bench (dark hide), alchemist (bigger open book). Contact sheet: build/stations_t1/contact.png. Still not reference-grade: coal/ember cubes, anvil horn, felt/slope stripes, hollow glass flasks, cooking pot and training dummy not started, scale 4.0 not wired into assets/game.
- Detail pass (2026-12-06, after session 3): coal_heap lumps now 1-2 voxels wide and 5x as many (ember beds read as fine embers); FIRE_CELL 0.035 for point lights; anvil horn is a true tapering cone curving up; alchemist flasks are hollow glass shells with visible liquid (red/blue/green). Full render now ~19 min (glow pass heavier). Contact sheet build/stations_t1/contact.png.
- Owner changes 2026-12-06: forge hood now slopes from the arch up into the chimney; `bottle()` (shoulders, neck, lip, cork, coloured liquid) for the alchemist and cauldron-table bottles; cauldron tripod stands outside the pot; enchanter rune circle no longer clipped (its sampling box was too small for the slope); fletcher: one bowl removed, white feathers, only the front row of bows; carpenter: two big toothed saws (`saw_v2`) on a taller rack; oven one clay colour (jambs, lintel, step, chimney too); smelter wall via a rounded-square offset (constant thickness); spinning wheel drive band runs from the wheel groove to a whorl on the bobbin; tanning rack hide one leather colour, smoother edge, thicker frame legs. Two spinning wheels = the two animation frames (`spinning_wheel`, `spinning_wheel_2`, spokes turned).
- Fixes 2026-12-06 (owner screenshots): forge hood limited to X<1.42 so it stays behind the arch ring and corner straps; spinning wheel thread now runs from the wool tuft to the flyer and bobbin, stool left bare so the hero can sit; tanning rack grey scraper block removed, replaced by a draw knife (blade + two grips) on the lower bar. Boards: build/stations_t2/{forge_set,spinning_wheel,tanning_rack}_30.png. Full contact sheet not re-rendered after these three.
- Owner's three upgrades for ALL stations (2026-12-06): (1) RICH shader: bevel + AO kept, plus crevice grime (dark brown-black where AO is low, `KIT3_GRIME`) and rust on cool dark (iron) colours via noise (`KIT3_RUST`); (2) real firelight in the main render: `KIT3_DAY_FIRE=1` adds warm point lights (clusters of 0.3 u, `KIT3_DAY_FIRE_BOOST`=0.35) for every piece with glowing voxels (forge, smelter, cauldron, oven, alchemist, enchanter...), removed again after the day pass; (3) `blocks()` stonework: courses of varying height, stones of varying length, rounded corners, fewer cracks (thin diagonal fissures cut into some stones). Full sheet 19.5 min; contact: build/stations_t1/contact.png. Env switches live in tools/blender/stations_loop4.sh and /tmp/final4.sh (copy to tools if /tmp is cleared).
- Cauldron brew is now bubbling green (palette brew/brew_lt/brew_bub, 16 glowing bubbles + a few small ones). Board: build/stations_t2/cauldron_50.png. Glow sprite re-rendered with it; other pieces unchanged.
- Cooking pot + training dummy built (kit3_stations2: `cooking_pot` lit 1x1, `training_dummy` 1x1; both in PIECES2). Pot: fieldstone ring, burning logs and flames, wooden tripod standing outside a cast-iron stew pot on a chain, ladle, bowl, log seat, spilled vegetables. Dummy: crossed-foot frame, tapered burlap-and-straw torso with rope bindings, painted target, sack head, straw at arms/hem, shield, practice sword. No owner reference images existed for either (designed from the campfire/old dummy brief). Board: build/stations_t2/pot_dummy_2.png. Still to do: full sheet render with the 2 new ids, wiring.
- Cooking pot redone as a rotisserie (owner: it looked like the cauldron): stone fire trench with coals/logs/flames, two forked iron posts with collars, an iron spit carrying a glazed roast (legs tied up) with holding forks and a hand crank, drip pan, basting bowl and brush, log seat. Board: build/stations_t2/rotisserie_2.png (piece id stays cooking_pot).
- Rotisserie v3 (owner): roast is now a small trussed chicken (body, glossy breast, thighs, tied drumsticks, wings, twine, holding forks) toward the -Y end; a small iron pot hangs from the spit on a hook with a bail handle toward +Y. Board: build/stations_t2/rotisserie_3.png.
- Rotisserie v4: chicken scaled up ~2x each way (4x area; owner asked "quadruple height and width", read as the chicken) with breast lobes, folded wings, thighs, tied crossed drumsticks, neck flap, 26 crisp/glossy skin patches, twine, rosemary, fat drips; moved to cy=-0.27, hanging pot to y=0.42. Board build/stations_t2/rotisserie_5.png.
- Cooking pot back to the stewpot version (owner): pot half the earlier size, three straight wooden tripod legs (no kink), chain, ladle, bowl, log seat. The rotisserie is kept in kit3_stations2 as `rotisserie()` (not in PIECES2). Board: build/stations_t2/cookpot_3.png.

## Session 4 (2026-12-06): installed in game
- Sheets: build/stations_t5 (17 pieces x 4 turns, centre-rotated), forge 2x1 and smelter 1x1 (taller, `shrink(smelter(), (2,2,1))`) in build/stations_s2 / s3 (`KIT3_SMALL=1`, `KIT3_FACINGS=1`).
- `python tools/install_stations.py <dir>` merges a render into assets/rendered/buildings3/furniture{,_glow}.json as per-piece scale-4 entries (page prefix st_<dir>_); glow is dimmed to 30% and faded by a radial mask (no box). Order used: t5, s2, s3. `PREVIEW_SW=1` makes every facing draw the south-west art (dev only).
- Turn naming (rendered -> game facing): "" = E (front +x), "_S" = S (front +y, toward camera), "_W" = W, "_N" = N. (rot direction is the reverse of what its docstring says.)
- `BuildingKit.sheet` no longer overwrites a piece's own "scale" with the sheet's.
- Installed tags: forge, anvil, smelter, workbench (carpenter bench), loom, spinning_wheel (frame 1), drying_rack (tanning rack), oven, cauldron, training_dummy. No fire overlay (the art has baked embers).
- NOT installed (need a decision, no matching game tag): fletching bench, leather bench, alchemist table, scribe table, enchanter table, cooking pot, spinning wheel frame 2 (animation).
- Dev: `tools/station_gallery.gd -- S|E|N|W` (open floor, no walls), `--demo=craft --station=blacksmith|smelter|carpenter|bowyer|tailor` (hero walks to the workshop and works), `tools/station_gifs.py` (GIF per trade in build/shots/gif_<trade>.gif).
- Check (fast): 250 passed, 12 failed, all world-generation tests (marsh wading, towns seeds, nav cache, camp count, desert enemies), none in furniture/interiors.
