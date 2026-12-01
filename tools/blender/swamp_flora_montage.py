"""Tier-1 montage for swamp_flora: 1:1 sheet pixels (art scale 2 drawn 1:1 on the phone), the hero on every row
for scale, the current swamp trees/decor cut from assets/rendered/terrain.png, the new models, and a downsized
reference strip.  Called by swamp_flora.py --montage."""
from __future__ import annotations

import glob
import json
import os

import numpy as np

import common as C
from meadow_neon_v2.animals.render_animals import draw_text_centered

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WIDTH = 2400
GAP = 26


def _lin(h):
    # load_rgba/save_rgba round-trip raw PNG values, so colours here are plain sRGB
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], dtype=np.float32)


BG = _lin("#3f5236")
BAR = _lin("#1c2518")
TXT = _lin("#e6ecd8")


def _trim(img, ground_y):
    """Crop to the alpha bbox; return (crop, rows above ground line, rows below it)."""
    a = img[..., 3] > 0.04
    ys, xs = np.where(a)
    if len(ys) == 0:
        return img[:8, :8], 4, 4
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return img[y0:y1, x0:x1], int(ground_y - y0), int(y1 - ground_y)


def _hero():
    ldir = os.path.join(REPO, "assets", "rendered", "layers")
    out = np.zeros((256, 256, 4), dtype=np.float32)
    names = ["hero_m_base", "hero_m_clothes"]
    hair = sorted(p for p in glob.glob(os.path.join(ldir, "hero_m_hair_*.json")) if not p.endswith("_hat.json"))
    if hair:
        names.append(os.path.basename(hair[0])[:-5])
    for nme in names:
        with open(os.path.join(ldir, nme + ".json"), encoding="utf-8") as fh:
            meta = json.load(fh)
        pg, x, y, w, h, ox, oy = meta["anims"]["stance"][5][0]
        atlas = C.load_rgba(os.path.join(ldir, meta["pages"][pg]))
        crop = atlas[y:y + h, x:x + w]
        dx, dy = 128 + ox, 196 + oy
        dst = out[dy:dy + h, dx:dx + w]
        a = crop[..., 3:4]
        dst[...] = np.concatenate([crop[..., :3] * a + dst[..., :3] * (1 - a), np.maximum(dst[..., 3:4], a)], axis=2)
    return out, 196


def _old_trees():
    terr = C.load_rgba(os.path.join(REPO, "assets", "rendered", "terrain.png"))
    cell = 128
    items = []
    for label, (cx, cy, cw, ch), tree in (("OLD DEAD TALL", (18, 0, 2, 4), 1), ("OLD DEAD THIN", (10, 4, 2, 3), 1),
                                          ("OLD DEAD BIG", (16, 4, 4, 3), 1), ("OLD LEAFY", (16, 0, 2, 3), 1),
                                          ("OLD DEAD BUSH", (9, 11, 1, 1), 0), ("OLD FERN", (7, 12, 1, 1), 0),
                                          ("OLD LOG", (5, 12, 1, 1), 0)):
        img = terr[cy * cell:(cy + ch) * cell, cx * cell:(cx + cw) * cell]
        a = img[..., 3] > 0.04
        ys = np.where(a.any(axis=1))[0]
        gy = (ys.max() + 1 - 12) if tree else (ys.max() + 1 - 8)  # feet sit a little above the lowest pixel
        items.append((label, *_trim(img, gy)[:1], *(_trim(img, gy)[1:])))
    return items


def _flow(entries, canvas_w, hero):
    """Pack (label, img, above, below) entries into rows, the hero first in each row."""
    himg, habove, hbelow = hero
    rows, cur, w = [], [], 0
    for e in entries:
        ew = e[1].shape[1]
        if cur and w + ew + GAP > canvas_w - himg.shape[1] - GAP * 2:
            rows.append(cur)
            cur, w = [], 0
        cur.append(e)
        w += ew + GAP
    if cur:
        rows.append(cur)
    return rows


def _ref_strip():
    paths = [os.path.join(REPO, "reference_art", "swamp", n) for n in ("tree_sheet.jpg", "vegetation_sheet.jpg", "swamp_diorama_trees.jpg")]
    cw = WIDTH // 3
    out = None
    for i, p in enumerate(paths):
        im = C.load_rgba(p)
        h, w = im.shape[:2]
        nh = int(h * cw / w)
        # area-average by 3x3 box before the stride sample (cheap, enough for a strip)
        acc = np.zeros_like(im)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                acc += np.roll(np.roll(im, dy, 0), dx, 1)
        im = acc / 9
        yi = (np.arange(nh) * h / nh).astype(int)
        xi = (np.arange(cw) * w / cw).astype(int)
        sm = im[yi][:, xi]
        if out is None:
            out = np.zeros((nh, WIDTH, 4), dtype=np.float32)
            out[..., 3] = 1
        out[:, i * cw:i * cw + cw, :3] = sm[..., :3]
    return out


