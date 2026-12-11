"""Contact sheets and GIFs from rigkit renders (system Python with Pillow, not Blender).

  python tools/blender/meshy_anim/make_gif.py <dir> sheet [view ...]      -> <dir>/sheet_<view>.png
  python tools/blender/meshy_anim/make_gif.py <dir> gif <out.gif> [view] [fps] [width]

Frames are the <view>_<frame>.png files rigkit.Rig.render writes (default view: front, fps 24, width 540).
"""
import glob, os, re, sys
from PIL import Image


def frames(d, view):
    fs = glob.glob(os.path.join(d, '%s_*.png' % view))
    return sorted(fs, key=lambda p: int(re.findall(r'_(\d+)\.png$', p)[0]))


def sheet(d, view, cols=5, scale=2 / 3):
    fs = frames(d, view)
    if not fs:
        return None
    ims = [Image.open(f).convert('RGB') for f in fs]
    w, h = int(ims[0].width * scale), int(ims[0].height * scale)
    rows = (len(ims) + cols - 1) // cols
    out = Image.new('RGB', (w * cols, h * rows))
    for i, im in enumerate(ims):
        out.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    p = os.path.join(d, 'sheet_%s.png' % view)
    out.save(p)
    return p


def gif(d, out, view='front', fps=24, width=540):
    fs = frames(d, view)
    ims = [Image.open(f).convert('RGB') for f in fs]
    h = round(ims[0].height * width / ims[0].width)
    ims = [im.resize((width, h), Image.LANCZOS) for im in ims]
    pal = max(ims, key=lambda im: len(im.getcolors(1 << 20) or [])).quantize(colors=255)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in ims]
    q[0].save(out, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0)
    return out, len(q)


if __name__ == '__main__':
    d, mode = sys.argv[1], sys.argv[2]
    if mode == 'sheet':
        for v in sys.argv[3:] or ['front', 'side']:
            print(sheet(d, v))
    else:
        out = sys.argv[3]
        view = sys.argv[4] if len(sys.argv) > 4 else 'front'
        fps = float(sys.argv[5]) if len(sys.argv) > 5 else 24
        width = int(sys.argv[6]) if len(sys.argv) > 6 else 540
        print(gif(d, out, view, fps, width))
