"""Piece catalogue for the 14.11 tier-3 kit render (kit_render.py): which pieces each sheet holds and
how to build them. Each entry is (piece_id, builder, meta). A builder makes the piece around the
world origin (its anchor) and returns nothing. Spec: docs/art/building_kit.md.

Facings: walls L (along X, face -Y, lit) / R (along Y, face +X, shaded); interior_* is the far
wall seen from inside; stub_* the cut-away near wall. Furniture/porch facings S/E/N/W = front
toward -Y/+X/+Y/-X. No 45-degree pieces (dropped by the owner).
"""
import math
import os
import sys

import bpy
import mathutils

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_common as KC  # noqa: E402
import kit_furniture as KF  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402

S = K.STOREY
LEVEL = K.LEVEL
pxh = K.pxh
B = K.box
FACINGS4 = {"S": 0.0, "E": 90.0, "N": 180.0, "W": 270.0}
DISTRICTS = ("slum", "common", "wealthy", "civic", "castle")


def rotz(objs, deg):
    R = mathutils.Matrix.Rotation(math.radians(deg), 4, "Z")
    for o in objs:
        o.matrix_world = R @ o.matrix_world


def turned(builder, deg):
    """Run a builder that faces -Y, then turn everything it made by deg about Z."""
    def run():
        snap = SL.snapshot()
        builder()
        if deg:
            rotz(SL.since(snap), deg)
    return run


def wf(f):
    """(axis, line, out) of a wall facing."""
    return ("x", 0.0, -1) if f == "L" else ("y", 0.0, 1)


_M = {}
# Second stone tone for the plain2 variants (patched / weathered masonry).
PALETTES2 = {"wealthy": ("#6e5a3e", "#9a8462"), "civic": ("#5e5a52", "#86827a"), "castle": ("#26241f", "#4e4a42")}


def dmats(d):
    """District material set, cached per sheet run."""
    if d in _M:
        return _M[d]
    if d == "slum":
        m = SL.mats()
    elif d == "common":
        m = KC.mats()
    else:
        m = K.mats(d)
        m["glow"] = SL._glow(f"{d}_glow")
        m["stone"] = m["plinth"]
        if d != "castle":
            m["void"] = m["glow"]  # lamplit windows
        # Real slate courses (smooth-only materials): three tones per district, ridge tiles, and a
        # coursed material for hip ends and tower caps.
        tones = {"wealthy": (("#22272e", "#46505e"), ("#2e343c", "#56606e"), ("#1c2026", "#3a414c")),
                 "civic": (("#1a1e24", "#3c4552"), ("#262b32", "#4a5460"), ("#15181d", "#323942")),
                 "castle": (("#1e2024", "#40444a"), ("#2a2c30", "#4e5156"), ("#18191c", "#35383c"))}[d]
        m["slates"] = [K.banded(f"{d}_slate{i}", [(0.0, a), (1.0, b)], scale=16.0) for i, (a, b) in enumerate(tones)]
        m["ridge"] = K.banded(f"{d}_ridgetile", [(0.0, "#2a2a2c"), (1.0, "#55565a")], scale=12.0)
        m["slate_course"] = K.banded(f"{d}_slatecourse", [(0.0, tones[2][0]), (0.55, tones[0][1]), (1.0, tones[1][1])],
                                     scale=18.0, bands=26.0, band_mix=0.6)
        m["barge"] = K.banded(f"{d}_barge", [(0.0, "#2e1410"), (1.0, "#5a2a1c")], scale=10.0)
        m["wall2"] = K.banded(f"{d}_wall2", [(0.0, PALETTES2[d][0]), (1.0, PALETTES2[d][1])], scale=24.0,
                              bands=14.0, band_mix=0.35)
    m["section"] = C.flat_material("section", "#140d07", 1.0)
    _M[d] = m
    return m


# --- District walls --------------------------------------------------------------------------

def _drop(prefix):
    for o in list(bpy.data.objects):
        if o.name.startswith(prefix):
            bpy.data.objects.remove(o)


def _weather(tag, d, axis, line, out, z0, m):
    """plain2 for stone sets: patched blocks in a second stone, damp/soot streaks, and a
    district feature (wealthy: timber string beam; civic: recessed blind panel; castle: putlog
    holes and soot)."""
    face = line + out * K.WALL_T / 2
    for i in range(9):
        u = -0.45 + 0.8 * SL._h(tag, i)
        z = z0 + 0.3 + (S - 0.6) * SL._h(tag, i, 1)
        w = 0.1 + 0.14 * SL._h(tag, i, 2)
        h = 0.08 + 0.1 * SL._h(tag, i, 3)
        K.lbox(f"{tag}_patch{i}", axis, u, min(u + w, 0.48), face, face + out * 0.015, z, z + h, m["wall2"])
    streak = m["section"] if d == "castle" else m["wall2"]
    for i in range(3):
        u = -0.35 + 0.3 * i + 0.08 * SL._h(tag, "s", i)
        K.lbox(f"{tag}_streak{i}", axis, u, u + 0.035, face, face + out * 0.01, z0 + S * (0.2 + 0.3 * SL._h(tag, "t", i)),
               z0 + S - 0.05, streak)
    if d == "wealthy":
        K.lbox(f"{tag}_beam", axis, -0.5, 0.5, face, face + out * 0.05, z0 + S * 0.55, z0 + S * 0.55 + 0.12, m["frame"])
    elif d == "civic":
        K.lbox(f"{tag}_panel", axis, -0.3, 0.3, face - out * 0.03, face + out * 0.005, z0 + 0.45, z0 + S - 0.35, m["wall2"])
        K.lbox(f"{tag}_panelh", axis, -0.34, 0.34, face, face + out * 0.04, z0 + S - 0.35, z0 + S - 0.27, m["trim"])
    else:
        for u in (-0.3, 0.25):
            K.lbox(f"{tag}_putlog", axis, u, u + 0.07, face - out * 0.01, face + out * 0.005, z0 + S * 0.7,
                   z0 + S * 0.7 + 0.07, m["section"])
        K.lbox(f"{tag}_soot", axis, -0.15, 0.2, face, face + out * 0.008, z0 + S * 0.75, z0 + S - 0.02, m["section"])


def _wall(d, f, kind, inside=False, seed="", z0=0.0, upper=False):
    m = dmats(d)
    axis, line, out = wf(f)
    if inside:
        out = -out
    tag = f"W{d[:2]}{f}{kind}{seed}{'i' if inside else ''}{'u' if upper else ''}"
    if d == "slum":
        k = {"door2": "door"}.get(kind, kind)
        K.wall(tag, axis, line, -0.5, 0.5, z0, S, m, out=out, kind=k, style="plank")
        if kind == "door":
            _drop(tag + "_v")  # the glow plane would show through from inside
        if inside:
            _drop(tag + "_post")  # outer posts stand above the wall top; seen from inside they poke up
    elif d == "common":
        op = {"plain": [], "window": [("awin", 0.0)], "door": [("adoor", 0.0)], "shop": [("awide", 0.0)]}[kind]
        KC.panel_wall(tag, axis, line, -0.5, 0.5, z0, S, m, out=out, openings=op, rubble=(seed == "v2"))
    else:
        style = {"wealthy": "frame" if upper else "ashlar", "civic": "ashlar", "castle": "stone"}[d]
        k = kind
        if d == "civic":
            k = {"window": "tall", "door": "double", "window_small": "window"}.get(kind, kind)
        if d == "castle":
            k = {"window": "loop"}.get(kind, kind)
        K.wall(tag, axis, line, -0.5, 0.5, z0, S, m, out=out, kind=k, style=style)
        if kind == "door":
            _drop(tag + "_v")
        if seed == "v2" and not inside:
            _weather(tag, d, axis, line, out, z0, m)
        if d == "wealthy" and kind == "door":
            face = line + out * K.WALL_T / 2
            for i in range(3):
                for j in range(5):
                    u = -0.18 + i * 0.18
                    z = 0.25 + j * 0.38
                    K.lbox(f"{tag}_stud", axis, u - 0.02, u + 0.02, face - out * 0.025, face - out * 0.005,
                           z, z + 0.04, m["iron"])
    return tag


def door_open(d, f):
    m = dmats(d)
    tag = _wall(d, f, "door")
    axis, line, out = wf(f)
    for o in list(bpy.data.objects):
        if o.name.startswith((tag + "_d", tag + "_hinge", tag + "_v", tag + "_ring", tag + "_split", tag + "_stud")):
            bpy.data.objects.remove(o)
    inside = -out
    dh = K.DOOR_H
    if d == "civic":
        w2 = 0.42
        for s in (-1, 1):
            K.lbox(f"{tag}_leaf{s}", axis, s * w2 - (0.05 if s > 0 else 0), s * w2 + (0.05 if s < 0 else 0),
                   line + inside * 0.02, line + inside * (w2 + 0.02), 0, pxh(88) - 0.02, m["door"])
    else:
        a = -0.3 if d == "common" else -K.DOOR_W / 2
        K.lbox(f"{tag}_leaf", axis, a, a + 0.05, line + inside * 0.02, line + inside * (abs(a) * 2 + 0.02),
               0, dh - 0.02, m["door"])


def shop_closed(f):
    tag = _wall("common", f, "shop")
    m = dmats("common")
    for o in bpy.data.objects:
        if o.name.startswith(tag + "_glass") or o.name.startswith(tag + "_good"):
            o.data.materials.clear()
            o.data.materials.append(m["door"])


