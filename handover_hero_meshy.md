# Handover: Meshy hero, outfits, hair, weapons → game sprites

Written 2026-12-14 19:40 GMT-7 for the next Claude agent. Read this whole file first, then the docs it names.
Everything here was measured or agreed with the owner. The owner rules in section 2 are fixed. The "why" notes
record real faults the owner caught.

**Where things stand, in one line:** all 23 outfits, 7 hair styles and 19 weapons/tools are fitted, voxelised and
APPROVED. The standard stand is approved. The size plan A+B+D is adopted, and a one-outfit sprite pilot runs in the
game. **Not started:** the sprite batch (every outfit, every animation), the male sprites, and wiring the new layers
into the gear in game.

---

## 0. Read first

| What | Where |
|---|---|
| This handover | `handover_hero_meshy.md` (repo root) |
| Fitting log: every rule and owner decision, in order | `docs/plans/character_pipeline.md` |
| Fitting research and per-outfit review tables | `docs/plans/outfit_fitting_research.md` (sections 3, 8) |
| Sprite plan, pilot numbers, APK plan | `docs/plans/sprite_production.md` |
| Older female-body notes | `docs/plans/female_hero_glb.md` |
| Pose library rules (grip poses, new clips) | skill `create_body_animation`, `tools/blender/meshy_anim/rigkit.py` |
| Owner memory notes | `memory/meshy-character-pipeline-decisions.md`, `second-agent-asset-review.md`, `outfit-refs-for-look-not-measure.md`, `sprite-size-plan-abd.md` |
| Every script's usage | the docstring at the top of each file in `tools/blender/char_pipeline/` and `tools/blender/meshy_anim/` |

### ⚠ Nothing of this work is committed

- `tools/blender/char_pipeline/` (every pipeline script and rules JSON) is **untracked**.
- The four plan docs in `docs/plans/` above are **untracked**.
- `tools/blender/meshy_anim/rigkit.py` and `selftest.py` are modified, not committed.
- The pilot layers `assets/rendered/layers/meshy_*` are untracked.
- The small game changes are not committed: `scripts/hero/hero.gd` (dev_layers), `scripts/main.gd` (`--layers=` / `--weapon_layer=`) and `scripts/hero/hero_sprites.gd` (`WEAPON_ANIM meshy_sword`).
- `art_src/` (all source, working and approved art, about 45k files) is **git-ignored on purpose**: the repo is
  public and the GLBs are over 100 MB. It is backed up nowhere but this disk.

**First action of the next session:**
1. Run `powershell -ExecutionPolicy Bypass -File tools\check.ps1`.
2. Ask the owner whether to commit the scripts, docs, game changes and the pilot layers. CLAUDE.md: commit only after check.ps1 passes. Pushing needs the owner's word.
3. Suggest an off-disk backup of `art_src/` to the owner.

---

## 1. Status

### Approved by the owner (2026-12-11 … 12-14)

| Item | State | Files |
|---|---|---|
| Bodies | Meshy female 1.9 m and male, used as they are (not re-posed, not re-skinned) | `art_src/characters/<sex>/working/body_ref.blend` |
| Outfits | **23**, each piece approved one by one (rounds r16–r20). Female: alchemist, beggar, blacksmith, chainmail, common, desert, fancy, fancy2, gypsy, leather, mage, plate, tailor. Male: alchemist, beggar, common, desert, fancy, fancy2, gypsy, leather, mage, plate | `working/outfit_<o>_{split,fit,rigged}.blend` |
| Hair | **7** styles. Female: loose_ponytail. Male: shaggy, braids, spiky, short, swept, long. Each also fitted under every head piece | `working/hair_<style>_rigged.blend` |
| Voxel test of all 23 outfits | rest pose at 1/168 u, dyed yellow: APPROVED | `build/outfit_review/vox_pilot/` |
| Weapons and tools | **19**, voxelised and seen in hand: APPROVED | `art_src/characters/items/working/` |
| Grip poses | per class (1h, pole, bow, shield, book); dodge-roll grips | `meshy_anim/grip_poses.py`, `female/working/grip_*.blend` |
| Standard stand | Stand_and_Drink frames 0–48, relaxed arms, sword low in the right hand | `female/working/grip_idle_1h.blend` |
| Height | the render zoom 1.055 makes the new hero as tall as today's (146 = 146 sheet px) | `sprite_render.py --zoom` |
| Size plan | **A+B+D** (arms as their own layer, WebP 0.75, 192 px frames) | section 8 |

### Pilot in the game (female common + loose ponytail + sword)

- **Poses:** stance 8 (the stand), run 16, slash 12.
- **Layers:** in `assets/rendered/layers/meshy_*`: `meshy_f_body`, `meshy_f_arms`, `meshy_f_common_{feet,legs,chest,waist,hands,head}`, `meshy_f_hair_loose_ponytail_on_common` and `meshy_sword`, with their masks and `.import` files (WebP 0.75).
- **To see it:** `bash tools/blender/char_pipeline/pilot_shots.sh` writes frames to `build/pilot_shots/new` and `build/pilot_shots/old`.
- **By hand:**
  ```
  C:\Godot\Godot_v4.7.2-stable_win64.exe --path A:\IdleRealm -- --seed=7 --female=1 --demo=heights --at=foot --layers=meshy_f_body,meshy_f_common_feet,meshy_f_common_legs,meshy_f_common_chest,meshy_f_common_waist,meshy_f_hair_loose_ponytail_on_common,meshy_f_arms,meshy_f_common_hands,meshy_f_common_head --weapon_layer=meshy_sword
  ```
- **Result:** 0 script errors.

### Not tested yet

- Sharing the lower body across a second weapon class (only the 1h class has been rendered).
- Relaxed stands for pole, bow, shield, book and unarmed.
- The walk clip as sprites.
- The slash seen in the game.
- The male sprite pipeline (male bodies have no finger bones and use the fist shape key; see 5.3).
- `check.ps1`.
- `sprite_render.py --layers=`: it is **documented in the docstring but not implemented**, and section 8.3 needs it.

---

## 2. Owner rules (fixed, every asset)

1. **Never overwrite source files.** Keep separate folders: `art_src/characters/<sex>/{source,working,approved,final}`.
   - `source/` holds read-only copies.
   - `reference_art/characters/Meshy/` is never written.
   - Before changing a rules file or script, back it up in the scratchpad (`<name>_before_<change>`).
