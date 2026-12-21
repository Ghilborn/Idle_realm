"""Roof set "roofs_steep" (open cities, roof planner): the slate roof as CELL pieces, so any footprint is covered
by a handful of sprites instead of one slice set per span. One pitch (1 step of height per cell), every roof is a
height field of 45 degree planes whose creases (hips, valleys) run corner to corner of a cell; a cell piece is the
voxels of a continuous calibration roof inside its cell (V approach: the neighbours are invisible to the camera
but cast shadows and bounce), drawn in painter order (far to near) with a 1-voxel overlap against seams.

    blender -b --python tools/blender/kit3_roofset.py -- <out_dir> [--samples=48] [--only=id,id] [--work=<dir>]

ids (X = ridge along x, the visible plane faces -y; Y = ridge along y, the visible plane faces +x):
  r{X,Y}_mid mid2 eave end eave_end peak peak_end deck cap cap_end   plane cells, ridge caps
  g{X,Y}_up0..2 dn0..2 pk0..2 flat3                                  gable end wall columns under a verge
  hip_eave hip_mid  val_corner val_mid val_top  dormer_x dormer_y  dormer2_x dormer2_y (small)
Anchor = the cell centre (cap: the ridge point, corner: the lattice corner) at the roof's ground-relative z; the
game places a piece at z = roof_z + m * step_px (sheet key "step_px"), m = steps of the cell's lowest corner above
the eave line. Spec: docs/plans/open_cities.md (roofs), scripts/world/roof_plan.gd.
"""
import copy
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_pieces as P  # noqa: E402
import kit3_style as ST  # noqa: E402
import kit3_render as KR  # noqa: E402
import common as C  # noqa: E402

GV = P.GV
D = "common"
DIM = ST.dims(D)
TOP = DIM["top"]
ZE = TOP - 0.05                      # eave tip height
E, OV, T = 0.45, 0.35, 0.16
COVER = os.environ.get("ROOF_COVER", "")                   # "" slate, "thatch" (farm sets), "shingle" (slum sets)
if COVER:
    for _k in ("thatch", "thatch_dark"):
        ST.PAL["common"][_k] = ST.PAL["farm"][_k]
    for _k in ("shingle", "shingle_fresh"):
        ST.PAL["common"][_k] = ST.PAL["slum"][_k]
    ST.STYLE[D]["cover"] = COVER
    if COVER == "thatch":
        T = 0.30                                           # thick straw
    else:
        T = 0.20
        ST.STYLE[D].update(sw=0.1, lip=0.03, var=0.30, butt=0.08)
SL = float(os.environ.get("ROOF_SL", "1.0"))              # rise per cell: 1.0 steep (roofs_steep), 0.5 shallow (roofs_shallow)
SHEET = os.environ.get("ROOF_SHEET", "roofs_steep")
NW = int(os.environ.get("ROOF_N", "3"))                    # gable wall columns per side: heights 0..NW-1
MG = 0.022                           # overlap against a neighbouring cell
CAPW = 0.13   # (was 0.052: wide enough to cover the tile ends of the mid pieces laid against a ridge)
SHADOW_GAIN = 1.7
KLEN = math.sqrt(1 + SL * SL)
STEP_PX = SL * P.RZ / P.S2           # map px per step
PLASTER = (0.80, 0.74, 0.64)
ST.STYLE[D]["cs"] = KLEN / 16.0      # 16 courses per cell: every cell of a plane is the same tile


# ---------------------------------------------------------------------------------------------------------------
# Height field and courses (patched into kit3_style)
# ---------------------------------------------------------------------------------------------------------------
_orig_fields = ST._spec_fields


def _fields(sp, X, Y):
    if sp["kind"] != "gable":
        return _orig_fields(sp, X, Y)
    valid = (X >= sp["x0"] - 1e-6) & (X <= sp["x1"] + 1e-6) & (Y >= sp["y0"] - 1e-6) & (Y <= sp["y1"] + 1e-6)
    sl = sp["slope"]
    k = math.sqrt(1 + sl * sl)
    if sp["ridge"] == "y":
        a, along, across = np.abs(X - sp["rc"]) + 0 * Y, Y + 0 * X, X + 0 * Y
    else:
        a, along, across = np.abs(Y - sp["rc"]) + 0 * X, X + 0 * Y, Y + 0 * X
    hw = sp["hw"]
    h = sp["zeave"] + (hw - a) * sl
    ed = hw - a
    s = a * k
    line = np.zeros(h.shape, bool)
    for (e0, sg, hz, hs) in sp.get("hips", []):
        dend = (along - e0) * sg
        he = hz + dend * hs
        facet = he < h
        line |= (np.abs(he - h) < 0.05 * sl) & (dend > -0.05)
        h = np.minimum(h, he)
        along = np.where(facet, across + 50.0, along)
        ed = np.where(facet, dend, ed)
    if "zmax" in sp:
        h = np.minimum(h, sp["zmax"])
    return np.where(valid, h, -np.inf), s, along, ed, line, valid


ST._spec_fields = _fields


