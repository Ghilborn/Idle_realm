"""Kit v3 voxel layer (docs/art/building_kit_v3.md): the kit v2 piece designs (kit2_pieces / kit2_catalog /
kit2_landmarks / kit2_families) rebuilt at density a, merged into labelled render contexts and meshed for real
Cycles lighting (kit3_render.py).

  Footprint voxel GV = 1/66 unit (a third of kit v2's 1/22, so every cell edge is on the lattice).
  Height voxel VZ = 1 / 78.3837 unit = exactly 1 sheet px at art scale 2.0 (fields are built isotropic at GV and
  resampled in z when meshed), so plinth and storey heights are whole sheet pixels (DIMS).

The kit v2 sources are loaded with a small source transform and registered in sys.modules under their own
names, so every kit v2 builder runs unchanged on the finer grid:
  * Scene(..., v) keeps v as the DESIGN unit (S.dv, used for thicknesses, offsets, tone hashes) and voxelises on
    the grid S.v = dv / 3;
  * `v = S.v` inside builders becomes `v = S.dv` (design lengths), and `<number> * S.v` becomes `* S.dv`;
  * the few places that index the grid (roof heightfields, stamp, rot_scene) keep the grid voxel;
  * no moss: moss_mat() returns the base material and the plinth foot keeps its stone (owner rule);
  * KIT2_EX = 0: edge pieces stop at the cell edge (ownership comes from the object-index pass, no overlap).
"""
import math
import os
import re
import sys
import types

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
os.environ["KIT2_EX"] = "0"

S2 = float(os.environ.get("KIT3_S2", "2.0"))   # art scale (stations tier 1: 4.0)
RZ = 64.0 / math.sqrt(2.0) * math.cos(math.radians(30.0)) * S2   # sheet px per unit of height (78.3837)
RX, RY = 32.0 * S2, 16.0 * S2                    # sheet px per unit along x+y / y-x
DV2 = 1.0 / 22.0                                 # kit v2 design voxel
GV = DV2 / float(os.environ.get("KIT3_GV_DIV", "3"))   # kit v3 footprint voxel (1/66); KIT3_GV_DIV=1.5 -> chunky 1/33 (stations)
VZ = 1.0 / RZ                                    # kit v3 height voxel (1 sheet px)


def zcount(units):
    """Height voxels (= sheet px) of a feature 0..units tall after the z resample."""
    n = int(round(units / GV))
    return int(math.ceil(n * GV / VZ - 0.5))


# --------------------------------------------------------------------------------------------------------------
# Source transform + module loading
# --------------------------------------------------------------------------------------------------------------
def _xform(src, name):
    if name == "kit2_families":
        src = src.replace("        v = S.v\n        nx, ny, _nz = S.n", "        v = S.v  # grid\n        nx, ny, _nz = S.n")
        src = src.replace("        v = S.v  # grid", "        v = S.gridv")
    if name == "kit2_pieces":
        src = src.replace("    X = ((np.arange(nx) + 0.5) * v + S.org[0])", "    X = ((np.arange(nx) + 0.5) * S.v + S.org[0])")
        src = src.replace("    Y = ((np.arange(ny) + 0.5) * v + S.org[1])", "    Y = ((np.arange(ny) + 0.5) * S.v + S.org[1])")
        src = src.replace("zs = ((np.arange(S.n[2]) + 0.5) * v)", "zs = ((np.arange(S.n[2]) + 0.5) * S.v)")
        src = src.replace("- np.asarray(S.org, np.float64)) / v).astype(int)", "- np.asarray(S.org, np.float64)) / S.v).astype(int)")
        src = src.replace("        s.key = (np.floor(s.X / v) * 1.37 + np.floor(s.Y / v) * 3.11 + np.floor(s.Z / v) * 5.73)",
                          "        s.key = (np.floor(s.X / self.dv) * 1.37 + np.floor(s.Y / self.dv) * 3.11 + np.floor(s.Z / self.dv) * 5.73)")
        src = src.replace("    mm = np.where(mos, moss, mm)", "    mm = np.where(mos, mat_b, mm)")
        # Scene: design unit dv, grid v = dv / 3
        src = src.replace("    def __init__(self, x0, x1, y0, y1, z1, v=V):\n        self.v = v\n",
                          "    def __init__(self, x0, x1, y0, y1, z1, v=V):\n        self.dv = v\n        v = v / 3.0\n"
                          "        self.v = v\n        self.gridv = v\n")
        assert "self.dv = v" in src
    # builders: design lengths
    src = re.sub(r"(\n\s+)v = S\.v\b", r"\1v = S.dv", src)
    src = re.sub(r"(\d+(?:\.\d+)?) \* S\.v\b", r"\1 * S.dv", src)
    if name == "kit2_families":
        src = src.replace("        v = S.dv\n        nx, ny, _nz = S.n", "        v = S.gridv\n        nx, ny, _nz = S.n")
    return src


def _load(name):
    path = os.path.join(HERE, name + ".py")
    src = _xform(open(path, encoding="utf-8").read(), name)
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


