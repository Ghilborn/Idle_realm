"""Voxel hero, naked base (tier-1 pilot): chunky anime-style proportions (head about 1/4 of the
height), smallclothes, bare feet; head (face + hair) is its own layer. Parts are modelled as
smooth shapes on the existing rig and voxelized (voxelize.py) on a grid that is aligned per
part (every part's origin is snapped to the voxel grid, so neighbours line up).

    blender -b --python tools/blender/hero_voxel.py -- <out.png> <work_dir> [--tall=60] [--still]
        [--anims=stance,run] [--row=5] [--samples=16] [--layer=both|body|head]

--tall=N: voxels from sole to top of hair (45 / 60 / 80 are the pilot densities).
--still: one stance frame; else a strip of the named animations (hero_anims) in one row.
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import hero_model as M  # noqa: E402
import render_characters as R  # noqa: E402
import voxelize as V  # noqa: E402

F = 256
HEIGHT = 1.56  # world units, sole to top of hair
CHIBI = R.Build(head_r=0.17, shoulder_w=0.17, hip_w=0.085, thigh=0.34, shin=0.31, ankle=0.06, spine=0.09,
                chest_h=0.30, upper_arm=0.23, forearm=0.21)
VOX = 0.026
ZOOM = 1
COUNT = [0]
_orig_cells = V._cells


def _counting(tree, lo, hi, size):
    c = _orig_cells(tree, lo, hi, size)
    COUNT[0] += len(c)
    return c


V._cells = _counting

SKIN = ("#b98466", "#dba98a", "#efc4a6")
UNDER = ("#9c9484", "#b8b09e", "#cfc7b4")
HAIR = ("#4a2a16", "#6a4026", "#8a5a34")


def mat(name, cols, scale=30.0):
    return M.fabric(name, cols, scale)


def snap(o):
    v = VOX
    o.location = tuple(round(c / v) * v for c in o.location)


def blk(joint, size, m, loc, tag, n=None):
    """A box sized in whole voxels (n = counts per axis) at a voxel-snapped place."""
    s = tuple((k - 0.3) * VOX for k in n) if n else size
    return R.box(joint, s, m, loc=loc, tag=tag)


def body_base(rig, tag="body"):
    b = rig.b
    sk, under = mat("sk", SKIN), mat("under", UNDER)
    j = rig.j
    M.torso(rig, sk, top_r=0.155, waist_r=0.12, depth=0.7, tag=tag)
    M.deltoids(rig, sk, tag, r=0.052)
    # smallclothes: undershorts to mid thigh (no detail beyond a waistband)
    R.ball(j["pelvis"], 0.14, under, loc=(0, 0, -0.02), scale=(1.0, 0.75, 0.85), tag=tag)
    R.cyl(j["pelvis"], 0.128, 0.05, mat("band", ("#7c7466", "#948c7c", "#aaa290")), loc=(0, 0, 0.1), tag=tag).scale = (1.0, 0.78, 1.0)
    for s in ("l", "r"):
        R.seg(j[f"hip_{s}"], 0.2, 0.082, 0.07, under, tag)
        R.seg(j[f"hip_{s}"], b.thigh, 0.072, 0.056, sk, tag)
        R.ball(j[f"knee_{s}"], 0.056, sk, tag=tag)
        R.seg(j[f"knee_{s}"], b.shin, 0.056, 0.042, sk, tag)
        a = j[f"ankle_{s}"]
        R.box(a, (0.075, 0.17, 0.07), sk, loc=(0, 0.04, -0.015), tag=tag)  # bare foot
        R.box(a, (0.07, 0.06, 0.04), sk, loc=(0, 0.13, -0.035), tag=tag)  # toes
        R.seg(j[f"shoulder_{s}"], b.upper_arm, 0.05, 0.043, sk, tag)
        R.ball(j[f"elbow_{s}"], 0.044, sk, tag=tag)
        R.seg(j[f"elbow_{s}"], b.forearm, 0.043, 0.034, sk, tag)
        h = j[f"hand_{s}"]
        R.box(h, (0.06, 0.05, 0.07), sk, loc=(0, 0.005, -0.04), tag=tag)  # fist-sized hand
        R.box(h, (0.026, 0.03, 0.045), sk, loc=((0.034 if s == "r" else -0.034), 0.03, -0.03), tag=tag)  # thumb
    R.cyl(j["neck"], 0.05, 0.12, sk, loc=(0, 0, 0.0), tag=tag)


def head_base(rig, tag="head"):
    n = rig.j["neck"]
    r = rig.b.head_r
    v = VOX
    sk = mat("sk", SKIN)
    hair = mat("hair", HAIR, 14.0)
    hair_d = mat("hair_d", ("#33200f", "#4a2c18", "#603a20"), 14.0)
    cz = 0.2  # head centre above the neck joint
    R.ball(n, r, sk, loc=(0, 0.01, cz), scale=(0.92, 0.98, 1.0), tag=tag, subdiv=3)
    R.box(n, (0.17, 0.12, 0.07), sk, loc=(0, 0.03, cz - 0.11), tag=tag)  # jaw (soft chin)
    for s in (-1, 1):
        R.ball(n, 0.035, sk, loc=(s * r * 0.9, 0.0, cz - 0.01), scale=(0.5, 1.0, 1.2), tag=tag, subdiv=1)  # ears
    fy = r * 0.97  # face plane
    white = R.flat("sclera", "#f2eee6", 0.4)
    iris = R.flat("iris", "#2a6ae0", 0.25)
    iris_d = R.flat("iris_d", "#1a3c9c", 0.25)
    pupil = R.flat("pupil", "#0a0c24", 0.3)
    shine = R.flat("shine", "#ffffff", 0.2)
    brow = R.flat("brow", "#3a2210", 0.7)
    for s in (-1, 1):
        ex = s * 3.0 * v  # eyes 6 voxels apart, big and tall
        blk(n, None, white, (ex, fy, cz - 0.01), tag, (3, 1, 4))
        blk(n, None, iris, (ex, fy + 0.7 * v, cz - 0.01 - 0.3 * v), tag, (2, 1, 3))
        blk(n, None, iris_d, (ex, fy + 0.75 * v, cz - 0.01 - 1.1 * v), tag, (2, 1, 1))
        blk(n, None, pupil, (ex + s * -0.1 * v, fy + 1.3 * v, cz - 0.01 - 0.2 * v), tag, (1, 1, 2))
        blk(n, None, shine, (ex - 0.45 * v, fy + 1.4 * v, cz + 0.9 * v), tag, (1, 1, 1))
        blk(n, None, brow, (s * 3.2 * v, fy + 0.4 * v, cz + 2.4 * v), tag, (3, 1, 1))  # brow
    blk(n, None, sk, (0, fy + 1.4 * v, cz - 0.07), tag, (1, 1, 2))  # nose
    blk(n, None, R.flat("mouth", "#9a5448", 0.5), (0, fy + 0.5 * v, cz - 0.12), tag, (2, 1, 1))
    # --- hair: a cap, a fringe, side locks and a ruffle of loose clumps
    R.ball(n, r * 1.06, hair, loc=(0, -0.03, cz + 0.02), scale=(0.97, 1.0, 0.88), tag=tag, subdiv=3)
    R.ball(n, r * 0.9, hair_d, loc=(0, -0.1, cz - 0.04), scale=(1.0, 0.8, 1.0), tag=tag, subdiv=2)  # back
    rnd = random.Random(11)
    for k in range(16):  # fringe over the brow, uneven lengths
        x = (k - 7.5) * 1.4 * v * 0.8
        drop = rnd.choice((1, 1, 2, 2))
        z = cz + r * 0.7 - drop * 0.5 * v
        if abs(x) < 4.0 * v:
            drop = 1
        blk(n, None, hair if k % 3 else hair_d, (x, fy * 0.93 + rnd.random() * 0.5 * v, z), tag, (2, 2, 1 + drop))
    for s in (-1, 1):  # side locks, past the ears
        blk(n, None, hair_d, (s * (r * 0.9), 0.02, cz - 0.01), tag, (2, 4, 6))
        blk(n, None, hair, (s * (r * 0.9 + 0.5 * v), 0.1, cz + 0.05), tag, (2, 3, 4))
    for k in range(34):  # loose clumps sticking out over the crown
        a = rnd.uniform(0, 2 * math.pi)
        e = rnd.uniform(0.25, 1.2)
        rr = r * 1.12
        x, y, z = rr * math.cos(a) * math.sin(e), rr * math.sin(a) * math.sin(e) - 0.03, cz + 0.035 + rr * math.cos(e)
        if y > 0.07 and z < cz + 0.13:
            continue
        w = rnd.choice((2, 2, 3))
        blk(n, None, hair if k % 2 else hair_d, (x, y, z), tag, (w, w, rnd.choice((2, 3))))
    for k in range(5):  # top tufts
        blk(n, None, hair, (rnd.uniform(-0.07, 0.07), rnd.uniform(-0.06, 0.05), cz + r * 1.18 + 0.01), tag, (2, 3, 3))


def build(parts):
    R._mats.clear()
    M._mats.clear()
    C.reset()
    scene = bpy.context.scene
    cam = C.camera(F * ZOOM, F * ZOOM, base_from_bottom=60 * ZOOM, ss=1)
    cam.data.ortho_scale /= ZOOM
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18.0)
    rig = R.Rig(CHIBI)
    for fn in parts:
        fn(rig)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes:
        snap(o)
    COUNT[0] = 0
    V.SHADE = 0.12
    V.voxelize(meshes, VOX, group=True)
    COUNT[0] = V.LAST_COUNT
    return rig, cam, scene


def main():
    global VOX, ZOOM
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, work = [a for a in argv if not a.startswith("--")][:2]
    opt = {a[2:].split("=")[0]: (a.split("=")[1] if "=" in a else "1") for a in argv if a.startswith("--")}
    ZOOM = int(opt.get('zoom', 1))
    VOX = HEIGHT / float(opt.get("tall", 60))
    parts = {"both": [body_base, head_base], "body": [body_base], "head": [body_base, head_base]}[opt.get("layer", "both")]
    rig, cam, scene = build(parts)
    scene.cycles.samples = int(opt.get("samples", 16))
    row = int(opt.get("row", 5))
    yaw = R.row_yaws(cam)[row]
    os.makedirs(work, exist_ok=True)
    if "still" in opt:
        rig.pose(H.ANIMS["stance"][1](CHIBI, 0), yaw)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"still tall={opt.get('tall')} vox={VOX:.4f} voxels={COUNT[0]} -> {out}", flush=True)
        return
    scene.render.use_persistent_data = True
    frame, order = 1, []
    for name in opt.get("anims", "stance,run").split(","):
        n, fn = H.ANIMS[name]
        for i in range(n):
            rig.pose(fn(CHIBI, i), yaw)
            rig.key(frame)
            order.append(frame)
            frame += 1
    scene.frame_start, scene.frame_end = 1, frame - 1
    scene.render.filepath = os.path.join(work, "f_")
    bpy.ops.render.render(animation=True)
    assert ZOOM == 1
    strip = np.zeros((F, F * len(order), 4), dtype=np.float32)
    for k, fr in enumerate(order):
        strip[:, k * F:(k + 1) * F] = C.load_rgba(os.path.join(work, f"f_{fr:04d}.png"))
    C.save_rgba(strip, out)
    print(f"strip frames={len(order)} voxels={COUNT[0]} -> {out}", flush=True)


main()