def stub(d, f, door=False):
    m = dmats(d)
    axis, line, out = wf(f)
    h = pxh(24)
    n0, n1 = line - K.WALL_T / 2, line + K.WALL_T / 2
    body = m["plank_" + axis] if d in ("slum", "common") else m["wall"]
    half = {"civic": 0.42, "common": 0.3}.get(d, K.DOOR_W / 2)
    runs = [(-0.5, -half), (half, 0.5)] if door else [(-0.5, 0.5)]
    for i, (a, b) in enumerate(runs):
        K.lbox(f"st{d}{f}{i}", axis, a, b, n0, n1, 0, h, body)
        K.lbox(f"stc{d}{f}{i}", axis, a, b, n0 - 0.005, n1 + 0.005, h, h + 0.03, m["section"])
        face = n0 if out < 0 else n1
        if d in ("slum", "common"):
            K.lbox(f"stm{d}{f}{i}", axis, a, b, face, face + out * 0.03, 0, 0.12 + 0.06 * (i % 2), m["mud"])
        else:
            K.lbox(f"stp{d}{f}{i}", axis, a, b, face, face + out * 0.05, 0, 0.2, m["plinth"])


def corner_post(d, kind):
    m = dmats(d)
    if d in ("slum", "common"):
        s = 0.1 if kind == "outer" else 0.08
        B(f"cp{d}{kind}", -s, -s, 0, s, s, S + 0.04, m["frame"])
    elif kind == "outer":
        K.corner(f"cq{d}", 0, 0, 0, S, m, style="ashlar")
    else:
        s = K.WALL_T / 2 + 0.02
        B(f"ct{d}", -s, -s, 0, s, s, S, m["wall"])


def porch(d, part, facing):
    m = dmats(d)
    floor_mat = {"slum": m["plank_x"], "common": m["plank_x"]}.get(d, m["plinth"])
    post_mat = {"civic": m["trim"], "castle": m["wall"]}.get(d, m["frame"])
    roof_mat = {"slum": m.get("shingle"), "common": m["slates"][0] if "slates" in m else None}.get(d) or m["roof"]

    def build():
        if part == "floor":
            B(f"pf{d}", -0.5, -0.5, 0, 0.5, 0.5, 0.12, floor_mat)
            if d in ("slum", "common"):
                for x in (-0.45, 0.39):
                    B(f"pfe{d}", x, -0.5, 0, x + 0.06, 0.5, 0.1, m["frame"])
        elif part == "steps":
            B(f"ps1{d}", -0.4, -0.66, 0, 0.4, -0.5, 0.06, floor_mat)
            B(f"ps2{d}", -0.4, -0.58, 0.06, 0.4, -0.5, 0.12, floor_mat)
            if d in ("slum",):
                B(f"psp{d}", -0.42, -0.68, 0, -0.38, -0.5, 0.13, m["frame"])
        else:  # roof / post set over the porch cell, open toward -Y
            zt = 0.12 + K.DOOR_H + 0.25
            w = 0.07 if d in ("slum", "common", "wealthy") else 0.1
            for x in (-0.42, 0.42 - w):
                if d == "slum":
                    SL.strut(f"pp{d}{x}", (x + w / 2, -0.44, 0), (x + w / 2 + 0.03, -0.42, zt), post_mat, w=w / 2)
                else:
                    B(f"pp{d}{x}", x, -0.47, 0.0, x + w, -0.47 + w, zt, post_mat)
            B(f"ph{d}", -0.48, -0.5, zt, 0.48, -0.42, zt + 0.1, post_mat)
            if d in ("common", "wealthy"):
                for x in (-0.38, 0.32):
                    SL.strut(f"pk{d}{x}", (x + 0.03, -0.45, zt - 0.35), (x + 0.03 + (0.12 if x < 0 else -0.12), -0.45, zt),
                             m["frame"], w=0.025)
            v = [(-0.56, -0.62, zt + 0.08), (-0.56, 0.5, zt + 0.55), (0.56, 0.5, zt + 0.55), (0.56, -0.62, zt + 0.08)]
            ob = K.smooth(K.hexa(f"pr{d}", v + [(p[0], p[1], p[2] + 0.06) for p in v], roof_mat))
            K.recalc(ob)
    return turned(build, FACINGS4[facing])


def district_walls(d):
    P = []
    for f in ("L", "R"):
        P += [
            (f"wall_plain_{f}", lambda f=f: _wall(d, f, "plain"), {"kind": "edge", "facing": f}),
            (f"wall_plain2_{f}", lambda f=f: _wall(d, f, "plain", seed="v2"), {"kind": "edge", "facing": f}),
            (f"wall_window_{f}", lambda f=f: _wall(d, f, "window"), {"kind": "edge", "facing": f}),
            (f"wall_door_closed_{f}", lambda f=f: _wall(d, f, "door"), {"kind": "edge", "facing": f}),
            (f"wall_door_open_{f}", lambda f=f: door_open(d, f), {"kind": "edge", "facing": f}),
            (f"interior_plain_{f}", lambda f=f: _wall(d, f, "plain", inside=True), {"kind": "edge", "facing": f}),
            (f"interior_window_{f}", lambda f=f: _wall(d, f, "window", inside=True), {"kind": "edge", "facing": f}),
            (f"interior_door_{f}", lambda f=f: _wall(d, f, "door", inside=True), {"kind": "edge", "facing": f}),
            (f"stub_plain_{f}", lambda f=f: stub(d, f), {"kind": "edge", "facing": f, "cutaway": True}),
            (f"stub_door_{f}", lambda f=f: stub(d, f, True), {"kind": "edge", "facing": f, "cutaway": True}),
        ]
        if d == "common":
            P += [(f"shop_open_{f}", lambda f=f: _wall(d, f, "shop"), {"kind": "edge", "facing": f}),
                  (f"shop_closed_{f}", lambda f=f: shop_closed(f), {"kind": "edge", "facing": f}),
                  (f"jetty_{f}", lambda f=f: (KC.jetty(f"jt{f}", wf(f)[0], 0.0, -0.5, 0.5, S, wf(f)[2], dmats(d),
                                                       depth=0.32)), {"kind": "edge", "facing": f,
                                                                      "z_base_px": 84})]
        if d == "wealthy":
            P += [(f"upper_plain_{f}", lambda f=f: _wall(d, f, "plain", upper=True), {"kind": "edge", "facing": f}),
                  (f"upper_window_{f}", lambda f=f: _wall(d, f, "window", upper=True), {"kind": "edge", "facing": f}),
                  (f"jetty_{f}", lambda f=f: K.jetty_beam(f"jb{f}", wf(f)[0], 0.0, -0.5, 0.5, S, wf(f)[2], dmats(d)),
                   {"kind": "edge", "facing": f})]
        if d == "civic":
            P += [(f"wall_window_small_{f}", lambda f=f: _wall(d, f, "window_small"), {"kind": "edge", "facing": f}),
                  (f"buttress_{f}", lambda f=f: _buttress(f), {"kind": "edge", "facing": f})]
        if d == "castle":
            P += [(f"crenel_{f}", lambda f=f: _crenel(f), {"kind": "edge", "facing": f})]
        if d == "slum":
            P += [(f"base_{f}", lambda f=f: _slum_base(f), {"kind": "edge", "facing": f}),
                  (f"jetty_posts_{f}", lambda f=f: _jetty_posts(f), {"kind": "edge", "facing": f}),
                  (f"balcony_{f}", lambda f=f: SL.balcony(f"ba{f}", wf(f)[0], 0.0, -0.5, 0.5, 0.6, wf(f)[2], dmats(d)),
                   {"kind": "edge", "facing": f, "z_base_px": 24})]
    P += [("post_outer", lambda: corner_post(d, "outer"), {"kind": "vertex"}),
          ("post_t", lambda: corner_post(d, "t"), {"kind": "vertex"})]
    if d == "slum":
        P += [("base_corner", lambda: SL.fieldstone_base("bc", -0.14, -0.14, 0.14, 0.14, 0.3, dmats(d)), {"kind": "vertex"}),
              ("lean_post", lambda: SL.strut("lp", (0, 0, 0), (0.04, -0.03, S * 0.6 + 0.06), dmats(d)["frame"], w=0.06),
               {"kind": "vertex"})]
    if d == "castle":
        P += [("crenel_corner", lambda: K.crenels("ccc", -0.14, -0.14, 0.14, 0.14, 0, dmats(d), merlon=0.28,
                                                  sides="SE"), {"kind": "vertex"})]
    for part in ("floor", "steps", "roof"):
        for fc in (("S",) if part == "floor" else ("S", "E", "N", "W")):
            P.append((f"porch_{part}_{fc}" if part != "floor" else "porch_floor", porch(d, part, fc),
                      {"kind": "cell", "facing": fc, "porch": True}))
    return P


def _buttress(f):
    m = dmats("civic")
    axis, line, out = wf(f)
    face = line + out * K.WALL_T / 2
    K.lbox("bt1", axis, -0.12, 0.12, face, face + out * 0.45, 0, S * 0.9, m["wall"])
    K.lbox("bt2", axis, -0.12, 0.12, face, face + out * 0.28, S * 0.9, S * 1.7, m["wall"])
    K.lbox("bt3", axis, -0.14, 0.14, face, face + out * 0.48, S * 0.9 - 0.08, S * 0.9, m["trim"])


def _crenel(f):
    m = dmats("castle")
    if f == "L":
        K.crenels("cr", -0.5, -0.1, 0.5, 0.1, 0, m, sides="S")
    else:
        K.crenels("cr", -0.1, -0.5, 0.1, 0.5, 0, m, sides="E")


def _slum_base(f):
    m = dmats("slum")
    if f == "L":
        SL.fieldstone_base("bL", -0.5, -0.11, 0.5, 0.11, 0.3, m)
    else:
        SL.fieldstone_base("bR", -0.11, -0.5, 0.11, 0.5, 0.3, m)


