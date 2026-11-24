# Handover: per-piece hero clothing (23 November 2026)

Branch `voxel-hero-redesign`, last commit `5cbcd31` (new hero in game, check.ps1 passed: 191 tests).
Nothing in this plan has been started. No commits or pushes beyond CLAUDE.md's milestone rule.

## 1. Goal (the owner's rules)

The hero shows exactly what is equipped, piece by piece:

- Only a shirt equipped: shirt + underwear. Shirt and boots: shirt, boots and underwear. And so on.
- Dresses and robes share one equipment slot and cover whatever is underneath (shirt, trousers, ...).
- Male and female heroes each have their own art for every piece.
- **First batch: 5-6 outfits per sex, no more.** Mockups are approved before any long render.

## 2. References: look at these first

Open every sheet before modelling, and again next to each mockup.

| File | Use |
|---|---|
| `reference_art/Clothing/Hero Clothes.png` | **Main.** 10 male and 10 female outfits, each with its pieces laid out below. Read the piece split from here. |
| `reference_art/Clothing/Hero Clothes 2.png` | **Main.** 10 more per sex, plus a catalogue: headwear, upper body, lower body, gloves, boots, dresses/skirts. |
| `reference_art/characters/hero_itemization_refs/` | `male_/female_` a underwear, b cloth, c leather, d plate, e mage. The only plate references. |
| `reference_art/Clothing/NPC Clothes.png` | Townsfolk, not this task. (Not reviewed for this note.) |

- They set silhouette, piece split, palette and level of trim. Faces, hair and body come from our approved
  models (section 4), not from the sheets. Build original voxel pieces in that style; do not trace or paste them.
- Colour rule (owner): shade within a material's own hue; leather, cloth and metal keep the real thing's grain.
- `reference_art/Clothing/` and `hero_itemization_refs/` are **not tracked by git**. Do not move, clean or commit them.

## 3. First batch (proposed; confirm at the mockup stage)

Columns count from the left. "HC" = `Hero Clothes.png`, "HC2" = `Hero Clothes 2.png`.

| # | Outfit | Reference (male / female) | Pieces |
|---|---|---|---|
| 1 | Traveller (starter cloth) | HC col 1 / HC col 1 | shirt, trousers (f: skirt), belt, gloves, boots, hat |
| 2 | Rogue leather | HC col 10 / HC col 10 | leather chest, leather trousers (f: skirt), gloves, boots |
| 3 | Mage (blue and white) | HC col 3 / HC col 3 | **robe** / **dress**, gloves, boots |
| 4 | Ranger (green) | HC col 5 / HC col 5 | jerkin, trousers, gloves, boots, cloak |
| 5 | Noble (purple and gold) | HC col 7 / HC col 7 | **long coat** / **gown**, gloves, boots |
| 6 | Plate | `male_d` / `female_d` | plate chest, plate legs, gauntlets, sabatons |

- If five are enough, drop 5. Keep 6: the game has Plate Armor today, and ore tints depend on it.
- Boots, gloves and trousers that differ only in colour share one model with another ramp. Aim for at most
  **14 render layers per sex**: 3 shirts/jerkins, 2 chests, 3 legs, 2 gloves, 2 boots, 2 robes/dresses. Hat,
  belt and cloak come last and only if time allows (belts can be part of the legs piece).
- Some female reference outfits are revealing. Ask the owner how far to follow them (Play Store release).

## 4. What exists

**Models** (`tools/blender/hero_base/`)
- `build.py`: the 146-voxel bodies (bald, underwear built in). Every voxel has a part label (`B.PARTS`: head,
  torso, hips, uarm_l/r, farm, hand, thigh, shin, foot). `build(female, hair, dress=fn)` calls `dress(m, f)`
  before shading; `RAMPS` maps a material id to its colour ramp. The bodies are approved, pre-polish: leave them alone.
- `outfits.py`: **stand-in** full outfits (clothes, leather_armor, steel_armor). Reusable: `put` (recolour a
  region and grow it outwards), `hem`, `boots`, `trousers`, `belt`, `top`. Replace the stand-ins with pieces.
- `models.py`: hair as separate voxel models (tousled, ponytail). `rig.py`: cuts a model onto the joint rig, and `jobs()` lists render jobs.
- Hair is rendered with the body as a holdout (`role="hold"`): garments must work the same way.

