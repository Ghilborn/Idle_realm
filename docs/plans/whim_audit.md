# Whimsical Wardrobe outfits: audit of round 9 and plan for round 10 (2026-12-15)

Outfits (female Meshy body): farmer, magic, brothel, fancy3. Pictures judged: `build/outfit_review/near/whim9_all_{REST,Walking,Run_03,Roll_Dodge}.png`,
`whim9_<outfit>_<clip>.png` (rows front / left / back, 4 frames), older `whim2..whim8_*` where useful, and the approved
`build/outfit_review/package/female_mage.png` as the motion reference.

## 1. Audit of round 9 (cloth bake on a driver cone, `cloth_bake.py`)

### Motion (all clips used the baked cloth; this is why the owner rejected them)

| Outfit | Clip | Defect (picture) |
|---|---|---|
| magic | Walking | front of the skirt splits open to the waistband; bare thigh and white underwear show in every front frame; the cloth bunches into a ball at one hip; the back opens at the hip (hole under the waistband) (`whim9_magic_Walking.png` all columns, rows 1-3) |
| magic | Run_03 | same: open front, underwear, bunched lumps at the hip, hem hikes above the knee on the lifted leg (`whim9_magic_Run_03.png`, `whim9_all_Run_03.png` rows 1-3 col 1-2) |
| magic | Roll_Dodge | skirt split at the front and side, thighs bare to the hip, underwear in the crouch (`whim9_all_Roll_Dodge.png` rows 1-3 col 1-2) |
| fancy3 | Walking | same as magic: front open, underwear, rolled-up lump at one hip, hem lifted above the knee, hole at the back hip (`whim9_fancy3_Walking.png`) |
| fancy3 | Run_03 | front open to the waist on the lifted leg, underwear, bunched lump at the hip and the back of the knee (`whim9_fancy3_Run_03.png`) |
| fancy3 | Roll_Dodge | left side split to the waist, underwear (`whim9_all_Roll_Dodge.png` rows 1-3 col 3-4) |
| brothel | Walking / Run_03 | the short skirt lifts at the front and side; underwear shows in most front frames; hole at the hip in back views; ruffles crumpled into lumps (`whim9_brothel_Walking.png`, `whim9_brothel_Run_03.png`) |
| brothel | Roll_Dodge | skirt flips up, underwear (`whim9_all_Roll_Dodge.png` rows 4-6 col 1-2) |
| farmer | Walking / Run_03 | the apron's lower part is torn into ragged pieces and crumpled (not stiff leather); white underwear shows at the hips in front; rear panel bunched (`whim9_farmer_Walking.png`, `whim9_farmer_Run_03.png`) |
| farmer | Roll_Dodge | apron hikes up, underwear in front (`whim9_all_Roll_Dodge.png` rows 4-6 col 3-4) |

Cause: the dynamic cloth carries history (inertia, collisions resolved against a moving thigh) on a coarse cone pinned
at the top rows; the leg collision pushes the cone up and sideways, the pin pulls it back, and the cloth folds into a
lump at the hip. The detail skirt bound to that cone shows every fold as a tear. More pinning made it hike up,
less pinning opened holes (round 9 note in `handoff_cloth.md`).

### Rest pose (`whim9_all_REST.png`, crops)

| Outfit | Defect |
|---|---|
| farmer | the apron has NO shoulder straps (only frayed stubs at the bib's top corners); the body's bra straps carry it. A hole in the apron front over the right thigh shows skin (`whim9_farmer_REST.png` front). Hammer and tongs are present but read as dark bars at the sides. Bra side shows between the bib and the back (a blacksmith apron is open at the back; the bra is the body) |
| magic | rest OK: waistband at the hips, necklace a smooth loop, rings on the ring fingers, hat tilted back. The body's bra is the outfit's top (the design has none) |
| brothel | the body's white bra band shows on the back above the top's back panel |
| fancy3 | the corset's bottom frill stands off the body at the front in side view (about 2-3 cm); the corset is strapless, the body's bra straps show (body) |

## 2. Plan (round 10)

Chosen: **(b) hybrid without simulation: a kinematic driver cone.** The cloth_bake machinery (driver cone round the
legs, bind of the detailed piece to it, npz frames read by `anim_test --cloth` and by the sprite batch) is kept, but the
Blender Cloth simulation is replaced by a per-frame geometric solve (`cloth_bake.py --solver=kin`):

1. the cone is skinned like the approved f_mage robe (hips + both thighs by side, `leg_max`, `centre_width`, `centre_keep`):
   the hem stays near the ankles and the waistband on the hips, the cloth stretches between the legs;
2. where a leg would come through, the cone is pushed OUT along its own radial direction (a ray from outside the skirt
   onto the posed legs, never along the nearest-skin normal), plus a clearance; the push field is smoothed over the cone
   and re-imposed a few times, so the skirt drapes over the knee like a tent and falls to the hem; nothing is pulled up;
3. each frame is solved on its own (no history): no bunching, loops close by construction, the same frame always gives
   the same shape, and a whole clip takes seconds instead of 110-245 s;
4. the detailed skirt follows the cone through the existing bind (layers, ruffles and lining keep their offsets).

Why not the others: (a) skin weights alone cannot stop a forward thigh going through the front of a closed skirt (the
previous agent measured it; the mage robe hides it because it is open, with boots and trousers under it); (c) any cloth
solver carries history and was tuned 9 rounds without a clean frame. (d) The farmer apron uses the same kinematic cone with
stiffer smoothing (leather: the panel moves as a whole).

## 3. Result (round 10, pictures `build/outfit_review/near/whim10_*`)

Method as planned: kin driver cone for all four (see `docs/plans/handoff_cloth.md`, round 10). Changes: `cloth_bake.py`
(kin solver, body-weight rows, skin pass, per-clip overrides, rest-relative and plate experiments), `cloth_rules.json`
(kin blocks), `fit_rules.json` + `fit_extras.py` + `fit_outfit.py` (farmer hole patch, shoulder straps and chest band;
brothel straps and band over the bra; brothel belt 1.4 cm clearance), `skin_rules.json` (brothel belt on body weights).
Backups: session scratchpad `*_before_opus`.

| outfit | Walking | Run_03 | Roll_Dodge | rest |
|---|---|---|---|---|
| magic | clean: hem at ankles, waistband on hips | covered; wide backward flare in side view | compact, covered; fit gate stretch FAIL at the tuck (frame 33) | OK |
| fancy3 | clean | covered; flare as magic | covered; dark gap at the back waist between corset and skirt in the forward bend | corset front frill still stands off ~2 cm |
| brothel | clean | small panty slivers under the buckle in 2 frames | short skirt shows the panties while upside down (frame 27-33) | straps and back band now cover the bra |
| farmer | covered, slightly bell-shaped | covered but bulky barrel shape; small skin spots at the belt line | compact | straps, band, hole patch added; tools still read as dark bars |

Gates: fit_gate_lite FAIL only on Roll_Dodge stretch_p995 (10-14 at frame 33, every outfit; push direction `normal`
folds tiny Meshy triangles; `radial`/`mix` pass the gate but flare and bare the panties); head_gate PASS (farmer, magic,
fancy3); qa_measure PASS; hair_check flags `pass: false` for loose_ponytail under hats (over 0-17 mm at rest, hair inside
the head in Run) as in earlier rounds; anim_test ANIM OK on all 16 sheets.
