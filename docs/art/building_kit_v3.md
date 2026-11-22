# Building kit v3: sheet contract (2026-11-21)

Kit v3 is the town kit in the look the owner chose at G7/G8: density a, art scale 2.0, real Cycles lighting
(warm sun from the upper left, blue sky fill, ground bounce, AO). Look target: `reference_art/cities/Garden
District.png` (trees and bushes skipped). Uniform material colours in their own hues, no moss or green on
buildings. Decisions behind it: `docs/plans/town_overhaul_finish.md` section 7 and "G8 result and decisions".

The game side (`BuildingKit`, `"kit_version": 3`) is built from this page. The art side (`tools/blender/kit3_*`)
keeps to it.

## 1. Files

All sheets are in `assets/rendered/buildings3/`. Every sheet name and piece id is the same as in kit v2
(`assets/rendered/buildings2/`) wherever the meaning is the same, so `BuildingKit` asks for the same ids.

| File | Contents | Blend |
|---|---|---|
| `<sheet>.png` (+ `<sheet>_2.png` ...) + `<sheet>.json` | day pieces | normal (alpha) |
| `<sheet>_glow.png` + `<sheet>_glow.json` | night glow of lit pieces, id `<id>_glow` | additive |
| `<sheet>_shadow.png` + `<sheet>_shadow.json` | cast shadows, `<id>` (on the building) and `<id>_ground` (on the ground), keyed by the **casting piece id**, at `"scale": 1.0` | multiply |

Imports are lossy WebP (`python tools/blender/kit_imports.py --v3`).

## 2. `<sheet>.json` (day)

Same layout as v2:

```json
{"sheet": "walls_common", "scale": 2.0, "kit": 3, "voxel_units": 0.015152, "z_voxel_units": 0.012758,
 "pages": [["walls_common.png", w, h]],
 "pieces": {"wall_plain_L": {"page": "walls_common.png", "rect": [x, y, w, h], "anchor": [ax, ay],
                             "kind": "edge", "facing": "L", "shadow": true, ...}}}
```

- `scale` is 2.0: sheet px / 2.0 = map px (the `ART_SCALE` code already handles any value).
- `rect` is on `page`. `anchor` is the piece's world origin in rect px, always a whole pixel. It is the same
  convention as v2:
  - edge pieces: the edge midpoint at base z;
  - vertex pieces: the grid vertex;
  - cell pieces: the cell centre;
  - roof slices: the centre cell of the span, base z 0, eaves modelled in place at the set's `top`;
  - multi-cell pieces carry `"anchor_at"` (e.g. `"footprint centre"`) and `"cells"` as in v2;
  - span pieces (`porch_longN`, `lean_toN`, `awningN_*`) carry `"span": N` and `"extends"`. They are anchored
    on the origin edge and extend toward +X (L) / +Y (R).
- Every per-piece meta field of v2 is kept with the same meaning: `kind`, `facing`, `variant`, `lit`, `storey`,
  `cutaway`, `walls`, `span`, `extends`, `cells`, `anchor_at`, `ridge`, `part`, `eave_z`, `view`, `dormer`,
  `fire`, `anim`, `frame`, `frames`, `trade`, `note`, `z_note`, `z_base_px`, `alias_of`, `overlay`.
- New: `"shadow": true` when the piece has a sprite in `<sheet>_shadow`.
- Aliases (`alias_of`) share the target's rect and anchor, as in v2. Their shadow and glow are the target's
  (look the target up).
- Ids that kit v3 leaves out on purpose are listed in the top-level `"omitted"` list (trees, shrubs and hedges
  in `greenery`: owner, G7). The game must treat them as missing (draw nothing, no placeholder).

### How the pieces are made (why they join without seams)

Approach C: every piece is rendered with its standard neighbours **visible** (plain walls on both sides, the
plinth, adjacent roof slices, the wall behind an edge prop). It keeps only the pixels it owns, which are the
first hit of an object-index pass of the same scene. At a join the border pixels therefore already carry the
lit colour of the joined surfaces. Projecting neighbours are **not** in the context, so a piece's day sprite has
no shadow from them. Those shadows come from the shadow sprites.