def _jetty_posts(f):
    m = dmats("slum")
    z = 0.3 + S + 0.09
    if f == "L":
        SL.deck("jL", -0.5, -0.45, 0.5, 0.0, z, m, posts=[(0.42, -0.4)])
    else:
        SL.deck("jR", 0.0, -0.5, 0.45, 0.5, z, m, posts=[])
        SL.strut("jR_post", (0.4, -0.42, 0), (0.43, -0.38, z - 0.09), m["frame"], w=0.06)
        SL.strut("jR_strut", (0.41, -0.4, z - 0.65), (0.0, -0.4, z - 0.15), m["frame"])


# --- Roofs -----------------------------------------------------------------------------------

def _slice_box(ridge, span):
    h = span / 2
    return (-0.5, -h, 0.5, h) if ridge == "x" else (-h, -0.5, h, 0.5)


def _ends(ridge, part):
    near, far = ("b", "a") if ridge == "x" else ("a", "b")
    return {"mid": "", "near": near, "far": far}[part]


def roof_slice(d, ridge, span, part):
    m = dmats(d)
    x0, y0, x1, y1 = _slice_box(ridge, span)
    ends = _ends(ridge, part)
    tag = f"r{d}{ridge}{span}{part}"
    if d == "slum":
        SL.thatch_gable(tag, x0, y0, x1, y1, 0.0, m, ridge=ridge, pitch=50, sag=0.0, ends=ends)
    elif d == "common":
        KC.shingle_gable(tag, x0, y0, x1, y1, 0.0, m, ridge=ridge, pitch=58, ends=ends)
    elif d == "wealthy":
        KC.shingle_gable(tag, x0, y0, x1, y1, 0.0, m, ridge=ridge, pitch=50, over=0.2, ends=ends, course=0.11,
                         width=0.14, gable_key="wall", ridge_tiles=True)
    else:  # civic / castle: flush ends with coped stone parapet gables
        pitch = 54 if d == "civic" else 50
        KC.shingle_gable(tag, x0, y0, x1, y1, 0.0, m, ridge=ridge, pitch=pitch, over=0.12, ends="", course=0.11,
                         width=0.14, ridge_tiles=True, gables=False, barge=False)
        ua, ub, va, vb = (x0, x1, y0, y1) if ridge == "x" else (y0, y1, x0, x1)
        for u, e in ((ua, "a"), (ub, "b")):
            if e in ends:
                K.coped_gable(f"{tag}cg", ridge, u, va, vb, 0.0, pitch, m)


def _coursed(d):
    """District mats with the coursed-slate material as the roof (hip ends, tower caps)."""
    m = dict(dmats(d))
    m["roof"] = m["slate_course"]
    return m


def hip_piece(d, ridge, span, part):
    m = dict(dmats(d))
    m["roof"] = m["slate_course"]
    sign = {"x": {"near": 1, "far": -1}, "y": {"near": -1, "far": 1}}[ridge][part]
    h = span / 2
    K.hip_end(f"h{d}{ridge}{span}{part}", ridge, 0.0, sign, -h, h, 0.0, m, pitch=50 if d == "wealthy" else 54,
              slates=dmats(d)["slates"])


def district_roofs(d):
    P = []
    spans = {"slum": (2, 3, 4), "common": (2, 3, 4), "wealthy": (2, 3, 4), "civic": (3, 4, 5), "castle": (3, 4, 5)}[d]
    for ridge in ("x", "y"):
        for span in spans:
            for part in ("mid", "near", "far"):
                P.append((f"roof_{ridge}{span}_{part}", lambda r=ridge, s=span, p=part: roof_slice(d, r, s, p),
                          {"kind": "roof_slice", "ridge": ridge, "span": span, "part": part, "eave_z": 0}))
            if d in ("wealthy", "civic"):
                for part in ("near", "far"):
                    P.append((f"hip_{ridge}{span}_{part}", lambda r=ridge, s=span, p=part: hip_piece(d, r, s, p),
                              {"kind": "hip_end", "ridge": ridge, "span": span, "part": part,
                               "anchor_note": "on the ridge at the cut line"}))
    m = dmats(d)
    if d == "slum":
        for f in ("L", "R"):
            for key in ("shingle", "metal"):
                P.append((f"mono_{key}_{f}", lambda f=f, k=key: _mono(f, k), {"kind": "cell", "facing": f}))
        P.append(("chimney", lambda: SL.chimney("ch", 0, 0, 0, 3.4, dmats("slum")), {"kind": "cell"}))
    elif d == "common":
        P.append(("dormer_E", lambda: KC.dormer("dmE", 0.3, -0.35, 0.35, 0.0, dmats("common")), {"kind": "cell"}))
        P.append(("dormer_S", turned(lambda: KC.dormer("dmS", 0.3, -0.35, 0.35, 0.0, dmats("common")), -90.0),
                  {"kind": "cell"}))
        P.append(("chimney", lambda: (B("chs", -0.18, -0.18, 0, 0.18, 0.18, 3.0, dmats("common")["stone"]),
                                      B("chc", -0.22, -0.22, 3.0, 0.22, 0.22, 3.1, dmats("common")["trim"])),
                  {"kind": "cell"}))
    elif d in ("wealthy",):
        P.append(("chimney", lambda: (B("chs", -0.18, -0.18, 0, 0.18, 0.18, 3.0, m["wall"]),
                                      B("chc", -0.22, -0.22, 3.0, 0.22, 0.22, 3.1, m["trim"])), {"kind": "cell"}))
    elif d == "civic":
        P.append(("belfry", lambda: _belfry(), {"kind": "cell"}))
    if d == "castle":
        for n in (2, 3):
            P.append((f"tower_cap_{n}", lambda n=n: K.slate_pyramid(f"cap{n}", -n / 2, -n / 2, n / 2, n / 2, 0.0,
                                                                    dmats("castle")["slates"]),
                      {"kind": "cell", "cells": [n, n]}))
    return P


def _mono(f, key):
    m = dmats("slum")
    if f == "L":
        SL.mono_roof(f"mL{key}", -0.5, -1.0, 0.5, 0.0, 0.45, 0.0, m, low="-y", key=key)
    else:
        SL.mono_roof(f"mR{key}", 0.0, -0.5, 1.0, 0.5, 0.45, 0.0, m, low="+x", key=key)


def _belfry():
    m = dmats("civic")
    B("bel", -0.3, -0.3, 0, 0.3, 0.3, 1.05, m["wall"])
    B("belv", -0.31, -0.12, 0.5, 0.31, 0.12, 0.9, m["section"])
    B("belv2", -0.12, -0.31, 0.5, 0.12, 0.31, 0.9, m["section"])
    K.hip_roof("belr", -0.3, -0.3, 0.3, 0.3, 1.05, m, pitch=60, over=0.08)


# --- Furniture -------------------------------------------------------------------------------

def furniture():
    m = KF.mats()
    m["cloths"] = m["cloths"] + [C.flat_material("f_sackcloth", "#b8a67e", 1.0)]
    P = []
    for tag in sorted(KF.BUILD):
        fn = KF.BUILD[tag]
        if tag in KF.SYMMETRIC:
            fac = ("S",)
        elif tag == "carpet":
            fac = ("S", "E")
        else:
            fac = ("S", "E", "N", "W")
        for f in fac:
            meta = {"kind": "furniture", "tag": tag, "facing": f, "cells": list(KF.CELLS.get(tag, (1, 1)))}
            if tag in KF.FIRE:
                meta["fire"] = f"fire_{KF.FIRE[tag]}"
            P.append((f"{tag}_{f}" if len(fac) > 1 else tag, turned(lambda fn=fn: fn(m), FACINGS4[f]), meta))
    for size in ("small", "big"):
        for k in range(6):
            P.append((f"fire_{size}_{k}", lambda s=size, k=k: _fire(s, k, m), {"kind": "fx", "frame": k, "frames": 6}))
    return P


def _fire(size, k, m):
    sc = 1.0 if size == "small" else 1.6
    for i in range(5):
        a = i * 1.3 + k * 0.9
        x = 0.12 * sc * math.cos(a) * (0.5 + 0.5 * SL._h("fx", i))
        y = 0.08 * sc * math.sin(a)
        h = sc * (0.25 + 0.2 * SL._h("fx", i, k))
        o = C.cone(0.07 * sc, 0.0, h, (x, y, h / 2))
        o.name = f"fl{i}"
        o.data.materials.append(m["ember"])


# --- Street props ----------------------------------------------------------------------------

EMBLEM_COLOUR = {"blacksmith": "#1c1c1e", "carpenter": "#7a3e12", "bowyer": "#2a6a26", "tailor": "#24449a",
                 "weaver": "#6a2a8a", "potter": "#b4522a", "cooper": "#5e3410", "mason": "#4a4a4e",
                 "tanner": "#8a5422", "dyer": "#2a62c0", "butcher": "#a8160e", "baker": "#c4801e",
                 "jeweler": "#d8a018", "alchemist": "#16866a", "scribe": "#1a1a52", "fishmonger": "#2e78a6",
                 "tavern": "#b06a14", "bank": "#d8a018"}
