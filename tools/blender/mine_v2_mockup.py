"""Tier-1 mock-up of the redesigned mine chamber (720x1280 at in-game pixel scale). Round 2.

    KIT_ART_SCALE=1.4286 blender -b --python tools/blender/mine_v2_mockup.py -- scene <A|B> <out.png> [--pct=100] [--samples=16]
    blender -b --python tools/blender/mine_v2_mockup.py -- prep_ref <ref.jpg> <out.png>   (720x1280 canvas)

A: back walls 2.5 cells tall; B: 1.5 (rising to 2.9 round the tunnel mouth). Local frame: u = screen right,
v = away from the camera. KIT_ART_SCALE 1.4286 = art scale 2 x the default camera zoom 0.7143, i.e. the
render is at in-game phone pixels. The chamber is rendered day-lit (common.lights), then the game's
lighting is emulated in numpy: ambient multiply + additive radial pools (Light2D-like add).
"""
import math
import os
import sys
import time

import bpy
import mathutils
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import mine_kit as K  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
args = sys.argv[sys.argv.index("--") + 1:]
CMD = args[0]
S2 = math.sqrt(2.0)
W, H_PX = 720, 1280
FEET = (360, 640)
HERO_SCALE = 0.7143


def opt(name, default):
    for a in args:
        if a.startswith(f"--{name}="):
            return type(default)(a.split("=", 1)[1])
    return default


def to_world(u, v, z=0.0):
    return ((u - v) / S2, (u + v) / S2, z)


def load_region(path, x, y, w, h):
    img = bpy.data.images.load(path)
    iw, ih = img.size
    arr = np.empty(iw * ih * 4, np.float32)
    img.pixels.foreach_get(arr)
    arr = arr.reshape(ih, iw, 4)[::-1]
    out = arr[y:y + h, x:x + w].copy()
    bpy.data.images.remove(img)
    return out


def hero_frame():
    """Hero sprite (base + clothes, SE, stance frame 0) on a 200x200 canvas, feet at (100, 170)."""
    import json
    layers = os.path.join(ROOT, "assets", "rendered", "layers")
    canvas = np.zeros((200, 200, 4), np.float32)
    for name in ("hero_m_base", "hero_m_clothes"):
        j = json.load(open(os.path.join(layers, name + ".json")))
        _, x, y, w, h, ox, oy = j["anims"]["stance"][5][0]
        reg = load_region(os.path.join(layers, name + ".png"), x, y, w, h)
        py, px = 170 + oy, 100 + ox
        sl = canvas[py:py + h, px:px + w]
        a = reg[..., 3:4]
        sl[..., :3] = reg[..., :3] * a + sl[..., :3] * (1 - a)
        sl[..., 3:4] = a + sl[..., 3:4] * (1 - a)
    return canvas, (-100, -170)


def prep_ref():
    src, out = args[1], args[2]
    img = bpy.data.images.load(src)
    iw, ih = img.size
    nh = round(ih * W / iw)
    img.scale(W, nh)
    arr = np.array(img.pixels[:], np.float32).reshape(nh, W, 4)[::-1]
    canvas = np.zeros((H_PX, W, 4), np.float32)
    canvas[..., :3] = 0.07
    canvas[..., 3] = 1
    y0 = (H_PX - nh) // 2
    canvas[y0:y0 + nh] = arr
    C.save_rgba(canvas, out)
    print("ref ->", out)


