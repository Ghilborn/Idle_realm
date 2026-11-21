"""G5 fixes montage: L-plan house views 0-3 before/after, junction close-ups and the common seam diff before/after.
  blender -b --python tools/blender/kit2_g5_fixes.py     (reads build/mockups/kit2/g5_before and g5_after, writes g5_fixes.png)
"""
import json
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit2_assemble_mockup as AM  # noqa: E402

D = "A:/IdleRealm/build/mockups/kit2/"
ld = lambda p: C.load_rgba(D + p)


def on_bg(img, bg=(0.36, 0.40, 0.34)):
    a = img[..., 3:4]
    o = np.ones_like(img)
    o[..., :3] = img[..., :3] * a + np.array(bg, np.float32) * (1 - a)
    return o


def crop(img, x0, y0, x1, y1, f=1):
    c = img[y0:y1, x0:x1]
    return np.repeat(np.repeat(c, f, 0), f, 1) if f > 1 else c


def main():
    gap, lab = 12, 20
    W = 1600
    rb, ra = json.load(open(D + "g5_before/g4_report.json")), json.load(open(D + "g5_after/g4_report.json"))
    rows = []
    cw = (W - 5 * gap) // 4
    for tag, d in (("BEFORE", "g5_before"), ("AFTER", "g5_after")):
        ims = []
        for r in range(4):
            im = on_bg(ld(f"{d}/b_view{r}.png"))
            f = cw / im.shape[1]
            ims.append((f"L HOUSE VIEW {r}  {tag}", AM.resize(im, f) if f < 1 else im))
        rows.append(ims)
    # close-ups: view 1 valley (the notch) and view 0 inner corner
    ups = []
    for tag, d in (("BEFORE", "g5_before"), ("AFTER", "g5_after")):
        v1 = on_bg(ld(f"{d}/b_view1.png"))
        v0 = on_bg(ld(f"{d}/b_view0.png"))
        ups.append((f"VIEW 1 VALLEY {tag}", crop(v1, 200, 70, 400, 330, 2)))
        ups.append((f"VIEW 0 INNER 2X {tag}", crop(v0, 170, 200, 330, 330, 2)))
    rows.append(ups)
    # seam diffs
    sd = []
    for tag, d, rep in (("BEFORE", "g5_before", rb), ("AFTER", "g5_after", ra)):
        im = ld(f"{d}/g4_seam_diff.png")
        sd.append((f"SEAM DIFF {tag} {rep['differing_beyond_noise']} PX", im))
        if tag == "AFTER":
            sd.append((f"NOISE FLOOR {rep['differing_noise_floor']} PX", np.zeros((8, 8, 4), np.float32)))
    rows.append(sd)
    hs = [max(i[1].shape[0] for i in r) + lab + gap for r in rows]
    m = AM.blank(W, sum(hs), (0.12, 0.11, 0.10))
    y = 0
    for r, h in zip(rows, hs):
        x = gap
        for name, im in r:
            AM.text(m, name, x, y + 4, 2)
            AM.paste(m, im, x, y + lab)
            x += im.shape[1] + gap
        y += h
    C.save_rgba(m, D + "g5_fixes.png")
    print("saved g5_fixes", m.shape, flush=True)


main()
