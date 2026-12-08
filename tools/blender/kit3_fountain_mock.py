"""Tier-1 mock-up: the market square's 4x4 animated fountain (stone sprite + separate looping water frames).

    blender -b --python tools/blender/kit3_fountain_mock.py -- <out_dir> [--samples=14] [--frames=12] [--variants=a,b]
        [--work=<dir>] [--noanim]

Reuses the kit v3 renderer (kit3_render.render_piece: real Cycles lighting, object-index ownership, shadow and glow
sprites) by registering the new pieces in kit3_families' scene cache, so nothing in the kit files is edited.
  fs_<v>      stone body (basin, pedestal, bowls, finial), v = a (round two-tier) or b (lobed one-bowl, four lamps)
  fw_<v>_<k>  water frame k, rendered with the stone visible (it shades and shadows the water) but keeping only
              its own pixels, so the stone sprite and the water frames stack at the same anchor.
Writes fountain_still.png (today's code-drawn fountain | variant a | variant b, with the hero, 1:1 phone px),
fountain_loop.gif (variant a, phone px, dusk half), plus sprites and timings in <out_dir>/work.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_render as R  # noqa: E402
import kit3_families as F3  # noqa: E402
import kit3_props as PR  # noqa: E402
import kit3_style as ST  # noqa: E402
import common as C  # noqa: E402
from kit3_style import Vox, sub, put, box, hsh, GV  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
PHONE = 0.7143            # phone px per sheet px (zoom 0.7143 x art scale 2 drawn at 1/2: data/hero.json)
Z1 = 3.6                  # frame height (units); the hero is 1.9 units
PR.PAL.update({"foam": "#e4eef0", "wdeep": "#335f78", "wlite": "#5f93a8", "gold2": "#c9a24a"})
m = PR.m

# --------------------------------------------------------------------------------------------------------------
# Design (units; one cell = 1)
# --------------------------------------------------------------------------------------------------------------
CFG = {
    "a": dict(R=1.62, lobe=0.0, tiers=[dict(z0=1.15, z1=1.58, rs=0.34, rm=1.18, n=8, off=0.0, stem0=0.5),
                                       dict(z0=2.18, z1=2.5, rs=0.2, rm=0.7, n=6, off=0.26, stem0=1.55)],
              top=2.5, finial=3.05, lamps=False),
    "b": dict(R=1.66, lobe=0.06, tiers=[dict(z0=1.28, z1=1.72, rs=0.4, rm=1.3, n=8, off=0.2, stem0=0.5)],
              top=1.7, finial=2.95, lamps=True),
}


def blockname(rad_blocks=18, course=0.16, a="stone", b="stoned"):
    def nm(s, r, ang):
        bi = np.floor((ang + math.pi) / (2 * math.pi) * rad_blocks)
        rw = np.floor(s.Z / course)
        return np.where(hsh(bi, rw, 3) > 0.5, m(a), m(b))
    return nm


def blocktone(rad_blocks=18, course=0.16):
    def tn(s, r, ang):
        bi = np.floor((ang + math.pi) / (2 * math.pi) * rad_blocks)
        rw = np.floor(s.Z / course)
        return (hsh(bi, rw, 4) - 0.5) * 0.2
    return tn


def r_out(t, u):
    return t["rs"] + (t["rm"] - t["rs"]) * np.clip(u, 0, 1) ** 0.62


def stone(v):
    c = CFG[v]
    S = Vox(-2.0, 2.0, -2.0, 2.0, Z1)
    Rb = c["R"]
    lobe = lambda a: 1.0 + c["lobe"] * np.cos(8 * a)           # noqa: E731
    # stepped apron: flush slab ring, two risers, then the basin wall
    for r_, z_ in ((1.98, 0.05), (1.86, 0.15), (1.76, 0.27)):
        PR.lathe(S, 0, 0, 0.0, z_, lambda Z, r_=r_: r_ + 0 * Z, lambda s, r, a: np.where(hsh(np.floor(a * 9), 1) > 0.5, m("slab"), m("stonel")),
                 lambda s, r, a: (hsh(np.floor(a * 9), 2) - 0.5) * 0.1, mask=lambda s, r, a, r_=r_: r <= r_ * lobe(a) if c["lobe"] else r <= r_)
    # basin wall: coursed ashlar, carved panels, rolled coping, hollow inside (water goes in the water frames)
    wall_o = lambda a: Rb * lobe(a)                              # noqa: E731
    bl = blockname(20, 0.16)
    bt = blocktone(20, 0.16)

    def basin_mask(s, r, a):
        ro = wall_o(a)
        inwall = (r <= ro) & (r > ro - 0.2) & (s.Z <= 0.74)
        panel = (r > ro - 0.035) & (np.abs((((a + math.pi) / (2 * math.pi) * 20) % 1) - 0.5) < 0.3) & (s.Z > 0.36) & (s.Z < 0.66)
        mortar = ((((a + math.pi) / (2 * math.pi) * 20) % 1) < 0.05) | (((s.Z / 0.16) % 1) < 0.07)
        inwall &= ~(panel | (mortar & (r > ro - 0.045)))
        coping = (r <= ro + 0.06) & (r > ro - 0.3) & (s.Z >= 0.7) & (s.Z < 0.82)
        floor = (r <= ro - 0.12) & (s.Z < 0.4)
        return inwall | coping | floor
    PR.lathe(S, 0, 0, 0.0, 0.84, lambda Z: Rb * (1 + c["lobe"]) + 0.08 + 0 * Z,
             lambda s, r, a: np.where((s.Z >= 0.7) & (s.Z < 0.82), m("stonel"), np.where(s.Z < 0.4, m("stoned"), bl(s, r, a))),
             lambda s, r, a: np.where((s.Z >= 0.7) & (s.Z < 0.82), (hsh(np.floor(a * 7), 4) - 0.5) * 0.1, bt(s, r, a)), mask=basin_mask)
    # lip ring under the coping
    PR.lathe(S, 0, 0, 0.62, 0.7, lambda Z: Rb * (1 + c["lobe"]) + 0.07 + 0 * Z, "stonel", -0.05,
             mask=lambda s, r, a: (r <= wall_o(a) + 0.07) & (r > wall_o(a) - 0.1))
    # plinth and first column
    t0 = c["tiers"][0]
    PR.lathe(S, 0, 0, 0.3, 0.62, lambda Z: 0.7 - 0.14 * np.clip((Z - 0.3) / 0.32, 0, 1), "stonel",
             lambda s, r, a: (hsh(np.floor(a * 3), 5) - 0.5) * 0.12)
    z_a, z_b = 0.55, t0["z0"] + 0.06
    PR.lathe(S, 0, 0, z_a, z_b, lambda Z: t0["rs"] * 0.98 + 0.05 * (np.floor((Z - z_a) / 0.15) % 2) + 0.05 * np.sin(np.clip((Z - z_a) / (z_b - z_a), 0, 1) * math.pi),
             lambda s, r, a: np.where(np.floor((s.Z - z_a) / 0.15) % 2 == 0, m("stonel"), m("stone")),
             lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.15)) - 0.5) * 0.14)
    tiers = c["tiers"]
    for i, t in enumerate(tiers):
        h = t["z1"] - t["z0"]
        zf = t["z0"] + 0.12

        def mk(s, r, a, t=t, h=h, zf=zf):
            ro = r_out(t, (s.Z - t["z0"]) / h)
            rin = ro - 0.1
            shell = (r <= ro) & ~((r < rin) & (s.Z > zf))
            ang_rel = ((a - t["off"] * math.pi + math.pi / t["n"]) % (2 * math.pi / t["n"])) - math.pi / t["n"]
            notch = (np.abs(ang_rel) * r < 0.075) & (s.Z > t["z1"] - 0.1) & (r > rin - 0.03)
            return shell & ~notch
        nmb = (lambda s, r, a: np.where(hsh(np.floor(a * 4), 3) > 0.5, m("stonel"), m("stone")))
        PR.lathe(S, 0, 0, t["z0"], t["z1"], lambda Z, t=t, h=h: r_out(t, (Z - t["z0"]) / h) + 0.02, nmb,
                 lambda s, r, a: (hsh(np.floor(a * 6), 4) - 0.5) * 0.12 + 0.05 * np.clip((s.Z - t["z0"]) / (t["z1"] - t["z0"]) - 0.7, 0, 1), mask=mk)
        # rolled rim
        PR.lathe(S, 0, 0, t["z1"] - 0.05, t["z1"] + 0.025, lambda Z, t=t: t["rm"] + 0.02, "stonel", 0.04,
                 mask=lambda s, r, a, t=t: (r <= t["rm"] + 0.02) & (r > t["rm"] - 0.1) &
                 ~(np.abs(((a - t["off"] * math.pi + math.pi / t["n"]) % (2 * math.pi / t["n"])) - math.pi / t["n"]) * r < 0.075))
        # stem to the next tier or the finial
        zs0 = t["z0"] - 0.0
        if i + 1 < len(tiers):
            zn = tiers[i + 1]["z0"] + 0.06
            zs = t["z1"] - 0.02
            rs2 = tiers[i + 1]["rs"]
            kn = 0.5 * (zs + zn)
            PR.lathe(S, 0, 0, zs, zn, lambda Z, rs2=rs2, kn=kn: rs2 * 0.95 + 0.07 * np.exp(-((Z - kn) / 0.09) ** 2) + 0.04 * (np.floor(Z / 0.16) % 2) * 0,
                     lambda s, r, a: np.where(np.floor(s.Z / 0.16) % 2 == 0, m("stonel"), m("stone")),
                     lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.16)) - 0.5) * 0.12)
    # finial column and crown
    tl = tiers[-1]
    zc = tl["z1"] - 0.02
    PR.lathe(S, 0, 0, zc, c["finial"], lambda Z: 0.095 - 0.03 * np.clip((Z - zc) / (c["finial"] - zc), 0, 1) + 0.05 * np.exp(-((Z - (zc + 0.18)) / 0.05) ** 2),
             lambda s, r, a: np.where(np.floor(s.Z / 0.14) % 2 == 0, m("stonel"), m("stone")), 0.0)
    PR.ball(S, 0, 0, c["finial"] + 0.05, 0.1, 0.1, 0.11, "gold2", seed=2, rough=0.04)
    if v == "a":
        PR.ball(S, 0, 0, c["finial"] + 0.24, 0.075, 0.075, 0.09, "lamp", seed=3, rough=0.03, glow=True)
    if v == "b":
        # urn on the column
        zu = c["finial"] - 0.05
        PR.lathe(S, 0, 0, zu, zu + 0.34, lambda Z: 0.07 + 0.24 * np.sin(np.clip((Z - zu) / 0.34, 0, 1) * math.pi) ** 0.7, nmb,
                 0.0, mask=lambda s, r, a: ~((r < 0.2) & (s.Z > zu + 0.28)))
    if c["lamps"]:
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4
            cx, cy = (Rb * (1 + c["lobe"]) - 0.1) * math.cos(a), (Rb * (1 + c["lobe"]) - 0.1) * math.sin(a)
            PR.post(S, cx, cy, 0.8, 1.35, 0.05, "iron", seed=k + 1)
            PR.lantern_cage(S, cx, cy, 1.35, a=0.1, h=0.26)
            box(S, cx - 0.045, cx + 0.045, cy - 0.045, cy + 0.045, 1.44, 1.58, m("lamp"), glow=True)
    return S


def water(v, k, nk):
    """Water layer, frame k of nk: surfaces with ring waves, sheets from the rim notches, foam, spray. Periodic in
    p = k / nk (every moving feature repeats exactly once per loop)."""
    c = CFG[v]
    p = k / nk
    S = Vox(-2.0, 2.0, -2.0, 2.0, Z1)
    tiers = c["tiers"]
    Rb = c["R"]
    lobe = lambda a: 1.0 + c["lobe"] * np.cos(8 * a)               # noqa: E731
    wl = [0.58]                                                       # surface heights, basin first
    # ---- basin surface: ring waves from the pedestal and from each sheet's landing ring
    r_land = tiers[0]["rm"] + 0.22

    def basin(s, r, a):
        wave = np.sin(2 * math.pi * (4.2 * r - p)) * np.exp(-0.5 * np.clip(r - 0.75, 0, None)) \
            + 0.7 * np.sin(2 * math.pi * (5.0 * np.abs(r - r_land) - p)) * np.exp(-3 * np.abs(r - r_land))
        top = 0.585 + 0.016 * wave
        return (r <= Rb * lobe(a) - 0.17) & (r > tiers[0]["rs"] + 0.1) & (s.Z <= top) & (s.Z > 0.5)

    def basin_tone(s, r, a):
        wave = np.sin(2 * math.pi * (4.2 * r - p)) * np.exp(-0.5 * np.clip(r - 0.75, 0, None)) \
            + 0.7 * np.sin(2 * math.pi * (5.0 * np.abs(r - r_land) - p)) * np.exp(-3 * np.abs(r - r_land))
        edge = np.clip((r - (Rb * lobe(a) - 0.4)) / 0.2, 0, 1) * 0.12
        return 0.1 * wave - edge
    PR.lathe(S, 0, 0, 0.5, 0.62, lambda Z: Rb * 1.12 + 0 * Z, "wdeep", basin_tone, mask=basin, noise=0.04)
    # ---- tier surfaces
    for i, t in enumerate(tiers):
        zw = t["z1"] - 0.1
        rin = t["rm"] - 0.12

        def surf(s, r, a, t=t, zw=zw, rin=rin):
            wave = np.sin(2 * math.pi * (5.5 * r - p))
            return (r <= rin) & (r > t["rs"] * 0.5) & (s.Z <= zw + 0.014 * wave) & (s.Z > zw - 0.06)

        def surf_t(s, r, a, t=t):
            return 0.12 * np.sin(2 * math.pi * (5.5 * r - p)) - 0.1 * np.clip((r - (t["rm"] - 0.35)) / 0.2, 0, 1)
        PR.lathe(S, 0, 0, zw - 0.06, zw + 0.03, lambda Z, rin=rin: rin + 0 * Z, "wdeep", surf_t, mask=surf, noise=0.04)

    # ---- falling sheets from each tier's rim notches
    def sheet(a0, rtop, ztop, rland, zland, halfw):
        x0 = min(rtop, rland) - 0.15
        for_x = (rtop + 0.12) * math.cos(a0)
        cx, cy = (rland + rtop) * 0.5 * math.cos(a0), (rland + rtop) * 0.5 * math.sin(a0)
        ext = abs(rland - rtop) + halfw * 2.2 + 0.3
        s = sub(S, cx - ext, cx + ext, cy - ext, cy + ext, zland - 0.02, ztop + 0.02)
        if s is None:
            return
        rho = s.X * math.cos(a0) + s.Y * math.sin(a0)
        tau = -s.X * math.sin(a0) + s.Y * math.cos(a0)
        f = np.clip((ztop - s.Z) / (ztop - zland), 0, 1)
        rc = rtop + (rland - rtop) * np.sqrt(f)
        hw = halfw * (1 + 0.5 * f)
        th = 0.032 + 0.02 * f
        mk = (np.abs(rho - rc) < th) & (np.abs(tau) < hw) & (s.Z > zland - 0.02) & (s.Z < ztop + 0.02)
        band = np.sin(2 * math.pi * (f * 2.0 - p + hsh(int(round(a0 * 10)), 1) * 0)) * 0.5 + 0.5
        streak = np.sin(2 * math.pi * (tau / hw) * 1.5 + 1.0) * 0.5 + 0.5
        tone = 0.05 + 0.3 * band * (0.5 + 0.5 * streak) - 0.1 * (np.abs(tau) / hw)
        put(S, s, mk, m("wlite"), tone, noise=0.04)

    for i, t in enumerate(tiers):
        zt = t["z1"] - 0.1
        zl = (tiers[i + 1]["z1"] - 0.1 + 0.0) if False else None
        # landing: tier 0 into the basin, upper tiers into the bowl below
        if i == 0:
            zland, rland = 0.6, t["rm"] + 0.22
        else:
            zland, rland = tiers[i - 1]["z1"] - 0.1, tiers[i - 1]["rm"] * 0.55
        for j in range(t["n"]):
            a0 = t["off"] * math.pi + (j + 0.5 - 0.5) * 2 * math.pi / t["n"]
            sheet(a0, t["rm"] + 0.03, zt + 0.02, rland, zland, 0.07)
            # foam where the sheet lands, pulsing
            fx, fy = rland * math.cos(a0), rland * math.sin(a0)
            for q in range(3):
                ph = (p + q / 3.0 + hsh(j, i) * 0.0) % 1.0
                rr = 0.05 + 0.15 * ph
                s = sub(S, fx - 0.3, fx + 0.3, fy - 0.3, fy + 0.3, zland - 0.02, zland + 0.12)
                if s is None:
                    continue
                d = np.hypot(s.X - fx, s.Y - fy)
                ring = (np.abs(d - rr * 1.2) < 0.03) & (s.Z < zland + 0.03 + 0.03 * (1 - ph)) & (s.Z > zland - 0.02)
                put(S, s, ring, m("foam"), 0.0 - 0.1 * ph, noise=0.06)
    # ---- top jet: droplets on arcs (periodic in p)
    zt = c["finial"] + (0.28 if v == "a" else 0.3)
    top_r = 0.0
    nar = 7
    for arc in range(nar):
        a0 = arc * 2 * math.pi / nar + 0.3
        for bd in range(7):
            u = (bd / 7.0 + p) % 1.0
            rr = 0.62 * u
            zz = zt + 0.55 * 4 * u * (1 - u) - 0.45 * u * u
            if zz < tiers[-1]["z1"] - 0.08:
                continue
            x, y = rr * math.cos(a0), rr * math.sin(a0)
            q = 0.028 + 0.012 * (1 - u)
            box(S, x - q, x + q, y - q, y + q, zz - q, zz + q, m("wlite"), 0.25 * (1 - u), noise=0.04)
    # central jet column
    for bd in range(10):
        u = (bd / 10.0 + p) % 1.0
        zz = zt + 0.62 * (1 - (1 - u) ** 2) * 0.9
        q = 0.03 * (1 - 0.5 * u)
        box(S, -q, q, -q, q, zz, zz + 0.07, m("foam"), 0.0, noise=0.04)
    return S


# --------------------------------------------------------------------------------------------------------------
# Rendering and compositing
# --------------------------------------------------------------------------------------------------------------
def install(pid, scene_obj):
    F3._SCN[("props", pid)] = scene_obj


_orig_ctx = F3.context


def _ctx(sheet, pid, meta):
    c = _orig_ctx(sheet, pid, meta)
    if sheet == "props" and pid.startswith("fw_"):
        c.parts = [("props", "fs_" + pid.split("_")[1], 0, 0, 0, "n")]
        c.shadow = False
    return c


F3.context = _ctx


def resize(img, f):
    """Area resize of an RGBA float image by factor f (premultiplied)."""
    h, w = img.shape[:2]
    oh, ow = max(1, int(round(h * f))), max(1, int(round(w * f)))

    def mat(n_in, n_out):
        W = np.zeros((n_out, n_in), np.float32)
        sc = n_in / n_out
        for o in range(n_out):
            a, b = o * sc, (o + 1) * sc
            i0, i1 = int(math.floor(a)), min(n_in, int(math.ceil(b)))
            for i in range(i0, i1):
                W[o, i] = min(b, i + 1) - max(a, i)
            W[o] /= W[o].sum()
        return W
    Wy, Wx = mat(h, oh), mat(w, ow)
    pm = np.concatenate([img[..., :3] * img[..., 3:4], img[..., 3:4]], axis=2)
    out = np.einsum("oh,hwc->owc", Wy, pm)
    out = np.einsum("pw,owc->opc", Wx, out)
    a = out[..., 3:4]
    rgb = np.where(a > 1e-6, out[..., :3] / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], axis=2).astype(np.float32)


def paste(cv, spr, ox, oy, anchor, mode="over"):
    """Put sprite (crop, anchor = origin inside the crop) with the world origin at (ox, oy) on the canvas."""
    h, w = spr.shape[:2]
    x0, y0 = int(ox - anchor[0]), int(oy - anchor[1])
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(cv.shape[1], x0 + w), min(cv.shape[0], y0 + h)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    s = spr[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    d = cv[cy0:cy1, cx0:cx1, :3]
    a = s[..., 3:4]
    if mode == "multiply":
        cv[cy0:cy1, cx0:cx1, :3] = d * (1 - a + s[..., :3] * a)
    elif mode == "add":
        cv[cy0:cy1, cx0:cx1, :3] = np.clip(d + s[..., :3] * a, 0, 1)
    else:
        cv[cy0:cy1, cx0:cx1, :3] = s[..., :3] * a + d * (1 - a)


def paving(w, h, seed=5):
    """Cobble paving in iso diamonds of 64 x 32 sheet px, warm grey like the square's."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u = (x / 32.0 + y / 16.0) / 2.0
    vv = (y / 16.0 - x / 32.0) / 2.0
    iu, iv = np.floor(u), np.floor(vv)
    fu, fv = u - iu, vv - iv
    n = hsh(iu, iv, seed)
    base = np.array((0.58, 0.565, 0.535), np.float32)
    col = base[None, None, :] * (0.86 + 0.28 * n[..., None])
    joint = (np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < 0.045)
    col = np.where(joint[..., None], col * 0.72, col)
    col = col * (1.0 + 0.05 * (0.5 - fv))[..., None]
    return np.concatenate([np.clip(col, 0, 1), np.ones((h, w, 1), np.float32)], axis=2)