def _thatch_courses(sp, s, along, ed, line, vd=None):
    """Thick straw (like ST._thatch, but every hash is periodic in the cell: one tile per plane cell): soft rounded
    eaves and verges, straw strokes down the fall line, faint binding courses, a raised ridge block with cut marks."""
    d, sd = sp["d"], sp["seed"]
    r = 0.20
    vdv = vd if vd is not None else np.full(s.shape, 9.0)
    edge = np.minimum(ed, vdv)
    dd = np.clip(r - edge, 0, r)
    NA = int(round(1.0 / GV))
    dh = -(r - np.sqrt(np.maximum(r * r - dd * dd, 0))) + 0.014 * np.sin(along * 6.2832 * 2 + sd) * np.sin(s * 3.1)
    wob = GV * 1.2 * np.sin(s * 2.0 + ST.hsh(np.mod(np.floor(along / 0.5), 2), sd) * 6.28)
    sid = np.floor((along + wob) / GV)
    sm = np.mod(sid, NA)
    seg = np.floor((s + ST.hsh(sm, sd) * 0.6) / (0.12 + 0.2 * ST.hsh(np.mod(sm, 66), 3)))
    val = ST.hsh(sm, seg, sd)
    tone = (val - 0.5) * ST.STYLE[D]["var"] + 0.04 * np.sin(s * 9.0) - np.where(val < 0.08, 0.18, 0.0)
    dh = dh + np.where(np.mod(np.floor(sm / 2), 2) == 1, GV * 0.6, 0.0)
    course = np.mod(s, 0.18) < 0.022                     # binding courses
    dh = dh - np.where(course, 0.008, 0.0)
    tone = tone - np.where(course, 0.07, 0.0)
    mat = np.full(s.shape, ST.M(d, "thatch"), np.int16)
    band = edge < 0.14                                    # trimmed straw ends at the eave / verge
    tone = np.where(band, (ST.hsh(np.mod(np.floor(along / GV), NA), np.floor(edge / GV), sd) - 0.5) * 0.14 - 0.05, tone)
    rw = 0.16
    edc = sp.get("edc", sp["hw"])
    sc = np.abs(ed - edc) * KLEN
    rcap = (sc < rw) & (along < 40.0)
    cut = rcap & ((((along + sc * 2.5) * 3) % 1 < 0.1) | (((along - sc * 2.5) * 3) % 1 < 0.1) | (np.abs(sc - rw + 0.01) < GV))
    dh = np.where(rcap, 0.07 + 0.045 * np.sqrt(np.clip(1 - (sc / rw) ** 2, 0, 1)), dh)
    mat = np.where(cut, ST.M(d, "thatch_dark"), mat)
    tone = np.where(rcap & ~cut, tone * 0.6 + 0.06, np.where(cut, -0.05, tone))
    hl = line & ~rcap
    dh = np.where(hl, np.maximum(dh, 0.05), dh)
    mat = np.where(hl, ST.M(d, "thatch_dark"), mat)
    tone = np.where(hl, 0.0, tone)
    return mat, tone.astype(np.float32), dh.astype(np.float32)


def _courses(sp, s, along, ed, line, vd=None):
    if COVER == "thatch":
        return _thatch_courses(sp, s, along, ed, line, vd)
    st = ST.STYLE[sp["d"]]
    cs, sw, lip = st["cs"], st["sw"], st["lip"]
    N = int(round(1.0 / sw))
    sd = sp["seed"]
    u = ed * KLEN / cs
    ke = np.floor(u + 1e-6)
    fr = 1.0 - (u - ke)
    kk = np.mod(ke, 16)
    a_ = along / sw + (ke % 2) * 0.5 + (ST.hsh(kk, sd) - 0.5) * 0.24
    sid = np.floor(a_)
    sidm = np.mod(sid, N)
    gap = (a_ - sid) < (GV * 1.05 / sw)
    rr = ST.hsh(sidm, kk, sd)
    dh = lip * fr - gap * lip * 0.8 + (rr - 0.5) * 0.008
    tone = (rr - 0.5) * st["var"] + np.where(rr > 0.94, 0.18, 0.0) - np.where(rr < 0.05, 0.14, 0.0) \
        + np.where(fr > 0.8, st["butt"], 0.0) - gap * 0.12
    shingle = COVER == "shingle"
    mat = np.full(s.shape, ST.M(sp["d"], "shingle" if shingle else "slate"), np.int16)
    if shingle:   # uneven butts and patches of fresher shingles (period: one cell along the ridge)
        dh = dh + (ST.hsh(sidm, kk, sd + 7) - 0.5) * 0.016
        pz = (ST.hsh(np.mod(np.floor(along / 0.25), 4), np.floor(s / 0.24), sd) > 0.86) & (ST.hsh(sidm, kk, sd + 3) > 0.3)
        mat = np.where(pz, ST.M(sp["d"], "shingle_fresh"), mat)
    rw = 0.062
    edc = sp.get("edc", sp["hw"])
    rcap = (np.abs(ed - edc) * KLEN < rw) & (along < 40.0)
    sc = np.abs(ed - edc) * KLEN
    roll = 0.026 + 0.03 * np.sqrt(np.clip(1 - (sc / rw) ** 2, 0, 1))
    dh = np.where(rcap, roll, dh)
    dh = np.where(line, np.maximum(dh, 0.03), dh)
    lead = rcap | line
    mat = np.where(lead, ST.M(sp["d"], "timber" if shingle else "lead"), mat)
    tone = np.where(lead, (ST.hsh(np.floor(along / 0.33), 3) - 0.5) * 0.06 + 0.04, tone)
    return mat, tone.astype(np.float32), dh.astype(np.float32)


ST._courses = _courses


