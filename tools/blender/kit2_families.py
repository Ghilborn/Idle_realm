"""Kit v2 full catalogue (families A-N of docs/art/building_kit_v2.md), on the voxel library (kit2_pieces) and the
district wall / roof builders of kit2_catalog. CATALOG maps each game sheet name (the v1 names BuildingKit asks for,
plus walls_farm / roofs_farm / dressing / greenery) to a function returning [(id, builder, meta)].

  builder: () -> kit2_pieces.Scene in the piece's own frame (anchor = world origin, base z 0), or the string
           "=<other id>" for an alias that shares the other piece's sprite (same rect, own meta).
  Glow voxels (lit panes, fire, magic) are rendered by kit2_render into the separate overlay sheet <sheet>_glow
  (family M), with "<id>_glow" and, for lit windows / doors / fires, a soft "<id>_pool".

Frames (as v1): edge pieces L = along X facing -Y (lit), R = along Y facing +X; R is the L model turned 90 deg CCW
(never mirrored, light stays upper left). Furniture is built facing -Y (S) and turned CCW for E, N, W; multi-cell
pieces extend toward +X / +Y from the origin cell. Ids keep v1 names wherever the meaning is the same.
"""
import math
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import kit2_catalog as CAT  # noqa: E402
import kit2_landmarks as LM  # noqa: E402
import kit2_pieces as K  # noqa: E402

V = CAT.V
hsh = K.hsh
SETS = ("slum", "common", "wealthy", "civic", "castle", "farm")
SPANS = {"slum": (2, 3, 4), "common": (2, 3, 4), "wealthy": (2, 3, 4), "civic": (3, 4, 5), "castle": (3, 4, 5),
         "farm": (2, 3), "barn": (3, 4)}
HIP_SETS = ("wealthy", "civic")
VALLEY_SETS = ("slum", "common", "wealthy", "civic", "farm")
# castle halls: slate (civic slate) under the vermilion tower cones
CAT.DISTRICTS["castle_hall"] = dict(CAT.DISTRICTS["castle"], style="slate", roof_pal="civic", crenel=False)

RAW = dict(glass=CAT.GLASS, dglass=CAT.DGLASS, iron=CAT.IRON, wood=CAT.WOOD, woodd=LM.WOODD, red=LM.RED, blue=LM.BLUE,
           ochre=LM.OCHRE, cream=LM.CREAM, rope=LM.ROPE, water=LM.WATER, gold=LM.GOLD, section=CAT.SECTION,
           linen=("#e4d8bc", "#c8bc9e", "#a09478"), straw=("#e0bc62", "#c49c48", "#9a7a3a"),
           stone=("#aaa69c", "#8c887e", "#706c64"), dirt=("#8e6e4a", "#725638", "#5a462e"),
           coal=("#3c3836", "#2c2826", "#221e1e"), steel=("#b8bcc0", "#8e9298", "#6e7278"),
           green=("#5e8a4a", "#4a7038", "#3c5a2e"), purple=("#8a5aa8", "#6e4688", "#5a386e"),
           leather=("#8e5c38", "#704829", "#583822"), brick=("#b0583c", "#8e4430", "#703828"),
           clay=("#c08a5c", "#a07048", "#80583a"), rust=("#8a5236", "#6e402a", "#563222"),
           log=("#8a6a46", "#6e5236", "#56402a"), endgrain=("#d8b47a", "#bc985e", "#9a7a4a"))


def R(S, name):
    return S.rgb("f_" + name, RAW[name])


def P(S, d, slot, lift=0.0):
    return S.m(d, slot, lift)


def sc(x0, x1, y0, y1, z1):
    return CAT.scene(x0, x1, y0, y1, z1)


def ones(s):
    return np.ones(s.shape, bool)


def rot_scene(S, k):
    """Turn the voxel scene k x 90 deg CCW about the origin: (x, y) -> (-y, x). Exact on the voxel lattice."""
    for _ in range(k % 4):
        v = S.v
        nx, ny, _nz = S.n
        x0, y0 = float(S.org[0]), float(S.org[1])
        for a in ("occ", "mat", "jit", "glow"):
            setattr(S, a, np.ascontiguousarray(np.rot90(getattr(S, a), 1, axes=(0, 1))))
        S.org = np.array((-(y0 + ny * v), x0, 0.0), np.float32)
        S.n = S.occ.shape
        S.roofh = None
    return S


def turned(fn, k):
    return lambda: rot_scene(fn(), k)


FACE4 = {"S": 0, "E": 1, "N": 2, "W": 3}


def lr(prefix, fn, meta, ids=("L", "R")):
    """L/R pair of an edge (or edge-like) piece built facing -Y."""
    out = [(f"{prefix}_L", fn, dict(meta, facing="L"))]
    if "R" in ids:
        out.append((f"{prefix}_R", turned(fn, 1), dict(meta, facing="R")))
    return out


def four(prefix, fn, meta, faces=("S", "E", "N", "W")):
    return [(f"{prefix}_{f}", turned(fn, FACE4[f]), dict(meta, facing=f)) for f in faces]


def D(S):
    return LM.std(S)


# =====================================================================================================
# A. walls: extra kinds on top of kit2_catalog.wall (plain x3, window, door, interior, stub)
# =====================================================================================================
def _plane(face):
    return -CAT.W if face == "-y" else CAT.W


def _door_mask(U, Z, w, h, z0, arch):
    inner = (np.abs(U) <= w / 2) & (Z <= z0 + h) & (Z >= z0)
    if arch:
        r = w / 2
        top = z0 + h - r
        inner = (np.abs(U) <= r) & (Z >= z0) & ((Z <= top) | (np.hypot(U, Z - top) <= r))
    return inner


def wall_door_open(face):
    S = CAT.wall(face, "door")
    c, m, plane = CAT.CFG, CAT.mats(S), _plane(face)
    d = c["door"]
    s, U, Dd, Z = K.fsub(S, face, plane, -d["w"] / 2 - V, d["w"] / 2 + V, CAT.PL, CAT.PL + d["h"] + V, -2 * CAT.W - 2 * V, 0.02)
    inner = _door_mask(U, Z, d["w"], d["h"], CAT.PL, d.get("arch", False))
    S.erase(s, inner)
    back = inner & (Dd <= -2 * CAT.W) & (Dd > -2 * CAT.W - 2 * V)          # dark room behind; lit at night
    S.put(s, back, m["section"], 0.04, glow=back & (Z > CAT.PL + 2 * V))
    leaf = inner & (U < -d["w"] / 2 + 2.5 * V) & (Dd <= 0) & (Dd > -2 * CAT.W)  # leaf swung in, edge-on at the jamb
    S.put(s, leaf, R(S, "woodd"), 0.1)
    sill = inner & (Z < CAT.PL + V) & (Dd > -2 * CAT.W)
    S.put(s, sill, m["pb"], 0.06)
    return S


def wall_shop(face, opened):
    S = CAT.wall(face, "plain", variant=1)
    m, plane = CAT.mats(S), _plane(face)
    w, z0 = 0.76, CAT.PL + 0.42
    z1 = min(CAT.PL + 1.42, CAT.TOP - 0.2)
    s, U, Dd, Z = K.fsub(S, face, plane, -w / 2 - 3 * V, w / 2 + 3 * V, z0 - 3 * V, z1 + 3 * V, -2 * CAT.W - 2 * V, 0.45)
    op = (np.abs(U) <= w / 2) & (Z >= z0) & (Z <= z1)
    S.erase(s, op)
    ring = (np.abs(U) <= w / 2 + 3 * V) & ~op & (Dd > -V) & (Dd <= 2 * V)
    S.put(s, ring, m["tim"] if CAT.CFG["body"] != "stone" else m["pa"], 0.1)
    if opened:
        back = op & (Dd <= -2 * CAT.W) & (Dd > -2 * CAT.W - 2 * V)
        S.put(s, back, m["section"], 0.04, glow=back)
        cnt = (np.abs(U) <= w / 2 + 2 * V) & (Z >= z0 - 3 * V) & (Z < z0) & (Dd > -2 * CAT.W) & (Dd <= 0.24)
        S.put(s, cnt, R(S, "wood"), 0.1)
        gm = np.array([R(S, "red"), R(S, "ochre"), P(S, "shared", "foliage_2"), R(S, "cream"), R(S, "clay")])
        goods = (np.abs(U) <= w / 2 - V) & (Z >= z0) & (Z < z0 + (2 + (hsh(np.floor(U / 0.12)) * 3).astype(int)) * V) \
            & (Dd > 0.02) & (Dd <= 0.2) & (hsh(np.floor(U / 0.12) * 1.3) > 0.2)
        S.put(s, goods, gm[(hsh(np.floor(U / 0.12), 3) * 5).astype(int) % 5], 0.12)
        aw = (np.abs(U) <= w / 2 + 2 * V) & (Dd > 0) & (Dd <= 0.4) & (np.abs(Z - (z1 + 3 * V - Dd * 0.45)) <= V)
        S.put(s, aw, R(S, "woodd"), 0.12)
    else:
        pl = op & (Dd > -V) & (Dd <= V)
        S.put(s, pl, R(S, "woodd"), 0.14, jit=(hsh(np.floor(U / (3 * V))) - 0.5) * 0.16)
        S.put(s, pl & (np.abs(Z - (z0 + z1) / 2) < 1.2 * V), m["iron"], 0.04)
    return S


def wall_cart_door(face):
    S = CAT.wall(face, "plain", variant=1)
    m, plane = CAT.mats(S), _plane(face)
    w, h = 0.86, min(1.62, CAT.TOP - CAT.PL - 0.2)
    K.door(S, face, plane, 0.0, w, h, R(S, "woodd"), m["tim"] if CAT.CFG["body"] != "stone" else m["pa"], m["iron"], z0=CAT.PL)
    s, U, Dd, Z = K.fsub(S, face, plane, -V, V, CAT.PL, CAT.PL + h, -2 * V, 0.5 * V)
    S.put(s, (np.abs(U) < V) & S.occ[s.sl], m["section"], 0.0)
    return S


def wall_upper(face, kind):
    """Upper-storey piece: same wall without plinth or door, one storey tall (anchor at the storey's base z)."""
    name = [k for k, v in CAT.DISTRICTS.items() if v is CAT.CFG][0]
    base = CAT.CFG
    cfg = dict(base, pl=0, top=base["top"] - base["pl"])
    if base["body"] == "wealthy":
        cfg["body"] = "frame"
    if "win2" in cfg:
        cfg.pop("win2")
    cfg["win"] = dict(base["win"], zc=base["win"]["zc"] - base["pl"] * V * 0.5)
    CAT.DISTRICTS["_upper"] = cfg
    try:
        CAT.set_district("_upper")
        S = CAT.wall(face, kind)
    finally:
        CAT.set_district(name)
    return S


def jetty(face):
    S, plane, rect = CAT._edge_scene(face, 0.5, CAT.TOP + 0.3)
    m = CAT.mats(S)
    T = CAT.TOP
    s, U, Dd, Z = K.fsub(S, face, plane, -0.5 - CAT.EX, 0.5 + CAT.EX, T - 0.62, T + 0.08, -V, 0.36)
    beam = (Z >= T - 0.13) & (Dd > 0) & (Dd <= 0.28)
    joist = (Z >= T - 0.08) & (Dd > 0.28) & (Dd <= 0.34) & ((((U + 0.5) / 0.25) % 1) < 0.35)
    S.put(s, beam | joist, m["tim"], 0.1, jit=np.where(Z > T - 0.04, 0.05, -0.03) + (hsh(s.key) - 0.5) * 0.06)
    for uc in (-0.32, 0.32):
        cb = (np.abs(U - uc) <= 1.5 * V) & (Z < T - 0.13) & (Z > T - 0.62) & (Dd > 0) & (Dd <= (Z - (T - 0.62)) * 0.55)
        S.put(s, cb, m["tim"], 0.1)
    return S


def crenel(face):
    S, plane, rect = CAT._edge_scene(face, 0.2, 0.45)
    m = CAT.mats(S)
    s, U, Dd, Z = K.fsub(S, face, plane, -0.5 - CAT.EX, 0.5 + CAT.EX, 0.0, 0.36, -2 * CAT.W, 0.02)
    mer = ((((U + 0.5) / 0.5) % 1) < 0.56) | (Z < 0.07)
    bid = np.floor((U + 0.5) / 0.5)
    S.put(s, mer, np.where(hsh(bid, 3) > 0.5, m["pa"], m["pb"]), 0.08, jit=np.where(Z < 0.07, -0.04, 0.0))
    return S


def crenel_corner():
    S = sc(-0.2, 0.2, -0.2, 0.2, 0.45)
    m = CAT.mats(S)
    K.box(S, -CAT.W, CAT.W, -CAT.W, CAT.W, 0.0, 0.36, m["pa"], 0.08)
    return S


# --- N. porches, balconies, lean-tos ----------------------------------------------------------------------
def _cover_kw():
    kw = dict(CAT.CFG["roof_kw"])
    kw.pop("sag", None)
    if CAT.CFG["style"] in ("tile", "slate"):
        kw["tw"] = 0.25
    return kw


def porch_roof(face, zhigh=None, depth=0.95, posts=True):
    """Shed roof in front of a wall (edge piece, L built; R turned): high at the wall, posts at the outer edge."""
    zh = zhigh if zhigh is not None else CAT.TOP - 0.05
    zl = zh - depth * 0.55
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -CAT.W - depth - 0.05, CAT.W, zh + 0.4)
    m = CAT.mats(S)
    K.roofs(S, [K.shed(-0.5 - CAT.EX, 0.5 + CAT.EX, -CAT.W - depth, -CAT.W, zl, zh, high="+y", T=0.14,
                       style=CAT.CFG["style"], pal=CAT.CFG.get("roof_pal", CAT.PAL), seed=11, period=4, **_cover_kw())])
    if posts:
        for u in (-0.44,):
            K.box(S, u - 2 * V, u + 2 * V, -CAT.W - depth + 0.06 - 2 * V, -CAT.W - depth + 0.06 + 2 * V, 0.0, zl, m["tim"], 0.1)
    K.box(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -CAT.W - depth + 0.04, -CAT.W - depth + 0.1, zl - 0.12, zl - 0.02, m["tim"], 0.1)
    K.paint_roofs(S)
    return S


def porch_floor():
    S = sc(-0.5, 0.5, -0.5, 0.5, CAT.PL + 0.1)
    m = CAT.mats(S)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, max(CAT.PL - 3 * V, 0), max(CAT.PL, 2 * V))
    b = np.floor((s.X + 0.5) / 0.16)
    S.put(s, ones(s), np.where((((s.X + 0.5) / 0.16) % 1) < 0.18, m["tim"], R(S, "wood")), 0.1,
          jit=(hsh(b * 1.7) - 0.5) * 0.14)
    for x, y in ((-0.44, -0.44), (0.44, -0.44)):
        K.box(S, x - 2 * V, x + 2 * V, y - 2 * V, y + 2 * V, 0, max(CAT.PL - 3 * V, V), m["tim"], 0.1)
    return S


def porch_steps(face):
    S = sc(-0.5, 0.5, -CAT.W - 0.5, CAT.W, CAT.PL + 0.1)
    m = CAT.mats(S)
    n = max(1, int(round(CAT.PL / 0.12)))
    for k in range(n):
        z1 = CAT.PL * (n - k) / n
        y0 = -CAT.W - 0.14 * (k + 1)
        s = S.sub(-0.4, 0.4, y0, -CAT.W, 0, z1)
        bid = np.floor((s.X + 0.4) / 0.27) + k * 7
        S.put(s, ones(s), np.where(hsh(bid) > 0.5, m["pa"], m["pb"]), 0.08)
    return S


def balcony(face):
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -CAT.W - 0.5, CAT.W, CAT.TOP + 0.6)
    m = CAT.mats(S)
    T, y0 = CAT.TOP, -CAT.W - 0.45
    K.box(S, -0.46, 0.46, y0, -CAT.W, T - 3 * V, T, R(S, "wood"), 0.12)
    for u in (-0.36, 0.36):
        s = S.sub(u - 1.5 * V, u + 1.5 * V, y0, -CAT.W, T - 0.45, T - 3 * V)
        S.put(s, (-CAT.W - s.Y) <= (s.Z - (T - 0.45)) * 1.1, m["tim"], 0.1)
    for k in range(7):
        u = -0.42 + k * 0.14
        K.box(S, u - V, u + V, y0, y0 + 2 * V, T, T + 0.36, m["tim"], 0.1)
    K.box(S, -0.46, 0.46, y0, y0 + 2.5 * V, T + 0.36, T + 0.42, m["tim"], 0.1)
    for x0_ in (-0.46, 0.43):
        K.box(S, x0_, x0_ + 2 * V, y0, -CAT.W, T + 0.36, T + 0.42, m["tim"], 0.1)
    return S


def lean_post():
    S = sc(-0.15, 0.15, -0.15, 0.15, CAT.TOP)
    m = CAT.mats(S)
    K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, CAT.TOP * 0.62, m["tim"], 0.12)
    return S


def jetty_posts(face):
    """Slum deck on crooked posts in front of a wall."""
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -CAT.W - 0.7, CAT.W, 0.9)
    m = CAT.mats(S)
    K.box(S, -0.5, 0.5, -CAT.W - 0.62, -CAT.W, 0.52, 0.52 + 3 * V, R(S, "wood"), 0.14)
    for u, lean in ((-0.42, 0.05), (0.38, -0.04)):
        s = S.sub(-0.6, 0.6, -CAT.W - 0.66, -CAT.W - 0.4, 0.0, 0.52)
        S.put(s, (np.abs(s.X - u - lean * s.Z) <= 2 * V) & (np.abs(s.Y + CAT.W + 0.56) <= 2 * V), m["tim"], 0.12)
    return S


# --- street-variety pieces (owner-approved street mock-up, build/mockups/kit2/street_variety.png) -------------
SHOP_GOODS = {"slum": ("ochre", "linen"), "common": ("red", "ochre"), "wealthy": ("cream", "blue"), "farm": ("ochre", "straw")}


def shop_bay(face, goods=("red", "ochre")):
    """Open shop-front bay: plain wall with the opening, lit dark interior, counter, goods and the let-down flap
    (K.shop_bay, also used by the street mock-up)."""
    S = CAT.wall(face, "plain", variant=1)
    m = CAT.mats(S)
    z0 = CAT.PL + 0.55
    z1 = min(CAT.PL + 1.5, CAT.TOP - 0.2)
    K.shop_bay(S, face, _plane(face), 0.0, 0.76, z0, z1, m["section"], R(S, "wood"), R(S, "woodd"),
               [R(S, goods[0]), R(S, goods[1])], depth=2 * CAT.W)
    return S


def boarded(face, kind, upper=False):
    """Board-clad wall (slum set): the district wall with its plaster body re-laid as vertical boards."""
    S = wall_upper(face, kind) if upper else CAT.wall(face, kind)
    m = CAT.mats(S)
    s = K.whole(S)
    tgt = S.occ & np.isin(S.mat, [m["wall"], m["wall2"], m["crack"]])
    K.boards(S, s, tgt, CAT.PAL)
    return S


def jetty_joists(face):
    """Joist ends only (no beam or brackets), for a jetty whose upper wall already carries the bressumer."""
    S, plane, rect = CAT._edge_scene(face, 0.45, CAT.TOP + 0.1)
    K.joists(S, face, plane, -0.5, 0.5, CAT.TOP, 0.3, CAT.mats(S)["tim"], pitch=0.25)
    return S


