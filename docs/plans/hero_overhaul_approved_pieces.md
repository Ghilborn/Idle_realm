# Approved outfit pieces: fitted and rigged status (2026-12-20)

Rebuilt from the owner's `Outfit pieces keep and label review.md` (Dec 18): every row marked **Keep = Yes**, nothing else. Companion to `docs/plans/hero_overhaul_dec20.md`.

Columns: **Model** is the layer name from the review; **Source piece** is the mesh in the source blends `art_src/characters/<sex>/working/outfit_<outfit>_{split,fit,rigged}.blend` (from `piece_manifest.json` where listed, else derived from the model name: derived ones are marked `?`). **Rigged** = the piece has skin weights in `outfit_<outfit>_skin.json`; this checks that the weights file lists the piece, not how it looks. **Rendered** = a 2x sprite sheet exists in `build/batch_2x/layers/`.

Status of looks (fit quality, animated frames) is NOT recorded anywhere I could check; only the owner's keep decision is.


## Female - Head

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Headwear | outfit_common_head | Headband |  | `meshy_f_common_head` | `f_head_common` | yes | no |
| Plate Headwear | outfit_plate_head | Platemail Helm | Match Ore Colors | `meshy_f_plate_head` | `f_head_plate` | yes | yes |
| Chainmail Headwear | outfit_chainmail_head | Chainmail Helm | Match Ore Colors | `meshy_f_chainmail_head` | `f_head_chainmail` | yes | no |
| Leather Headwear | outfit_leather_head | Leather Helm | Match Leather Colors | `meshy_f_leather_head` | `f_head_leather` | yes | no |
| Mage’s Headwear | outfit_mage_head | Mage Hood |  | `meshy_f_mage_head` | `f_head_mage` | yes | no |
| Noble Headwear | outfit_fancy_head | Noble Veil |  | `meshy_f_fancy_head` | `f_head_fancy` | yes | no |
| Courtly Headwear | outfit_fancy2_head | Tiara | Gold, Silver | `meshy_f_fancy2_head` | `f_head_fancy2` | yes | no |
| Wanderer’s Headwear | outfit_gypsy_head | Headscarf | Desert Colors | `meshy_f_gypsy_head` | `f_head_gypsy` | yes | no |
| Desert Headwear | outfit_desert_head | Sand Scarf | Desert Colors | `meshy_f_desert_head` | `f_head_desert` | yes | no |
| Farmer’s Headwear | outfit_farmer_head | Farmer Hat | Straw Yellow | `meshy_f_farmer_head` | `f_head_farmer` | yes | no |
| Ragged Headwear | outfit_beggar_head | Beggar Hood |  | `meshy_f_beggar_head` | `f_head_beggar` | yes | no |
| Mystic Headwear | outfit_magic_head | Sorceress Hat | Blue, Red, Black | `meshy_f_magic_head` | `f_head_magic` | yes | no |

## Female - Chest

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Top | outfit_common_chest | Blouse |  | `meshy_f_common_chest` | `f_chest_common` | yes | no |
| Plate Top | outfit_plate_chest | Platemail Tunic | Match Ore Colors | `meshy_f_plate_chest` | `f_chest_plate` | yes | yes |
| Chainmail Top | outfit_chainmail_chest | Chainmail Tunic | Match Ore Colors | `meshy_f_chainmail_chest` | `f_chest_chainmail` | yes | no |
| Leather Top | outfit_leather_chest | Leather Tunic | Match Leather Colors | `meshy_f_leather_chest` | `f_chest_leather` | yes | no |
| Mage’s Top | outfit_mage_chest | Mage Blouse |  | `meshy_f_mage_chest` | `f_chest_mage` | yes | no |
| Noble Top | outfit_fancy_chest | Noble Blouse |  | `meshy_f_fancy_chest` | `f_chest_fancy` | yes | no |
| Courtly Top | outfit_fancy2_chest | Fancy Blouse |  | `meshy_f_fancy2_chest` | `f_chest_fancy2` | yes | no |
| Dancer’s Top | outfit_fancy3_chest | Corset |  | `meshy_f_fancy3_chest` | `f_chest_fancy3` | yes | no |
| Wanderer’s Top | outfit_gypsy_chest | Caravanner Blouse | Desert Colors | `meshy_f_gypsy_chest` | `f_chest_gypsy` | yes | no |
| Desert Top | outfit_desert_chest | Sandswept Tunic | Desert Colors | `meshy_f_desert_chest` | `f_chest_desert` | yes | no |
| Tailor’s Top | outfit_tailor_chest | Tailor Blouse |  | `meshy_f_tailor_chest` | `f_chest_tailor` | yes | no |
| Alchemist’s Top | outfit_alchemist_chest | Alchemist Blouse |  | `meshy_f_alchemist_chest` | `f_chest_alchemist` | yes | no |
| Velvet Top | outfit_brothel_chest | Dancer Blouse |  | `meshy_f_brothel_chest` | `f_chest_brothel` | yes | no |