## 3. Heights: `kit3_dims`

Height is quantised to the sheet pixel. One kit v3 z-voxel is exactly one sheet px at scale 2.0 (1/78.3837
units), so `px_per_voxel` is **0.5 map px**. Plinth and storey heights are whole sheet pixels. Footprint voxels
are 1/66 unit (a third of kit v2's 1/22), so every cell edge falls on the voxel lattice.

```json
"kit3_dims": {
  "_doc": "Kit v3 heights (tools/blender/kit3_pieces.py DIMS): 'pl' = plinth, 'top' = ground storey top, in kit v3 z-voxels (1 voxel = 1 sheet px at scale 2.0 = 0.5 map px). Walls and roofs are modelled in place at ground z = 0 (roof eaves at the set's top); upper-storey pieces are anchored at their storey's base z and are top - pl tall.",
  "px_per_voxel": 0.5,
  "common":  {"pl": 25, "top": 192},
  "slum":    {"pl": 18, "top": 128},
  "wealthy": {"pl": 21, "top": 230},
  "civic":   {"pl": 32, "top": 228},
  "castle":  {"pl": 25, "top": 235},
  "farm":    {"pl": 25, "top": 143},
  "barn":    {"pl": 25, "top": 221}
}
```

The same block is in `build/mockups/kit3/kit3_dims.json`, for the code agent to copy into
`data/building_kit.json`. `BuildingKit.dims()` reads it like `kit2_dims`: storey = top - pl, in map px =
voxels x `px_per_voxel`. For example, the common storey is 167 sheet px = 83.5 map px. The wealthy top is 230
(kit v2: 65 voxels, here 64.67 kit-v2 voxels) so that `top - pl` equals the rendered upper storey to the pixel.

## 4. `<sheet>_shadow.json` (multiply)

```json
{"sheet": "roofs_common_shadow", "of_sheet": "roofs_common", "blend": "multiply", "scale": 1.0, "kit": 3,
 "encoding": "factor = mix(vec3(1), rgb, a)",
 "pages": [...],
 "pieces": {"chimney": {"page": "roofs_common_shadow.png", "rect": [...], "anchor": [ax, ay], "of": "chimney",
                        "blend": "multiply", "kind": "cell"}}}
```

- **Shadow sheets are at `"scale": 1.0`** (half the resolution of the day sheets; shadows are soft). Their
  rects and anchors are in their own sheet px; draw them through the same `scale` handling as any sheet.
- A casting piece has up to two soft sprites, and its day meta has `"shadow": true`:
  - **body shadow** `<id>`: the shadow on the building's own surfaces (walls under eaves and jetties, the roof
    under chimneys and dormers, the wall behind porches and lanterns). It moves with the piece. Draw it at the
    piece's map position and z, exactly like the piece.
  - **ground shadow** `<id>_ground` (`"ground": true`, `"ground_z"`): the shadow on the ground plane. It is
    rendered with the ground `ground_z` map px below or level with the piece's anchor:
    - 0 for ground-storey pieces, props and roofs (roofs are modelled in place on a one-storey wall);
    - `-top / 2` for upper-storey pieces (rendered as storey 1, e.g. -96 for common).

    If the game lifts the piece by `Z` map px (its storey z or `roof_z`), its extra lift is
    `E = Z + ground_z`. Draw the ground sprite with its anchor at height `Z - E` (the ground stays on the
    ground), shifted by `E x ground_shift` map px. `ground_shift` is a top-level `[sx, sy]`: px per px of lift,
    along the light. For ground-level pieces `E = 0`.
- `anchor` uses the same convention as the casting piece.
- **Decode:** the multiply factor is `mix(vec3(1.0), tex.rgb, tex.a)`. Fully transparent texels leave the
  destination as it is. In Godot, a CanvasItem material with `blend_mul` and
  `COLOR = vec4(mix(vec3(1.0), COLOR.rgb, COLOR.a), 1.0);` does this. The factor is coloured: shadows lose more
  warm sunlight than blue sky light.