# ---------------------------------------------------------------------------------------------------------------
# Roof specs in the (along, across) frame; axis x: (x, y) = (a, c); axis y: (x, y) = (-c, -a) so that a grows
# toward the camera in both and the visible plane is the low-c side.
# ---------------------------------------------------------------------------------------------------------------
def xy(axis, a, c):
    return (a, c) if axis == "x" else (-c, -a)


def rect_xy(axis, a0, a1, c0, c1):
    p, q = xy(axis, a0, c0), xy(axis, a1, c1)
    return min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])


def gable(axis, a0, a1, c0, c1, ends=("g", "g"), hmax=None, seed=4, ze=ZE):
    """Gable over the wall rectangle a0..a1 x c0..c1. ends: g gable (verge), h hip, x open (runs on, no verge)."""
    pa0, pa1 = a0, a1
    verge = []
    hips = []
    for idx, e in enumerate(ends):
        sgn = -1 if idx == 0 else 1
        if e == "g":
            if idx == 0:
                pa0 -= OV
            else:
                pa1 += OV
            verge.append(_vname(axis, idx))
        elif e == "h":
            if idx == 0:
                pa0 -= E
            else:
                pa1 += E
            tip = (pa0 if idx == 0 else pa1)
            if axis == "x":
                hips.append((tip, -sgn, ze, SL))
            else:
                hips.append((-tip, sgn, ze, SL))
        else:
            ext = 3.0
            if idx == 0:
                pa0 -= ext
            else:
                pa1 += ext
    x0, x1, y0, y1 = rect_xy(axis, pa0, pa1, c0 - E, c1 + E)
    rc = (c0 + c1) / 2.0
    rcx = rc if axis == "x" else -rc
    sp = ST.gable_spec(D, x0, x1, y0, y1, ze, SL, axis, rcx, (c1 - c0) / 2.0 + E, T, verge=tuple(verge), seed=seed)
    sp["hips"] = hips
    if hmax is not None:
        sp["zmax"] = ze + (hmax + E) * SL
        sp["edc"] = hmax + E
    else:
        sp["edc"] = sp["hw"]
    return sp


def _vname(axis, idx):
    if axis == "x":
        return "x0" if idx == 0 else "x1"
    return "y1" if idx == 0 else "y0"


def surface_max(specs, x0, x1, y0, y1):
    X = np.linspace(x0, x1, 40)[:, None]
    Y = np.linspace(y0, y1, 40)[None, :]
    best = ZE
    for sp in specs:
        h = _fields(sp, X, Y)[0]
        h = h[np.isfinite(h)]
        if h.size:
            best = max(best, float(h.max()))
    return best


class Cal:
    """A calibration roof around one piece: roof voxels (R), gable wall fill (Rw), proxy wall box."""

    def __init__(self, specs, box, fills=(), dorm=None, timber=None, stone=None, attic=None):
        self.specs, self.box, self.fills = specs, box, fills
        self.dorm = dorm
        self.timber = timber  # (axis, a_end, c0, c1): half-timber frame on the gable wall of that end
        self.stone = stone    # axis: the gable wall in coursed stone
        self.attic = attic    # (face, plane, uc, z0, w, h): a small window in the gable
        self.R = self.Rw = None

    def build(self, bbox):
        x0, x1, y0, y1 = bbox
        zt = surface_max(self.specs, x0, x1, y0, y1) + 0.3
        self.R = ST.Vox(x0, x1, y0, y1, zt, z0=ZE - max(0.3, T + 0.02))
        ST.paint_roofs(self.R, self.specs)
        self.Rw = None
        if self.fills:
            self.Rw = copy.deepcopy(self.R)
            m = ST.M(D, "plaster")
            tone = lambda s: ST.mottle(2)(s.X + s.Y, s.Z, None)  # noqa: E731
            if self.stone:
                m = ST.M("civic", "stone")
                ax = self.stone
                def tone(s, ax=ax):  # noqa: E306
                    U = s.Y if ax == "x" else s.X
                    row = np.floor((s.Z - TOP) / 0.2)
                    uu = U + (row % 2) * 1.0 / 6
                    blk = np.floor(uu / (1.0 / 3))
                    t = (ST.hsh(row, np.mod(blk, 3), 9) - 0.5) * 0.2
                    jz = np.mod(s.Z - TOP, 0.2) < ST.GV * 1.2
                    ju = np.mod(uu, 1.0 / 3) < ST.GV * 1.2
                    return (t - 0.13 * (jz | ju)).astype(np.float32)
            for (fx0, fx1, fy0, fy1, fz0) in self.fills:
                ST.fill_under(self.Rw, fx0, fx1, fy0, fy1, fz0, m, tone)
            if self.timber:
                self._frame()
            self.Rw.occ = self.Rw.occ & ~self.R.occ
            if self.attic is not None:
                face, plane, uc, wz0, ww, wh = self.attic
                ST.window(self.Rw, D, face, plane, uc, wz0, ww, wh, (1, 2), lit=False, surround="timber", sill=False, seed=17)
            if self.dorm is not None:
                face, plane, uc, wz0, wh = self.dorm[:5]
                ww = self.dorm[5] if len(self.dorm) > 5 else 0.44
                ST.window(self.Rw, D, face, plane, uc, wz0, ww, wh, (2, 2), lit=True, surround="timber", sill=False, seed=31)
            self.Rw.tones = ST.TONES
        self.R.tones = ST.TONES