EMBLEMS = {  # chunky one-colour silhouettes: (s0, z0, s1, z1) on a 0.6 x 0.5 board, s centred, z from the bottom
    "blacksmith": [(-0.22, 0.28, 0.2, 0.38), (-0.07, 0.16, 0.07, 0.28), (-0.15, 0.08, 0.15, 0.16), (0.2, 0.31, 0.26, 0.36)],
    "carpenter": [(-0.22, 0.2, 0.12, 0.3), (-0.22, 0.16, 0.12, 0.2), (0.12, 0.14, 0.24, 0.36)],
    "bowyer": [(-0.14, 0.06, -0.06, 0.44), (-0.14, 0.22, 0.2, 0.27), (0.17, 0.18, 0.25, 0.31)],
    "tailor": [(-0.17, 0.22, 0.17, 0.28), (-0.2, 0.08, -0.06, 0.2), (0.06, 0.08, 0.2, 0.2), (-0.04, 0.28, 0.04, 0.43)],
    "weaver": [(-0.1, 0.1, 0.1, 0.4), (-0.18, 0.05, 0.18, 0.11), (-0.18, 0.39, 0.18, 0.45)],
    "potter": [(-0.17, 0.08, 0.17, 0.3), (-0.08, 0.3, 0.08, 0.38), (-0.12, 0.38, 0.12, 0.43)],
    "cooper": [(-0.15, 0.07, 0.15, 0.43), (-0.18, 0.14, 0.18, 0.19), (-0.18, 0.31, 0.18, 0.36)],
    "mason": [(-0.23, 0.06, 0.02, 0.2), (0.06, 0.1, 0.12, 0.4), (-0.03, 0.36, 0.21, 0.45)],
    "tanner": [(-0.16, 0.1, 0.16, 0.4), (-0.25, 0.12, -0.16, 0.2), (0.16, 0.12, 0.25, 0.2), (-0.25, 0.3, -0.16, 0.38),
               (0.16, 0.3, 0.25, 0.38)],
    "dyer": [(-0.13, 0.07, 0.13, 0.24), (-0.08, 0.24, 0.08, 0.33), (-0.04, 0.33, 0.04, 0.43)],
    "butcher": [(-0.22, 0.2, 0.06, 0.4), (0.06, 0.26, 0.25, 0.33)],
    "baker": [(-0.23, 0.12, 0.23, 0.26), (-0.17, 0.26, 0.17, 0.35)],
    "jeweler": [(-0.14, 0.07, 0.14, 0.12), (-0.14, 0.07, -0.09, 0.3), (0.09, 0.07, 0.14, 0.3), (-0.14, 0.25, 0.14, 0.3),
                (-0.07, 0.3, 0.07, 0.43)],
    "alchemist": [(-0.16, 0.06, 0.16, 0.25), (-0.05, 0.25, 0.05, 0.4), (-0.08, 0.4, 0.08, 0.45)],
    "scribe": [(-0.22, 0.1, 0.03, 0.38), (0.08, 0.08, 0.13, 0.44), (0.04, 0.3, 0.18, 0.43)],
    "fishmonger": [(-0.18, 0.19, 0.1, 0.32), (0.1, 0.14, 0.19, 0.37), (-0.25, 0.22, -0.18, 0.29)],
    "tavern": [(-0.13, 0.07, 0.08, 0.36), (0.08, 0.13, 0.19, 0.18), (0.14, 0.13, 0.19, 0.31), (0.08, 0.26, 0.19, 0.31),
               (-0.15, 0.36, 0.1, 0.43)],
    "bank": [(-0.21, 0.06, 0.0, 0.12), (-0.19, 0.12, 0.02, 0.18), (-0.21, 0.18, 0.0, 0.24), (0.04, 0.06, 0.25, 0.12),
             (0.06, 0.12, 0.23, 0.18)],
}


def sign(f, trade=None):
    """Hanging sign on an iron bracket off a wall edge (wall at the anchor). The board hangs
    perpendicular to the wall: a pale board, dark rim, and a chunky one-colour emblem on both
    faces, readable at 1x."""
    m = KF.mats()
    axis, line, out = wf(f)
    z = 2.15
    K.lbox("sg_arm", axis, -0.025, 0.025, line, line + out * 0.8, z, z + 0.05, m["iron"])
    K.lbox("sg_brace", axis, -0.025, 0.025, line, line + out * 0.05, z - 0.4, z, m["iron"])
    SL.strut("sg_diag", K._ax(axis, 0.0, line + out * 0.04, z - 0.35), K._ax(axis, 0.0, line + out * 0.5, z), m["iron"],
             w=0.018)
    if trade is None:
        return
    n0, n1 = line + out * 0.12, line + out * 0.72
    zb = z - 0.58
    for nn in (n0 + out * 0.06, n1 - out * 0.06):
        K.lbox("sg_ch", axis, -0.01, 0.01, nn - 0.01, nn + 0.01, zb + 0.5, z, m["iron"])
    board = K.banded("signboard", [(0.0, "#bca878"), (1.0, "#dccca4")], scale=10.0)
    K.lbox("sg_rim", axis, -0.03, 0.03, min(n0, n1), max(n0, n1), zb, zb + 0.5, m["dark"])
    K.lbox("sg_board", axis, -0.034, 0.034, min(n0, n1) + 0.035, max(n0, n1) - 0.035, zb + 0.035, zb + 0.465, board)
    col = C.flat_material(f"emblem_{trade}", EMBLEM_COLOUR[trade], 0.6)
    nc = (n0 + n1) / 2
    for i, (s0, z0, s1, z1) in enumerate(EMBLEMS[trade]):
        for side in (-1, 1):
            K.lbox(f"sg_e{i}", axis, side * 0.034, side * 0.055, nc + out * s0, nc + out * s1, zb + z0, zb + z1, col)


def stall(colour, f):
    m = KF.mats()
    cl = [C.flat_material(f"stall_{c}", c, 1.0) for c in ("#8a2a1c", "#c48a34", "#3e5a7a")][colour]

    def build():
        for x, y in ((-0.9, -0.45), (0.9, -0.45), (-0.9, 0.45), (0.9, 0.45)):
            B("sp", x - 0.05, y - 0.05, 0, x + 0.05, y + 0.05, 1.35 if y > 0 else 1.1, m["dark"])
        B("sc", -0.95, -0.55, 0.6, 0.95, -0.35, 0.68, m["wood"])
        B("sb", -0.95, 0.42, 0, 0.95, 0.5, 1.0, m["wood"])

        def fn(fu, fv):
            return (-1.05 + 2.1 * fu, 0.6 - 1.3 * fv,
                    1.42 - 0.36 * fv - 0.08 * math.sin(math.pi * fu) * math.sin(math.pi * fv))
        K.surface("sa", fn, 8, 5, 0.025, cl)
        for i, x in enumerate((-0.6, -0.2, 0.2, 0.6)):
            B(f"sg{i}", x - 0.12, -0.52, 0.68, x + 0.12, -0.38, 0.76 + 0.05 * (i % 2),
              [m["meat"], m["linen"], m["clay"], m["straw"]][i])
    return turned(build, 0.0 if f == "L" else 90.0)


def props():
    m = KF.mats()
    sm = dmats("slum")
    P = []
    for c in range(3):
        for f in ("L", "R"):
            P.append((f"stall_{('red', 'ochre', 'blue')[c]}_{f}", stall(c, f), {"kind": "cell", "cells": [2, 1], "facing": f}))
    for f in ("L", "R"):
        P.append((f"hitching_post_{f}", turned(lambda: _hitch(m), 0 if f == "L" else 90), {"kind": "cell", "facing": f}))
        P.append((f"gallows_{f}", turned(lambda: _gallows(m), 0 if f == "L" else 90), {"kind": "cell", "cells": [2, 2], "facing": f}))
        P.append((f"sign_bracket_{f}", lambda f=f: sign(f), {"kind": "edge", "facing": f}))
        for trade in EMBLEMS:
            P.append((f"sign_{trade}_{f}", lambda f=f, t=trade: sign(f, t), {"kind": "edge", "facing": f, "trade": trade}))
        P.append((f"ale_stake_{f}", lambda f=f: _ale_stake(f, m), {"kind": "edge", "facing": f}))
        P.append((f"notice_board_{f}", turned(lambda: _notice(m), 0 if f == "L" else 90), {"kind": "cell", "facing": f}))
        P.append((f"stocks_{f}", turned(lambda: _stocks(m), 0 if f == "L" else 90), {"kind": "cell", "facing": f}))
        P.append((f"awning_{f}", lambda f=f: _awning(f, sm), {"kind": "edge", "facing": f}))
        P.append((f"laundry_{f}", lambda f=f: SL.laundry_line(f"ll{f}", *(((-0.95, 0, 1.7), (0.95, 0, 1.6)) if f == "L"
                                                                            else ((0, -0.95, 1.7), (0, 0.95, 1.6))), sm, n=3),
                  {"kind": "edge", "facing": f, "z_note": "line ends 1.7/1.6 units up"}))
        P.append((f"hide_rack_{f}", turned(lambda: SL.hide_rack("hr", 0, 0, sm), 0 if f == "L" else 90),
                  {"kind": "cell", "facing": f}))
        for fence in ("wattle", "plank", "stone"):
            P.append((f"fence_{fence}_{f}", lambda f=f, k=fence: _fence(k, f, m), {"kind": "edge", "facing": f}))
        P.append((f"fence_gate_{f}", lambda f=f: _fence("gate", f, m), {"kind": "edge", "facing": f}))
    for fence in ("wattle", "plank", "stone"):
        P.append((f"fence_{fence}_post", lambda k=fence: _fence_post(k, m), {"kind": "vertex"}))
    P.append(("fountain", lambda: _fountain(m, None), {"kind": "cell", "cells": [2, 2], "anim": "fountain_water"}))
    for k in range(4):
        P.append((f"fountain_water_{k}", lambda k=k: _fountain(m, k), {"kind": "fx", "frame": k, "frames": 4}))
    P.append(("well", lambda: _well(m), {"kind": "cell"}))
    P.append(("brazier", lambda: _brazier(m), {"kind": "cell", "fire": "fire_small"}))
    P.append(("market_cross", lambda: _cross(m), {"kind": "cell"}))
    P.append(("haystack", lambda: _haystack(m), {"kind": "cell"}))
    P.append(("pole", lambda: SL.pole("pl", 0, 0, 2.6, sm), {"kind": "cell"}))
    P.append(("crates", lambda: (SL.crate("c1", -0.12, 0.05, 0.32, sm), SL.crate("c2", -0.1, 0.05, 0.24, sm, z=0.32),
                                 SL.crate("c3", 0.22, -0.2, 0.26, sm)), {"kind": "cell"}))
    P.append(("sacks", lambda: (SL.sack("s1", -0.15, 0.05, sm), SL.sack("s2", 0.12, 0.08, sm, s=0.13),
                                SL.sack("s3", 0.0, -0.18, sm, s=0.12)), {"kind": "cell"}))
    P.append(("puddle", lambda: SL.puddle("p", 0, 0, 0.42, 0.3, sm), {"kind": "cell"}))
    P.append(("puddle_small", lambda: SL.puddle("p2", 0, 0, 0.26, 0.18, sm), {"kind": "cell"}))
    return P


