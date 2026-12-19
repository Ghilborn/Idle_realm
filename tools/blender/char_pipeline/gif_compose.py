"""Clipping GIFs: female | male side by side, clip name and the depth of any clipping on each frame (red when > 6 mm).

python tools/blender/char_pipeline/gif_compose.py <item> [...]   ->  items/working/preview/clip_<item>.gif
"""
import json, os, sys
from PIL import Image, ImageDraw

ROOT = "A:/IdleRealm/art_src/characters/items/working/preview"
TOL = 0.006
for item in sys.argv[1:]:
    d = f"{ROOT}/_gif/{item}"
    logs = {s: json.load(open(f"{d}/{s}.json")) for s in ("female", "male")}
    n = min(len(logs["female"]), len(logs["male"]))
    frames = []
    for i in range(n):
        ims = [Image.open(f"{d}/{s}_{i:03d}.png").convert("RGB") for s in ("female", "male")]
        w, h = ims[0].size
        out = Image.new("RGB", (w * 2 + 6, h + 34), (30, 34, 42))
        dr = ImageDraw.Draw(out)
        for j, (s, im) in enumerate(zip(("female", "male"), ims)):
            x = j * (w + 6); out.paste(im, (x, 34))
            r = logs[s][i]; bad = r["deep"] > TOL
            if bad:
                dr.rectangle([x, 34, x + w - 1, 34 + h - 1], outline=(230, 40, 40), width=5)
            dr.text((x + 6, 4), f"{s}  {r['clip']} f{r['frame']}", fill=(235, 225, 160))
            dr.text((x + 6, 18), f"CLIPS {r['deep'] * 100:.1f} cm" if bad else "clear", fill=(255, 90, 90) if bad else (150, 220, 150))
        frames.append(out)
    p = f"{ROOT}/clip_{item}.gif"
    frames[0].save(p, save_all=True, append_images=frames[1:], duration=110, loop=0, optimize=True)
    print("GIF", p, n, "frames")