def _band(S, rect, za, zb, m, tone_fn):
    """Voxels of `rect` between za and zb, up to the underside of the roof (like ST.fill_under)."""
    x0, x1, y0, y1 = rect
    sb = ST.sub(S, x0, x1, y0, y1, za, zb)
    if sb is None:
        return
    rb = S.rbot[sb.sl[0], sb.sl[1]][:, :, None]
    mk = np.isfinite(rb) & (sb.Z <= np.where(np.isfinite(rb), rb, -9))
    ST.put(S, sb, mk, m, tone=tone_fn(sb.X + sb.Y, sb.Z, None))


def _frame_cal(self):
    axis, ae, c0, c1 = self.timber
    m = ST.M(D, "timber")
    prud = 0.035
    # studs on every half unit of the gable width (the same lines on every cell column: they tile), a tie beam on
    # the eave line, a king post; all standing proud of the plaster
    k = math.floor(c0 * 2.0) / 2.0
    while k <= c1 + 1e-6:
        w = 0.05 if abs(k - round(k)) < 1e-6 else 0.038
        _band(self.Rw, rect_xy(axis, ae - ST.W, ae + ST.W + prud, k - w, k + w), TOP - 0.12, TOP + 9.0, m, ST.grain_v(int(k * 2) + 5))
        k += 0.5
    _band(self.Rw, rect_xy(axis, ae - ST.W, ae + ST.W + prud, c0 - 0.1, c1 + 0.1), TOP - 0.1, TOP + 0.04, m, ST.grain_h(7))
    _band(self.Rw, rect_xy(axis, ae - ST.W, ae + ST.W + prud, c0 - 0.1, c1 + 0.1), TOP + 1.97, TOP + 2.05, m, ST.grain_h(8))


Cal._frame = _frame_cal


def xy_masks(V, rect):
    nx, ny, _ = V.n
    X = (V.org[0] + (np.arange(nx) + 0.5) * GV)[:, None]
    Y = (V.org[1] + (np.arange(ny) + 0.5) * GV)[None, :]
    x0, x1, y0, y1 = rect
    return (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)


def sub_vox(V, mask2):
    W = copy.copy(V)
    W.occ = V.occ & mask2[:, :, None]
    return W


# ---------------------------------------------------------------------------------------------------------------
# Render one piece
# ---------------------------------------------------------------------------------------------------------------
def render_piece(scene, pid, cal, own, centre, shift, src="roof", excl=(), samples=48, tmp="", diff_of=None, want_fx=False):
    """own: true-xy rectangle of the piece; excl: rectangles taken out (ridge caps); src: roof | wall | both;
    diff_of: a Cal without the dormer (own = voxels the dormer adds)."""
    pad = 0.5
    bbox = (own[0] - pad, own[1] + pad, own[2] - pad, own[3] + pad)
    t_a = time.time()
    cal.build(bbox)
    t_b = time.time()
    R, Rw = cal.R, cal.Rw
    m_own = xy_masks(R, own)
    for ex in excl:
        m_own &= ~xy_masks(R, ex)
    parts = []
    cx, cy = centre
    own_occ_roof = R.occ & m_own[:, :, None]
    if diff_of is not None:
        diff_of.build(bbox)
        base = diff_of.R
        own_roof_v = copy.copy(R)
        own_roof_v.occ = R.occ & ~base.occ & m_own[:, :, None]
        ctx_roof_v = copy.copy(R)
        ctx_roof_v.occ = R.occ & ~own_roof_v.occ
        parts.append((2, ctx_roof_v, -cx, -cy, shift))
        parts.append((1, own_roof_v, -cx, -cy, shift))
        if Rw is not None:
            ownw = copy.copy(Rw)
            ownw.occ = Rw.occ & ~base.occ & m_own[:, :, None]
            ctxw = copy.copy(Rw)
            ctxw.occ = Rw.occ & ~ownw.occ
            parts.append((2, ctxw, -cx, -cy, shift))
            parts.append((1, ownw, -cx, -cy, shift))
    else:
        o_r = copy.copy(R)
        o_r.occ = own_occ_roof if src in ("roof", "both") else np.zeros_like(R.occ)
        c_r = copy.copy(R)
        c_r.occ = R.occ & ~o_r.occ
        parts += [(2, c_r, -cx, -cy, shift), (1, o_r, -cx, -cy, shift)]
        if Rw is not None:
            o_w = copy.copy(Rw)
            o_w.occ = Rw.occ & m_own[:, :, None] if src in ("wall", "both") else np.zeros_like(Rw.occ)
            c_w = copy.copy(Rw)
            c_w.occ = Rw.occ & ~o_w.occ
            parts += [(2, c_w, -cx, -cy, shift), (1, o_w, -cx, -cy, shift)]
    bx = cal.box
    bx = (max(bx[0], bbox[0]), min(bx[1], bbox[1]), max(bx[2], bbox[2]), min(bx[3], bbox[3]))
    boxes = []
    if bx[1] > bx[0] and bx[3] > bx[2]:
        boxes = [(KR.LAB_BOX, bx[0] - cx, bx[1] - cx, bx[2] - cy, bx[3] - cy, ZE - 1.2 + shift, ZE - 0.06 + shift, PLASTER)]
    t_c = time.time()
    F = P.Field(parts, boxes)
    t_d = time.time()
    b = F.bounds([1])
    if b is None:
        return None
    objs, nf = KR.make_objects(F)
    for ob in objs:
        if ob.pass_index != 1:
            ob.visible_camera = False
    KR.RIG["bounce"].location.z = shift
    KR.RIG["ground"].location.z = shift
    lo, hi = b
    win = KR.win_of(KR.corners(lo, hi))
    KR.set_mode(scene, "day", objs, [])
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.window(scene, win)
    scene.cycles.samples = samples
    img, dt = KR.rnd(scene, tmp, seed=abs(hash(pid)) % 1000, tag=pid)
    fx = {}
    if want_fx:
        try:
            fx = _fx(scene, objs, b, shift, win, tmp, pid, glow=pid.startswith("dormer"))
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"FX ERROR {pid}: {e}", flush=True)
    KR.clear(objs, [])
    print(f'  times build {t_b-t_a:.1f} parts {t_c-t_b:.1f} field {t_d-t_c:.1f} mesh+render {time.time()-t_d:.1f} dt {dt:.1f} vox {R.occ.shape}', flush=True)
    r = KR.trim(img, win)
    if r is not None:
        return r[0], r[1], fx
    return None


