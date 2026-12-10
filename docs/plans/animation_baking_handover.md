# Asset animation overhaul: on-device sprite baking (handover)

Written 2026-12-10 (GMT-7). Status: prototype done and measured; full rollout not started. Nothing here is committed
(branch `claude/test-suite-audit-1864d7`, worktree `A:\IdleRealm\.claude\worktrees\test-suite-audit-1864d7`).

## Why

Every hero garment, hair style, hat, armour piece and weapon is its own pre-rendered Blender sheet per animation
(`assets/rendered/layers`: 598 PNG sheets, about 1.5 GB source, lossy WebP in the APK). The owner wants **hundreds of
outfits and dozens of animations**: that is thousands of sheets, and a new animation means re-rendering every outfit
(the fishing pose alone: about 3 min per layer, about 3 h for all remaining layers; only the default outfit has it).

## Decision (owner, 2026-12-10)

Option A: ship compact 3D voxel part data, the rig and animation keyframes; the game renders the sprite frames itself
(SubViewport, orthographic iso camera, light from the upper left) into the existing sheet format, and caches them in
`user://looks/` keyed by the whole look. Only worn combinations are ever rendered. A new animation is data (keyframes),
a new garment is one model. Rejected: live 3D characters (too heavy for crowds), UV/paper-doll shader alone (cannot do
capes, robes, hats, pauldrons), trimming sheets only (saves 2-3x, still grows per outfit; fine as a stopgap).

The owner asked for it "in this version with the option to revert": it is behind `data/baking.json`
(`{"enabled": false}`) and the `--bake` launch option. Flag off = exactly today's behaviour. Keep that until the owner
approves switching it on. **Do not start the remaining-outfit fishing renders** (the 3 h Blender job) before the owner
decides, since baking would make them unnecessary.

## What exists (prototype)

| File | What |
|---|---|
| `tools/blender/bake_export.py` | Blender export: voxel parts per rig joint, colour zones (alpha markers 254/253/252/248/247), joint hierarchy, per-frame joint rotations. Reuses `hero_base/{build,pieces,models,rig}.py` and `hero_anims.py`. |
| `data/bake/hero_m_default.json` | Exported data: male hero default look (base, traveller shirt and legs, tousled hair), animations stance + fish_wait. 793 KB (399 KB gzipped). |
| `data/baking.json` | The flag. |
| `scripts/hero/sprite_baker.gd` | `RefCounted` logic plus a `Renderer` node: 8x MSAA colour viewport, zone-id viewport, compose viewport, one readback; one frame per 3 ticks, cache in `user://looks/`. |
| `scripts/hero/hero_sprites.gd` | `build()` is now a wrapper; the old body is `_build_plain`; `overlay()` swaps stance frames of the default look for baked ones when the flag is on. |
| `tools/bake_compare.gd` | Baked vs Blender frames side by side into `build/mockups/bake/compare.png`. |
| `tests/test_sprite_baker.gd` | 12 checks (sheet size, frame count, determinism, flag off = same frames object), 0.1 s. |

## Measured (GTX 1050 Ti desktop; NOT a phone)

- About 3.0 ms per frame wall, about 24 ms per 8-facing animation, 96 frames in 293 ms.
- Main thread about 1.2 ms per frame (pose 0.11, readback 0.74, trim 0.34); load 66 ms, setup 62 ms.
- Data: 793 KB versus 38 MB for the four Blender layers of those pieces (all animations).

## Look parity (stance)

Pose identical, silhouette within about 1% (51-69 px), colour within about 0.07 (about 10% too bright after tuning),
edge antialiasing similar. Baked frames lack Cycles self-shadow and ambient occlusion: flatter, less fabric texture.
Camera yaw offset +45 degrees was **found by sweeping against the Blender sheets, not derived**: derive it properly.
fish_wait is wrong: Blender solves the left hand onto the rod each frame (`TWO_HAND` in `hero_anims.py`); that solve is
not exported, so the left arm hangs.

## Known limits of the prototype