def passage_arch(face):
    """Arched passage through a wall (courtyard gate): the opening with its voussoirs on both faces; place on both
    walls of a wing with passage_floor cells between (interior walls line the sides)."""
    S = CAT.wall(face, "plain", variant=1)
    m = CAT.mats(S)
    K.arch_passage(S, face, _plane(face), 0.0, 0.7, min(1.9, CAT.TOP - 0.3), 2 * CAT.W, m.get("quoin", m["pa"]),
                   ring=0.12)
    return S


def passage_floor():
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.2)
    LM.cobbles(S, -0.5, 0.5, -0.5, 0.5, [P(S, "shared", "cobble_1"), P(S, "shared", "cobble_2")], z=2 * V, seed=5)
    return S


def porch_long(n, depth=1.0):
    """Porch along a long facade, n tiles (L built along +X from the origin edge; R turned): district shed roof,
    a post at every tile joint, front beam, plank floor."""
    zh = CAT.TOP - 0.05
    zl = zh - depth * 0.5
    x0, x1 = -0.5 - CAT.EX, n - 0.5 + CAT.EX
    yf = -CAT.W - depth
    S = sc(x0, x1, yf - 0.1, CAT.W, zh + 0.45)
    m = CAT.mats(S)
    K.roofs(S, [K.shed(x0, x1, yf, -CAT.W, zl, zh, high="+y", T=0.14, style=CAT.CFG["style"],
                       pal=CAT.CFG.get("roof_pal", CAT.PAL), seed=11 + n, period=4, **_cover_kw())])
    for k in range(n + 1):
        u = min(max(-0.5 + k, -0.42), n - 0.58)
        K.box(S, u - 2 * V, u + 2 * V, yf + 0.06 - 2 * V, yf + 0.06 + 2 * V, 0.0, zl, m["tim"], 0.1)
    K.box(S, x0, x1, yf + 0.04, yf + 0.1, zl - 0.12, zl - 0.02, m["tim"], 0.1)
    s = S.sub(-0.5, n - 0.5, yf, -CAT.W, 0.0, max(CAT.PL - V, 3 * V))
    b = np.floor((s.X + 0.5) / 0.16)
    edge = s.Y < yf + 2 * V
    S.put(s, ones(s), np.where(((((s.X + 0.5) / 0.16) % 1) < 0.18) | edge, m["tim"], R(S, "wood")), 0.1,
          jit=(hsh(b * 1.7) - 0.5) * 0.14)
    K.paint_roofs(S)
    return S


def lean_to(n, forge=False, depth=1.4):
    """Lean-to against a side wall, n tiles long: shed roof below the eave, posts, trodden soot floor; the forge
    variant has the forge (lit coals), an anvil and a coal heap under it."""
    zh = CAT.TOP - 0.25
    zl = zh - depth * 0.32
    x0, x1 = -0.5 - CAT.EX, n - 0.5 + CAT.EX
    yf = -CAT.W - depth
    S = sc(x0, x1, yf - 0.15, CAT.W, max(zh + 0.45, 2.6))
    m = CAT.mats(S)
    K.roofs(S, [K.shed(x0, x1, yf, -CAT.W, zl, zh, high="+y", T=0.16, style=CAT.CFG["style"],
                       pal=CAT.CFG.get("roof_pal", CAT.PAL), seed=21 + n, period=4, **_cover_kw())])
    for u in (-0.42, (n - 1) / 2.0, n - 0.58):
        K.box(S, u - 0.07, u + 0.07, yf + 0.08 - 0.07, yf + 0.08 + 0.07, 0.0, zl, m["tim"], 0.1)
    K.box(S, x0, x1, yf + 0.02, yf + 0.15, zl - 0.12, zl, m["tim"], 0.1)
    s = S.sub(-0.5, n - 0.5, yf, -CAT.W, 0.0, 2 * V)
    S.put(s, ones(s), np.where(hsh(s.key, 4) > 0.6, R(S, "dirt"), R(S, "coal")), 0.2)
    K.paint_roofs(S)
    if forge:
        for fn, x, y in ((F_forge, 0.0, -CAT.W - 0.42), (F_anvil, min(1.05, n - 1.0), yf + 0.55),
                         (D_coal_heap, n - 1.0 if n > 2 else 1.0, -CAT.W - 0.45)):
            L = sc(-0.7, 0.7, -0.7, 0.7, 2.6)
            fn(L)
            K.stamp(S, L, x, y)
    return S


def awning_piece(n, col):
    """Striped awning over a shop bay, n tiles wide (L along +X from the origin edge), iron brackets at the ends
    and every tile joint."""
    S = sc(-0.6, n - 0.4, -CAT.W - 0.95, CAT.W, 2.45)
    d = D(S)
    yb, yf = -CAT.W + V, -CAT.W - 0.82
    LM.awning(S, -0.5, n - 0.5, yf, yb, 1.85, 2.2, d[col], d["cream"], d)
    for k in range(n + 1):
        x = min(max(-0.5 + k, -0.46), n - 0.54)
        s = S.sub(x - V, x + V, yf, yb, 1.83, 2.25)
        S.put(s, np.abs((s.Z - 1.86) - (s.Y - yf) * 0.43) < V, d["iron"], 0.04)
    return S


def lantern(post=False):
    """Wall lantern on an iron bracket (edge, out toward -Y) or the same lantern on a post (cell); the glass core
    glows at night."""
    S = sc(-0.25, 0.25, -0.55, 0.25, 2.5 if post else 2.3)
    d = D(S)
    iron, gl = d["iron"], P(S, "shared", "glow")
    cy = 0.0 if post else -0.4
    zb = 1.9 if post else 1.55
    if post:
        K.box(S, -0.06, 0.06, -0.06, 0.06, 0.0, zb, d["wood"], 0.1)
        K.box(S, -0.1, 0.1, -0.1, 0.1, 0.0, 0.12, d["wood"], 0.1)
    else:
        K.box(S, -V, V, -0.47, -CAT.W + V, zb + 0.42, zb + 0.42 + 2 * V, iron, 0.04)
        s = S.sub(-V, V, -0.3, -CAT.W + V, zb + 0.05, zb + 0.42)
        S.put(s, np.abs((s.Z - zb - 0.05) - (s.Y + 0.3) * 1.6) < 1.2 * V, iron, 0.04)
        K.box(S, -0.5 * V, 0.5 * V, cy - 0.5 * V, cy + 0.5 * V, zb + 0.32, zb + 0.43, iron, 0.02)
    a = 0.12 if post else 0.1                       # half width of the cage (post lanterns read from further off)
    K.box(S, -a - 0.01, a + 0.01, cy - a - 0.01, cy + a + 0.01, zb, zb + 0.04, iron, 0.04)
    s = S.sub(-a, a, cy - a, cy + a, zb + 0.04, zb + 0.3)
    cage = (np.abs(s.X) > a - 1.5 * V) & (np.abs(s.Y - cy) > a - 1.5 * V)
    S.put(s, cage, iron, 0.04)
    core = S.sub(-a + 0.03, a - 0.03, cy - a + 0.03, cy + a - 0.03, zb + 0.05, zb + 0.29)
    S.put(core, ones(core), gl, 0.04, glow=True)
    s = S.sub(-a - 0.03, a + 0.03, cy - a - 0.03, cy + a + 0.03, zb + 0.3, zb + 0.4)
    S.put(s, np.maximum(np.abs(s.X), np.abs(s.Y - cy)) <= a + 0.03 - (s.Z - zb - 0.3) * 1.2, iron, 0.04)
    return S


# =====================================================================================================
# walls_<set>
# =====================================================================================================
def walls_sheet(dname, cfgname=None):
    cfgname = cfgname or dname
    W_ = lambda fn, *a, **k: (lambda: CAT._with(cfgname, fn, *a, **k))  # noqa: E731
    P_ = []
    for f, face in (("L", "-y"), ("R", "+x")):
        e = {"kind": "edge", "facing": f}
        P_ += [(f"wall_plain_{f}", W_(CAT.wall, face, "plain"), e),
               (f"wall_plain2_{f}", W_(CAT.wall, face, "plain", variant=1), dict(e, variant=1)),
               (f"wall_plain3_{f}", W_(CAT.wall, face, "plain", variant=2), dict(e, variant=2)),
               (f"wall_window_{f}", W_(CAT.wall, face, "window"), dict(e, lit=True)),
               (f"wall_door_closed_{f}", W_(CAT.wall, face, "door"), dict(e, lit=True)),
               (f"wall_door_open_{f}", W_(wall_door_open, face), dict(e, lit=True)),
               (f"shop_open_{f}", W_(wall_shop, face, True), dict(e, lit=True)),
               (f"shop_closed_{f}", W_(wall_shop, face, False), e),
               (f"cart_door_{f}", W_(wall_cart_door, face), e),
               (f"upper_plain_{f}", W_(wall_upper, face, "plain"), dict(e, storey=1)),
               (f"upper_window_{f}", W_(wall_upper, face, "window"), dict(e, storey=1, lit=True)),
               (f"jetty_{f}", W_(jetty, face), e),
               (f"interior_plain_{f}", W_(CAT.wall, face, "plain", "int"), e),
               (f"interior_window_{f}", W_(CAT.wall, face, "window", "int"), e),
               (f"interior_door_{f}", W_(CAT.wall, face, "door", "int"), e),
               (f"stub_plain_{f}", W_(CAT.wall, face, "plain", "stub"), dict(e, cutaway=True)),
               (f"stub_window_{f}", W_(CAT.wall, face, "window", "stub"), dict(e, cutaway=True)),
               (f"stub_door_{f}", W_(CAT.wall, face, "door", "stub"), dict(e, cutaway=True)),
               (f"plinth_{f}", W_(CAT.plinth_edge, face), e)]
    P_.append(("post_outer", W_(CAT.post, "v"), {"kind": "vertex"}))
    P_ += [(n, "=post_outer", {"kind": "vertex"}) for n in ("post_inner", "post_t")]
    for dn, (dx, dy) in {"pp": (1, 1), "np": (-1, 1), "pn": (1, -1), "nn": (-1, -1)}.items():
        P_.append((f"post_{dn}", "=post_outer", {"kind": "vertex", "walls": [dx, dy]}))
    P_.append(("plinth_corner", W_(CAT.plinth_corner), {"kind": "vertex"}))
    if dname == "slum":
        P_ += [("base_L", "=plinth_L", {"kind": "edge", "facing": "L"}), ("base_R", "=plinth_R", {"kind": "edge", "facing": "R"}),
               ("base_corner", "=plinth_corner", {"kind": "vertex"})]
        P_ += lr("jetty_posts", W_(jetty_posts, "-y"), {"kind": "edge"})
    if dname in ("castle",):
        P_ += lr("crenel", W_(crenel, "-y"), {"kind": "edge"})
        P_.append(("crenel_corner", W_(crenel_corner), {"kind": "vertex"}))
    if dname in ("civic", "castle"):
        P_ += [(f"buttress_{f}", W_(CAT.buttress, face), {"kind": "edge", "facing": f}) for f, face in (("L", "-y"), ("R", "+x"))]
    # N: porches, balconies, lean-tos
    P_.append(("porch_floor", W_(porch_floor), {"kind": "cell"}))
    P_ += lr("porch_roof", W_(porch_roof, "-y"), {"kind": "edge"})
    P_ += lr("porch_steps", W_(porch_steps, "-y"), {"kind": "edge"})
    if dname in ("slum", "common", "wealthy"):
        P_ += lr("balcony", W_(balcony, "-y"), {"kind": "edge", "z_base_px": 0, "note": "deck at one storey up"})
    if dname in ("slum", "common", "farm"):
        P_ += lr("lean_roof", W_(porch_roof, "-y", CAT.DISTRICTS[cfgname]["top"] * V * 0.62 + 0.3, 1.0), {"kind": "edge"})
        P_.append(("lean_post", W_(lean_post), {"kind": "vertex"}))
    # street-variety pieces (owner-approved street mock-up)
    if dname in ("slum", "common", "wealthy", "farm"):
        P_ += lr("shop_bay", W_(shop_bay, "-y", SHOP_GOODS[dname]), {"kind": "edge", "lit": True, "note": "open bay: counter, goods, flap"})
        for n in (2, 3, 4):
            P_ += lr(f"porch_long{n}", W_(porch_long, n), {"kind": "edge", "span": n, "extends": "+X (L) / +Y (R) from the origin edge"})
        P_ += lr("jetty_joists", W_(jetty_joists, "-y"), {"kind": "edge", "z_note": "joist tops at the storey top"})
    if dname in ("slum", "common", "wealthy", "farm", "civic"):
        for n in (2, 3):
            P_ += lr(f"lean_to{n}", W_(lean_to, n), {"kind": "edge", "span": n, "extends": "+X (L) / +Y (R)"})
            P_ += lr(f"lean_to{n}_forge", W_(lean_to, n, True), {"kind": "edge", "span": n, "fire": "forge", "lit": True,
                                                                  "extends": "+X (L) / +Y (R)"})
    if dname in ("common", "wealthy", "civic", "castle"):
        P_ += lr("passage_arch", W_(passage_arch, "-y"), {"kind": "edge", "note": "both walls of a wing + passage_floor"})
        P_.append(("passage_floor", W_(passage_floor), {"kind": "cell"}))
    if dname == "slum":  # board-clad variants of the slum wall set
        for f, face in (("L", "-y"), ("R", "+x")):
            e = {"kind": "edge", "facing": f}
            P_ += [(f"boards_plain_{f}", W_(boarded, face, "plain"), e),
                   (f"boards_window_{f}", W_(boarded, face, "window"), dict(e, lit=True)),
                   (f"boards_door_{f}", W_(boarded, face, "door"), dict(e, lit=True)),
                   (f"upper_boards_{f}", W_(boarded, face, "plain", True), dict(e, storey=1)),
                   (f"upper_boards_window_{f}", W_(boarded, face, "window", True), dict(e, storey=1, lit=True))]
    if dname == "farm":  # barn walls on the same sheet (prefix barn_), as the G4 farm sheet
        for f, face in (("L", "-y"), ("R", "+x")):
            e = {"kind": "edge", "facing": f}
            B_ = lambda fn, *a, **k: (lambda: CAT._with("barn", fn, *a, **k))  # noqa: E731
            P_ += [(f"barn_wall_plain_{f}", B_(CAT.wall, face, "plain"), e),
                   (f"barn_wall_plain2_{f}", B_(CAT.wall, face, "plain", variant=1), e),
                   (f"barn_wall_window_{f}", B_(CAT.wall, face, "window"), dict(e, lit=True)),
                   (f"barn_wall_door_closed_{f}", B_(CAT.wall, face, "door"), e),
                   (f"barn_cart_door_{f}", B_(wall_cart_door, face), e),
                   (f"barn_plinth_{f}", B_(CAT.plinth_edge, face), e)]
        P_.append(("barn_post_outer", lambda: CAT._with("barn", CAT.post, "v"), {"kind": "vertex"}))
    return P_


# =====================================================================================================
# B. roofs_<set>
# =====================================================================================================
def chimney_piece(var):
    """Chimney stack anchored on the cell centre at base z 0 (the game lifts it to the roof)."""
    hgt = (CAT.ZEAVE + 1.9 * CAT.SLOPE * 0.6, CAT.ZEAVE + 1.9 * CAT.SLOPE * 0.75, CAT.ZEAVE + 1.9 * CAT.SLOPE * 0.5)[var]
    S = sc(-0.3, 0.3, -0.3, 0.3, hgt + 0.3)
    m = CAT.mats(S)
    stone = R(S, "brick") if var == 1 else m["pa"]
    w = (0.36, 0.4, 0.32)[var]
    K.chimney(S, 0.0, 0.0, w, w * 0.8, CAT.ZEAVE, hgt, stone, m["pb"], R(S, "coal"))
    if var == 2:  # clay pot on top
        K.cyl(S, 0.0, 0.0, 0.07, hgt + 3 * V, hgt + 0.2, R(S, "clay"))
    return S


def belfry():
    """Civic belfry on a framed square base with louvres, open stage with bell, slate spire."""
    S = sc(-0.75, 0.75, -0.75, 0.75, 4.2)
    d = D(S)
    m = CAT.mats(S)
    tim = S.m("common", "timber")
    z0, a = 0.0, 0.42
    K.stone_block(S, -a, a, -a, a, z0, z0 + 0.5, m["wall"], m["wall2"], rowh=0.18, blockw=0.4, seed=9)
    K.box(S, -a - 0.04, a + 0.04, -a - 0.04, a + 0.04, 0.46, 0.55, m["pb"], 0.05)
    K.box(S, -a + 0.04, a - 0.04, -a + 0.04, a - 0.04, 0.55, 1.3, d["dark"], 0.0)
    for face, plane in (("-y", -a), ("+x", a), ("+y", a), ("-x", -a)):
        s, U, Dd, Z = K.fsub(S, face, plane, -a, a, 0.55, 1.3, -2 * V, 2 * V)
        post = (np.abs(np.abs(U) - a) < 2 * V) | (np.abs(U) < 1.2 * V)
        rail = (np.abs(Z - 0.58) < 1.5 * V) | (np.abs(Z - 1.27) < 1.5 * V)
        S.put(s, (post | rail) & (Dd > -2 * V) & (Dd <= V), tim, 0.1)
        lz = ((Z - 0.62) / 0.09) % 1
        S.put(s, ~post & ~rail & (lz < 0.55) & (Dd > -1.5 * V) & (Dd <= V * (1 - 2 * lz)) & (Z > 0.61) & (Z < 1.24), tim, 0.12)
    for px_ in (-a + 0.08, a - 0.08):
        for py_ in (-a + 0.08, a - 0.08):
            K.stone_block(S, px_ - 0.08, px_ + 0.08, py_ - 0.08, py_ + 0.08, 1.3, 2.1, m["wall"], m["wall2"], rowh=0.18, blockw=0.4, seed=10)
    K.box(S, -a - 0.04, a + 0.04, -a - 0.04, a + 0.04, 1.27, 1.33, m["pa"], 0.05)
    K.box(S, -a + 0.14, a - 0.14, -a + 0.14, a - 0.14, 1.33, 2.05, d["dark"], 0.0)
    K.cyl(S, 0, 0, 0.13, 1.45, 1.92, d["gold"], rfn=lambda Z: 0.05 + 0.1 * np.clip((1.92 - Z) / 0.45, 0, 1))
    K.box(S, -a - 0.06, a + 0.06, -a - 0.06, a + 0.06, 2.05, 2.25, m["pa"], 0.05)
    K.roofs(S, [K.cone(0, 0, 0.62, 2.25, 1.7, T=0.14, style="slate", pal="civic", seed=6)])
    K.paint_roofs(S)
    K.box(S, -0.02, 0.02, -0.02, 0.02, 3.9, 4.15, d["iron"], 0.02)
    return S


def tower_cap_small():
    S = sc(-1.3, 1.3, -1.3, 1.3, 4.6)
    K.roofs(S, [K.cone(0, 0, 1.15, 2.6, 1.9, T=0.2, style="tile", pal="castle", seed=4)])
    K.paint_roofs(S)
    d = D(S)
    K.box(S, -0.03, 0.03, -0.03, 0.03, 4.45, 4.55, d["iron"])
    return S


