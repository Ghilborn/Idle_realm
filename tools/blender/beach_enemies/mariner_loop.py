"""One iteration: build the v2 mariner, compare its front/side/back silhouettes with the reference masks on the 1/168 grid.
Run: A:/Tools/blender/5.3/python/bin/python.exe tools/blender/beach_enemies/mariner_loop.py [tag]
Writes build/mockups/mariner_grid/iter_<tag>.ppm (red = model only, blue = reference only, grey = both) and prints IoU."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE)
sys.path.insert(0, BL); sys.path.insert(0, HERE)
REPO = os.path.dirname(os.path.dirname(BL)); G = os.path.join(REPO, "build", "mockups", "mariner_grid")
M = __import__(os.environ.get("MARINER_MODULE", "build_mariner_v2"))

PXV = 580.0 / 302.4; FEET = 710; CENT = dict(front=207, side=480, back=725)
masks = np.load(os.path.join(G, "masks.npz"))


def target(view, xs, zs):
    """reference mask sampled per voxel (block average > 0.4). xs: voxel coords along the screen's horizontal axis."""
    mk = masks[view]
    out = np.zeros((len(xs), len(zs)), bool)
    for i, xv in enumerate(xs):
        c = CENT[view] + (xv if view != "back" else -xv) * PXV
        c0, c1 = int(round(c - PXV / 2)), int(round(c + PXV / 2))
        for j, zv in enumerate(zs):
            r = FEET - zv * PXV
            r0, r1 = int(round(r - PXV / 2)), int(round(r + PXV / 2))
            if r0 < 0 or c0 < 0 or r1 > 1200 or c1 > 896:
                continue
            out[i, j] = mk[r0:r1 + 1, c0:c1 + 1].mean() > 0.4
    return out


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "x"
    t = time.time(); cv = M.build_canvas(); print(f"build {time.time()-t:.1f}s solid={int(cv.occ.sum())}")
    zs = cv.zs - 0.0; zi = np.arange(cv.nz)
    body = cv.occ & (cv.part != M.PID["anchor"])      # the anchor appears only in the reference front view
    sil = dict(front=cv.occ.any(1), side=body.any(0), back=body.any(1)[::-1])
    axes = dict(front=cv.xs, side=cv.ys, back=cv.xs[::-1])
    imgs = []; tot = {}
    for v in ("front", "side", "back"):
        ax = axes[v]
        tg = target(v, ax if v != "back" else ax, cv.zs)
        if v == "back":
            tg = target("back", cv.xs[::-1] * -1 * -1, cv.zs)  # axis already mirrored: x values descending
        md = sil[v]
        # for back, md is mirrored so that column index follows ax order (descending x); target uses -x internally
        both = md & tg; uni = md | tg
        bands = [(0, 60), (60, 150), (150, 240), (240, 306)]
        s = f"{v:5s} IoU {both.sum()/uni.sum():.3f} |"
        for a, b in bands:
            sel = slice(a, b)
            s += f" {a}-{b}: {both[:, sel].sum()/max(1,uni[:, sel].sum()):.2f}"
        print(s); tot[v] = both.sum() / uni.sum()
        im = np.zeros(md.shape + (3,), np.uint8)
        im[both] = (150, 150, 150); im[md & ~tg] = (235, 60, 60); im[tg & ~md] = (60, 110, 255)
        im = im.transpose(1, 0, 2)[::-1]
        imgs.append(np.kron(im, np.ones((2, 2, 1), np.uint8)))
    H = max(i.shape[0] for i in imgs)
    row = np.concatenate([np.pad(i, ((0, H - i.shape[0]), (0, 6), (0, 0))) for i in imgs], axis=1)
    open(os.path.join(G, f"iter_{tag}.ppm"), "wb").write(b"P6\n%d %d\n255\n" % (row.shape[1], row.shape[0]) + row.tobytes())
    print("mean IoU %.3f" % (sum(tot.values()) / 3))
    return cv


if __name__ == "__main__":
    main()
