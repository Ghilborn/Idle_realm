"""Fit steps added in round 12 (owner notes 2026-12-13: gloves short of the fingers or on the wrong hand, sleeves
floating above the arm or past the hands, skirts open at the front, skin through gaps in helms and mail, pouches
sticking out). Called from fit_outfit.py; each returns a small report dict that is printed and kept in _fit.json.

Conventions: character faces -Y, its right hand is -X, Z up; pieces and body have identity transforms."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import cpkit as C
import fit_outfit_lib as F


def smoothstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def joint(rig, name):
    return np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + name].head_local)


def unit(v):
    return v / np.linalg.norm(v)


def rodrigues(v, k, ang):
    """rotate rows of v about unit axis k by ang (array or scalar, radians)"""
    a = np.asarray(ang, float)
    if a.ndim == 1: a = a[:, None]
    return v * np.cos(a) + np.cross(k, v) * np.sin(a) + k[None, :] * (v @ k)[:, None] * (1 - np.cos(a))


def weighted_verts(body, bone_names, thr=0.3):
    gi = {body.vertex_groups[n].index for n in bone_names if n in body.vertex_groups}
    w = np.zeros(len(body.data.vertices))
    for v in body.data.vertices:
        w[v.index] = sum(g.weight for g in v.groups if g.group in gi)
    return np.nonzero(w > thr)[0]


def reverse_faces(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    o.data.update()


def mean_nearest(src_pts, dst_pts):
    kd = KDTree(len(dst_pts))
    for i, p in enumerate(dst_pts): kd.insert(Vector(p), i)
    kd.balance()
    return float(np.mean([kd.find(Vector(p))[2] for p in src_pts]))


# ------------------------------------------------------------------ gloves
def glove_fit(o, name, cfg, rig, body):
    """Gloves: the hand part (past `hand_from` m beyond the wrist joint) turned onto the body's hand axis, centred on
    it, given the right handedness (thumb on the body thumb's side: the version whose surface lies nearer the bare
    hand is kept, else the glove is mirrored front-to-back), and stretched so its tips reach `tip_margin` past the
    fingertips. The cuff (behind the wrist) is left as placed. Pieces with no hand part (bracers, wraps) are turned
    onto the forearm axis and centred on it instead."""
    side = "Left" if name.endswith(".L") else "Right"
    co = F.getco(o).copy(); bco = F.getco(body)
    h = joint(rig, side + "Hand"); fa = joint(rig, side + "ForeArm"); d = unit(h - fa)
    hb = [b.name for b in rig.data.bones if b.name.startswith(C.PREFIX + side + "Hand")]
    bh = bco[weighted_verts(body, hb)]
    bs = (bh - h) @ d; bh = bh[bs > 0.01]
    s = (co - h) @ d
    hf = cfg.get("hand_from", 0.02)
    rep = {}
    if (s > hf).sum() < 0.12 * len(co) or np.percentile(s, 99) < 0.06:
        if not cfg.get("bracer", True):
            return {"skipped": "no hand part"}
        m = co.mean(0); _, _, vt = np.linalg.svd(co - m, full_matrices=False); ax = vt[0] * np.sign(vt[0] @ d)
        k = np.cross(ax, d); sn = np.linalg.norm(k); ang = math.atan2(sn, float(ax @ d))
        if sn > 1e-6 and cfg.get("bracer_turn", True):      # r16: off for bands as wide as long (male gypsy cuffs)
            co = m + rodrigues(co - m, k / sn, ang)
        sm = float((m - h) @ d)
        bs_all = (bco - h) @ d; rad = (bco - h) - np.outer(bs_all, d)
        sel = (np.abs(bs_all - sm) < 0.03) & (np.linalg.norm(rad, axis=1) < 0.07) & (np.sign(bco[:, 0]) == np.sign(h[0]))
        if sel.sum() > 10:
            am = (bco[sel].min(0) + bco[sel].max(0)) / 2; cm = (co.min(0) + co.max(0)) / 2
            off = am - cm; off = off - (off @ d) * d
            co += off * cfg.get("bracer_centre", 1.0)
            rep["centre_shift_cm"] = round(float(np.linalg.norm(off)) * 100, 1)
        rep["bracer_turn_deg"] = round(math.degrees(ang), 1)
        F.setco(o, co); return rep

    def hand_part(c):
        return c[((c - h) @ d) > hf]

    # 0) handedness first (`flip`: a left glove on a right hand): mirrored front-to-back about the vertical plane
    # along the FOREARM through the cuff's middle, so the cuff stays on the forearm; steps 1-2 then lay the hand
    # part onto the hand (mirroring about the hand's own plane swung the cuff off the arm, male plate r12)
    flip = bool(cfg.get("flip", False))
    if flip:
        n = unit(np.cross([0, 0, 1.0], d))
        cuff = co[(s > -0.08) & (s < 0.0)]
        pc = (cuff.min(0) + cuff.max(0)) / 2 if len(cuff) > 20 else h
        co = co - 2 * (((co - pc) @ n)[:, None]) * n[None, :]
        rep["mirrored"] = True

    # 1) axis: PCA of the glove's hand part onto the bare hand's, turned about the wrist, faded in over the cuff
    def pca_axis(P):
        m = P.mean(0); _, _, vt = np.linalg.svd(P - m, full_matrices=False); a = vt[0]; return a * np.sign(a @ d), m
    ag, _ = pca_axis(hand_part(co)); ab, _ = pca_axis(bh)
    k = np.cross(ag, ab); sn = np.linalg.norm(k); ang = math.atan2(sn, float(ag @ ab))
    w = smoothstep((s - 0.0) / max(hf + 0.01, 0.01))
    if sn > 1e-6 and cfg.get("turn", True):
        co = h + rodrigues(co - h, k / sn, w * ang)
    rep["turn_deg"] = round(math.degrees(ang), 1)

    # 2) centre: the hand part's middle onto the bare hand's middle (across the hand axis), faded in the same way
    def centre_off(c):
        P = hand_part(c); off = (bh.min(0) + bh.max(0)) / 2 - (P.min(0) + P.max(0)) / 2
        return off - (off @ ab) * ab
    off = centre_off(co); co = co + np.outer(w, off)
    rep["centre_shift_cm"] = round(float(np.linalg.norm(off)) * 100, 1)

    # 3) handedness: the glove or its front-to-back mirror (about the hand's own middle plane), whichever lies nearer
    e1 = np.cross([0, 0, 1.0], ab); e1 = unit(e1)
    c1 = float((((bh.min(0) + bh.max(0)) / 2) - h) @ e1)
    mir = co - 2 * ((((co - h) @ e1) - c1)[:, None]) * e1[None, :]
    d0 = mean_nearest(bh, hand_part(co)); d1 = mean_nearest(bh, hand_part(mir))
    rep["fit_cm"] = round(d0 * 100, 2); rep["fit_mirrored_cm"] = round(d1 * 100, 2)
    # r12: the nearest-surface test is only reported (it mirrored one glove of a pair); mirroring is step 0, by `flip`

    # 3b) slide: a glove that reaches well past the fingertips sits too far out along the arm (male left gloves, 5-10
    # cm: the arm looked longer, note 28): the whole glove slides back along the forearm, at most `slide_max`
    s = (co - h) @ ab; tip_g = float(np.percentile(s[s > hf], 99.5)); tip_b = float(np.percentile((bh - h) @ ab, 99.5))
    over = tip_g - (tip_b + cfg.get("tip_margin", 0.006))
    if cfg.get("slide", True) and over > 0.005:
        sl = min(over, cfg.get("slide_max", 0.08)); co = co - sl * d; rep["slide_cm"] = round(sl * 100, 1)

    # 4) length: tips `tip_margin` past the fingertips; 5) width: at least the hand's width plus `width_margin`
    s = (co - h) @ ab; tip_g = float(np.percentile(s[s > hf], 99.5)); tip_b = float(np.percentile((bh - h) @ ab, 99.5))
    kl = float(np.clip((tip_b + cfg.get("tip_margin", 0.006) - hf) / max(tip_g - hf, 1e-3), *cfg.get("len_clamp", [0.85, 1.5])))
    if cfg.get("length", True):
        mv = s > hf
        co[mv] = co[mv] + np.outer((s[mv] - hf) * (kl - 1), ab)
    rep["len_k"] = round(kl, 3); rep["tip_before_cm"] = round((tip_g - tip_b) * 100, 1)
    s = (co - h) @ ab; P = co[s > hf]; e2 = np.cross(ab, e1)
    wg = np.ptp((P - h) @ e1); wb = np.ptp((bh - h) @ e1)
    kw = float(np.clip((wb + cfg.get("width_margin", 0.01)) / max(wg, 1e-3), 1.0, cfg.get("width_max", 1.3)))
    # thickness (palm to back of the hand) checked on its own: fingers showed under a flat glove (fancy2)
    tg = np.ptp((P - h) @ e2); tb = np.ptp((bh - h) @ e2)
    kt = float(np.clip((tb + cfg.get("thick_margin", 0.008)) / max(tg, 1e-3), 1.0, cfg.get("thick_max", 1.4)))
    if kw > 1.0 or kt > 1.0:
        mid = (P.min(0) + P.max(0)) / 2; wt = smoothstep((s - hf) / 0.02)
        rel = co - mid; a1 = rel @ e1; a2 = rel @ e2
        co = co + np.outer(a1 * (kw - 1) * wt, e1) + np.outer(a2 * (kt - 1) * wt, e2)
    rep["width_k"] = round(kw, 3); rep["thick_k"] = round(kt, 3)

    # 6) follow the flat hand: the gloves are modelled half closed, the T-pose hand is flat, so the fingers came out
    # under the glove (notes 7, 8, 14, 25). Per 6 mm along the hand the glove's cross-section is moved so its middle
    # (across and up-down) sits on the bare hand's middle there, and opened up-down to the hand's thickness + margin.
    if cfg.get("follow", True):
        s = (co - h) @ ab; sb = (bh - h) @ ab; step = 0.006
        edges = np.arange(hf, float(np.percentile(sb, 99.5)) + step, step)
        offs = []; ks = []
        for z0 in edges:
            gm = (s >= z0) & (s < z0 + step); bm_ = (sb >= z0) & (sb < z0 + step)
            if gm.sum() < 8 or bm_.sum() < 8:
                offs.append(None); ks.append(1.0); continue
            G = co[gm] - h; Bh = bh[bm_] - h
            gc = np.array([(np.max(G @ e1) + np.min(G @ e1)) / 2, (np.max(G @ e2) + np.min(G @ e2)) / 2])
            bc = np.array([(np.max(Bh @ e1) + np.min(Bh @ e1)) / 2, (np.max(Bh @ e2) + np.min(Bh @ e2)) / 2])
            offs.append(bc - gc)
            ks.append(float(np.clip((np.ptp(Bh @ e2) + cfg.get("thick_margin", 0.008)) / max(np.ptp(G @ e2), 1e-3), 1.0, 1.8)))
        good = [i for i, v in enumerate(offs) if v is not None]
        if len(good) >= 3:
            O = np.array([offs[i] for i in good]); K = np.array([ks[i] for i in good]); zc = edges[good] + step / 2
            ker = np.ones(5) / 5
            O = np.stack([np.convolve(np.pad(O[:, j], 2, mode="edge"), ker, "valid") for j in range(2)], 1)
            K = np.convolve(np.pad(K, 2, mode="edge"), ker, "valid")
            wv = smoothstep((s - hf) / 0.02) * (s > hf)
            sc = np.clip(s, zc[0], zc[-1])
            o1 = np.interp(sc, zc, O[:, 0]); o2 = np.interp(sc, zc, O[:, 1]); kk = np.interp(sc, zc, K)
            # middle (up-down) of the glove per position, for the opening
            mid2 = np.interp(sc, zc, np.array([float(np.median(((co[(s >= z) & (s < z + step)] - h) @ e2))) if ((s >= z) & (s < z + step)).sum() else 0.0 for z in edges[good]]))
            a2 = (co - h) @ e2
            co = co + np.outer(wv * o1, e1) + np.outer(wv * (o2 + (a2 - mid2) * (kk - 1)), e2)
            rep["follow_max_cm"] = round(float(np.max(np.linalg.norm(O, axis=1))) * 100, 1); rep["open_max"] = round(float(K.max()), 2)
    # 7) owner r13 (female leather: "2 gloves and no forearm", "very bulky"): `cuff_reach` stretches the cuff (behind
    # the wrist) along the forearm until its far end is that fraction of the forearm's length up from the wrist;
    # `cuff_gap` draws the cuff in to that far off the bare forearm (never pushes it out)
    if cfg.get("cuff_reach") or cfg.get("cuff_gap") is not None:
        fa = joint(rig, side + "ForeArm"); Lf = float(np.linalg.norm(h - fa)); df = (h - fa) / Lf
        sf = (co - h) @ df; cuff = sf < 0
        if cfg.get("cuff_reach") and cuff.sum() > 20:
            far = float(np.percentile(sf[cuff], 0.5)); tgt = -cfg["cuff_reach"] * Lf
            if far > tgt:
                kc = tgt / min(far, -1e-3); co[cuff] += np.outer(sf[cuff] * (kc - 1), df)
                rep["cuff_k"] = round(kc, 2); rep["cuff_before_cm"] = round(-far * 100, 1)
            sf = (co - h) @ df; cuff = sf < 0
        if cfg.get("cuff_gap") is not None and cuff.sum() > 20:
            fb = [b.name for b in rig.data.bones if b.name in (C.PREFIX + side + "ForeArm", C.PREFIX + side + "Hand")]
            bf = bco[weighted_verts(body, fb)]; bsf = (bf - h) @ df
            rb = np.linalg.norm((bf - h) - np.outer(bsf, df), axis=1)
            rc = (co - h) - np.outer(sf, df); rn = np.linalg.norm(rc, axis=1)
            edges = np.arange(float(sf[cuff].min()) - 0.01, 0.01, 0.01); kr = np.ones(len(co)); mx = 0.0
            for z in edges:
                mb = (bsf >= z - 0.008) & (bsf < z + 0.018) & (rb < 0.08); mc = cuff & (sf >= z) & (sf < z + 0.01)
                if mb.sum() < 5 or mc.sum() < 5: continue
                lim = float(np.percentile(rb[mb], 95)) + cfg["cuff_gap"]; now = float(np.percentile(rn[mc], 95))
                if now > lim:
                    kr[mc] = lim / now; mx = max(mx, now - lim)
            fade = smoothstep(-sf / 0.02)
            kr = 1 + (kr - 1) * fade
            co = h + np.outer(sf, df) + rc * kr[:, None]
            rep["cuff_in_cm"] = round(mx * 100, 1)
    F.setco(o, co)
    if flip:
        reverse_faces(o)
    return rep


# ------------------------------------------------------------------ boots
def boot_centre(q, rig, bco, foot_bone, cfg):
    """Shift a boot side to side so its shaft (6-14 cm above the ankle joint) is centred on the leg there."""
    an = joint(rig, foot_bone); sg = np.sign(an[0])
    z0, z1 = an[2] + 0.06, an[2] + 0.14
    leg = bco[(sg * bco[:, 0] > 0.03) & (bco[:, 2] > z0) & (bco[:, 2] < z1)]
    bt = q[(q[:, 2] > z0) & (q[:, 2] < z1)]
    if len(leg) < 10 or len(bt) < 10:
        return q, 0.0
    dx = float((leg[:, 0].min() + leg[:, 0].max()) / 2 - (bt[:, 0].min() + bt[:, 0].max()) / 2)
    q = q.copy(); q[:, 0] += dx * cfg.get("centre_k", 1.0)
    return q, dx


# ------------------------------------------------------------------ sleeves
def sleeve_fit(o, cfg, rig, body):
    """Per arm: (a) `end`: the sleeve's far end put `end` m past the wrist joint (the part beyond `len_from` x arm
    length squeezed or stretched along the arm); (b) `snap`: each 1 cm ring of sleeve moved so its middle is on the
    arm's middle (sleeves riding above the arm), faded in from `from` to `full` x arm length; (c) `girth`: the cloth's
    distance from the arm's middle scaled (puffs and bells drawn in), faded in the same way."""
    co = F.getco(o).copy(); bco = F.getco(body); rep = {}
    for sd, sg in (("Left", 1), ("Right", -1)):
        sh = joint(rig, sd + "Arm"); hd = joint(rig, sd + "Hand")
        L = float(np.linalg.norm(hd - sh)); d = (hd - sh) / L
        s = (co - sh) @ d; r = (co - sh) - np.outer(s, d)
        arm = (sg * co[:, 0] > abs(sh[0]) - 0.02) & (s > 0) & (np.linalg.norm(r, axis=1) < cfg.get("reach", 0.18))
        if arm.sum() < 50: continue
        rr = {}
        if "end" in cfg:
            s0 = cfg.get("len_from", 0.5) * L
            end_now = float(np.percentile(s[arm], 99.5))
            k = float(np.clip((L + cfg["end"] - s0) / max(end_now - s0, 1e-3), *cfg.get("len_clamp", [0.4, 1.4])))
            mv = arm & (s > s0)
            co[mv] += np.outer((s[mv] - s0) * (k - 1), d)
            rr["end_before_cm"] = round((end_now - L) * 100, 1); rr["len_k"] = round(k, 3)
            s = (co - sh) @ d; r = (co - sh) - np.outer(s, d)
        if cfg.get("close_gap"):      # owner r13 (female leather): bare forearm between the sleeve and its bracer
            cg = cfg["close_gap"]; st = 0.005; lo = cg.get("from", 0.3) * L
            sa = s[arm]; ed = np.arange(lo, float(sa.max()), st)
            occ = np.array([((sa >= e) & (sa < e + st)).sum() > 3 for e in ed])
            best = (0, 0); i = 0
            while i < len(occ):
                if not occ[i]:
                    j = i
                    while j < len(occ) and not occ[j]: j += 1
                    if j - i > best[1] - best[0]: best = (i, j)
                    i = j
                else: i += 1
            if best[1] - best[0] >= 2:
                e, b = ed[best[0]], ed[best[1]] if best[1] < len(ed) else ed[-1]
                kk = (b + cg.get("overlap", 0.01) - lo) / max(e - lo, 1e-3)
                mv = arm & (s > lo) & (s <= e)
                co[mv] += np.outer((s[mv] - lo) * (kk - 1), d)
                rr["gap_closed_cm"] = round((b - e) * 100, 1); rr["gap_k"] = round(kk, 2)
                s = (co - sh) @ d; r = (co - sh) - np.outer(s, d)
        bs = (bco - sh) @ d; br = (bco - sh) - np.outer(bs, d)
        barm = (sg * bco[:, 0] > abs(sh[0]) - 0.02) & (np.linalg.norm(br, axis=1) < 0.09) & (bs > 0)
        bins = np.arange(0.0, float(s[arm].max()) + 0.02, 0.01)
        offs = np.full((len(bins), 3), np.nan); amid = np.full((len(bins), 3), np.nan)
        last = None
        for i, b in enumerate(bins):
            mb = barm & (np.abs(bs - min(b, L)) < 0.008)
            if mb.sum() >= 5:
                last = (br[mb].min(0) + br[mb].max(0)) / 2
            if last is None: continue
            amid[i] = last
            mc = arm & (np.abs(s - b) < 0.006)
            if mc.sum() >= 5:
                offs[i] = last - (r[mc].min(0) + r[mc].max(0)) / 2
        ok = np.isfinite(offs[:, 0])
        if ok.sum() < 3: continue
        for j in range(3):            # fill gaps, then smooth along the arm
            offs[:, j] = np.interp(bins, bins[ok], offs[ok, j])
            amid[:, j] = np.interp(bins, bins[np.isfinite(amid[:, j])], amid[np.isfinite(amid[:, j]), j])
        ker = np.ones(cfg.get("smooth_bins", 7)) / cfg.get("smooth_bins", 7)
        offs = np.column_stack([np.convolve(np.pad(offs[:, j], len(ker) // 2, mode="edge"), ker, "valid") for j in range(3)])
        idx = np.clip(np.round(s / 0.01).astype(int), 0, len(bins) - 1)
        wt = smoothstep((s / L - cfg.get("from", 0.12)) / max(cfg.get("full", 0.3) - cfg.get("from", 0.12), 1e-3)) * arm
        snap = cfg.get("snap", 1.0)
        co += offs[idx] * (snap * wt)[:, None]
        rr["snap_max_cm"] = round(float(np.linalg.norm(offs[ok], axis=1).max()) * 100, 1)
        g = cfg.get("girth", 1.0)
        if g != 1.0:
            s = (co - sh) @ d; r = (co - sh) - np.outer(s, d)
            rel = r - amid[idx]
            wg = wt      # r15: `girth_from` / `girth_full` (x arm length) give the girth its own range (gypsy: snap on the
            if "girth_from" in cfg:     # forearm only, puffs drawn in at the shoulder)
                gf, gu = cfg["girth_from"], cfg.get("girth_full", cfg["girth_from"] + 0.15)
                wg = smoothstep((s / L - gf) / max(gu - gf, 1e-3)) * arm
                if cfg.get("girth_to"):      # and fade back out past `girth_to`
                    wg = wg * (1 - smoothstep((s / L - cfg["girth_to"]) / 0.1))
            co -= rel * ((1 - g) * wg)[:, None]
            rr["girth"] = g
        rep[sd] = rr
    F.setco(o, co)
    return rep


# ------------------------------------------------------------------ skirts open at the front
def fill_copy(o, cfg, rig, others=None):
    """A skirt open at the front (owner 2026-12-13: blacksmith, fancy2 "fill in the middle"): the matching strip of
    its own BACK panel (|x| < gap/2 + `overlap`, from `top` m relative to the Hips joint down to the hem) is copied,
    mirrored front-to-back and set just behind the front panels' inner edges (`inset` m), so a real panel of the same
    cloth fills the opening and tucks under both edges."""
    co = F.getco(o); hp = joint(rig, "Hips"); cx = hp[0]
    zt = hp[2] + cfg.get("top", -0.05)
    front = (co[:, 1] < hp[1]) & (co[:, 2] < zt)
    gaps = []
    for z in np.arange(zt, float(co[:, 2].min()), -0.02):
        m = front & (co[:, 2] <= z) & (co[:, 2] > z - 0.02)
        l = co[m & (co[:, 0] > cx + 0.002), 0]; r = co[m & (co[:, 0] < cx - 0.002), 0]
        if len(l) and len(r): gaps.append(float(l.min() - r.max()))
    if not gaps: return {"gap_cm": 0}
    half = float(np.percentile(gaps, 90)) / 2 + cfg.get("overlap", 0.03)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    sel = [f for f in bm.faces if all(v.co.y > hp[1] and abs(v.co.x - cx) < half and v.co.z < zt for v in f.verts)]
    if not sel:
        bm.free(); return {"gap_cm": round(max(gaps) * 100, 1), "copied": 0}
    dup = bmesh.ops.duplicate(bm, geom=sel)
    nv = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMVert)]
    nf = [g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)]
    for v in nv: v.co.y = 2 * hp[1] - v.co.y
    bmesh.ops.reverse_faces(bm, faces=nf)
    # per 2 cm band: the copy's front set `inset` behind the front panels' inner edges there
    edge_y = {}
    for z in np.arange(zt, float(co[:, 2].min()) - 0.02, -0.02):
        m = front & (co[:, 2] <= z) & (co[:, 2] > z - 0.02) & (np.abs(co[:, 0] - cx) < half + 0.03)
        if m.sum() >= 3: edge_y[round(float(z), 3)] = float(np.percentile(co[m, 1], 50))
    zs = np.array(sorted(edge_y)); ey = np.array([edge_y[k] for k in zs])
    cz = np.array([v.co.z for v in nv]); cy_ = np.array([v.co.y for v in nv])
    bands = np.round(np.floor((cz - zt) / 0.02) * 0.02 + zt, 3)
    newy = cy_.copy(); kf = cfg.get("flatten", 1.0)   # depth of the copy kept (a bustle mirrored is a bulge)
    for b in np.unique(bands):
        m = bands == b
        tgt = float(np.interp(b, zs, ey)) + cfg.get("inset", 0.008)
        for oc in (others or []):     # stay in front of the legwear under it (fancy2: the trousers' crotch)
            lm = oc[(oc[:, 2] <= b) & (oc[:, 2] > b - 0.02) & (np.abs(oc[:, 0] - cx) < half)]
            if len(lm): tgt = min(tgt, float(lm[:, 1].min()) - cfg.get("clear", 0.006))
        newy[m] = tgt + (cy_[m] - cy_[m].min()) * kf
    for v, y_ in zip(nv, newy): v.co.y = float(y_)
    bm.to_mesh(o.data); bm.free(); o.data.update()
    return {"gap_cm": round(float(np.percentile(gaps, 90)) * 100, 1), "copied_faces": len(nf), "half_width_cm": round(half * 100, 1)}


def fill_front(o, cfg, rig, others=None):
    if cfg.get("mode") == "copy":
        return fill_copy(o, cfg, rig, [F.getco(p) for p in (others or [])])
    """A skirt or apron whose two front panels leave a gap in the middle: in each 2 cm height band below `top`
    (m relative to the Hips joint) the outer front layer's inner edges are drawn to the middle, the band of cloth
    `band` m wide beside each edge stretched across."""
    co = F.getco(o).copy(); hp = joint(rig, "Hips")
    zt = hp[2] + cfg.get("top", -0.05); band = cfg.get("band", 0.12); cx = hp[0]
    zb = float(co[:, 2].min()); rep = {"gaps_cm": []}
    for z in np.arange(zt, zb - 0.02, -0.02):
        m = (co[:, 2] <= z) & (co[:, 2] > z - 0.02)
        if m.sum() < 10: continue
        y_min = float(co[m, 1].min()); outer = m & (co[:, 1] < y_min + cfg.get("layer", 0.04)) & (co[:, 1] < hp[1])
        wz = float(smoothstep((zt - z) / cfg.get("blend", 0.04)))
        for sg in (1, -1):
            sel = outer & (sg * (co[:, 0] - cx) > 0.002)
            if sel.sum() < 3: continue
            g = float((sg * (co[sel, 0] - cx)).min())
            if g < cfg.get("min_gap", 0.008): continue
            x = sg * (co[:, 0] - cx); mv = sel & (x < g + band)
            nx = (x[mv] - g) * (g + band) / band
            co[mv, 0] = cx + sg * (x[mv] + (nx - x[mv]) * wz)
            if sg == 1: rep["gaps_cm"].append(round(g * 200, 1))
    F.setco(o, co)
    return rep


# ------------------------------------------------------------------ lining under gaps (helm straps, mail holes)
def underlay(o, cfg, rig, body):
    """A thin lining cut from the body's own skin (bones `bones`, within `near` m of the piece, inside the filters),
    lifted `offset` m off the skin, given the piece's material and the texture of the nearest part of the piece, and
    joined into the piece. It shows only where the piece has holes (owner 2026-12-13: skin through a strap helm, the
    chainmail's shoulder blades)."""
    bco = F.getco(body)
    names = [C.PREFIX + b for b in cfg["bones"]]
    names += [n.replace(C.PREFIX, C.PREFIX + "Left") for n in names] + [n.replace(C.PREFIX, C.PREFIX + "Right") for n in names]
    vi = set(weighted_verts(body, names, cfg.get("weight", 0.3)).tolist())
    pco = F.getco(o)
    kd = KDTree(len(pco))
    for i, p in enumerate(pco): kd.insert(Vector(p), i)
    kd.balance()
    hj = joint(rig, cfg.get("ref", "Head"))
    keep = set()
    for i in vi:
        p = bco[i]
        if kd.find(Vector(p))[2] > cfg.get("near", 0.03): continue
        rel = p - hj
        if "z_min" in cfg and rel[2] < cfg["z_min"]: continue
        if "z_max" in cfg and rel[2] > cfg["z_max"]: continue
        if "y_min" in cfg and rel[1] < cfg["y_min"]: continue
        if "face" in cfg:      # keep the face open: no lining in front below the brow
            fy, fz = cfg["face"]
            if rel[1] < fy and rel[2] < fz: continue
        keep.add(i)
    me = body.data
    faces = [f for f in me.polygons if all(v in keep for v in f.vertices)]
    if not faces:
        return {"faces": 0}
    used = sorted({v for f in faces for v in f.vertices}); mp = {v: k for k, v in enumerate(used)}
    nrm = np.array([me.vertices[v].normal[:] for v in used])
    verts = [tuple(bco[v] + nrm[k] * cfg.get("offset", 0.003)) for k, v in enumerate(used)]
    pm = bpy.data.meshes.new(o.name + "_lining")
    pm.from_pydata(verts, [], [[mp[v] for v in f.vertices] for f in faces]); pm.update()
    uvn = o.data.uv_layers.active.name if o.data.uv_layers.active else "UVMap"
    pm.uv_layers.new(name=uvn)
    for mat in o.data.materials: pm.materials.append(mat)
    po = bpy.data.objects.new(o.name + "_lining", pm); bpy.context.scene.collection.objects.link(po)
    # texture and material from the nearest face of the piece
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active; tree = BVHTree.FromBMesh(bm)
    puv = pm.uv_layers[uvn].data
    for poly in pm.polygons:
        c = Vector(np.mean([pm.vertices[v].co[:] for v in poly.vertices], axis=0))
        hit = tree.find_nearest(c)
        if hit[2] is None: continue
        f = bm.faces[hit[2]]; poly.material_index = f.material_index
        for li in poly.loop_indices:
            pv = pm.vertices[pm.loops[li].vertex_index].co
            h2 = tree.find_nearest(pv); ff = bm.faces[h2[2]] if h2[2] is not None else f
            # barycentric-ish: the nearest corner's uv of the nearest face (texture detail is far below a voxel)
            best = min(ff.loops, key=lambda l: (l.vert.co - h2[0]).length)
            puv[li].uv = best[uvl].uv if uvl else (0, 0)
    bm.free()
    n = len(pm.polygons)
    # r13: tagged, so skin_outfit gives it the body's own weights (a lining joined into a robe took the robe's skirt
    # weights and stayed behind when the leg swung forward: "floating boots" in the run)
    po.vertex_groups.new(name="lining").add(list(range(len(pm.vertices))), 1.0, "REPLACE")
    if "lining" not in o.vertex_groups: o.vertex_groups.new(name="lining")
    with bpy.context.temp_override(active_object=o, object=o, selected_objects=[o, po], selected_editable_objects=[o, po]):
        bpy.ops.object.join()
    return {"faces": n}


# ------------------------------------------------------------------ pouches and flaps standing off the body
def tuck_back(o, cfg, rig, body):
    """Cloth behind the back in a band round the waist (`z0`..`z1` m from the Hips joint) that stands out more than
    `gap` m behind the body is drawn in: the part beyond `gap` is kept at `k` (owner r12: male gypsy coat sticking out
    at the back of the waist). Faded over `blend` m at the band's edges."""
    co = F.getco(o).copy(); bco = F.getco(body); hp = joint(rig, "Hips")
    z0, z1, bl = hp[2] + cfg.get("z0", -0.15), hp[2] + cfg.get("z1", 0.12), cfg.get("blend", 0.06)
    w = np.minimum(smoothstep((co[:, 2] - (z0 - bl)) / bl), smoothstep(((z1 + bl) - co[:, 2]) / bl))
    zs = np.arange(z0 - bl, z1 + bl + 0.02, 0.02); back = []
    for z in zs:
        m = (np.abs(bco[:, 2] - z) < 0.01) & (np.abs(bco[:, 0] - hp[0]) < 0.2)
        if cfg.get("side", "back") == "front":     # owner r12: the gypsy corset's front tab stuck out at the stomach
            back.append(-float(bco[m, 1].min()) if m.sum() else -(hp[1] - 0.12))
        else:
            back.append(float(bco[m, 1].max()) if m.sum() else hp[1] + 0.12)
    if cfg.get("side") == "sides":      # owner r13: leather / mage tops flaring out at the sides of the waist
        xl, xr = [], []
        for z in zs:
            m = (np.abs(bco[:, 2] - z) < 0.01) & (np.abs(bco[:, 1] - hp[1]) < 0.2)
            xl.append(float(bco[m, 0].max()) if m.sum() else hp[0] + 0.18)
            xr.append(float(bco[m, 0].min()) if m.sum() else hp[0] - 0.18)
        g = cfg.get("gap", 0.02)
        lim_l = np.interp(co[:, 2], zs, xl) + g; lim_r = np.interp(co[:, 2], zs, xr) - g
        ex = np.where(co[:, 0] > hp[0], co[:, 0] - lim_l, lim_r - co[:, 0]); sel = (ex > 0) & (w > 0)
        sx = np.where(co[:, 0] > hp[0], 1.0, -1.0); k = cfg.get("k", 0.4)
        co[sel, 0] = co[sel, 0] - sx[sel] * ex[sel] * (1 - k) * w[sel]
        F.setco(o, co)
        return {"max_before_cm": round(float(ex[sel].max()) * 100, 1) if sel.any() else 0.0, "verts": int(sel.sum())}
    sg = -1.0 if cfg.get("side", "back") == "front" else 1.0
    yb = np.interp(co[:, 2], zs, back) + cfg.get("gap", 0.02)
    ex = sg * co[:, 1] - yb; sel = (ex > 0) & (w > 0)
    k = cfg.get("k", 0.4)
    co[sel, 1] = co[sel, 1] - sg * ex[sel] * (1 - k) * w[sel]
    F.setco(o, co)
    return {"max_before_cm": round(float(ex[sel].max()) * 100, 1) if sel.any() else 0.0, "verts": int(sel.sum())}


def shoulder_flat(o, cfg, rig, body):
    """Owner r14 (female beggar "triangle" shoulders, fancy "way too puffy"): over each shoulder, from `x0` m inside
    the shoulder joint to `x1` m out along the arm, cloth that stands more than `gap` m above the body's top surface
    there is drawn down: the part above `gap` kept at `k`. Faded out over `blend` m at both ends."""
    co = F.getco(o).copy(); bco = F.getco(body)
    nz = joint(rig, "Neck")[2]; cell = cfg.get("cell", 0.012)
    bb = bco[(bco[:, 2] < nz + cfg.get("top_z", 0.02)) & (bco[:, 2] > nz - cfg.get("depth", 0.22))]   # top_z: include the head (a hood: cloth round the jaw keeps the jaw as its top)     # shoulder zone only (a column behind the back reached the calves)
    key = lambda P: (np.floor(P[:, 0] / cell).astype(int) * 100003 + np.floor(P[:, 1] / cell).astype(int))
    kb = key(bb); order = np.argsort(kb); kb = kb[order]; zb = bb[order, 2]
    uk, st = np.unique(kb, return_index=True); top = np.maximum.reduceat(zb, st)
    rep = {}
    for sd, sg in (("Left", 1), ("Right", -1)):
        sx = abs(joint(rig, sd + "Arm")[0]); x = sg * co[:, 0]
        x0, x1, bl = sx - cfg.get("x0", 0.06), sx + cfg.get("x1", 0.12), cfg.get("blend", 0.03)
        w = np.minimum(smoothstep((x - (x0 - bl)) / bl), smoothstep(((x1 + bl) - x) / bl))
        if cfg.get("z_max") is not None:     # r15: only cloth below this height (m above the Neck joint): a hood's
            w = w * smoothstep(((nz + cfg["z_max"]) - co[:, 2]) / 0.03)     # skirt, never the part round the head
        sel = np.nonzero((w > 0) & (co[:, 2] > nz - 0.15))[0]
        if not len(sel): continue
        kc = key(co[sel]); ix = np.searchsorted(uk, kc); ix = np.clip(ix, 0, len(uk) - 1)
        ok = uk[ix] == kc
        t = np.where(ok, top[ix], -1e9)
        ex = co[sel, 2] - (t + cfg.get("gap", 0.02)); m = ok & (ex > 0)
        fx = np.ones(len(sel))
        if cfg.get("max_ex"):      # r15: only cloth lying a little over the shoulder (desert cape), not panels hanging
            me_ = cfg["max_ex"]    # far below it in front and behind (those columns' top is the chest, far down)
            fx = 1 - smoothstep((ex - 0.6 * me_) / (0.4 * me_))
        co[sel[m], 2] -= ex[m] * (1 - cfg.get("k", 0.3)) * w[sel[m]] * fx[m]
        rep[sd] = {"max_above_cm": round(float(ex[m].max()) * 100, 1) if m.any() else 0.0, "verts": int(m.sum())}
    F.setco(o, co)
    return rep


def pull_parts(o, cfg, body):
    """Loose parts of a piece (pouches, flaps) between `min_size` and `max_size` m across whose inner side stands
    more than `min_off` m off the body: turned to lie flat on the body (their thinnest axis onto the body's outward
    normal there) and moved in to `gap` m off the skin. Each part moves as one block."""
    co = F.getco(o).copy()
    lab = F.loose_labels(len(co), F.edges(o))
    bm = bmesh.new(); bm.from_mesh(body.data); tree = BVHTree.FromBMesh(bm); bm.free()
    # r12: loose parts that touch (bounding boxes within `join` m) form one cluster and move together: a pouch is
    # many loose parts (body, flap, buckle, strap); moving each alone tore the gypsy and mage hips apart
    ul = np.unique(lab); par = {int(l): int(l) for l in ul}
    def root(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    bb = {int(l): (co[lab == l].min(0), co[lab == l].max(0)) for l in ul}
    jn = cfg.get("join", 0.01); keys = list(bb); cap = cfg.get("max_size", 0.25)
    kd = {}
    for l in keys:
        P = co[lab == l]; P = P[:: max(1, len(P) // 400)]
        t = KDTree(len(P))
        for i, p in enumerate(P): t.insert(Vector(p), i)
        t.balance(); kd[l] = (t, P)
    cb = dict(bb)          # cluster bbox by root
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if not (np.all(bb[a][0] - jn <= bb[b][1]) and np.all(bb[b][0] - jn <= bb[a][1])): continue
            ra, rb = root(a), root(b)
            if ra == rb: continue
            lo = np.minimum(cb[ra][0], cb[rb][0]); hi = np.maximum(cb[ra][1], cb[rb][1])
            if np.max(hi - lo) > cap: continue      # never grow a cluster past a pouch's size (the belt stays apart)
            ta, Pa = kd[a]; _, Pb = kd[b]
            if min(ta.find(Vector(p))[2] for p in Pb) > jn: continue
            par[ra] = rb; cb[rb] = (lo, hi)
    clab = np.array([root(int(l)) for l in lab])
    moved = []; listing = []
    for li in np.unique(clab):
        idx = np.nonzero(clab == li)[0]
        P = co[idx]; size = float(np.max(np.ptp(P, axis=0)))
        if cfg.get("list"):
            dd = min(tree.find_nearest(Vector(p))[3] for p in P[:: max(1, len(P) // 100)])
            listing.append([int(li), [round(float(v), 3) for v in P.mean(0)], round(size, 3), round(dd, 3), len(idx)])
        if "only" in cfg and int(li) not in cfg["only"]: continue
        if "at" in cfg and min(np.linalg.norm(P.mean(0) - np.array(q)) for q in cfg["at"]) > cfg.get("at_r", 0.05): continue
        if cfg.get("list") and "only" not in cfg and "at" not in cfg: continue
        if size < cfg.get("min_size", 0.05) or size > cfg.get("max_size", 0.25): continue
        m = P.mean(0)
        if "z_max_rel" in cfg and m[2] > cfg["z_max_rel"]: continue
        hit = tree.find_nearest(Vector(m))
        if hit[0] is None: continue
        loc = np.array(hit[0]); nb = np.array(hit[1]); nb[2] = 0
        if np.linalg.norm(nb) < 1e-3: continue
        nb = unit(nb)
        dist = np.array([tree.find_nearest(Vector(p))[3] for p in P[:: max(1, len(P) // 200)]])
        if float(dist.min()) < cfg.get("min_off", 0.03): continue
        if cfg.get("flatten", True):
            _, _, vt = np.linalg.svd(P - m, full_matrices=False); thin = vt[2] * np.sign(vt[2] @ nb)
            k = np.cross(thin, nb); sn = np.linalg.norm(k)
            if sn > 1e-6:
                ang = math.atan2(sn, float(thin @ nb)) * cfg.get("flatten_k", 1.0)
                P = m + rodrigues(P - m, k / sn, ang)
        dist = np.array([tree.find_nearest(Vector(p))[3] for p in P[:: max(1, len(P) // 200)]])
        mv = float(dist.min()) - cfg.get("gap", 0.008)
        P = P - nb[None, :] * mv
        co[idx] = P; moved.append(round(mv * 100, 1))
    F.setco(o, co)
    if cfg.get("list"):
        listing.sort(key=lambda r: -r[3]); print("PULL-LIST", o.name, listing[:25])
    return {"parts_moved_cm": moved}

def sleeve_cuff(o, cfg, rig, body):
    """r19 (male tailor: cuffs like barrels): past `from` x arm length (ramped over `ramp`) the cloth's distance from the
    sleeve's own middle (per 1 cm ring, as `snap`) is scaled by `k`: a cuff that hugs the arm end."""
    co = F.getco(o).copy(); rep = {}
    for sd, sg in (("Left", 1), ("Right", -1)):
        sh = joint(rig, sd + "Arm"); hd = joint(rig, sd + "Hand")
        L = float(np.linalg.norm(hd - sh)); d = (hd - sh) / L
        rel = co - sh; s_ = rel @ d; perp = rel - s_[:, None] * d; r = np.linalg.norm(perp, axis=1)
        arm = (sg * co[:, 0] > 0.12) & (r < 0.2) & (s_ > 0.55 * L) & (s_ < cfg.get("to", 9.0) * L)
        if not arm.any(): continue
        w = smoothstep((s_ / L - cfg.get("from", 0.7)) / cfg.get("ramp", 0.08)) * arm
        cen = np.zeros_like(perp)       # the bone line itself: one continuous map (per-ring middles tore the cuff at the ring edges)
        if cfg.get("rings"):
            ring = np.floor(s_ / 0.01).astype(int)
            for rg in np.unique(ring[arm]):
                m = arm & (ring == rg); cen[m] = perp[m].mean(0)
        k = 1 - (1 - cfg.get("k", 0.6)) * w
        pn = cen + (perp - cen) * k[:, None]
        if cfg.get("rmax"):        # redo: a hard ceiling on the cuff radius (m, from the bone line), faded in with `w`
            rn = np.linalg.norm(pn - cen, axis=1); cap = np.minimum(1.0, cfg["rmax"] / np.maximum(rn, 1e-6))
            pn = cen + (pn - cen) * (1 - (1 - cap) * w)[:, None]
        co = np.where(arm[:, None], sh + s_[:, None] * d + pn, co)
        rep[sd] = {"verts": int(arm.sum()), "max_r_cm": round(float(r[arm].max()) * 100, 1)}
    F.setco(o, co)
    return rep


def neck_wrap(o, cfg, rig, body):
    """Whimsical wardrobe round 2 (owner 2026-12-15: the necklace lay flat on the chest). A flat loop chain (pendant at its
    lowest point, clasp at its top, laid out in the x-z plane) is bent round the neck: the lowest `flat_u` of its height
    (the pendant) stays flat on the chest, the rest runs from the front round each side of the neck to the clasp at the
    nape, angle phi = pi * u. Chain thickness (the strand's offset from its own centre line) is kept.
    cfg: c [x, y, z] neck ring centre (world, z = ring height at the sides), rx, ry radii (m), drop (m the front hangs
    lower), fwd (m the front lies further forward), flat_u, blend_u, sag (power of the hang), pend_z / pend_y (where the
    pendant's lowest point goes)."""
    co = F.getco(o).copy()
    zmin, zmax = float(co[:, 2].min()), float(co[:, 2].max()); L = zmax - zmin
    u = (co[:, 2] - zmin) / L
    nb = 60
    ib = np.clip((u * nb).astype(int), 0, nb - 1)
    side = np.where(co[:, 0] >= float(np.median(co[:, 0])), 1.0, -1.0)
    xs = np.full((nb, 2), np.nan)
    for b in range(nb):
        for k, sd in enumerate((1.0, -1.0)):
            m = (ib == b) & (side == sd)
            if m.sum() >= 3: xs[b, k] = float(np.mean(co[m, 0]))
    for k in range(2):
        v = xs[:, k]; ok = ~np.isnan(v)
        xs[:, k] = np.interp(np.arange(nb), np.where(ok)[0], v[ok]) if ok.any() else 0.0
    xc = np.where(side > 0, xs[ib, 0], xs[ib, 1])
    dx = co[:, 0] - xc
    cx, cy, cz = cfg["c"]; rx, ry = cfg["rx"], cfg["ry"]
    drop, fwd = cfg.get("drop", 0.2), cfg.get("fwd", 0.09)
    fu, bu = cfg.get("flat_u", 0.2), cfg.get("blend_u", 0.32)
    sag = cfg.get("sag", 3.0)
    ycen = float(np.median(co[:, 1]))
    phi = np.pi * np.clip((u - fu) / (1 - fu), 0, 1)
    g = ((1 + np.cos(phi)) / 2) ** sag
    px = cx + side * rx * np.sin(phi)
    py = cy - ry * np.cos(phi) - fwd * (1 + np.cos(phi)) / 2
    pz = cz - drop * g
    nrm = np.stack([side * np.sin(phi) / rx, -np.cos(phi) / ry, np.zeros_like(phi)], 1)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    # round 3 (owner: the chain's back was a jagged zigzag): the clasp ornament at the top is flattened to a plain chain
    # strand (strand offsets scaled by `clasp_k` over the top `clasp_u` of the height)
    ck = cfg.get("clasp_k", 1.0)
    if ck < 1.0:
        cw = smoothstep((u - (1 - cfg.get("clasp_u", 0.25))) / 0.1)
        kk = 1 - (1 - ck) * cw
        dx = dx * kk
        co[:, 1] = ycen + (co[:, 1] - ycen) * kk
    ring = np.stack([px, py, pz], 1) + nrm * (co[:, 1] - ycen)[:, None] + np.array([0, 0, 1.0])[None, :] * dx[:, None]
    flat = co.copy()
    xmid = float((co[:, 0].min() + co[:, 0].max()) / 2)
    flat[:, 0] = co[:, 0] - xmid + cx
    flat[:, 1] = co[:, 1] - ycen + cfg.get("pend_y", cy - ry - fwd)
    flat[:, 2] = co[:, 2] - zmin + cfg.get("pend_z", cz - drop)
    w = smoothstep((u - fu) / max(bu - fu, 1e-3))[:, None]
    new = flat * (1 - w) + ring * w
    F.setco(o, new)
    return {"u_flat": fu, "x_range": [round(float(new[:, 0].min()), 3), round(float(new[:, 0].max()), 3)],
            "y_range": [round(float(new[:, 1].min()), 3), round(float(new[:, 1].max()), 3)],
            "z_range": [round(float(new[:, 2].min()), 3), round(float(new[:, 2].max()), 3)]}


def flat_heel(o, cfg, rig, body):
    """A high-heeled sandal onto the flat body foot: the heel block is brought down so the sole is level (the foot sits
    in it instead of through it). Cloth at y (front -Y) behind `y0` is lowered by up to `lift` m over `ramp`, never below
    the floor level `floor`; the heel block collapses flat."""
    co = F.getco(o).copy()
    side = cfg.get("side", 1)   # heel is toward +Y (the character faces -Y)
    t = smoothstep((co[:, 1] - cfg["y0"]) / cfg.get("ramp", 0.04))
    low = np.minimum(co[:, 2] - cfg.get("floor", 0.0), cfg["lift"])
    new = co.copy(); new[:, 2] = co[:, 2] - t * np.maximum(low, 0.0) * cfg.get("k", 1.0)
    F.setco(o, new)
    return {"lowered_max": round(float((co[:, 2] - new[:, 2]).max()), 3)}


def ring_trim(o, cfg, rig, body):
    """Round 3 (owner: rings too chunky): the stone and shank beyond radius `r0` (m) from the finger axis (point `c`,
    direction `d`, world) are pulled in by factor `k`, so the band keeps its hole but the ring is slimmer."""
    co = F.getco(o).copy()
    c = np.array(cfg["c"], float); d = unit(np.array(cfg["d"], float))
    v = co - c; al = v @ d; rad = v - np.outer(al, d); r = np.linalg.norm(rad, axis=1)
    r0, k = cfg["r0"], cfg.get("k", 0.5)
    rn = np.where(r > r0, r0 + (r - r0) * k, r)
    f = np.where(r > 1e-9, rn / np.maximum(r, 1e-9), 1.0)
    new = c + np.outer(al, d) + rad * f[:, None]
    F.setco(o, new)
    return {"max_r_before_mm": round(float(r.max()) * 1000, 1), "after_mm": round(float(rn.max()) * 1000, 1)}


def bib_squash(o, cfg, rig, body):
    """Round 4 (owner: the farmer apron must be a WAIST apron at hip level, tools visible at the hips): everything of the
    piece above `cut` m is deleted (shoulder straps and the top of the bib) and the bib between `z0` and `cut` is
    squashed to `k` of its height, so the apron top and its tool pocket sit at the hips. Faces with a vertex above `cut`
    go (a clean edge: the cut is made on whole faces)."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [v for v in bm.verts if v.co.z > cfg["cut"]]
    n0 = len(bm.verts)
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    # whole islands left small and floating are dropped too
    bm.verts.ensure_lookup_table(); bm.verts.index_update()
    # tool handles (small islands standing out at the front of the pocket row) keep their height, raised: the hammer and
    # tongs stay clearly visible (`tool_k` times their squashed height, standing `tool_out` m further out)
    tools = set(); DBG = []
    if cfg.get("tool_k"):
        # tool handles stand out in front of the bib's pocket row: tagged by place (y in front of `tool_y`, z band)
        for v in bm.verts:
            if v.co.y < cfg.get("tool_y", -0.062) and cfg["tool_z"][0] < v.co.z < cfg["tool_z"][1] and abs(v.co.x) < cfg.get("tool_x", 0.14):
                v.tag = True; tools.add(v.index)
    if cfg.get("tool_k"):
        ysb = sorted(v.co.y for v in bm.verts if cfg['tool_z'][0] < v.co.z < cfg['tool_z'][1] and abs(v.co.x) < 0.14)
        print('BANDY', len(ysb), [round(ysb[int(q*(len(ysb)-1))],3) for q in (0,0.01,0.05,0.5)])
    for v in bm.verts:
        z = v.co.z
        if z > cfg["z0"]:
            v.co.z = cfg["z0"] + (z - cfg["z0"]) * cfg["k"]
    if tools:
        for v in bm.verts:
            if v.tag:
                v.co.z = cfg.get("tool_base", 1.16) + (v.co.z - cfg.get("tool_base", 1.16)) * cfg["tool_k"]
                v.co.y -= cfg.get("tool_out", 0.0)
    bm.to_mesh(me); bm.free(); me.update()
    return {"deleted_verts": n0 - len(me.vertices), "left": len(me.vertices), "tool_islands": len(tools)}


def add_tools(o, cfg, rig, body):
    """Round 4: a hammer and a pair of tongs hang from the apron's belt at the hip (the source only shows handle tips in the
    bib pocket; owner decision: keep them and show them clearly). Plain bmesh shapes joined into the apron mesh, UVs taken
    from the belt buckle (grey metal) so the texture gives them a metal look; handles use `handle_uv` (leather)."""
    from mathutils import Matrix
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    xc, zb = cfg["x"], cfg["z_top"]
    # surface at the hip: the most forward vertex of the apron around the hang point
    near = [v for v in bm.verts if abs(v.co.x - xc) < 0.035 and zb - 0.1 < v.co.z < zb + 0.02]
    ys = min(v.co.y for v in near)
    def uv_at(pt):
        best = None
        for f in bm.faces:
            for l in f.loops:
                d = (l.vert.co - Vector(pt)).length
                if best is None or d < best[0]: best = (d, l[uvl].uv.copy())
        return best[1]
    uv_leather = uv_at(cfg["leather_at"])
    uv_metal = uv_at(cfg["metal_at"])
    for m_ in me.materials:       # iron look: the greyest, evenly grey patch of the apron's own texture
        im = next((n.image for n in m_.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.size[0] >= 1024), None) if m_ else None
        if im is None: continue
        w_, h_ = im.size
        a = np.array(im.pixels[:]).reshape(h_, w_, -1)[::8, ::8, :3]
        mx, mn = a.max(2), a.min(2); sat = (mx - mn) / (mx + 1e-6)
        g = ((mx > 0.18) & (mx < 0.6) & (sat < 0.12)).astype(float)
        k = 3
        acc = sum(np.roll(np.roll(g, i, 0), j, 1) for i in range(-k, k + 1) for j in range(-k, k + 1)) / (2 * k + 1) ** 2
        iy, ix = np.unravel_index(np.argmax(acc), acc.shape)
        if acc[iy, ix] > 0.6:
            uv_metal = Vector(((ix * 8 + 4) / w_, (iy * 8 + 4) / h_))
        break
    def part(kind, size, centre, tilt_deg, uv):
        geom = bmesh.ops.create_cube(bm, size=1.0)["verts"]
        S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        R = Matrix.Rotation(math.radians(tilt_deg), 4, "Y")
        T = Matrix.Translation(centre)
        bmesh.ops.transform(bm, matrix=T @ R @ S, verts=geom)
        fs = {f for v in geom for f in v.link_faces}
        for f in fs:
            for l in f.loops: l[uvl].uv = uv
    y0 = ys - cfg.get("out", 0.018)
    # hammer: leather-wrapped handle, iron head
    hx = xc; tilt = cfg.get("tilt", 6.0)
    L = cfg.get("hammer_len", 0.25)
    part("h", (0.022, 0.022, L), (hx, y0, zb - L / 2), tilt, uv_leather)
    part("hh", (0.11, 0.04, 0.045), (hx + 0.0, y0, zb - L - 0.005), tilt, uv_metal)
    # tongs: two long arms, a rivet block and wider jaws
    tx = xc + cfg.get("tongs_dx", 0.06); T_ = cfg.get("tongs_len", 0.30)
    part("t1", (0.016, 0.012, T_), (tx - 0.008, y0, zb - T_ / 2), tilt - 4, uv_metal)
    part("t2", (0.016, 0.012, T_), (tx + 0.008, y0, zb - T_ / 2), tilt + 4, uv_metal)
    part("tj", (0.05, 0.018, 0.05), (tx, y0, zb - T_ + 0.01), tilt, uv_metal)
    part("tr", (0.03, 0.02, 0.02), (tx, y0, zb - 0.06), tilt, uv_metal)
    part("loop", (0.05, 0.026, 0.02), (xc + 0.03, y0, zb + 0.004), 0, uv_leather)
    bm.to_mesh(me); bm.free(); me.update()
    return {"y": round(y0, 3), "x": xc, "z_top": zb}


def ring_band(o, cfg, rig, body):
    """Round 4 (owner: the ring must sit ON the finger, band round it): the sheet's ring is a gem / crescent, not a closed
    band, so a thin metal band (torus) is added round the finger (centre `c`, axis `d`, inner radius `r`, tube radius
    `tube`) and the gem stays fixed on top of it. UVs of the new band come from the gem's own material patch."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    uv0 = None
    for f in bm.faces:
        uv0 = f.loops[0][uvl].uv.copy(); break
    c = np.array(cfg["c"], float); d = unit(np.array(cfg["d"], float))
    up = np.array([0, 0, 1.0]) - d * d[2]; up = unit(up); ex = np.cross(up, d)
    r, tube = cfg["r"] + cfg.get("tube", 0.0017), cfg.get("tube", 0.0017)
    nr, nt = 40, 12
    verts = []
    for i in range(nr):
        a = 2 * math.pi * i / nr
        centre = c + r * (math.cos(a) * ex + math.sin(a) * up)
        radial = math.cos(a) * ex + math.sin(a) * up
        row = []
        for j in range(nt):
            b = 2 * math.pi * j / nt
            p = centre + tube * math.cos(b) * radial + cfg.get("wd", tube) * math.sin(b) * d
            row.append(bm.verts.new(Vector(p.tolist())))
        verts.append(row)
    for i in range(nr):
        for j in range(nt):
            f = bm.faces.new((verts[i][j], verts[(i + 1) % nr][j], verts[(i + 1) % nr][(j + 1) % nt], verts[i][(j + 1) % nt]))
            for l in f.loops: l[uvl].uv = uv0
            f.smooth = True
    # conform: any band vertex inside the finger skin is carried out to just above it (band never sinks into the finger)
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [tuple(q.vertices) for q in body.data.polygons])
    nfix = 0
    for row in verts:
        for v in row:
            loc, nrm, _i, _d = bvh.find_nearest(v.co)
            if loc is None: continue
            sd = (v.co - loc).dot(nrm)
            want = cfg.get("clear", 0.0006) + cfg.get("tube_min", 0.0)
            if sd < want:
                v.co = loc + nrm * want; nfix += 1
    bm.normal_update()
    bm.to_mesh(me); bm.free(); me.update()
    return {"conformed": nfix, "band_r_mm": round(r * 1000, 1), "tube_mm": round(tube * 1000, 1)}


def add_lining(o, cfg, rig, body):
    """Round 5 (owner: front / side wrap openings must stay closed in stride, no bare thigh): a smooth, closed under-skirt
    cone (the lining) is joined into the skirt mesh. It runs from the body's own outline at the top of the skirt to the hem
    (`hem` fraction of the skirt's half widths, inside the outer layers), with clean regular topology, so the collision
    push-out and the blur bend it smoothly over a lifted thigh; the outer layers can open but only the lining shows
    through. UVs: all from one lining patch of the skirt's texture (`uv_at`, a world point on the inner side at the hem)."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.active
    co = np.array([v.co[:] for v in bm.verts])
    zt, zh = float(co[:, 2].max()) - cfg.get("top_in", 0.045), float(co[:, 2].min()) + cfg.get("hem_up", 0.05)
    bco = F.getco(body)
    m = np.abs(bco[:, 2] - zt) < 0.012
    sel = bco[m & (np.abs(bco[:, 0]) < 0.4)]
    cx = float((sel[:, 0].max() + sel[:, 0].min()) / 2); cy = float((sel[:, 1].max() + sel[:, 1].min()) / 2)
    rx0 = float((sel[:, 0].max() - sel[:, 0].min()) / 2) + cfg.get("clear", 0.014)
    ry0 = float((sel[:, 1].max() - sel[:, 1].min()) / 2) + cfg.get("clear", 0.014)
    low = co[co[:, 2] < zh + 0.15]
    rx1 = max(rx0 + 0.02, float(np.abs(low[:, 0]).max()) * cfg.get("hem", 0.8))
    ry1 = max(ry0 + 0.02, float((low[:, 1].max() - low[:, 1].min()) / 2) * cfg.get("hem", 0.8))
    cy1 = float((low[:, 1].max() + low[:, 1].min()) / 2)
    # lining patch of the texture: the UV of the lowest vertex whose normal points into the skirt
    best = None
    for v in bm.verts:
        r = np.array([v.co.x - cx, v.co.y - cy])
        if (v.normal.x * r[0] + v.normal.y * r[1]) > 0.6 * max(np.hypot(*r), 1e-6) and abs(v.co.z - (zt - cfg.get('uv_drop', 0.3))) < 0.02 and best is None:
            best = (v.co.z, v)
    uv0 = None
    if best is not None:
        for l in best[1].link_loops: uv0 = l[uvl].uv.copy(); break
    if uv0 is None:
        uv0 = Vector((0.5, 0.5))
    if cfg.get("uv_at"):
        pt = Vector(cfg["uv_at"]); bd = None
        for f in bm.faces:
            for l in f.loops:
                d = (l.vert.co - pt).length
                if bd is None or d < bd[0]: bd = (d, l[uvl].uv.copy())
        uv0 = bd[1]
    nseg, nz = cfg.get("seg", 40), cfg.get("rows", 24)
    # radius at each (row, angle): inside the OUTER shell at rest (a fraction `shell` of the smallest outer radius near that
    # direction and height), never inside the body outline, never wider than the flare cone
    ang_o = np.arctan2(co[:, 1] - cy, co[:, 0] - cx); rad_o = np.hypot(co[:, 0] - cx, co[:, 1] - cy)
    n_pre = len(co)
    rows = []
    prev = None
    for j in range(nz + 1):
        t = j / nz; z = zt + (zh - zt) * t
        sel = np.abs(co[:, 2] - z) < 0.04
        row = []; rr = []
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            body_r = 1.0 / math.sqrt((math.cos(a) / rx0) ** 2 + (math.sin(a) / ry0) ** 2)
            d_ang = np.abs((ang_o[sel] - (a if a <= math.pi else a - 2 * math.pi) + math.pi) % (2 * math.pi) - math.pi)
            m_ = d_ang < math.radians(14)
            r_out = float(np.percentile(rad_o[sel][m_], 5)) if m_.sum() >= 3 else body_r * 3
            r = max(body_r, min(cfg.get("shell", 0.88) * r_out, body_r + (rx1 - rx0 + 0.1) * (t ** cfg.get("flare", 1.4)) + 0.02)) if t > 0 else body_r
            rr.append(r)
        rr = np.array(rr)
        for _ in range(3): rr = (np.roll(rr, 1) + 2 * rr + np.roll(rr, -1)) / 4        # smooth round the skirt
        if prev is not None: rr = 0.5 * rr + 0.5 * prev
        prev = rr
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            row.append(bm.verts.new(Vector((cx + rr[i] * math.cos(a), cy + rr[i] * math.sin(a), z))))
        rows.append(row)
    for j in range(nz):
        for i in range(nseg):
            f = bm.faces.new((rows[j][i], rows[j][(i + 1) % nseg], rows[j + 1][(i + 1) % nseg], rows[j + 1][i]))
            for l in f.loops: l[uvl].uv = uv0
            f.smooth = True
    bm.normal_update()
    bm.to_mesh(me); bm.free(); me.update()
    return {"z_top": round(zt, 3), "z_hem": round(zh, 3), "rx": [round(rx0, 3), round(rx1, 3)], "ry": [round(ry0, 3), round(ry1, 3)]}


def chest_out(o, cfg, rig, body):
    """Round 7 (owner: the farmer's blacksmith apron must cover the breasts, the white bra must not show): the apron's chest
    zone (front, z between `z0` and `z1`, |x| under `x_max`) is carried forward along y to `out` m in front of the skin at the
    same (x, z) (a ray from the front onto the body), faded in/out over `blend`. A column projection, so neighbouring
    vertices move together (a nearest-point push jumped between breast, arm and back and shattered the bib)."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [tuple(q.vertices) for q in body.data.polygons])
    me = o.data; Mw = o.matrix_world; Mi = Mw.inverted(); n = 0
    bl = cfg.get("blend", 0.04); xm = cfg.get("x_max", 0.2)
    new = {}
    for v in me.vertices:
        w = Mw @ v.co
        t = min(max((w.z - cfg["z0"]) / bl, 0.0), 1.0) * min(max((cfg.get("z1", 9.0) - w.z) / bl, 0.0), 1.0)
        t *= min(max((xm - abs(w.x)) / 0.03, 0.0), 1.0) * min(max((w.y - cfg.get("y0", -0.02)) / 0.04, 0.0), 1.0)
        if t <= 0: continue
        hit = bvh.ray_cast(Vector((w.x, 1.0, w.z)), Vector((0, -1, 0)))
        if hit[0] is None: continue
        tgt = hit[0].y + cfg.get("out", 0.012)
        if w.y < tgt:
            t = t * t * (3 - 2 * t)
            new[v.index] = (w.x, w.y + (tgt - w.y) * t, w.z); n += 1
    for i, c in new.items():
        me.vertices[i].co = Mi @ Vector(c)
    me.update()
    return {"moved": n}


def back_snug(o, cfg, rig, body):
    """Round 7 (owner: the magic skirt sticks out far too much at the back, a bustle): per (x, z) cell the cloth layer nearest
    the body at the BACK (-y) is measured against the skin behind it; every layer of that column moves toward the skin by the
    excess over `clearance`, smoothed over the cells and faded between z_lo and z_lo + blend, so layers keep their
    separation and the hem below z_lo is left to flare."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([body.matrix_world @ v.co for v in body.data.vertices], [tuple(q.vertices) for q in body.data.polygons])
    me = o.data; Mw = o.matrix_world; Mi = Mw.inverted()
    co = np.array([(Mw @ v.co)[:] for v in me.vertices])
    cell = cfg.get("cell", 0.03); clr = cfg.get("clearance", 0.02); ycut = cfg.get("y_max", 0.03)
    zlo, zhi, bl = cfg["z_lo"], cfg["z_hi"], cfg.get("blend", 0.12)
    xm = cfg.get("x_max", 0.3)
    back = (co[:, 1] < ycut) & (co[:, 2] < zhi) & (co[:, 2] > zlo - bl) & (np.abs(co[:, 0]) < xm + 0.05)
    nx = int(2 * (xm + 0.05) / cell) + 2; nz = int((zhi - zlo + bl) / cell) + 2
    x0 = -xm - 0.05; z0 = zlo - bl
    inner = np.full((nx, nz), -9.0)
    idx = np.nonzero(back)[0]
    cx = np.clip(((co[idx, 0] - x0) / cell).astype(int), 0, nx - 1); cz = np.clip(((co[idx, 2] - z0) / cell).astype(int), 0, nz - 1)
    for k, i in enumerate(idx):
        inner[cx[k], cz[k]] = max(inner[cx[k], cz[k]], co[i, 1])
    from mathutils import Vector
    shift = np.zeros((nx, nz)); have = np.zeros((nx, nz))
    for ix in range(nx):
        for iz in range(nz):
            if inner[ix, iz] < -8: continue
            px = x0 + (ix + 0.5) * cell; pz = z0 + (iz + 0.5) * cell
            hit = bvh.ray_cast(Vector((px, -1.0, pz)), Vector((0, 1, 0)))
            if hit[0] is None: continue
            shift[ix, iz] = max(0.0, hit[0].y - inner[ix, iz] - clr); have[ix, iz] = 1
    for _ in range(cfg.get("smooth", 4)):
        s2 = shift * have; c2 = have.copy()
        acc = np.zeros_like(shift); cnt = np.zeros_like(shift)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                acc += np.roll(np.roll(s2, dx, 0), dz, 1); cnt += np.roll(np.roll(c2, dx, 0), dz, 1)
        sm = acc / np.maximum(cnt, 1e-9); have = np.maximum(have, (cnt > 0).astype(float))
        shift = np.where(cnt > 0, 0.5 * shift * (have > 0) + 0.5 * sm, shift)
    mx = 0.0; n = 0
    for i in idx:
        fx = (co[i, 0] - x0) / cell - 0.5; fz = (co[i, 2] - z0) / cell - 0.5
        ix = int(np.clip(np.floor(fx), 0, nx - 2)); iz = int(np.clip(np.floor(fz), 0, nz - 2))
        tx = min(max(fx - ix, 0), 1); tz = min(max(fz - iz, 0), 1)
        s = (shift[ix, iz] * (1 - tx) * (1 - tz) + shift[ix + 1, iz] * tx * (1 - tz) + shift[ix, iz + 1] * (1 - tx) * tz + shift[ix + 1, iz + 1] * tx * tz)
        t = min(max((co[i, 2] - (zlo - bl)) / bl, 0.0), 1.0); t = t * t * (3 - 2 * t)
        d = min(s * t * cfg.get("k", 1.0), cfg.get("max_shift", 0.12))
        co[i, 1] += d; mx = max(mx, d); n += 1 if d > 1e-4 else 0
    for v, c in zip(me.vertices, co):
        v.co = Mi @ Vector(c.tolist())
    me.update()
    return {"moved": n, "max_shift_cm": round(mx * 100, 1)}


def stretch_z(o, cfg, rig, body):
    """Round 7 (owner: the blacksmith apron's bib must reach the collarbone, covering the breasts): the front part of the bib
    (y above `y0`) is stretched in z: [z0, z1] -> [z0, to], and the strap zone above z1 up to `zt` is compressed into
    [to, top_to], so the bib top moves up while the straps stay over the shoulder. Back (y < y0) is left alone."""
    me = o.data; Mw = o.matrix_world; Mi = Mw.inverted(); n = 0
    z0, z1, to, zt, top_to = cfg["z0"], cfg["z1"], cfg["to"], cfg["zt"], cfg["top_to"]
    for v in me.vertices:
        w = Mw @ v.co
        if w.z <= z0: continue
        if w.z <= z1: nz = z0 + (w.z - z0) * (to - z0) / (z1 - z0)
        else: nz = to + (min(w.z, zt) - z1) * (top_to - to) / (zt - z1)
        t = min(max((w.y - cfg.get("y0", 0.0)) / cfg.get("y_blend", 0.05) + 0.5, 0.0), 1.0); t = t * t * (3 - 2 * t)
        w.z = w.z + (nz - w.z) * t
        v.co = Mi @ w; n += 1
    me.update()
    return {"moved": n}


def add_bib(o, cfg, rig, body):
    """Round 7 (owner: the blacksmith apron must cover the breasts up to the collarbone): a leather bib shell is built from the
    body's own front surface (polygons with z in [z0, z1], |x| under x_max, facing front), offset `out` m along the skin
    normal, and joined into the apron mesh (UV = one leather patch of the apron). Clean topology, follows bust and ribs exactly."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
    bmw = body.matrix_world; bme = body.data
    nrm = [bmw.to_3x3() @ v.normal for v in bme.vertices]
    pos = [bmw @ v.co for v in bme.vertices]
    # leather patch UV: the apron's vertex nearest the sample point
    pt = Vector(cfg.get("uv_at", [0.0, 0.1, 1.2])); best = None
    img = None
    for m_ in me.materials:
        for nd in (m_.node_tree.nodes if m_ and m_.node_tree else []):
            if nd.type == "TEX_IMAGE" and nd.image: img = nd.image; break
        if img: break
    if img is not None:
        iw, ih = img.size; px = np.array(img.pixels[:]).reshape(ih, iw, 4)
    def ok_uv(u):
        if img is None: return True
        c = px[int(min(max(u[1] % 1.0, 0), 0.9999) * ih), int(min(max(u[0] % 1.0, 0), 0.9999) * iw)]
        return c[3] > 0.99 and 0.08 < c[:3].mean() < 0.45 and c[0] > c[2]       # opaque, mid-dark, warm: leather
    for f in bm.faces:
        u = f.loops[0][uvl].uv
        if not ok_uv(u): continue
        d = (f.calc_center_median() - pt).length
        if best is None or d < best[0]: best = (d, u.copy())
    uv0 = best[1]
    sel = []
    z0, z1, xm = cfg["z0"], cfg["z1"], cfg.get("x_max", 0.17)
    for p in bme.polygons:
        vs = p.vertices
        ny = (bmw.to_3x3() @ p.normal).y
        if cfg.get("any"):      # round 10: straps and bands that wrap round (any facing), optionally |x| >= x_min
            ok = all(z0 <= pos[i].z <= z1 and cfg.get("x_min", 0.0) <= abs(pos[i].x) <= xm for i in vs)
        elif cfg.get("rear"):     # round 9: a skirt-like leather panel over the back of the hips and thighs
            ok = all(z0 <= pos[i].z <= z1 and abs(pos[i].x) <= xm for i in vs) and ny > cfg.get("front", 0.1)
        else:
            ok = all(z0 <= pos[i].z <= z1 and abs(pos[i].x) <= xm and cfg.get("x_lo", -9) <= pos[i].x <= cfg.get("x_hi", 9) for i in vs) and ny < -cfg.get("front", 0.1)
        if ok: sel.append(p)
    # neckline: the top edge dips toward the centre by `dip` m (a straight cut across the bust reads as a box)
    mp = {}; n0 = len(me.vertices)
    Mi = o.matrix_world.inverted(); out = cfg.get("out", 0.01)
    for p in sel:
        vs = []
        for i in p.vertices:
            if i not in mp:
                w = pos[i] + nrm[i] * out
                mp[i] = bm.verts.new(Mi @ w)
            vs.append(mp[i])
        try:
            f = bm.faces.new(vs[::-1] if cfg.get('flip', False) else vs)
            for l in f.loops: l[uvl].uv = uv0
            f.smooth = True
        except ValueError:
            pass
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
    if cfg.get("group"):    # round 14: e.g. "lining" = skinned with the body's own weights (shorts under the apron)
        g = o.vertex_groups.get(cfg["group"]) or o.vertex_groups.new(name=cfg["group"])
        g.add(list(range(n0, n0 + len(mp))), 1.0, "REPLACE")
    return {"polys": len(sel), "verts": len(mp)}


def brim_cut(o, cfg):
    """Round 11 (owner: remove the hanging ribbon from the witch hat): a plane is fitted to the brim (the hat's widest
    ring of vertices) and every vertex more than `margin` m below it is deleted with its faces."""
    Mw = np.array(o.matrix_world); me = o.data
    co = np.array([v.co[:] for v in me.vertices]) @ Mw[:3, :3].T + Mw[:3, 3]
    c = co.mean(0); r = np.linalg.norm((co - c)[:, :2], axis=1)
    ring = co[r > np.percentile(r, cfg.get("ring_pct", 92))]
    rc = ring.mean(0); _, _, vt = np.linalg.svd(ring - rc); nrm = vt[2]
    if nrm[2] < 0: nrm = -nrm
    d = (co - rc) @ nrm
    # a hanging tail is a run of vertices below the brim; the brim's own underside is within `margin`
    kill = d < -cfg.get("margin", 0.008)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(kill)[0]], context="VERTS")
    bm.to_mesh(me); bm.free(); me.update()
    return {"deleted": int(kill.sum()), "plane_normal": [round(float(x), 3) for x in nrm]}



def _uv_from_neighbours(bm, new_faces):
    """new faces (hole fills) take their UVs from the old faces round them, so they show the piece's own texture"""
    uvl = bm.loops.layers.uv.active
    for f in new_faces:                      # winding like the old faces they join
        if not f.is_valid: continue
        for e in f.edges:
            nb = [g for g in e.link_faces if g not in new_faces]
            if nb:
                if nb[0].normal.dot(f.normal) < 0: f.normal_flip()
                break
    if uvl is None: return
    for f in new_faces:
        if not f.is_valid: continue
        for l in f.loops:
            for ol in l.vert.link_loops:
                if ol.face not in new_faces and ol.face.is_valid:
                    l[uvl].uv = ol[uvl].uv.copy(); break


def _uv_from_nearest(bm, new_verts):
    from mathutils.kdtree import KDTree
    uvl = bm.loops.layers.uv.active
    if uvl is None: return
    nv = set(new_verts); old = [v for v in bm.verts if v not in nv and v.is_valid and v.link_loops]
    kd = KDTree(len(old))
    for i, v in enumerate(old): kd.insert(v.co, i)
    kd.balance()
    for v in new_verts:
        _, i, _ = kd.find(v.co); uv = old[i].link_loops[0][uvl].uv.copy()
        for l in v.link_loops: l[uvl].uv = uv


def drop_parts(o, cfg):
    """Male whimsical phase 2 (owner: no ribbon or strap on the witch hat): delete whole loose parts (connected pieces) of the
    mesh with at most `max_verts` vertices whose centroid (world) lies inside any of the boxes [x0, x1, y0, y1, z0, z1]."""
    Mw = np.array(o.matrix_world); me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    co = np.array([v.co[:] for v in bm.verts]) @ Mw[:3, :3].T + Mw[:3, 3]
    lab = [-1] * len(bm.verts); parts = []
    for v in bm.verts:
        if lab[v.index] >= 0: continue
        st = [v]; lab[v.index] = len(parts); idx = []
        while st:
            x = st.pop(); idx.append(x.index)
            for e in x.link_edges:
                w = e.other_vert(x)
                if lab[w.index] < 0: lab[w.index] = len(parts); st.append(w)
        parts.append(idx)
    kill = []; n = 0
    for p in parts:
        if len(p) > cfg.get("max_verts", 1000): continue
        c = co[p].mean(0)
        for b in cfg["boxes"]:
            if b[0] <= c[0] <= b[1] and b[2] <= c[1] <= b[3] and b[4] <= c[2] <= b[5]:
                kill += p; n += 1; break
    kill = set(kill)
    for b in cfg.get("vert_boxes", []):   # plain vertex boxes (world): strap tails fused to the brim
        m = (co[:, 0] >= b[0]) & (co[:, 0] <= b[1]) & (co[:, 1] >= b[2]) & (co[:, 1] <= b[3]) & (co[:, 2] >= b[4]) & (co[:, 2] <= b[5])
        kill |= set(np.nonzero(m)[0].tolist())
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(kill)], context="VERTS")
    filled = 0
    if cfg.get("fill_sides"):    # small holes left by the deleted pieces are closed (whole-hat boundary loops over this size stay open)
        bm.edges.ensure_lookup_table()
        fb = cfg.get("fill_box")
        def _in(e):
            if not fb: return True
            m_ = (e.verts[0].co + e.verts[1].co) / 2; w_ = Mw[:3, :3] @ np.array(m_) + Mw[:3, 3]
            return fb[0] <= w_[0] <= fb[1] and fb[2] <= w_[1] <= fb[3] and fb[4] <= w_[2] <= fb[5]
        be = [e for e in bm.edges if e.is_boundary and _in(e)]
        if cfg.get("fill_mode") == "edgenet":
            r = bmesh.ops.edgenet_fill(bm, edges=be, mat_nr=0, use_smooth=True, sides=cfg["fill_sides"])
        else:
            r = bmesh.ops.holes_fill(bm, edges=be, sides=cfg["fill_sides"])
        filled = len(r.get("faces", []))
        nf = bmesh.ops.triangulate(bm, faces=r.get("faces", []))["faces"] if r.get("faces") else []
        _uv_from_neighbours(bm, set(nf) | set(r.get("faces", [])))
    patched = 0
    if cfg.get("patch"):   # a curved sheet over the crown where the pieces left a hole (radius from the sectors either side)
        pc = cfg["patch"]; ax, ay = pc["axis"]; Mi = np.linalg.inv(Mw)
        W = np.array([Mw[:3, :3] @ np.array(v.co) + Mw[:3, 3] for v in bm.verts])
        ang = np.degrees(np.arctan2(W[:, 1] - ay, W[:, 0] - ax)); rad = np.hypot(W[:, 0] - ax, W[:, 1] - ay)
        a0, a1 = pc["theta"]; za, zb = pc["z"]; ns = int(pc.get("n_theta", 28)); nz = int(pc.get("n_z", 14))
        zs = np.linspace(za, zb, nz); ths = np.linspace(a0, a1, ns)
        wid = pc.get("side_width", 30.0); inset = pc.get("inset", 0.004)
        rows = []
        for z in zs:
            sel = (np.abs(W[:, 2] - z) < 0.004) & (((ang > a0 - wid) & (ang < a0)) | ((ang > a1) & (ang < a1 + wid))) & (rad < pc.get("rmax", 9.0))
            r = float(np.median(rad[sel])) if sel.sum() > 3 else (rows[-1][1] if rows else 0.2)
            uvr = None
            usel = (np.abs(W[:, 2] - z) < 0.004) & (((ang > a0 - 110) & (ang < a0 - 60)) | ((ang > a1 + 60) & (ang < a1 + 110))) & (rad < pc.get("rmax", 9.0))
            if bm.loops.layers.uv.active is not None and usel.sum() > 3:
                uu = np.array([[v.link_loops[0][bm.loops.layers.uv.active].uv[0], v.link_loops[0][bm.loops.layers.uv.active].uv[1]] for v, m_ in zip(bm.verts, usel) if m_ and v.link_loops])
                uvr = np.median(uu, axis=0) if len(uu) else None
            rows.append((z, r, uvr))
        grid = []
        for z, r, _u in rows:
            r -= inset
            grid.append([bm.verts.new(Vector(Mi[:3, :3] @ np.array([ax + r * math.cos(math.radians(t)), ay + r * math.sin(math.radians(t)), z]) + Mi[:3, 3])) for t in ths])
        for i in range(nz - 1):
            for j in range(ns - 1):
                bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
        patched = (nz - 1) * (ns - 1)
        uvl = bm.loops.layers.uv.active
        if uvl is not None:
            for (z, r, uvr), row in zip(rows, grid):
                for v in row:
                    for l in v.link_loops:
                        if uvr is not None: l[uvl].uv = (float(uvr[0]), float(uvr[1]))
    bm.to_mesh(me); bm.free(); me.update()
    return {"parts": n, "verts": len(kill), "filled": filled, "patched": patched}