def hero_sprite():
    """[(rgba crop, anchor)] layers of the SE-facing idle hero at sheet scale 2 (base, then clothes)."""
    d = os.path.join(ROOT, "assets", "rendered", "layers")
    out = []
    for nm in ("hero_m_base", "hero_m_clothes"):
        js = json.load(open(os.path.join(d, nm + ".json")))
        pg = C.load_rgba(os.path.join(d, js["pages"][0]))
        pg_, x, y, w, h, ox, oy = js["anims"]["stance"][5][0]
        out.append((pg[y:y + h, x:x + w].copy(), (-ox, -oy)))
    return out


def hexrgb_img(a):
    return a


def write_gif(path, frames, fps):
    """Animated GIF (global 256 colour palette by a few k-means rounds, LZW), looping forever."""
    h, w = frames[0].shape[:2]
    px = np.concatenate([f.reshape(-1, 3) for f in frames[::2]])
    rng = np.random.default_rng(3)
    smp = px[rng.choice(len(px), min(60000, len(px)), replace=False)]
    cent = smp[rng.choice(len(smp), 256, replace=False)].copy()
    for _ in range(8):
        d = ((smp[:, None, :] - cent[None]) ** 2).sum(2)
        ix = d.argmin(1)
        for q in range(256):
            sel = smp[ix == q]
            if len(sel):
                cent[q] = sel.mean(0)
    pal = np.clip(np.round(cent * 255), 0, 255).astype(np.uint8)
    cf = cent.astype(np.float32)

    g = (np.arange(32) + 0.5) / 32.0
    grid = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    lut = np.empty(len(grid), np.uint8)
    for i in range(0, len(grid), 4096):
        lut[i:i + 4096] = (((grid[i:i + 4096, None, :] - cf[None]) ** 2).sum(2)).argmin(1)

    def quant(f):
        q = np.clip((f.reshape(-1, 3) * 32).astype(np.int32), 0, 31)
        return lut[(q[:, 0] * 32 + q[:, 1]) * 32 + q[:, 2]]

    def lzw(idx):
        mn = 8
        clear, eoi = 1 << mn, (1 << mn) + 1
        table = {bytes([i]): i for i in range(clear)}
        nxt, size = eoi + 1, mn + 1
        bits, nb, out = 0, 0, bytearray()

        def emit(code):
            nonlocal bits, nb
            bits |= code << nb
            nb += size
            while nb >= 8:
                out.append(bits & 255)
                bits >>= 8
                nb -= 8
        emit(clear)
        cur = b""
        for b in idx.tobytes():
            nw = cur + bytes([b])
            if nw in table:
                cur = nw
            else:
                emit(table[cur])
                table[nw] = nxt
                nxt += 1
                if nxt > (1 << size) and size < 12:
                    size += 1
                if nxt >= 4095:
                    emit(clear)
                    table = {bytes([i]): i for i in range(clear)}
                    nxt, size = eoi + 1, mn + 1
                cur = bytes([b])
        emit(table[cur])
        emit(eoi)
        if nb:
            out.append(bits & 255)
        return bytes(out)
    o = bytearray(b"GIF89a")
    o += w.to_bytes(2, "little") + h.to_bytes(2, "little") + bytes([0xF7, 0, 0]) + pal.tobytes()
    o += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"
    delay = int(round(100.0 / fps))
    for f in frames:
        o += b"\x21\xF9\x04\x04" + delay.to_bytes(2, "little") + b"\x00\x00"
        o += b"\x2C\x00\x00\x00\x00" + w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"\x00\x08"
        data = lzw(quant(f))
        for i in range(0, len(data), 255):
            blk = data[i:i + 255]
            o += bytes([len(blk)]) + blk
        o += b"\x00"
    o += b"\x3B"
    open(path, "wb").write(bytes(o))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples = int(opts.get("samples", 14))
    nk = int(opts.get("frames", 12))
    variants = opts.get("variants", "a,b").split(",")
    work = opts.get("work", os.path.join(out, "work"))
    os.makedirs(work, exist_ok=True)
    scene = R.setup(samples)
    tmp = os.path.join(work, "_t.png")
    T = {}
    spr = {}
    for v in variants:
        t0 = time.time()
        sb = stone(v)
        install("fs_" + v, sb)
        T[f"build_stone_{v}"] = round(time.time() - t0, 1)
        t0 = time.time()
        r = R.render_piece(scene, "props", "fs_" + v, {"kind": "cell", "cells": [4, 4]}, {}, tmp)
        T[f"render_stone_{v}"] = round(time.time() - t0, 1)
        spr[v] = {"day": r["day"], "shadow": (r.get("shadow") or {}), "glow": r.get("glow")}
        print(f"stone {v}: {r['day'][0].shape[1]}x{r['day'][0].shape[0]} shadow={list((r.get('shadow') or {}).keys())} "
              f"glow={bool(r.get('glow'))} {T['render_stone_' + v]}s", flush=True)
        nanim = 1 if "noanim" in opts or v != variants[0] and False else nk
        frames = []
        for k in range(nk if (v == variants[0] or True) else 1):
            if v != "a" and k > 0:
                break
            t0 = time.time()
            wv = water(v, k, nk)
            pid = f"fw_{v}_{k}"
            install(pid, wv)
            tb = time.time() - t0
            t0 = time.time()
            rw = R.render_piece(scene, "props", pid, {"kind": "fx"}, {"noshadow": 1, "noglow": 1}, tmp)
            frames.append(rw["day"])
            T.setdefault(f"water_{v}", []).append((round(tb, 1), round(time.time() - t0, 1)))
            print(f"water {v}{k} {rw['day'][0].shape[1]}x{rw['day'][0].shape[0]} build {tb:.1f}s render {time.time() - t0:.1f}s", flush=True)
        spr[v]["water"] = frames
        F3._SCN.pop(("props", "fs_" + v), None)
    # ---- sprites to disk (sheet px) and sizes
    sizes = {}
    for v in spr:
        d = spr[v]["day"][0]
        C.save_rgba(d, os.path.join(work, f"stone_{v}.png"))
        sizes[f"stone_{v}"] = list(d.shape[1::-1])
        sizes[f"water_{v}"] = [list(w[0].shape[1::-1]) for w in spr[v]["water"][:1]]
        sizes[f"water_{v}_px_total"] = int(sum(w[0].shape[0] * w[0].shape[1] for w in spr[v]["water"]))
        for q, w in enumerate(spr[v]["water"]):
            C.save_rgba(w[0], os.path.join(work, f"water_{v}_{q:02d}.png"))
    json.dump({"times": T, "sizes": sizes}, open(os.path.join(work, "stats.json"), "w"), indent=1)

    # ---- compose
    def panel(v, k, dusk=False, W=620, H=640, hero=True):
        cv = paving(W, H)
        ox, oy = W // 2, int(H * 0.60)
        if hero:
            hs = hero_sprite()
        if dusk:
            cv[..., :3] *= R.MOD
        for key in ("body", "ground"):
            sh = spr[v]["shadow"].get(key)
            if sh:
                paste(cv, sh[0], ox, oy, sh[1], "multiply")
        paste(cv, spr[v]["day"][0], ox, oy, spr[v]["day"][1])
        if dusk:
            pass
        w = spr[v]["water"][min(k, len(spr[v]["water"]) - 1)]
        paste(cv, w[0], ox, oy, w[1])
        if dusk and spr[v]["glow"]:
            paste(cv, spr[v]["glow"][0], ox, oy, spr[v]["glow"][1], "add")
        if hero:
            [paste(cv, hl[0], ox + 215, oy + 100, hl[1]) for hl in hs]   # hero stands in front, beside the basin
        return cv
    stills = []
    for v in spr:
        stills.append(resize(panel(v, 0), PHONE)[..., :3])
    # today's code-drawn fountain, cropped from the owner's in-game shot (phone px)
    ref = os.path.join(ROOT, "build", "mockups", "open_cities", "round_islands.png")
    ph = stills[0].shape[0]
    try:
        im = C.load_rgba(ref)
        old = im[262:262 + 190, 285:285 + 250, :3]        # today's fountain with the hero beside it (phone px)
        oldp = np.tile(old.mean(axis=(0, 1)), (ph, old.shape[1], 1)).astype(np.float32)
        oldp[ph - 250:ph - 60] = old
        stills.insert(0, oldp)
    except Exception as e:
        print("no ref crop", e)
    still = np.concatenate(stills, axis=1)
    C.save_rgba(np.concatenate([still, np.ones(still.shape[:2] + (1,), np.float32)], axis=2), os.path.join(out, "fountain_still.png"))
    print("saved still", still.shape, flush=True)
    # ---- loop gif (variant a): day, 12 frames, phone px
    v0 = variants[0]
    fr = []
    for k in range(len(spr[v0]["water"])):
        fr.append(resize(panel(v0, k, W=520, H=560, hero=True), PHONE)[..., :3])
    fr2 = []
    for k in range(len(spr[v0]["water"])):
        fr2.append(resize(panel(v0, k, dusk=True, W=520, H=560, hero=True), PHONE)[..., :3])
    both = [np.concatenate([a, b], axis=1) for a, b in zip(fr, fr2)]
    write_gif(os.path.join(out, "fountain_loop.gif"), both, 11)
    print("saved gif", len(both), "frames", both[0].shape, flush=True)


if __name__ == "__main__":
    main()