- **Draw order:**
  - Ground shadows are a decal on the ground: after the terrain, before every building piece and prop. They
    darken only the ground.
  - Body shadows come after all base pieces of the same building, before any glow. A body sprite already
    excludes the pixels where its casters cover the catching surface.
- **Runs tile:** wall planes, plinths and upper storeys cast alone. The ground shadows of neighbouring vertical
  planes never overlap, so the sprites of a run simply add up.

  Horizontal overhangs do overlap: roof slices along a ridge, jetties, porch and lean roofs, crenels. Each of
  their sprites keeps only the shadow that falls inside its own cell interval along the run. That shadow is
  computed with its run neighbours casting too, so a straight run adds up to the run's real shadow, with no
  double darkening. Roof `near` / `far` slices keep everything beyond their inner cut.
- **Posts and corner stones** (`post_*`, `plinth_corner`) are rendered whole, without wall context: one sprite
  serves every corner and run end, and it is drawn over the wall ends, as in v2.
- Casters:
  - roof slices (eave and verge shadow on the walls below and the ground);
  - chimneys and dormers (onto the roof);
  - jetties, porches, balconies, lean-tos, shop bays and awnings;
  - exterior walls, posts and plinths (the building onto the ground; mostly the R side);
  - props (onto the ground).
  A caster whose shadow is weaker than 3% everywhere gets no sprite.
- Shadows are made from two renders of the context: with the caster (invisible to the camera, still casting)
  and without it. Both use a neutral white catcher material, under the day light rig.

## 5. `<sheet>_glow.json` (additive)

The same ids and layout as v2: `"<id>_glow"` with `"of": id`, `"overlay": true`, plus the piece's meta, and the
top level has `"overlay": "additive, night and interiors"` and `"of_sheet"`.

- **Decode:** `dst += tex.rgb * tex.a` (additive; `rgb` is stored normalised, `a` is the intensity).
- What it holds: the sRGB difference that the piece's own lamps and lit panes add over the dusk base. It
  includes the light spill onto its neighbours and the ground, so v3 has no separate `<id>_pool` sprites.
- **Dusk base:** the day sheet darkened in game (CanvasModulate about (0.65, 0.665, 0.796), measured at G8),
  then the glow sprites are added. There is no dusk sheet.
- Share-normalised: where several lit pieces light the same pixel, each sprite holds its share of the sRGB step
  of all of them together. This keeps the sum right, instead of the over-bright naive sum. The standard glow
  context of a lit edge piece is the same piece repeated at +-1 (a lit facade), so neighbouring lit windows
  add up correctly.
- `"lit": true` (day meta) marks the pieces that have a glow sprite, as in v2. `"fire"` is kept for the game's
  flame FX.

## 6. Sheets and batches

The sheets are the same as v2: `walls_<set>`, `roofs_<set>` (`roofs_civic_2` page), `props`, `greenery`,
`furniture`, `terrain`, `fort`, `docks_farm` and `dressing`, each with `_glow` / `_shadow` twins when it has
lit / casting pieces.

- Render: `bash tools/blender/kit_render_all.sh --v3 [log_dir] [samples] [batch ...]`. Batches are 15 min or
  less each.
- Imports: `python tools/blender/kit_imports.py --v3`.
- Pilot (G9): `walls_common`, `roofs_common`, `props` and `greenery` only.

## 7. G9 pilot (2026-11-21): measured

The pilot sheets are in `assets/rendered/buildings3/` (lossy WebP imports). The self-check is
`build/mockups/kit3/g9_pilot_house.png` (`tools/blender/kit3_compose.py`): one 3 x 2 two-storey common house
assembled with BuildingKit's anchor maths, shown day | day without shadow sprites | dusk.

| Sheet | Pieces | Sheet MP (day / glow / shadow) | WebP q49 (KB) | Render (s, 48 samples) |
|---|---|---|---|---|
| walls_common | 71 + 6 aliases, 18 lit, 107 shadow sprites | 2.35 / 2.70 / 0.79 | 145 / 367 / 117 | 313 |
| roofs_common | 37, 10 lit, 62 shadow sprites | 4.03 / 1.36 / 1.63 | 165 / 74 / 164 | 732 (before half-res shadows; about 480 now) |
| props | 107, 4 glow, 142 shadow sprites | 2.21 / 0.39 / 0.57 | 169 / 54 / 111 | 287 |
| greenery | 18 (trees, shrubs, hedges omitted) | 0.16 / - / 0.004 | 16 / - / 2 | 9 |

