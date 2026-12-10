"""Exports the male hero's default look as compact 3D data for on-device sprite baking (prototype).

    KIT_ART_SCALE=1 A:\\Tools\\blender\\blender.exe -b --python A:/IdleRealm/.../tools/blender/bake_export.py -- <out.json>

Look = base body + shirt_traveller + legs_traveller + tousled hair, merged on the model grid (a garment's
voxels replace the skin under it; hair adds its own), then cut into rigid parts per rig joint by the SAME
code the sheet renderer uses (hero_base/rig.py body()). Per part: joint, colour zone (-1 none, 0..4 =
the marker alphas 254/253/252/247/248), greedy-meshed quads (int16 positions in joint space, uint16 quad
indices, uint8 sRGB colour per quad). Per animation frame: the world matrix (3x4) of every joint at yaw 0;
the game turns the whole figure about Z for the 8 facings (yaws are stored). Nothing in hero_base/ changes.
"""
import base64
import json
import math
import os
import sys

os.environ.setdefault("KIT_ART_SCALE", "1")
os.environ["RL_NO_MAIN"] = "1"
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import render_layers as RL  # noqa: E402,F401  (sets the import paths of hero_base)
import common as C  # noqa: E402
import hero_anims as H  # noqa: E402
import render_characters as R  # noqa: E402
import rig as HR  # noqa: E402
import build as B  # noqa: E402
import models as M  # noqa: E402
import npc as N  # noqa: E402
import bpy  # noqa: E402

POS_SCALE = 16384.0                                   # int16 steps per world unit (range +-2 units)
ANIMS = {"stance": "stance", "fish_wait": "fish_wait"}


class Combo:
    npc = True
    piece = None
    only = None


def combo_model():
    base = HR._model("m", "base")
    c = Combo()
    c.mat, c.rgb, c.part = base.mat.copy(), base.rgb.copy(), base.part.copy()
    c.zn = N.zones(base).copy()
    for name in ("shirt_traveller", "legs_traveller"):
        m = HR._model("m", name)
        sel = m.piece
        c.mat[sel], c.rgb[sel], c.part[sel] = m.mat[sel], m.rgb[sel], m.part[sel]
        c.zn[sel] = -1
    h = M.worn(base, M.hair("tousled"))
    k = h.mat > 0
    c.mat[k], c.rgb[k], c.part[k] = h.mat[k], h.rgb[k], h.part[k]
    c.zn[k] = N.zones(h)[k]
    return c


def enc(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055)


def main():
    out = sys.argv[sys.argv.index("--") + 1]
    C.reset()
    cam = C.camera(256, 256, base_from_bottom=60)
    yaws = HR.R.row_yaws(cam)
    rig = HR.hero_rig("m")
    HR._cache[("m", "bakecombo")] = combo_model()
    zones = {"vox": -1, "vox_z0": 0, "vox_z1": 1, "vox_z2": 2, "vox_z3": 3, "vox_z4": 4}
    N_zones = N.zones
    N.zones = lambda m: m.zn                          # the merged look's own zones (garments are not dyed)
    HR.body(rig, "m", "bakecombo", "show")
    N.zones = N_zones
    names = list(rig.j)
    idx = {n: i for i, n in enumerate(names)}
    parts, nq, skins = [], 0, []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.get("role") != "show":
            continue
        me = o.data
        z = zones[me.materials[0].name]
        co = np.array([v.co[:] for v in me.vertices], np.float64)
        faces = np.array([p.vertices[:] for p in me.polygons], np.int64)
        col = np.zeros(len(me.loops) * 4, np.float32)
        me.color_attributes["Col"].data.foreach_get("color", col)
        col = col.reshape(-1, 4)[:, :3].reshape(-1, 4, 3)[:, 0]          # one colour per quad
        qi = np.round(co * POS_SCALE).astype(np.int32)
        uniq, inv = np.unique(qi, axis=0, return_inverse=True)
        assert np.abs(uniq).max() < 32767
        part = {"j": -1 if o.parent is None else idx[o.parent.name], "z": z, "n": len(faces), "v": enc(uniq.astype(np.int16)),
                "q": enc(inv.ravel()[faces].astype(np.uint16)), "c": enc(np.round(srgb(col) * 255).astype(np.uint8))}
        if o.parent is None:                              # skinned cloth (the tunic skirt): linear blend of 5 bones
            ao = o.modifiers["arm"].object
            bones = [b.name for b in ao.pose.bones]
            w = np.zeros((len(uniq), len(bones)), np.float32)
            first = np.zeros(len(uniq), np.int64)
            first[inv.ravel()] = np.arange(len(inv))      # a vertex of the unmerged mesh for each merged one
            vw = np.zeros((len(me.vertices), len(bones)), np.float32)
            for v in me.vertices:
                for g in v.groups:
                    vw[v.index, bones.index(o.vertex_groups[g.group].name)] = g.weight
            w = vw[first]
            w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
            part["bones"], part["w"] = bones, enc(np.round(w * 255).astype(np.uint8))
            part["ao"] = ao.name
            skins.append((len(parts), ao, bones))
        parts.append(part)
        nq += len(faces)
    anims = {}
    for name, src in ANIMS.items():
        n, fn = H.ANIMS[src]
        frames = []
        for i in range(n):
            rig.pose(fn(rig.b, i), 0.0)
            bpy.context.view_layer.update()
            row = []
            for jn in names:
                row += [round(x, 5) for r in rig.j[jn].matrix_world.to_3x3() for x in r] + [round(x, 5) for x in rig.j[jn].matrix_world.translation]
            frames.append(row)
        anims[name] = {"n": n, "m": frames}
        if skins:                                          # per skinned part: its bones' skin matrices (posed @ rest^-1)
            sk = anims[name].setdefault("s", [])
            for i in range(n):
                rig.pose(fn(rig.b, i), 0.0)
                bpy.context.view_layer.update()
                per = []
                for _, ao, bones in skins:
                    row = []
                    for bn in bones:
                        m = ao.matrix_world @ ao.pose.bones[bn].matrix @ (ao.matrix_world @ ao.data.bones[bn].matrix_local).inverted()
                        row += [round(x, 5) for r in m.to_3x3() for x in r] + [round(x, 5) for x in m.translation]
                    per.append(row)
                sk.append(per)
    data = {"version": 1, "pos_scale": POS_SCALE, "yaws": [round(y, 6) for y in yaws],
            "joints": [{"n": n, "p": idx[rig.j[n].parent.name] if rig.j[n].parent else -1} for n in names],
            "anims": anims, "parts": parts}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print(f"BAKE_EXPORT {len(parts)} parts, {nq} quads, {os.path.getsize(out) / 1024:.1f} KB -> {out}", flush=True)


main()
