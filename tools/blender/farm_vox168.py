"""The approved farm plants and fields (farm_plants.py) voxelised on the kit's 1/168 lattice and rendered through the kit
path (kit4_voxel -> kit3_render: same camera, sun, art scale), owner 2026-12-20 ("same 1/168 voxel standard").

    K4_VOXEL=1 python tools/blender/farm_vox168.py -- <out_dir> [--only=wheat,apple] [--group=wild] [--samples=48]

Writes <out_dir>/<name>_<stage>[_f<facing>].png + .json per view, the same names and fields as farm_plants_render.py
(so farm_plants_board.py makes the boards), at zoom 1 (art scale, as the game draws it). Split plants (farm_plants.SPLIT)
write the plant (as maturing), the fruit sprite (the plant held out: only the fruit it leaves in view) and both.
    K4_VOXEL=1 python tools/blender/farm_vox168.py -- <out_dir> --sheet=crops|trees|wild|fields   (the game sheets)

--sheet writes <out_dir>/<sheet>.png (+ _2 ...) and .json like a kit sheet (kit3_render.pack), with the ground shadow
sprites in <sheet>_shadow: crops = young, the grasses and crops (<name>_maturing / _mature; split plants <name>_plant
and <name>_fruit, the fruit drawn over the plant on its own anchor); trees = sapling, banana pup, apple, peach, banana
(<id>_f0 / _f1: two facings; <name>_plant_fN and <name>_fruit_fN); wild = the 11 wild plants; fields = the tilled and
the desert field as ONE-cell ground tiles that repeat (no grass ring, no edge easing, nothing past the cell).
A plant's mesh is sampled into surface points every GV / 2.5 with its vertex colours (as kit4_walls.sign_part), set as
voxels; the fields keep their preview ground (they are the ground), every other plant is drawn alone.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
os.environ.setdefault("KIT3_GV_DIV", str(168.0 / 22.0))     # the kit's 1/168 lattice (kit4_walls / kit4_roofset)
import bpy  # noqa: E402

import kit3_pieces as P  # noqa: E402
import kit3_render as KR  # noqa: E402
import kit4_voxel as KV  # noqa: E402
import farm_plants as FP  # noqa: E402
import farm_plants_render as FPR  # noqa: E402

STEP = P.GV / 2.5


class _Pts:
    def __init__(self, points):
        self.points, self.solids, self.sheets, self.glow, self.clip_z = points, [], [], [], None


def batch_points(B):
    """farm_geo.Batches -> [(pts, linear rgb)]: every triangle sampled on a barycentric grid every STEP."""
    out = []
    for lst in B.parts.values():
        for (V, Q, T, C, _U) in lst:
            tris = [T] if len(T) else []
            if len(Q):
                tris += [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
            if not tris:
                continue
            T3 = np.concatenate(tris)
            a, b, c = V[T3[:, 0]].astype(np.float64), V[T3[:, 1]].astype(np.float64), V[T3[:, 2]].astype(np.float64)
            ca, cb, cc = C[T3[:, 0]], C[T3[:, 1]], C[T3[:, 2]]
            L = np.max(np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1),
                                 np.linalg.norm(c - b, axis=1)], 1), 1)
            n = np.maximum(1, np.ceil(L / STEP)).astype(int)
            for nv in np.unique(n):
                k = n == nv
                i, j = np.meshgrid(np.arange(nv + 1), np.arange(nv + 1), indexing="ij")
                m = (i + j) <= nv
                u, v = (i[m] / nv)[None, :, None], (j[m] / nv)[None, :, None]
                pa, pb, pc = a[k][:, None], b[k][:, None], c[k][:, None]
                pts = pa + (pb - pa) * u + (pc - pa) * v
                col = ca[k][:, None] * (1 - u - v) + cb[k][:, None] * u + cc[k][:, None] * v
                out.append((pts.reshape(-1, 3), col.reshape(-1, 3)))
    return out


def bounds_of(pts_list):
    P_ = np.concatenate([p for p, _ in pts_list])
    return P_.min(0), P_.max(0)


def holdout_mat():
    m = bpy.data.materials.get("k4_holdout")
    if m is None:
        m = bpy.data.materials.new("k4_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        h = nt.nodes.new("ShaderNodeHoldout")
        nt.links.new(h.outputs["Holdout"], o.inputs["Surface"])
    return m


def render_view(scene, tag, own_pts, ctx_pts, win, samples, tmp, hold_ctx=False, fx=False, bounds=None):
    """The own points as the piece (label 1) and ctx as context (label 2: unseen, casting shadows; with hold_ctx
    drawn as a holdout, hiding what is behind it) over the window win; returns the full RGBA image."""
    big = [(-4.0, 6.0, -4.0, 6.0)]
    F = KV.to_field([_Pts(own_pts)], [_Pts(ctx_pts)] if ctx_pts else [], big, seed=abs(hash(tag)) % 97)
    if F is None:
        return None
    objs, _nf = KR.make_objects(F)
    for ob in objs:
        if ob.pass_index != 1:
            if hold_ctx:
                ob.data.materials.clear()
                ob.data.materials.append(holdout_mat())
            else:
                ob.visible_camera = False
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.window(scene, win)
    scene.cycles.samples = samples
    img, dt = KR.rnd(scene, tmp, seed=abs(hash(tag)) % 1000, tag=tag)
    out_fx = {}
    if fx:          # the ground shadow sprite, as the kit's pieces have (kit3_roofset._fx)
        import kit3_roofset as RS
        out_fx = RS._fx(scene, objs, bounds, 0.0, win, tmp, tag, glow=False)
    KR.clear(objs, [])
    return (img, out_fx) if fx else img


def save(out, tag, img, anc, meta):
    import common as C          # (Blender's own image writer: no PIL in the bpy venv)
    C.save_rgba(np.clip(img, 0, 1).astype(np.float32), os.path.join(out, f"{tag}.png"))
    json.dump(dict(meta, anchor=[float(anc[0]), float(anc[1])]), open(os.path.join(out, f"{tag}.json"), "w"))
    print(f"saved {tag} {img.shape[1]}x{img.shape[0]}", flush=True)


SHEETS = {"crops": lambda g, n: g in ("grass", "crop") or n == "young",
          "trees": lambda g, n: g == "fruit" or n == "sapling",
          "wild": lambda g, n: g == "wild", "fields": lambda g, n: g == "field"}


def field_tile(name):
    """A one-cell field ground tile that repeats: the soil's own pattern repeats per whole cell, so the edge easing
    is skipped (evaluated far from any edge, a whole number of cells away) and every point kept inside the cell."""
    Pl = FP.Plant(name, "mature", 0)
    Pl.cu = Pl.cv = 1
    far = 1.0e6
    base = FP.Plant.soil_h

    def soil_h(X, Y):
        cu, cv = Pl.cu, Pl.cv
        Pl.cu = Pl.cv = 2 * far
        try:
            return base(Pl, np.asarray(X, np.float64) + far, np.asarray(Y, np.float64) + far)
        finally:
            Pl.cu, Pl.cv = cu, cv
    Pl.soil_h = soil_h
    Pl.ground(0.0)
    pts = []
    for (p, c) in batch_points(Pl.B):
        k = (p[:, 0] >= 0) & (p[:, 0] < 1) & (p[:, 1] >= 0) & (p[:, 1] < 1)
        if k.any():
            pts.append((p[k], c[k]))
    return pts


def sheet_main(out, sheet, samples, only):
    scene = KR.setup(samples)
    tmp = os.path.join(out, f"_tmp_{os.getpid()}.png")
    crops, shadows = [], []
    for (name, st, facing) in FPR.jobs():
        group, label, cells, ground = FP.PLANTS[name]
        if not SHEETS[sheet](group, name) or (only and name not in only):
            continue
        fsuf = f"_f{facing}" if sheet == "trees" else ""
        t0 = time.time()
        if group == "field":
            pts, fr, cells = field_tile(name), [], 1
        else:
            Pl = FP.Plant(name, st, facing)
            pts = batch_points(Pl.build(context=False))
            fr = batch_points(Pl.FR) if (Pl.split and Pl.FR.parts) else []
        lo, hi = bounds_of(pts + fr)
        KR.RIG["bounce"].location.z = lo[2] - 0.02
        KR.RIG["ground"].location.z = lo[2] - 0.02
        win = KR.win_of(KR.corners(lo, hi))
        if group == "field":
            pid = name
        elif name == "young":
            pid = "young"
        elif name == "sapling":
            pid = "sapling" + fsuf
        elif name == "banana" and st == "young":
            pid = "banana_pup" + fsuf
        elif fr:
            pid = f"{name}_plant{fsuf}"
        elif group == "wild":
            pid = name
        else:
            pid = f"{name}_{st}{fsuf}"
        meta = {"kind": "field" if group == "field" else "plant", "name": name, "cells": [cells, cells],
                "stage": st, "facing": facing, "voxel": "1/168"}
        res = render_view(scene, pid, pts, [], win, samples, tmp, fx=group != "field", bounds=(lo, hi))
        img, fx = res if isinstance(res, tuple) else (res, {})
        r = KR.trim(img, win)
        if r is None:
            print(f"EMPTY {pid}", flush=True)
            continue
        if fx.get("shadow"):
            shadows.append((pid + "_ground", fx["shadow"][0], fx["shadow"][1],
                            {"kind": meta["kind"], "of": pid, "blend": "multiply", "ground": True, "ground_z": fx["ground_z"]}))
            meta["shadow"] = True
        if fr:
            meta["fruit"] = pid.replace("_plant", "_fruit")
        crops.append((pid, r[0], r[1], meta))
        print(f"piece {pid} {r[0].shape[1]}x{r[0].shape[0]} {time.time() - t0:.1f}s", flush=True)
        if fr:      # the fruit sprite: the plant held out (only the fruit it leaves in view), drawn over the plant
            fid = pid.replace("_plant", "_fruit")
            fimg = render_view(scene, fid, fr, pts, win, samples, tmp, hold_ctx=True)
            rf = KR.trim(fimg, win)
            if rf is not None:
                crops.append((fid, rf[0], rf[1], dict(meta, kind="fruit", of=pid, stage="fruit", fruit=None, shadow=False)))
                print(f"piece {fid} {rf[0].shape[1]}x{rf[0].shape[0]}", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    for c in crops:
        c[3].pop("fruit", None) if c[3].get("fruit") is None else None
    note = ("owner 2026-12-20: the approved farm plants voxelised at 1/168 (farm_vox168.py); a split plant's fruit "
            "sprite (meta 'fruit' on the plant, kind 'fruit') is drawn over the plant on its own anchor")
    index, total = KR.pack(crops, sheet, out, [], extra={"note": note})
    msg = f"saved {sheet}: {len(crops)} pieces, pages {index['pages']}, {total} sheet px"
    if shadows:
        _s, st_ = KR.pack(shadows, sheet + "_shadow", out, extra={"of_sheet": sheet, "blend": "multiply"})
        msg += f"; shadow {len(shadows)}, {st_} px"
    print(msg, flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(o.get("samples", 48))
    only = set(o["only"].split(",")) if "only" in o else None
    grp = o.get("group")
    os.makedirs(out, exist_ok=True)
    if "sheet" in o:
        return sheet_main(out, o["sheet"], samples, only)
    scene = KR.setup(samples)
    tmp = os.path.join(out, f"_tmp_{os.getpid()}.png")
    for (name, st, facing) in FPR.jobs():
        group, label, cells, ground = FP.PLANTS[name]
        if (only and name not in only) or (grp and group != grp):
            continue
        fsuf = f"_f{facing}" if group in ("fruit",) or name == "sapling" else ""
        tag = f"{name}_{st}" + fsuf
        t0 = time.time()
        try:
            Pl = FP.Plant(name, st, facing)
            B = Pl.build(context=(group == "field"))
            pts = batch_points(B)
            fr = batch_points(Pl.FR) if (Pl.split and Pl.FR.parts) else []
            lo, hi = bounds_of(pts + fr)
            KR.RIG["bounce"].location.z = lo[2] - 0.02
            KR.RIG["ground"].location.z = lo[2] - 0.02
            win = KR.win_of(KR.corners(lo, hi))
            meta = {"cells": [cells, cells], "scale": 2.0, "zoom": 1, "name": name, "facing": facing, "voxel": "1/168"}
            plant = render_view(scene, tag, pts, [], win, samples, tmp)
            if not fr:
                r = KR.trim(plant, win)
                if r is None:
                    print(f"EMPTY {tag}", flush=True)
                    continue
                save(out, tag, r[0], r[1], dict(meta, stage=st))
            else:
                fruit = render_view(scene, tag + "_fruit", fr, pts, win, samples, tmp, hold_ctx=True)
                both = fruit.copy()
                a = fruit[..., 3:4]
                both[..., :3] = fruit[..., :3] * a + plant[..., :3] * plant[..., 3:4] * (1 - a)
                both[..., 3:4] = a + plant[..., 3:4] * (1 - a)
                both[..., :3] = np.where(both[..., 3:4] > 1e-6, both[..., :3] / np.maximum(both[..., 3:4], 1e-6), 0)
                r = KR.trim(both, win)
                _, anc = r
                x0, y0 = -win[0] - anc[0], -win[1] - anc[1]
                h, w = r[0].shape[:2]
                for k, st2, im in (("plant", "maturing", plant), ("fruit", "fruit", fruit), ("mature", "mature", both)):
                    save(out, f"{name}_{st2}{fsuf}", im[y0:y0 + h, x0:x0 + w].copy(), anc, dict(meta, stage=st2))
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"PLANT ERROR {tag}: {e}", flush=True)
            continue
        print(f"  {tag}: {sum(len(p) for p, _ in pts)} points, {time.time() - t0:.1f}s", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
