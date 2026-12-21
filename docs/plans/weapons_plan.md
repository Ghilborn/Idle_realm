# Weapons for the Meshy heroes: recon and plan (2026-12-16 17:05 GMT-7, read-only)

Sources read: handover_hero_meshy.md (6, 8-11), docs/plans/{sprite_production,piece_manifest,character_pipeline}.md, data/gear.json, items_rules.json, grip_poses.py, batch_plan.py, sprite_vox/render docstrings, art_src/characters/*, review_pass1.md, assets/rendered/layers.
NOT verified: nothing was run or rendered; Blender files were not opened; the in-hand PNGs were not looked at; grip_*.blend contents (which clips/classes they hold) are inferred from names, dates and docs.

## 1. Weapons: gear.json vs art

One Meshy source: reference_art/characters/Meshy/Outputs/Weapons and Tools/Weapons and Tools.glb (64 MB, one sheet, 19 items; no separate weapon .glb). Items are fitted + voxelised + APPROVED (art_src/characters/items/working/vox/*.npz, in-hand shots build/outfit_review/items_in_hand/<id>.png). The only Meshy weapon SPRITE layer that exists is `meshy_sword` (female pilot, 36 poses, 422 KB png). No male weapon layer exists.

| item (items_rules) | class | gear.json id -> current layer | current art | updated version used |
|---|---|---|---|---|
| sword | 1h | sword -> sword | old sheet (+ meshy_sword female pilot) | size 12-14 ok |
| dagger | 1h | dagger -> dagger | old (also dagger_offhand) | ok |
| battle_axe | 1h | battle_axe -> battle_axe | old | ok |
| spear (one-handed) | 1h | spear -> spear | old | NO: npz 12-14 15:52 older than sizing 16:25 (2.622 m, grip 0.49) |
| mace | 1h | mace; thunderhead_maul, mossbound_cudgel reuse `mace` | old | ok |
| magic_staff | 1h | mage_staff; glacial_staff, emberheart_staff reuse `mage_staff` | old | NO: npz older than 2.04 m / thin 0.4167 |
| wand | 1h | NOT IN GEAR | none (new item) | ok |
| spell_focus | 1h | spell_focus -> spell_focus | old | ok |
| smith_hammer | 1h | tool smith_hammer (slot hammer) -> layer `mace` | no own art | ok |
| pickaxe | 1h | pickaxe, relic_pickaxe -> pickaxe | old | ok |
| wood_axe | 1h | tool `woodaxe` -> layer `battle_axe` | no own art | ok |
| fishing_rod | 1h | fishing_rod, relic_rod -> fishing_rod | old (+ _fish pose pages) | ok |
| bardiche | pole | bardiche | old | ok (haft stretch 1.7 in sized) |
| quarterstaff | pole | quarterstaff; earthshaker_greatstaff reuses it | old | NO: npz older than 2.16 m / thin 0.4167 |
| bow | bow | bow | old | ok |
| quiver (back, `--held=quiver`) | bow | 6 quivers (hunters, swiftdraw, longshot, eagle_feather, stormfletch + base) -> `quiver` | old | ok |
| plate_shield | shield | accessory `shield` (offhand) -> `shield` | old | NO: npz older than 0.96 m (+20%) |
| wooden_shield | shield | NOT IN GEAR | none | ok |
| spellbook | book | 13 `spellbooks` entries (no layer field); old sheet `spellbook.png` exists | old | ok |
Unmatched Meshy weapon .glb: none besides the sheet. Unmatched gear: torch (offhand, old `torch` sheet, no Meshy item). Hero-owned effect weapons: none.
Game code: HeroSprites.WEAPON_ANIM (hero_sprites.gd:243) maps layer -> swing anim (dagger stab, sword slash, battle_axe chop, spear stab, mace slash, quarterstaff bash, mage_staff bash, bardiche heavy, bow shoot, spell_focus throw, pickaxe mine, fishing_rod fish, meshy_sword slash). Items' clips in items_rules: sword-likes/spear/staves/bardiche Right_Hand_Sword_Slash; hammer, pickaxe, wood_axe Heavy_Hammer_Swing; magic_staff/wand/focus/book mage_soell_cast_3; bow/quiver Archery_Shot_1; shields Shield_Push_Left; fishing_rod Combat_Stance (no clip).

### 1b. Versions on disk (owner: use the updated weapons)
- Meshy source: ONE weapon file exists in three identical copies: reference_art/.../Weapons and Tools.glb (12-12 09:58), art_src/characters/items/source/weapons_tools.glb (12-12 10:46, read-only), both 64328484 bytes. No v2/updated/long glb anywhere (searched reference_art, art_src, 3d assets, assets/models; the other glbs are market/tavern props). No other weapon source or Inputs files.
- The "updated" versions are rule changes (owner 2026-12-14, character_pipeline.md 179-180) on the same mesh, kept in tools/blender/char_pipeline/items_rules.json and art_src/characters/items/working/items_sized.{blend,json} (both 12-14 16:25): spear 2.622 m (thin 0.3947, grip 0.49), quarterstaff 2.16 m, magic_staff 2.04 m (thin 0.4167), plate_shield 0.96 m (+20%), bardiche haft stretch 1.7. In-hand review shots for spear and spellbook are 16:29, the rest 16:14-16:22.
- FLAG, voxels may be stale: all 19 vox/*.npz are dated 12-14 15:52-15:53, BEFORE items_sized (16:25). So spear, quarterstaff, magic_staff and plate_shield voxels (and maybe the thin values) probably predate the updated sizes. Not verified (no numpy to read the npz): measure the npz z-extent, or simply re-run `KIT_ART_SCALE=1 $B/item_vox.py -- female --only=<id>` for the four, then all 19 once for safety (cheap, minutes). Voxel files exist for all 19 (also wand, wooden_shield, spellbook).
- Cannot tell: whether the old-sheet gear weapons (`assets/rendered/layers/spear.png` etc.) are meant to be bigger too; whether the male items (held_male.blend 12-12 15:11, held_female 12-12 15:07, both older than the sizing) were rebuilt after the 12-14 changes. Both are before items_sized: hold_items.py -- <sex> must be re-run for the 4 changed items and the held_<sex> files checked. Ask the owner only if the lengths above are not the ones they mean.

## 2. Grip actions (art_src/characters/<sex>/working)
| | female | male |
|---|---|---|
| grip_1h.blend (run/walk/slash, class 1h) | YES | MISSING |
| grip_idle_1h (stand) | YES | MISSING |
| grip_idle_{unarmed,pole,bow,shield,book} | MISSING (owner stills 2026-12-15 approved the poses; only the male got files, 12-15 06:34-07:12) | YES (5 files, ~11 MB each, probably a 'stills' save of Stand_and_Drink; unverified) |
| grip_<cls> for run/walk/attack: pole, bow, shield, book, unarmed | MISSING (only Combat_Stance shot files grip_shots_{bardiche,quarterstaff,shield,book}.blend; none for bow) | MISSING |
So: needed grip files = per sex 1h (male both) + 4 non-1h classes x (idle if absent + run/walk/attack) + unarmed. Female run/walk/attack for 5 classes, male run/walk/attack for 6 (1h, pole, bow, shield, book, unarmed) plus male 1h idle. The `book` class is 6th by decision: batch_plan.py and docs still say "5 classes"; sprite_production assumes unarmed + 4.

## 3. Production steps per class and sex (commands from handover 6/8.3; `B=tools/blender/char_pipeline`, `G`=rigged glb, `WF`=working dir)
0. Prereq (done): items fitted/sized/hold (`split_items`, `size_items`, `hold_items`, `hold_check` PASS both sexes).
1. Relaxed stand (once per class and sex; owner approves stills first): `blender -b --python meshy_anim/grip_poses.py -- "$G" build/idle_<cls> stills --classes=<cls> --clips=Stand_and_Drink --items=<cls>:<item> --save=$WF/grip_idle_<cls>.blend` (idle_arms already handles unarmed/pole/bow/shield/book).
2. Run/walk/attack grips: `... grip_poses.py -- "$G" build/grip_<cls> check --classes=<cls> --clips=Run_03,Walking,<attack clip> --keep=<attack clip> --items=<cls>:<item> --save=$WF/grip_<cls>.blend` (attack: 1h Right_Hand_Sword_Slash, pole same, bow Archery_Shot_1, shield Shield_Push_Left, book mage_soell_cast_3). Male needs the male rigged glb and male item hold. RESULT PASS except the owner-waived faults (elbow_plane pole/book, quarterstaff-thigh, Combat_Stance foot).
3. Voxelise: `blender -b --python $B/sprite_vox.py -- <sex> <outfit> --out=<dir> --cls=<cls> --grip_file=$WF/grip_<cls>.blend --items=<ids> --held=quiver (bow) --anims=stance_<cls>:Stand_and_Drink:8:loop,run_<cls>:Run_03:16:loop,walk_<cls>:Walking:16:loop,<attack>` (stance needs the grip_idle file: separate call, like batch_plan.py). Weapons: run ONE outfit (common) per class with `--items=<all items of the class>`; the items ride on the body so a weapon layer does not depend on the outfit.
4. Render: `KIT_ART_SCALE=1 blender -b --factory-startup --python $B/sprite_render.py -- <sex> <outfit> --anims=... --layers=arms,chest,hands,head,<item layers> --prefix=meshy_<s>_<outfit>`; `--layers=` IS implemented now (docstring line 4, ONLY at line 64) although handover 8.3 says it is not. NOT verified: how item layers are named/rendered (no 'items'/'weapon' handling found by grep in sprite_render.py; meshy_sword came from the pilot). Check before dispatch.
5. Import: Godot `--import`, `python $B/meshy_imports.py`, `--import` again. Check per class: stacked shots + `pilot_shots.sh <layers> <weapon>`; owner.
6. Wire: HeroSprites `<anim>_<class>` fallback to `<anim>`, WEAPON_ANIM for `meshy_<item>`, gear.json `layer` -> `meshy_<item>` (and woodaxe/smith_hammer/glacial/... own layers or reuse), `Hero` weapon class from equipped item, bump DISK_VERSION; remove old weapon sheets (section 10).
Per-class layers that change with class: arms, chest, hands, head, neck, ring (manifest: 272 poses per class layer); shared once: body, legs, feet, waist, hair (112 poses).

## 4. Machine time and APK size (estimates from piece_manifest.md assumptions; not measured for classes)
Manifest model: vox 13 s/pose + 1.2 s per extra layer, render 2 s/layer-pose + 40 s per Blender start. Not measured: any non-1h class.
- Class sets (4 non-1h classes + unarmed counted in the 5; book as 6th adds one more): poses per class and outfit = 40 (stance, run, walk) + attack 12 (the 1h batch already has stance/run/slash for female only). Per class per sex: 17 source outfits x ~52 poses x (13 + ~7 layers x 3.2 s) = about 7 h 1 lane female; male same, but male also needs the whole 1h class (it has none): about 10 h. Rough total for 4 new classes + book + male 1h: ~45-55 h machine, ~15-18 h wall with 3 lanes. Low confidence (+-50%).
- Weapon layers: 19 items x 2 sexes. Poses per item = stance 8 + run 16 + walk 16 + attack 10-12 = ~52. Vox shares one body run per class (about 52 x 15 s = 13 min/class/sex) and render ~2 s x items x poses: roughly 1-1.5 h per sex, ~3 h in total.
- APK: weapon layer = 4.4 KB per pose measured (WebP 85) x 0.56 (192 px / WebP 0.75) = about 2.5 KB; 52 poses = about 130 KB per item, x 19 x 2 = about 5 MB. Class sets: manifest 5-class vs 1h-only = +16 MB female, +14 MB male (i.e. ~4 MB per extra class per sex); a 6th class (book) +3.5 MB each: about 7 MB. Arms layer is a guess in the manifest.
- Total: manifest all-5-class set about 107 MB (female 51, male 56; 140 MB plan covers 23 outfits both sexes) + book class 7 + weapons 5 = about 119 MB, under the 140 MB plan of handover section 9; but today's APK is 310 MB (hero_* layers 122 MB are removed after the swap, net about +20 MB) against the 200 MB Play base limit: decision 4 of handover 11 still open. Present assets/rendered/layers/meshy_*.png on disk: 292 MB (png, before WebP).

## 5. Missing animation work (create_body_animation skill; handover 8.2 Wave 2)
- Slash, heavy, shoot, cast, block, die, sit: raw clips exist; per-class versions come from the grip step above.
- mine (pickaxe; today the item uses Heavy_Hammer_Swing as a stand-in), chop (wood_axe: 'heavy, chop' shares Heavy_Hammer_Swing 12 frames), fish (fishing_rod has clip Combat_Stance = none; the game has 5 fish pose anims fish_wait/nibble/fight/hoist/carry in WEAPON/FISH_ANIMS, hero-owned pages), stab (dagger, spear: no clip, WEAPON_ANIM says stab), bash (quarterstaff, mage_staff: no clip), throw (spell_focus 'throw' vs mage cast: reuse cast 10), hammering at the anvil (blacksmith_hammering.py exists, Meshy blacksmith only), two_hand_sword_slash.py exists (not in the batch). Until made the game falls back via HeroSprites.SOURCES ("stab"->swing->slash etc.).
- Wave 2 also: sleep, pick up, trade work loops. Not weapons.

## 6. Decisions for the owner (max 5)
1. Which gear items get their own art: wand and wooden_shield are Meshy items with no gear entry; woodaxe and smith_hammer reuse other layers; glacial/emberheart/earthshaker/thunderhead/mossbound reuse base layers (tints?). Rec: add wand + wooden_shield to gear.json, give woodaxe/smith_hammer their own layer (items exist), keep the rest as tinted reuses.
2. Class scope: ship book as the 6th class with its own run/walk, or stance+cast only. Rec: stance + cast only for book (spellbook in the stand and cast, hands carry nothing walking) to save ~7 MB and ~6 h.
3. Order: render female first for all classes, male after (male has no 1h grip at all and needs finger-less fist handling, handover 5.3). Rec: female classes 1h -> bow -> shield -> pole -> book, male after female is accepted in game.
4. Attack stand-ins: accept Heavy_Hammer_Swing for mine/chop and Combat_Stance for fish and stab/bash = slash in the first release, with mine/fish/stab/bash made as Wave 2. Rec: yes; make mine and fish first (they are the idle-game core loops).
5. APK delivery: 310 MB vs 200 MB base limit (asset packs or hosted packs) is unchanged by weapons (+~12 MB). Rec: decide before the batch; weapons go in the base pack, outfits in packs.
