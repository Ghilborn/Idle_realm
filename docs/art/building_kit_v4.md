# Building kit v4: 3D roofs, walls, floors and stairs (started 2026-12-19)

Owner brief (2026-12-19): "2026 AAA mobile" quality; build highly detailed real 3D pieces with depth instead of
stacked cubes, starting with roofs (e.g. a real shingled roof). Keep them smooth 3D for now; they may be voxelised
later.

## Decisions (owner, interview 2026-12-19)

- **Smooth 3D** coverings (the proof showed voxelising adds 1 px stair lines across every tilted slate; finer voxels
  help little). Pre-rendered sprites as before; walls stay kit v3 voxels for now.
- **Coverings:** slate, clay tiles (classic orange-red terracotta), log cabin, hay (thatch). A living (turf) roof was
  made and dropped by the owner the same day.
- **No wear** (no chips, stains, slipped or replaced slates); colour varies only within each material.
- **Ridges and edges (chosen for the owner):** slate: dark stone ridge cap, plain timber barge boards and fascia;
  clay: half-round clay ridge tiles; hay: a thick bolster ridge with hazel liggers, rounded verges (no boards);
  log cabin: split-log ridge, weight poles across the boards, purlin and plate log ends past the verges (log cabins
  traditionally used long hand-split boards on log purlins, held by weight poles; later cedar shakes).
- **Pitches:** slate and clay steep and shallow; hay steep (shallow too, so farm buildings on shallow plans match);
  log cabin shallow only.
- **Not in the game yet** (owner 2026-12-19: nothing goes into the game until he approves the work). The sheets are in
  `assets/rendered/kit4/` (left out of the Android export), which the game does not read. Suggested use when approved:
  slate for common, wealthy and civic; clay mixed into common streets; hay for farms and slums; log cabin for log
  buildings. Same piece ids as the kit v3 roof sheets, so swapping a sheet in is a copy.

## Walls, doors, windows, floors and stairs (owner brief 2026-12-19, evening)

Brief: several wall styles (today's look, stone, stone ground floor under today's look, red brick, log cabin,
sandstone, plus any Ultima Online styles missing), walls with real depth (round logs, stucco relief, worn and rounded
stones and bricks, never flat colour), floors with depth, proportionally right stairs, high quality doors, wood grain on
every exposed piece of wood, roofs without parallel ridges, nothing into the game until approved.

- **Styles** (`tools/blender/wall3d.py` `STYLES`): `timber` (today's dark oak frame over warm stucco, fieldstone
  plinth), `stone` (coursed ashlar), `sandstone`, `brick` (red, running bond, soldier courses over openings,
  fieldstone plinth), `log` (round scribed logs laid tight, crossed log ends at the corners), and the Ultima Online
  extras `marble`, `fieldstone` (rubble), `plank` (wood clapboard with corner boards), `adobe` (thick whitewashed
  stucco with vigas), plus the recolours `limestone`, `bluestone`, `greybrick`. Ultima Online's house list shows
  stone, limestone/lightstone, fieldstone, sandstone, marble, bluestone, brick and greybrick, light brick and
  whitewash (adobe), wood, wood and plaster, log and thatched houses.
- **Stone ground floor under today's look** needs no sheet of its own: ground pieces from `walls4_stone`, upper pieces
  from `walls4_timber` (preview `house_stone_timber.png`).
- **Owner feedback 2026-12-19 (morning), done:** log walls without chinking (scribed logs laid tight, radius 0.16,
  a third thicker than before); recessed mortar on stone (joint 0.02, set back 0.034) and brick (joint 0.016, set
  back 0.022), rounder stone edges (bevels 0.024 to 0.032, three segments), bricks with soft dents (shader); at a
  corner the wall backing and mortar bed stop behind the other wall's facing, so only quoins show there.
  `kit4_roof_house.py` now draws in the game's order (walls, plinths and posts by u - v with the kit's offsets; roof
  pieces by RoofPlan's key, gable columns before the roof cell beside them) and puts a plinth corner at every
  vertex: the notches along the verge and the posts over nearer walls in the first previews came from the old order.
