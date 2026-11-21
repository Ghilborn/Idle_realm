# Building kit v2 spec (tier 0, gate G1), 2026-11-20

Replaces the v1 art completely (`building_kit.md` is kept for the record). The look comes from
`docs/art/style_guide_v2.md` and the owner's references in `reference_art/`. The approved tier-1
style is **style 1, chunky voxel** (`build/mockups/kit2/styles_montage.png`) at **1.5x model
scale** (`scale_phone.png`). The plan is `docs/plans/town_overhaul_finish.md`.

## 1. What stays from v1 (the contract with the game)

- World units: 64×32 diamond tiles, height level 32 px, storey 84 px, door 76 px (double 88),
  hero ~70 px. Gameplay, layouts and interiors don't change size.
- Light from the upper left: the -Y face (screen lower left) is lit and the +X face is shaded.
  Every directional piece comes in **L** and **R** facings; nothing is mirrored.
- Snapping: edge pieces anchor on the edge midpoint, vertex pieces on grid vertices, and cell
  pieces on the cell centre. All anchors are at base z, as v1 section 2.
- Cut-away: exterior / **interior face** / **cut stub** for every wall piece. The roof and upper
  storeys are hidden in code.
- No ground shadows in the render. Each sheet is `<sheet>.png` + `<sheet>.json`, trimmed and packed.
- `BuildingKit` stays the assembler and `data/building_kit.json` the district switches. Piece ids
  keep v1 names wherever the meaning is the same, so the assembler changes only for new families.

## 2. What changes

| | v1 | v2 |
|---|---|---|
| Sheet density | 1x (1 sheet px = 1 world px) | **1.5x**: sheets rendered at 1.5x, drawn at 1/1.5, default camera zoom 1.5. Each sheet JSON carries `"scale": 1.5`, so v1 and v2 sheets can coexist during the switch. |
| Voxel | 0.0227 units (1 px), roofs smooth | **0.045 units = 3 sheet px**, chunky and visible like the refs. **Everything is voxel, roofs included**: shingles, tiles and thatch are built per tile/course with per-tile tone and height jitter. |
| Proportions | tall bodies, small roofs | Squat: a stone **plinth** (0.3 level) under every building, 1 storey plus an attic as the norm, steep roofs (50–58°), deep eaves (0.35 tile), bargeboards. The roof is the biggest mass. |
| Footprints | rectangles only | Rectangles plus **L, T, U and courtyard** (code: B1). Roofs gain valley, cross-gable and inner-hip pieces. |
| Glow | baked into windows | Day pieces have dark glass. A separate **glow overlay** sheet (emissive panes + a soft light pool) is drawn at night and in interiors. |
| Purpose | almost no dressing | **Dressing** sets per trade, placed on the plot and against walls (section 4.K). |
| Greenery | none | Ivy and vine overlays for edges, flower boxes, shrubs, small trees in gardens. |
| Variety | 1–2 variants per piece | 3 seeded weathering variants for plain walls and 2 for roof mids. Weathering stays within each material's own hues (tone shifts, replaced tiles of the same clay, soot, cracked plaster showing lath); **no moss or green on buildings** (owner rule, G3). Greenery is separate (family L). |
| Walls and towers | 168 px town wall over 1-storey houses | Town wall 2 levels high, about 104 px with crenels. The castle curtain is taller. Town towers use town stone; castle towers use castle stone and **red cone roofs**. |

## 3. Districts (materials; colours in `style_v2_palette.json`)

| Set | Walls | Frame / trim | Roof | Accents |
|---|---|---|---|---|
| slum | weathered planks and wattle-and-daub, patched; rough fieldstone plinth | crooked dark posts | patched straw thatch, rough shingle add-ons, scrap patches | rag awnings, laundry, lamplight |
| common / market / crafts | plaster infill in a dark heavy timber frame; rubble lower panels | dark oak, braces, jetty corbels | **red clay tile** | flower boxes, trade signs, stalls |
| wealthy / garden | dressed stone ground floor, timber frame over pale plaster | carved bargeboards, finials | **dark slate**, dormers, chimneys | lanterns, gardens, hedges, fountains |
| civic (temple, hospital, guild halls, jail) | pale ashlar, quoins, buttresses | stone trim, tracery | dark slate, belfry | banners, stained-glass glow |
| castle | grey coursed stone, crenels | grey trim | **red cone roofs** on towers, slate on halls | banners, braziers |
| farm (villages) | plank and timber-frame barns, plaster farmhouses | dark oak | red tile (houses), thatch (barns) | hay, fences, carts |

