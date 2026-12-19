"""Phase D2x batch plan (docs/plans/handoff_d0.md): the 2x (art 3.0, 384 px) re-render of every kept layer, both sexes.

python tools/blender/char_pipeline/batch_2x_plan.py            -> build/batch_2x/jobs.txt, jobs_summary.txt, stems_check.txt

jobs.txt: one job per line, TAB separated:  stage <TAB> tag <TAB> skip-test <TAB> command   (bash, run from A:/IdleRealm)
  stages run in this order, every job of a stage is independent (3 at a time): G grips (retimed, art_src/.../grip_d0_*.blend),
  T head tracks, V voxel (sprite_vox*.py, dirs sprites/d0_*), R render (sprite_render.py --art=3, one job per layer set and
  anim group), F finalise (rename item layers, check sizes).  A job whose skip-test (bash) holds is skipped: resumable.
  Renders go to build/batch_2x/layers/<sex>/ and never touch assets/rendered/layers.
Sheets per layer: three anim groups (suffix _move, _fight, _rare; class variants _<cls>_move ...):
  move  stance 8, walk 16, run 16        fight slash 12, block 8, heavy 12, shoot 12, cast 10, chop 12 (axes, pickaxe = mine, staff bash)
  rare  die 16, sit 2
Stems: layers come from docs/plans/piece_manifest.json (outfit pieces: layer, source outfit, slot) and data/gear.json as it
stands (`meshy` stems of weapons, tools and off-hand items); stems that gear.json names and no source is known for are
listed in stems_check.txt (new pieces: the male Blacksmith Apron, crown, ... need a source outfit first).
"""
import json, os, sys

