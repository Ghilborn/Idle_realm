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
| Door opening | 0.56 wide x 1.94 | ~25 x **76** (owner decision; double door 0.84 x 2.25 = 88 px) |
| Window | 0.34 wide, sill 0.87, head 1.68 | sill 34, head 66 |
| Height level | 0.82 | 32 |
| Wall thickness | 0.22, centred on the tile edge | ~10 px across |
| Jetty overhang | 0.32 | ~14 px out, plus the joist shadow |
| Voxel | 0.0227 (~1 display px) | **sheets at 1x** (owner decision): 1 voxel = 1 sheet px |

1 unit of height = 39.2 screen px (`kit_pieces.pxh()`). Light comes from the upper left, so the
**-Y face (screen lower left) is lit and the +X face (lower right) is shaded**. Mirroring a
piece would put its light on the wrong side, so every directional piece is rendered in both
facings: **L** (wall along X, face -Y) and **R** (wall along Y, face +X).

**Smooth vs voxel (owner feedback on tier 1):** walls, stonework, timber, furniture and castle
merlons are voxelized. **Roof coverings, ridges, hips, gable copings, kneelers and all cloth
(awnings, sacking, rags) stay smooth meshes**, so sloped edges never read as pixel stairs
(`kit_pieces.smooth()`; their materials are never shared with voxel parts). Crow-stepped gables
were dropped in favour of **coped parapet gables** (`coped_gable`). Rev 3 adds shaggy thatch,
slate shingles, bargeboards, finials, laundry and puddles to the smooth list. Lit windows use a warm
emissive glow (`_glow`) behind the panes. Code: `kit_pieces.py` (shared), `kit_slum.py`, `kit_common.py`.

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
  coped parapet gables. Pitch: plank 34° (sagging), thatch 50°, tile 50°, slate 50–56°. Eave overhang 0.2 tiles.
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
| slum (rev 3) | warm planks in mixed tones: dark rot #33200f, umber #6e4524, honey #b5813e; rough fieldstone base course #3a3328–#8a8068 with moss; mud splashes #1f1810–#54422a | crooked dark posts #24160b–#5c3a1c | shaggy, thick, overhanging straw thatch #3e2c12–#b08a44 with ragged eaves, ridge roll, moss and crossed poles; rough shingle #3a2412–#9a6634 or rusty scrap #3e3028–#8a5434 on add-ons; stone chimneys with brick tops #7e3420 | rust/orange cloth awnings #7e3018–#c0682c, laundry (red, ochre, faded blue, cream, green), lamplit windows #ffb24a |
| common (rev 3) | honey/amber oak board panels #5a3412–#c48a42 with diagonal braces; rubble-filled lower panels #3e3830–#8c8270; stone base | dark oak #2e1808–#5e3614: posts, rails, carved brackets, moulded jetty beams | steep (58°) grey-blue slate shingles in 3 tones #1c2128–#4e5c6c, chunky and irregular; thick oak bargeboards with carved drops, an upturned finial, dormers | arched plank doors with iron straps in stone arches #6e6758–#a49c8a, steps; arched leaded windows glowing orange; no shutters |
| wealthy | dressed sandstone below, close-studded oxblood frame #2e1410 over ochre #c9aa72 | sandstone trim | slate #22262c–#3e454e | walnut, studded; oxblood accents |
| civic | limestone ashlar #7f7b71–#a39e90, quoins #b0aa9a | light trim, buttresses | dark slate #1d2126–#363c45 | double doors; crimson banners #5a1612 |
| castle | granite #2f2d2b–#6e6a64, coursed | grey trim | slate caps; mostly crenellated flat tops | iron #1c1a19; black-crimson banners |

Grit: mud splashes with a ragged top at the foot of plank and daub walls, a darker plinth band, per-voxel colour jitter, soot near chimneys and forges, moss on
thatch. Barns and farmsteads use plank walls with thatch (thatch is kept for the farm set). Docks and warehouses use
the common set with plank variants.

## 4. Piece families and counts

Counts are separate sprites, with facings L/R counted.

