"""review_renders: the pictures the second-agent review reads (owner 2026-12-12), in parallel Blender runs.

python tools/blender/char_pipeline/review_renders.py [--sex=female,male] [--outfits=fancy,..] [--skip=head]
       [--jobs=3] [--whole-only] [--pieces-only]

For every rigged outfit (art_src/characters/<sex>/working/outfit_<outfit>_rigged.blend):
  * the whole outfit, and
  * each piece ALONE on the bare body (--show=<slot>: the body shows wherever the other pieces covered it),
each as the rest pose (front, left, back, iso) and the four test clips (front, left, back; 6 frames), then
review_sheet.py makes art_src/characters/review/<sex>_<outfit>[_only_<slot>].png.
Logs: build/review_renders/<sex>_<outfit>[_<slot>].log. Prints REVIEWSHEET lines and a DONE line.
"""
import glob, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
BLENDER = "A:/Tools/blender/blender.exe"
AT = os.path.join(ROOT, "tools", "blender", "char_pipeline", "anim_test.py")
SHEET = os.path.join(ROOT, "tools", "blender", "char_pipeline", "review_sheet.py")
LOGS = os.path.join(ROOT, "build", "review_renders")
opt = {k: v for k, v in (x[2:].split("=", 1) if "=" in x else (x[2:], "1") for x in sys.argv[1:] if x.startswith("--"))}
sexes = opt.get("sex", "female,male").split(",")
only = set(opt["outfits"].split(",")) if "outfits" in opt else None
skip = set(opt.get("skip", "").split(",")) - {""}
os.makedirs(LOGS, exist_ok=True)


def slots(sex, outfit):
    r = json.load(open(f"{ROOT}/art_src/characters/{sex}/working/anim_{outfit}.json"))
    return sorted({k.split("_")[1] for k in r if "_" in k})


jobs = []
for sex in sexes:
    for f in sorted(glob.glob(f"{ROOT}/art_src/characters/{sex}/working/outfit_*_rigged.blend")):
        outfit = os.path.basename(f)[len("outfit_"):-len("_rigged.blend")]
        if only and outfit not in only:
            continue
        if "pieces-only" not in opt:
            jobs.append((sex, outfit, None))
        if "whole-only" not in opt:
            jobs += [(sex, outfit, s) for s in slots(sex, outfit) if s not in skip]


def run(job):
    sex, outfit, slot = job
    show = [f"--show={slot}"] if slot else []
    log = os.path.join(LOGS, f"{sex}_{outfit}" + (f"_{slot}" if slot else "") + ".log")
    with open(log, "w") as lf:
        for extra in (["--clips=REST", "--frames=1", "--views=front,left,back,iso"],
                      ["--frames=6", "--views=front,left,back"]):
            r = subprocess.run([BLENDER, "-b", "--python", AT, "--", sex, outfit] + show + extra,
                               stdout=lf, stderr=subprocess.STDOUT, timeout=1800)
            if r.returncode:
                return f"REVIEWFAIL {sex} {outfit} {slot} (see {log})"
    suf = [f"--suffix=_only_{slot}"] if slot else []
    out = subprocess.run([sys.executable, SHEET, sex, outfit] + suf, capture_output=True, text=True).stdout.strip()
    return f"REVIEWSHEET {sex} {outfit} {slot or 'whole'}: {out}"


print(f"REVIEWJOBS {len(jobs)}", flush=True)
with ThreadPoolExecutor(int(opt.get("jobs", 3))) as ex:
    for line in ex.map(run, jobs):
        print(line, flush=True)
print("DONE", flush=True)
