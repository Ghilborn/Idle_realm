"""Review board for the dressed female hero: full views plus close crops of the places under review.
blender -b --python tools/blender/female_hero/board_fit.py -- <dressed prefix e.g. dressed_fm> <out name e.g. iter_i01_board>

Row 1  front, side, back, three-quarter of the whole figure
Row 2  BELT close (front, side)  and  BOOTS close (front, side)
Row 3  shoulders and collar, waist and hem, knee and boot top, three-quarter torso

Judge silhouette, layering and fit. The garment colours are placeholders the game dyes per character, so colour,
material and lighting are not under review."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
sys.path[:0] = [BL]
import numpy as np, common as C

pre, out = sys.argv[sys.argv.index("--") + 1:][:2]
D = os.path.join(REPO, "build", "mockups", "female_hero")
L = lambda n: C.load_rgba(os.path.join(D, n))
bg = np.array([0.105, 0.118, 0.132, 1.0], np.float32)


def fit(a, h, w):
    yi = (np.arange(h) * a.shape[0] / h).astype(int); xi = (np.arange(w) * a.shape[1] / w).astype(int)
    return a[yi][:, xi]


def cell(a, h=560, w=420):
    o = np.zeros((h, w, 4), np.float32); o[:] = bg
    s = min(h / a.shape[0], w / a.shape[1]); r = fit(a, max(1, int(a.shape[0] * s)), max(1, int(a.shape[1] * s)))
    y0 = (h - r.shape[0]) // 2; x0 = (w - r.shape[1]) // 2; al = r[..., 3:4]
    o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] = r[..., :3] * al + o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] * (1 - al)
    return o


def crop(a, y0, y1, x0, x1, z=4):
    c = a[y0:y1, x0:x1]
    return cell(fit(c, c.shape[0] * z, c.shape[1] * z))


f, s_, b, i = L(f"{pre}_front.png"), L(f"{pre}_side.png"), L(f"{pre}_back.png"), L(f"{pre}_iso.png")
row1 = np.concatenate([cell(f), cell(s_), cell(b), cell(i)], 1)
row2 = np.concatenate([crop(f, 195, 265, 165, 325, 4), crop(s_, 195, 265, 165, 325, 4),
                       crop(f, 300, 450, 180, 310, 3), crop(s_, 300, 450, 180, 310, 3)], 1)
row3 = np.concatenate([crop(f, 95, 175, 185, 305, 4), crop(f, 215, 290, 175, 315, 4),
                       crop(b, 290, 400, 180, 310, 3), crop(i, 120, 260, 175, 320, 3)], 1)
C.save_rgba(np.concatenate([row1, row2, row3], 0), os.path.join(D, f"{out}.png"))
print("saved", os.path.join(D, f"{out}.png"))