**A. Walls (5 sets, ~31 each = 155).** Per facing: exterior plain (2 variants), window, door
frame, shop front (open with awning and counter / closed; common and wealthy only), wide cart
door (workshop, barn), upper-storey plain/window, jetty beam, interior face (plain, window, door),
cut stub (plain, window, door). Per set: outer corner, inner corner, T-joint. Civic adds tall
window and buttress; castle adds arrow loop.
*Rev 3 additions (+~44).* Slum: fieldstone base course (straight L/R, corner) 3, deck on crooked
posts/stilts (jetty-on-posts: edge L/R, corner post with strut) 4, balcony L/R 2, lean-to (wall,
post, mono roof L/R) 4, add-on box room (walls in L/R, mono shingle and scrap-metal roof) 4,
lit plank window L/R 2. Common: board panel with brace (plain/rubble-filled) L/R 4, arched
leaded window L/R 2, wide arched shop window L/R 2, arched door in a stone arch with steps
(open/closed) L/R 4, jetty bracket (corbel) L/R 2, moulded jetty beam L/R 2, dormer (ridge
X/Y) 2, bargeboard + finial (per span) 3.

**B. Roofs (~150).** 4 coverings (shaggy slum thatch, rough shingle, slate shingle, civic slate) x spans 2/3/4 x 2 ridge
directions x (mid, near gable, near hip, far end) = 96, slate span 5 = 8, gable triangles (5 sets
x 3 spans x 2) = 30, coped gables 4, sacking patches/roof covers 4, chimneys 3, dormers 4,
belfry/lantern 1, pyramid tower caps 2.

**C. Floors (20).** Packed earth, rushes, rough planks, planks, flagstones, ashlar flags,
checker tiles, castle pavers (2 variants each), plus a carpet runner (end/mid x 2 directions).

**D. Stairs (28).** Interior straight stair rising one storey over 3 cells (bottom, mid, top
cell) x 4 climb directions x wood/stone = 24, cellar trapdoor open/closed 2, ladder 2.

**E. Doors (36).** Plank (slum), ledged (common), studded (wealthy), double (civic), iron-bound
(castle), barn double x open/closed x L/R = 24. Shop shutter states are in A. Portcullis
up/down x L/R = 4. Gate leaves 4, cellar door 4.

**F. Furniture (~230 stills + 30 fire frames).** All 68 tags in `building_types.json`, one
piece per tag (shared look: bed/straw_bed/bunk/sickbed are 4 pieces of one family).
Symmetric pieces get 1 render: barrel, keg, sack, bucket, cauldron, hay, stone_pile,
ore_bin, crate, quench_tub, anvil, chopping_block, candle_stand, training_dummy, target. The
other ~53 get **4 facings** (owner decision), so they can stand against any wall, near or far. Multi-cell pieces
(bed, table, pew, bar_counter, counter, loom, stall) get end and mid parts. Animated 6-frame
fire for hearth, forge, oven, kiln and smelter. Room furniture lists are in
`data/settlement/building_types.json` (forge -> forge, anvil, quench_tub, tool_rack; throne_room
-> throne, banner, carpet; dungeon_cells -> cell_bars, straw_bed, bucket; ...).

**G. Street props (~95).** Market stall (3 awning colours x L/R), laundry line (2 lengths x L/R, cloths
in 6 colours), hide rack, sack pile, puddle (2), mud/cobble patches, slum cloth awning (L/R), hitching post (L/R), fountain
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

**Total: ~890 sprites** (estimate). **Final count: 768**; see section 7. Multi-cell pieces are whole sprites, not end/mid parts.

## 5. Budget estimates (owner decisions: 1x sheets, 4-facing furniture)

**Pixels.** Typical display sizes: wall edge 48x128, roof slice 80–160 x 120–200, furniture
64x80, floor 64x32, tower segment 96x256. At 1x that is about **8.5 Mpx**, or ~10 Mpx packed.

**APK.** About **+2.9 MB** as lossy WebP (like the character sheets), well under the skill's
5 MB ask threshold. Retiring the old `bld_*` layers from the export offsets part of this; measure
that at tier 3. Today's APK is 137 MB.

