# Handoff: swamp combined v3 (worktree swamp-art, branch tmp/swamp-combined, base 7d76123). NOTHING COMMITTED YET.

Scratchpad S = C:\Users\Rioht\AppData\Local\Temp\claude\81806673a6cc5b8f\957f922e-b09f-4c88-8b89-27c014c3467b\scratchpad

## Done (working tree, uncommitted)
1. Flora: snag + leaf_shrub removed (swamp_flora.py, _sheet.py, _montage.py, terrain_art.gd weights); sheet repacked (24 frames, 2048x1536, 2.12 MB, was 2.28 MB).
2. Glow RED: swamp_flora.py (CAP_TEAL red cap, GLOW_CYAN now red tones, pale stem, glow_reed tips); glow_mushroom + glow_reed re-rendered (build/mockups/swamp_flora/*_se/_glow.png, samples 24), looked good.
3. Reeds: rows were identical because only 9 of 20 edge masks were ever rendered; the other 11 (x2 land/water) were copies of the nearest mask (22 of 40 rows identical, e.g. slot 2=3, 6=7, 8=12..15, 0=16..19). Sheet now stores only the 9 rendered masks x (land, water) = 18 rows: 320 -> 144 tiles; swamp_reeds.png 4.48 MB -> 2.08 MB. terrain_art.gd: REED_WATER_ROWS=9, REED_ROW_OF_SLOT table maps all 20 slots to rows (height-blended edges unchanged).
4. Mud bank P=2 (4 tiles, grass.png cols 91-94; turf 82-90 unchanged): ground_v8_swamp.py mud has P=2; swamp_carpet uses SWAMP_BANK_TILE.x + _v4_phase(cell,2). grass.png 1.84 -> 1.76 MB. ground_v8_preview.py rewritten to build compact sheets from raw renders in S\v9 (raws split from old sheets by S\split.py; new mud renders in S\v9).
   assets/rendered/{grass,swamp_reeds,swamp_flora}.png/json already replaced; sheets imported once (`--import`).
5. Frames: S\b60.png = BEFORE shore frame (frame 60 of a 200-frame run; shore at right). S\before_a.png = 2x crop (x440,y240..696,400). Crop helper S\crop.py (blender python: -- out zoom x0 y0 x1 y1 files).

## Shore edge work (owner addition), in progress
Findings: with no carpet (--nocarpet) the coast rim is smooth and curved; with carpet the edge is a straight cell-axis diagonal plus dark band. Carpet material in play is the sway's (grass_sway.gdshader), which did NOT include coast clip (carpet_clip.gdshader only used when sway is off). Dark band = rim picture from GroundBlend._kind_pixels(SWAMP_BANK/SWAMP_WATER) = first mud tile (91,0) with dark baked edge.
Edits so far (uncommitted, UNVERIFIED, first test frame showed zero pixel difference, so cause not found yet):
- shaders/coast_clip.gdshaderinc: coast_grass_cover_ragged(pos, rag) + wrapper coast_grass_cover.
- shaders/grass_sway.gdshader: includes it, uniforms coast_on, coast_rag; swamp columns (tile.x>=still_from) multiply alpha by ragged cover when coast_on.
- shaders/carpet_clip.gdshader: cell_px, still_from, coast_rag uniforms, ragged for swamp columns.
- scripts/world/water_view.gd (_carpet_done block): binds coast on the sway carpet material + coast_on=1; sets cell_px/still_from on the clip material.
Debug prints removed. A debug run with red tint segfaulted at exit after frame 32 (frames in S\fr3, f00000032.png) - inspect it to see whether the swamp branch runs (red tint = it does).
Next ideas: (a) confirm branch runs (fr3 frame); if it runs but looks the same, the visible straight line is the true smooth contour: add ragged jitter bigger, and lift dark rim pixels in GroundBlend._kind_pixels for SWAMP_BANK/SWAMP_WATER (blend dark pixels toward the tile mean); (b) check MARSH cells use the same path: ground_kind returns WATER for WATER/MARSH when WaterView.active (ok), water_view raw_for_chunk treats MARSH as wet+swamp (ok).

## Left
- Shore fix + before/after 2x crops (<=512 px) to build/mockups/swamp_combined/v3/crop_shore_a.png and crop_shore_b.png (before: S\before_a.png is stretch A; take stretch B from another frame or cell).
- Tests with timeouts: `--only="swamp flora art"`, `--only=water`, `--only="terrain and hero art build"` (run_tests.gd -- --only=...).
- Final frame to build/mockups/swamp_combined/v3/frame_shore.png (override.cfg method, DELETE override.cfg after).
- Overview sheet build/mockups/swamp_combined/v3/swamp_sheet_v3.png: adapt S\sheet2\c.py (v2 layout: turf row, mud row [now 4 tiles], floaters, reed sheet rows (first 4 slot rows of back/front, now 18-row sheet), flora at half size); inputs grass.png, swamp_reeds.png, swamp_floaters.png, swamp_flora.png from assets/rendered.
- Commit code (scripts, shaders, tools, docs) and pictures/sheets separately on tmp/swamp-combined; no merge, no push. Run Godot --import after sheet changes.
- Report (<=150 words): why rows identical (above), counts before/after (reed tiles 320->144, mud 9->4, flora 26->24 frames), sizes, commits, picture paths, defects.

## Update after resume (cuts delivered, shore NOT fixed; shore edits reverted)
Committed: code commit (generators, terrain_art.gd mapping, this note) and a sheets/pictures commit. Tests pass: swamp flora art, terrain and hero art build, water view (the "water v2" tests were not run: no water code changed).
Shore edge diagnosis (for the next try):
- The straight diagonal edge is the swamp mud-bank CARPET quad cut at the cell diamond edge. The player's carpet material is the sway's (grass_sway.gdshader), which never clipped at the coast; coast_clip.gdshaderinc is only used by carpet_clip.gdshader (reduced motion).
- Hide-layer run (--hidecycle): with the carpet hidden the coast rim is smooth and curved. The dark band is the carpet's own dark tile edge plus rim pixels; the GroundBlend rim (tile 91 pixels) is barely visible (magenta test: only a few pixels).
- I added coast clipping to grass_sway.gdshader (coast_on/coast_extra/coast_rag + bind_coast in water_view) and it RAN (debug tint visible), but the carpet was never cut: sampling `coast_tex` in the shader returned the initial fill (r=g=1) everywhere, although `_coast_tex.get_image()` and `_coast_img` hold real data (DBGC print: gpu==cpu). Cell mapping (coast_origin/inv_u/inv_v) checked OK with a cell-centre line overlay. So the open bug: the bound texture seen by the sway carpet material is stale/initial (maybe the material gets the texture before data, or texelFetch of an RG8 ImageTexture after update() on Mobile). Next step: sample with texture() vs texelFetch, or bind a fresh texture / call set_shader_parameter again after the first _coast_tex.update, then re-check; if it works, use coast_extra ~0.3 with a matching rim extra in GroundBlend._make_coast (SWAMP_WATER, land cells) and ragged jitter ~0.12 cells.
- All shore edits were reverted (git checkout of shaders, water_view.gd, ground_blend.gd); crop_shore_a.png and crop_shore_b.png in v3 are therefore the same (before = after, no fix).