OLD_FRAMES = {"cypress_a": (576, 80), "cypress_b": (640, 80), "twisted_a": (512, 80), "twisted_b": (576, 80),
              "sapling_a": (320, 48), "sapling_b": (352, 48), "stump": (256, 56), "snag": (384, 56)}


def _prev_trees(out_dir):
    items = []
    for name, (fh, base) in OLD_FRAMES.items():
        p = os.path.join(out_dir, "prev", f"{name}_se.png")
        if os.path.exists(p):
            items.append(("PREV " + name.upper().replace("_", " "), *_trim(C.load_rgba(p), fh - base)))
    return items


def make(out_dir, MODELS, GLOWING):
    new, plants, night = [], [], []
    for name, (_b, frame, base, label) in MODELS.items():
        p = os.path.join(out_dir, f"{name}_se.png")
        if not os.path.exists(p):
            continue
        img = C.load_rgba(p)
        crop, above, below = _trim(img, frame[1] - base)
        (plants if name in ("cattails", "reeds", "fern", "moss_mound", "glow_mushroom", "glow_reed", "bog_flower", "fern_b1", "fern_b2", "fern_b3", "fiddlehead", "lime_moss_a", "lime_moss_b", "bog_leaf", "flowers_yellow", "flowers_white", "leaf_shrub") else new).append((label, crop, above, below))
        if name in GLOWING and os.path.exists(os.path.join(out_dir, f"{name}_glow.png")):
            glow = C.load_rgba(os.path.join(out_dir, f"{name}_glow.png"))
            dusk = img.copy()
            dusk[..., :3] *= np.array([0.30, 0.36, 0.55], dtype=np.float32)
            comp = np.zeros_like(img)
            comp[..., :3] = dusk[..., :3] * dusk[..., 3:4] + _lin("#10161f") * (1 - dusk[..., 3:4])
            comp[..., :3] += glow[..., :3] * glow[..., 3:4] * 1.0
            comp[..., 3] = 1
            crop2, a2, b2 = _trim(np.concatenate([comp[..., :3], np.clip(dusk[..., 3:4] + glow[..., 3:4], 0, 1)], axis=2), frame[1] - base)
            night.append((label + " NIGHT", crop2, a2, b2))
    hero = _hero()
    himg, hg = hero
    hero_t = _trim(himg, hg)
    hero_entry = ("HERO", hero_t[0], hero_t[1], hero_t[2])

    sections = [("CURRENT SWAMP TREES AND DECOR (terrain.png)", _old_trees()),
                ("PREVIOUS VERSION OF THE TREES (stilt roots, leaf pads)", _prev_trees(out_dir)), ("NEW SWAMP TREES", new), ("NEW PLANTS (glow sprites shown as night versions)", plants + night)]
    row_imgs = []
    for title, entries in sections:
        pools = []
        cur, w = [hero_entry], hero_entry[1].shape[1] + GAP
        for e in entries:
            if w + e[1].shape[1] + GAP > WIDTH - GAP:
                pools.append(cur)
                cur, w = [hero_entry], hero_entry[1].shape[1] + GAP
            cur.append(e)
            w += e[1].shape[1] + GAP
        pools.append(cur)
        for i, row in enumerate(pools):
            above = max(e[2] for e in row)
            below = max(e[3] for e in row)
            rh = above + below + 24 + 34 + 22
            img = np.zeros((rh, WIDTH, 4), dtype=np.float32)
            img[..., :3] = BG
            img[..., 3] = 1
            img[:30, :, :3] = BAR
            if i == 0:
                draw_text_centered(img, title, WIDTH // 2, 8, scale=2, color=tuple(TXT))
            ground = 34 + 24 + above
            x = GAP
            for lab, im, ab, be in row:
                h, w_ = im.shape[:2]
                top = ground - ab
                dst = img[top:top + h, x:x + w_]
                a = im[..., 3:4]
                dst[..., :3] = im[..., :3] * a + dst[..., :3] * (1 - a)
                draw_text_centered(img, lab, x + w_ // 2, ground + below + 8, scale=1, color=tuple(TXT))
                x += w_ + GAP
            row_imgs.append(img)
    strip = _ref_strip()
    bar = np.zeros((34, WIDTH, 4), dtype=np.float32)
    bar[..., :3] = BAR
    bar[..., 3] = 1
    draw_text_centered(bar, "REFERENCES (downsized): tree sheet, vegetation sheet, diorama", WIDTH // 2, 10, scale=2, color=tuple(TXT))
    full = np.concatenate([bar, strip] + row_imgs, axis=0)
    C.save_rgba(full, os.path.join(out_dir, "montage.png"))
    print(f"saved montage {full.shape[1]}x{full.shape[0]}", flush=True)