ROOT = "A:/IdleRealm"; BL = "A:/Tools/blender/blender.exe"; TOOL = ROOT + "/tools/blender/char_pipeline"; ANIM = ROOT + "/tools/blender/meshy_anim"
SCR = os.environ.get("BATCH_SCRATCH", "")     # dry run: BATCH_SCRATCH=<dir> sends jobs, grips, voxels, tracks and layers there (nothing in art_src/ or assets/)
OUT = SCR.replace("\\", "/") if SCR else ROOT + "/build/batch_2x"; STAGE = OUT + "/layers"
# owner 2026-12-19: FEMALE = long-arm body (CP_BODY=longarm for every female command, base glb Rigged_Female_longarm.glb, outfit sources
# art_src/characters/female/working_longarm); MALE = the ORIGINAL arms (no CP_BODY, no --body, art_src/characters/male/working).
GLB = {"female": ROOT + "/art_src/characters/female/working/Rigged_Female_longarm.glb",
       "male": ROOT + "/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
GRIP = {"female": "grip_poses.py", "male": "grip_poses_x.py"}
VOX = {"female": "sprite_vox.py", "male": "sprite_vox_x.py"}
# retimed overhead clips (docs/plans/anim_review2.md, build/anim_review3; female solved on the long arm, male on the original)
CHOPA = {s: f"{ROOT}/build/anim_review3/{s}/chop_action.blend" for s in GLB}      # tool_work.py chop; chop = mine = bash (Meshy_chop)
CHOPJ = {s: f"{ROOT}/build/anim_review3/{s}/chop_items.json" for s in GLB}          # per item roll about the shaft (edge / point leads)
PCHOPA = {s: f"{ROOT}/build/anim_review3/{s}/pole_chop_action.blend" for s in GLB}  # two-hand pole chop (Meshy_pole_chop, 28 frames): bardiche, quarterstaff
PCHOPJ = {s: f"{ROOT}/build/anim_review3/{s}/pole_chop_items.json" for s in GLB}
POLE_CHOP = ("chop", "Meshy_pole_chop", 12, "once")
ART = 3.0
# ---- anim sets: (game, clip, frames, mode)
MOVE = [("stance", "Stand_and_Drink", 8, "loop"), ("walk", "Walking", 16, "loop"), ("run", "Run_03", 16, "loop")]
FIGHT = [("slash", "Right_Hand_Sword_Slash", 12, "once"), ("block", "Shield_Push_Left", 8, "once"), ("heavy", "Heavy_Hammer_Swing", 12, "once"),
         ("shoot", "Archery_Shot_1", 12, "once"), ("cast", "mage_soell_cast_3", 10, "once"), ("chop", "Meshy_chop", 12, "once")]
RARE = [("die", "Dead", 16, "once"), ("sit", "Sit_and_Drink", 2, "once")]
GROUPS = {"move": MOVE, "fight": FIGHT, "rare": RARE}
ACT = [a for a in MOVE[1:] + FIGHT + RARE]                   # everything but the stance
KEEP = ",".join(c for _, c, _, _ in ACT if c not in ("Run_03", "Walking"))   # walk: the sword is placed by the carry grip (keeping the clip arms put it through the thigh)    # clips that keep their own arms (the item is keyed to the hand)
CLIPS_ACT = ",".join(c for _, c, _, _ in ACT)
SHORT = "sword,dagger,battle_axe,mace,wand,smith_hammer,pickaxe,wood_axe,fishing_rod"       # the torch is its own grip class (below)
CLASS_ANIMS = {"bow": ("run", "shoot"), "shield": ("run", "block", "slash"), "pole": ("run", "slash", "chop"), "book": ("cast",)}


def csel(c, with_stance=True):
    """anim list of a weapon class; the pole class chops with the two-hand clip"""
    out = [POLE_CHOP if (c == "pole" and a[0] == "chop") else a for a in sel((("stance",) if with_stance else ()) + CLASS_ANIMS[c])]
    return out


def spec(lst):
    return ",".join(f"{g}:{c}:{n}:{m}" for g, c, n, m in lst)


def rn(lst):
    return ",".join(f"{g}:{n}" for g, _, n, _ in lst)


def sel(names):
    return [a for a in MOVE + FIGHT + RARE if a[0] in names]


jobs = []          # (stage, tag, test, cmd)
cost = {"G": 0, "T": 0, "V": 0, "R": 0}


def add(stage, tag, test, cmd, secs=0, raw=False):
    if not raw:          # every tag carries the sex: _female_ jobs run on the long-arm body, _male_ on the original
        cmd = E("female" if "_female_" in tag else "male", cmd)
    # dry-run 2026-12-19 calibration (3 lanes busy): vox s/pose female 9.5-13 (model 16-19), male 26 (plate, 6 slots); render 2.5 s per pose-layer (model 4.4)
    k = {"V": 0.75 if "_female_" in tag else 1.6, "R": 0.6}.get(stage, 1.0)
    jobs.append((stage, tag, test or "false", cmd)); cost[stage] = cost.get(stage, 0) + secs * k


def W(sex):
    return f"{ROOT}/art_src/characters/{sex}/working" + ("_longarm" if sex == "female" else "")


def GD(sex):          # where grip blends go
    return f"{OUT}/grips_{sex}" if SCR else W(sex)


def VX(sex, d):       # --out= / --src= of the voxel dir (absolute in a dry run)
    return f"{OUT}/vox_{sex}/{d}" if SCR else d


def E(sex, cmd):
    """the body switch: CP_BODY=longarm for every female command, never for the male"""
    return ("export CP_BODY=longarm; " if sex == "female" else "unset CP_BODY; ") + cmd


def BODYOPT(sex):
    return " --body=longarm" if sex == "female" else ""


def grip(sex, name, cls, clips, keep, items, extra="", idle=False):
    f = f"{GD(sex)}/grip_d0_{name}.blend"
    cmd = (f'mkdir -p {OUT}/g_{sex}_{name} && "{BL}" -b --python-exit-code 1 --python {ANIM}/{GRIP[sex]} -- "{GLB[sex]}" {OUT}/g_{sex}_{name} check --classes={cls} {BODYOPT(sex).strip()} '
           f'--clips={clips} {"--keep=" + keep if keep else ""} --items={cls}:{items} --retime=1 {extra} --save={f}')
    add("G", f"grip_{sex}_{name}", f'[ -f "{f}" ] && grep -q "GRIP SAVED" "{OUT}/logs/grip_{sex}_{name}.log" 2>/dev/null', cmd + f' > {OUT}/logs/grip_{sex}_{name}.log 2>&1', 60)
    return f


def voxcmd(sex, outfit, d, anims, gripf, cls, slots=None, items="", extra=""):
    c = f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/{VOX[sex]} -- {sex} {outfit} --out={VX(sex, d)} --items={items} --cls={cls} --grip_file={gripf} --anims={spec(anims)}'
    if slots: c += " --slots=" + ",".join(slots)
    return c + " " + extra


def last_npz(sex, d, lst):
    g, _, n, _ = lst[-1]
    return f'[ -f "{VX(sex, d) if SCR else W(sex) + "/sprites/" + d}/{g}_{n - 1:02d}.npz" ]'


def rend(sex, outfit, d, prefix, layers, group_lst, suffix, extra="", gname="move"):
    """one render job: layers of one voxel dir, one anim group"""
    outd = f"{STAGE}/{sex}"
    cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} {outfit} --src={VX(sex, d)} '
           f'--prefix={prefix} --layers={",".join(layers)} --anims={rn(group_lst)} --suffix={suffix}_{gname} --art={ART:g} '
           f'--work={OUT}/work/{d}__{prefix}_{suffix}_{gname} --out={outd} {extra}')
    return cmd, gname