def scene_main():
    variant, out = args[1], args[2]
    H_BACK = 2.5 if variant == "A" else 1.5
    pct = opt("pct", 100)
    t0 = time.time()
    C.reset()
    scene = bpy.context.scene
    scene.cycles.samples = opt("samples", 16)
    scene.render.resolution_percentage = pct
    cam = C.camera(W, H_PX, base_from_bottom=H_PX - FEET[1], ss=1)
    C.lights(strength=3.6)
    root = bpy.data.objects.new("chamber", None)
    root.rotation_euler = (0, 0, math.radians(45))
    scene.collection.objects.link(root)
    objs = []

    def keep(o):
        if isinstance(o, (list, tuple)):
            for x in o:
                keep(x)
            return
        o.parent = root
        objs.append(o)

    # --- the chamber: cells -> smooth field -------------------------------------------------
    rs = np.random.RandomState(5)
    VC, AU, AV = -6.2, 4.4, 9.0
    cells = set()
    for x in range(-15, 16):
        for y in range(-15, 16):
            u, v = (x + y) / S2, (y - x) / S2
            d = math.hypot(u / AU, (v - VC) / AV)
            d = min(d, math.hypot((u + 3.2) / 2.3, (v + 10.4) / 2.2) * 0.97, math.hypot((u - 3.4) / 1.9, (v + 8.0) / 3.0))
            if d < 1.0 + 0.05 * math.sin(u * 2.1 + v * 1.3):
                cells.add((x, y))
    print("cells", len(cells), flush=True)
    field = K.CellField(cells, res=8, sigma=0.9)

    STEP = 1.0 / 84.0
    u0, u1, v0, v1 = -6.4, 6.4, -17.0, 6.0
    nu, nv = int((u1 - u0) / STEP) + 1, int((v1 - v0) / STEP) + 1
    U = (u0 + np.arange(nu, dtype=np.float32) * STEP)[:, None] * np.ones((1, nv), np.float32)
    Vg = (v0 + np.arange(nv, dtype=np.float32) * STEP)[None, :] * np.ones((nu, 1), np.float32)
    X, Y = (U - Vg) / S2, (U + Vg) / S2
    sd = field.sample(X, Y)
    del X, Y
    val = ((Vg - VC) / AV) / np.maximum(np.hypot(U / AU, (Vg - VC) / AV), 1e-3) + 0.22 * K.fbm(U, Vg, 3.0, 2, 41)
    wb = K.smoothstep(-0.20, 0.55, val)

    # --- two tunnel mouths in the back wall: arrival (level) and the way down (sloping, covered) ----
    MOUTHS = [dict(u=-0.1, hw=0.85, open=2.4, slope=0.0, length=3.0, HM=2.95),
              dict(u=-2.9, hw=0.78, open=2.0, slope=0.7, length=2.7, HM=2.6)]
    Hbump = np.zeros_like(U)
    thick = np.full(U.shape, 0.9, np.float32)
    for m in MOUTHS:
        ci = int((m["u"] - u0) / STEP)
        m["ve0"] = float(v0 + np.nonzero(sd[ci, :] > 0.0)[0].max() * STEP)
        g = np.exp(-(((U - m["u"]) / 2.0) ** 2 + ((Vg - (m["ve0"] + 1.0)) / 2.2) ** 2))
        Hbump = Hbump + g * max(0.0, m["HM"] - H_BACK)
        thick = thick + 2.6 * np.exp(-(((U - m["u"]) / 2.4) ** 2 + ((Vg - (m["ve0"] + 2.0)) / 3.0) ** 2))
    res = K.cave_height(U, Vg, sd, wb, H_BACK, H_front=0.42, seed=3, rim_back=thick, rim_front=0.35,
                        centre=(0.0, VC), radii=(AU, AV), Hbump=Hbump)
    z, floorw, rim, sdn = res["z"], res["floorw"], res["rim"], res["sdn"]
    void = res["void"]
    e_arr, w_arr, H_arr = res["e"], res["w"], res["H"]
    # everything above the wall line fades to black within 0.3 u of the top edge
    topfade = K.smoothstep(w_arr, w_arr + 0.3, e_arr)
    z_orig = z.copy()
    cm_all = np.zeros_like(U)
    dark = np.zeros_like(U)
    for k_, m in enumerate(MOUTHS):
        ci = int((m["u"] - u0) / STEP)
        ve = float(v0 + np.nonzero(sdn[ci, :] > 0.0)[0].max() * STEP)
        m["ve"] = ve
        hw, UMk = m["hw"], m["u"]
        edge = K.fbm(U, Vg, 0.6, 3, 77 + k_) * 0.14
        cu = 1 - K.smoothstep(hw - 0.10, hw + 0.10, np.abs(U - UMk + edge))
        cv = K.smoothstep(ve - 0.55, ve - 0.45, Vg) * (1 - K.smoothstep(ve + m["length"] + 0.05, ve + m["length"] + 0.15, Vg))
        cmk = cu * cv
        zfl = -m["slope"] * np.clip(Vg - ve, 0, None)
        z = z * (1 - cmk) + zfl * cmk
        floorw = np.maximum(floorw, cmk)
        rim = rim * (1 - cmk)
        inr = (1 - K.smoothstep(hw + 0.1, hw + 0.45, np.abs(U - UMk))) * K.smoothstep(ve + 0.2, ve + 0.9, Vg) * (1 - K.smoothstep(ve + m["length"] + 1.2, ve + m["length"] + 2.0, Vg))
        d0 = 0.35 if k_ == 1 else -0.3
        dark = np.maximum(dark, np.maximum(cmk * K.smoothstep(ve + d0, ve + 1.6 + 0.5 * k_, Vg) * (0.9 + 0.07 * k_), inr * 0.97))
        cm_all = np.maximum(cm_all, cmk)
    cm = cm_all
    tcm = np.zeros_like(U)
    UM, v_edge, hw, OPEN_H = MOUTHS[0]["u"], MOUTHS[0]["ve"], MOUTHS[0]["hw"], MOUTHS[0]["open"]
    vattr = np.maximum((void > 0.001).astype(np.float32), topfade) * (1 - cm_all)
    print("mouths", [(m["u"], round(m["ve"], 2)) for m in MOUTHS], flush=True)

    # winding cart track: arrival mouth -> across the floor -> down the sloping tunnel
    M2 = MOUTHS[1]
    P = np.array([(UM, v_edge - 0.1), (0.9, 1.5), (0.5, 0.5), (-1.0, 0.9), (M2["u"] + 0.1, M2["ve"] - 0.35)], np.float32)

    def cr(pts, n=14):
        out_ = []
        p = np.vstack([pts[0], pts, pts[-1]])
        for i in range(1, len(p) - 2):
            for t in np.linspace(0, 1, n, endpoint=False):
                out_.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t
                                   + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
        out_.append(pts[-1])
        return np.array(out_, np.float32)
    path = cr(P)
    dist = np.full(U.shape, 9.0, np.float32)
    for a_, b_ in zip(path[:-1], path[1:]):
        ab = b_ - a_
        t = np.clip(((U - a_[0]) * ab[0] + (Vg - a_[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.hypot(U - (a_[0] + t * ab[0]), Vg - (a_[1] + t * ab[1]))
        dist = np.minimum(dist, d)
    pat = 1 - K.smoothstep(0.24, 0.38, dist + 0.07 * K.fbm(U, Vg, 0.4, 3, 55))
    pat = pat * floorw
    z = z - 0.02 * pat * (z > -0.01)
    foot = (1 - K.smoothstep(0.0, 0.55, sdn)) * (sdn > 0)
    z = K.quantise(z)
    print("field done %.1fs" % (time.time() - t0), flush=True)

    cave = K.cave_material("cave", 3)
    ground = K.grid_mesh("cave", z, u0, v0, STEP, {"floorw": floorw, "rim": rim, "path": pat, "void": vattr,
                                                   "foot": foot.astype(np.float32), "dark": dark.astype(np.float32)})
    C.assign(ground, cave)
    keep(ground)

    def idx(u, v):
        return int(np.clip((u - u0) / STEP, 0, nu - 1)), int(np.clip((v - v0) / STEP, 0, nv - 1))

    def sdn_at(u, v):
        return sdn[idx(u, v)]

    def in_mouth(u, v, pad=1.0):
        return any(abs(u - m["u"]) < m["hw"] + pad and m["ve"] - 1.0 < v < m["ve"] + m["length"] + 1.0 for m in MOUTHS)

    def pat_at(u, v):
        i, j = idx(u, v)
        return pat[i, j] > 0.2, cm[i, j] > 0.01

    # --- wall features from the field: stalactite fringe, embedded ore + crystals --------------
    gu, gv = np.gradient(sdn, STEP, axis=(0, 1))
    gn = np.maximum(np.hypot(gu, gv), 1e-4)
    gu, gv = gu / gn, gv / gn  # points towards the floor
    wb_s = wb
    near_m = np.zeros(U.shape, bool)
    for m in MOUTHS:
        near_m |= (np.abs(U - m["u"]) < m["hw"] + 0.9) & (Vg > m["ve"] - 0.6) & (Vg < m["ve"] + m["length"] + 1.0)
    top_mask = (np.abs(e_arr - w_arr) < 0.011) & (wb_s > 0.3) & (cm < 0.01) & (z > 0.6) & ~near_m
    ci_, cj_ = np.nonzero(top_mask)
    sel = rs.permutation(len(ci_))
    taken = []
    st_parts = []
    for k in sel:
        i, j = ci_[k], cj_[k]
        pu, pv = u0 + i * STEP, v0 + j * STEP
        if any((pu - a) ** 2 + (pv - b) ** 2 < 0.10 ** 2 for a, b in taken):
            continue
        taken.append((pu, pv))
        zt = float(z[i, j])
        ln = (0.18 + rs.rand() ** 1.6 * 0.55) * (0.6 + H_arr[i, j] / 3.0)
        dlt = min(float(w_arr[i, j]) * (1 - (min(ln / max(H_arr[i, j], 0.5), 1.0)) ** (1 / 2.4)) + 0.04, 0.5)
        st_parts.append(K.stalactite_parts((pu - gu[i, j] * 0.02, pv - gv[i, j] * 0.02, zt - 0.02), ln, 0.035 + rs.rand() * 0.05,
                                           int(rs.randint(1000)), lean=(gu[i, j] * dlt, gv[i, j] * dlt)))
        if len(taken) >= 520:
            break
    print("stalactites", len(st_parts), flush=True)
    rock_m = K.cave_material("cave_loose", 9, veins=False)
    if st_parts:
        keep(K._merge("stalactites", st_parts, rock_m))
    ore1, ore2 = K.copper_ore_material("ore_cu"), C.flat_material("ore_fe", "#8e4a2a", 0.6)
    crystal_m = K.crystal_material()
    face = (e_arr > 0.05) & (e_arr < 0.9 * w_arr) & (z > 0.3) & (z < 0.85 * H_arr) & (wb_s > 0.2) & (cm < 0.01) & ~near_m
    fi, fj = np.nonzero(face)
    perm = rs.permutation(len(fi))
    cu_pts, fe_pts, cu_sz, fe_sz = [], [], [], []
    for k in perm[:70]:
        i, j = fi[k], fj[k]
        pu, pv, pz = u0 + i * STEP, v0 + j * STEP, float(z[i, j])
        tgt = (cu_pts, cu_sz) if rs.rand() < 0.6 else (fe_pts, fe_sz)
        for _ in range(rs.randint(3, 7)):
            ju, jv, jz = rs.normal(0, 0.09), rs.normal(0, 0.09), rs.normal(0, 0.10)
            tgt[0].append((pu + gu[i, j] * 0.03 + ju, pv + gv[i, j] * 0.03 + jv, pz + jz - 0.04))
            tgt[1].append(0.04 + rs.rand() * 0.06)
    keep(K.rubble("ore_cu", cu_pts, cu_sz, 61, ore1, 2, True))
    keep(K.rubble("ore_fe", fe_pts, fe_sz, 62, ore2, 2, True))
    # crystals only embedded in the walls, among the ore
    for n_, k in enumerate(perm[70:96]):
        i, j = fi[k], fj[k]
        pu, pv, pz = u0 + i * STEP, v0 + j * STEP, float(z[i, j])
        keep(K.crystal_cluster(f"crys{n_}", (pu + gu[i, j] * 0.04, pv + gv[i, j] * 0.04, pz - 0.03), 100 + n_, 4 + n_ % 2, 0.20, crystal_m))
    # wall-foot candidates for timbers, stalagmites, campfire (before the big arrays go)
    foot_mask = (sdn > 0.05) & (sdn < 0.09) & (cm < 0.01) & ~near_m
    fci, fcj = np.nonzero(foot_mask)
    foot_pts = [(u0 + i * STEP, v0 + j * STEP, float(wb[i, j]), float(gu[i, j]), float(gv[i, j])) for i, j in zip(fci[::3], fcj[::3])]
    z_face = z.copy()
    topfade_roof = topfade
    del e_arr, w_arr, H_arr, gn
    print("mesh+features built %.1fs" % (time.time() - t0), flush=True)

    wood, wood_d, iron = K.wood_material("timber"), K.wood_material("timber_d", True), K.iron_material()
    flame_m = K.flame_material()
    flames = []
    occupied = []

    def pick(cands, n, mind, pred=lambda c: True):
        out_ = []
        for c in [cands[i] for i in rs.permutation(len(cands))]:
            if not pred(c):
                continue
            if any(math.hypot(c[0] - a, c[1] - b) < mind for a, b in [(o[0], o[1]) for o in out_] + occupied):
                continue
            out_.append((c[0], c[1]) + tuple(c[2:]))
            if len(out_) >= n:
                break
        return out_

    # --- timber shoring along the walls: posts against the face, cap beam, torch on the timber --
    back = pick(foot_pts, 5, 2.4, lambda c: c[2] > 0.55 and not in_mouth(c[0], c[1], 1.4))
    side = pick(foot_pts, 5, 2.0, lambda c: c[2] < 0.6 and not in_mouth(c[0], c[1], 1.4))
    small = pick(foot_pts, 5, 1.4, lambda c: not in_mouth(c[0], c[1], 1.2))
    occupied.extend((c[0], c[1]) for c in back + side + small)
    bays = pick(foot_pts, 11, 2.3, lambda c: c[2] > 0.22 and not in_mouth(c[0], c[1], 1.6))
    for n_, (pu, pv, wbv, gx, gy) in enumerate(bays):
        tx, ty = -gy, gx  # along the wall
        ox, oy = -gx * 0.14, -gy * 0.14  # a little into the face
        i, j = idx(pu - gx * 0.3, pv - gy * 0.3)
        hp = float(np.clip(z_face[i, j] * 0.95, 0.6, 1.35))
        keep(K.timber_support(f"shore{n_}", pu + ox, pv + oy, 1.25, hp, math.atan2(ty, tx), 30 + n_, wood if n_ % 2 else wood_d, False, pw=0.14))
        occupied.append((pu, pv))
        sg = 1 if n_ % 2 else -1
        o, fp = K.torch(f"torch_b{n_}", (pu + ox * 0.4 + tx * 0.625 * sg + gx * 0.1, pv + oy * 0.4 + ty * 0.625 * sg + gy * 0.1, hp * 0.5), wood_d, flame_m, h=0.42)
        keep(o)
        flames.append(("torch", fp))
    # portal of the arrival mouth + torches mounted on its posts
    keep(K.timber_support("portal", UM, v_edge + 0.15, 1.72, OPEN_H, 0.0, 4, wood, True, pw=0.27))
    keep(K.timber_support("portal2", UM, v_edge + 1.7, 1.45, OPEN_H - 0.25, 0.0, 6, wood_d, False, pw=0.2))
    for sgn in (-1, 1):
        o, fp = K.torch(f"torch_m{sgn}", (UM + sgn * 0.9, v_edge - 0.12, 1.05), wood_d, flame_m, h=0.45)
        keep(o)
        flames.append(("torch", fp))
    # covered timber-framed tunnel down: portal + frames, smaller and lower with depth
    ve2, UM2, OH2, SL2 = M2["ve"], M2["u"], M2["open"], M2["slope"]
    keep(K.timber_support("portal_d", UM2, ve2 + 0.15, 1.56, OH2, 0.0, 14, wood, True, pw=0.24))
    for i, (a_, wd, hh) in enumerate([(0.9, 1.35, OH2 - 0.2), (1.5, 1.15, OH2 - 0.5), (2.05, 0.95, OH2 - 0.8)]):
        sp = K.timber_support(f"frame{i}", UM2, ve2 + a_, wd, hh, 0.0, 20 + i, wood_d, False, pw=0.17 - 0.02 * i)
        sp.location.z = -SL2 * a_
        keep(sp)
    for sgn in (-1, 1):
        o, fp = K.torch(f"torch_d{sgn}", (UM2 + sgn * 0.82, ve2 - 0.05, 1.0), wood_d, flame_m, h=0.45)
        keep(o)
        flames.append(("torch", fp))

    # --- stalagmites: only at wall feet and edges; a few big ones against the back walls --------
    back = pick(foot_pts, 5, 1.3, lambda c: c[2] > 0.55 and not in_mouth(c[0], c[1], 1.4))
    side = pick(foot_pts, 5, 1.2, lambda c: c[2] < 0.6 and not in_mouth(c[0], c[1], 1.4))
    small = pick(foot_pts, 5, 1.2, lambda c: not in_mouth(c[0], c[1], 1.2))
    for i, (pu, pv, wbv, gx, gy) in enumerate(back + side + small):
        h, r = (3.0 + rs.rand() * 0.6, 0.55) if i < len(back) else ((1.5 + rs.rand() * 0.5, 0.32) if i < len(back) + len(side) else (0.9 + rs.rand() * 0.4, 0.2))
        pu, pv = pu + gx * (0.35 + r * 0.5), pv + gy * (0.35 + r * 0.5)
        if any(pat_at(pu, pv)):
            continue
        keep(K.stalagmite(f"stal{i}", (pu, pv, 0.0), h, r, 10 + i, h > 1.0, rock_m))
        occupied.append((pu, pv))
        for j in range(2):
            a = rs.rand() * 6.28
            uu, vv = pu + math.cos(a) * r * 1.5, pv + math.sin(a) * r * 1.5
            if sdn_at(uu, vv) > 0.15 and not any(pat_at(uu, vv)):
                keep(K.stalagmite(f"stal{i}_{j}", (uu, vv, 0.0), 0.3 + rs.rand() * 0.35, 0.06 + rs.rand() * 0.04, 50 + i * 3 + j, False, rock_m))

    # roofs over both mouths: a second height-field patch = the original wall, front edge brought down to the lintel
    for m in MOUTHS:
        mu, mve, mhw, mop = m["u"], m["ve"], m["hw"], m["open"]
        ri0, rj0 = idx(mu - mhw - 0.45, mve - 0.02)
        ri1, rj1 = idx(mu + mhw + 0.45, mve + m["length"] + 0.2)
        zr = K.quantise(z_orig[ri0:ri1 + 1, rj0:rj1 + 1]) + 0.012
        Ur, Vr = U[ri0:ri1 + 1, rj0:rj1 + 1], Vg[ri0:ri1 + 1, rj0:rj1 + 1]
        wl = 1 - K.smoothstep(mhw + 0.05, mhw + 0.3, np.abs(Ur - mu))
        frt = K.smoothstep(mve, mve + 0.45, Vr + 0.05 * K.fbm(Ur, Vr, 0.4, 2, 5))
        zr = np.maximum(mop + (zr - mop) * (1 - wl * (1 - frt)), np.minimum(zr, mop))
        zero = np.zeros_like(zr)
        tf = np.maximum(topfade_roof[ri0:ri1 + 1, rj0:rj1 + 1], 0.0)
        roof = K.grid_mesh("roof", zr, u0 + ri0 * STEP, v0 + rj0 * STEP, STEP,
                           {"floorw": zero, "rim": zero, "path": zero, "void": tf, "foot": zero, "dark": zero})
        C.assign(roof, cave)
        keep(roof)
    # soft daylight deep inside the arrival tunnel: an emissive plane with a gradient (bright low and centre, fading up and out)
    dv_ = v_edge + 2.9
    plane = K.mesh_from_arrays("daylight", np.array([[UM - 0.8, dv_, 0], [UM + 0.8, dv_, 0], [UM + 0.8, dv_, 1.9], [UM - 0.8, dv_, 1.9]], np.float32),
                               np.array([[0, 3, 2, 1]], np.int32), False)
    dm, dnt, dbs = C._nodes("daylight")
    tcn = dnt.nodes.new("ShaderNodeTexCoord")
    sp_ = dnt.nodes.new("ShaderNodeSeparateXYZ")
    dnt.links.new(tcn.outputs["Object"], sp_.inputs["Vector"])
    zq_ = dnt.nodes.new("ShaderNodeMapRange")
    zq_.inputs["From Min"].default_value = 0.0
    zq_.inputs["From Max"].default_value = 1.9
    zq_.inputs["To Min"].default_value = 1.0
    zq_.inputs["To Max"].default_value = 0.0
    dnt.links.new(sp_.outputs["Z"], zq_.inputs["Value"])
    xq_ = dnt.nodes.new("ShaderNodeMapRange")
    xq_.inputs["From Min"].default_value = 0.0
    xq_.inputs["From Max"].default_value = 0.8
    xq_.inputs["To Min"].default_value = 1.0
    xq_.inputs["To Max"].default_value = 0.0
    ax_ = dnt.nodes.new("ShaderNodeMath")
    ax_.operation = "ABSOLUTE"
    off_ = dnt.nodes.new("ShaderNodeMath")
    off_.operation = "SUBTRACT"
    off_.inputs[1].default_value = UM
    dnt.links.new(sp_.outputs["X"], off_.inputs[0])
    dnt.links.new(off_.outputs[0], ax_.inputs[0])
    dnt.links.new(ax_.outputs[0], xq_.inputs["Value"])
    mu_ = dnt.nodes.new("ShaderNodeMath")
    mu_.operation = "MULTIPLY"
    dnt.links.new(zq_.outputs["Result"], mu_.inputs[0])
    dnt.links.new(xq_.outputs["Result"], mu_.inputs[1])
    pw2 = dnt.nodes.new("ShaderNodeMath")
    pw2.operation = "POWER"
    pw2.inputs[1].default_value = 1.6
    dnt.links.new(mu_.outputs[0], pw2.inputs[0])
    sc_ = dnt.nodes.new("ShaderNodeMath")
    sc_.operation = "MULTIPLY"
    sc_.inputs[1].default_value = 0.16
    dnt.links.new(pw2.outputs[0], sc_.inputs[0])
    dbs.inputs["Base Color"].default_value = (0, 0, 0, 1)
    dbs.inputs["Emission Color"].default_value = (0.6, 0.78, 1.0, 1)
    dnt.links.new(sc_.outputs[0], dbs.inputs["Emission Strength"])
    C.assign(plane, dm)
    keep(plane)

    # --- track: rails on sleepers along the dirt path and down the slope; the cart --------------
    tpath = [(p_[0], p_[1], 0.0) for p_ in path]
    for a_ in np.linspace(0.15, M2["length"] - 0.3, 10):
        tpath.append((UM2, ve2 - 0.35 + 0.35 + a_ - 0.0, -SL2 * a_))
    for o in K.rails("track", tpath, iron, wood_d, gauge=0.54, spacing=0.30):
        keep(o)
    k0 = len(path) * 3 // 10
    tu, tv = path[k0 + 1] - path[k0]
    keep(K.minecart("cart", (path[k0][0], path[k0][1], 0.04), math.atan2(-tu, tv), wood_d, iron, ore1, ore2))

    # --- campfire near the left wall ---------------------------------------------------------
    cf = pick(foot_pts, 1, 1.0, lambda c: c[0] < -2.0 and c[1] < -6.0 and not in_mouth(c[0], c[1], 1.0))
    cfp = cf[0] if cf else (-2.6, -9.0, 0, 0.3, 0.0)
    CF = (cfp[0] + cfp[3] * 0.85, cfp[1] + cfp[4] * 0.85)
    ring_pts = [(CF[0] + math.cos(a) * 0.42, CF[1] + math.sin(a) * 0.42, 0.0) for a in np.linspace(0, 6.28, 10, endpoint=False)]
    keep(K.rubble("fire_ring", ring_pts, [0.15] * 10, 71, rock_m, 2, True))
    logs = [K.chipped_box((CF[0], CF[1], 0.07), (0.7, 0.1, 0.1), a, 80 + i, 6, 0.01) for i, a in enumerate((0.3, 1.5, 2.6))]
    keep(K._merge("logs", logs, wood_d))
    fparts = []
    for i, (du, dv, hh) in enumerate([(0, 0, 0.42), (0.08, 0.05, 0.3), (-0.07, 0.03, 0.34), (0.02, -0.08, 0.26)]):
        for k, (r, dz) in enumerate([(0.09, 0.0), (0.07, 0.1), (0.045, 0.2), (0.025, 0.3)]):
            if dz < hh:
                fparts.append(K._box((CF[0] + du, CF[1] + dv, 0.14 + dz), (r * 2, r * 2, 0.11), k))
    keep(K._merge("campfire", fparts, flame_m))
    flames.append(("fire", (CF[0], CF[1], 0.35)))
    occupied.append(CF)

    # --- open floor: rounded pebbles, talus at the wall feet ----------------------------------
    pts, sizes = [], []
    tries = 0
    while len(pts) < 900 and tries < 40000:
        tries += 1
        u, v = rs.uniform(-4.6, 4.6), rs.uniform(-16.0, 2.9)
        s_ = sdn_at(u, v)
        if s_ < 0.03 or any(pat_at(u, v)) or math.hypot(u, v) < 0.55:
            continue
        near_wall = s_ < 0.8
        if not near_wall and rs.rand() < 0.86:
            continue
        pts.append((u, v, -0.02))
        sizes.append(0.03 + rs.rand() ** 2.2 * (0.34 if near_wall else 0.09))
    keep(K.rubble("rubble", pts, sizes, 5, rock_m, 2, True))
    bpy.context.view_layer.update()

    def px(u, v, z=0.0):
        p = world_to_camera_view(scene, cam, mathutils.Vector(to_world(u, v, z)))
        return p.x * W, (1 - p.y) * H_PX

    raw_path = out + ".raw.png"
    scene.render.filepath = raw_path
    bpy.ops.render.render(write_still=True)
    print("render %.1fs total" % (time.time() - t0), flush=True)
    if pct != 100:
        return

    img = C.load_rgba(raw_path)
    hero, off = hero_frame()
    n = int(round(200 * HERO_SCALE))
    pm = hero.copy()
    pm[..., :3] *= pm[..., 3:4]
    im = bpy.data.images.new("hs", 200, 200, alpha=True)
    im.pixels = np.ascontiguousarray(pm[::-1]).ravel()
    im.scale(n, n)
    pm = np.array(im.pixels[:], np.float32).reshape(n, n, 4)[::-1]
    bpy.data.images.remove(im)
    hero = np.concatenate([pm[..., :3] / np.maximum(pm[..., 3:4], 1e-4), pm[..., 3:4]], -1).astype(np.float32)
    hx, hy = FEET
    y0, x0 = hy - int(round(170 * HERO_SCALE)), hx - int(round(100 * HERO_SCALE))
    h, w = hero.shape[:2]
    a = hero[..., 3:4]
    yy, xx = np.mgrid[0:H_PX, 0:W].astype(np.float32)
    sh = np.clip(1 - np.hypot((xx - hx) / 19.0, (yy - hy) / 8.0), 0, 1)[..., None]
    al = img[..., 3:4]
    base = img[..., :3] * al
    base = base * (1 - 0.5 * sh * (al > 0.5))
    base[y0:y0 + h, x0:x0 + w] = hero[..., :3] * a + base[y0:y0 + h, x0:x0 + w] * (1 - a)

    pools = []
    for kind, fp in flames:
        x, y = px(fp[0], fp[1], fp[2]) if kind == "fire" else px(*fp)
        pools.append((x, y, 260 if kind == "fire" else 195, (0.78, 0.46, 0.22) if kind == "torch" else (1.0, 0.55, 0.24)))
    pools.append((hx, hy - 45, 330, (0.70, 0.46, 0.27)))
    mx, my = px(UM, v_edge + 2.2, 0.8)
    pools.append((mx, my + 45, 200, (0.22, 0.32, 0.46)))
    amb = (0.36, 0.33, 0.45)
    L = K.pools_lightmap(W, H_PX, amb, pools)
    lit = np.clip(base * L, 0, 1)
    for kind, fp in flames:
        x, y = px(fp[0], fp[1], fp[2]) if kind == "fire" else px(*fp)
        g = np.clip(1 - np.hypot(xx - x, yy - y) / (26 if kind == "fire" else 16), 0, 1) ** 2
        lit += g[..., None] * np.array([0.55, 0.28, 0.08], np.float32)
    final = np.zeros((H_PX, W, 4), np.float32)
    final[..., :3] = np.clip(lit, 0, 1)
    final[..., 3] = 1
    C.save_rgba(final, out)
    print("saved", out, "total %.1fs" % (time.time() - t0), flush=True)


if CMD == "scene":
    scene_main()
elif CMD == "prep_ref":
    prep_ref()