**Game**
- `scripts/hero/hero.gd`: `_refresh_look` (stack: body, hair, cape, hair, then weapon), `_body_layer`, `look_layers`,
  `HAIR_LAYERS`, `set_female`, `equip`, `player_unequip`, `_apply_ore_tint`.
- `scripts/hero/hero_sprites.gd::_build_voxel`: blends any number of layers in order. All layers need the same art scale.
- Today the one `armor` slot chooses a complete outfit. Gloves, cap, boots and sash exist as items but are not
  drawn. A `back` item draws a cape (old art). There is no shirt, legs or dress item or slot.

## 5. Target design

**Slots**

| Slot | Holds | Notes |
|---|---|---|
| `shirt` (new) | shirts | worn under `armor` |
| `legs` (new) | trousers, skirts, plate legs | |
| `armor` (exists, "Body") | leather/plate chest, jerkin, **robe, dress, long coat** | robes and dresses are here, so one excludes the other |
| `feet`, `hands`, `head`, `waist`, `back` (exist) | boots, gloves, hat, sash, cloak | now drawn |

**Data** (`data/gear.json`): each wearable gets a `look` (layer stem) and, for robes, dresses and coats,
`"covers": ["shirt", "legs", "waist"]`. Covered items stay equipped and keep their stats; they are just not drawn.
Covering is data, never a hard-coded item name.

**Draw order:** base body, legs, feet, shirt, armor, hands, waist, hair, head, cape (see traps), weapon.
Layer names: `hero_{m,f}_{piece}`, for example `hero_f_shirt_traveller`. A missing layer is skipped, never a crash.

**Logic**: put the stack in one pure function, such as `HeroLook.layers(equipment, female) -> Array[String]`
(RefCounted, headless tests). `_refresh_look`, the create-screen preview, the paperdoll and any corpse use it.

## 6. Steps and gates

1. **Mockups (stop for approval).** Stills only, both sexes, 2 directions, at 1x game size and 3x. Show: underwear;
   shirt only; shirt + boots; shirt + trousers + boots; leather; plate; robe/dress over shirt + trousers. Put the
   reference crop beside each. Start with outfits 1 and 3; add the rest after the first yes. Minutes, not hours.
2. **Pieces and rig.** Split `outfits.py` into piece functions that mark only their own voxels, add piece jobs to
   `rig.py`, and fix the layering traps below. Test on `stance,run,slash`, directions 5 and 6. *Stop for approval.*
3. **Game slots.** Gear data, `HeroLook`, hero equip/unequip, paperdoll, HUD names, loadout, save migration, tests.
   Can be built with the mock layers while step 4 renders.
4. **Full render** in the background, logging to a file.
5. **Balance and supply.** Starting kits, shops, loot, recipes, quests. Split the current armour value so a full
   set is about as strong as today's single item; do not make new heroes stronger or poorer.
6. **Verify.** check.ps1, in-game screenshots of the seven combinations in step 1 for both sexes, equip timing,
   APK size. Commit. Update design.md, roadmap.md and CLAUDE.md.

## 7. Traps

- **`KIT_ART_SCALE=1` is required** for renders, or frames come out double-size and cropped.
- **Layers know nothing of each other's depth.** A layer is held out only by the base body, so a sleeve in front of a
  skirt, or a boot under a hem, can be drawn in the wrong order. Use a body grown by 1-2 voxels as the holdout for
  lower layers, keep garments within 2 voxels of the skin, and check arms across the torso in every direction.
  For wide robes and coats, hide or trim what is beneath (including boot tops) rather than trusting the order.
- **Skin poking through:** pieces must cover joint overlaps when bent. In `rig.py`, copies at the waist use `core`
  (interior voxels only), because coincident surfaces gave dark ticks.
- **Neck and shoulders:** female bra straps showed through tops. `top()` repaints them; keep that.
- **Plate tint:** plate pixels use alpha 254. The first layer in the stack keeps it through `blit_rect`; later layers
  keep it only via `mask_images`. Plate will no longer be the first layer, so verify the ore colours and that armour
  and weapon tints stay separate.
- **Long skirts/robes are rigid per joint.** Assign the cloth below the hips to thighs/shins and test `run`; plain rigid hems tear
  in wide strides. Solve this in step 2, before the mass render. It is the biggest art risk.
