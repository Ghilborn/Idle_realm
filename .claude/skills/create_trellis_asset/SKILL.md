---
name: create_trellis_asset
description: Interviews the owner for anything not yet given, then turns a TRELLIS .glb (made from an owner reference image in the Google Colab notebook, tools/colab/) into a rigged, animated Idle Realm voxel sprite asset (monster, NPC or creature, optionally with swappable weapon layers), wired into the game. Use when the owner says /create_trellis_asset, hands over a TRELLIS or other AI-generated .glb, or wants a new creature built "like the draugr". Builds on create_art_assets (its approval ladder and quality rules still apply).
---

# TRELLIS .glb -> game asset (the draugr pipeline)

Proven on the Draugr / Draugr Harpooner (commit 48d0346, scripts in `tools/blender/beach_enemies/`).
Load **create_art_assets** too: its approval ladder (spec -> still -> sheet -> batch), A 2.0 quality,
token and render-time limits all apply. This skill adds the TRELLIS-specific steps and the lessons learnt.

The `beach_enemies` scripts are written for the mariner. For a new creature, copy the ones you need to
`tools/blender/<family>/` (e.g. `tools/blender/cave_enemies/`) and change names, regions, joints and poses;
do not edit the draugr's own scripts (they must keep re-making its sheets). Keep each new script's docstring
with its exact `blender -b --python ...` command line, as the draugr scripts do.

## 0. Interview first: nothing is built until every item below is known

Do this before any render, script copy or Colab step, every time the skill starts.

1. **Collect what is already given.** Read the owner's request, the attached images, `reference_art/<subject>/`
   (and any `.glb` there), `data/monsters.json` (an existing entry or a similar monster) and the conversation.
   Fill in the checklist from those. An item counts as given only if it was stated or is plainly shown. Don't
   treat your own guess as given.
2. **Interview for every item still open**, with `AskUserQuestion`: up to 4 questions per call, 2-4 concrete
   options each, your recommendation first and marked "(Recommended)". The draugr's answer is a good default
   option. Keep calling until the list is empty. Ask open questions (names, lore) as plain text in one message.
   Don't fill a gap silently with a default. The one exception is an item CLAUDE.md or a skill already settles
   (voxel size, light direction, art scale, frame layout); don't ask about those.
3. **Read the spec back** as a short tier-0 spec: the checklist with every answer, estimated APK MB and render
   time. Wait for the owner's yes. A later answer that changes an item (e.g. "make it ranged") means updating
   the spec and checking the items that depend on it (projectile, attack anim, layers).