def add_rend(sex, outfit, d, prefix, layers, glst, suffix, expect, extra="", tag=""):
    for gname, lst in glst.items():
        if not lst:
            continue
        cmd, _ = rend(sex, outfit, d, prefix, layers, lst, suffix, extra, gname)
        names = [e + f"{suffix}_{gname}" for e in expect]
        test = " && ".join(f'grep -q \'"{lst[-1][0]}"\' "{STAGE}/{sex}/{n}.json" 2>/dev/null' for n in names)
        npose = sum(n for _, _, n, _ in lst)
        add("R", f"rend_{sex}_{d}_{tag or '_'.join(layers)}_{gname}", test, cmd + f" > {OUT}/logs/rend_{sex}_{d}_{tag or '_'.join(layers)}_{gname}.log 2>&1", npose * (3.5 + 0.9 * len(layers)) + 60)


def groups_of(names=None):
    return {k: [a for a in v if names is None or a[0] in names] for k, v in GROUPS.items()}


os.makedirs(OUT + "/logs", exist_ok=True)
for _s in ("female", "male"):
    os.makedirs(f"{OUT}/tracks_{_s}", exist_ok=True)
    if SCR:
        os.makedirs(f"{OUT}/grips_{_s}", exist_ok=True); os.makedirs(f"{OUT}/vox_{_s}", exist_ok=True)
man = json.load(open(ROOT + "/docs/plans/piece_manifest.json"))
gear = json.load(open(ROOT + "/data/gear.json"))
stems = set()


def walk(o):
    if isinstance(o, dict):
        for k in ("meshy", "meshy_f", "meshy_m", "offhand_layer"):
            if isinstance(o.get(k), str):
                stems.add(o[k])
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


