"""Checks the upright fitting (rotate forward, fit, rotate back) in numbers. Builds nothing and saves nothing.

  OUTFIT_SEX=m blender -b --factory-startup --python-exit-code 1 --python tools/blender/outfit56/selftest_upright.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import *

bad = []


def check(name, value, ok, unit_=""):
    print(f"UPRIGHT {'ok  ' if ok else 'FAIL'} {name}: {value}{unit_}"); bad.extend([] if ok else [name])


me = body.obj.data; raw = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", raw); raw = raw.reshape(-1, 3)
check("body file untouched, points turned back land on it", round(1000 * np.abs(B.turn(B.BACK, body.V) - raw).max(), 5), np.abs(B.turn(B.BACK, body.V) - raw).max() < 1e-6, " mm")
for sd in ("Left", "Right"):
    f = body.V[body.mask([sd + "Foot", sd + "ToeBase"]) > 0.5]; heel = f[:, 1].max(); t = (heel - f[:, 1]) / (heel - f[:, 1].min()); d = 1000 * (f[t > 0.55][:, 2].min() - f[t < 0.3][:, 2].min())
    check(f"{sd} sole, forefoot against heel", round(d, 1), abs(d) < 2.5, " mm")
n, k = (B.turn(B.FORWARD, [body.rig.data.bones[B.PRE + b].head_local])[0] for b in ("Neck", "LeftFoot")); a = np.degrees(np.arctan2(n[1] - k[1], n[2] - k[2])); check("neck over the ankles", round(a, 1), abs(a) < 1.5, " degrees back")
M = body.pose_mats("Run_03", 4.0); X, _ = B.lbs(body.V, body.W, M); dg = bpy.context.evaluated_depsgraph_get(); e = body.obj.evaluated_get(dg); m = e.to_mesh(); Y = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", Y); Y = Y.reshape(-1, 3)
check("posed body the same as Blender's own", round(1000 * np.abs(X - Y).max(), 3), np.abs(X - Y).max() < 2e-3, " mm"); body.rig.data.pose_position = "REST"
clear = lambda V: B.signed(body.bvh, np.asarray(V).reshape(-1, 3))[0].min() * 1000
hip = CFG["hip"]; T, Z = np.meshgrid(np.arange(-180, 180, 10.0), np.linspace(hip - 0.05, hip + 0.08, 6)); c = clear(pol(T, Z, hipR(T, Z) + 0.008)); check("hip surface clears the skin", round(c, 1), c > 4, " mm")
R = torso_shell(1.20, 1.52); T, Z = np.meshgrid(np.r_[np.arange(-60, 61, 10.0), np.arange(130, 231, 10.0)], np.linspace(1.24, 1.42, 8)); c = clear(pol(T, Z, R(T, Z) + 0.008)); check("chest surface clears the skin", round(c, 1), c > 3, " mm")
P = np.array([on_head(t, 1.80, 0.004) for t in range(0, 360, 15)]); c = clear(P); check("head band clears the skin", round(c, 1), c > 2, " mm")
pc = Piece("test"); V, N, F = boot(pc, 1, 0.30); c = clear(V[V[:, 2] > 0.03]); check("boot clears the skin above the sole", round(c, 1), c > 1.5, " mm")
s = next(i for i, t in enumerate(pc.tag) if t[0] == "sole"); sole = np.asarray(pc.v[s]); under = sole[sole[:, 2] < sole[:, 2].min() + 0.0025]; fit = np.polyfit(under[:, 1], under[:, 2], 1)[0]; check("boot sole level with the floor", round(np.degrees(np.arctan(fit)), 2), abs(np.degrees(np.arctan(fit))) < 0.5, " degrees")
W0 = skirtW(np.array([0.0, 90.0, 180.0]), np.array([0.3, 0.3, 0.3]), 1); check("skirt weights add up", np.round(W0.sum(1), 3), np.allclose(W0.sum(1), 1))
print("UPRIGHT", B.SEX, "tilt", B.TILT, "axis", [round(v, 3) for v in CFG["axis"][1]], "RESULT", "FAIL " + str(bad) if bad else "PASS")
if bad:
    sys.exit(1)
