"""Lengthen a body glb's feet to the side reference's (TRELLIS gives stubby feet, and reshape_profile.py deliberately leaves the bottom of the figure alone).
blender -b --python tools/blender/hero_test/fix_feet.py -- <in.glb> <side_ref> <out.glb> [max_scale=1.8]
The foot is stretched forward from the heel below the ankle, fading to nothing at the ankle, so the leg is untouched. Reference: figure facing RIGHT."""
import bpy, sys, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, ref, out = a[0], a[1], a[2]
CAP = float(a[3]) if len(a) > 3 else 1.8

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]

img = bpy.data.images.load(ref); W, H = img.size
px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[::-1]
R = (px[..., 3] > 0.5) if px[..., 3].min() < 0.5 else (px[..., :3].min(2) < 0.965)
c = R.sum(1); k = np.nonzero(c >= 0.02 * c.max())[0]; r0, r1 = int(k.min()), int(k.max()); ppu = r1 - r0 + 1

P = []
for o in objs:
    n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    Mw = np.array(o.matrix_world); P.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3]))
A = np.concatenate([w for _, w in P]); z0, z1 = A[:, 2].min(), A[:, 2].max(); hz = z1 - z0

BAND = 0.055                                                            # the sole-to-toes band, as a fraction of body height
# both figures are measured from the SHIN centre (the overlay's own alignment), so a foot set too far back shows up as a shift, not a length
shin_r = R[int(r1 - 0.26 * ppu):int(r1 - 0.16 * ppu)]
sc = np.mean([np.nonzero(shin_r[i])[0].mean() for i in range(len(shin_r)) if shin_r[i].any()])
band = R[int(r1 - BAND * ppu):r1 + 1]; cols = np.nonzero(band.any(0))[0]
r_toe = (cols.max() - sc) / float(ppu); r_heel = (cols.min() - sc) / float(ppu)        # front is +x in the reference, so toe > heel
shin_m = A[(A[:, 2] > z0 + 0.16 * hz) & (A[:, 2] < z0 + 0.26 * hz)]
sm = (shin_m[:, 1].min() + shin_m[:, 1].max()) / 2
foot = A[A[:, 2] < z0 + BAND * hz]
m_toe = (sm - foot[:, 1].min()) / hz; m_heel = (sm - foot[:, 1].max()) / hz            # front is -y in the mesh
scale = min(max((r_toe - r_heel) / (m_toe - m_heel), 1 / CAP), CAP)
print("from the shin centre, in body heights: heel/toe reference %.4f/%.4f, model %.4f/%.4f" % (r_heel, r_toe, m_heel, m_toe))
print("foot scale %.3f, shift forward %.4f" % (scale, r_heel - m_heel * scale))

ZANK = z0 + 0.10 * hz                                                   # fade out by the ankle
for o, w in P:
    sel = w[:, 2] < ZANK
    t = np.clip((ZANK - w[:, 2]) / (ZANK - z0), 0, 1)[sel]
    f = (sm - w[sel, 1]) / hz                                           # front-positive, from the shin centre
    nf = r_heel + (f - m_heel) * scale                                  # heel -> heel, toe -> toe
    w[sel, 1] = sm - (f + t * (nf - f)) * hz
    me = o.data; n = len(me.vertices); Mw = np.array(o.matrix_world); Mi = np.linalg.inv(Mw)
    me.vertices.foreach_set("co", (np.c_[w, np.ones(n)] @ Mi.T)[:, :3].astype(np.float32).ravel()); me.update()

bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out)