2. **Never change the body or the skeleton to fit equipment.** No re-posed bind pose, no re-skin, no straightened spine.
3. **No outfit piece may change the shape of the body.** Trousers must not squeeze or "skinny" the legs; boots go over the leg.
4. **Strict gate:**
   - Nothing is voxelised until the fit is done, the animation tests are done, screenshots are sent and the owner says yes in words.
   - No sprite production before the owner approves.
   - Show **test images of a fix before any long render**.
5. **Two independent second-agent reviews** of every outfit piece and weapon, each looking front, side and back, before the owner sees it.
   - Reviewers judge every piece **alone on the body**, as well as the whole outfit.
   - They report; they never change shared files.
6. **The owner's reference images show how a piece sits, never its size.** Size always comes from the body.
7. **Form-fitting female outfits.** Only garments that would really hang loose (robes, shirts) stay loose.
8. **Weapons:**
   - Never through the body, male or female, in any frame.
   - Real lengths.
   - In hand only. In town, nothing in hand except a crafting station's tool (a game rule, still to wire).
9. **No irreversible decision without the owner.** When unsure, show pictures and ask.
10. Quote ETAs in GMT-7. The owner often follows by Remote Control: end every turn with a plain closing message that holds the question and its choices.
11. **Memory:** at most 3 Blender processes at once (16 GB). Six crashed with out-of-memory errors.
12. Stop only processes you started, by their id. Other Blender runs on this PC belong to other sessions.

---

## 3. Folders, names, conventions

```
reference_art/characters/Meshy/Outputs/{Female Hero,Male Hero}/   owner's Meshy files (READ ONLY)
    Rigged Female with Animations.glb, Rigged Male with Animations.glb, Outfits/, Hair/
reference_art/characters/Meshy/Outputs/Weapons and Tools/       the weapons sheet
reference_art/characters/outfit_refs/<sex>_<outfit>.webp          how each outfit is worn (look, not size)
art_src/characters/<sex>/source/       body_<f|m>.glb, outfits/outfit_<f|m>_<outfit>.glb, hair/hair_<f|m>_<style>.glb
art_src/characters/<sex>/working/      body_ref.blend, outfit_<o>_{split,fit,rigged}.blend, hair_<s>_{dec,rigged}.blend,
                                       grip_*.blend, preview/, sprites/<set>/ (voxel poses), voxel_pilot/
art_src/characters/items/{source,working}/   weapons_tools.glb, items_{split,sized}.blend, held_<sex>.blend, vox/
art_src/characters/review/            review sheets, REVIEW_NOTES.md, closeups/
build/outfit_review/                  everything sent to the owner (pieces/, items_in_hand/, vox_pilot/, package/ ...)
tools/blender/char_pipeline/          pipeline scripts + rules JSONs
tools/blender/meshy_anim/             rigkit (pose maths + audit), grip_poses, selftest, make_gif
```

**Axes and joints**
- Axes: the model faces **-Y**. Its right hand is **-X**. Z is up, the floor is z = 0.
- Bones are `mixamorig:*`. The female has finger bones; the male has none (hand + Middle4 only).
- The Head joint is at the jaw. Face heights are fractions of the joint-to-crown distance: eyes 0.46–0.58, brows 0.62.

**Piece names:** `<f|m>_<slot>_<outfit>[.L/.R]`.
- Slots: `head`, `chest` (shirt and armour in one), `waist` (belt), `legs`, `feet.L/.R`, `hands.L/.R`.
- `.L` is the character's own left, on the +X side.

**Voxels:** 1/168 u, the hero 1.65 u tall (female 145.89 voxels per metre). One voxel size for the body and all gear.

**Colour:** the Meshy texture colours. Each voxel also carries a zone marker in alpha:
- 254 main dye
- 253 second dye
- 252 leather
- 248 skin
- 247 hair

**Running Blender:**
```
A:/Tools/blender/blender.exe -b --factory-startup --python <script> -- <args>
```
- Blender's own Python (`A:/Tools/blender/5.3/python/bin/python.exe`) has numpy.
- The system `python` has PIL but no numpy. Sheet and compose scripts run on the system python.

**Run times:** split about 1 min. auto_place 2–4 min. fit 2–6 min. skin about 1 min. anim_test REST about 1 min; 4 clips 5–10 min.

---

## 4. Recipe: a new OUTFIT .glb to the owner's standard

The worked examples are the 23 outfits. In every rules file, copy the entry of the most similar existing outfit:
- robe or skirt: mage or alchemist
- plate: plate
- loose shirt with boots: common
- hood: beggar or mage

### 4.1 Source copy (never edit the original)

```bash
cp "reference_art/characters/Meshy/Outputs/Female Hero/Outfits/<file>.glb" art_src/characters/female/source/outfits/outfit_f_<outfit>.glb
```

Meshy outfit sheets have these traits:
- **One mesh** with all garments laid flat side by side: about 0.9 body scale, 1000+ loose parts, one texture set.
- Openings are closed with **membranes** (waist, neck, belt ring).
- Scale and layout differ per file.

### 4.2 Split into pieces

1. List the clusters:
   ```bash
   blender -b --factory-startup --python tools/blender/char_pipeline/split_outfit.py -- female <outfit> --list
   ```
2. Write `split_rules.json["f_<outfit>"]`: `"boxes": {piece: [x0, x1, z0, z1]}` on the sheet, front view. Optional keys:
   - `zcuts`: a robe cut into top and skirt.
   - `drop`: boxes of garments left out.
   - `borrow`: `{piece: [sex, outfit, their piece]}`, a piece taken from another outfit.
   - `swap_hands`: the glove pair is laid swapped.
3. Run the split without `--list`.
4. **Look at** `working/preview/split_<outfit>.png`. Each garment has its own colour. Buttons, laces and straps must stay with their garment.

**Gloves (a fault seen many times):**
- On most sheets the gloves show their **backs**: the glove at **lower x is the LEFT** (`.L`).
- If auto_place prints `MISMATCH`, the pair is laid swapped: set `swap_hands: true`.
- The fit also checks handedness (`glove_fit`): the thumb must be on the body thumb's side.
- `qa_measure.py` GLOVE must say `on its own hand`.

### 4.3 Auto place (writes the fit rules)

```bash
blender -b --factory-startup --python tools/blender/char_pipeline/auto_place.py -- female <outfit>
# when it prints "AUTO RERUN", run it once more
```