The checklist (the draugr's answers in brackets, as examples):

| # | Item | Why it matters |
|---|---|---|
| 1 | **Name(s)** in game, and the layer / monster ids | [Draugr, Draugr Harpooner; `draugr`, `draugr_harpooner`] |
| 2 | **Reference images**: front view for TRELLIS, turnaround (side / back) for repainting; what to take from each (palette, shapes, materials) | [3-view turnaround + painted front] |
| 3 | **Is there a .glb yet?** If not: who runs Colab, which seeds, props painted out of the input or not | [owner ran Colab, 3 seeds] |
| 4 | **Size** next to the hero | [~1.8 u, hero height] |
| 5 | **Where it lives**: biome, beach, POI, dungeon floor, boss room; spawn weight and density | [beach cells: 3 and 2, density 0.35] |
| 6 | **Role and stats band**: which existing monster it is like (hp, damage, speed, aggro, armour); boss or normal | [like a swamp mid-tier] |
| 7 | **Melee or ranged**; ranged: range, projectile look, whether the weapon is thrown (hidden while it flies) | [anchor melee; harpoon thrown, range 5, rope reels it back] |
| 8 | **Props**: which are weapons (own layer, swappable), which belong to the body, which hang free (pendulum) | [anchor = weapon; lantern = body, hangs upright] |
| 9 | **Variants**: one look, or several weapons / tints on one body (-> layers, section 6) | [anchor and harpoon on one body] |
| 10 | **Reuse of existing art** allowed (hero weapons, props)? | [harpoon = hero spear] |
| 11 | **Animations, frame counts and the attack's motion** (slam, thrust, overhand throw, cast) | [stance 4, run 6, swing 6 slam, throw 6, die 6] |
| 12 | **Loop rules**: attack starts and ends on stance frame 0? duplicate frames OK? | [yes; duplicate kept] |
| 13 | **Look**: palette, materials (rusty or polished metal, glow), mood | [rusted anchor, green lantern glow] |
| 14 | **Loot** and gold | [gold 16-36, bandage, cloth, ore; spear 3%] |
| 15 | **Budget**: APK MB and render time the owner accepts (create_art_assets asks past ~5 MB or ~30 min) | [~2.5 MB, ~40 min] |
| 16 | **Dev access**: does it need a new `--start=` to be seen in game? | [`--start=beach`] |

Unknowns that only show up later (e.g. how fused a prop is, whether the back repaint works) go back to the
owner as new questions when they come up. Don't decide them alone.

Defaults learnt on the draugr, to offer as the recommended options:
- Attack first frame = last frame = stance frame 0, so it loops cleanly back into stance.
- Several weapons -> **layers** (option B, section 6): one body sheet + one small sheet per weapon (~35%
  smaller than separate full sheets).
- Reference images live in `reference_art/<subject>/`. A front view plus a turnaround is best.

## 1. Make the .glb in Colab (owner runs it; Claude can't)

- Notebook: `tools/colab/trellis_image_to_glb_conda.ipynb` (Colab's own Python is too new for TRELLIS; this one
  builds a Python 3.10 env, ~20-30 min once per runtime). `trellis_image_to_glb.ipynb` is the simpler fallback.
- Input: the **front view only**, cropped to the character, plain background. TRELLIS sees one image, so the
  back and sides are **invented** (they come out dark / black). Try 2-3 `SEED`s and keep the best.
- Props held in the hands get **fused** to the body. Either paint them out of the input (clean body, add props
  as voxels later) or keep them and split them by region in Blender (section 3).
- Output goes to `reference_art/<subject>/<name>_trellis_s<seed>.glb`. GLBs are **not committed** (15 MB for
  three); everything derived from them is.
- If a cell fails, ask the owner for the last ~30 lines of its output.
- Credit: TRELLIS is MIT (<https://github.com/microsoft/TRELLIS>); add the asset to `CREDITS.md` as for the
  draugr ("generated with Microsoft TRELLIS ... from our own concept, then voxelised, rigged ...").

## 2. Look and measure (cheap)

- `render_glb.py -- <glb> <out prefix>`: front / side / back / 3-4 views. Show the owner; judge the invented back.
- `glb_grid.py -- <glb> <prefix>` (ortho at 800 px per unit) + `python grid_overlay.py <png> <axis> [flip]`
  (0.05 u grid): **measure** every region (prop boxes, joints) from these, never guess from a 3/4 view.
- Model axes after import: x = viewer's right, **-y = front**, z up; TRELLIS models are 1.0 tall, centred
  (feet at z = -0.5).

## 3. Clean the model

- **Back colours:** `repaint_glb.py -- <in.glb> <out.glb>` repaints back-facing / dark texels from the reference
  turnaround's back and side views (blended by normal); props take their own front colour. Needs a turnaround;
  its view columns and feet row are set at the top of the script (`ref_grid.py` draws them).
- **Fused props:** `anchor_check.py` finds a prop by colour and shows what it shares with the body;
  `swing_glb.py` swings an arm to see what moves with it. `split_props.py -- <glb> <out.blend>` splits body /
  prop objects by **measured boxes** and deletes loose debris. `swing_split.py` checks the split (arm swings,
  the prop follows the grip, a hanging prop stays upright).

## 4. Voxelise

- `voxelise_split.py -- <.blend> [height_vox]` -> `build/mockups/<name>_grid/<name>_vox.npz` with
  `occ, rgb (linear), mat, part, origin, zmin, hv`. Surface samples take the texture colour; the inside is
  filled by flooding from outside.
- Voxel size **1/168 u** (owner standard for creatures, same as mines). A 1.8 u figure = `hv` 302 voxels.
- Parts: 1 body, 2+ props (the draugr: 2 anchor, 3 lantern). Part ids drive weights and layers later.
- Materials: map texture colours to the hero_v6 material slots (`MAT_STEEL`, `MAT_LEATHER`, `MAT_GOLD`,
  `MAT_EMISSIVE`, ...). Emissive bits (the lantern) need their strength set at render (draugr: 1.25).
- `build/` is git-ignored: the .npz stays on this PC. Note in CLAUDE.md where it is, so a re-render is possible.
- Put a `.gdignore` in every `build/mockups/<...>/` folder that holds a `.blend`: otherwise Godot's `--import`
  stops at it ("Blender path is invalid") and new sheets never get `.import` files.

## 5. Rig and animate (copy `rig_mariner.py`)

- Mesh: `hero_v6.render_engine.build_blender_mesh(canvas, target_world_height=hv * VOX, canonical_height=hv)`.
  It grounds **each canvas at its own lowest voxel**: when a prop is built as a separate mesh, move it back by
  `(k_min(prop) - k_min(body)) * vs` (`mesh.transform`), or it floats.
- `BONES`: name -> (parent, head, tail) in model units, measured on the grid renders. Weights per face in numpy
  (`compute_weights`); props ride one bone rigidly (`W[bone][part == n] = 1`).
- Poses: per bone, Euler **degrees in world axes about the bone head**. +rx swings a hanging limb **back** / pitches
  the torso forward; -rx forward. Each frame: re-ground the feet (`arm.location` z = -lowest foot) and add
  `fwd` / `bob`.
- **A weapon gets its own bone** (child of the hand at the grip). Aim it with `pose["aim"]` (or
  `aim_<weapon>` per weapon). Never aim it by turning the hand: that changes the body layer, which all weapons
  share.
- A hanging prop (lantern) gets a bone that is kept upright (pendulum), not rotated with the arm.
- Death: lay a long weapon flat on the last frames (`aim_anchor` on die frames 4-5) or it pokes through the ground.
- Interpolating poses: `_lerp` must handle plain floats (`fwd`, `lantern_sway`) as well as tuples.
- Previews: `render_mariner_anims.py` -> frames, `python anim_gif.py <tag>` -> GIFs + contact sheet. Send the GIFs
  (iso and side view) for approval. In 3/4 view a raised hand looks lower than it is: **check positions
  numerically** before "fixing" a pose that is right.
- A move must not jump: no prop travels from high to the ground in one frame (the owner caught it on the slam).
  6 frames for an attack; key it as rest, wind-up, top, mid-arc, impact, rest.

## 6. Layers for weapon variants (option B, copy `mariner_layers.py`)

- `canvases(weapon) -> (body, weapon_only, combined)` on one grid: body = body + non-weapon props, weapon = the
  weapon part, combined = both (for the weights).
- Where a weapon went through a fist, **fill the hole** in the body canvas, in a bounded box round the grip
  (a whole-grid fill runs out of memory).
- **Pad** the grid so every pose fits (draugr: +122 voxels front, +30 back for the throw). An assert fires if
  a voxel leaves the grid.
- Reuse existing art where the owner allows: the harpoon is the hero spear (`weapon_models._build_spear_grid()`,
  inverse-sampled 1:1 onto the 1/168 grid, tilted 25° tip-up), no new model.
- The game stacks body + weapon (`HeroSprites._build_voxel`). Stance / run / die are body frames shared by every
  weapon; each weapon's attack is its own body anim (`swing`, `throw`), chosen by `HeroSprites.WEAPON_ANIM[weapon]`.
- Render passes: **body** = weapon `hide_render` (no weapon shadow: the body is shared); **weapon** = body objects
  `is_holdout`, shadow catcher hidden; a thrown weapon is hidden on frames marked `weapon_hidden`.
- A level weapon facing S / SW points straight at the camera and shrinks to its tip. Tell the owner rather than
  re-rendering; in a fight the monster faces the hero.

## 7. Export (tier 3, copy `export_draugr.py`)

- Scene: `C.reset`, `C.camera(FRAME, FRAME, base_from_bottom=BASE)`, `C.lights`, `C.shadow_catcher`,
  Cycles ~20 samples + denoise, `KIT_ART_SCALE=2`. Yaws `RC.row_yaws(cam) + pi` (creature faces -y).
  Rows W, NW, N, NE, E, SE, S, SW.
- **Frame size: room for the shadow.** Light from the upper left throws the shadow down-right: for a 1.8 u
  figure it reaches **~190 px below the feet** and ~140 px right at scale 2. The draugr uses `FRAME 512,
  BASE 200`; a 384 / 84 frame clipped every shadow (owner spotted the cut edges). Measure first: render one
  direction with `--dirs=6 --frame=768 --base=300` (kept unpacked) and read the alpha extents.
- **Clean the alpha** (`clean_frames` / `clean_alpha`): the shadow catcher leaves faint denoiser speckle over the
  whole canvas, which made every frame pack at full size. Blur-mask -> keep the figure + soft shadow box ->
  zero the rest -> lift the floor. Then `RL.pack(..., cutoff=0.004)`. The draugr body went from 2 pages to 1.
- Pack: `render_layers.pack(name, order, work, out_dir, anchor=(FRAME//2, FRAME-BASE), mask=False, cutoff)`;
  delete stale `<name>_<k>.png` pages (and their `.import`) after a smaller re-pack. Pages stay <= 4096 px.
- Time on this PC's GPU: ~1.4 s a frame alone, ~6 s with Godot running beside it. Draugr: body 224 frames
  ~25 min, each weapon 176 frames ~7 min. Run in the background, logging to a file; grep `[TIER3]`, `Error`,
  `Traceback`.
- Imports: run Godot `--import`, then set every new sheet's `.import` to lossy WebP like the other character
  layers (`compress/mode=1`, `compress/lossy_quality=0.55`) and import again. Measure APK cost from the
  `.godot/imported/<sheet>*.ctex` sizes (draugr: body 2.2 MB, anchor 0.15, harpoon 0.11).

## 8. Wire it into the game

- `data/monsters.json`: the monster with `body: ["<body layer>"]`, `weapon: "<weapon layer>"`, `name_height`,
  stats, loot (item ids must exist; `"spear:iron_ore"` = item:material), and its spawn table entry
  (`biomes.<key>` weights + `density.<key>`). Ranged: `attack_range` > 1 and `projectile`.
- A new projectile: a case in `MoveFx` (`scripts/combat/move_fx.gd`: `LIFE`, a `_draw_<name>`) and in
  `Monster._attack`. The harpoon draws flight, rope, reel back.
- Attack anim name other than "slash": `HeroSprites.WEAPON_ANIM["<weapon layer>"] = "<anim>"`. Monsters always
  play the game anim "swing"; a missing work anim falls back to stance.
- A spawn zone that is not a biome: compute the key in `MonsterSpawner.spawn_key` (the draugr's "beach" =
  `gen.continent.is_beach(cell)`); natural spawns already skip the city area.
- Test (`tests/run_tests.gd`): the table holds the kinds, ranged kinds are ranged, the spawn key fires where
  it should. Narrow runs: `--only="continent,combat,spawning"`. A fresh worktree needs `--import` first or every
  class name fails to parse.

## 9. Judge in game, then finish

- Screenshot at phone size: `Godot --path . --resolution 720x1280 -- --seed=7 --start=<place>
  --monster=<kind>,<kind> --still=1 --shot=<scratchpad>/x.png@10` (`--monster` places kinds next to the hero;
  add a `--start=` for a new zone if needed, away from the city: `town.edge_distance(c) < -40`).
- Check: shadows whole (no straight cut edges), weapon visible, attack plays, name tag height, ground under it
  is the ground you expect. Send a 1:1 crop with `SendUserFile`.
- Then `tools/check.ps1`. Failures outside the asset's area: prove them pre-existing on a clean
  `git worktree add --detach <scratch> HEAD` before reporting.
- Report APK size, render time, anything skipped; update CLAUDE.md's Assets section (re-make commands, dev
  options); commit code, data, sheets + `.import`, scripts and reference images (not the .glb, not
  `__pycache__`). Check the Colab notebooks for tokens before committing (the repo is public).

## 10. Clothes and hair modelled separately, fitted to a TRELLIS body (hero body test, 2026-12-09)

Scripts: `tools/blender/hero_test/` (`voxelise_body.py`, `fix_body.py`, `split_clothes.py`, `voxelise_clothes.py`, `wrap_clothes.py`, `render_dressed.py`, `compare_ref.py`, `rig_body.py`, `sheet_anims.py`). Run Blender with absolute `A:/` paths (Git Bash relative paths land in `C:\build`). Resolution chosen by the owner: 1/250 u, height 1.65 u. Hand the owner an arms-down body glb; a T-pose body tears at shoulders and hips when voxel-rigged.

**Fit (do NOT box-scale the clothes glb: it ends up inside the body).**
1. Split the clothes glb into pieces (hair, shirt, trousers, belt, boots, cuffs) and voxelise them, part ids 1 hair, 2 shirt, 3 trousers, 4 belt, 5 boots, 6 cuffs.
2. `wrap_clothes.py`: grow each garment as a k-voxel SHELL outward from the body surface inside a z-region (shirt 2, trousers 4, boots 4, cuffs 3). Close the shells with `smooth(m,k)` (dilate k+7, erode 7): it fills the body's wrinkles and creases so trousers and boots look like cloth. Add special regions: armpit closing, rolled sleeve cuff, boot fold ring.
3. **Colour from the nearest lit voxel of the fitted garment, never the median of all its voxels**: the glb's backs and inside faces are near black and drag the median down (this made dark armpit and sleeve patches). Take only the brighter half of the garment's colours. The invented dark back is replaced by the blurred front colour with a gain (back_gain 1.7; trousers x1.27).
4. Props that need a look: bracers go on the FOREARM (z -0.02..0.07), tan-brown with darker stitched bands at both ends; cords hang from the collar; hair gets pointed tufts (cones grown from hair voxels, 110 of them, 7-13 voxels, a forward fringe and side tufts) so it matches a spiky reference instead of a curly mass.
5. Judge against the owner's original clothes renders beside yours: `compare_ref.py -- <prefix> <board>` makes the board with zoom crops; send it to a reviewer subagent (read-only, 250 words, ranked list) for 4-5 rounds. It caught bracer position, collar, boot cuff, trouser looseness and back colour.

**Rig (clothes follow the run).** `RIG_VARIANT=down blender -b --python rig_body.py -- --label=n250_fix --clothes=wrap --tag=X`, then `ANIM_TAG=X sheet_anims.py -- run 6 out.png side front`. The body and clothes go into one canvas and share one set of bone weights. Fixes that were needed, in this order:
1. The base rigger weights per QUAD (voxel face) and its 4 corners are unwelded: neighbouring faces with different weights tear into dark slits. Recompute weights per VERTEX position so shared corners match (`RIG_VERTEX=1`, default).
2. Clothes vertices take the weights of the nearest body voxel (flood the body's index outward 12 steps; `np.roll` wraps round the grid edge, so refuse a snap further than 0.06 u). Else a 4-voxel shell blends the wrong bones.
3. Belt, pouch and strap (part 4 dilated by 2) ride the pelvis rigidly.
4. A quad whose corners lean on bones that are NOT neighbours in the skeleton (hand against hip) stretches into a long dark fan: make only those quads rigid, weighted at the quad centre. Making every mixed quad rigid brings the tears back, so test adjacency (same bone, parent/child) first.
5. Do not soften the weights (larger SIG) to hide cracks: it shreds the sleeves.
6. Hair tufts reach past |x| .13: let the head bone own z > 0.37 at any x.
Debug trick: `RIG_DROP=6,4,1` drops clothes parts from the canvas to see which one causes a stretch.

**Open items at the end of the test:** the layers are not wired into the game; full-sheet render time and APK size at game scale were not measured; belt pouch and strap proportions and a few shin creases are only approximate.
