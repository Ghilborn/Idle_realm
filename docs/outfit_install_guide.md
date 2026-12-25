# IdleRealm outfit pipeline: from a picture to an outfit in the game

This is the only place for these instructions. It takes a reference picture of an outfit (leather armour, robes, plate, dress, work clothes, anything) to a rigged `.glb` on the
female or male hero body, split into equipment slots, and then into the real-time 3D hero (`Hero3DSprite`).

| Part | What | Result |
|---|---|---|
| **A. Create** | picture → draft → **owner approves** → full build → **owner approves** → export | `<FOLDER>/model/<S>_<OUTFIT>.glb`, `EXPORT PASS` |
| **B. Install** | `.glb` → light game version, body masks, hair, game data | the outfit in `A:\IdleRealm`, `INSTALL CHECK PASS`, pictures of every animation, all files moved to `installed`, the owner's picture in `inputs` |
| **C. Troubleshooting** | faults, causes, fixes | |
| **D. Body measurements** | tables of both bodies | nobody measures again |

In every command: `<S>` = `f` or `m`, `<SEX>` = `female` or `male`, `<OUTFIT>` = short id such as `nomad`. Run from `A:\IdleRealm`. `blender` = `A:\Tools\blender\blender.exe` (5.3; its Python has numpy and
scipy, no PIL). Where this guide and an older note differ, this guide wins.

**Everything about the bodies and files is in here: do not re-measure a body, search for files or rebuild the tools.** Proven on the nomad outfit, female (soft cloth, skirt, coins, lacing, veil) and male (hood, vest, shirt, sash,
trousers, bracers, boots). Not built yet: rings, a skirt or robe on the male. Hard plate, capes, cowls, helmets, hats and necklaces have builders (`gear.py`), tried on the female body only.

** Do not check for existing outfits that are similar in which you can base your work on. Build the outfit solely from the provided reference picture.

** If there is text in the reference image, such as front or back, disregard it.
---

# Part A. Create the outfit

## A0. Working with the owner

- Do exactly what was asked. An outfit mentioned as an example is not a task. No test outfits, extra pieces or extra renders.
- The aim is a very good FIRST version that the owner then steers. **It has an end:** one draft build, one look, one round to repair what is plainly broken (a part missing, inside out, skin or an ear through the
  cloth), one check, then SHOW it with its faults listed. Do not polish on your own.
- Report faults with the piece and the place; do not fix them unless asked. When the owner names one fix, make that one.
- "Pause" or "stop" means stop at once: no clean-up jobs, nothing beyond ending what is running.
- Never build from the old Meshy outfits (gypsy, leather, plate and so on) or copy their rigs. Every mesh, texture and weight is new.
- Ask only what the picture does not answer: which slots, and whether they want a main hand or offhand item.
- **Two approvals, both needed, each a clear yes from the owner to the pictures shown:**
  1. **The draft**, before the full build (A4, step 7).
  2. **The finished outfit on the body**, before the `.glb` is exported (A4, step 9). Approval of the draft does not count for this one.
- After any change to an approved outfit, show it again and get a new yes. No answer is not a yes: stop and wait.
- Part B starts only after the second approval, and only when the owner asks for the outfit in the game.

## A1. Slots: one separate mesh each

| Owner's slot | Mesh name | What goes in it | Skinned to |
|---|---|---|---|
| head | `<S>_head_<OUTFIT>` | hat, helmet, hood with its scarf or cowl, circlet, veil | `Head` only; cloth hanging below the jaw blends to `Neck` / `Spine2` |
| neck | `<S>_neck_<OUTFIT>` | necklace, pendant, amulet | the skin under it; the pendant rigid, with the weights of the point it hangs from |
| shirt | `<S>_chest_<OUTFIT>` | shirt, bodice, vest, cuirass, jerkin, sleeves, shoulder pieces, a robe's top | the skin under it; hard plates rigid |
| back | `<S>_back_<OUTFIT>` | long cape, short shoulder cape, cowl with the hood down, a net over the shoulder; worn over shirt and waist | the back (`Spine` ... `Hips`), below the hips partly the legs (`cape`); a short cape: the arm on top of it, else the chest (`arm_share`) |
| waist | `<S>_waist_<OUTFIT>` | belt, sash, hip scarf, pouches, coins, tassets or guards hanging from the belt | the hips (`hipW`); what hangs below them follows the leg under it (`skirtW`) |
| hands | `<S>_hands_<OUTFIT>.L` / `.R` | gloves, gauntlets, bracers | the skin under it (female: all finger bones) |
| finger | `<S>_ring_<OUTFIT>.L` / `.R` | rings | rigid: one finger bone (female), the hand (male); may be on one hand only |
| legs | `<S>_legs_<OUTFIT>` | trousers, greaves over the thigh and knee, skirt, robe skirt | the skin under it; skirts see A5 |
| feet | `<S>_feet_<OUTFIT>.L` / `.R` | boots, shoes, sandals, anklets | the skin under it |

- The waist piece lies over both the shirt's hem and the top of the legs, so keep it outside them (`margin` about 12 mm) and closed all the way round.
- Each piece must look finished **alone on the bare body** (hems closed, no missing back, nothing standing up where another piece usually covers it), since the player mixes pieces.
- Only make slots the picture shows or the owner asks for. Leave bracelets out unless asked. Neck and ring pieces are far too small to see at game size: keep them simple.
- The male's hands have no finger bones (one bone for all fingers): his gloves and rings turn with the whole hand, the fingers never curl.

**Main hand weapon or tool, and offhand item: only when the owner asks.** They are separate files, not part of the outfit:
- `<S>_mainhand_<item>.glb`, `<S>_offhand_<item>.glb`; one mesh, no skeleton, no skin weights, real size in metres.
- Blender axes: the middle of the grip at the origin, long axis along +Z with the tip or head up, blade width along X. A shield: the hand grip at the origin, height along Z, its face toward -Y. The game hangs the
  item on the hand and turns it itself.
- Real lengths already approved: sword 0.95, dagger 0.35, battle axe 0.75, mace 0.70, spear 2.62, quarterstaff 2.16, magic staff 2.04, bardiche 1.70, bow 1.40, wand 0.30, smith hammer 0.40, pickaxe 0.85, wood axe
  0.70, fishing rod 2.0, torch 0.71, plate shield 0.96 high, wooden shield 0.65. Offhand items: shield, torch, spellbook, spell focus, quiver (worn on the back), dagger.
- `export_glb.py` is for worn slots. Build an item in its own blend and export it with Blender's own glTF exporter, without a skeleton.

## A2. Files

| What | Female | Male |
|---|---|---|
| Body: rig, skin, 17 clips (read only) | `art_src/characters/female/working/Rigged_Female_longarm.glb` | `reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb` |
| Worked example | `tools/blender/outfit56/outfits/nomad.py` (the female nomad: skirt, lacing, coins, gauze) | `tools/blender/outfit56/outfits/nomad_m.py` (hood, fitted and loose clothes, leather) |
| Your outfit script | `tools/blender/outfit56/outfits/<OUTFIT>.py` | `tools/blender/outfit56/outfits/<OUTFIT>_m.py` |
| **Everything you make** (git-ignored) | `3d assets/56 outfits/working/female/<OUTFIT>/` | `3d assets/56 outfits/working/male/<OUTFIT>/` |

Below, `<FOLDER>` is that last folder, in full: `A:/IdleRealm/3d assets/56 outfits/working/<SEX>/<OUTFIT>`. **The path has spaces: keep the quotes in every command.** Shared by both: the tools in
`tools/blender/outfit56/` (`kit.py`, `shapes.py`, `gear.py`, `parts.py`, `bodyfit.py`, `texkit.py`, `shots.py`, `check.py`, `export_glb.py`).

**The outfit folders.** An outfit lives in one of these three folders in `3d assets/56 outfits/`, each split into `female/` and `male/`, then one folder per outfit. An outfit made for both sexes has a folder under each.

```
3d assets/56 outfits/
  working/<SEX>/<OUTFIT>/      the outfit being made: ALL work goes here, nothing beside it and nothing in art_src
    reference.<ext>            the picture the owner gave, unchanged (more than one: reference_1, reference_2)
    REVIEW.md                  the review document the owner reads at each approval (A4, steps 7 and 9)
    source/                    palette.json, tex/, fast.blend, outfit_<OUTFIT>_rigged.blend, older versions
    model/                     <S>_<OUTFIT>.glb and <S>_<OUTFIT>_on_body.glb
    preview/                   every picture and GIF; the pictures from the game in preview/in_game/
  installed/<SEX>/<OUTFIT>/    the same folder, moved here whole once the outfit is in the game (Part B, Step 6)
  inputs/<SEX>/<OUTFIT>/       the owner's reference picture, moved here at the same time; same name as in installed
```