class _Ctx:
    part_axis = None
    body_part = None


def _fx(scene, objs, bounds, shift, win, tmp, pid, glow=False):
    """Ground shadow sprite (half resolution, multiply) and, for lit windows, the glow sprite of the piece."""
    out = {}
    ctx = _Ctx()
    ctx.ground, ctx.meta, ctx.sheet, ctx.pid = shift, {"kind": "roof_cell"}, SHEET, pid
    roles = {1: "c", 2: "n"}
    lo, hi = bounds
    sh = KR._shadow_pass(scene, ctx, objs, roles, lo, hi, tmp, None, ("ground",))
    if sh.get("ground"):
        g = sh["ground"]
        im = g[0].copy()
        im[..., 3] = np.clip(im[..., 3] * SHADOW_GAIN, 0.0, 1.0)  # (stronger than the plain render: matches the kit's wall shadows)
        out["shadow"] = (im, g[1])
        out["ground_z"] = int(round(shift * P.RZ / KR.S))
    if glow:
        pad = KR.GLOW_PAD
        w0 = list(win)
        wg = [w0[0] - pad, w0[1] - pad, w0[2] + 2 * pad, w0[3] + 2 * pad]
        for ob in objs:
            ob.hide_render = False
            ob.visible_camera = ob.pass_index == 1
        KR.window(scene, wg)
        KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = False, True
        s0 = scene.cycles.samples
        scene.cycles.samples = 32
        KR.set_mode(scene, "glow", objs, [], on={1})
        lp, _ = KR.rnd(scene, tmp, seed=5, tag="glow")
        Ls = KR.lin(lp[..., :3]) * lp[..., 3:4]
        KR.set_mode(scene, "day", objs, [])
        dc, _ = KR.rnd(scene, tmp, seed=7, tag="glow_dc")
        scene.cycles.samples = s0
        KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
        Dc = KR.q8(dc[..., :3] * dc[..., 3:4] * KR.MOD)
        gsp = KR.q8(np.clip(KR.srgb(KR.lin(Dc) + Ls) - Dc, 0, 1))
        a = gsp.max(-1) * KR.spill_fade(w0, wg, pad)
        a = np.where(a < 2 / 255, 0.0, a)
        rgb = gsp / np.maximum(gsp.max(-1, keepdims=True), 1e-6)
        img = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1).astype(np.float32)
        g = KR.trim(img, wg, thr=1.5 / 255)
        if g is not None:
            out["glow"] = g
    return out


