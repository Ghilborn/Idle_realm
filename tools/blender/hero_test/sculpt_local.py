"""Local sculpts on a TRELLIS body, each confined to its own band of the figure; everything outside a band is left exactly as it was.
blender -b --python tools/blender/hero_test/sculpt_local.py -- <in.glb> <out.glb> [ops=oblique,buttock,head] [side_ref]
  oblique   the two waist dents (front view) are made equal. SC_OBL_TARGET=shallow brings the shallower flank IN to the deeper one
            (default), =deep pushes the deeper flank OUT to the shallower one. SC_OBL scales how far (1 = all the way).
  buttock   the rear's bulge behind the hip-to-thigh line (side view) is reduced to SC_BUT of itself (default 0.65).
  head      the whole head profile (side view) is remapped to the side reference's: forehead, nose, lips, chin, back of the skull.
            The head band of each figure is matched end to end, so this changes the profile's SHAPE, never the head's size.
            SC_HEAD is how much of the way to go (default 1).
Bands are measured, and each sculpt works on the silhouette's deviation from a straight chord across its band, so a band's ends never move."""
import bpy, sys, os, numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
OPS = set((a[2] if len(a) > 2 else "oblique,buttock,head").split(","))
SIDE_REF = a[3] if len(a) > 3 else ""
RES = 1400.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
P = []
for o in objs:
    o.data.calc_loop_triangles(); n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    Mw = np.array(o.matrix_world); P.append((o, (np.c_[co.reshape(-1, 3), np.ones(n)] @ Mw.T)[:, :3]))
A = np.concatenate([w for _, w in P]); z0, z1 = A[:, 2].min(), A[:, 2].max(); hz = z1 - z0
ZTOP = z1

def raster(h):
    hv = [h(w) for _, w in P]; hmin = min(v.min() for v in hv); hmax = max(v.max() for v in hv)
    W = int((hmax - hmin) * RES) + 4; H = int(hz * RES) + 4; S = np.zeros((H + 2, W + 2), bool)
    for (o, w), g in zip(P, hv):
        for t in o.data.loop_triangles:
            i3 = list(t.vertices); q = np.c_[(g[i3] - hmin) * RES + 1, (ZTOP - w[i3, 2]) * RES + 1]
            x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
            x0 = max(x0, 0); y0 = max(y0, 0); x1 = min(x1, W); y1 = min(y1, H)
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
            if abs(d) < 1e-9: continue
            wa = ((q[1, 1] - q[2, 1]) * (gx - q[2, 0]) + (q[2, 0] - q[1, 0]) * (gy - q[2, 1])) / d
            wb = ((q[2, 1] - q[0, 1]) * (gx - q[2, 0]) + (q[0, 0] - q[2, 0]) * (gy - q[2, 1])) / d
            ins = (wa >= -0.02) & (wb >= -0.02) & (wa + wb <= 1.02); S[gy[ins], gx[ins]] = True
    return S, hmin

SF, fmin = raster(lambda w: w[:, 0])
SS, smin = raster(lambda w: -w[:, 1])
c = SF.sum(1); kk = np.nonzero(c >= 0.02 * c.max())[0]                          # the figure itself: a loose speck must not set the bands
rt, rb = int(kk.min()), int(kk.max()); z1 = ZTOP - (rt - 1) / RES; z0 = z1 - (rb - rt) / RES; hz = z1 - z0
cx = float(np.average(np.arange(SF.shape[1]), weights=SF[rt:rb + 1].sum(0) + 1e-9) - 1) / RES + fmin
print("figure: height %.4f, centre line x %.4f" % (hz, cx))
MINW = int(0.012 * hz * RES)

def runs(S, hmin, z):
    r = int((ZTOP - z) * RES + 1)
    if r < 0 or r >= S.shape[0]: return []
    d = np.diff(np.r_[0, S[r].astype(np.int8), 0]); s = np.nonzero(d == 1)[0]; e = np.nonzero(d == -1)[0] - 1
    k = (e - s + 1) >= MINW
    return [((s[i] - 1) / RES + hmin, (e[i] - 1) / RES + hmin) for i in range(len(s)) if k[i]]

def torso(S, hmin, z):
    for lo, hi in runs(S, hmin, z):
        if lo - 1e-4 <= cx <= hi + 1e-4: return lo, hi
    return None

