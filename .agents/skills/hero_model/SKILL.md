---
name: hero_model
description: >-
  Build ultra-detailed, realistic 420-voxel-tall procedural human character models
  and modular equipment bases in Blender for IdleRealm (following the approved
  Hero V5 Figure A pipeline). Use when creating a new human hero, female/variant
  body, NPC archetype, facial/hair style, or equipment-ready character base.
---

# Creating Realistic 420-Voxel Human Models (`hero_model`)

This skill defines IdleRealm's standard pipeline for building realistic, anatomically
sculpted procedural voxel human characters in Blender (`A:\Tools\blender\blender.exe`),
derived from the approved reference implementation in
[hero_v5_420.py](../../../tools/blender/hero_v5_420.py) and style benchmark
[hero_progression_reference.jpg](../../../reference_art/characters/hero_progression_reference.jpg)
(Figure A).

Pair this skill with `create_art_assets` for approval tiers, APK budgets, and `assets/rendered/` gating.

---

## 1. Resolution & Runtime Budget Standard

- **Standard build height:** **`420` voxels tall** (`scale = target_height / 189.6 ≈ 2.215`, `~160k` exposed surface voxels, `~1.13M` solid voxels, `~168k` culled quads, `vox_size ≈ 0.0039u` at `1.65u` world height).
- **Strict 1:1:1 cubic voxels:** Every voxel must be an exact cube; never stretch Z relative to X/Y.
- **Zero runtime/APK penalty:** IdleRealm pre-renders characters offline to 2D `ART_SCALE = 2.0` sprite sheets (`~132 px` tall in a `256×256` frame). Raising 3D voxel density costs **0 MB extra APK** and **0% Android runtime performance** — only offline Blender build/render time (~26s build + ~85s for 13 studio/game views on CUDA).
- **Memory discipline at 420 tall (~7.1M grid cells):**
  - Keep all SDF arrays strictly `np.float32`.
  - `del` intermediate primitive arrays after each body region and call `gc.collect()` before AO/meshing.
  - Build Blender geometry with culled internal faces and NumPy `foreach_set` (never `bpy.ops.mesh.primitive_cube_add` per voxel).

---

## 2. Non-Negotiable Sculpting & Rendering Rules

Every rule below prevents a major defect discovered and fixed during the V1–V5 iterations:

1. **Keep the head and feet strictly `0°` grid-aligned.**
   - *Never* rotate the head off-axis (even `-7°` causes diagonal cheek pitting and asymmetric eye sampling). Use the camera for 3/4 views.
   - *Never* twist feet off-axis (negative domain-warp angles invert into pigeon-toe convergence, and any diagonal foot twist aliases all 5 toes into mush). Keep leg columns vertical (`hip_x ≈ knee_x ≈ ankle_x`) and feet strictly parallel (`ang = 0°`).
2. **Sculpt real 3D anatomy — never paint fake muscle stripes.**
   - Muscle definition must come from sculpted SDF volumes + Cycles chiaroscuro + soft cavity AO, never dark lines painted onto skin.
3. **Prevent "voxel rash" (staircase speckle) with all three defenses together:**
   - **3D morphological surface cleanup** (`clean_voxel_surface`, 2 passes): remove isolated 1-voxel spurs (`6-connected face neighbors <= 2`) and fill 1-voxel pinholes (`>= 5`), while masking delicate fine features (`hands/fingers`, `toes/sole`, `eyes/nose/mouth`, `ears`) as protected.
   - **Scale-invariant speckle-free AO:** trigger tight `3×3×3` crevice AO *only* in true deep folds (`n3 >= 19`, weight `0.06` — never `n3 >= 11`, which darkens every shallow slope terrace) plus an `O(N)` separable wide pocket AO (`r_wide = max(3, round(4 * scale / 0.8377))`, weight `0.14`, warm-shifted RGB attenuation `[0.85, 1.02, 1.12]`).
   - **Soft studio key lighting + low skin jitter:** use `13–14°` sun cone (never razor-sharp `< 8°`), `KeySun = 4.0`, `FillSun = 0.30`, studio world `Strength = 0.40`, `AgX - Medium High Contrast`, and skin micro-jitter `<= 1%`.
4. **Build lean, organic proportions (no bloat, no box-plates, no balloon calves):**
   - Keep `smin` blend radii lean (`1.6–3.2`, never `4.0–5.8` marshmallow bloat).
   - Ensure waist width is ~30% narrower than the ribcage (obliques strictly inside ribcage width) and flat sculpted abs sit recessed ~2.5–3 canonical units behind the chest plane.
   - Sculpt pectorals from curved `sd_ellipsoid` forms with lower undercut & sternal valley (never flat `sd_box` plates).
   - Keep calves proportionate with a smooth soleus-to-Achilles taper (`shin` voxel volume must stay smaller than `thigh` volume).
