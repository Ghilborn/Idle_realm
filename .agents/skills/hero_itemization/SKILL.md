---
name: hero_itemization
description: >-
  Author modular voxel clothing, armor tiers (Cloth, Leather, Plate, Mage Robes),
  and weapons (Swords, Staves, Accessories) registered cleanly onto IdleRealm's
  300-voxel stylized Hero V6 Male and Female base models. Use when building
  equipment tiers, armor sets, robes, shields, weapons, or layered sprite-sheet gear.
---

# Hero V6 Modular Equipment & Itemization (`hero_itemization`)

> **Status:** Foundation & Reference Spec Complete — Ready for Generator Integration once the 300-voxel Hero V6 Base (Tier A) is approved.

This skill defines IdleRealm's modular equipment layering standard for the **300-voxel stylized Hero V6** character overhaul, anchored to the 10-figure Male/Female progression sheet in [hero_stylized_progression_ref.jpg](../../../reference_art/characters/hero_stylized_progression_ref.jpg) and cropped tier references in [hero_itemization_refs/](../../../reference_art/characters/hero_itemization_refs/).

---

## 1. Authoritative Reference Documentation

Always consult the complete progression breakdown before sculpting or layering any gear slot:
- **[references/equipment_progression.md](./references/equipment_progression.md)** — Full slot-by-slot visual transformations across Tiers A–E (Underwear → Cloth → Leather → Plate + Sword → Mage Robes + Staff), silhouette radial inflation offsets at 300-voxel scale, exact sampled hex palettes, and Male vs. Female fit adaptations.

---

## 2. Core Itemization Architecture (300-Voxel Contract)

1. **Shared 300-Voxel Canonical Grid:**
   - Every equipment piece MUST be sculpted on the exact `0..300` (`1:1:1` cubic voxel) coordinate space of the approved Hero V6 base model (`Z = 0` ground sole plane → `Z = 300` top hair spike).
   - Never mix 420-voxel (V5) and 300-voxel (V6) coordinate spaces.
2. **Region-Isolated SDF Layering:**
   - Layer torso garments over `d_torso`, trousers/greaves over `d_core_legs`, bracers/gauntlets over `d_arms` — never globally over `d_body`, so arms and hanging hands never accidentally fuse with tunics, belts, or skirts.
   - Use the material-class radial inflation offsets documented in `references/equipment_progression.md` (`Cloth: +1.5–3 vox`, `Leather: +3.5–5 vox`, `Plate: +6–9 vox`, `Draped Robe: +8–26 vox`).
3. **Material & Lighting Cohesion:**
   - Maintain crisp specular separation across material classes (matte woven cloth, satin-oiled leather, bright metallic steel + warm gold trim, emissive arcane crystals) while staying speckle-free under Cycles `AgX - Medium High Contrast`.
   - Keep the character's stylized face, cobalt eyes, and spiky hair / ponytail completely visible across all non-helm tiers (collars and resting mage hoods stay at `Z <= 236`).
4. **Weapon Attachment Anchors:**
   - **Right-hand melee (Tier D Broadsword):** Anchored at the curled right fist (`Z ≈ 122–134`), angled diagonally down-forward across the legs for clean isometric readability.
   - **Left-hand stave (Tier E Arcane Staff):** Anchored vertically in the slightly extended left hand (`Z ≈ 152–168`), grounding cleanly near `Z = 16` with the glowing crystal crown rising to `Z = 296–300`.

---

## 3. Planned Expansion Checklist (Post Base-Hero Approval)

- [ ] Bind exact world-space slot anchor JSON (`hero_v6_meta.json`) exported from the approved 300-voxel Hero V6 base script.
- [ ] Add modular SDF builders per tier (`equip_cloth`, `equip_leather`, `equip_plate`, `equip_mage`) + weapon sockets (`weapon_sword`, `weapon_staff`).
- [ ] Add automated 5-tier Male + Female progression turnaround & `ART_SCALE = 2.0` (`~132 px`) in-game readability board verification.
