"""Shrink-wrap the clothes onto the body: each garment is a shell of k voxels grown OUT from the body surface inside its region
(so it can never sit inside the body), coloured from the nearest voxel of the fitted clothes (clothes_<label>.npz) with the dark invented
back replaced by the front colour. Hair and belt keep their own fitted voxels. Saves build/mockups/hero_test/clothes_wrap.npz
blender -b --python tools/blender/hero_test/wrap_clothes.py -- <body_label n250_fix> <clothes_label n250> [--cfg=<json overrides>]"""
import bpy, sys, os, json
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; bl, cl = a[0], a[1]
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); D = os.path.join(REPO, "build", "mockups", "hero_test")
b = np.load(os.path.join(D, f"body_{bl}.npz")); c = np.load(os.path.join(D, f"clothes_{cl}.npz")); hv = float(b["hv"]); zmin = float(b["zmin"])
CFG = dict(shirt_k=2, trousers_k=4, boots_k=4, cuffs_k=3, shirt_z=(0.03, 0.345), sleeve_z=0.12, arm_x=0.125, trousers_z=(-0.33, 0.075),
           boots_z=-0.265, cuffs_z=(-0.035, 0.06), neck_cut=(0.26, 0.05), back_blur=20, sleeve_k=3, trousers_low_k=4, back_gain=1.7)
for x in a:
    if x.startswith("--cfg="): CFG.update(json.loads(x[6:]))
PAD = 8; lo_ = np.minimum(b["origin"], c["origin"]).astype(int); hi_ = np.maximum(b["origin"] + b["occ"].shape, c["origin"] + c["occ"].shape).astype(int)
org = lo_ - PAD; shape = hi_ - lo_ + 2 * PAD
def embed(arr, o, fill=0):
    out = np.zeros(tuple(shape) + arr.shape[3:], arr.dtype) if arr.ndim > 3 else np.zeros(tuple(shape), arr.dtype)
    d = np.array(o).astype(int) - org; sl = tuple(slice(d[i], d[i] + arr.shape[i]) for i in range(3)); out[sl] = arr; return out
B = embed(b["occ"], b["origin"]); CO = embed(c["occ"], c["origin"]); CP = embed(c["part"], c["origin"]); CR = embed(c["rgb"], c["origin"])
nx, ny, nz = shape
X = ((np.arange(nx) + org[0]) / hv)[:, None, None]; Y = ((np.arange(ny) + org[1]) / hv)[None, :, None]; Z = ((np.arange(nz) + org[2]) / hv + zmin)[None, None, :]
def dilate(m, k):
    for _ in range(k):
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; g[:, :, 1:] |= m[:, :, :-1]; g[:, :, :-1] |= m[:, :, 1:]; m = g
    return m
def erode(m, k):
    return ~dilate(~m, k)
def smooth(m, k, extra=7):
    """dilate by k with the surface smoothed: dilate k+extra then erode extra, which fills creases and wrinkles of the body under it"""
    return erode(dilate(m, k + extra), extra)
