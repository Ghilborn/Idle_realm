"""Kit v2 street variety mock-up (tier 1, owner-approved variety pass): a common-district market street of 13
buildings on both sides of a cobbled street with a small square, built from the kit v2 voxel library
(kit2_pieces helpers, kit2_families dressing / furniture / signs, kit2_landmarks stall, awning, fountain).

Every building gets a seeded pick of wall set, roof set, storeys, roof form, dormers, chimneys, jetty, flower
boxes and ivy from the "variety" weights (data/building_kit.json if a code agent has written them, else the
DEFAULT_VARIETY below, same key names), constrained per type by "type_looks" (tavern, blacksmith, shop, stables,
carpenter, alchemist, manor, house). Shapes: L, T, U (inn) and courtyard (manor) plans with valley / cross-gable
roofs. Neighbours must differ in at least two of (wall set, roof set, storeys, roof form).

  blender -b --python tools/blender/kit2_street_mockup.py -- [--samples=16] [--seed=N] [--compose]
  ... -- --phone [--samples=8]     (view 0 day only -> street_phone_catalog.png, the cheap check)

Gap pieces (shop bay, awnings, long porch, lean-to forge, jetty joists, arched passage, lanterns, board cladding,
court tree) come from the kit v2 catalogue (kit2_families pieces / kit2_pieces helpers), not ad-hoc builds.

Output (build/mockups/kit2/): street_variety.png (phone view 720x1280 at default zoom, night phone view, overview,
second view turned 180 deg), street_v1_vs_v2.png, plus street_phone / street_night / street_overview /
street_view2 and the raw renders street_raw_*.png. --compose rebuilds the montages from the raw renders only.
"""
import json
import math
import os
import random
import sys
import time

import bpy
import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_catalog as CAT  # noqa: E402
import kit2_pieces as K  # noqa: E402
import kit2_landmarks as LM  # noqa: E402
import kit2_families as F  # noqa: E402
import kit2_assemble_mockup as AM  # noqa: E402  (night(), text / blank / paste helpers)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "build", "mockups", "kit2")
V = CAT.V
hsh = K.hsh
WS = 1.5                 # art scale: default game zoom, 7.5 tiles across a 720 px phone
PL, STH, OVER, SLOPE, J = 0.3, 2.1, 0.35, 1.4, 0.25   # plinth, storey, eave overhang, roof slope, jetty
FACES = ("-y", "+x", "+y", "-x")
FACE_K = {"-y": 0, "+x": 1, "+y": 2, "-x": 3}
BOUNDS = (-14.9, 15.1, -7.0, 13.5, 10.8)

# ----------------------------------------------------------------------------------------------------
# Weights: same key names as the code agent's data/building_kit.json "variety" / "type_looks"
# ----------------------------------------------------------------------------------------------------
DEFAULT_VARIETY = {"common": {
    "wall_sets": {"common": 0.55, "wealthy": 0.2, "farm": 0.15, "slum": 0.1},
    "roof_sets": {"common": 0.55, "wealthy": 0.25, "farm": 0.2},
    "storeys": {"1": 0.35, "2": 0.5, "3": 0.15},
    "roof_forms": {"gable": 0.7, "hip": 0.3},
    "dormer_chance": 0.3, "chimney_chance": 0.6, "jetty_chance": 0.25, "flower_box_chance": 0.35, "ivy_chance": 0.2}}
# type looks: JSON keys where the code agent has them (porch, lean_to, cart_door, sign, chimney, dressing, *_chance);
# the mock-up-only keys (storeys / roof_sets / wall_sets restrictions) are script defaults, used where the JSON is silent
DEFAULT_TYPE_LOOKS = {
    "tavern": {"porch": True, "sign": "hanging", "chimney": True, "dressing": ["keg_stack", "tavern_bench", "barrels_2"],
               "storeys": {"2": 1}, "roof_sets": {"common": 1}},
    "blacksmith": {"lean_to": "forge", "chimney": True, "dressing": ["anvil_out", "coal_heap", "quench_barrel", "tool_rack_out"],
                   "storeys": {"1": 1}, "wall_sets": {"wealthy": 1, "civic": 1}, "roof_sets": {"common": 2, "wealthy": 1}},
    "shop": {"shop_front": "open", "awning": True, "storeys": {"1": 1, "2": 2, "3": 1}},
    "stables": {"cart_door": True, "dressing": ["trough_out", "hay_bales", "sacks_2"], "storeys": {"1": 1},
                "roof_sets": {"thatch": 1}, "wall_sets": {"common": 1, "farm": 1}},
    "carpenter": {"dressing": ["log_pile", "sawhorse"], "storeys": {"1": 1, "2": 1}, "wall_sets": {"common": 2, "farm": 1}},
    "alchemist": {"dressing": ["herbs_hanging", "glow_bottles"], "storeys": {"2": 1}, "roof_sets": {"wealthy": 1, "common": 1}},
    "manor": {"flower_box_chance": 0.5, "dormer_chance": 0.6, "storeys": {"2": 1}, "wall_sets": {"wealthy": 1},
              "roof_sets": {"wealthy": 1}},
    "house": {"jetty_chance": 0.3, "dormer_chance": 0.4, "flower_box_chance": 0.4},
}
# wall set (district material set) -> how this mock-up builds it, and its palette
WALL_LOOK = {"common": ("frame", "common"), "wealthy": ("stone_lower", "wealthy"), "farm": ("farm", "village"),
             "slum": ("planks", "slums"), "civic": ("stone", "civic"), "castle": ("stone", "castle")}