The pilot total is about 1.4 MB as WebP.

Time per piece:

| Pass | Edge wall | Roof slice | Notes |
|---|---|---|---|
| field + mesh | 0.3 s | 1.5-3 s | |
| day render | 0.4-0.5 s | 2-3 s | |
| id pass | 0.15 s | 0.6-0.8 s | |
| shadow pair (half-res) | 0.7 s | 3.4-4.8 s | |
| glow (3 renders, padded window) | 10 s | 14-19 s | lit pieces only |

**Full batch estimate:** about 100 min for the 14 remaining batches (c05-c18; each 15 min or less), or about
2 h for all 18 batches if the pilot is re-rendered too. Size about 8 MB as WebP.

Basis (piece counts from the catalogue):
- walls (5 more sets, 338 pieces) about 25 min;
- roofs (5 more sets, 201 pieces) about 47 min;
- furniture (220 pieces, 42 lit) about 14 min;
- fort (52 pieces, 34 M voxels) about 7 min;
- terrain, docks_farm and dressing about 6 min.

## 8. Garden District remodel (2026-11-21, owner decision)

Every building is remodelled with `reference_art/cities/Garden District.png` as design inspiration, at the "A 2.0"
standard. The G9 pilot only re-rendered kit v2's designs (red tile, cream plaster) on the fine grid; the remodel
draws new designs natively (`tools/blender/kit3_style.py`), on the same sheet contract (sections 1-7): same sheet
names, piece ids, meta, anchors, spans and `kit3_dims` heights, so `BuildingKit`, the variety pass and the
assembler keep working unchanged. Original designs only, colours uniform within each material's own hue, no moss
or green on buildings, trees and bushes skipped.

### 8.1 Signature and palette

- **Signature:** dark layered slate. Courses 0.09 u (common) / 0.075 u (wealthy) with a butt lip that steps out
  one slate thickness, so every course casts a shadow line and its lit lower edge catches a highlight. Slates are
  staggered half a slate per course with one-voxel gaps; tone varies per slate within the blue-grey. Lead ridge
  rolls, lead hip rolls and lead valley flashing; timber barge boards and fascia. The pattern repeats every unit
  along the ridge, so slices join without seams.
- **Palette:** `docs/art/style_v3_palette.json` (real albedo, lit by Cycles; darker and richer than v2, chosen
  for dusk: near-black slate and timber against warm plaster and amber panes). Day panes are dark glass; at dusk
  the glow sprites light them.
- Doors, steps, sills, lanterns, chimney pots and flower boxes carry the warm accents. Flower boxes stay a prop
  (`flower_box_*` on the props sheet), so wall pieces never carry green.

### 8.2 District sets

| Set | Walls | Roof | Read at a glance |
|---|---|---|---|
| **common** (built) | warm tan plaster in a near-black timber frame standing proud (posts, sill beam, wall plate, mid rail, chevron / close-studded / saltire bracing), on a coursed stone plinth; recessed 2x3 windows with timber frames, stone sills and lintel beams; plank doors with iron straps, a glazed light, a stone lintel and a stone step | dark blue-grey slate, lead ridge, timbered gables (tie beam, king post, struts, lit attic window), stone chimneys with clay pots, brick variant | the reference's half-timbered houses |
| **wealthy** (built) | ground storey in honey ashlar (coursed, recessed joints, rusticated variant, pilaster variant) on a granite base course with a string course at the top; upper storeys in cream render with a stone sill band and a dentil cornice; tall 2x4 windows with stone architraves, keystones, corbelled sills and cream glazing bars; round-arched panelled oxblood doors with voussoirs, fanlights and two stone steps; ashlar quoins at the corners | finer, near-black slate with lead ridges and a small cresting, hips, rendered gables with a stone-ringed oculus, ashlar chimneys with moulded caps | stone townhouses, bays and porches |
| **slum** (planned) | weathered vertical boards and patched plaster on a rubble base; small shuttered windows; plank doors | patched dark shingle and dark thatch (palette `slum`), sagging ridges, tin patches in the same grey | poor but tidy, darker and browner |
| **civic** (planned) | pale ashlar, buttresses, tall arched windows with tracery, stone string courses | slate with lead ridges and lead flats, belfry with a lead spire | public buildings, paler than wealthy |
| **castle** (planned) | grey rubble and ashlar, crenels with coping, arrow slits, deep arched doors | lead flats, dark slate cones on the towers | heavy grey stone |
| **farm / barn** (planned) | farmhouse: whitewashed infill in timber framing on rubble; barn: dark vertical boards on a stone base | thatch (rounded eaves, rolled ridge) on farmhouses, dark shingle on barns | rural, straw and dark wood |