def widest(S, hmin, z):                                                          # above the shoulders there is only the head and neck
    r = runs(S, hmin, z); return max(r, key=lambda t: t[1] - t[0]) if r else None

def smooth(v, k=7):
    w = np.hanning(k); w /= w.sum(); return np.convolve(np.pad(v, k // 2, mode="edge"), w, "valid")

def fill(v):
    ok = ~np.isnan(v); i = np.arange(len(v)); return smooth(np.interp(i, i[ok], v[ok]))

NS = 140; done = []

# ---------------------------------------------------------------------------- oblique
if "oblique" in OPS:
    Z = np.linspace(z0 + 0.555 * hz, z0 + 0.725 * hz, NS)
    L = np.full(NS, np.nan); R = np.full(NS, np.nan)
    for i, z in enumerate(Z):
        t = torso(SF, fmin, z)
        if t: L[i], R[i] = cx - t[0], t[1] - cx
    L, R = fill(L), fill(R)
    dev = {}
    for nm, E in (("-x", L), ("+x", R)): dev[nm] = np.maximum(np.linspace(E[0], E[-1], NS) - E, 0)
    print("waist dent, as a fraction of body height: -x side %.4f, +x side %.4f" % (dev["-x"].max() / hz, dev["+x"].max() / hz))
    deep = "-x" if dev["-x"].max() > dev["+x"].max() else "+x"; shallow = "+x" if deep == "-x" else "-x"
    which = os.environ.get("SC_OBL_TARGET", "shallow")
    side = shallow if which == "shallow" else deep
    r = (dev[deep].max() if side == shallow else dev[shallow].max()) / max(dev[side].max(), 1e-6)
    k = 1 + float(os.environ.get("SC_OBL", 1.0)) * (r - 1)
    E = L if side == "-x" else R; sgn = -1.0 if side == "-x" else 1.0
    ch = np.linspace(E[0], E[-1], NS); new = ch - (ch - E) * k
    print("%s the %s flank to %.0f%% of its dent (max move %.4f of body height)"
          % ("taking in" if k > 1 else "filling", side, 100 * k, np.abs(new - E).max() / hz))
    for o, w in P:
        sel = (w[:, 2] >= Z[0]) & (w[:, 2] <= Z[-1]) & (np.sign(w[:, 0] - cx) == sgn)
        e = np.interp(w[sel, 2], Z, E); nw = np.interp(w[sel, 2], Z, new); d = np.abs(w[sel, 0] - cx)
        s = np.where(d <= e * 1.02, nw / np.maximum(e, 1e-6), 1.0)               # the arm, beyond the torso's own edge, is left alone
        w[sel, 0] = cx + (w[sel, 0] - cx) * s
    done.append("oblique")

# ---------------------------------------------------------------------------- buttock
if "buttock" in OPS:
    Z = np.linspace(z0 + 0.435 * hz, z0 + 0.605 * hz, NS)
    B = np.full(NS, np.nan); F = np.full(NS, np.nan); XL = np.full(NS, np.nan); XR = np.full(NS, np.nan)
    for i, z in enumerate(Z):
        t = torso(SS, smin, z); u = torso(SF, fmin, z)
        if t: F[i], B[i] = t[1], t[0]
        if u: XL[i], XR[i] = u
    B, F, XL, XR = fill(B), fill(F), fill(XL), fill(XR)
    ch = np.linspace(B[0], B[-1], NS); dev = np.minimum(B - ch, 0)
    k = float(os.environ.get("SC_BUT", 0.65)); new = ch + dev * k
    print("rear bulge %.4f of body height -> %.4f (max move %.4f)" % (-dev.min() / hz, -(new - ch).min() / hz, np.abs(new - B).max() / hz))
    for o, w in P:
        sel = (w[:, 2] >= Z[0]) & (w[:, 2] <= Z[-1])
        b = np.interp(w[sel, 2], Z, B); nb = np.interp(w[sel, 2], Z, new); fr = np.interp(w[sel, 2], Z, F)
        xl = np.interp(w[sel, 2], Z, XL); xr = np.interp(w[sel, 2], Z, XR)
        mid = (fr + b) / 2; dep = -w[sel, 1]
        g = np.clip(np.minimum(w[sel, 0] - xl, xr - w[sel, 0]) / (0.12 * (xr - xl)), 0, 1)    # fades out at the hips' sides: never the arms
        s = np.where(dep < mid, (nb - mid) / np.minimum(b - mid, -1e-6), 1.0)
        nd = mid + (dep - mid) * s; w[sel, 1] = -(dep + g * (nd - dep))
    done.append("buttock")

# ---------------------------------------------------------------------------- head profile
if "head" in OPS and SIDE_REF:
    img = bpy.data.images.load(SIDE_REF); W2, H2 = img.size
    px = np.array(img.pixels[:], np.float32).reshape(H2, W2, 4)[::-1]
    Rm = (px[..., 3] > 0.5) if px[..., 3].min() < 0.5 else (px[..., :3].min(2) < 0.965)
    cnt = Rm.sum(1); kk2 = np.nonzero(cnt >= 0.02 * cnt.max())[0]; q0, q1 = int(kk2.min()), int(kk2.max()); ppu = q1 - q0 + 1
    rb_ = np.full(ppu, np.nan); rf_ = np.full(ppu, np.nan)
    for i in range(int(0.30 * ppu)):
        cl = np.nonzero(Rm[q0 + i])[0]
        if len(cl): rb_[i], rf_[i] = cl.min(), cl.max()                          # reference faces +x: min = back of the head
    wid = rf_ - rb_                                                              # from the crown down: the skull widens, the neck pinches, the shoulders flare
    im = int(np.nanargmax(wid[:int(0.13 * ppu)])); nk = im + int(np.nanargmin(wid[im:int(0.21 * ppu)]))
    print("reference head: crown to neck %.3f of body height" % (nk / float(ppu)))
    Zh = np.linspace(z1 - 0.25 * hz, z1, NS)
    MB = np.full(NS, np.nan); MF = np.full(NS, np.nan)
    for i, z in enumerate(Zh):
        t = widest(SS, smin, z)
        if t: MB[i], MF[i] = t                                                   # front-positive: t[0] back of the head, t[1] the face
    MB, MF = fill(MB), fill(MF)
    mw = MF - MB; lo = int(0.28 * NS); im2 = lo + int(np.argmax(mw[lo:])); nm = lo + int(np.argmin(mw[lo:im2 + 1])); zneck = Zh[nm]
    print("model head: crown to neck %.3f of body height (neck at %.3f)" % ((z1 - zneck) / hz, (zneck - z0) / hz))
    u = np.clip((Zh - zneck) / max(z1 - zneck, 1e-6), 0, 1)                      # 0 at the neck, 1 at the crown, for both figures
    ri = nk - u * nk                                                             # the reference's own head band, end to end
    rfp = np.interp(ri, np.arange(ppu), fill(rf_)); rbp = np.interp(ri, np.arange(ppu), fill(rb_))
    mnc = (MB[nm] + MF[nm]) / 2; rnc = (rbp[0] + rfp[0]) / 2
    NF = mnc + (rfp - rnc) / ppu * hz; NB = mnc + (rbp - rnc) / ppu * hz         # the reference profile, placed on the model's neck
    g = float(os.environ.get("SC_HEAD", 1.0)) * np.clip(u / 0.25, 0, 1)          # eases in above the neck, so the neck itself does not kink
    NF = MF + g * (NF - MF); NB = MB + g * (NB - MB)
    print("head profile: face moves up to %.4f, back of skull up to %.4f of body height" % (np.abs(NF - MF).max() / hz, np.abs(NB - MB).max() / hz))
    for o, w in P:
        sel = w[:, 2] >= zneck
        b = np.interp(w[sel, 2], Zh, MB); f = np.interp(w[sel, 2], Zh, MF)
        nb = np.interp(w[sel, 2], Zh, NB); nf = np.interp(w[sel, 2], Zh, NF); dep = -w[sel, 1]
        w[sel, 1] = -(nb + (dep - b) * (nf - nb) / np.maximum(f - b, 1e-6))
    done.append("head")

for o, w in P:
    me = o.data; n = len(me.vertices); Mw = np.array(o.matrix_world); Mi = np.linalg.inv(Mw)
    me.vertices.foreach_set("co", (np.c_[w, np.ones(n)] @ Mi.T)[:, :3].astype(np.float32).ravel()); me.update()
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_yup=True)
print("exported", out, "ops:", ",".join(done))