# ---------------------------------------------------------------------------------------------------------------
# Piece catalogue
# ---------------------------------------------------------------------------------------------------------------
def plane_jobs(axis, variant=""):
    """(pid, Cal, own rect, centre, shift, excl, src) of the plane / cap / wall pieces of one axis. variant "t" / "s":
    only the gable wall columns, half-timbered / in stone (ids end in _t / _s). Plain columns carry an attic window."""
    jobs = []
    A0, A1 = -4.0, 4.0
    suf = "_" + variant if variant else ""
    N = NW

    def cal(w, seed=4, hmax=None, walls=True, c0=0.0, attic=False):
        c1 = c0 + w
        sp = gable(axis, A0, A1, c0, c1, ("g", "g"), hmax, seed)
        x0, x1, y0, y1 = rect_xy(axis, A0, A1, c0, c1)
        fills = []
        if walls:  # gable wall under the verge of the visible end (a = A1) and the hidden one
            for idx, ae in ((1, A1), (0, A0)):
                fx0, fx1, fy0, fy1 = rect_xy(axis, ae - ST.W, ae + ST.W, c0 - 0.0, c1)
                fills.append((fx0, fx1, fy0, fy1, TOP - 0.12))
        at = None
        if attic and variant != "t":
            ww, wh = 0.30, 0.38
            apex = ZE + (w / 2.0 + E) * SL
            z0 = apex - wh - (ww / 2 + 0.07) * SL - 0.05
            if z0 > TOP + 0.10:
                uc = (c0 + c1) / 2.0
                if axis == "x":
                    at = ("+x", A1 + ST.W, uc, z0, ww, wh)
                else:
                    at = ("-y", -A1 - ST.W, -uc, z0, ww, wh)
        return Cal([sp], (x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05), fills,
                   timber=(axis, A1, c0, c1) if variant == "t" else None, stone=axis if variant == "s" else None, attic=at)

    def rect_ac(a0, a1, c0, c1):
        return rect_xy(axis, a0, a1, c0, c1)

    def centre(a, c):
        return xy(axis, a, c)

    def capzone(c, a0=-9, a1=9):
        return rect_ac(a0, a1, c - CAPW, c + CAPW)

    s = "x" if axis == "x" else "y"
    if not variant:
        # plain cells: cell a 0..1, c row m
        c6 = lambda seed=4: cal(6, seed, walls=False)  # noqa: E731
        jobs.append((f"r{s}_mid", c6(4), rect_ac(-MG, 1 + MG, 1 - MG, 2 + MG), centre(0.5, 1.5), -1.0, [], "roof"))
        jobs.append((f"r{s}_mid2", c6(9), rect_ac(-MG, 1 + MG, 1 - MG, 2 + MG), centre(0.5, 1.5), -1.0, [], "roof"))
        jobs.append((f"r{s}_eave", c6(4), rect_ac(-MG, 1 + MG, -E, 1 + MG), centre(0.5, 0.5), 0.0, [], "roof"))
        jobs.append((f"r{s}_end", c6(4), rect_ac(3 - MG, 4 + OV, 1 - MG, 2 + MG), centre(3.5, 1.5), -1.0, [], "roof"))
        jobs.append((f"r{s}_eave_end", c6(4), rect_ac(3 - MG, 4 + OV, -E, 1 + MG), centre(3.5, 0.5), 0.0, [], "roof"))
        c5 = cal(5, 4, walls=False)
        jobs.append((f"r{s}_peak", c5, rect_ac(-MG, 1 + MG, 2 - MG, 2.5), centre(0.5, 2.25), -2.0, [capzone(2.5)], "roof"))
        jobs.append((f"r{s}_peak_end", c5, rect_ac(3 - MG, 4 + OV, 2 - MG, 2.5), centre(3.5, 2.25), -2.0, [capzone(2.5)], "roof"))
        if NW <= 3:
            c8 = cal(8, 4, hmax=3, walls=True)
            jobs.append((f"r{s}_deck", c8, rect_ac(-MG, 1 + MG, 3, 4 + MG), centre(0.5, 3.5), -3.0, [capzone(3)], "roof"))
        # caps: anchored on the ridge line; shift = the ridge height in steps
        jobs.append((f"r{s}_cap", c6(4), rect_ac(0, 1, 3 - CAPW, 3 + CAPW), centre(0.5, 3.0), -3.0, [], "roof"))
        jobs.append((f"r{s}_cap_end", c6(4), rect_ac(3, 4 + OV, 3 - CAPW, 3 + CAPW), centre(3.5, 3.0), -3.0, [], "roof"))
    # gable wall columns at the visible end (a = A1): heights up to NW - 1 under a sloping verge
    cw = cal(2 * N, 4, walls=True)
    wr = lambda c0: rect_ac(A1 - ST.W - 0.01, A1 + ST.W + (0.04 if variant == "t" else 0.01), c0 - MG, c0 + 1 + MG)  # noqa: E731
    wc = lambda c0: centre(A1, c0 + 0.5)  # noqa: E731
    for m in range(N):
        jobs.append((f"g{s}_up{m}{suf}", cw, wr(m), wc(m), -float(m), [], "wall"))
        jobs.append((f"g{s}_dn{m}{suf}", cw, wr(N + (N - 1 - m)), wc(N + (N - 1 - m)), -float(m), [], "wall"))
    for m in range(N):
        w = 2 * m + 1
        cp = cal(w, 4, walls=True, attic=True)
        jobs.append((f"g{s}_pk{m}{suf}", cp, wr((w - 1) / 2.0), wc((w - 1) / 2.0), -float(m), [], "wall"))
    if NW <= 3:
        for k in range(3, 0, -1):
            jobs.append((f"g{s}_flat{k}{suf}", cal(2 * k + 2, 4, hmax=k, walls=True), wr(k), wc(k), -float(k), [], "wall"))
    return jobs


def hip_jobs():
    axis = "x"
    sp = gable(axis, -5.0, 4.0, 0.0, 6.0, ("g", "h"), None, 4)
    x0, x1, y0, y1 = rect_xy(axis, -5.0, 4.0, 0.0, 6.0)
    c = Cal([sp], (x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05), [])
    r = lambda a0, a1, c0, c1: rect_xy(axis, a0, a1, c0, c1)  # noqa: E731
    jobs = [("hip_eave", c, r(3 - MG, 4 + OV, -E, 1 + MG), (3.5, 0.5), 0.0, [], "roof"),
            ("hip_mid", c, r(2 - MG, 3 + MG, 1 - MG, 2 + MG), (2.5, 1.5), -1.0, [], "roof")]
    jobs += hip_far_jobs()
    return jobs


