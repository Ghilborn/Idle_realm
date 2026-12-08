"""1-voxel-grid close-up: reference crop | model crop, same scale, a line on every voxel (bright every 5, strong every 10).
usage: gridcmp.py <view front|side|back> <x0> <x1> <z0> <z1> <name> [S=6]
Step 1 (blender python): model colours -> .rgb ; step 2 (system python + PIL): compose. Run via gridcmp.sh."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL))
G = os.path.join(REPO, "build", "mockups", "mariner_grid")
CEN = dict(front=207, side=480, back=725); PXV = 580.0 / 302.4; FEET = 710


def model_part():
    import numpy as np
    sys.path.insert(0, BL); sys.path.insert(0, HERE)
    import build_mariner_v2 as M
    view, x0, x1, z0, z1, name = sys.argv[2], *map(int, sys.argv[3:7]), sys.argv[7]
    cv = M.build_canvas()
    xs = np.arange(x0, x1); zs = np.arange(z0, z1)
    ix = np.clip(np.round(xs - cv.x0).astype(int), 0, cv.nx - 1); iz = np.clip(np.round(zs - cv.z0).astype(int), 0, cv.nz - 1)
    ys_i = np.arange(cv.ny)
    out = np.zeros((len(zs), len(xs), 3), np.uint8)
    out[:] = (30, 34, 46)
    for a, xi in enumerate(ix):
        for b, zi in enumerate(iz):
            if view == "front":
                col = cv.occ[xi, :, zi]; idx = np.where(col)[0]; pick = idx[0] if len(idx) else None; sl = (xi, pick, zi)
            elif view == "back":
                col = cv.occ[xi, :, zi]; idx = np.where(col)[0]; pick = idx[-1] if len(idx) else None; sl = (xi, pick, zi)
            if pick is None:
                continue
            c = np.clip(cv.rgb[sl], 0, 1) ** (1 / 2.2)
            dep = (pick if view == "front" else cv.ny - pick) / cv.ny
            out[len(zs) - 1 - b, a if view == "front" else len(xs) - 1 - a] = np.clip(c * (1.12 - 0.5 * dep) * 255, 0, 255)
    open(os.path.join(G, f"gc_{name}.ppm"), "wb").write(b"P6\n%d %d\n255\n" % (out.shape[1], out.shape[0]) + out.tobytes())


def compose():
    from PIL import Image, ImageDraw
    view, x0, x1, z0, z1, name = sys.argv[2], *map(int, sys.argv[3:7]), sys.argv[7]
    S = int(sys.argv[8]) if len(sys.argv) > 8 else 6
    W, H = (x1 - x0) * S, (z1 - z0) * S
    ref = Image.open(os.path.join(G, "ref.ppm")).convert("RGB")
    cx = CEN[view]
    if view == "back":
        xa, xb = -x1, -x0
    else:
        xa, xb = x0, x1
    box = (cx + xa * PXV, FEET - z1 * PXV, cx + xb * PXV, FEET - z0 * PXV)
    r = ref.crop(tuple(int(round(v)) for v in box)).resize((W, H), Image.BICUBIC)
    m = Image.open(os.path.join(G, f"gc_{name}.ppm")).convert("RGB").resize((W, H), Image.NEAREST)
    for im in (r, m):
        d = ImageDraw.Draw(im, "RGBA")
        for k in range(x0, x1 + 1):
            px = (k - x0) * S
            d.line([(px, 0), (px, H)], fill=(255, 255, 0, 150) if k % 10 == 0 else ((0, 255, 255, 90) if k % 5 == 0 else (255, 255, 255, 28)))
            if k % 10 == 0 and k < x1: d.text((px + 2, 1), f"x{k}", fill=(255, 255, 0, 255))
        for k in range(z0, z1 + 1):
            py = H - (k - z0) * S
            d.line([(0, py), (W, py)], fill=(255, 255, 0, 150) if k % 10 == 0 else ((0, 255, 255, 90) if k % 5 == 0 else (255, 255, 255, 28)))
            if k % 10 == 0: d.text((2, py - 11), f"z{k}", fill=(255, 255, 0, 255))
    o = Image.new("RGB", (W * 2 + 6, H), (0, 0, 0)); o.paste(r, (0, 0)); o.paste(m, (W + 6, 0))
    o.save(os.path.join(G, f"gc_{name}.png"))


if __name__ == "__main__":
    (model_part if sys.argv[1] == "model" else compose)()
