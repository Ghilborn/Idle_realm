"""Shop signs: a labelled contact sheet of preview renders (plain Python with Pillow).

    python tools/blender/signs/sign_board.py <preview dir> <out.png> [--cols=4] [--only=a,b] [--scale=1] [--bg=#2b2b2b]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

LABELS = {"hospital": "healer (hospital)", "general_store": "general store", "warriors_guild": "warriors guild",
          "mages_guild": "mages guild", "rangers_guild": "rangers guild"}


def main():
    src, out = sys.argv[1], sys.argv[2]
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[3:] if a.startswith("--"))
    cols = int(o.get("cols", 4))
    scale = float(o.get("scale", 1))
    files = sorted(f for f in os.listdir(src) if f.startswith("sign_") and f.endswith(".png"))
    if o.get("only"):
        order = o["only"].split(",")
        files = [f"sign_{n}.png" for n in order if f"sign_{n}.png" in files]
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        order = ["bank", "warriors_guild", "mages_guild", "rangers_guild", "blacksmith", "carpenter", "bowyer", "tailor",
                 "weaver", "jeweler", "alchemist", "scribe", "baker", "butcher", "fishmonger", "tanner", "cooper",
                 "general_store", "provisioner", "hospital", "inn", "tavern", "stables"]
        files = [f"sign_{n}.png" for n in order if f"sign_{n}.png" in files] + \
                [f for f in files if f[5:-4] not in order]
    ims = [Image.open(os.path.join(src, f)).convert("RGBA") for f in files]
    if scale != 1:
        ims = [im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS) for im in ims]
    cw = max(im.width for im in ims) + 16
    ch = max(im.height for im in ims) + 40
    rows = (len(ims) + cols - 1) // cols
    bg = o.get("bg", "#2b2b2b")
    sheet = Image.new("RGBA", (cols * cw, rows * ch), bg)
    dr = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for i, (f, im) in enumerate(zip(files, ims)):
        x, y = (i % cols) * cw, (i // cols) * ch
        sheet.paste(im, (x + (cw - im.width) // 2, y + 8), im)
        name = f[5:-4]
        name = LABELS.get(name, name.replace("_", " "))
        dr.text((x + cw // 2, y + ch - 18), name, fill="#e8e2d0", font=font, anchor="mm")
    sheet.convert("RGB").save(out)
    print("saved", out, sheet.size)


if __name__ == "__main__":
    main()
