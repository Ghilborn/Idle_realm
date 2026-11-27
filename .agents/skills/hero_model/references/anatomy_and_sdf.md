# Hero V5 Canonical Anatomy, Landmarks, Palettes & Variant Guide

Reference specification matching `tools/blender/hero_v5_420.py` (`420` voxels tall at `scale = target_height / 189.6 ≈ 2.215`, world height `1.65u`).

---

## 1. Canonical Coordinate Frame & Key Proportions

- **Axes:** `+X` = character right, `+Y` = character forward, `+Z` = up (`z = 0.0` flat plantar sole).
- **Canonical height:** `z = 0.0` (sole) to `z = 189.6` (hair crown) — ~`7.3` heads tall (`head ≈ 26` canonical units, `~56` real voxels at 420 height).
- **Vertical leg column (prevents duck-foot/splay):** `hip_x = 9.0`, `knee_x = 9.4`, `ankle_x = 9.4`, feet strictly parallel (`ang = 0°`).

### Vertical Landmarks (`LANDMARKS` in canonical units)

| Landmark | Canonical `(x, y, z)` | Notes / Equipment Anchor |
|---|---|---|
| `sole_z` | `z = 0.0` | Ground plane (`d = max(d, -z + 0.05)`) |
| `ankle_l / r` | `(±9.4, -0.8, 9.5)` | Boot ankle joint / cuff |
| `knee_l / r` | `(±9.4, 0.8, 53.5)` | Knee greaves / boot top boundary |
| `hem_bot` | `z = 75.5` | Base linen shorts flat horizontal hem |
| `hip_l / r` | `(±9.0, -0.2, 95.5)` | Hip joint pivot |
| `waist_top` | `z = 103.5` | Strictly flat waistband / belt line |
| `navel` | `(0.0, 10.6, 112.0)` | Lower torso reference |
| `elbow_l / r` | `(±29.2, -2.6, 117.0)` | Slight natural athletic arm bend |
| `wrist_l / r` | `(±28.4, 3.8, 92.5)` | Gloves / bracers / bracelets anchor |
| `ring_finger_l / r` | `(±26.8, 3.2, 79.0)` | Rings jewelry anchor |
| `chest_center` | `(0.0, 0.4, 136.5)` | Breastplate / tunic core |
| `sternum_amulet` | `(0.0, 13.0, 144.0)` | Necklace / pendant drop anchor |
| `shoulder_l / r` | `(±22.6, -1.0, 146.0)` | Pauldrons / shoulder joint pivot |
| `clavicle_notch` | `(0.0, 7.8, 150.5)` | Collar / amulet chain anchor |
| `neck_base / top` | `(0, 0.3, 151.5)` → `(0, 1.2, 162.0)` | Neck / gorget / hood collar |
| `chin / mouth / nose` | `z ≈ 164.3 / 167.4 / 171.1` | Lower face planes |
| `ear_l / r` | `(±10.6, 0.2, 173.4)` | Earrings anchor |
| `eyes / brow` | `z ≈ 175.0 / 178.1` | Upper face / visor slit alignment |
| `brow_circlet` | `(0.0, 10.8, 179.8)` | Circlet / crown / helm rim |
| `crown` | `(0.0, 0.0, 189.6)` | Hair dome top / helmet peak |

---

## 2. Rig & Modular Equipment Part IDs (`PART_NAMES`)

Every occupied voxel stores a `parts` ID (`1..18`) so animation rigging and modular equipment layers can mask or replace body regions cleanly:

| ID | Part | Equipment Slot Interactions |
|---|---|---|
| `1` | `head` | `headpiece` (helms/hoods/circlets), `jewelry` (earrings) |
| `2` | `hair` | Suppressed or trimmed cleanly beneath full helmets/hoods |
| `3` | `neck` | `jewelry` (amulets/necklaces), `torso` (collars/gorgets) |
| `4` | `torso` | `torso` (tunics/jerkins/breastplates/robes) |
| `5`, `18` | `pelvis`, `underwear` | `pants` (trousers/tassets/skirts wrap over `d_core_legs`) |
| `6–7` | `upper_arm_l/r` | `torso` (sleeves/pauldrons), `jewelry` (armbands) |
| `8–9` | `forearm_l/r` | `gloves` (bracers/gauntlets), `jewelry` (bracelets) |
| `10–11` | `hand_l/r` | `gloves` (gloves/gauntlets), `jewelry` (rings), weapons |
| `12–13` | `thigh_l/r` | `pants` (trousers/cuisses/robes) |
| `14–15` | `shin_l/r` | `pants` + `boots` (shin wraps/greaves/tall boots) |
| `16–17` | `foot_l/r` | `boots` (turnshoes/boots/sabatons) |

