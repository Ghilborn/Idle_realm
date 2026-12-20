"""Render every plant of farm_plants.py (and the two field tiles) for preview boards.

    python tools/blender/farm_plants_render.py -- <out_dir> [--only=wheat,aloe] [--samples=32] [--ss=4] [--group=wild]

Writes <out_dir>/<name>_<stage>[_f<facing>].png + .json per job: one-tile plants as 2x close-ups (zoom 2), fruiting
plants and fields at art scale (zoom 1). Jobs: the fields; the shared young model and sapling; grasses and crops
maturing and mature; fruiting plants grown and with fruit, two facings each; wild plants mature.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)

import kit3_render as KR  # noqa: E402
import farm_hd_render as FR  # noqa: E402
import farm_plants as FP  # noqa: E402


def jobs():
    """(name, stage, facing): split plants (FP.SPLIT) render once as "mature" and write the plant (as maturing),
    the fruit sprite and both together."""
    out = []
    for name, (group, label, cells, ground) in FP.PLANTS.items():
        if group == "field":
            out.append((name, "mature", 0))
        elif name == "young":
            out.append((name, "young", 0))
        elif name == "sapling":
            out += [(name, "young", 0), (name, "young", 1)]
        elif name in FP.SPLIT:
            fac = (0, 1) if group == "fruit" else (0,)
            if name == "banana":
                out += [(name, "young", f) for f in fac]
            out += [(name, "mature", f) for f in fac]
        elif group in ("grass", "crop"):
            out += [(name, "maturing", 0), (name, "mature", 0)]
        else:
            out.append((name, "mature", 0))
    return out


def save(out, tag, img, anc, meta):
    from PIL import Image
    Image.fromarray(np.clip(np.round(img * 255), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(out, f"{tag}.png"))
    json.dump(dict(meta, anchor=[float(anc[0]), float(anc[1])]), open(os.path.join(out, f"{tag}.json"), "w"))
    print(f"saved {tag}", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples, ss = int(o.get("samples", 32)), int(o.get("ss", 4))
    only = set(o["only"].split(",")) if "only" in o else None
    grp = o.get("group")
    os.makedirs(out, exist_ok=True)
    scene = KR.setup(samples)
    mats = FR.materials()
    tmp = os.path.join(out, f"_tmp_{os.getpid()}.png")
    for (name, st, facing) in jobs():
        group, label, cells, ground = FP.PLANTS[name]
        if (only and name not in only) or (grp and group != grp):
            continue
        fsuf = f"_f{facing}" if group in ("fruit",) or name == "sapling" else ""
        tag = f"{name}_{st}" + fsuf
        zoom = 2 if cells == 1 else 1
        s2 = ss if zoom == 2 else max(2, ss - 1)
        try:
            P = FP.Plant(name, st, facing)
            B = P.build()
            r = FR.render(scene, mats, tag, cells, cells, samples, s2 - (s2 % zoom), tmp, 0.0, st, True, zoom, batches=B,
                          fruit=P.FR if P.split else None)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"PLANT ERROR {tag}: {e}", flush=True)
            continue
        if r is None:
            print(f"EMPTY {tag}", flush=True)
            continue
        meta = {"cells": [cells, cells], "scale": 2.0, "zoom": zoom, "name": name, "facing": facing}
        if isinstance(r, dict):     # plant (maturing), fruit sprite, both (mature): one anchor
            for k, st2 in (("plant", "maturing"), ("fruit", "fruit"), ("mature", "mature")):
                save(out, f"{name}_{st2}{fsuf}", r[k][0], r[k][1], dict(meta, stage=st2))
        else:
            save(out, tag, r[0], r[1], dict(meta, stage=st))
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