zfloor = Z[0, 0, np.nonzero(B.any((0, 1)))[0].min()]
ax = np.abs(X); arm = ax > CFG["arm_x"]
regions = {
    2: (dilate(B, CFG["shirt_k"]) & ~B & (Z >= CFG["shirt_z"][0]) & (Z <= CFG["shirt_z"][1]) & ~(arm & (Z < CFG["sleeve_z"]))),
    3: (smooth(B, CFG["trousers_k"]) & ~B & (Z >= CFG["trousers_z"][0]) & (Z <= CFG["trousers_z"][1]) & ~(arm & (Z > -0.13))),
    5: (smooth(B, CFG["boots_k"]) & ~B & (Z <= CFG["boots_z"]) & (Z >= zfloor - 1e-6)),
    6: (dilate(B, CFG["cuffs_k"]) & ~B & (Z >= CFG["cuffs_z"][0]) & (Z <= CFG["cuffs_z"][1]) & arm),
}
regions[2] |= (dilate(B, CFG["sleeve_k"]) & ~B & arm & (Z >= CFG["sleeve_z"]) & (Z <= CFG["shirt_z"][1]))                 # sleeves one voxel thicker (hollow undersides)
_lowk = smooth(B, CFG["trousers_low_k"]); regions[3] |= (_lowk & ~B & (Z <= -0.12) & (Z >= CFG["trousers_z"][0]) & (ax < 0.17))
armpit = (B | regions[2]); closed = erode(dilate(armpit, 4), 4) & ~armpit & (Z >= 0.06) & (Z <= 0.24) & (ax > 0.09)      # close the slit between sleeve and torso
regions[2] |= closed
fold = smooth(B, 5) & ~B & (Z >= -0.305) & (Z <= -0.262) & (Z >= zfloor)                       # folded-over boot top
regions[5] |= fold
roll = dilate(B, 4) & ~B & arm & (Z >= 0.10) & (Z <= 0.14)                                       # rolled sleeve cuff
regions[2] |= roll
occ = np.zeros(shape, bool); part = np.zeros(shape, np.uint8); rgb = np.zeros(tuple(shape) + (3,), np.float32)
def colour_from(pid, target):
    """colours for `target` voxels: nearest voxel (6-neighbour flood, up to 24 steps) of the fitted piece(s) of part pid"""
    src = CO & (CP == pid); col = np.where(src[..., None], CR, 0).astype(np.float32); have = src.copy()
    for _ in range(48):
        if not (target & ~have).any(): break
        for axn in range(3):
            for dd in (1, -1):
                nb = np.roll(have, dd, axn); take = nb & ~have
                col[take] = np.roll(col, dd, axn)[take]; have |= take
    return col, have
def front_colour_back(mask, col, blur):
    """replace the colour of the back half (y beyond each column's mid) with the blurred front colour of the same (x, z) column"""
    anyc = mask.any(1); yf = np.where(anyc, np.argmax(mask, 1), 0); yb = np.where(anyc, ny - 1 - np.argmax(mask[:, ::-1], 1), 0)
    ii, kk = np.meshgrid(np.arange(nx), np.arange(nz), indexing="ij"); front = col[ii, yf, kk]; w = anyc.astype(np.float32)
    def box(arr, axn, r):
        cs = np.cumsum(np.pad(arr, [(r + 1, r) if i == axn else (0, 0) for i in range(arr.ndim)]), axis=axn); n = arr.shape[axn]
        sl = lambda s: tuple(s if i == axn else slice(None) for i in range(arr.ndim)); return cs[sl(slice(2 * r + 1, 2 * r + 1 + n))] - cs[sl(slice(0, n))]
    r = int(blur); num = box(box(front * w[..., None], 0, r), 1, r); den = np.maximum(box(box(w, 0, r), 1, r), 1e-6)[..., None]; sm = num / den
    mid = (yf + yb) / 2.0; J = np.arange(ny)[None, :, None]; back = mask & (J > mid[:, None, :]); ix, iy, iz = np.nonzero(back); col = col.copy(); col[ix, iy, iz] = sm[ix, iz]; return col
def lift_dark(col, mask, ref, floor=0.6):
    """dark voxels (the inside faces of the glb garments, dark invented backs) take the garment's typical colour, lighter than its dark parts"""
    lum = col.mean(-1); medc = np.median(ref, 0); medl = float(medc.mean()); bad = mask & (lum < floor * medl)
    col = col.copy(); col[bad] = medc * np.clip(lum[bad] / max(medl, 1e-6), 0.8, 1.0)[:, None]; return col
