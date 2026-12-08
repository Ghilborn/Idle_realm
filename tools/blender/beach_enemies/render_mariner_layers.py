"""Render the layered Drowned Mariner (mariner_layers.py, option B) as preview frames with a transparent background.
blender -b --python render_mariner_layers.py -- --weapon=anchor|harpoon [--body=stance,run,swing,die] [--views=iso] [--tag=L1]
Per frame, two passes:
  body    weapon hidden (no weapon shadow either: the body layer is shared by every weapon)
  weapon  body as a holdout (it still hides and shades the weapon, but draws nothing), floor hidden
Out: build/mockups/mariner_grid/lay_<tag>_body_<anim>_<view>_<f>.png and lay_<tag>_<weapon>_<anim>_<view>_<f>.png
(pack and compare with layer_preview.py)."""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path.insert(0, BL); sys.path.insert(0, HERE)
os.environ.setdefault("KIT_ART_SCALE", "2")
import bpy  # noqa
import mathutils
import numpy as np
import mariner_layers as ML
import rig_mariner as RG
import swamp_enemies.render_tier1 as R
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = {a.split("=")[0][2:]: a.split("=")[1] for a in args if a.startswith("--") and "=" in a}
weapon = opt.get("weapon", "anchor")
w_anims = [a for a in opt.get("wanims", ",".join(RG.WEAPON_ANIMS[weapon])).split(",") if a]
b_anims = [a for a in opt.get("body", "").split(",") if a]
views = opt.get("views", "iso").split(","); tag = opt.get("tag", "L1")
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid")
t0 = time.time()
cb, cw, cc = ML.canvases(weapon)
d = np.load(ML.NPZ); zmin, HV = float(d["zmin"]), float(d["hv"])
hb, kb, _ = cb.height_voxels(); _, kw, _ = cw.height_voxels(); _, kc, _ = cc.height_voxels()
assert kc == kb, "the weapon reaches below the feet: grounding would differ between layers"
R.VOX_SIZE = ML.VOX
scene = setup_dark_studio_scene(samples=12); R._configure_threads(scene); R._tune_swamp_studio_lights()
scene.render.film_transparent = True
_, bobjs, vs, _ = build_blender_mesh(cb, target_world_height=hb * ML.VOX, canonical_height=hb)
_, wobjs, _, _ = build_blender_mesh(cw, target_world_height=hb * ML.VOX, canonical_height=hb)
for o in wobjs:  # build_blender_mesh grounds each canvas at its own lowest voxel: put the weapon back on the body's grid
    o.data.transform(mathutils.Matrix.Translation((0.0, 0.0, (kw - kb) * vs)))
R._tune_emissive_strength(1.55)
if weapon == "anchor":  # rusted iron, not polished steel (the shiny steel turned the raised anchor pink)
    for o in wobjs:
        for m in o.data.materials:
            if m and "Steel" in m.name and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Metallic"].default_value = 0.15; n.inputs["Roughness"].default_value = 0.82
                        if "Specular IOR Level" in n.inputs: n.inputs["Specular IOR Level"].default_value = 0.25
arm = RG.rig(bobjs + wobjs, cc, vs, zmin, HV)
ground = [o for o in bobjs if any(m and "Cloth" in m.name for m in o.data.materials)] or bobjs
floor = bpy.data.objects.get("DarkStudioFloor")
print("rigged", len(bobjs), "+", len(wobjs), "meshes", f"{time.time()-t0:.0f}s", flush=True)
VIEW = dict(iso=(35, 28, 3.4, (700, 800)), side=(-90, 0, 3.4, (700, 800)), front=(0, 0, 3.4, (700, 800)))
nfs = dict(RG.LAYER_ANIMS)


def shoot(path, v):
    az, el, ortho, res = VIEW[v]
    a, e = math.radians(az), math.radians(el); r = 6.5; tz = 1.0
    cam = (-r * math.cos(e) * math.sin(a), -r * math.cos(e) * math.cos(a), tz + r * math.sin(e))
    render_view(scene, path, cam, (0.0, 0.0, tz), res=res, ortho_scale=ortho)


def body_pass(an, f, v):
    for o in wobjs: o.hide_render = True
    shoot(os.path.join(OUT, f"lay_{tag}_body_{an}_{v}_{f}.png"), v)
    for o in wobjs: o.hide_render = False


def weapon_pass(an, f, v, hidden=False):
    """hidden: the weapon has left the hand (thrown harpoon in flight): an empty frame."""
    for o in bobjs: o.is_holdout = True
    for o in wobjs: o.hide_render = hidden
    if floor: floor.hide_render = True
    shoot(os.path.join(OUT, f"lay_{tag}_{weapon}_{an}_{v}_{f}.png"), v)
    for o in bobjs: o.is_holdout = False
    for o in wobjs: o.hide_render = False
    if floor: floor.hide_render = False


for an in dict.fromkeys(b_anims + w_anims):
    nf = nfs[an]
    for f in range(nf):
        RG.apply_pose(arm, ground, an, f, nf, RG.get_pose_layers)
        for v in views:
            if an in b_anims: body_pass(an, f, v)
            if an in w_anims: weapon_pass(an, f, v, bool(RG.get_pose_layers(an, f, nf).get("weapon_hidden")))
        print(an, f, f"{time.time()-t0:.0f}s", flush=True)
print("done", f"{time.time()-t0:.0f}s")
