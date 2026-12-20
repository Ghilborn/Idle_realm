# Hue palettes (drafted 2026-12-18 for owner review)

Owner: "you can decide for now, I'll review and update later." Everything here is data: change a colour in `data/gear.json` `materials`, a palette list in `data/hue_palettes.json`, or a piece's `hues` in `data/gear.json` `outfit_pieces`.

How it works: a worn piece is `outfit_<outfit>_<slot>:<material>`, e.g. `outfit_plate_chest:copper_ore` or `outfit_gypsy_chest:desert_clay`. The material's `color` (shadow) and `color2` (highlight) tint the colour zone of the sheet. The Meshy sheets mark only three zones, shared by several slots (`tint_zones` in hue_palettes.json): **zone 254** = chest, else head; **zone 253** = legs; **zone 252** = waist, else hands, feet, ring, trinket. So two pieces of one zone (e.g. a gold helm over an iron tunic) show the first piece's colour; separate zones per piece need a re-render.

## Ore (Platemail and Chainmail pieces, 'Match Ore Colors')
Any metal in `materials` with a colour (13): Dull Copper #7e6a4c, Copper #b87333, Iron #6e6c6a, Silver #b4bcc6, Gilded #d9b13b, Valorite #2a4fb8, Verite #4f8a2e, Mithril #5f9cb4, Shadow #34343a, Platinum #e2d4aa, Adamantium #8e2424, Lava #7a0a00, Snow #a9c4e8.

## Leather ('Match Leather Colors')
| id | name | colour | highlight |
|---|---|---|---|
| tanned_leather | Tanned Leather | #b8844e | #dcb07a |
| leather | Leather | #8a5a34 | #b88450 |
| studded_leather | Studded Leather | #6f5a46 | #a89478 |
| hard_leather | Hard Leather | #5e3d24 | #8a6040 |
| boiled_leather | Boiled Leather | #3f2b1d | #6a4a32 |

## Desert Colors (`desert`)
| id | name | colour | highlight |
|---|---|---|---|
| desert_sand | Desert Sand | #c9a66b | #e6cf9a |
| desert_dune | Dune | #dcc088 | #f2e2b8 |
| desert_clay | Clay | #b5683c | #d98f60 |
| desert_ochre | Ochre | #c98f2a | #e8b64a |
| desert_indigo | Indigo | #3a4a7a | #5d70a8 |

## Straw Yellow (`straw`)
| id | name | colour | highlight |
|---|---|---|---|
| straw_pale | Pale Straw | #efdc9a | #faf0c4 |
| straw_yellow | Straw Yellow | #e3c565 | #f4e19a |
| straw_wheat | Wheat | #cfa95a | #e6c987 |
| straw_gold | Straw Gold | #d9b04a | #efd27c |

## Blue, Red, Black (`mystic`)
| id | name | colour | highlight |
|---|---|---|---|
| dye_blue | Blue | #2c4a9a | #5878d0 |
| dye_red | Red | #9a2a2a | #d05050 |
| dye_black | Black | #26262c | #46464e |

## Gold, Silver (`bright_metal`: Tiara, Crown, Ring, Amulet)
Gold = `gold_ore` #d9b13b, Silver = `silver_ore` #b4bcc6 (the ore colours).

## Pieces by palette
| palette | pieces |
|---|---|
| (untinted) | Headband, Mage Hood, Noble Veil/Noble Hat, Beggar Hood, Blouse/Shirt, Mage Blouse/Mage Robe, Noble Blouse/Noble Shirt, Fancy Blouse/Fancy Shirt, Corset, Tailor Blouse/Tailor Shirt, Alchemist Blouse/Alchemist Shirt, Dancer Blouse, Pants, Mage Skirt/Mage Robe Bottoms, Fancy Skirt, Dancer Skirt, Noble Skirt, Belt, Mage Belt, Noble Sash, Gloves, Boots, Mage Boots, Sandals, Shoes, Blacksmith Shirt, Noble Pants, Caravanner Pants, Sandswept Pants, Noble Sash |
| ore | Platemail Helm, Chainmail Helm, Platemail Tunic, Chainmail Tunic, Platemail Legs, Chainmail Legs, Platemail Girdle, Chainmail Girdle, Platemail Gloves, Chainmail Gloves, Platemail Boots, Chainmail Boots |
| leather | Leather Helm, Leather Tunic, Leather Leggings/Leather Legs, Leather Belt, Leather Gloves, Leather Boots |
| bright_metal | Tiara, Crown, Ring, Amulet |
| desert | Headscarf/Caravanner Hat, Sand Scarf, Caravanner Blouse/Caravanner Shirt, Sandswept Tunic, Caravanner Sash |
| straw | Farmer Hat |
| mystic | Sorceress Hat/Wizard Hat |
| none | Tailor Belt, Blacksmith Apron, Blacksmith Apron |

Defaults: Platemail and Chainmail pieces start in Iron, leather pieces in Leather, other pieces in plain Cloth (no tint, as rendered). 'none' (Tailor Belt, Blacksmith Apron) never changes hue.

Armour values of the pieces replace the removed armour items: plate 4.5 chest, 1.5 legs, 1.0 helm, 0.5 others; chainmail about two thirds of plate; leather 2.25 chest, 0.75 legs, 0.5 helm/gloves/boots, 0.25 belt; Mage top 1.0; Common gloves, boots, headband 0.5. Leather variants differ in power (hard 1.15, boiled 1.3, studded 1.65) and value.