walk(gear)
known_items = set(SHORT.split(",")) | {"spear", "magic_staff", "spell_focus", "bow", "quiver", "plate_shield", "wooden_shield", "bardiche", "quarterstaff", "spellbook"}
chk = []
for sex in ("female", "male"):
    t = sex[0]; w = W(sex); S = man["sexes"][sex]
    known_layers = {p["layer"] for lst in S["slots"].values() for p in lst if p["layer"]}
    for st in sorted(stems):
        if st in known_items or st in ("dagger_offhand",):
            continue
        if f"meshy_{t}_{st}" in known_layers or any(l.startswith(f"meshy_{t}_{st}") for l in known_layers):
            continue
        chk.append(f"{sex}: gear.json stem '{st}' has no source in piece_manifest.json / item sets (needs a source outfit or item model)")
    # ------------------------------------------------------------------ G: grips (retimed)
    gi = grip(sex, "idle_1h", "1h", "Stand_and_Drink", "", SHORT.replace(",", "+"), "", True)
    ga = grip(sex, "1h", "1h", "Run_03," + CLIPS_ACT.replace("Run_03,", ""), KEEP, SHORT.replace(",", "+"), f"--actions={CHOPA[sex]} --chop_items={CHOPJ[sex]}")
    gil = grip(sex, "idle_1h_long", "1h", "Stand_and_Drink", "", "spear+magic_staff", "--angle=spear:65,magic_staff:140", True)
    gar = grip(sex, "1h_long_run", "1h", "Run_03", "", "spear+magic_staff", "--angle=spear:130,magic_staff:130")
    gal = grip(sex, "1h_long", "1h", CLIPS_ACT.replace("Run_03,", "").replace("Run_03", ""), KEEP, "spear+magic_staff", f"--angle=spear:72,magic_staff:72 --actions={CHOPA[sex]} --chop_items={CHOPJ[sex]}")
    gif_ = grip(sex, "idle_1h_focus", "1h", "Stand_and_Drink", "", "spell_focus", "--angle=spell_focus:100 --focus_idle=1", True)
    gaf = grip(sex, "1h_focus", "1h", CLIPS_ACT, KEEP, "spell_focus", f"--angle=spell_focus:100 --focus_idle=1 --actions={CHOPA[sex]} --chop_items={CHOPJ[sex]}")
    CG = {}
    sc = "--shield_clear=1" if sex == "male" else ""
    PX = f"--actions={PCHOPA[sex]} --pole_chop_items={PCHOPJ[sex]}"
    for cls, its, clips, keep, ex in (("bow", "bow", "Run_03,Archery_Shot_1", "Archery_Shot_1", ""),
                                      ("shield", "plate_shield+wooden_shield+sword", "Run_03,Shield_Push_Left,Right_Hand_Sword_Slash", "Shield_Push_Left,Right_Hand_Sword_Slash", sc),
                                      ("book", "spellbook", "mage_soell_cast_3", "mage_soell_cast_3", ""),
                                      ("pole_bardiche", "bardiche", "Run_03,Right_Hand_Sword_Slash,Meshy_pole_chop", "Right_Hand_Sword_Slash,Meshy_pole_chop", PX),
                                      ("pole_quarterstaff", "quarterstaff", "Run_03,Right_Hand_Sword_Slash,Meshy_pole_chop", "Right_Hand_Sword_Slash,Meshy_pole_chop", PX)):
        c = cls.split("_")[0]
        CG[cls] = (grip(sex, "idle_" + cls, c, "Stand_and_Drink", "", its, "", True), grip(sex, cls, c, clips, keep, its, ex))
    # ------------------------------------------------------------------ T: head tracks (the head follows the retimed body)
    def track(name, parts):
        outj = f"{OUT}/tracks_{sex}/track_d0_{name}.json" if SCR else f"{w}/sprites/head3/track_d0_{name}.json"
        add("T", f"track_{sex}_{name}", f'[ -f "{outj}" ]',
            f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/head_track.py -- {sex} --out={outj} "--anims={",".join(parts)}" > {OUT}/logs/track_{sex}_{name}.log 2>&1', 240)
        return outj
    parts = [f"stance:Stand_and_Drink:8:loop:{gi}:1h"] + [f"{g}:{c}:{n}:{m}:{ga}:1h" for g, c, n, m in ACT]
    tr_base = track("b_common", parts)
    tr_cls = {}
    for cls, (ci, ca) in CG.items():
        c = cls.split("_")[0]
        if cls == "pole_quarterstaff":
            continue
        acts = csel(c, False)
        parts = [f"stance:Stand_and_Drink:8:loop:{ci}:{c}"] + [f"{g}:{cc}:{n}:{m}:{ca}:{c}" for g, cc, n, m in acts]
        tr_cls[c] = track(c, parts)
    # ------------------------------------------------------------------ V + R: outfit pieces (1h class = the plain sheets)
    styles = S["hair"]["styles"]; hair_on = S["hair"]["worn_under_head_outfits"]
    by_src = {}
    for slot, lst in S["slots"].items():
        for p in lst:
            if p["layer"]:
                by_src.setdefault(p["src_outfit"], []).append((slot, p))
    for o, items in sorted(by_src.items()):
        slots = sorted({s for s, _ in items}); here_hair = o in hair_on and "head" in slots
        d = f"d0_b_{o}"; hair = styles[0] if here_hair else None
        ex = f"--hair={hair or 'none'}"
        sl = slots + (["hair"] if here_hair else [])
        add("V", f"vox_{sex}_{d}_stance", last_npz(sex, d, MOVE[:1]), voxcmd(sex, o, d, MOVE[:1], gi, "1h", sl, "", ex) + f" > {OUT}/logs/vox_{sex}_{d}_stance.log 2>&1", 60)
        add("V", f"vox_{sex}_{d}_act", last_npz(sex, d, ACT), voxcmd(sex, o, d, ACT, ga, "1h", sl, "", ex) + f" > {OUT}/logs/vox_{sex}_{d}_act.log 2>&1", 118 * (9 + 1.2 * len(sl)))
        games = {}
        for s, p in items:
            games.setdefault(p["game"], []).append(s)
        for g, ss in sorted(games.items()):
            add_rend(sex, o, d, f"meshy_{t}_{g}", ss, groups_of(), "", [f"meshy_{t}_{g}_{s}" for s in ss])
        if here_hair:
            add_rend(sex, o, d, f"meshy_{t}_{o}", ["hair"], groups_of(), "", [f"meshy_{t}_hair_{styles[0]}_on_{o}"], f"--hair={styles[0]} --hair_on={o}", "hair")
        if o == "common":
            add_rend(sex, o, d, f"meshy_{t}_{o}", ["arms"], groups_of(), "", [f"meshy_{t}_arms"], "--arm_hiders=", "arms")
            add_rend(sex, o, d, f"meshy_{t}_{o}", ["body"], groups_of(), "_h3", [f"meshy_{t}_body"], f"--head_track={tr_base}", "body")
    for st in styles:                      # the other hair styles under each head piece, and the bare hair of every style
        for o in hair_on + ["bare"]:
            if st == styles[0] and o != "bare":
                continue
            src = "common" if o == "bare" else o
            d = f"d0_b_bare_{st}" if o == "bare" else f"d0_b_{o}_h_{st}"
            ex = f"--hair={st}" + (" --bare=1" if o == "bare" else "")
            add("V", f"vox_{sex}_{d}_act", last_npz(sex, d, ACT), voxcmd(sex, src, d, ACT, ga, "1h", ["hair"], "", ex) + f" > {OUT}/logs/vox_{sex}_{d}_act.log 2>&1", 118 * 11)
            add("V", f"vox_{sex}_{d}_stance", last_npz(sex, d, MOVE[:1]), voxcmd(sex, src, d, MOVE[:1], gi, "1h", ["hair"], "", ex) + f" > {OUT}/logs/vox_{sex}_{d}_stance.log 2>&1", 60)
            nm = f"meshy_{t}_hair_{st}" + ("" if o == "bare" else f"_on_{o}")
            add_rend(sex, src, d, f"meshy_{t}_{src}", ["hair"], groups_of(), "", [nm], f"--hair={st} --hair_on={'' if o == 'bare' else o}", f"hair_{st}_{o}")
    # ------------------------------------------------------------------ weapons and tools in the hand (1h class): all anims
    def items_vox(dname, items, gidle, gact, extra_act=None):
        it = ",".join(items)
        add("V", f"vox_{sex}_{dname}_stance", last_npz(sex, dname, MOVE[:1]), voxcmd(sex, "common", dname, MOVE[:1], gidle, "1h", items, it, "--hair=none") + f" > {OUT}/logs/vox_{sex}_{dname}_stance.log 2>&1", 60)
        for gf, lst, tg in ([(gact, ACT, "act")] if extra_act is None else extra_act):
            add("V", f"vox_{sex}_{dname}_{tg}", last_npz(sex, dname, lst), voxcmd(sex, "common", dname, lst, gf, "1h", items, it, "--hair=none") + f" > {OUT}/logs/vox_{sex}_{dname}_{tg}.log 2>&1", 118 * 8)
    sh = SHORT.split(",")
    items_vox("d0_w1h_short", sh, gi, ga)
    items_vox("d0_w1h_long", ["spear", "magic_staff"], gil, None,
              [(gar, [a for a in ACT if a[0] == "run"], "run"), (gal, [a for a in ACT if a[0] != "run"], "act")])
    items_vox("d0_w1h_focus", ["spell_focus"], gif_, gaf)
    for dn, its in (("d0_w1h_short", sh), ("d0_w1h_long", ["spear", "magic_staff"]), ("d0_w1h_focus", ["spell_focus"])):
        add_rend(sex, "common", dn, f"meshy_{t}_common", its, groups_of(), "", [f"meshy_{i}" for i in its], tag="items")
    # ------------------------------------------------------------------ class variants: arms, body (the doubled-figure fix), pieces, weapon layers
    for cls in ("bow", "shield", "pole", "book"):
        names = CLASS_ANIMS[cls]; lst = csel(cls)
        ci, ca = CG[cls if cls != "pole" else "pole_bardiche"]
        acts = [a for a in lst if a[0] != "stance"]
        # pieces (chest, hands, ring) per source outfit, plus arms and body from the common outfit
        for o, items in sorted(by_src.items()):
            slots = sorted({s for s, p in items if s in ("chest", "hands", "ring")})
            if not slots:
                continue
            d = f"d0_c_{cls}_{o}"
            add("V", f"vox_{sex}_{d}_stance", last_npz(sex, d, lst[:1]), voxcmd(sex, o, d, lst[:1], ci, cls, slots, "", "--hair=none") + f" > {OUT}/logs/vox_{sex}_{d}_stance.log 2>&1", 60)
            add("V", f"vox_{sex}_{d}_act", last_npz(sex, d, acts), voxcmd(sex, o, d, acts, ca, cls, slots, "", "--hair=none") + f" > {OUT}/logs/vox_{sex}_{d}_act.log 2>&1", 40 * len(lst) * (9 + len(slots)))
            games = {}
            for s, p in items:
                if s in slots:
                    games.setdefault(p["game"], []).append(s)
            gr = {k: [a for a in v if a[0] in {x[0] for x in lst}] for k, v in GROUPS.items()}
            for g, ss in sorted(games.items()):
                add_rend(sex, o, d, f"meshy_{t}_{g}", ss, gr, f"_{cls}", [f"meshy_{t}_{g}_{s}" for s in ss])
            if o == "common":
                add_rend(sex, o, d, f"meshy_{t}_{o}", ["arms"], gr, f"_{cls}", [f"meshy_{t}_arms"], "--arm_hiders=", "arms")
                add_rend(sex, o, d, f"meshy_{t}_{o}", ["body"], gr, f"_h3_{cls}", [f"meshy_{t}_body"], f"--head_track={tr_cls[cls]}", "body")
    # class weapon layers (their own item voxels)
    for cls, its, dn, extra in (("bow", ["bow"], "d0_wbow", "--held=quiver"), ("shield", ["plate_shield", "wooden_shield"], "d0_wshield", ""),
                                ("book", ["spellbook"], "d0_wbook", ""), ("pole_bardiche", ["bardiche"], "d0_wpole_bardiche", ""),
                                ("pole_quarterstaff", ["quarterstaff"], "d0_wpole_quarterstaff", "")):
        c = cls.split("_")[0]; ci, ca = CG[cls]
        lst = csel(c); acts = [a for a in lst if a[0] != "stance"]
        slots = its + (["quiver"] if cls == "bow" else [])
        add("V", f"vox_{sex}_{dn}_stance", last_npz(sex, dn, lst[:1]), voxcmd(sex, "common", dn, lst[:1], ci, c, slots, ",".join(its), f"--hair=none {extra}") + f" > {OUT}/logs/vox_{sex}_{dn}_stance.log 2>&1", 60)
        add("V", f"vox_{sex}_{dn}_act", last_npz(sex, dn, acts), voxcmd(sex, "common", dn, acts, ca, c, slots, ",".join(its), f"--hair=none {extra}") + f" > {OUT}/logs/vox_{sex}_{dn}_act.log 2>&1", 100 * len(lst))
        gr = {k: [a for a in v if a[0] in {x[0] for x in lst}] for k, v in GROUPS.items()}
        add_rend(sex, "common", dn, f"meshy_{t}_common", slots, gr, "", [f"meshy_{i}" for i in slots], "", "items")
    # fishing: the approved fish clips (unchanged motion, not re-timed), one group "fish"
    FISH = [("fish", "Meshy_fish", 12, "once"), ("fish_wait", "Meshy_fish_wait", 12, "loop"), ("fish_nibble", "Meshy_fish_nibble", 8, "loop"),
            ("fish_fight", "Meshy_fish_fight", 8, "loop"), ("fish_hoist", "Meshy_fish_hoist", 8, "once"), ("fish_carry", "Meshy_fish_carry", 16, "loop")]
    fg = f"{ROOT}/art_src/characters/{sex}/working/fish_grip.blend"      # NOTE female: solved on the original arms (not re-solved on the long arm)
    for o, items in sorted(by_src.items()):
        slots = sorted({s for s, p in items if s in ("feet", "legs", "chest", "waist", "hands", "neck", "ring")})
        if not slots:
            continue
        d = f"d0_fish_{o}"
        add("V", f"vox_{sex}_{d}", last_npz(sex, d, FISH), voxcmd(sex, o, d, FISH, fg, "fish", slots, "", "--hair=none") + f" > {OUT}/logs/vox_{sex}_{d}.log 2>&1", 68 * (9 + len(slots)))
        games = {}
        for s, p in items:
            if s in slots:
                games.setdefault(p["game"], []).append(s)
        for g, ss in sorted(games.items()):
            cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} {o} --src={VX(sex, d)} --prefix=meshy_{t}_{g} '
                   f'--layers={",".join(ss)} --anims={rn(FISH)} --suffix=_fish --art={ART:g} --work={OUT}/work/{d}__{g} --out={STAGE}/{sex}')
            add("R", f"rend_{sex}_{d}_{g}", f'grep -q \'"fish_carry"\' "{STAGE}/{sex}/meshy_{t}_{g}_{ss[-1]}_fish.json" 2>/dev/null', cmd + f" > {OUT}/logs/rend_{sex}_{d}_{g}.log 2>&1", 68 * (3.5 + 0.9 * len(ss)) + 60)
