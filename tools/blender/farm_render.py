"""Quick previews of the farm crops (farm3d.py) through the kit v4 rig (kit3_render + kit4_walls.render_piece).

    python tools/blender/farm_render.py -- <out_dir> [--only=wheat,hops] [--samples=16] [--fx]

Writes <out_dir>/<crop>.png (sheet px, art scale 2.0: halve for game px) and <out_dir>/<crop>.json (anchor: the sheet
px of the patch's world origin, i.e. the north corner of cell (0, 0)). Patch sizes are in PATCH.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)

import kit3_render as KR  # noqa: E402
import kit4_walls as KW  # noqa: E402
import farm3d as F  # noqa: E402

# cells along x (rows run along x), across y
PATCH = {"field": (3, 3), "wheat": (3, 3), "barley": (3, 3), "flax": (3, 3), "jute": (3, 3), "tomatoes": (3, 3),
         "potatoes": (3, 3), "cotton": (3, 3), "apple": (3, 3), "peach": (3, 3), "mulberry": (3, 3),
         "hops": (3, 4), "grapes": (4, 4)}

PREVIEW_STAGE = {"flax": "flower"}      # flax shows its blue flowers; the rest ripe


class Part:
    def __init__(self, V):
        self.V = V
        self.solids, self.sheets, self.glow = [], [], []

    def field(self, own_rects, offset):
        return self.V.field(None, offset)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(o.get("samples", 16))
    only = o["only"].split(",") if "only" in o else list(PATCH)
    stage = o.get("stage", "ripe")
    os.makedirs(out, exist_ok=True)
    scene = KR.setup(samples)
    tmp = os.path.join(out, "_tmp.png")
    for crop in only:
        t0 = time.time()
        cu, cv = PATCH[crop]
        V, _p = F.patch(crop, cu, cv, stage=PREVIEW_STAGE.get(crop, stage) if "stage" not in o else stage)
        print(f"{crop}: built {time.time() - t0:.1f}s, {int(V.occ.sum())} voxels", flush=True)
        r = KW.render_piece(scene, f"farm_{crop}", lambda V=V: Part(V), (0.0, cu, 0.0, cv), 0.0, "cell",
                            (0.0, 0.0), samples, tmp, fx="fx" in o)
        if r is None:
            print(f"EMPTY {crop}", flush=True)
            continue
        img, anc, _fx = r
        from PIL import Image
        import numpy as np
        a = np.clip(np.asarray(img) * 255, 0, 255).astype(np.uint8)
        Image.fromarray(a, "RGBA").save(os.path.join(out, f"{crop}.png"))
        json.dump({"anchor": [float(anc[0]), float(anc[1])], "cells": [cu, cv], "scale": 2.0},
                  open(os.path.join(out, f"{crop}.json"), "w"))
        print(f"saved {crop} {time.time() - t0:.1f}s", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
