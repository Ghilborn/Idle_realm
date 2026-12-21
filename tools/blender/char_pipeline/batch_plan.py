"""Plans the kept-pieces sprite batch for ONE sex (docs/plans/piece_manifest.json) and writes the lane job files.

python tools/blender/char_pipeline/batch_plan.py <female|male> [--lanes=3] [--only=outfit,..] [--list]

Writes build/batch/<sex>_lane<k>.tsv: one job per line, `tag <TAB> skip-test <TAB> command` (bash; run by batch_voxel.sh).
A UNIT is one source outfit: its voxel invocations first, then its render runs, all in one lane (units go to the lane with
the least planned work). Resumable: a job whose skip-test holds (last npz of its anims exists / the sheet json already
holds the last anim) is skipped. Every job is a separate Blender process (3 lanes = at most 3 at once).

Voxel dirs: art_src/characters/<sex>/working/sprites/b_<outfit> (pieces + the default hair style), b_<outfit>_h_<style>
(other hair styles, hair only), b_bare_<style> (bare hair, on the common outfit's body). Sheets go to assets/rendered/layers.
Female: three voxel invocations per outfit, like the pilot: stance with grip_idle_1h, run + slash with grip_1h (class 1h),
the rest on the raw clips. Male has no grip files yet: one invocation on the raw clips.
"""
import json, os, sys

ROOT = "A:/IdleRealm"
BL = "A:/Tools/blender/blender.exe"
TOOL = ROOT + "/tools/blender/char_pipeline"
LAYERS = ROOT + "/assets/rendered/layers"
a = sys.argv[1:]
sex = a[0]
opt = {x[2:].split("=", 1)[0]: (x.split("=", 1)[1] if "=" in x else "1") for x in a[1:] if x.startswith("--")}
LANES = min(3, int(opt.get("lanes", 3)))        # owner rule: at most 3 Blender processes at once
ONLY = [x for x in opt.get("only", "").split(",") if x]
tag = sex[0]
man = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "docs", "plans", "piece_manifest.json")))
S = man["sexes"][sex]
W = f"{ROOT}/art_src/characters/{sex}/working"
HAS_GRIP = os.path.exists(f"{W}/grip_1h.blend") and os.path.exists(f"{W}/grip_idle_1h.blend")
styles = S["hair"]["styles"]; hair_on = S["hair"]["worn_under_head_outfits"]
# anim sets: (game, clip, frames, mode)
STANCE = [("stance", "Stand_and_Drink", 8, "loop")]
RUNS = [("run", "Run_03", 16, "loop"), ("slash", "Right_Hand_Sword_Slash", 12, "once")]
RAW = [("walk", "Walking", 16, "loop"), ("die", "Dead", 16, "once"), ("block", "Shield_Push_Left", 8, "once"),
       ("heavy", "Heavy_Hammer_Swing", 12, "once"), ("shoot", "Archery_Shot_1", 12, "once"),
       ("cast", "mage_soell_cast_3", 10, "once"), ("sit", "Sit_and_Drink", 2, "once")]
ALL = STANCE + RUNS + RAW
ANIMS_R = ",".join(f"{g}:{n}" for g, _, n, _ in ALL)
LAST = ALL[-1][0]


def anims_arg(lst):
    return ",".join(f"{g}:{c}:{n}:{m}" for g, c, n, m in lst)


def last_npz(d, lst):
    g, _, n, _ = lst[-1]
    return f'[ -f "{W}/sprites/{d}/{g}_{n - 1:02d}.npz" ]'


def vox_jobs(d, outfit, slots, hair, bare=False, single=False):
    """voxel invocations into sprites/<d>"""
    base = f'"{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_vox.py -- {sex} {outfit} --out={d} --items= --hair={hair or "none"}'
    if slots: base += " --slots=" + ",".join(slots)
    if bare: base += " --bare=1"
    jobs = []
    if HAS_GRIP and not single:
        jobs.append((f"vox_{d}_stance", last_npz(d, STANCE), f"{base} --cls=1h --grip_file={W}/grip_idle_1h.blend --anims={anims_arg(STANCE)}"))
        jobs.append((f"vox_{d}_run", last_npz(d, RUNS), f"{base} --cls=1h --grip_file={W}/grip_1h.blend --anims={anims_arg(RUNS)}"))
        jobs.append((f"vox_{d}_raw", last_npz(d, RAW), f"{base} --cls=raw --anims={anims_arg(RAW)}"))
    else:       # no class grips: the clips' own arms
        jobs.append((f"vox_{d}_raw", last_npz(d, ALL), f"{base} --cls=raw --anims={anims_arg(ALL)}"))
    return jobs


