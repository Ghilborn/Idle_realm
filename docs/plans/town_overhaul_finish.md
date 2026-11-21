# Town overhaul: plan to finish (roadmap 14.12+), 2026-11-20

Builds on `town_overhaul_handover.md`. Two big threads: **start the building art over** (kit v2,
from the owner's references in `reference_art/`, the folder for all asset examples), and **close the code items** left by 14.4–14.11.
Status: draft, waiting for the owner's answers in section 6.

## 1. Re-examining the current kit against the references

The references (styles B–E, the non-square houses, blacksmiths, alchemist, castles, temple, stables,
farms, garden district) share a look the current kit does not have:

| References | Current kit (v1) |
|---|---|
| Chunky voxel everything, including roof shingles, each tile slightly varied | Walls voxelised, but roofs, ridges and copings are smooth meshes; flat look |
| Squat 1–2 storey bodies under big, steep, overhanging roofs | Tall, thin bodies; roofs small next to walls |
| Stone plinth / foundation, buildings set on a yard of cobbles or grass | Walls start at the ground, no plinth, no yard |
| L, U, courtyard and cross-gabled footprints | Rectangles only (`Rect2i`, roof sliced per cell along one ridge) |
| Heavy dark timber, saturated warm palette, per-district roofs (slate, red clay, thatch) | Light timber, dull colours; thatch and slate read dark when shaded |
| Clutter tells the purpose: anvils, barrels, crates, signs, vines, flower boxes, lanterns | Almost no dressing |
| Warm window glow at night | Glow baked into the single render |
| Castles: grey stone, red cone-roofed towers, on a rise | Granite/rubble pieces swapped between town and castle; walls 168 px over 1-storey houses |

Conclusion: a re-style cannot fix this; the piece list, roof system and footprint shapes must change.
That is a restart of the kit (v2). What stays, because gameplay depends on it: 64×32 tiles,
32 px height levels, hero scale (storey 84 px, doors 76 px), light from the upper left, no baked
ground shadows, L/R + interior + stub wall facings for the cut-away, and `BuildingKit` as the
assembler.

## 2. Art track: kit v2 (owner gates marked G)

Follows `create_art_assets`. v1 stays live until v2 is complete; `data/building_kit.json` gets a
`kit_version` switch so the game never shows a half-done kit.

| Step | Work | Who | Gate |
|---|---|---|---|
| A0 | Style guide `docs/art/style_guide_v2.md`: palette per district sampled from the refs (swatch strip), voxel size, materials, lighting, glow, greenery, prop language. Refs stay in `reference_art/` (the owner's folder for all asset examples). | Coordinator + Haiku (swatch script) | **G1** guide + swatches |
| A1 | Tier 0 spec `docs/art/building_kit_v2.md`: units, new piece families (plinths, voxel-shingle roofs with valleys/cross-gables/hips for L/U/T footprints, dormers, jetties, porches, balconies, chimneys, dressing props, glow overlay layer, 2–3 seeded weathering variants per wall), piece-id list, MB and render-time budget. | Coordinator drafts, Sonnet art agent checks feasibility | with G1 |
| A2 | Tier 1: ONE common timber house, SE, samples 8, beside v1 and the ref, in one montage. | Sonnet art agent | **G2** |
| A3 | Tier 1 round 2: one still per district (slum, common, wealthy/garden, civic, castle) + a farm. | Sonnet art agent | **G3** |
| A4 | Tier 2: one assembled building per district, 4 views, cut-away and night glow, via `kit_mockup.py`. | Sonnet art agent | **G4** |
| A5 | Landmarks tier 1–2: castle with throne room, temple, guild hall, market stalls, fountain, gallows, walls and gate passage (height matched to houses), docks. | Sonnet art agent | **G5** |
| A6 | Tier 3: all v2 sheets in the background (est. 30–45 min GPU), `kit_imports.py`, size report. | Sonnet art agent | — |
| A7 | Switch to v2, delete v1 sheets and their tools, update CLAUDE.md art section and `CREDITS.md`. | Haiku | final screenshots to owner |

New Blender code goes in `tools/blender/kit2_*.py` (one art agent owns them), so v1 keeps
rendering until the switch.

## 3. Code tracks

**B. Kit v2 in game** (after G2; the layout part can start earlier)
- B1 Non-rectangular footprints: buildings as a union of rects (L/U/courtyard) in the settlement
  layout, `InteriorLayout`, doors, nav and saves. Sonnet Plan agent drafts first (risky, wide).
- B2 `BuildingKit` v2: roof composer per footprint, plinths, dressing by building purpose,
  weathering variants, night glow layer, cache of assembled pieces (the speed item).
- B3 Place what v1 never did: jetties, porches, balconies, lean-tos, dormers, buttresses,
  `shop_closed` at night, gate passage/portcullis/leaves, water gates; fix far-wall door view.
- B4 Interiors: kit furniture in `InteriorView`; `SettlementTown` furnishes from `InteriorLayout`;
  upper floors from the layout (retire `upstairs.gd`) so upstairs staff work upstairs; protect
  village townsfolk spots.

**C. Bugs and speed** (independent, can start now)
- C1 Load hitches: warm city caches at load; lay out extra cities on a worker thread.
- C2 Resumable path searches (or smaller townsfolk margins) to stay in the queue budget.
- C3 Mountain cities: unreachable height-2 side-street doors (`_connect_terraces`); put the case
  back in the tests.

**D. Gameplay hooks** (after B1, since city kinds reshape districts)
- D1 City kinds (mining, port, market) shape districts; highways between cities.
- D2 Brothel, fighting pits, jail and castle court get gameplay; dialogue from `town.staff_at(b)[0]`.
- D3 Horses outside the home city: posts in villages and extra cities, Stables via a post, trades
  near a post, moving townsfolk riders; village staff.
- D4 Housing: save up for a plot instead of settling in the wilds, door facing the street, Keep
  fitting, raised plots checked, `--house=` on a city plot.
- Scouting cities as towns: already done in the working tree (`orders.gd` + 2 tests); verify and
  commit in wave 0.
- Not in scope: the corpse-recovery death loop (owner: skip for now).

## 4. Waves

| Wave | Runs in parallel | Ends with |
|---|---|---|
| 0 | Commit scouting fix (Haiku: check.ps1). A0+A1 (coordinator). C1, C2, C3 (Sonnet each). B1 plan (Sonnet Plan). | **G1** |
| 1 | A2→A3 stills. C finishing. B1 implement (layout files only). | **G2, G3** |
| 2 | A4 + A5. B2, B3 against tier-2 pieces. | **G4, G5** |
| 3 | A6 tier 3. B4. D1. | check.ps1, screenshots |
| 4 | A7 switch-over. D2, D3, D4. APK build, phone check. | roadmap, CLAUDE.md, commit |

File ownership per wave: one agent per file; `building_kit.gd`/`data/building_kit.json`/its test
belong to the B agent, `settlement_layout.gd`/interior layout to B1, nav/path files to C, Blender
`kit2_*` to the art agent. Agents run `--only=` tests, `--check-only` every edited script and boot
the main scene; the coordinator runs `check.ps1` (background, ~7 min) and commits per finished step.

## 5. Acceptance

- Every seed-7 building assembles from v2 with no missing piece in all 4 views (kit test).
- Side-by-side screenshots (`--seed=7 --zoom=0.4`, `--start=blacksmith`, castle, village, night)
  approved by the owner.
- Building art size reported before → after; no first-touch city hitch over 100 ms on PC.
- 165+ tests pass, clean boot, saves still load (bump `SaveGame.VERSION` with a migration if B1
  changes the building format).

## 6. Owner decisions needed (recommended first)

1. **Kit approach: decided 2026-11-20, new voxel kit v2** for all buildings (no whole-building bakes).
2. **Look per district: decided, by district:** slate + gardens for wealthy/garden, red-tile timber
   for common/market/crafts, patched thatch for slums, grey stone + red cone roofs for castle/civic,
   red tile for village farms.
3. **Render style and scale: decided 2026-11-20, style 1 (chunky voxel, ~3 sheet px per voxel) at
   1.5x model scale for ALL art** (buildings, characters, terrain), after the mock-ups in
   `build/mockups/kit2/` (`styles_montage.png`, `scale_phone.png`). 7.5 tiles across a portrait
   phone (11.3 today); more detail per model (pegs, shingle joints). Rough art size ~58 MB (today
   ~26 MB); measure at tier 3. Coordinator's architecture call: world units stay 64×32 / 32 px
   levels / 84 px storey (no logic change); sprites are rendered at 1.5x pixel density, drawn at
   1/1.5 in the world, and the default camera zoom becomes 1.5, so the screen shows them 1:1.
   One `ART_SCALE` constant (data) drives sheet loading, terrain layer scale and camera.
   Earlier note, kept for the record: the owner asked for one tier-1 montage of the same Owner asked for one tier-1 montage of the same
   house in 5 styles that all fit the piece-assembled kit: chunky voxel 1x, voxel 2x, smooth
   painterly, pixel-art post-process (quantised palette + outline), cel shaded with ink lines;
   each with an APK estimate and a seam test (styles with outlines or quantising can show seams
   between pieces). Note: v1 voxels are already about 1 sheet px, so "finer voxels at 1x" adds
   nothing; the voxel choice is chunky (refs) at 1x vs 2x.
4. **Usage (2026-11-20):** window resets in ~2 h, weekly 2%.

## 7. Direction change after the in-game review (2026-11-21)

- Kit v2 (chunky 3-px voxels, flat emission shading, 1.5x) was judged "terrible" in game. Roof and
  storey seating was a code bug (v1 heights used for v2 pieces), now fixed in `BuildingKit`.
- New look target: `reference_art/cities/Garden District.png`. Trees and bushes are skipped for now.
- G7 mock-up (`build/mockups/kit2/g7_direction.png`, `docs/art/style_guide_v2.md` "G7 direction"):
  the owner chose **option a at art scale 2.0**. Voxels are about 1/3 of kit v2's (about 1.4 px on
  screen), with real Cycles lighting (warm key, sky fill, bounce, AO) and a dusk mood with lamp glow.
- `art_scale` target is now **2.0**, not 1.5. The default zoom shows about 5.6 tiles across a phone.
  Sheet "scale" is 2.0 for the new kit; the ART_SCALE code already supports any value.
- Estimates: buildings ~15 MB in the APK as lossy WebP, a full-kit render of ~30-45 min.
- Risk: lit pieces cast shadows across piece borders. The next gate (G8) proves seams on one
  assembled house, rendered piece by piece with neighbours as shadow-only context, against a
  whole-house render, at real game size. No batch before G8 passes.

### G8 result and decisions (2026-11-21)

- G8 passed (`build/mockups/kit3/g8_seams.png`): pieces rendered with their real neighbours visible,
  each sprite keeping only the pixels it owns (approach C), match a whole-house render (day 28 px > 16,
  cut-away 0). Dusk leaves small errors next to strong lanterns.
- Owner decisions: **shadow sprites** for shadows cast across pieces (each projecting piece carries a
  soft shadow sprite drawn with multiply blend over its neighbours and the ground), and **one day sheet
  darkened in game at dusk** (CanvasModulate) plus additive share-normalised **glow** sprites. No
  separate dusk sheet.
- Kit v3: `assets/rendered/buildings3/`, `"kit_version": 3`, sheet `"scale": 2.0`, `kit3_dims` in
  `data/building_kit.json`. Estimates: ~75-80 min full render, ~7-8 MB in the APK.
- Next gate G9: a pilot (common district walls, roofs, props) rendered and judged **in game**
  before the full batch.
