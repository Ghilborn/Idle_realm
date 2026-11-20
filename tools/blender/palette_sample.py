"""Sample per-district palettes from reference images (run with Blender's Python for numpy).

blender -b --python tools/blender/palette_sample.py -- <dir of downscaled ref PNGs> <out raw json>

Each slot is a colour-class mask (hue/sat/value) applied over the listed refs; the masked pixels
are split into luminance terciles and the median of each is taken (lit, mid, shade).
The result is raw: slots with no mask are judged by hand and the shade tones are lifted in the
final docs/art/style_v2_palette.json (see that file's _notes).
"""
import sys, json, colorsys
import numpy as np
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]

_cache = {}
def load(name):
    if name not in _cache:
        im = bpy.data.images.load(f"{src}/{name}.png")
        w, h = im.size
        a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
        a = np.clip(a, 0, 1) ** (1 / 2.2) if False else a  # pixels are already display-referred enough
        _cache[name] = a
    return _cache[name]

def hsv(a):
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn + 1e-9
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0)
    return h, s, mx

MASKS = {  # name: (hue lo, hue hi, sat lo, sat hi, val lo, val hi)
    "red_tile":  (0, 22, .45, 1, .35, 1),
    "slate":     (190, 260, .05, .5, .10, .55),
    "plaster":   (20, 60, 0, .30, .62, 1),
    "timber":    (12, 35, .35, .85, .12, .45),
    "stone":     (0, 360, 0, .14, .30, .72),
    "thatch":    (36, 52, .55, 1, .65, 1),
    "foliage":   (70, 150, .25, 1, .12, .7),
    "glow":      (25, 50, .5, 1, .9, 1),
    "fire":      (10, 32, .8, 1, .85, 1),
    "magic":     (260, 300, .35, 1, .5, 1),
    "path":      (15, 35, .25, .6, .45, .85),
    "cobble":    (0, 360, 0, .2, .35, .75),
    "water":     (170, 215, .3, 1, .4, 1),
}

def sample(mask, refs, box=(0, 0, 1, 1)):
    px = []
    for r in refs:
        a = load(r)
        h_, w_ = a.shape[:2]
        y0, y1, x0, x1 = int(box[1] * h_), int(box[3] * h_), int(box[0] * w_), int(box[2] * w_)
        c = a[y0:y1, x0:x1].reshape(-1, 3)
        hh, ss, vv = hsv(c)
        lo = MASKS[mask]
        m = (hh >= lo[0]) & (hh <= lo[1]) & (ss >= lo[2]) & (ss <= lo[3]) & (vv >= lo[4]) & (vv <= lo[5])
        px.append(c[m])
    px = np.concatenate(px)
    if len(px) < 30:
        return None
    lum = px @ np.array([.3, .59, .11])
    o = np.argsort(lum)
    t = len(px) // 3
    res = [np.median(px[o[i * t:(i + 1) * t]], 0) for i in (2, 1, 0)]  # lit, mid, shade
    return ["#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c) for c in res]

R = {
    "common": ["building_style_-_Nonsquare_example_3", "building_style_-_Nonsquare_example", "building_style_E", "Blacksmith_Example_3", "Blacksmith_Example_5"],
    "wealthy": ["Building_Style_B", "Building_Style_C", "Building_Style_D", "Garden_District"],
    "slums": ["Blacksmith_Example_1", "Blacksmith_Example_2", "building_style_E"],
    "castle": ["Castle_Example", "Castle_Example_2", "Castle_Example_3", "Temple_Example"],
    "village": ["farm_example", "farm_example_2", "Stables_example"],
    "shared": ["Blacksmith_Example_1", "Blacksmith_Example_2", "Alchemist_example", "Alchemist_example_2", "Building_Style_B", "Garden_District", "farm_example", "Castle_Example"],
}
SLOTS = {
    "common": {"roof": "red_tile", "wall": "plaster", "timber": "timber", "plinth": "stone"},
    "wealthy": {"roof": "slate", "wall": "plaster", "timber": "timber", "plinth": "stone", "garden_path": "stone"},
    "slums": {"roof": "timber", "wall": "stone", "timber": "timber", "plinth": "stone"},
    "castle": {"roof": "red_tile", "wall": "stone", "plinth": "stone"},
    "village": {"roof": "red_tile", "thatch": "thatch", "wall": "plaster", "timber": "timber", "path": "path", "wheat": "thatch"},
    "shared": {"glow": "glow", "fire": "fire", "magic": "magic", "foliage": "foliage", "cobble": "cobble", "water": "water"},
}
res = {d: {s: sample(m, R[d]) for s, m in sl.items()} for d, sl in SLOTS.items()}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
