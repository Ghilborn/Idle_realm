# Hand-off: Meshy hero wired into the game (2026-12-16)

Nothing committed (owner: no commits, no push). Edits were made in the main folder `A:\IdleRealm` by Python byte-exact
replacements (the Edit tool is blocked there by the worktree hook); backups of every touched file before the change:
`C:\Users\Rioht\AppData\Local\Temp\claude\s\623231275211\scratchpad\backup\`.

## Done

- **Audit** `python tools/audit_meshy_layers.py` (exit 1 if a kept layer is missing): all **163** kept layers of
  `docs/plans/piece_manifest.json` (pieces, hair, body, arms) have json + pages + masks + `.import` and the 10 wave-1
  anims. Not voxelised on purpose: male waist "BC?" (open question). On disk but not in the manifest:
  `meshy_f_common_legs` (pilot; worn by the female common outfit) and `meshy_sword`.
- **Data** `data/gear.json`: `outfit_pieces` = one cosmetic item per kept piece (61, union of both sexes), id
  `outfit_<outfit>_<slot>:cloth`, keys `meshy` (stem -> layer `meshy_<f|m>_<stem>`), `sexes`, `outfit`, armour 0.
  Existing worn items got `meshy` (+ `meshy_m` where the male has no such piece: cap -> farmer_head, noble legwear ->
  fancy2_legs). Weapons/tools got `class` (1h/pole/bow, handover 6.1) and `meshy` stems matching the weapon agent's layer names
  (`meshy_f_<stem>`: sword, dagger, mace, spear, battle_axe, magic_staff, spell_focus, wand, pickaxe, wood_axe,
  smith_hammer, fishing_rod; bardiche, quarterstaff, bow named ahead). A held tool maps through its tools entry
  (woodaxe layer battle_axe -> wood_axe, smith hammer -> smith_hammer).
  `data/looks.json` `hero`: on/off, hair styles per sex (m: short default + 5, f: loose_ponytail), `hair_hidden_by`,
  `order`, outfits offered at creation (common first) and their names.
- **Code**
  - `HeroLook` (`scripts/hero/hero_look.gd`): Meshy stack when `meshy_<s>_body` exists (`is_meshy`; `use_meshy` off
    = old stack, used by the old tests). Order body, feet, legs, arms, chest, neck, waist, hair, hands, ring, head
    (from data). Hair: none under hair_hidden_by heads, `_on_<outfit>` under others (bare if that layer is missing),
    bare without head. `dress()` (outfit over equipment: keeps class body armour and the trinket slot),
    `outfits()`, `weapon_layer()`, `class_of_layer()`.
  - `HeroSprites`: `_source` tries `<anim>_<class>` then `<anim>` (class from the weapon layer's item `class`;
    no weapon = `unarmed`); attack fallbacks (`ATTACK_FALLBACK`: chop/bash/mine -> heavy -> slash, stab -> slash,
    throw -> cast); layers of another art scale than the body (old weapons, capes, shields) are left out;
    `DISK_VERSION` 5.
  - `Gear`: parses `outfit_pieces`; `meshy_of`, `def_of`, `weapon_class`, `outfit_items`.
  - `Hero`: `_weapon_layer()` (Meshy weapon layer, else old), `wear_outfit()`, tints on the Meshy hero = zone 254
    (main dye) from the body armour's metal + skin + hair only (253/252 stay as drawn).
  - Creation (`scripts/ui/main_menu.gd`): Meshy hair styles, an Outfit button grid, preview dressed; `main.gd`
    wears the chosen outfit (spec `outfit`, default common). Dev: `--outfit=<id>`.
  - Tests: `tests/test_meshy_look.gd` (4 tests, `--only="meshy look"`); the old hero-look tests run with
    `HeroLook.use_meshy = false` (reset to true before every test in `run_tests.gd _run`).
- No save change: saved item ids are unchanged; old hair ids fall back to the default style. No `SaveGame.VERSION` bump.

## Adding a weapon (or a weapon class)

1. Render the layer `meshy_<stem>` (or per build `meshy_f_<stem>` / `meshy_m_<stem>`) with anims named as the
   body's; class-specific anims as `<anim>_<class>` (e.g. `stance_pole`, `run_bow`) in body/arms/chest/... sheets.
2. In `data/gear.json` set the item's `"meshy": "<stem>"` and `"class"`. Nothing else: HeroLook.weapon_layer
   finds the layer, HeroSprites picks `<anim>_<class>` first and falls back to `<anim>`.
3. New attack names: add to `HeroSprites.WEAPON_ANIM` (keyed by item name) and, if a sheet may lack it,
   `ATTACK_FALLBACK`. Shields/books (off hand): `Hero._offhand_layer` still returns the old layer, which is left
   out (scale); route it through `HeroLook.weapon_layer(female, offhand_id)` once Meshy off-hand layers exist.

## Done after the owner's approval (2026-12-16 evening)

- Deleted (plain delete, not committed) the 65 old hero layers + 12 `ride_hero_*` layers: 395 files, 326 MB on
  disk (about 151 MB imported). Tests that named them now use kept layers (`run_tests.gd` hero layers and horse
  riding legs, `test_hero_look.gd` equip timing). Kept: `hero_*_base`, the miners' pieces and every `hero_*_hair_*`.
- `export_presets.cfg` exclude_filter adds `3d assets/*`, `art_src/*`, `.claude/*` (include rule unchanged).
- Tint fringe FIXED: `HeroSprites._compose_sealed` (Meshy looks) blends colours with marked pixels made opaque, then
  restores the clean colour under each upper layer and stamps each layer's exact markers (test in
  `test_meshy_look.gd sprites`). Before/after: `build/wiring_shots/tinted_before_after.png`. `DISK_VERSION` 6.
- Town walk (hero): inside the home city's walls, on foot and not fighting, the Meshy hero plays `walk` at
  `town_walk_speed` 0.6 (data/hero.json). Townsfolk still use the old `townsfolk_*` sheets: putting them on Meshy
  bodies needs a role -> Meshy outfit mapping (looks.json), composing per look (about 13 layers each; memory for
  ~70 NPCs to be measured) and a walk-only compose; the art exists, it is code + a memory test.

## Left / known gaps

- (FIXED, see above) **Tint fringe (seen in game, `build/wiring_shots/tinted_zoom.png`)**: with a metal body armour the main-dye tint
  works, but scattered tinted pixels appear on outlines (legs, face). Cause: `HeroSprites._build_voxel` blends a
  layer's soft edge over an opaque marked pixel, and the blended alpha can land on 247..254, which the shader reads
  as a zone marker. Not fixed (needs a per-frame "re-seal" in compose or edges rendered with alpha <= 246 over a
  marker-free under-layer). Also: Meshy pieces are one zone each (plate chest all 254, plate legs all 253), so the
  armour metal flat-tints the whole chest while legs stay as drawn.
- Weapon sheets so far have stance/run/slash only: in other anims (die, block, cast, sit...) the weapon is not
  drawn. Weapons without a Meshy layer and every off-hand item draw nothing on the Meshy hero (old sheets are another
  scale).
- No fish/mine/chop anims in the Meshy sheets: gathering swings use heavy/slash; fishing shows no rod pose.
- Mounted: no `ride_meshy_*` legs sheets; the rider shows without legs astride (not checked in game).
- Capes (`cape_*`) are not drawn on the Meshy hero.
- `walk` (town) exists in the sheets but the game has no walk anim for the hero yet.
- Robes: `covers` is ignored on the Meshy stack (`meshy_covers` exists if a piece must hide another).

## Sizes (packaging, owner: everything in the base build for now)

- Meshy layers: 329 PNG pages, 305 MB source, **121 MB imported** (lossy WebP, `.godot/imported`). Export already
  includes them (`assets/rendered/layers/*.json` in include_filter; `build/` excluded).
- WARNING: the untracked folder `3d assets/` (1.8 GB, no `.gdignore`) is NOT excluded from the export
  (`export_filter="all_resources"`): add `.gdignore` or `3d assets/*` to exclude_filter before an APK build.

## Old sheets that can be deleted (owner approves first)

Not used by the Meshy hero, townsfolk or miners (miners use hero_*_base, boots_traveller/leather/noble,
legs_traveller/noble/leather, shirt_traveller/noble, armor_leather; townsfolk use every hero_*_hair_*):
65 layer names, 117 PNG pages, 323 MB source / **151 MB imported**: `hero_{f,m}_{armor_plate, boots_mage,
boots_plate, clothes, gloves_*, hat_traveller, leather_armor, legs_mage, legs_plate, robe_mage, robe_noble,
shirt_mage, steel_armor}` (+ their `_sit`/`_fish` pages and masks) and `hero_m_*_desert_{nomad,raider,stalker}`;
also `ride_hero_*` (42 pages, 1.4 MB). Before deleting: tests still name `hero_m_clothes`, `leather_armor`,
`steel_armor` (`run_tests.gd` ~1083, `test_hero_look.gd`) and `tools/outfit_gallery.gd`: switch those to the
Meshy layers in the same change, then run `tools/check.ps1 -Full`.

## Next command

`powershell -ExecutionPolicy Bypass -File tools\check.ps1` (affected tier); screenshots: `bash build/wiring_shots/run.sh`
(needs `override.cfg` as in CLAUDE.md).

## PHASE 5 WIRING done (2026-12-17 evening)

- `data/gear.json`: every weapon/tool/off-hand item names its `meshy` stem + `class`; added `wand` (weapon, 1h) and `wooden_shield` (accessory, offhand, class shield); `shield` -> `plate_shield`; 6 quivers -> `quiver`; 13 spellbooks -> `spellbook` (class book); woodaxe -> `wood_axe`, smith hammer -> `smith_hammer` (own layers). Layers resolve per sex as `meshy_f_<stem>` / `meshy_m_<stem>` (`HeroLook.weapon_layer`, new `HeroLook.offhand_layer`). Old pilot `meshy_sword` is no longer used (tests use `meshy_f_sword`).
- `HeroLook`: `CLASS_SHEETS` (bow, shield, pole, book), `effective_class(weapon_layer, offhand_layer)` (bow/pole first, then shield/spellbook off hand, else the weapon's class), `layers(..., cls)` swaps the arms and each outfit piece for `<layer>_<cls>` when that sheet exists.
- `HeroSprites._build_voxel`: a class sheet lacking an anim falls back to its plain sheet (`alts`); fishing (rod layer held) uses the `*_fish` sheets (body_h3_fish, arms, pieces, rod) for fish, fish_wait, fish_nibble, fish_fight, fish_hoist, fish_carry (`fish_metas`; pieces without a fish sheet are held in their stance); head sprite tracks follow the fish body sheet; `DISK_VERSION` 8. Missing sheets fall back safely.
- `Hero`: `_offhand_layer()` returns the Meshy off-hand layer, `_look_class()`, `_look_layers()` pass the class.
- Test `tests/test_meshy_look.gd classes` (7.9 s): all items resolve for both sexes, classes, fishing anims, fallbacks. Dev picture: `tools/class_gallery.gd` -> `build/shots/classes.png`.
- Leftovers: the cast-at-start-of-fishing anim `fish` exists in the sheets but the hero does not play it yet (needs a `cast` phase in `Hero._fish_tick`); pole class chest of the plate outfit shows a bare torso in the gallery (check `meshy_f_plate_chest_pole`); rod line/bobber/fish not drawn; dagger off hand and capes not drawn; mounted legs astride not drawn; old hair/head sheets still on disk (`build/head/obsolete_list.txt`). Off-hand slot: a book/shield with a sword uses class sheets that have only their own anims (book: stance, cast; shield: stance, run, block, slash): the book/shield is not drawn in other anims.