## Female - Legs

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Legwear | outfit_common_legs | Pants |  | `meshy_f_common_legs` | `f_legs_common` ? | yes | no |
| Plate Legwear | outfit_plate_legs | Platemail Legs | Match Ore Colors | `meshy_f_plate_legs` | `f_legs_plate` | yes | yes |
| Chainmail Legwear | outfit_chainmail_legs | Chainmail Legs | Match Ore Colors | `meshy_f_chainmail_legs` | `f_legs_chainmail` | yes | no |
| Leather Legwear | outfit_leather_legs | Leather Leggings | Match Leather Colors | `meshy_f_leather_legs` | `f_legs_blacksmith` | yes | no |
| Mage’s Legwear | outfit_mage_legs | Mage Skirt |  | `meshy_f_mage_legs` | `f_legs_mage` | yes | no |
| Dancer’s Legwear | outfit_fancy3_legs | Fancy Skirt |  | `meshy_f_fancy3_legs` | `f_legs_fancy3` | yes | no |
| Velvet Legwear | outfit_brothel_legs | Dancer Skirt |  | `meshy_f_brothel_legs` | `f_legs_brothel` | yes | no |
| Mystic Legwear | outfit_magic_legs | Noble Skirt |  | `meshy_f_magic_legs` | `f_legs_magic` | yes | no |

## Female - Waist

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Belt | outfit_common_waist | Belt |  | `meshy_f_common_waist` | `f_waist_brothel` | yes | no |
| Plate Belt | outfit_plate_waist | Platemail Girdle | Match Ore Colors | `meshy_f_plate_waist` | `f_waist_plate` | yes | yes |
| Chainmail Belt | outfit_chainmail_waist | Chainmail Girdle | Match Ore Colors | `meshy_f_chainmail_waist` | `f_waist_chainmail` | yes | no |
| Leather Belt | outfit_leather_waist | Leather Belt | Match Leather Colors | `meshy_f_leather_waist` | `f_waist_leather` | yes | no |
| Mage’s Belt | outfit_mage_waist | Mage Belt |  | `meshy_f_mage_waist` | `f_waist_mage` | yes | no |
| Noble Belt | outfit_fancy_waist | Noble Sash |  | `meshy_f_fancy_waist` | `f_waist_fancy` | yes | no |
| Wanderer’s Belt | outfit_gypsy_waist | Caravanner Sash | Desert Colors | `meshy_f_gypsy_waist` | `f_waist_gypsy` | yes | no |
| Tailor’s Belt | outfit_tailor_waist | Tailor Belt | Do Not Change Hue | `meshy_f_tailor_waist` | `f_waist_tailor` | yes | no |
| Farmer’s Belt | outfit_farmer_waist | Blacksmith Apron | Do Not Change Hue | `meshy_f_farmer_waist` | `f_waist_farmer` | yes | no |

## Female - Hands

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Gloves | outfit_common_hands | Gloves |  | `meshy_f_common_hands` | `f_hands_fancy.L/.R` | yes | no |
| Plate Gloves | outfit_plate_hands | Platemail Gloves | Match Ore Colors | `meshy_f_plate_hands` | `f_hands_plate.L/.R` | yes | yes |
| Leather Gloves | outfit_leather_hands | Leather Gloves | Match Leather Colors | `meshy_f_leather_hands` | `f_hands_common.L/.R` | yes | no |
| Chainmail Gloves | outfit_chainmail_hands | Chainmail Gloves | Match Ore Colors | `meshy_f_plate_hands` | `f_hands_plate.L/.R` | yes | yes |

