# Building kit spec (milestone 14.11, approval-ladder tier 0)

The procedural city kit is all original voxel art built in Blender (`tools/blender/kit_pieces.py`),
rendered piece by piece with `common.camera()`/`common.lights()` and assembled in game on the
64x32 diamond grid. No old building art, materials or designs are reused. The research behind
it is in `docs/art/medieval_buildings.md`. The tier-1 stills are in `docs/mockups/art/`.

## 1. Units and fixed sizes

| Thing | World units (1 = tile edge) | Screen px (display) |
|---|---|---|
| Tile | 1 x 1 | 64 x 32 diamond |
| Storey (floor to floor) | 2.14 | 84 |
| Hero | 1.79 | ~70 |
| Door opening | 0.56 wide x 2.04 | ~25 x 80 (double door 0.84 x 2.25 = 88 px) |
| Window | 0.34 wide, sill 0.87, head 1.68 | sill 34, head 66 |
| Height level | 0.82 | 32 |
| Wall thickness | 0.22, centred on the tile edge | ~10 px across |
| Jetty overhang | 0.32 | ~14 px out, plus the joist shadow |
| Voxel | 0.0227 (~1 display px) | sheets at 2x: 1 voxel = 2x2 sheet px |

1 unit of height = 39.2 screen px (`kit_pieces.pxh()`). Light comes from the upper left, so the
**-Y face (screen lower left) is lit and the +X face (lower right) is shaded**. Mirroring a
piece would put its light on the wrong side, so every directional piece is rendered in both
facings: **L** (wall along X, face -Y) and **R** (wall along Y, face +X).

## 2. Snapping and assembly

- **Edge pieces** (walls, doors, windows, fences, wall runs, cliff faces) span one tile edge,
  centred on it. The anchor is the edge midpoint at the piece's base z (level x 32 px +
  storey x 84 px). Runs are axis-aligned only, with no curves or diagonals.
- **Vertex pieces** (corner posts and quoins, inner corners, T-joints) sit on grid vertices and
  cover the wall ends, so edge pieces never need mitred ends. Use an outer corner where two
  outside walls meet, an inner corner on an L-plan re-entrant, and a T where an interior wall
  meets an outside one.
- **Cell pieces** (floors, stairs, furniture, roof slices, props) are anchored on the cell centre
  with their feet on the diamond.
- **Storeys** stack at +84 px. A **jetty** storey uses the same grid edges but its street-side
  wall sprites carry a 0.32-tile outward offset, plus a *jetty beam* edge piece (bressumer and
  joist ends) under it.