- **Hoods and hats** must hide or flatten hair, with a `covers` entry for hair. Simplest first batch: hats only, no hoods.
- **Capes and weapons** are old art, made for the male joints; they sit a few pixels off on the female. Not in scope.
- **Capes** draw between two hair passes today. Keep this unless it looks wrong.
- **Performance:** equipping recomposes about 1,200 frames. Eight or more layers may hitch on a phone; measure, and
  compose fewer animations or spread the work if it exceeds about 100 ms on PC.
- **Size:** the ten current layers import to about 25 MB in total. 28 more could add tens of MB; report it at step 4's start.
- **Keep old layers** `clothes`, `leather_armor`, `steel_armor`, `male_head1-3`: NPCs and monsters use them.
- **The armour slot cannot be taken off** today (`player_unequip` refuses `weapon` and `armor`; `loadout.gd` treats
  both specially). "Shirt only" needs this to change for `armor`; check the combat and loadout code that assumes one.
- **Other code keyed on `"armor"`:** `gear.gd::parse`, `loadout.gd`, `economy.gd` (orders.armour), `archetypes.gd`,
  `magic_items.gd` (`cloth_armor` = robe pool), `hud.gd` slot names, `paperdoll.gd` (slot lists, 7 a side).
  Uniques built on `cloth_armor` (Robe of the Archmage, Smith's Apron) must land in a sensible slot and look.
- **Saves:** `SaveGame.VERSION` is 2. If old saves need converting, bump to 3 and add a migration step. Recommended:
  `cloth_armor` stays a Body item and becomes a true robe (so old heroes keep their stats); leather and plate owners
  get matching legs; nobody loses items. Boots stay as they are.
- **Test order:** `interiors B4` failed on leftover static state from other tests; it is fixed in `5cbcd31`. A similar
  unrelated failure is probably the same kind: re-run it alone with `--only=` first.

## 8. Commands

Quick look (about 30 s per layer):

```bash
KIT_ART_SCALE=1 /a/Tools/blender/blender.exe -b --python tools/blender/render_layers.py -- <out> <work> hero_m_base --anims=stance --dirs=5,6
```

Full layers (1,216 frames each):

```bash
KIT_ART_SCALE=1 /a/Tools/blender/blender.exe -b --python tools/blender/render_layers.py -- <out> <work> <job> <job> ...
```

- Measured: about 10 minutes per layer, about 19 with a plate mask pass. 28 layers is roughly 5 hours, in batches.
- Render to a scratch folder, then copy to `assets/rendered/layers/`. After the first import, set each new
  `.png.import` to `compress/mode=1`, `lossy_quality=0.85`, then import again.
- Screenshots: `--demo=heights --at=stairs` puts the hero in the open; the female needs `--female=1` (a bare
  `--female` is ignored); `--tab=bag` shows the paperdoll; `--menu=create` shows the create screen.
- Checks: `powershell -ExecutionPolicy Bypass -File tools\check.ps1` (about 11 minutes; run in background).

## 9. Working tree: leave alone

The owner wants these uncommitted changes left as they are: `assets/rendered/layers/clothes.*`, `male_head1.*`,
`tests/test_times.txt` (test runs rewrite it), and the untracked `hero_v*` / `hero_*.py` experiments in `tools/blender/`,
`.agents/` and reference art. Stage files by name; never `git add -A`.

## 10. Owner decisions

Ask at the step 1 approval; the defaults apply otherwise.

1. The six outfits in section 3? (Default: as listed.)
2. How revealing may female pieces be? (Default: toned down to about the approved underwear's coverage or more.)
3. Are covered items' stats kept? (Default: yes.)
4. Do leather and plate chests exclude robes? (Default: yes, same slot; trousers still show under a chest.)
5. Should a new hero start in shirt, trousers and boots? (Default: yes, all classes; the Mage gets the robe.)

## 11. Done when

- Every combination in step 1 shows correctly in game, both sexes, all 8 directions, idle, run and attack.
- Tests cover the layer stack (empty, shirt only, shirt + boots, robe over everything, chest + legs), both sexes,
  equip/unequip of the new slots, robe/dress exclusivity, and migration of an old save.
- check.ps1 passes; size and equip time are reported; docs are updated.