### 8.3 G7 features onto kit ids

The features map onto existing ids and meta; nothing new is needed for the game side.

| G7 feature | Kit ids (sheet) | How |
|---|---|---|
| bay window | `shop_bay_L/R` (walls) | wealthy: glazed bow bay on a stone base with its own slate roof (goods behind glass); common: open shop bay with counter, goods and a slate hood |
| porch | `porch_roof_*`, `porch_long2-4_*`, `porch_floor`, `porch_steps_*` (walls) | slate shed roof on timber posts with knee braces (common) or stone columns (wealthy), stone-flagged platform, stone steps |
| jetty | `jetty_*`, `jetty_joists_*` (walls) | heavy bressumer with joist ends and curved brackets |
| dormer | `roof_y3_dormer`, `roof_x3_dormer` (roofs) | gabled dormer: plaster cheeks hung with slate, lit window, timber posts (common) or stone architrave (wealthy) |
| chimney with pots | `chimney`, `chimney2`, `chimney3` (roofs) | stone stack + 2 pots / brick stack + 3 pots / stone stack + 1 pot |
| stone steps | `wall_door_closed_*` (built in), `porch_steps_*` | one step (common) or two (wealthy) in front of every street door |
| lanterns | `lantern_wall_*`, `lantern_post` (props) | props sheet, unchanged by the pilot |
| flower boxes | `flower_box_*` (props) | props sheet (keeps green off the wall pieces) |
| lit windows | every `lit` piece | glow sprites (section 5); the spill now fades to zero inside the sprite (8.5) |

### 8.4 Code

- `tools/blender/kit3_style.py`: `build(sheet, pid)` for `walls_common`, `walls_wealthy`, `roofs_common`,
  `roofs_wealthy`; `kit3_families.scene()` uses it for those sheets (env `KIT3_NATIVE=0` restores the kit v2
  designs). The other sheets still come from the kit v2 builders until their sets are written here.
- Builders: `wall()` (plain x3 / window / door / door_open; ext / int / stub; upper), `wall_shop`,
  `wall_cart_door`, `post`, `plinth_edge`, porches, `balcony`, `lean_to` (+ forge), `shop_bay`, `jetty`,
  `passage_arch` / `passage_floor`, `roof_piece` (mid / near / far / hips / valley / inner / dormer; the kit v2
  bounds, fills and gables), `chimney`. Roofs are heightfield specs (`gable_spec`, `shed_spec`) painted by
  `paint_roofs()`.

### 8.5 Glow spill fix (G9 defect)

Strong lanterns lit beyond the glow window, so the spill ended in hard rectangles. Now the window pad is 240 px
for boosted lamps (lanterns, braziers, forges; 150 px otherwise) and the spill is multiplied by a round fade on
the distance outside the piece's own window: full strength for the first quarter of the pad, a smoothstep to zero
at 0.95 of the pad (`kit3_render.spill_fade`).

### 8.6 Pipeline fixes found at G10

- **Wall-run body shadows** (`ctx.body_part`, kit3_families): the ground sprite is still cast by the piece alone,
  but the body sprite is cast with the run neighbours and partitioned to the piece's own cell. Before, the ends of
  proud bands (string courses, base course, dentils, timber rails) cast small dark notches onto the wall below
  at every piece join.
