# Character asset pipeline (Meshy GLB hero, outfits, hair)

Owner brief 2026-12-11: professional, repeatable Blender pipeline for the hero body, modular outfits and hair,
at Diablo / Path of Exile equipment variety. **Female prototype first** (body + Common outfit + Loose Ponytail);
no male hero, other outfits or voxelising until the owner approves the fitted, animated prototype.

## Owner decisions (2026-12-11)
- The Meshy female body **replaces** the old `tools/blender/female_hero/` body (1/500 voxels). Reuse its voxelise/render/marker code later.
- Voxels **1/168 u**, hero scaled to **1.65 u** (≈277 voxels tall), one voxel size for body and all gear.
- Colour: keep Meshy texture colours as the default; each voxel also carries a zone marker (cloth / leather / metal / hair / skin) so `ore_tint.gdshader` can dye a zone keeping light/dark detail.
- Test clips: Walking, Run_03 (first), Roll_Dodge, Right_Hand_Sword_Slash.
- Files: `art_src/characters/<sex>/{source,working,approved,final}` — git-ignored (public repo; GLBs > 100 MB). Source copies are read-only; `reference_art/characters/Meshy/` is never written.
- Headgear: one shared head+hair envelope; every hairstyle gets a `_hat` variant pressed under headgear (existing `<hair>_hat` convention).
- Strict gate: no voxelising before fitted gear + animation tests + screenshots are approved.

## Sources (Meshy outputs, inspected 2026-12-11)
- Body `body_f.glb`: 1.80 tall at rest, faces -Y, 28 mixamorig bones (no finger bones: `LeftHand` → `LeftHandMiddle4`), 18 clips at 24 fps, weights clean (≤4, normalised), 432 loose parts. Spine bones lean back ~9°, legs ~3°, head forward ~5°.
- Outfit `outfit_f_common.glb`: ONE outfit laid flat on a sheet (one mesh, 675k verts, 1466 loose parts, one 4096 texture set), ~0.90 of body scale. Garments: headband, shirt (leather bracers included), gloves, belt with pouches, trousers, boots. Meshy closes openings with membranes (waist, neck, belt ring).
- Hair `hair_f_loose_ponytail.glb`: 7.5 M faces, no UVs, untextured, normalised to a ±0.95 box. Needs a decimated working copy.

