"""Fit gate (light): PASS / WARN / FAIL per fitted piece from the reports the pipeline already writes.

python tools/blender/char_pipeline/fit_gate_lite.py [--sex=female,male] [--outfits=a,b]

Reads  art_src/characters/<sex>/working/anim_<outfit>.json   (anim_test.py: edge stretch per piece and clip)
Checks the worst edge stretch (p99.5 of edge-length ratio against the rest pose) in Run_03 and Roll_Dodge.
Limits from the pass-3 review (2026-12-13), set from the outfits the reviewers judged good or faulty:
  chest / hands / feet / head: WARN above 4, FAIL above 6
  waist / legs (skirts, robes, trousers): WARN above 5, FAIL above 8
An anim json older than the outfit's rigged .blend is reported STALE (re-run anim_test.py).
"""
import json, os, sys

ROOT = "A:/IdleRealm/art_src/characters"
LIM = {"chest": (4.0, 6.0), "hands": (4.0, 6.0), "feet": (4.0, 6.0), "head": (4.0, 6.0),
       "waist": (5.0, 8.0), "legs": (5.0, 8.0)}
CLIPS = ("Run_03", "Roll_Dodge")
opt = {k: v for k, v in (x[2:].split("=", 1) for x in sys.argv[1:] if x.startswith("--") and "=" in x)}
sexes = opt.get("sex", "female,male").split(",")
bad = 0
for sex in sexes:
    wd = f"{ROOT}/{sex}/working"
    outfits = opt.get("outfits", "").split(",") if "outfits" in opt else sorted(
        f[len("anim_"):-len(".json")] for f in os.listdir(wd)
        if f.startswith("anim_") and f.endswith(".json") and "_only_" not in f)
    for outfit in outfits:
        aj = f"{wd}/anim_{outfit}.json"; rb = f"{wd}/outfit_{outfit}_rigged.blend"
        if not os.path.exists(aj):
            print(f"GATE {sex} {outfit} MISSING anim json"); bad += 1; continue
        stale = os.path.exists(rb) and os.path.getmtime(aj) < os.path.getmtime(rb)
        rep = json.load(open(aj)); worst = "PASS"; lines = []
        for piece, clips in sorted(rep.items()):
            if not isinstance(clips, dict): continue
            slot = piece.split("_")[1] if piece.count("_") >= 2 else "chest"
            warn, fail = LIM.get(slot, (4.0, 6.0))
            for clip in CLIPS:
                r = clips.get(clip)
                if not isinstance(r, dict): continue
                s = r.get("stretch_p995", 0.0)
                v = "FAIL" if s > fail else "WARN" if s > warn else None
                if v:
                    lines.append(f"    {v} {piece} {clip} stretch_p995 {s} (frame {r.get('stretch_frame')}, max {r.get('max')})")
                    if v == "FAIL" or worst == "PASS": worst = v
        if stale: worst += " STALE"
        print(f"GATE {sex} {outfit} {worst}")
        for l in lines: print(l)
        bad += worst.startswith("FAIL")
print("GATE-FAILS", bad)
