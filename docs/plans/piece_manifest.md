# Kept pieces: manifest (2026-12-15)

Data: `docs/plans/piece_manifest.json` (per sex, per slot: game name, source outfit + piece, rigged yes/no, flags). Layer name: `meshy_<f|m>_<game>_<slot>`. All 100 kept source pieces exist in the rigged blends (none missing).

## Totals

| | Female | Male |
|---|---|---|
| piece layers | 55 (feet 6, legs 8, chest 13, waist 10, hands 3, head 13, neck 1, ring 1) | 45 (feet 6, legs 7, chest 12, waist 5, hands 3, head 10, neck 1, ring 1) |
| hair layers (styles x head pieces that show hair + bare) | 11 | 48 (6 styles x 8) |
| + body, arms | 2 | 2 |
| source outfits to voxelise | 17 | 17 (+ 41 hair-only runs) |
| poses (A+B+D, 5 classes) | 112 per shared layer (legs, feet, waist, hair, body), 272 per class layer (chest, hands, head, neck, ring, arms) | same |
| machine time, 1 lane | planner 16 h (about 14 h by the model) | planner 40 h (about 34 h) |
| wall time, 3 lanes | about 5.5-6 h | about 13-14 h |
| APK, batch now (1h class only) | about 35 MB | about 42 MB |
| APK, all 5 classes | about 51 MB | about 56 MB |

Assumptions: vox 13 s per pose for the body + 1.2 s per extra layer (measured 14.4 s with body + legs; 23 s for a whole outfit); render 2 s per layer-pose + 40 s per Blender start (small runs measured 0.5-1.6 s); APK from the handover's measured KB per layer-pose x 0.56 (WebP 0.75, 192 px); neck, ring and arms sizes are guesses; weapons and the relaxed stands of the other classes are NOT included. Compare: handover full set (23 outfits, both sexes) about 140 MB; this set is about 106 MB with 5 classes.

## Mapping (game name <- source outfit)

Female: feet plate, leather, mage, common<-alchemist (+brothel, fancy3). legs leather<-blacksmith, mage, plate, chainmail, fancy (+magic, brothel, fancy3 skirts). chest common, plate, mage, chainmail, fancy, fancy2, gypsy, leather, desert, tailor, alchemist (+brothel top, fancy3 corset). waist mage, tailor, gypsy, chainmail, fancy, leather, plate, desert (+farmer apron, common<-brothel belt). hands common<-fancy, plate, leather<-common. head all 10 (+farmer, magic, fancy3). neck/ring magic.

Male: feet plate, mage, leather<-common, common<-alchemist (+brothel, fancy3). legs common<-blacksmith, gypsy, desert, leather<-alchemist, plate, mage, fancy2. chest common, desert, leather, mage, alchemist, fancy, fancy2, chainmail, plate, blacksmith, tailor, gypsy. waist common<-fancy, fancy2, leather, plate, tailor (BC skipped). hands leather, plate, common<-fancy2. head leather, plate, mage, beggar, chainmail, desert, fancy, gypsy (+farmer, witch hat); there is no male common head. neck/ring magic.

## Decisions taken (defaults)
- New slots `neck` and `ring` (rings L+R as one layer drawn after hands).
- Brothel shoes/boots stay `brothel` in feet, because alchemist is already the new common feet.
- Brothel belt (f) is the new common waist (no other female common waist is kept).
- Farmer apron renders on skin weights only (round 13/14), the three skirts need their kin bake, which `sprite_vox.py` does NOT apply yet.
- Hair: one layer per style under each head piece the hair files list (`on`), plus a bare layer; chainmail/desert/plate (f) and chainmail/leather/plate (m) hide hair.
- Batch now: class 1h (female: stance from `grip_idle_1h`, run + slash from `grip_1h`) plus raw clips (walk, die, block, heavy, shoot, cast, sit). Male has no grip files: raw clips only.

## Open questions
1. Male waist "BC": not determinable (beggar, blacksmith or chainmail?). Skipped.
2. Which feet are "common": alchemist or brothel?
3. Male whimsical pieces are still being fitted by another agent: do not voxelise them yet (`--only=` leaves them out, or drop farmer/magic/brothel/fancy3 from the male manifest).
4. Cloth bake for the skirts in the sprite pass (see above).
5. Male hair cost (48 layers): fewer styles under hats?
6. Necklace/rings as own slots or folded into chest/hands.
