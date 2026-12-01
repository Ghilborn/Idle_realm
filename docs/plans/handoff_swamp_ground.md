# Handoff: swamp ground tier 1 (worktree swamp-art, branch feat/swamp-art)

Paused for the usage limit. Generator + water code committed to feat/swamp-art (ee613ff, WIP; this note added after, uncommitted). No Blender/Godot running. All files parse.

## Done
- tools/blender/ground_v8_swamp.py (new): kinds moss, bog, mud (P=3, 128px, `V6.render`, no diamond clip, ring 0.45), reed (tall, P=2, slots, back/front, via `V7.render`), floaters (8 sprites: 4 lily pads, 4 duckweed, one row of 128px, foot 64,98).
  Args: `-- <out> --kind=moss,bog,mud,reed,floaters --samples=12 --slots=0,1,2,4,8,5,6,9,10 --phases=all|"i,j;..." --art-scale=2.0`
- ground_v6.py / ground_v7.py: added GROUND_V6_NO_MAIN / GROUND_V7_NO_MAIN import guards.
- ground_v8_patch.py (6x6 patches), ground_v8_preview.py (appends carpets to grass.png cols 82-108, reed sheet replaces tall_grass.png for preview, tmp branch only).
- Water code (uncommitted, on feat/swamp-art): data/water.json (swamp colours/alpha, motion.swamp_calm 0.3, swamp_weed 0, "floaters" block), shaders/water.gdshader (swamp_calm, swamp_weed uniforms), scripts/world/water_view.gd (`_float_cells`, sprites as children of the chunk polygon; needs assets/rendered/swamp_floaters.png, guarded by ResourceLoader.exists). NOT yet run in Godot.
- Renders live in scratchpad `C:\Users\Rioht\AppData\Local\Temp\claude\81806673a6cc5b8f\957f922e-b09f-4c88-8b89-27c014c3467b\scratchpad\v8`: moss/bog/mud all 9 phases (latest method, ring 0.45, no clip), v8_floaters.png, reed phases (0,0) and (0,1) all 9 slots, phase (1,0) 7 of 9 slots; (1,1) missing.
- Helper scripts there: tiles_view.py (row of tiles zoomed), edge.py, crop.py.

## Findings
- Near diamond edges of low tiles are dark (lum ~0.12 vs 0.28): this is shadow from the (hidden) near neighbours' items; in a tiling the neighbour's overhanging blades cover it. Do NOT diamond-clip these tiles (clipping made dark grid lines). Verify in the in-game frame.
- Render time: low tile ~5 s at 12 spp, reed tile ~10-20 s at 8 spp.
- grass.png columns 28-39 now hold meadow short/flower tiles (old swamp carpets overwritten); new swamp carpets go to columns 82+.

## Next steps
1. Finish reeds: `blender -b --python tools/blender/ground_v8_swamp.py -- <v8 dir> --kind=reed --phases="1,0;1,1" --slots=0,1,2,4,8,5,6,9,10 --samples=8 --art-scale=2.0` (skips nothing; re-renders (1,0) fully, ~8 min, background, log to file).
2. Patches: `blender -b --python tools/blender/ground_v8_patch.py -- <v8 dir> <build/mockups/swamp_ground> --art-scale=2.0`; view 2x crops.
3. Commit generator + water code to feat/swamp-art; create tmp/swamp-preview; run ground_v8_preview.py -> copy grass.png, tall_grass.png, swamp_floaters.png (from v8_floaters.png) into assets/rendered; edit terrain_art.gd: swamp_carpet returns Vector2i(82 + kind*9 + _v4_phase(cell,3), 0) with kind moss=0, bog=1, mud=2 (wet cells -> mud, v<0.36 bog, else moss); godot --import; frame: override.cfg (window_width_override=0, height 0), `--resolution 720x1280 --write-movie <dir>\f.png --fixed-fps 30 --quit-after 200 -- --start-biome=swamp --seed=7`, delete override.cfg; return to feat/swamp-art and restore the sheets.
4. Check 2x crops (shores, seams, carpet/water joins), measure MB, report.


## Update 2026-12-01 (review fixes)
- Done: one mottled turf (moss/bog same palette, dark-green patches, olive-ochre; mud = bank), bigger pads, denser duckweed, reeds in their own sheet (`swamp_reeds.png`, TerrainArt.REED_SOURCE, `is_reed`/`reed_tile`, shore cells 50% / inland 4.5%, heads 9%), swamp turf excluded from carpet sway (`still_from`: sway smeared the busy texture into vertical streaks).
- Preview (branch tmp/swamp-preview): grass.png cols 82-108, swamp_reeds.png, swamp_floaters.png, swamp_carpet mapping. Renders in scratchpad v8e; preview sheets: `ground_v8_preview.py -- <v8e> build/preview_sheets`.
- Left: reed clumps read thin (isolated cells use the all-edge slot), no mud/bank art beyond the sand strip, swamp turf does not part round the hero.