**What it does:**
- Solves `base` (src, dst, scale, rot) per piece and `limbs` (sleeves and trouser legs, turned about the shoulder or hip) against the body skin.
- Copies the slot's other rules (push, hides, tucks, slim …) from `f_common`.
- Keeps hand-set keys (slim, drape, push.over, post, reach …) across runs.

**What it does not do:**
- **Never run two auto_place jobs for the same sex at once.** Each rewrites `fit_rules.json`; an overlap reverted rules.
- `adjust` and `post` are for owner corrections and are never solved:
  - `adjust` acts before the fit: `{piece: {scale_mul, d, rot, pivot}}`.
  - `post` acts after the fit: `{rot, d, reach, turn_head}`.

### 4.4 Fit (rest pose)

```bash
blender -b --factory-startup --python tools/blender/char_pipeline/fit_outfit.py -- female <outfit>   # --nopush for a quick placement look
```

It prints one line per step (`SHAFT-FIT`, `FOOT-COVER`, `CUFF`, `CUT-BELOW`, `UNDERLAY` …). The full rules are in section 7.

### 4.5 Skin

1. Add `skin_rules.json["f_<outfit>"]`. Copy the closest outfit's entry with names replaced:
   ```python
   json.dumps(d['f_common']).replace('_common', '_<outfit>')
   ```
   Then adjust per slot:
   - **Skirts and robes:** `skirt` rule.
   - **Crotch flaps:** `flaps`.
   - **Belt:** follows the legwear (`match` legs 3.5 cm, `smooth` 24, `small_rigid` 3000), **never** rigid Hips (it sank into the trousers in the stride).
   - **Head piece:** `rigid: "Head"`.
   - **Boots:** Leg + Foot only (a toe joint folded the boot toe), locked to their side.
   - **Gloves:** `match` the chest's bracers, locked to their side.
2. Run:
   ```bash
   blender -b --factory-startup --python tools/blender/char_pipeline/skin_outfit.py -- female <outfit>
   ```
   Or all four steps in one go: `bash tools/blender/char_pipeline/run_outfit.sh female <outfit>` (place, fit, skin, REST render).

### 4.6 Measured checks (numbers before pictures)

```bash
B="A:/Tools/blender/blender.exe -b --factory-startup --python tools/blender/char_pipeline"
$B/qa_measure.py -- female <outfit>        # GLOVE / BOOT / SLEEVE / BELT / HEAD lines, each PASS/FAIL
$B/head_gate.py -- female <outfit> --shots=build/outfit_review/head   # head piece size (gap to skull, width)
$B/hair_check.py -- female <outfit>        # no hair over the head piece, every style of the sex, run frames
$B/anim_test.py -- female <outfit> --clips=Walking,Run_03,Roll_Dodge,Right_Hand_Sword_Slash --frames=8 --views=front,left,iso --hair=loose_ponytail
python tools/blender/char_pipeline/fit_gate_lite.py --sex=female --outfits=<outfit>   # stretch p99.5: chest/hands/feet/head WARN>4 FAIL>6, waist/legs WARN>5 FAIL>8
```

Every FAIL must be fixed, or shown to the owner with its number. Never widen a limit.

### 4.7 Pictures for review

```bash
$B/piece_shots.py -- female <outfit>                    # every piece ALONE on the body, front/back, full + near
python tools/blender/char_pipeline/piece_sheets.py female_<outfit>
$B/qa_hand_shots.py -- female build/outfit_review/hands <outfit>   # glove handedness + finger cover
bash tools/blender/char_pipeline/review_package.sh female <outfit>  # front/side/back still + Run_03 GIF + 4-clip sheet
```

Output goes to `build/outfit_review/pieces/female_<outfit>/` and `build/outfit_review/package/`. The male default hair is `short` (owner yellow test: `long`); the female default is `loose_ponytail`.

**Two independent reviewers:**
- Use Sonnet subagents, read-only.
- Each looks at every piece alone and the whole outfit, front, side and back, plus the run GIF.
- Each reports OK or FIX per piece with the reason.
- Fix, re-shoot, run review 2. Then send the owner the sheets (SendUserFile).

### 4.8 Owner approval, then the voxel test

```bash
$B/voxelise_pilot.py -- female <outfit> --hair=loose_ponytail --poses=REST --tint=1.0,0.86,0.0 --tint_mode=piece
KIT_ART_SCALE=2 $B/render_pilot.py -- female <outfit> REST --views=front,side,back --studio_only=1
```

- The owner checks the shape in plain yellow.
- `render_pilot.py`'s game-direction views write `_tmp_dir<r>.png` with no outfit in the name: **don't run two of them at once.** The studio views are safe; their temp names carry sex and outfit (a fixed clash).
- After the owner's yes, the outfit goes to sprite production (section 8).

---

## 5. Recipe: new HAIR

1. **Copy the source.** A sheet of several styles is split first:
   - add `hair_rules.json["<f|m>_sheet_<sheet>"] = {style: [x0, x1, z0, z1]}`;
   - run `split_hair.py -- <sex> <sheet>`, which writes `working/hair_src/hair_<f|m>_<style>.glb`.
2. **Write `hair_rules.json["<f|m>_<style>"]`** (copy `f_loose_ponytail` or `m_long`):
   - `faces` 300000: the decimation target. Meshy hair is about 7.5 M faces, with no UVs.
   - `gap` 0.003: the cap's inside sits 3 mm off the scalp.
   - `volume` **0.55**: the owner's choice D. The scalp layer stays; everything outside it is pulled to 55% (thickness and length). Long styles add `volume_keep_length: true`.
   - `scale_try` / `scale_fixed`: long styles take the sheet's short-style scale (0.77). The solver alone shrank them onto their inner strands.
   - `place {scale, t, pitch_deg}`: the solved placement is frozen here. Owner fix: male long and braids turned 14° forward about the head centre (they sat too far back).
   - `face_clear`: hair inside the forehead is deleted, not pushed (male shaggy). A fringe over the eyes is cut at the brow (male long).
3. **Fit:**
   ```bash
   blender -b --factory-startup --python tools/blender/char_pipeline/fit_hair.py -- <sex> <style> --prep
   ```
   `--prep` makes the decimated copy once.
