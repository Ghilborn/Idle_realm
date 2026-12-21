# Torch as an off-hand item (owner 2026-12-19)

Owner: "torch should only take up the offhand slot so they can still equip something". Design and cost only: no game code, data or batch was changed. Feasibility stills and audit: `build/anim_review13/` (script `torch_sword.py`, logs `female.log` / `male.log`, contact sheets `sheet_<sex>_<clip>.png`).

## 1. What the code does today (read, not guessed)

- `data/gear.json`: the torch is already `"slot": "offhand"` (`offhand_layer` and `meshy` "torch", light 230 px). Shields, quivers and spellbooks share that slot, so a torch already excludes them (a torch standing in for a book or shield is `Hero._offhand_by_day`, put back at dawn).
- Hands rule today: `Gear.is_two_handed(id)` reads `combat.json` `weapons.<base>.two_handed`. It is enforced in `Hero.hands_rule` (hero.gd ~1883), `Hero._equip` (~2012-2022), the save restore (~3093), `Economy.upgrade_gain` (economy.gd 122-153) and `Archetypes` (archetypes.gd 111). All of them test only spellbook, shield and dual-wield dagger against a two-hander. **A torch is not in any of them**, so today a torch can sit with a bow's quiver slot taken, a staff, a bardiche, etc.
- Night logic `Hero._update_light` (hero.gd ~4494-4510): takes the torch out when it is dark if `hand_free = not is_quiver(off)`; it never looks at the weapon.
- `Hero._offhand_layer()` (hero.gd 2035): while a tool is held the off-hand layer is hidden, except that a torch stays up for any tool but the fishing rod ("a torch stays up while a pick or axe is swung"). So the rod exclusion exists for the picture already.
- Art class choice: `HeroLook.effective_class(weapon_layer, offhand_layer)` (hero_look.gd 197): bow or pole weapon first, then a shield or spellbook off-hand, else the weapon's class (`gear.json` `class`). `HeroLook.CLASS_SHEETS = [bow, shield, pole, book]`: **`torch` is not a class sheet yet**, so the torch art (`meshy_<s>_arms_torch_*`) is not wired.
- `HeroSprites` compose (hero_sprites.gd ~700-830): a class arms sheet that lacks an anim falls back to the plain arms sheet; an off-hand layer whose sheet lacks the anim is simply not drawn (`continue`, no fallback). So a torch sheet with only some anims draws the torch in those anims and stows it in the rest, with no extra code.
- Attack anim per weapon: `WEAPON_ANIM` (sword/mace slash, dagger/spear stab->slash, battle_axe chop, pickaxe mine, spell_focus throw->cast, `ATTACK_FALLBACK` mine -> heavy, slash).
- Batch (`tools/blender/char_pipeline/batch_2x_plan.py`, `build/batch_2x/jobs.txt`, 1161 jobs, 130 machine h): the **torch class** is 10 jobs: grip (`grip_torch.py`, then `torch_upright.py`), vox `d0_c_torch_common` (slots chest,hands,torch; stance 8, run 16, slash 12 = 36 poses), render of three layers only: `meshy_<s>_arms_torch_{move,fight}`, `meshy_torch_torch_*`, `meshy_torch_flame_torch_*`. 1h weapons and tools are separate item layers (`d0_w1h_short`: sword, dagger, battle_axe, mace, wand, smith_hammer, pickaxe, wood_axe, fishing_rod; `d0_w1h_long`: spear, magic_staff; `d0_w1h_focus`) drawn over the shared `meshy_<s>_arms` sheet.
- **Right arm in the torch clips = the 1h class's right arm.** `grip_torch.py` calls `pose_class(P, '1h')` for the right arm (stance, run) or keeps the clip's own sword arm (`--keep=Right_Hand_Sword_Slash`), then only replaces the left arm (`torch_left`). So the right arm of the torch class is, by construction, the right arm of the 1h class; the existing weapon item layers line up with it. Today it is simply empty-handed (flat hand, no item).

## 2. Equip rule

