"""Gate G8 compose (called by kit3_g8.py --stage=compose): assembles the piece sprites the way BuildingKit draws
them (anchor maths, sheet scale 2.0 drawn at 1/2 under camera zoom 2 = 1:1), diffs against the whole-house renders
and writes build/mockups/kit3/g8_seams.png, g8_approaches.png, g8_index.json, g8_report.json."""
import json
import os

import numpy as np

import common as C

ROOT = "A:/IdleRealm"
OUT = f"{ROOT}/build/mockups/kit3"
WORK = f"{OUT}/g8_work"
S = 2.0
RX, RY = 32.0 * S, 16.0 * S
BG = np.array([0.50, 0.48, 0.45], np.float32)
G = None


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(np.asarray(l, np.float32), 0, None)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.power(l, 1 / 2.4) - 0.055)


def q8(px):
    """8-bit quantisation, as the sheet stores it."""
    return np.round(np.clip(px, 0, 1) * 255) / 255


def load(p):
    return q8(C.load_rgba(p))


def over(dst, spr, x0, y0):
    h, w = spr.shape[:2]
    a = spr[..., 3:4]
    d = dst[y0:y0 + h, x0:x0 + w]
    d[...] = spr[..., :3] * a + d * (1 - a)


def flat(img):
    """Whole render (straight sRGB RGBA) over the ground colour."""
    return img[..., :3] * img[..., 3:4] + BG * (1 - img[..., 3:4])


def owners_ext(own, alpha):
    """Owner map with the antialiased fringe (alpha > 0 but no first hit) given to the nearest owner."""
    o = own.astype(np.int32).copy()
    need = (o == 0) & (alpha > 0.002)
    for _ in range(4):
        if not need.any():
            break
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(o, dy, 0), dx, 1)
            m = need & (o == 0) & (sh > 0)
            o[m] = sh[m]
        need = (o == 0) & (alpha > 0.002)
    return o


def anchor_of(fr, m):
    """BuildingKit anchor: the piece's map position (u, v, z=0: kit v3 pieces are modelled in place) in rect px."""
    u, v = m["uv"]
    ax = fr[2] + RX * (u + v) - m["win"][0]
    ay = fr[3] - RY * (v - u) - m["win"][1]
    return [int(round(ax)), int(round(ay))]


def dest(fr, m, anchor):
    """BuildingKit.dest_rect at camera zoom 2: map px of the anchor x2 minus the anchor (sheet px)."""
    u, v = m["uv"]
    at = (RX / S * (u + v), -RY / S * (v - u))   # display px at scale 1
    return int(round(fr[2] + at[0] * S - anchor[0])), int(round(fr[3] + at[1] * S - anchor[1]))


def assemble(view, tag, plist, meta, approach, own=None, alpha=None, index=None):
    fr = meta["frame"]
    canvas = np.zeros((fr[1], fr[0], 3), np.float32) + BG
    pieces = meta["pieces"]
    order = sorted(plist, key=lambda n: (pieces[n]["cat"], pieces[n]["depth"], pieces[n]["centroid"][2]))
    sprites = {}
    for n in order:
        m = pieces[n]
        img = load(f"{WORK}/{view}/{tag}/{n}.png")
        x0, y0, w, h = m["win"]
        if approach == "C":
            mask = own[y0:y0 + h, x0:x0 + w] == m["pid"]
            img = img.copy()
            img[..., 3] *= mask
        anc = anchor_of(fr, m)
        dx, dy = dest(fr, m, anc)
        assert (dx, dy) == (x0, y0), (n, dx, dy, x0, y0)
        if index is not None:
            index[n] = {"rect": [0, 0, w, h], "anchor": anc, "u": m["uv"][0], "v": m["uv"][1], "z": 0,
                        "order": [m["cat"], m["depth"]]}
        over(canvas, img, dx, dy)
        sprites[n] = img
    return canvas, sprites


def stats(a, b, region):
    d = np.abs(a - b).max(-1) * 255
    r = d[region]
    return {"px": int(region.sum()), "gt4": int((r > 4).sum()), "gt16": int((r > 16).sum()), "gt48": int((r > 48).sum()),
            "mean": round(float(r.mean()), 2), "p99": round(float(np.percentile(r, 99)), 1), "max": round(float(r.max()), 1)}, d


