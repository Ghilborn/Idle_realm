"""Render the Drowned Mariner's animations (rig_mariner.py) as preview frames.
blender -b --python render_mariner_anims.py -- [--anims=stance,run,swing,die] [--views=iso,side,front] [--tag=a1]
Frames: build/mockups/mariner_grid/anim_<tag>_<anim>_<view>_<f>.png (pack them into GIFs with anim_gif.py)."""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path.insert(0, BL); sys.path.insert(0, HERE)
os.environ.setdefault("KIT_ART_SCALE", "2")
import bpy  # noqa
import numpy as np
M = __import__(os.environ.get("MARINER_MODULE", "build_mariner_glb"))   # build_mariner_harpoon = harpoon variant
import rig_mariner as RG
import swamp_enemies.render_tier1 as R
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a.split("=")[0][2:]: a.split("=")[1] for a in args if a.startswith("--") and "=" in a}
ANIMS = getattr(M, "ANIMS", RG.MARINER_ANIMS); POSE = getattr(RG, getattr(M, "POSE_FN", "get_pose"))
anims = opt.get("anims", ",".join(a for a, _ in ANIMS)).split(",")
views = opt.get("views", "iso,side").split(",")
tag = opt.get("tag", "a1")
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid")
t0 = time.time()
cv = M.build_canvas(); hv_vox, kmin, _ = cv.height_voxels()
d = np.load(M.NPZ); zmin, HV = float(d["zmin"]), float(d["hv"])
R.VOX_SIZE = M.VOX
scene = setup_dark_studio_scene(samples=12); R._configure_threads(scene); R._tune_swamp_studio_lights()
root, objs, vs, quads = build_blender_mesh(cv, target_world_height=hv_vox * M.VOX, canonical_height=hv_vox)
R._tune_emissive_strength(1.55)
# rusted iron, not polished steel: the shiny steel mirrored the key light and turned the raised anchor pink
for m in bpy.data.materials:
    if getattr(M, "RUST_STEEL", True) and "Steel" in m.name and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Metallic"].default_value = 0.15; n.inputs["Roughness"].default_value = 0.82
                if "Specular IOR Level" in n.inputs: n.inputs["Specular IOR Level"].default_value = 0.25
arm = RG.rig(objs, cv, vs, zmin, HV)
body = [o for o in objs if any(m and "Cloth" in m.name for m in o.data.materials)] or objs
print("rigged", len(objs), "meshes", quads, "quads", f"{time.time()-t0:.0f}s", flush=True)
# (az, el, ortho, res): iso = the game's SE-facing 3/4 view; side = profile from the left; front
VIEW = dict(iso=(35, 28, 3.4, (700, 800)), side=(-90, 0, 3.4, (700, 800)), front=(0, 0, 3.4, (700, 800)))
nfs = dict(ANIMS)
for an in anims:
    nf = nfs[an]
    for f in range(nf):
        RG.apply_pose(arm, body, an, f, nf, POSE)
        for v in views:
            az, el, ortho, res = VIEW[v]
            a, e = math.radians(az), math.radians(el); r = 6.5; tz = 1.0
            cam = (-r * math.cos(e) * math.sin(a), -r * math.cos(e) * math.cos(a), tz + r * math.sin(e))
            render_view(scene, os.path.join(OUT, f"anim_{tag}_{an}_{v}_{f}.png"), cam, (0.0, 0.0, tz), res=res, ortho_scale=ortho)
        print(an, f, f"{time.time()-t0:.0f}s", flush=True)
print("done", f"{time.time()-t0:.0f}s")
