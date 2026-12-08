"""Composite render_mariner_layers.py frames (body + weapon, as the game stacks them) into GIFs and a sheet, and
estimate the size of each layer (frames trimmed to their pixels, lossy WebP like the game's character sheets).
python layer_preview.py <tag> <weapon> [anims=stance,run,stab,die] [view=iso] [scale=0.45]"""
import io, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "build", "mockups", "mariner_grid")
tag, weapon = sys.argv[1], sys.argv[2]
kw = dict(a.split("=") for a in sys.argv[3:])
DEF = {"anchor": "stance,run,swing,die", "harpoon": "stance,run,throw,die"}
anims = kw.get("anims", DEF[weapon]).split(","); view = kw.get("view", "iso"); sc = float(kw.get("scale", "0.45"))
btag = kw.get("btag", tag)  # tag of the body frames, when they came from another run
MS = dict(stance=220, run=110, swing=160, stab=150, throw=150, die=200); HOLD = dict(swing=2, stab=2, throw=2, die=4)
BG = (38, 40, 46, 255)


def frame(kind, t, an, f):
    p = os.path.join(OUT, f"lay_{t}_{kind}_{an}_{view}_{f}.png")
    return Image.open(p).convert("RGBA") if os.path.exists(p) else None


def webp_bytes(im):
    bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    if not bb: return 0
    buf = io.BytesIO(); im.crop(bb).save(buf, "WEBP", quality=80); return buf.tell()


rows = []; size = {"body": 0, weapon: 0}
for an in anims:
    out = []; f = 0
    while (b := frame("body", btag, an, f)) is not None:
        w = frame(weapon, tag, an, f)
        im = Image.new("RGBA", b.size, BG); im.alpha_composite(b)
        if w is not None: im.alpha_composite(w); size[weapon] += webp_bytes(w)
        size["body"] += webp_bytes(b)
        out.append(im.convert("RGB").resize((int(b.width * sc), int(b.height * sc)), Image.LANCZOS)); f += 1
    if not out:
        print("no frames for", an); continue
    g = out + [out[-1]] * HOLD.get(an, 0)
    p = os.path.join(OUT, f"lay_{tag}_{weapon}_{an}.gif")
    g[0].save(p, save_all=True, append_images=g[1:], duration=MS.get(an, 150), loop=0); print("saved", p, len(out))
    rows.append(out)
w, h = rows[0][0].size; cols = max(len(r) for r in rows)
sheet = Image.new("RGB", (w * cols, h * len(rows)), BG[:3])
for r, fr in enumerate(rows):
    for c, im in enumerate(fr): sheet.paste(im, (c * w, r * h))
p = os.path.join(OUT, f"lay_{tag}_{weapon}_sheet.png"); sheet.save(p); print("saved", p)
print("one direction, WebP q80, trimmed: " + ", ".join(f"{k} {v/1024:.0f} KB" for k, v in size.items()))
