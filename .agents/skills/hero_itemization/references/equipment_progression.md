# IdleRealm Hero V6 (300-Voxel) Equipment Progression Reference

> **Canonical Scale:** `300` voxels tall (`Z = 0` ground sole → `Z = 300` highest hair spike / ponytail peak), strict `1:1:1` cubic voxels.
> **Master Reference Sheet:** [hero_stylized_progression_ref.jpg](../../../../reference_art/characters/hero_stylized_progression_ref.jpg)
> **Style Target:** Stylized heroic voxel RPG (`~1:4.55` full head+hair to height, `~1:6.5` chin-to-skull-crown to height, `~22,000` visible surface silhouette feel translated to crisp 300-voxel sculpted detail).

---

## 1. Cropped Reference Gallery (All 10 Figures)

| Tier | Male Reference | Female Reference | Archetype / Material Class |
| :--- | :--- | :--- | :--- |
| **A — Underwear (Base)** | [male_a_underwear.png](../../../../reference_art/characters/hero_itemization_refs/male_a_underwear.png) | [female_a_underwear.png](../../../../reference_art/characters/hero_itemization_refs/female_a_underwear.png) | Bare athletic base body + off-white base undergarments |
| **B — Cloth** | [male_b_cloth.png](../../../../reference_art/characters/hero_itemization_refs/male_b_cloth.png) | [female_b_cloth.png](../../../../reference_art/characters/hero_itemization_refs/female_b_cloth.png) | Adventurer linen tunic, olive trousers, leather belt/pouch, tall boots |
| **C — Leather** | [male_c_leather.png](../../../../reference_art/characters/hero_itemization_refs/male_c_leather.png) | [female_c_leather.png](../../../../reference_art/characters/hero_itemization_refs/female_c_leather.png) | Layered brown leather pauldrons/cuirass, studded tassets, steel kneecaps |
| **D — Plate + Sword** | [male_d_plate_sword.png](../../../../reference_art/characters/hero_itemization_refs/male_d_plate_sword.png) | [female_d_plate_sword.png](../../../../reference_art/characters/hero_itemization_refs/female_d_plate_sword.png) | Articulated steel plate with gold trim, crimson tabard, iron broadsword |
| **E — Mage Robes + Staff** | [male_e_mage_staff.png](../../../../reference_art/characters/hero_itemization_refs/male_e_mage_staff.png) | [female_e_mage_staff.png](../../../../reference_art/characters/hero_itemization_refs/female_e_mage_staff.png) | Royal indigo/blue gold-filigree mage robes, layered hood mantle, arcane crystal staff |

---

## 2. Silhouette Inflation Offsets (300-Voxel Scale)

All offsets below are **radial surface inflation values in voxels** measured outside the Tier A bare-body SDF at `300` voxels tall, derived from direct side-by-side silhouette width measurements across Tiers A → E:

| Body Region (Z Band) | Tier A (Base) | Tier B (Cloth) | Tier C (Leather) | Tier D (Plate) | Tier E (Draped Robe) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Head / Collar (`Z 225–240`)** | `+0` | `+2` (open shirt collar) | `+3` (dark under-collar) | `+4–5` (steel gorget rim) | `+8–10` (wide upturned cowl/hood rim) |
| **Shoulders (`Z 205–226`)** | `+0` | `+1.5–2.5` (soft linen fold) | `+4–5` (3-tier leather pauldrons) | `+8–9` (domed steel pauldrons + lip) | `+7–12` (flared shoulder mantle/capelet) |
| **Chest / Torso (`Z 185–218`)** | `+0` | `+2–3` (draped linen shirt) | `+3.5–4.5` (cuirass + chest harness) | `+6–7` (faceted steel breastplate) | `+3` inner bodice / `+10–12` outer mantle |
| **Waist & Belt (`Z 155–180`)** | `+0` | `+2.5–3.5` (belt) / `+6` (hip pouch) | `+3.5–4.5` (wide belt) / `+7` (pouches) | `+5–6` (armored waist + buckle) | `+4` leather belt / `+7–8` triple scroll pouches |
| **Hips / Tassets (`Z 125–155`)** | `+1` (shorts) | `+2–3` (tunic peplum tails) | `+5–7` (layered leather tasset flaps) | `+7–9` (flared steel faulds/tassets) | `+9–12` (flaring split robe skirt) |
| **Upper Arms / Forearms (`Z 135–205`)** | `+0` | `+2` rolled sleeve / `+3` bracer | `+2.5` sleeve / `+4–5` plated bracer | `+5–6` steel rerebrace, couter & vambrace | `+8–12` wide bell sleeves (cuff flares to `+14`) |
| **Thighs (`Z 95–128`)** | `+0` | `+1.5–2` (tailored trousers) | `+2` tights / `+6–7` hanging flaps | `+2.5` under-mail / `+9–12` tassets | `+16–26` (full floor-length A-line robe flare) |
| **Calves / Greaves (`Z 35–95`)** | `+0` | `+3–4` boot shaft / `+6` folded cuff | `+4–5` strapped shin guards + kneecap | `+6–7` fluted steel greaves + poleyn | `+20–24` (continuous draped robe hem) |
| **Feet (`Z 0–30`)** | `+0` | `+3–4` (chunky leather boot + sole) | `+4–5` (armored toe & ankle straps) | `+5–6` (articulated steel sabaton) | `+3–4` (gold-capped mage shoes under hem) |

### Reference Outer Silhouette Widths (2D Projected at 300-Tall)

| Region | Male A | Male B | Male C | Male D | Male E* | Female A | Female B | Female C | Female D | Female E* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Shoulders (`Z=212`) | `78.7` | `76.1` | `83.7` | `94.3` | `90.8` | `58.2` | `61.8` | `66.7` | `70.7` | `67.0` |
| Upper Chest (`Z=200`) | `79.7` | `77.1` | `85.9` | `92.2` | `103.5` | `62.2` | `64.9` | `64.6` | `55.6` | `78.0` |
| Waist+Arms (`Z=170`) | `95.5` | `93.0` | `98.6` | `109.2` | `114.1` | `74.5` | `82.1` | `86.9` | `86.9` | `99.0` |
| Hips/Belt (`Z=148`) | `98.6` | `96.1` | `98.6` | `110.2` | `116.2` | `80.6` | `89.2` | `90.9` | `99.0` | `104.0` |
| Thighs/Skirt (`Z=110`) | `55.6` | `49.6` | `70.0` | `82.7` | `107.7` | `49.0` | `42.6` | `24.2`** | `68.7` | `77.0` |
| Calves/Boots (`Z=60`) | `58.7` | `60.2` | `68.9` | `73.1` | `105.6` | `57.1` | `54.7` | `59.6` | `57.6` | `101.0` |

*\*Tier E widths exclude the separate right-side arcane staff column. \*\*Female C dark charcoal tights at `Z=110` partially merge with dark background threshold; actual thigh width is `~52` voxels.*

---

## 3. Tier-by-Tier Slot Transformation Breakdown

### Tier A — Underwear (Modular Equipment Base)
- **Head / Hair:** Fully exposed stylized spiky chestnut hair (Male) or swept high ponytail with muted steel-blue tie `#545C6B` / `#708296` (Female). Never hide hair in Tiers A–E (even Mage hood rests open behind neck!).
- **Chest / Torso:** Bare sculpted athletic anatomy (Male); fitted off-white athletic bra/bandeau with thin shoulder straps across `Z = 191–225` (Female).
- **Waist / Legs:** Fitted off-white woven boxer-brief shorts (`Z = 128–160`) with horizontal waistband seam, center fly stitch, and subtle ruffled/hemmed thigh edges.
- **Arms / Hands / Feet:** Bare sculpted limbs, relaxed semi-curled fists (ready to grip weapon hafts), bare parallel 5-toe feet.

