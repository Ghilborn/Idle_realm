"""Preview of the packed fountain sheet: stone + shadow + water frame k on paving next to the hero (1:1 phone px).

    blender -b --python tools/blender/kit3_fountain_view.py -- <sheet_dir> <out.png> [frame] [--dusk] [--crop=x,y,w,h]
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import common as C  # noqa: E402

PHONE = 0.7143
MOD = np.array((0.65, 0.665, 0.796), np.float32)
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))


def hsh(*a):
    h = np.zeros(np.broadcast(*a).shape, np.float64)
    for i, v in enumerate(a):
        h = h * 31.7 + np.asarray(v, np.float64) * (12.9898 + 3.1 * i)
    return (np.sin(h) * 43758.5453) % 1.0


def paving(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = (x / 32.0 + y / 16.0) / 2.0, (y / 16.0 - x / 32.0) / 2.0
    iu, iv = np.floor(u), np.floor(v)
    fu, fv = u - iu, v - iv
    n = hsh(iu, iv)
    col = np.array((0.58, 0.565, 0.535), np.float32)[None, None, :] * (0.86 + 0.28 * n[..., None])
    j = np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < 0.045
    col = np.where(j[..., None], col * 0.72, col)
    return np.concatenate([np.clip(col, 0, 1), np.ones((h, w, 1), np.float32)], 2)


def resize(img, f):
    h, w = img.shape[:2]
    oh, ow = int(round(h * f)), int(round(w * f))

    def mat(ni, no):
        W = np.zeros((no, ni), np.float32)
        sc = ni / no
        for o in range(no):
            a, b = o * sc, (o + 1) * sc
            for i in range(int(a), min(ni, int(math.ceil(b)))):
                W[o, i] = min(b, i + 1) - max(a, i)
            W[o] /= W[o].sum()
        return W
    pm = np.concatenate([img[..., :3] * img[..., 3:4], img[..., 3:4]], 2)
    o = np.einsum("pw,owc->opc", mat(w, ow), np.einsum("oh,hwc->owc", mat(h, oh), pm))
    a = o[..., 3:4]
    return np.concatenate([np.where(a > 1e-6, o[..., :3] / np.maximum(a, 1e-6), 0), a], 2)


def paste(cv, spr, ox, oy, anc, mode="over"):
    h, w = spr.shape[:2]
    x0, y0 = int(ox - anc[0]), int(oy - anc[1])
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(cv.shape[1], x0 + w), min(cv.shape[0], y0 + h)
    s = spr[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
    d = cv[b0:b1, a0:a1, :3]
    if mode == "multiply":
        cv[b0:b1, a0:a1, :3] = d * (1 - s[..., 3:4]) + d * s[..., :3]
    else:
        al = s[..., 3:4]
        cv[b0:b1, a0:a1, :3] = s[..., :3] * al + d * (1 - al)


def hero():
    d = os.path.join(ROOT, "assets", "rendered", "layers")
    out = []
    for nm in ("hero_m_base", "hero_m_clothes"):
        js = json.load(open(os.path.join(d, nm + ".json")))
        pg = C.load_rgba(os.path.join(d, js["pages"][0]))
        _p, x, y, w, h, ox, oy = js["anims"]["stance"][5][0]
        out.append((pg[y:y + h, x:x + w].copy(), (-ox, -oy)))
    return out


def compose(js, page, k, dusk=False, W=640, H=560):
    cv = paving(W, H)
    ox, oy = W // 2, int(H * 0.62)
    if dusk:
        cv[..., :3] *= MOD
    def crop(e):
        x, y, w, h = e["rect"]
        return page[y:y + h, x:x + w]
    s = js["shadow"]
    sp = crop(s)
    # shadow is stored at half res (1 px = 2 sheet px)
    big = np.repeat(np.repeat(sp, 2, 0), 2, 1)
    paste(cv, big, ox, oy, (s["anchor"][0] * 2, s["anchor"][1] * 2), "multiply")
    paste(cv, crop(js["stone"]), ox, oy, js["stone"]["anchor"])
    w = js["water"][k]
    paste(cv, crop(w), ox, oy, w["anchor"])
    for hl in hero():
        paste(cv, hl[0], ox + 215, oy + 100, hl[1])
    return cv


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    d, out = a[0], a[1]
    k = int(a[2]) if len(a) > 2 and a[2].isdigit() else 0
    js = json.load(open(os.path.join(d, "fountain4.json")))
    page = C.load_rgba(os.path.join(d, "fountain4.png"))
    cv = compose(js, page, k, "--dusk" in a)
    crop = [x for x in a if x.startswith("--crop=")]
    if crop:
        x, y, w, h = (int(v) for v in crop[0][7:].split(","))
        c = cv[y:y + h, x:x + w]
        c = np.repeat(np.repeat(c, 2, 0), 2, 1)
        C.save_rgba(c, out)
        return
    ph = resize(cv, PHONE)
    C.save_rgba(ph, out)


main()
