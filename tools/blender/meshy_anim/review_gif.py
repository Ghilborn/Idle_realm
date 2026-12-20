"""Review GIFs and contact sheets for tool_work.py renders (system Python with Pillow).

  python tools/blender/meshy_anim/review_gif.py gif <frames dir> <out.gif> [fps]
      one GIF, the 3 views side by side (front | her right side | 45 deg behind from her left), every frame
  python tools/blender/meshy_anim/review_gif.py sheet <sex dir> <out.png> <anim,anim,...> [samples]
      one contact sheet per sex: per animation a row of front frames and a row of side frames (evenly sampled)
"""
import glob, os, re, sys
from PIL import Image, ImageDraw

VIEWS = ('front', 'side', 'back45')


def frames(d, view):
    fs = glob.glob(os.path.join(d, '%s_*.png' % view))
    return sorted(fs, key=lambda p: int(re.findall(r'_(\d+)\.png$', p)[0]))


def gif(d, out, fps=24.0, width=360):
    per = [frames(d, v) for v in VIEWS]
    n = min(len(p) for p in per)
    ims = []
    for i in range(n):
        parts = [Image.open(p[i]).convert('RGB') for p in per]
        h = round(parts[0].height * width / parts[0].width)
        im = Image.new('RGB', (width * len(parts), h))
        for j, pt in enumerate(parts):
            im.paste(pt.resize((width, h), Image.LANCZOS), (j * width, 0))
        ImageDraw.Draw(im).text((6, 4), "f%02d" % i, fill=(255, 255, 255))
        ims.append(im)
    pal = ims[0].quantize(colors=255)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(out, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0)
    return out, n


def sheet(sexdir, out, anims, samples=8, cell=150):
    rows = []
    for a in anims:
        for v in ('front', 'side'):
            fs = frames(os.path.join(sexdir, a), v)
            if not fs:
                continue
            idx = [round(i * (len(fs) - 1) / max(1, samples - 1)) for i in range(samples)]
            rows.append(("%s %s" % (a, v), [(i, fs[i]) for i in idx]))
    h0 = None
    W = 110 + samples * cell
    ims = []
    for label, cells in rows:
        im0 = Image.open(cells[0][1])
        h = round(im0.height * cell / im0.width)
        row = Image.new('RGB', (W, h), (40, 40, 44))
        dr = ImageDraw.Draw(row)
        dr.text((4, h // 2 - 6), label, fill=(255, 255, 255))
        for j, (fi, p) in enumerate(cells):
            row.paste(Image.open(p).convert('RGB').resize((cell, h), Image.LANCZOS), (110 + j * cell, 0))
            dr.text((112 + j * cell, 2), "f%02d" % fi, fill=(255, 255, 255))
        ims.append(row)
    out_im = Image.new('RGB', (W, sum(i.height for i in ims)))
    y = 0
    for i in ims:
        out_im.paste(i, (0, y)); y += i.height
    out_im.save(out)
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'gif':
        print(gif(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 24.0))
    else:
        print(sheet(sys.argv[2], sys.argv[3], sys.argv[4].split(','), int(sys.argv[5]) if len(sys.argv) > 5 else 8))