for pid in (2, 3, 5, 6):
    r = regions[pid]; col, have = colour_from(pid, r)
    ref = CR[CO & (CP == pid)] if (CO & (CP == pid)).any() else np.array([[.3, .3, .3]])
    ref = ref[ref.mean(1) >= np.percentile(ref.mean(1), 50)]          # the lit front colours only: the glb's backs and inside faces are near black and would drag the median down
    col = lift_dark(col, r, ref)
    col = front_colour_back(r, col, CFG["back_blur"])
    col = lift_dark(col, r, ref, 0.9 if pid in (3, 5, 6) else 0.75)
    if pid in (3, 5, 6):                      # these sit in the shade at the back: a little lighter so they do not merge
        anyc = r.any(1); yf = np.where(anyc, np.argmax(r, 1), 0); yb = np.where(anyc, ny - 1 - np.argmax(r[:, ::-1], 1), 0); J = np.arange(ny)[None, :, None]
        backh = r & (J > ((yf + yb) / 2.0)[:, None, :]); col = col.copy(); col[backh] = np.clip(col[backh] * CFG["back_gain"], 0, 1)
    if pid in (3,):                        # the glb trousers texture has dark seams/waistband: pull toward the lit median so it reads as plain cloth
        medl = np.median(ref, 0); col = np.clip(0.3 * col + 0.7 * medl[None, None, None, :] * np.ones_like(col), 0, 1) if False else np.clip(0.3 * col + 0.7 * medl, 0, 1); col = np.clip(col * 1.1, 0, 1)
    if pid == 5:                                  # folded boot top: a lighter band
        col = col.copy(); col[r & (Z >= -0.305)] = np.clip(col[r & (Z >= -0.305)] * 1.2 + 0.02, 0, 1)
        col[r] = np.clip(col[r] * 1.1, 0, 1)
    if pid == 6:                              # bracers: tan-brown leather with darker stitched bands at both ends
        tan = np.array([0.22, 0.08, 0.018], np.float32); col = np.where(r[..., None], tan, col).astype(np.float32)
        band = r & ((Z < CFG["cuffs_z"][0] + 0.016) | (Z > CFG["cuffs_z"][1] - 0.016)); col[band] = tan * 0.4
    if pid == 6:                              # a lighter edge round the top of each cuff
        top = r & (Z >= CFG["cuffs_z"][1] - 0.013); col = col.copy(); col[top] = np.clip(col[top] * 1.5 + 0.03, 0, 1)
    missing = r & ~have; med = np.median(CR[CO & (CP == pid)], 0) if (CO & (CP == pid)).any() else np.array([.3, .3, .3]); col[missing] = med   # never black
    if pid == 2:      # sleeve ends and the armpit fill take the plain shirt colour (the glb's sleeve ends are dark)
        medc = np.median(col[r & (Z > 0.18) & (Z < 0.28) & (ax < 0.12)], 0); hem = r & arm & (Z < CFG["sleeve_z"] + 0.045); col = col.copy(); col[hem] = medc; col[closed & r] = medc * 0.9
        col[roll & r] = medc * 1.0; col[roll & r & (Z > 0.128)] = np.clip(medc * 1.12, 0, 1)      # lighter lip on the rolled cuff
        top = r & (Z > 0.24) & (ax < 0.16); col[top] = np.clip(np.maximum(col[top], medc * 0.9), 0, 1)       # clean collar smudges
        for sx in ():                  # two hanging cords down the chest
            cord = r & (np.abs(X - sx) < 0.004) & (Z > 0.13) & (Z < 0.27) & (Y < 0.0); col[cord] = np.array([0.36, 0.25, 0.14], np.float32)
    if pid == 2:      # V neck cut AFTER colouring (a hole in the front would make the back copy black): a V that widens upward, front half only
        zt = CFG["neck_cut"][0]; hw = CFG["neck_cut"][1]; v = (Z > zt) & (ax < hw * (Z - zt) / max(CFG["shirt_z"][1] - zt, 1e-6)) & (Y < 0.0); r = r & ~v
    if pid == 2:
        dk = r & (col.mean(-1) < 0.15); 0 and print('DBG dark shirt', int(dk.sum()), 'closed', int((dk & closed).sum()), 'roll', int((dk & roll).sum()), 'arm', int((dk & arm).sum()), 'missing', int((dk & ~have).sum()))
    occ |= r; part[r] = pid; rgb[r] = col[r]
# hair and belt: the fitted voxels as they are (hair back colour: same front->back trick, hair has a real back in the glb only if shaded)
for pid in (4, 1):
    m = CO & (CP == pid); col = front_colour_back(m, CR, 2 if pid == 4 else 1)
    if pid == 4: col = np.clip(lift_dark(col, m, CR[m], 0.95) * 1.2, 0, 1)
    if pid == 1: col = 0.5 * col + 0.5 * CR                         # hair keeps some of its own back shading
    occ |= m; part[m] = pid; rgb[m] = col[m]