## 4. Piece families

Counts are separate sprites, with L/R facings counted. v1 counts are in brackets.

- **A. Walls, 6 sets** (~36 per set, ~216) [182]. Per facing:
  - exterior plain ×3 weathering variants;
  - window, door frame, shop front (open/closed), cart door;
  - upper plain/window, jetty beam;
  - interior plain/window/door, stub plain/window/door.

  Each set also has an outer corner, an inner corner, a T-joint and a **plinth** (straight and corner).
- **B. Roofs** (~170) [126]. Per covering (thatch, red tile, slate, castle slate):
  - spans 2/3/4 (5 for civic) × 2 ridge directions × (mid ×2 variants, near gable, near hip, far end);
  - **new for L/T/U footprints:** valley/cross-gable join and inner hip;
  - gable triangles per set and span;
  - dormers, chimneys (3), belfry, **cone caps** for towers (2 sizes).
- **C. Floors** (20), **D. Stairs** (28), **E. Doors** (36): same lists as v1 sections C–E, re-made.
- **F. Furniture** (~220): same 68 tags as v1, 4 facings where asymmetric, plus fire frames.
  Wired into `InteriorView` this time (B4).
- **G. Street props** (~95): v1 list (stalls, fountain, gallows, well, signs, fences, hitching
  posts, …) re-made. The fountain and gallows are landmarks of the squares.
- **H. Height levels** (38): cliff faces, ramps and outdoor stairs as v1.
- **I. City walls, towers and gates** (~50): v1 list plus the **gate passage, portcullis, gate
  leaves, machicolation and water gate** placed for real (B3).
- **J. Docks, farm, special** (~30): v1 list plus crop rows for wheat, corn and vegetables, and a
  scarecrow.
- **K. Dressing, new** (~70): per-trade clutter sets anchored on cells:
  - forge: anvil, coal heap, quench barrel, tool rack outside;
  - carpenter: log pile, sawhorse;
  - tailor: cloth bolts, dye vats;
  - alchemist: hanging herbs, glowing bottles (purple glow overlay);
  - tavern: kegs, benches, hanging sign;
  - stables: troughs, hay;
  - shared: barrels, crates and sacks in 3 sizes.
- **L. Greenery, new** (~40): ivy and vine edge overlays L/R (3 heights), flower boxes L/R, shrubs
  (3), hedges (straight and corner), small garden trees (2), planters.
- **M. Glow overlays, new** (~60): one per lit window or door piece, plus forge and fire light
  pools. Additive, night only.
- **N. Jetties, porches, balconies, lean-tos, buttresses** (~40): placed for real this time (B3),
  4 facings where needed.

**Total ~1,100 sprites** (v1: 768). The built catalogue (G6) had **1,068 sprites + 41 aliases + ~148 glow
overlays (and their pools)**; after the street-variety pass it is **1,192 sprites + 41 aliases + ~185 glow overlays**,
see section 8.

## 5. Budget (measured at G6)

- **Pixels.** Packed sheets come to about **31 M sheet px** (roofs ~17 M, walls ~4.4 M, furniture, props,
  terrain, fort, docks, dressing and greenery ~7.4 M, glow overlays ~2 M), against 9.1 M for v1. As PNG in the
  repo that is **~29 MB** (v1: 8.0 MB). As lossy WebP (quality 0.49, the import setting) the measured ratio is
  about 1/18 of the PNG (roofs_civic 4.3 MB PNG -> 0.22 MB, walls_common 0.81 MB -> 0.06 MB), so the kit adds
  roughly **2-3 MB to the APK**. Roof slices are over half the pixels; dropping the mid2 variants would save ~4 M px.
  Characters and terrain at 1.5x are a separate later batch.
- **Render time.** Measured at 32 samples on the GPU: walls_common (50 pieces + 24 overlays) 19 s,
  roofs_civic (45 pieces, the biggest sheet) 74 s. The whole catalogue comes to **about 15-20 min** (about 17-22 min with the 124 street-variety pieces), far below
  the G1 guess of 2-2.5 h (the voxel meshes are emissive only, no light paths to trace). It still runs in the
  background as 14 batches with a log each (`kit_render_all.sh --v2`).

## 6. Approval steps

