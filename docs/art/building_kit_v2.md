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
| Variety | 1–2 variants per piece | 3 seeded weathering variants for plain walls and roof mids (moss, patched tiles, soot, cracked plaster). |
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

**Total ~1,100 sprites** (v1: 768).

## 5. Budget (to confirm at tier 3)

- **Pixels.** 1.5x density costs 2.25× the pixels. Chunky voxels compress worse than v1's smooth
  faces, but day/glow splitting keeps each piece simpler. Estimate **18–25 MB** for the building
  kit as lossy WebP, against 8.3 MB for v1. Characters and terrain at 1.5x are a separate later
  batch, estimated at ~36 MB and ~3 MB.
- **Render time.** The tier-1 house rendered in 4–9 s at 1.5x. At real settings, about 5–8 s per
  piece comes to **~2–2.5 h on the GPU**. It runs in the background as about 14 family batches of
  ≤15 min each, and the owner is told the estimate first (over the 30 min threshold).

## 6. Approval steps

| Gate | Shows | Cost |
|---|---|---|
| G1 (this) | this spec, the style guide and the swatch sheet | text and one image |
| G3 | one tier-1 still per district (slum, common, wealthy, civic, castle, farm), each beside its ref | ~1 min of renders |
| G4 | tier 2: one assembled building per district in 4 views, the cut-away and night glow; one L-footprint house | <10 min |
| G5 | landmarks: castle with throne room and towers, temple, guild hall, market square with stalls and fountain, gate passage | <10 min |
| Batch | all families, in the background, with a size report | ~2–2.5 h GPU |

## 7. Tooling

- The new builders live in `tools/blender/kit2_*.py`:
  - `kit2_pieces.py`: sizes, voxel builder, materials from `style_v2_palette.json`;
  - `kit2_catalog.py`: the catalogue;
  - `kit2_render.py`: renders a sheet; `--scale` defaults to 1.5.
- They grow out of `kit2_style_mockup.py`. v1's `kit_*.py` stay until the switch (plan A7), then
  they are deleted.
- `kit_render_all.sh` and `kit_imports.py` get a v2 mode; sheets go to `assets/rendered/buildings2/`.