if os.environ.get('FEMALE_KEEP') is None:
  pass
# scalp cap: the glb hair is open on top and the bald body skull shows through: a 2-voxel hair cap over the crown and back of the head
hairm = (part == 1); hcol = np.median(rgb[hairm], 0) if hairm.any() else np.array([.2, .08, .03])
cap = dilate(B, 2) & ~B & ~occ & (Z > 0.40) & (np.abs(X) < 0.075) & ((Z > 0.455) | (Y > 0.0)) & ~((Y < -0.02) & (Z < 0.47))
occ |= cap; part[cap] = 1; rgb[cap] = hcol * (0.85 + 0.3 * np.random.default_rng(5).random(int(cap.sum())))[:, None]
# belt strap: extend the hanging strap (belt voxels on the wearer's left, below the belt line) 12 voxels further down
bi, bj, bk = np.nonzero((part == 4) & (X > 9.0) & (Z < 0.0))
if len(bi):
    low = {}
    for i_, j_, k_ in zip(bi, bj, bk):
        if (i_, j_) not in low or k_ < low[(i_, j_)]: low[(i_, j_)] = k_
    for (i_, j_), k_ in low.items():
        for t in range(1, 13):
            if k_ - t >= 0 and not occ[i_, j_, k_ - t] and not B[i_, j_, k_ - t]: occ[i_, j_, k_ - t] = True; part[i_, j_, k_ - t] = 4; rgb[i_, j_, k_ - t] = rgb[i_, j_, k_]
# spiky hair: cones of hair voxels pushed out from the crown and sides (not the face), like the reference's ragged strands
hm = (part == 1) & False; hi_, hj_, hk_ = np.nonzero(hm)
if len(hi_):
    rng = np.random.default_rng(3); ctr = np.array([hi_.mean(), hj_.mean(), hk_.mean()]); zc = hk_.mean()
    for _ in range(110):
        q = rng.integers(len(hi_)); p0 = np.array([hi_[q], hj_[q], hk_[q]], float); d = p0 - ctr; d[2] += 0.25 * np.linalg.norm(d); d[0] += 0.12 * np.linalg.norm(d)      # lean upward and a little to the side (swept)
        if _ >= 80 and abs(d[0]) < 0.6 * np.linalg.norm(d): continue                                                              # the extra tufts: the sides only
        if d[1] < -0.25 * np.linalg.norm(d) and hk_[q] < zc + 0.02 * hv: continue                                                     # keep the face clear
        if d[1] < -0.4 * np.linalg.norm(d): d[2] -= 0.2 * np.linalg.norm(d)                                                          # fringe: forward and slightly down
        d /= np.linalg.norm(d); L = int(rng.integers(7, 13))
        base = rgb[hi_[q], hj_[q], hk_[q]]
        for t in range(L):
            rad = max(0.0, 3.0 * (1 - t / L) ** 1.3); c0 = p0 + d * (t + 1)
            for ox in range(-2, 3):
                for oy in range(-2, 3):
                    for oz in range(-2, 3):
                        if ox * ox + oy * oy + oz * oz <= rad * rad + 0.3:
                            ii, jj, kk = int(round(c0[0] + ox)), int(round(c0[1] + oy)), int(round(c0[2] + oz))
                            if 0 <= ii < nx and 0 <= jj < ny and 0 <= kk < nz and not occ[ii, jj, kk] and not B[ii, jj, kk]:
                                occ[ii, jj, kk] = True; part[ii, jj, kk] = 1; rgb[ii, jj, kk] = base * (0.9 + 0.2 * t / L)
MATS = np.array([0, 2, 4, 4, 5, 5, 5], np.uint8); mat = np.where(occ, MATS[part], 0).astype(np.uint8)
np.savez_compressed(os.path.join(D, "clothes_wrapf.npz"), occ=occ, rgb=rgb, mat=mat, part=part, origin=org, zmin=zmin, hv=hv)
print("wrapped", {p: int((part == p).sum()) for p in (1, 2, 3, 4, 5, 6)})
