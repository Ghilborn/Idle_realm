"""Phase D2x batch plan (docs/plans/handoff_d0.md): the 2x (art 3.0, 384 px) re-render of every kept layer, both sexes.

python tools/blender/char_pipeline/batch_2x_plan.py            -> build/batch_2x/jobs.txt, jobs_summary.txt, stems_check.txt

jobs.txt: one job per line, TAB separated:  stage <TAB> tag <TAB> skip-test <TAB> command   (bash, run from A:/IdleRealm)
  stages run in this order, every job of a stage is independent (3 at a time): G grips (retimed, art_src/.../grip_d0_*.blend),
  B the approved source clips baked to grip files (clip_bake.py, art_src/characters/anim/<name>/), T head tracks, V voxel
  (sprite_vox*.py, dirs sprites/d0_*), R render (sprite_render.py --art=3, one job per layer set and anim group).
  A job whose skip-test (bash) holds is skipped: resumable.
  Renders go to build/batch_2x/layers/<sex>/ and never touch assets/rendered/layers.
Frames per direction: data/hero_anim.json "frames" (docs/plans/anim_frame_counts.md). One clip per weapon or tool
(docs/plans/weapon_anims.md). Sheets per layer, anim groups (suffix _<group>; class variants _<cls>_<group>):
  move stance walk run | fight slash block swing chop_2h heavy_2h | cast shoot cast focus | rare die | work hammer fish*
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
N = json.load(open(ROOT + "/data/hero_anim.json"))["frames"]


def A(game, clip, mode):
    return (game, clip, N[game], mode)


MOVE = [A("stance", "Stand_and_Drink", "loop"), A("walk", "Walking", "loop"), A("run", "Run_03", "loop")]
# clips posed by the grip scripts
GRIPPED = [A("slash", "Right_Hand_Sword_Slash", "once"), A("block", "Shield_Push_Left", "once"), A("cast", "mage_soell_cast_3", "once"), A("die", "Dead", "once")]
# approved clips with their own prop motion, baked by clip_bake.py from art_src/characters/anim/<dir>/<sex>_<file>
BAKED = {"swing": A("swing", "swing", "loop"), "swing_axe": A("swing", "swing_axe", "loop"), "chop_2h": A("chop_2h", "chop_2h", "loop"),
         "heavy_2h": A("heavy_2h", "heavy_2h", "once"), "bow_fire": A("shoot", "bow_fire", "once"), "hammer": A("hammer", "hammer", "loop"),
         "focus": A("focus", "focus", "once")}
BAKED_DIR = {}
FISH = [A("fish", "Meshy_fish", "once"), A("fish_wait", "Meshy_fish_wait", "loop"), A("fish_nibble", "Meshy_fish_nibble", "loop"),
        A("fish_fight", "Meshy_fish_fight", "loop"), A("fish_hoist", "Meshy_fish_hoist", "once"), A("fish_carry", "Meshy_fish_carry", "loop")]
ACT = MOVE[1:] + GRIPPED                                    # everything from the 1h grip file but the stance
BODY_BAKED = ["swing", "chop_2h", "heavy_2h", "bow_fire", "hammer", "focus"]     # what the plain body pieces take from baked clips
ARMS = ["arm_l", "arm_r"]        # left = off hand; the torch class renders only arm_l (arm_r: the plain 1h sheets)
EVERY = MOVE + GRIPPED + [BAKED[k] for k in BODY_BAKED] + FISH
GROUPS = {g: [a for n in names for a in EVERY if a[0] == n] for g, names in (
    ("move", ("stance", "walk", "run")), ("fight", ("slash", "block", "swing", "chop_2h", "heavy_2h")), ("cast", ("shoot", "cast", "focus")),
    ("rare", ("die",)), ("work", ("hammer",) + tuple(a[0] for a in FISH)))}
KEEP = "Right_Hand_Sword_Slash,Shield_Push_Left,mage_soell_cast_3,Dead"   # clips that keep their own arms (walk: the carry grip places the sword)
CLIPS_ACT = ",".join(c for _, c, _, _ in ACT)
SHORT = "sword,dagger,battle_axe,mace,wand,smith_hammer,pickaxe,wood_axe,fishing_rod"       # the torch is its own grip class (below)
# the anims each weapon layer needs besides stance, walk, run, die and cast (one clip per weapon, weapon_anims.md)
ITEM_ANIMS = {"sword": ("slash", "block"), "dagger": ("slash", "block"), "mace": ("slash", "block"), "battle_axe": ("slash", "block"),
              "wand": (), "spear": ("slash", "block"), "magic_staff": ("heavy_2h",), "smith_hammer": ("hammer",),
              "pickaxe": ("chop_2h", "swing"), "wood_axe": (), "fishing_rod": tuple(a[0] for a in FISH), "spell_focus": ("focus",)}
CLASS_ANIMS = {"bow": ("run", "shoot"), "shield": ("walk", "run", "block", "slash"), "pole": ("run", "heavy_2h"), "book": ("cast", "focus")}
CLASS_BAKED = {"bow": "bow_fire", "pole": "heavy_2h", "book": "focus"}


def csel(c, with_stance=True):
    """anim list of a weapon class"""
    return sel((("stance",) if with_stance else ()) + CLASS_ANIMS[c])


def spec(lst):
    return ",".join(f"{g}:{c}:{n}:{m}" for g, c, n, m in lst)


def rn(lst):
    return ",".join(f"{g}:{n}" for g, _, n, _ in lst)


def sel(names):
    return [a for n in names for a in EVERY if a[0] == n]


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
    lg = f"{OUT}/logs/grip_{sex}_{name}.log"
    run, done, secs = cmd + f' > {lg} 2>&1', f'[ -f "{f}" ] && grep -q "GRIP SAVED" "{lg}" 2>/dev/null', 60
    if cls == "1h":          # the free left arm is taken out of the body (arm_clear.py)
        run += f' && "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/arm_clear.py -- {sex} {f} >> {lg} 2>&1'
        done, secs = done + f' && grep -q "ARMCLEAR SAVED" "{lg}"', 400
    add("G", f"grip_{sex}_{name}", done, run, secs)
    return f


def voxcmd(sex, outfit, d, anims, gripf, cls, slots=None, items="", extra=""):
    c = f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/{VOX[sex]} -- {sex} {outfit} --out={VX(sex, d)} --items={items} --cls={cls} --grip_file={gripf} --anims={spec(anims)}'
    if slots: c += " --slots=" + ",".join(slots)
    if sex == "female" and outfit in ("magic", "fancy3", "brothel") and slots and "legs" in slots:
        like = "Dead:Roll_Dodge,Sit_and_Drink:Roll_Dodge"
        if outfit == "brothel":
            like += ",Shield_Push_Left:Roll_Dodge,Heavy_Hammer_Swing:Roll_Dodge"
        c += f" --cloth=kin --cloth_like={like}"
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
    """expect None: the job leaves a .done file (which sheets a piece has depends on its cut)"""
    for gname, lst in glst.items():
        if not lst:
            continue
        cmd, _ = rend(sex, outfit, d, prefix, layers, lst, suffix, extra, gname)
        npose = sum(n for _, _, n, _ in lst)
        tail = f" > {OUT}/logs/rend_{sex}_{d}_{tag or '_'.join(layers)}_{gname}.log 2>&1"
        if expect is None:
            work = f"{OUT}/work/{d}__{prefix}_{suffix}_{gname}"
            test = f'[ -f "{work}/.done" ]'
            tail += f" && touch {work}/.done"
        else:
            names = [e + f"{suffix}_{gname}" for e in expect]
            test = " && ".join(f'grep -q \'"{lst[-1][0]}"\' "{STAGE}/{sex}/{n}.json" 2>/dev/null' for n in names)
        add("R", f"rend_{sex}_{d}_{tag or '_'.join(layers)}_{gname}", test, cmd + tail, npose * (3.5 + 0.9 * len(layers)) + 60)


def arm_parts(ss):
    """pieces plus the sleeve / glove layers of the arm-covering ones (a chest's hold the uncovered skin too)"""
    return ss + [s + a for s in ss if s in ("chest", "hands", "ring") for a in ("_arm_l", "_arm_r")]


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
known_items = set(SHORT.split(",")) | {"spear", "magic_staff", "spell_focus", "torch", "bow", "quiver", "plate_shield", "wooden_shield", "bardiche", "quarterstaff", "spellbook"}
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
    ga = grip(sex, "1h", "1h", CLIPS_ACT, KEEP, SHORT.replace(",", "+"))
    gil = grip(sex, "idle_1h_long", "1h", "Stand_and_Drink", "", "spear+magic_staff", "--angle=spear:65,magic_staff:140", True)
    gar = grip(sex, "1h_long_run", "1h", "Run_03", "", "spear+magic_staff", "--angle=spear:130,magic_staff:130")
    gal = grip(sex, "1h_long", "1h", ",".join(c for _, c, _, _ in ACT if c != "Run_03"), KEEP, "spear+magic_staff", "--angle=spear:72,magic_staff:72")
    gif_ = grip(sex, "idle_1h_focus", "1h", "Stand_and_Drink", "", "spell_focus", "--angle=spell_focus:100 --focus_idle=1", True)
    gaf = grip(sex, "1h_focus", "1h", CLIPS_ACT, KEEP, "spell_focus", "--angle=spell_focus:100 --focus_idle=1")
    CG = {}
    sc = "--shield_clear=1" if sex == "male" else ""
    for cls, its, clips, keep, ex in (("bow", "bow", "Run_03", "", ""),
                                      ("shield", "plate_shield+wooden_shield+sword", "Walking,Run_03,Shield_Push_Left,Right_Hand_Sword_Slash", "Shield_Push_Left,Right_Hand_Sword_Slash", sc),
                                      ("book", "spellbook", "mage_soell_cast_3", "mage_soell_cast_3", ""),
                                      ("pole_bardiche", "bardiche", "Run_03", "", ""),
                                      ("pole_quarterstaff", "quarterstaff", "Run_03", "", "")):
        c = cls.split("_")[0]
        CG[cls] = (grip(sex, "idle_" + cls, c, "Stand_and_Drink", "", its, "", True), grip(sex, cls, c, clips, keep, its, ex))
    # FEMALE shield: the owner-approved block pose (art_src/characters/anim/shield/, a grip file itself) for stance, walk,
    # run and block; only the sword slash with a shield comes from the grip script
    OWN = {}
    if sex == "female":
        SHIELD = f"{ROOT}/art_src/characters/anim/shield/female_shield_pose.blend"
        CG["shield"] = (SHIELD, CG["shield"][1])
        OWN["shield"] = (SHIELD, ("walk", "run", "block"))

    def split(cls, acts, ca):
        """the class's non-baked anims per grip file"""
        f, names = OWN.get(cls, (ca, ()))
        return [x for x in (("own", [a for a in acts if a[0] in names], f), ("act", [a for a in acts if a[0] not in names], ca)) if x[1]]
    # ------------------------------------------------------------------ B: the approved source clips as grip files
    def bake(key, cls, items="", extra="", name=None):
        g, clip, _, _ = BAKED[key]
        src = f"{ROOT}/art_src/characters/anim/{BAKED_DIR.get(key, key)}/{sex}_{clip}.blend"
        f = f"{GD(sex)}/grip_d0_src_{name or clip}_{cls}.blend"
        log = f"{OUT}/logs/bake_{sex}_{name or clip}_{cls}.log"
        if not os.path.exists(src):          # listed, and run.sh refuses to start
            m = f"MISSING SOURCE {sex}: {src}"
            if m not in chk:
                chk.append(m)
        add("B", f"bake_{sex}_{name or clip}_{cls}", f'[ -f "{f}" ] && grep -q "GRIP SAVED" "{log}" 2>/dev/null',
            f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/clip_bake.py -- {sex} {src} {clip} --cls={cls} --items={items} {extra} --out={f} > {log} 2>&1', 30)
        return f
    B1 = {"swing": bake("swing", "1h", "pickaxe,torch"), "swing_axe": bake("swing_axe", "1h", "wood_axe,torch"), "chop_2h": bake("chop_2h", "1h", "pickaxe"),
          "heavy_2h": bake("heavy_2h", "1h", "magic_staff=bardiche"), "bow_fire": bake("bow_fire", "1h"), "hammer": bake("hammer", "1h", "smith_hammer,tongs"),
          "focus": bake("focus", "1h", "spell_focus")}
    BC = {"bow": bake("bow_fire", "bow", "bow,string_top,string_bot,arrow"), "pole_bardiche": bake("heavy_2h", "pole", "bardiche", name="heavy_2h_bardiche"),
          "pole_quarterstaff": bake("heavy_2h", "pole", "quarterstaff=bardiche", name="heavy_2h_quarterstaff"),
          "book": bake("focus", "book", "spell_focus", f"--left_from={CG['book'][1]}:mage_soell_cast_3__book:spellbook")}
    # both: re-solved by fish_work.py + fish_prep6.py (build/anim_review6): female on the long arm, male 2026-12-20
    fg = f"{ROOT}/art_src/characters/anim/fish/{sex}_fish.blend"
    fbend = f"{ROOT}/art_src/characters/anim/fish/{sex}_fish_bend.json"          # the rod's droop per frame
    # ------------------------------------------------------------------ T: head tracks (the head follows the retimed body)
    def track(name, parts):
        outj = f"{OUT}/tracks_{sex}/track_d0_{name}.json" if SCR else f"{w}/sprites/head3/track_d0_{name}.json"
        add("T", f"track_{sex}_{name}", f'[ -f "{outj}" ]',
            f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/head_track.py -- {sex} --out={outj} "--anims={",".join(parts)}" > {OUT}/logs/track_{sex}_{name}.log 2>&1', 240)
        return outj

    def part(a, f, cls):
        return f"{a[0]}:{a[1]}:{a[2]}:{a[3]}:{f}:{cls}"
    tr_base = track("b_common", [part(MOVE[0], gi, "1h")] + [part(a, ga, "1h") for a in ACT]
                    + [part(BAKED[k], B1[k], "1h") for k in BODY_BAKED] + [part(a, fg, "fish") for a in FISH])
    tr_cls = {}
    for cls, (ci, ca) in CG.items():
        c = cls.split("_")[0]
        if cls == "pole_quarterstaff":
            continue
        baked = CLASS_BAKED.get(c)
        parts = [part(MOVE[0], ci, c)] + [part(a, f, c) for _, lst, f in split(cls, [a for a in csel(c, False) if not (baked and a[0] == BAKED[baked][0])], ca) for a in lst]
        if baked:
            parts.append(part(BAKED[baked], BC[cls], c))
        tr_cls[c] = track(c, parts)

    def vox(src, d, tag, lst, gf, cls, slots, items, ex, secs=None):
        add("V", f"vox_{sex}_{d}_{tag}", last_npz(sex, d, lst), voxcmd(sex, src, d, lst, gf, cls, slots, items, ex) + f" > {OUT}/logs/vox_{sex}_{d}_{tag}.log 2>&1",
            secs or sum(a[2] for a in lst) * (9 + 1.2 * len(slots)))

    def voxall(src, d, slots, ex):
        """every anim of a plain (1h) layer set, one job per grip file (all into the voxel dir d)"""
        vox(src, d, "stance", MOVE[:1], gi, "1h", slots, "", ex, 60)
        vox(src, d, "act", ACT, ga, "1h", slots, "", ex)
        for k in BODY_BAKED:
            vox(src, d, BAKED[k][0], [BAKED[k]], B1[k], "1h", slots, "", ex)
        vox(src, d, "fish", FISH, fg, "fish", slots, "", ex)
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
        voxall(o, d, sl, ex)
        games = {}
        for s, p in items:
            games.setdefault(p["game"], []).append(s)
        for g, ss in sorted(games.items()):
            add_rend(sex, o, d, f"meshy_{t}_{g}", arm_parts(ss), groups_of(), "", None, tag="_".join(ss))
        if here_hair:
            add_rend(sex, o, d, f"meshy_{t}_{o}", ["hair"], groups_of(), "", [f"meshy_{t}_hair_{styles[0]}_on_{o}"], f"--hair={styles[0]} --hair_on={o}", "hair")
        if o == "common":
            add_rend(sex, o, d, f"meshy_{t}_{o}", ARMS, groups_of(), "", [f"meshy_{t}_{a}" for a in ARMS], "--arm_hiders=", "arms")
            add_rend(sex, o, d, f"meshy_{t}_{o}", ["body"], groups_of(), "_h3", [f"meshy_{t}_body"], f"--head_track={tr_base}", "body")
    for st in styles:                      # the other hair styles under each head piece, and the bare hair of every style
        for o in hair_on + ["bare"]:
            if st == styles[0] and o != "bare":
                continue
            src = "common" if o == "bare" else o
            d = f"d0_b_bare_{st}" if o == "bare" else f"d0_b_{o}_h_{st}"
            ex = f"--hair={st}" + (" --bare=1" if o == "bare" else "")
            voxall(src, d, ["hair"], ex)
            nm = f"meshy_{t}_hair_{st}" + ("" if o == "bare" else f"_on_{o}")
            add_rend(sex, src, d, f"meshy_{t}_{src}", ["hair"], groups_of(), "", [nm], f"--hair={st} --hair_on={'' if o == 'bare' else o}", f"hair_{st}_{o}")
    # ------------------------------------------------------------------ weapons and tools in the hand (1h class): their own anims
    def items_vox(dname, items, tag, lst, gf, cls="1h", extra=""):
        vox("common", dname, tag, lst, gf, cls, items, ",".join(items), "--hair=none " + extra, 60 if tag == "stance" else sum(a[2] for a in lst) * 14)

    def items_rend(dname, item, names):
        add_rend(sex, "common", dname, f"meshy_{t}_common", [item], groups_of(names), "", [f"meshy_{item}"], tag=item)
    plain = ("stance", "walk", "run", "die", "cast")
    sh = SHORT.split(",")
    items_vox("d0_w1h_short", sh, "stance", MOVE[:1], gi)
    items_vox("d0_w1h_short", sh, "act", ACT, ga)
    items_vox("d0_w1h_short", ["pickaxe"], "chop_2h", [BAKED["chop_2h"]], B1["chop_2h"])
    items_vox("d0_w1h_short", ["pickaxe"], "swing", [BAKED["swing"]], B1["swing"])
    items_vox("d0_w1h_short", ["smith_hammer"], "hammer", [BAKED["hammer"]], B1["hammer"])
    items_vox("d0_w1h_short", ["fishing_rod"], "fish", FISH, fg, "fish", f"--bend={fbend}")
    items_vox("d0_w1h_axe", ["wood_axe"], "swing", [BAKED["swing_axe"]], B1["swing_axe"])
    longs = ["spear", "magic_staff"]
    items_vox("d0_w1h_long", longs, "stance", MOVE[:1], gil)
    items_vox("d0_w1h_long", longs, "run", MOVE[2:], gar)
    items_vox("d0_w1h_long", longs, "act", [a for a in ACT if a[0] != "run"], gal)
    items_vox("d0_w1h_long", ["magic_staff"], "heavy_2h", [BAKED["heavy_2h"]], B1["heavy_2h"])
    items_vox("d0_w1h_focus", ["spell_focus"], "stance", MOVE[:1], gif_)
    items_vox("d0_w1h_focus", ["spell_focus"], "act", ACT, gaf)
    items_vox("d0_w1h_focus", ["spell_focus"], "focus", [BAKED["focus"]], B1["focus"])
    for it in sh + longs + ["spell_focus"]:
        dn = "d0_w1h_long" if it in longs else "d0_w1h_focus" if it == "spell_focus" else "d0_w1h_short"
        items_rend(dn, it, plain + ITEM_ANIMS[it])
    add_rend(sex, "common", "d0_w1h_axe", f"meshy_{t}_common", ["wood_axe"], {"fight": [BAKED["swing_axe"]]}, "_axe", ["meshy_wood_axe"], tag="wood_axe_swing")
    # ------------------------------------------------------------------ class variants: arms, body (the doubled-figure fix), pieces, weapon layers
    def voxcls(src, d, c, cls, slots, items, ex):
        ci, ca = CG[cls]; baked = CLASS_BAKED.get(c)
        acts = [a for a in csel(c, False) if not (baked and a[0] == BAKED[baked][0])]
        vox(src, d, "stance", MOVE[:1], ci, c, slots, items, ex, 60)
        for tg, lst, f in split(cls, acts, ca):
            vox(src, d, tg, lst, f, c, slots, items, ex)
        if baked:
            vox(src, d, BAKED[baked][0], [BAKED[baked]], BC[cls], c, slots, items, ex)
    for cls in ("bow", "shield", "pole", "book"):
        key = cls if cls != "pole" else "pole_bardiche"
        names = tuple(a[0] for a in csel(cls)); gr = groups_of(names)
        for o, items in sorted(by_src.items()):       # pieces (chest, hands, ring) per source outfit, plus arm_l, arm_r and body from the common outfit
            slots = sorted({s for s, p in items if s in ("chest", "hands", "ring")})
            if not slots:
                continue
            d = f"d0_c_{cls}_{o}"
            voxcls(o, d, cls, key, slots, "", "--hair=none")
            games = {}
            for s, p in items:
                if s in slots:
                    games.setdefault(p["game"], []).append(s)
            for g, ss in sorted(games.items()):
                add_rend(sex, o, d, f"meshy_{t}_{g}", arm_parts(ss), gr, f"_{cls}", None, tag="_".join(ss))
            if o == "common":
                add_rend(sex, o, d, f"meshy_{t}_{o}", ARMS, gr, f"_{cls}", [f"meshy_{t}_{a}" for a in ARMS], "--arm_hiders=", "arms")
                add_rend(sex, o, d, f"meshy_{t}_{o}", ["body"], gr, f"_h3_{cls}", [f"meshy_{t}_body"], f"--head_track={tr_cls[cls]}", "body")
    # class weapon layers (their own item voxels)
    for key, its, dn, extra in (("bow", ["bow"], "d0_wbow", "--held=quiver"), ("shield", ["plate_shield", "wooden_shield"], "d0_wshield", ""),
                                ("book", ["spellbook"], "d0_wbook", ""), ("pole_bardiche", ["bardiche"], "d0_wpole_bardiche", ""),
                                ("pole_quarterstaff", ["quarterstaff"], "d0_wpole_quarterstaff", "")):
        c = key.split("_")[0]
        slots = its + (["quiver"] if key == "bow" else [])
        voxcls("common", dn, c, key, slots, ",".join(its), f"--hair=none {extra}")
        add_rend(sex, "common", dn, f"meshy_{t}_common", slots, groups_of(tuple(a[0] for a in csel(c))), "", [f"meshy_{i}" for i in slots], "", "items")
# ---------------------------------------------------------------------- prep jobs (female long-arm sources) and the torch class
HT = "A:/IdleRealm/art_src/characters/female"
add("G", "prep_female_head3", f'[ -f "{HT}/working_longarm/sprites/head3/bald.npz" ]',
    f'mkdir -p "{HT}/working_longarm/sprites" && cp -r "{HT}/working/sprites/head3" "{HT}/working_longarm/sprites/" && rm -f "{HT}/working_longarm/sprites/head3"/track_*.json', 10, raw=True)
add("G", "prep_female_farmer", f'[ -f "{HT}/working_longarm/outfit_farmer_rigged.blend" ] && grep -q "DONE female farmer" "{OUT}/logs/prep_female_farmer.log" 2>/dev/null',
    f'export CP_BODY=longarm; bash {TOOL}/run_outfit.sh female farmer > {OUT}/logs/prep_female_farmer.log 2>&1', 900, raw=True)
# one-arm holding poses over the NORMAL clips (offhand.py, from the 1h grips and the focus cast; the other arm = the plain
# sheets'). LEFT: torch (closed fist, flame its own layer; also over the focus cast, so the torch stays while casting),
# palm (the spell book on it). RIGHT: focus (palm up, the spell focus above it). Suffixes _torch_<g>, _palm_<g>, _focus_<g>.
CAST = sel(("focus",))
OFF = {"torch": ("Left", ["torch"], ["arm_l", "torch", "torch_flame"], (("move", MOVE), ("fight", sel(("slash",))), ("cast", CAST))),
       "palm": ("Left", ["spellbook"], ["arm_l", "spellbook"], (("move", MOVE), ("fight", sel(("slash",))))),
       "focus": ("Right", ["spell_focus"], ["arm_r", "spell_focus"], (("move", MOVE), ("fight", sel(("slash",)))))}
for sex in ("female", "male"):
    t = sex[0]; X = "_x" if sex == "male" else ""; lg = f"{OUT}/logs"; w = W(sex)
    gf = f"{GD(sex)}/grip_d0_off.blend"
    # (stage T: after the B stage's focus cast bake, which it poses over)
    add("T", f"off_{sex}_offhand", f'[ -f "{gf}" ] && grep -q "OFFHAND SAVED" "{lg}/bake_{sex}_offhand.log" 2>/dev/null',
        f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/offhand.py -- {sex} --grips={GD(sex)}/grip_d0_idle_1h.blend,{GD(sex)}/grip_d0_1h.blend,{GD(sex)}/grip_d0_src_focus_1h.blend --out={gf} > {lg}/bake_{sex}_offhand.log 2>&1', 600)
    by_src = {}
    for slot, lst_ in man["sexes"][sex]["slots"].items():
        for p in lst_:
            if p["layer"] and slot in ("chest", "hands", "ring"):
                by_src.setdefault(p["src_outfit"], []).append((slot, p))
    for pose, (side, its, layers, groups) in OFF.items():
        d = f"d0_off_{pose}"
        clips = [a for _, lst in groups for a in lst]
        add("V", f"vox_{sex}_{d}", last_npz(sex, d, clips),
            f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_vox{X}.py -- {sex} common --out={VX(sex, d)} --items={",".join(its)} --cls=off_{pose} --grip_file={gf} --anims={spec(clips)} --slots={",".join(its)} --hair=none > {lg}/vox_{sex}_{d}.log 2>&1',
            sum(a[2] for a in clips) * 13)
        arm = "_arm_" + side[0].lower()
        for gname, lst in groups:
            nm = {"arm_l": f"meshy_{t}_arm_l", "arm_r": f"meshy_{t}_arm_r", "torch": "meshy_torch", "torch_flame": "meshy_torch_flame", "spell_focus": "meshy_spell_focus", "spellbook": "meshy_spellbook"}
            test = " && ".join(f'grep -q \'"{lst[-1][0]}"\' "{STAGE}/{sex}/{nm[x]}_{pose}_{gname}.json" 2>/dev/null' for x in layers)
            cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} common --src={VX(sex, d)} --prefix=meshy_{t}_common '
                   f'--layers={",".join(layers)} --anims={rn(lst)} --suffix=_{pose}_{gname} --art={ART:g} --work={OUT}/work/{d}__{pose}_{gname} --out={STAGE}/{sex} --arm_hiders= > {lg}/rend_{sex}_off_{pose}_{gname}.log 2>&1')
            add("R", f"rend_{sex}_off_{pose}_{gname}", test, cmd, sum(n for _, _, n, _ in lst) * 6 + 60)
        if pose == "torch":          # the swing clip holds the torch itself: plain arms, only torch and flame
            src, lst = "d0_c_torch_common", [BAKED["swing"]]
            add("V", f"vox_{sex}_{src}_swing", last_npz(sex, src, lst),
                f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_vox{X}.py -- {sex} common --out={VX(sex, src)} --items=torch --cls=1h --grip_file={GD(sex)}/grip_d0_src_swing_1h.blend --anims={spec(lst)} --slots=torch --hair=none > {lg}/vox_{sex}_{src}_swing.log 2>&1',
                sum(a[2] for a in lst) * 13)
            test = " && ".join(f'grep -q \'"{lst[-1][0]}"\' "{STAGE}/{sex}/{x}_torch_work.json" 2>/dev/null' for x in ("meshy_torch", "meshy_torch_flame"))
            cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} common --src={VX(sex, src)} --prefix=meshy_{t}_common '
                   f'--layers=torch,torch_flame --anims={rn(lst)} --suffix=_torch_work --art={ART:g} --work={OUT}/work/{src}__torch_work --out={STAGE}/{sex} --arm_hiders= > {lg}/rend_{sex}_off_torch_work.log 2>&1')
            add("R", f"rend_{sex}_off_torch_work", test, cmd, sum(n for _, _, n, _ in lst) * 6 + 60)
        for o, items in sorted(by_src.items()):          # sleeves and gloves of that side in the pose
            slots = sorted({s for s, _ in items})
            dp = f"d0_off_{pose}_{o}"
            add("V", f"vox_{sex}_{dp}", last_npz(sex, dp, clips),
                f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_vox{X}.py -- {sex} {o} --out={VX(sex, dp)} --items= --cls=off_{pose} --grip_file={gf} --anims={spec(clips)} --slots={",".join(slots)} --hair=none > {lg}/vox_{sex}_{dp}.log 2>&1',
                sum(a[2] for a in clips) * (9 + 1.2 * len(slots)))
            games = {}
            for s_, p in items:
                games.setdefault(p["game"], []).append(s_)
            for g, ss in sorted(games.items()):
                for gname, lst in groups:
                    ly = [s_ + arm for s_ in ss]
                    work = f"{OUT}/work/{dp}__{g}_{'_'.join(ss)}_{gname}"
                    cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} {o} --src={VX(sex, dp)} --prefix=meshy_{t}_{g} '
                           f'--layers={",".join(ly)} --anims={rn(lst)} --suffix=_{pose}_{gname} --art={ART:g} --work={work} --out={STAGE}/{sex} '
                           f'> {lg}/rend_{sex}_{dp}_{g}_{gname}.log 2>&1 && touch {work}/.done')
                    add("R", f"rend_{sex}_{dp}_{g}_{'_'.join(ss)}_{gname}", f'[ -f "{work}/.done" ]', cmd, sum(n for _, _, n, _ in lst) * (1.5 + 0.9 * len(ly)) + 60)
# ---------------------------------------------------------------------- write
with open(OUT + "/jobs.txt", "w", newline="\n") as fh:
    for st in ("G", "B", "T", "V", "R"):
        for s, tag, test, cmd in jobs:
            if s == st:
                fh.write(f"{s}\t{tag}\t{test}\t{cmd}\n")
open(OUT + "/stems_check.txt", "w").write("\n".join(chk) + "\n")
n = {st: sum(1 for j in jobs if j[0] == st) for st in "GBTVR"}
lines = [f"jobs {n}", "estimated machine hours (3 lanes = wall / 3): " + ", ".join(f"{k} {v / 3600:.1f} h" for k, v in cost.items()),
         f"total machine {sum(cost.values()) / 3600:.1f} h, wall with 3 lanes {sum(cost.values()) / 3600 / 3:.1f} h"]
open(OUT + "/jobs_summary.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