**Render time.** Blender starts once per family. A piece takes about 3–5 s at real settings
(48 samples, denoise) including voxelizing; smooth roofs and cloth skip the voxelizer. That comes
to **~65–80 min on the GPU** (slate shingle roofs are many smooth parts but skip the voxelizer), run in the background as about 10 family batches of under 15 min
each. This is over the 30 min ask threshold, so it goes to the owner with tier 2.

## 5a. 45° pieces (tested, then **dropped by the owner**; nothing rendered. Kept for the record.)

Buildings may sit at 45° and main streets bend at 0/45/90°. A 45° wall runs corner to corner
along a cell diagonal, so one piece spans √2 tiles. Built by `tools/blender/kit_diagonal.py`:
the tier-1 houses and shop turned 45° as whole groups and voxelized on the world grid (~2 min).

**Screen orientation** (our camera: +x goes down-right, +y up-right). A street along (1,1),
i.e. x − y = c, runs **screen-horizontal**; its building fronts face the viewer, seen face-on
like a flat elevation. A street along (1,−1), i.e. x + y = c, runs **screen-vertical**; its fronts
face screen-left/right and are seen **edge-on**. (This is the reverse of the x+y / x−y labels in
the brief.)

**What reads**
- Face-on 45° fronts read very well (windows, doors, jetties), and the roofs read as clean
  chevrons.
- The 1-voxel grid shows no jaggies on the diagonals.
- The look is a "front elevation", different from the 90° 3/4 view, but coherent.

**What doesn't**
- On a screen-vertical street the doors on street-facing fronts are invisible.
- Houses along it stack on screen: ~22.6 px per tile of street length against ~250 px tall
  houses. Each one hides the face-on wall of the house behind, even at 5-tile spacing.

**Mitigations tried**
- *Projecting porch* with its door in the face-on side: reads, but only for the front-most house
  or with gaps.
- *Gable-turned* house (door on the face-on end): reads when nothing stands in front of it.
- *Door hood + lantern*: does not read; it sits on the edge-on side.

**Proposal:** keep screen-vertical 45° streets short or lined with gaps/yards. Give buildings
there a face-on porch or entrance on the down-facing side. Door hoods are decoration only.

**Extra piece types (per district set unless noted)**

| Family | Pieces | Count |
|---|---|---|
| Diagonal walls, face-on (down-facing) | plain ×2, window, door closed/open, wide/shop door | 6 |
| Diagonal walls, interior (far, up-facing) | plain, window, door | 3 |
| Diagonal cut stubs | plain, door | 2 |
| Edge-on diagonal strips (screen-vertical walls) | plain, door gap, window notch | 3 |
| 45°/90° junction posts | convex, concave; 45°/45° corner post | 4 |
| **Walls subtotal** | 18 x 5 sets | **90** |
| Diagonal roof slices | 4 coverings x 2 ridge directions x (mid, end a, end b) x spans 2/3 (in cell diagonals); gables only, no 45° hips | 48 |
| Diagonal gable triangles | 5 sets x 2 ridges x 2 spans | 20 |
| Jetty-on-posts, balcony, mono roofs, corbel/jetty beam, dormer | | ~14 |
| Diagonal stairs | 2 visible directions x wood/stone x 3 parts | 12 |
| Diagonal door leaves | 6 styles x open/closed | 12 |
| Street props | stalls, awnings, laundry, signs, hitching post | ~20 |
| Diagonal street ramps | 4 directions x dirt/cobble | 8 |
| Floors | half-cell triangles clipped in code (polygon mask), no art | 0 |

**Total ≈ +225 sprites** (~890 → ~1,115). **Furniture at 8 facings** would add ~210 more
(53 non-symmetric pieces x 4 diagonal facings). The alternative is to keep 4 facings and place
furniture in 45° rooms free-standing or against the 90° parts. That is the owner's call.

**Render time.** The measured tier-2 rate is ~0.75 s per piece (61 pieces in 45 s at 24 samples,
denoised, 1x). The 45° set adds **~3–5 min**, or ~6–8 min with 8-facing furniture; the whole kit
(~1,100–1,330 pieces) is **~15–25 min**. This is far below the earlier 65–80 min estimate, which
assumed 3–5 s per piece. APK: about **+0.8 MB** (about +1.5 MB with 8-facing furniture).