---

### Tier B — Cloth Clothing (Starter Adventurer)
- **Head / Collar:** No helm; wide folded soft linen shirt collar opening at the front clavicle (`Z = 220–234`) into a dark cord lace-up V-placket (`Z = 200–222`) revealing a triangle of warm chest skin.
- **Shoulders:** Soft gathered linen sleeve caps following natural deltoid curve (`+2` vox radial), vertical drape creases rather than rigid edges.
- **Chest / Torso:** Off-white/cream loose woven linen peasant shirt tucked into the waist belt with soft blousing folds above the belt and flared split shirt-tails (peplum) hanging down to `Z = 132–138`.
- **Belt / Waist / Pouches:** Thick saddle-brown leather belt (`Z = 152–166`) with a chunky rectangular silver-steel buckle centered at `Z = 158`, plus a boxy leather belt pouch strapped to the right hip (`Z = 134–154`) and small utility loops/cords on the left hip.
- **Arms / Bracers:** Shirt sleeves rolled up to just below the elbows (`Z = 166–174`, puffy folded cuff), leaving a small strip of forearm skin visible above **strapped brown leather bracers** (`Z = 138–158`) with twin wrap straps; bare hands.
- **Legs / Trousers:** Snug, tapered muted olive-drab woven trousers (`Z = 75–138`) tucked cleanly into boot tops; subtle knee articulation wrinkles.
- **Feet / Boots:** Knee-high sturdy brown leather adventurer boots (`Z = 0–82`) with wide turned-down folded cuffs (`Z = 66–82`), ankle cinch straps, and reinforced rounded toe-caps with thick dark soles.
- **Weapons:** Unarmed.
- **Male vs. Female Fit:** Male shirt blouses slightly broader across chest/shoulders (`~76` vox shoulders); Female blouse is closely darted under the bust, cinched tightly at the narrow hourglass waist (`Z = 162–176`), with a slightly fuller hip peplum and higher-riding pouch.

---

### Tier C — Leather Armor (Scout / Ranger)
- **Head / Collar:** No helm; dark charcoal padded gambeson collar ring peeking at `Z = 224–234` beneath the leather cuirass.
- **Shoulders / Pauldrons:** Layered **3-tier overlapping brown leather pauldrons** (`Z = 192–228`, `+4–5` vox radial) with scalloped lower edges, bright stitched/riveted silver-brass trim studs, and shoulder strap buckles.
- **Chest / Torso:** Molded dark-chocolate leather cuirass/jerkin (`Z = 158–226`) with diagonal crossed chest straps meeting at a prominent **circular steel ring-buckle** on center chest (Male `Z = 200`), reinforced layered belly plates, and metallic rivet accents.
- **Belt / Waist / Pouches / Tassets:** Heavy double-layered utility belt (`Z = 152–168`) with rectangular silver buckle, right-hip boxy satchel pouch, and **segmented hanging leather tasset flaps** (center pointed loin-flap reaching `Z = 104` + twin angled hip skirts reaching `Z = 110`) edged with lighter stitched trim.
- **Arms / Bracers:** Dark charcoal short sleeves beneath pauldrons (`Z = 175–194`), bare elbow/upper-forearm strip, heavy **studded leather vambraces/bracers** (`Z = 136–164`) with twin steel buckle-studs on outer edge.
- **Legs / Trousers:** Dark charcoal-slate fitted under-pants (`Z = 78–132`) visible between the tasset flaps and boot tops.
- **Feet / Boots:** Tall armored leather shin-greaves/boots (`Z = 0–96`) topped by **domed brushed-steel kneecaps (poleyns)** (`Z = 82–96`), front laced/buckled shin plates with silver rivets, ankle straps, and reinforced leather toe armor.
- **Weapons:** Unarmed.
- **Male vs. Female Fit:** Male wears a full high-necked harness with a central circular chest ring and bare hands; Female wears a **contoured sweetheart/V-neck leather bustier** revealing a small patch of upper-chest skin with diagonal studded straps, **fingerless leather gloves** extending past the bracers, and **dual brown leather thigh garter-straps** buckled around the dark charcoal tights (`Z = 104–116`).

