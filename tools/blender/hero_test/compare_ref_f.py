"""Reference vs result board: the clothes glb's own renders (front, back) next to the dressed body (front, back), plus 2x crops of the forearms/hands
and the sleeve end/shoulder. blender -b --python tools/blender/hero_test/compare_ref.py -- <dressed prefix e.g. wrap5> <out name e.g. ref_wrap5>"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL)); sys.path[:0] = [BL]
import numpy as np, common as C
pre, out = sys.argv[sys.argv.index("--") + 1:][:2]
D = os.path.join(REPO, "build", "mockups", "hero_test"); L = lambda n: C.load_rgba(os.path.join(D, n))
def fit(a, h, w):                       # nearest resize to h x w
    yi = (np.arange(h) * a.shape[0] / h).astype(int); xi = (np.arange(w) * a.shape[1] / w).astype(int); return a[yi][:, xi]
bg = np.array([0.105, 0.118, 0.132, 1.0], np.float32)
def cell(a, h=640, w=480):
    o = np.zeros((h, w, 4), np.float32); o[:] = bg; s = min(h / a.shape[0], w / a.shape[1]); r = fit(a, int(a.shape[0] * s), int(a.shape[1] * s))
    y0 = (h - r.shape[0]) // 2; x0 = (w - r.shape[1]) // 2; al = r[..., 3:4]; o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] = r[..., :3] * al + o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] * (1 - al); return o
def crop(a, y0, y1, x0, x1, z=2):       # crop then 2x nearest, onto the 640x480 cell
    c = a[y0:y1, x0:x1]; return cell(fit(c, c.shape[0] * z, c.shape[1] * z))
FT = os.path.join(REPO, "build", "mockups", "female_test"); ref_f, ref_b = C.load_rgba(os.path.join(FT, "clothes_front.png")), C.load_rgba(os.path.join(FT, "clothes_back.png")); df, db, di = L(f"{pre}_front.png"), L(f"{pre}_back.png"), L(f"{pre}_iso.png")
# dressed views are 480x480 with the body centred; figure spans y 40..440
row1 = np.concatenate([cell(ref_f), cell(df), cell(ref_b), cell(db)], 1)
# crops: reference bracers (left of the glb front view at about x 30..150, y 350..450) vs dressed hands/forearms (front view, x 140..340, y 200..300)
row2 = np.concatenate([crop(df, 25, 125, 190, 290, 4), crop(df, 180, 300, 150, 340, 3), crop(db, 25, 125, 190, 290, 4), crop(di, 25, 125, 190, 290, 4)], 1)
C.save_rgba(np.concatenate([row1, row2], 0), os.path.join(D, f"{out}.png"))
