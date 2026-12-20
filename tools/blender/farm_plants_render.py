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
    out = []
    for name, (group, label, cells, ground) in FP.PLANTS.items():
        if group == "field":
            out.append((name, "mature", 0))
        elif name == "young":
            out.append((name, "young", 0))
        elif name == "sapling":
            out += [(name, "young", 0), (name, "young", 1)]
        elif group in ("grass", "crop"):
            out += [(name, "maturing", 0), (name, "mature", 0)]
        elif group == "fruit":
            out += [(name, st, f) for st in ("maturing", "mature") for f in (0, 1)]
        else:
            out.append((name, "mature", 0))
    return out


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
    tmp = os.path.join(out, "_tmp.png")
    from PIL import Image
    for (name, st, facing) in jobs():
        group, label, cells, ground = FP.PLANTS[name]
        if (only and name not in only) or (grp and group != grp):
            continue
        tag = f"{name}_{st}" + (f"_f{facing}" if group in ("fruit",) or name == "sapling" else "")
        zoom = 2 if cells == 1 else 1
        s2 = ss if zoom == 2 else max(2, ss - 1)
        try:
            B = FP.Plant(name, st, facing).build()
            r = FR.render(scene, mats, tag, cells, cells, samples, s2 - (s2 % zoom), tmp, 0.0, st, True, zoom, batches=B)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"PLANT ERROR {tag}: {e}", flush=True)
            continue
        if r is None:
            print(f"EMPTY {tag}", flush=True)
            continue
        img, anc = r
        Image.fromarray(np.clip(np.round(img * 255), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(out, f"{tag}.png"))
        json.dump({"anchor": [float(anc[0]), float(anc[1])], "cells": [cells, cells], "scale": 2.0, "zoom": zoom, "stage": st,
                   "name": name, "facing": facing}, open(os.path.join(out, f"{tag}.json"), "w"))
        print(f"saved {tag}", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
