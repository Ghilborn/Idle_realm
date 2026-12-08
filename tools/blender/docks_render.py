"""The harbour kit sheet (docs/plans/docks.md): the approved tier-1 pier and boats (docks_mock.py) cut into pieces the
game stacks per pier cell, at A 2.0 (kit v3 renderer: real Cycles light, object-index ownership, shadow and glow
sprites).

    blender -b --python tools/blender/docks_render.py -- [<out_dir>] [--samples=32] [--only=id,id] [--work=<dir>]

Writes <out_dir>/harbour.png/.json, harbour_glow.*, harbour_shadow.* (default assets/rendered/buildings3).
Piece ids use the game's cell axes (u = x, v = y on the grid; blender x = u, y = -v). Sides N = -v, S = +v, E = +u,
W = -u. Every piece's anchor is its cell centre at the waterline.
  deck_v_<k>  deck of a pier running along v (boards across, along u), k = 0..2
  deck_u_<k>  deck of a pier running along u
  edge_<kind>_<side>  kind rail | rope | ladder: the pile line of that cell edge and what stands on it
  lantern_<side>  lamp post near that edge, lantern hung out over it (glow sprite)
  crates, barrels, coil, bollard  deck dressing
  cog_v, cog_u, rowboat_v, rowboat_u  boats along v / along u, anchored at their middle
Edges and dressing are rendered with a deck as their neighbour, so they keep only the pixels the deck leaves them.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_render as R  # noqa: E402
import kit3_families as F3  # noqa: E402
import docks_mock as D  # noqa: E402
from kit3_style import Vox, rot  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SHEET = "harbour"
BLENDER_SIDE = {"N": "+y", "S": "-y", "E": "+x", "W": "-x"}


def _cell():
    return Vox(-0.62, 0.62, -0.62, 0.62, 1.6)


def piece_list():
    out = []
    for k in range(3):
        out.append((f"deck_v_{k}", lambda k=k: _deck(k, "y"), None))
        out.append((f"deck_u_{k}", lambda k=k: _deck(k, "x"), None))
    for kind in ("rail", "rope", "ladder"):
        for side in "NESW":
            out.append((f"edge_{kind}_{side}", lambda kind=kind, side=side: _edge(side, kind), _deck_for(side)))
    for side in "NESW":
        out.append((f"lantern_{side}", lambda side=side: _lantern(side), "deck_v_0"))
    for extra in ("crates", "barrels", "coil", "bollard"):
        out.append((extra, lambda extra=extra: _dress(extra), "deck_v_0"))
    out.append(("rowboat_v", lambda: _boat(D.rowboat, 0), None))
    out.append(("rowboat_u", lambda: _boat(D.rowboat, 1), None))
    out.append(("cog_v", lambda: _boat(D.cog, 0), None))
    out.append(("cog_u", lambda: _boat(D.cog, 1), None))
    return out


def _deck_for(side):
    return "deck_v_0" if side in "EW" else "deck_u_0"   # a long edge of a pier along v is E or W


def _deck(k, axis):
    S = _cell()
    D.deck(S, k * 3 + 1, k, k * 2, axis)
    return S


def _edge(side, kind):
    S = _cell()
    D.edge(S, BLENDER_SIDE[side], kind, 3)
    return S


def _lantern(side):
    S = _cell()
    sx, sy = D.SIDES[BLENDER_SIDE[side]]
    D.lantern(S, sx * 0.3, sy * 0.3, sx, sy)
    return S


def _dress(extra):
    S = _cell()
    if extra == "crates":
        D.crate(S, -0.12, 0.05, D.DZ, 0.16, 3)
        D.crate(S, 0.2, -0.12, D.DZ, 0.13, 5)
        D.crate(S, -0.1, 0.03, D.DZ + 0.29, 0.12, 7)
    elif extra == "barrels":
        D.barrel(S, 0.15, 0.1, D.DZ, 2)
        D.barrel(S, -0.17, 0.18, D.DZ, 3)
    elif extra == "coil":
        D.coil(S, 0.12, -0.15, D.DZ)
    elif extra == "bollard":
        D.lathe(S, -0.1, 0.1, D.DZ, D.DZ + 0.2, lambda Z: 0.06 + 0.02 * (Z > D.DZ + 0.16), "iron2", 0.05)
    return S


def _boat(fn, turns):
    S = fn()
    return rot(S, turns) if turns else S


NEIGH = {}
_orig_ctx = F3.context


def _ctx(sheet, pid, meta):
    c = _orig_ctx(sheet, pid, meta)
    if sheet == "props" and pid in NEIGH:
        c.parts = [("props", NEIGH[pid], 0, 0, 0, "n")]
    return c


F3.context = _ctx


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    pos = [a for a in argv if not a.startswith("--")]
    out_dir = os.path.abspath(pos[0]) if pos else os.path.join(ROOT, "assets", "rendered", "buildings3")
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv if a.startswith("--"))
    only = set(opts["only"].split(",")) if "only" in opts else None
    samples = int(opts.get("samples", 32))
    work = opts.get("work", os.path.join(ROOT, "build", "kit3_work"))
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    scene = R.setup(samples)
    tmp = os.path.join(work, "_harbour_tmp.png")
    pieces = piece_list()
    for pid, build, _n in pieces:     # every deck is installed first: the other pieces use one as neighbour
        if pid.startswith("deck_"):
            F3._SCN[("props", pid)] = build()
    crops, glows, shadows = [], [], []
    t0 = time.time()
    for pid, build, neigh in pieces:
        if only and pid not in only:
            continue
        tp = time.time()
        F3._SCN[("props", pid)] = F3._SCN.get(("props", pid)) or build()
        if neigh:
            NEIGH[pid] = neigh
        boat = pid.startswith(("cog", "rowboat"))
        meta = {"kind": "cell", "cells": [3, 8]} if boat else {"kind": "cell"}
        r = R.render_piece(scene, "props", pid, meta, {}, tmp)
        if not pid.startswith("deck_"):
            F3._SCN.pop(("props", pid), None)
        if r is None or r["day"] is None:
            print(f"EMPTY {pid}", flush=True)
            continue
        m = {"kind": "boat" if boat else "cell"}
        sm = r.get("shadow") or {}
        if sm.get("body"):
            shadows.append((pid, sm["body"][0], sm["body"][1], {"of": pid, "blend": "multiply"}))
        if sm.get("ground"):
            shadows.append((pid + "_ground", sm["ground"][0], sm["ground"][1],
                            {"of": pid, "blend": "multiply", "ground": True, "ground_z": 0}))
        if sm:
            m["shadow"] = True
        if r.get("glow"):
            glows.append((pid + "_glow", r["glow"][0], r["glow"][1], {"overlay": True, "of": pid}))
        crops.append((pid, r["day"][0], r["day"][1], m))
        print(f"piece {pid} {r['day'][0].shape[1]}x{r['day'][0].shape[0]} {time.time() - tp:.1f}s", flush=True)
    if only:
        crops += R.load_sheet(out_dir, SHEET, skip={c[0] for c in crops})
        glows += R.load_sheet(out_dir, SHEET + "_glow", skip={c[0] for c in glows})
        shadows += R.load_sheet(out_dir, SHEET + "_shadow", half=True, skip={c[0] for c in shadows})
    _i, total = R.pack(crops, SHEET, out_dir)
    msg = f"saved {SHEET}: {len(crops)} pieces, {total} px"
    if glows:
        _g, gt = R.pack(glows, SHEET + "_glow", out_dir, extra={"overlay": "additive, night and interiors",
                                                                "of_sheet": SHEET, "encoding": "dst += rgb * a"})
        msg += f"; glow {len(glows)} {gt} px"
    if shadows:
        _s, st = R.pack(shadows, SHEET + "_shadow", out_dir, extra={"of_sheet": SHEET, "blend": "multiply",
                                                                    "encoding": "factor = mix(vec3(1), rgb, a)",
                                                                    "ground_shift": R.ground_shift(), "scale": 1.0})
        msg += f"; shadow {len(shadows)} {st} px"
    print(msg + f", Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