def roofs_sheet(dname):
    cfg = "castle_hall" if dname == "castle" else dname
    P_ = []
    Rf = lambda *a, **k: (lambda: CAT._with(cfg, CAT.roof_piece, *a, **k))  # noqa: E731
    for span in SPANS[dname]:
        for ridge in ("y", "x"):
            nm = f"{ridge}{span}"
            meta = {"kind": "roof_slice", "ridge": ridge, "span": span, "eave_z": 0}
            for part in ("mid", "near", "far"):
                P_.append((f"roof_{nm}_{part}", Rf(part, ridge, span=span), dict(meta, part=part)))
            P_.append((f"roof_{nm}_mid2", Rf("mid", ridge, var=1, span=span), dict(meta, part="mid", variant=1)))
            if dname in HIP_SETS:
                for part in ("near", "far"):
                    P_.append((f"hip_{nm}_{part}", Rf("hip" + part, ridge, span=span),
                               dict(meta, kind="hip_end", part=part, anchor_note="on the ridge at the cut line")))
    if dname in VALLEY_SETS:
        for r in range(4):
            P_.append((f"roof_valley_{r}", Rf("valley", rot=r), {"kind": "roof_valley", "cells": [3, 3], "view": r, "span": 3}))
            P_.append((f"roof_inner_{r}", Rf("inner", rot=r), {"kind": "roof_inner_corner", "view": r, "span": 3}))
    if dname in ("common", "wealthy"):
        P_.append(("roof_y3_dormer", Rf("mid", "y", dormer=1), {"kind": "roof_slice", "ridge": "y", "span": 3, "part": "mid", "dormer": True}))
        P_.append(("roof_x3_dormer", Rf("mid", "x", dormer=-1), {"kind": "roof_slice", "ridge": "x", "span": 3, "part": "mid", "dormer": True}))
    if dname in ("slum", "common", "wealthy", "farm"):
        for k, nm in enumerate(("chimney", "chimney2", "chimney3")):
            P_.append((nm, (lambda k=k: CAT._with(cfg, chimney_piece, k)), {"kind": "cell"}))
    if dname == "slum":
        P_ += lr("mono_shingle", lambda: CAT._with("slum", porch_roof, "-y", 1.5, 1.0, False), {"kind": "cell"})
        P_ += [("mono_metal_L", "=mono_shingle_L", {"kind": "cell", "facing": "L"}),
               ("mono_metal_R", "=mono_shingle_R", {"kind": "cell", "facing": "R"})]
    if dname == "civic":
        P_.append(("belfry", lambda: CAT._with("civic", belfry), {"kind": "cell"}))
    if dname == "castle":
        P_ += [("roof_flat", lambda: CAT._with("castle", CAT.roof_flat), {"kind": "cell"}),
               ("tower_cap_3", lambda: CAT._with("castle", CAT.tower_cap), {"kind": "cell", "cells": [3, 3]}),
               ("tower_cap_2", lambda: CAT._with("castle", tower_cap_small), {"kind": "cell", "cells": [2, 2]})]
    if dname == "farm":  # barn thatch on the same sheet
        Rb = lambda *a, **k: (lambda: CAT._with("barn", CAT.roof_piece, *a, **k))  # noqa: E731
        for span in SPANS["barn"]:
            for ridge in ("y", "x"):
                meta = {"kind": "roof_slice", "ridge": ridge, "span": span, "eave_z": 0}
                for part in ("mid", "near", "far"):
                    P_.append((f"barn_roof_{ridge}{span}_{part}", Rb(part, ridge, span=span), dict(meta, part=part)))
                P_.append((f"barn_roof_{ridge}{span}_mid2", Rb("mid", ridge, var=1, span=span), dict(meta, part="mid", variant=1)))
    return P_


# =====================================================================================================
# C, D, H. terrain: floors, stairs, ladders, trapdoors, cliffs, ramps, outdoor steps
# =====================================================================================================
LEVEL = 32 / 39.19          # one height level (32 px) in units
STOREY = 84 / 39.19         # one storey (84 px) in units
FLOORS = ("earth", "rushes", "rough_planks", "planks", "flagstone", "ashlar", "checker", "castle_pavers", "cobble", "tile")


def floor_piece(kind, var):
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.2)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, 0.0, 2 * V)
    sd = 3 + var * 17
    X, Y = s.X, s.Y
    if kind in ("planks", "rough_planks"):
        bw = 0.16 if kind == "planks" else 0.22
        b = np.floor((X + 0.5) / bw)
        cut = np.floor((Y + 0.5 + hsh(b, sd) * 1.0) / 1.0)
        joint = (((X + 0.5) / bw) % 1) < (0.12 if kind == "planks" else 0.16)
        mat = R(S, "wood") if kind == "planks" else R(S, "log")
        S.put(s, ones(s), np.where(joint, R(S, "woodd"), mat), 0.08,
              jit=(hsh(b * 1.7 + cut, sd) - 0.5) * (0.14 if kind == "planks" else 0.24) - joint * 0.05)
    elif kind in ("flagstone", "ashlar", "castle_pavers", "checker", "tile", "cobble"):
        szx = {"flagstone": 0.33, "ashlar": 0.5, "castle_pavers": 0.25, "checker": 0.25, "tile": 0.2, "cobble": 0.14}[kind]
        row = np.floor((Y + 0.5) / szx)
        off = (row % 2) * szx / 2 if kind in ("flagstone", "castle_pavers", "cobble") else 0
        col = np.floor((X + 0.5 + off) / szx)
        gap = ((((X + 0.5 + off) / szx) % 1) < 0.12) | ((((Y + 0.5) / szx) % 1) < 0.12)
        hv = hsh(col * 1.7 + row * 3.1, sd)
        if kind == "checker":
            mm = np.where((col + row) % 2 == 0, R(S, "cream"), R(S, "coal"))
        elif kind == "tile":
            mm = np.where(hv > 0.5, R(S, "clay"), R(S, "brick"))
        elif kind == "cobble":
            mm = np.where(hv > 0.5, P(S, "shared", "cobble_1"), P(S, "shared", "cobble_2"))
        elif kind == "castle_pavers":
            mm = np.where(hv > 0.5, P(S, "castle", "plinth_light"), P(S, "castle", "plinth_dark"))
        elif kind == "ashlar":
            mm = np.where(hv > 0.5, P(S, "civic", "plinth_light"), P(S, "civic", "wall"))
        else:
            mm = np.where(hv > 0.5, R(S, "stone"), P(S, "common", "plinth_dark"))
        S.put(s, ones(s), np.where(gap, P(S, "common", "plinth_dark"), mm), 0.07, jit=(hv - 0.5) * 0.16 - gap * 0.08)
    else:  # earth / rushes
        nz = hsh(np.floor(X / 0.09) * 1.3 + np.floor(Y / 0.09) * 2.9, sd)
        S.put(s, ones(s), R(S, "dirt"), 0.1, jit=(nz - 0.5) * 0.16)
        if kind == "rushes":
            r = S.sub(-0.5, 0.5, -0.5, 0.5, 2 * V, 3 * V)
            st = (hsh(np.floor((r.X + r.Y * 0.4) / V), np.floor(r.Y / 0.12) + sd) > 0.45)
            S.put(r, st, R(S, "straw"), 0.14)
    return S


def stairs_piece(mat, part):
    """Interior straight stair cell (one third of a storey), climbing toward +Y; front (low end) at -Y."""
    rise = STOREY / 3
    S = sc(-0.5, 0.5, -0.5, 0.5, rise + 0.1)
    stone = mat == "stone"
    for k in range(4):
        z1 = rise * (k + 1) / 4
        y0 = -0.5 + k * 0.25
        s = S.sub(-0.42, 0.42, y0, 0.5, 0, z1)
        if stone:
            bid = np.floor((s.X + 0.42) / 0.28) + k * 5
            S.put(s, ones(s), np.where(hsh(bid, 1 + "bmt".index(part[0])) > 0.5, P(S, "civic", "plinth_light"),
                                       P(S, "civic", "plinth_dark")), 0.08)
        else:
            S.put(s, ones(s), np.where(s.Z > z1 - V, R(S, "wood"), R(S, "woodd")), 0.1)
    if not stone:
        for x in (-0.44, 0.44):
            s = S.sub(x - 1.5 * V, x + 1.5 * V, -0.5, 0.5, 0, rise + 0.08)
            S.put(s, (s.Z <= (s.Y + 0.5) * rise + 0.08), R(S, "woodd"), 0.1)
    return S


def ramp_piece(mat, stepped):
    S = sc(-0.5, 0.5, -0.5, 0.5, LEVEL + 0.1)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, 0, LEVEL)
    f = (s.Y + 0.5)
    top = (np.floor(f / 0.25) + 1) * 0.25 * LEVEL if stepped else f * LEVEL + V
    if mat in ("cobble", "stone"):
        cx, cy = np.floor((s.X + 0.5) / 0.14), np.floor((s.Y + 0.5) / 0.14)
        hv = hsh(cx * 1.9, cy * 0.77)
        mm = np.where(hv > 0.5, P(S, "shared", "cobble_1"), P(S, "shared", "cobble_2"))
        if stepped:
            mm = np.where(hsh(np.floor((s.X + 0.5) / 0.3), np.floor(f / 0.25)) > 0.5, R(S, "stone"), P(S, "civic", "plinth_dark"))
    elif mat == "timber":
        mm = np.where(((s.X + 0.5) / 0.2 % 1) < 0.12, R(S, "woodd"), R(S, "wood"))
        hv = hsh(np.floor((s.X + 0.5) / 0.2))
    else:
        hv = hsh(np.floor(s.X / 0.09) * 1.3 + np.floor(s.Y / 0.09) * 2.9)
        mm = R(S, "dirt")
    S.put(s, s.Z <= top, mm, 0.08, jit=(hv - 0.5) * 0.14)
    return S


def ladder():
    S = sc(-0.4, 0.4, -0.25, 0.05, STOREY + 0.2)
    for x in (-0.2, 0.2):
        K.box(S, x - 1.5 * V, x + 1.5 * V, -0.18, -0.12, 0, STOREY + 0.1, R(S, "wood"), 0.1)
    for k in range(9):
        z = 0.2 + k * 0.24
        K.box(S, -0.2, 0.2, -0.17, -0.13, z, z + V, R(S, "woodd"), 0.1)
    return S


def trapdoor(opened):
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.8)
    K.box(S, -0.36, 0.36, -0.36, 0.36, 0, V, R(S, "woodd"), 0.08)
    if opened:
        K.box(S, -0.32, 0.32, -0.32, 0.32, 0, V, R(S, "section"), 0.02)
        K.box(S, -0.32, 0.32, 0.3, 0.34, V, 0.66, R(S, "wood"), 0.12)
    else:
        s = S.sub(-0.32, 0.32, -0.32, 0.32, 0, 2 * V)
        S.put(s, ones(s), np.where(((s.X + 0.32) / 0.16 % 1) < 0.15, R(S, "woodd"), R(S, "wood")), 0.1)
        K.box(S, -0.26, 0.26, -0.04, 0.04, 2 * V, 3 * V, R(S, "iron"), 0.03)
    return S


CLIFF = {"earth": 0.07, "rock": 0.1, "retaining": 0.0}


def _cliff_paint(S, s, solid, kind, U, Z):
    if kind == "retaining":
        row = np.floor(Z / 0.17)
        bid = np.floor((U + (row % 2) * 0.17) / 0.34) + row * 7
        mm = np.where(hsh(bid, 3) > 0.5, P(S, "common", "plinth_light"), P(S, "common", "plinth_dark"))
        mort = ((Z / 0.17) % 1 < 0.18) | (((U + (row % 2) * 0.17) / 0.34) % 1 < 0.08)
        mm = np.where(mort | (Z > LEVEL - 2 * V), P(S, "common", "plinth_dark"), mm)
        S.put(s, solid, mm, 0.08, jit=(hsh(bid, 4) - 0.5) * 0.14 - mort * 0.06)
    elif kind == "rock":
        bid = np.floor(U / 0.23 + np.floor(Z / 0.2) * 0.37) + np.floor(Z / 0.2) * 11
        S.put(s, solid, np.where(hsh(bid, 2) > 0.5, R(S, "stone"), P(S, "castle", "plinth_dark")), 0.1,
              jit=(hsh(bid, 5) - 0.5) * 0.2)
    else:
        strata = np.floor(Z / 0.12)
        S.put(s, solid, np.where(hsh(strata, 2) > 0.6, R(S, "clay"), R(S, "dirt")), 0.12,
              jit=(hsh(strata * 1.3 + np.floor(U / 0.1)) - 0.5) * 0.14)
        S.put(s, solid & (Z > LEVEL - 2.5 * V), P(S, "shared", "foliage_2"), 0.14)


def cliff_face(kind):
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.15, 0.3, LEVEL + 0.1)
    s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.15, 0.3, 0, LEVEL)
    bulge = CLIFF[kind] * hsh(np.floor(s.X / 0.14) * 1.1 + np.floor(s.Z / 0.14) * 2.3, 4)
    _cliff_paint(S, s, s.Y >= -bulge, kind, s.X, s.Z)
    return S


def cliff_corner(kind, outer):
    S = sc(-0.4, 0.4, -0.4, 0.4, LEVEL + 0.1)
    s = S.sub(-0.35, 0.35, -0.35, 0.35, 0, LEVEL)
    b = CLIFF[kind] * hsh(np.floor((s.X + s.Y) / 0.14) * 1.1 + np.floor(s.Z / 0.14) * 2.3, 6)
    solid = ((s.Y >= -b) & (s.X <= b)) if outer else ((s.Y >= -b) | (s.X <= b))
    _cliff_paint(S, s, solid, kind, s.X - s.Y, s.Z)
    return S


def cliff_lip():
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.2, 0.25, 0.2)
    s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.2, 0.25, 0, 0.12)
    tuft = hsh(np.floor(s.X / V), 3) * 0.12
    m = (s.Y >= -0.06 - tuft) & (s.Z < 2 * V + (s.Y > -0.02) * V)
    S.put(s, m, np.array([P(S, "shared", "foliage_1"), P(S, "shared", "foliage_2"), P(S, "shared", "foliage_3")])[
        (hsh(s.key, 2) * 3).astype(int) % 3], 0.14)
    return S


def terrain_sheet():
    P_ = []
    for k in FLOORS:
        for var in (1, 2):
            P_.append((f"floor_{k}_{var}", (lambda k=k, var=var: floor_piece(k, var)), {"kind": "cell"}))
    for mat in ("stone", "wood"):
        for i, part in enumerate(("bottom", "mid", "top")):
            P_ += four(f"stairs_{mat}_{part}", (lambda mat=mat, part=part: stairs_piece(mat, part)),
                       {"kind": "cell", "climb": "toward +Y (away from the front)", "z_base_px": 28 * i})
    for mat in ("cobble", "dirt"):
        P_ += four(f"ramp_{mat}", (lambda mat=mat: ramp_piece(mat, False)),
                   {"kind": "cell", "climb": "up toward +Y of the facing (front is the low end)"})
    for mat in ("stone", "timber"):
        P_ += four(f"steps_{mat}", (lambda mat=mat: ramp_piece(mat, True)),
                   {"kind": "cell", "climb": "up toward +Y of the facing (front is the low end)"})
    P_ += lr("ladder", ladder, {"kind": "edge"})
    P_ += [("trapdoor_closed", lambda: trapdoor(False), {"kind": "cell"}), ("trapdoor_open", lambda: trapdoor(True), {"kind": "cell"})]
    for kind in ("earth", "rock", "retaining"):
        P_ += lr(f"cliff_{kind}", (lambda kind=kind: cliff_face(kind)), {"kind": "edge", "height_px": 32})
        P_.append((f"cliff_{kind}_outer", (lambda kind=kind: cliff_corner(kind, True)), {"kind": "vertex", "height_px": 32}))
        P_.append((f"cliff_{kind}_inner", (lambda kind=kind: cliff_corner(kind, False)), {"kind": "vertex", "height_px": 32}))
    P_ += lr("cliff_earth_lip", cliff_lip, {"kind": "edge", "z_base_px": 32})
    return P_


# =====================================================================================================
# I. fort: town wall, castle curtain, towers, gates
# =====================================================================================================
TOWN_H, CASTLE_H = 104 / 39.19, 168 / 39.19


def _wallmats(S, castle):
    p = "castle" if castle else "common"
    return P(S, p, "wall" if castle else "plinth_light"), P(S, p, "plinth_dark")


def wall_run(castle, face_kind):
    """Wall run per tile (cell piece; L = along X, outer face toward -Y). face_kind: outer_plain / outer_loop / inner_plain."""
    H = CASTLE_H if castle else TOWN_H
    t = 0.3
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -t - 0.1, t + 0.1, H + 0.5)
    a, b = _wallmats(S, castle)
    K.stone_block(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -t, t, 0, H, a, b, rowh=0.17 if castle else 0.15,
                  blockw=0.36 if castle else 0.26, seed=3 if castle else 7)
    if face_kind == "inner_plain":
        LM.merlons(S, -0.5 - CAT.EX, 0.5 + CAT.EX, t - 0.14, t, H, 0.3, a, b, "x", pitch=0.5, duty=0.55)
        K.box(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -t - 0.08, -t, H - 0.12, H, b, 0.06)   # wall-walk ledge
    else:
        LM.merlons(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -t, -t + 0.14, H, 0.36, a, b, "x", pitch=0.5, duty=0.55)
        K.plinth(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -t - 0.06, t, 0.3, a, b, b, seed=2, bw=0.3)
    if face_kind == "outer_loop":
        s, U, Dd, Z = K.fsub(S, "-y", -t, -0.06, 0.06, H * 0.45, H * 0.45 + 0.55, -0.2, 0.01)
        S.put(s, S.occ[s.sl], R(S, "section"), 0.0)
    return S


def wall_corner(castle):
    H = CASTLE_H if castle else TOWN_H
    S = sc(-0.45, 0.45, -0.45, 0.45, H + 0.5)
    a, b = _wallmats(S, castle)
    K.stone_block(S, -0.3, 0.3, -0.3, 0.3, 0, H, a, b, rowh=0.17, blockw=0.3, seed=5)
    LM.merlons(S, -0.3, 0.3, -0.3, -0.16, H, 0.36, a, b, "x", pitch=0.5, duty=0.55)
    LM.merlons(S, 0.16, 0.3, -0.3, 0.3, H, 0.36, a, b, "y", pitch=0.5, duty=0.55)
    return S


def wall_stairs(castle):
    H = CASTLE_H if castle else TOWN_H
    S = sc(-0.5, 0.5, -0.5, 0.0, H + 0.1)
    a, b = _wallmats(S, castle)
    s = S.sub(-0.5, 0.5, -0.45, -0.05, 0, H)
    st = np.floor((s.X + 0.5) / 0.125)
    S.put(s, s.Z <= (st + 1) * 0.125 * H, np.where(hsh(st, np.floor(s.Z / 0.17)) > 0.5, a, b), 0.08)
    return S


def tower(castle, part):
    """Round tower storey (base / mid / top / cap), centred on its footprint (anchor = footprint centre)."""
    r = 1.3 if castle else 0.85
    St = STOREY
    S = sc(-r - 0.4, r + 0.4, -r - 0.4, r + 0.4, St + (2.6 if part == "cap" else 1.9 if part == "top" else 0.1))
    S.roofh = np.full(S.n[:2], -np.inf, np.float32)
    a, b = _wallmats(S, castle)
    pal = "castle" if castle else "common"
    pa, pb = P(S, pal, "plinth_light"), P(S, pal, "plinth_dark")
    d = D(S)
    if part == "cap":
        h = (r + 0.25) * 1.9
        K.roofs(S, [K.cone(0, 0, r + 0.25, 0.0, h, T=0.2, style="tile", pal=pal, seed=3)])
        K.paint_roofs(S)
        K.box(S, -0.03, 0.03, -0.03, 0.03, h - 0.1, h + 0.35, d["iron"])
        return S
    LM.round_tower(S, 0, 0, r, 0.0 if part == "base" else -0.5, St, a, b, pa, pb, seed=4, rows=0.17)
    for ang in (-math.pi / 2 - 0.5, -0.2):
        LM.slit(S, 0, 0, r, St * 0.35, ang, 0.5, d["dark"])
    if part == "top":
        s = S.sub(-r - 0.3, r + 0.3, -r - 0.3, r + 0.3, St, St + 0.42)
        rad = np.hypot(s.X, s.Y)
        ang = np.arctan2(s.Y, s.X)
        mer = ((ang + math.pi) / (2 * math.pi) * max(8, int(r * 9)) % 1) < 0.55
        S.put(s, (rad <= r + 0.17) & (rad > r - 0.05) & mer, pa, 0.08)
        if castle:
            LM.flag(S, 0.0, 0.0, St, St + 1.6, P(S, "castle", "accent"), d["iron"])
    return S


