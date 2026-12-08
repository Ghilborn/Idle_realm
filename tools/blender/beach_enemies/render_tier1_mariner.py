"""Tier 1 mock-up of the Drowned Mariner (600 voxels high): in-game SE still plus studio views and detail close-ups.

Run:  A:/Tools/blender/blender.exe -b --python tools/blender/beach_enemies/render_tier1_mariner.py
Outputs: build/mockups/drowned_mariner/{se_game,front34,back34,head,coat,anchor,lantern}.png and report.json
"""
import json
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.dirname(_HERE)
REPO = os.path.dirname(os.path.dirname(BL))
if BL not in sys.path:
    sys.path.insert(0, BL)
os.environ.setdefault("KIT_ART_SCALE", "2")

import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402
import beach_enemies.build_drowned_mariner as M  # noqa: E402
import swamp_enemies.render_tier1 as R  # noqa: E402
from hero_v6.render_engine import build_blender_mesh, setup_dark_studio_scene, render_view  # noqa: E402

OUT = os.path.join(REPO, "build", "mockups", "drowned_mariner_%dv" % round(M.HEIGHT_VOX))
os.makedirs(OUT, exist_ok=True)
ONLY = [n for a in sys.argv if a.startswith("--only=") for n in a.split("=", 1)[1].split(",")]
SAMPLES = 12

t0 = time.time()
cv = M.build_canvas()
hv, kmin, _ = cv.height_voxels()
st = cv.stats()
print(f"BUILD {time.time() - t0:.1f}s height_v={hv} solid={st['solid_voxels']} exposed={st['exposed_voxels']}", flush=True)
report = dict(build_s=round(time.time() - t0, 1), height_v=hv, solid=int(st["solid_voxels"]), exposed=int(st["exposed_voxels"]), world_height=round(hv * M.VOX, 3))


def w(xpx, zpx):
    """reference-pixel (x, z) -> world metres of the mesh"""
    return xpx * M.K * M.VOX, (zpx * M.K - kmin) * M.VOX


if not ONLY or "se" in ONLY:
    R.VOX_SIZE = M.VOX
    R.render_swamp_se_sprite("drowned_mariner", cv, os.path.join(OUT, "se_game.png"))
    print(f"SE done {time.time() - t0:.0f}s", flush=True)

scene = setup_dark_studio_scene(samples=SAMPLES)
R._configure_threads(scene)
R._tune_swamp_studio_lights()
root, objs, vox_size, quads = build_blender_mesh(cv, target_world_height=hv * M.VOX, canonical_height=hv)
R._tune_emissive_strength(1.55)
report["quads"] = int(quads)
print(f"MESH quads={quads} {time.time() - t0:.0f}s", flush=True)


def view(name, az, el, tx, tz, ortho, res, rot=0.0, ty=0.0):
    if ONLY and name not in ONLY:
        return
    r = 6.5
    a, e = math.radians(az), math.radians(el)
    cam = (tx - r * math.cos(e) * math.sin(a), ty - r * math.cos(e) * math.cos(a), tz + r * math.sin(e))
    root.rotation_euler = (0.0, 0.0, math.radians(rot))
    render_view(scene, os.path.join(OUT, name + ".png"), cam, (tx, ty, tz), res=res, ortho_scale=ortho)
    print(f"{name} done {time.time() - t0:.0f}s", flush=True)


fx, fz = w(-39, 238)
view("ref0", 0, 0, fx, fz, 534 * M.K * M.VOX, (664, 1068))
view("front34", 34, 16, 0.0, 0.88, 2.35, (900, 1100))
view("back34", 34, 16, 0.0, 0.88, 2.35, (900, 1100), rot=175.0)
hx, hz = w(0, 395)
view("head", 22, 8, hx, hz, 0.62, (800, 800))
cx_, cz_ = w(0, 280)
view("coat", 28, 10, cx_, cz_, 1.0, (800, 800))
ax, az_ = w(-105, 110)
view("anchor", 30, 12, ax, az_, 1.0, (800, 800))
lx, lz = w(60, 175)
view("lantern", 28, 10, lx, lz, 0.75, (800, 800))
json.dump(report, open(os.path.join(OUT, "report.json"), "w"))
print("REPORT", json.dumps(report), flush=True)
