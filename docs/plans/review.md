# Review: Meshy voxel heroes in game (2026-12-16)

Everything below is captured in the live game (Godot, Mobile renderer, camera zoom 1.5, `--seed=7 --start=open`: an open meadow clearing with trees further off; HUD, NPCs and monsters hidden or absent). Outfit = the kept pieces that share one game name (`meshy_<f|m>_<outfit>_<slot>`), plus the matching hair layer (`hair_<style>_on_<outfit>` when the outfit has a head piece that shows hair, no hair when the head piece hides it, the bare hair layer when there is no head piece: female `loose_ponytail`, male `short`). Slots with no piece are the bare body / arms (underwear shows). No weapon is drawn. Layer order: body, feet, legs, arms, chest, neck, waist, hair, hands, ring, head (neck/ring position is my assumption). Class 1h animations only.

* Run GIFs: 16 frames, one run cycle (`run_se`), the hero really moves, ground scrolls; crop 360x480. Fronts: stance facing the camera (`stance_s`), upscaled 2x.
* Colours of the outfit pictures are the raw Meshy texture colours (the hero's skin/hair tint is switched off for the capture).
* Regenerate: `python tools/review/make_review.py plan`, run `build/review/run.sh <f|m> <outfits|mix>` (4 Godot runs), `python tools/review/make_review.py assemble`, `... md`.

## Female outfits

Contact sheet of all fronts:

![Female fronts](../../build/review/contact_f.png)

| outfit | run | front | slots worn | slots bare (missing) | hair layer |
|---|---|---|---|---|---|
| `alchemist` | <img src="../../build/review/gif/f_alchemist.gif" width="200"> | <img src="../../build/review/front/f_alchemist.png" width="200"> | chest | feet, legs, waist, hands, head | `hair_loose_ponytail` |
| `beggar` | <img src="../../build/review/gif/f_beggar.gif" width="200"> | <img src="../../build/review/front/f_beggar.png" width="200"> | head | feet, legs, chest, waist, hands | `hair_loose_ponytail_on_beggar` |
| `brothel` | <img src="../../build/review/gif/f_brothel.gif" width="200"> | <img src="../../build/review/front/f_brothel.png" width="200"> | chest, feet, legs | waist, hands, head | `hair_loose_ponytail` |
| `chainmail` | <img src="../../build/review/gif/f_chainmail.gif" width="200"> | <img src="../../build/review/front/f_chainmail.png" width="200"> | chest, head, legs, waist | feet, hands | `none (head piece hides hair)` |
| `common` | <img src="../../build/review/gif/f_common.gif" width="200"> | <img src="../../build/review/front/f_common.png" width="200"> | chest, feet, hands, head, legs, waist | - | `hair_loose_ponytail_on_common` |
| `desert` | <img src="../../build/review/gif/f_desert.gif" width="200"> | <img src="../../build/review/front/f_desert.png" width="200"> | chest, head, waist | feet, legs, hands | `none (head piece hides hair)` |
| `fancy2` | <img src="../../build/review/gif/f_fancy2.gif" width="200"> | <img src="../../build/review/front/f_fancy2.png" width="200"> | chest, head | feet, legs, waist, hands | `hair_loose_ponytail_on_fancy2` |
| `fancy3` | <img src="../../build/review/gif/f_fancy3.gif" width="200"> | <img src="../../build/review/front/f_fancy3.png" width="200"> | chest, feet, head, legs | waist, hands | `hair_loose_ponytail_on_fancy3` |
| `fancy` | <img src="../../build/review/gif/f_fancy.gif" width="200"> | <img src="../../build/review/front/f_fancy.png" width="200"> | chest, head, legs, waist | feet, hands | `hair_loose_ponytail_on_fancy` |
| `farmer` | <img src="../../build/review/gif/f_farmer.gif" width="200"> | <img src="../../build/review/front/f_farmer.png" width="200"> | head, waist | feet, legs, chest, hands | `hair_loose_ponytail_on_farmer` |
| `gypsy` | <img src="../../build/review/gif/f_gypsy.gif" width="200"> | <img src="../../build/review/front/f_gypsy.png" width="200"> | chest, head, waist | feet, legs, hands | `hair_loose_ponytail_on_gypsy` |
| `leather` | <img src="../../build/review/gif/f_leather.gif" width="200"> | <img src="../../build/review/front/f_leather.png" width="200"> | chest, feet, hands, head, legs, waist | - | `hair_loose_ponytail_on_leather` |
| `mage` | <img src="../../build/review/gif/f_mage.gif" width="200"> | <img src="../../build/review/front/f_mage.png" width="200"> | chest, feet, head, legs, waist | hands | `hair_loose_ponytail_on_mage` |
| `magic` | <img src="../../build/review/gif/f_magic.gif" width="200"> | <img src="../../build/review/front/f_magic.png" width="200"> | head, legs, neck, ring | feet, chest, waist, hands | `hair_loose_ponytail_on_magic` |
| `plate` | <img src="../../build/review/gif/f_plate.gif" width="200"> | <img src="../../build/review/front/f_plate.png" width="200"> | chest, feet, hands, head, legs, waist | - | `none (head piece hides hair)` |
| `tailor` | <img src="../../build/review/gif/f_tailor.gif" width="200"> | <img src="../../build/review/front/f_tailor.png" width="200"> | chest, waist | feet, legs, hands, head | `hair_loose_ponytail` |

## Male outfits

Contact sheet of all fronts:

![Male fronts](../../build/review/contact_m.png)

| outfit | run | front | slots worn | slots bare (missing) | hair layer |
|---|---|---|---|---|---|
| `alchemist` | <img src="../../build/review/gif/m_alchemist.gif" width="200"> | <img src="../../build/review/front/m_alchemist.png" width="200"> | chest | feet, legs, waist, hands, head | `hair_short` |
| `beggar` | <img src="../../build/review/gif/m_beggar.gif" width="200"> | <img src="../../build/review/front/m_beggar.png" width="200"> | head | feet, legs, chest, waist, hands | `hair_short_on_beggar` |
| `blacksmith` | <img src="../../build/review/gif/m_blacksmith.gif" width="200"> | <img src="../../build/review/front/m_blacksmith.png" width="200"> | chest | feet, legs, waist, hands, head | `hair_short` |
| `brothel` | <img src="../../build/review/gif/m_brothel.gif" width="200"> | <img src="../../build/review/front/m_brothel.png" width="200"> | feet | legs, chest, waist, hands, head | `hair_short` |
| `chainmail` | <img src="../../build/review/gif/m_chainmail.gif" width="200"> | <img src="../../build/review/front/m_chainmail.png" width="200"> | chest, head | feet, legs, waist, hands | `none (head piece hides hair)` |
| `common` | <img src="../../build/review/gif/m_common.gif" width="200"> | <img src="../../build/review/front/m_common.png" width="200"> | chest, feet, hands, legs, waist | head | `hair_short` |
| `desert` | <img src="../../build/review/gif/m_desert.gif" width="200"> | <img src="../../build/review/front/m_desert.png" width="200"> | chest, head, legs | feet, waist, hands | `hair_short_on_desert` |
| `fancy2` | <img src="../../build/review/gif/m_fancy2.gif" width="200"> | <img src="../../build/review/front/m_fancy2.png" width="200"> | chest, legs, waist | feet, hands, head | `hair_short` |
| `fancy3` | <img src="../../build/review/gif/m_fancy3.gif" width="200"> | <img src="../../build/review/front/m_fancy3.png" width="200"> | feet | legs, chest, waist, hands, head | `hair_short` |
| `fancy` | <img src="../../build/review/gif/m_fancy.gif" width="200"> | <img src="../../build/review/front/m_fancy.png" width="200"> | chest, head | feet, legs, waist, hands | `hair_short_on_fancy` |
| `farmer` | <img src="../../build/review/gif/m_farmer.gif" width="200"> | <img src="../../build/review/front/m_farmer.png" width="200"> | head | feet, legs, chest, waist, hands | `hair_short_on_farmer` |
| `gypsy` | <img src="../../build/review/gif/m_gypsy.gif" width="200"> | <img src="../../build/review/front/m_gypsy.png" width="200"> | chest, head, legs | feet, waist, hands | `hair_short_on_gypsy` |
| `leather` | <img src="../../build/review/gif/m_leather.gif" width="200"> | <img src="../../build/review/front/m_leather.png" width="200"> | chest, feet, hands, head, legs, waist | - | `none (head piece hides hair)` |
| `mage` | <img src="../../build/review/gif/m_mage.gif" width="200"> | <img src="../../build/review/front/m_mage.png" width="200"> | chest, feet, head, legs | waist, hands | `hair_short_on_mage` |
| `magic` | <img src="../../build/review/gif/m_magic.gif" width="200"> | <img src="../../build/review/front/m_magic.png" width="200"> | head, neck, ring | feet, legs, chest, waist, hands | `hair_short_on_magic` |
| `plate` | <img src="../../build/review/gif/m_plate.gif" width="200"> | <img src="../../build/review/front/m_plate.png" width="200"> | chest, feet, hands, head, legs, waist | - | `none (head piece hides hair)` |
| `tailor` | <img src="../../build/review/gif/m_tailor.gif" width="200"> | <img src="../../build/review/front/m_tailor.png" width="200"> | chest, waist | feet, legs, hands, head | `hair_short` |

## Mix and match (random pieces, random hues, seed 20261216)

Each slot gets a random piece from all pieces of that sex on disk (chest and legs always, the others with 85% chance, neck/ring 50%); the hair follows the head piece. Hues are baked per piece into recoloured copies of the sheets (`build/review/layers/rvt__*`, source art untouched) with the same formula as `shaders/ore_tint.gdshader`: marker 254 main dye, 253 second dye, 252 leather, 247 hair; unmarked (alpha 255) voxels keep their texture colour, which gives the speckle. The game's own tint is one set of zones for the whole figure, so per-piece hues needed this offline step.

### Female

**f_mix1**

![f_mix1](../../build/review/mix/f_mix1.png)

Pieces: `common_feet` (main=#8c69ce, 2nd=#e470fe, leather=#663a66); `plate_legs` (main=#61efe2, 2nd=#57a4c4, leather=#8f774a); `plate_chest` (main=#b33952, 2nd=#d390aa, leather=#593573); `magic_neck` (main=#9f69db, 2nd=#8f7dc5, leather=#979d38); `mage_waist` (main=#61ecbf, 2nd=#72a99d, leather=#7c814f); `hair_loose_ponytail_on_mage` (hair=#178029); `leather_hands` (main=#5ded3a, 2nd=#70a77c, leather=#788544); `mage_head` (main=#8f1e61, 2nd=#a56b86, leather=#4080b1). Bare: ring.

**f_mix2**

![f_mix2](../../build/review/mix/f_mix2.png)

Pieces: `mage_feet` (main=#9db049, 2nd=#d4b15d, leather=#81a761); `mage_legs` (main=#8049d6, 2nd=#f396f9, leather=#41796c); `leather_chest` (main=#8d3a53, 2nd=#cb75a1, leather=#91a64a); `fancy_waist` (main=#30a6d4, 2nd=#4cceb8, leather=#2e7c6f); `hair_loose_ponytail_on_mage` (hair=#458171); `plate_hands` (main=#6fae67, 2nd=#81f55d, leather=#7b3e79); `magic_ring` (main=#5945d4, 2nd=#3e71d6, leather=#a6b036); `mage_head` (main=#cd655f, 2nd=#cd8849, leather=#947f37). Bare: neck.

**f_mix3**

![f_mix3](../../build/review/mix/f_mix3.png)

Pieces: `fancy3_feet` (main=#9e8664, 2nd=#a77b64, leather=#61683a); `leather_legs` (main=#9f453b, 2nd=#e0489a, leather=#4b5c3c); `gypsy_chest` (main=#68aa26, 2nd=#aea051, leather=#853795); `leather_waist` (main=#93493e, 2nd=#b7826a, leather=#6b4043); `hair_loose_ponytail_on_farmer` (hair=#9c116f); `leather_hands` (main=#65cc87, 2nd=#78f540, leather=#619e45); `magic_ring` (main=#4a46e8, 2nd=#b170f5, leather=#af4e92); `farmer_head` (main=#4bb648, 2nd=#95f9a8, leather=#93328c). Bare: neck.

**f_mix4**

![f_mix4](../../build/review/mix/f_mix4.png)

Pieces: `fancy3_legs` (main=#eb674c, 2nd=#ea3c5a, leather=#b25064); `alchemist_chest` (main=#62a885, 2nd=#5faf75, leather=#5b2555); `plate_waist` (main=#6fcfbf, 2nd=#9cf6da, leather=#488fac); `hair_loose_ponytail_on_magic` (hair=#426cd7); `common_hands` (main=#6f3aaa, 2nd=#bb80bb, leather=#522a6e); `magic_ring` (main=#32a47c, 2nd=#6ab9e1, leather=#6e4177); `magic_head` (main=#dc63a6, 2nd=#9f2da7, leather=#7d373d). Bare: feet, neck.

**f_mix5**

![f_mix5](../../build/review/mix/f_mix5.png)

Pieces: `mage_feet` (main=#6fcdd5, 2nd=#3bd089, leather=#48694a); `fancy_legs` (main=#52a7c3, 2nd=#36419b, leather=#b19636); `plate_chest` (main=#9b5ed1, 2nd=#7283dd, leather=#505075); `mage_waist` (main=#9d5338, 2nd=#c57b92, leather=#939c5e); `hair_loose_ponytail_on_leather` (hair=#6d56a5); `leather_hands` (main=#6ddec4, 2nd=#8cebd2, leather=#3b5f60); `leather_head` (main=#cc45de, 2nd=#bb3280, leather=#385eae). Bare: neck, ring.

### Male

**m_mix1**

![m_mix1](../../build/review/mix/m_mix1.png)

Pieces: `desert_legs` (main=#8d71af, 2nd=#8d4da6, leather=#8272ab); `plate_chest` (main=#ddd16e, 2nd=#e7a999, leather=#377a2f); `plate_waist` (main=#2f3fd1, 2nd=#8ba8d9, leather=#425d26); `hair_short_on_magic` (hair=#3bbf20); `leather_hands` (main=#88ea39, 2nd=#a2d859, leather=#6a497d); `magic_head` (main=#5b8da6, 2nd=#68f4eb, leather=#567c70). Bare: feet, neck, ring.

**m_mix2**

![m_mix2](../../build/review/mix/m_mix2.png)

Pieces: `brothel_feet` (main=#5885e4, 2nd=#73eaf3, leather=#b15739); `desert_legs` (main=#6c9c1f, 2nd=#89de7d, leather=#4081a7); `desert_chest` (main=#cb977b, 2nd=#ae7e5d, leather=#654da6); `magic_neck` (main=#5ac172, 2nd=#8bf899, leather=#723b6e); `plate_waist` (main=#779251, 2nd=#86a74e, leather=#7f51a6); `hair_long_on_desert` (hair=#615cca); `leather_hands` (main=#71c0bf, 2nd=#55c0b0, leather=#323681); `desert_head` (main=#deb85f, 2nd=#b6d445, leather=#7b578c). Bare: ring.

**m_mix3**

![m_mix3](../../build/review/mix/m_mix3.png)

Pieces: `common_legs` (main=#629780, 2nd=#60c0a6, leather=#507c79); `chainmail_chest` (main=#61c52d, 2nd=#6eba39, leather=#616b9b); `leather_waist` (main=#6233eb, 2nd=#9d81c0, leather=#65aea9); `hair_long_on_beggar` (hair=#4eca48); `leather_hands` (main=#9a4e99, 2nd=#b850a0, leather=#576f85); `beggar_head` (main=#90dce4, 2nd=#75d0e0, leather=#28773b). Bare: feet, neck, ring.

**m_mix4**

![m_mix4](../../build/review/mix/m_mix4.png)

Pieces: `plate_feet` (main=#42ee7e, 2nd=#79d0c1, leather=#9cad3b); `leather_legs` (main=#b72997, 2nd=#a449d0, leather=#55a86e); `alchemist_chest` (main=#6244bf, 2nd=#b93fdd, leather=#9e6857); `common_waist` (main=#8c8d4b, 2nd=#7ff24b, leather=#482368); `hair_long_on_gypsy` (hair=#3347ad); `leather_hands` (main=#5b2690, 2nd=#e28af0, leather=#9b8e6a); `gypsy_head` (main=#cf4fc3, 2nd=#ef43bf, leather=#654946). Bare: neck, ring.

**m_mix5**

![m_mix5](../../build/review/mix/m_mix5.png)

Pieces: `common_feet` (main=#5dda35, 2nd=#70b12f, leather=#59578b); `gypsy_legs` (main=#84dfaa, 2nd=#8fe7ca, leather=#7a5632); `gypsy_chest` (main=#4d9960, 2nd=#7b9f6c, leather=#216550); `plate_waist` (main=#9e934a, 2nd=#71c736, leather=#797c29); `common_hands` (main=#3ec55d, 2nd=#86e9ab, leather=#3a8e6c); `leather_head` (main=#69b243, 2nd=#b4d86b, leather=#5e601e). Bare: neck, ring.