K = _load("kit2_pieces")
K.moss_mat = lambda S, base_id, k=0.5: base_id
CAT = _load("kit2_catalog")
# wealthy: top 194 grid voxels (64.67 kit-v2 voxels) so that top - pl is the rendered upper storey to the pixel
CAT.DISTRICTS["wealthy"]["top"] = 194 / 3.0
LM = _load("kit2_landmarks")
FAM = _load("kit2_families")

DIMS = {}
for _n in ("common", "slum", "wealthy", "civic", "castle", "farm", "barn"):
    _d = CAT.DISTRICTS[_n]
    DIMS[_n] = {"pl": zcount(_d["pl"] * DV2), "top": zcount(_d["top"] * DV2)}
    assert os.environ.get("KIT3_GV_DIV") or DIMS[_n]["top"] - DIMS[_n]["pl"] == zcount((_d["top"] - _d["pl"]) * DV2), _n


def set_top(cfg):
    """Ground-storey top in units of a district / barn config."""
    return CAT.DISTRICTS[cfg]["top"] * DV2


# --------------------------------------------------------------------------------------------------------------
# Labelled render context: several kit v2 scenes (and proxy boxes) merged on the global lattice
# --------------------------------------------------------------------------------------------------------------
CLS_SOLID, CLS_GLOW, CLS_MAGIC, CLS_GLOW_ALB = 1, 2, 3, 4


def _scene_rgb(S):
    """Albedo (sRGB 0..1) per occupied voxel: the material's mid tone with its per-voxel jitter."""
    tones = np.stack(S.tones)
    t = np.where(S.occ)
    m = S.mat[t]
    col = np.clip(tones[m, 1] * (1.0 + S.jit[t])[:, None], 0, 1)
    return t, col


class Field:
    """Merged, labelled voxel field on the kit v3 lattice. parts: (label, Scene, dx, dy, dz) in units, stamped in
    order (later parts win shared voxels: stamp the context first, the piece last). boxes: (label, x0, x1, y0, y1,
    z0, z1, rgb) proxy solids (stamped first)."""

    def __init__(self, parts, boxes=()):
        lo = np.array([1e9, 1e9, 1e9])
        hi = -lo
        offs = []
        for (lab, S, dx, dy, dz) in parts:
            o = np.round((np.asarray(S.org, np.float64) + (dx, dy, dz)) / GV).astype(int)
            offs.append(o)
            lo = np.minimum(lo, o)
            hi = np.maximum(hi, o + np.array(S.occ.shape))
        for b in boxes:
            bl = np.round(np.array([b[1], b[3], b[5]]) / GV).astype(int)
            bh = np.round(np.array([b[2], b[4], b[6]]) / GV).astype(int)
            lo, hi = np.minimum(lo, bl), np.maximum(hi, bh)
        lo, hi = lo.astype(int), hi.astype(int)
        self.i0 = lo
        n = tuple(int(x) for x in hi - lo)
        lab = np.zeros(n, np.uint8)
        col = np.zeros(n + (3,), np.uint8)
        cls = np.zeros(n, np.uint8)
        for b in boxes:
            bl = np.round(np.array([b[1], b[3], b[5]]) / GV).astype(int) - lo
            bh = np.round(np.array([b[2], b[4], b[6]]) / GV).astype(int) - lo
            sl = tuple(slice(int(a), int(c)) for a, c in zip(bl, bh))
            lab[sl] = b[0]
            col[sl] = np.round(np.array(b[7]) * 255).astype(np.uint8)
            cls[sl] = CLS_SOLID
        for (pl, S, _dx, _dy, _dz), o in zip(parts, offs):
            t, c = _scene_rgb(S)
            ii = (t[0] + o[0] - lo[0], t[1] + o[1] - lo[1], t[2] + o[2] - lo[2])
            lab[ii] = pl
            col[ii] = np.round(c * 255).astype(np.uint8)
            g = S.glow[t]
            mm = getattr(S, "magic_mats", None)
            cc = np.where(g, CLS_GLOW, CLS_SOLID).astype(np.uint8)
            if getattr(S, "glow_albedo", False):
                cc[g] = CLS_GLOW_ALB
            elif mm:
                cc[g & np.isin(S.mat[t], list(mm))] = CLS_MAGIC
            cls[ii] = cc
        # z resample: isotropic GV -> VZ (1 sheet px); the field's z origin stays on a whole number of px
        z0u = lo[2] * GV
        k0 = int(round(z0u / VZ))
        nz2 = int(math.ceil((lo[2] + n[2]) * GV / VZ)) - k0
        src = np.floor(((np.arange(nz2) + k0 + 0.5) * VZ) / GV).astype(int) - lo[2]
        ok = (src >= 0) & (src < n[2])
        src = np.clip(src, 0, n[2] - 1)
        self.lab = lab[:, :, src]
        self.col = col[:, :, src]
        self.cls = cls[:, :, src]
        self.lab[:, :, ~ok] = 0
        self.cls[:, :, ~ok] = 0
        self.o = np.array([lo[0] * GV, lo[1] * GV, k0 * VZ])
        self.vs = np.array([GV, GV, VZ])
        self.n = self.lab.shape

    def bounds(self, labels):
        """World bbox (lo, hi) of the voxels with a label in `labels`."""
        sel = np.isin(self.lab, list(labels))
        if not sel.any():
            return None
        ix = [np.where(sel.any(a))[0] for a in ((1, 2), (0, 2), (0, 1))]
        lo = np.array([i[0] for i in ix]) * self.vs + self.o
        hi = (np.array([i[-1] for i in ix]) + 1) * self.vs + self.o
        return lo, hi

    def glow_points(self, label, facing=None, cell=0.5):
        cell = float(os.environ.get("KIT3_FIRE_CELL", cell))
        lift = float(os.environ.get("KIT3_FIRE_LIFT", "0"))
        """Point lights for the glow voxels of one label: one per `cell`-sized cluster, pushed out of the wall,
        watts by area. Returns [(x, y, z, watts)]."""
        sel = (self.lab == label) & (self.cls >= CLS_GLOW)
        if not sel.any():
            return []
        occ = np.pad(self.lab > 0, 1)
        free = np.zeros_like(sel)
        for ax in range(3):
            for sg in (-1, 1):
                free |= ~np.roll(occ, sg, axis=ax)[1:-1, 1:-1, 1:-1]
        idx = np.argwhere(sel & free)       # the lit surface only
        if not len(idx):
            return []
        p = (idx + 0.5) * self.vs + self.o
        key = np.floor(p / cell).astype(int)
        out = []
        push = {"L": (0.0, -0.28), "R": (0.28, 0.0)}.get(facing, (0.0, 0.0))
        _u, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        for g in range(inv.max() + 1):
            q = p[inv == g]
            c = q.mean(0)
            area = len(q) * GV * VZ
            out.append((float(c[0] + push[0]), float(c[1] + push[1]), float(c[2]) + lift, float(min(40.0, 2.0 + 30.0 * area))))
        return out


