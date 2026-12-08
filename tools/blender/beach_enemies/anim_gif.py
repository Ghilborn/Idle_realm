"""Pack render_mariner_anims.py frames into GIFs and one contact sheet (system python, PIL).
python anim_gif.py <tag> [anims=stance,run,swing,die] [views=iso,side] [scale=0.5]"""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid")
tag = sys.argv[1]
kw = dict(a.split("=") for a in sys.argv[2:])
anims = kw.get("anims", "stance,run,swing,die").split(","); views = kw.get("views", "iso,side").split(",")
sc = float(kw.get("scale", "0.5"))
MS = dict(stance=220, run=110, swing=160, thrust=150, die=200)  # ms per frame
HOLD_LAST = dict(swing=2, thrust=2, die=4)                      # extra copies of the last frame


def frames(an, v):
    out = []; f = 0
    while os.path.exists(p := os.path.join(OUT, f"anim_{tag}_{an}_{v}_{f}.png")):
        im = Image.open(p).convert("RGBA"); bg = Image.new("RGBA", im.size, (38, 40, 46, 255)); bg.alpha_composite(im)
        out.append(bg.convert("RGB").resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)); f += 1
    return out


rows = []
for an in anims:
    per_view = [frames(an, v) for v in views]
    per_view = [fr for fr in per_view if fr]
    if not per_view:
        continue
    n = len(per_view[0]); w, h = per_view[0][0].size
    gif = []
    for i in range(n):
        im = Image.new("RGB", (w * len(per_view), h))
        for j, fr in enumerate(per_view):
            im.paste(fr[i], (j * w, 0))
        gif.append(im)
    gif += [gif[-1]] * HOLD_LAST.get(an, 0)
    p = os.path.join(OUT, f"anim_{tag}_{an}.gif")
    gif[0].save(p, save_all=True, append_images=gif[1:], duration=MS.get(an, 150), loop=0)
    print("saved", p, n, "frames")
    rows.append(per_view[0])
if rows:  # contact sheet: one row per anim, first view only
    w, h = rows[0][0].size; cols = max(len(r) for r in rows)
    sheet = Image.new("RGB", (w * cols, h * len(rows)), (38, 40, 46))
    for r, fr in enumerate(rows):
        for c, im in enumerate(fr):
            sheet.paste(im, (c * w, r * h))
    p = os.path.join(OUT, f"anim_{tag}_sheet.png"); sheet.save(p); print("saved", p)