- **Owner feedback 2026-12-19 (afternoon), done:** the game never draws a roof slope that faces away (RoofPlan's
  hidden cells), so the gable wall columns now carry what shows of the roof over them (the verge of the far slope;
  `gx_dn0` / `gy_dn0` also the back eave corner) as `<id>_rim` pieces in every roof sheet, in that sheet's own
  covering, while the gable sheets hold the wall only (to draw: the column, then its `_rim` from the roof sheet,
  rank 1 between RoofPlan's gable rank 0 and plane rank 2; BuildingKit needs that one line when the kit goes in); a roof piece whose side lies on a roof's outer edge owns the boards
  hung outside it (the eave fascia used to fall outside every piece and show as a black cut); door pieces carry
  their own plinth (the game lays none across a doorway); doors 0.74 x 1.74 (were 0.56 x 1.94); timber frames
  with a post on every cell edge, one rail per storey, openings framed post to post, braces only in gables, and daub
  panels that bulge between their timbers; one stone or brick pattern per style for every piece (plain2 is plain),
  and no Bevel shader node (it lit each piece's cut like a worn edge, a seam on every cell).
- **Owner 2026-12-19 (evening), done:** L stairs (`stairs4_l`, `stairL_<wood|stone>_<px|nx|py|ny>_<l|r>_<foot|turn|head>`):
  4 straight steps in the foot cell, 4 winders turning in the next cell about the inner corner, 4 straight steps in
  the head cell beside it, the same 12 risers of 0.178 and 0.25 treads, handrail on the open inner side, 3 cells in an
  L against two walls; the gable walls run on over the corners (no notch at the back corner); street doors get two
  stone steps from the ground up to the sill (not the inner faces of interior doors); cut faces at piece edges are
  held out (transparent), so a neighbour's real surface shows there instead of a black cap.
- **Owner 2026-12-19 (late), done in preview:** the gap where the roof met the back wall: the game draws no back slope,
  so the space under the back eave past the back wall showed through between the corner post's top and the barge
  board. The gable wall now runs on under the back eave (`BACK_RUN` 0.45 in `kit4_roofset.py`) and stops 0.11 under
  the roof's top (`GABLE_CUT`, just under the 0.13 barge board) instead of 0.22, so it meets the barge board.
  Only `gx_dn0` / `gy_dn0` change (in every style's gable sheet).
- **Owner 2026-12-19 (late), preview:** flat roofs for the stone and sandstone styles (owner's reference: a paved
  roof behind a low wall with taller corner posts), sheet `roofs_flat_<style>` (`kit4_walls.py --flat --style=<s>`,
  model in `flat3d.py`), every piece anchored at the storey top: `flat_deck` and `flat_deck_<sides>` (one cell of
  running-bond paving; `<sides>` from ny, px, py, nx and the corners name the parapets beside it, which only cast
  their shadows on it), `parapet_L` / `parapet_R` (front runs: outer face, coping, a cornice course at the foot),
  `parapet_back_L` / `parapet_back_R` (the far +y and -x runs, their inner face), `pier_front|left|right|back` (the
  corner piers). Draw order: all deck cells, then parapets by u + v like walls, then the piers (each pier piece
  redraws the parapet ends in front of it). Compose check: `kit4_roof_house.py ... --flat=roofs_flat_<style>`.
  Back parapets are drawn before the deck cells (cells by them stop at the parapet's inner face), so what stands
  on the deck in front of them is drawn over them. Roof hatch (owner asked, same day): `flat_hatch_<y|x>[_py|_nx]`,
  a stone kerb round an opening in the paving, the shaft lined in the wall stone, a wooden stair coming up to the
  far edge (its treads show through the opening) and the plank lid standing open on the side away from the camera;
  the building round the shaft is a held-out (transparent) solid so the shaft's outside never shows over the walls.
  No hatch in a corner cell (the pier, drawn last, would cover the lid). Compose: `--hatch=i,j,y|x`.
  Inside corners of an L roof: `parapet_inner` (vertex piece, after the two runs beside it); the run starting at an
  inside corner starts at the other run's face (`parapet(..., inner_start=True)`: overlapping stone lit black).
- **Owner 2026-12-19 (late): every style as an L, built by the game's own building process.** `tools/kit4_game_l.gd`
  (headless Godot 4.7.2) runs `BuildingKit.assemble` on an L house (block 4 x 3, wing 2 x 2, two storeys, plain common
  look) and writes the game's piece list; `tools/blender/kit4_game_house.py` draws it with the kit v4 sheets (`--kit3`
  draws today's art for comparison). Two kit v4 additions the game does not place yet, each one line in BuildingKit
  once approved: `<id>_rim` after every gable column, and at an inside corner `post_inner`, `post_inner_upper`,
  `plinth_corner_inner` (new in every walls4 sheet) where the game puts `post_outer` / `plinth_corner`. The chimney is
  still the kit v3 one. Roof cut faces are now held out (`roof3d.CUT_MARK`, set by kit4_roofset; holdout material in
  `mesh_object`): the cap and peak pieces of an odd-depth roof showed black sections. `roof3d.SPLIT_RIDGE`
  (opt-in, used by `kit4_house.py --shape=L`) fixes a cross wing as deep as the main roof cutting the main slope away.
  Owner follow-up: an inside corner piece must be drawn after the two edge pieces beside it (the game's +0.3 for a
  post put it before them, and their straight-run ends left a step at the corner): `kit4_game_house.py` adds 0.25 to
  its order (one more line for BuildingKit). Clay valleys are mortared in dark terracotta (`roof3d.valleys`), not grey
  lead, which showed between the barrel tiles. Known: on an odd-depth clay roof a few tile ends show where the valley
  cell meets the peak cell (the game sets the valley piece beside a peak there; the calibration has a full cell
  between them), mostly under the chimney the game puts there.
- **Windows (owner asked why upper floors are bare):** `BuildingKit._is_window` never puts a window in the first or
  last cell of a wall run and alternates the middle cells by storey, so a wall two cells long never gets one and a
  three-cell wall gets one on every other storey. A game change, for the owner to decide.
- **Depth:** every stone, brick, log, board and timber is a bevelled solid; stucco is a displaced relief sheet; mortar
  sits back; stones and bricks have random chipped corners and rounded edges; quoins run through the wall at
  corners. Patterns repeat every cell so pieces cut on cell edges meet.
- **Shader** (`tools/blender/kit4_mat.py`): wood grain (rings along each member's long axis, pores), stone mottling and
  pits, brick porosity, stucco trowel relief, marble veins, iron, glass; ambient occlusion in crevices, worn bright
  edges on stone and brick.
- **Openings:** windows with frames, mullion and transom, leaded panes (glow sprites at dusk), stone or wood sills and
  heads; doors of grained planks with strap hinges, studs, ring pull, frame and stone step; open doors swing inward.
- **Floors** (`floors4`): owner 2026-12-19: only planks and terracotta tiles stay (flagstone, cobble and marble
  dropped), made "far more 3d" by `kit4_floor3d.py`: height fields straight on the voxel lattice (thin solids sampled
  down flattened them). Planks: 10-voxel boards on 1-voxel gaps 6 px deep, one or two butt joints a row, each board
  length a px or two higher or lower, rounded worn edges, grain, knots, nail heads. Tiles: four by four a cell, flat
  faces at their own heights with rounded chipped rims on grout joints sunk 5 px, burnt and pale tiles. Both repeat
  every cell, and a cell's edges run along a gap or joint so sprite seams hide there; the walls of gaps and joints
  hang a few px under a cell's front edges, which the cells in front cover. Owner 2026-12-20: a flagstone floor too,
  stones of mixed sizes (a random ashlar, mortar sunk 4 px), in three variants (`floor_flagstone`, `_flagstone2`,
  `_flagstone3`) that share the stones along the cell's edges, so cells mix them in any order (pick one per cell by a
  hash) and a big room shows no repeat; their pieces reach 1.5 voxels past the cell, so sprites overlap. **Stairs** (`stairs4`): 12 risers of 0.18 over 3 cells (treads 0.25), rounded nosings, stringers,
  newels, handrail and balusters; wood and stone; bottom, mid and top cells for 4 directions. The cells are cut a
  little toward the foot of the flight (0.02), so the riser on each cell border stays whole in the higher piece
  instead of becoming a black cut face; the end pieces own the flight's ends.
- **Gable end walls** (`roofs_steep_gables_<style>`): the gable wall columns of `roofs_steep` (`gx_*`, `gy_*` up, down,
  peak and flat) rebuilt in each wall style under the 3D roof, with an attic window, by
  `kit4_roofset.py --style=<style>`. A house uses the roof sheet for the roof and this sheet for its gable columns.
  Not yet for `roofs_shallow` or the `_t` / `_s` variants.
- **Sheets** (`tools/blender/kit4_walls.py`): `walls4_<style>` with the kit v3 ids (plinth, wall plain/plain2/window/
  door closed/open, upper plain/window, interior plain/window/door, stub plain/window/door, post_outer and
  post_outer_upper, plinth_corner), anchors and L/R facings, plus `_shadow` and `_glow` twins. Heights are the common
  set's (plinth 25, storey top 192 sheet px).
- **Previews** (`tools/blender/kit4_house.py`): a two-storey 3 x 2 house per style with its roof, and cut-away rooms
  showing each floor with a stair, inner walls and an open door.

Commands:

    python tools/blender/kit4_house.py -- <out> --style=stone [--upper=timber] [--roof=clay]
    python tools/blender/kit4_house.py -- <out> --room=planks --style=timber
    python tools/blender/kit4_walls.py -- assets/rendered/kit4 --style=<style> | --floors | --stairs
    python tools/blender/kit4_roofset.py -- assets/rendered/kit4 --style=<style> --only=gx_up0,...   # gable columns
    python tools/blender/kit4_roof_house.py <out.png> assets/rendered/kit4 --walls=assets/rendered/kit4 \
        --wsheet=walls4_<style> --gsheet=roofs_steep_gables_<style>                  # a house from the pieces
    python tools/blender/kit_imports.py --v4          (lossy WebP imports for the kit4 folder)

Defaults chosen overnight (owner to confirm): common set heights for every style; window 0.52 x 0.78 (sill 0.98),
door 0.56 x 1.94; wall thickness 0.20 (timber, plank), 0.22 (brick), 0.24 (stone styles, log), 0.26 (fieldstone),
0.28 (adobe); slate roofs for stone, brick and marble houses, clay for sandstone and adobe, hay for fieldstone,
log-cabin boards for log and plank.

## How it works (roofs)

- `tools/blender/roof3d.py` models a covering on the roof specs kit3_style / kit3_roofset already use: each spec is
  the minimum of linear planes (two slopes, hips, a flat deck at `zmax`) inside its rect, a roof of several specs is
  their maximum. Each facet (one plane of one spec) is a convex plan polygon, cut where another spec's roof lies above
  it (dormer backs, cross gables). Units are laid course by course on contour lines (`e_n` courses per step of height),
  their joints periodic in one unit along the ridge, so a repeated cell piece tiles. Every unit is a bevelled convex
  slab (`Prism`: origin, frame, outline, half thickness); poles, logs and ridge tiles are n-gon prisms (`rod`).
  Caps go on every convex crease (ridge, hip, deck edge), valley strips on the creases between specs, boards or logs
  on eave and verge edges, a roof body under the covering.
- `tools/blender/kit4_roofset.py` replaces kit3_roofset's `render_piece`: the same piece ids, calibration roofs,
  anchors, steps, ownership rectangles, ground shadow and glow sprites; the covering mesh is cut to the piece's plan
  rectangles (bmesh bisect, cut faces closed) and only that part is seen by the camera, the rest of the calibration
  roof casts shadows and bounce like the voxel context. In the plain roof sheets the gable wall columns stay kit v3
  voxel walls; `--style` renders them in a v4 wall style instead (sheet `<roof sheet>_gables_<style>`).
- `tools/blender/roof3d_proof.py` renders one gable over a 3 x 2 house: `--mode=current|smooth|vox|r3`.
- `tools/blender/kit4_roof_house.py` assembles a house from a roof sheet the way the game draws pieces (approximate
  plan: eave, mid, cap rows and the +x gable columns) for side-by-side checks of two sheet folders.

## Commands

Blender 5.3 runs as a Python module too (`pip install bpy==5.3.1` with Python 3.13), so the renders also run without
the Blender app; with the app use `blender -b --python <script> -- <args>`.

    python tools/blender/kit4_roofset.py -- assets/rendered/buildings3 --cover=slate                    # roofs_steep
    ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow python tools/blender/kit4_roofset.py -- <out> --cover=slate
    python tools/blender/kit4_roofset.py -- <out> --cover=clay                                          # roofs_steep_clay
    ROOF_COVER=thatch python tools/blender/kit4_roofset.py -- <out> --cover=thatch                      # roofs_steep_thatch
    ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow python tools/blender/kit4_roofset.py -- <out> --cover=log

About 8 to 15 minutes per sheet on 4 CPU cores (`--samples=48`).
After a render: `python tools/blender/kit_imports.py --v3` (lossy WebP imports), then `tools/check.ps1`.

## Voxelised, and in the game (owner 2026-12-19, night)

Owner decisions: keep five wall styles only (timber, fieldstone, sandstone, log, adobe); fieldstone, sandstone and
adobe also have flat roofs; the kit is voxelised before it goes into the game ("You need to voxelized the kit first"),
then the voxel previews were approved and the kit installed ("Approved, install into game").

- Voxelising: `K4_VOXEL=1` makes `kit4_walls.py` and `kit4_roofset.py` sample the 3D solids on the kit v3 lattice
  (`tools/blender/kit4_voxel.py`, 1/66 unit, one sheet px high) and draw them as kit v3 voxels (`kit3_render`
  materials). Thin solids fill at least one voxel (glass panes), a gable wall is clipped under its roof planes, cut
  faces against the context are held out, held-out solids (a hatch's shaft) stay held out, and the lattice is
  cropped to the piece. The full-quality render is split across helpers: `docs/plans/kit4_render_split.md`.
- Adobe flat roof: plaster parapets and deck with no joints or chips (`flat3d._st`), no roof beams through the
  parapet (the vigas stay under it).
- In the game: `data/building_kit.json` `kit4` and `BuildingKit` (kit v4 section). A building of a covered base set
  picks a style (weighted, `set_styles`), its walls from `walls4_<style>` (common heights), its pitched roof from the
  roof planner with the style's covering (`styles`: slate for timber, thatch for fieldstone and log steep, log
  shallow, clay for sandstone and adobe), gable columns from `roofs_<pitch>_gables_<style>` with `<id>_rim` from the
  covering sheet right after, or a flat roof (`flat_chance`, where `flat_fits`). Inside corners draw `post_inner`,
  `post_inner_upper`, `plinth_corner_inner` after the walls beside them; upper posts are `post_outer_upper` at their
  storey's base. Shops with open fronts, castles, barns, villages and farmland keep kit v3. Sheet names carry the
  `kit4/` prefix (read from `assets/rendered/kit4/`). Tests: `--only="kit v4"`. A street of a city as the game lays
  it out: `tools/kit4_city.gd -- --seed=7 --out=<json>`, then `python tools/blender/kit4_city_shot.py <png> <json>
  --around=x,y --cells=12`.

## Not done yet

- In-game check at phone size on the owner's machine (the cloud check runs headless: `tools/check.sh`).
- Towers, town walls, docks, furniture, props, shop fronts, jetties, porches and lean-tos in kit v4; T-joint
  posts; flat roofs on inside corners that face away from the camera.
- Assigning log cabin roofs to buildings; the old roof rows (pre-layout-5 buildings, villages, farmland)
  still draw kit v3 roof slices.

## Round 3 (owner 2026-12-19/20)

- Castles: wall style `castlestone` (the fieldstone rubble with stones about twice the size, `rscale` 1.9; slate
  roofs; flat with battlements wherever the outline allows: merlons two a cell on the coping, `flat3d.MERLON_*`).
- Barns, farmhouses, villages and farmland: log cabins.
- Shop signs: the 12 designs of `docs/art/shop_signs.md` (no enchanter building) voxelised from their meshes' surface
  (`kit4_walls.sign_part`), sheet `signs4`, hung beside the street door by `BuildingKit._sign` (old small signs for
  the other trades).
- Floors: planks (timber, log, kit v3 buildings), terracotta (sandstone, adobe); fieldstone and castles take a
  flagstone when the sheet has one (planks and terracotta till then).
- No open shop fronts (owner 2026-12-20): every shop is drawn in kit v4 with ordinary walls (`keep_v3_shops` off).

## Round 4 (owner 2026-12-20)

- Chimneys: brick stacks in wall3d's red brick (`chimney3d.py`, sheet `chimneys4`, ids `chimney`, `chimney2`,
  `chimney3` as kit v3), interlocking at the corners, a corbelled band, a stone cap and clay pots.
- Fortifications: `fort3d.py` rebuilds kit v3's 52 fort pieces in 3D rubble, the town set in fieldstone and the castle set
  in castlestone (sheet `fort4`): walls with battlements and a wall walk, arrow loops, octagonal towers with corbelled
  parapets and slate spires, gatehouses with voussoir arches, oak leaves, portcullis, machicolations, the water gate.
- Indoor stairs: `stairs4` (wood in timber and log buildings, stone elsewhere), with 2-cell flights added.
- Player houses: drawn by the kit like settlement buildings (cottage timber, log cabin log, stone house fieldstone, villa
  sandstone, tower and keep castlestone).
- Removed: flower boxes, ivy, vines, the old small signs, the wilds hut (no longer placed since save version 5).
