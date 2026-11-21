# Idle Realm art style guide v2 (gate G1), 2026-11-20

The look for all new art: the building kit first, then characters and terrain at the same scale.
It comes from the owner's references in `reference_art/` (cities, blacksmiths, alchemist,
castles, temple, stables, farms, garden district). The references guide the look only; every
model is original and procedural. Kit details are in `building_kit_v2.md`.

## 1. Fixed frame

- Pre-rendered isometric (2:1, 64×32 world tiles), light from the upper left. The -Y face is lit
  and the +X face shaded.
- **Chunky voxels**: 3 sheet px per voxel at **1.5x art scale**, shown 1:1 on screen at the
  default zoom of 1.5 (7.5 tiles across a portrait phone).
- Everything is voxel: walls, roofs, props, greenery. No smooth meshes, no outlines (they break
  at piece seams; see `build/mockups/kit2/seam_test.png`).

## 2. Shapes

- **Squat and cosy.** Low bodies on a stone plinth and big steep roofs (50–58°) with deep eaves.
  The roof is the dominant mass, and buildings read by their roof silhouette from above.
- **Chunky, slightly irregular.** Shingles and tiles are laid per course, each with a ±1 voxel
  height and tone jitter. Ridges sag a little on old and slum buildings. Timber posts are 2–3
  voxels thick.
- **Plan shapes.** L, T, U and courtyard plans break up the blocks, along with dormers, chimneys,
  jetties, porches and lean-tos.
- **Weight at the bottom.** Stone plinths and rubble lower panels. Weathering stays within each
  material's own hues (no moss or green patches on buildings; greenery is separate ivy and plants). Big
  buildings step down onto terraces where the ground allows.
- **Landmarks have tall silhouettes**: castle towers with red cone roofs, the temple spire, the
  guild hall belfry. Everything else stays low, so landmarks read from anywhere.

## 3. Colour

- Palettes per district are in `style_v2_palette.json`, with the swatch sheet
  `style_v2_swatches.png`. Each material has 3 tones: lit, mid and shade.
- **Shade tones are lifted** (luminance floor, slight cool tint). Slate and thatch must stay
  readable in shadow; this was the main v1 complaint.
- Warm and saturated by day: red clay, honey straw, cream plaster, deep greens. Heavy timber is
  almost black-brown, for contrast against the plaster.
- **Each district is distinct at a glance**:
  - common: red tile and cream plaster;
  - wealthy and garden: dark slate, pale paths and flowers;
  - slums: grey-brown, patched thatch, rag colours;
  - civic: pale ashlar and slate;
  - castle: grey stone and vermilion cone roofs;
  - villages: golden thatch, faded tile and wheat.
- Accents are small and few: trade signs, banners, flower boxes, laundry, awnings.
- **Colour-blind check.** Districts must still differ in greyscale (value and texture), not only
  in hue.

## 4. Materials

