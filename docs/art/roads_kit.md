# Road kit (tier 2 sheets): spec for wiring

Art approved at tier 1 (`build/mockups/roads/t1b_roads.png`). Production sheets are rendered by
`tools/blender/kit3_roads_sheet.py` (Blender, `KIT_ART_SCALE=2`) into a work dir
(`build/roads_kit/`); **not** yet in `assets/rendered/`. All sheets are scale 2.0 (`"scale": 2.0` in the JSON; draw at 1/2
under camera zoom 2), same JSON layout as `assets/rendered/buildings3/*.json` (`pieces[id] = {page, rect [x,y,w,h], anchor [x,y], kind:"cell", ...}`;
`anchor` = the pixel inside the rect that sits on the cell centre at ground level). Import as lossy WebP like the other kit sheets.

Rebuild: `KIT_ART_SCALE=2 blender -b --python tools/blender/kit3_roads_sheet.py -- <ABSOLUTE out dir> [ground] [deck] [props] [--only=<id substring>] [--samples=40]`.
Use an absolute out path (Blender resolves relative paths against its own folder).

## Orientation conventions

Godot grid `(i, j)` to the Blender world used by the art: `i = +x`, `j = -y`. Sides: **E = +i, W = -i, S = +j, N = -j**
(screen: E lower right, S lower left, W upper left, N upper right). Road axes for deck/fence pieces:

| axis | runs along | on screen |
|---|---|---|
| `i` | E-W | down-right / up-left |
| `j` | N-S | down-left / up-right |
| `sum` | i+j (SE-NW) | straight down / up |
| `diff` | i-j (NE-SW) | horizontal |

Pieces are symmetric under reversal, so 4 axes cover the 8 road directions.

## 1. `roads_ground` (surfaces)

128 x 128 cells like the terrain sheet (diamond in the bottom 64 px, anchor (64, 96)); transparent outside the diamond.
Three kinds, each with **interior** variants and **verge** variants (a flagged side is ragged road edge into a grass/earth verge;
the raggedness is periodic along the edge, so it continues into the next cell):

| kind | interior | verge masks | use |
|---|---|---|---|
| `cobble` | `cobble_i0..i5` | `cobble_m1..m15` (+ `m1b m2b m4b m8b`) | trade road (width 3), also town streets later |
| `dirt` | `dirt_i0..i3` plain, `i4 i5` wheel ruts along E-W (x), `i6 i7` ruts along N-S (y) | `dirt_m1..m15` | road (width 2); the ruts sit at +-0.22 cell from the cell centre |
| `path` | `path_i0..i5` | `path_m1..m15` | path (width 1; usually used with masks) |

Mask = bit sum of the sides where the neighbour is NOT the same road: **E=1, W=2, S=4, N=8** (`mask_bits` in the JSON).
Pieces carry `mask` and `variant` fields. Inner-corner (diagonal-only) pieces are not drawn; GroundBlend's soft fringe covers them.
Verge colours are the tier-1 grass/earth palette; the game's grass overlay (`GRASS_SPARSE`) can sit on top as it does for paths today.

## 2. `roads_deck` (bridge and raised boardwalk)

Per-cell deck pieces, frame 128 x 224, anchor on the ground at the cell centre. The deck is lifted: **bridge 0.5**, **boardwalk 0.28**
world units above the ground (the road keeps its ground cell logic; lift is visual only). Planks run along the road, one butt joint
per board lane per cell, so the planks line up across cells. Draw over the existing water tile.

* `<kind>_deck_<axis>_<rails>[_p]`, kind `bridge|board`, axis `i|j|sum|diff`, rails `none|a|b|ab`, suffix `_p` = with pile pair under
  the deck (piles stand in the water with foam rings; use on every 2nd cell or where the deck is over water). Rail side `a` is the
  lower-v side (axis `i`: N side; axis `j`: W side; `sum`: NE side; `diff`: SE side... in doubt, flip `a`/`b` visually), rails belong on edge cells only.
  Rail posts at the cell centre, two rails full cell length, so rails are continuous.
* `<kind>_ramp_<DIR>_<step>`, DIR in `E SE S SW W NW N NE` = the direction the surface descends to, step `1` = bridge end (lift H to H/2,
  with piles), step `2` = meets the ground (H/2 to 0). Both side rails included. Place step 1 next to the first flat deck cell, step 2 on the cell after.
* Diagonal (`sum`, `diff`) pieces and diagonal ramps are clipped to the cell square.

Shadow sheet `roads_deck_shadow` (multiply, half resolution, `scale: 1.0`; pieces `<piece>_ground`, anchor like the buildings shadow
sheets): one per `<kind>_deck_<axis>_<rails>` (no `_p` variant) and per ramp.

## 3. `roads_props`

Frame 160 x 288, anchor at the base on the ground at the cell centre.

* `signpost_A..D`: post with 2-3 **blank** arrow boards (the names are drawn in game). Each piece has `boards[]` with the label
  `center` (px in the piece rect), `text_dir` (unit vector the text runs along on screen), `length_px`, `height_px`.
* `lamppost_arm_W|S|E|N`: lantern arm towards that side. Day sprite (lantern glass dimly lit; field `lantern` = lantern position in
  world units from the post). `roads_props_glow`: `<id>_glow` (additive halo, tight, around the lantern) and `<id>_pool` (additive
  ground light pool, ~512 x 320, ground decal, anchor at the post base). Night = day sheet darkened + both glow sprites.
* `milestone_i`, `milestone_j`: face towards the road running along that axis.
* `fence_<form>_v0|v1`: split-rail fence cell, post at the cell centre, two rails to the listed sides. Forms: `i` (E-W run), `j` (N-S run),
  `end_E/W/S/N`, `corner_ES/EN/WS/WN`, `post`. Two wood variants.
* `roads_props_shadow`: `<id>_ground` multiply sprites.

## Notes for the game side

* Draw order: ground tiles on the ground layer, deck/rail/prop pieces and ramps as Y-sorted sprites at the cell centre
  (`z` lift is inside the art, the anchor stays on the ground), shadow sprites multiplied on the ground layer, glow sprites additive.
* Rendered in about 6.3 min on the CPU (ground 1 min, deck 3 min, props 2 min); PNG sizes 3.7 MB total (ground 1.1, deck 1.8 + 0.2 shadow, props 0.3 + 0.1 + 0.2), less as lossy WebP.
* The tier-2 sheets are for review in game; nothing here is wired or registered in `TerrainArt`/`GroundBlend`.
