"""Piece mock-ups, stacked as the game stacks them (one render per layer, held out like the real ones):
  KIT_ART_SCALE=1 blender -b --python piece_preview.py -- <outdir> [m|f|both] [rows=5,6] [anim=stance] [frame=0] [scale=3] [only=mage,noble]"""
import math
import os
import sys

D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [D, os.path.dirname(D)]
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import rig as HR  # noqa: E402

a = sys.argv[sys.argv.index("--") + 1:]
OUT = a[0]
opt = dict(x.split("=") for x in a[1:] if "=" in x)
SEX = {"m": "m", "f": "f"}.get(a[1] if len(a) > 1 else "", "mf")
ROWS = [int(v) for v in opt.get("rows", "5,6").split(",")]
ANIM, FR, K = opt.get("anim", "stance"), [int(v) for v in opt.get("frame", "0").split(",")], int(opt.get("scale", "3"))
os.makedirs(OUT, exist_ok=True)
TR = ["boots_traveller", "gloves_traveller", "legs_traveller", "shirt_traveller"]
COMBOS = [("underwear", []), ("shirt", ["shirt_traveller"]), ("shirt+boots", ["boots_traveller", "shirt_traveller"]),
          ("shirt+legs+boots", ["boots_traveller", "legs_traveller", "shirt_traveller"]), ("traveller", TR), ("traveller+hat", TR + ["hat_traveller"]),
          ("mageinner", ["boots_mage", "gloves_mage", "legs_mage", "shirt_mage"]), ("mage", ["boots_mage", "gloves_mage", "robe_mage"]),
          ("nobleinner", ["boots_noble", "gloves_noble", "legs_noble", "shirt_noble"]), ("noble", ["boots_noble", "gloves_noble", "robe_noble"]),
          ("mix1", ["boots_noble", "gloves_mage", "legs_mage", "shirt_traveller", "hat_traveller"]),
          ("mix2", ["boots_traveller", "gloves_noble", "legs_traveller", "shirt_mage"])]
for v in ("leather", "plate"):
    COMBOS.append((v, [f"{k}_{v}" for k in ("boots", "gloves", "legs", "armor")]))
COMBOS += [("mix3", ["boots_leather", "gloves_plate", "legs_traveller", "armor_leather"]),
           ("mix4", ["boots_plate", "gloves_leather", "legs_leather", "armor_plate"]),
           ("mix5", ["boots_traveller", "gloves_mage", "legs_plate", "shirt_traveller"]),
           ("mix6", ["boots_leather", "gloves_noble", "legs_noble", "armor_plate", "hat_traveller"])]
# only=plate@b87333 colours the ore / leather parts as the game does
if "only" in opt:
    COMBOS = [(w,) + tuple(c for c in COMBOS if c[0] == w.split("@")[0])[0][1:] for w in opt["only"].split(",")]


def tinted(q, mk, hexcol):
    """shaders/ore_tint.gdshader on one layer."""
    c = np.array([int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    k = np.clip(.35 + 1.6 * (q[..., :3] @ np.array((.3, .59, .11))), 0, 1.6)[..., None]
    o = q.copy()
    o[..., :3] = np.where(mk[..., None], q[..., :3] * .1 + np.minimum(1, c * k) * .9, q[..., :3])
    return o


def layer(sex, name):
    C.reset()
    s = bpy.context.scene
    s.cycles.samples = 16
    cam = C.camera(256, 256, base_from_bottom=60, ss=1)
    cam.data.ortho_scale /= 2
    C.lights()
    bpy.data.lights["Sun"].angle = math.radians(18)
    R._mats.clear()
    rig = HR.hero_rig(sex)
    HR.show(rig, sex, name)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.is_holdout = o.get("role") == "hold"
    bpy.context.view_layer.update()
    y = R.row_yaws(cam)
    out = {}
    for r in ROWS:
        for fr in FR:
            rig.pose(H.ANIMS[ANIM][1](rig.b, fr), y[r])
            bpy.context.view_layer.update()
            s.render.filepath = os.path.join(OUT, f"_t_{sex}.png")
            bpy.ops.render.render(write_still=True)
            out[(r, fr)] = C.load_rgba(s.render.filepath)[34:234, 64:192].copy()
            if name in HR.PA.TINTED and "@" in opt.get("only", ""):
                ho = {o: o.is_holdout for o in bpy.data.objects if o.type == "MESH"}
                for o in ho:
                    o.is_holdout = not any(k and k.name == "vox_plate" for k in o.data.materials)
                bpy.ops.render.render(write_still=True)
                out[(r, fr, "m")] = C.load_rgba(s.render.filepath)[34:234, 64:192, 3] > .5
                for o, v in ho.items():
                    o.is_holdout = v
    return out


for sex in SEX:
    style = "tousled" if sex == "m" else "ponytail"
    names = {"base", "hair_" + style, "hair_" + style + "_hat"} | {p for _, c in COMBOS for p in c}
    L = {n: layer(sex, n) for n in sorted(names)}
    cols = []
    for lab, c in COMBOS:
        hat = [p for p in c if p.startswith("hat")]
        st = ["base"] + [p for o in ("boots", "gloves", "legs", "shirt", "armor", "robe") for p in c if p.startswith(o)]
        st += ["hair_" + style + ("_hat" if hat else "")] + hat
        fr = []
        for k in [k for k in L["base"] if len(k) == 2]:
            px = np.zeros((200, 128, 3)) + np.array((.30, .38, .22))
            for n in st:
                q = L[n][k]
                if "@" in lab and k + ("m",) in L[n]:
                    q = tinted(q, L[n][k + ("m",)], lab.split("@")[1])
                px = px * (1 - q[..., 3:]) + q[..., :3] * q[..., 3:]
            fr.append(np.dstack([px, np.ones(px.shape[:2])]))
        cols.append(np.concatenate(fr, 0))
    per = (len(cols) + 1) // 2 if len(cols) > 6 else len(cols)
    while len(cols) % per:
        cols.append(np.ones_like(cols[0]))
    im = np.concatenate([np.concatenate(cols[i:i + per], 1) for i in range(0, len(cols), per)], 0)
    C.save_rgba(im, os.path.join(OUT, f"{ANIM}_{sex}_1x.png"))
    C.save_rgba(np.repeat(np.repeat(im, K, 0), K, 1), os.path.join(OUT, f"{ANIM}_{sex}_{K}x.png"))
    print("SAVED", sex)