| Gate | Shows | Cost |
|---|---|---|
| G1 (this) | this spec, the style guide and the swatch sheet | text and one image |
| G3 | one tier-1 still per district (slum, common, wealthy, civic, castle, farm), each beside its ref | ~1 min of renders |
| G4 | tier 2: one assembled building per district in 4 views, the cut-away and night glow; one L-footprint house | <10 min |
| G5 | landmarks: castle with throne room and towers, temple, guild hall, market square with stalls and fountain, gate passage | <10 min |
| G6 | one piece per family per district at low samples (`g6_catalog.png`), G5 fixes before/after (`g6_fixes.png`) | ~1 min |
| Batch | all families, in the background, with a size report | ~15-20 min GPU (measured) |

## 7. Tooling

- The builders live in `tools/blender/kit2_*.py`:
  - `kit2_pieces.py`: sizes, voxel builder, materials from `style_v2_palette.json`, roof courses (gable, shed,
    cone, **hip end**: a gable spec with `hip=(end eave, inward sign)`), glow colours (amber, capped; violet for
    `S.magic_mats`);
  - `kit2_catalog.py`: district wall / roof builders (`wall`, `roof_piece(part, ridge, span=...)` with parts
    mid / near / far / hipnear / hipfar / valley / inner) and the G4 mock-up sheets (`SHEETS`);
  - `kit2_families.py`: the full catalogue, `CATALOG` = game sheet name -> pieces (families A-N);
  - `kit2_render.py`: renders one sheet at 1.5x: `-- <sheet> <out_dir> [--samples=32] [--only=..] [--dry]`;
    `--dry` builds every piece without rendering (counts per family, empty pieces, estimated px);
  - `kit2_g6.py`: the G6 check montages; `kit2_swatches.py`: regenerates `style_v2_swatches.png`.
- v1's `kit_*.py` stay until the switch (plan A7), then they are deleted.
- Batch: `bash tools/blender/kit_render_all.sh --v2 [log_dir] [samples] [b01 ...]` writes
  `assets/rendered/buildings2/` (logs per batch in `build/kit2_batch_logs/`), then
  `python tools/blender/kit_imports.py --v2` (lossy WebP) and `tools/check.ps1`.

## 8. Catalogue (G6)

Sheets keep the v1 names the game asks for, so `BuildingKit` finds every id it builds today
(`walls_<set>`, `roofs_<set>`, `furniture`, `props`, `terrain`, `fort`, `docks_farm`), plus new sheets
`walls_farm`, `roofs_farm`, `dressing`, `greenery`. Every sheet JSON has `"scale": 1.5` and the v1 per-piece
meta (`page`, `rect`, `anchor`, `kind`, `facing`, `cells`, `tag`, `fire`, `anim`, `frame(s)`, `z_base_px`,
`height_px`, `span`, `ridge`, `part`). Glow overlays (family M) are separate sheets `<sheet>_glow` with
`<id>_glow` (emissive panes, fire, magic) and `<id>_pool` (soft ground light); each carries `"of": <id>`.
Aliases (`"alias_of"`) share a sprite: `post_outer/post_inner/post_t/post_pp...`, slum `base_*` = plinth,
`mono_metal_*` = `mono_shingle_*`.

| Sheet | Sprites | Families | Notes |
|---|---|---|---|
| walls_slum / common / wealthy / civic / castle / farm | 80 / 71 / 68 / 58 / 53 / 79 | A, N (E doors) | per facing: plain ×3, window, door closed/open, shop open/closed, cart door, upper plain/window, jetty, interior ×3, stub ×3, plinth; posts, plinth corner; porch floor/roof/steps, balcony, lean-to; slum jetty on posts; civic/castle buttress; castle crenels; farm adds barn walls. **Street variety** (owner-approved street mock-up): `shop_bay` (open bay: counter, goods, let-down flap, lit interior; slum/common/wealthy/farm), `porch_long2/3/4` and `jetty_joists` (same sets), `lean_to2/3` + `lean_to2/3_forge` (forge, anvil, coal heap, lit coals; + civic), `passage_arch` + `passage_floor` (arched courtyard gate through a wing; common/wealthy/civic/castle), slum board-clad `boards_plain/window/door`, `upper_boards(_window)`. Multi-tile pieces run along +X (L) / +Y (R) from the origin edge |
| roofs_slum / common / wealthy / civic / castle / farm | 37 / 37 / 49 / 45 / 27 / 43 | B | spans 2-4 (civic, castle 3-5; farm 2-3 + barn thatch 3-4) × ridge X/Y × mid, mid2, near, far; hip ends (wealthy, civic); valley + inner corner × 4 views; chimneys ×3; dormer slices; belfry; castle flat roof and cone caps (2 sizes); slum mono roofs. Castle halls use civic slate |
| terrain | 78 | C, D, H | 10 floors × 2; stairs wood/stone bottom/mid/top × 4; ramps, outdoor steps × 4; ladder, trapdoor; cliffs earth/rock/retaining L/R/outer/inner, earth lip |
| fort | 52 | I, E | town wall (104 px) and castle curtain (168 px): outer plain/loop, inner, corner, stairs; round towers base/mid/top/cap (town 2×2, castle 3×3, anchor = footprint centre); gate block, leaves open/closed, portcullis up/down, machicolation; water gate |
| furniture | 220 | F | all 68 v1 tags, 4 facings except the 14 symmetric ones (carpet S/E), fire frames small/big × 6 |
| props | 107 | G | v1 list: stalls ×3, signs ×18 + bracket, fountain + 4 water frames, gallows, well, fences, laundry, ...; plus bench; awnings sized to 1/2/3-tile bays × red/blue/ochre (`awning<n>_<col>`), `lantern_wall` L/R (wall or gate) and `lantern_post` (lit) |
| docks_farm | 33 | J | v1 list + crop rows wheat/corn/veg, scarecrow; windmill + 8 sail frames |
| dressing | 28 | K | forge (anvil, coal heap, quench barrel, tool rack), carpenter (log pile, sawhorse), tailor (bolts, dye vats), alchemist (herbs, glowing bottles), tavern (keg stack, bench), stables (trough, hay bales), barrels / crates / sacks in 1-3 |
| greenery | 27 | L | ivy and flowering vine L/R × 3 heights, flower boxes red/gold L/R, shrubs ×3, hedge + corner, small trees ×2, planters ×2, `tree_court` (court / square tree in a stone kerb) |

