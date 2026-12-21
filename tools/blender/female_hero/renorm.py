"""Rewrite a body/clothes npz into the frame the rig's measurements assume (figure spanning z -0.5..0.5).
python renorm.py <npz in build/mockups/female_hero, e.g. body_f500> <out label>

The female glbs span z -0.95..0.95 while the male body test (hero_test/rig_body.py, whose joints and weight regions are
proven) spans -0.5..0.5. Scaling hv by S and zmin by 1/S divides every position the rig sees by S and changes nothing else:
the voxel grid, the counts and the render height are untouched."""
import sys, os
import numpy as np

a = sys.argv[1:]
src, out = a[0], a[1]
D = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "build", "mockups", "female_hero")
d = dict(np.load(os.path.join(D, f"{src}.npz")))
occ = d["occ"]; k = np.nonzero(occ.any((0, 1)))[0]
hv = float(d["hv"]); zmin = float(d["zmin"]); org = d["origin"]
z0 = (k.min() + org[2]) / hv + zmin; z1 = (k.max() + org[2]) / hv + zmin
S = float(a[2]) if len(a) > 2 else (z1 - z0)                 # the figure's own height in glb units -> 1.0
d["hv"] = np.float64(hv * S); d["zmin"] = np.float64(zmin / S)
np.savez_compressed(os.path.join(D, f"{out}.npz"), **d)
print(f"{src} z {z0:+.3f}..{z1:+.3f} scale {S:.4f} -> {out}")
