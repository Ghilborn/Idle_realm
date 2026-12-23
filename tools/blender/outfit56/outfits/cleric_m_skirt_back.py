"""Male cleric: keeps the back of the skirt behind its front when he runs (run once on the rigged blend, after every full build of cleric_m.py; the shape and the paint stay).
The drape solve (source/skirt_weights.npz) has no crossing in the run, but the build's later weight_fix pulls the back onto the nearest leg, which swings it out through the front.
This gives the back half of the skirt (all its cloths, bands and trims, not the leggings) its solved weights again.

  blender -b <outfit_cleric_rigged.blend> --python tools/blender/outfit56/outfits/cleric_m_skirt_back.py -- [--amount=1.0] --save | --copy=<file>
"""
import os
import sys

import bpy
import numpy as np

ARG = dict((a[2:].split("=") + [""])[:2] for a in sys.argv[sys.argv.index("--") + 1:]); AMOUNT = float(ARG.get("amount", 1.0))
SIMB = ["mixamorig:" + b for b in ("Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg")]
rig, ob = bpy.data.objects["rig_m"], bpy.data.objects["m_legs_cleric"]; me = ob.data
if me.get("skirt_back"):
    sys.exit("this blend already has the skirt fix")
q = np.load(os.path.join(os.path.dirname(bpy.data.filepath), "skirt_weights.npz")); P = q["P"].astype(float); nv, nu = P.shape[:2]
names = [b.name for b in rig.data.bones]; G = q["W"].reshape(nv, nu, -1).astype(float)[:, :, [names.index(s) for s in SIMB]]
# the grid was made on the body turned 6 degrees upright (bodyfit.FORWARD); the blend holds the body as it is in its file
c, s, y0 = np.cos(np.radians(6.0)), np.sin(np.radians(6.0)), 0.03
V = np.array([v.co for v in me.vertices]); V = np.stack([V[:, 0], c * V[:, 1] - s * V[:, 2] + y0 - c * y0, s * V[:, 1] + c * V[:, 2] - s * y0], 1)
mats = [m.name for m in me.materials]; use = np.zeros(len(V), bool)
for p in me.polygons:
    if "legcloth" not in mats[p.material_index]:
        use[list(p.vertices)] = True
ang = np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - np.interp(V[:, 2], P[:, 0, 2], P[:, nu // 4, 1]))))      # the grid turns round this line: its column at -90 degrees lies on it
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
amt = AMOUNT * step(90, 130, np.abs(ang)) * step(1.02, 0.88, V[:, 2]) * use
fi = np.clip(np.interp(V[:, 2], P[:, 0, 2], np.arange(nv)), 0, nv - 1.001); fj = ((ang + 180) / 360 * nu) % nu; i0, j0 = fi.astype(int), fj.astype(int) % nu; a, b = (fi - i0)[:, None], (fj % 1)[:, None]; j1 = (j0 + 1) % nu
W = G[i0, j0] * (1 - a) * (1 - b) + G[i0, j1] * (1 - a) * b + G[i0 + 1, j0] * a * (1 - b) + G[i0 + 1, j1] * a * b; W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
gs = [ob.vertex_groups[x] for x in SIMB]; gi = {g.index: k for k, g in enumerate(gs)}
for i in np.flatnonzero(amt > 1e-3):
    cur = np.zeros(5)
    for g in me.vertices[i].groups:
        if g.group in gi:
            cur[gi[g.group]] = g.weight
    new = cur * (1 - amt[i]) + W[i] * cur.sum() * amt[i]
    for g, x in zip(gs, new):
        g.add([int(i)], float(x), "REPLACE")
me["skirt_back"] = AMOUNT; print("skirt points changed", int((amt > 1e-3).sum()))
if "save" in ARG:
    bpy.ops.wm.save_mainfile()
elif "copy" in ARG:
    bpy.ops.wm.save_as_mainfile(filepath=ARG["copy"], copy=True)