def hip_far_jobs():
    """The far edge of a hipped end: the end face's visible half of the cells under the crease that falls away behind it
    (the crease a - c = -2 of a 6 wide roof, end wall at a = 4). One piece per axis: the end face is +x (ridge x) or -y
    (ridge y). The cell's other half (the back slope) is behind the face and never shows."""
    jobs = []
    for axis in ("x", "y"):
        sp = gable(axis, -5.0, 4.0, 0.0, 6.0, ("g", "h"), None, 4)
        x0, x1, y0, y1 = rect_xy(axis, -5.0, 4.0, 0.0, 6.0)
        c = Cal([sp], (x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05), [])
        r = lambda a0, a1, c0, c1, axis=axis: rect_xy(axis, a0, a1, c0, c1)  # noqa: E731
        jobs.append((f"hip_far_{axis}_eave", c, r(3 - MG, 4 + E, 5 - MG, 6.0), xy(axis, 3.5, 5.5), 0.0, [], "roof"))
        jobs.append((f"hip_far_{axis}_mid", c, r(2 - MG, 3 + MG, 4 - MG, 5 + MG), xy(axis, 2.5, 4.5), -1.0, [], "roof"))
    return jobs


def valley_cal(arm_w):
    """Main ridge Y at x = 3 (walls x 0..6), arm ridge X on its +x side, walls y -1..-1+arm_w, running out to x = 12."""
    main = gable("y", -8.0, 8.0, 0.0, 6.0, ("g", "g"), None, 4)
    # gable() maps axis y as (x, y) = (-c, -a): build the main in true coordinates instead
    main = ST.gable_spec(D, -E, 6 + E, -8 - OV, 8 + OV, ZE, SL, "y", 3.0, 3.0 + E, T, verge=("y0", "y1"), seed=4)
    main["hips"] = []
    main["edc"] = main["hw"]
    y0w, y1w = -1.0, -1.0 + arm_w
    rc = (y0w + y1w) / 2.0
    arm = ST.gable_spec(D, 3.0, 12 + OV, y0w - E, y1w + E, ZE, SL, "x", rc, arm_w / 2.0 + E, T, verge=("x1",), seed=4)
    arm["hips"] = []
    arm["edc"] = arm["hw"]
    return Cal([main, arm], (0.05, 12.0, -7.9, 7.9), []), arm_w


def valley_jobs():
    c4, _ = valley_cal(4)
    c3, _ = valley_cal(3)
    # val_mid from a wider arm (ridge one row higher, the same crease through the cell): the game also lays it two or
    # more rows below a ridge, where the arm's ridge cap edge it carried at its top showed as a dark bar mid-slope
    c6, _ = valley_cal(6)
    return [("val_corner", c4, (6 - MG, 6 + E, -1 - E, -1 + MG), (6.0, -1.0), 0.0, [], "roof"),
            ("val_mid", c6, (4 - MG, 5 + MG, 0 - MG, 1 + MG), (4.5, 0.5), -1.0, [], "roof"),
            ("val_top", c3, (4 - MG, 5 + MG, 0 - MG, 1 + MG), (4.5, 0.5), -1.0, [], "roof")]


def dormer_job(axis, small=False):
    """A gabled dormer on the visible plane (ridge along `axis`, plane row c 1..2). Its foot sits on the slates, its roof runs
    back into the slope (depth = its rise / the pitch) and stays below the main ridge.
    small: the dormer2_ piece, for slopes only 2.5-3 steps high (about 0.4 steps lower in all)."""
    A0, A1 = -4.0, 4.0
    main = gable(axis, A0, A1, 0.0, 12.0, ("g", "g"), None, 4)
    x0, x1, y0, y1 = rect_xy(axis, A0, A1, 0.0, 12.0)
    base = Cal([main], (x0 + 0.05, x1 - 0.05, y0 + 0.05, y1 - 0.05), [])
    hw, sl = (0.36, 1.0) if small else (0.5, 1.15)
    wall = 0.46 if small else 0.62  # the dormer's front wall (window and its surround) above the slates
    rise = wall + (hw + 0.08) * sl
    depth = rise / SL + 0.3
    cheek = (wall + 0.15) / SL
    f1 = lambda xx, yy: float(_fields(main, np.array([[xx]]), np.array([[yy]]))[0][0, 0])  # noqa: E731
    if axis == "x":
        dc, fy = 0.5, 1.0 + E        # front face at the plane's c = 1
        hm = f1(dc, fy)
        hout = f1(dc, fy - ST.W)
        ze = hm + wall
        dsp = ST.gable_spec(D, dc - hw - 0.08, dc + hw + 0.08, fy - ST.W, fy + depth, ze, sl, "y", dc, hw + 0.08, 0.14,
                            verge=("y0",), seed=21)
        z0 = hout - 0.03
        fills = [(dc - hw, dc + hw, fy - ST.W, fy + ST.W, z0), (dc - hw - ST.W, dc - hw + ST.W, fy, fy + cheek, z0),
                 (dc + hw - ST.W, dc + hw + ST.W, fy, fy + cheek, z0)]
        win = ("-y", fy - ST.W, dc, hm + 0.07, ze + hw * sl, sl)
        own = (dc - 0.8, dc + 0.8, fy - 0.2, fy + depth + 0.1)
        centre = (0.5, 1.5)
    else:
        dc, fx = -0.5, -(1.0 + E)
        hm = f1(fx, -0.5)
        hout = f1(fx + ST.W, -0.5)
        ze = hm + wall
        dsp = ST.gable_spec(D, fx - depth, fx + ST.W, dc - hw - 0.08, dc + hw + 0.08, ze, sl, "x", dc, hw + 0.08, 0.14,
                            verge=("x1",), seed=21)
        z0 = hout - 0.03
        fills = [(fx - ST.W, fx + ST.W, dc - hw, dc + hw, z0), (fx - cheek, fx, dc - hw - ST.W, dc - hw + ST.W, z0),
                 (fx - cheek, fx, dc + hw - ST.W, dc + hw + ST.W, z0)]
        win = ("+x", fx + ST.W, dc, hm + 0.07, ze + hw * sl, sl)
        own = (fx - depth - 0.1, fx + 0.2, dc - 0.8, dc + 0.8)
        centre = (-1.5, -0.5)
    dsp["hips"] = []
    dsp["edc"] = dsp["hw"]
    cal = Cal([main, dsp], base.box, fills, dorm=(win[0], win[1], win[2], hm + 0.07, 0.28 if small else 0.40, 0.32 if small else 0.44))
    return (f"dormer{'2' if small else ''}_{axis}", cal, own, centre, -1.0, [], "both", base, win)