def _arch(U, Z, w, h):
    r = w / 2
    top = h - r
    return (np.abs(U) <= r) & (Z >= 0) & ((Z <= top) | (np.hypot(U, Z - top) <= r))


def gate_block(castle):
    """Gate passage block, 2 cells along X (origin cell + the next), outer face toward -Y, arch over the passage."""
    H = (CASTLE_H if castle else TOWN_H) + 0.6
    w, h = (1.3, 2.3) if castle else (1.15, 1.95)
    S = sc(-0.5 - CAT.EX, 1.5 + CAT.EX, -0.55, 0.55, H + 0.5)
    a, b = _wallmats(S, castle)
    K.stone_block(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.45, 0.45, 0, H, a, b, rowh=0.17, blockw=0.32, seed=8)
    LM.merlons(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.45, -0.31, H, 0.36, a, b, "x", pitch=0.5, duty=0.55)
    s = S.sub(-0.5, 1.5, -0.55, 0.55, 0, h + 0.3)
    op = _arch(s.X - 0.5, s.Z, w, h)
    S.erase(s, op)
    S.put(s, op & (s.Y > 0.4) & (s.Y < 0.45), R(S, "section"), 0.02)
    ring = _arch(s.X - 0.5, s.Z, w + 0.3, h + 0.15) & ~op & (s.Y < -0.38)
    S.put(s, ring, P(S, "castle" if castle else "civic", "plinth_light"), 0.08)
    d = D(S)
    LM.banner(S, "-y", -0.45, 0.5, H - 0.1, 0.4, 1.0, d["red"] if castle else d["blue"], d["iron"], trim=d["gold"], emblem=d["gold"])
    return S


def gate_leaves(castle, opened):
    w, h = (1.3, 2.3) if castle else (1.15, 1.95)
    S = sc(-0.5, 1.5, -0.3, 0.3, h + 0.1)
    s = S.sub(-0.5, 1.5, -0.2, 0.2, 0, h)
    U = s.X - 0.5
    ar = _arch(U, s.Z, w, h)
    if opened:  # leaves folded back against the passage sides, edge-on
        m = ar & (np.abs(np.abs(U) - (w / 2 - 2 * V)) < 2 * V)
    else:
        m = ar & (np.abs(s.Y) <= V)
    S.put(s, m, R(S, "woodd"), 0.14, jit=(hsh(np.floor(U / (3 * V))) - 0.5) * 0.16)
    S.put(s, m & ((np.abs(s.Z - h * 0.25) < 1.3 * V) | (np.abs(s.Z - h * 0.7) < 1.3 * V)), R(S, "iron"), 0.04)
    return S


def portcullis(castle, up):
    w, h = (1.3, 2.3) if castle else (1.15, 1.95)
    S = sc(-0.5, 1.5, -0.2, 0.2, h + 0.1)
    s = S.sub(-0.5, 1.5, -V, V, 0, h)
    U = s.X - 0.5
    ar = _arch(U, s.Z, w, h)
    m = ar & ((((U + w / 2) / 0.14) % 1 < 0.3) | ((s.Z / 0.2) % 1 < 0.22))
    if up:
        m = (m & (s.Z > h - 0.3)) | (ar & (s.Z > h - 0.42) & (s.Z <= h - 0.3) & (((U + w / 2) / 0.14) % 1 < 0.3))
    S.put(s, m, R(S, "iron"), 0.06)
    return S


def machicolation(castle):
    S = sc(-0.5 - CAT.EX, 1.5 + CAT.EX, -0.5, 0.1, 0.9)
    a, b = _wallmats(S, castle)
    for k in range(5):
        u = -0.4 + k * 0.45
        s = S.sub(u - 0.07, u + 0.07, -0.42, 0.0, 0.0, 0.35)
        S.put(s, (-s.Y) <= s.Z * 1.2 + 0.02, b, 0.08)
    K.stone_block(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.45, -0.25, 0.35, 0.55, a, b, rowh=0.2, blockw=0.3)
    LM.merlons(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.45, -0.3, 0.55, 0.3, a, b, "x", pitch=0.5, duty=0.55)
    return S


def water_gate():
    S = sc(-0.5 - CAT.EX, 1.5 + CAT.EX, -0.55, 0.55, TOWN_H + 0.5)
    a, b = _wallmats(S, False)
    K.stone_block(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.4, 0.4, 0, TOWN_H, a, b, rowh=0.15, blockw=0.26, seed=7)
    LM.merlons(S, -0.5 - CAT.EX, 1.5 + CAT.EX, -0.4, -0.26, TOWN_H, 0.36, a, b, "x", pitch=0.5, duty=0.55)
    s = S.sub(-0.5, 1.5, -0.55, 0.55, 0, 1.4)
    op = _arch(s.X - 0.5, s.Z + 0.4, 1.4, 1.6)
    S.erase(s, op)
    gr = op & (np.abs(s.Y + 0.1) < V) & ((((s.X - 0.5 + 0.7) / 0.14) % 1 < 0.3) | ((s.Z / 0.2) % 1 < 0.22))
    S.put(s, gr, R(S, "iron"), 0.06)
    S.put(s, op & (s.Z < 2 * V), R(S, "water"), 0.05)
    return S


def fort_sheet():
    P_ = []
    for castle, pre in ((False, "town"), (True, "castle")):
        Hpx = 168 if castle else 104
        for fk in ("outer_plain", "outer_loop", "inner_plain"):
            P_ += lr(f"{pre}_wall_{fk}", (lambda c=castle, fk=fk: wall_run(c, fk)), {"kind": "cell", "height_px": Hpx})
        P_.append((f"{pre}_wall_corner", (lambda c=castle: wall_corner(c)), {"kind": "cell", "height_px": Hpx}))
        P_ += lr(f"{pre}_wall_stairs", (lambda c=castle: wall_stairs(c)), {"kind": "cell"})
        n = 3 if castle else 2
        for part in ("base", "mid", "top", "cap"):
            meta = {"kind": "cell", "cells": [n, n], "anchor_at": "footprint centre"}
            if part != "cap":
                meta["storey_px"] = 84
            P_.append((f"{pre}_tower_{part}", (lambda c=castle, p=part: tower(c, p)), meta))
        P_ += lr(f"{pre}_gate", (lambda c=castle: gate_block(c)), {"kind": "cell", "cells": [2, 1]})
        for st in ("closed", "open"):
            P_ += lr(f"{pre}_gate_leaves_{st}", (lambda c=castle, st=st: gate_leaves(c, st == "open")), {"kind": "edge", "cells": [2, 1]})
        for st in ("down", "up"):
            P_ += lr(f"{pre}_portcullis_{st}", (lambda c=castle, st=st: portcullis(c, st == "up")), {"kind": "edge", "cells": [2, 1]})
        P_ += lr(f"{pre}_machicolation", (lambda c=castle: machicolation(c)), {"kind": "edge", "cells": [2, 1], "z_base_px": Hpx})
    P_ += lr("water_gate", water_gate, {"kind": "cell", "cells": [2, 1]})
    return P_


# =====================================================================================================
# J. docks, farm, special
# =====================================================================================================
def plank_slab(S, x0, x1, y0, y1, z0, z1, along="x", bw=0.16, seed=1):
    s = S.sub(x0, x1, y0, y1, z0, z1)
    u = (s.Y - y0) if along == "x" else (s.X - x0)
    b = np.floor(u / bw)
    joint = ((u / bw) % 1) < 0.15
    S.put(s, ones(s), np.where(joint, R(S, "woodd"), R(S, "wood")), 0.1, jit=(hsh(b * 1.7, seed) - 0.5) * 0.16 - joint * 0.05)


def barn_door(opened):
    """Barn double door on a 2-cell edge (origin edge + the next along X), facing -Y."""
    h, w = 1.9, 1.6
    S = sc(-0.5, 1.5, -0.6, 0.2, h + 0.3)
    m_t = P(S, "village", "timber")
    K.box(S, 0.5 - w / 2 - 3 * V, 0.5 + w / 2 + 3 * V, -0.12, 0.0, h, h + 3 * V, m_t, 0.1)
    for x in (0.5 - w / 2 - 1.5 * V, 0.5 + w / 2 + 1.5 * V):
        K.box(S, x - 1.5 * V, x + 1.5 * V, -0.12, 0.0, 0, h, m_t, 0.1)
    leaves = [(0.5 - w / 2, 0.5), (0.5, 0.5 + w / 2)]
    for k, (a, b) in enumerate(leaves):
        if opened:  # swung out toward the viewer, edge-on, against the jambs
            x = a if k == 0 else b
            s = S.sub(x - V, x + V, -w / 2, 0.0, 0, h - 0.05)
        else:
            s = S.sub(a, b, -0.08, -0.04, 0, h - 0.05)
        S.put(s, ones(s), P(S, "village", "fence"), 0.14, jit=(hsh(np.floor((s.X + s.Y) / (3 * V))) - 0.5) * 0.14)
        if not opened:
            zz = s.Z
            u = (s.X - a) / (b - a)
            br = np.abs((zz - 0.2) / (h - 0.4) - (u if k == 0 else 1 - u)) < 0.06
            S.put(s, br & (zz > 0.15) & (zz < h - 0.2), m_t, 0.1)
    if opened:
        K.box(S, 0.5 - w / 2, 0.5 + w / 2, 0.0, 0.15, 0, h - 0.05, R(S, "section"), 0.02, glow=None)
    return S


def crane():
    S = sc(-0.5, 1.5, -0.6, 0.6, 3.3)
    t = P(S, "common", "timber")
    K.box(S, -0.1, 0.1, -0.1, 0.1, 0, 3.0, t, 0.1)
    s = S.sub(-0.1, 1.4, -0.06, 0.06, 2.4, 3.1)
    S.put(s, np.abs(s.Z - (3.0 - (s.X + 0.1) * 0.15)) < 0.07, t, 0.1)
    s = S.sub(0.05, 0.8, -0.04, 0.04, 2.2, 2.95)
    S.put(s, np.abs((s.X - 0.05) - (s.Z - 2.2)) < 0.05, t, 0.1)
    K.box(S, 1.27, 1.29, -0.01, 0.01, 1.2, 2.85, R(S, "rope"), 0.04)
    K.box(S, 1.22, 1.34, -0.05, 0.05, 1.1, 1.22, R(S, "iron"), 0.04)
    K.box(S, -0.35, 0.35, -0.35, 0.35, 0, 0.12, R(S, "stone"), 0.08)
    return S


def hoist_beam():
    S = sc(-0.3, 0.3, -1.0, 0.1, 0.8)
    t = P(S, "common", "timber")
    K.box(S, -0.06, 0.06, -0.9, 0.05, 0.4, 0.52, t, 0.1)
    s = S.sub(-0.04, 0.04, -0.6, 0.0, 0.0, 0.42)
    S.put(s, np.abs(-s.Y - (0.42 - s.Z) * 1.4) < 0.05, t, 0.1)
    K.cyl(S, 0, -0.82, 0.07, 0.28, 0.4, R(S, "iron"))
    K.box(S, -0.01, 0.01, -0.83, -0.81, 0.0, 0.3, R(S, "rope"), 0.04)
    return S


def mooring_post():
    S = sc(-0.3, 0.3, -0.3, 0.3, 0.8)
    K.cyl(S, 0, 0, 0.12, 0, 0.55, R(S, "log"), rfn=lambda Z: 0.12 + 0.03 * (Z > 0.48))
    s = S.sub(-0.2, 0.2, -0.2, 0.2, 0.25, 0.33)
    r = np.hypot(s.X, s.Y)
    S.put(s, (r <= 0.15) & (r > 0.1), R(S, "rope"), 0.06)
    return S


def pier_deck(var):
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.45)
    plank_slab(S, -0.5, 0.5, -0.5, 0.5, 0.28, 0.36, along="x", seed=var * 5)
    for x in (-0.38, 0.38):
        for y in ((-0.38, 0.38) if var == 1 else (0.0,)):
            K.cyl(S, x, y, 0.07, 0.0, 0.28, R(S, "log"))
    return S


def pile_edge():
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.15, 0.1, 0.5)
    for x in (-0.33, 0.0, 0.33):
        K.cyl(S, x, -0.05, 0.08, 0.0, 0.4, R(S, "log"))
    K.box(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -0.14, -0.08, 0.24, 0.32, R(S, "woodd"), 0.1)
    return S


def pit_rail():
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.1, 0.1, 1.2)
    for z in (0.45, 0.9):
        K.box(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -V, V, z, z + 2 * V, R(S, "wood"), 0.1)
    K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, 1.0, R(S, "woodd"), 0.1)
    return S


def pit_post():
    S = sc(-0.15, 0.15, -0.15, 0.15, 1.2)
    K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, 1.05, R(S, "woodd"), 0.1)
    return S


def quay_face():
    S = cliff_face("retaining")
    s = S.sub(-0.6, 0.6, -0.1, 0.3, LEVEL - 2 * V, LEVEL)
    S.put(s, S.occ[s.sl], P(S, "civic", "plinth_light"), 0.06)
    return S


def windmill_body():
    S = sc(-1.4, 1.4, -1.4, 1.4, 5.0)
    S.roofh = np.full(S.n[:2], -np.inf, np.float32)
    s = S.sub(-1.2, 1.2, -1.2, 1.2, 0, 3.4)
    rr = 0.95 - 0.25 * s.Z / 3.4
    rad = np.hypot(s.X, s.Y)
    row = np.floor(s.Z / 0.16)
    S.put(s, rad <= rr, np.where(hsh(np.floor(np.arctan2(s.Y, s.X) * 4) + row * 7) > 0.5, P(S, "village", "wall"),
                                 P(S, "village", "wall", -0.05)), 0.06)
    K.door(S, "-y", -0.92, 0.0, 0.5, 1.0, P(S, "village", "fence"), P(S, "village", "timber"), R(S, "iron"))
    K.window(S, "-y", -0.8, 0.0, 2.2, 0.3, 0.4, P(S, "village", "timber"), R(S, "glass"))
    K.roofs(S, [K.cone(0, 0, 0.85, 3.35, 1.3, T=0.22, style="thatch", pal="village", seed=2, thatch_pal="village",
                       thatch_slots=("thatch_weathered", "thatch_dark", "thatch_pale"), warm_slot="thatch_warm", round=0.18)])
    K.paint_roofs(S)
    K.box(S, -0.1, 0.1, -1.0, -0.6, 3.75, 3.95, P(S, "village", "timber"), 0.1)
    return S


def windmill_sails(frame):
    """4 lattice sails in the -Y plane in front of the cap, turned frame x 11.25 deg (8 frames = a quarter turn)."""
    S = sc(-2.2, 2.2, -1.1, -0.95, 6.3)
    cz, L = 3.85, 2.1
    s = S.sub(-2.2, 2.2, -1.06, -1.0, 1.6, 6.1)
    X, Z = s.X, s.Z - cz
    ang = math.radians(frame * 11.25)
    m = np.zeros(s.shape, bool)
    lat = np.zeros(s.shape, bool)
    for k in range(4):
        a = ang + k * math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        along = X * ca + Z * sa
        acr = -X * sa + Z * ca
        stock = (np.abs(acr) < 0.04) & (along > 0) & (along < L)
        sail = (acr > 0.05) & (acr < 0.42) & (along > 0.4) & (along < L)
        grid = sail & (((along / 0.18) % 1 < 0.25) | ((acr / 0.12) % 1 < 0.3))
        m |= stock | grid
        lat |= sail & ~grid
    S.put(s, m, P(S, "village", "timber"), 0.08)
    S.put(s, lat & (s.Y > -1.03), R(S, "linen"), 0.08)
    K.cyl(S, 0, -1.02, 0.08, 0, 0.0, R(S, "iron"))
    return S


def crop_row(kind, seed=1):
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.9)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, 0, V)
    S.put(s, ones(s), R(S, "dirt"), 0.1)
    for k in range(3):
        y = -0.33 + k * 0.33
        for j in range(5 if kind != "veg" else 3):
            x = -0.4 + j * (0.2 if kind != "veg" else 0.4)
            if kind == "wheat":
                s = S.sub(x - 0.06, x + 0.06, y - 0.06, y + 0.06, V, 0.55)
                S.put(s, hsh(s.key, seed + j) > 0.5, P(S, "village", "wheat"), 0.14)
            elif kind == "corn":
                K.box(S, x - V, x + V, y - V, y + V, V, 0.8, P(S, "shared", "foliage_2"), 0.1)
                K.blob(S, x, y, 0.5, 0.1, 0.1, 0.18, [P(S, "shared", "foliage_1"), P(S, "shared", "foliage_3")], seed=seed + j)
                K.box(S, x + 0.02, x + 0.06, y - 0.02, y + 0.02, 0.45, 0.6, P(S, "village", "wheat"), 0.08)
            else:
                K.blob(S, x, y, 0.12, 0.13, 0.13, 0.1, [P(S, "shared", "foliage_1"), P(S, "shared", "foliage_2")], seed=seed + j * 3)
    return S


def scarecrow():
    S = sc(-0.5, 0.5, -0.3, 0.3, 1.9)
    K.box(S, -V, V, -V, V, 0, 1.7, R(S, "woodd"), 0.1)
    K.box(S, -0.42, 0.42, -V, V, 1.25, 1.31, R(S, "woodd"), 0.1)
    K.box(S, -0.16, 0.16, -0.08, 0.08, 0.8, 1.35, R(S, "red"), 0.12)
    K.blob(S, 0, 0, 1.48, 0.11, 0.11, 0.12, [R(S, "linen")], seed=2, rough=0.1)
    K.box(S, -0.17, 0.17, -0.17, 0.17, 1.58, 1.62, R(S, "straw"), 0.1)
    K.box(S, -0.1, 0.1, -0.1, 0.1, 1.62, 1.75, R(S, "straw"), 0.1)
    for x in (-0.44, 0.44):
        K.blob(S, x, 0, 1.28, 0.05, 0.05, 0.08, [R(S, "straw")], seed=4)
    return S


def docks_farm_sheet():
    P_ = []
    for st in ("closed", "open"):
        P_ += lr(f"barn_door_{st}", (lambda st=st: barn_door(st == "open")), {"kind": "edge", "cells": [2, 1]})
    P_ += lr("crane", crane, {"kind": "cell"})
    P_ += lr("hoist_beam", hoist_beam, {"kind": "edge", "z_base_px": 168})
    P_.append(("mooring_post", mooring_post, {"kind": "cell"}))
    P_ += [(f"pier_deck_{v}", (lambda v=v: pier_deck(v)), {"kind": "cell"}) for v in (1, 2)]
    P_ += lr("pile_edge", pile_edge, {"kind": "edge"})
    P_ += lr("pit_rail", pit_rail, {"kind": "edge"})
    P_.append(("pit_rail_post", pit_post, {"kind": "vertex"}))
    P_ += lr("quay_edge", quay_face, {"kind": "edge", "drop_px": 32})
    P_.append(("quay_corner_outer", lambda: cliff_corner("retaining", True), {"kind": "vertex"}))
    P_.append(("quay_corner_inner", lambda: cliff_corner("retaining", False), {"kind": "vertex"}))
    P_.append(("windmill", windmill_body, {"kind": "cell", "cells": [2, 2], "anim": "windmill_sails", "anchor_at": "footprint centre"}))
    P_ += [(f"windmill_sails_{k}", (lambda k=k: windmill_sails(k)), {"kind": "fx", "frame": k, "frames": 8}) for k in range(8)]
    P_ += [(f"crop_{k}", (lambda k=k: crop_row(k)), {"kind": "cell"}) for k in ("wheat", "corn", "veg")]
    P_.append(("scarecrow", scarecrow, {"kind": "cell"}))
    return P_


