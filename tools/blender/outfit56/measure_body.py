"""Print the female body's measurements as markdown (docs/outfit_install_guide.md, part D). Only needed when the body GLB changes.

  blender -b --factory-startup --python tools/blender/outfit56/measure_body.py -- <out.md>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

import bodyfit as B

b = B.Body(); V = b.V; out = []; P = out.append
cy = lambda z: float(np.interp(z, *B.CFG["axis"])); HY = B.CFG["head_y"]
TH = [0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180]
f = lambda x: "-" if not np.isfinite(x) else f"{x:.3f}"
P(f"# {B.CFG['word']} body: measurements\n\nMade by `tools/blender/outfit56/measure_body.py` from `" + B.GLB.replace("A:/IdleRealm/", "") + "`. Metres, T-pose, floor z = 0.\n"
  + ("Measured on the body turned upright, as the outfit tools show it to you (the file itself leans 6 degrees back).\n" if B.TILT else "") + ""
  "The body faces -y, its left is +x. The tables give the left side.\n")
P(f"Mesh: {len(V)} vertices, {len(b.T)} triangles, {len(b.bones)} bones (`mixamorig:` names), object transforms identity. Height {V[:, 2].max():.3f}, "
  f"arm span x +-{V[:, 0].max():.3f}, y {V[:, 1].min():.3f} (toes, face side) to {V[:, 1].max():.3f}.\n")
P("## Bones (head -> tail)\n\n| Bone | head x, y, z | tail x, y, z |\n|---|---|---|")
for n in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"):
    x = b.rig.data.bones[B.PRE + n]; h_, t_ = B.turn(B.FORWARD, [x.head_local, x.tail_local]); P(f"| {n} | {', '.join(f'{c:.3f}' for c in h_)} | {', '.join(f'{c:.3f}' for c in t_)} |")
P("\n## Torso, hips, legs: distance from the axis (0, cy(z)) at angle theta\n\n`cy(z)` = " + ", ".join(f"{v:.3f}" for v in B.CFG["axis"][1]) + " at z = " + ", ".join(f"{v:.3f}" for v in B.CFG["axis"][0]) + " (straight between). Arms left out. "
  "`-` = nothing hit (between the legs, or the armpit).\n\n| z | " + " | ".join(str(t) for t in TH) + " |\n|" + "---|" * (len(TH) + 1))
for z in (1.62, 1.58, 1.55, 1.52, 1.49, 1.46, 1.43, 1.40, 1.37, 1.34, 1.31, 1.28, 1.24, 1.20, 1.16, 1.12, 1.08, 1.04, 1.00, 0.95, 0.90, 0.80, 0.70, 0.60, 0.50, 0.40, 0.30, 0.20, 0.13):
    P(f"| {z:.2f} | " + " | ".join(f(r) for r in b.ring(b.torso if z > 1.2 else b.lower, np.array([0, cy(z), z]), TH)) + " |")
P("\n## Head: distance from the line x 0, y " + f"{HY:.3f}" + "\n\n| z | " + " | ".join(str(t) for t in TH) + " |\n|" + "---|" * (len(TH) + 1))
for z in (1.88, 1.86, 1.84, 1.82, 1.80, 1.78, 1.76, 1.74, 1.70, 1.66):
    P(f"| {z:.2f} | " + " | ".join(f(r) for r in b.ring(b.headm, np.array([0, HY, z]), TH)) + " |")
P("\n## Arm: section at distance x from the midline\n\n| x | centre y | centre z | y from..to | z from..to |\n|---|---|---|---|---|")
m = b.arm_w > 0.5
for x in (0.18, 0.22, 0.26, 0.30, 0.35, 0.39, 0.44, 0.50, 0.55, 0.60, 0.65, 0.70):
    v = V[m & (np.abs(V[:, 0] - x) < 0.006)]
    if not len(v):
        continue
    a, c = v.min(0), v.max(0); P(f"| {x:.2f} | {(a[1] + c[1]) / 2:.3f} | {(a[2] + c[2]) / 2:.3f} | {a[1]:.3f}..{c[1]:.3f} | {a[2]:.3f}..{c[2]:.3f} |")
v = V[b.mask(["LeftFoot", "LeftToeBase"]) > 0.5]; a, c = v.min(0), v.max(0)
P(f"\n## Foot\n\nx {a[0]:.3f}..{c[0]:.3f}, y {a[1]:.3f} (toes)..{c[1]:.3f} (heel), top z {c[2]:.3f}. ")
P("\n## Clips in the body GLB (24 fps)\n\n| Clip | frames |\n|---|---|")
for act in sorted(bpy.data.actions, key=lambda q: q.name):
    P(f"| {act.name} | {act.frame_range[0]:.0f}..{act.frame_range[1]:.0f} |")
P("\n## How far the run moves her (Run_03 and Running, every frame)\n")
hi = {}
for clip, fr, M in b.frames({"Run_03": 1.0, "Running": 1.0}):
    R = lambda n: M[b.bi[n]][:3, :3]
    ang = lambda A, C: np.degrees(np.arccos(np.clip((np.trace(A.T @ C) - 1) / 2, -1, 1)))
    down = R("LeftUpLeg") @ np.array([0, 0, -1.0]); hip = np.degrees(np.arctan2(-down[1], -down[2]))
    for k, x in (("thigh forward (+) / back (-)", hip), ("knee bend", ang(R("LeftUpLeg"), R("LeftLeg"))), ("elbow bend", ang(R("LeftArm"), R("LeftForeArm"))), ("upper arm from T-pose", ang(R("Spine2"), R("LeftArm")))):
        hi.setdefault(k, []).append(x)
P("| Joint (left) | least | most (degrees) |\n|---|---|---|")
for k, x in hi.items():
    P(f"| {k} | {min(x):.0f} | {max(x):.0f} |")
open(sys.argv[sys.argv.index("--") + 1], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n"); print("MEASURE PASS")