- **Glow ghosts:** the glow sprite keeps nothing where a context copy of the piece is the front surface (the copies
  stand in for lit neighbours only; light painted on them showed as ghost walls and haze over roofs).
- **Roof slices own only their camera-side slope** (`kit3_render.roof_hidden`): with only the +-1 slices in the
  context, a slice owned its far eave and wall top, which showed in game as dark fins over the roof in front.
  The near slice keeps its gable and verge zone.
- `kit3_render.py --merge --noshadow --noglow --only=...` re-renders day sprites only and keeps the pieces' shadow
  and glow sprites.

### 8.7 G10 pilot (2026-11-21): measured

Sheets in `assets/rendered/buildings3/` (48 samples; lossy WebP imports). `props` lanterns and brazier were
re-rendered for their glow only (new spill fade); `props` and `greenery` designs are still the G9 ones.

| Sheet | Pieces | Day MP (pages) | Render |
|---|---|---|---|
| walls_common | 71 + 6 aliases, 16 lit, 107 shadow sprites | 2.39 | 342 s |
| roofs_common | 37, 10 lit, 64 shadow sprites | 3.48 (2 pages) | 447 s (+ 270 s day-only re-render of the slices) |
| walls_wealthy | 68 + 6 aliases, 18 lit, 101 shadow sprites | 2.67 | 402 s |
| roofs_wealthy | 49, 10 lit, 78 shadow sprites | 4.96 (2 pages) | 576 s (+ 301 s day-only re-render) |

Size as lossy WebP (day / glow / shadow): common walls + roofs 0.96 MB (G9 pilot of the same sheets: 1.0 MB), wealthy walls + roofs 1.13 MB; the four sheets 2.1 MB. Heights are unchanged, so `kit3_dims` is unchanged.

In-game shots: `build/mockups/ingame/g10_day.png`, `g10_dusk.png`, `g10_wide.png`, `g10_wealthy.png`, `g10_wealthy_dusk.png`; `build/mockups/kit3/g10_vs_ref.png` (reference crop | dusk), self-checks `build/mockups/kit3/g10_house_common.png`, `g10_house_wealthy.png`.

**Game-side defect found (the G9 "clipped glow"):** the hard rectangles at dusk are not the glow sprites (they stay with `glow_gain` 0). `KitFx.SHADOW_SHADER` (`scripts/world/building.gd`) is `render_mode blend_mul;` without `unshaded`, so every `LightGlow` PointLight2D adds light to the multiply factor over each shadow sprite's whole rect (transparent texels: factor 1 + light), brightening rectangles. Fix: `render_mode blend_mul, unshaded;` and, for the glow layer, `mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED`.

Per piece: walls about 5.5 s (6 s with the extra partitioned body-shadow pair), roofs about 12 s (span 4 and hips
up to 20 s), all on the GPU.

**Full batch estimate** (the remaining sets need their native builders written first, a code task of about one
session; then): walls slum / farm / civic / castle about 30 min, roofs slum / civic / castle / farm about 33 min,
props 5 min, furniture 14 min, fort 7 min, terrain + docks_farm + dressing + greenery about 7 min: **about 1 h 40
min** for the 14 remaining batches, **about 2 h 10 min** with the four pilot sheets re-rendered after review.

## 9. Remaining sets, fort and docks (G11, 2026-11-21)

All wall and roof sets are now native (`kit3_style.py`), plus the building pieces of `fort` and `docks_farm`.
Ids, meta, anchors, spans and heights are unchanged (`kit3_dims` unchanged). Pieces with no native builder on
those two sheets (piers, pile edges, quays, mooring post, pit rails, crops, scarecrow) still come from the kit v2
builders: `builder()` returns None and `kit3_families.scene()` falls back.

### 9.1 Profiles (per district, in code)