- `installed` and `inputs` hold finished, installed outfits only. Never build or test in them.
- To change an installed outfit, copy its folder from `installed` back to `working` and work there. When it is installed again, the new folder replaces the old one in `installed`.
- Only the outfit script (`tools/blender/outfit56/outfits/`) and the game files the installer writes live elsewhere.
- `3d assets/56 outfits/.gdignore` keeps Godot from importing these files and unpacking their textures beside them: leave it there. (The two nomads were unpacked before it existed: their `textures/` and `godot_import/`
  folders hold those copies. New outfits have neither.)

- **For the male**, the outfit script sets `os.environ["OUTFIT_SEX"] = "m"` **before** importing kit or shapes.
- A change to a shared tool changes the outfits of both sexes: add options, do not alter what is there.
- The tools stand the body upright while you fit (its file leans 6 degrees back) and turn the finished pieces back by themselves. All heights in this guide are for that upright body. The two example outfits were
  written on the leaning body: do not copy their numbers or their `OUTFIT_TILTED` line.

## A3. The bodies in short (tables in Part D)

Both: 1.90 m, T-pose, face -y, their left is +x, floor z = 0, `mixamorig:` bones. Heights z and distances x in metres, to about 1 cm.

| | Female | Male |
|---|---|---|
| Bones | 52 | 28, no finger bones |
| Brow, neck base | 1.79, 1.60 | 1.79, 1.58 |
| Armpit, chest | 1.45, bust 1.46, bottom of the bust 1.34 | 1.40, 1.40; shoulder joint x 0.21 z 1.51 |
| Waist | navel 1.22 | narrowest 1.20 |
| Hip joint, crotch | 1.106, 0.96 | **1.00, 0.85** |
| Knee, ankle | 0.594, 0.104 | **0.527**, 0.104 |
| Elbow x, wrist x | 0.44, 0.70 | 0.46, 0.72 |
| Half widths | see D1 | chest 0.21, waist 0.15, hips 0.18 |
| Underwear to cover | white bra and briefs: cover both, or put a lining under anything open | grey shorts from z 0.82 to 1.07 |
| Thigh in the run | 47 degrees forward, 52 back | 45 forward, 49 back |
| Knee, elbow in the run | up to 143, 112 degrees | up to 143, 111 degrees |

The arms run close to the ribs. **His hips are 10 cm and his knees 7 cm lower than hers: never copy heights from one sex to the other.**

## A4. Steps

0. **Make the folder** `<FOLDER>` with `source/`, `model/` and `preview/`, and save the owner's picture in it unchanged as `reference.<ext>`. If you only have it in the chat, save it from there now.
1. **Read the picture.** List per slot: pieces, layers from the skin outward, where each edge lies on the body (in body landmarks), material, colour, trims, fastenings. The picture gives the LOOK; sizes come from the
   body tables, except the outline, which is measured (step 5a). The picture usually has the arms down, the body has them out: decide how sleeves and shoulder pieces sit in the T-pose. Keep the list: Part B compares it with the game.
