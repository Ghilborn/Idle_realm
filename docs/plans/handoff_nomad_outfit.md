# Female nomad outfit GLB: state 2026-12-21

- GLB exported as the owner reviewed it: `3d assets/56 outfits/installed/female/nomad/model/` (`f_nomad.glb`, `f_nomad_on_body.glb`; `source/` and `preview/` are beside it). Known: wrong texture on her right
  shoulder strap and slanted gauze (closed tubes had one UV column too many). Fixed in the kit afterwards; the GLB was NOT rebuilt (not asked for).
- The skill written then is now part of `docs/outfit_install_guide.md`. It is a guide for a strong first version from any
  picture; slots: head, neck, shirt, waist, hands, finger, legs, feet; main hand / offhand only when asked.
- Tools: `tools/blender/outfit56/`.
- Nothing is committed.

---

# Hand-off: female nomad outfit (paused by the owner 2026-12-21, after the cosmetic round)

Owner's request: a new outfit from the reference (`C:/Users/Rioht/.claude/uploads/451aa90f-1382-4ac6-ae98-9f359f904f4d/d04c6f24-image.webp`)
on `art_src/characters/female/working/Rigged_Female_longarm.glb`: realistic detail and proportions, no clipping in the run
animations, separate chest, waist, legs, feet, head; no bracelets. Do NOT use the existing gypsy outfit or its rig in any
way: from scratch. Owner, mid-work: the skirt was too loose and wide, above all at the hips (tightened; not yet confirmed).

## State
- Nothing committed, nothing exported, no game files touched. No Blender run left going.
- Code (new, untracked): `tools/blender/outfit56/`: `textures.py` (7 texture sets), `bodyfit.py` (body rays, weights,
  clip solver), `parts.py` (cloth grids, trims, coins, chains, mesh build), `outfits/nomad.py` (the outfit),
  `check.py` (poke-through audit), `shots.py` (pictures).
- Output (git-ignored): `3d assets/56 outfits/installed/female/nomad/source/`: `tex/`, `fast.blend` (the latest DRAFT-resolution build),
  `preview/` (`closeups_latest.png` = this build; `run_` and `rest_before_cosmetics.png` = the build before it).
- Objects: `f_chest_nomad`, `f_waist_nomad`, `f_legs_nomad`, `f_feet_nomad.L/.R`, `f_head_nomad`, skinned to the
  body's own 52 bones only (4 influences), on `rig_f` with `body_f`. Draft total about 243,000 triangles.
- Audit of this draft (every 2nd frame, limit 0.25 % of covered skin): Run_03 worst 0.104 %, Running worst 0.076 %, both PASS.
  Walking and the other clips are NOT audited. The audit is skin against outfit only; garment against garment was judged by eye.

## Owner review (2026-12-21)
The owner reviewed every piece alone (`preview/piece_*.png`). Only fix asked for: the front of the skirt stuck out instead of
falling naturally. Done: the front panels (FT, FR, OVR, OVL) hang plumb from the front of the thighs (`_yf`, `FRONT`, `_flat`
in `outfits/nomad.py`; solver push limited by `max_off`). `preview/skirt_front_fix.png` (top before, bottom after),
`preview/run_front_fix.png`; the draft before it is `fast_before_front_fix.blend`. Audit on EVERY frame: Run_03 worst 0.144 %,
Running worst 0.076 %, PASS. The owner said not to fix the other flaws: leave items 1-3 below alone unless asked.

## Left
1. Her right shoulder strap (`sleeve_side`, sg = -1): wrong texture (a teal patch at the front end, a plain gold line where the
   vine should be). Cause not found; changing its UV offset did not cure it.
2. Slipper toe (`foot`): still pinched to a crease at the tip; a spot of skin shows by the little toe; the sole stands proud.
3. Back of the skirt: the streaks still ripple a little at rest (solver offsets), much less than before.
4. Full-resolution build has never been run: `outfits/nomad.py` without `--fast` writes `outfit_nomad_rigged.blend`.
   Then the audit on every frame, and on Walking.
5. Export the GLB(s), check them by re-importing, final pictures. Two independent reviewer passes per piece (owner's
   standing rule) before it goes up for approval.
6. Not asked for yet: game wiring. `shaders/hero3d_lit.gdshader` has no alpha, so gauze and veil would draw opaque, and the
   game hides `body_feet` / `body_legs_lower` under shoes, which would leave a hole in these open slippers.

## Numbers worth keeping
- Skirt shape: `_rx`, `_ryf`, `_ryb` (hem to hip radii), `HBS + 0.0075` hip clearance, `fold_amp`, scarf `lay`.
- Each gore follows one leg (`skirtW`); round the knee the split goes by angle about the joint, not by height; the teal back
  gore `CB` is a gusset, each edge with its own leg. Back gores must not cross the middle, or the other thigh cuts them.
- The solver's own "inside body" counts stay high at the hip crease and behind the knee (the body folds into itself there);
  judge by the audit.

## Commands
    blender -b --factory-startup --python tools/blender/outfit56/outfits/nomad.py -- --fast        (about 80 s)
    blender -b "3d assets/56 outfits/installed/female/nomad/source/fast.blend" --python tools/blender/outfit56/check.py -- Run_03:2 Running:2
    blender -b "3d assets/56 outfits/installed/female/nomad/source/fast.blend" --python tools/blender/outfit56/shots.py -- <out.png> --cols=2 rest:0:0 Run_03:5:90
