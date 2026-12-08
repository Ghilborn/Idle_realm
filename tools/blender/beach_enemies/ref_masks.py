"""Silhouette masks + pixel grid of the 3-view Drowned Mariner reference (Blender's python: numpy only).
Writes build/mockups/mariner_grid/masks.npz (front, side, back; 1200x896 bool) and mask_preview.ppm."""
import numpy as np, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
G = os.path.join(R, "build", "mockups", "mariner_grid")
VIEWS = dict(front=(0, 400), side=(400, 570), back=(570, 896))   # x ranges of each figure in the 896x1200 sheet


def load():
    d = open(os.path.join(G, "ref.ppm"), "rb").read(); i = d.index(b"255\n") + 4
    return np.frombuffer(d[i:], np.uint8).reshape(1200, 896, 3).astype(int)


def shift_max(m, n):
    o = m.copy()
    for dy in range(-n, n + 1):
        for dx in range(-n, n + 1):
            o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o


def main():
    a = load()
    bg = np.array([38, 44, 58])
    diff = np.abs(a - bg).sum(2)
    lum = a.sum(2)
    r, g, bl = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    warm = r >= bl - 6                                  # browns, tans, rust: never the navy backdrop
    bright = (lum > 330) & (diff > 70)                  # pale skin, glass, bone
    strong = diff > 120
    m = (warm & (diff > 18)) | bright | strong
    m[:, :, ] &= True
    m[740:] = False
    m[:100] = False
    er = ~shift_max(~m, 1)                              # open: drop specks
    m = shift_max(er, 1)
    # close small gaps only (no flood fill: the space between anchor and coat must stay empty)
    def close_axis(m, n, axis):
        d = m.copy()
        for k in range(1, n + 1):
            d |= np.roll(m, k, axis) | np.roll(m, -k, axis)
        e = d.copy()
        for k in range(1, n + 1):
            e &= np.roll(d, k, axis) & np.roll(d, -k, axis)
        return e | m
    m = close_axis(close_axis(m, 7, 1), 7, 0)
    m = close_axis(close_axis(m, 4, 1), 4, 0)
    m[740:] = False; m[:100] = False
    out = {}
    for k, (x0, x1) in VIEWS.items():
        mk = np.zeros_like(m); mk[:, x0:x1] = m[:, x0:x1]
        ys, xs = np.where(mk)
        print(k, "x", xs.min(), xs.max(), "y", ys.min(), ys.max(), "area", int(mk.sum()))
        out[k] = mk
    np.savez_compressed(os.path.join(G, "masks.npz"), **out)
    pv = (a * 0.35).astype(np.uint8)
    pv[m] = (a[m] * 0.4 + np.array([255, 0, 128]) * 0.6).astype(np.uint8)
    open(os.path.join(G, "mask_preview.ppm"), "wb").write(b"P6\n896 1200\n255\n" + pv.tobytes())


main()