2. **Textures.** Write `palette.json` (sRGB 0..1; names in `texkit.py`'s docstring), then
   `blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/texkit.py -- "<FOLDER>/source/tex" "--palette=<FOLDER>/source/palette.json" trim_sheet leather linen velvet`
   - Seamless tiles: `leather`, `leather2` (darker), `linen`, `metal`, `gauze`, `velvet` and `cloth_main` (MAIN colour), `brocade` and `pattern` (SECOND colour), `stripe` (sash). `trim_sheet` has the cords, braids,
     straps, coins and tassels.
   - Made only when named: `steel` (worn plate), `mail`, `straw`, `fur`, `scale`, `hide`, `wood`, `wool`, `wool2`, `bone` (horn, claws), `glass`, `paper`, each in its own palette colour (STEEL, MAIL, STRAW ...); `trim2`, the
     trim sheet with its metal in METAL2 (`piece.trim = "trim2"` puts a piece's fittings on it: steel buckles beside gold trim); `border`, eight embroidered bands on MAIN, SECOND and GOLD (for `hem_band`).
   - A tile covers 0.5 m (linen 0.25, gauze 0.35; all sizes in `TILE` in `shapes.py`): UV = metres / that size.
   - A design made for one garment (embroidery) needs its own sheet, laid out on that garment's own unrolled grid: call `embroidery(d, name, w, h, draw, ground, thread, pile, hem_dirt)`
     from `<OUTFIT>_tex.py` beside the outfit script; `draw(st, w, h)` draws it with `scroll_band`, `plant`, `spiral`, `leaf`, `ring`, `star`, `knot_band`, `glyph`.
   - The game draws no see-through cloth: choose the colour of gauze and veils for a solid look.
3. **Write the outfit script** (`from gear import *`, which brings `shapes` and `kit`; `from shapes import *` without armour, capes and hats): one function per slot, then
   `run("<OUTFIT>", [("legs", legs), ("chest", chest), ...], [texture names], sheer=[...])`. Start from the worked example and re-shape it.
4. **Draft:** `blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/outfits/<script>.py -- --fast` (80 to 100 s; `--nosolve` shows the shapes alone in 15 to 30 s). It writes `<FOLDER>/source/fast.blend`.
5. **Look:** front, both sides, back, and **each piece alone and close up**, slot by slot against the picture:
   `blender -b "<FOLDER>/source/fast.blend" --python tools/blender/outfit56/shots.py -- "<FOLDER>/preview/<name>.png" --cols=4 --px=640x900 --engine=eevee "--look=AgX - Medium High Contrast" rest:0:0 rest:0:90 rest:0:180 Run_03:5:60`
   - View = `clip:frame:angle[:height:width[:tilt[:dx[:dy]]]]` (height = z of the middle of the picture, width = metres shown). `--only=chest` shows one slot, `--nobody` hides the body. Without `--engine` it is quick and plain.
   - Close-ups: the head (also from the side), the shoulders with the arm down (run frames 4, 8, 16), the waist, the feet.
5a. **Rule: measure the outline, before any detail (owner, 2026-12-23: every outfit).** Get the front and back profile right first, then the side, then scales, straps and wear. It made tier 4 much better than tier 3.
   - **Before writing the script,** find the scale of the owner's full-figure picture: the middle column of the front and the back figure, the floor row, and the pixels per metre (the male body is 1.90 m to the top of the bare
     head). Read the half width at about 40 heights and the place (x, z) of every edge, tip and strap, and build to those numbers. Check the scale on two landmarks, such as the crotch and the shoulders: a drawn figure
     can have other proportions than the body. If they disagree, keep each piece at the right place on the body, and tell the owner.
   - **After the first shape build and after every change of shape,** make `draft_all.png` with `shots.py ... --cols=2 --px=1512x1512 rest:0:0:0.98:2.0 rest:0:180:0.98:2.0`, then
     `python tools/blender/outfit56/outline.py "<FOLDER>" <reference> preview/draft_all.png --front=<column> --back=<column> --floor=<row> --ppm=<pixels per metre>`. Look at `preview/outline.png` (red: only the owner's, blue: only
     yours) and correct every height marked `*` (over 1.5 cm off on a side), or say in the review why it stays. The table has no shoulders, arms or gap between the legs: judge those in the picture.
   - **Side:** measure it the same way if there is a full-figure side view. If there are only small piece pictures, take the proportions from those (length to height, where it curves in and out) and say so in the review.
   - The body still sets the least size: nothing goes inside the skin or its clearance to match a picture, and plate helmets stay close to the head.
6. **Clipping:** `blender -b "<FOLDER>/source/fast.blend" --python tools/blender/outfit56/check.py -- Run_03:1 Running:1 Walking:2`. PASS needs both: under 0.25 % of the covered skin, and no bare spot over 1.5 cm² on one body part. It
   checks skin against clothing only; judge cloth against cloth by eye in the run.
7. **Approval 1, the draft: show the owner** the review document (below), sent as a PDF, which holds the pictures and lists what is still wrong. This is the first version. Apply their fixes and show it again. Stop here until they approve it.
8. **Full build, only after approval 1:** the same script without `--fast`, in the background (8 to 12 minutes). Check again (6) on
   `<FOLDER>/source/outfit_<OUTFIT>_rigged.blend`. Do not export yet.
9. **Approval 2, the finished outfit: show the owner** the same `REVIEW.md`, rewritten for the full build on the body, with the commands of step 5 on the same `.blend`: front, both sides, back, each piece alone and close up, and frames of the run. List the
   clipping result, every fault you can see and anything that looks different from the approved draft. Apply their fixes, rebuild and show it again. **Stop here until they approve it: no export, no install.**
10. **Export, only after approval 2:**
   `blender -b "<FOLDER>/source/outfit_<OUTFIT>_rigged.blend" --python-exit-code 1 --python tools/blender/outfit56/export_glb.py -- <OUTFIT>`
   It writes, into `<FOLDER>/model/`, `<S>_<OUTFIT>.glb` (the pieces) and `<S>_<OUTFIT>_on_body.glb` (on the body, with run and walk clips), imports the result again and must say `EXPORT PASS`.
11. **Report:** the slots made, the clipping result with the clips tested, the files, and every fault you can see. Bring `REVIEW.md` up to date (stage, files). Commit nothing unless asked.

**The review document (owner, 2026-12-23: for every outfit).** Never show an approved outfit in a review again: a review holds only what still waits for a Yes. One `REVIEW.md` in the outfit's folder, rewritten at each stage so it always shows the current state; send it to the owner. In this order: the stage and
date; the decision wanted; a few lines at a glance; the owner's picture beside the whole outfit; every slot with its picture, what matches and what still differs; the clipping check as a table; the files. Plain words,
relative picture links, and only pictures of the current build. Look at every picture before you write about it. Example: `working/male/plate_tier_3/REVIEW.md` (later under `installed/`).

**Always send it as a PDF (owner, 2026-12-23: every draft, every outfit).** The photos must show without a tap. The Claude phone app's `.md` viewer puts a "Load image" button on every picture, even one stored inside the file, and
nothing in the file can switch that off. So never send the `.md` or an `.html` page. Make the PDF with `python tools/blender/outfit56/review_md.py "<FOLDER>"`, then `python tools/blender/outfit56/review_pdf.py "<FOLDER>"`, and send
`REVIEW_<OUTFIT>.pdf`. It must report every picture. Use upright pictures: at most two views side by side, each piece with the owner's view on the left and yours on the right, front, side and back below each other. Fix every WARNING about a comparison picture.
The same goes for any other document with photos you send the owner.

## A5. How to make each kind of piece

Work from the skin outward: skin, lining 4-5 mm, cloth 6-8 mm, leather or plate 10-15 mm, a vest worn over a shirt 13-18 mm, belt 25-30 mm, trims on top. Each layer clears the one below by 3 mm or more.

| In the picture | Builder | Notes |
|---|---|---|
| shirt body, trousers, leggings, gloves, lining | `skin_layer` | the body's own surface lifted along its normals with the skin's own weights, so it cannot clip. `extra` gives looseness and folds gathered at knees and elbows (`baggy` in the male example), a pair of sheets gives two-coloured legs, `wedge` cuts a neck slit, `cuts` make clean hems. Woven cloth: `uv=leg_uv` or `torso_uv`. On the female: trousers z 0.15 to 1.17, gloves beyond x 0.66, lifted 2-3 mm |
| bodice, vest, cuirass, jerkin, belt | `torso_grid` + `plate` (on `torso_shell()`) | a grid over angle and height between two edge curves (`per([...angles], [...heights])`); `zbot` / `ztop` shape hem and armhole; an open front = start and end angle. Lacing, straps and a panel behind a front opening: `chest()` in the female example |
| full or gathered sleeves, cuffs | `arm_tools(sg)`, `puff` | run the shirt's `skin_layer` on to the wrist underneath as a lining, or skin shows at the elbow. Start the sleeve inside the armhole, end it inside the bracer. Thin in the armpit and under the upper arm, which are pressed into the ribs |
| over the shoulder, stiff shoulder wings | `shoulder_band`, `shoulder_cap` | give the band `tuck=` the vest's top curve, so its ends vanish behind the vest. Look at it without the hood |
| facings, patches, guards, hard plates | `panel_on` + `plate` | real thickness (3-5 mm) with an inner face and rounded rim. One set of weights for the WHOLE plate (the mean under it), so it turns without bending. Overlap plates at joints; none may span an elbow or knee |
| bracers, boot cuffs | `limb_grid` + `plate` | `band`, `strap`, `buckle`, `rivets` for the fittings |
| boots, shoes | `boot` | toes bridged, sole follows the outline. Do not copy the toe and heel of the female example's `foot()` (pinched toe, notch at the heel, proud sole); its ankle straps and anklet are good |
| hood | `hood` | loose: lift 27 mm. Its box must be wide enough for the ears, its face edge just in front of the temples. Tighter looks like a ski mask |
| cowl, thick scarf | the male example's `head()` | a ring of rolled folds, weighted to neck, chest and shoulders, never to the arms |
| sash, scarf ends, pouches | the male example's `waist()` | ends stand clear of the loose trousers, not just of the skin |
| skirt, robe, coat tails, tassets | `panel` | separate gores. Each follows ONE leg (`side` +1 or -1) and stops at the middle, front and back; close the opening with a gusset behind it (`side=0`). Front gores take `front="under"` or `"over"`, so they hang straight down from the thighs. `shorts()` under every skirt. Hem above the knee or below mid-calf (female: z over 0.66 or under 0.30): in between, the folded calf comes out in the run |
| cloth hanging from an arm | `Cloth` | blend its weights from the arm at the top to `Spine` / `Hips` at the tip, or it swings into the body when the arm comes down |
| trims | `Piece.ribbon` (braid, rope, cord, strap), `coin`, `disc`, `bead`, `torus`, `chain`, `tassel` | real geometry sells the realism; every free edge gets a ribbon. Small hanging things take the weights of the one point they hang from. Bold, not fine: under 6 mm it is less than a pixel in the game |

**General builders in `gear.py`** (sizes in metres; every parameter is in its docstring; numbers come from your picture, the defaults are only a start):

| In the picture | Builder and main parameters | Notes |
|---|---|---|
| any hard plate | `armor_plate(pc, c, v0, v1, left, right, lift, mat, thick, weights, bulge, ridge, flare, lip, tilt, rim, stud)` | cut from any grid `c`; edges are numbers or functions, `jag(base, depth, n)` gives points; returns the grid to put spikes or scales on |
| overlapping plates | `lames(pc, c, n, v0, v1, left, right, overlap, lift, step, shape, weights)` | the upper over the lower |
| shoulder armour | `pauldron(pc, sg, x0, x1, n, cap, span, lift, bulge, lip, shape)` | follows the upper arm; `x0` at most 3 cm inside the joint |
| plates below the belt | `fauld(pc, z0, z1, n, off, parts, shape)`, `tassets(pc, sg, th0, th1, z0, z1, n, lay, widen, shape)` | hoops: `z0` over 1.04; tassets follow one thigh each. A skirt under tassets: `max_off = 0.008`, and keep `lay` 0.020. `skirt_grid` = the grid under them. A back hoop shows through a long cape in the run: give that outfit front hoops only |
| knee and elbow cops | `cop(pc, "knee" / "elbow", sg, length, span, lift, bulge, ridge, lame, wing, shape, centre)` | dome on the thigh / upper arm, the lower lame on the shin / forearm |
| shin plate, armoured shoe | `greave(pc, sg, z0, z1, lift, ridge, flare, lip, closed, span, tip)`, `sabaton(pc, sg, n, lift, ridge, toe, heel)` | put `boot(pc, sg, 0.16)` under the sabaton |
| scales | `scales(pc, c, v0, v1, u0, u1, w, h, row, tip, ridge, tilt, lift, keep, mat)` | draw the grid under them too; 24 triangles each |
| net | `net(pc, c, v0, v1, u0, u1, mesh, r, knot, border, lift, slack, row, mat, keep)` | knotted cords on any grid `c`; for a net alone set `c.hidden = True` and call it in the trim function. 45 triangles per diamond |
| feather, plume | `feather(pc, p, along, out, W, length, width, bend, toward, quill, fluff, curl, mat, shaft)` | rigid; its colour is the palette colour of `mat` (`fur`, `linen`, `wool`) |
| spikes, claws, horns, teeth | `spike(pc, p, out, W, length, r, bend, toward, mat, collar)`, `spike_row(pc, pts, outs, W, step, length, r, bend, toward)` | |
| open helmet | `helmet(pc, zlow, lift, thick, crest, nasal, stud, mat, top, peak, tail, pinch)` | `zlow(theta)` = its edge round the face; `helm_grid` for plates and scales on it; `comb` = crest |
| closed helmet (keep it small, see A6) | `visor_helmet(pc, slit, gap, chin, half, lift, prow, crest, holes, hole_side, stud, liner, visor_shape, neck, ...)` | the dark `liner` hides the face behind the slit |
| hat | `hat(pc, z, crown, brim, taper, flat, droop, curl, tilt, roll, frayed, mat, band_row, band_w, ringed, edge)` | `brim` may be a function of theta; `ringed=False` for leather |
| long cape | `cape(name, hem, th0, th1, neck, lift, follow, shin, apart, spread, widen, hem_widen, folds, fold, flare, over)` | a `Cloth`: append it to `CLOTHS`. `lift` must clear what is under it on the shoulders (0.036 over plate). Leave `follow`, `shin`, `apart`, `web` alone: each half goes with its own leg, so the feet stay covered |
| short cape, mantle | `short_cape(name, length, th0, th1, neck, lift, folds, fold, flare, beside, over)` | the same; `lift` 0.022 over sleeves; `th0=16, th1=344` leaves the front open. An arm swung far back comes out through the back half; if that shows too much, use `cape` with hem 1.20, which passes behind the arms |
| cowl, hood down | `cowl(pc, back, side, front, thick, lift, neck, wrinkles, edge)` | not solved: `lift` over the cape under it (0.030) |
| lining, border, torn hem, fur | `lining(pc, c, mat)`, `hem_band(pc, c, which, width, row, lift, inset)`, `ragged_hem(pc, c, which, depth, step, tear, seed)`, `fur_trim(pc, *edge_of(c, which)[:3], width, height, closed)` | call them in the trim function, after the solve. No `lining` on a cape below the knee unless the picture shows another colour inside: cloth is drawn on both sides, and the lining flickers through between the legs in the run. `which`: "hem", "top", "e0", "e1". `hem_band` rows: `b_vine b_vine2 b_knot b_knot2 b_lozenge b_glyph b_plain b_stitch` |
| belt | `at = belt(pc, z, width, thick, off, R, buckle_th, tongue, tongue_th, holes, stud, loops, clear)` | `at(theta, dz)` -> (point, outward, weights) to hang things from; `z` a function = slanting. `hip_point(th, z, off, leg)` does the same without a belt |
| what hangs from it | `pouch`, `sack(pc, p, out, w, width, height, depth, neck, mat)`, `bottle(pc, p, out, w, height, r, kind, mat)`, `scroll(pc, p, axis, w, length, r, ties)`, `hung_chain(pc, a, b, sag, R, r, ring, clear)`, `lathe(pc, p, axis, prof, W, mat)` | not under a long cape: they come through it |
| necklace | `necklace(pc, drop, vee, lift, chain_r, cord, pendant, size, stone)` | `lift` = the clothes under it + 6 mm |

- **Hard plates are rigid on ONE bone.** Shared between two bones of a bending limb, a plate shrinks as it bends (a knee at 143 degrees: to a third). `armor_plate` prints `WARN` then.
- Plates, `scales` and `skin_layer` count as worn underneath for every cloth with `on_layers`; belts, pouches and fur do not.
- Tight leggings: `skin_layer(..., lift=0.006, extra=run_extra(0.006))`, or the skin shows high between the thighs in the run (`check.py`: OVER on `UpLeg`).
- Sleeves are a `skin_layer` of their own with `uv=arm_uv, period=0.28`: mail or weave made in one piece with the body stretches along the arms.
- With `parallel.py` the back slot is built with legs, chest and waist, and also clears their `is_layer` cloths (as shaped, before solving).

**Layers.** Anything worn over other clothes needs `cloth.on_layers = <metres>` (vest 0.0065, sash 0.006, belt 0.018, hanging ends 0.012). The solver then clears the clothes underneath too. `skin_layer` counts as
underneath by itself; mark a sleeve with `is_layer = True`. Without this the shirt comes through the vest as soon as the arm goes down.

A `Cloth` is a grid `P[v, u]` with UVs and weights. Append `(piece, cloth, trim_function)` to `CLOTHS`: the solver first makes it clear the body on every run and walk frame, then the trim function adds edges and
ornaments, so they sit on the final cloth. `margin` = clearance, `weight_fix` = how far weights may move toward the skin, `max_off` = how far the shape may be pushed, `hidden = True` = draw it only through its trim
function (for `plate`).

## A6. Mistakes already made: do not repeat them

- **Plate helmets too big (owner, 2026-12-23: a consistent fault, applies to every plate outfit).** The builders' default lifts (0.014 to 0.019) make a bucket. Start a closed helmet from the male plate tier 1:
  `visor_helmet(lift=0.008, thick=0.003, top=0.009, peak=0.006, crest=0.010, prow=0.034, tail=0.010, chin=1.618, neck=1.645)` = steel 0.25 wide (pivots included), 0.32 deep, 0.31 high on a head 0.21 wide over the ears. Not
  larger than that. The ears set the narrowest width. Compare helmet height to total height with the picture (tier 1: 15 %). Under a small visor put mail over the jaw, or skin shows there in the run.
- **Too loose and wide.** The first skirt stood off the hips. Hug the body: 7-8 mm at the hips, layers under 1 cm apart there, then widen gently.
- **The front of the skirt stuck out.** A cone round the body axis stands off the legs between the thighs. Cloth falls straight down from the furthest point above it.
- **Stiff or dented cloth** comes from the solver pushing the shape. Fix weights first, shapes last; look at the rest pose again after solving.
- **Gores that cross the middle** get cut by the other thigh.
- **Behind the knee** share the weights by the angle round the joint, not by height (`skirtW` does).
- **Both ears stuck out of the hood while the check said PASS:** a small bare spot is a tiny share. Hence the second limit, and the close-up of the head from the side.
- **Judging only at rest:** armhole and shoulder faults show only with the arm down.
- **Judging only the whole outfit:** the vest's shoulder straps climbed the head as two spikes and the hood hid it. Look at every piece alone, from the back too, before showing it. The owner does.
- The solver's own "inside body" numbers stay high in body folds (hip crease, back of the knee). Trust `check.py` and the pictures.
- Closed tubes (`wrap=True`) need one UV column more than points, for the seam; otherwise the texture of everything built later is scrambled.
- Layers that share the hips must use the same fold function (`fold`), or they cut through each other in patches of colour.
- Side-projected texture on woven cloth shows patches where the direction changes; wrap it round the limb instead.
- Keep material colours in one hue with real grain; blotchy contrast and strong mottling on velvet or plain cloth look dirty and cheap. Aged metal is darker and browner than you expect.

---

# Part B. Install it in the game

Every cloth, shoe and veil of the source survives, no bare skin is hidden, the headpiece sits on the hair, and pieces mix and match. No fitting per animation is needed: the game plays its clips on one shared skeleton.

**Rule: an install counts only when Step 1 prints `INSTALL CHECK PASS` and the pictures of Step 4 match the source, piece by piece.**

## B1. What the source `.glb` must be

- **Skeleton:** Rigged to the exact active base armature:
  - **Female:** `rig_f` matching `Rigged_Female_longarm.glb` (52 Mixamo bones, long-arm proportions).
  - **Male:** `rig_m` matching `Rigged Male with Animations.glb` (Mixamo bones).
- **Mesh names:** `<S>_<slot>_<OUTFIT>`, with `.L` / `.R` for feet, hands and rings (table in A1).
- **PBR Materials:** Principled BSDF with Albedo (`_col`), Normal (`_nrm`), and ORM (`_orm`: R=AO, G=Roughness, B=Metallic). Multiple material slots per mesh are fully supported.
- **No Helper Junk Needed:** Stray helper objects (e.g., `Icosphere`, `body_f`) are stripped automatically by the installer.

**Check the source first.** The installer cannot repair a faulty source. Look at every piece close up, front, side and back (a patch of the wrong texture, a missing part, skin through the cloth). If something is wrong, tell the owner; a rebuilt source needs approval 2 again (A4, step 9) before its re-export. Keep the old `.glb`.
- An outfit made with Part A: the owner must have approved the finished outfit (A4, step 9), and its export (A4, step 10) must have printed `EXPORT PASS`. Without that approval, do not install.
- Write down what each piece is made of (for example feet: slipper leather, cords, coins). You compare this list with the check in Step 1 and the pictures in Step 4.

## B2. Steps

> The commands are for the main folder `A:\IdleRealm`; the installer writes into the repo it stands in. Follow them in order and leave none out.

### Step 0 — Re-installing? Remove the old install first
Delete `assets/hero3d/outfits/<S>_<OUTFIT>*`, `assets/hero3d/masks/<S>_<OUTFIT>_*`, `assets/hero3d/hair/<S>_*_on_<OUTFIT>*` (with their `.import` files), and the outfit's entries in `assets/hero3d/manifest.json`. Old masks left behind keep hiding skin.

### Step 1 — Run the Blender outfit installer

```powershell
A:\Tools\blender\blender.exe -b --factory-startup --python-exit-code 1 --python A:\IdleRealm\tools\blender\install_outfit_glb.py -- `
  --glb="A:\IdleRealm\3d assets\56 outfits\working\<SEX>\<OUTFIT>\model\<S>_<OUTFIT>.glb" `
  --sex=<SEX> `
  --outfit=<OUTFIT>
```

Choose the headpiece option:

| Headpiece | Option |
|---|---|
| open: circlet, tiara, veil, headband | `--open-crown` (seats it on the full hair, tucks in what would come through) |
| hat or hood with hair showing | none (hair squashed under the hat) |
| closed helmet, hood or wrap with no hair showing | `--skip-hair`, and add `"<OUTFIT>"` to `hero.hair_hidden_by.<S>` in `data/looks.json` |

Open shoes need no option any more: only skin well inside the shoe is hidden.

Armour of overlapping scales: add `--detail=2` (twice the triangles), or the scales get gaps. Compare the installed `.glb` with the source `.glb` before looking for the fault in the model.

**What it does** (`install_outfit_glb.py`, quality steps in `install_quality.py`):
1. **Body masks** (`assets/hero3d/masks/<S>_<OUTFIT>_<slot>.png`, 128×128). They hide skin **only** where cloth lies on it (closer than 2.2 cm) and stop 2.2 cm **inside** every garment edge, because one mask pixel covers 1.4 cm of skin and cloth moves. Coins, cords and fringes never count as cover; loose sleeves and skirts hide nothing. A pixel that also paints bare skin is never hidden, down to skin smaller than a pixel (fingers). These masks are the only thing that hides skin: `hero_3d_sprite.gd` has no rules by outfit name.
2. **Headpiece and hair** (see the table).
3. **Simplifies part by part, never the piece as a whole.** Each part (cloth, trim, small parts) gets its own share of the budget by area and detail, so hundreds of coins cannot push out the cloth. Coins become 8-sided plates with the same picture; parts under one screen pixel (6.6 mm) go. Smooth shading is copied from the full-detail piece. Budgets in triangles per mesh: chest 14,000, legs 16,000, waist 11,000, head 6,000, feet and hands 3,000 each side, neck 2,000, ring 800. Lower quality tiers use the mesh LODs Godot makes on import.
4. **Textures by area:** at most one million pixels each, up to 2048 on the long side (`4096×1024` becomes `2048×512`, not `1024×256`). WebP 88.
5. Exports the outfit and the hair, and registers both in `assets/hero3d/manifest.json`.
6. **INSTALL CHECK**: prints, per piece and material, the triangles before and after and the share of its surface that was kept. It **fails** when a cloth keeps under 80 % (trims under 30 %) or the masks hide more than 10 cm² of bare skin.

`INSTALL CHECK FAIL` → fix the cause, then Step 0 and Step 1 again. Do not go on, and do not raise the limits.

---

### Step 2 — Register the Outfit in Game Data
Add the equippable gear pieces and outfit display name so players and character creation can equip the set (and mix-and-match individual pieces):

1. **`data/gear.json` → `"outfit_pieces"`:** Add one entry per slot present in the `.glb`:
   ```json
   "outfit_nomad_head":  { "name": "Nomad Veil",     "slot": "head",  "outfit": "nomad", "sexes": "f", "meshy": "nomad_head",  "armor": 0.0, "value": 10, "weight": 1, "family": "cloth", "icon": "cap",         "hues": "desert" },
   "outfit_nomad_chest": { "name": "Nomad Bodice",   "slot": "chest", "outfit": "nomad", "sexes": "f", "meshy": "nomad_chest", "armor": 0.0, "value": 10, "weight": 1, "family": "cloth", "icon": "cloth_armor", "hues": "desert" },
   "outfit_nomad_waist": { "name": "Nomad Scarf",    "slot": "waist", "outfit": "nomad", "sexes": "f", "meshy": "nomad_waist", "armor": 0.0, "value": 10, "weight": 1, "family": "cloth", "icon": "sash",        "hues": "desert" },
   "outfit_nomad_legs":  { "name": "Nomad Skirt",    "slot": "legs",  "outfit": "nomad", "sexes": "f", "meshy": "nomad_legs",  "armor": 0.0, "value": 10, "weight": 1, "family": "cloth", "icon": "cloth_armor", "hues": "desert" },
   "outfit_nomad_feet":  { "name": "Nomad Slippers", "slot": "feet",  "outfit": "nomad", "sexes": "f", "meshy": "nomad_feet",  "armor": 0.0, "value": 10, "weight": 1, "family": "cloth", "icon": "boots",       "hues": "desert" }
   ```
   - Both sexes installed: `"sexes": "fm"`, and `"name_m"` beside `"name"` where his piece is called differently (`"name": "Nomad Skirt", "name_m": "Nomad Trousers"`). A piece only one sex has keeps `"f"` or `"m"` (`outfit_nomad_hands`).
   - **These items already exist and wait for new art** (the old outfits were removed on 2026-12-21; crafting, shops, classes, quests and magic items use them): the pieces of `plate`, `chainmail`, `common` and `mage` in `gear.json`, and
     `outfit_blacksmith_waist`. Give the new outfit the same id and they show it; keep their numbers, add no second entry. Until then a hero wearing one shows the bare body there. `"meshy"` / `"meshy_m"` name the art a piece
     is drawn with: chainmail hands and feet use plate's, his chainmail waist plate's and his chainmail legs leather's; point them at chainmail's own once it exists. The leather of both sexes is named `leather_tier_2` (also worn for the plain leather items, until a new tier 1 is made) (files, meshes, `"outfit"`, `"meshy"`), its item ids stay `outfit_leather_<slot>`.
2. **`data/looks.json` → `"hero"`:**
   - Append `"<OUTFIT>"` to `"outfits"`.
   - Add `"<OUTFIT>": "<Display Name>"` to `"outfit_names"`.

---

### Step 3 — Import into Godot & set the pictures for the phone
Run Godot's headless importer to extract textures and build `.import` caches, then run `tools/hero3d_imports.py`: it sets every new picture to Basis Universal, 512 wide (skin and face 1024). Lossy WebP, used until 2026-12-25, is as small in the download but took 15 times the graphics memory:

```powershell
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --headless --path A:\IdleRealm --import
python A:\IdleRealm\tools\hero3d_imports.py
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --headless --path A:\IdleRealm --import
```
The second import is needed: the script only changes the settings, the import applies them.

---

### Step 4 — Visual QA Capture & Verification (All Animations)
Capture Front / Side / Back and **every animation** at the highest tier **and at a phone's resolution**. At the plain 720×1280 window the hero is only 130 pixels tall, which hides faults and makes a good install look poor.

```powershell
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm --resolution 1440x2560 -- `
  "--hero3d-capture=<FOLDER>/preview/in_game" --hero3d-outfit=<OUTFIT> --female=1 --seed=7 --zoom=1.5
```
(`--female=0` for a male outfit. `tools/hero3d_outfit_capture.gd` writes `front.png`, `side.png`, `back.png` and 12 frames of every animation that sex has.)

**First put the front view beside the source** (same angle, zoomed in) and go through your list from B1: every item must be there. Then the animations.

Inspect the rendered frames & GIFs against the **AAA Visual Checklist**:
- [ ] **Nothing missing against the source**: every cloth, shoe, veil, scarf and trim.
- [ ] **No holes in the body**: look at the wrists, shoulders, neck, waist and ankles, wherever a garment ends. The ground showing through is a mask fault.
- [ ] **Zero skin clipping** in Front/Side/Back, Run, Slash, Heavy 2H, Cast, and Die.
- [ ] **Zero hair or scalp clipping** through the headpiece/hat/veil.
- [ ] **Zero stretched vertices / knee or skirt spikes** during deep leg bends (`Run_03`, `Right_Hand_Sword_Slash`, `Dead`).
- [ ] **Rich, non-washed-out colors & material contrast** (fabric folds, gold/metal trim, normal-map detail crisp at `512px` voxelized High tier).
- [ ] **Clean weapon & offhand clearance** across 1H, 2H polearm, bow, shield, torch, spellbook, and gathering animations.

### Step 5 — Show the owner
Show the owner front, side, back and the animations, with every fault you see. Commit nothing unless asked.

### Step 6 — File it away
Only when the outfit is complete: `INSTALL CHECK PASS`, and the owner has seen it in the game and has no more fixes. Until then everything stays in `working`.
1. Move the owner's original picture **and every additional reference image provided by the owner during the design process** (per-piece breakdown sheets, extra angles, detail references, etc.) from `working/<SEX>/<OUTFIT>/` to `inputs/<SEX>/<OUTFIT>/`.
2. Move the rest of the folder, whole, from `working/<SEX>/<OUTFIT>/` to `installed/<SEX>/<OUTFIT>/`. Same `<SEX>` and same `<OUTFIT>` name in both.
3. Check: nothing of this outfit is left in `working`; `inputs` has the original picture plus all owner-provided design/per-piece reference images; `installed` has `source/`, `model/` and `preview/`.

---

# Part C. Troubleshooting

## C1. Symptoms and fixes

| Symptom in Visual QA | Fix |
| :--- | :--- |
| A cloth, veil or shoe is missing or in tatters | The check of Step 1 must have failed: read its lines. Never decimate a whole piece with one ratio. |
| A hole in the body beside a garment (ground visible at a wrist, shoulder, waist) | The mask reaches bare skin. Make `inset` in `install_quality.bake_masks` larger (0.022 → 0.030). Never grow a mask outward. If the hidden area does not change, the edge is not the cause: find where the hidden skin is first. |
| Skin pokes through tight cloth in a sprint | First check the source with the outfit tools' `check.py`. Then make `inset` smaller (0.022 → 0.016), run Step 1 again and look for holes. |
| Circlet or tiara buried in the hair, bald scalp under it | `--open-crown`. |
| Hair comes through a veil | `--open-crown`; raise `gap` in `install_quality.tuck_hair`. |
| Trims look like broken specks | Look at 1440×2560 first. If still so, the trim is thinner than a screen pixel (6 mm): make it bolder in the source. |
| Hair pokes through a closed hood/helmet | Add `"<OUTFIT>"` to `hero.hair_hidden_by.<S>` in `data/looks.json` (hides hair completely under the hood/helm). |
| Skirt/legs clip or spike during `Run_03` | Transfer & smooth leg weights from `body_<S>` (`DATA_TRANSFER POLYINTERP_NEAREST` + 6× weight smooth + optional `0.008–0.015m` outward `DISPLACE` clearance below hips). |
| Headpiece lags or stretches during `Run_03` | Lock rigid hat/crown/helm vertices 100% to `mixamorig:Head` (keep flowing veils weighted smoothly to `Head` + `Neck`/`Spine2`). |
| Outfit looks too dark or overly glossy | Check ORM texture channels: R=AO (avoid near-0), G=Roughness (`0.55–0.90` for cloth/leather, `0.25–0.45` for polished metal), B=Metallic (`0.0` for cloth/skin, `0.7–1.0` for metal). |
| Sheer cloth (gauze, veil) looks solid | Known limit: `hero3d_lit.gdshader` has no transparency. Choose the cloth's colour for a solid look. |

## C2. What was wrong before (first nomad installs, 2026-12-21)

| Fault in game | Cause | Now |
|---|---|---|
| Veil and slippers gone, scarf and bodice in tatters | One small budget (900 to 3,500) for a whole piece. Coins cannot shrink, so the cloth did: scarf 32,116 → 16 triangles, bodice 29,800 → 135, veil and slippers → 0. Nothing checked it. | Budget per part, larger budgets, INSTALL CHECK |
| No body at the wrists and shoulders | Masks took any garment up to 4.5 to 8.5 cm away as cover, coins and loose sleeves too, then grew **outward** past the edges: about 3,000 cm² of bare skin hidden. | Only close cloth, 2.2 cm inside the edges, bare skin measured |
| Circlet buried in the hair | `--open-crown` copied the full hair but left the headpiece where it was, on the bald head. | Headpiece seated on the hair |
| Embroidery blurred | Textures cut to 1024 on the long side, so 4:1 sheets fell to 256 high. | Limit by area |
| Wrong patch on a shoulder strap | Already in the source; the guide asked for no look at it. | Source check in B1 |
| Faults not seen in the test pictures | Captured at 130 pixels tall, no comparison with the source. | Phone resolution, side by side |
| 15 cm² of hand skin hidden on the male | Hand triangles smaller than a mask pixel were not counted as bare, and share pixels with the chest. | The pixels such skin is drawn from are kept clear |
| Two spikes beside his head | The shoulder strap was measured by a ray from above the ears, which hit the head first. | `shoulder_band` measures from under the jaw |

---

# Part D. Body measurements

## D1. Female body

Made by `tools/blender/outfit56/measure_body.py` from `art_src/characters/female/working/Rigged_Female_longarm.glb`. Metres, T-pose, floor z = 0.
Measured on the body turned upright, as the outfit tools show it to you (the file itself leans 6 degrees back).
The body faces -y, its left is +x. The tables give the left side.

Mesh: 45798 vertices, 75726 triangles, 52 bones (`mixamorig:` names), object transforms identity. Height 1.902, arm span x +-0.909, y -0.248 (toes, face side) to 0.061.

### Bones (head -> tail)

| Bone | head x, y, z | tail x, y, z |
|---|---|---|
| Hips | -0.000, -0.061, 1.147 | -0.000, -0.056, 1.237 |
| Spine | -0.000, -0.056, 1.237 | -0.000, -0.051, 1.335 |
| Spine1 | -0.000, -0.051, 1.335 | -0.000, -0.041, 1.455 |
| Spine2 | -0.000, -0.041, 1.455 | -0.000, -0.026, 1.587 |
| Neck | -0.000, -0.026, 1.591 | -0.000, -0.035, 1.680 |
| Head | -0.000, -0.035, 1.680 | -0.000, -0.044, 1.768 |
| LeftShoulder | 0.052, -0.024, 1.576 | 0.163, -0.014, 1.548 |
| LeftArm | 0.163, -0.014, 1.548 | 0.439, -0.028, 1.509 |
| LeftForeArm | 0.439, -0.028, 1.509 | 0.706, -0.056, 1.515 |
| LeftHand | 0.706, -0.056, 1.515 | 0.759, -0.063, 1.509 |
| LeftUpLeg | 0.111, -0.079, 1.101 | 0.119, -0.055, 0.588 |
| LeftLeg | 0.119, -0.055, 0.588 | 0.156, -0.040, 0.097 |
| LeftFoot | 0.156, -0.040, 0.097 | 0.171, -0.172, 0.001 |
| LeftToeBase | 0.171, -0.172, 0.001 | 0.186, -0.304, -0.095 |

### Torso, hips, legs: distance from the axis (0, cy(z)) at angle theta

`cy(z)` = -0.010, -0.043, -0.065, -0.056, -0.057 at z = 0.096, 0.596, 1.096, 1.298, 1.499 (straight between). Arms left out. `-` = nothing hit (between the legs, or the armpit).

| z | 0 | 15 | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 150 | 165 | 180 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.62 | 0.027 | 0.027 | 0.027 | 0.030 | 0.036 | 0.040 | 0.045 | 0.057 | 0.087 | 0.091 | 0.088 | 0.082 | 0.082 |
| 1.58 | 0.024 | 0.027 | 0.037 | 0.039 | 0.049 | 0.071 | 0.141 | - | 0.168 | 0.131 | 0.113 | 0.098 | 0.093 |
| 1.55 | 0.052 | 0.054 | 0.059 | 0.067 | 0.083 | 0.127 | - | - | - | 0.148 | 0.127 | 0.108 | 0.099 |
| 1.52 | 0.072 | 0.074 | 0.081 | 0.095 | 0.121 | 0.158 | - | - | - | 0.151 | 0.131 | 0.112 | 0.102 |
| 1.49 | 0.087 | 0.097 | 0.117 | 0.139 | 0.150 | 0.153 | 0.147 | - | 0.178 | 0.148 | 0.130 | 0.112 | 0.101 |
| 1.46 | 0.101 | 0.131 | 0.154 | 0.164 | 0.161 | 0.145 | 0.147 | 0.177 | 0.164 | 0.142 | 0.125 | 0.107 | 0.097 |
| 1.43 | 0.113 | 0.150 | 0.175 | 0.180 | 0.166 | 0.156 | 0.151 | 0.161 | 0.150 | 0.134 | 0.116 | 0.099 | 0.090 |
| 1.40 | 0.141 | 0.154 | 0.176 | 0.180 | 0.164 | 0.153 | 0.151 | 0.148 | 0.137 | 0.120 | 0.102 | 0.089 | 0.080 |
| 1.37 | 0.137 | 0.140 | 0.148 | 0.160 | 0.157 | 0.148 | 0.143 | 0.138 | 0.124 | 0.106 | 0.091 | 0.082 | 0.079 |
| 1.34 | 0.128 | 0.141 | 0.144 | 0.149 | 0.146 | 0.140 | 0.134 | 0.123 | 0.106 | 0.087 | 0.075 | 0.068 | 0.066 |
| 1.31 | 0.127 | 0.140 | 0.145 | 0.148 | 0.143 | 0.135 | 0.123 | 0.106 | 0.085 | 0.069 | 0.058 | 0.047 | 0.039 |
| 1.28 | 0.124 | 0.133 | 0.135 | 0.141 | 0.137 | 0.129 | 0.114 | 0.093 | 0.072 | 0.058 | 0.046 | 0.035 | 0.031 |
| 1.24 | 0.119 | 0.126 | 0.126 | 0.135 | 0.137 | 0.130 | 0.115 | 0.090 | 0.066 | 0.052 | 0.041 | 0.032 | 0.029 |
| 1.20 | 0.109 | 0.128 | 0.127 | 0.140 | 0.151 | 0.149 | 0.136 | 0.114 | 0.083 | 0.065 | 0.054 | 0.044 | 0.039 |
| 1.16 | 0.127 | 0.130 | 0.130 | 0.142 | 0.160 | 0.160 | 0.154 | 0.141 | 0.120 | 0.096 | 0.079 | 0.068 | 0.063 |
| 1.12 | 0.120 | 0.122 | 0.125 | 0.141 | 0.166 | 0.172 | 0.169 | 0.160 | 0.146 | 0.128 | 0.109 | 0.093 | 0.085 |
| 1.08 | 0.112 | 0.114 | 0.122 | 0.138 | 0.175 | 0.182 | 0.177 | 0.169 | 0.160 | 0.149 | 0.133 | 0.119 | 0.115 |
| 1.04 | 0.109 | 0.111 | 0.119 | 0.141 | 0.183 | 0.191 | 0.185 | 0.175 | 0.166 | 0.156 | 0.142 | 0.124 | 0.117 |
| 1.00 | 0.101 | 0.099 | 0.098 | 0.146 | 0.190 | 0.198 | 0.193 | 0.181 | 0.170 | 0.155 | 0.136 | 0.114 | 0.099 |
| 0.95 | - | - | 0.096 | 0.164 | 0.196 | 0.205 | 0.197 | 0.180 | 0.161 | 0.137 | 0.102 | - | - |
| 0.90 | - | - | 0.092 | 0.171 | 0.199 | 0.205 | 0.196 | 0.172 | 0.136 | 0.084 | - | - | - |
| 0.80 | - | - | - | 0.161 | 0.194 | 0.199 | 0.187 | 0.163 | 0.113 | - | - | - | - |
| 0.70 | - | - | - | 0.137 | 0.176 | 0.189 | 0.181 | 0.155 | - | - | - | - | - |
| 0.60 | - | - | - | - | 0.160 | 0.169 | 0.182 | 0.158 | - | - | - | - | - |
| 0.50 | - | - | - | - | - | 0.178 | 0.198 | 0.189 | - | - | - | - | - |
| 0.40 | - | - | - | - | - | 0.190 | 0.210 | 0.202 | - | - | - | - | - |
| 0.30 | - | - | - | - | - | 0.188 | 0.203 | 0.183 | - | - | - | - | - |
| 0.20 | - | - | - | - | - | 0.184 | 0.192 | - | - | - | - | - | - |
| 0.13 | - | - | - | - | - | 0.187 | 0.184 | - | - | - | - | - | - |

### Head: distance from the line x 0, y -0.048

| z | 0 | 15 | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 150 | 165 | 180 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.88 | 0.074 | 0.072 | 0.068 | 0.064 | 0.061 | 0.059 | 0.059 | 0.062 | 0.064 | 0.067 | 0.068 | 0.068 | 0.068 |
| 1.86 | 0.096 | 0.094 | 0.088 | 0.083 | 0.079 | 0.077 | 0.077 | 0.079 | 0.082 | 0.085 | 0.086 | 0.086 | 0.086 |
| 1.84 | 0.108 | 0.106 | 0.101 | 0.093 | 0.088 | 0.085 | 0.086 | 0.089 | 0.092 | 0.095 | 0.096 | 0.096 | 0.097 |
| 1.82 | 0.114 | 0.113 | 0.108 | 0.098 | 0.091 | 0.089 | 0.089 | 0.093 | 0.096 | 0.100 | 0.101 | 0.102 | 0.102 |
| 1.80 | 0.117 | 0.116 | 0.112 | 0.099 | 0.091 | 0.089 | 0.089 | 0.093 | 0.097 | 0.101 | 0.103 | 0.104 | 0.104 |
| 1.78 | 0.118 | 0.116 | 0.114 | 0.100 | 0.091 | 0.087 | 0.087 | 0.090 | 0.094 | 0.098 | 0.100 | 0.101 | 0.102 |
| 1.76 | 0.114 | 0.104 | 0.107 | 0.101 | 0.093 | 0.084 | 0.082 | 0.102 | 0.088 | 0.092 | 0.094 | 0.095 | 0.095 |
| 1.74 | 0.125 | 0.105 | 0.106 | 0.101 | 0.091 | 0.080 | 0.084 | 0.074 | 0.078 | 0.082 | 0.084 | 0.085 | 0.085 |
| 1.70 | 0.120 | 0.107 | 0.097 | 0.087 | 0.079 | 0.066 | 0.056 | 0.059 | 0.060 | 0.062 | 0.063 | 0.064 | 0.064 |
| 1.66 | 0.103 | 0.094 | 0.070 | 0.043 | - | - | - | - | - | - | - | - | - |

### Arm: section at distance x from the midline

| x | centre y | centre z | y from..to | z from..to |
|---|---|---|---|---|
| 0.18 | -0.021 | 1.544 | -0.080..0.039 | 1.488..1.601 |
| 0.22 | -0.017 | 1.539 | -0.067..0.032 | 1.482..1.595 |
| 0.26 | -0.019 | 1.526 | -0.065..0.027 | 1.473..1.579 |
| 0.30 | -0.021 | 1.515 | -0.066..0.023 | 1.470..1.561 |
| 0.35 | -0.023 | 1.511 | -0.064..0.018 | 1.471..1.552 |
| 0.39 | -0.025 | 1.510 | -0.063..0.013 | 1.472..1.548 |
| 0.44 | -0.024 | 1.507 | -0.060..0.012 | 1.469..1.544 |
| 0.50 | -0.030 | 1.508 | -0.064..0.005 | 1.468..1.549 |
| 0.55 | -0.034 | 1.508 | -0.068..-0.001 | 1.471..1.545 |
| 0.60 | -0.041 | 1.508 | -0.071..-0.011 | 1.476..1.539 |
| 0.65 | -0.049 | 1.512 | -0.076..-0.022 | 1.485..1.538 |
| 0.70 | -0.059 | 1.515 | -0.091..-0.026 | 1.493..1.537 |

### Foot

x 0.120..0.250, y -0.248 (toes)..0.024 (heel), top z 0.116. 

### Clips in the body GLB (24 fps)

| Clip | frames |
|---|---|
| Archery_Shot_1 | 0..24 |
| Attack | 0..67 |
| Casual_Walk | 0..100 |
| Combat_Stance | 0..40 |
| Dead | 0..71 |
| Female_Bend_Over_Pick_Up_Inspect | 0..92 |
| Heavy_Hammer_Swing | 0..44 |
| Right_Hand_Sword_Slash | 0..36 |
| Roll_Dodge | 0..44 |
| Run_03 | 0..19 |
| Running | 0..15 |
| Shield_Push_Left | 0..56 |
| Sit_and_Drink | 0..268 |
| Sleep_Normally | 0..40 |
| Stand_and_Drink | 0..212 |
| Walking | 0..24 |
| mage_soell_cast_3 | 0..80 |

### How far the run moves her (Run_03 and Running, every frame)

| Joint (left) | least | most (degrees) |
|---|---|---|
| thigh forward (+) / back (-) | -46 | 53 |
| knee bend | 4 | 143 |
| elbow bend | 60 | 112 |
| upper arm from T-pose | 47 | 98 |

## D2. Male body

Made by `tools/blender/outfit56/measure_body.py` from `reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb`. Metres, T-pose, floor z = 0.
Measured on the body turned upright, as the outfit tools show it to you (the file itself leans 6 degrees back).
The body faces -y, its left is +x. The tables give the left side.

Mesh: 40534 vertices, 70122 triangles, 28 bones (`mixamorig:` names), object transforms identity. Height 1.900, arm span x +-0.946, y -0.244 (toes, face side) to 0.081.

### Bones (head -> tail)

| Bone | head x, y, z | tail x, y, z |
|---|---|---|
| Hips | 0.000, -0.066, 1.057 | 0.000, -0.054, 1.155 |
| Spine | 0.000, -0.054, 1.155 | 0.000, -0.052, 1.275 |
| Spine1 | 0.000, -0.052, 1.275 | 0.000, -0.045, 1.418 |
| Spine2 | 0.000, -0.045, 1.418 | 0.000, -0.031, 1.568 |
| Neck | 0.000, -0.031, 1.568 | 0.000, -0.047, 1.649 |
| Head | 0.000, -0.047, 1.649 | 0.011, -0.080, 1.780 |
| LeftShoulder | 0.067, -0.029, 1.554 | 0.208, -0.025, 1.517 |
| LeftArm | 0.208, -0.025, 1.517 | 0.460, -0.022, 1.487 |
| LeftForeArm | 0.460, -0.022, 1.487 | 0.720, -0.045, 1.492 |
| LeftHand | 0.720, -0.045, 1.492 | 0.904, -0.041, 1.480 |
| LeftUpLeg | 0.096, -0.068, 0.997 | 0.126, -0.055, 0.521 |
| LeftLeg | 0.126, -0.055, 0.521 | 0.156, -0.033, 0.098 |
| LeftFoot | 0.156, -0.033, 0.098 | 0.195, -0.081, -0.012 |
| LeftToeBase | 0.195, -0.081, -0.012 | 0.226, -0.130, -0.017 |

### Torso, hips, legs: distance from the axis (0, cy(z)) at angle theta

`cy(z)` = -0.010, -0.055, -0.067, -0.083, -0.061, -0.042 at z = 0.096, 0.524, 0.995, 1.195, 1.348, 1.501 (straight between). Arms left out. `-` = nothing hit (between the legs, or the armpit).

| z | 0 | 15 | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 150 | 165 | 180 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.62 | 0.074 | 0.072 | 0.068 | 0.067 | 0.069 | 0.069 | 0.069 | 0.072 | 0.075 | 0.072 | 0.066 | 0.061 | 0.059 |
| 1.58 | 0.062 | 0.063 | 0.067 | 0.069 | 0.072 | 0.079 | 0.210 | 0.156 | 0.142 | 0.116 | 0.091 | 0.080 | 0.077 |
| 1.55 | 0.061 | 0.065 | 0.071 | 0.078 | 0.106 | 0.176 | - | - | 0.166 | 0.137 | 0.113 | 0.093 | 0.088 |
| 1.52 | 0.079 | 0.090 | 0.101 | 0.115 | 0.145 | 0.226 | - | - | 0.202 | 0.147 | 0.128 | 0.106 | 0.097 |
| 1.49 | 0.099 | 0.107 | 0.121 | 0.143 | 0.173 | 0.223 | - | - | 0.204 | 0.161 | 0.138 | 0.117 | 0.105 |
| 1.46 | 0.110 | 0.122 | 0.139 | 0.160 | 0.186 | 0.212 | - | - | 0.204 | 0.171 | 0.147 | 0.126 | 0.113 |
| 1.43 | 0.119 | 0.136 | 0.153 | 0.171 | 0.189 | 0.196 | 0.188 | - | 0.204 | 0.175 | 0.152 | 0.130 | 0.116 |
| 1.40 | 0.123 | 0.142 | 0.159 | 0.176 | 0.184 | 0.177 | 0.188 | 0.211 | 0.198 | 0.176 | 0.154 | 0.132 | 0.117 |
| 1.37 | 0.122 | 0.137 | 0.154 | 0.166 | 0.169 | 0.169 | 0.184 | 0.202 | 0.191 | 0.174 | 0.153 | 0.132 | 0.117 |
| 1.34 | 0.127 | 0.136 | 0.141 | 0.148 | 0.157 | 0.167 | 0.180 | 0.194 | 0.187 | 0.171 | 0.150 | 0.128 | 0.114 |
| 1.31 | 0.127 | 0.137 | 0.143 | 0.146 | 0.153 | 0.161 | 0.174 | 0.186 | 0.183 | 0.167 | 0.145 | 0.122 | 0.109 |
| 1.28 | 0.123 | 0.133 | 0.138 | 0.144 | 0.152 | 0.157 | 0.163 | 0.175 | 0.175 | 0.160 | 0.138 | 0.115 | 0.104 |
| 1.24 | 0.114 | 0.124 | 0.132 | 0.132 | 0.143 | 0.153 | 0.156 | 0.160 | 0.159 | 0.147 | 0.128 | 0.107 | 0.098 |
| 1.20 | 0.106 | 0.115 | 0.121 | 0.120 | 0.128 | 0.147 | 0.152 | 0.150 | 0.146 | 0.135 | 0.122 | 0.106 | 0.096 |
| 1.16 | 0.105 | 0.112 | 0.117 | 0.119 | 0.137 | 0.153 | 0.157 | 0.152 | 0.140 | 0.127 | 0.116 | 0.101 | 0.091 |
| 1.12 | 0.115 | 0.119 | 0.122 | 0.124 | 0.145 | 0.157 | 0.158 | 0.152 | 0.139 | 0.122 | 0.110 | 0.100 | 0.091 |
| 1.08 | 0.117 | 0.119 | 0.121 | 0.128 | 0.144 | 0.158 | 0.162 | 0.157 | 0.148 | 0.134 | 0.117 | 0.108 | 0.105 |
| 1.04 | 0.118 | 0.120 | 0.124 | 0.135 | 0.152 | 0.168 | 0.171 | 0.166 | 0.159 | 0.149 | 0.134 | 0.119 | 0.114 |
| 1.00 | 0.121 | 0.123 | 0.127 | 0.140 | 0.162 | 0.177 | 0.177 | 0.170 | 0.162 | 0.157 | 0.146 | 0.129 | 0.119 |
| 0.95 | 0.130 | 0.128 | 0.130 | 0.144 | 0.174 | 0.188 | 0.184 | 0.174 | 0.166 | 0.161 | 0.149 | 0.131 | 0.117 |
| 0.90 | 0.131 | 0.124 | 0.121 | 0.150 | 0.185 | 0.197 | 0.192 | 0.180 | 0.169 | 0.156 | 0.138 | 0.111 | 0.089 |
| 0.80 | - | - | 0.086 | 0.155 | 0.191 | 0.202 | 0.195 | 0.173 | 0.150 | 0.109 | - | - | - |
| 0.70 | - | - | - | 0.148 | 0.187 | 0.202 | 0.191 | 0.173 | 0.146 | - | - | - | - |
| 0.60 | - | - | - | 0.124 | 0.157 | 0.179 | 0.182 | 0.160 | - | - | - | - | - |
| 0.50 | - | - | - | - | - | 0.175 | 0.186 | 0.175 | - | - | - | - | - |
| 0.40 | - | - | - | - | - | 0.176 | 0.207 | 0.206 | 0.159 | - | - | - | - |
| 0.30 | - | - | - | - | - | 0.178 | 0.205 | 0.197 | - | - | - | - | - |
| 0.20 | - | - | - | - | - | 0.172 | 0.194 | 0.167 | - | - | - | - | - |
| 0.13 | - | - | - | - | - | 0.179 | 0.188 | - | - | - | - | - | - |

### Head: distance from the line x 0, y -0.078

| z | 0 | 15 | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 150 | 165 | 180 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.88 | 0.053 | 0.053 | 0.053 | 0.052 | 0.052 | 0.054 | 0.056 | 0.061 | 0.067 | 0.073 | 0.079 | 0.084 | 0.086 |
| 1.86 | 0.077 | 0.077 | 0.076 | 0.074 | 0.072 | 0.072 | 0.074 | 0.080 | 0.088 | 0.095 | 0.101 | 0.105 | 0.106 |
| 1.84 | 0.091 | 0.091 | 0.089 | 0.085 | 0.082 | 0.081 | 0.084 | 0.090 | 0.098 | 0.106 | 0.113 | 0.118 | 0.120 |
| 1.82 | 0.099 | 0.099 | 0.097 | 0.092 | 0.086 | 0.084 | 0.088 | 0.094 | 0.103 | 0.112 | 0.120 | 0.125 | 0.127 |
| 1.80 | 0.106 | 0.107 | 0.104 | 0.095 | 0.087 | 0.086 | 0.089 | 0.095 | 0.105 | 0.114 | 0.123 | 0.128 | 0.130 |
| 1.78 | 0.109 | 0.109 | 0.109 | 0.099 | 0.088 | 0.085 | 0.088 | 0.094 | 0.103 | 0.113 | 0.122 | 0.127 | 0.129 |
| 1.76 | 0.105 | 0.096 | 0.100 | 0.097 | 0.090 | 0.086 | 0.088 | 0.105 | 0.099 | 0.109 | 0.118 | 0.123 | 0.124 |
| 1.74 | 0.115 | 0.096 | 0.099 | 0.099 | 0.093 | 0.086 | 0.085 | 0.100 | 0.094 | 0.102 | 0.110 | 0.115 | 0.116 |
| 1.70 | 0.111 | 0.103 | 0.099 | 0.091 | 0.085 | 0.080 | 0.076 | 0.075 | 0.081 | 0.085 | 0.090 | 0.094 | 0.094 |
| 1.66 | 0.099 | 0.096 | 0.088 | 0.079 | 0.073 | 0.065 | 0.062 | 0.069 | 0.075 | 0.080 | 0.086 | 0.088 | 0.087 |

### Arm: section at distance x from the midline

| x | centre y | centre z | y from..to | z from..to |
|---|---|---|---|---|
| 0.22 | -0.024 | 1.508 | -0.100..0.051 | 1.437..1.580 |
| 0.26 | -0.021 | 1.502 | -0.084..0.042 | 1.433..1.570 |
| 0.30 | -0.018 | 1.490 | -0.082..0.045 | 1.426..1.555 |
| 0.35 | -0.022 | 1.483 | -0.082..0.039 | 1.428..1.538 |
| 0.39 | -0.025 | 1.484 | -0.081..0.031 | 1.433..1.535 |
| 0.44 | -0.023 | 1.486 | -0.071..0.025 | 1.439..1.533 |
| 0.50 | -0.013 | 1.487 | -0.055..0.029 | 1.432..1.542 |
| 0.55 | -0.020 | 1.488 | -0.062..0.023 | 1.435..1.541 |
| 0.60 | -0.024 | 1.489 | -0.064..0.017 | 1.444..1.534 |
| 0.65 | -0.031 | 1.492 | -0.067..0.005 | 1.456..1.528 |
| 0.70 | -0.043 | 1.496 | -0.076..-0.010 | 1.467..1.524 |

### Foot

x 0.119..0.252, y -0.244 (toes)..0.030 (heel), top z 0.108. 

### Clips in the body GLB (24 fps)

| Clip | frames |
|---|---|
| Archery_Shot_1 | 0..24 |
| Attack | 0..67 |
| Casual_Walk | 0..100 |
| Combat_Stance | 0..40 |
| Dead | 0..71 |
| Heavy_Hammer_Swing | 0..44 |
| Male_Bend_Over_Pick_Up | 0..172 |
| Right_Hand_Sword_Slash | 0..36 |
| Roll_Dodge | 0..44 |
| Run_03 | 0..19 |
| Running | 0..15 |
| Shield_Push_Left | 0..57 |
| Sit_and_Drink | 0..268 |
| Sleep_Normally | 0..41 |
| Stand_and_Drink | 0..213 |
| Walking | 0..25 |
| mage_soell_cast_3 | 0..80 |

### How far the run moves him (Run_03 and Running, every frame)

| Joint (left) | least | most (degrees) |
|---|---|---|
| thigh forward (+) / back (-) | -43 | 51 |
| knee bend | 0 | 143 |
| elbow bend | 58 | 111 |
| upper arm from T-pose | 49 | 98 |