Torch = the off-hand slot. One-hand art/rules are the data's `two_handed` flag in `combat.json` plus the `class` in `gear.json`.

| Torch allowed with | Data |
|---|---|
| bare hands | - |
| dagger, sword, mace, battle_axe | `class 1h`, no `two_handed` |
| thunderhead_maul, mossbound_cudgel (named maces) | `class 1h`, no `two_handed` |
| wand, spell_focus | `class 1h`, no `two_handed` (casters: a book is the off-hand today; the torch replaces the book, as `_offhand_by_day` does) |
| pickaxe, woodaxe, smith_hammer (tools) | `class 1h` |
| spear | owner lists it as one-hand; art is `1h` (`grip_d0_1h_long`, angle 65-72) BUT `combat.json` has `"two_handed": true`. Decision: set it false (side effect: a spear can then take a shield; check balance) |

| Torch NOT allowed with | Data |
|---|---|
| bardiche, quarterstaff, earthshaker_greatstaff | `class pole`, `two_handed` |
| mage_staff, glacial_staff, emberheart_staff | `class 1h` art but `two_handed true` (staves) |
| bow (needs a quiver in the off hand) | `class bow`, `two_handed`, `needs quiver` |
| fishing_rod | tool; rod pose is two-hand |
| shield, quiver, spellbook, off-hand dagger | same slot |

Behaviour: a torch is never taken up (night logic) while the weapon is not torch-compatible; equipping a two-hander (or a staff, or a bow) with a torch up puts the torch in the bag (the weapon wins, the torch is cheap); equipping a torch by hand with an incompatible weapon refuses and says so (as a shield with a two-hander is refused today). While a rod is held the torch is stowed (already so).