ORDER_NOTE = "all pieces share seed 4 courses; mid2 is the variant"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out_dir = os.path.abspath(argv[0])
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    only = set(opts["only"].split(",")) if "only" in opts else None
    samples = int(opts.get("samples", 48))
    work = opts.get("work", "A:/IdleRealm/build/kit3_work")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    VARJOBS = [j for v in ("t", "s") for ax in ("x", "y") for j in plane_jobs(ax, v)]
    jobs = plane_jobs("x") + plane_jobs("y") + hip_jobs() + valley_jobs() + VARJOBS
    scene = KR.setup(samples)
    tmp = os.path.join(work, "_roofset_tmp.png")
    crops, glows, shadows, aliases = [], [], [], []
    nofx = "nofx" in opts
    t0 = time.time()
    dorm = [dormer_job("x"), dormer_job("y"), dormer_job("x", True), dormer_job("y", True)]
    todo = [(j, None) for j in jobs] + [((d[0], d[1], d[2], d[3], d[4], d[5], d[6]), d) for d in dorm]
    for (pid, cal, own, centre, shift, excl, src), dj in todo:
        if only and pid not in only:
            continue
        tp = time.time()
        timber_wall = pid.endswith("_t") or pid.endswith("_s")
        # a timber gable column casts the same shadow as the plain one: an alias, no second render
        try:
            r = render_piece(scene, pid, cal, own, centre, shift * SL, src, excl, samples, tmp,
                             diff_of=dj[7] if dj else None, want_fx=not nofx and not timber_wall)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            print(f"PIECE ERROR {pid}: {e}", flush=True)
            continue
        if r is None:
            print(f"EMPTY {pid}", flush=True)
            continue
        img, anc, fx = r
        meta = {"kind": "roof_cell"}
        if timber_wall:
            aliases.append((pid, pid[:-2], {"kind": "roof_cell"}))
        if fx.get("shadow"):
            sh = fx["shadow"]
            shadows.append((pid + "_ground", sh[0], sh[1], {"kind": "roof_cell", "of": pid, "blend": "multiply", "ground": True,
                                                            "ground_z": fx["ground_z"]}))
            meta["shadow"] = True
        if fx.get("glow"):
            glows.append((pid + "_glow", fx["glow"][0], fx["glow"][1], {"kind": "roof_cell", "overlay": True, "of": pid}))
        crops.append((pid, img, anc, meta))
        print(f"piece {pid} {img.shape[1]}x{img.shape[0]} {time.time() - tp:.1f}s", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    sheet = SHEET
    if "merge" in opts:
        done = {c[0] for c in crops}
        crops += KR.load_sheet(out_dir, sheet, skip=done)
        glows += KR.load_sheet(out_dir, sheet + "_glow", skip={d + "_glow" for d in done})
        shadows += KR.load_sheet(out_dir, sheet + "_shadow", half=True, skip={d + "_ground" for d in done})
    alias_list = []
    # a timber gable column casts the same ground shadow as the plain one: a copy of its shadow sprite
    sh_by = {c[0]: c for c in shadows}
    VJ = [j for v in ("t", "s") for ax in ("x", "y") for j in plane_jobs(ax, v)]
    for j in VJ:
        base = j[0][:-2] + "_ground"
        if base in sh_by:
            c = sh_by[base]
            shadows = [x for x in shadows if x[0] != j[0] + "_ground"] + [(j[0] + "_ground", c[1], c[2], dict(c[3], of=j[0]))]
            for k, cc in enumerate(crops):
                if cc[0] == j[0]:
                    crops[k] = (cc[0], cc[1], cc[2], dict(cc[3], shadow=True))
    index, total = KR.pack(crops, sheet, out_dir, alias_list, extra={"step_px": round(STEP_PX, 4), "pitch": SL, "eave": E,
                                                              "overhang": OV, "note": ORDER_NOTE})
    msg = f"saved {sheet}: {len(crops)} pieces + {len(alias_list)} aliases, pages {index['pages']}, {total} sheet px"
    if glows:
        _g, gt = KR.pack(glows, sheet + "_glow", out_dir, extra={"overlay": "additive, night and interiors", "of_sheet": sheet,
                                                              "encoding": "dst += rgb * a"})
        msg += f"; glow {len(glows)}, {gt} px"
    if shadows:
        _s, st = KR.pack(shadows, sheet + "_shadow", out_dir, extra={"of_sheet": sheet, "blend": "multiply",
                                                                  "encoding": "factor = mix(vec3(1), rgb, a)",
                                                                  "ground_shift": KR.ground_shift(), "scale": 1.0})
        msg += f"; shadow {len(shadows)}, {st} px"
    print(msg + f", Time {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
