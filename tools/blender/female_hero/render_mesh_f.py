"""The SAME fitted garments rendered as MESHES instead of voxels, for comparison.
KIT_ART_SCALE=2 blender -b --python tools/blender/female_hero/render_mesh_f.py -- <fitted clothes glb> <body glb> [out=mesh]
The fitter (fit_mesh.py) deforms the owner's garment meshes in 3D and exports them; voxelise_outfit.py then samples that
export onto the 1/500 u grid. This script skips the sampling and shows the deformed meshes themselves, so the two renders
differ ONLY by the voxelisation. Smooth shading, the glb's own textures."""
import os, sys, math
os.environ.setdefault("KIT_ART_SCALE", "2")
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL)); sys.path[:0] = [BL]
import bpy, numpy as np, common as C
from hero_v6.render_engine import setup_dark_studio_scene, render_view
a = sys.argv[sys.argv.index("--") + 1:]
clothes, bodyglb = a[0], a[1]; out = a[2] if len(a) > 2 else "mesh"
D = os.path.join(REPO, "build", "mockups", "female_hero")
scene = setup_dark_studio_scene(samples=24)
keep = set(bpy.data.objects)
for g in (bodyglb, clothes):
    bpy.ops.import_scene.gltf(filepath=g)
objs = [o for o in bpy.data.objects if o not in keep and o.type == "MESH"]
print("imported %d meshes" % len(objs))
# one group transform: scale the whole figure to 1.65 u tall and stand it on z=0
zs = [(o.matrix_world @ v.co).z for o in objs for v in o.data.vertices]
lo, hi = min(zs), max(zs); s = 1.65 / (hi - lo)
for o in objs:
    o.matrix_world = __import__("mathutils").Matrix.Translation((0, 0, -lo * s)) @ __import__("mathutils").Matrix.Scale(s, 4) @ o.matrix_world
    for p in o.data.polygons: p.use_smooth = True
    for m in o.data.materials:
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    n.inputs["Roughness"].default_value = 0.65
                    if "Specular IOR Level" in n.inputs: n.inputs["Specular IOR Level"].default_value = 0.3
# the split glb's pieces carry flat part-ID colours (that is how split_outfit.py tells them apart), so give each the
# same placeholder tone dress.py uses for its voxels - otherwise the two renders differ by palette as well as by method
COL = {"shirt": (0.84, 0.80, 0.70), "trousers": (0.37, 0.32, 0.27), "belt": (0.33, 0.22, 0.14),
       "boot_l": (0.29, 0.19, 0.12), "boot_r": (0.29, 0.19, 0.12),
       "bracer_l": (0.42, 0.29, 0.18), "bracer_r": (0.42, 0.29, 0.18)}
for o in objs:
    c = COL.get(o.name)
    if c is None: continue
    m = bpy.data.materials.new(o.name + "_m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1.0)
    b.inputs["Roughness"].default_value = 0.7
    o.data.materials.clear(); o.data.materials.append(m)

CZ, OS, RES = 0.85, 2.1, (480, 480)
_hr = int(os.environ.get("HIRES", "0"))
if _hr: RES = (480 * _hr, 480 * _hr)
VIEW = dict(front=(0, -7, CZ), side=(7, 0, CZ), back=(0, 7, CZ), iso=(-3.9, -5.3, CZ + 3.25))
row = []
for v, cam in VIEW.items():
    p = os.path.join(D, f"{out}_{v}.png"); render_view(scene, p, cam, (0, 0, CZ), res=RES, ortho_scale=OS); row.append(C.load_rgba(p))
C.save_rgba(np.concatenate(row, 1), os.path.join(D, f"{out}.png"))
print("wrote", os.path.join(D, f"{out}.png"))