## Female - Feet

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Shoes | outfit_common_feet | Boots |  | `meshy_f_common_feet` | `f_feet_alchemist.L/.R` | yes | no |
| Plate Shoes | outfit_plate_feet | Platemail Boots | Match Ore Colors | `meshy_f_plate_feet` | `f_feet_plate.L/.R` | yes | yes |
| Chainmail Shoes | outfit_chainmail_feet | Chainmail Boots | Match Ore Colors | `meshy_f_plate_feet` | `f_feet_plate.L/.R` | yes | yes |
| Leather Shoes | outfit_leather_feet | Leather Boots | Match Leather Colors | `meshy_f_leather_feet` | `f_feet_leather.L/.R` | yes | no |
| Mage’s Shoes | outfit_mage_feet | Mage Boots |  | `meshy_f_mage_feet` | `f_feet_mage.L/.R` | yes | no |
| Dancer’s Shoes | outfit_fancy3_feet | Sandals |  | `meshy_f_fancy3_feet` | `f_feet_fancy3.L/.R` | yes | no |
| Velvet Shoes | outfit_brothel_feet | Shoes |  | `meshy_f_brothel_feet` | `f_feet_brothel.L/.R` | yes | no |

## Female - Ring

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Ring | ring | Ring | Gold, Silver | `meshy_f_magic_ring` | `f_ring_magic.L/.R` | yes | no |

## Female - Neck / trinket (amulet)

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Amulet | amulet | Amulet |  | `meshy_f_magic_neck` | `f_neck_magic` | yes | no |

## Male - Head

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Plate Headwear | outfit_plate_head | Platemail Helm | Match Ore Colors | `meshy_m_plate_head` | `m_head_plate` | yes | no |
| Chainmail Headwear | outfit_chainmail_head | Chainmail Helm | Match Ore Colors | `meshy_m_chainmail_head` | `m_head_chainmail` | yes | no |
| Leather Headwear | outfit_leather_head | Leather Helm | Match Leather Colors | `meshy_m_leather_head` | `m_head_leather` | yes | no |
| Mage’s Headwear | outfit_mage_head | Mage Hood |  | `meshy_m_mage_head` | `m_head_mage` | yes | no |
| Noble Headwear | outfit_fancy_head | Noble Hat |  | `meshy_m_fancy_head` | `m_head_fancy` | yes | no |
| Wanderer’s Headwear | outfit_gypsy_head | Caravanner Hat |  | `meshy_m_gypsy_head` | `m_head_gypsy` | yes | no |
| Desert Headwear | outfit_desert_head | Sand Scarf |  | `meshy_m_desert_head` | `m_head_desert` | yes | no |
| Farmer’s Headwear | outfit_farmer_head | Farmer Hat |  | `meshy_m_farmer_head` | `m_head_farmer` | yes | no |
| Mystic Headwear | outfit_magic_head | Wizard Hat |  | `meshy_m_magic_head` | `m_head_magic` | yes | no |

## Male - Chest

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Top | outfit_common_chest | Shirt |  | `meshy_m_common_chest` | `m_chest_common` | yes | no |
| Plate Top | outfit_plate_chest | Platemail Tunic | Match Ore Colors | `meshy_m_plate_chest` | `m_chest_plate` | yes | no |
| Chainmail Top | outfit_chainmail_chest | Chainmail Tunic | Match Ore Colors | `meshy_m_chainmail_chest` | `m_chest_chainmail` | yes | no |
| Leather Top | outfit_leather_chest | Leather Tunic | Match Leather Colors | `meshy_m_leather_chest` | `m_chest_leather` | yes | no |
| Mage’s Top | outfit_mage_chest | Mage Robe |  | `meshy_m_mage_chest` | `m_chest_mage` | yes | no |
| Noble Top | outfit_fancy_chest | Noble Shirt |  | `meshy_m_fancy_chest` | `m_chest_fancy` | yes | no |
| Courtly Top | outfit_fancy2_chest | Fancy Shirt |  | `meshy_m_fancy2_chest` | `m_chest_fancy2` | yes | no |
| Wanderer’s Top | outfit_gypsy_chest | Caravanner Shirt |  | `meshy_m_gypsy_chest` | `m_chest_gypsy` | yes | no |
| Desert Top | outfit_desert_chest | Sandswept Tunic |  | `meshy_m_desert_chest` | `m_chest_desert` | yes | no |
| Tailor’s Top | outfit_tailor_chest | Tailor Shirt |  | `meshy_m_tailor_chest` | `m_chest_tailor` | yes | no |
| Alchemist’s Top | outfit_alchemist_chest | Alchemist Shirt |  | `meshy_m_alchemist_chest` | `m_chest_alchemist` | yes | no |
| Smith’s Top | outfit_blacksmith_chest | Blacksmith Shirt |  | `meshy_m_blacksmith_chest` | `m_chest_blacksmith` | yes | no |