def _hitch(m):
    for x in (-0.4, 0.34):
        B("hp", x, -0.04, 0, x + 0.07, 0.04, 0.95, m["dark"])
    B("hb", -0.45, -0.05, 0.85, 0.45, 0.05, 0.93, m["wood"])
    B("hr", -0.05, -0.07, 0.6, 0.05, -0.05, 0.75, m["iron"])


def _gallows(m):
    B("gp", -0.95, -0.95, 0, 0.95, 0.95, 0.45, m["wood"])
    for i in range(3):
        B(f"gs{i}", -0.4, -1.1 - i * 0.15 + 0.15, 0, 0.4, -0.95 + 0.0, 0.15 * (3 - i), m["wood"])
    B("gup", -0.6, 0.3, 0.45, -0.48, 0.42, 3.0, m["dark"])
    B("gbeam", -0.62, 0.3, 2.9, 0.4, 0.42, 3.02, m["dark"])
    SL.strut("gbr", (-0.55, 0.36, 2.4), (-0.1, 0.36, 2.92), m["dark"], w=0.04)
    B("grope", 0.25, 0.35, 2.2, 0.27, 0.37, 2.9, m["straw"])
    B("gnoose", 0.21, 0.31, 2.05, 0.31, 0.41, 2.2, m["straw"])
    B("gtrap", 0.05, 0.1, 0.45, 0.45, 0.6, 0.47, m["dark"])


def _ale_stake(f, m):
    axis, line, out = wf(f)
    K.lbox("as_pole", axis, -0.03, 0.03, line, line + out * 0.8, 2.3, 2.36, m["dark"])
    o = C.ico(0.16, K._ax(axis, 0.0, line + out * 0.78, 2.15), subdiv=2)
    o.name = "as_bush"
    o.data.materials.append(KF.mats()["straw"])


def _notice(m):
    for x in (-0.4, 0.34):
        B("np", x, -0.04, 0, x + 0.06, 0.04, 1.6, m["dark"])
    B("nb", -0.42, -0.03, 0.8, 0.42, 0.03, 1.5, m["wood"])
    B("nr", -0.48, -0.15, 1.5, 0.48, 0.15, 1.6, m["dark"])
    for i in range(4):
        x = -0.32 + i * 0.17
        B(f"nn{i}", x, -0.05, 0.95 + 0.15 * (i % 2), x + 0.12, -0.03, 1.15 + 0.15 * (i % 2), m["paper"])


def _stocks(m):
    for x in (-0.45, 0.39):
        B("sk", x, -0.05, 0, x + 0.06, 0.05, 0.85, m["dark"])
    B("sb1", -0.45, -0.06, 0.45, 0.45, 0.06, 0.58, m["wood"])
    B("sb2", -0.45, -0.06, 0.6, 0.45, 0.06, 0.72, m["wood"])
    B("sbase", -0.5, -0.25, 0, 0.5, 0.25, 0.1, m["wood"])


def _awning(f, m):
    def fn(fu, fv):
        u = -0.5 + fu
        n = -0.02 - 0.62 * fv
        z = 2.15 - 0.3 * fv - 0.08 * math.sin(math.pi * fu) * fv
        return (u, n, z) if f == "L" else (-n, u, z)
    K.surface(f"aw{f}", fn, 6, 4, 0.02, m["cloths"][0])
    for su in (-0.45, 0.45):
        a = (su, -0.62, 0) if f == "L" else (0.62, su, 0)
        SL.strut(f"aws{f}{su}", a, (a[0], a[1], 1.86), m["frame"], w=0.03)


def _fence(kind, f, m):
    axis, line, out = wf(f)
    if kind == "stone":
        K.lbox("fs", axis, -0.5, 0.5, line - 0.12, line + 0.12, 0, 0.7, KC.mats()["stone"])
        K.lbox("fsc", axis, -0.5, 0.5, line - 0.14, line + 0.14, 0.7, 0.78, KC.mats()["trim"])
        return
    if kind == "wattle":
        for i in range(7):
            u = -0.45 + i * 0.15
            K.lbox("fw", axis, u - 0.02, u + 0.02, line - 0.02, line + 0.02, 0, 0.95, m["dark"])
        K.lbox("fwv", axis, -0.5, 0.5, line - 0.03, line + 0.03, 0.08, 0.85, KF.mats()["straw"])
        return
    for z in (0.3, 0.75):
        K.lbox("fr", axis, -0.5, 0.5, line - 0.03, line + 0.03, z, z + 0.1, m["wood"])
    if kind == "gate":
        SL.strut("fg", K._ax(axis, -0.4, line, 0.35), K._ax(axis, 0.4, line, 0.8), m["dark"], w=0.03)
        K.lbox("fgp", axis, -0.5, -0.42, line - 0.05, line + 0.05, 0, 1.1, m["dark"])


def _fence_post(kind, m):
    if kind == "stone":
        B("fps", -0.16, -0.16, 0, 0.16, 0.16, 0.85, KC.mats()["stone"])
    else:
        B("fpp", -0.06, -0.06, 0, 0.06, 0.06, 1.05, m["dark"])


def _fountain(m, frame):
    st = KC.mats()["stone"]
    water = m["water"]
    if frame is None:
        for i, (a, b) in enumerate(((-0.95, -0.85), (0.85, 0.95))):
            B(f"fw{i}x", -0.95, a, 0, 0.95, b, 0.5, st)
            B(f"fw{i}y", a, -0.95, 0, b, 0.95, 0.5, st)
        B("fwater", -0.85, -0.85, 0, 0.85, 0.85, 0.4, water)
        B("fcol", -0.12, -0.12, 0, 0.12, 0.12, 1.2, st)
        B("fbowl", -0.35, -0.35, 1.2, 0.35, 0.35, 1.3, st)
        return
    g = SL._glow("fx_water") if False else C.flat_material("fx_spray", "#9ab4c4", 0.1)
    for i in range(8):
        a = i * math.pi / 4 + frame * 0.2
        r = 0.28 + 0.06 * ((i + frame) % 2)
        x, y = r * math.cos(a), r * math.sin(a)
        SL.strut(f"sp{i}", (0.2 * math.cos(a), 0.2 * math.sin(a), 1.32), (x * 2.2, y * 2.2, 0.42 + 0.06 * frame % 0.2),
                 g, w=0.012)


def _well(m):
    o = C.cylinder(0.45, 0.7, (0, 0, 0.35), verts=16)
    o.name = "wl"
    o.data.materials.append(KC.mats()["stone"])
    B("wlw", -0.36, -0.36, 0.6, 0.36, 0.36, 0.65, m["water"])
    for x in (-0.5, 0.42):
        B("wp", x, -0.04, 0.7, x + 0.08, 0.04, 1.8, m["dark"])
    B("wb", -0.5, -0.04, 1.6, 0.5, 0.04, 1.66, m["wood"])
    v = [(-0.6, -0.5, 1.75), (-0.6, 0.0, 2.15), (0.6, 0.0, 2.15), (0.6, -0.5, 1.75)]
    K.recalc(K.smooth(K.hexa("wr1", v + [(p[0], p[1], p[2] + 0.05) for p in v], KC.mats()["slates"][0])))
    v = [(-0.6, 0.5, 1.75), (-0.6, 0.0, 2.15), (0.6, 0.0, 2.15), (0.6, 0.5, 1.75)]
    K.recalc(K.smooth(K.hexa("wr2", v + [(p[0], p[1], p[2] + 0.05) for p in v], KC.mats()["slates"][0])))
    snap = SL.snapshot()
    KF.barrel_shape("wbk", 0.0, 0.0, 0.2, 0.09, m)
    for o in SL.since(snap):
        o.location.z += 1.1


def _brazier(m):
    for a in (0, 120, 240):
        x, y = 0.15 * math.cos(math.radians(a)), 0.15 * math.sin(math.radians(a))
        SL.strut(f"bl{a}", (x * 1.4, y * 1.4, 0), (x, y, 0.75), m["iron"], w=0.02)
    o = C.cylinder(0.24, 0.16, (0, 0, 0.82), verts=12)
    o.name = "bb"
    o.data.materials.append(m["iron"])
    B("bc", -0.18, -0.18, 0.88, 0.18, 0.18, 0.92, m["ember"])


def _cross(m):
    st = KC.mats()["stone"]
    for i, s in enumerate((0.5, 0.38, 0.26)):
        B(f"mcs{i}", -s, -s, i * 0.15, s, s, (i + 1) * 0.15, st)
    B("mcc", -0.07, -0.07, 0.45, 0.07, 0.07, 2.5, st)
    B("mca", -0.3, -0.06, 2.0, 0.3, 0.06, 2.12, st)