DIRS = [(0, 1), (0, -1), (1, 1), (1, -1), (2, 1)]   # no -z faces (never seen from the camera)


def hsh(*a):
    s = 0.0
    for i, x in enumerate(a):
        s = s + np.asarray(x, np.float64) * (12.9898, 78.233, 37.719, 4.581)[i]
    return np.modf(np.abs(np.sin(s) * 43758.5453))[0]


GLOW_AMBER = np.array((0.97, 0.62, 0.26), np.float32)
GLOW_HOT = np.array((0.99, 0.74, 0.38), np.float32)
GLOW_MAGIC = np.array((0.70, 0.46, 0.97), np.float32)


def faces(F):
    """Exposed faces grouped by (label, class): {(lab, cls): (quads (n,4,3), albedo lin (n,3), emission lin (n,3))}."""
    occ = F.lab > 0
    groups = {}
    vs = F.vs
    for di, (ax, sg) in enumerate(DIRS):
        nb = np.zeros_like(occ)
        src = [slice(None)] * 3
        dst = [slice(None)] * 3
        if sg > 0:
            dst[ax], src[ax] = slice(0, -1), slice(1, None)
        else:
            dst[ax], src[ax] = slice(1, None), slice(0, -1)
        nb[tuple(dst)] = occ[tuple(src)]
        idx = np.argwhere(occ & ~nb).astype(np.int32)
        del nb
        if not len(idx):
            continue
        t = (idx[:, 0], idx[:, 1], idx[:, 2])
        lab = F.lab[t]
        cl = F.cls[t]
        c = (F.o + (idx + 0.5) * vs).astype(np.float32)
        o = [0, 1, 2]
        o.remove(ax)
        a, b = o
        q = np.repeat(c[:, None, :], 4, axis=1)
        q[:, :, ax] += sg * vs[ax] / 2
        base_sign = -1 if ax == 1 else 1
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1)) if sg == base_sign else ((-1, -1), (-1, 1), (1, 1), (1, -1))
        for k, (da, db) in enumerate(corners):
            q[:, k, a] += da * vs[a] / 2
            q[:, k, b] += db * vs[b] / 2
        alb = np.power(F.col[t].astype(np.float32) / 255.0, 2.2)
        h = hsh(idx[:, 0] + F.i0[0], idx[:, 1] + F.i0[1], idx[:, 2])[:, None].astype(np.float32)
        em = GLOW_AMBER * (1 - h * 0.5) + GLOW_HOT * (h * 0.5)
        em = np.where((cl == CLS_MAGIC)[:, None], GLOW_MAGIC, em)
        em = np.power(em, 2.2).astype(np.float32)
        em = np.where((cl == CLS_GLOW_ALB)[:, None], alb, em)
        for k in np.unique(cl):
            s1 = cl == k
            for ll in np.unique(lab[s1]):
                s2 = s1 & (lab == ll)
                groups.setdefault((int(ll), int(k)), []).append((q[s2], alb[s2], em[s2]))
    return {k: tuple(np.concatenate([x[i] for x in lst]) for i in range(3)) for k, lst in groups.items()}