4. **Shape keys under headgear** (made against EVERY fitted outfit's head piece, so re-run fit_hair after any head-piece refit):

   | Head piece kind | Hair key | Rule |
   |---|---|---|
   | band, cap, beret | `hat` | pressed under it; `reach` 3.5 cm, so the ponytail stays out |
   | open helmet (shell solidity < 0.7) | `helm` | pressed under it |
   | closed helmet (solidity > 0.7): plate, chainmail, leather, f desert wrap | none: hair **hidden** | |
   | hoods (f/m mage, f/m beggar, m desert) | `on_<piece>` | hair shows **through the front opening only**; hair at the nape is tucked in (`hood_nape`) |
   | gypsy scarves | `on_<piece>` | hair **below** the scarf shows |
   | f fancy veil | `on_<piece>` | pressed **12 mm** under it (`on_clearance`); at 2 mm the hair showed through the thin cloth |

   Hood and scarf lists live in `hair_rules.json["<sex>_headgear"].hood_on`. `anim_test` clears every hair key, then sets the worn piece's key.
5. **Check:**
   - `hair_check.py -- <sex> <outfit>` for every outfit. PASS = no hair vertex outside the head piece. The owner waived two: f common's ponytail over the band and f leather's hair behind the helmet.
   - Bare-head shots: `anim_test.py ... --clips=REST --hair=<style>` with the head piece hidden.
   - Weights: Head on the scalp, blended into the body's own Neck/Spine/Shoulder weights where hair lies on the back, so it moves with the back.

### 5.1 Head piece fit rules (they decide how hair looks)

- **Front edge** just above the brows. **Hoods frame the face.**
- **Size gate** (`head_gate.py`): width is the widest 4 cm slice from ear height up, at most 1.7× the skull; height at most 0.12 m above the skull. The old 2.2× limit passed oversized hoods and a 15 cm beret; the owner caught "keffiyeh too wide and too tall".
- A **hood drapes onto the trapezius** with no gap to the chest.
- **Kept as modelled:** the female chainmail coif (face covered) and the female desert wrap with goggles (`fit_rules[f_desert].closed`). Reviewers do not flag their face cover.
- **Turns of the whole hood** go through `post.turn_head {rot, scale, up}`, about the middle of the skull (Head joint + `up`). A turn about the hood's own middle near the neck uncovered the back of the head. Owner values:
  - f beggar: 10% smaller, 10° forward, then `d` 2.5 cm back.
  - m beggar: 10° back.
- **Single turns** (`post.rot`): f leather helm and f plate helm rotated back 5° each; m gypsy headpiece back 15°.

### 5.2 Male specifics

- No finger bones. He closes his hand with **fist shape keys** (`fist_L` / `fist_R`, from `fist_shape.py`, applied by `cpkit.add_fist_keys(body, "male")`), only when holding something.
- **Male glove hides** = hand + all finger bones, past the cuff opening only (`beyond_cuff` 0.035). Hiding the whole hand cut his low-poly forearm.
- The male beggar has **no gloves** (owner: removed).
- Male sleeves were drawn out to the glove cuff: `extend_rules.json` (`sleeve_reach`).
- Male mage: robe hem 10 cm over the floor (`hem_z`); wears the female mage boots (`borrow`).

### 5.3 Male sprites (not done)

`sprite_vox.py` / `sprite_render.py` were only run for the female. Before the male batch, run a 1-pose test of:
- the fist key in the grip poses;
- `ARM_W` with no finger groups;
- the height zoom: measure the male against today's male hero, like the female's 1.055.

---

## 6. Recipe: new WEAPON or TOOL

1. **Copy** the source into `art_src/characters/items/source/`. For a whole new sheet, rename or extend `weapons_tools.glb` (`split_items.py` reads that name).
2. **Add `items_rules.json.items.<id>`**, copying the closest item:
   - `row`, `x`: its centre on the sheet.
   - `length`: real metres along the long axis.
   - `grip`: fraction of the length from the bottom on the sheet.
   - `tip`: the end out of the thumb side; sword and dagger lie point-down on the sheet.
   - `hold`: R, L, forearm (shields), back (quiver) or palm (book).
   - `clip`: its attack clip.
   - `game`: the game id.
   - Optional `thin`: X and Y scaled after the length.
   - Optional `scale_female`: shields 0.892 / 0.812.
   - `hold_turn {flip, y, x}`: the turn in the fist that keeps it out of the body.
3. **Split, size, hold, check:**
   ```bash
   $B/split_items.py            # -> items_split.blend, preview/split_items.png
   $B/size_items.py             # real length, hold frame; shields: back pressed flat + strap + grip bar (add_back)
   $B/hold_items.py -- female --items=<id>
   $B/hold_check.py -- female --items=<id>     # penetration per frame -> pick hold_turn; must PASS on both sexes
   ```
4. **Grip pose for its class** (the item is keyed from the hand every frame; the audit treats it as a solid):
   ```bash
   G="A:/IdleRealm/reference_art/characters/Meshy/Outputs/Female Hero/Rigged Female with Animations.glb"
   WF=A:/IdleRealm/art_src/characters/female/working
   A:/Tools/blender/blender.exe -b --python tools/blender/meshy_anim/grip_poses.py -- "$G" build/grip_shots_<id> check --classes=<cls> --clips=Combat_Stance --items=<cls>:<id> --save=$WF/grip_shots_<id>.blend
   ```
   Classes: `1h` sword-like, `pole` two-handed, `bow`, `shield` (shield on the left forearm with a 1h item in the right hand), `book`.
   The audit must end `RESULT PASS`, except the faults the owner waived (below).
5. **In-hand picture** (one per item, the owner's format):
   ```bash
   $B/sprite_vox.py -- female common --out=items_<id> --anims=hold:Combat_Stance:1:loop --cls=<cls> --grip_file=$WF/grip_shots_<id>.blend --items=<id>
   $B/item_shots.py -- female items_<id>       # -> build/outfit_review/items_in_hand/<id>.png
   KIT_ART_SCALE=1 $B/item_vox.py -- female --only=<id>   # front view of the voxelised item
   ```
6. Two reviewers, then the owner, as for outfits.

### 6.1 Weapon classes (owner 2026-12-12)

| Class | Items | Hold |
|---|---|---|
| 1h | sword, dagger, battle_axe, spear, mace, magic_staff, wand, spell_focus, smith_hammer, pickaxe, wood_axe, fishing_rod | right hand. **The spear and magic staff are one-handed; work tools carry like a 1h weapon** |
| pole | bardiche, quarterstaff | both hands. The bardiche is held in the right hand alone in the dodge roll and may slide |
| bow | bow (quiver on the back, `--held=quiver`) | left hand only in the stance; the right arm relaxed. Held by the handle, not the string. Low ready, 45° down, out to her left |
| shield | plate_shield, wooden_shield (+ a 1h item) | the fist closes on the grip bar; the forearm runs through the strap |
| book | spellbook | open on the upturned left palm, **pages up** (hold `palm`) |

### 6.2 Weapon fixes and rules learned (keep)

- **Through the body:** `hold_turn` was searched by `hold_check.py` over every frame of Combat_Stance, Walking, Run_03 and the item's clip, both sexes.
- **Sword in the run:**
  - the carry thumb aims forward and up;
  - the blade leaves her forward plane by at most sin 0.15 (`blade_in_plane`);
  - a sideways swing at Run_03 f5–14 was removed.
- **Shields:**
  - Meshy backs were solid lenses, up to 25 cm deep. Everything behind the rim is pressed onto the rim's back plane.
  - The back is plain colour, with a strap and a grip bar added.
  - The arm line is 6 cm off that plane, the bar 3 cm past it.
  - The plate shield is 0.96 m (owner: 20% bigger).
- **Thickness rule:** `size_items.py` scales uniformly to `length`, then multiplies X and Y by `thin`. **When you lengthen an item by factor k, divide `thin` by k** to keep its thickness. Owner values:
  - quarterstaff 2.16 m, thin 0.4167;
  - magic staff 2.04 m, thin 0.4167;
  - spear 2.622 m, thin 0.3947.
- **Spear clears the ground:** grip 0.55 → 0.49 put its butt 3.4 cm over the floor in the stance (it was 8.9 cm below).
- **Book:**
  - pages up;
  - the page normal goes along the palm normal, the spine along the hand line;
  - the lowest point sits at `W + d*0.105 + n*0.012`, moved 3 cm toward the fingers (at 0.075 it touched the forearm).
- **Scale:** `rigkit.key_matrix` once never keyed scale. Female shields were drawn and audited 11% too big; fixed. A new item with a scale must show its real size in the shots.
- **Audit faults the owner waived** ("don't worry about the tests"): elbow_plane on the pole and book poses, the quarterstaff touching the thighs, Combat_Stance's own sinking left foot (the clip's fault). Do not "fix" these by changing LIMITS. Leave them.

---

## 7. The owner's standard: every issue found, its cause and its fix

Each row is a fault the owner or a reviewer caught. **Check every new asset against every row.** The tool or rule in
the last column is already in the pipeline; set its keys for the new piece.

### 7.1 Placement and rotation

| Issue | Cause | Fix / rule (where) |
|---|---|---|
| Shirt leaning forward while the torso leans back | one tilt for all pieces | Align each piece to **its own body segment**. A shirt back-tilt of 4–6° was measured worse. Correct with `adjust.rot` about a `pivot` (f common shirt -16°, later -2° on the new body) |
| Pieces rolled, yawed or off to one side | solver freedom | `auto_place` centres symmetric pieces (chest, legs, waist, head) on the spine, with no roll or yaw |
| Sleeves turned down, trouser legs turned back | cost-based limb solve | Limbs are aligned **geometrically**: the limb's PCA axis onto the joint→end-joint line, turned about the joint, re-centred on the bone line (`limb_shift_max`) |
| f chainmail chest rotated forward, neck out of the back | rotation | `adjust.rot` back about a pivot under the bust; check that the neck opening is round the neck from the side |
| Boots "at a completely different angle", toes inward, rotated forward | sheet orientation | Boots `align`: the shaft axis onto the shin's **skin** centre line, the toe onto the foot direction (measured the same way on boot and foot), pivot at ankle height. Short shoes (< 0.15 m shaft) are planted by the sole plane |
| f leather, f plate helms; m gypsy head piece | tilt | `post.rot` (5°, 5°, 15° back) |
| Hoods too far forward or back, bald patch at the back | turn about the wrong centre | `post.turn_head` about the skull's middle |

### 7.2 Size

| Issue | Fix / rule |
|---|---|
| Boots too big, or L and R different sizes | the `.R` takes the `.L` scale; feet and hands within 12% of the sheet scale |
| Belts far too big, standing out from the back | `adjust.scale_mul` (f common 0.76, m common 0.78) plus `d`; belts widened per axis only to the hip girth |
| Gloves bulky, or a long gauntlet cuff floating | gloves sized by **palm breadth + 1.4 cm**, oriented by shape; `glove_scale_mul` per outfit when the breadth rule is wrong |
| Keffiyeh, chainmail coif, desert hood too big | `head_gate.py` (section 5.1); the head search also scores width, height, eyes clear, forehead covered |
| Hair too big for the head | `volume` 0.55 (option D) |
| Headband too thick and too tall | `slim {inner .003, k .3}` and `narrow {axis "ring", k .6}`: as slim as possible without hair showing through |

### 7.3 Height and reach (belts, tops, hems)

| Issue | Fix / rule |
|---|---|
| **Belts too high** ("should be on hips"); later "too low", "bags angled out" | Female belts: band top **4 cm over the hip joint** (`HIP_BELT_TOP`); `adjust.d` for fine steps. The f plate "belt" is its armoured skirt (`belt_hips: false`). Pouches turned flat onto the body: `pull_parts`. Belts are not membrane-cut (`drop_inside: 0`) |
| Tops not covering the belly; sides not reaching the waistband | `post.reach [{pivot, to, edge: "level"}]`: the part below the pivot is stretched so **every one of 16 sectors** reaches `to` = -6 cm (female) / -5 cm (male) under the Hips joint. f leather and f mage: pivot 0.28 (under the bust) |
| Trousers too high over the belly or hips | waistband pulled down with `reach` (r16) |
| Mage robe too short ("should almost reach the ground") | `hem_z` 0.10 m over the floor; the skirt stretched in height only |
| Trousers covering the feet (tailor, fancy, fancy2, m desert) | `cut_below {piece: m}`: cut 4 cm over the ankle joint (gypsy 0.215) |
| Torn-looking hem (f gypsy) | cut level (`cut_below`), not left ragged |

### 7.4 Arms, sleeves, gloves, **fingers**

| Issue | Fix / rule |
|---|---|
| **Gloves on the wrong hand**, palm up, duplicated, "not connected to hands" | `glove_fit`: the hand part turned onto the body hand axis, **thumb on the body thumb's side** (else mirrored front-to-back; `flip`), tips stretched to `tip_margin` past the fingertips. The turn is read from the glove's shape (fingers, curl → palm, thumb side), never a cost search: curled gloves gave every turn the same cost. Sheet pairs laid swapped: `swap_hands`. A broken pair: `mirror` + `mirror_from {hands: "R"}` builds one glove from the other |
| **Fingers showing / gloves not covering fingers** (f mage, f desert, f common) | `glove_fit` tip margin; the fitting region is the whole hand (Hand + all finger bones), breadth from the palm only. Check with `qa_measure` GLOVE "finger cover" and `qa_hand_shots` |
| Glove floats a few cm past a cut forearm | the cuff opening reaches **2.5 cm back past the wrist** (`CUFF_OVER`); hides only past the cuff + 3.5 cm (`beyond_cuff`) |
| Wrist gap on bends; skin dot in the cuff | the glove cuff goes **over** the bracer; `cuff_tuck {len .025, gap .003}` draws the inner lining onto the wrist |
| Sleeves floating above the arm, too long over the hands, bell cuffs | `sleeve_fit {snap, from, full, end, girth, reach}`: rings centred on the arm, the end placed relative to the wrist, girth drawn in |
| Male sleeves too short (bare forearm) | `extend_rules.json` `sleeve_reach` |
| f fancy sleeves too high, angled down; must cover arms | `sleeve_fit` + sleeves dropped onto the arm |
| Puffy or "triangle" shoulders (f beggar, f fancy, f gypsy) | `shoulder_flat {gap, k, x0, x1}` |
| Skin under the upper arm through the sleeve (f gypsy, f mage back of arm) | `underlay` (a lining cut from the body's own skin, lifted 4 mm) or `sleeve_fit` snap; the whole arm must show no skin |
| Gloves used to hide sleeve faults | **not allowed**: each piece is reviewed alone; fix the sleeve itself |

### 7.5 Legs, trousers, boots, **feet**

| Issue | Fix / rule |
|---|---|
| **Trousers warp the legs, "extremely skinny", ankles missing** (owner: "No outfit piece should change the shape of the model body") | **Legwear is never tucked into boots** (`tucks` only runs with `allow_tuck`, which is off). The old tuck drew trousers 1.2 cm inside the skin. Push-out only ever moves cloth OUT, never the body; `slim` only thins cloth toward the skin (`inner` 3 mm), never inside it |
| Boots too wide at the top (f mage, gypsy) | `shaft_fit`: the boot shaft moved ring by ring so its inner wall is `clearance` (4 mm) off whatever is under it (leg or trousers) without changing the boot's shape; under baggy trousers (> `tight` 2.5 cm off the leg) it fits the leg. Flares and fold-over cuffs keep only `flare_k` (0.3) of their extra width over `flare` 2 cm |
| Boots inside the legs, not aligned side to side | `boot_centre`: the shaft at 6–14 cm over the ankle centred on the leg (`qa_measure` BOOT \|dx\| ≤ 1.2 cm) |
| **Toes or feet showing** (f blacksmith) | `foot_cover {z, toe, heel, width}`: the boot's foot part stretched to 8 mm past the toes and heel, widened to the foot's width + 3 mm. Only lengthens or widens |
| Skin gap at the boot top, skin through the trousers in wide stances | hides: boots hide the foot + the shin below their rim's lowest point; trousers hide the thigh (`regions` UpLeg) only above the hem's highest point (robes: above hem + 4 cm, `zmin`) |
| A "rod" from the boot to the hips (f plate) | sabaton toe vertices in the LEGS piece weighted to Hips: a disallowed bone's weight now goes to its nearest allowed parent (`skin_outfit`) |
| Crotch membrane, cloth bridging the legs | skin rule `flaps` (Hips .5 + UpLegs .25); `__cover` lining from the body's hidden skin in sprites |
| Skirts open at the front (blacksmith, fancy2: "fill in the middle") | `fill_front {mode: "copy", top, overlap, inset, flatten}`: a mirrored strip of the back panel fills the gap |
| Robe knee poke, robe middle not following the hips | skin `skirt` rule (`centre_width` / `centre_keep`); `a_line`, `drape` shape the fall |

### 7.6 Torso and membranes

| Issue | Fix / rule |
|---|---|
| Holes in back panels; the bust cut | `drop_inside` deletes only **membranes**: flat (< 1 cm), roughly level, seeded > 3.5 cm inside the body. Curved or upright cloth inside is pushed out. Head pieces delete cloth 3.5 cm inside the skull. Male torsos start inside the cloth: `drop_inside 0` for male chest, legs, waist |
| Crumpled shading after the push | the push moves both faces of thick cloth (thickness links) and is smoothed along the cloth |
| Skin showing on the back or shoulders (f plate, f chainmail) | `underlay`, or `open_back` only when a bare back is the design |
| Coat sticking out at the back of the waist; flared bottom (f leather) | `tuck_back {side, z0, z1, gap, k}` |
| Desert mouth straps leaving the chest | fitted to stay on the chest (owner r15) |

### 7.7 Hair

Section 5. Faults seen:
- hair through the veil;
- a bald patch at the back of a hood;
- hair covering helmets;
- male styles sitting too far back;
- shaggy fringe clump;
- long hair over the eyes.

### 7.8 Pipeline faults (not visible in a single picture)

- **Parallel runs clobber shared files:**
  - Never run two `auto_place` jobs for one sex at once.
  - Never run two `render_pilot` game views at once.
  - At most 3 Blender processes at once.
- **Borrowed pieces:** `borrow` in `fit_rules` (f fancy wears the fancy2 boots) and in `split_rules` (m mage wears the f mage boots; the m alchemist wears the f alchemist belt). In the game a borrowed piece is the **same layer**.
- **Yellow test:** `voxelise_pilot.py --tint_mode=piece` dyes every piece fully yellow. Without `piece`, the zones keep their texture contrast.
- **Covered skin:** in sprites, the skin a piece hides (`hide.<piece>` groups) is drawn inside that piece's layer as a darker lining (`__cover`). It is also left out of item shots, otherwise skin shows through clothes.
- **New body file:** when the owner replaces a body, every hand-set pivot and offset moves with the joints and scales with the height ratio. Then do a full rebuild: split, auto_place ×N, fit and skin ×N, hair, anim tests.

---

## 8. Sprite production (A+B+D) for each approved outfit

### 8.1 What A+B+D means

- **A:** `sprite_vox.py` (default `--arms=1`) puts every vertex with arm weight > 0.5 into the layer `arms`. Arm weight is the summed weights of LeftArm, LeftForeArm, LeftHand*, RightArm, RightForeArm and RightHand*.
- `sprite_render.py` holds out:
  - `SHARED = legs, feet, waist, hair` by the body **without** its arms;
  - the arms by the rest of the body plus legs, feet, chest, waist and hair;
  - every other layer by body + arms.

  So legs, feet, waist, hair and the arm-less body are the same for every weapon class. Only arms, chest, hands, head and the weapon change per class.
- **B:** lossy WebP 0.75. Run `python tools/blender/char_pipeline/meshy_imports.py` after a Godot `--import`, then `--import` again.
- **D:** 192 px frames (`--art=1.5`), JSON `art_scale` 0.75. Feet sit at (96, 147).
- **Game order:** body, feet, legs, chest, waist, hair, **arms**, hands, head, weapon.
- **Fixed settings:**
  - `--zoom=1.055` (height match);
  - `yaw_off` +45° (measured: row 6 = S runs at the camera);
  - Cycles, 16 samples.

### 8.2 Animations, wave 1

| Game anim | Clip | Frames | Per weapon class? |
|---|---|---|---|
| stance | **Stand_and_Drink frames 0–48** (`IDLE_SPAN`, relaxed arms `idle_arms`) | 8 | yes (5 classes) |
| run | Run_03 | 16 | yes |
| walk (town) | Walking | 16 | yes |
| die | Dead | 16 | no |
| block | Shield_Push_Left | 8 | no |
| slash | Right_Hand_Sword_Slash (`--keep`: the clip's own arms, fist on the item) | 12 | no |
| heavy, chop | Heavy_Hammer_Swing | 12 | no |
| shoot | Archery_Shot_1 | 12 | no |
| throw / cast | mage_soell_cast_3 (the clip's real name) | 10 | no |
| sit | Sit_and_Drink (2 held frames) | 2 | no |

- Per outfit: 40 × 5 classes + 72 = **272 poses**. With A, the shared layers need only 40 + 72 = **112**.
- The five classes are unarmed, 1h, pole, bow and shield. **Owner decision needed:** book as a 6th class, or the book shown only in the stance (section 11).
- **Wave 2** (each made with `create_body_animation` and approved one at a time): stab, bash, mine, fish, the trade work loops, sleep (Sleep_Normally), pick up (Bend_Over_Pick_Up). Until then the game falls back as it does today.

### 8.3 Steps per sex, the batch (to build; parts are untested)

1. **Relaxed stand for every class** (only 1h exists):
   - extend `grip_poses.idle_arms(P, cls)` for pole, bow, shield, book and unarmed;
   - `grip_poses.py ... stills --classes=<cls> --clips=Stand_and_Drink --items=<cls>:<item> --save=$WF/grip_idle_<cls>.blend`;
   - send the owner stills (front, side, left) per class, **and get the owner's approval first**.
2. **Grip actions per class** for Run_03, Walking and the attack clips: `grip_poses.py ... check --classes=<cls> --clips=Run_03,Walking,<attack> --keep=<attack> --save=$WF/grip_<cls>.blend` (pilot: `grip_1h.blend`).
3. **Voxelise** (about 23 s a pose; at most 3 at once):
   - Run 1h fully per outfit with `--out=<outfit>`:
     ```
     sprite_vox.py -- <sex> <outfit> --cls=1h --items=<all 1h items> --anims=stance:Stand_and_Drink:8:loop,run:Run_03:16:loop,walk:Walking:16:loop,die:Dead:16:once,... --grip_file=...
     ```
     The stance needs the idle grip file, so run it separately like the pilot did.
   - Other classes write suffixed anims into the same folder, e.g. `stance_pole:Stand_and_Drink:8:loop` with `--cls=pole --grip_file=$WF/grip_idle_pole.blend`.
4. **Render:**
   - **To add first:** a `--layers=` filter in `sprite_render.py`. It is documented, not implemented. Check that a run writes ONLY those layers' sheets.
   - (a) Shared layers (body, legs, feet, waist, hair) with the unsuffixed anims.
   - (b) Per-class layers (arms, chest, hands, head) with every anim, suffixed ones included.
   - (c) Weapon layers with each item's own class anims.
   - Body and arms are per sex, not per outfit: render them once per sex.
   - About 29 s a pose for all layers at 256 px. 192 px was 821 s for 36 poses.
5. **Game fallback per anim:** a layer without `stance_pole` must use `stance`. HeroSprites must look up `<anim>_<class>`, then `<anim>`. That is a code change (section 10).
6. **Import:**
   ```
   C:\Godot\Godot_v4.7.2-stable_win64_console.exe --headless --path A:\IdleRealm --import
   python tools/blender/char_pipeline/meshy_imports.py
   ```
   Then `--import` again.
7. **Check per outfit:**
   - stack the layers at sheet size, 8 directions, every anim;
   - the whole outfit plus each piece alone;
   - in-game shots with `pilot_shots.sh <layers> <weapon>`;
   - send to the owner.

**Hair layers.** The hair layer is named `meshy_<s>_hair_<style>_on_<outfit>`: rendered with that outfit's head-piece key.
- The plan counts 44 hair layers (female 1 × 8, male 6 × 6): each style bare, plus under each head piece that shows hair (hood, scarf, band, veil).
- Closed helmets need no hair layer.
- Still to add: a "bare" render (no head piece). Either a sprite_vox option that drops the head piece, or an outfit run with the head hidden. Name it `meshy_<s>_hair_<style>`.

**Time (one GPU, Cycles):** about 52 s a pose (voxelise + render) at 256 px. The 192 px run measured about 23 s a pose to render. For 23 outfits with sharing: roughly 40–60 h of machine time. Run it in the background in 3 lanes, logging to `build/`, and only grep the logs.

---

## 9. APK size plan (adopted A+B+D, owner 2026-12-14)

**Measured on the pilot** (imported, masks included), per pose, all 8 directions, WebP 85:

| Layer | Size per pose |
|---|---|
| body | 31.6 KB |
| upper pieces (chest, hands, head) | 17.0 KB |
| lower pieces (legs, feet, waist) | 38.8 KB |
| hair | 5.7 KB |
| weapon | 4.4 KB |

**The full set:** 2 bodies, 23 outfits, 44 hair layers, 19 weapons, 272 poses (200 of them stance/run/walk × 5 classes).

| Option | Full set | Notes |
|---|---|---|
| Wave 1 as planned | 429 MB | |
| A: lower body + hair shared across classes | 250 MB | arms layer split; tested, stacks match |
| A + B: WebP 0.75 | 200 MB | alpha markers stay lossless |
| A + B + C: run/walk/die 12 frames | 168 MB | not chosen |
| **A + B + D: 192 px frames — ADOPTED** | **132 MB** (from the measured ratio ×0.56: **about 140 MB**) | in game at 720×1280 hard to tell from 256 px |
| A + B + C + D | 111 MB | fallback if more is needed |

**Context:**
- Today's `hero_*` layers take 122 MB and will be **removed** when the Meshy layers replace them. The net change is about +20 MB.
- **Today's APK is already 310 MB**, over Google Play's **200 MB base download**. This is a whole-game issue, not a hero one. Owner decision (not taken):
  - Play Asset Delivery asset packs;
  - downloadable packs through Godot `load_resource_pack` (needs hosting);
  - or cutting elsewhere.
- **Rejected:** on-device baking (`SpriteBaker`). The voxel data (31 MB for 36 poses) is larger than the sheets, and the look would change.
- **Rules that keep the size:**
  - every Meshy sheet is lossy WebP 0.75 (`meshy_imports.py`; mask sheets use the lossless mask import);
  - no page over 4096 px (test "tile sheets");
  - borrowed pieces reuse one layer;
  - shared layers render once per clip, and body and arms once per sex.
- **Measure after each batch:**
  ```
  du -ch assets/rendered/layers/meshy_*.png | tail -1
  ```
  Then build the APK with `tools/build_android.ps1`, compare with 310 MB, and report to the owner.

---

## 10. Getting it into the game (steps, in order)

1. **Commit what exists** (after check.ps1, with the owner's yes):
   - `tools/blender/char_pipeline/`, the docs, rigkit/selftest;
   - `hero.gd` / `main.gd` / `hero_sprites.gd`;
   - the pilot layers.
2. **`HeroLook` (`scripts/hero/hero_look.gd`):**
   - new order: base body, feet, legs, chest, waist, hair, **arms**, hands, head; the weapon on top;
   - today's `ORDER` is feet, hands, legs, chest, waist with no arms layer;
   - prefix `meshy_<s>_`; the body is `meshy_<s>_body` plus `meshy_<s>_arms`;
   - piece layers `meshy_<s>_<outfit>_<slot>`;
   - hair: `meshy_<s>_hair_<style>_on_<outfit of the worn head piece>`, or bare. **None when a closed helmet is worn**: plate, chainmail, leather, f desert.
3. **`data/gear.json`:**
   - each worn item's `look` points to its Meshy piece;
   - **owner decision:** which outfit piece is which gear item (material tiers? one outfit per set?);
   - `covers` for robes (legs), hoods (hair → `_on_` layer).
4. **`data/looks.json` / `PeopleLook`:** the 7 hair styles, offered at character creation. Skin and hair tints come through markers 248 and 247.
5. **`HeroSprites`:**
   - read `art_scale` (it already does for voxel layers);
   - look up anims per class: `<anim>_<class>`, falling back to `<anim>`;
   - map game anims to the new names (section 8.2);
   - set `WEAPON_ANIM` for the Meshy weapons (pilot: `meshy_sword: slash`);
   - replace today's weapon layers (`gear.json` `layer`) with `meshy_<item>`;
   - bump **`HeroSprites.DISK_VERSION`** (composed sheets are cached in `user://looks/`).
6. **`hero.gd`:**
   - the weapon class from the equipped item (section 6.1);
   - `_hold_tool`: nothing in hand in town except a station's tool;
   - the bow wears the quiver on the back (held layer).
7. **Saves:** new look ids. Map old looks in `SaveGame.migrate` and bump `SaveGame.VERSION`.
8. **Remove the old sheets** `assets/rendered/layers/hero_*` once nothing names them (test "tile sheets", APK).
9. **Final checks:**
   - `tools/check.ps1`, then `-Full` before any push;
   - `Godot --path . --resolution 1620x920 --script res://tools/outfit_gallery.gd` (the outfit gallery);
   - in-game shots;
   - APK size;
   - commit.

---

## 11. Open decisions for the owner

1. Gear mapping: which Meshy outfit pieces become which `gear.json` items and tiers.
2. Spellbook: a 6th weapon class with its own stance/run/walk, or shown in the stance only.
3. Relaxed stands for the pole, bow, shield and unarmed classes: stills to approve before the batch.
4. Delivery of the art: the APK is 310 MB against the 200 MB Play base limit (asset packs or hosted packs).
5. Male height match: measure and approve, like the female's 1.055.
6. Wave-2 animations, in what order.
7. Commit and push of everything listed in section 0.

---

## 12. Gotchas

- `art_src/.gdignore` must stay. Without it Godot scans 45k working files and `--import` times out; with it the import takes 55 s.
- A new object's `matrix_world` is set only after `bpy.context.view_layer.update()`.
- Blender's glTF import gives bones arbitrary local axes. **Never pose by bone axes**; only use rigkit's `Pose` methods (skill `create_body_animation`).
- Stand_and_Drink is 213 frames. Only frames 0–48 are calm (they loop); the drink starts at 48.
- Combat_Stance's left foot sinks below the floor, and Walking/Run_03 have a left elbow 16–19° off its hinge. These are the clips' own faults, reported, not fixed.
- In-game screenshots:
  - use `--demo=heights --at=foot` (in town the hero hid behind an NPC);
  - `override.cfg` is created and removed by `pilot_shots.sh`;
  - a one-off Vulkan "out of host memory" happened once; re-run.
- Backups of every changed script and rules file are in the old session's scratchpad (`C:/Users/Rioht/AppData/Local/Temp/claude/s/899086578450/scratchpad/*_before_*`). A reboot can clear them; the current files are the approved state.
- Reviewer subagents: Sonnet, read-only, front/side/back of each piece alone plus the whole outfit. Their notes are data; check every claim on the picture before you act on it.