def rend_job(d, outfit, prefix, layers, expect, hair=None, hair_on=None, arm_hiders=None):
    cmd = (f'KIT_ART_SCALE=1 "{BL}" -b --factory-startup --python-exit-code 1 --python {TOOL}/sprite_render.py -- {sex} {outfit} --src={d} '
           f'--prefix={prefix} --layers={",".join(layers)} --anims={ANIMS_R} --work={ROOT}/build/sprites/batch/{d}__{prefix} --out={LAYERS}')
    if hair: cmd += f" --hair={hair}"
    if hair_on is not None: cmd += f" --hair_on={hair_on}"
    if arm_hiders is not None: cmd += f" --arm_hiders={arm_hiders}"     # shared arms: body holdout only (review fix 2026-12-16)
    test = " && ".join(f'grep -q \'"{LAST}"\' "{LAYERS}/{f}.json" 2>/dev/null' for f in expect)
    return (f"rend_{d}_{'_'.join(layers)}__{prefix}", test, cmd)


units = []      # (name, cost_s, [jobs])
by_src = {}
for slot, lst in S["slots"].items():
    for p in lst:
        if p["layer"]: by_src.setdefault(p["src_outfit"], []).append((slot, p))
NP = sum(n for _, _, n, _ in ALL)
for o, items in sorted(by_src.items()):
    if ONLY and o not in ONLY: continue
    slots = sorted({s for s, _ in items})
    hair_here = o in hair_on and "head" in slots
    d = f"b_{o}"
    jobs = vox_jobs(d, o, slots + (["hair"] if hair_here else []), styles[0] if hair_here else None)
    games = {}
    for s, p in items: games.setdefault(p["game"], []).append(s)
    for g, ss in sorted(games.items()):
        jobs.append(rend_job(d, o, f"meshy_{tag}_{g}", ss, [f"meshy_{tag}_{g}_{s}" for s in ss]))
    if hair_here:
        jobs.append(rend_job(d, o, f"meshy_{tag}_{o}", ["hair"], [f"meshy_{tag}_hair_{styles[0]}_on_{o}"], hair=styles[0], hair_on=o))
    if o == "common":     # body and arms once per sex (1h class arms), from the common outfit's run
        jobs.append(rend_job(d, o, f"meshy_{tag}_{o}", ["body", "arms"], [f"meshy_{tag}_body", f"meshy_{tag}_arms"], arm_hiders=""))
    cost = NP * (13 + 1.2 * (len(items) + hair_here)) + NP * 2.0 * (len(items) + hair_here + 2)
    units.append((o, cost, jobs))
# hair-only voxel runs: the other styles under each head piece, and the bare hair of every style (on the common body)
for st in styles:
    for o in hair_on + ["bare"]:
        if st == styles[0] and o != "bare": continue        # that one is in the outfit's own run
        if ONLY and o not in ONLY and not (o == "bare" and "common" in ONLY): continue
        src = "common" if o == "bare" else o
        d = f"b_bare_{st}" if o == "bare" else f"b_{o}_h_{st}"
        jobs = vox_jobs(d, src, ["hair"], st, bare=(o == "bare"), single=True)
        name = f"meshy_{tag}_hair_{st}" + ("" if o == "bare" else f"_on_{o}")
        jobs.append(rend_job(d, src, f"meshy_{tag}_{src}", ["hair"], [name], hair=st, hair_on=("" if o == "bare" else o)))
        units.append((f"hair_{st}_{o}", NP * 14.5 + NP * 2.0 * 3, jobs))
lanes = [[] for _ in range(LANES)]; load = [0.0] * LANES
for name, cost, jobs in sorted(units, key=lambda u: -u[1]):
    k = load.index(min(load)); lanes[k].append((name, jobs)); load[k] += cost
outd = f"{ROOT}/build/batch"; os.makedirs(outd, exist_ok=True)
for k, L in enumerate(lanes, 1):
    with open(f"{outd}/{sex}_lane{k}.tsv", "w", encoding="utf-8", newline="\n") as fh:
        for name, jobs in L:
            for t, test, cmd in jobs: fh.write(f"{t}\t{test or 'false'}\t{cmd}\n")
njobs = sum(len(j) for _, j in [u[::2] for u in units])
print(f"{sex}: {len(units)} units, {sum(len(u[2]) for u in units)} jobs, {LANES} lanes, grips {'yes' if HAS_GRIP else 'NO (raw clips)'}; "
      f"planned lane hours {[round(x / 3600, 1) for x in load]}")
if "list" in opt:
    for k, L in enumerate(lanes, 1):
        print(f"lane {k}:", ", ".join(n for n, _ in L))