---

### Tier D — Plate Armor + Sword (Knight / Paladin)
- **Head / Collar:** No helm (face & hair remain iconic focal point); sculpted **steel gorget** with dark navy/charcoal padded collar liner (`Z = 220–236`) and gold trim lip.
- **Shoulders / Pauldrons:** Large multi-lame **domed steel pauldrons** (`Z = 188–232`, `+8–9` vox radial on Male, `+6–7` on Female) featuring raised ridges, bright specular silver crowns, and rich **gold-trimmed scalloped rims** + shoulder rondels.
- **Chest / Torso:** Faceted, articulated **steel breastplate** (`Z = 160–224`) with central vertical medial ridge, gold-filigree neckline/armhole edging, chevron abdominal fauld segments, and dark charcoal chainmail/gambeson peeking in the armpit/elbow joints.
- **Belt / Waist / Tabard:** Dark brown leather sword-belt (`Z = 152–166`) with a **shield-shaped steel-and-gold center buckle**, brown leather right-hip pouch, **flared layered steel tassets** (`Z = 102–154`) edged in gold, and a prominent **deep crimson cloth center tabard** (`Z = 84–152`) bordered with vertical gold trim and ornate gold hem filigree.
- **Arms / Gauntlets:** Full articulated steel arm harness — steel rerebrace, flanged **pointed elbow couters** (`Z = 164–176`), fluted vambraces, and **gold-rimmed steel gauntlets** (`Z = 122–145`) with dark leather inner palm grip.
- **Legs / Greaves:** Dark charcoal armored tights/mail under-layer (`Z = 85–125`) visible behind tassets, transitioning into **gold-trimmed steel poleyn kneecaps** (`Z = 80–98`) and fluted steel shin greaves (`Z = 26–82`).
- **Feet / Sabatons:** Heavy articulated **layered steel sabatons** (`Z = 0–30`) with raised central toe ridge and gold ankle hinge bands.
- **Weapon (Mainhand — Right Hand):** **Medieval Knight's Broadsword** gripped in the character's right hand (`Z = 122–134`), angled diagonally forward-downward across the front of the legs (pommel near `Z = 135`, blade tip near `Z = 18` by the left foot). Features a dark leather grip, straight gold-bronze crossguard with spherical quillon tips, central fuller groove, and bright beveled silver-white steel blade (`~135–145` voxels total length).
- **Male vs. Female Fit:** Male plate emphasizes broad boxy shoulders (`94.3` vox), heavy domed pauldrons, and straight chevron cuirass; Female plate features a **sculpted twin-curve armored bust**, delicate gold princess-seam chest lines, deeply pinched armored waist (`Z = 162–176`), slimmer pauldrons (`70.7` vox), and slightly more tapered sabatons.

---