## 6. Tier-1 stills (this gate)

`docs/mockups/art/kit_stills.png` (montage, 3x2) shows:
- `kit_shack.png`: a stacked 2-storey slum house with a box room on stilts, a balcony, a lean-to, laundry and clutter;
- `kit_slum_alley.png`: three stacked houses along an alley, a stall and a shed in front, laundry across the alley, puddles;
- `kit_shop.png`: a tall 3-storey amber-oak shop-house, jettied twice on brackets, with slate shingles, bargeboards, a finial, a dormer, arched glowing windows, an arched door in stone with steps, and cobbles;
- `kit_hall.png`: a civic guild hall with coped parapet gables and a belfry;
- `kit_gate.png`: a castle gatehouse with portcullis and machicolations.

Each is SE, game size, 8 samples, no denoise, with the rendered hero pasted in for scale (it is
drawn over everything, not depth-sorted). Build with:
`blender -b --python tools/blender/kit_mockup.py -- <out.png> shack|alley|shop|hall|gate A:/IdleRealm/assets/rendered/characters`
(about 20–50 s each).

- **Rev 2:** smooth roofs and copings; 1x sheets, 76 px doors and 4-facing furniture applied.
- **Rev 3 (owner references):**
  - Slums are warm, stacked and ramshackle, with leaning storeys, overhangs on posts, thatch, cloth, lit windows and clutter.
  - The common set is amber oak with jetty brackets, slate shingles, bargeboards, arched windows and doors.
- **Still rough:** the trade sign is small, the gatehouse needs grime and stone-block variation, and there are no interior or cut-away states yet.
- **Not settled:**
  - Leaning storeys (rotated parts) must still snap to the grid in-game. The proposal is a lean only within each sprite, with anchors unchanged.
  - Arched openings are a small exception to "no curves" (walls stay axis-aligned).

## 7. Tier-3 render (final, 2026-11-19)

**Output.** `assets/rendered/buildings/<sheet>.png` with a JSON index per sheet,
`<sheet>.json`:
- `pieces`: `{id: {page, rect [x, y, w, h], anchor [ax, ay], kind, facing, ...}}`.
- `anchor` is the piece's world origin in rect pixels: the edge midpoint, vertex or cell
  centre at the piece's base z.
- Extra meta keys: `cells` (footprint), `z_base_px`, `fire` (which flame overlay), `frame`/`frames`
  (animations), `span`/`ridge`/`part` (roof slices).

All pieces are 1x display pixels, trimmed to their alpha box and shelf-packed into one page per
sheet (each at most 2048 px wide). There are no ground shadows; the game draws one soft shadow
per building footprint. Facings: walls L/R (+ interior + cut stub); furniture, porches, stairs,
ramps S/E/N/W. Doors are 76 px.

**Pieces per sheet (768 total)**