# =====================================================================================================
# F. furniture (68 tags; front toward -Y, back toward +Y; multi-cell toward +X / +Y)
# =====================================================================================================
SYMMETRIC = {"barrel", "keg", "sack", "bucket", "cauldron", "hay", "stone_pile", "ore_bin", "crate", "quench_tub",
             "anvil", "chopping_block", "candle_stand", "training_dummy"}
CELLS = {"bed": (1, 2), "sickbed": (1, 2), "bunk": (1, 2), "straw_bed": (1, 2), "table": (2, 1), "pew": (2, 1),
         "bar_counter": (2, 1), "counter": (2, 1), "stall": (2, 1), "couch": (2, 1), "carpet": (1, 2),
         "cart": (2, 1), "workbench": (2, 1), "timber_stack": (2, 1)}
FIRE = {"hearth": "small", "oven": "small", "kiln": "small", "forge": "big", "smelter": "big"}


def legs4(S, x0, x1, y0, y1, h, mat, t=1.5):
    for x in (x0 + t * V, x1 - t * V):
        for y in (y0 + t * V, y1 - t * V):
            K.box(S, x - t * V, x + t * V, y - t * V, y + t * V, 0, h, mat, 0.08)


def table_top(S, x0, x1, y0, y1, h, mat=None, legs=True):
    mat = R(S, "wood") if mat is None else mat
    K.box(S, x0, x1, y0, y1, h - 2 * V, h, mat, 0.1)
    if legs:
        legs4(S, x0, x1, y0, y1, h - 2 * V, R(S, "woodd"))


def flame(S, cx, cy, z0, r, h, seed=0, frame=0):
    s = S.sub(cx - r, cx + r, cy - r, cy + r, z0, z0 + h)
    rad = np.hypot(s.X - cx, s.Y - cy)
    f = (s.Z - z0) / h
    wob = 0.25 * np.sin(f * 7 + frame * 1.05 + seed) * r
    lim = r * (1 - f) ** 0.8 * (0.75 + 0.25 * hsh(np.floor(s.X / 0.06) + frame * 3.1, np.floor(s.Y / 0.06) + seed))
    m = np.hypot(s.X - cx - wob, s.Y - cy) <= lim
    col = np.where(f < 0.35, P(S, "shared", "glow"), P(S, "shared", "fire"))
    S.put(s, m, col, 0.12, glow=True)


def coals(S, x0, x1, y0, y1, z):
    s = S.sub(x0, x1, y0, y1, z, z + 2 * V)
    hot = hsh(s.key, 5) > 0.45
    S.put(s, ones(s), np.where(hot, P(S, "shared", "fire"), R(S, "coal")), 0.12, glow=hot)


def F_altar(S):
    K.stone_block(S, -0.4, 0.4, -0.2, 0.25, 0, 0.8, P(S, "civic", "plinth_light"), P(S, "civic", "plinth_dark"), rowh=0.2, blockw=0.4)
    K.box(S, -0.42, 0.42, -0.22, 0.27, 0.8, 0.84, P(S, "civic", "plinth_light"), 0.05)
    K.box(S, -0.12, 0.12, -0.23, 0.27, 0.5, 0.86, R(S, "red"), 0.06)
    for x in (-0.3, 0.3):
        K.box(S, x - V, x + V, 0.0, 2 * V, 0.84, 1.05, R(S, "cream"), 0.04)
        K.box(S, x - 0.5 * V, x + 0.5 * V, 0.0, V, 1.05, 1.1, P(S, "shared", "glow"), 0.0, glow=True)
    K.box(S, -0.04, 0.04, 0.12, 0.16, 0.84, 1.25, R(S, "gold"), 0.05)
    K.box(S, -0.12, 0.12, 0.12, 0.16, 1.08, 1.13, R(S, "gold"), 0.05)


def F_anvil(S):
    K.cyl(S, 0, 0, 0.2, 0, 0.42, R(S, "log"))
    K.box(S, -0.08, 0.08, -0.08, 0.08, 0.42, 0.62, R(S, "iron"), 0.06)
    K.box(S, -0.24, 0.2, -0.1, 0.1, 0.62, 0.74, R(S, "iron"), 0.06)
    s = S.sub(0.2, 0.36, -0.06, 0.06, 0.66, 0.74)
    S.put(s, (s.X - 0.2) < (s.Z - 0.62) * 1.6, R(S, "iron"), 0.06)


def F_armour_stand(S):
    K.box(S, -0.2, 0.2, -0.2, 0.2, 0, 0.06, R(S, "woodd"), 0.08)
    K.box(S, -V, V, -V, V, 0, 1.5, R(S, "woodd"), 0.08)
    K.box(S, -0.18, 0.18, -0.1, 0.1, 0.8, 1.35, R(S, "steel"), 0.1)
    K.box(S, -0.26, 0.26, -0.1, 0.1, 1.25, 1.38, R(S, "steel"), 0.1)
    K.blob(S, 0, 0, 1.52, 0.11, 0.11, 0.12, [R(S, "steel")], seed=3, rough=0.05)
    K.box(S, -0.18, 0.18, -0.11, -0.09, 1.0, 1.06, R(S, "leather"), 0.06)


def F_banner(S):
    d = D(S)
    K.box(S, -0.15, 0.15, 0.1, 0.3, 0, 0.06, R(S, "woodd"), 0.08)
    K.box(S, -V, V, 0.19, 0.21, 0, 2.1, R(S, "iron"), 0.04)
    LM.banner(S, "-y", 0.18, 0.0, 2.0, 0.42, 1.3, d["red"], d["iron"], trim=d["gold"], emblem=d["gold"])


def F_bar_counter(S):
    K.box(S, -0.45, 1.45, -0.05, 0.4, 0, 0.92, R(S, "woodd"), 0.1)
    plank_slab(S, -0.48, 1.48, -0.1, 0.42, 0.92, 0.98, along="y", bw=0.2)
    for x in (-0.1, 0.5, 1.1):
        K.cyl(S, x, 0.15, 0.05, 0.98, 1.1, R(S, "clay"))


def F_barrel(S):
    LM.barrel(S, 0, 0, R(S, "wood"), R(S, "iron"), r=0.25, h=0.62)


def F_bed(S, kind="bed"):
    if kind == "straw":
        K.box(S, -0.4, 0.4, -0.45, 1.4, 0, 0.16, R(S, "straw"), 0.14)
        K.box(S, -0.36, 0.36, -0.2, 1.0, 0.16, 0.22, R(S, "blue"), 0.08)
        return
    h = 0.42
    K.box(S, -0.42, 0.42, -0.45, 1.45, 0.12, h - 0.1, R(S, "woodd"), 0.08)
    legs4(S, -0.42, 0.42, -0.45, 1.45, 0.12, R(S, "woodd"))
    K.box(S, -0.42, 0.42, 1.38, 1.45, 0, h + 0.42, R(S, "woodd"), 0.08)
    K.box(S, -0.42, 0.42, -0.45, -0.38, 0, h + 0.15, R(S, "woodd"), 0.08)
    blanket = R(S, "linen") if kind == "sick" else R(S, "red")
    K.box(S, -0.38, 0.38, -0.38, 1.38, h - 0.1, h + 0.02, R(S, "linen"), 0.06)
    K.box(S, -0.4, 0.4, -0.38, 0.95, h, h + 0.06, blanket, 0.1)
    K.box(S, -0.28, 0.28, 1.05, 1.33, h, h + 0.1, R(S, "cream"), 0.06)
    if kind == "bunk":
        K.box(S, -0.42, 0.42, -0.45, 1.45, 1.2, 1.3, R(S, "woodd"), 0.08)
        for x in (-0.4, 0.4):
            for y in (-0.43, 1.43):
                K.box(S, x - 1.5 * V, x + 1.5 * V, y - 1.5 * V, y + 1.5 * V, 0, 1.55, R(S, "woodd"), 0.08)
        K.box(S, -0.4, 0.4, -0.38, 0.95, 1.3, 1.36, R(S, "blue"), 0.1)


def F_bench(S):
    K.box(S, -0.42, 0.42, -0.14, 0.14, 0.38, 0.44, R(S, "wood"), 0.1)
    for x in (-0.32, 0.32):
        K.box(S, x - 2 * V, x + 2 * V, -0.12, 0.12, 0, 0.38, R(S, "woodd"), 0.1)


def F_bookshelf(S):
    K.box(S, -0.42, 0.42, 0.18, 0.42, 0, 1.9, R(S, "woodd"), 0.08)
    bk = [R(S, "red"), R(S, "blue"), R(S, "ochre"), R(S, "green"), R(S, "leather"), R(S, "cream")]
    for k in range(4):
        z = 0.12 + k * 0.45
        s = S.sub(-0.38, 0.38, 0.16, 0.38, z, z + 0.32)
        S.erase(s, ones(s))
        bid = np.floor((s.X + 0.38) / (1.5 * V))
        ht = 0.2 + 0.1 * hsh(bid, k)
        S.put(s, ((s.Z - z) < ht) & (s.Y > 0.2) & (hsh(bid, k + 9) > 0.08), np.array(bk)[(hsh(bid, k + 3) * 6).astype(int) % 6], 0.08)


def F_bucket(S):
    K.cyl(S, 0, 0, 0.13, 0, 0.26, R(S, "wood"), rfn=lambda Z: 0.11 + 0.03 * Z / 0.26)
    K.cyl(S, 0, 0, 0.12, 0.2, 0.24, R(S, "water"))
    s = S.sub(-0.16, 0.16, -V, V, 0.24, 0.4)
    S.put(s, np.abs(np.hypot(s.X, s.Z - 0.24) - 0.13) < V, R(S, "iron"), 0.04)


def F_candle_stand(S):
    K.box(S, -0.12, 0.12, -0.12, 0.12, 0, 0.04, R(S, "iron"), 0.04)
    K.box(S, -V, V, -V, V, 0, 1.25, R(S, "iron"), 0.04)
    K.box(S, -0.08, 0.08, -0.08, 0.08, 1.22, 1.26, R(S, "iron"), 0.04)
    K.box(S, -V, V, -V, V, 1.26, 1.42, R(S, "cream"), 0.04)
    flame(S, 0, 0, 1.42, 0.05, 0.14)


def F_carpet(S):
    s = S.sub(-0.4, 0.4, -0.45, 1.45, 0, V)
    edge = (np.abs(s.X) > 0.32) | (s.Y < -0.37) | (s.Y > 1.37)
    pat = (np.abs(((s.Y + 0.45) % 0.5) - 0.25) + np.abs(s.X) * 0.8) < 0.12
    S.put(s, ones(s), np.where(edge, R(S, "gold"), np.where(pat, R(S, "ochre"), R(S, "red"))), 0.06)


def F_cart(S):
    K.box(S, -0.3, 1.3, -0.32, 0.32, 0.38, 0.46, R(S, "wood"), 0.1)
    for y in (-0.32, 0.3):
        K.box(S, -0.3, 1.3, y, y + 0.03, 0.46, 0.7, R(S, "wood"), 0.1)
    for y in (-0.38, 0.38):
        s = S.sub(0.15, 0.85, y - 0.03, y + 0.03, 0, 0.7)
        rr = np.hypot(s.X - 0.5, s.Z - 0.33)
        spoke = (np.abs(s.X - 0.5) < V) | (np.abs(s.Z - 0.33) < V)
        S.put(s, ((rr <= 0.33) & (rr > 0.26)) | ((rr <= 0.27) & spoke), R(S, "woodd"), 0.08)
    for y in (-0.2, 0.2):
        s = S.sub(-0.5, -0.3, y - V, y + V, 0, 0.45)
        S.put(s, np.abs(s.Z - (0.42 - (-0.3 - s.X) * 1.6)) < 0.04, R(S, "woodd"), 0.08)
    K.blob(S, 0.5, 0, 0.56, 0.5, 0.22, 0.14, [R(S, "straw")], seed=4)


def F_cauldron(S):
    for a in (0.5, 2.6, 4.7):
        K.box(S, 0.2 * math.cos(a) - V, 0.2 * math.cos(a) + V, 0.2 * math.sin(a) - V, 0.2 * math.sin(a) + V, 0, 0.2, R(S, "iron"), 0.04)
    coals(S, -0.14, 0.14, -0.14, 0.14, 0.0)
    s = K.cyl(S, 0, 0, 0.3, 0.16, 0.56, R(S, "iron"), rfn=lambda Z: 0.3 * np.sqrt(np.clip(1 - ((Z - 0.4) / 0.26) ** 2, 0.2, 1)))
    K.cyl(S, 0, 0, 0.24, 0.5, 0.54, R(S, "green"))


def F_cell_bars(S):
    s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.46, -0.42, 0, 2.0)
    m = ((((s.X + 0.5) / 0.12) % 1) < 0.3) | (np.abs(s.Z - 0.1) < V) | (np.abs(s.Z - 1.9) < V) | (np.abs(s.Z - 1.0) < 0.5 * V)
    S.put(s, m, R(S, "iron"), 0.05)


def F_chair(S):
    K.box(S, -0.18, 0.18, -0.18, 0.18, 0.4, 0.45, R(S, "wood"), 0.1)
    legs4(S, -0.18, 0.18, -0.18, 0.18, 0.4, R(S, "woodd"))
    K.box(S, -0.18, 0.18, 0.14, 0.18, 0.45, 0.95, R(S, "woodd"), 0.1)


def F_chest(S):
    K.box(S, -0.3, 0.3, -0.18, 0.2, 0, 0.32, R(S, "wood"), 0.1)
    K.box(S, -0.31, 0.31, -0.19, 0.21, 0.32, 0.42, R(S, "woodd"), 0.1)
    for x in (-0.2, 0.2):
        K.box(S, x - V, x + V, -0.2, 0.22, 0, 0.43, R(S, "iron"), 0.04)
    K.box(S, -V, V, -0.21, -0.19, 0.25, 0.33, R(S, "gold"), 0.04)


def F_chopping_block(S):
    K.cyl(S, 0, 0, 0.22, 0, 0.4, R(S, "log"))
    K.cyl(S, 0, 0, 0.2, 0.38, 0.4, R(S, "endgrain"))
    s = S.sub(-0.03, 0.03, -0.25, 0.1, 0.38, 0.75)
    S.put(s, np.abs((s.Z - 0.4) - (0.0 - s.Y) * 1.3) < 0.03, R(S, "log"), 0.06)
    K.box(S, -0.03, 0.03, -0.02, 0.1, 0.36, 0.44, R(S, "steel"), 0.04)


def F_couch(S):
    K.box(S, -0.45, 1.45, -0.25, 0.3, 0.12, 0.42, R(S, "red"), 0.1)
    K.box(S, -0.45, 1.45, 0.15, 0.3, 0.42, 0.85, R(S, "red"), 0.1)
    for x in (-0.45, 1.33):
        K.box(S, x, x + 0.12, -0.25, 0.3, 0.12, 0.6, R(S, "woodd"), 0.1)
    legs4(S, -0.45, 1.45, -0.25, 0.3, 0.12, R(S, "woodd"))


def F_counter(S):
    K.box(S, -0.45, 1.45, -0.1, 0.35, 0, 0.8, R(S, "wood"), 0.1)
    K.box(S, -0.48, 1.48, -0.13, 0.38, 0.8, 0.86, R(S, "woodd"), 0.06)
    for k in range(4):
        K.box(S, -0.35 + k * 0.48, -0.08 + k * 0.48, -0.12, -0.1, 0.12, 0.7, R(S, "woodd"), 0.08)


def F_crate(S):
    LM.crate(S, 0, 0, 0, 0.5, 0.45, R(S, "wood"), R(S, "woodd"))


def F_desk(S):
    table_top(S, -0.42, 0.42, -0.2, 0.25, 0.75)
    K.box(S, 0.12, 0.4, -0.18, 0.23, 0.1, 0.72, R(S, "woodd"), 0.08)
    K.box(S, -0.25, 0.05, -0.1, 0.12, 0.75, 0.77, R(S, "cream"), 0.04)
    K.box(S, 0.25, 0.29, 0.05, 0.09, 0.75, 0.9, R(S, "cream"), 0.04)
    flame(S, 0.27, 0.07, 0.9, 0.04, 0.09)


def F_drying_rack(S, hides=False):
    for x in (-0.38, 0.38):
        K.box(S, x - V, x + V, -V, V, 0, 1.3, R(S, "woodd"), 0.08)
    K.box(S, -0.4, 0.4, -V, V, 1.2, 1.26, R(S, "woodd"), 0.08)
    for k in range(5):
        x = -0.3 + k * 0.15
        if hides:
            K.box(S, x - 0.06, x + 0.06, -0.02, 0.0, 0.6, 1.2, R(S, "leather"), 0.12)
        else:
            K.blob(S, x, 0, 1.05, 0.05, 0.05, 0.14, [P(S, "shared", "foliage_1"), P(S, "shared", "foliage_3"), R(S, "ochre")], seed=k)


def F_dye_vat(S):
    K.cyl(S, 0, 0, 0.32, 0, 0.5, R(S, "wood"))
    K.cyl(S, 0, 0, 0.27, 0.42, 0.47, R(S, "purple"))
    s = S.sub(-0.35, 0.35, -0.35, 0.35, 0.1, 0.4)
    S.put(s, ((np.abs(s.Z - 0.15) < V) | (np.abs(s.Z - 0.38) < V)) & S.occ[s.sl], R(S, "iron"), 0.04)
    K.box(S, 0.05, 0.08, -0.05, -0.02, 0.4, 0.9, R(S, "woodd"), 0.06)


def F_fish_tub(S):
    K.box(S, -0.35, 0.35, -0.25, 0.25, 0, 0.36, R(S, "wood"), 0.1)
    K.box(S, -0.31, 0.31, -0.21, 0.21, 0.3, 0.34, R(S, "water"), 0.04)
    for k in range(4):
        x = -0.2 + k * 0.13
        K.box(S, x, x + 0.1, -0.06 + k % 2 * 0.06, -0.02 + k % 2 * 0.06, 0.34, 0.37, R(S, "steel"), 0.08)


def F_forge(S):
    K.stone_block(S, -0.45, 0.45, -0.35, 0.4, 0, 0.75, R(S, "stone"), P(S, "common", "plinth_dark"), rowh=0.15, blockw=0.25)
    coals(S, -0.3, 0.3, -0.25, 0.25, 0.71)
    K.stone_block(S, -0.3, 0.3, 0.1, 0.4, 0.75, 2.4, R(S, "brick"), P(S, "common", "plinth_dark"), rowh=0.12, blockw=0.2)
    s = S.sub(-0.45, 0.45, -0.3, 0.4, 1.3, 1.75)
    S.put(s, (s.Y > -0.3 + (s.Z - 1.3) * 0.9) & (np.abs(s.X) < 0.45 - (s.Z - 1.3) * 0.25), R(S, "brick"), 0.08)
    K.box(S, 0.45, 0.6, -0.1, 0.25, 0.3, 0.55, R(S, "leather"), 0.1)


