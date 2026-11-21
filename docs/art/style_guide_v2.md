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