FRAME_SUBS = {"timber_frame": 3, "close_studding": 1, "plaster": 1}   # common frame pattern, seeded per building
# roof set -> covering; hip ends only on slate sets (as the code agent's _doc: wealthy, civic)
ROOF_SETS = {
    "common": dict(style="tile", pal="common", T=0.2, sag=0.03),
    "farm": dict(style="tile", pal="village", T=0.2, sag=0.04, slots=("tile_light", "roof_mid", "roof_dark")),
    "wealthy": dict(style="slate", pal="wealthy", T=0.18),
    "civic": dict(style="slate", pal="civic", T=0.18),
    "slum": dict(style="thatch", pal="slums", T=0.34, **CAT.THATCH_SLUM),
    "thatch": dict(style="thatch", pal="village", T=0.34, thatch_pal="village",
                   thatch_slots=("thatch", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm", round=0.22, mid=0.03,
                   ridge_style="block"),
}
HIP_ROOFS = ("wealthy", "civic")
SOURCE = {}


def load_weights():
    try:
        j = json.load(open(os.path.join(ROOT, "data", "building_kit.json"), encoding="utf-8"))
    except (OSError, ValueError):
        j = {}
    var = j.get("variety") if isinstance(j.get("variety"), dict) else None
    v = None
    if var:
        v = var.get("common") or var.get("sets", {}).get("common")
    SOURCE["variety"] = "data/building_kit.json" if v else "script defaults"
    v = dict(DEFAULT_VARIETY["common"], **(v or {}))
    tl = j.get("type_looks") if isinstance(j.get("type_looks"), dict) else None
    SOURCE["type_looks"] = "data/building_kit.json" if tl else "script defaults"
    looks = dict(DEFAULT_TYPE_LOOKS)
    if tl:
        for k, d in tl.items():
            if isinstance(d, dict):
                looks[k] = dict(looks.get(k, {}), **d)
    sl = tl.get("shop_looks") if tl else None
    if isinstance(sl, dict):
        looks["shop"] = dict(looks["shop"], **{k: x for k, x in sl.items() if k != "_doc"})
    return v, looks


def norm_name(n, kind):
    """Map a set name onto the sets this mock-up can build."""
    if kind == "roof":
        return n if n in ROOF_SETS else "common"
    return n if n in WALL_LOOK else "common"


def pick(rng, d):
    items = [(k, float(w)) for k, w in d.items() if float(w) > 0]
    r = rng.random() * sum(w for _, w in items)
    for k, w in items:
        r -= w
        if r <= 0:
            return k
    return items[-1][0]


# ----------------------------------------------------------------------------------------------------
# Street plan: rects are wall footprints (x0, x1, y0, y1); the first rect carries the front door
# North row fronts face -y at y = 2.0 (lit in view 0), south row fronts face +y at y = -2.0 (lit in view 2)
# ----------------------------------------------------------------------------------------------------
PLAN = [
    dict(name="N1", label="HOUSE", kind="house", row="N", front="-y", rects=[(-14.2, -11.4, 2.0, 5.0)]),
    dict(name="N2", label="TAVERN U", kind="tavern", row="N", front="-y", shape="U",
         rects=[(-10.8, -4.8, 5.0, 7.0), (-10.8, -8.9, 2.0, 7.0), (-6.7, -4.8, 2.0, 7.0)]),
    dict(name="N3", label="SHOP L", kind="shop", row="N", front="-y", shape="L", awning="red", goods="red",
         rects=[(3.6, 7.0, 2.0, 4.8), (5.2, 7.0, 4.8, 7.0)]),
    dict(name="N4", label="ALCHEMIST T", kind="alchemist", row="N", front="-y", shape="T",
         rects=[(7.6, 10.8, 2.0, 4.4), (8.5, 9.9, 4.4, 6.8)]),
    dict(name="N5", label="HOUSE", kind="house", row="N", front="-y", rects=[(11.4, 14.4, 2.0, 5.2)]),
    dict(name="M", label="MANOR COURTYARD", kind="manor", row="M", front="-y", shape="courtyard",
         rects=[(-4.4, 3.4, 7.6, 9.4), (-4.4, 3.4, 11.2, 13.0), (-4.4, -2.6, 7.6, 13.0), (1.6, 3.4, 7.6, 13.0)]),
    dict(name="S1", label="STABLES", kind="stables", row="S", front="+y", rects=[(-14.2, -10.8, -5.6, -2.0)]),
    dict(name="S2", label="CARPENTER L", kind="carpenter", row="S", front="+y", shape="L",
         rects=[(-10.2, -7.2, -4.8, -2.0), (-10.2, -8.4, -6.4, -4.8)]),
    dict(name="S3", label="HOUSE T", kind="house", row="S", front="+y", shape="T",
         rects=[(-5.6, -2.4, -4.4, -2.0), (-4.6, -3.4, -6.4, -4.4)]),
    dict(name="S4", label="SHOP", kind="shop", row="S", front="+y", awning="blue", goods="gold", fix=dict(storeys=1),
         rects=[(-1.8, 1.8, -4.8, -2.0)]),
    dict(name="S5", label="BLACKSMITH", kind="blacksmith", row="S", front="+y", rects=[(2.4, 5.4, -5.2, -2.0)]),
    dict(name="S6", label="HOUSE", kind="house", row="S", front="+y", rects=[(7.4, 10.4, -5.4, -2.0)]),
    dict(name="S7", label="HOUSE L", kind="house", row="S", front="+y", shape="L",
         rects=[(11.0, 14.4, -4.6, -2.0), (12.6, 14.4, -6.4, -4.6)]),
]
STREET = (-14.9, 15.1, -1.6, 1.6)
SQUARE = (-4.2, 3.2, 1.6, 7.4)


def ridge_of(r):
    return "x" if (r[1] - r[0]) >= (r[3] - r[2]) else "y"


def choose(variety, looks, seed):
    """Seeded picks for every building; neighbours in a row must differ in >= 2 of (wall, roof, storeys, form)."""
    out = []
    prev = {}
    for i, b in enumerate(PLAN):
        tl = looks.get(b["kind"], {})
        fix = b.get("fix", {})
        best = None
        for attempt in range(40):
            rng = random.Random(seed * 1009 + i * 97 + attempt)
            wall = norm_name(pick(rng, tl.get("wall_sets", variety["wall_sets"])), "wall")
            roof = norm_name(pick(rng, tl.get("roof_sets", variety["roof_sets"])), "roof")
            st = int(fix.get("storeys", pick(rng, tl.get("storeys", variety["storeys"]))))
            form = pick(rng, variety["roof_forms"]) if len(b["rects"]) == 1 else "gable"
            form = "hip" if ("hip" in form and roof in HIP_ROOFS) else "gable"
            if ROOF_SETS[roof]["style"] == "thatch" and st > 2:
                continue
            ch = lambda key: float(tl.get(key, variety[key]))
            if b["kind"] in ("stables", "blacksmith") and form == "hip":
                form = "gable"
            c = dict(b, wall=wall, roof=roof, storeys=st, form=form, seed=seed * 31 + i,
                     look=WALL_LOOK[wall][0], wpal=WALL_LOOK[wall][1], sub=pick(rng, FRAME_SUBS),
                     dormer=(rng.random() < ch("dormer_chance")) and st <= 2 and ridge_of(b["rects"][0]) == "x"
                     and b["kind"] not in ("stables", "blacksmith"),
                     chimney=rng.random() < ch("chimney_chance") or bool(tl.get("chimney")),
                     jetty=(rng.random() < ch("jetty_chance")) and st >= 2 and len(b["rects"]) == 1
                     and b["kind"] not in ("shop",),
                     fbox=rng.random() < ch("flower_box_chance"),
                     ivy=rng.random() < ch("ivy_chance"),
                     door_col=rng.choice(["trim", "trim", "woodd", "red", "blue"]),
                     shutters=rng.random() < 0.3, wall_lift=rng.choice([-0.03, 0.0, 0.0, 0.025]))
            p = prev.get(b["row"])
            diff = 4 if p is None else sum(c[k] != p[k] for k in ("wall", "roof", "storeys", "form"))
            if diff >= 2:
                best = c
                break
            best = best or c
        prev[b["row"]] = best
        out.append(best)
    return out


def coverage(bs):
    """First seed whose street shows the whole mix (the picks themselves stay the weighted, seeded ones)."""
    roofs = [b["roof"] for b in bs if b["kind"] != "manor"]
    return (roofs.count("common") >= 5 and roofs.count("wealthy") >= 2 and "farm" in roofs
            and {b["storeys"] for b in bs} >= {1, 2, 3} and any(b["form"] == "hip" for b in bs)
            and any(b["jetty"] for b in bs) and sum(b["dormer"] for b in bs) >= 2 and sum(b["ivy"] for b in bs) >= 2
            and sum(b["fbox"] for b in bs) >= 3 and len({b["wall"] for b in bs}) >= 4
            and len({b["sub"] for b in bs if b["look"] == "frame"}) >= 2)


# ----------------------------------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------------------------------
stamp = K.stamp


def local(fn, box=(-0.9, 0.9, -0.9, 0.9, 2.6)):
    L = CAT.scene(*box)
    fn(L)
    return L


def at_face(S, L, face, plane, u, d=0.0, z=0.0):
    """Stamp a local piece built facing -y (wall at y = 0, outward -y) onto a wall face, d further out."""
    F.rot_scene(L, FACE_K[face])
    if face == "-y":
        stamp(S, L, u, plane - d, z)
    elif face == "+y":
        stamp(S, L, u, plane + d, z)
    elif face == "+x":
        stamp(S, L, plane + d, u, z)
    else:
        stamp(S, L, plane - d, u, z)


def world_pt(face, plane, u, d):
    return {"-y": (u, plane - d), "+y": (u, plane + d), "+x": (plane + d, u), "-x": (plane - d, u)}[face]


def face_plane(r, face):
    x0, x1, y0, y1 = r
    return {"-y": (y0, x0, x1), "+y": (y1, x0, x1), "+x": (x1, y0, y1), "-x": (x0, y0, y1)}[face]


def inside(rects, px, py, skip):
    return any(k != skip and r[0] <= px <= r[1] and r[2] <= py <= r[3] for k, r in enumerate(rects))


def segments(rects, i, face, minlen=0.5):
    """Exterior runs of rect i's face (not covered by the building's other rects)."""
    plane, u0, u1 = face_plane(rects[i], face)
    n = max(2, int((u1 - u0) / 0.05))
    us = np.linspace(u0, u1, n + 1)
    runs, cur = [], None
    for u in us:
        px, py = world_pt(face, plane, u, 0.08)
        free = not inside(rects, px, py, i)
        if free and cur is None:
            cur = u
        if not free and cur is not None:
            runs.append((cur, u))
            cur = None
    if cur is not None:
        runs.append((cur, u1))
    return [(a, b) for a, b in runs if b - a >= minlen], plane


def jettied(b, s):
    rs = list(b["rects"])
    if b["jetty"] and s >= 1:
        x0, x1, y0, y1 = rs[0]
        rs[0] = (x0, x1, y0 - J, y1) if b["front"] == "-y" else (x0, x1, y0, y1 + J)
    return rs


# ----------------------------------------------------------------------------------------------------
# Building passes: roof specs (all buildings first), walls + facades, then chimneys and dressing
# ----------------------------------------------------------------------------------------------------
def zeave(b):
    return PL + STH * b["storeys"]


def roof_specs(b):
    rs = ROOF_SETS[b["roof"]]
    kw = dict(rs)
    ze = zeave(b)
    specs = []
    rects = jettied(b, 1)
    for i, r in enumerate(rects):
        X0, X1, Y0, Y1 = r[0] - OVER, r[1] + OVER, r[2] - OVER, r[3] + OVER
        rd = ridge_of(b["rects"][i])
        sd = b["seed"] + i * 3
        if b["form"] == "hip" and len(rects) == 1:
            kw2 = dict(kw, sag=0.0)
            if rd == "x":
                xm = (X0 + X1) / 2
                specs += [K.gable(X0, xm + V, Y0, Y1, ze, SLOPE, "x", seed=sd, hip=(X0, 1), **_k(kw2)),
                          K.gable(xm, X1, Y0, Y1, ze, SLOPE, "x", seed=sd, hip=(X1, -1), **_k(kw2))]
            else:
                ym = (Y0 + Y1) / 2
                specs += [K.gable(X0, X1, Y0, ym + V, ze, SLOPE, "y", seed=sd, hip=(Y0, 1), **_k(kw2)),
                          K.gable(X0, X1, ym, Y1, ze, SLOPE, "y", seed=sd, hip=(Y1, -1), **_k(kw2))]
        else:
            specs.append(K.gable(X0, X1, Y0, Y1, ze, SLOPE, rd, seed=sd, **_k(kw)))
    b["dormers"] = []
    if b["dormer"]:
        x0, x1, y0, y1 = rects[0]
        w = x1 - x0
        n = 2 if w >= 3.2 else 1
        hw = (y1 - y0) / 2 + OVER
        d = min(1.1, hw - 0.25)
        for k in range(n):
            xc = x0 + w * (k + 1) / (n + 1)
            if b["front"] == "-y":
                ya, yb, pl = y0 - 0.12, y0 + d, y0
            else:
                ya, yb, pl = y1 - d, y1 + 0.12, y1
            specs.append(K.gable(xc - 0.55, xc + 0.55, ya, yb, ze + 0.9, SLOPE, "y", seed=b["seed"] + 50 + k, **_k(kw)))
            b["dormers"].append((xc, pl))
    if b["kind"] == "tavern":     # porch along the back range, inside the U
        x0, x1 = b["rects"][1][1], b["rects"][2][0]
        y = b["rects"][0][2]
        b["porch"] = (x0, x1, y - 1.0 - CAT.W, y)
    if b["kind"] == "blacksmith":  # lean-to forge on the +x side
        x0, x1, y0, y1 = b["rects"][0]
        b["leanto"] = (x1, x1 + 1.4 + CAT.W, y0 + 0.1, y0 + 3.1)
    return specs


def _k(kw):
    return {k: v for k, v in kw.items()}


class Mats:
    def __init__(self, S):
        M = S.m
        c = "common"
        self.D = LM.std(S)
        self.tim, self.trim = M(c, "timber"), M(c, "trim_door")
        self.pa, self.pb = M(c, "plinth_light"), M(c, "plinth_dark")
        self.sa, self.sb = M(c, "plinth_light", 0.07), M(c, "plinth_dark", 0.06)    # wall stone: same greys, lifted
        self.leaf = [M("shared", "foliage_1"), M("shared", "foliage_2"), M("shared", "foliage_3")]
        self.fl = [M("shared", "flower_red"), M("shared", "flower_gold"), M("shared", "flower_rose"), M("shared", "flower_lavender")]
        self.cob = [M("shared", "cobble_1"), M("shared", "cobble_2")]
        self.dirt = S.rgb("f_dirt", F.RAW["dirt"])
        self.woodd = S.rgb("woodd", LM.WOODD)
        self.dark = self.D["dark"]
        self.mred = S.rgb("door_red", ("#9a4a40", "#7c3a34", "#643230"))      # muted painted doors (accents)
        self.mblue = S.rgb("door_blue", ("#5a7088", "#465a70", "#3a4a5e"))
        self.mpurple = S.rgb("door_purple", ("#7a5a88", "#62486e", "#503c5a"))

    def wall(self, S, pal, lift):
        return S.m(pal, "wall", lift), S.m(pal, "wall", lift - 0.08)

    def door(self, b):
        if b["kind"] == "alchemist":
            return self.mpurple
        return dict(trim=self.trim, woodd=self.woodd, red=self.mred, blue=self.mblue)[b["door_col"]]


def build_walls(S, b, MT, pools, rng):
    T = ROOF_SETS[b["roof"]]["T"]
    P = b["wpal"]
    wm, wcr = MT.wall(S, P, b["wall_lift"])
    b["tim"], b["trim"] = S.m(P, "timber"), S.m(P, "trim_door")
    pa, pb = S.m(P, "plinth_light"), S.m(P, "plinth_dark")
    sa, sb = S.m(P, "plinth_light", 0.07), S.m(P, "plinth_dark", 0.06)    # wall stone: the set's own greys, lifted
    if b["look"] == "stone":
        sa, sb = S.m(P, "wall", -0.02), S.m(P, "wall", -0.09)
    ze = zeave(b)
    for i, r in enumerate(b["rects"]):
        x0, x1, y0, y1 = r
        K.plinth(S, x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, PL, pa, pb, pb, seed=b["seed"] + i)
        if b["look"] == "stone":
            K.stone_block(S, x0, x1, y0, y1, PL, 30, sa, sb, rowh=0.2, blockw=0.4, seed=b["seed"] + i, under=True, T=T)
        elif b["look"] == "stone_lower":
            K.stone_block(S, x0, x1, y0, y1, PL, PL + STH, sa, sb, rowh=0.2, blockw=0.4, seed=b["seed"] + i)
            K.fill_under(S, x0, x1, y0, y1, PL + STH, 30, wm, T=T, crack=wcr, seed=b["seed"])
        elif b["look"] == "planks":
            planks(S, x0, x1, y0, y1, PL, T, P)
        else:
            K.fill_under(S, x0, x1, y0, y1, PL, 30, wm, T=T, crack=wcr, seed=b["seed"])
    if b["jetty"]:
        r = jettied(b, 1)[0]
        K.fill_under(S, r[0], r[1], r[2], r[3], PL + STH, 30, wm, T=T, crack=wcr, seed=b["seed"])
        x0, x1, y0, y1 = b["rects"][0]
        face = b["front"]
        plane = y0 if face == "-y" else y1
        K.joists(S, face, plane, x0, x1, PL + STH, J, b["tim"])      # same helper as the jetty_joists pieces
    # facades, storey by storey
    door_done = False
    for st in range(b["storeys"]):
        zb = PL + STH * st
        zt = zb + STH
        rects = jettied(b, st)
        for i in range(len(rects)):
            for face in FACES:
                segs, plane = segments(rects, i, face)
                for (a, c) in segs:
                    is_front = face == b["front"] and i == 0
                    door_done = facade(S, b, MT, face, plane, a, c, st, zb, zt, is_front, door_done, pools, rng, wm)
    # gable-end windows (not on hips)
    if b["form"] != "hip":
        for i, r in enumerate(b["rects"]):
            rd = ridge_of(r)
            hw = ((r[3] - r[2]) if rd == "x" else (r[1] - r[0])) / 2 + OVER
            if hw * SLOPE < 1.3:
                continue
            for face in (("+x", "-x") if rd == "x" else ("-y", "+y")):
                segs, plane = segments(jettied(b, b["storeys"]), i, face)
                uc = (r[2] + r[3]) / 2 if rd == "x" else (r[0] + r[1]) / 2
                if any(a + 0.4 < uc < c - 0.4 for a, c in segs):
                    K.window(S, face, plane, uc, ze + 0.6, 0.4, 0.5, b["tim"], MT.D["glass"], sill_mat=MT.pa,
                             glow=rng.random() < 0.5)
    for (xc, pl) in b.get("dormers", []):
        K.window(S, b["front"], pl, xc, ze + 0.95, 0.4, 0.5, b["tim"], MT.D["glass"], sill_mat=MT.pa, glow=rng.random() < 0.6)


def facade(S, b, MT, face, plane, a, c, st, zb, zt, is_front, door_done, pools, rng, wm):
    L = c - a
    n = max(1, int(round(L / 1.05)))
    bw = L / n
    centres = [a + bw * (k + 0.5) for k in range(n)]
    posts = [a + bw * k for k in range(n + 1)]
    tim = b["tim"]
    sub = b["sub"] if b["look"] == "frame" else {"farm": "farm", "stone_lower": "timber_frame"}.get(b["look"], "none")
    framed = sub in ("timber_frame", "close_studding", "farm") and (b["look"] != "stone_lower" or st >= 1)
    top = zt - 0.06 if st < b["storeys"] - 1 else zeave(b) - 0.05
    if framed:
        rails = [zb + 0.08, zt - 0.08] if st < b["storeys"] - 1 else [zb + 0.08]
        if sub == "close_studding":
            ps = list(np.arange(a, c + 1e-3, 0.36)) + [c]
            K.frame(S, face, plane, a, c, zb, zt, ps, rails, tim, peg=b["trim"], ztop=top)
        elif sub == "farm":     # village frame: corner posts, sill and one long brace per end
            K.frame(S, face, plane, a, c, zb, zt, [a, c], rails[:1], tim,
                    braces=[(a, zb + 0.15, a + min(1.2, L / 2), zt - 0.3)], ztop=top)
        else:
            br = []
            if n >= 2:
                br = [(a, zb + 0.2, a + bw * 0.55, zb + 1.3), (c, zb + 0.2, c - bw * 0.55, zb + 1.3)]
            K.frame(S, face, plane, a, c, zb, zt, posts, rails, tim, peg=b["trim"], braces=br, ztop=top)
    elif sub == "plaster":
        K.frame(S, face, plane, a, c, zb, zt, [a, c], [], tim, ztop=top)      # corner posts only
    ground = st == 0
    shop = b["kind"] == "shop" and is_front and ground
    door_k = None
    if is_front and ground and not door_done and b["kind"] != "manor":
        door_k = n // 2 if n % 2 else max(0, n // 2 - (rng.random() < 0.5))
    rs = random.Random(b["seed"] * 7 + st * 13 + int(a * 10) + FACE_K[face] * 101)
    vis = face in ("-y", "+x")
    for k, u in enumerate(centres):
        if k == door_k:
            if b["kind"] == "stables":
                K.door(S, face, plane, u, min(1.35, bw - 0.2), 1.95, MT.woodd, tim, MT.D["iron"], z0=PL, step_mat=MT.pa)
            else:
                K.door(S, face, plane, u, 0.7, 1.7, MT.door(b), tim, MT.D["iron"], z0=PL, step_mat=MT.pa,
                       glow=b["kind"] == "tavern")
                if b["kind"] == "tavern" and vis:
                    pools.append(world_pt(face, plane, u, 0.7) + (0.9,))
            continue
        if shop:
            shop_open(S, b, MT, face, plane, u, min(1.0, bw - 0.25))
            continue
        if rs.random() < (0.15 if ground else 0.2):
            continue                                             # window-pattern seed: some bays stay blank
        lit = rs.random() < 0.65
        w, h = (0.5, 0.75) if ground else (0.45, 0.68)
        zc = zb + 1.05
        sh = MT.door(b) if b["shutters"] and rs.random() < 0.8 else None
        if b["kind"] == "stables" and ground:
            w, h, zc, sh = 0.4, 0.4, zb + 1.35, None
        K.window(S, face, plane, u, zc, w, h, tim, MT.D["glass"], sill_mat=MT.pa, glow=lit, shutter_mat=sh)
        if b["fbox"] and (is_front or b["kind"] == "manor") and rs.random() < 0.8:
            K.flower_box(S, face, plane, u, zc - h / 2 - 0.27, w + 0.1, MT.trim, MT.leaf, MT.fl, seed=b["seed"] + k)
        if lit and ground and vis:
            pools.append(world_pt(face, plane, u, 0.6) + (0.6,))
    if ground and b["ivy"] and not is_front and L > 1.2 and rs.random() < 0.6:
        K.ivy(S, face, plane, a + 0.1, c - 0.1, min(zeave(b), PL + 2.6), MT.leaf, seed=b["seed"] + FACE_K[face],
              strands=4, z0=PL)
    return door_done or door_k is not None


def planks(S, x0, x1, y0, y1, z0, T, P):
    """Board-clad walls (slum set), as the walls_slum boards_* pieces (K.boards), to under the roof."""
    s = S.sub(x0, x1, y0, y1, z0, 30)
    hh = S.roofh[s.sl[0], s.sl[1]][:, :, None]
    K.boards(S, s, s.Z <= np.where(np.isfinite(hh), hh - T, 30), P)


def shop_open(S, b, MT, face, plane, uc, w):
    """Open shop bay (K.shop_bay, as the walls_<set> shop_bay pieces) with the props awning1_<col> piece over it."""
    D = MT.D
    goods = {"red": [D["red"], S.m("shared", "flower_red")], "gold": [D["ochre"], S.m("village", "wheat")]}[b.get("goods", "red")]
    K.shop_bay(S, face, plane, uc, w, PL + 0.62, PL + 1.75, MT.dark, MT.trim, MT.woodd, goods, depth=0.7, seed=b["seed"])
    at_face(S, F.awning_piece(1, b.get("awning", "red")), face, plane, uc, d=-CAT.W, z=PL - 0.08)


def build_extras(S, b, MT, pools):
    """Porch and lean-to timber (under the roofs planned in roof_specs), manor gate passage."""
    D = MT.D
    if "porch" in b:            # walls_common porch_long2
        x0, x1, y0, y1 = b["porch"]
        at_face(S, CAT._with("common", F.porch_long, 2), "-y", y1, x0 + 0.6, d=-CAT.W)
    if "leanto" in b:           # walls_<set> lean_to3_forge, R facing (+x wall)
        x0, x1, y0, y1 = b["leanto"]
        dist = {"farm": "farm", "wealthy": "wealthy", "civic": "civic", "slum": "slum"}.get(b["roof"], "common")
        at_face(S, CAT._with(dist, F.lean_to, 3, True), "+x", x0, y0 + 0.5, d=-CAT.W)
        pools.append((x0 + 0.5, y0 + 0.5, 1.1))
    if b["kind"] == "manor":   # gate passage through the front wing, open to the court
        r = b["rects"][0]
        xc = -0.5
        # K.arch_passage through the whole wing (the passage_arch pieces use it on each wall + passage_floor)
        K.arch_passage(S, "-y", r[2], xc, 1.1, 2.15, r[3] - r[2], MT.pa, ring=0.15)
        LM.cobbles(S, xc - 0.55, xc + 0.55, r[2] - 0.6, r[3] + 0.1, MT.cob, z=0.1, seed=5)   # = passage_floor cells
        for x in (xc - 1.0, xc + 1.0):   # props lantern_wall
            at_face(S, F.lantern(), "-y", r[2], x, d=-CAT.W, z=0.2)
            pools.append((x, r[2] - 0.6, 0.7))
        stamp(S, F.court_tree(), 0.5, 10.3)          # greenery tree_court


def chimneys(S, b, MT):
    if not b["chimney"]:
        return
    r = b["rects"][0]
    rd = ridge_of(r)
    hw = ((r[3] - r[2]) if rd == "x" else (r[1] - r[0])) / 2 + OVER
    top = zeave(b) + hw * SLOPE + 0.45
    rs = random.Random(b["seed"] + 5)
    if rd == "x":
        cx = r[0] + 0.5 if rs.random() < 0.5 else r[1] - 0.5
        cy = (r[2] + r[3]) / 2 + 0.3
    else:
        cy = r[2] + 0.5 if rs.random() < 0.5 else r[3] - 0.5
        cx = (r[0] + r[1]) / 2 - 0.3
    K.chimney(S, cx, cy, 0.5, 0.45, zeave(b) - 0.6, top, MT.pa, MT.pb, MT.tim)
    if b["kind"] == "tavern":
        K.chimney(S, (r[0] + r[1]) / 2 + 1.2, (r[2] + r[3]) / 2 + 0.3, 0.5, 0.45, zeave(b) - 0.6, top, MT.pa, MT.pb, MT.tim)


def dressing(S, b, MT, pools):
    """Show the trade outside (kit2_families furniture / dressing / signs, stamped)."""
    kind, face = b["kind"], b["front"]
    r = b["rects"][0]
    plane, u0, u1 = face_plane(r, face)
    fs = F.furn_scene
    ds = lambda fn, size=0.7, h=2.0: F.dress(fn, size, h)()
    if kind == "tavern":
        x0, x1, y0, y1 = b["porch"]
        for k, x in enumerate((x0 + 0.55, x1 - 0.55)):
            L = fs("bench")
            stamp(S, L, x, y0 + 0.45)
        stamp(S, fs("bench"), (x0 + x1) / 2, y0 - 0.9)
        stamp(S, ds(F.D_kegs), x0 + 0.55, y0 - 1.6)
        stamp(S, ds(F.D_barrels(3)), x1 - 0.5, y0 - 1.9)
        at_face(S, F.sign("tavern"), "-y", 2.0, b["rects"][2][0] + 0.25, z=0.25)
        at_face(S, F.ale_stake(), "-y", 2.0, b["rects"][1][1] - 0.25, z=0.2)
        pools.append(((x0 + x1) / 2, y0 - 0.3, 1.0))
    elif kind == "blacksmith":
        x0, x1, y0, y1 = b["leanto"]
        stamp(S, fs("quench_tub"), x1 + 0.4, y0 + 0.6)
        at_face(S, fs("tool_rack"), "-y", r[2], (r[0] + r[1]) / 2 + 0.6, d=0.42)
        at_face(S, F.sign("blacksmith"), face, plane, u0 + 0.3)
        stamp(S, ds(F.D_barrels(2)), r[0] + 0.5, r[2] - 0.5)
    elif kind == "shop":
        L = local(lambda L: LM.stall(L, 0.0, 0.0, LM.std(L)[b.get("awning", "red")], LM.std(L), b.get("goods", "red"), b["seed"]),
                  (-1.4, 1.4, -0.85, 0.75, 2.4))
        at_face(S, L, face, plane, (u0 + u1) / 2 + 0.9, d=1.35)
        at_face(S, ds(F.D_crates(3)), face, plane, u0 + 0.25, d=0.45)
        at_face(S, ds(F.D_sacks(3)), face, plane, u1 - 0.3, d=0.4)
    elif kind == "stables":
        at_face(S, fs("trough"), face, plane, u0 + 0.6, d=0.5)
        at_face(S, ds(F.D_hay_bales), face, plane, u1 - 0.5, d=0.55)
        stamp(S, fs("cart"), r[0] + 0.6, r[2] - 0.6)               # cart in the back yard (seen in view 0)
        stamp(S, ds(F.D_hay_bales), r[1] - 1.05, r[2] - 0.6)
        stamp(S, fs("hay"), r[1] - 0.35, r[2] - 0.45)
    elif kind == "carpenter":
        x = r[1] + 0.75
        stamp(S, ds(F.D_logs), x, r[2] + 0.55)
        stamp(S, ds(F.D_sawhorse), x, r[3] - 0.7)
        stamp(S, fs("timber_stack"), -8.0, -5.7)
        stamp(S, fs("chopping_block"), -6.2, -5.3)
        at_face(S, F.sign("carpenter"), face, plane, u1 - 0.3)
    elif kind == "alchemist":
        for u in np.arange(u0 + 0.55, u1 - 0.3, 1.05):
            at_face(S, ds(F.D_herbs, h=2.4), face, plane, u, z=0.42)
        at_face(S, ds(F.D_bottles), face, plane, (u0 + u1) / 2 + 0.75, d=0.25)
        at_face(S, F.sign("alchemist"), face, plane, u0 + 0.25, z=0.2)
        pools.append(world_pt(face, plane, (u0 + u1) / 2 + 0.75, 0.6) + (0.6,))
    elif kind == "manor":
        for x in (-2.4, 1.4):
            K.box(S, x - 0.33, x + 0.33, 7.0, 7.45, 0.0, 0.2, MT.pb, 0.06)
            K.blob(S, x, 7.22, 0.28, 0.3, 0.2, 0.18, MT.leaf, seed=int(x * 10) + 40, flowers=MT.fl, fprob=0.35)
    elif kind == "house":
        rs = random.Random(b["seed"] + 77)
        if rs.random() < 0.6:
            at_face(S, ds(F.D_barrels(1 + rs.randrange(2))), face, plane, u1 - 0.35, d=0.35)
        if rs.random() < 0.6:
            K.blob(S, *world_pt(face, plane, u0 + 0.25, 0.3), 0.25, 0.3, 0.28, 0.28, MT.leaf, seed=b["seed"],
                   flowers=MT.fl, fprob=0.25)


def square(S, MT):
    D = MT.D
    x0, x1, y0, y1 = SQUARE
    LM.cobbles(S, STREET[0], STREET[1], STREET[2], STREET[3], MT.cob, z=0.1, seed=3)
    LM.cobbles(S, x0, x1, y0, y1, MT.cob, z=0.1, seed=4)
    cx, cy = -0.5, 3.9
    s = S.sub(cx - 2.3, cx + 2.3, cy - 2.3, cy + 2.3, 0.0, 0.12)
    rad = np.hypot(s.X - cx, s.Y - cy)
    gap = (((s.X / 0.3) % 1) < 0.08) | (((s.Y / 0.3) % 1) < 0.08)
    S.put(s, (rad <= 2.1) & (rad > 1.45), np.where(gap, MT.pb, MT.pa), 0.05, jit=-gap.astype(np.float32) * 0.06)
    LM.fountain(S, cx, cy, S.m, D)
    for (sx, sy, col, goods, sd) in ((-3.0, 6.1, "ochre", "cloth", 9), (2.1, 6.1, "red", "red", 3)):
        stamp(S, local(lambda L, col=col, goods=goods, sd=sd: LM.stall(L, 0, 0, LM.std(L)[col], LM.std(L), goods, sd),
                       (-1.4, 1.4, -0.85, 0.75, 2.4)), sx, sy)
    stamp(S, F.dress(F.D_crates(2))(), 2.7, 2.2)
    stamp(S, F.furn_scene("notice_board") if "notice_board" in F.FURN else F.dress(F.D_sacks(2))(), -3.7, 2.2)
    # lanes between buildings: packed earth already; a few shrubs and grass tufts at plinths
    rs = random.Random(5)
    for b in PLAN:
        r = b["rects"][0]
        for _ in range(2):
            x = rs.uniform(r[0] + 0.2, r[1] - 0.2)
            y = r[2] - 0.12 if b["row"] == "S" else r[3] + 0.12
            K.blob(S, x, y, 0.08, 0.16, 0.12, 0.1, MT.leaf, seed=rs.randrange(99))


def ground(S, MT):
    x0, x1, y0, y1, _ = BOUNDS
    s = S.sub(x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, 0.0, 0.06)
    n = hsh(np.floor(s.X / 0.5) * 1.31 + np.floor(s.Y / 0.5) * 0.71, 3.0) * 0.6 + hsh(np.floor(s.X / 0.15), np.floor(s.Y / 0.15)) * 0.4
    grass = n > 0.62
    S.put(s, np.ones(s.shape, bool), np.where(grass, MT.leaf[1], MT.dirt), 0.1)


def build(seed):
    variety, looks = load_weights()
    bs = None
    for k in range(seed, seed + 400):
        bs = choose(variety, looks, k)
        if coverage(bs):
            seed = k
            break
    t0 = time.time()
    S = CAT.scene(*BOUNDS)
    MT = Mats(S)
    specs = []
    for b in bs:
        specs += roof_specs(b)
    K.roofs(S, specs)
    ground(S, MT)
    pools = []
    for b in bs:
        build_walls(S, b, MT, pools, random.Random(b["seed"]))
        build_extras(S, b, MT, pools)
    square(S, MT)
    K.paint_roofs(S)
    for b in bs:
        chimneys(S, b, MT)
        dressing(S, b, MT, pools)
    print(f"built street seed {seed}: voxels {S.count()} grid {S.n} build {time.time() - t0:.1f}s", flush=True)
    return S, bs, pools, seed, variety, looks


# ----------------------------------------------------------------------------------------------------
# Render
# ----------------------------------------------------------------------------------------------------
def frame_of(S, ws=WS):
    idx = np.where(S.occ.any((1, 2)))[0], np.where(S.occ.any((0, 2)))[0], np.where(S.occ.any((0, 1)))[0]
    lo = np.array([idx[0][0], idx[1][0], idx[2][0]]) * S.v + S.org
    hi = (np.array([idx[0][-1], idx[1][-1], idx[2][-1]]) + 1) * S.v + S.org
    sx, up = [], []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                sx.append(32 * (x + y))
                up.append(16 * (y - x) + 39.19 * z)
    sxc = (min(sx) + max(sx)) / 2
    Wp = int((max(sx) - min(sx)) * ws) + 24
    Hp = int((max(up) - min(up)) * ws) + 24
    base = int(-min(up) * ws) + 12
    return dict(Wp=Wp, Hp=Hp, base=base, sxc=sxc, ws=ws)


def proj(fr, x, y, z=0.0):
    ws = fr["ws"]
    return fr["Wp"] / 2 + (32 * (x + y) - fr["sxc"]) * ws, fr["Hp"] - fr["base"] - (16 * (y - x) + 39.19 * z) * ws


def setup(fr, samples):
    scene = C.reset()
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.filter_size = 0.6
    cam = C.camera(fr["Wp"], fr["Hp"], fr["base"], ss=1)
    big = max(fr["Wp"], fr["Hp"])
    cam.data.ortho_scale = big / (C.PX_PER_UNIT * fr["ws"])
    cam.data.shift_x = fr["sxc"] * fr["ws"] / big
    cam.data.shift_y = (fr["Hp"] / 2.0 - fr["base"]) / big
    return scene


def render_all(seed, samples):
    t0 = time.time()
    S, bs, pools, seed, variety, looks = build(seed)
    fr = frame_of(S)
    setup(fr, samples)
    t1 = time.time()
    ob = S.build_mesh("day", bpy)
    C.render(f"{OUT}/street_raw_day.png")
    print(f"saved street_raw_day {fr['Wp']}x{fr['Hp']} mesh+render {time.time() - t1:.1f}s", flush=True)
    bpy.data.objects.remove(ob)
    t1 = time.time()
    hold = S.build_mesh("hold", bpy, occ=S.occ & ~S.glow, ao=False)
    nt = hold.data.materials[0].node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    hn = nt.nodes.new("ShaderNodeHoldout")
    nt.links.new(hn.outputs[0], o.inputs["Surface"])
    gl = S.build_mesh("glow", bpy, occ=S.occ & S.glow, emit=0.0, ao=False, colour_fn=K.glow_colour_for(S))
    C.render(f"{OUT}/street_raw_glow.png")
    print(f"saved street_raw_glow glow voxels {int((S.occ & S.glow).sum())} {time.time() - t1:.1f}s", flush=True)
    bpy.data.objects.remove(hold)
    bpy.data.objects.remove(gl)
    # pools (ground light) in view 0
    Wp, Hp = fr["Wp"], fr["Hp"]
    yy, xx = np.mgrid[0:Hp, 0:Wp].astype(np.float32)
    pl = np.zeros((Hp, Wp), np.float32)
    for (px, py, r) in pools:
        cx, cy = proj(fr, px, py)
        rx, ry = r * 45.25 * WS, r * 22.6 * WS
        x0, x1 = int(max(cx - 3 * rx, 0)), int(min(cx + 3 * rx, Wp))
        y0, y1 = int(max(cy - 3 * ry, 0)), int(min(cy + 3 * ry, Hp))
        if x1 > x0 and y1 > y0:
            pl[y0:y1, x0:x1] += np.exp(-(((xx[y0:y1, x0:x1] - cx) / rx) ** 2 + ((yy[y0:y1, x0:x1] - cy) / ry) ** 2) * 1.6)
    po = np.zeros((Hp, Wp, 4), np.float32)
    po[..., 0], po[..., 1], po[..., 2], po[..., 3] = 1.0, 0.70, 0.32, np.clip(pl, 0, 1) * 0.38
    C.save_rgba(po, f"{OUT}/street_raw_pool.png")
    # view 2: the whole street turned 180 deg (light stays upper left): the south row's fronts
    meta = dict(frame=fr, seed=seed, labels=[], variety=variety, sources=SOURCE,
                buildings=[{k: b[k] for k in ("name", "label", "kind", "wall", "look", "sub", "roof", "storeys", "form", "dormer", "chimney",
                                              "jetty", "fbox", "ivy", "door_col", "shutters")} for b in bs])
    for b in bs:
        r = b["rects"][0]
        rd = ridge_of(r)
        hw = ((r[3] - r[2]) if rd == "x" else (r[1] - r[0])) / 2 + OVER
        meta["labels"].append((b["label"], (r[0] + r[1]) / 2, (r[2] + r[3]) / 2, zeave(b) + hw * SLOPE))
    t1 = time.time()
    F.rot_scene(S, 2)
    fr2 = frame_of(S)
    setup(fr2, samples)
    ob = S.build_mesh("day2", bpy)
    C.render(f"{OUT}/street_raw_view2.png")
    print(f"saved street_raw_view2 {fr2['Wp']}x{fr2['Hp']} {time.time() - t1:.1f}s", flush=True)
    bpy.data.objects.remove(ob)
    meta["frame2"] = fr2
    json.dump(meta, open(f"{OUT}/street_raw_meta.json", "w"), indent=1, default=float)
    print(f"Time render_all {time.time() - t0:.1f}s", flush=True)


# ----------------------------------------------------------------------------------------------------
# Compose
# ----------------------------------------------------------------------------------------------------
BG = (0.12, 0.11, 0.10)


def flat(img, bg=BG):
    o = np.zeros_like(img)
    a = img[..., 3:4]
    o[..., :3] = img[..., :3] * a + np.array(bg, np.float32) * (1 - a)
    o[..., 3] = 1.0
    return o


def crop(img, x, y, w, h, bg=BG):
    o = AM.blank(w, h, bg)
    H, W = img.shape[:2]
    sx0, sy0 = max(0, x), max(0, y)
    sx1, sy1 = min(W, x + w), min(H, y + h)
    o[sy0 - y:sy1 - y, sx0 - x:sx1 - x] = img[sy0:sy1, sx0:sx1]
    return o


def hero_sprite():
    sheet = C.load_rgba(os.path.join(ROOT, "assets", "rendered", "characters", "clothes.png"))
    head = C.load_rgba(os.path.join(ROOT, "assets", "rendered", "characters", "male_head1.png"))
    fr = lambda im: im[5 * 128:6 * 128, 0:128]
    a = fr(head)[..., 3:4]
    hero = fr(sheet).copy()
    hero[..., :3] = fr(head)[..., :3] * a + hero[..., :3] * (1 - a)
    hero[..., 3:4] = a + hero[..., 3:4] * (1 - a)
    n = int(round(128 * WS))
    idx = (np.arange(n) / WS).astype(int)
    return hero[idx][:, idx]


def label(img, s, x, y, sc=2):
    x = int(max(2, min(img.shape[1] - 6 * sc * len(s) - 2, x - 3 * sc * len(s))))
    y = int(max(2, min(img.shape[0] - 9 * sc, y)))
    img[y - 2:y + 7 * sc + 2, x - 3:x + 6 * sc * len(s) + 1, :3] *= 0.35
    AM.text(img, s, x, y, sc)


def compose():
    meta = json.load(open(f"{OUT}/street_raw_meta.json"))
    fr = meta["frame"]
    day = C.load_rgba(f"{OUT}/street_raw_day.png")
    glow = C.load_rgba(f"{OUT}/street_raw_glow.png")
    pool = C.load_rgba(f"{OUT}/street_raw_pool.png")
    v2 = C.load_rgba(f"{OUT}/street_raw_view2.png")
    nt = AM.night(day, glow, pool)
    # phone frame: 720x1280 at the default zoom, centred on the square
    cx, cy = proj(fr, -0.3, 2.6, 0.0)
    px, py = int(cx - 360), int(cy - 700)
    py = max(0, min(day.shape[0] - 1280, py))
    hero = hero_sprite()
    hx, hy = proj(fr, -2.6, 4.2, 0.12)       # hero on the square, west of the fountain (pasted on top)
    phone = flat(day)
    AM.paste(phone, hero, int(hx - 64 * WS), int(hy - 98 * WS))
    phone = crop(phone, px, py, 720, 1280)
    night = crop(flat(nt, (0.03, 0.035, 0.05)), px, py, 720, 1280, (0.03, 0.035, 0.05))
    C.save_rgba(phone, f"{OUT}/street_phone.png")
    C.save_rgba(night, f"{OUT}/street_night.png")
    ov = C.downsample(flat(day), 2)
    for (lab, x, y, z) in meta["labels"]:
        lx, ly = proj(fr, x, y, z)
        label(ov, lab, lx / 2, ly / 2 - 22)
    # phone frame outline on the overview
    x0, y0, x1, y1 = px // 2, py // 2, (px + 720) // 2, (py + 1280) // 2
    for (a, b, c, d) in ((x0, y0, x1, y0 + 2), (x0, y1 - 2, x1, y1), (x0, y0, x0 + 2, y1), (x1 - 2, y0, x1, y1)):
        ov[max(b, 0):min(d, ov.shape[0]), max(a, 0):min(c, ov.shape[1]), :3] = (0.95, 0.85, 0.3)
    C.save_rgba(ov, f"{OUT}/street_overview.png")
    vv = C.downsample(flat(v2), 2)
    fr2 = meta["frame2"]
    for (lab, x, y, z) in meta["labels"]:
        lx, ly = proj(fr2, -x, -y, z)                  # turned 180 deg about the origin
        label(vv, lab, lx / 2, ly / 2 - 22)
    C.save_rgba(vv, f"{OUT}/street_view2.png")
    gap, lab_h = 16, 26
    colw = max(ov.shape[1], vv.shape[1])
    W = gap + 720 + gap + 720 + gap + colw + gap
    H = max(lab_h + 1280, lab_h + ov.shape[0] + gap + lab_h + vv.shape[0]) + gap
    m = AM.blank(W, H, BG)
    AM.text(m, "PHONE 720X1280 DEFAULT ZOOM 1.5X - DAY", gap, 6, 2)
    AM.paste(m, phone, gap, lab_h)
    AM.text(m, "SAME VIEW AT NIGHT", 2 * gap + 720, 6, 2)
    AM.paste(m, night, 2 * gap + 720, lab_h)
    xc = 3 * gap + 1440
    AM.text(m, "OVERVIEW HALF SIZE - NORTH ROW FRONTS - YELLOW BOX PHONE VIEW", xc, 6, 2)
    AM.paste(m, ov, xc, lab_h)
    y2 = lab_h + ov.shape[0] + gap
    AM.text(m, "SECOND VIEW TURNED 180 - SOUTH ROW FRONTS - HALF SIZE", xc, y2 + 6, 2)
    AM.paste(m, vv, xc, y2 + lab_h)
    C.save_rgba(m, f"{OUT}/street_variety.png")
    print("saved street_variety", m.shape, flush=True)
    v1 = C.load_rgba(os.path.join(ROOT, "build", "mockups", "ingame", "district_v1_wide.png"))
    v1 = crop(v1, 0, 0, 720, 1280)
    m2 = AM.blank(720 * 2 + 3 * gap, 1280 + lab_h + gap, BG)
    AM.text(m2, "V1 IN GAME", gap, 6, 2)
    AM.paste(m2, v1, gap, lab_h)
    AM.text(m2, "V2 STREET MOCK-UP SAME PHONE FRAME", 2 * gap + 720, 6, 2)
    AM.paste(m2, phone, 2 * gap + 720, lab_h)
    C.save_rgba(m2, f"{OUT}/street_v1_vs_v2.png")
    print("saved street_v1_vs_v2", m2.shape, flush=True)


def phone_only(seed, samples, name="street_phone_catalog"):
    """Cheap check: view 0 day only, cropped to the same phone frame as street_phone.png."""
    t0 = time.time()
    S, bs, pools, seed, variety, looks = build(seed)
    fr = frame_of(S)
    setup(fr, samples)
    S.build_mesh("day", bpy)
    raw = os.path.join(bpy.app.tempdir or OUT, "_street_phone_raw.png")
    C.render(raw)
    day = C.load_rgba(raw)
    os.remove(raw)
    cx, cy = proj(fr, -0.3, 2.6, 0.0)
    px, py = int(cx - 360), int(cy - 700)
    py = max(0, min(day.shape[0] - 1280, py))
    hx, hy = proj(fr, -2.6, 4.2, 0.12)
    phone = flat(day)
    AM.paste(phone, hero_sprite(), int(hx - 64 * WS), int(hy - 98 * WS))
    C.save_rgba(crop(phone, px, py, 720, 1280), f"{OUT}/{name}.png")
    print(f"saved {name} frame {fr['Wp']}x{fr['Hp']} samples {samples} Time {time.time() - t0:.1f}s", flush=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opt = {a.split("=")[0].lstrip("-"): (a.split("=")[1] if "=" in a else "1") for a in argv}
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    if "plan" in opt or "dry" in opt:
        if "dry" in opt:
            S, bs, _p, seed, _v, _l = build(int(opt.get("seed", 1)))
        else:
            variety, looks = load_weights()
            seed = int(opt.get("seed", 1))
            for k in range(seed, seed + 400):
                bs = choose(variety, looks, k)
                if coverage(bs):
                    seed = k
                    break
        print("seed", seed, SOURCE, flush=True)
        for b in bs:
            print(b["name"], b["kind"], b["wall"], b["look"], b["sub"], b["roof"], b["storeys"], b["form"], "dormer" * b["dormer"],
                  "chimney" * b["chimney"], "jetty" * b["jetty"], "fbox" * b["fbox"], "ivy" * b["ivy"], b["door_col"], flush=True)
        return
    if "phone" in opt:
        phone_only(int(opt.get("seed", 1)), int(opt.get("samples", 8)))
        return
    if "compose" not in opt:
        render_all(int(opt.get("seed", 1)), int(opt.get("samples", 16)))
    compose()
    print(f"Time total {time.time() - t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