- Hook replaces stance only, default look only, no weapon, male only.
- The hero is not told to rebuild when a bake finishes (an unbaked look is queued; old sheets stay until the next build).
- No capes, masks, rod, bobber/line, mounted (ride_*) or sit/mine/swing/bow/cast animations.
- No phone timing; no cap or clean-up for `user://looks/`.

## Plan for the rollout (in order; stop at each gate for the owner)

1. **Close the look gap** (gate: owner compares `compare.png`-style pictures in game). Export the TWO_HAND left-hand
   solve; add a shadowed key light or baked AO to match Cycles; finish colour calibration; derive the yaw offset from
   `common.py camera()`. Acceptance: fish_wait and stance within the same silhouette and colour error, left hand on the rod.
2. **Look strategy**: decide per-layer baking (each garment its own small sheet, composed as today) versus one merged
   sheet per whole look (the prototype merges). Merged is simplest and best for hundreds of outfits (cache key = the
   whole look incl. dye colours as shader tints, not baked in). Keep tints in the shader (marker alpha zones), so a dye
   change is not a re-bake.
3. **Export everything**: female body, all garments, hair, hats, armour, capes, weapons, shield, quiver, rod (with
   line/bobber attach), horse rider legs (`ride_hero_*`), townsfolk (`npc.py`), later monsters. Data stays under
   `data/bake/` (check APK size: JSON must be in the export include filter; consider a compact binary).
4. **All animations** from `hero_anims.py` `ANIMS` / `FISH_POSE_ANIMS` / `WEAPON_ANIM`: bake the ones needed right now first
   (stance, walk, run, the active work anim), the rest in the background or on first use.
5. **Scheduling and swap**: worker/low-priority bake at the decision to wear (Brain/Hero equip), on pickup while idle, and
   behind the loading screen for the current outfit; callback so `Hero` rebuilds when frames land; keep the old sprite
   (or the previous outfit) until then. Never block the main thread (one frame per tick, as now).
6. **Cache**: size cap and clean-up of `user://looks/`; bump a `DISK_VERSION` when export or rendering changes
   (`HeroSprites.disk_cache` already versions at 3).
7. **Phone timing**: build the APK (`tools/build_android.ps1`), measure ms per frame and the readback stall on a
   mid-range Android. If the readback stalls the GPU, bake one frame per tick at low priority.
8. **Retire the sheets**: when everything is baked and the owner approves, remove the per-animation Blender layer sheets
   (and `render_layers.py` outfit renders), update `CLAUDE.md` Assets and the `create_clothes_art` skill (new garment =
   one model in `pieces*.py` + export, no per-animation render), turn the flag on by default. Revert path until then:
   flag off.

Tests to add along the way: bake vs Blender silhouette tolerance, every animation baked for every look in the catalogue,
determinism, cache key stability, flag off unchanged. Keep each test under 10 s.

## Risks

- Look parity (AO, texture, colour) is the main risk; the owner judges looks.
- First-wear delay on phones is unmeasured (estimate 0.3-1 s per animation, 1-3 s for the first wave).
- Readback stalls on some GPUs; thread/GPU interplay on Android (Mobile renderer).
- Time away / offline: baking must not run inside `OfflineProgress`, only for drawn heroes.

## Related open items from the same session (not part of this overhaul)

- Rest of the fishing/cooking/stamina/foraging work is uncommitted; commit question to the owner still open.
- Stamina was retuned 2026-12-10: walking free, running/fleeing 0.6/s, swing 5, bow draw 10, block 16, dodge 12, no
  winded stop, 60% speed under 5% (`data/hero.json` "stamina").
- Heal spells now cast fully, then heal or fizzle (`Hero._begin_heal_cast`).
- Remaining fishing pose for other outfits is blocked on this decision (see above).
- Placeholders: plant and dish icons (`docs/plans/foraging_art.md`, `docs/plans/cooking_art.md`), ale mug.
- `tools/check.ps1 -Full` not yet run; required before any push to origin/main.