### Tier E — Mage Robes + Staff (Archmage / Spellcaster)
- **Head / Hood (Resting Down):** Hair remains completely visible; a **wide, structured royal-blue cowl/hood collar** (`Z = 216–240`) lined with bright **gold trim** cradles the neck and back of the head (sits cleanly behind the Female ponytail without clipping).
- **Shoulders / Mantle:** Broad **layered shoulder mantle / capelet** (`Z = 186–226`, `+7–12` vox radial) in rich royal indigo-blue with horizontal pleated ribs on the shoulder caps, scalloped gold-embroidered hem, and a **large glowing faceted cyan arcane brooch gem** (`Z = 206–218`) set in ornate gold filigree at the center collarbone!
- **Chest / Torso:** Fitted royal-blue inner robe bodice adorned with symmetric **vertical gold runic filigree embroidery** running down the sternum from the cyan chest brooch to the belt.
- **Belt / Waist / Pouches:** Rich brown leather mage belt (`Z = 152–166`) with rounded gold buckle and **three detailed hanging leather spell/component pouches** (`Z = 128–154`) across the front-right and front-left hips, plus a narrow **gold-bordered center stole/tabard strip** hanging down to `Z = 82–90`.
- **Arms / Sleeves:** Dramatic **wide flared bell-sleeves** (`Z = 126–190`, widening to `+12–14` vox radial at the wrist cuffs) trimmed with thick gold geometric borders and swirling gold cuff patterns; cuffed inner wrist lining reveals the bare hands.
- **Legs / Draped Robe Skirt:** **Full floor-length split outer robe** (`Z = 14–156`, flaring smoothly from waist to `~105–108` voxels wide near the hem) in deep royal blue/violet-indigo with bold gold vertical edge trim and gold arcane hem runes, parting down the front to reveal a **darker teal-navy pleated under-skirt** patterned with subtle gold constellation/rune motifs.
- **Feet / Shoes:** Sturdy **burnished gold-bronze capped boots/shoes** (`Z = 0–28`) peeking cleanly beneath the ankle-grazing robe hem.
- **Weapon (Mainhand — Left Hand):** **Tall Arcane Crystal Staff** held vertically in the character's outstretched left hand (`Z = 152–168` grip height), resting on the ground (`Z = 16`) and rising above head height (`Z = 296–300` — full `~280`-voxel staff height!). Features a dark-wood haft spiraled with gnarled **golden vine/metallic filigree**, blooming at the crown (`Z = 230–298`) into an **asymmetric gold-and-indigo crescent cradle** levitating a **brilliant emissive cyan crystal** (`Z = 246–274`) with hot white-cyan core.
- **Male vs. Female Fit:** Male robe has a slightly broader, heavier mantle (`103.5` vox at upper chest) and straighter indigo-blue hue; Female robe displays a **slightly richer royal violet-indigo sheen** on the mantle/skirt highlights, a tightly cinched hourglass torso under the belt, sculpted bodice shading, and a graceful open collar clearance around the high ponytail.

---

## 4. Sampled Color Palettes (Exact Reference Hex Swatches)

All hex values below are sampled directly from [hero_stylized_progression_ref.jpg](../../../../reference_art/characters/hero_stylized_progression_ref.jpg).

### Base Character (Tier A — Shared Across All Tiers)
| Material | Deep Shadow | Mid-Shadow | Primary Midtone | Highlight / Lit | Accent / Peak |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Skin (Torso & Limbs)** | `#8B5137` | `#B26F4D` | `#D88D63` | `#EFA77A` | `#F7B98E` (key) |
| **Skin (Face & Blush)** | `#7B4B35` | `#915C42` | `#BA7753` / `#E4996D` | `#EFAB80` | `#E39565`–`#EB996A` (warm cheek blush) |
| **Hair (Chestnut Spiky)** | `#2F1A10` | `#41291C` | `#5B3B2B` | `#8B5F49` | `#A97964` / `#E5A575` (golden specular tip) |
| **Eyes (Lash / Sclera / Iris)** | `#111D2B` / `#2C160C` (lash) | `#132D46` / `#182F4F` (upper cobalt) | `#2F4E63` / `#3D5476` (lower iris)* | `#CCBBAD`–`#E1D0C1` (sclera) | `#EAD8CE` (catchlight) |
| **Underwear (Off-White)** | `#6F5E57` | `#806F65` | `#907B76`–`#A28D88` | `#BEACA0`–`#CABAAD` | `#DBCDCC` / `#DFCDC3` (top edge trim) |
| **Female Hair Tie** | `#4B505B` | `#545C6B` | `#708296` | — | *(violet `#7A568C` in Tier D)* |