# ---------------------------------------------------------------------- prep jobs (female long-arm sources) and the torch class
HT = "A:/IdleRealm/art_src/characters/female"
add("G", "prep_female_head3", f'[ -f "{HT}/working_longarm/sprites/head3/bald.npz" ]',
    f'mkdir -p "{HT}/working_longarm/sprites" && cp -r "{HT}/working/sprites/head3" "{HT}/working_longarm/sprites/" && rm -f "{HT}/working_longarm/sprites/head3"/track_*.json', 10, raw=True)
add("G", "prep_female_farmer", f'[ -f "{HT}/working_longarm/outfit_farmer_rigged.blend" ] && grep -q "DONE female farmer" "{OUT}/logs/prep_female_farmer.log" 2>/dev/null',
    f'export CP_BODY=longarm; bash {TOOL}/run_outfit.sh female farmer > {OUT}/logs/prep_female_farmer.log 2>&1', 900, raw=True)
for sex in ("female", "male"):
    t = sex[0]; w = W(sex); X = "_x" if sex == "male" else ""; gf = f"{GD(sex)}/grip_d0_torch.blend"; lg = f"{OUT}/logs"
    # torch class (owner 2026-12-18/19): right arm as the 1h class, left arm held out with the torch upright, flame = its own voxel layer
    add("G", f"grip_{sex}_torch", f'[ -f "{gf}" ] && grep -q "GRIP SAVED" "{lg}/grip_{sex}_torch.log" 2>/dev/null && grep -q "TORCH_UPRIGHT saved" "{lg}/grip_{sex}_torch_up.log" 2>/dev/null',
        f'mkdir -p {OUT}/g_{sex}_torch && "{BL}" -b --python-exit-code 1 --python {TOOL}/grip_torch.py -- "{GLB[sex]}" {OUT}/g_{sex}_torch check {BODYOPT(sex).strip()} --classes=torch --clips=Stand_and_Drink,Run_03,Right_Hand_Sword_Slash '
        f'--keep=Right_Hand_Sword_Slash --items=torch:torch --retime=1 --angle=torch:60 --save={gf} > {lg}/grip_{sex}_torch.log 2>&1 ; '
        f'"{BL}" -b --python {TOOL}/torch_upright.py -- {gf} > {lg}/grip_{sex}_torch_up.log 2>&1', 120)
    d = "d0_c_torch_common"
    for tg, lst in (("stance", MOVE[:1]), ("act", [a for a in MOVE[2:] + FIGHT if a[0] in ("run", "slash")])):
        add("V", f"vox_{sex}_{d}_{tg}", last_npz(sex, d, lst),
            f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_vox{X}.py -- {sex} common --out={VX(sex, d)} --items=torch --cls=torch --grip_file={gf} --anims={spec(lst)} --slots=chest,hands,torch --hair=none > {lg}/vox_{sex}_{d}_{tg}.log 2>&1',
            118 * 4 * len(lst))
    for gname, lst in (("move", [MOVE[0], MOVE[2]]), ("fight", [a for a in FIGHT if a[0] == "slash"])):
        # layers: the torch-class arms, the torch and its flame (zone marker 249 = glow, drawn emissive)
        names = [f"meshy_{t}_arms_torch_{gname}", f"meshy_torch_torch_{gname}", f"meshy_torch_flame_torch_{gname}"]
        test = " && ".join(f'grep -q \'"{lst[-1][0]}"\' "{STAGE}/{sex}/{n}.json" 2>/dev/null' for n in names)
        cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} common --src={VX(sex, d)} --prefix=meshy_{t}_common '
               f'--layers=arms,torch,torch_flame --anims={rn(lst)} --suffix=_torch_{gname} --art={ART:g} --work={OUT}/work/{d}__{gname} --out={STAGE}/{sex} --arm_hiders= > {lg}/rend_{sex}_{d}_{gname}.log 2>&1')
        add("R", f"rend_{sex}_{d}_{gname}", test, cmd, sum(n for _, _, n, _ in lst) * 6 + 60)
# ---------------------------------------------------------------------- write
with open(OUT + "/jobs.txt", "w", newline="\n") as fh:
    for st in ("G", "T", "V", "R"):
        for s, tag, test, cmd in jobs:
            if s == st:
                fh.write(f"{s}\t{tag}\t{test}\t{cmd}\n")
open(OUT + "/stems_check.txt", "w").write("\n".join(chk) + "\n")
n = {st: sum(1 for j in jobs if j[0] == st) for st in "GTVR"}
lines = [f"jobs {n}", "estimated machine hours (3 lanes = wall / 3): " + ", ".join(f"{k} {v / 3600:.1f} h" for k, v in cost.items()),
         f"total machine {sum(cost.values()) / 3600:.1f} h, wall with 3 lanes {sum(cost.values()) / 3600 / 3:.1f} h"]
open(OUT + "/jobs_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
