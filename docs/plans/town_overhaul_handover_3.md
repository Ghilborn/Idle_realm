# Town overhaul: handover 3, 2026-11-22

For the next agent. Read `town_overhaul_handover_2.md` first (state up to 2026-11-21, decision list,
how to work on the kit); this note covers what changed since and what is next.

## 1. What changed (commits f0c72af, d83d403 v0.49.0, 289c390 v0.49.1, 5f45d04 v0.49.2, and the v0.49.3 commit)

- **The game now ships kit v3 at art scale 2.0** (`data/building_kit.json` `kit_version` 3,
  `data/art.json` `art_scale` 2.0). The owner asked to see the finished Garden District look in the
  APK. Tests that check kit v1 structure now pin it with `test_building_kit.gd` `pin_v1()`.
- **Android export** (`export_presets.cfg`): the kit sheet indexes (`assets/rendered/buildings/*.json`,
  `buildings3/*.json`) are now included. They are read with `FileAccess`, so before this they
  were missing from the APK. `assets/rendered/buildings2/` is excluded.
- **Old designs done:** `tools/blender/kit3_old.py` gives native A 2.0 builders to the last
  pieces that were recoloured v2 designs: loom, kiln, oven, smelter, cart, potter's and
  spinning wheels, dye and tanning vats, crops, scarecrow, ale stake, fountain, gallows and
  haystack. The furniture, props and docks_farm sheets were re-rendered. Board:
  `build/mockups/kit3/old_designs_t1.png`. These were not judged in game; the owner should look
  at them in the APK. Fire flames are unchanged.
- **Start-up hitches:**
  - `MapView._rebuild_some` builds the minimap's chunk textures nearest-first on a 3 ms
    budget. Before, 60 chunks a frame cost 0.4-1.0 s in frames 2-6.
  - `Roads.warm_around(cell)`, called from `Main._ready`, routes the start region's roads at
    load instead of as 270-725 ms hitches in the first seconds. Load gets about 1.4 s longer.
  - `LOADPROF=1` prints a "roads warm" mark.
- **Characters at 2x** (v0.49.1): all 21 character sheets (clothes, both armours, 3 heads,
  9 weapons, 6 monsters) re-rendered with `render_characters.py ... --scale=2` (2 h 38 min GPU),
  each with a `{"scale": 2.0}` sidecar; `assets/rendered/characters/*.json` added to the export.
  Test: `tests/test_char_scale.gd`. In game: `build/mockups/ingame/char2x_pilot.png`,
  `final_v049_gate.png`. Resolution only, same models; a real A 2.0 character remodel is open.
- **Terrain at 2x** (v0.49.2): `WorldMap` now uses `TerrainArt.layer_scale()` (layers scaled,
  `map_to_local` / `local_to_map` and raised layers' `y_sort_origin` go through the sheet scale;
  1x unchanged without `assets/rendered/terrain.json`). `terrain.png` (2560x2048) and
  `grass.png` re-rendered at 2x; new `tools/blender/terrain_compose.py` assembles the sheet from
  `render_terrain.py`, `render_ground.py`, `render_swamp.py`, `render_grass.py`,
  `render_fields.py` (cameras sized from `C.ART_SCALE`). Shots: `terrain2x.png`,
  `terrain2x_heights.png`. Not checked: tall-meadow front/back sort, night lighting; the row-13
  mapping (water, path, road) was inferred from `TerrainArt` constants.
- **Version 0.49.3** (code 68, start-up service warm-up). APK: `build/IdleRealm-test-v0.49.3.apk` (test-signed, installs
  over earlier test builds); `build/IdleRealm.apk` is the debug build. About 140 MB.

## 2. Still open (recommended order)

1. **Owner looks at the APK on the phone:** frame rate, look, the new props and old designs.
2. **Remaining start-up spikes** (headless script time):
   - `Brain.decide` on the first decision: fixed in v0.49.3. `Main._ready` warms the service
     lookups (tavern, guilds, bank, and the home-city `service_nearest("tavern")`) after the
     roads; `candidates()` went from 173 ms to 12 ms, and load is 0.3 s longer ("services warm" mark).
   - `main.gd` has 60-77 ms spikes at frames 2, 12 and 102.
   - The first building cut-away costs about 100 ms.
   - Cold NavGrid chunks cost about 5 ms each.
3. **Characters at 2x (done as resolution, see section 1):** no engine change was needed. `HeroSprites.layer_scale()` / `fit()` and
   `ArtScale` honour the `{"scale": 2.0}` sidecar that `render_characters.py --scale=2` writes:
   256 px frames, feet at (128, 196), drawn at half size. The pilot (`clothes`, `male_head1`) is
   seen right in game (`build/mockups/ingame/char2x_pilot.png`); test `tests/test_char_scale.gd`.
   All layers a walker stacks must share one scale (the body decides), so every other sheet
   (armours, heads 2-3, 9 weapons, 6 monsters) was rendered at 2x in one background batch, about
   3 h of GPU time (done). This is resolution only; the models are
   the same, with no new detail.
4. **Terrain:** at 2x resolution now (section 1). Left: trees, rocks and other world props
   (`prop_art`, `render_terrain.py` tree slots) are still 1x models re-rendered, not A 2.0
   remodels; and the Garden District dusk mood is only at night (day is bright).
5. **Not seen in game yet:**
   - the closed-shop fronts at night (re-shoot `--start=provisioner --outside=4 --hour=23`);
   - a city-plot house door (D4);
   - the D4 3-hour `sim_house` soak.
