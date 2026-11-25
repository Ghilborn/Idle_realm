# IdleRealm — Weapons Refining Handover (`Tier 2` Onward)

**Date:** 2026-11-25 · **Branch:** `weapons_refining` (worktree `a:\IdleRealm-weapons`, branched cleanly off `main` @ `33b326f`, HEAD @ `8fd8313`)  
**Main workspace (`a:\IdleRealm`):** Untouched on `open-cities` with the owner's pre-existing uncommitted `open-cities` & `hero_v6` work — **do NOT touch or modify `a:\IdleRealm`** until final verified merge to `main`.

---

## 1. Goal, Quality Standard & Style Guide

- **Goal:** Refine IdleRealm's weapon/offhand roster to **13 canonical items** (`dagger`, `sword`, `battle_axe`, `spear`, `mace`, `quarterstaff`, `mage_staff`, `bardiche`, `bow`, `spell_focus` + offhands `shield`, `quiver`, `spellbook`), redesign all 13 at **A 2.0** voxel quality on the live **146-voxel `hero_base`** rig (`scale: 2`), add **dual-wielding daggers** and **offhand sprite rendering** (back-mounted quiver, Skunk Season shield, open non-glowing spellbook, floating purple 3D rhombus spell focus), and remove all obsolete placeholder weapon/shield assets.
- **Workflow & Art Standards:**
  - Coordinator rules: `.claude/skills/idle_coordinator/SKILL.md` (mandatory model routing, branch isolation, quota discipline, scratch cleanup).
  - Art rules: `.claude/skills/create_art_assets/SKILL.md` (**A 2.0** fine-voxel density, real Cycles + OIDN lighting, **judge Tier 2 live in-game at `720×1280`**, report exact WebP/PNG APK size delta & render times, filter Blender stdout/stderr).
- **Reference Art (all committed in `reference_art/weapons/` + `assets/ui/`):**
  - `reference_art/weapons/weapons_redesign_reference.jpg` — primary ornate walnut/leather/gold/sapphire silhouettes.
  - `reference_art/weapons/mage_staff_magic_fx_ref.jpg` — understated floating glowing voxel motes around stepped crystals.
  - `reference_art/weapons/sword_proportion_ref.jpg` — Figure D longer, narrower knightly sword proportions.
  - `assets/ui/skunk_season_logo.png` — exact leaping skunk + full sweeping circular tail used on the shield.

---

## 2. Stack, Build/Test Commands & Repo Map

- **Stack:** Godot 4.6 (GDScript, `720×1280` portrait), Blender 5.3 (`A:\Tools\blender\blender.exe`, GPU Cycles + OIDN), PowerShell on Windows.
- **Verify / Import:**
  - Full suite: `powershell -ExecutionPolicy Bypass -File a:\IdleRealm-weapons\tools\check.ps1 -Jobs 4`
  - Targeted + import: `powershell -ExecutionPolicy Bypass -File a:\IdleRealm-weapons\tools\check.ps1 -Import -Only "Hero look,weapon,dual,offhand" -Jobs 4`
