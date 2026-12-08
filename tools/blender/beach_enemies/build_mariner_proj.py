"""Drowned Mariner built FROM the reference: visual hull of the front/side/back masks, colours projected from the reference views.
Anchor and lantern (front view only) are taken from the hand-built v2."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path.insert(0, BL); sys.path.insert(0, HERE)
REPO = os.path.dirname(os.path.dirname(BL)); G = os.path.join(REPO, "build", "mockups", "mariner_grid")
from hero_v6.sdf_core import VoxelCanvas, srgb_to_lin, MAT_STEEL
import build_mariner_v2 as V2
VOX = V2.VOX; PID = V2.PID
PXV = 580.0 / 302.4; FEET = 710; CENT = dict(front=207, side=480, back=725)

def load_ref():
    d = open(os.path.join(G, "ref.ppm"), "rb").read()
    parts = d.split(b"\n", 3); w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], np.uint8).reshape(h, w, 3).astype(np.float32) / 255.0

def sample(img, mask, cols, rows):
    """block-average of img over mask pixels for each (col,row) pair arrays -> (n,3), plus coverage"""
    h = int(round(PXV / 2)); out = np.zeros(cols.shape + (3,), np.float32); cov = np.zeros(cols.shape, np.float32)
    ii = np.clip(rows, h, 1200 - h - 1); jj = np.clip(cols, h, 896 - h - 1)
    acc = np.zeros(cols.shape + (3,), np.float32); cnt = np.zeros(cols.shape, np.float32)
    for dr in range(-h, h + 1):
        for dc in range(-h, h + 1):
            m = mask[ii + dr, jj + dc]
            acc += img[ii + dr, jj + dc] * m[..., None]; cnt += m
    ok = cnt > 0
    out[ok] = acc[ok] / cnt[ok][:, None]
    return out, ok

def build_canvas(with_props=os.environ.get("NOPROPS") is None):
    cv = VoxelCanvas.from_bounds(xmin=-118, xmax=92, ymin=-48, ymax=48, zmin=0.0, zmax=306.0)
    img = load_ref(); mk = dict(np.load(os.path.join(G, "masks.npz")))
    for v in ("side",):   # row gaps in the side mask recessed a whole z-layer (the dark lines): close them vertically (5 rows)
        a = mk[v]
        d = a.copy()
        for k in range(1, 4): d[k:] |= a[:-k]; d[:-k] |= a[k:]
        e = d.copy()
        for k in range(1, 4): e[k:] &= d[:-k]; e[:-k] &= d[k:]
        mk[v] = e | a
    X, Y, Z = np.meshgrid(cv.xs, cv.ys, cv.zs, indexing="ij")
    row = np.rint(FEET - Z * PXV).astype(int)
    cf = np.rint(CENT["front"] + X * PXV).astype(int)
    cs = np.rint(CENT["side"] + Y * PXV).astype(int)
    cb = np.rint(CENT["back"] - X * PXV).astype(int)
    def m(view, c):
        r = np.clip(row, 0, 1199); cc = np.clip(c, 0, 895); return mk[view][r, cc] & (row >= 0) & (row < 1200) & (c >= 0) & (c < 896)
    hull = m("front", cf) & m("side", cs) & m("back", cb)
    # drop the arm region the side view cannot tell apart is kept; carve nothing else
    occ = hull.copy()
    for _ in range(2):   # close 1-2 voxel gaps along z and x (mask noise made dark streak rows)
        g = np.zeros_like(occ); g[:, :, 1:-1] = occ[:, :, :-2] & occ[:, :, 2:]; g[:, :, 2:-1] |= occ[:, :, :-3] & occ[:, :, 3:]
        occ |= g
        g = np.zeros_like(occ); g[1:-1] = occ[:-2] & occ[2:]; occ |= g
    def sh(a, d, ax):
        o = np.zeros_like(a); sl = [slice(None)]*3; sd = [slice(None)]*3
        if d > 0: sl[ax] = slice(d, None); sd[ax] = slice(None, -d)
        else: sl[ax] = slice(None, d); sd[ax] = slice(-d, None)
        o[tuple(sl)] = a[tuple(sd)]; return o
    def morph(a, grow):
        for ax in range(3):
            a = (a | sh(a, 1, ax) | sh(a, -1, ax)) if grow else (a & sh(a, 1, ax) & sh(a, -1, ax))
        return a
    occ = morph(morph(occ, True), False)
    occ = morph(morph(occ, False), True)    # opening: drop 1-voxel sheets (they cast the thin dark lines)    # 3x3x3 closing: removes 1-voxel slits that showed as dark lines
    # ROUND the hull: the three masks give a flat slab with 1-voxel depth steps (edge-on faces rendered as dark lines).
    # Smooth each column's depth range along z and give every row-run an elliptical cross-section.
    anyc0 = occ.any(1); ny_ = occ.shape[1]
    ymin = np.where(anyc0, np.argmax(occ, 1), 0).astype(np.float32); ymax = np.where(anyc0, ny_ - 1 - np.argmax(occ[:, ::-1], 1), 0).astype(np.float32)
    K = 9
    def smooth_z(a):
        w = anyc0.astype(np.float32); out = np.zeros_like(a); cnt = np.zeros_like(a)
        for d in range(-(K // 2), K // 2 + 1):
            out += np.roll(a * w, d, 1); cnt += np.roll(w, d, 1)
        return np.where(cnt > 0, out / np.maximum(cnt, 1), a)
    ymin_s, ymax_s = smooth_z(ymin), smooth_z(ymax)
    ymid = (ymin_s + ymax_s) / 2; half = (ymax_s - ymin_s) / 2 + 0.5
    fac = np.ones_like(ymid)
    for z in range(occ.shape[2]):
        rr = anyc0[:, z]; x = 0
        while x < len(rr):
            if rr[x]:
                x2 = x
                while x2 + 1 < len(rr) and rr[x2 + 1]: x2 += 1
                if x2 - x >= 3:
                    xc = (x + x2) / 2; hw = (x2 - x) / 2 + 0.7
                    xs_ = np.arange(x, x2 + 1); fac[xs_, z] = np.sqrt(np.clip(1 - ((xs_ - xc) / hw) ** 2, 0.0, 1))
                x = x2 + 1
            else: x += 1
    fac = np.clip(fac, 0.45, 1.0)
    yy = np.arange(ny_)[None, :, None]
    occ = occ & (np.abs(yy - ymid[:, None, :]) <= (half * fac)[:, None, :]) & anyc0[:, None, :]
    # per-column depth for front/back colour choice
    ny = cv.ny
    anyc = occ.any(1)
    yidx = np.arange(ny)[None, :, None]
    yf = np.where(anyc, np.argmax(occ, 1), 0)[:, None, :]
    yb = np.where(anyc, ny - 1 - np.argmax(occ[:, ::-1], 1), 0)[:, None, :]
    t = (yidx - yf) / np.maximum(1, (yb - yf))
    # exposure in x (lateral faces) uses the side view
    xp = np.zeros_like(occ); xp[:-1] = ~occ[1:]; xp[-1] = True
    xm = np.zeros_like(occ); xm[1:] = ~occ[:-1]; xm[0] = True
    yp = np.zeros_like(occ); yp[:, :-1] = ~occ[:, 1:]; yp[:, -1] = True
    ym = np.zeros_like(occ); ym[:, 1:] = ~occ[:, :-1]; ym[:, 0] = True
    lateral = occ & (xp | xm) & ~(yp | ym)
    # side image only for the outermost +x voxel of each (y,z) line (the visible flank); elsewhere it would smear across x
    outer = occ & (np.cumsum(occ[::-1], 0)[::-1] == 1)
    use_side = outer & ~(yp | ym) & (xp)
    outer_m = occ & (np.cumsum(occ, 0) == 1) & ~(yp | ym) & xm & ~use_side   # -x flank: mirror of the side view
    cs_m = np.rint(CENT["side"] - Y * PXV).astype(int)
    use_front = occ & ~use_side & ~outer_m & (t < 0.5)
    use_back = occ & ~use_side & ~outer_m & (t >= 0.5)
    rgb = np.zeros(occ.shape + (3,), np.float32)
    # chroma-keyed masks for sampling: use the silhouette masks themselves
    for sel, view, c in ((use_front, "front", cf), (use_back, "back", cb), (use_side, "side", cs), (outer_m, "side", cs_m)):
        idx = np.nonzero(sel)
        col, ok = sample(img, mk[view], c[idx], row[idx])
        rgb[idx] = col
        bad = ~ok; rgb[idx[0][bad], idx[1][bad], idx[2][bad]] = (0.35, 0.25, 0.17)
    cv.occ[:] = occ; cv.rgb[:] = srgb_to_lin(np.clip(rgb, 0, 1)); cv.mat[occ] = 4; cv.part[occ] = PID["coat"]
    cv.clean(passes=1)
    if with_props:
        old = V2.build_canvas()
        pm = old.occ & ((old.part == PID["anchor"]) | (old.part == PID["lantern"]))
        cv.occ[pm] = True; cv.rgb[pm] = old.rgb[pm]; cv.mat[pm] = old.mat[pm]; cv.part[pm] = old.part[pm]
    return cv

def diag(cv):
    n = cv.occ.sum((0, 1)); print("per-z solid counts dips:", [(int(i), int(n[i])) for i in range(1, len(n)-1) if n[i] < 0.8*min(n[i-1], n[i+1])][:20])

if __name__ == "__main__":
    cv = build_canvas(); print("solid", int(cv.occ.sum())); diag(cv)