## Scripts (`tools/blender/char_pipeline/`, run `blender -b --factory-startup --python <script> -- female common`)
| script | does | out (art_src/characters/female/working/) |
|---|---|---|
| `cpkit.py` | shared helpers: paths, import, rest pose, clips, preview camera (`VIEWS`, iso = game 30°) | |
| `body_ref.py` | master reference: rest pose, joints, extents, weight stats, previews | `body_ref.blend`, `body_landmarks.json` |
| `split_outfit.py` (+`split_rules.json`) | sheet → one object per garment (touching loose parts cluster; boxes name them; `--list` prints clusters) | `outfit_common_split.blend` |
| `fit_outfit.py` (+`fit_rules.json`) | per piece: similarity placement, limb reposing (sleeves, trouser legs), drop membranes, push-out over body + inner layers (smoothed along edges + links across the cloth thickness), boot tuck shape key, body hide groups | `outfit_common_fit.blend` |
| `skin_outfit.py` (+`skin_rules.json`) | weights from the nearest body surface, allowed bones, no cross-side bones, smoothing, layered matching (outer piece copies inner piece's weights where it overlaps), rigid pieces | `outfit_common_rigged.blend` |
| `anim_test.py` | contact sheets per clip/view, `--focus=Bone:ortho`, `--at=frames`, `--clips=REST`, stretch stats | `preview/anim_common_<clip>[_<bone>].png`, `anim_common.json` |
| `fit_outfit_lib.py` | numpy mesh helpers (labels, adjacency, thickness links, spatial fields) | |

Piece names: `<sex>_<slot>_<outfit>[.L/.R]` with the game's slots: `f_chest_common` (shirt+bracers), `f_legs_common`, `f_waist_common` (belt), `f_feet_common.L/.R`, `f_hands_common.L/.R`, `f_head_common`.

## Rules learned (keep)
- Never tilt all pieces alike: align each piece to its own body segment. A shirt back-tilt of 4–6° was measured WORSE (+48–57% penetrating points): the torso front is vertical, only the back leans.
- Gloves on the Common sheet show their backs: the glove at lower x is the LEFT one.
- Rigid leather (boots) is never pushed like cloth: placed rigidly; legwear gets a `tucked` shape key inside tall boots (game uses it when tall boots are worn, like hair `_hat`).
- Delete Meshy's opening membranes before pushing: seed faces > 3.5 cm inside the body, flood through connected faces still inside (depth alone cut holes at the bust).
- Thick cloth shells: push must move both faces (thickness links), else crumpled shading.
- Skin hiding = per piece `hide.<piece>` vertex group: bone regions (feet under boots, hands under gloves) + skin no sight line can reach past the piece (hemisphere rays, ignoring sight lines from below -10°, game camera looks down 30°), eroded 1.2 cm at openings. Union of worn pieces is masked in renders.
- Layered weights: shirt matches trousers where it overlaps them; gloves match the shirt's bracers; belt and headband rigid (Hips / Head).
- Boots (rigid): `align` in fit_rules — shaft axis (slice centroids) onto the shin's SKIN centre line (the bone leans ~2° further in), pivot at ankle height, toe to the foot direction, shaft flared toward the top for the calf (`flare` [0.18, 0.12]); no membrane removal; they hide the foot and the whole shin below their top (bone regions + `below_top`), legwear tucked 1.2 cm inside the leg.
- Belts (owner 2026-12-11, "not showing completely"): no membrane removal (`drop_inside: 0`, the band at the hip sat >3.5 cm deep and was flooded away as a cap), centre the band on the trousers (dst x +0.02, x scale 0.94), and weight it like the trouser waist (allow Hips/Spine/UpLeg, smooth 24, match legs 3.5 cm), not rigid Hips: a rigid belt sinks into the trousers when the thighs swing.
- Hair (`fit_hair.py`, `hair_rules.json`): decimated once to 300k faces (`working/hair_<style>_dec.blend`); placement solved by scale/position/pitch so the cap's inside sits 3 mm off the scalp (result frozen in the rules); pushed clear of body AND shirt; weights Head on the scalp, the body's own weights (Neck, Spine1/2, Shoulders) for hair lying on the back, blended by height, so the hair moves with the back when the head tilts; `hat` shape key presses hair under headgear (rays from the head centre, `reach` 3.5 cm so the ponytail stays); anim_test turns `hat` on when a head piece is worn.
- Boots weighted to Leg + Foot only (stiff sole; the toe joint folded the boot toe). Trousers hide the whole thigh skin (`regions` UpLeg): wide stances showed skin through. `small_rigid` (one weight per small loose part) tore the boots: use only on the belt.
- Equipment slots (main 3205225, 2026-12-11): feet, hands, legs, chest (shirt and armour in one), waist + headgear: our pieces match.
- Hair size (owner 2026-12-11, option D of `preview/hair_size_options.png`): `volume` 0.55 in hair_rules: the scalp layer (head ellipsoid + 1.2 cm) stays, everything outside it is pulled in to 55% (thickness and length). `--volume=k [--keep-length] --preview` renders options without saving.
- Headband slim (owner 2026-12-11, 'as slim as possible without hair showing through'): `slim` {inner 0.003, k 0.3} in fit_rules runs after the push: the inner face 3 mm off the skin, the layers outside it thinned to 30% (band 1.2-2.7 cm -> 0.3-1.0 cm off the skin); the hair's `hat` shape is remade against it by fit_hair.py (run fit_outfit, fit_hair, skin_outfit in that order).
- Headband narrow (owner 2026-12-11): `narrow` {axis = ring normal, k 0.6} scales its height about its middle before the push and slim (10.7 -> 6.4 cm).
- Female outfits (owner 2026-12-11): form-fitting and slender; only garments that logically hang loose (shirts, robes) stay loose. Use low push clearances and `slim` on tight pieces (leggings, leather, padding under plate).
- Do NOT straighten the body's rest pose (owner asked 2026-12-11): the lean is mostly spine/anatomy, re-posing the bind pose means re-binding the skin and retargeting all 18 clips, and the brief forbids changing body/skeleton; each piece is aligned to its own body segment from measurements instead.
- Gloves sit 2.5 cm up the forearm so their wide cuff goes OVER the bracer (else a wrist gap opens on bends).

## Status (2026-12-11 21:20 GMT-7)
- Done: body reference; outfit split (8 pieces); rest-pose fit (all pieces); skinning; Run_03 close-ups pass for shoulders, hips, knees, boots, neck; gloves over bracers.
- Known small issues: a speck of skin through the shirt belly in one Run_03 frame; a small skin dot inside a glove cuff opening (back view); headband placed provisionally (final fit with hair).
- Not done: hair (decimate working copy, fit to head, `_hat` variant under the headband, rig to Head/Neck, colour = hair zone); Walking / Roll_Dodge / Right_Hand_Sword_Slash tests; equipment-combination checks (each piece alone + mixes, e.g. no boots → untucked trousers; no shirt → trousers waistband); independent screenshot review (Sonnet agent); approval package (front/side/back/iso, intersection close-ups, animation sheets per clip); export-ready per-piece GLBs; procedure doc for a new outfit.
- Done 2026-12-11 22:45: belt, boots, hair, all four clips. Left: a 2 mm lace end on the right boot toe hangs when the foot points (expected to vanish at 6 mm voxels), combination checks (no boots, no shirt, no headband), Sonnet screenshot review, approval package.
- Old next command (done): write `tools/blender/char_pipeline/fit_hair.py` (decimate with `Decimate` collapse to ~300k faces into working/, PCA/landmark placement on the head, push-out over head with clearance 3 mm, `_hat` shape key under the headband envelope, rigid Head weights with Neck blend for the ponytail tail), then `anim_test.py ... --hair` over all four clips.

## Overnight run (owner 2026-12-11 23:10 GMT-7)
Owner approved the common outfit look so far and asked: do all other female outfits (Leather, Mage, Plate), then the male body, his four outfits and hair, the same way; finished review packages for each, ready for approval for voxelization (NOT voxelized). Pause at 95% of a 5-hour window, resume after it resets.
Order: female leather -> mage -> plate, male body_ref -> common -> leather -> mage -> plate -> hair. Progress per item is logged below.

### Progress log (overnight)
- 23:15 Sources copied: `art_src/characters/female/source/outfits/outfit_f_{leather,mage,plate}.glb`, `male/source/body_m.glb`, `male/source/outfits/outfit_m_{common,leather,mage,plate}.glb`, `male/source/hair/hair_m_styles.glb`.
- 23:20 Headband narrowed (`narrow` k 0.6), hair hat redone, common re-skinned: approved look so far.
- 23:30 Female leather/mage/plate split OK (8 pieces each; mage robe top + skirt split by `zcuts` z 0.0 in split_rules.json). Gloves L = lower sheet x as in common.
- Sheets differ in scale/layout per outfit: the hand-tuned common rules can't be reused. New `auto_place.py` (writes base/limbs into fit_rules.json [f_<outfit>], copies other slot rules from f_common): solve s, t, rotation per piece against region skin (signed distance, trimmed mean) + garment-inside-body penalty + sheet-scale prior from legs/chest for small pieces. fit_outfit.py reads limb `rot_l`.
- 23:40 State of auto_place on leather (`--nopush` fit preview): helmet, belt, gloves OK; WRONG: sleeve limbs turn ~22 deg down (bracers end at hip), trouser legs turn 27-31 deg back, boots below the trouser legs (base legs scale 0.84 too small with seat-only samples).
- NEXT: replace the limb cost solve by geometric axis alignment (like the boots `align`): sleeve/trouser-leg axis from slice centroids (PCA) -> body limb axis from skin slice centroids, turned about the joint; legs base scale from waist-to-ankle length (sample whole legs, not the seat only); boots via the common `align` block with ankle_z = sole + 0.105*... (sheet units = metres / scale). Then fit (with push), skin, anim_test (4 clips + --hair), review images per outfit.
- 23:55 auto_place limbs now GEOMETRIC (limb PCA axis -> joint->end-joint direction, turned about the joint); legs scale fixed = 1.0 m / sheet height (R_LEG_LEN); small pieces get a sheet-scale prior (mean of legs+chest scale, +-10%). Female legwear gets `slim` {inner .003, k .45} (owner: form-fitting); chest hides cover_dist 0.02 (open backs). Leather full fit (with push) looks right at the top half (helmet, top, sleeves+bracers, belt, gloves). Seen: crumpled shin on one trouser leg after slim (try `smooth` 25 in slim cfg), skin at one ankle; boots not yet checked full length.
- NEXT for leather: skin_rules entry f_leather (copy f_common pieces renamed: python snippet: json.dumps(f_common).replace('_common','_leather')), skin_outfit, anim_test REST full body + 4 clips --hair (hair hidden under full helmets? helmet = head slot; check hat shape vs helmet: fit_hair reads only outfit 'common' (`R.get('outfit')`): per-outfit hat shapes need fit_hair to take the outfit -> make `hat_<outfit>` shape keys), review sheet. Then mage (skirt: no leg limbs, legs weights for a skirt = allow Hips/UpLeg with heavy smooth), plate.
- 00:05 leather skinned (skin_rules f_leather/f_mage/f_plate = f_common renamed); rest full body OK except a skin gap at one boot top and a dark spike under a trouser hem (iso). Picture review_leather_rest_v1.png.
- 00:20 leather: crotch membrane fixed by skin rule `flaps` (loose parts hanging between legs take one weight set Hips .5 + UpLegs .25; skin_rules f_leather/f_plate legs). 4 clips OK. anim_test `--show=legs,waist` added. fit_hair: hat shape now fits under ALL fitted headgear (helmets/hoods by convex hull): re-run fit_hair after mage+plate fits.
- 01:00 mage: split zcut now puts a part "below" only when it lies wholly under the cut, and strips beside the skirt (3%-97% of skirt verts by x) go above (bell-sleeve cuffs stay with the top). auto_place: order chest, head, hands, feet, legs, waist; sheet scale = median of the first four; skirts take the sheet scale with the waistband at Spine+0.05 (SKIRT_TOP); belt top over the skirt waistband; gloves/boots: the .R takes the .L scale; per-outfit `adjust` {piece: {scale_mul, d}} in fit_rules [f_<outfit>] (mage chest x1.08, dz -0.07: the bodice is cropped in the sheet). skin_outfit `skirt` rule (Hips at top, thighs by side lower down, leg_max .85 power .8): robe swings, no knee poke in roll. Mage 4 clips OK. Left: the quill charms hang ~6 cm off the belt pouches (as in the sheet).
- 01:40 (window reset 01:00; 5% used) FEMALE leather/mage/plate fitted, skinned, 4 clips rendered (anim_<o>_<clip>.png in female/working/preview). Plate: legs reach the floor -> `has feet` test sets the length; trousers now scale height (length) apart from width (`svec`, `frame["sz"]`). Female plate back plate present (fine).
- MALE: body_ref done (1.9 m, 18 clips incl. the 4 test clips; mesh ~7k verts). split_rules m_common/m_leather/m_plate/m_mage (male mage: robe top with sash, skirt, hood, gloves; NO boots, NO belt). fit/skin rules m_common = f_common renamed; skin m_<o> = f_<o> renamed. skin_outfit skips missing slots; boots/gloves weights locked to their side (.L/.R).
- auto_place additions: limbs re-centred on the bone line (`limb_<joint>_shift`); gloves oriented by shape (narrow end = fingers along forearm->hand, 4 rolls tried); caps: boot top <= knee - 5 cm, glove length <= hand + 13.5 cm; feet/hands within 12% of the sheet scale; a top whose sleeves both had to drop > 1.5 cm gets an automatic `adjust` dz (printed AUTO RERUN: run auto_place again).
- male common: adjust chest scale x1.05 dz -0.045, drop_inside 0 for shirt and trousers (male torso/thighs start inside the cloth: the membrane step cut real cloth), hand hides = hand + all finger bones (fist gloves). REST + run OK.
- RUNNING: scratchpad run_outfit.sh male leather|plate|mage (place, fit, skin, REST render).
- LEFT: male 4-clip tests; male hair (hair_m_styles.glb: inspect styles, split, hair_rules m_<style>, fit_hair male); re-run fit_hair female (hat under all headgear) and check hair under each helmet/hood; review sheets per outfit (front/side/back/iso + 4 clips + no-boots/no-shirt combos); independent Sonnet review; report to owner. NO voxelising.
- 02:20 hair: fit_hair now makes shape keys per headgear KIND: "hat" (bands: open crown), "helm" (helmets by convex hull: leather cage, plate helm; ponytail out the back), hoods (cloth below neck-4 cm: mage hood) HIDE the hair; the hair object's prop `headgear` lists which piece is which; anim_test applies it. Female loose_ponytail refit: review_hair_under_headgear.png OK (game needs a `_helm` hair layer beside `_hat`, and "hood hides hair": decision for owner).
- gloves sized by palm breadth (+1.4 cm), oriented by shape; sheet scale (prior) from chest + head only.
- male hair: split_hair.py cuts hair_m_styles.glb (3x2 grid) into working/hair_src/hair_m_{shaggy,braids,spiky,short,swept,long}.glb (fit_hair reads these first); hair_rules m_<style> faces 300k, volume 0.55 (owner's female choice D, applied to male by default). RUNNING fit of all six.
- 02:40 NOTE: never run auto_place for two outfits of one sex at once: each rewrites fit_rules.json whole (an overlap reverted rules). Male set to be re-run in one chain.
- 02:50 male mage re-split (gloves were still named feet); auto_place: male chest/legs/waist drop_inside 0. FINAL CHAIN started (scratchpad final_chain.sh -> build/final_chain.log, ETA ~04:50): male common/leather/plate/mage re-run one at a time, male hair x6 fit, per-style head renders (anim_common_REST_Head_hair_<style>.png), final renders with hair (female loose_ponytail, male short) + review sheets in art_src/characters/review/<sex>_<outfit>.png. THEN: check sheets, fix, Sonnet review, report.
- 03:40 fixes: auto_place centres symmetric pieces (chest/legs/waist/head: sheet bbox mid-line on the spine, no roll/yaw; male mage chest cost .30 -> .05, the left-side tear gone); leg hides = thighs, + shins only when the hem is below 60% of the shin (male robe showed no shins); gloves sized before the turn trials (male common right glove sat a glove-length past the hand). fit_hair: scales to try from hair width vs head width; head ellipsoid from the head bbox; male long/braids/shaggy at the sheet's short-style scale .77 (scale_fixed) with volume_keep_length (the solver shrank them onto the inner strands). Male hair: all six OK (review/male_hair_styles.png).
- review sheets: python tools/blender/char_pipeline/review_sheet.py <sex> <outfits> --suffix=_hair_<style> -> art_src/characters/review/. Female four done; male chain re-running (build/male_redo.log). Sonnet independent review started on the female sheets.
- 03:45 review round 1 (Sonnet, female sheets): plate boot "rod" CONFIRMED = sabaton toe verts in the LEGS piece weighted 100% Hips (the legs `allow` list drops ToeBase -> empty -> Hips fallback); skin_outfit now hands a disallowed bone's weight to its nearest allowed parent. Hair: helmets measured by shell solidity (rays from the head centre: real mesh near the hull); > 0.7 = closed helmet -> hides hair like the hood (female plate .94, male plate .92); open cage (female leather .59, male leather .30) -> "helm" key, reach 3.5 cm; hood = below neck-4 cm and solid > .45. CHAIN2 started (all 8 outfits, all hair, renders, sheets; build/chain2.log, ETA ~05:30).
- 05:25 chain2 done 04:54. Stretch audit (scratchpad stretch_all.py: edges > 4x rest and > 4 cm, all clips): female plate rod gone; remaining stretch = long robe/skirt and tasset cloth bridging the legs (expected without cloth sim). Fixes this round:
  - split_outfit zcut (female mage): a part counts as skirt only if it touches the skirt (gap <= 3 cm) and stays under the skirt's waistband (measured in the skirt's middle half): the bell-sleeve cuff tip (16 cm off the skirt on the sheet) and a cuff trim strip had gone to the skirt and floated at the hip.
  - auto_place gloves: the fitting region is the whole hand (Hand + all finger bones); breadth still from the palm only. The male palm alone is ~100 verts and let gloves slide off past the fingers (male plate left gauntlet 9 cm out; male common right glove 11 cm back). Male gloves of all four outfits re-placed with `--only`.
  - per-outfit `glove_scale_mul` in fit_rules.json (kept across auto_place runs): m_plate 1.55 (breadth rule gave 0.55; the gauntlet's long cuff stopped at the wrist and the forearm between the elbow guard and the cuff was hidden -> gauntlets looked like they floated).
  - CHAIN3 (female mage) and CHAIN4 (male glove refits, male renders + sheets, hair composites) running.
- 06:15 review round 2 (Sonnet): female plate + mage PASS; male common/leather/mage FAIL: gloves a few cm past a cut forearm stump; male common belt looping out in the run; male mage cut skin edge under the hem. Fixes:
  - auto_place: a glove's cuff opening reaches CUFF_OVER 2.5 cm back past the wrist joint (moved back along forearm->hand when short; reported `cuff_shift`); glove hides get `beyond_cuff` 0.035: fit_outfit hides region skin only past the cuff opening + 3.5 cm, per side (the low-poly male forearm is weighted to Hand far up, so "hide the hand" cut the forearm).
  - m_common `adjust` m_waist_common scale_mul 0.78, d (0, -0.04, 0): the belt took the sheet scale and stood 12 cm off the back (others 3-5 cm); now 3 cm.
  - legs hides: robes / short hems hide thigh skin only above hem + 4 cm (`zmin`), so no cut edge shows under the hem.
  - NOTE: the female outfits were fitted before these glove rules (passed review); a future auto_place re-run of a female outfit will pick up the whole-hand region, cuff anchoring and beyond_cuff.
  - CHAIN7 running (male fits, renders, sheets; build/chain7.log).
- 06:55 review round 3: all four male sheets PASS (minor: bare forearm strip male leather/plate = design; robe hem ragged in stride = no cloth sim). All 8 outfit sheets + hair sheets in art_src/characters/review/ with REVIEW_NOTES.md (decisions list for the owner). WAITING FOR OWNER APPROVAL before any voxelising. Nothing committed.
- 2026-12-12 owner close-up review (front/side/back stills, `art_src/characters/review/closeups/`): changes asked and made (round 4):
  - Female belts on the hips (auto_place `HIP_BELT_TOP`: band top 4 cm over the hip joint, band widened per axis to the hip girth). The female plate "belt" is its armoured skirt: `belt_hips: false`.
  - Female common shirt leaned forward (collar 7-9 cm off the neck; its upper back sank into the body and drop_inside cut a hole): `adjust.rot` (new: degrees about world axes, `pivot`) -16 deg. Headband rode over the crown: turned 17 deg, lowered; the owner's slim/narrow band settings had been dropped by an auto_place re-run of the common outfit (fixed: the common outfit keeps `narrow`/`slim`; `narrow.axis: "ring"` follows a turned band).
  - Gloves: the turn is now read from the glove's shape (fingers, curl -> palm, thumb side) and matched to the body hand; no cost search (curled gloves gave every turn the same cost: palm-up / rolled gloves). A pair laid swapped on the sheet prints MISMATCH -> `swap_hands` in split_rules.json (m_common). Cuff tuck (fit_outfit `cuff_tuck`): the opening's inner lining is drawn onto the wrist so the hidden hand's cut edge cannot be seen.
  - Male long / braids hair: placed 14 deg forward about the head centre (`place` in hair_rules.json).
  - Male mage: robe hem 10 cm over the floor (`hem_z`, skirt stretched in height); wears the female mage boots (`borrow` in split_rules.json).
  - Prototype for the owner: male sleeves drawn out to the glove cuff (`extend_rules.json`, fit_outfit `sleeve_reach`).
- 2026-12-12 09:25 owner replaced the hero bodies (quads, "fixed forward rotation") and the male plate (full-length arm guards) in reference_art/characters/Meshy/Outputs. source/ copies replaced (md5 = Outputs; every other source copy already matched). New female: 1.9 m tall (was 1.8; game_scale 0.868), head upright (was 5 deg forward), finger bones, 46k verts. New male: same skeleton, 40k verts (was 7k). Hand-set female pivots / offsets / hair place moved with the joints and scaled 1.9/1.8; headband turn 12 deg; old plate's glove_scale_mul 1.55 and chest drop removed. Full rebuild (round 5): split, auto_place x8, fit+skin x8, hair x7, close-ups, anim_test x8.
- 2026-12-12 11:00 owner: all Meshy outputs synced (13 female, 10 male outfits, weapons-and-tools sheet; male leather replaced). New outfits split by rules from labelled sheet renders (`split_rules.json`; `drop` boxes for garments left out: male alchemist apron -> wears the female alchemist belt, male gypsy rings below voxel size). Weapons: `items_rules.json` (real lengths, grip, hold), `split_items.py`, `size_items.py` (bardiche haft drawn out; shield backs plain with strap + grip, owner), `hold_items.py` + `compose_hold.py` (items on hand / forearm / back bones through Combat_Stance, Walking, Run_03 and their attack clip). Owner: weapons in hand only; in town nothing in hand except a station's tool (game rule, wire with the sprites). New male rig has no finger bones (hand + Middle4 only); the female has fingers.

### 2026-12-12 15:40 GMT-7: owner decisions after weapon review pass 1
- Weapons get **grip poses per weapon class** (one-handed, two-handed pole, bow, shield) layered on Walking, Run_03
  and Combat_Stance: carried out and forward, a real guard, both hands on the bardiche and quarterstaff. Made with
  the `create_body_animation` skill (rigkit, audit gate). The skeleton itself is not changed.
- The male body has no finger bones: he closes his hand with a **fist shape key** on the hand mesh, used only when
  holding something. The female curls her finger bones.
- Every outfit piece and weapon gets two second-agent reviews (front/side/back) before the owner's approval;
  pass 1 for weapons: `art_src/characters/review/weapons/review_pass1.md`.
- Owner 2026-12-12 15:50: spear and magic staff stay ONE-handed (two-handed: bardiche, quarterstaff only); work tools
  (pickaxe, wood axe, smith hammer, fishing rod) carry like a one-handed weapon; grip poses also go on Roll_Dodge.
- Self-test of the pose library (`meshy_anim/selftest.py`) on the Outputs bodies, 2026-12-12: male stops at once (no
  finger bones: `KeyError LeftHandMiddle1`); female fails its natural standing pose on balance (centre of mass 9 cm
  outside the feet in every frame) and 2 more cases. The library was built on the older 1.9 m female and must be fitted
  to these bodies (fingerless hand frame, foot support) before any grip pose is made.
- 2026-12-12 16:00 owner "Yes, fit it": rigkit fitted to both Outputs bodies; `selftest.py` ends SELFTEST PASS on both
  (fingerless hand frame from the Hand bone; balance measured against the bind pose's own centre of mass, `COM_FIX`;
  `Pose.from_frame` reads a frame of the model's own clip into a Pose, checked against Blender; the audit's solid check
  now judges a prop by its mesh, not its bounding box: a sword's box held the whole wrist; new self-test case).
- Male fist: `char_pipeline/fist_shape.py` (temporary finger bones laid along the mesh's fingers, bone-heat weights,
  power grip curl) -> `art_src/characters/male/working/fist_male.npz`; `cpkit.add_fist_keys(body, "male")` makes the
  shape keys fist_L / fist_R on any copy of the body (body_ref.blend is unchanged).
- Grip poses: `meshy_anim/grip_poses.py` (classes 1h, pole, bow, shield on Walking, Run_03, Combat_Stance; only the
  arms are re-posed, the clip keeps its legs and trunk; arms aimed in a level frame turned to the hips (walk/run) or
  the head (stance: the clip stands side-on and pitches the chest 45 deg); two-handed poles solved against the clip's
  real trunk/leg surface and checked with rigkit's own joint measure). Audit: all 24 runs PASS. Left over are the
  source clips' own faults, reported apart: left elbow off its hinge 16-19 deg in Walking/Run_03, trunk twist 51 deg
  in Run_03, left foot 3 cm below the floor in Combat_Stance. Items keyed from the hand (`Pose.held`, the item's
  long axis 65 deg from the hand line, bow 85 deg); shields rest on the forearm (`SHIELD_GAP`).
  Stills: `python tools/blender/meshy_anim/grip_sheets.py build/grip_poses`. Roll_Dodge not done yet.

### Grip poses, owner feedback 2026-12-12
- Sword in the run: the carry thumb aims forward-and-up and the blade leans out of her forward plane by at most sin 0.15 (`blade_in_plane` in grip_poses.py); the out-to-the-side swing at Run_03 f5-f14 is gone on both bodies.
- Shields: the fist closes on the grip bar (`items_sized.json` `back.bar`), the forearm runs through the strap loop. The Meshy shield backs were solid lenses (the wooden one 25 cm deep), so size_items.py presses everything behind the rim onto the rim's back plane (the front and emblem are untouched); the arm line is 6 cm off that plane, the bar 3 cm past it.
- Bow guard: low ready, the bow arm out to her left and forward pointing 45 deg down, the bow canted top-right, the string hand on the string (crossing in front, elbow chosen for clearance).
- All PASS on both bodies (the clips' own faults only).
- Bow guard revised: held with the left hand only, the right arm relaxed at her side. **Owner approved the grip poses 2026-12-12** (sword, pole, bow, shield on Walking, Run_03, Combat_Stance, both bodies).
- Dodge roll grips (2026-12-12): the roll keeps its own arms; per frame only the hand turns (twist, wrist deviation and flexion inside the limits) to the hold that keeps the item out of the body and above the floor (`roll_hold` in grip_poses.py; clearance against the body mesh, the arms as capsules, and the audit's own body-vertices-inside-item test). The shield and bow arm goes out to the side like a wing (tucked across the front it met the knees), its height picked per frame from `WING_SET`; the bardiche is held in the right hand alone and may slide through it (choking up). All PASS on both bodies. Found on the way: `rigkit.key_matrix` never keyed scale, so the female shields (scale 0.892 / 0.812) were drawn and audited about 11 % too big; fixed (self-test PASS on both bodies).

### Head fit against the owner's references (2026-12-12)
- Owner references of each outfit worn: `reference_art/characters/outfit_refs/male_<outfit>.webp`. Headwear's front edge sits just above the brows; hoods frame the face; the gypsy bandana covers the whole skull.
- `head_gate.py`: width = widest 4 cm slice from ear height up (limit 1.7x the skull), plus TOP 0.12 m above the skull. The old 2.2 at ear height passed hoods at 1.8-2x and a 15 cm tall beret.
- `auto_place.py` head search also scores width, height, piece points inside the body (the fit step's push-out inflated hoods), eyes clear and the forehead covered. The Head joint of the Meshy bodies is at the jaw: face heights are fractions of joint-to-crown (eyes 0.46-0.58, brows 0.62).
- Owner 2026-12-12: the female chainmail coif (plate guard over nose and mouth) and the female desert wrap (face wrap, goggles over the eyes) are kept as modelled, face covered; no cutting. Reviewers do not flag their face covering. `fit_rules.json` `[f_desert].closed` lists the wrap so the head fit keeps it on the face.

## Overnight fitting changes (2026-12-13)

Plan and research: `docs/plans/outfit_fitting_research.md` (Opus pass 3; section 8 = per-outfit table, plan A done tonight / B later).

- `fit_outfit.drop_inside` deletes only MEMBRANES on body garments: flat (< 1 cm), roughly horizontal inside regions (waist, neck, belt, boot caps). Curved or upright cloth left inside is pushed out instead (back panels were being deleted). Head pieces still delete all cloth 3.5 cm inside the skull.
- Boots: toe direction measured on the boot and on the body's foot the same way; boots with a short shaft (< 0.15 m) are planted by their sole plane.
- `auto_place.py` re-reads `fit_rules.json` before writing and rewrites only its own outfit (an overlapping run had restored an old female fancy2 tiara). Hand-set piece keys (slim, drape, push over, ...) are kept across runs. Per-outfit `head_w` {forehead, eyes} weights; `limb_shift_max`; chest size search restarts when torso cover < 0.85 or back cover < 0.5 (`open_back` to allow a bare back).
- `skin_outfit.py`: skirt `centre_width` / `centre_keep` (robe middle follows the hips); `loose` (cloth off the legs blended to skirt weights; tried on male coats, made baggy trousers worse, unused).
- `fit_gate_lite.py`: stretch p99.5 per piece in Run_03 / Roll_Dodge (WARN / FAIL limits from the reviews).
- Owner deliverables: front/side/back still + Run_03 GIF per outfit (`anim_test.py --frame=<ortho>,<z>`), sent 2026-12-13 with `build/outfit_review/overnight_summary.md`.

### Hair under headgear, owner 2026-12-14
- Approved as they look (hair_check numbers waived): female common (ponytail over the back of the headband), female leather (hair above and behind the helmet).
- Owner 2026-12-14, later the same day: every outfit piece approved per piece (rounds r16-r19: no tucked trousers, boots fitted over the leg with shaft_fit + foot_cover, tops level to the waistband with reach edge "level", belts lowered, trousers cut over the ankle where they covered the feet, f gypsy hem cut level).
- Hair: all 7 styles approved bare-headed (male shaggy: hair inside the forehead deleted, not pushed; male long: fringe cut at the brow: `face_clear` in hair_rules.json). Hoods (f/m mage, f/m beggar, m desert) show hair through the front opening only, gypsy scarves show the hair below them (`<sex>_headgear.hood_on` in hair_rules.json; `on_<piece>` keys); f fancy veil presses hair 12 mm under it (`on_clearance`). Closed helmets (plate, chainmail, leather, f desert wrap) hide the hair. F beggar hood 10 % smaller, 10 deg forward about the skull, 2.5 cm back; m beggar hood 10 deg back (`post.turn_head` in fit_rules.json). anim_test clears every hair key before applying the worn piece's key.
- Animation tests: the owner has seen the renders and skipped a further approval package. NEXT: voxelising (1/168 u) only after the owner's explicit go.
- Voxelising, owner 2026-12-14: all 23 outfits voxelised at 1/168 u (rest pose; quick test in bright yellow, every piece dyed to full yellow: `voxelise_pilot.py --tint=1.0,0.86,0.0 --tint_mode=piece`; views `render_pilot.py --views=front,side,back --studio_only=1`) and APPROVED. Female fancy wears the fancy2 boots (`borrow` in fit_rules.json: pieces loaded from another outfit's split file, rules copied). Sprite production not started.

## Weapons and tools approved (owner 2026-12-14)

All 19 weapons and tools approved, voxelised at 1/168 u (`item_vox.py`) and seen in her hand in Combat_Stance
(`sprite_vox.py --out=items_<set>` + `item_shots.py`, pictures in `build/outfit_review/items_in_hand/`). Changes made
in review (all in `items_rules.json`): plate shield 20% bigger (0.96 m); quarterstaff 2.16 m and magic staff
2.04 m (20% longer, half the old thickness); spear 2.62 m (thin 0.3947), grip 0.49 so its butt clears the ground in
the stance. The spellbook lies open on the upturned left palm, pages up: grip class `book` in
`meshy_anim/grip_poses.py` (hold `palm`). Arm-audit faults left as they are (owner: "don't worry about the tests"):
elbow_plane on the two-handed and book poses, the quarterstaff touching the thighs, and the stance clip's own
sinking left foot.

## Standard stand approved (owner 2026-12-14)

The game's `stance` is a relaxed standing loop, not Combat_Stance: Stand_and_Drink frames 0-48 (upright, head level,
start and end alike), 8 frames, both arms replaced by `grip_poses.idle_arms` (arms hanging; a one-handed item low in
the right hand, blade forward and down about 45 deg, wrist dev -20, the arm out so the pommel clears the hip).
Saved as `Stand_and_Drink__1h` in `female/working/grip_idle_1h.blend`. Only the one-handed hold exists so far; the
other classes need their own relaxed holds. Left as they are: the clip's own sinking feet (2-3 cm) and left
elbow_plane 19.
