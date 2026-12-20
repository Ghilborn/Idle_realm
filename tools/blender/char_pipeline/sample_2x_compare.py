"""2x sample comparison: current 192 px layers vs the 384 px sample (build/sample_2x/<f|m>), same crop, old upscaled 2x.
python tools/blender/char_pipeline/sample_2x_compare.py  ->  build/sample_2x/compare_f.png, compare_m.png"""
import json, os
from PIL import Image
R = "A:/IdleRealm"; OLD = R + "/assets/rendered/layers"; NEW = R + "/build/sample_2x"
ROWS = {"stance": (5, 0), "run": (6, 3), "slash": (4, 5)}      # anim: (row, frame)
def load(d, n):
    j = json.load(open(f"{d}/{n}.json")); return j, [Image.open(f"{d}/{p}").convert("RGBA") for p in j["pages"]]
def paste(cv, img, cx, cy, k):
    if k != 1: img = img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)
    cv.alpha_composite(img, (round(cx), round(cy)))
def frame(j, pgs, an, row, i):
    e = j["anims"][an][row][i]
    return (None, e) if e[3] == 0 else (pgs[e[0]].crop((e[1], e[2], e[1] + e[3], e[2] + e[4])), e)
def draw(d, s, an, row, i, k, cv, ox0, oy0, newscale, wand_d):
    """k = factor old px -> compare px; head art 4.5 so its px -> body px * (body_art/4.5)"""
    ba = 1.5 if k == 2 else 3.0; ctr = (192 // 2 if k == 2 else 192) # frame centre px (F/2)
    F = 96 * 2 if False else None
    parts = []
    jb, pb = load(d, f"meshy_{s}_body_h3"); ja, pa = load(d, f"meshy_{s}_arms"); jc, pc = load(d, f"meshy_{s}_plate_chest")
    jw, pw = load(wand_d[0], wand_d[1])
    bodyF = int(round(128 * ba))
    cx, cy = ox0 + bodyF // 2 * k / (k if False else 1), 0
    anchor = (bodyF // 2, bodyF - int(round(30 * ba)))
    hd = jb["head"][an][row][i]; behind = hd[4]
    jh, ph = load(OLD, f"meshy_{s}_head3_bald")
    he = jh["anims"]["p%d" % hd[3]][hd[2]][0]
    himg = ph[0].crop((he[1], he[2], he[1] + he[3], he[2] + he[4]))
    hk = ba / 4.5 * k           # head sheet px -> compare px (compare px = body px * k)
    def pl(img, e):
        paste(cv, img, ox0 + (anchor[0] + e[5]) * k, oy0 + (anchor[1] + e[6]) * k, k)
    def plh():
        himg2 = himg.resize((max(1, round(himg.width * hk)), max(1, round(himg.height * hk))), Image.LANCZOS)
        cv.alpha_composite(himg2, (round(ox0 + (anchor[0] + hd[0]) * k + he[5] * hk), round(oy0 + (anchor[1] + hd[1]) * k + he[6] * hk)))
    if behind: plh()
    for j, p in ((jb, pb), (ja, pa), (jc, pc)):
        im, e = frame(j, p, an, row, i)
        if im is not None: pl(im, e)
    if not behind: plh()
    im, e = frame(jw, pw, an, row, i)
    if im is not None: pl(im, e)
for s in "fm":
    W, H, cols = 360, 400, list(ROWS)
    out = Image.new("RGBA", (W * 3, H * 2 + 20), (92, 98, 88, 255))
    for ci, an in enumerate(cols):
        row, i = ROWS[an]
        for ri, (d, k, wd) in enumerate(((OLD, 2, (OLD, f"meshy_{s}_wand")), (NEW + "/" + s, 1, (NEW + "/" + s, "meshy_wand")))):
            cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            # frame centre at x, feet (anchor) at y 300 in compare px
            bodyF = 192 if k == 2 else 384
            ox0 = W / 2 - (bodyF // 2) * k; oy0 = 300 - (bodyF - (45 if k == 2 else 90)) * k
            draw(d if k == 2 else NEW + "/" + s, s, an, row, i, k, cv, ox0, oy0, None, wd)
            out.alpha_composite(cv, (ci * W, ri * (H + 20)))
    out.convert("RGB").save(f"{NEW}/compare_{s}.png"); print("saved", s)
# zoom detail (stance torso, left old / right 2x), 4x
for s in "fm":
    im = Image.open(f"{NEW}/compare_{s}.png"); box = (110, 85, 250, 235); bt = (110, 85 + 420, 250, 235 + 420)
    a, b = im.crop(box).resize((560, 600), Image.LANCZOS), im.crop(bt).resize((560, 600), Image.LANCZOS)
    z = Image.new("RGB", (1130, 600), (255, 255, 255)); z.paste(a, (0, 0)); z.paste(b, (570, 0)); z.save(f"{NEW}/compare_{s}_zoom.png")