- **Key Files on `weapons_refining`:**
  - `tools/blender/weapon_models.py` — **OWNER-APPROVED Tier 1** A 2.0 voxel builders for all 14 layers (`10` mainhand + `dagger_offhand`, `shield`, `quiver`, `spellbook`) and 13 icons; metal-tint tags `WM.METAL_MATS = ("weap_blade_steel", "weap_macehead_iron")`.
  - `tools/blender/render_layers.py`, `tools/blender/render_items.py`, `tools/blender/hero_anims.py` — wired in `8fd8313` (syntax-verified, not yet rendered — see Known Caveat #1 below).
  - `tools/blender/weapon_t1_preview.py` — Tier 1 studio/hero preview & `--shield-check` generator (delete or keep out of `assets/` at cleanup).
  - `data/{gear,combat,magic,recipes,shops,archetypes,quests,monsters,resources,town,hero,items}.json` + `data/settlement/townsfolk.json` — refactored to the 13 canonical bases.
  - `scripts/hero/{hero,hero_sprites}.gd`, `scripts/economy/{gear,economy,loadout,magic_items}.gd`, `scripts/core/save_game.gd`, `scripts/ui/{item_icons,hud}.gd`, `scripts/world/gathering.gd` — dual-wield daggers, 1H Spell Focus + Open Spellbook pairing, back-quiver & offhand compositing, SaveGame v3→v4 migration.

---

## 3. Locked Owner Decisions & Approved Prototypes

- **Remap & Migration:** All 14 gold unique drops (`magic.json`), 5 named weapon bases (`gear.json`), 6 quiver tiers, 13 spellbook tiers, and existing saves remap cleanly to the 13 bases (`shortsword/longsword→sword`, `greatsword→bardiche`, `hatchet→battle_axe`, `staff→quarterstaff`, `greatstaff→mage_staff`, `shortbow/longbow→bow`, `buckler/kite_shield/tower_shield→shield`). Gathering tools (`pickaxe`, `fishing_rod`) and `torch` remain intact.
- **Hand & Slot Rules:** `mage_staff` = 2H; `spell_focus` = 1H mainhand; `spellbook` = 1H offhand (pairs with any 1H mainhand including `spell_focus`, only unequips 2H); `dagger` = 1H dual-wieldable (2nd equips to `offhand`); `quiver` = offhand slot rendered diagonally on the **hero's back**; `shield` = offhand.
- **Visual Locks (Tier 1 APPROVED @ commit `8c66368`):**
  - `sword` lengthened/narrowed to match Figure D; `bardiche` shaft towering above hero's head; `spear` broad beveled leaf blade; blades rotated ~38–40° outward for crisp SE readability.
  - `bow` upright/forward-outward in `grip_l` (zero clipping in SE & NE back views).
  - `mage_staff` (blue) & `spell_focus` (purple 3D octahedral rhombus): stepped glowing crystals with **only 7 crisp tiny floating glowing voxel motes** (no spiral ribbons/rings).
  - `spellbook`: old thick open weathered-leather tome in one hand with matte sepia ink (**zero glow/magic FX**).
  - `shield`: dead-centered quarter-voxel (`U * 0.25`) **full Skunk Season logo skunk including its sweeping circular tail** in jet-black + bright ivory-white + 1-vox white outline on royal blue (`mask=False` so ore-tinting never overrides the heraldry).
- **Approved Tier 1 Visual Artifacts:**
  - `C:\Users\Rioht\.gemini\antigravity\brain\14c05907-3077-4c43-9a09-0f90a16ae4e8\weapons_t1_lineup.png`
  - `C:\Users\Rioht\.gemini\antigravity\brain\14c05907-3077-4c43-9a09-0f90a16ae4e8\weapons_t1_hero_grid.png`
  - `C:\Users\Rioht\.gemini\antigravity\brain\14c05907-3077-4c43-9a09-0f90a16ae4e8\weapons_t1_shield_check.png`

---

## 4. Prioritised Status

- **DONE (committed & verified on `weapons_refining`):**
  - `227fa7b` — Full 13-item data/combat/dual-wield/offhand/save-migration refactor (`check.ps1 -Jobs 4`: **207 passed, 0 failed, 455,852 checks**, 300-frame boot exit `0`).
  - `6e8cfdf` → `daf2b51` → `8eab737` → `8c66368` — All 13 A 2.0 voxel weapons/offhands + `dagger_offhand` built and **Tier 1 APPROVED** by owner.
  - `8fd8313` — `render_layers.py`, `render_items.py`, and `hero_anims.py` wired for all 14 sprite layers & 13 icons (`py_compile` exit `0`).
- **IN PROGRESS:** None (clean working tree on `weapons_refining` @ `8fd8313`).
- **NOT STARTED:**
  1. **Tier 2** — Render 13 item icons + 6 sample 8-dir sprite layers (`sword`, `shield`, `bow`, `quiver`, `spell_focus`, `spellbook`), import into Godot, capture live **`720×1280`** in-game hero screenshots across directions/attacks, and obtain **Tier 2 owner approval**.
  2. **Tier 3** — Render remaining 8 sprite layers (`dagger`, `dagger_offhand`, `battle_axe`, `mace`, `spear`, `bardiche`, `quarterstaff`, `mage_staff`), compress/import cleanly, remove temporary fallback map in `scripts/ui/item_icons.gd`.
  3. **Placeholder Removal, Verification & Merge** — Delete legacy placeholder assets (`shortsword*`, `longsword*`, `greatsword*`, `hatchet*`, `staff*`, `greatstaff*`, `shortbow*`, `longbow*`, `buckler*`, `kite_shield*`, `tower_shield*`) from `assets/rendered/{layers,items,characters}/`, run full `check.ps1 -Import -Jobs 4`, report exact before/after MB delta & render times, delete scratch dirs (`build/mockups/weapons_t1/`, `build/work_weap_*`), and merge `weapons_refining` into `main` (never touching `open-cities`).

---

## 5. Next Three Actions

1. **Action 1 — Verify `render_layers.py` Scale & Run Tier 2 (`gemini-4-neon-medium`):**
   - **Owned files:** `tools/blender/{render_layers,render_items,hero_anims}.py`, `assets/rendered/items/*.png`, `assets/rendered/layers/{sword,shield,bow,quiver,spell_focus,spellbook}*` (in `a:\IdleRealm-weapons`).
   - **First check:** Inspect `render_layers.py:309` (`cam.data.ortho_scale *= C.ART_SCALE / 2.0` vs original `/= 2`) against an existing `hero_m_clothes.png` frame before running the batch so weapon scale aligns pixel-for-pixel with `hero_m_*` (`scale: 2`).
   - **Done when:** All 13 item icons + 6 Tier 2 layers rendered cleanly (0 black frames), imported via `check.ps1 -Import`, and a live `720×1280` in-game Godot screenshot showing Sword+Skunk Shield (SE+slash), Bow+Back-Quiver (SE+NE), and Spell Focus+Open Spellbook is approved by the owner.
2. **Action 2 — Tier 3 Remaining 8 Layers + Placeholder Removal (`gemini-4-neon-medium`):**
   - **Owned files:** `assets/rendered/{layers,items,characters}/`, `scripts/ui/item_icons.gd` (remove legacy fallback dict once all 13 icons exist).
   - **Done when:** All 14 weapon/offhand layers + 13 item icons are imported (check WebP/PNG `.ctex` import settings so APK stays lean), all legacy placeholder files removed, and live `720×1280` Dual Daggers / Bardiche / Spear / Mage Staff spot-check passes.
3. **Action 3 — Full Verification, Cleanup & Merge to `main` (`gemini-4-neon-medium` / `flash`):**
   - **Owned files:** `weapons_refining` → `main` (via clean worktree), delete `build/mockups/weapons_t1/` & `build/work_weap_*`, remove `HANDOVER.md` or archive once complete.
   - **Done when:** `check.ps1 -Import -Jobs 4` passes 100% on `main`, zero broken asset references, exact before/after asset size & render time reported to owner, and `weapons_refining` worktree cleaned up.

---

## 6. Risks, Known Caveats & Observed Quota Burn

- **Known Caveat #1 (`render_layers.py:309`):** `weap-art` changed `cam.data.ortho_scale /= 2` to `cam.data.ortho_scale *= C.ART_SCALE / 2.0` right before cancellation. Since `C.camera()` already incorporates `ART_SCALE` via `PX_PER_UNIT`, verify on a 1-frame `sword` test that the rendered sword registers pixel-perfectly on `hero_m_clothes` (restore `/= 2` if misaligned!).
- **Known Caveat #2 (Layer Depth Order in Godot):** Verify in Tier 2 live in-game screenshots that `quiver` (back-mounted) and `shield`/`spellbook`/`dagger_offhand` composite cleanly with `hero_m_*` across all 8 directions (especially NE/NW/N back views and attack frames — check `scripts/hero/hero_sprites.gd` draw order if offhand overlaps mainhand awkwardly).
- **Known Caveat #3 (APK Size Budget):** 14 full 8-dir animated sprite layers at `scale: 2` can add significant PNG/WebP size; check `.png.import` compression (lossy WebP `q=0.49–0.55` vs lossless) and ensure deleting the 11 obsolete placeholder weapon layers offsets most/all of the footprint.
- **Observed Quota Burn Rate:** Using `gemini-4-neon-medium` for workers burned **~5% weekly quota** for the entire Wave 1 (13 models + Tier 1 stills + 26-file full engine/data/test refactor) and **~0.5–1% per Tier 1 revision**. Expected remaining burn: Tier 2 (~2–3%), Tier 3 + cleanup/merge (~2–3%) — total ~5–6% weekly quota after Dec 1 reset.