def F_hay(S):
    s = S.sub(-0.32, 0.32, -0.22, 0.22, 0, 0.4)
    st = hsh(np.floor(s.Y / V) * 1.3, np.floor(s.X / 0.12))
    S.put(s, ones(s), np.where(st > 0.7, P(S, "village", "thatch_pale"), P(S, "village", "wheat")), 0.12)
    for x in (-0.15, 0.15):
        K.box(S, x - 0.5 * V, x + 0.5 * V, -0.23, 0.23, 0, 0.41, R(S, "rope"), 0.04)


def F_hearth(S):
    K.stone_block(S, -0.45, 0.45, 0.0, 0.45, 0, 1.7, R(S, "stone"), P(S, "common", "plinth_dark"), rowh=0.15, blockw=0.25)
    s = S.sub(-0.28, 0.28, -0.05, 0.3, 0, 0.6)
    op = (np.abs(s.X) < 0.25) & (s.Z < 0.55)
    S.erase(s, op)
    S.put(s, op & (s.Y > 0.25), R(S, "coal"), 0.04)
    coals(S, -0.2, 0.2, 0.02, 0.25, 0.0)
    K.box(S, -0.5, 0.5, -0.06, 0.45, 0.62, 0.7, R(S, "log"), 0.1)


def F_keg(S):
    s = S.sub(-0.3, 0.3, -0.2, 0.2, 0.08, 0.48)
    rr = np.hypot(s.Y, s.Z - 0.28) <= 0.18 + 0.03 * np.cos(s.X / 0.3 * 1.5)
    S.put(s, rr, R(S, "wood"), 0.1)
    S.put(s, rr & (np.abs(np.abs(s.X) - 0.18) < V), R(S, "iron"), 0.04)
    for x in (-0.18, 0.18):
        K.box(S, x - 0.03, x + 0.03, -0.18, 0.18, 0, 0.12, R(S, "woodd"), 0.08)
    K.box(S, -0.3, -0.27, -0.02, 0.02, 0.26, 0.3, R(S, "iron"), 0.04)


def F_kiln(S):
    s = S.sub(-0.45, 0.45, -0.45, 0.45, 0, 1.1)
    S.put(s, np.hypot(s.X, s.Y) <= 0.42 * np.sqrt(np.clip(1 - (s.Z / 1.1) ** 2, 0, 1)) + 0.04,
          np.where(hsh(np.floor(s.Z / 0.12) * 3 + np.floor(np.arctan2(s.Y, s.X) * 3)) > 0.5, R(S, "clay"), R(S, "brick")), 0.08)
    s = S.sub(-0.15, 0.15, -0.5, -0.1, 0.05, 0.4)
    S.erase(s, ones(s))
    S.put(s, s.Y > -0.18, P(S, "shared", "fire"), 0.1, glow=True)


def F_loom(S):
    for x in (-0.4, 0.4):
        K.box(S, x - 1.5 * V, x + 1.5 * V, -0.3, 0.3, 0, 1.4, R(S, "woodd"), 0.08)
    K.box(S, -0.4, 0.4, -0.3, -0.25, 1.3, 1.36, R(S, "woodd"), 0.08)
    K.box(S, -0.4, 0.4, 0.25, 0.3, 1.3, 1.36, R(S, "woodd"), 0.08)
    s = S.sub(-0.36, 0.36, -0.03, 0.0, 0.5, 1.3)
    S.put(s, (((s.X + 0.36) / (2 * V)) % 1 < 0.5) | (s.Z < 0.85), np.where(s.Z < 0.85, R(S, "red"), R(S, "linen")), 0.08)
    K.box(S, -0.4, 0.4, -0.35, -0.25, 0.5, 0.56, R(S, "wood"), 0.08)


def F_meat_hook(S):
    for x in (-0.4, 0.4):
        K.box(S, x - V, x + V, 0.25, 0.3, 0, 1.6, R(S, "woodd"), 0.08)
    K.box(S, -0.4, 0.4, 0.24, 0.3, 1.5, 1.56, R(S, "woodd"), 0.08)
    for k, x in enumerate((-0.25, 0.0, 0.25)):
        K.box(S, x - 0.5 * V, x + 0.5 * V, 0.26, 0.28, 1.3, 1.5, R(S, "iron"), 0.02)
        K.blob(S, x, 0.27, 1.05, 0.09, 0.07, 0.22, [R(S, "red"), R(S, "brick")], seed=k, rough=0.15)


def F_mirror(S):
    K.box(S, -0.25, 0.25, 0.2, 0.3, 0, 0.06, R(S, "woodd"), 0.08)
    s = S.sub(-0.25, 0.25, 0.22, 0.27, 0.1, 1.55)
    rr = np.hypot(s.X / 0.24, (s.Z - 0.85) / 0.7)
    S.put(s, rr <= 1, np.where(rr > 0.86, R(S, "gold"), R(S, "steel")), 0.06)


def F_ore_bin(S):
    K.box(S, -0.35, 0.35, -0.3, 0.3, 0, 0.45, R(S, "woodd"), 0.1)
    s = S.sub(-0.32, 0.32, -0.27, 0.27, 0.3, 0.55)
    S.erase(s, s.Z > 0.3)
    S.put(s, s.Z < 0.42 + 0.1 * hsh(np.floor(s.X / 0.09), np.floor(s.Y / 0.09)),
          np.where(hsh(np.floor(s.X / 0.09) * 2.1, np.floor(s.Y / 0.09)) > 0.6, R(S, "rust"), R(S, "stone")), 0.14)


def F_oven(S):
    K.stone_block(S, -0.45, 0.45, -0.3, 0.4, 0, 0.5, R(S, "stone"), P(S, "common", "plinth_dark"), rowh=0.15, blockw=0.25)
    s = S.sub(-0.45, 0.45, -0.35, 0.4, 0.5, 1.15)
    S.put(s, np.hypot(s.X / 0.42, (s.Y - 0.05) / 0.36) <= np.sqrt(np.clip(1 - ((s.Z - 0.5) / 0.62) ** 2, 0, 1)),
          np.where(hsh(np.floor(s.Z / 0.1), np.floor(s.X / 0.15)) > 0.5, R(S, "clay"), R(S, "brick")), 0.08)
    s = S.sub(-0.14, 0.14, -0.4, -0.05, 0.5, 0.8)
    op = (np.hypot(s.X, np.maximum(s.Z - 0.65, 0)) < 0.14)
    S.erase(s, op)
    S.put(s, op & (s.Y > -0.12), P(S, "shared", "fire"), 0.1, glow=True)
    K.box(S, 0.35, 0.42, -0.05, 0.05, 1.0, 1.3, R(S, "brick"), 0.06)


def F_pew(S):
    K.box(S, -0.45, 1.45, -0.15, 0.15, 0.4, 0.46, R(S, "wood"), 0.1)
    K.box(S, -0.45, 1.45, 0.12, 0.18, 0.46, 0.95, R(S, "woodd"), 0.1)
    for x in (-0.45, 0.45, 1.39):
        K.box(S, x, x + 0.06, -0.15, 0.18, 0, 0.7, R(S, "woodd"), 0.1)


def F_potters_wheel(S):
    K.cyl(S, 0, -0.05, 0.25, 0.0, 0.08, R(S, "woodd"))
    K.box(S, -V, V, -0.05 - V, -0.05 + V, 0.08, 0.6, R(S, "woodd"), 0.06)
    K.cyl(S, 0, -0.05, 0.2, 0.6, 0.65, R(S, "wood"))
    K.cyl(S, 0, -0.05, 0.1, 0.65, 0.85, R(S, "clay"), rfn=lambda Z: 0.06 + 0.05 * np.sin((Z - 0.65) / 0.2 * math.pi))
    K.box(S, -0.15, 0.15, 0.2, 0.42, 0, 0.42, R(S, "wood"), 0.1)


def F_privy_seat(S):
    K.box(S, -0.3, 0.3, -0.15, 0.35, 0, 0.45, R(S, "wood"), 0.1)
    K.cyl(S, 0, 0.08, 0.1, 0.43, 0.46, R(S, "coal"))
    K.box(S, -0.3, 0.3, 0.3, 0.35, 0.45, 0.95, R(S, "woodd"), 0.1)


def F_quench_tub(S):
    K.cyl(S, 0, 0, 0.3, 0, 0.36, R(S, "wood"))
    K.cyl(S, 0, 0, 0.26, 0.3, 0.34, R(S, "water"))
    s = S.sub(-0.32, 0.32, -0.32, 0.32, 0.05, 0.34)
    S.put(s, (np.abs(s.Z - 0.12) < V) & S.occ[s.sl] & (np.hypot(s.X, s.Y) > 0.27), R(S, "iron"), 0.04)


def F_ring(S):
    for (x, y) in ((-0.42, -0.42), (0.42, -0.42), (-0.42, 0.42)):
        K.box(S, x - 2 * V, x + 2 * V, y - 2 * V, y + 2 * V, 0, 1.1, R(S, "woodd"), 0.08)
    for z in (0.55, 0.9):
        K.box(S, -0.42, 0.42, -0.43, -0.41, z, z + V, R(S, "rope"), 0.04)
        K.box(S, -0.43, -0.41, -0.42, 0.42, z, z + V, R(S, "rope"), 0.04)


def F_sack(S):
    K.blob(S, 0, 0, 0.2, 0.2, 0.18, 0.22, [R(S, "linen")], seed=2, rough=0.12)
    K.box(S, -0.04, 0.04, -0.04, 0.04, 0.38, 0.46, R(S, "rope"), 0.04)


def F_saddle_rack(S):
    for x in (-0.3, 0.3):
        K.box(S, x - V, x + V, -0.2, 0.2, 0, 0.75, R(S, "woodd"), 0.08)
    K.box(S, -0.3, 0.3, -V, V, 0.7, 0.78, R(S, "woodd"), 0.08)
    s = S.sub(-0.25, 0.25, -0.28, 0.28, 0.6, 0.95)
    S.put(s, (np.abs(s.Y) < 0.28 - (s.Z - 0.78) * 0.4) & (s.Z < 0.86 + 0.05 * (np.abs(s.X) / 0.25) ** 2) & (np.abs(s.X) < 0.22),
          R(S, "leather"), 0.1)


def F_scales(S):
    table_top(S, -0.32, 0.32, -0.22, 0.22, 0.75)
    K.box(S, -V, V, -V, V, 0.75, 1.15, R(S, "gold"), 0.04)
    K.box(S, -0.25, 0.25, -V, V, 1.12, 1.15, R(S, "gold"), 0.04)
    for x in (-0.22, 0.22):
        K.cyl(S, x, 0, 0.08, 0.92, 0.95, R(S, "gold"))


def F_shelf(S):
    for z in (0.9, 1.35):
        K.box(S, -0.42, 0.42, 0.25, 0.42, z, z + 2 * V, R(S, "wood"), 0.08)
        for k, x in enumerate((-0.3, -0.1, 0.12, 0.3)):
            K.cyl(S, x, 0.33, 0.06, z + 2 * V, z + 0.18 + 0.06 * (k % 2), [R(S, "clay"), R(S, "cream"), R(S, "green"), R(S, "brick")][k])
    s = S.sub(-0.38, -0.34, 0.38, 0.42, 0.75, 1.45)
    S.put(s, ones(s), R(S, "woodd"), 0.06)


def F_smelter(S):
    s = S.sub(-0.45, 0.45, -0.45, 0.45, 0, 1.9)
    rr = 0.42 - 0.12 * s.Z / 1.9
    S.put(s, (np.abs(s.X) <= rr) & (np.abs(s.Y) <= rr),
          np.where(hsh(np.floor(s.Z / 0.15) * 3 + np.floor((s.X + s.Y) / 0.2)) > 0.5, R(S, "stone"), R(S, "brick")), 0.1)
    s = S.sub(-0.14, 0.14, -0.5, -0.2, 0.1, 0.45)
    S.erase(s, ones(s))
    S.put(s, s.Y > -0.26, P(S, "shared", "fire"), 0.1, glow=True)
    K.box(S, -0.12, 0.12, -0.12, 0.12, 1.88, 1.92, R(S, "coal"), 0.02)


def F_spinning_wheel(S):
    s = S.sub(-0.04, 0.04, -0.35, 0.15, 0.2, 0.95)
    rr = np.hypot(s.Y + 0.1, s.Z - 0.6)
    S.put(s, ((rr < 0.33) & (rr > 0.27)) | ((rr < 0.3) & ((np.abs(s.Y + 0.1) < V) | (np.abs(s.Z - 0.6) < V))), R(S, "wood"), 0.08)
    K.box(S, -0.15, 0.15, -0.3, 0.35, 0.18, 0.24, R(S, "woodd"), 0.08)
    legs4(S, -0.15, 0.15, -0.3, 0.35, 0.18, R(S, "woodd"))
    K.cyl(S, 0.0, 0.25, 0.05, 0.24, 0.5, R(S, "linen"))


def F_stall(S):
    d = D(S)
    LM.stall(S, 0.5, 0.0, d["red"], d, goods="red", seed=3)


def F_stone_pile(S):
    for k in range(5):
        x, y = (hsh(k, 1) - 0.5) * 0.5, (hsh(k, 2) - 0.5) * 0.5
        K.blob(S, x, y, 0.12 + (k > 2) * 0.15, 0.16, 0.13, 0.12, [R(S, "stone"), P(S, "common", "plinth_dark")], seed=k, rough=0.1)


def F_strongbox(S):
    K.box(S, -0.24, 0.24, -0.16, 0.18, 0, 0.34, R(S, "iron"), 0.08)
    for x in (-0.16, 0.0, 0.16):
        K.box(S, x - V, x + V, -0.17, 0.19, 0, 0.35, R(S, "coal"), 0.04)
    K.box(S, -0.04, 0.04, -0.18, -0.16, 0.2, 0.28, R(S, "gold"), 0.04)


def F_table(S):
    table_top(S, -0.42, 1.42, -0.32, 0.32, 0.76)
    K.cyl(S, 0.0, 0.0, 0.05, 0.76, 0.86, R(S, "clay"))
    K.blob(S, 0.6, 0.05, 0.8, 0.14, 0.09, 0.05, [R(S, "ochre")], seed=2, rough=0.1)
    K.cyl(S, 1.1, -0.1, 0.12, 0.76, 0.78, R(S, "cream"))


def F_tanning_vat(S):
    K.box(S, -0.38, 0.38, -0.3, 0.3, 0, 0.5, R(S, "wood"), 0.1)
    K.box(S, -0.34, 0.34, -0.26, 0.26, 0.44, 0.48, R(S, "leather"), 0.04)
    K.box(S, -0.3, 0.1, -0.31, -0.29, 0.15, 0.55, R(S, "endgrain"), 0.1)


def F_target(S):
    for x in (-0.25, 0.25):
        s = S.sub(x - 0.04, x + 0.04, -0.1, 0.3, 0, 1.2)
        S.put(s, np.abs((s.Y - 0.1) - (1.2 - s.Z) * 0.15) < 0.04, R(S, "woodd"), 0.08)
    s = S.sub(-0.42, 0.42, -0.08, 0.04, 0.25, 1.1)
    rr = np.hypot(s.X, s.Z - 0.68)
    ring = np.floor(rr / 0.09)
    S.put(s, rr <= 0.4, np.where(ring % 2 == 0, R(S, "red"), R(S, "straw")), 0.08)
    S.put(s, (rr <= 0.4) & (ring == 0), R(S, "gold"), 0.06)


def F_throne(S):
    K.box(S, -0.4, 0.4, -0.35, 0.35, 0, 0.12, R(S, "gold"), 0.06)
    K.box(S, -0.3, 0.3, -0.2, 0.3, 0.12, 0.5, R(S, "red"), 0.08)
    K.box(S, -0.3, 0.3, 0.2, 0.32, 0.5, 1.6, R(S, "red"), 0.08)
    for x in (-0.33, 0.27):
        K.box(S, x, x + 0.06, -0.22, 0.32, 0.12, 0.75, R(S, "gold"), 0.06)
        K.box(S, x, x + 0.06, 0.2, 0.33, 0.12, 1.75, R(S, "gold"), 0.06)
    K.box(S, -0.33, 0.33, 0.2, 0.33, 1.6, 1.68, R(S, "gold"), 0.06)


def F_timber_stack(S):
    for k, (z, y) in enumerate(((0.12, -0.2), (0.12, 0.05), (0.12, 0.3), (0.34, -0.08), (0.34, 0.17), (0.56, 0.05))):
        s = S.sub(-0.45, 1.45, y - 0.12, y + 0.12, z - 0.12, z + 0.12)
        rr = np.hypot(s.Y - y, s.Z - z)
        S.put(s, rr <= 0.11, np.where((s.X < -0.42) | (s.X > 1.42), R(S, "endgrain"), R(S, "log")), 0.1)


def F_tool_rack(S):
    K.box(S, -0.42, 0.42, 0.36, 0.42, 0.4, 1.5, R(S, "woodd"), 0.08)
    for k, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        K.box(S, x - V, x + V, 0.33, 0.36, 0.55, 1.35, R(S, "log"), 0.06)
        K.box(S, x - 0.06, x + 0.06, 0.33, 0.36, 1.2 if k % 2 else 0.55, 1.35 if k % 2 else 0.68, R(S, "steel"), 0.06)


def F_training_dummy(S):
    K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, 1.5, R(S, "log"), 0.08)
    K.blob(S, 0, 0, 1.0, 0.18, 0.14, 0.3, [R(S, "straw"), R(S, "linen")], seed=3, rough=0.1)
    K.box(S, -0.4, 0.4, -V, V, 1.15, 1.2, R(S, "log"), 0.08)
    K.blob(S, 0, 0, 1.5, 0.1, 0.1, 0.1, [R(S, "linen")], seed=1, rough=0.1)


def F_trough(S):
    K.box(S, -0.45, 0.45, -0.2, 0.2, 0.1, 0.45, R(S, "wood"), 0.1)
    K.box(S, -0.41, 0.41, -0.16, 0.16, 0.36, 0.42, R(S, "water"), 0.04)
    for x in (-0.36, 0.36):
        K.box(S, x - 0.04, x + 0.04, -0.2, 0.2, 0, 0.1, R(S, "woodd"), 0.08)


def F_wardrobe(S):
    K.box(S, -0.4, 0.4, 0.0, 0.42, 0, 1.85, R(S, "woodd"), 0.08)
    K.box(S, -0.42, 0.42, -0.02, 0.44, 1.85, 1.92, R(S, "wood"), 0.08)
    K.box(S, -V * 0.5, V * 0.5, -0.01, 0.0, 0.1, 1.8, R(S, "coal"), 0.02)
    for x in (-0.06, 0.06):
        K.box(S, x - V, x + V, -0.02, 0.0, 0.9, 1.0, R(S, "gold"), 0.02)


def F_weapon_rack(S):
    K.box(S, -0.42, 0.42, 0.2, 0.3, 0, 0.1, R(S, "woodd"), 0.08)
    K.box(S, -0.42, 0.42, 0.25, 0.3, 1.0, 1.08, R(S, "woodd"), 0.08)
    for x in (-0.42, 0.38):
        K.box(S, x, x + 0.04, 0.2, 0.3, 0, 1.1, R(S, "woodd"), 0.08)
    for k, x in enumerate((-0.3, -0.15, 0.0, 0.15, 0.3)):
        top = 1.6 if k % 2 == 0 else 1.2
        K.box(S, x - 0.5 * V, x + 0.5 * V, 0.23, 0.25, 0.1, top, R(S, "steel") if k % 2 else R(S, "log"), 0.06)
        if k % 2 == 0:
            K.box(S, x - V, x + V, 0.23, 0.25, top, top + 0.12, R(S, "steel"), 0.04)