Glow overlays: ~185 lit pieces (windows, doors, shops, upper windows, lamps, candles, forges, kilns, ovens,
smelters, braziers, magic bottles; the street-variety pass added 37: shop bays, lean-to forges, board-clad
windows/doors, lanterns). The street-variety pass added **124 sprites** in all (ids per sheet in
`build/mockups/kit2/new_piece_ids.txt`), so the catalogue is now **1,192 sprites** + 41 aliases.

## 9. Variety pass in the assembler (kit_version 2)

`BuildingKit.look(b)` (scripts/world/building_kit.gd) gives each building its own look, all numbers in
`data/building_kit.json` (keys `variety`, `type_looks`, `shop_looks`, `dressing`, `greenery`, `type_sets_v2`,
`upper_sets_v2`; spans for `farm` and `barn`). Dice: `hash([vseed, "variety", sid])`, so no other stream moves.
Kit v1 ignores all of it.

- **Per base set** (`variety.<slum|common|wealthy|civic|castle|farm>`): weighted `wall_sets`, `roof_sets` (a set whose
  sheet is missing or whose spans do not fit falls back to the base set), `storeys` (visual 1/2/3, never fewer than the
  interior has, at most `extra_storeys_max` more: an unenterable loft), `roof_forms` (gable/hip; hip only on sets with
  hip ends), and chances `dormer`, `chimney`, `jetty`, `flower_box`, `ivy`, `balcony`, `mid2`, `plain3`.
- **Per type** (`type_looks.<type>`): `porch` (porch_roof + porch_steps over the street door), `lean_to` (lean_roof + lean_post
  on a side wall with a free yard cell outside), `shop_front`/`awning` (shop_open beside the door + props/awning), `cart_door`,
  `sign`, `chimney`, `dressing` (dressing-sheet ids placed once each), and per-type overrides of the chances.
- **Dressing** goes on the building's `yard`: free lot cells (kind yard, no occupant) just outside its +x/+y walls, notch cells
  first, then cells by a street, never a door front (SettlementLayout._assign_yards, filtered by SettlementTown against the
  final door fronts). It is decoration only: no collision, no NavGrid change. Edge pieces (`tool_rack_out`, `herbs_hanging`,
  `drying_hides`) take the L/R facing of the wall they stand against.
- Add-ons are optional pieces: only added when the sheet has them. Roles `addon` / `dressing`; drawn only in the full view.
  `BuildingKit.glow_pieces(pieces)` returns the `<sheet>_glow` overlays (`<id>_glow`, `<id>_pool`) of lit pieces.
- Shapes: `data/settlements.json` `shapes` (chance 1.0, `min_size` per shape, `min_footprint_v2` for guild
  halls and manors so a U fits); more types list shapes in `building_types.json`. Seed 7: about 35% of the city is shaped.
- Tests: `tests/test_building_variety.gd` (uses `tests/data/kit2_catalog_ids.json`, dumped from `kit2_families.CATALOG`).
