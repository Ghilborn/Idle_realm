"""6x6 iso patches of the swamp ground kinds (torus phases as the game picks them: (x mod P, -y mod P)) at art resolution (128 px cells),
one picture per kind plus a mixed one, and (with reed tiles) a reed-over-moss patch.

    blender -b --python tools/blender/ground_v8_patch.py -- <v8 dir> <out dir> --art-scale=2.0
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

d, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
N = 6
K = 128


def low(kind, x, y):
    return C.load_rgba(os.path.join(d, f"v8_{kind}_{x % 3}_{(-y) % 3}.png"))


def reed(x, y, half, slot=0):
    return C.load_rgba(os.path.join(d, f"v8_reed_s{slot}_{x % 2}_{(-y) % 2}_{half}.png"))


def canvas():
    c = np.zeros(((2 * N) * K // 4 + K * 3, (2 * N) * K // 2 + K, 4), np.float32)
    c[..., :3] = (0.09, 0.11, 0.09)
    c[..., 3] = 1
    return c


def blit(c, t, x, y, lift=0):
    sx, sy = (x - y) * K // 2 + (N - 1) * K // 2, (x + y) * K // 4 + lift
    reg = c[sy:sy + t.shape[0], sx:sx + K]
    a = t[..., 3:4]
    reg[..., :3] = t[..., :3] * a + reg[..., :3] * (1 - a)


def cells():
    for s in range(2 * N - 1):
        for x in range(N):
            y = s - x
            if 0 <= y < N:
                yield x, y


def patch(name, pick):
    c = canvas()
    for x, y in cells():
        blit(c, low(pick(x, y), x, y), x, y, K * 2)
    C.save_rgba(c, os.path.join(out, name))


for kind in ("moss", "bog", "mud"):
    patch(f"patch_{kind}.png", lambda x, y, k=kind: k)
mix = {(0, 0): "moss", (1, 0): "moss", (2, 0): "bog", (0, 1): "mud", (1, 1): "bog"}
patch("patch_mixed.png", lambda x, y: ["moss", "moss", "bog", "mud", "mud", "moss"][(x // 2 + (y // 2) * 2) % 6])

if os.path.exists(os.path.join(d, "v8_reed_s0_0_0_back.png")):
    c = canvas()
    for x, y in cells():
        blit(c, low("moss" if (x + y) % 5 else "bog", x, y), x, y, K * 2)
    for x, y in cells():  # back halves, then front halves (reeds on the front two rows of cells)
        if y >= 3 or x in (1, 4):
            blit(c, reed(x, y, "back"), x, y, K * 2 - K)
            blit(c, reed(x, y, "front"), x, y, K * 2 - K)
    C.save_rgba(c, os.path.join(out, "patch_reed.png"))
print("patches", out, flush=True)
