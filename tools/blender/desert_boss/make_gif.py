"""Pack <anim>_<view>_<i>.png frames (rig_wendigo_crouch.py sheet / anim) into one animated GIF, views side by side. No PIL
needed (Blender's python has no Pillow): own k-means palette and GIF LZW writer.
blender -b --python tools/blender/desert_boss/make_gif.py -- <frames dir> <n> <out.gif> [ms=100] [views=p34,side] [anim=run]"""
import bpy, sys, os, struct, numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; d, n, out = a[0], int(a[1]), a[2]
ms = int(a[3]) if len(a) > 3 else 100; views = (a[4] if len(a) > 4 else "p34,side").split(",")
anim = a[5] if len(a) > 5 else "run"
frames = []
for i in range(n):
    row = []
    for v in views:
        im = bpy.data.images.load(os.path.join(d, f"{anim}_{v}_{i}.png")); w, h = im.size
        row.append(np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3])
    frames.append(np.concatenate(row, 1))
H, W, _ = frames[0].shape
srgb = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
fr8 = [srgb(f) for f in frames]
rng = np.random.default_rng(1)
sample = np.concatenate([f.reshape(-1, 3)[rng.integers(0, H * W, 30000)] for f in fr8]).astype(np.float32)
cent = sample[rng.choice(len(sample), 256, replace=False)]
for _ in range(10):
    dist = ((sample[:, None, :] - cent[None]) ** 2).sum(-1); lab = dist.argmin(1)
    for k in range(256):
        m = lab == k
        if m.any(): cent[k] = sample[m].mean(0)
pal = np.clip(np.rint(cent), 0, 255).astype(np.uint8)
def quant(f):
    flat = f.reshape(-1, 3).astype(np.float32); res = np.empty(len(flat), np.uint8)
    for s in range(0, len(flat), 40000):
        c = flat[s:s + 40000]; res[s:s + 40000] = ((c[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
    return res
def lzw(idx, mcs=8):
    clear = 1 << mcs; eoi = clear + 1; table = {bytes([i]): i for i in range(clear)}; nxt = eoi + 1; bits = mcs + 1
    buf = 0; nb = 0; outb = bytearray()
    def emit(code):
        nonlocal buf, nb
        buf |= code << nb; nb += bits
        while nb >= 8: outb.append(buf & 255); buf >>= 8; nb -= 8
    emit(clear); w = b""
    for p in idx.tobytes():
        wc = w + bytes([p])
        if wc in table: w = wc; continue
        emit(table[w]); table[wc] = nxt; nxt += 1
        if nxt > (1 << bits) and bits < 12: bits += 1
        if nxt >= 4096: emit(clear); table = {bytes([i]): i for i in range(clear)}; nxt = eoi + 1; bits = mcs + 1
        w = bytes([p])
    emit(table[w]); emit(eoi)
    if nb: outb.append(buf & 255)
    return bytes(outb)
with open(out, "wb") as f:
    f.write(b"GIF89a" + struct.pack("<HHBBB", W, H, 0xF7, 0, 0) + pal.tobytes())
    f.write(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")
    for i, fr in enumerate(fr8):
        f.write(b"\x21\xF9\x04" + struct.pack("<BHB", 0, ms // 10, 0) + b"\x00")
        f.write(b"\x2C" + struct.pack("<HHHHB", 0, 0, W, H, 0) + b"\x08")
        data = lzw(quant(fr))
        for s in range(0, len(data), 255): chunk = data[s:s + 255]; f.write(bytes([len(chunk)]) + chunk)
        f.write(b"\x00"); print("gif frame", i, flush=True)
    f.write(b"\x3B")
print("saved", out, os.path.getsize(out) // 1024, "KB")