| Set | Wall body (`BODY`) | Openings | Corner | Roof (`STYLE` cover) | Gable |
|---|---|---|---|---|---|
| slum | `slum`: dull grey-brown plaster, heavily mottled, in sparse crooked timber (sagging mid rail, one brace), patches of bare lath; `boards_*` / `upper_boards*`: weathered vertical boards with dark gaps, replacement boards, battens | small 2x2 windows with one plank shutter hung open; rough plank door, one step | timber | `shingle`: dark weathered wood shingles, uneven butts, ragged patches of fresher shingles, timber ridge board | boards + small lit vent |
| civic | `ashlar`: pale ashlar on every storey (base course, string course; rusticated and pilaster variants) | tall round-arched windows with stone architraves and keystones; round-arched door with voussoirs, fanlight, two steps; buttresses | ashlar quoins | `slate` (finer, lead ridges and hips); belfry with louvred stage, bell and slate spire | ashlar + stone-ringed oculus |
| castle | `rubble`: coursed grey rubble (varying course heights and stone lengths, deep joints) with an ashlar base and string course; crenels with coping and arrow slits | deep lancets (lit), arched door | ashlar quoins | `slate` on the halls (`castle_hall`), lead flats (`roof_flat`), slate cones with a pennant (`tower_cap_*`) | rubble + lancet |
| farm | `frame`: whitewashed infill in dark timber on a rubble plinth | 2x2 windows with a shutter, plank door | timber | `thatch`: thick, rounded eaves and verges, straw strokes, raised block ridge with a cut pattern (porches and lean-tos are shingled) | timber + lit attic window |
| barn | `barn`: dark tarred vertical boards in a heavy frame (posts at the tile joints, three rails) | high lit loft window, plank doors without glass | timber | `shingle` (dark) | boards + hay loft door with a hoist beam |
| fort (town) | pale ashlar walls, battered foot, merlons with coping, cross loops; round towers with slits and a crenellated top; gate with voussoirs and a blue banner; slate tower caps | | | | |
| fort (castle) | grey rubble, the same parts, red banners and a pennant | | | | |
| docks | windmill (tapering rubble tower, thatched cap, lit window; 8 sail frames of timber lattice and canvas), barn doors, crane, hoist beam | | | | |

### 9.2 Pipeline fixes found at G11

- **Fins over long roofs, the rest of the cause.** The eave shadow that a slice casts on the wall under its near
  eave was kept in its body sprite even where, in game, the slices further along the run (beyond the +-1 context)
  hide that wall; drawn after all roof pieces, it showed as dark fins on the roof. `kit3_render.under_roof` now
  keeps a catcher pixel only if the ray from it toward the camera escapes under the eave instead of going up
  through the slab of the (long) roof. The proxy wall box under a slice also runs on 1 unit past cut ends (no end
  face to catch shadow) and is inset only at the eave sides and real end walls.
- **Id / position passes are 16-bit PNG** (range +-8 units, read as Non-Color): the 8-bit +-2 pass clipped
  span-4/5 roofs and rounded positions by 0.016 units at partition lines. A z pass was added.
- **Fort towers are octagonal** (faces on the axes and diagonals voxelise cleanly; round towers showed vertical
  stair-step "fluting" in game), with octagonal slate spires (`cone_spec(..., octagon=True)`).

### 9.3 G11 pilot (2026-11-21): measured

Ten sheets rendered at 32 samples (shadow 16, glow 24) into `assets/rendered/buildings3/`: walls_slum 314 s,
roofs_slum 323 s, walls_civic 279 s, roofs_civic 666 s, walls_castle 198 s, roofs_castle 443 s, walls_farm 308 s,
roofs_farm 408 s, fort 117 s, docks_farm 49 s (52 min). The fixes in 9.2 re-rendered the roof slices of all six
roof sheets (about 35 min) and the fort towers. In-game shots: `build/mockups/ingame/g11_slum.png`,
`g11_civic.png`, `g11_castle.png`, `g11_farm.png`, `g11_fort.png`, `g11_civic_dusk.png`, `g11_farm_dusk.png`.

All of `buildings3/` is now 6.3 MB as lossy WebP (every wall and roof set, fort, docks_farm, props, greenery).

**Full batch, firm:** the G11 sheets again at 48 samples, about 70 min; furniture, terrain and dressing (still the
kit v2 designs at density a) about 20 min: **about 1 h 30 min**, ending at about 7.8 MB as WebP. If the 32-sample
pilot sheets are accepted as final, only the last three: about 20 min.