def heat(d, base):
    t = np.clip(d / 64.0, 0, 1)[..., None]
    col = np.concatenate([np.clip(3 * t, 0, 1), np.clip(3 * t - 1, 0, 1), np.clip(3 * t - 2, 0, 1)], -1)
    lum = base.mean(-1, keepdims=True) * 0.3
    return np.where(t > 4 / 64.0, col, lum)


def worst(d, k=48, thr=8):
    m = (d > thr).astype(np.float64)
    c = np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    y, x = np.unravel_index(np.argmax(s), s.shape)
    return int(x), int(y), int(s[y, x])


def nn(img, f):
    return np.repeat(np.repeat(img, f, 0), f, 1)


def webp(px):
    return G.webp_bytes(np.ascontiguousarray(px), f"{WORK}/_t.webp")


def canvas(h, w):
    s = np.zeros((h, w, 4), np.float32)
    s[..., :3] = (0.12, 0.11, 0.09)
    s[..., 3] = 1
    return s


def put(sheet, img, x, y):
    h, w = img.shape[:2]
    sheet[y:y + h, x:x + w, :3] = img[..., :3]


def compose(opt, g):
    global G
    G = g
    G.FONT = G._font()
    C.reset()
    meta = json.load(open(f"{WORK}/pieces.json"))
    rr = json.load(open(f"{WORK}/render_report.json"))
    fr = meta["frame"]
    pieces = meta["pieces"]
    rep = {"frame": fr}
    region_cache = {}

    whole = {k: load(f"{WORK}/full/whole_{k}.png") for k in ("day", "dusk_base", "dusk")}
    whole_cut = load(f"{WORK}/cut/whole_day.png")
    own_f = owners_ext(np.load(f"{WORK}/full/id.npy"), whole["day"][..., 3])
    own_c = owners_ext(np.load(f"{WORK}/cut/id.npy"), whole_cut[..., 3])
    reg_f = whole["day"][..., 3] > 0.002
    reg_c = whole_cut[..., 3] > 0.002
    full_list, cut_list = rr["pieces_full"], rr["pieces_cut"]

    # ---- day, three approaches --------------------------------------------------------------------------
    truth = flat(whole["day"])
    res = {}
    index = {}
    for ap in ("V", "H", "C"):
        if not os.path.isdir(f"{WORK}/full/{ap}_day"):
            continue
        asm, spr = assemble("full", f"{ap}_day", full_list, meta, ap, own_f, index=index if ap == "C" else None)
        st, d = stats(truth, asm, reg_f | (np.abs(asm - BG).max(-1) > 0.01))
        res[ap] = (asm, d, spr)
        rep[f"day_{ap}"] = st
        print("day", ap, st, flush=True)
    json.dump({"scale": S, "frame_note": "x = screen right-down, y = screen right-up; kit v3 pieces modelled in place",
               "pieces": index}, open(f"{OUT}/g8_index.json", "w"), indent=1)

    # ---- dusk: C base + additive glow (sRGB difference) ---------------------------------------------------
    base_asm, _ = assemble("full", "C_dusk_base", full_list, meta, "C", own_f)
    Dc = flat(whole["dusk_base"])
    glow_sum = np.zeros_like(Dc)
    lin_sum = np.zeros_like(Dc)
    glow_bytes, glow_px = 0, 0
    for n, m in pieces.items():
        p = f"{WORK}/full/glow/{n}.png"
        if "glow_win" not in m or not os.path.exists(p):
            continue
        L = load(p)
        x0, y0, w, h = m["glow_win"]
        Lp = lin(L[..., :3]) * L[..., 3:4]
        dc = Dc[y0:y0 + h, x0:x0 + w]
        gsp = q8(np.clip(srgb(lin(dc) + Lp) - dc, 0, 1))
        glow_sum[y0:y0 + h, x0:x0 + w] += gsp
        lin_sum[y0:y0 + h, x0:x0 + w] += Lp
        a = gsp.max(-1, keepdims=True)
        nz = a[..., 0] > 1 / 255
        if nz.any():
            ys, xs = np.nonzero(nz)
            crop = gsp[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            glow_bytes += webp(np.concatenate([crop, np.ones(crop.shape[:2] + (1,), np.float32)], -1))
            glow_px += crop.shape[0] * crop.shape[1]
    truth_dusk = flat(whole["dusk"])
    naive = np.clip(base_asm + glow_sum, 0, 1)
    st0, _ = stats(truth_dusk, naive, reg_f)
    rep["dusk_C_glow_srgb_add_naive"] = st0
    # share-normalised glow: each lit piece's sprite = (sRGB step of ALL the context's lights) x (its share of the
    # linear light). In production: one extra render per lit piece with the context's lamps on.
    gtot = np.clip(srgb(lin(Dc) + lin_sum) - Dc, 0, 1)
    share_sum = np.zeros_like(Dc)
    for n, m in pieces.items():
        p = f"{WORK}/full/glow/{n}.png"
        if "glow_win" not in m or not os.path.exists(p):
            continue
        L = load(p)
        x0, y0, w, h = m["glow_win"]
        Lp = lin(L[..., :3]) * L[..., 3:4]
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        share_sum[sl] += q8(gtot[sl] * Lp / np.maximum(lin_sum[sl], 1e-6))
    dusk_asm = np.clip(base_asm + share_sum, 0, 1)
    st, d_dusk = stats(truth_dusk, dusk_asm, reg_f)
    rep["dusk_C_glow_srgb_add_share"] = st
    st2, _ = stats(truth_dusk, srgb(lin(base_asm) + lin_sum), reg_f)
    rep["dusk_C_glow_linear_add (HDR 2D)"] = st2
    st3, _ = stats(Dc, base_asm, reg_f)
    rep["dusk_base_C_only"] = st3
    print("dusk", st0, st, st2, st3, flush=True)
    # one day sheet x CanvasModulate instead of a dusk sheet?
    day_asm = res["C"][0]
    k = np.array([(base_asm[..., c][reg_f] * day_asm[..., c][reg_f]).sum() / (day_asm[..., c][reg_f] ** 2).sum()
                  for c in range(3)])
    mod = np.clip(day_asm * k, 0, 1)
    st4, _ = stats(Dc, mod, reg_f)
    rep["dusk_base_from_day_modulate"] = {"modulate": [round(float(x), 3) for x in k], **st4}

    # ---- cut-away ------------------------------------------------------------------------------------------
    truth_cut = flat(whole_cut)
    cut_res = {}
    for ap in ("C", "V"):
        asm, _ = assemble("cut", f"{ap}_day", cut_list, meta, ap, own_c)
        st, d = stats(truth_cut, asm, reg_c | (np.abs(asm - BG).max(-1) > 0.01))
        cut_res[ap] = (asm, d)
        rep[f"cut_{ap}"] = st
    print("cut", rep["cut_C"], rep["cut_V"], flush=True)

    # ---- context sensitivity (standard neighbourhood vs real house) ----------------------------------------
    rep["context"] = {}
    for n in ("wall_s1_3_1_R", "wall_s0_3_0_L"):
        p = f"{WORK}/full/ctx/{n}.png"
        if not os.path.exists(p):
            continue
        a = load(p)
        b = load(f"{WORK}/full/C_day/{n}.png")
        x0, y0, w, h = pieces[n]["win"]
        mk = own_f[y0:y0 + h, x0:x0 + w] == pieces[n]["pid"]
        dd = np.abs(a[..., :3] - b[..., :3]).max(-1)[mk] * 255
        rep["context"][n] = {"px": int(mk.sum()), "mean": round(float(dd.mean()), 2), "gt16": int((dd > 16).sum()),
                             "max": round(float(dd.max()), 1)}
    print("context", rep["context"], flush=True)

    # ---- sizes ---------------------------------------------------------------------------------------------
    sz = {}
    for ap in ("C", "V"):
        b, px, opx = 0, 0, 0
        for n, img in res[ap][2].items():
            a = img[..., 3] > 0.002
            if not a.any():
                continue
            ys, xs = np.nonzero(a)
            crop = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            b += webp(crop)
            px += crop.shape[0] * crop.shape[1]
            opx += int(a.sum())
        sz[ap] = {"webp_bytes": b, "rect_px": px, "opaque_px": opx, "bytes_per_rect_px": round(b / px, 4),
                  "bytes_per_opaque_px": round(b / opx, 4)}
    sz["glow"] = {"webp_bytes": glow_bytes, "rect_px": glow_px,
                  "bytes_per_rect_px": round(glow_bytes / max(1, glow_px), 4)}
    hb = (fr[1] - 0) * fr[0]
    sz["whole_house_webp"] = webp(whole["day"])
    sz["whole_house_px"] = hb
    rep["sizes"] = sz
    # estimates: kit v2 measured 33.13 MP base + 3.02 MP glow at 1.5x (36 sheets); v3 at 2.0x = x(2/1.5)^2
    f2 = (2.0 / 1.5) ** 2
    mp_base, mp_glow = 33.13 * f2, 3.02 * f2
    est = {"sheet_mp_base": round(mp_base, 1), "sheet_mp_glow": round(mp_glow, 1)}
    for ap in ("C", "V"):
        est[f"apk_mb_{ap}"] = round((mp_base * 1e6 * sz[ap]["bytes_per_rect_px"] +
                                    mp_glow * 1e6 * sz["glow"]["bytes_per_rect_px"]) / 2 ** 20, 1)
    est["kit2_now_mb_measured"] = round((2774236 + 288638) / 2 ** 20, 2)
    rep["estimates"] = est
    print("sizes", json.dumps(sz), json.dumps(est), flush=True)

    # ---- g8_seams.png (1:1, true phone size) ----------------------------------------------------------------
    GAP, HEAD = 16, 44
    W, H = fr[0], fr[1]
    Wt = 3 * W + 4 * GAP
    rows = [("DAY - APPROACH C (CONTEXT VISIBLE, OWNED PIXELS)", truth, res["C"][0], res["C"][1], rep["day_C"]),
            ("DUSK - C BASE + ADDITIVE GLOW SPRITES (SHARE)", truth_dusk, dusk_asm, d_dusk, rep["dusk_C_glow_srgb_add_share"]),
            ("CUT-AWAY - STUBS, INTERIOR FACES, FLOOR (C)", truth_cut, cut_res["C"][0], cut_res["C"][1], rep["cut_C"])]
    CROP, F3 = 48, 3
    tile = CROP * F3
    crop_h = HEAD + tile + 50
    ref_h = HEAD + H
    Ht = 70 + len(rows) * (HEAD + H + GAP) + 2 * crop_h + GAP + ref_h + GAP
    sh = canvas(Ht, Wt)
    G.text(sh, f"G8 SEAMS - KIT V3 PIECES (DENSITY A, ART SCALE 2.0) AT 1:1 PHONE PIXELS - {len(full_list)} SPRITES", GAP, 20, sc=4)
    for i, t in enumerate(("WHOLE-HOUSE RENDER", "ASSEMBLED FROM PIECE SPRITES", "DIFF (MAX CHANNEL, 64 = WHITE)")):
        G.text(sh, t, GAP + i * (W + GAP), 50, sc=2, color=(0.8, 0.8, 0.7))
    y = 70
    crops = []
    for (lab, tr, asm, d, st) in rows:
        G.text(sh, f"{lab}   PX>4: {st['gt4']}  PX>16: {st['gt16']}  PX>48: {st['gt48']}  OF {st['px']}  MEAN {st['mean']}",
               GAP, y + 14, sc=3, color=(1.0, 0.82, 0.45))
        put(sh, tr, GAP, y + HEAD)
        put(sh, asm, 2 * GAP + W, y + HEAD)
        put(sh, heat(d, tr), 3 * GAP + 2 * W, y + HEAD)
        cx, cy, cnt = worst(d)
        crops.append((lab.split(" ")[0], tr[cy:cy + CROP, cx:cx + CROP], asm[cy:cy + CROP, cx:cx + CROP],
                      heat(d, tr)[cy:cy + CROP, cx:cx + CROP], cnt))
        y += HEAD + H + GAP
    G.text(sh, "WORST 48 PX WINDOW OF EACH ROW: WHOLE / ASSEMBLED / DIFF AT 1:1 AND 3X NEAREST", GAP, y + 14, sc=3,
           color=(1.0, 0.82, 0.45))
    x = GAP
    for (lab, a, b, c, cnt) in crops:
        G.text(sh, f"{lab} ({cnt} PX>8)", x, y + HEAD + 4, sc=2, color=(0.8, 0.8, 0.7))
        for im in (a, b, c):
            put(sh, im, x, y + HEAD + 24)
            x += CROP + 4
        for im in (a, b, c):
            put(sh, nn(im, F3), x, y + HEAD + 24)
            x += tile + 4
        x += GAP
        if x + 3 * (tile + CROP + 8) > Wt:
            x = GAP
            y += tile + HEAD
    y += crop_h if x > GAP else 30
    # reference: Garden District, top-centre house scaled to the same house width, next to our dusk house
    ref = C.load_rgba(f"{ROOT}/reference_art/cities/Garden District.png")
    occ_cols = np.nonzero(reg_f.any(0))[0]
    house_w = occ_cols[-1] - occ_cols[0]
    f = house_w / 587.0
    cw, chh = int(W / f), int(H / f)
    cx, cy = 800, 405
    rc = ref[max(0, cy - chh // 2):cy - chh // 2 + chh, max(0, cx - cw // 2):cx - cw // 2 + cw]
    rc = G.resize(rc, W, H)
    G.text(sh, "REFERENCE (GARDEN DISTRICT, SAME HOUSE WIDTH)  |  OURS: DUSK ASSEMBLED  |  DAY ASSEMBLED",
           GAP, y + 14, sc=3, color=(1.0, 0.82, 0.45))
    put(sh, rc, GAP, y + HEAD)
    put(sh, dusk_asm, 2 * GAP + W, y + HEAD)
    put(sh, res["C"][0], 3 * GAP + 2 * W, y + HEAD)
    C.save_rgba(sh[:y + HEAD + H + GAP], f"{OUT}/g8_seams.png")

    # ---- g8_approaches.png: V vs H vs C (day) ---------------------------------------------------------------
    aps = [a for a in ("V", "H", "C") if a in res]
    Ht2 = 70 + HEAD + H + GAP + crop_h + GAP
    sh2 = canvas(Ht2, Wt)
    G.text(sh2, "G8 CONTEXT APPROACHES (DAY): DIFF VS WHOLE-HOUSE RENDER", GAP, 20, sc=4)
    names = {"V": "V: NEIGHBOURS INVISIBLE TO CAMERA", "H": "H: NEIGHBOURS AS HOLDOUTS", "C": "C: VISIBLE + OWNED PIXELS"}
    x = GAP
    for i, ap in enumerate(aps):
        st = rep[f"day_{ap}"]
        G.text(sh2, names[ap], GAP + i * (W + GAP), 50, sc=2, color=(1.0, 0.82, 0.45))
        G.text(sh2, f"PX>16: {st['gt16']}  PX>48: {st['gt48']}  MEAN {st['mean']}", GAP + i * (W + GAP), 70 + 10, sc=2,
               color=(0.8, 0.8, 0.7))
        put(sh2, heat(res[ap][1], truth), GAP + i * (W + GAP), 70 + HEAD)
    yy = 70 + HEAD + H + GAP
    G.text(sh2, "WORST 48 PX WINDOW: WHOLE / ASSEMBLED / DIFF AT 3X", GAP, yy + 14, sc=3, color=(1.0, 0.82, 0.45))
    x = GAP
    for ap in aps:
        d = res[ap][1]
        cx, cy, cnt = worst(d)
        G.text(sh2, f"{ap} ({cnt} PX>8)", x, yy + HEAD + 4, sc=2, color=(0.8, 0.8, 0.7))
        for im in (truth, res[ap][0], heat(d, truth)):
            put(sh2, nn(im[cy:cy + CROP, cx:cx + CROP], F3), x, yy + HEAD + 24)
            x += tile + 4
        x += GAP
    C.save_rgba(sh2, f"{OUT}/g8_approaches.png")
    rep["render"] = {k: v for k, v in rr.items() if k not in ("all_renders",)}
    json.dump(rep, open(f"{OUT}/g8_report.json", "w"), indent=1)
    print("compose -> g8_seams.png g8_approaches.png g8_report.json", flush=True)
