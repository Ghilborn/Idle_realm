# Sprite production plan: Meshy heroes, outfits, hair (draft 2026-12-14)

Turns the approved voxel outfits (23 outfits, 7 hair styles, 1/168 u) into the game's layer sheets
(`assets/rendered/layers/<layer>.png` + `.json`, read by `HeroSprites`, stacked by `HeroLook`).
Nothing here starts before the owner approves the plan and the pilot.

## What the game reads today

- One sheet per layer: 8 directions (W, NW, N, NE, E, SE, S, SW), art scale 2 (256 px frames), frames packed
  on 4096 px pages, zone markers in alpha (254 main dye, 253 second dye, 252 leather, 248 skin, 247 hair).
- Layers stack in a fixed order: body, feet, hands, legs, chest, waist, hair, head, then the weapon. Each piece
  is rendered with the body as a holdout, so whatever the body hides is cut out of the piece.
- Animations in the current hero sheets (frames per direction): stance 8, run 16, die 16, block 8, slash 12,
  stab 10, heavy 12, chop 12, bash 12, mine 12, shoot 12, throw 10, fish 12, plus the sit and fish pose
  pages.

## Layers to make

| Layers | Count | Notes |
|---|---|---|
| Body, per sex | 2 | bald, skin zone; drawn under everything |
| Outfit pieces | about 160 | one per piece (head, chest, waist, legs, feet L+R together, hands L+R together), so the gear mixes by slot as today |
| Hair | female 1 x 8, male 6 x 6 = 44 | each style bare, and under each head piece that shows hair (hood, scarf, band, veil: the `on_<piece>` shapes); closed helmets hide hair |
| Weapons and tools | 19 | the approved Meshy items in the grip poses (replace today's weapon layers) |

Borrowed pieces (female fancy's fancy2 boots, male mage's female mage boots, the male alchemist's belt) are
the same layer. Skin poke-through: each piece's holdout leaves out the body part that the piece hides (its
`hide.<piece>` region), so skin never shows through the cloth.

## Animations, wave 1 (Meshy clips we have)

| Game animation | Meshy clip | Frames |
|---|---|---|
| stance | Combat_Stance | 8 |
| run | Run_03 | 16 |
| walk (town) | Walking | 16 |
| die | Dead | 16 |
| block | Shield_Push_Left | 8 |
| slash | Right_Hand_Sword_Slash | 12 |
| heavy, chop | Heavy_Hammer_Swing | 12 |
| shoot | Archery_Shot_1 | 12 |
| throw / cast | mage_soell_cast_3 | 10 |
| sit | Sit_and_Drink (2 held frames) | 2 |

Stance, run and walk once per **weapon class** (unarmed, one-handed, pole, bow, shield: the approved grip poses),
as extra pages like today's `_sit` and `_fish`. That is 40 frames x 5 = 200, plus 72 for the other clips:
**about 270 poses per outfit**.

Wave 2 (made with `create_body_animation`, one at a time, each approved): stab, bash, mine, fish, the trade
work loops (hammering at the anvil, etc.), sleep (Sleep_Normally), pick up (Bend_Over_Pick_Up). Until then the
game falls back as it does today (`SOURCES`).

## Steps

1. **Pilot** (about 3 h): female common + loose ponytail + sword. Stance, run and slash; body, every piece,
   the hair, the sword. Put it into the game and look at it on the 720x1280 screen (screenshots + a short
   capture). Measure: seconds per pose (voxelise), per frame (render), sheet sizes. Try Eevee beside Cycles
   on the same frames; keep Eevee only if you can't tell them apart at game size.
2. **Owner approval of the pilot** (look in game, render engine, frame counts).
3. **Batch** per outfit, 4 lanes, in the background: voxelise every pose once (all pieces in one grid, split by
   the part channel), render each layer, pack and seal the markers, import as lossy WebP. Per outfit a check
   sheet (8 directions, every animation, the outfit worn whole and each piece alone).
4. **Hair and weapons** layers the same way.
5. **Wire into the game**: gear items for the pieces in `data/gear.json` (which outfit piece is which item:
   owner decision), hair styles in `data/looks.json`, `HeroLook` slot order, the hair-under-headgear layer
   choice (`<hair>_on_<piece>`), weapon classes for the stance/run pages, `hero.gd` `_hold_tool` (nothing in
   hand in town except a station's tool). Save game: new look ids, old saves mapped.
6. `tools/check.ps1` (texture size limit 4096, tile sheets test), APK size check, commit.

## Cost (measured 2026-12-14 on one pose, to be firmed up by the pilot)

- Voxelise: about 20 s per pose once the files are loaded: 270 poses x 23 outfits ~ 35 h of CPU, about 9 h in
  4 lanes.
- Render, Cycles as today: about 1.5-2 s per frame. 270 poses x 8 directions per layer, about 200 layers:
  **about 120-150 h** on the GPU. Eevee, if it passes, is roughly a tenth of that. **This is the decision the
  pilot settles**; fewer frames (run 12 instead of 16, walk 12) take about a quarter off either way.
- Disk: about 3-5 MB per sheet before WebP: about 0.6-1 GB more under `assets/rendered/layers/` (already
  1.5 GB). APK: lossy WebP keeps it down; measured after the pilot.

## Owner decisions needed

1. Per-piece layers (mix gear by slot, as the game does today) or one layer per whole outfit (about 7 times
   cheaper, no mixing).
2. The wave 1 animation list and frame counts above.
3. Stance, run and walk per weapon class (5 sets) as approved in the grip poses.
4. Go for the pilot.

## Pilot measured (2026-12-14)

Female common, loose ponytail, sword; stance 8, run 16, slash 12 = 36 poses, 9 layers, 8 directions (Cycles 16 samples).
- Voxelise (`sprite_vox.py`): about 23 s a pose (36 poses: about 14 min). Three Blender runs at once is the most
  16 GB takes (six ran out of memory).
- Render and pack (`sprite_render.py`): 1048 s for the 36 poses, about 29 s a pose for all 9 layers and 8 directions.
- In game (`--layers=... --weapon_layer=meshy_sword`, `--demo=heights`): draws, runs and stands without errors.
- Size: each layer is one 4096-wide page; imported (lossy WebP) the 36 poses take 3.4 MB: body 1.1 MB, the six
  outfit pieces 2.0 MB, hair 0.2 MB, sword 0.15 MB (masks included). Today's whole `hero_f_base` is 3.0 MB.
- Scaled to wave 1 (about 270 poses an outfit): about 14 MB of piece sheets per outfit, about 330 MB for 23 female
  outfits before the male ones, hair and weapons. Far too big for the APK: the frame count, art scale or on-device
  composing must change before the batch (owner decision).
- Machine time at wave 1: about 52 s a pose (voxelise + render), about 3.9 h an outfit, about 90 h for 23 outfits.

## Height matched (owner 2026-12-14)

The new hero was 5.5% shorter than today's (bald body head to sole 139 vs 146 sheet px front, 137 vs 145 back).
`sprite_render.py --zoom` (default 1.055) scales the render about the feet; now 146 = 146. The voxels stay 1/168 u.

## APK size plan (proposal, 2026-12-14)

Measured on the pilot (imported lossy WebP 85, masks included), per pose and all 8 directions: body 31.6 KB, upper
pieces (chest, hands, head) 17.0 KB, lower pieces (legs, feet, waist) 38.8 KB, hair 5.7 KB, a weapon 4.4 KB.
Full set: 2 bodies, 23 outfits, 44 hair layers, 19 weapons, 272 poses (200 of them stance/run/walk x 5 weapon
classes). Today's hero layers (`hero_*`, to be replaced) take 122 MB; today's whole APK is 310 MB.

| Option | Full set |
|---|---|
| Wave 1 as planned | 429 MB |
| A: legs, feet, waist and hair rendered once per clip, shared by the 5 weapon classes (only the arms differ) | 250 MB |
| A + B: WebP quality 75 instead of 85 (alpha markers stay lossless) | 200 MB |
| A + B + C: run, walk and die 12 frames instead of 16 | 168 MB |
| A + B + D: frames 192 px instead of 256 (art scale 1.5) | 132 MB |
| A + B + C + D | 111 MB |

A needs the body split in two layers (the arms drawn after the lower pieces, held out by the rest of the body), so
an arm in front of the trousers stays in front: tested on the pilot before the batch. B, C and D change the look and
are judged in game. Separately, the APK is already over Google Play's 200 MB base download: delivering outfits (or
other art) as downloadable packs (Godot `load_resource_pack`, needs hosting) or Play asset packs is a whole-game
decision. On-device baking (`SpriteBaker` prototype) would ship the rigged voxels instead of sheets, but the voxel
data is larger than the sheets today (31 MB for the pilot's 36 poses) and the look would change: not proposed.

### A + B + D tested on the pilot (2026-12-14)

- A: `sprite_vox.py` writes the arms (upper arm, forearm, hand, fingers; weight > 0.5) as layer `arms`;
  `sprite_render.py` holds the shared layers (legs, feet, waist, hair) out by the body without its arms, and the arms
  by the rest of the body plus legs, feet, chest, waist and hair. Game order: body, feet, legs, chest, waist, hair,
  arms, hands, head, weapon. Stacked at sheet size, the slash and run match the unsplit pilot. The arms layer is
  small (47 KB for 36 poses; the sleeves hide most of it).
- B + D: `--art=1.5` (192 px frames, the same world area, JSON `art_scale` 0.75) imported at lossy WebP 0.75:
  3.5 MB -> 2.0 MB for the pilot (x0.56; estimated x0.53). In game at 720x1280 the two are hard to tell apart.
- Full set with A + B + D, from the measured ratio: about 140 MB (today's hero layers: 122 MB).
- Test files: renamed into the adopted set below (`assets/rendered/layers/meshy_*`, voxels `sprites/common`).

### Adopted: A + B + D (owner 2026-12-14)

The standard for every Meshy hero sheet: arms as their own layer (`sprite_vox.py`, default; `--arms=0` for one body
layer), 192 px frames (`sprite_render.py --art` default 1.5, JSON `art_scale` 0.75), lossy WebP 0.75 (run
`python tools/blender/char_pipeline/meshy_imports.py` after a Godot `--import`, then `--import` again). The batch
renders legs, feet, waist and hair once per clip and shares them across the weapon classes. The pilot in
`assets/rendered/layers/meshy_*` is now this set (voxels in `sprites/common`; the old 256 px set is in
`build/sprites/pilot_out`, its voxels in `sprites/common_noarms_256`). When the layers are wired into HeroLook, the
order is body, feet, legs, chest, waist, hair, arms, hands, head, weapon.
