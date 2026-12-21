"""Review board for the female hero's outfit: the owner's garment sheet beside the dressed body, plus zoom crops of the
places the male body test's review loop found fault with (collar, rolled sleeve, belt line, boot top).
blender -b --python tools/blender/female_hero/compare_ref_f2.py -- <dressed prefix e.g. wrap_split> <out name e.g. board_r1>

The reference is the "(Split)" sheet's own render: its flat per-part ID colours are a segmentation mask, so this board can
only be judged on SILHOUETTE, FIT and where the folds and edges sit, never on colour or material (the garments carry no
colour of their own; the game dyes them). Writes build/mockups/female_hero/<out>.png"""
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


def cell(a, h=640, w=480):
    o = np.zeros((h, w, 4), np.float32); o[:] = bg
    s = min(h / a.shape[0], w / a.shape[1]); r = fit(a, int(a.shape[0] * s), int(a.shape[1] * s))
    y0 = (h - r.shape[0]) // 2; x0 = (w - r.shape[1]) // 2; al = r[..., 3:4]
    o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] = r[..., :3] * al + o[y0:y0 + r.shape[0], x0:x0 + r.shape[1], :3] * (1 - al)
    return o


def crop(a, y0, y1, x0, x1, z=3):
    c = a[y0:y1, x0:x1]
    return cell(fit(c, c.shape[0] * z, c.shape[1] * z))


ref = L("outfit_split_front.png")
df, db, ds, di = L(f"{pre}_front.png"), L(f"{pre}_back.png"), L(f"{pre}_side.png"), L(f"{pre}_iso.png")
# the dressed views are 480x480 with the figure spanning roughly y 40..450, x 180..300
row1 = np.concatenate([cell(ref), cell(df), cell(db), cell(ds)], 1)
row2 = np.concatenate([
    crop(df, 95, 165, 195, 290, 5),     # collar and shoulders
    crop(df, 185, 255, 170, 320, 4),    # rolled sleeve ends, bracers, belt line
    crop(df, 355, 450, 185, 300, 4),    # boot tops and feet
    crop(di, 95, 200, 180, 310, 4),     # chest and shoulder in three-quarter
], 1)
C.save_rgba(np.concatenate([row1, row2], 0), os.path.join(D, f"{out}.png"))
print("saved", os.path.join(D, f"{out}.png"))
