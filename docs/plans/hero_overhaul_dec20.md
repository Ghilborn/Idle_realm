# Hero overhaul: hand-over for the next agent (2026-12-20)

Owner: near the weekly usage limit; a NEW agent takes over the rendering. Read this file first, then `CLAUDE.md`, then the
files named under "Where things are". Written by the lead coordinator (`/idle_coordinator` skill: Sonnet agents do the
work, Opus only when justified, long jobs in the background, ETAs in GMT-7 = the PC clock).

## 1. The goal

Replace the old hero art (146-voxel hero, `hero_{m,f}_*` layers) with the **Meshy rigged bodies**, with outfit pieces,
weapons, tools, torch, focus and fishing, as 8-direction sprite layers rendered at **2x**, for the male AND female hero
(and townsfolk, who use the same Meshy bodies and pieces). Original plan: `docs/plans/finish_heroes_plan.md`,
`docs/plans/handover_finish_heroes.md` (older), `docs/plans/anim_frame_counts.md` (owner's frame table, approvals).

## 2. State right now (2026-12-20 evening)

- **Animations: all owner-approved** as GIFs (they are baked clips; do not redo): walk, run, stance, slash, swing
  (mining/wood chop), chop_2h, heavy_2h (bardiche, quarterstaff, pole class), bow_fire (lowered pose, bow on the hero's left),
  shield block (female block fitted), cast, focus cast, hammering (smith hammer at the anvil; tongs, no hot billet), fishing
  (male and female: fish, fish_wait, fish_nibble, fish_fight, fish_hoist, fish_carry), die. Torch, spell focus and spell
  book are one-arm poses (section 5). GIFs: `build/anim_new/{check,gifs3,gifs4,off,...}` (git-ignored, local).
- **Game wiring done** (committed with this document): `data/hero_anim.json`, `HeroSprites`, `HeroLook` (arm layers, draw
  order, offhand suffixes), `SpellAura` (aura follows the focus hand; fixed 2026-12-20), `TorchFlameFx` (flame option C),
  `scripts/hero/torch_flame.gd`, tests `test_spell_aura`, `test_torch_flame`, `test_cut_frames`.
- **One complete female outfit rendered as the trial** (plate: chest, gloves, legs, boots, waist, helm; plus body, bare hair,
  sword, pickaxe, torch, focus). 96 jobs, 0 failed, 4h32m on 3 lanes (estimate was 2.9h), 187 PNG sheets 332 MB, none over
  4096 px. Sheets are in `build/batch_2x/layers/female` (git-ignored). `python build/anim_new/ingame1/install.py on|off`
  installs them into `assets/rendered/layers` for a playtest and puts the shipped sheets back (`off`; always run `off`
  afterwards; optional source-folder argument). In-game screenshots: `build/anim_new/ingame1`, `ingame2`, `ingame3`.
- **Not done:** the full batch (never started; `build/batch_2x/{run.sh,jobs.txt,jobs_summary.txt}`: about 238 machine hours,
  79 h on 3 lanes BEFORE the armour slowdown, so expect roughly 1.5x for armour pieces); the male outfit; all other female
  outfits; townsfolk outfits; asset package; sleeves/gloves checked only on plate and the test chest/gloves.

## 3. Frame counts (owner's choice, applied in `data/hero_anim.json` "frames"; frames per direction)

| clip | level | frames | clip | level | frames |
|---|---|---|---|---|---|
| fish carry | original | 20 | cast | 50% | 40 |
| bow_fire (`shoot`) | 70% | 32 | spell focus (`focus`, own clip) | 50% | 40 |
| fish cast | 70% | 11 | hammering (`hammer`) | 50% | 14 |
| fish hoist | 70% | 8 | fish nibble | 50% | 7 |
| slash | 60% | 22 | fish wait | 30% | 11 |
| swing | 60% | 18 | fish fight | 30% | 6 |
| chop_2h | 60% | 18 | stance / torch stance | 20% | 10 / 10 |
| heavy_2h | 60% | 23 | walk / run | 50% | 13 / 10 |
| die | 50% | 36 | torch walk / run | 50% | 13 / 10 |
| shield block | 50% | 29 | sit, drink | removed | (seated work uses the stance pose) |

Same playback length as the source animation; minimum 6 frames. **The owner said: do NOT cut frames further** ("don't do
cuts"). A tool exists (`tools/cut_frames.py`, `data/frame_keys.json`, test `test_cut_frames`; measured on the female plate
outfit: 70% saves 22.4 MB, 50% 36.5 MB, 30% 49.3 MB of 79.3 MB imported; cut quality NOT visually verified, two hero look
tests failed while it was tried and were not traced). Keep it only for a later decision. Chop and heavy (old) are no
longer rendered; chop_2h and heavy_2h replace them. All weapons use ONE animation each (owner): mining/chopping = `swing`
(pickaxe without a torch uses chop_2h), pole class (bardiche, quarterstaff) = heavy_2h, battleaxe = slash, smith hammer =
hammering only (never a weapon), bow = bow_fire, spell focus/wand = focus, stab weapons use slash.

## 4. Body parts and layers (how each is handled)

Layer order, back to front: body, legs, feet, waist, chest (torso), head/helm, hair, **arm_r, arm_l**, hands (gloves),
weapon. The game draws the NEAR arm last per direction (`HeroLook.arm_order`).
- **Bodies:** female uses the long-arm body (`CP_BODY=longarm`, arms x1.24, mid-thigh reach; source
  `art_src/characters/female/working_longarm/`); the male keeps his ORIGINAL arms (x1.15 was reverted). Bodies are bald;
  hair is its own layer (`loose_ponytail` etc.), hair under hats separate. Body voxels are cached per pose
  (`build/body_cache`, on by default, `--body_cache=0` off; editing `voxkit.py` invalidates it).
- **Arms:** `meshy_<s>_arm_l` / `_arm_r`. A worn chest is split by skin weights into torso + `<piece>_arm_l` +
  `<piece>_arm_r`; the arm layer holds sleeve, lining and the skin that shows, and REPLACES the bare arm (this fixed skin
  showing at the back of the left shoulder; check `build/anim_new/skin/skin_check.py`: male 0 px, female 43-63 px at the
  collar edge). Every covering piece (all outfits, both sexes) must be checked with it, all 8 directions, all poses.
- **Hands / gloves / ring:** split the same way (`hands_arm_l/r`). `sprite_render.py` holds the glove out by the arm skin
  (the owner's theory was right: gloves were printing over the arm and showed dark cuff holes). A thin dark edge can remain
  where a hand passes behind a thick coat. Chainmail gloves/boots reuse the plate pieces.
- **Head/helm:** `head` layer; the plate-helm face is the hero's own face (not a fault).
- **Legs, feet, waist:** one layer each; fishing and weapon-class variants exist per piece (`_fish`, `_bow`, `_pole`,
  `_shield`, `_book` sheets) because grips change hand/arm placement.
- **Weapons:** one layer per weapon per class; items sized in `art_src/characters/items/working/items_sized.blend`.
  Plate/chainmail match their ore colour; leathers are tinted by the leather; colour zones are alpha markers
  (254 main dye, 253 second dye, 252 leather, 248 skin, 247 hair, 249 flame); run `seal_markers.py` after new/re-marked
  sheets. Hue rules: `docs/plans/hue_palettes.md`. No possessive names. Ring/Amulet stay. Male Blacksmith Apron exists
  and is added (male `blacksmith_waist` apron is real but not yet rendered).
- **Strict rule (owner): arms or weapons must never clip through the body.** Gate: `strict_audit.py` (<= 1.3 cm noise),
  `clip_check.py`. Known open: male idle RIGHT upper arm reads 1.4 cm (limit 1.3), left as is.

## 5. Torch, spell focus, spell book, aura, flame

- **Torch** = ONLY the offhand (LEFT) slot, so a pickaxe/weapon/focus stays in the main hand. It is the owner's .glb
  (`reference_art/...` torch), held flame end UP, held OUT from the body like the pole-arm stance but in the offhand;
  final size 0.706 m (+35% longer, +15% more, +10% wider over the first version; owner approved).
  Sheets: `meshy_<s>_torch` plus the offhand arm sheets `meshy_<s>_arm_l_torch_{move,fight,cast,work}` and per-piece
  `<piece>_arm_l_torch_*` so sleeves/gloves follow the posed arm.
- **Spell book** = LEFT, palm up (`_palm_{move,fight}`). **Spell focus** = RIGHT hand in EVERY animation, never left
  (owner 2026-12-20); palm-up `_focus_{move,fight}`; cast is the plain right-hand `focus` clip; torch and focus can be
  held together.
- **Spell focus aura** (`scripts/hero/spell_aura.gd`, `data/spell_aura.json`): shimmer at 40% of the boosted size
  (owner approved); follows the hand through all clips (fixed: it picks the sheet with the best-ranked clip).
- **Torch flame** = option C, chosen by the owner: a game-side flat flame, NOT part of the hero sheets: 6-frame strip
  `assets/rendered/fx/torch_flame.png` (20x37 px frames, `tools/export_torch_flame.py`), a few sparks and one glow sprite
  (`scripts/hero/torch_flame.gd`, `data/torch_flame.json`, rag-head positions per anim/direction/frame in
  `data/torch_flame_anchors.json`, built by `tools/torch_flame_anchors.py`). Cost about 0.05 ms, 3 draw calls, switch
  `TorchFlameFx.enabled`. The old rendered `torch_flame` layer is NOT loaded and can be dropped (saves about 1.1 MB).
  Open: the old shipped male torch lands the flame mid-stick (skipped, old art); re-run the anchor tool and check when
  the new male art is installed. A real voxel render of the flame still read flat (owner agreed to the game-side flame).

## 6. Voxelization and render standard (owner)

- Voxels at **1/168 u** (u = 1 world unit; the hero stands 1.65 u), one palette per material, texture + zone tint, no
  visible tiling; "A 2.0" detail (memory notes: art-standard A 2.0, uniform material colour, no moss on roofs).
- Pipeline per pose: pose/grip -> **voxelise that pose** (`tools/blender/char_pipeline/sprite_vox.py` female,
  `sprite_vox_x.py` male; `voxkit.py`) -> render the VOXELS (`sprite_render.py`, Cycles 16 samples, 8 directions, light from
  the upper left, emissive flame zone) -> pack -> **lossy WebP 0.75** import. There is no separate "full render" to skip.
  2x scale: json `"scale": 2` (frame box 384 px at the 2x decision; sheets <= 4096 px on each side, test "tile sheets").
  KIT_ART_SCALE=1. Never edit third-party files in place; no texture over 4096 px.
- **Previews must be simple** (memory preview-renders-simple): Workbench, small, 2 views, NO floor/props; audit without
  rendering when possible. Visually inspect every GIF/frame (enlarge the back views N/NE/NW) and fix obvious faults BEFORE
  showing the owner. Owner reviews animations as GIFs before any batch render.
- Second-agent review of every outfit piece/weapon before owner approval (memory second-agent-asset-review).
- Machine: 16 GB RAM, one lane peaks about 4 GB (1.5-1.8 GB typical), three lanes is the owner's choice. A fourth lane
  only with Chrome/Antigravity/Edge closed (about 60 h vs 79 h, unmeasured). Nothing else heavy beside a batch.

## 7. How to run long work (owner preference: sleep, check in every 15 minutes, zero tokens)

- Start every render/batch with `run_in_background` (so the app's completion notice wakes you), then STOP: no polling, no
  tail loops, no status messages. Write a handoff note first.
- Subagents and render agents: after starting the work, start a plain background `sleep 900` (zero-token timer) and end
  the turn; when it wakes (job done or 15 minutes passed) read the log ONCE (last lines); if unfinished, start another
  `sleep 900`. Batch runs planned over about an hour: `sleep 1800` instead. Report once, at the end (or if blocked).
- Coordinator: give a GMT-7 ETA with every long job and one one-shot `CronCreate` timer at ETA + 15 min (delete it when
  the work finishes, replace it when the ETA moves); when it fires and the job is late, check files/processes with narrow
  listings (never a wide `find` over `build/` or `art_src/`) and tell the owner why in 2-4 lines.
- Read usage (`get_usage`) before every dispatch. **Owner rule 2026-12-20: pause all work at 98% weekly**; stop dispatching at
  ~96%, write a handoff before 98%. Weekly was 90% at the time of writing (resets 2026-12-25 22:00Z). 5-hour limit: only
  launch if the job leaves 5% to spare.
- Batch run is resumable and skips finished jobs: `build/batch_2x/run.sh` from `jobs.txt` (guard: "missing 0"). Chain jobs
  into one background script.

## 8. What the new agent should do next (in order)

1. Check usage; read this file, `docs/plans/anim_frame_counts.md`, `docs/plans/female_plate_size_net.md`,
   `docs/plans/handoff_clipfix.md`, `build/batch_2x/NOTES_longarm_female.txt`.
2. Decide with the owner what to render next (one outfit at a time is safest: the plate trial took 4.5 h). Suggested:
   the male plate outfit as the second trial (male uses `sprite_vox_x.py`, original arms; re-run `tools/torch_flame_anchors.py`
   after), then the remaining outfits from `docs/plans/piece_manifest.md` (kept pieces only; owner's keep/label review
   file `Outfit pieces keep and label review.md`).
3. Sleeves/gloves/other covering pieces on the offhand poses: verify each new piece with `skin_check.py` and `holes.py`.
4. Fix the known issues below, then run the affected check (`tools/check.ps1`), `-Full` before any push.
5. NPCs/townsfolk get the same Meshy bodies and pieces (`docs/plans/settlement_8dir.md`); asset package / acquisition are
   decided later (owner).

## 9. Known issues and numbers to watch

- **Size:** the new female plate loadout is 79-81 MB imported vs 12.3 MB old (net about +55 to +68 MB; half of the new sheets
  are body duplicates; split arm layers 16.7 MB). Per-frame size is NOT bigger; the Meshy clips are simply longer than the
  old art's. Levers (owner has NOT approved cuts): drop duplicate body/torch copies, repack pages (sheets are about 67% full;
  hands sheets 20-44%; a better packer could reach 85-90%, gain mostly in phone memory since WebP squeezes empty space),
  frame cuts (tool exists), fewer variant sheets.
- **Render time:** plate pieces took about 42 s per pose, not about 15; armour ~1.5x the estimate.
- **Hero look build** took 12-18 s with the new art (1 s before): not traced; may be only the cold cache. Vulkan "out of host
  memory" messages and a crash on exit appeared in the trial game run (not traced).
- **Tests:** 12 checks failed in 5 tests with the new art installed (tests expect `meshy_f_arms` and the old
  `common_chest_*` stacking; head-sprite and old-scale-sheet checks): update them when the new art ships. The tint checks
  (iron vs straw, head dye zone) failed during the cut-frames trial, untraced. Before this work, settlement interiors (baker
  without an oven, 6.79 ms per building) and the startup budget already failed.
- Male fishing now uses the new solve (`build/anim_review6/male`, adopted). Female carry frame was re-keyed.
- `art_src/`, `build/`, `reference_art/characters/Meshy`, `3d assets/`, `reference_art/models`, quaternius/mixamo libs are
  **local only** (git-ignored: big or licence-restricted; Mixamo raw clips must never be committed). They live on this PC.
- Spell focus prop disappears on clips its old pilot sheet lacks (walk/cast): the new job list fixes it when rendered.
- Anything that adds hero or world state: `scripts/core/save_game.gd`; the owner removed old saves (no migration needed).

## 10. Rules from the owner worth repeating

Original content only; third-party assets need a public-release licence and a `CREDITS.md` line; 64x32 iso tiles; touch-only
UI; GDScript typed; data in JSON under `data/`; quote ETAs in GMT-7; ask before big decisions (a decision list goes at the
end of a handover rather than blocking); "No commits" applied during the work, and the owner then asked for everything to be
merged, checked and pushed to origin/main on 2026-12-20 (done by the agent that wrote this commit: see git log).