### Edits needed (not made)
1. `data/combat.json`: spear `two_handed` -> false (and any test that expects it).
2. `scripts/economy/gear.gd`: add `static func torch_ok(weapon_id: String) -> bool` = weapon empty, or not `is_two_handed` and not `needs_quiver` and class "1h".
3. `scripts/hero/hero.gd`: `hands_rule()` (~1883) and the equip paths (~2012-2022): if a torch is the off-hand and `not Gear.torch_ok(weapon)` -> `bag.add(torch)`, offhand "". Night logic (~4500): `hand_free = not is_quiver(off) and Gear.torch_ok(String(equipment.get("weapon", "")))`. Save restore (~3093): treat a torch like the shield there. `_offhand_layer` keeps the rod exclusion.
4. `scripts/economy/economy.gd` `upgrade_gain`: a two-hander for a hero who carries a torch at night loses its light: small penalty (like the shield's -0.35). Optional.
5. `scripts/hero/hero_look.gd`: add `torch` to `CLASS_SHEETS`; `effective_class`: after the bow/pole test, `if offhand_layer.ends_with("torch") and wc == "1h": return "torch"` (before the shield test; a torch and a shield cannot both be worn).
6. `scripts/hero/hero_sprites.gd`: `ATTACK_FALLBACK["mine"]` = ["chop", "heavy", "slash"] (pickaxe uses the chop clip, which the batch renders; today it falls to heavy); the flame layer `meshy_torch_flame_*` must be treated like the off-hand layer (no stance fallback); `Hero._torch_flame` (the 2D node, hero.gd 4588) must stay visible for anims that have no torch sheet, hidden only when the current anim has one.
7. `scripts/core/archetypes.gd`: no change (starting kit already has the torch in the bag).
8. Tests: a new `torch hands` test (rule above: one-hand ok, two-hand/bow/staff/rod refused or bagged, spear ok, old save with torch + bardiche is fixed on load) and a `HeroLook.effective_class("sword", "torch") == "torch"` case. `docs/design.md` hands rule.
9. `batch_2x_plan.py` torch section (below).

## 3. Art plan

### Combined class `torch+1h`: one class, no per-weapon multiplication
Weapons are item layers over the arms layer, and the torch class's right arm is the 1h right arm, so the **existing torch class already is "torch + 1h"**: its arms layer plus any 1h weapon layer (`meshy_sword`, `meshy_pickaxe`, ...). No new combined class and no per-weapon sheets are needed; adding a weapon never multiplies sheets. What must be added is the right set of clips, because the weapon is drawn in many more anims than the three the torch class has now (stance, run, slash). Feasibility (section 4) confirms the sword sits correctly in the right hand with the torch up.

Clips the torch class needs (recommended), with who uses them:
- stance 8, walk 16 (town walking, `Hero._town_walk`; the plain sheet would show an empty left arm with no torch), run 16: always.
- slash 12: sword, mace, dagger (stab), spear (stab), thunderhead/mossbound, hammer.
- chop 12 (`Meshy_chop`, one-hand overhead, shared by battle_axe/woodaxe and pickaxe=mine): needs `--actions=chop_action.blend --chop_items=chop_items.json` in the torch grip job (grip_torch.py passes the arguments through).
- cast 10: wand and spell_focus (the books go away; the torch takes the off hand). Recommend yes.
- NOT recommended: die 16 and sit 2: the torch is stowed in those anims by the existing missing-anim rule (hero drops it / sits indoors), plain sheets draw. Block 8 (shield only), shoot 12 (bow), heavy (pole only) are not needed. Fish: no torch.

Versus "slash, chop, stance, walk, run only" (no cast): saves 10 poses; wand/focus users then lose the torch when casting (it flickers out for the cast, acceptable but visible). The recommended set is 74 poses.

### Left-arm / right-arm layer split
Not needed to stop combos multiplying (they do not), and not available: `sprite_vox.py` slots are mesh pieces (arms is one mesh of both arms; chest and hands pieces carry the sleeves and gloves), not bone sides. A split would need `sprite_vox` to cut every arm-bearing slot by dominant arm bone, plus a per-direction depth order in game. Not recommended now. It would only pay off for the sleeve problem below.

### The sleeve problem (decision for the owner)
The torch jobs render arms + torch + flame only. Worn **chest, hands and ring pieces are per outfit sheets drawn in the arm pose**: with the torch arm up, the plain chest sheet still has the left sleeve hanging by the hip, so a sleeved outfit shows a ghost sleeve. The four existing arm classes (bow, shield, pole, book) each render chest/hands/ring per outfit (`d0_c_<cls>_<outfit>`); the torch class does not. Layers to add per sex: female 13 chest + 3 hands + 1 ring = 17, male 12 + 3 + 1 = 16 (33 sheets per anim set).

### Cost (batch cost model, dry-run timings in `build/dry2x/times.txt`)
Measured: torch vox 11-12 s/pose (stance 93 s for 8, act 306 s for 28, female; male 130 s/312 s); torch render 95 s for 12 poses x 3 layers (male 82 s). Model used: core (arms+torch+flame): vox 12 s/pose + 120 s, render 5 s/pose + 80 s per sex. Sleeves/gloves/ring (33 layers, 27 outfit voxel sets): vox 14 s/pose per set + 120 s, render 6 s per pose-layer + 80 s per set. Machine hours, both sexes, one lane-hour = one machine hour; wall with 3 lanes = /3. WebP bytes from `docs/plans/sample_2x.md` (arms 7-9 KB/pose, torch + flame about 4 KB/pose each, chest sheets about 11-14 KB/pose each).

Frame counts, rule from the frame-reduction request: 50% or 30% of today's, minimum 5 (unless already below), clip length unchanged (frame speed scaled).

| anim | 100% | 50% | 30% |
|---|---|---|---|
| stance | 8 | 5 | 5 |
| walk | 16 | 8 | 5 |
| run | 16 | 8 | 5 |
| slash | 12 | 6 | 5 |
| chop | 12 | 6 | 5 |
| cast | 10 | 5 | 5 |
| **poses (recommended set)** | **74** | **38** | **30** |
| 3-anim set as in the batch now (stance, run, slash) | 36 | 19 | 15 |
| set without cast | 64 | 33 | 25 |

| what | poses | machine h | wall (3 lanes) | APK (WebP) |
|---|---|---|---|---|
| in the batch now (stance, run, slash), core | 36 | 0.45 | 0.15 h | 0.9 MB |
| recommended set, core only (arms+torch+flame) | 74 | 0.8 | 0.3 h | 1.9 MB |
| recommended, core, 50% frames | 38 | 0.5 | 0.15 h | 1.0 MB |
| recommended, core, 30% frames | 30 | 0.4 | 0.15 h | 0.8 MB |
| + sleeves/gloves/ring, 100% | 74 | 14.1 | 4.7 h | 29 MB |
| + sleeves/gloves/ring, 50% | 38 | 8.1 | 2.7 h | 15 MB |
| + sleeves/gloves/ring, 30% | 30 | 6.7 | 2.2 h | 12 MB |

Render GPU memory for the extra anims is one more page group per worn layer; the torch sheets load only while a torch is up.

Recommendation: do the core set now (cost is trivial next to the 130 h batch) and decide the sleeve problem separately; the cheap options for sleeves are (a) render the per-outfit torch sheets only for the outfits that have sleeves/gloves worth showing (plate, fancy, fancy2, leather, chainmail, mage), or (b) after the owner reviews the first torch in game, the bone-side split above. Also add the torch's walk, chop and cast to the grip job: `--clips=Stand_and_Drink,Walking,Run_03,Right_Hand_Sword_Slash,Meshy_chop,mage_soell_cast_3 --keep=Right_Hand_Sword_Slash,Meshy_chop,mage_soell_cast_3 --actions=<chop_action.blend> --chop_items=<chop_items.json>`; `torch_upright.py` follows as now. Open risk: the chop and cast clips have not been checked with the torch arm (left arm swings in the clip; `torch_left` overrides it, flame near the head in the overhead frames is the thing to look at). Do that check before committing the batch change.

## 4. Feasibility check (Blender, review 13)

Pose: `grip_torch.py` unchanged (class `torch`, torch in the left hand held out, upright via the same limit as `torch_upright.py`, applied in memory) with `--items=torch:torch+sword`, so the sword is placed by the 1h right-hand rule (`hold R`, angle 65) and the torch by `hold L` (angle 60). Female long arm (`--body=longarm`, `CP_BODY=longarm`, `Rigged_Female_longarm.glb`), male original arms. Clips: stance (Stand_and_Drink), walk, run (Run_03), kept sword slash. Strict audit (`strict_audit.SA.check`, run on the torch and on the sword in every frame, <= 1.3 cm treated as noise).

- Rig.audit: stance, walk, run PASS (0 faults of ours) both sexes; kept slash FAIL 13 (female) and 11 (male): the same arm_twist faults of the kept clip as in review 11 (left arm_twist at the torso turn, frames 4-10, 27-32), unchanged by the sword.
- Strict, torch: female stance hand penetration up to 0.8 cm (noise), walk 0, run 0; male stance uparm_R 1.2-1.4 cm (the same 49 frames-parts as review 11; right shoulder skin at rest, noise), walk 0.3-0.4 cm (5 frames), run 0. Sword: identical numbers (it is the same right arm), run 0 in both sexes.
- Slash only (not asked for, informational): left upper arm 1.5 cm (female) and 1.6 cm (male) into the torso at frames 14-15 (torch_left on the twisted torso, over noise), and a male sword pass through the body at frame 20 (413 points, 1.7 cm; the kept-clip sword is placed on the clip's own arm, same as the plain 1h male slash). These need a fix before the slash is shipped with the torch, as they did for the torch alone.
- Stills read by me (front, side, back x 4 frames per clip, both sexes, `build/anim_review13/sheet_*.png`): stance and run read clearly: torch up out from the left side at chest height, flame up and clear of the face, sword in the right hand by the hip, no limb through the body. Run side view male: the flame passes within about 1.5 cm of the chin/nose in the pumping frame (as in review 11, tight but clear). Slash reads well (sword high, torch out to the side), torch never meets the blade.

Files: new `docs/plans/torch_offhand.md`; new `build/anim_review13/` (torch_sword.py, run.sh, logs, `<sex>_ts.blend`, stills and sheets). No code, data, batch or shipped assets touched; nothing committed.