def _haystack(m):
    o = C.cone(0.55, 0.05, 1.3, (0, 0, 0.65))
    o.name = "hs"
    o.data.materials.append(KF.mats()["straw"])


# --- Terrain: floors, stairs, height levels ---------------------------------------------------

def terrain():
    m = KF.mats()
    km = KC.mats()
    cm = dmats("castle")
    floors = {"earth": ([(0.0, "#2c2216"), (1.0, "#4a3a26")], 18.0, 0.0, "Z"),
              "rushes": ([(0.0, "#5a4a24"), (1.0, "#8e7a40")], 40.0, 30.0, "X"),
              "rough_planks": ([(0.0, "#3a2414"), (1.0, "#7a5230")], 6.0, 22.0, "X"),
              "planks": ([(0.0, "#5a3412"), (1.0, "#b07a3a")], 6.0, 22.0, "Y"),
              "flagstone": ([(0.0, "#3e3a32"), (1.0, "#7a7466")], 9.0, 6.0, "X"),
              "ashlar": ([(0.0, "#6e6a60"), (1.0, "#a49e90")], 12.0, 8.0, "Y"),
              "checker": ([(0.0, "#2a2622"), (1.0, "#b4ac98")], 2.0, 0.0, "Z"),
              "castle_pavers": ([(0.0, "#2e2c2a"), (1.0, "#5e5a54")], 14.0, 8.0, "X")}
    P = []
    for name, (cols, sc, bands, ax) in floors.items():
        for v in (1, 2):
            P.append((f"floor_{name}_{v}", lambda n=name, c=cols, s=sc, b=bands, a=ax, v=v: _floor(n, c, s, b, a, v),
                      {"kind": "cell"}))
    for mat in ("wood", "stone"):
        for f in ("S", "E", "N", "W"):
            for part, i in (("bottom", 0), ("mid", 1), ("top", 2)):
                P.append((f"stairs_{mat}_{part}_{f}", turned(lambda mt=mat, i=i: _stair(mt, i, m, km), FACINGS4[f]),
                          {"kind": "cell", "facing": f, "climb": "toward +Y (away from the front)",
                           "z_base_px": i * 28}))
    P += [("trapdoor_closed", lambda: _trap(m, False), {"kind": "cell"}),
          ("trapdoor_open", lambda: _trap(m, True), {"kind": "cell"}),
          ("ladder_L", lambda: _ladder("L", m), {"kind": "edge", "facing": "L"}),
          ("ladder_R", lambda: _ladder("R", m), {"kind": "edge", "facing": "R"})]
    for mat in ("rock", "earth", "retaining"):
        for f in ("L", "R"):
            P.append((f"cliff_{mat}_{f}", lambda mt=mat, f=f: _cliff(mt, f, km, cm), {"kind": "edge", "facing": f,
                                                                                      "height_px": 32}))
        for c in ("outer", "inner"):
            P.append((f"cliff_{mat}_{c}", lambda mt=mat, c=c: _cliff_corner(mt, c, km, cm), {"kind": "vertex",
                                                                                            "height_px": 32}))
    for f in ("L", "R"):
        P.append((f"cliff_earth_lip_{f}", lambda f=f: _lip(f), {"kind": "edge", "facing": f, "z_base_px": 32}))
    for mat in ("dirt", "cobble"):
        for f in ("S", "E", "N", "W"):
            P.append((f"ramp_{mat}_{f}", turned(lambda mt=mat: _ramp(mt, km, False), FACINGS4[f]),
                      {"kind": "cell", "facing": f, "climb": "up toward +Y of the facing (front is the low end)"}))
    for mat in ("stone", "timber"):
        for f in ("S", "E", "N", "W"):
            P.append((f"steps_{mat}_{f}", turned(lambda mt=mat: _ramp(mt, km, True), FACINGS4[f]),
                      {"kind": "cell", "facing": f, "climb": "up toward +Y of the facing (front is the low end)"}))
    return P


def _floor(name, cols, sc, bands, ax, v):
    mat = K.banded(f"floor_{name}_{v}", cols, scale=sc * (1.0 + 0.15 * v), band_axis=ax, bands=bands, band_mix=0.5,
                   seed=v)
    B(f"fl{name}", -0.5, -0.5, -0.06, 0.5, 0.5, 0.0, mat)
    if name in ("flagstone", "ashlar", "castle_pavers", "checker"):
        dark = C.flat_material("grout", "#1e1a16", 1.0)
        n = 2 if name == "checker" else 3
        for i in range(1, n):
            t = -0.5 + i / n
            B("gx", t - 0.01, -0.5, -0.06, t + 0.01, 0.5, 0.003, dark)
            B("gy", -0.5, t - 0.01 + (0.08 if v == 2 else 0), -0.06, 0.5, t + 0.01 + (0.08 if v == 2 else 0), 0.003, dark)


def _stair(mat, i, m, km):
    """Section i (0-2) of a stair rising one storey over 3 cells toward +Y; 4 steps per cell."""
    rise = S / 12
    for k in range(4):
        n = i * 4 + k + 1
        y0 = -0.5 + k * 0.25
        z1 = n * rise
        if mat == "stone":
            B(f"stp{k}", -0.45, y0, 0.0 - i * 4 * rise, 0.45, 0.5, z1 - i * 4 * rise, km["stone"])
        else:
            B(f"stt{k}", -0.42, y0, z1 - 0.06 - i * 4 * rise, 0.42, y0 + 0.27, z1 - i * 4 * rise, m["wood"])
    if mat == "wood":
        for x in (-0.47, 0.41):
            SL.strut(f"str{x}", (x + 0.03, -0.5, 0.0), (x + 0.03, 0.5, 4 * rise), m["dark"], w=0.04)


def _trap(m, open_):
    B("tf", -0.4, -0.4, -0.02, 0.4, 0.4, 0.0, m["dark"])
    if open_:
        B("th", -0.35, -0.35, -0.03, 0.35, 0.35, 0.0, m["coal"])
        B("tl", -0.35, 0.35, 0.0, 0.35, 0.4, 0.7, m["wood"])
    else:
        B("tl", -0.35, -0.35, 0.0, 0.35, 0.35, 0.04, m["wood"])
        B("tr", -0.05, -0.2, 0.04, 0.05, -0.1, 0.07, m["iron"])


def _ladder(f, m):
    axis, line, out = wf(f)
    for u in (-0.2, 0.16):
        K.lbox("lr", axis, u, u + 0.04, line + out * 0.15, line + out * 0.2, 0, S + 0.3, m["dark"])
    for k in range(8):
        z = 0.25 + k * 0.27
        K.lbox("lg", axis, -0.2, 0.2, line + out * 0.16, line + out * 0.19, z, z + 0.04, m["wood"])


def _cliff_mats(mt, km, cm):
    if mt == "rock":
        return K.banded("cliff_rock", [(0.0, "#2e2b28"), (0.5, "#56524a"), (1.0, "#7e786c")], scale=18.0)
    if mt == "earth":
        return K.banded("cliff_earth", [(0.0, "#2a1e12"), (0.6, "#4e3a24"), (1.0, "#6a5236")], scale=22.0)
    return km["stone"]


def _cliff(mt, f, km, cm):
    axis, line, out = wf(f)
    mat = _cliff_mats(mt, km, cm)
    # The raised cell is on the inside (-out side); the face looks out.
    K.lbox("cf", axis, -0.5, 0.5, line - out * 0.3, line, -LEVEL, 0.0, mat)
    if mt == "retaining":
        K.lbox("cfc", axis, -0.5, 0.5, line - out * 0.02, line + out * 0.04, -0.08, 0.02, km["trim"])
        for k in range(3):
            z = -LEVEL + k * LEVEL / 3
            K.lbox(f"cfg{k}", axis, -0.5, 0.5, line, line + out * 0.005, z, z + 0.012, C.flat_material("grout", "#1e1a16"))
    else:
        u = -0.5
        i = 0
        while u < 0.45:
            w = 0.12 + 0.16 * SL._h(mt, f, i)
            d = 0.03 + 0.07 * SL._h(mt, f, i, 1)
            za = -LEVEL + 0.1 * SL._h(mt, f, i, 2)
            K.lbox(f"cfb{i}", axis, u, min(u + w, 0.5), line, line + out * d, za, -0.05 - 0.1 * SL._h(mt, f, i, 3), mat)
            u += w
            i += 1
    # Anchor note: the piece hangs below z 0 (the raised top edge); kit_render shifts so its foot is at 0.
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.location.z += LEVEL


def _cliff_corner(mt, c, km, cm):
    mat = _cliff_mats(mt, km, cm)
    s = 0.18 if c == "outer" else 0.12
    B("cc", -s, -s, 0, s, s, LEVEL, mat)
    if mt == "retaining":
        B("ccc", -s - 0.02, -s - 0.02, LEVEL - 0.08, s + 0.02, s + 0.02, LEVEL + 0.02, km["trim"])


def _lip(f):
    axis, line, out = wf(f)
    grass = K.banded("lip_grass", [(0.0, "#2e3a18"), (1.0, "#5a6a2a")], scale=30.0)
    K.lbox("lp", axis, -0.5, 0.5, line - out * 0.1, line + out * 0.06, -0.06, 0.05, grass)
    for i in range(6):
        u = -0.45 + i * 0.17
        K.lbox(f"lr{i}", axis, u, u + 0.03, line + out * 0.04, line + out * 0.06, -0.3 * SL._h("lip", i) - 0.05, -0.04,
               _cliff_mats("earth", None, None))


