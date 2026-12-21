# Hero, Outfits & Weapons Overhaul — Asset Tracking

**Source handover:** `docs/plans/hero_overhaul_dec20.md`
**Approved pieces:** `docs/plans/hero_overhaul_approved_pieces.md`
**Pipeline:** 2x scale (`batch_2x_plan.py`), 8 directions, Cycles 16 samples, Lossy WebP 0.75.

## Summary Status
- **Female Plate Trial (`jobs_outfit1.txt`):** ✅ Complete (96 jobs, 187 PNG sheets in `build/batch_2x/layers/female/`)
- **Male Plate Trial:** ⬜ Pending
- **Remaining Female Outfits (~16 outfits, 49+ piece layers):** ⬜ Pending
- **Male Outfits (17 outfits, 45+ piece layers):** ⬜ Pending
- **Weapons, Tools & Class Variants (`_bow`, `_shield`, `_pole`, `_book`):** ⬜ Pending (only sword, pickaxe, torch, spell focus rendered for female plate)
- **Hair Layers:** ⬜ Female: 10 remaining (bare `loose_ponytail` done); Male: 48 pending
- **Post-Processing & Install:** ⬜ Pending (`finalize.py`, `seal_markers.py`, dual-sex installer, `torch_flame_anchors.py`, test updates)

---

## Detailed Checklist

### 1. Trials & Core Infrastructure
- [x] Female Plate Trial (body, bare `loose_ponytail`, plate chest/gloves/legs/boots/waist/helm, sword, pickaxe, torch, focus)
- [ ] Male Plate Trial (body, arms, 1 bare hair, plate pieces, sword, pickaxe, torch, focus)
- [ ] Update `tools/torch_flame_anchors.py` for male 2x sheets & post-`finalize.py` filenames
- [ ] Dual-sex production installer (upgrade `build/anim_new/ingame1/install.py` + remove duplicate `body_h3`/`torch_torch` copies)
- [ ] Run `tools/blender/seal_markers.py` on all newly rendered sheets
- [ ] Update 5 broken test suites (12 checks) + run `tools/check.ps1 -Full`

### Preview & Review Deliverables (Requested 2026-12-20)
- [x] Front, side, and back views of each approved outfit piece on its own (`build/anim_new/previews/pieces/`)
- [x] GIF of each approved animation (`build/anim_new/check/`, `gifs4/`, `shield/`)
- [x] `run` animation GIF for each approved outfit (both male and female) (`build/anim_new/previews/outfits_run/`)
- [x] GIF of each weapon/tool and its default animation(s) (including both `swing` and `chop_2h` for the pickaxe) (`build/anim_new/weapons/out/`)

### 2. Female Assets (`build/batch_2x/layers/female/`)
- [x] Body (`meshy_f_body`, `arm_l`, `arm_r`)
- [x] Plate outfit (1h/torch/focus poses)
- [ ] Plate weapon-class variants (`_bow`, `_shield`, `_pole`, `_book`)
- [ ] Remaining ~16 outfits (49 piece layers)
- [ ] Skirts cloth bake (`magic`, `brothel`, `fancy3` — blocked on `sprite_vox.py` cloth/kin bake)
- [ ] Remaining 10 hair layers
- [ ] Remaining weapons & tools (dagger, battle_axe, mace, wand, spear, magic_staff, wood_axe, fishing_rod, smith_hammer, bow/quiver, shields, spellbook, bardiche, quarterstaff)

### 3. Male Assets (`build/batch_2x/layers/male/`)
- [ ] Body (`meshy_m_body`, `arm_l`, `arm_r`)
- [ ] Plate outfit + weapon-class variants
- [ ] Remaining ~16 outfits (45 piece layers, including `blacksmith_waist` apron once mapped)
- [ ] Whimsical pieces (`farmer`, `magic`, `brothel`, `fancy3` — pending fitting confirmation)
- [ ] Hair layers (48 layers: 6 styles × 8 hat states — pending scope confirmation)
- [ ] All weapons, tools & offhand poses

### 4. Unmapped `gear.json` Stems (`build/batch_2x/stems_check.txt` — 21 items)
- [ ] Resolve 7 female unmapped stems (`blacksmith_chest/waist`, `common/desert/fancy2/gypsy_legs`, `fancy2_waist`)
- [ ] Resolve 14 male unmapped stems (`blacksmith_waist`, `brothel_chest/legs`, `chainmail_legs/waist`, `common_head`, `fancy2_head`, `fancy3_chest/legs`, `fancy/farmer/gypsy/mage_waist`, `magic_legs`)
