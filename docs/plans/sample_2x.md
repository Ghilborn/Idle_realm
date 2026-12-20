# 2x sample (phase C of outfits_finish_plan.md), 2026-12-18 - tier-1 gate, owner OK needed before the batch

Nothing committed, nothing in assets/rendered touched. Sample: build/sample_2x/{f,m}/ (female + male body_h3, arms, plate chest, wand; stance 8, run 16, slash 12; all 8 directions).
Re-run: `bash build/sample_2x/run.sh female|male` (blender `sprite_render.py --art=3`, no code change needed: `--art` already existed; the JSON then carries `art_scale` 1.5). Compare: `python tools/blender/char_pipeline/sample_2x_compare.py` -> build/sample_2x/compare_{f,m}.png (stance SE, run S, slash E; top row current 192 px upscaled 2x, bottom row 384 px) and compare_{f,m}_zoom.png (torso at 4x: left current, right 2x).

## Display scale (read from code)
- Today: frames 192 px = world area of 256 px frames at art 1.5, JSON `art_scale` 0.75, `HeroSprites.fit`: `sprite.scale = 1/(TEX_SCALE(2) * art_scale)` = 1/1.5 per sheet px. Head sheets: art 4.5, art_scale 2.25, `HeadSprite` scale = body_scale / head_scale = 0.75/2.25 = 1/3 of the body sprite.
- 2x (art 3.0, 384 px frames): JSON `art_scale` 1.5 -> body scale 1/3 per px (half of today's), so the hero keeps its size. The head needs no change and stays at art 4.5 (now 1.5x the body's detail, no longer 3x): `HeadSprite` computes 1.5/2.25 = 2/3 by itself; head `dx,dy` in the body JSON are in body sheet px, so they follow. Decision: keep the head sheets (do not re-render at 6.0). All layers of one look must share art_scale 1.5 (HeroSprites already refuses mixed scales).

## Numbers (stance+run+slash = 36 poses x 8 rows = 288 frames per layer, 2 lanes rendering in parallel)
| layer | frame | sheet (px) 2x (cur, 10 anims) | PNG 2x (+mask) | WebP q75 | render |
|---|---|---|---|---|---|
| f body_h3 | 384 | 4096x1663 (4096x1351) | 6.98 MB (+0.40) | 0.70 MB | 146 s |
| f arms | 384 | 4096x539 (497) | 1.75 MB (+0.15) | 0.26 MB | 104 s |
| f plate chest | 384 | 4096x710 (641) | 3.70 MB (+0.21) | 0.49 MB | 243 s |
| f wand | 384 | 4096x83 (21+67) | 0.19 MB | 0.04 MB | 104 s |
| m body_h3 | 384 | 4096x1641 (1239) | 6.81 MB (+0.39) | 0.68 MB | 146 s |
| m arms | 384 | 4096x846 (822) | 2.61 MB (+0.21) | 0.34 MB | 109 s |
| m plate chest | 384 | 4096x747 (669) | 4.30 MB (+0.22) | 0.57 MB | 240 s |
| m wand | 384 | 4096x79 | 0.18 MB | 0.04 MB | 104 s |
- Opaque crop area is 3.85-3.9x today's for the same three anims (3.5x for the wand). Render about 4.5 s per layer-pose (chest 6.7, arms/wand mostly startup), roughly 2x today's 192 px speed. Whole sample about 22 min wall for both sexes.
- All sample sheets are 4096 wide and under 4096 high with one page (3 anims). Full 10 anims would be ~5300 px high: needs the split below.
- WebP bytes per frame-area drop ~1.4x at 2x (smoother), so on-disk growth is ~2.5x, not 3.9x (measured on chest 2.8x, body 2.2x vs the current sheet cut to the same anims).

## Split design (sheets <= 4096 per side; test "tile sheets")
Per layer and sex, three sheets by anim group, like the existing `_wt` extra page (`tools/merge_anims.py` suffix):
- A "move": stance, walk, run (40 poses; body about 1850 px high)
- B "fight": slash, block, heavy, shoot, cast (54 poses; body about 2500 px high; chop/mine/bash reuse slash-group poses)
- C "rare": die, sit (18 poses; body about 830 px high)
Each fits one page <= 4096x4096. The JSON lists pages per group; HeroSprites loads group A for a walking hero, B when a fight/work anim starts, C when needed. `sprite_render.py` already starts a new page past 4096 px, so rendering needs only `--anims=` per group plus a suffix (`--suffix=`); the game side (page loader per group) is phase E.

## Extrapolation to the full set (estimates)
Basis: current meshy_* = 515 PNG sheets (588 MB PNG source), 1017 imported WebP files (127.7 MB incl. masks). Full set = 163 kept x 2 sexes + 13 class variants (x2 sexes assumed) = about 352 layer sheets x 112 poses.
- Disk, WebP 0.75 (shipped): about 220 MB (352-sheet count basis) to 320 MB (every current layer x 2.5). Today 128 MB. APK will pass the 200 MB Play limit; asset-pack decision stays deferred.
- Disk, PNG source (not shipped): about 1.5-2.3 GB under assets/rendered (today 0.59 GB), in git-ignored/LFS decisions to make.
- GPU/RAM per worn hero, all anims loaded: about 56-60 M px (body 21 M, arms 7-11 M, chest 9 M, legs 8 M, feet 4 M, waist 3 M, hands 2 M, neck 1 M, weapon 1 M) = about 225-240 MB as RGBA8 (the sheets import as lossy WebP, decoded to RGBA in VRAM) versus about 58 MB today. With only group A loaded about 80 MB (36% of poses). NPCs and other players on the same bodies multiply this: HeroSprites composed looks (and `user://looks/` cache) must be re-checked; VRAM compression (ASTC 6x6, 0.44 B/px) would cut it about 9x but changes the import mode.
- Render: 352 sheets x 112 poses x about 4.5 s = about 49 lane-hours; with 2 lanes about 25 h wall, plus per-run startup (about 1 min each) and re-render retries. Voxel files (sprite_vox) need no redo. 4 lanes might give about 14 h if GPU/RAM allow (not tested).

## Risks
- Memory per hero (above) is the main one; plan on loading by anim group and only worn layers.
- Item layers: sprite_render names an item `meshy_<item>` without sex, so the sample wand of each sex is in its own folder (build/sample_2x/{f,m}/meshy_wand.png); the batch must keep using the existing naming flow.
- Head stays 1.5x the body's detail (mixed sharpness) unless re-rendered at art 6.0 (large cost; not recommended).
- Fringe/marker seals at 384: run `seal_markers.py` and the audit on the batch as today; a quick look at the zoom compare shows clean edges.