def _ramp(mt, km, stepped):
    """One cell rising one level from the front (-Y) to the back (+Y), with side cheeks."""
    mats_ = {"dirt": K.banded("ramp_dirt", [(0.0, "#3a2c1c"), (1.0, "#5e4a30")], scale=16.0),
             "cobble": km["stone"], "stone": km["stone"],
             "timber": K.banded("ramp_timber", [(0.0, "#4a2c14"), (1.0, "#8a5a2e")], scale=6.0, band_axis="Y",
                                bands=20.0)}
    mat = mats_[mt]
    if stepped:
        for k in range(4):
            z = (k + 1) * LEVEL / 4
            B(f"rs{k}", -0.5, -0.5 + k * 0.25, 0, 0.5, 0.5, z, mat)
    else:
        v = [(-0.5, -0.5, 0), (-0.5, 0.5, 0), (0.5, 0.5, 0), (0.5, -0.5, 0),
             (-0.5, -0.5, 0.01), (-0.5, 0.5, LEVEL), (0.5, 0.5, LEVEL), (0.5, -0.5, 0.01)]
        K.hexa("rw", v, mat)
        if mt == "cobble":
            g = C.flat_material("grout", "#1e1a16", 1.0)
            for k in range(1, 5):
                y = -0.5 + k * 0.2
                z = (y + 0.5) * LEVEL + 0.01
                B(f"rg{k}", -0.5, y - 0.01, z - 0.02, 0.5, y + 0.01, z + 0.006, g)


# --- Fortifications ---------------------------------------------------------------------------

def fort():
    P = []
    for name, d in (("town", "common"), ("castle", "castle")):
        for f in ("L", "R"):
            for side in ("outer", "inner"):
                for v in (("plain", "loop") if side == "outer" else ("plain",)):
                    P.append((f"{name}_wall_{side}_{v}_{f}", lambda n=name, d=d, f=f, s=side, v=v: _wallblock(n, d, f, s, v),
                              {"kind": "cell", "facing": f, "height_px": 168}))
            P.append((f"{name}_gate_{f}", lambda n=name, d=d, f=f: _gate(n, d, f, None), {"kind": "cell", "facing": f,
                                                                                      "cells": [2, 1]}))
            for st in ("down", "up"):
                P.append((f"{name}_portcullis_{st}_{f}", lambda n=name, d=d, f=f, st=st: _gate(n, d, f, "pc_" + st),
                          {"kind": "edge", "facing": f, "cells": [2, 1]}))
            for st in ("closed", "open"):
                P.append((f"{name}_gate_leaves_{st}_{f}", lambda n=name, d=d, f=f, st=st: _gate(n, d, f, "lv_" + st),
                          {"kind": "edge", "facing": f, "cells": [2, 1]}))
            P.append((f"{name}_machicolation_{f}", lambda n=name, d=d, f=f: _gate(n, d, f, "mach"),
                      {"kind": "edge", "facing": f, "cells": [2, 1], "z_base_px": 210}))
            P.append((f"{name}_wall_stairs_{f}", turned(lambda d=d: _wall_stairs(d), 180 if f == "L" else 270),
                      {"kind": "cell", "facing": f}))
        P.append((f"{name}_wall_corner", lambda n=name, d=d: _wallblock(n, d, "C", "outer", "plain"),
                  {"kind": "cell", "height_px": 168}))
        n = 2 if name == "town" else 3
        for part in ("base", "mid", "top"):
            P.append((f"{name}_tower_{part}", lambda n=n, d=d, part=part: _tower(n, d, part),
                      {"kind": "cell", "cells": [n, n], "storey_px": 84}))
        P.append((f"{name}_tower_cap", lambda n=n: K.slate_pyramid(f"tc{n}", -n / 2, -n / 2, n / 2, n / 2, 0.0,
                                                                   dmats("castle")["slates"]),
                  {"kind": "cell", "cells": [n, n]}))
    for f in ("L", "R"):
        P.append((f"water_gate_{f}", lambda f=f: _water_gate(f), {"kind": "cell", "facing": f, "cells": [2, 1]}))
    return P


def _wm(d):
    m = dmats(d)
    if d == "common":
        m = dict(m)
        m["wall"] = K.banded("town_rubble", [(0.0, "#3e3830"), (0.5, "#6a6050"), (1.0, "#8a806c")], scale=26.0,
                             bands=14.0, band_mix=0.3)
    return m


def _wallblock(name, d, f, side, v):
    """One cell of town/castle wall, 2 storeys, with the wall walk's parapet on the outer edge."""
    m = _wm(d)
    H = 2 * S
    B("wb", -0.5, -0.5, 0, 0.5, 0.5, H, m["wall"])
    B("wbp", -0.56 if f in ("R", "C") else -0.5, -0.56 if f in ("L", "C") else -0.5, 0,
      0.56 if f in ("R", "C") else 0.5, 0.5, 0.35, m.get("plinth", m["wall"]))
    if f == "C":
        K.crenels("wc", -0.5, -0.5, 0.5, 0.5, H, m, sides="SE")
        return
    outer_side = {"L": ("S" if side == "outer" else "N"), "R": ("E" if side == "outer" else "W")}[f]
    K.crenels("wc", -0.5, -0.5, 0.5, 0.5, H, m, sides=outer_side)
    if v == "loop":
        axis, line, out = wf(f)
        line = line + out * 0.5
        K.lbox("lp", axis, -0.04, 0.04, line - 0.02, line + out * 0.01, S * 0.7, S * 0.7 + 0.8, m["section"])
    if side == "inner":
        axis, line, out = wf(f)
        line = line + out * 0.5
        for u in (-0.3, 0.25):
            K.lbox("ph", axis, u, u + 0.06, line - 0.02, line + out * 0.005, S * 1.3, S * 1.3 + 0.06, m["section"])


def _gate(name, d, f, part):
    """Gate passage block 2 cells wide (along the wall), 2.5 storeys; or its overlays."""
    m = _wm(d)
    top = S * 2.5
    gz = pxh(116)
    snap = SL.snapshot()
    if part is None:
        B("gl", -0.5, -0.5, 0, -0.12, 0.5, top, m["wall"])
        B("gr", 1.12, -0.5, 0, 1.5, 0.5, top, m["wall"])
        B("gt", -0.12, -0.5, gz, 1.12, 0.5, top, m["wall"])
        B("gcor", -0.12, -0.52, gz - 0.14, 1.12, -0.3, gz, m["trim"])
        K.crenels("gc", -0.5, -0.5, 1.5, 0.5, top, m, sides="S")
    elif part.startswith("pc"):
        pz0 = gz * (0.45 if part == "pc_down" else 0.9)
        for k in range(7):
            x = -0.06 + k * 0.18
            B(f"pv{k}", x - 0.025, -0.42, pz0, x + 0.025, -0.37, gz, m["iron"])
            B(f"pt{k}", x - 0.015, -0.42, pz0 - 0.12, x + 0.015, -0.37, pz0, m["iron"])
        for k in range(4):
            z = pz0 + 0.15 + k * 0.42
            if z < gz:
                B(f"ph{k}", -0.1, -0.43, z, 1.1, -0.36, z + 0.04, m["iron"])
    elif part.startswith("lv"):
        if part == "lv_closed":
            for s, (a, b) in enumerate(((-0.12, 0.5), (0.5, 1.12))):
                B(f"lf{s}", a, -0.1, 0, b, -0.02, gz - 0.02, m["door"])
                for z in (0.4, 1.4, 2.4):
                    B(f"lb{s}{z}", a + 0.03, -0.13, z, b - 0.03, -0.1, z + 0.06, m["iron"])
        else:
            for s, x in enumerate((-0.12, 1.07)):
                B(f"lf{s}", x, -0.05, 0, x + 0.05, 0.57, gz - 0.02, m["door"])
    else:  # machicolation parapet over the gate (z 0 = top of the gate block)
        for k in range(6):
            x = -0.35 + k * 0.34
            B(f"mc{k}", x - 0.06, -0.8, -0.35, x + 0.06, -0.5, 0, m["trim"])
        B("mp", -0.5, -0.82, -0.04, 1.5, -0.5, 0.14, m["wall"])
        K.crenels("mcr", -0.5, -0.82, 1.5, -0.5, 0.14, m, sides="S")
    if f == "R":
        # R facing: the gate runs along Y and faces +X.
        M = mathutils.Matrix.Rotation(math.radians(90), 4, "Z") @ mathutils.Matrix.Scale(1.0, 4)
        objs = SL.since(snap)
        for o in objs:
            o.matrix_world = M @ o.matrix_world


def _wall_stairs(d):
    m = _wm(d)
    for k in range(8):
        z = (k + 1) * (2 * S) / 8
        B(f"ws{k}", -0.5 + k * 0.125, -0.5, 0, -0.5 + (k + 1) * 0.125, 0.0, z, m["wall"])


def _tower(n, d, part):
    m = _wm(d)
    h = n / 2
    B("tw", -h, -h, 0, h, h, S, m["wall"])
    if part == "base":
        B("twb", -h - 0.12, -h - 0.12, 0, h + 0.12, h + 0.12, 0.45, m.get("plinth", m["wall"]))
    for lz in (0.6,):
        B("lp1", -0.04, -h - 0.01, lz, 0.04, -h + 0.05, lz + 0.8, m["section"])
        B("lp2", h - 0.05, -0.04, lz, h + 0.01, 0.04, lz + 0.8, m["section"])
    if part == "top":
        B("twr", -h - 0.06, -h - 0.06, S - 0.12, h + 0.06, h + 0.06, S, m["trim"])
        K.crenels("twc", -h - 0.06, -h - 0.06, h + 0.06, h + 0.06, S, m)


