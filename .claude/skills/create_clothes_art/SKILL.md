---
name: create_clothes_art
description: Make or change wearable hero art for Idle Realm (shirts, legs, robes, coats, gloves, boots, hats, leather and plate armour, hair under hats) as mix-and-match voxel garments for the male and female 146-voxel heroes. Use for any new garment, set, colour variant, fit fix or re-render of hero clothing. Covers the owner's rules, the model code, layering, fit and motion checks, full renders and wiring the piece into the game.
---

# Creating clothes and armour for the hero

Approval ladder, token limits and render-time limits are in `create_art_assets`: load it too. This
skill holds what is special to clothing. The original plan is `docs/plans/hero_itemization_handover.md`
(where the two differ, this skill is newer).

## 1. Owner's rules

- The hero shows exactly what is equipped, piece by piece. **Any piece of any set combines with any
  other** (traveller shirt, noble legs, mage gloves). No set bonuses.
- The same item fits both sexes; each sex has its own cut. Female cuts **follow the references**.
- Robes, long coats and gowns are **one piece that covers shirt and legs** (data: `covers`).
- Hats **trim the hair** (the extra `_hat` hair layer). Mage and Noble have no hat; Traveller has no
  long garment. Cloth sets done: Traveller, Noble, Mage (15 pieces per sex).
- **Male shirts and trousers are cut loose**; skin-tight reads as tights (owner, 23 Nov 2026).
  Use `drape()` and the loose `trousers()`. Female cuts were approved as they are.
- **Armour: one leather set and one plate set** (4 pieces each: armor, legs, gloves, boots). No black bands on plate: what shows between plates is a darker shade of the same metal (`mail()`).
  Plate trim is the metal itself in a lighter shade, never gold or any other fixed colour.
  Plate follows sheet D of `hero_progression_plate_reference.png`, minus the red cloth and gold trim. No scarf, tabard,
  cape or skirt cloth on either (owner, 23 Nov 2026). Variety comes from the ore or leather colour.
- **Every leather and plate piece must be colourable by the ore or leather it is made of** (leather types
  come later), each piece on its own. See section 4b.
- Colour shades only within a material's own hue; leather, cloth and metal keep the real thing's grain.
- References set silhouette, piece split, palette and trim. Build original pieces; never trace or
  paste. Faces, hair and bodies are our approved models: leave `build.py` alone.
- Mock-ups are approved before any long render. Never start a full render without a yes.

## 2. References

| File | Use |
|---|---|
| `reference_art/Clothing/Hero Clothes.png`, `Hero Clothes 2.png` | cloth outfits and catalogue, both sexes |
| `reference_art/Clothing/leather_armour_reference.png` | leather, 3 colourways (used without scarf and skirt cloth) |
| `reference_art/Clothing/plate_armour_reference.png` | plate, 3 colourways (the first, without its blue cloth) |
| `reference_art/weapons/weapons_reference.png` | weapons, shield, quiver (kept for later) |
| `reference_art/characters/hero_itemization_refs/` | `male_/female_` a-e: underwear, cloth, leather, plate, mage (the female leather and plate cuts) |

`reference_art/Clothing/` and `hero_itemization_refs/` are untracked: do not move, clean or commit
them. `NPC Clothes.png` is for townsfolk, not this.

## 3. Code (`tools/blender/hero_base/`)

- `build.py`: bodies. Units: 112 = crown; +x = character left, **-y = front**, z up. `S` = 1.3 voxels
  per unit. Every voxel has a part (`B.PARTS`); `B.RAMPS[id]` = six tones dark to light.
- `pieces.py` (cloth) and `pieces_armor.py` (leather, plate): garments. `PIECES[name] = fn(m, f)`
  marks its voxels in `m.piece`; `dresser(name)` dresses the bare body.
  Material ids: body 1-5, `outfits.py` 6-19, `pieces.py` 20-37, `pieces_armor.py` 38-42.
- Helpers: `pt` select body parts; `put` recolour + grow outwards; `add` new voxels in empty space;
  `tone_at` repaint; `skirt` hanging ring of cloth (part `skirt`, skinned to pelvis and legs);
  `drape`, `bodice`, `sleeve`, `trousers`, `belt`, `collar`, `pauldron`, `boots`, `gloves`, `buttons`, `straps`.
- `rig.py`: cuts a model onto the joints; `show()` renders any layer by name, `jobs()` lists them.
- `piece_preview.py`: stacked mock-ups as the game draws them.
- Landmarks (units): boot top 23, knee 30, hips 50-58, belt 60, bust 80, shoulder joint 86, neck 90,
  elbow 69, wrist 54, glove cuff top 63, hat brim 108.

## 4. Layers

- Names: `hero_{m,f}_<look>` (`shirt_ legs_ gloves_ boots_ robe_ hat_ armor_` + set), hair
  `hero_{m,f}_hair_<style>[_hat]`.