def F_workbench(S):
    table_top(S, -0.42, 1.42, -0.28, 0.3, 0.8)
    K.box(S, -0.38, 1.38, -0.24, 0.26, 0.15, 0.2, R(S, "woodd"), 0.08)
    K.box(S, 1.2, 1.38, -0.3, -0.18, 0.8, 0.95, R(S, "iron"), 0.04)
    K.box(S, 0.1, 0.5, -0.1, -0.04, 0.8, 0.83, R(S, "steel"), 0.04)
    K.box(S, 0.6, 0.9, 0.0, 0.08, 0.8, 0.85, R(S, "log"), 0.06)


FURN = dict(altar=F_altar, anvil=F_anvil, armour_stand=F_armour_stand, banner=F_banner, bar_counter=F_bar_counter,
            barrel=F_barrel, bed=lambda S: F_bed(S), bench=F_bench, bookshelf=F_bookshelf, bucket=F_bucket,
            bunk=lambda S: F_bed(S, "bunk"), candle_stand=F_candle_stand, carpet=F_carpet, cart=F_cart,
            cauldron=F_cauldron, cell_bars=F_cell_bars, chair=F_chair, chest=F_chest, chopping_block=F_chopping_block,
            couch=F_couch, counter=F_counter, crate=F_crate, desk=F_desk, drying_rack=F_drying_rack, dye_vat=F_dye_vat,
            fish_tub=F_fish_tub, forge=F_forge, hay=F_hay, hearth=F_hearth, keg=F_keg, kiln=F_kiln, loom=F_loom,
            meat_hook=F_meat_hook, mirror=F_mirror, ore_bin=F_ore_bin, oven=F_oven, pew=F_pew,
            potters_wheel=F_potters_wheel, privy_seat=F_privy_seat, quench_tub=F_quench_tub, ring=F_ring, sack=F_sack,
            saddle_rack=F_saddle_rack, scales=F_scales, shelf=F_shelf, sickbed=lambda S: F_bed(S, "sick"),
            smelter=F_smelter, spinning_wheel=F_spinning_wheel, stall=F_stall, stone_pile=F_stone_pile,
            straw_bed=lambda S: F_bed(S, "straw"), strongbox=F_strongbox, table=F_table, tanning_vat=F_tanning_vat,
            target=F_target, throne=F_throne, timber_stack=F_timber_stack, tool_rack=F_tool_rack,
            training_dummy=F_training_dummy, trough=F_trough, wardrobe=F_wardrobe, weapon_rack=F_weapon_rack,
            workbench=F_workbench)


def furn_scene(tag):
    cx, cy = CELLS.get(tag, (1, 1))
    S = sc(-0.75, cx - 0.25, -0.75, cy - 0.25, 2.6)
    FURN[tag](S)
    return S


def fire_frame(size, k):
    big = size == "big"
    S = sc(-0.35, 0.35, -0.35, 0.35, 0.9 if big else 0.55)
    for j in range(3 if big else 2):
        a = j * 2.1 + k * 0.4
        r = 0.12 if big else 0.08
        flame(S, 0.1 * math.cos(a) * (j > 0), 0.1 * math.sin(a) * (j > 0), 0.0, r + 0.04 * (j == 0),
              (0.75 if big else 0.42) * (1 - 0.25 * j) * (0.85 + 0.15 * math.sin(k * 1.05 + j)), seed=j * 2.3, frame=k)
    return S


def furniture_sheet():
    P_ = []
    for tag in sorted(FURN):
        fac = ("S",) if tag in SYMMETRIC else (("S", "E") if tag == "carpet" else ("S", "E", "N", "W"))
        meta = {"kind": "furniture", "tag": tag, "cells": list(CELLS.get(tag, (1, 1)))}
        if tag in FIRE:
            meta["fire"] = f"fire_{FIRE[tag]}"
        fn = (lambda tag=tag: furn_scene(tag))
        if len(fac) == 1:
            P_.append((tag, fn, dict(meta, facing="S")))
        else:
            P_ += four(tag, fn, meta, fac)
    for size in ("small", "big"):
        P_ += [(f"fire_{size}_{k}", (lambda size=size, k=k: fire_frame(size, k)), {"kind": "fx", "frame": k, "frames": 6})
               for k in range(6)]
    return P_


# =====================================================================================================
# G. street props
# =====================================================================================================
ICONS = {  # 7x7 trade emblems (row 0 = top), painted through the hanging board; colour key per trade
    "alchemist": ("..#....", "..#....", ".###...", "#####..", "#####..", ".###...", ".......", "purple"),
    "baker": (".......", ".#####.", "#######", "#.#.#.#", "#######", ".#####.", ".......", "ochre"),
    "bank": ("...#...", ".#####.", "#..#...", ".#####.", "...#..#", ".#####.", "...#...", "gold"),
    "blacksmith": (".......", "######.", ".#####.", "..###..", "...#...", "..###..", ".#####.", "iron"),
    "bowyer": ("#......", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#......", "log"),
    "butcher": ("....##.", "...###.", "..###..", ".###...", "###....", "#.#....", ".......", "red"),
    "carpenter": ("###....", "###....", ".#.....", ".#.....", ".#.###.", ".#.#.#.", "...###.", "log"),
    "cooper": (".#####.", "#.....#", "#######", "#.....#", "#######", "#.....#", ".#####.", "log"),
    "dyer": ("...#...", "..###..", ".#####.", "#######", "#######", ".#####.", "..###..", "purple"),
    "fishmonger": (".......", ".###..#", "#####.#", "#######", "#####.#", ".###..#", ".......", "steel"),
    "jeweler": (".......", ".#####.", "#######", ".#####.", "..###..", "...#...", ".......", "gold"),
    "mason": ("#######", "#..#..#", "#######", "#.#..##", "#######", "#..#..#", "#######", "stone"),
    "potter": ("..###..", "...#...", "..###..", ".#####.", "#######", ".#####.", "..###..", "clay"),
    "scribe": ("......#", ".....#.", "....#..", "...#...", "..#....", ".##....", "##.....", "coal"),
    "tailor": ("#.....#", "##...##", ".##.##.", "..###..", ".##.##.", "#.#.#.#", ".#...#.", "steel"),
    "tanner": ("#.###.#", "#######", ".#####.", ".#####.", ".#####.", "#######", "#.....#", "leather"),
    "tavern": (".......", "#####..", "#####.#", "#####.#", "#####.#", "#####..", "#####..", "gold"),
    "weaver": ("#.#.#.#", "#######", "#.#.#.#", "#######", "#.#.#.#", "#######", "#.#.#.#", "red"),
}


def sign(trade):
    """Hanging sign on an iron bracket out from a wall (edge L: wall along X, bracket toward -Y); board in the Y-Z plane."""
    S = sc(-0.12, 0.12, -0.78, 0.05, 2.6)
    K.box(S, -V, V, -0.72, 0.0, 2.3, 2.3 + 2 * V, R(S, "iron"), 0.04)
    s = S.sub(-V, V, -0.7, -0.05, 2.15, 2.3)
    S.put(s, np.abs((s.Z - 2.15) - (-0.05 - s.Y) * 0.25) < V, R(S, "iron"), 0.04)
    if trade is None:
        return S
    for y in (-0.62, -0.18):
        K.box(S, -0.5 * V, 0.5 * V, y - 0.5 * V, y + 0.5 * V, 2.08, 2.3, R(S, "iron"), 0.02)
    y0, y1, z0, z1 = -0.68, -0.12, 1.5, 2.08
    s = S.sub(-V, V, y0, y1, z0, z1)
    S.put(s, ones(s), R(S, "wood"), 0.1)
    S.put(s, (s.Y < y0 + 1.5 * V) | (s.Y > y1 - 1.5 * V) | (s.Z < z0 + 1.5 * V) | (s.Z > z1 - 1.5 * V), R(S, "woodd"), 0.06)
    ic = ICONS[trade]
    col = R(S, ic[7])
    cw = (y1 - y0 - 6 * V) / 7
    ch = (z1 - z0 - 6 * V) / 7
    iy = np.floor((s.Y - y0 - 3 * V) / cw).astype(int)
    iz = 6 - np.floor((s.Z - z0 - 3 * V) / ch).astype(int)
    ok = (iy >= 0) & (iy < 7) & (iz >= 0) & (iz < 7)
    grid = np.array([[c == "#" for c in row] for row in ic[:7]])
    hit = np.zeros(s.shape, bool)
    iyc, izc = np.clip(iy, 0, 6), np.clip(iz, 0, 6)
    hit = ok & grid[izc, iyc]
    S.put(s, np.broadcast_to(hit, s.shape) & (np.abs(s.X) <= V), col, 0.06)
    return S


def ale_stake():
    S = sc(-0.15, 0.15, -0.9, 0.05, 2.6)
    K.box(S, -V, V, -0.8, 0.0, 2.1, 2.1 + 2 * V, R(S, "log"), 0.08)
    K.blob(S, 0, -0.78, 2.0, 0.14, 0.14, 0.16, [P(S, "shared", "foliage_1"), P(S, "shared", "foliage_2")], seed=4)
    return S


def awning_edge(col="red"):
    S = sc(-0.55, 0.55, -0.75, 0.05, 2.4)
    d = D(S)
    LM.awning(S, -0.5, 0.5, -0.65, -0.02, 1.85, 2.15, d[col], d["cream"], d)
    for x in (-0.48, 0.48):
        s = S.sub(x - V, x + V, -0.65, 0.0, 1.85, 2.2)
        S.put(s, np.abs((s.Z - 1.86) - (s.Y + 0.65) * 0.45) < V, R(S, "iron"), 0.04)
    return S


def fence(kind, gate=False):
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.12, 0.12, 1.0)
    if kind == "stone":
        s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.1, 0.1, 0, 0.55)
        top = 0.45 + 0.08 * hsh(np.floor(s.X / 0.14), 2)
        bid = np.floor((s.X + (np.floor(s.Z / 0.14) % 2) * 0.1) / 0.2) + np.floor(s.Z / 0.14) * 9
        S.put(s, s.Z <= top, np.where(hsh(bid) > 0.5, R(S, "stone"), P(S, "common", "plinth_dark")), 0.1)
    elif kind == "wattle":
        for x in (-0.45, -0.15, 0.15, 0.45):
            K.box(S, x - V, x + V, -V, V, 0, 0.78, R(S, "log"), 0.08)
        s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -V * 1.5, V * 1.5, 0.08, 0.7)
        weave = np.sin((s.X + 0.5) / 0.15 * math.pi + np.floor(s.Z / 0.07) * math.pi) * V
        S.put(s, (np.abs(s.Y - weave) <= V) & ((s.Z / 0.07) % 1 < 0.8), np.where(hsh(np.floor(s.Z / 0.07)) > 0.5, R(S, "straw"), R(S, "log")), 0.1)
    else:  # plank / gate
        for z in (0.25, 0.6):
            K.box(S, -0.5 - CAT.EX, 0.5 + CAT.EX, -V, V, z, z + 2 * V, R(S, "wood"), 0.1)
        for k in range(7):
            x = -0.45 + k * 0.15
            K.box(S, x - 1.5 * V, x + 1.5 * V, V, 2 * V, 0.05, 0.82 + 0.04 * (k % 2), R(S, "wood"), 0.12)
        if gate:
            s = S.sub(-0.45, 0.45, V, 2 * V, 0.25, 0.7)
            S.put(s, np.abs((s.X + 0.45) / 0.9 - (s.Z - 0.25) / 0.45) < 0.08, R(S, "woodd"), 0.1)
            K.box(S, -0.42, -0.38, -0.02, 0.04, 0.3, 0.36, R(S, "iron"), 0.03)
    return S


def fence_post(kind):
    S = sc(-0.15, 0.15, -0.15, 0.15, 1.0)
    if kind == "stone":
        K.stone_block(S, -0.12, 0.12, -0.12, 0.12, 0, 0.62, R(S, "stone"), P(S, "common", "plinth_dark"), rowh=0.14, blockw=0.12)
    else:
        K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, 0.9, R(S, "log" if kind == "wattle" else "woodd"), 0.1)
    return S


def fountain_body():
    S = sc(-1.6, 1.6, -1.6, 1.6, 2.2)
    d = D(S)
    LM.fountain(S, 0, 0, S.m, d)
    return S


def fountain_water(k):
    """Falling jets (4 frames): droplet bands slide down each jet."""
    S = sc(-1.0, 1.0, -1.0, 1.0, 1.4)
    for j in range(8):
        a = j * math.pi / 4
        for t in np.linspace(0, 1, 24):
            r = 0.82 + 0.25 * t
            z = 1.28 - 0.95 * t * t
            if ((t * 6 + k / 4.0) % 1) < 0.6:
                x, y = r * math.cos(a), r * math.sin(a)
                K.box(S, x - V, x + V, y - V, y + V, z - V, z + V, R(S, "water"), 0.06)
    return S


def gallows_piece():
    S = sc(-1.3, 1.3, -1.8, 1.0, 3.6)
    LM.gallows(S, 0.0, 0.0, D(S))
    return S


def haystack():
    S = sc(-0.6, 0.6, -0.6, 0.6, 1.3)
    s = S.sub(-0.55, 0.55, -0.55, 0.55, 0, 1.2)
    rr = np.hypot(s.X, s.Y)
    prof = 0.52 * np.sqrt(np.clip(1 - (s.Z / 1.2) ** 1.6, 0, 1))
    st = hsh(np.floor(np.arctan2(s.Y, s.X) / 0.08), np.floor(s.Z / 0.2))
    S.put(s, rr <= prof + 0.03 * st, np.where(st > 0.75, P(S, "village", "thatch_pale"), P(S, "village", "wheat")), 0.12)
    return S


def hitching_post():
    S = sc(-0.5, 0.5, -0.15, 0.15, 1.0)
    for x in (-0.4, 0.4):
        K.box(S, x - 2 * V, x + 2 * V, -2 * V, 2 * V, 0, 0.85, R(S, "woodd"), 0.1)
    K.box(S, -0.45, 0.45, -1.5 * V, 1.5 * V, 0.72, 0.8, R(S, "wood"), 0.1)
    K.box(S, -0.03, 0.03, -0.04, 0.04, 0.62, 0.74, R(S, "iron"), 0.03)
    return S


def laundry():
    S = sc(-0.55, 0.55, -0.05, 0.05, 1.9)
    s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.5 * V, 0.5 * V, 1.5, 1.8)
    S.put(s, np.abs(s.Z - (1.7 - 0.08 * (1 - (s.X / 0.5) ** 2))) < 0.5 * V, R(S, "rope"), 0.04)
    cols = ["red", "ochre", "blue", "cream", "green", "linen"]
    for k, x in enumerate((-0.35, -0.1, 0.15, 0.38)):
        z = 1.62 - 0.08 * (1 - (x / 0.5) ** 2)
        K.box(S, x - 0.1, x + 0.1, -0.5 * V, 0.5 * V, z - 0.3 - 0.06 * (k % 2), z, R(S, cols[(k * 2 + 1) % 6]), 0.1)
    return S


def market_cross():
    S = sc(-0.6, 0.6, -0.6, 0.6, 2.4)
    for k in range(3):
        a = 0.5 - k * 0.12
        K.stone_block(S, -a, a, -a, a, k * 0.15, (k + 1) * 0.15, R(S, "stone"), P(S, "civic", "plinth_dark"), rowh=0.15, blockw=0.3)
    K.box(S, -0.08, 0.08, -0.08, 0.08, 0.45, 2.0, P(S, "civic", "plinth_light"), 0.06)
    K.box(S, -0.3, 0.3, -0.06, 0.06, 1.6, 1.74, P(S, "civic", "plinth_light"), 0.06)
    return S


def notice_board():
    S = sc(-0.55, 0.55, -0.15, 0.15, 1.8)
    for x in (-0.42, 0.42):
        K.box(S, x - 2 * V, x + 2 * V, -V, V, 0, 1.6, R(S, "woodd"), 0.1)
    K.box(S, -0.42, 0.42, -V, V, 0.8, 1.5, R(S, "wood"), 0.1)
    for k, (x, z) in enumerate(((-0.25, 1.25), (0.05, 1.3), (0.25, 1.05), (-0.15, 0.95))):
        K.box(S, x - 0.09, x + 0.09, -1.5 * V, -V, z - 0.12, z + 0.12, R(S, "cream" if k % 2 else "linen"), 0.06)
    s = S.sub(-0.5, 0.5, -0.12, 0.12, 1.5, 1.72)
    S.put(s, (s.Z - 1.5) < (0.12 - np.abs(s.Y)) * 1.5, R(S, "woodd"), 0.1)
    return S


def pole():
    S = sc(-0.15, 0.15, -0.15, 0.15, 2.6)
    K.box(S, -1.5 * V, 1.5 * V, -1.5 * V, 1.5 * V, 0, 2.4, R(S, "woodd"), 0.08)
    K.box(S, -0.08, 0.08, -0.08, 0.08, 2.2, 2.42, R(S, "iron"), 0.04)
    K.box(S, -0.05, 0.05, -0.05, 0.05, 2.25, 2.37, P(S, "shared", "glow"), 0.04, glow=True)
    return S


def puddle(r):
    S = sc(-0.5, 0.5, -0.5, 0.5, 0.1)
    s = S.sub(-0.5, 0.5, -0.5, 0.5, 0, 0.5 * V + 0.01)
    rr = np.hypot(s.X / r, s.Y / (r * 0.7)) + 0.15 * hsh(np.floor(s.X / 0.1), np.floor(s.Y / 0.1))
    S.put(s, rr <= 1, np.where(rr > 0.85, R(S, "dirt"), R(S, "water")), 0.06)
    return S


def pile(kind):
    S = sc(-0.6, 0.6, -0.6, 0.6, 1.2)
    d = D(S)
    if kind == "crates":
        LM.crate(S, -0.15, 0.1, 0, 0.45, 0.42, d["wood"], d["iron"])
        LM.crate(S, 0.3, -0.1, 0, 0.38, 0.36, R(S, "wood"), R(S, "woodd"))
        LM.crate(S, -0.1, 0.1, 0.42, 0.36, 0.34, R(S, "wood"), R(S, "woodd"))
    else:
        for k, (x, y, z) in enumerate(((-0.2, 0.1, 0.2), (0.15, 0.15, 0.2), (0.0, -0.18, 0.2), (-0.03, 0.05, 0.5))):
            K.blob(S, x, y, z, 0.19, 0.17, 0.2, [R(S, "linen")], seed=k, rough=0.12)
    return S


def stocks():
    S = sc(-0.6, 0.6, -0.3, 0.3, 1.3)
    for x in (-0.45, 0.45):
        K.box(S, x - 2 * V, x + 2 * V, -2 * V, 2 * V, 0, 1.0, R(S, "woodd"), 0.1)
    s = S.sub(-0.5, 0.5, -0.06, 0.06, 0.65, 0.95)
    holes = ((np.hypot(s.X - 0.25, s.Z - 0.8) < 0.06) | (np.hypot(s.X + 0.25, s.Z - 0.8) < 0.06) | (np.hypot(s.X, s.Z - 0.8) < 0.09))
    S.put(s, ~holes, R(S, "wood"), 0.1)
    S.put(s, (np.abs(s.Z - 0.8) < 0.5 * V) & ~holes, R(S, "woodd"), 0.04)
    return S