def _water_gate(f):
    m = _wm("common")
    snap = SL.snapshot()
    B("wgl", -0.5, -0.5, -0.4, -0.2, 0.5, 2 * S, m["wall"])
    B("wgr", 1.2, -0.5, -0.4, 1.5, 0.5, 2 * S, m["wall"])
    B("wgt", -0.2, -0.5, 1.2, 1.2, 0.5, 2 * S, m["wall"])
    for k in range(6):
        x = -0.1 + k * 0.24
        B(f"wgb{k}", x, -0.45, -0.3, x + 0.04, -0.4, 1.2, m["iron"])
    K.crenels("wgc", -0.5, -0.5, 1.5, 0.5, 2 * S, m, sides="S")
    if f == "R":
        for o in SL.since(snap):
            o.matrix_world = mathutils.Matrix.Rotation(math.radians(90), 4, "Z") @ o.matrix_world


# --- Docks and farm ----------------------------------------------------------------------------

def docks_farm():
    m = KF.mats()
    km = KC.mats()
    P = []
    for f in ("L", "R"):
        P.append((f"quay_edge_{f}", lambda f=f: _quay(f, km), {"kind": "edge", "facing": f, "drop_px": 32}))
        P.append((f"pile_edge_{f}", lambda f=f: _piles(f, m), {"kind": "edge", "facing": f}))
        P.append((f"crane_{f}", turned(lambda: _crane(m), 0 if f == "L" else 90), {"kind": "cell", "facing": f}))
        P.append((f"hoist_beam_{f}", lambda f=f: _hoist(f, m), {"kind": "edge", "facing": f, "z_base_px": 168}))
        P.append((f"pit_rail_{f}", lambda f=f: _pit_rail(f, m), {"kind": "edge", "facing": f}))
        for st in ("closed", "open"):
            P.append((f"barn_door_{st}_{f}", lambda f=f, st=st: _barn_door(f, st, m), {"kind": "edge", "facing": f,
                                                                                    "cells": [2, 1]}))
    P += [("quay_corner_outer", lambda: _quay_corner(km, 0.2), {"kind": "vertex"}),
          ("quay_corner_inner", lambda: _quay_corner(km, 0.12), {"kind": "vertex"}),
          ("pier_deck_1", lambda: _deck(m, 1), {"kind": "cell"}),
          ("pier_deck_2", lambda: _deck(m, 2), {"kind": "cell"}),
          ("mooring_post", lambda: _mooring(m), {"kind": "cell"}),
          ("pit_rail_post", lambda: B("prp", -0.06, -0.06, 0, 0.06, 0.06, 1.1, m["dark"]), {"kind": "vertex"}),
          ("windmill", lambda: _windmill(m, None), {"kind": "cell", "cells": [2, 2], "anim": "windmill_sails"})]
    for k in range(8):
        P.append((f"windmill_sails_{k}", lambda k=k: _windmill(m, k), {"kind": "fx", "frame": k, "frames": 8}))
    return P


def _quay(f, km):
    axis, line, out = wf(f)
    K.lbox("q", axis, -0.5, 0.5, line - out * 0.4, line, -LEVEL, 0.0, km["stone"])
    K.lbox("qc", axis, -0.5, 0.5, line - out * 0.1, line + out * 0.05, -0.06, 0.04, km["trim"])
    K.lbox("qw", axis, -0.5, 0.5, line, line + out * 0.01, -LEVEL, -LEVEL + 0.25,
           K.banded("weed", [(0.0, "#1a2414"), (1.0, "#34442a")], scale=30.0))
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.location.z += LEVEL


def _quay_corner(km, s):
    B("qcc", -s, -s, 0, s, s, LEVEL, km["stone"])
    B("qct", -s - 0.03, -s - 0.03, LEVEL - 0.06, s + 0.03, s + 0.03, LEVEL + 0.04, km["trim"])


def _piles(f, m):
    axis, line, out = wf(f)
    for u in (-0.35, 0.35):
        o = C.cylinder(0.07, 1.2, K._ax(axis, u, line + out * 0.05, 0.6 - 0.3), verts=10)
        o.name = "pile"
        o.data.materials.append(m["dark"])
    K.lbox("pb", axis, -0.5, 0.5, line, line + out * 0.06, 0.55, 0.65, m["dark"])


def _deck(m, v):
    mat = m["wood"] if v == 1 else K.banded("deck2", [(0.0, "#3a2414"), (1.0, "#6e4826")], scale=6.0, band_axis="X",
                                            bands=24.0, band_mix=0.55)
    B("dk", -0.5, -0.5, -0.08, 0.5, 0.5, 0.0, mat)
    for x in (-0.48, 0.42):
        B("dkb", x, -0.5, -0.18, x + 0.06, 0.5, -0.08, m["dark"])


def _mooring(m):
    o = C.cylinder(0.11, 0.6, (0, 0, 0.3), verts=12)
    o.name = "mp"
    o.data.materials.append(m["dark"])
    B("mr", -0.13, -0.13, 0.42, 0.13, 0.13, 0.48, KF.mats()["straw"])


def _crane(m):
    B("cb", -0.4, -0.4, 0, 0.4, 0.4, 0.2, m["dark"])
    B("cm", -0.08, -0.08, 0.2, 0.08, 0.08, 2.6, m["dark"])
    SL.strut("cj", (0, 0, 2.4), (0, -1.4, 2.7), m["wood"], w=0.06)
    SL.strut("cs", (0, 0, 1.4), (0, -0.9, 2.55), m["wood"], w=0.04)
    B("cr", -0.01, -1.36, 1.2, 0.01, -1.34, 2.65, m["straw"])
    B("ch", -0.05, -1.4, 1.1, 0.05, -1.3, 1.2, m["iron"])
    SL.crate("cc", 0, -1.35, 0.3, KF.mats(), z=0.8)


def _hoist(f, m):
    axis, line, out = wf(f)
    K.lbox("hb", axis, -0.06, 0.06, line, line + out * 0.7, 0.0, 0.12, m["dark"])
    SL.strut("hbr", K._ax(axis, 0.0, line + out * 0.05, -0.5), K._ax(axis, 0.0, line + out * 0.45, 0.0), m["dark"], w=0.035)
    K.lbox("hr", axis, -0.01, 0.01, line + out * 0.62, line + out * 0.64, -1.0, 0.0, m["straw"])
    K.lbox("hk", axis, -0.04, 0.04, line + out * 0.59, line + out * 0.67, -1.1, -1.0, m["iron"])


def _pit_rail(f, m):
    axis, line, out = wf(f)
    for z in (0.5, 0.95):
        K.lbox("pr", axis, -0.5, 0.5, line - 0.04, line + 0.04, z, z + 0.08, m["wood"])
    K.lbox("pp", axis, -0.05, 0.05, line - 0.05, line + 0.05, 0, 1.05, m["dark"])


def _barn_door(f, st, m):
    """Tall double barn door, 2 cells wide along the wall (with its frame)."""
    axis, line, out = wf(f)
    h = 2.4
    K.lbox("bdh", axis, -0.5, 1.5, line - 0.12, line + 0.12, h, h + 0.15, m["dark"])
    for u in (-0.5, 1.38):
        K.lbox("bdp", axis, u, u + 0.12, line - 0.12, line + 0.12, 0, h, m["dark"])
    if st == "closed":
        for s, (a, b) in enumerate(((-0.38, 0.5), (0.5, 1.38))):
            K.lbox(f"bdl{s}", axis, a, b, line - 0.04, line + 0.04, 0, h, m["wood"])
            SL.strut(f"bdx{s}", K._ax(axis, a + 0.05, line + out * 0.05, 0.1), K._ax(axis, b - 0.05, line + out * 0.05, h - 0.1),
                     m["dark"], w=0.035)
    else:
        for s, u in enumerate((-0.38, 1.33)):
            K.lbox(f"bdl{s}", axis, u, u + 0.05, line, line + out * 0.88, 0, h, m["wood"])


def _windmill(m, frame):
    if frame is None:
        B("wmb", -0.6, -0.6, 0, 0.6, 0.6, 0.4, KC.mats()["stone"])
        B("wmp", -0.12, -0.12, 0.4, 0.12, 0.12, 1.4, m["dark"])
        B("wmh", -0.55, -0.7, 1.4, 0.55, 0.7, 3.4, m["wood"])
        K.gable_roof("wmr", -0.55, -0.7, 0.55, 0.7, 3.4, KC.mats(), ridge="y", pitch=45, over=0.12, wall_key="plank_x")
        B("wmhub", -0.12, -0.85, 2.85, 0.12, -0.7, 3.1, m["dark"])
        return
    a0 = frame * (math.pi / 2) / 8
    sail = K.banded("sail", [(0.0, "#8e8670"), (1.0, "#c8bea2")], scale=10.0)
    for i in range(4):
        a = a0 + i * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        SL.strut(f"ws{i}", (0, -0.9, 2.97), (2.0 * c, -0.9, 2.97 + 2.0 * s), m["dark"], w=0.03)
        p = [(0.35 * c - 0.42 * s, 0.35 * s + 0.42 * c), (1.95 * c - 0.42 * s, 1.95 * s + 0.42 * c),
             (1.95 * c, 1.95 * s), (0.35 * c, 0.35 * s)]
        v = [(x, -0.92, 2.97 + z) for x, z in p] + [(x, -0.9, 2.97 + z) for x, z in p]
        K.recalc(K.smooth(K.hexa(f"wsl{i}", v, sail)))


SHEETS = {
    **{f"walls_{d}": (lambda d=d: district_walls(d)) for d in DISTRICTS},
    **{f"roofs_{d}": (lambda d=d: district_roofs(d)) for d in DISTRICTS},
    "furniture": furniture,
    "props": props,
    "terrain": terrain,
    "fort": fort,
    "docks_farm": docks_farm,
}