*\*Note on Eyes for Cycles Albedo:* At 1024px JPEG resolution, 4:2:0 chroma subsampling blends the 2px-tall cyan lower iris slightly with adjacent warm peach skin (`#3D5476`). When authoring Cycles vertex-color albedos at 300 voxels tall, push the lower iris albedo cleanly into vivid cerulean-cyan (`#2B7CC4` → `#4FA8E8`) beneath a deep cobalt upper iris (`#142F5C`) so it renders identically to the bright anime blue eyes seen in the reference sheet!

### Equipment Tiers (B — E)
| Tier & Material | Shadow | Midtone | Highlight | Peak / Accent |
| :--- | :---: | :---: | :---: | :---: |
| **B — Linen Tunic** | `#776456` | `#8E786B` → `#AD9885` | `#DEC4B3` | `#F3E1D5` |
| **B — Olive Trousers** | `#1B1711` | `#32281D` → `#45392A` | `#514332` | — |
| **B — Leather Boots & Belt** | `#341D11` | `#4B2D1F` → `#724A36` | `#99694E` | `#C89B7B` (edge wear) |
| **C — Layered Brown Leather** | `#27140B` | `#482D1F` → `#65412F` | `#8E654D` | `#A57C5F` |
| **C — Charcoal Under-Pants** | `#0F0D0C` | `#171415` → `#1E1A1B` | `#403530` | — |
| **C — Steel Rivets & Buckles** | `#92867F` | `#A89995` | `#CABCB5` | `#E0D3CB` |
| **D — Polished Steel Plate** | `#4E4545` | `#615856` → `#827672` | `#B5ABA9` | `#ECE2DB` (specular edge) |
| **D — Gold Armor Trim** | `#966D4A` | `#B08A66` | `#CEA781` | `#E2BE98` |
| **D — Crimson Cloth Tabard** | `#5D1A00` | `#761A1F` | `#942B28` | `#B8453B` (lit fold) |
| **E — Royal Blue / Indigo Robe** | `#131C34` | `#212B4F` → `#283A62` | `#48486C` → `#51577B` | `#5E5488` (female violet glint) |
| **E — Gold Filigree & Boots** | `#996C48` | `#AD7E59` | `#C38F60` | `#D3A06F` |
| **E — Arcane Cyan Crystal (Emissive)** | `#3CB5EA` | `#5ABEEF` | `#6ED5FF` / `#9EE5FB` | `#BDFEFF` / `#CCFFFF` (core glow) |

---

## 5. Modular Equipment Authoring Rules (For Future `hero_itemization` Pipeline)

1. **Strict Single-Grid Registration:** Every armor/clothing layer is voxelized on the exact same `300`-tall `1:1:1` canonical coordinate grid as the approved Hero V6 base body (`Z = 0` ground soles, `Z = 300` top hair spike).
2. **No Clipping via SDF Shell Offsetting:** Author cloth/leather/plate shells by offsetting the base body region SDF (`d_region - offset_vox`) rather than sculpting disconnected cylinders, guaranteeing watertight fit during idle/walk/attack pose transforms.
3. **Preserve Iconic Hair & Face Visibility:** Across all 5 tiers (A–E), the hero's stylized head, spiky hair / female ponytail, and expressive blue eyes remain unobstructed. Collars and mage hoods wrap *around* `Z <= 236` behind the jawline/ponytail.
4. **Tier Silhouette Readability at `~132 px` In-Game Height:**
   - **B (Cloth):** High-contrast light linen chest vs dark olive legs + brown boots.
   - **C (Leather):** Warm chocolate-brown stepped pauldrons + dark charcoal leg gap + silver kneecaps.
   - **D (Plate):** Broad metallic silver-gold shoulders + unmistakable vertical crimson center tabard + bright diagonal broadsword.
   - **E (Mage):** Sweeping blue-and-gold triangular robe skirt + glowing cyan chest brooch + full-height glowing cyan crystal staff.