| Sheet | Pieces | Contents |
|---|---|---|
| walls_slum | 39 | plank walls (plain ×2, lit window, door closed/open, interior ×3, stubs ×2) ×L/R, fieldstone base, jetty on posts, balcony, posts, porch (floor, steps ×4, roof ×4) |
| walls_common | 37 | oak board panels (plain, rubble), arched leaded window, arched door in stone + steps, shop open/closed, carved-bracket jetty, interiors, stubs, posts, porch ×9 |
| walls_wealthy | 37 | ashlar ground storey, close-studded upper storey, studded door, jetty beam, interiors, stubs, quoins, porch ×9 |
| walls_civic | 35 | ashlar, tall window, small window, double door, buttress, interiors, stubs, quoins, porch ×9 |
| walls_castle | 34 | granite, arrow loop, iron door, crenel L/R + corner, interiors, stubs, porch ×9 |
| roofs_slum | 23 | shaggy thatch slices (span 2/3/4 × ridge X/Y × mid/near/far), mono shingle/scrap roofs L/R, chimney |
| roofs_common | 21 | slate shingle slices with bargeboards + finials (spans 2/3/4), dormers (E, S), chimney |
| roofs_wealthy | 31 | slate slices (spans 2/3/4), hip ends, chimney |
| roofs_civic | 31 | slate slices with coped gables (spans 3/4/5), hip ends, belfry |
| roofs_castle | 20 | slate slices with coped gables (spans 3/4/5), tower caps 2×2 and 3×3 |
| furniture | 220 | all 68 tags: 14 symmetric ×1, carpet ×2, others ×4; plus fire overlays (small/big × 6 frames) |
| props | 85 | stalls (3 colours × L/R), signs (bracket + 18 trade emblems × L/R), gallows, well, fountain + 4 water frames, brazier, market cross, stocks, notice board, hitching post, ale-stake, awnings, laundry, hide rack, fences (wattle/plank/stone + gate + posts), haystack, crates, sacks, puddles, pole |
| terrain | 74 | floors (8 materials × 2), interior stairs (wood/stone × bottom/mid/top × 4), trapdoor ×2, ladder ×2, cliffs (rock/earth/retaining: L, R, outer, inner) + earth lips, ramps (dirt/cobble × 4), outdoor steps (stone/timber × 4) |
| fort | 52 | town (rubble) and castle (granite): wall blocks (outer plain/loop, inner) L/R + corner, gate blocks, portcullis up/down, gate leaves, machicolation, wall stairs, towers (base/mid/top/cap), water gate |
| docks_farm | 29 | quay edges and corners, pier decks, pile edges, mooring post, crane, hoist beam, fighting-pit rails, barn doors, windmill + 8 sail frames |

**Size.** 8.35 MB of PNG source. Saved as lossy WebP (quality 49, like the character sheets),
the 15 pages measure **0.59 MB**, so the APK impact is about **+0.6 MB**. All
`assets/rendered/buildings/*.png.import` files are set to the character sheets' params
(compress/mode=1, lossy 0.49) by `python tools/blender/kit_imports.py`. Re-run it after any
re-render: an import of a new PNG writes default (lossless) settings.
Overview: `docs/mockups/art/kit_full_overview.png`.

**Render time.** The main pass took **20.7 min** at 32 samples with denoise on the GPU (about
1.6 s per piece), plus re-renders of roofs_wealthy (70 s, failed on a file lock) and docks_farm
(160 s, wider windmill sails).

**Commands**
- Render everything: `bash tools/blender/kit_render_all.sh [out_dir] [log] [samples] [sheet ...]`.
  Run it in the background and grep the log for `EMPTY|CLIPPED|Error|took`.
- One sheet: `blender -b --python tools/blender/kit_render.py -- <sheet> <out_dir> [--samples=32] [--only=id,..] [--dry=1]`.
- Overview and size: `blender -b --python tools/blender/kit_overview.py -- <buildings_dir> <out.png> [webp_dir]`.
- Code: `kit_catalog.py` (piece lists), `kit_furniture.py`, `kit_pieces.py`, `kit_slum.py`, `kit_common.py`.

**Fix pass (owner review)**
- Wealthy, civic and castle roofs now have real slate courses: staggered overlapping slates in 3
  tones (`shingle_gable`, `slate_triangle` on hip ends, `slate_pyramid` tower caps) and separate
  ridge tiles.
- The stone `plain2` walls differ from `plain`: patched blocks in a second stone, damp or soot
  streaks, and a district feature (wealthy timber beam, civic recessed panel, castle putlog holes).
- Slum interior faces drop the outer posts that stood above the wall top.
- Signs use a bigger board with chunky one-colour emblems (`EMBLEM_COLOUR`).
- Re-rendered: walls_slum, walls_wealthy, walls_civic, walls_castle, roofs_wealthy, roofs_civic,
  roofs_castle, props, fort. These runs were about 2–3x slower than the first pass because the GPU
  was shared; two sheets hit GPU out-of-memory and were simply re-run.

**Known weak spots (not broken)**
- Sign boards read dark because their visible face is in shade; the emblems still stand out.
- Shaded (+X) roof faces are very dark.