| Material | Treatment |
|---|---|
| Clay tile | Rows of rounded voxel tiles, ~5% replaced with a darker or lighter tile of the same clay |
| Slate | Thin flat courses, blue-grey, occasional lighter replacement slates, lead ridge |
| Thatch | Thick rounded mass; dense straw strokes running straight down the slope (the main texture); packed straw ends at the eave; wrapped verges; ridge with liggers. Uniform straw hues only, no moss or other colours (owner, G3) |
| Plaster | Cream, faint per-voxel noise, cracked patches showing the lath on slum and old buildings |
| Timber | Near black-brown, 2–3 voxel posts and braces, pegs visible at 1.5x |
| Stone | Coursed blocks with a 1-voxel mortar shadow; rubble with mixed sizes; tone varies within grey/sandstone only |
| Metal | Dark iron straps, hinges and signs; a little rust on slum pieces |
| Glass | Dark blue-grey by day. At night a separate glow overlay adds amber panes and a soft pool on the ground. Panes stay **amber, never near white** (capped at about #f79e42-#fcbd61, emission strength 1); the pool is soft and wide (alpha 0.38) (G5 fix) |

## 5. Light and atmosphere

- One key light from the upper left, a soft cool sky fill and gentle ambient occlusion. No ground
  shadows in sprites; the game draws one per footprint.
- **Night is a feature** (styles B, C, D). Warm window glow, lanterns, forge fire and braziers are
  emissive overlays, so night time and interiors glow without re-rendering. Magic shops get a
  violet glow.
- Fire and water get short loops: 6-frame fire, 4-frame fountain.

## 6. Greenery and life

- Buildings sit in their surroundings: ivy and vines up the walls, flower boxes, shrubs at
  corners, grass tufts at the plinth, small trees in gardens and courtyards.
- **Show the trade outside.** Anvils and barrels by the forge, logs at the carpenter, hanging
  herbs at the alchemist, hay and troughs at the stables, kegs and benches at the tavern.
- The garden district carries the most greenery and the slums the least, with mud and puddles.

## 7. Quality bar

- **Readability.** At the default zoom on a 720×1280 phone, a building's purpose must be readable
  from its silhouette and dressing alone, without labels.
- **Variety.** No two neighbouring houses look the same: 3 weathering variants, a
  window-pattern seed, chimneys and dormers.
- **Seams.** Kit pieces must join without seams: the same light and voxel grid everywhere, and no
  outlines.
- **Acceptance.** Every still is shown beside its reference in one montage, and the owner judges.

## G7 direction (2026-11-21): closer to the Garden District reference

The owner saw kit v2 in the game and called it "terrible" and "very low quality". They asked for the
town to be "far closer" to `reference_art/cities/Garden District.png` (also Building Style B/C/D and
E). Greenery is skipped for now. This gate is judged **at real game size**. G3-G6 were approved as
Blender stills and failed in the game, so the mock-up renders 720x1280 phone frames straight at sheet
resolution: art scale s shown at camera zoom s, 1:1.

### Gap analysis: reference vs kit v2 in game

| | Garden District reference | Kit v2 in game (`build/mockups/ingame/district_v2_*`) |
|---|---|---|
| Voxel vs house | ~140 voxels across a house (voxel ~0.6 of ours, relative to the house); steps visible but fine | ~80 voxels across (3 px at 1.5x): too coarse to hold slate courses, mortar or mullions, which alias into speckle |
| Lighting | Real light: warm low key, blue sky fill, bounce light, contact shadows under eaves, jetties and sills | Unlit emission: one flat tone per face direction (lit/mid/shade), so it looks like a flat-shaded diagram |
| Ambient occlusion | Deep AO in every recess (under eaves, round windows, between courses) | Faint voxel AO only, and no cast shadows |
| Roofs | Dark blue-grey slate in thick stepped courses. Each course has a lip that casts a shadow line, and its lit lower edge catches a lighter highlight. The roof is the richest surface | Pale blue-grey planes with faint courses; they read as flat sheets from the game camera |
| Timber | Near-black posts and braces standing well proud of the plaster, with shadow beside them | Thin dark lines nearly flush with the wall |
| Windows | Deep recesses, mullions and transoms, sills, glow brighter at the centre, warm light spilling onto walls and ground | Flat dark rectangles by day; the glow overlay at night has no spill |
| Massing | Cross gables, dormers, chimneys with pots, bay windows with their own roofs, porches, stone steps, jetties | Mostly simple boxes with gable roofs; few projections, so few shadows |
| Ground | Pale cobbles in small rounded stones, sunken joints and a raised pale kerb; fountain; lamp posts | Flat stone tile pattern |
| Mood and colour | Dusk key with lamp glow is the signature. Value range runs from near-black slate and timber to bright amber, with cool blue shadows against warm light | Midday, mid-values only, low contrast, no warm/cool split |

The main lesson: **lighting and voxel size matter more than palette.** At kit v2's voxel size, the
control row (same new design and lighting, voxel 0.045) is still speckled and noisy on roofs and
cobbles. At finer voxels the same lighting gives the reference's depth.

### Mock-up: `tools/blender/kit2_garden_mockup.py`

- Three original Garden-District-style houses: a manor with a cross gable, a steep cottage and a
  tall townhouse with a porch and oriel.
- A curved cobbled path with a kerb, a plaza, a fountain and lamp posts, on plain lawn.
- Everything is lit by a sun from the upper left and a sky fill, with bounces. Lanterns, lamp posts
  and lit windows carry point lights at dusk.
- Densities:
  - a: voxel 0.015 (1/3 of v2);
  - b: voxel 0.0225 (1/2 of v2);
  - c: 0.045 (the control).
- Each density at art scale 1.5 and 2.0, by day and at dusk.

Outputs:
- `build/mockups/kit2/g7_direction.png`, with a half-size copy `g7_direction_half.png`. One row per
  option: the reference scaled to the same house size, kit v2 in the game now, day, dusk.
- `g7_zoom.png`: house A at 2x, nearest neighbour.
- `g7_frames/`: the raw phone frames.
- `g7_costs.json`.

Renders take about 10-16 s per frame. The whole gate took about 5 min of GPU time.

| Option | Voxel on screen | Kit sheets | APK (lossy WebP, est.) | Full-kit render (est.) |
|---|---|---|---|---|
| v2 now (c1.5) | 3.1 px | 36 MP | 8.6 MB (measured) | 15-20 min (measured) |
| a1.5 | 1.0 px | 36 MP | ~9.0 MB | ~25-35 min |
| a2.0 | 1.4 px | 64 MP | ~15.4 MB | ~30-45 min |
| b1.5 | 1.5 px | 36 MP | ~9.1 MB | ~20-25 min |
| b2.0 | 2.0 px | 64 MP | ~15.0 MB | ~25-35 min |

How the estimates were made:
- APK size: WebP bytes per pixel of the same house (Godot quality 0.49) relative to the control,
  times (s/1.5)^2. Finer voxels add only about 5% per pixel; the scale is what costs.
- Render time: a phone frame costs the same lit or flat, at 0.12-1.3 M faces (about 10.5 s, mostly
  fixed overhead). The extra cost is voxel painting (x5 for b, x12 for a, per house) and pixels
  (x1.8 at 2.0).
- Memory: at density a, kit2's voxel-AO integral image grows 27x. Drop it in favour of Cycles AO
  when the kit is lit.

**Recommendation: b at 2.0.**
- Its 2-px voxels relative to the house are closest to the reference: fine courses and mullions,
  but the voxel steps still show. Option a reads as a smooth render and loses the voxel character.
- APK cost is about +6.4 MB, and a full batch takes about 30 min.
- If APK size or the wider view matters more, b at 1.5 gives most of the gain for almost no cost.
  Scale 2.0 at zoom 2.0 shows about 5.6 tiles across instead of 7.5.

The main risk for the kit is seams. Lit pieces cast shadows across piece borders, so each piece must
be rendered with its neighbours as shadow-only context. The tier-2 gate should prove this on one
assembled house before any batch.