- Draw order: base, boots, gloves, legs, shirt, armor/robe, waist, hair/cape/hair, hat, weapon.
- Each layer is rendered with the body held out. Legs, shirts, robes and chest armour are also held
  out by **plain boots and gloves** (`m.ext`), so boots and gloves can be drawn first. Every boot
  must therefore stay near the plain boot (top at 23) and every glove near the plain glove (cuff 63);
  flared cuffs may stick out a little.
- Layers know nothing else of each other's depth: keep garments close to the skin.

## 4b. Ore and leather colours

- `pieces_armor.TINTED`: piece -> the materials the game recolours (add every new leather or metal piece;
  also the leather Traveller and Noble boots and gloves). `MARKER`: the alpha that marks them, one per slot:
  armor 254, weapon 253, legs 252, gloves 251, boots 250, hat 249. Trim, buckles, belts, padding: not in TINTED.
- `render_layers.py` does a mask pass and writes `_mask` pages, so the marker survives blending.
- Game: `shaders/ore_tint.gdshader`, `HeroSprites.TINT_SLOTS` / `set_tints`, `Hero.gear_tints` and
  `ore_colors` (`data/gear.json` material `color` / `color2`, families metal and leather). A leather type
  needs only a `color` there. A material without one stays as rendered.
- Tint is colour x (0.35 + 1.6 x brightness): keep the base steel near 0.4 brightness, or ores wash out.
- Preview it: `only=plate@b87333,leather@4a5a34`.

## 4c. Townsfolk

- `npc.py`: whole bald outfits (not mix and match), `HEADGEAR`, `WEARS`; `hairs.py`: hair styles, shared with the hero.
  Preview: `npc_preview.py` with `only=outfit@hairstyle`. Owner: only the sheet's designs plus tailor, alchemist, farmer; other
  trades share the nearest. Guards wear the approved plate. Natural, muted dyes; nobles richer, priests cream, the King red and gold.
- Zones instead of fixed colours: D1 254, D2 253, D3 252, skin 248, hair 247. Colours and role to outfit: `data/looks.json`.
- The hero composite puts the base's skin markers back last (`HeroSprites._build_voxel`): blending over them would leave edges that look like another slot.

## 5. Traps

- `KIT_ART_SCALE=1` is required, or frames come out double size and cropped.
- Anything not connected is dropped by the flood in `shade()`: solid hats, thick collars, plates
  touching the body.
- Cover the joint overlaps (piece cells get +2.6 at joints). Close boot toes. Female tops repaint
  the underwear straps (`straps()`).
- Hanging cloth must be part `skirt`, or it tears in a run. Skinning weights are in `rig._cloth`;
  they were tuned so thighs don't poke through.
- Call `view_layer.update()` before `row_yaws` in previews, or layers turn against each other.
- One temp file per process: never run two previews with the same out folder and sex.
- Plate: metal voxels are tinted by ore through a mask (alpha 254). Straps and cloth are not
  metal and must stay untinted; plate trim is the metal itself. The first layer keeps the marker through `blit_rect`, later ones
  only through `mask_images`: check it in game.
- Big heredocs fail (`ENAMETOOLONG`): use Write for large files.

## 6. Steps

1. Spec: pieces, palette, MB and time estimate. Ask for references if none fit.
2. Mock-up stills, both sexes, rows 5 (south-east) and 7 or 1 (back), 1x and 3x, plus two mixed outfits:
```bash
KIT_ART_SCALE=1 /a/Tools/blender/blender.exe -b --python tools/blender/hero_base/piece_preview.py -- <out> m rows=5,1 only=leather,plate
```
3. Motion: `anim=run frame=0,3` (3 directions) and `anim=slash` (2). Look for skin poking through,
   tears at the hips, gaps at elbows and knees. Send; wait for the owner's yes.
4. Full render, in the background, logging to a file (1,216 frames per layer, about 20 min each):
```bash
KIT_ART_SCALE=1 /a/Tools/blender/blender.exe -b --python tools/blender/render_layers.py -- <scratch out> <work> hero_m_boots_traveller hero_m_gloves_traveller
```
   Report MB after the first layers. Copy to `assets/rendered/layers/`, import, set each `.import` to
   `compress/mode=1`, `compress/lossy_quality=0.85`, import again.
5. Game: add the item to `data/gear.json` with `look` (and `covers`); the stack is the
   pure `HeroLook.layers` (`scripts/hero/hero_look.gd`, tests `tests/test_hero_look.gd`). Missing
   layers are skipped. New items need shops, loot, recipes and balance so a full set equals the
   value of the single item it replaces.
6. In-game screenshots, check.ps1 (full path), APK size, commit by file name (never `git add -A`).

Known small flaws in the approved cloth: skin specks on the female Mage's white panel and smeared
gold hems on skirt backs at full stride; faint ripples on long skirts. Re-composing 8 layers on
equip takes 0.5 to 1.5 s, so it runs on a thread (`HeroSprites.build_outfit`); the old look stays on until then.

The GPU denoiser now and then returns all-black frames. `render_layers.py` redoes them on the CPU
before packing; repair an older sheet in place with `--fix <layer ...>`.