## Male - Legs

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Legwear | outfit_common_legs | Pants |  | `meshy_m_common_legs` | `m_legs_blacksmith` | yes | no |
| Plate Legwear | outfit_plate_legs | Platemail Legs |  | `meshy_m_plate_legs` | `m_legs_plate` | yes | no |
| Leather Legwear | outfit_leather_legs | Leather Legs | Chainmail Legs (Match Ore Colors) | `meshy_m_leather_legs` | `m_legs_alchemist` | yes | no |
| Mage’s Legwear | outfit_mage_legs | Mage Robe Bottoms |  | `meshy_m_mage_legs` | `m_legs_mage` | yes | no |
| Courtly Legwear | outfit_fancy2_legs | Noble Pants |  | `meshy_m_fancy2_legs` | `m_legs_fancy2` | yes | no |
| Wanderer’s Legwear | outfit_gypsy_legs | Caravanner Pants |  | `meshy_m_gypsy_legs` | `m_legs_gypsy` | yes | no |
| Desert Legwear | outfit_desert_legs | Sandswept Pants |  | `meshy_m_desert_legs` | `m_legs_desert` | yes | no |

## Male - Waist

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Belt | outfit_common_waist | Belt |  | `meshy_m_common_waist` | `m_waist_fancy` | yes | no |
| Plate Belt | outfit_plate_waist | Platemail Girdle | Match Ore Colors | `meshy_m_plate_waist` | `m_waist_plate` | yes | no |
| Chainmail Belt | outfit_chainmail_waist | Chainmail Girdle | Match Ore Colors | `meshy_m_plate_waist` | `m_waist_plate` | yes | no |
| Leather Belt | outfit_leather_waist | Leather Belt | Match Leather Colors | `meshy_m_leather_waist` | `m_waist_leather` | yes | no |
| Courtly Belt | outfit_fancy2_waist | Noble Sash |  | `meshy_m_fancy2_waist` | `m_waist_fancy2` | yes | no |
| Tailor’s Belt | outfit_tailor_waist | Tailor Belt |  | `meshy_m_tailor_waist` | `m_waist_tailor` | yes | no |
| Blacksmith Apron | outfit_blacksmith_waist | Blacksmith Apron | Do Not Change Hue | `meshy_m_blacksmith_waist` | `m_waist_blacksmith` ? | yes | no |

## Male - Hands

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Gloves | outfit_common_hands | Gloves |  | `meshy_m_common_hands` | `m_hands_fancy2.L/.R` | yes | no |
| Plate Gloves | outfit_plate_hands | Platemail Gloves | Match Ore Colors | `meshy_m_plate_hands` | `m_hands_plate.L/.R` | yes | no |
| Chainmail Gloves | outfit_chainmail_hands | Chainmail Gloves | Match Ore Colors | `meshy_m_plate_hands` | `m_hands_plate.L/.R` | yes | no |
| Leather Gloves | outfit_leather_hands | Leather Gloves | Match Leather Colors | `meshy_m_leather_hands` | `m_hands_leather.L/.R` | yes | no |

## Male - Feet

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Commoner’s Shoes | outfit_common_feet | Boots |  | `meshy_m_common_feet` | `m_feet_alchemist.L/.R` | yes | no |
| Plate Shoes | outfit_plate_feet | Platemail Boots | Match Ore Colors | `meshy_m_plate_feet` | `m_feet_plate.L/.R` | yes | no |
| Chainmail Shoes | outfit_chainmail_feet | Chainmail Boots | Match Ore Colors | `meshy_m_plate_feet` | `m_feet_plate.L/.R` | yes | no |
| Leather Shoes | outfit_leather_feet | Leather Boots | Match Leather Colors | `meshy_m_leather_feet` | `m_feet_common.L/.R` | yes | no |
| Mage’s Shoes | outfit_mage_feet | Mage Boots |  | `meshy_m_mage_feet` | `m_feet_mage.L/.R` | yes | no |
| Dancer’s Shoes | outfit_fancy3_feet | Sandals |  | `meshy_m_fancy3_feet` | `m_feet_fancy3.L/.R` | yes | no |
| Velvet Shoes | outfit_brothel_feet | Shoes |  | `meshy_m_brothel_feet` | `m_feet_brothel.L/.R` | yes | no |

## Male - Ring

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Ring | ring | Ring | Gold, Silver | `meshy_m_magic_ring` | `m_ring_magic.L/.R` | yes | no |

## Male - Neck / trinket (amulet)

| Piece | Item id | Label | Hue rule | Model | Source piece | Rigged | Rendered |
|---|---|---|---|---|---|---|---|
| Amulet | amulet | Amulet |  | `meshy_m_magic_neck` | `m_neck_magic` | yes | no |

Total Keep=Yes rows: 103.