### Wrapping Modular Equipment Without Clipping
- **Cloth / Leather / Plate shells:** Offset directly outward from the relevant base SDF (`d_torso`, `d_core_legs`, `d_arm`, `d_foot`) by `+0.8` to `+3.0` canonical units (`~2–7` voxels at 420 height), intersected with clean horizontal or anatomical `z` cut planes.
- **Holdout rendering (`render_layers.py`):** Render equipment layers with the underlying base body set to `is_holdout = True` so IdleRealm can composite layers in order without depth sorting.
- **Ore-tinted metal:** Mark tintable armor pixels with alpha `254` and metal weapon pixels with alpha `253` (matching `scripts/hero/hero_sprites.gd` and `shaders/ore_tint.gdshader`).

---

## 3. Verified Hero V5 Palettes & Materials

| Material | Blender Settings | Key sRGB Hex Values |
|---|---|---|
| `MAT_SKIN` (`HeroV5_Skin`) | Roughness `0.66`, SSS `0.05` (`Scale 0.005`) | Base `#d99a72`, Blush `#cc8665`, Upper lip `#c78869`, Lower lip `#d29373`, Mouth line `#9e634c`, Nail `#e6bd9d` |
| `MAT_EYE` (`HeroV5_Eye`) | Roughness `0.22` | Socket `#a26a4c`, Shadowed sclera `#ad9682`, Iris `#382012`, Pupil `#190e08`, Eyelid `#8a563c` |
| `MAT_HAIR` (`HeroV5_Hair`) | Roughness `0.64` | Root `#2a160a`, Base `#3e2211`, Mid `#4e2c16`, High `#5e371d`, Brow `#442614` |
| `MAT_LINEN` (`HeroV5_Linen`) | Roughness `0.90` | Light `#cec298`, Base `#c0b286`, Fold `#a89a71`, Trim `#8f815c`, Band `#726348`, Edge `#665840` |

---

## 4. Adapting to New Human Archetypes

- **Female hero / NPC:** Narrow shoulders (`shoulder_x: 22.6 → 18.5`, smaller deltoids), narrow ribcage & waist (`abdomen rxa: 11.9 → 10.2`), slightly wider sculpted hips (`pelvis rx: 14.3 → 15.2`, softer glute/thigh transition), softer brow ridge (`ry` reduced ~25%), slightly narrower jaw/chin, fuller sculpted bust replacing flat masculine pecs, gentler abs, and modest fitted linen tunic/wrap + briefs.
- **Elderly / Scholar / Mage:** Slightly narrower shoulders & softer muscle definition (increase `smin` slightly, lower ab/pec relief), add slight forward thoracic hunch (`+1.5` on upper torso/neck `y`), silver-grey hair palette (`#686a70` → `#c8cad0`), optional sculpted beard attached to jaw/chin SDF.
- **Heavy / Blacksmith / Guard:** Widen ribcage (`+10%`), waist (`+12%`), traps, forearms, and calves slightly while keeping the parallel feet and 0° grid-aligned face rules intact.
- **Skin & Hair Variety:** Shift `COL_SKIN_BASE` with proportionally shifted `COL_SKIN_BLUSH`, `COL_SKIN_LIP_U/L`, `COL_SKIN_MOUTH`, and `COL_EYE_SOCKET` (always keep lips and orbital sockets harmonious with the chosen skin tone rather than fixed pink/tan values).
- **Hairstyles:** Replace the `locks` list and `d_hair_low_cut` while keeping `d_hair_front` covering `d_forehead` above the hairline; for long hair/ponytails, add trailing capsule strands behind `-Y` with `d_ear_protect` kept intact.

---

## 5. Studio vs. In-Game Lighting Presets

- **Studio Review (`setup_studio_scene`):**
  - `AgX` + `AgX - Medium High Contrast`, `exposure = 0.0`
  - World background `(0.74, 0.74, 0.73)`, `Strength = 0.40`
  - `KeySun`: `energy = 4.0`, warm `(1.0, 0.96, 0.88)`, `angle = 14°`, dir `(0.64, -0.38, -0.66)`
  - `FillSun`: `energy = 0.30`, cool `(0.80, 0.86, 1.0)`, `angle = 38°`, dir `(-0.65, -0.35, -0.55)`
  - `RimSun`: `energy = 0.50`, `(0.98, 0.94, 0.88)`, `angle = 22°`, dir `(-0.25, 0.85, -0.45)`
  - Camera (Figure A match): Orthographic `ortho_scale = 1.94`, `el = 19.5°`, `az = 34°`
- **IdleRealm In-Game Sheets (`render_ingame_8dirs` / `render_layers.py`):**
  - Exact `common.reset()` (`Standard` view transform, `film_transparent = True`), `common.camera(256, 256, base_from_bottom=44, ss=1)` with `ART_SCALE = 2.0`, `common.lights()` (`Sun.angle = 18°`, upper-left warm key), and `render_characters.row_yaws(cam)` across rows `0..7` (`w, nw, n, ne, e, se, s, sw`).
