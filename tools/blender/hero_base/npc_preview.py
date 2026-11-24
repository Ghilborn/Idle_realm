"""Townsfolk mock-ups with colours put on by zone as the game does:
  KIT_ART_SCALE=1 blender -b --python npc_preview.py -- <outdir> <tag> [rows=5,1] [anim=stance] [frame=0] [scale=3] [seed=1] only=general_m,king_m"""
import math
import os
import random
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [D, os.path.dirname(D)]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import rig as HR  # noqa: E402
import npc as N  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
OUT, TAG = a[0], a[1]
opt = dict(x.split("=") for x in a[2:] if "=" in x)
ROWS = [int(v) for v in opt.get("rows", "5,1").split(",")]
ANIM, FR, K = opt.get("anim", "stance"), [int(v) for v in opt.get("frame", "0").split(",")], int(opt.get("scale", "3"))
rnd = random.Random(int(opt.get("seed", "1")))
os.makedirs(OUT, exist_ok=True)
DYES = ["5c6b3c", "7a4a2c", "8f3f2a", "b0893f", "3f5878", "6b2b3a", "777066", "4c5a52", "86694a", "4b3f58", "a36a3a", "39424f"]
RICH = ["2f4fa0", "5a2f86", "8a1f33", "1f6a5a", "2f3f78", "7a2a5a"]
LEATHER = ["6b4327", "4b2f1d", "7d5430", "3a2a20", "8a633c"]
HAIRC = ["6b412a", "2b211c", "a8743c", "c9a35c", "8a3d22", "8f8a84", "4a3326"]
SKINC = ["da9668", "e8b48c", "c07a4e", "9a5c38", "6f4128"]


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def tint(q, mk, h, dark=.35, k=1.6):
    lum = q[..., :3] @ np.array((.3, .59, .11))
    s = np.clip(dark + k * lum, 0, 1.6)[..., None]
    return np.where(mk[..., None], q[..., :3] * .1 + np.minimum(1, rgb(h) * s) * .9, q[..., :3])


def render(name, hairdo=None):
    sex = N.OUTFITS[name][0]
    C.reset()
    s = bpy.context.scene
    s.cycles.samples = 16
    s.cycles.device = "CPU"
    cam = C.camera(256, 256, base_from_bottom=60, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18)
    R._mats.clear()
    rig = HR.hero_rig(sex)
    HR.show(rig, sex, "npc_" + name, hairdo)
    bpy.context.view_layer.update()
    y = R.row_yaws(cam)
    out = []
    for r in ROWS:
        for fr in FR:
            rig.pose(H.ANIMS[ANIM][1](rig.b, fr), y[r])
            bpy.context.view_layer.update()
            s.render.filepath = os.path.join(OUT, f"_t_{TAG}.png")
            bpy.ops.render.render(write_still=True)
            px = C.load_rgba(s.render.filepath)[34:234, 54:202].copy()
            mk = []
            obs = [o for o in bpy.data.objects if o.type == "MESH"]
            for z in range(5):
                for o in obs:
                    o.is_holdout = o.data.materials[0].name != f"vox_z{z}"
                bpy.ops.render.render(write_still=True)
                mk.append(C.load_rgba(s.render.filepath)[34:234, 54:202, 3] > .5)
            for o in obs:
                o.is_holdout = False
            out.append((px, mk))
    return out


cols = []
for n in opt["only"].split(","):              # outfit or outfit@hairstyle
    n, _, hd = n.partition("@")
    rich = n.startswith(("noble", "gown"))
    c = [rnd.choice(RICH if rich else DYES), rnd.choice(DYES), rnd.choice(LEATHER), rnd.choice(HAIRC), rnd.choice(SKINC)]
    hd = hd or rnd.choice(HR.M.HS.OF_SEX[N.OUTFITS[n][0]])
    if n.startswith("priest"):
        c[0] = "cfc2a4"
    if n.startswith("king"):
        c[0], c[1] = "8e1f2a", "3a302c"
    fr = []
    for px, mk in render(n, hd or None):
        q = px.copy()
        for z in range(5):
            q[..., :3] = tint(q, mk[z], c[z], *((.35, 1.6) if z < 3 else (.45, 2.1) if z == 3 else (.30, 1.05)))
        bg = np.zeros((200, 148, 3)) + np.array((.30, .38, .22))
        fr.append(np.dstack([bg * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:], np.ones(bg.shape[:2])]))
    cols.append(np.concatenate(fr, 0))
    print("DONE", n, flush=True)
im = np.concatenate(cols, 1)
C.save_rgba(np.repeat(np.repeat(im, K, 0), K, 1), os.path.join(OUT, f"{TAG}_{ANIM}.png"))
C.save_rgba(im, os.path.join(OUT, f"{TAG}_{ANIM}_1x.png"))
print("SAVED")