5. **Sculpt calm, stoic high-detail faces (~56 voxels tall at 420 height):**
   - **Eyes:** curved orbital socket (`sd_ellipsoid`) + 3D upper eyelid overlapping the top ~25% of the iris + muted brow-shadowed sclera (`#ad9682`, never stark white) to prevent a wide-eyed startled stare.
   - **Eyebrows:** tapered half-height (`0.56` inner → `0.30` outer tail) sitting cleanly on the brow arch.
   - **Nose & Mouth:** proud continuous nose bridge (`ra ≈ 1.38`), trim nostril wings, wider stoic mouth (`ax <= 3.05`) with flat natural lip cushions (`0.56 / 0.62`), skin-adjacent lip tints, and a high gentle philtrum so it never cuts a `+` cross-notch into the upper lip.
6. **Hair dome & hairline coverage:**
   - Hug the skull tightly for sleek medieval silhouettes (avoid puffy `3.5+` top lock radii), and include an explicit frontal crown blanket (`d_hair_front`) extending past `d_forehead` above `z = 181` so skin never pokes bald spots through the bangs.
7. **Garments & underwear isolation:**
   - Build base shorts/pants strictly from `d_core_legs` (never `d_body`, or cloth will accidentally wrap the hanging hands/wrists).
   - Keep waistbands and hems strictly horizontal (flat `z` cutoffs prevent checkerboard stair-stepping), and use signed `x` (never `|x|`) for subtle vertical cloth folds to avoid symmetrical crotch Rorschach patterns.

---

## 3. Step-by-Step Authoring Workflow

1. **Start from the template & reference specs:**
   - Read [references/anatomy_and_sdf.md](./references/anatomy_and_sdf.md) for the exact canonical coordinate space (`0..189.6`), `LANDMARKS`, `PART_NAMES` (`1..18`), color palettes, and variant adaptation recipes (female build, body types, hairstyles, skin tones, modular equipment slots).
   - Clone or import primitives from `tools/blender/hero_v5_420.py` into your new character script (or add a variant flag/function to it).
2. **Generate & render the mandatory 6-view inspection pack** to `build/mockups/<model_name>/` (never `assets/rendered/` before approval):
   ```powershell
   & A:\Tools\blender\blender.exe -b --python A:\IdleRealm\tools\blender\hero_v5_420.py -- A:/IdleRealm/build/mockups/<model_name> --height=420 --samples=40 2>&1 | Select-String -Pattern "Error|Traceback|HeroV5|Parts|Blender mesh|saved|All Hero|Exception"
   ```
   Required outputs:
   - `iso_fig_a.png` (studio front-3/4 at `el=19.5°, az=34°`, warm stone plinth)
   - `front.png`, `side.png`, `iso_back.png` (orthographic silhouette & spinal S-curve checks)
   - `closeup_face.png` (macro perspective bust check for eyes, nose, mouth, hairline, pecs)
   - `ingame_8dir_strip.png` (exact IdleRealm `ART_SCALE = 2.0` camera, all 8 directions `W, NW, N, NE, E, SE, S, SW`)
   - `<model>_vs_ref.png` (direct side-by-side against the target reference image)
   - `<model>_meta.json` (voxel counts, part breakdown, world-space equipment landmarks)
3. **Self-inspect every render visually** using `read_file`:
   - Check `closeup_face.png` for forehead bald patches, eye glare, mouth cross-notches, cheek pitting, and pec shape.
   - Check `side.png` for natural spinal S-curve, chest/glute depth, calf proportion, and nape hair taper.
   - Check `front.png` & `iso_back.png` for V-taper, arm-waist daylight gap, parallel 5-toe feet, and clean shorts drape.
   - Check `ingame_8dir_strip.png` for crisp readability at IdleRealm's actual ~132 px game height.
4. **Run an independent Critic Agent review (mandatory for new models):**
   - Launch a read-only `research` subagent pointing at the rendered boards, close-up, and generator script to audit against the reference image.
   - Implement any flagged geometric, facial, hair, or lighting fixes and re-render before showing the owner.
5. **Present Tier-1 showcase for owner approval:**
   - Copy final boards into the conversation artifact directory and present them in a structured markdown showcase before proceeding to Tier-2 animation rigging (`render_layers.py`) or modular equipment layering.
