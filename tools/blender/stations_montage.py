"""Reference vs render board for the station art: python tools/blender/stations_montage.py <sheet_dir> <out.png> pid=ref [pid=ref ...]"""
import json, sys
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
js = json.load(open(f"{d}/stations.json")); sh = Image.open(f"{d}/stations.png").convert("RGBA")
import os
DUSK = os.environ.get("DUSK") == "1"
gj = json.load(open(f"{d}/stations_glow.json")); gsh = Image.open(f"{d}/stations_glow.png").convert("RGBA")
H = 620; rows = []
for a in sys.argv[3:]:
    pid, ref = a.split("=")
    x, y, w, h = js["pieces"][pid]["rect"]; im = sh.crop((x, y, x + w, y + h))
    if DUSK:
        from PIL import ImageChops
        pj, gp = js["pieces"][pid], gj["pieces"].get(pid + "_glow")
        pad = 260; canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (22, 22, 26, 255))
        mod = Image.new("RGB", im.size, (166, 170, 203)); rgb = ImageChops.multiply(im.convert("RGB"), mod)
        day = Image.merge("RGBA", (*rgb.split(), im.split()[3])); canvas.alpha_composite(day, (pad, pad))
        if gp:
            gx, gy, gw, gh = gp["rect"]; g = gsh.crop((gx, gy, gx + gw, gy + gh)).convert("RGBA")
            ox, oy = pad + pj["anchor"][0] - gp["anchor"][0], pad + pj["anchor"][1] - gp["anchor"][1]
            lay = Image.new("RGB", canvas.size, (0, 0, 0)); lay.paste(g.convert("RGB"), (ox, oy), g.split()[3])
            canvas = Image.merge("RGBA", (*ImageChops.add(canvas.convert("RGB"), lay).split(), canvas.split()[3]))
        im = canvas.crop(canvas.getbbox()) if False else canvas
    bg = Image.new("RGBA", im.size, (48, 46, 42, 255)); bg.alpha_composite(im)
    k = max(1, round(H / im.height * float(os.environ.get('ZOOM','1')))); b = bg.convert("RGB").resize((im.width * k, im.height * k), Image.NEAREST)
    r = Image.open(ref).convert("RGB"); r = r.resize((int(r.width * H / r.height), H))
    rows.append((r, b))
W = max(r.width + b.width + 20 for r, b in rows)
o = Image.new("RGB", (W, (H + 20) * len(rows)), (30, 30, 30))
for i, (r, b) in enumerate(rows):
    o.paste(r, (0, i * (H + 20))); o.paste(b, (r.width + 20, i * (H + 20)))
o.save(out); print(o.size)