- **Roofs** are cut into **slices one tile long along the ridge**, for spans (across the ridge)
  of 2, 3, 4 tiles (5 for civic halls). Pieces: mid slice, near gable end, near hip end, far end
  (hip, or a plain closed gable back), for ridge along X and along Y. **Gable triangles** are
  wall-set pieces per span and facing (they carry the district's wall material). Civic sets have
  crow-stepped gables. Pitch: thatch 50°, tile 50°, slate 50–56°. Eave overhang 0.2 tiles.
- **Sorting:** each piece Y-sorts by its anchor cell like the rest of `WorldMap`. An edge piece
  belongs to the cell inside it on the viewer side, so it draws over the room behind it.
- **Cut-away (hero inside):** the roof and the storeys above the hero are hidden in code (no
  art). The viewer-side walls (L on the -Y edge, R on the +X edge) swap to **cut stubs** (24 px
  of wall with a dark section top). The far walls swap to **interior faces** (plaster or stone
  inner side, same openings). The stubs keep the door gap and window sills, so the room still
  reads.

## 3. District material sets

| Set | Walls | Frame / trim | Roof | Door / accent |
|---|---|---|---|---|
| slum | mud daub #5e4b36–#8a7154, rough posts | dark post #2a2119 | ragged thatch #3e3420–#76633c | grey plank #57514a, no paint |
| common | limewash #a8987a–#cdbf9e, timber frame, rubble plinth #45413a | oak #1e1610–#35271b | clay tile #5a2618–#8a4630 | oak door; dull green shutters #34412f |
| wealthy | dressed sandstone below, close-studded oxblood frame #2e1410 over ochre #c9aa72 | sandstone trim | slate #22262c–#3e454e | walnut, studded; oxblood accents |
| civic | limestone ashlar #7f7b71–#a39e90, quoins #b0aa9a | light trim, buttresses | dark slate #1d2126–#363c45 | double doors; crimson banners #5a1612 |
| castle | granite #2f2d2b–#6e6a64, coursed | grey trim | slate caps; mostly crenellated flat tops | iron #1c1a19; black-crimson banners |

Grit: a darker plinth band, per-voxel colour jitter, soot near chimneys and forges, moss on
thatch. Barns and farmsteads use the slum frame with common thatch. Docks and warehouses use
the common set with plank variants.

## 4. Piece families and counts

Counts are separate sprites, with facings L/R counted.

**A. Walls (5 sets, ~31 each = 155).** Per facing: exterior plain (2 variants), window, door
frame, shop front (open with awning and counter / closed; common and wealthy only), wide cart
door (workshop, barn), upper-storey plain/window, jetty beam, interior face (plain, window, door),
cut stub (plain, window, door). Per set: outer corner, inner corner, T-joint. Civic adds tall
window and buttress; castle adds arrow loop.

**B. Roofs (~124).** 3 coverings (thatch, tile, slate) x spans 2/3/4 x 2 ridge directions x
(mid, near gable, near hip, far end) = 72, slate span 5 = 8, gable triangles (5 sets x 3 spans x
2) = 30, crow-step gables 4, chimneys 3, dormers 4, belfry/lantern 1, pyramid tower caps 2.

**C. Floors (20).** Packed earth, rushes, rough planks, planks, flagstones, ashlar flags,
checker tiles, castle pavers (2 variants each), plus a carpet runner (end/mid x 2 directions).

**D. Stairs (28).** Interior straight stair rising one storey over 3 cells (bottom, mid, top
cell) x 4 climb directions x wood/stone = 24, cellar trapdoor open/closed 2, ladder 2.

**E. Doors (36).** Plank (slum), ledged (common), studded (wealthy), double (civic), iron-bound
(castle), barn double x open/closed x L/R = 24. Shop shutter states are in A. Portcullis
up/down x L/R = 4. Gate leaves 4, cellar door 4.

**F. Furniture (~120 stills + 30 fire frames).** All 68 tags in `building_types.json`, one
piece per tag (shared look: bed/straw_bed/bunk/sickbed are 4 pieces of one family).
Symmetric pieces get 1 render: barrel, keg, sack, bucket, cauldron, hay, stone_pile,
ore_bin, crate, quench_tub, anvil, chopping_block, candle_stand, training_dummy, target. The
other ~53 get 2 facings (L/R), placed against far walls or free-standing. Multi-cell pieces
(bed, table, pew, bar_counter, counter, loom, stall) get end and mid parts. Animated 6-frame
fire for hearth, forge, oven, kiln and smelter. Room furniture lists are in
`data/settlement/building_types.json` (forge -> forge, anvil, quench_tub, tool_rack; throne_room
-> throne, banner, carpet; dungeon_cells -> cell_bars, straw_bed, bucket; ...).

**G. Street props (~85).** Market stall (3 awning colours x L/R), hitching post (L/R), fountain
(+4 water frames), gallows (L/R), well, trade sign bracket (L/R) + 18 trade emblems x L/R,
ale-stake (L/R), notice board, stocks/pillory, brazier (+3 frames), bench, cart, market cross,
haystack, fences (wattle/plank/stone: straight L/R + corner) and a fence gate.

**H. Height levels (38).** Cliff faces, one level (32 px) per piece and stacked for 2–3 levels,
in natural rock, earth bank and city retaining wall: straight L/R, outer corner, inner corner
L/R and a top lip = 18. Ramps in dirt and cobble x 4 directions = 8, plus ramp cheeks 4.
Outdoor stairs in stone and timber x 4 directions = 8.

**I. Walls, towers, gatehouses (~42).** Town wall (rubble) and castle curtain (granite): run per
tile, L/R x outer/inner face x plain/arrow loop, plus wall-walk crenel strip = 20. Corner/bend
towers (town 2x2, castle 3x3): base, mid storey, crenellated top, pyramid-roof top = 8. Gate
passage block L/R x town/castle = 4, machicolation parapet 4, wall stairs 4, water gate 2.

**J. Docks, farm, special (~26).** Quay edge (L/R, corner, inner corner), pier deck 2, pile
edge L/R, mooring post, crane L/R, hoist beam L/R, windmill body + 8 sail frames, fighting-pit
rail 3.

**Total: ~700 sprites** (about 670 stills and 50 animation frames).

## 5. Budget estimates

**Pixels.** Typical sizes at display scale: wall edge 48x128, roof slice 80–160 x 120–200,
furniture 64x80, floor 64x32, tower segment 96x256. At 2x sheets that is about **27 Mpx**,
or ~32 Mpx packed.

**APK** (sheets as lossy WebP, like the character sheets):

| Option | Size |
|---|---|
| 2x sheets | ~10 MB (7–13 MB) |
| 1x sheets | ~2.5 MB |

Retiring the old `bld_*` building layers from the export offsets part of this; measure that at
tier 3. Either option is a small share of today's 137 MB APK, but the 2x option is over the
skill's 5 MB ask threshold.

**Render time.** The mock-ups measured 8–29 s to voxelize a whole building and 1–2 s to render
at 8 samples. A single piece at real settings (48 samples, denoise) takes about 4–6 s including
voxelizing, and Blender starts once per family. That comes to **~70–80 min on the GPU**, run in
the background as about 10 family batches of under 15 min each. This is over the 30 min ask
threshold.

## 6. Tier-1 stills (this gate)

`docs/mockups/art/kit_stills.png` (montage). The singles are `kit_shack.png` (slum),
`kit_shop.png` (common timber frame, jettied, shop front open), `kit_hall.png` (civic guild
hall, crow-stepped gables, belfry) and `kit_gate.png` (castle gatehouse with portcullis and
machicolations). Each is SE, game size, 8 samples, no denoise, with the rendered hero for scale.
Build with:
`blender -b --python tools/blender/kit_mockup.py -- <out.png> shack|shop|hall|gate A:/IdleRealm/assets/rendered/characters`
(~25–35 s each).

Known rough edges to fix at tier 2: thatch is too smooth (it needs ragged eaves and voxel
dropout), the trade sign is too small, the gatehouse needs grime and stone-block variation, and
no interior or cut-away state is shown yet.
