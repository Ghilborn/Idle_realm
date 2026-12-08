"""Shaded ortho turnaround of mariner v2 at the reference framing. blender -b --python render_v2.py -- [tag] [--views=front,side,back,det_head,...]
Outputs build/mockups/mariner_grid/r_<tag>_<view>.png (700x900, same 580px-tall figure scale as the reference sheet at 1.2x)."""
import math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path.insert(0, BL); sys.path.insert(0, HERE)
os.environ.setdefault("KIT_ART_SCALE", "2")
import bpy  # noqa
M = __import__(os.environ.get("MARINER_MODULE", "build_mariner_v2"))
import swamp_enemies.render_tier1 as R
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view
args = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
tag = next((a for a in args if not a.startswith("--")), "x")
views = next((a.split("=")[1].split(",") for a in args if a.startswith("--views=")), ["front", "side", "back"])
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid")
t0 = time.time()
cv = M.build_canvas(); hv, kmin, _ = cv.height_voxels()
R.VOX_SIZE = M.VOX
scene = setup_dark_studio_scene(samples=14); R._configure_threads(scene); R._tune_swamp_studio_lights()
root, objs, vs, quads = build_blender_mesh(cv, target_world_height=hv * M.VOX, canonical_height=hv)
R._tune_emissive_strength(1.55)
print("mesh", quads, f"{time.time()-t0:.0f}s", flush=True)
# (az, el, centre x, centre z (world), ortho scale, res)
VIEW = dict(front=(0, 0, 0, 0.85, 2.8, (700, 900)), side=(-90, 0, 0, 0.85, 2.8, (700, 900)), back=(180, 0, 0, 0.85, 2.8, (700, 900)),
            p34=(34, 14, 0, 0.88, 2.3, (900, 1100)),
            det_head=(0, 4, 0, 1.55, 0.55, (800, 800)), det_coat=(0, 4, 0, 1.15, 1.0, (800, 800)), det_low=(0, 4, 0, 0.35, 0.9, (800, 800)),
            det_anchor=(0, 4, -0.45, 0.5, 0.9, (800, 800)), det_lamp=(0, 4, 0.28, 0.72, 0.5, (800, 800)))
for v in views:
    az, el, tx, tz, ortho, res = VIEW[v]
    a, e = math.radians(az), math.radians(el); r = 6.5
    cam = (tx - r * math.cos(e) * math.sin(a), -r * math.cos(e) * math.cos(a), tz + r * math.sin(e))
    render_view(scene, os.path.join(OUT, f"r_{tag}_{v}.png"), cam, (tx, 0.0, tz), res=res, ortho_scale=ortho)
    print(v, f"{time.time()-t0:.0f}s", flush=True)