def well():
    S = sc(-0.7, 0.7, -0.7, 0.7, 2.4)
    s = S.sub(-0.6, 0.6, -0.6, 0.6, 0, 0.75)
    rr = np.hypot(s.X, s.Y)
    blk = np.floor((np.arctan2(s.Y, s.X) + math.pi) / (2 * math.pi) * 14 + (np.floor(s.Z / 0.15) % 2) * 0.5)
    S.put(s, (rr <= 0.55) & (rr > 0.38), np.where(hsh(blk, np.floor(s.Z / 0.15)) > 0.5, R(S, "stone"), P(S, "common", "plinth_dark")), 0.08)
    S.put(s, (rr <= 0.38) & (s.Z < 0.5), R(S, "water"), 0.04)
    for x in (-0.5, 0.5):
        K.box(S, x - 2 * V, x + 2 * V, -2 * V, 2 * V, 0.6, 1.7, R(S, "woodd"), 0.1)
    K.box(S, -0.55, 0.55, -V, V, 1.4, 1.46, R(S, "log"), 0.08)
    K.box(S, -0.01, 0.01, -0.01, 0.01, 0.9, 1.4, R(S, "rope"), 0.04)
    K.cyl(S, 0, 0, 0.08, 0.75, 0.92, R(S, "wood"))
    K.roofs(S, [K.gable(-0.68, 0.68, -0.4, 0.4, 1.62, 0.9, "x", T=0.12, style="tile", pal="common", seed=5, tw=0.25)])
    K.paint_roofs(S)
    return S


def hide_rack():
    S = sc(-0.6, 0.6, -0.3, 0.3, 1.5)
    F_drying_rack(S, hides=True)
    return S


def brazier_piece():
    S = sc(-0.4, 0.4, -0.4, 0.4, 1.3)
    d = D(S)
    LM.brazier(S, 0, 0, 0, d["iron"], d["fire"])
    return S


def stall_piece(col):
    S = sc(-0.75, 1.75, -0.75, 0.75, 2.4)
    d = D(S)
    LM.stall(S, 0.5, 0.0, d[col], d, goods={"red": "red", "ochre": "gold", "blue": "cloth"}[col], seed=2)
    return S


def props_sheet():
    P_ = []
    P_ += lr("ale_stake", ale_stake, {"kind": "edge"})
    P_ += lr("awning", awning_edge, {"kind": "edge"})
    for n in (1, 2, 3):
        for col in ("red", "blue", "ochre"):
            P_ += lr(f"awning{n}_{col}", (lambda n=n, col=col: awning_piece(n, col)),
                     {"kind": "edge", "span": n, "extends": "+X (L) / +Y (R)", "note": "over shop bays"})
    P_ += lr("lantern_wall", lantern, {"kind": "edge", "lit": True, "note": "wall or gate lantern"})
    P_.append(("lantern_post", lambda: lantern(True), {"kind": "cell", "lit": True}))
    P_.append(("brazier", brazier_piece, {"kind": "cell", "fire": "fire_small"}))
    P_ += [("crates", lambda: pile("crates"), {"kind": "cell"}), ("sacks", lambda: pile("sacks"), {"kind": "cell"})]
    for kind in ("plank", "stone", "wattle"):
        P_ += lr(f"fence_{kind}", (lambda kind=kind: fence(kind)), {"kind": "edge"})
        P_.append((f"fence_{kind}_post", (lambda kind=kind: fence_post(kind)), {"kind": "vertex"}))
    P_ += lr("fence_gate", lambda: fence("plank", True), {"kind": "edge"})
    P_.append(("fountain", fountain_body, {"kind": "cell", "cells": [2, 2], "anim": "fountain_water", "anchor_at": "footprint centre"}))
    P_ += [(f"fountain_water_{k}", (lambda k=k: fountain_water(k)), {"kind": "fx", "frame": k, "frames": 4}) for k in range(4)]
    P_ += lr("gallows", gallows_piece, {"kind": "cell", "cells": [2, 2], "anchor_at": "footprint centre"})
    P_.append(("haystack", haystack, {"kind": "cell"}))
    P_ += lr("hide_rack", hide_rack, {"kind": "cell"})
    P_ += lr("hitching_post", hitching_post, {"kind": "cell"})
    P_ += lr("laundry", laundry, {"kind": "edge", "z_note": "line ends 1.7 units up"})
    P_.append(("market_cross", market_cross, {"kind": "cell"}))
    P_ += lr("notice_board", notice_board, {"kind": "cell"})
    P_.append(("pole", pole, {"kind": "cell"}))
    P_ += [("puddle", lambda: puddle(0.42), {"kind": "cell"}), ("puddle_small", lambda: puddle(0.24), {"kind": "cell"})]
    for t in sorted(ICONS):
        P_ += lr(f"sign_{t}", (lambda t=t: sign(t)), {"kind": "edge", "trade": t})
    P_ += lr("sign_bracket", lambda: sign(None), {"kind": "edge"})
    for col in ("blue", "ochre", "red"):
        P_ += lr(f"stall_{col}", (lambda col=col: stall_piece(col)), {"kind": "cell", "cells": [2, 1]})
    P_ += lr("stocks", stocks, {"kind": "cell"})
    P_.append(("well", well, {"kind": "cell"}))
    P_.append(("bench", lambda: furn_scene("bench"), {"kind": "cell"}))
    return P_


# =====================================================================================================
# K. dressing: per-trade clutter outside, anchored on cells (wall-mounted ones are edge pieces)
# =====================================================================================================
def dress(fn, size=0.7, h=2.0):
    def run():
        S = sc(-size, size, -size, size, h)
        fn(S)
        return S
    return run


def D_coal_heap(S):
    s = S.sub(-0.4, 0.4, -0.4, 0.4, 0, 0.35)
    rr = np.hypot(s.X, s.Y)
    S.put(s, s.Z < 0.32 * (1 - rr / 0.4) + 0.04 * hsh(np.floor(s.X / 0.07), np.floor(s.Y / 0.07)), R(S, "coal"), 0.18)


def D_logs(S):
    for k, (y, z) in enumerate(((-0.25, 0.12), (0.0, 0.12), (0.25, 0.12), (-0.12, 0.33), (0.13, 0.33))):
        s = S.sub(-0.45, 0.45, y - 0.12, y + 0.12, z - 0.12, z + 0.12)
        rr = np.hypot(s.Y - y, s.Z - z)
        S.put(s, rr <= 0.11, np.where(np.abs(s.X) > 0.42, R(S, "endgrain"), R(S, "log")), 0.1)


def D_sawhorse(S):
    K.box(S, -0.4, 0.4, -V, V, 0.55, 0.62, R(S, "wood"), 0.1)
    for x in (-0.3, 0.3):
        s = S.sub(x - V, x + V, -0.2, 0.2, 0, 0.56)
        S.put(s, np.abs(np.abs(s.Y) - (0.56 - s.Z) * 0.3) < V, R(S, "woodd"), 0.08)
    K.box(S, -0.45, 0.2, -0.1, 0.1, 0.62, 0.78, R(S, "log"), 0.1)


def D_bolts(S):
    cols = ["red", "blue", "ochre", "cream", "purple"]
    for k in range(5):
        x = -0.36 + k * 0.18
        s = S.sub(x - 0.08, x + 0.08, -0.25, 0.25, 0, 0.18)
        S.put(s, np.hypot(s.X - x, s.Z - 0.09) <= 0.085, R(S, cols[k]), 0.08)


def D_bottles(S):
    K.box(S, -0.35, 0.35, -0.15, 0.15, 0, 0.5, R(S, "woodd"), 0.08)
    mags = set()
    for k in range(6):
        x = -0.28 + k * 0.11
        m = R(S, ("purple", "green", "blue")[k % 3])
        mags.add(m)
        K.cyl(S, x, 0, 0.04, 0.5, 0.62 + 0.05 * (k % 2), m)
        s = S.sub(x - 0.05, x + 0.05, -0.05, 0.05, 0.5, 0.6)
        S.glow[s.sl] |= S.occ[s.sl] & (S.mat[s.sl] == m)
    S.magic_mats = mags


def D_herbs(S):
    K.box(S, -0.4, 0.4, -0.1, -0.06, 1.9, 1.95, R(S, "woodd"), 0.06)
    for k in range(6):
        x = -0.33 + k * 0.13
        K.blob(S, x, -0.08, 1.7, 0.05, 0.04, 0.15, [P(S, "shared", "foliage_1"), P(S, "shared", "foliage_3"), R(S, "ochre"), P(S, "shared", "flower_lavender")], seed=k)


def D_kegs(S):
    for k, (x, y) in enumerate(((-0.25, 0.0), (0.25, 0.0))):
        LM.barrel(S, x, y, R(S, "wood"), R(S, "iron"), r=0.2, h=0.5)
    LM.barrel(S, 0, 0.0, R(S, "wood"), R(S, "iron"), r=0.18, h=0.44, z0=0.5)


def D_hay_bales(S):
    for k, (x, y, z) in enumerate(((-0.2, 0, 0), (0.2, 0, 0), (0, 0, 0.36))):
        s = S.sub(x - 0.19, x + 0.19, y - 0.3, y + 0.3, z, z + 0.36)
        st = hsh(np.floor(s.X / V) * 1.3, np.floor(s.Y / 0.12) + k)
        S.put(s, ones(s), np.where(st > 0.7, P(S, "village", "thatch_pale"), P(S, "village", "wheat")), 0.12)


def D_barrels(n):
    def f(S):
        pos = [(0, 0), (0.3, 0.15), (-0.25, 0.2)][:n]
        for k, (x, y) in enumerate(pos):
            LM.barrel(S, x, y, R(S, "wood"), R(S, "iron"), r=0.2 - 0.02 * k, h=0.52 - 0.05 * k)
    return f


def D_crates(n):
    def f(S):
        pos = [(0, 0, 0, 0.42), (0.35, 0.1, 0, 0.34), (0.05, 0.05, 0.42, 0.3)][:n]
        for x, y, z, w in pos:
            LM.crate(S, x, y, z, w, w * 0.92, R(S, "wood"), R(S, "woodd"))
    return f


def D_sacks(n):
    def f(S):
        for k, (x, y, z) in enumerate(((0, 0, 0.18), (0.3, 0.12, 0.16), (0.12, 0.05, 0.45))[:n]):
            K.blob(S, x, y, z, 0.18, 0.16, 0.19, [R(S, "linen")], seed=k + 3, rough=0.12)
    return f


def D_tool_rack(S):
    S2 = S
    F_tool_rack(S2)


def D_trough(S):
    F_trough(S)


def D_dye_vats(S):
    for k, (x, col) in enumerate(((-0.25, "purple"), (0.25, "blue"))):
        K.cyl(S, x, 0, 0.22, 0, 0.42, R(S, "wood"))
        K.cyl(S, x, 0, 0.18, 0.36, 0.4, R(S, col))


def dressing_sheet():
    P_ = []
    for nm, fn in (("anvil_out", F_anvil), ("coal_heap", D_coal_heap), ("quench_barrel", F_quench_tub),
                   ("log_pile", D_logs), ("sawhorse", D_sawhorse), ("cloth_bolts", D_bolts), ("dye_vats", D_dye_vats),
                   ("glow_bottles", D_bottles), ("keg_stack", D_kegs), ("tavern_bench", F_bench), ("trough_out", D_trough),
                   ("hay_bales", D_hay_bales), ("chopping_block_out", F_chopping_block)):
        P_.append((nm, dress(fn), {"kind": "cell"}))
    for n in (1, 2, 3):
        P_ += [(f"barrels_{n}", dress(D_barrels(n)), {"kind": "cell"}), (f"crates_{n}", dress(D_crates(n), h=1.4), {"kind": "cell"}),
               (f"sacks_{n}", dress(D_sacks(n)), {"kind": "cell"})]
    P_ += lr("tool_rack_out", dress(D_tool_rack), {"kind": "edge", "note": "against the outside of a wall"})
    P_ += lr("herbs_hanging", dress(D_herbs, h=2.2), {"kind": "edge"})
    P_ += lr("drying_hides", dress(lambda S: F_drying_rack(S, hides=True)), {"kind": "edge"})
    return P_


# =====================================================================================================
# L. greenery
# =====================================================================================================
LEAF = ("foliage_1", "foliage_2", "foliage_3")


def leaves(S):
    return [P(S, "shared", k) for k in LEAF]


def flowers(S):
    return [P(S, "shared", k) for k in ("flower_red", "flower_gold", "flower_rose", "flower_lavender")]


def ivy_piece(level, vine=False):
    """Ivy (or flowering vine) on a wall face: edge overlay drawn over the L wall's -Y face."""
    zmax = (0.9, 1.7, 2.5)[level - 1]
    S = sc(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.12, 0.0, zmax + 0.2)
    K.ivy(S, "-y", -CAT.W + 0.09, -0.48, 0.48, zmax, leaves(S), seed=level * 3 + vine, strands=5 + level, spread=0.16)
    if vine:
        s = S.sub(-0.6, 0.6, -0.12, 0.0, 0, zmax)
        fl = S.occ[s.sl] & (hsh(s.key, 5) < 0.18)
        S.put(s, fl, np.array(flowers(S))[(hsh(s.key, 8) * 4).astype(int) % 4], 0.1)
    return S


def flower_box_piece(col):
    S = sc(-0.4, 0.4, -0.2, 0.0, 0.4)
    fl = flowers(S)
    pick = {"red": [fl[0], fl[2]], "gold": [fl[1], fl[3]]}[col]
    K.flower_box(S, "-y", -0.01, 0.0, 0.0, 0.6, R(S, "woodd"), leaves(S), pick, seed=3 if col == "red" else 7)
    return S


def shrub(k):
    S = sc(-0.55, 0.55, -0.55, 0.55, 1.2)
    rx = (0.3, 0.42, 0.36)[k]
    K.blob(S, 0, 0, rx * 0.9, rx, rx * 0.9, rx * 0.95, leaves(S), seed=k * 5 + 1, flowers=flowers(S) if k == 2 else None,
           fprob=0.12 if k == 2 else 0.0)
    return S


def hedge(corner=False):
    S = sc(-0.55, 0.55, -0.55, 0.55, 0.9)
    s = S.sub(-0.5 - CAT.EX, 0.5 + CAT.EX, -0.22, 0.22, 0, 0.75) if not corner else S.sub(-0.22, 0.22, -0.22, 0.22, 0, 0.75)
    nz = hsh(np.floor(s.X / 0.09) * 3.1 + np.floor(s.Y / 0.09) * 1.7 + np.floor(s.Z / 0.09) * 5.3, 2)
    m = (np.abs(s.Y) < 0.2 - 0.04 * nz) & (s.Z < 0.72 - 0.05 * nz)
    if corner:
        m &= np.abs(s.X) < 0.2 - 0.04 * nz
    lv = np.array(leaves(S))[(hsh(s.key, 4) * 3).astype(int) % 3]
    S.put(s, m, lv, 0.12)
    return S


def small_tree(k):
    S = sc(-0.9, 0.9, -0.9, 0.9, 3.0)
    K.box(S, -2 * V, 2 * V, -2 * V, 2 * V, 0, 1.3, R(S, "log"), 0.1)
    K.blob(S, 0, 0, 1.75 + 0.2 * k, 0.6 + 0.1 * k, 0.6, 0.62, leaves(S), seed=k * 7 + 2,
           flowers=[P(S, "shared", "flower_rose")] if k == 1 else None, fprob=0.08 if k == 1 else 0.0)
    return S


def planter(k):
    S = sc(-0.4, 0.4, -0.4, 0.4, 1.0)
    if k == 1:
        K.cyl(S, 0, 0, 0.24, 0, 0.36, R(S, "clay"), rfn=lambda Z: 0.18 + 0.08 * Z / 0.36)
    else:
        K.box(S, -0.3, 0.3, -0.3, 0.3, 0, 0.32, R(S, "stone"), 0.08)
    K.blob(S, 0, 0, 0.45, 0.22, 0.22, 0.18, leaves(S), seed=k + 5, flowers=flowers(S), fprob=0.25)
    return S


def court_tree():
    """Courtyard / square tree in a stone kerb ring."""
    S = sc(-1.0, 1.0, -1.0, 1.0, 3.4)
    s = S.sub(-0.62, 0.62, -0.62, 0.62, 0, 0.2)
    rr = np.hypot(s.X, s.Y)
    bid = np.floor((np.arctan2(s.Y, s.X) + math.pi) / (2 * math.pi) * 10)
    S.put(s, (rr <= 0.6) & (rr > 0.44), np.where(hsh(bid, 2) > 0.5, R(S, "stone"), P(S, "common", "plinth_dark")), 0.08)
    S.put(s, (rr <= 0.44) & (s.Z < 0.14), R(S, "dirt"), 0.12)
    K.box(S, -2.5 * V, 2.5 * V, -2.5 * V, 2.5 * V, 0, 1.6, R(S, "log"), 0.1)
    K.blob(S, 0, 0, 2.15, 0.78, 0.74, 0.68, leaves(S), seed=17)
    return S


def greenery_sheet():
    P_ = []
    for lvl in (1, 2, 3):
        P_ += lr(f"ivy_{lvl}", (lambda lvl=lvl: ivy_piece(lvl)), {"kind": "edge", "overlay": True})
        P_ += lr(f"vine_{lvl}", (lambda lvl=lvl: ivy_piece(lvl, True)), {"kind": "edge", "overlay": True})
    for col in ("red", "gold"):
        P_ += lr(f"flower_box_{col}", (lambda col=col: flower_box_piece(col)), {"kind": "edge", "note": "under a window sill"})
    P_ += [(f"shrub_{k + 1}", (lambda k=k: shrub(k)), {"kind": "cell"}) for k in range(3)]
    P_ += lr("hedge", hedge, {"kind": "edge"})
    P_.append(("hedge_corner", lambda: hedge(True), {"kind": "vertex"}))
    P_ += [(f"tree_small_{k + 1}", (lambda k=k: small_tree(k)), {"kind": "cell"}) for k in range(2)]
    P_.append(("tree_court", court_tree, {"kind": "cell", "note": "in a stone kerb ring"}))
    P_ += [(f"planter_{k}", (lambda k=k: planter(k)), {"kind": "cell"}) for k in (1, 2)]
    return P_


# =====================================================================================================
# The catalogue: game sheet name -> piece list. Family letters for the reports.
# =====================================================================================================
CATALOG = {}
for _s in SETS:
    CATALOG[f"walls_{_s}"] = (lambda s=_s: walls_sheet(s))
    CATALOG[f"roofs_{_s}"] = (lambda s=_s: roofs_sheet(s))
CATALOG.update(furniture=furniture_sheet, props=props_sheet, terrain=terrain_sheet, fort=fort_sheet,
               docks_farm=docks_farm_sheet, dressing=dressing_sheet, greenery=greenery_sheet)


def family_of(sheet, pid):
    """Spec family letter of a piece (for counts)."""
    if sheet.startswith("walls_"):
        return "N" if pid.split("_")[0] in ("porch", "balcony", "lean", "jetty", "buttress") and not pid.startswith("jetty_L") \
            and not pid.startswith("jetty_R") else "A"
    if sheet.startswith("roofs_"):
        return "B"
    if sheet == "terrain":
        return "C" if pid.startswith("floor_") else ("D" if pid.startswith(("stairs_", "ladder", "trapdoor")) else "H")
    if sheet == "fort":
        return "E" if any(k in pid for k in ("leaves", "portcullis")) else "I"
    return {"furniture": "F", "props": "G", "docks_farm": "J", "dressing": "K", "greenery": "L"}.get(sheet, "?")