6. **Indoor stair flights and room walls** are still placeholder boxes; the kit needs pieces
   for them.
7. **Not started:**
   - D2: brothel, pits, jail and court gameplay;
   - D3: horses outside the home city;
   - B3 rest: courtyard arch, gate lanterns, far-wall door view.
8. **A7 switch-over:**
   - delete the v1/v2 sheets and tools; v1 `buildings/` is still shipped as a fallback, so check
     nothing falls back first;
   - update CLAUDE.md (kit v3 and art scale 2.0 are now the default), CREDITS, and roadmap 14.x.
   - The APK is about 140 MB; dropping v1 sheets will shrink it.
9. The owner decisions in `town_overhaul_handover_2.md` section 4 that are still open:
   items 2-8. Item 1, turning kit v3 on, is decided: yes, at 2.0.

## 3. Working notes

- Run Godot test filters from PowerShell. Git Bash swallowed the output in this session, and
  filters with spaces matched nothing from PowerShell. Use one word, e.g. `--only=kit`.
- APKs are built from a clean worktree of the commit, `A:\IdleRealm_apk`
  (`git -C A:\IdleRealm_apk checkout --detach <sha>`, then `tools\build_android.ps1` there), so
  agents' uncommitted edits stay out.
- The weekly usage limit was the constraint in this session. Run at most two agents at once:
  more made Godot test runs crawl.

## 4. Hero as a voxel model (started 2026-11-22, tier 1 not approved)

Owner request: re-make the hero at "A 2.0" quality as a voxel model in the style of
`reference_art/characters/hero_voxel_mage_reference.png`: chibi proportions (head about 1/4 of
the height), anime eyes, chunky layered hair, crisp flat-coloured cubes. The hero becomes a
**naked base model** (plain undershorts, bare feet) with outfits as separate equipment layers;
the head stays its own swappable layer. Start with the base only.

Tier-1 pilot (`tools/blender/hero_voxel.py`, `hero_voxel_board.py`; `voxelize.py` gained an
optional `group=True` so parts on one joint share a grid):
- Approach: smooth parts on the existing rig, then voxelized, which keeps `hero_anims`, the
  8 yaws and the feet anchor. Densities (filled voxels, body + head): ~45 tall 2,960; ~60 tall
  6,091; ~80 tall 13,180. A 24-frame SE row renders in about 15 s.
- Pictures: `build/mockups/char_voxel/t1_board.png` (reference, current hero, 45/60/80),
  `ingame_t1.png` (composite in the tavern), `row_se_60.png`.
- **Verdict: not close enough to the reference.** The hair reads as a lumpy hat; the limbs look
  thin and segmented; the per-voxel corner shading (`V.SHADE`) draws stripes like muscles on
  the torso; the colours are muddy rather than the reference's clean flat voxel colours; the face
  barely reads at 256 px frames.
- **Recommended next approach:** author the voxels directly (a palette colour per voxel, like a
  MagicaVoxel model) per body part, rather than voxelizing smooth shapes. Keep one grid per
  rigid part (head, torso, pelvis, upper/lower arms and legs, hands, feet) and pose the parts with
  the existing rig. Design the head (face, eyes, hair) as hand-placed voxel layers, and use
  flatter shading (light from the upper left, no per-voxel corner darkening). Aim for ~60 voxels
  tall and judge in game. Then outfits (clothes, leather, steel) as voxel shells on the same
  parts; weapons and monster holdouts re-fitted to the new proportions.

### Hand-placed attempt (2026-11-22, round 5, not approved)

`tools/blender/hero_vox_hand.py`: hand-placed voxel parts on the existing rig (head on `neck`),
flat palette, light from the upper left. Owner target ~1,000 voxels: final 1,087, 36 tall, head
with hair about 14 of the 36. Pictures: `build/mockups/char_vox_hand/round_5.png` (reference,
768 px, 256 px), `ingame.png`, rounds 1-4 `r1_768.png`..`r4_768.png`.
- Better than the voxelized pilot (clean flat colours, readable face), but still far from the
  reference: the hair is a curly cap, not layered swept strands; the eyes are small with no brows;
  the body is blocky and stiff (thin arms, small flat feet); the shorts read like a nappy.
- **Key finding for the owner:** the reference's detail (strand hair, eye shading, trim) needs far
  more than 1,000 voxels; the "~1,000 voxels" label on the reference image is not what it shows.
  At ~1,000 voxels the hero is about 36 voxels tall, so a strand of hair or an eye is 1-2 voxels.
  Options: keep ~1,000 and accept a simpler look, or allow ~3,000-6,000 (about 45-60 tall) to match
  the reference.
- Only the SE stance pose is checked. Wiring into `render_characters.py` (8 yaws, `hero_anims`,
  layers, refitting weapons/outfits/monster holdouts) is about half a day of agent work.

### ~6,000-voxel attempt (2026-11-22, paused at round 3 for the weekly limit)

`tools/blender/hero_vox_hand60.py` (round-5 file kept): 2,999 surface voxels (hollowed; about
3x solid), 58 tall. Rounds in `build/mockups/char_vox60/round_1..3.png` (round 3 not reviewed).
Still not close: eyes are oversized muddy blobs, hair a blocky cap, head 1.7x shoulder width
(reference 1.3x), arm gap at the shoulders, thin feet, flat grey shorts. Next steps and the exact
command: `docs/plans/hero_vox60_handoff.md` (helpers in `tools/blender/hero_vox60_helpers/`).
