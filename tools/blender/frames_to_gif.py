"""Frames to an animated GIF (global 256-colour palette, looping): the in-game loop of the fountain.

    blender -b --python tools/blender/frames_to_gif.py -- <out.gif> <fps> <x0,y0,w,h> <frame.png> [<frame.png> ...]
"""
import os
import sys

import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def write_gif(path, frames, fps):
    """Animated GIF (global 256 colour palette by a few k-means rounds, LZW), looping forever."""
    h, w = frames[0].shape[:2]
    px = np.concatenate([f.reshape(-1, 3) for f in frames[::2]])
    rng = np.random.default_rng(3)
    smp = px[rng.choice(len(px), min(60000, len(px)), replace=False)]
    cent = smp[rng.choice(len(smp), 256, replace=False)].copy()
    for _ in range(8):
        d = ((smp[:, None, :] - cent[None]) ** 2).sum(2)
        ix = d.argmin(1)
        for q in range(256):
            sel = smp[ix == q]
            if len(sel):
                cent[q] = sel.mean(0)
    pal = np.clip(np.round(cent * 255), 0, 255).astype(np.uint8)
    cf = cent.astype(np.float32)

    g = (np.arange(32) + 0.5) / 32.0
    grid = np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3).astype(np.float32)
    lut = np.empty(len(grid), np.uint8)
    for i in range(0, len(grid), 4096):
        lut[i:i + 4096] = (((grid[i:i + 4096, None, :] - cf[None]) ** 2).sum(2)).argmin(1)

    def quant(f):
        q = np.clip((f.reshape(-1, 3) * 32).astype(np.int32), 0, 31)
        return lut[(q[:, 0] * 32 + q[:, 1]) * 32 + q[:, 2]]

    def lzw(idx):
        mn = 8
        clear, eoi = 1 << mn, (1 << mn) + 1
        table = {bytes([i]): i for i in range(clear)}
        nxt, size = eoi + 1, mn + 1
        bits, nb, out = 0, 0, bytearray()

        def emit(code):
            nonlocal bits, nb
            bits |= code << nb
            nb += size
            while nb >= 8:
                out.append(bits & 255)
                bits >>= 8
                nb -= 8
        emit(clear)
        cur = b""
        for b in idx.tobytes():
            nw = cur + bytes([b])
            if nw in table:
                cur = nw
            else:
                emit(table[cur])
                table[nw] = nxt
                nxt += 1
                if nxt > (1 << size) and size < 12:
                    size += 1
                if nxt >= 4095:
                    emit(clear)
                    table = {bytes([i]): i for i in range(clear)}
                    nxt, size = eoi + 1, mn + 1
                cur = bytes([b])
        emit(table[cur])
        emit(eoi)
        if nb:
            out.append(bits & 255)
        return bytes(out)
    o = bytearray(b"GIF89a")
    o += w.to_bytes(2, "little") + h.to_bytes(2, "little") + bytes([0xF7, 0, 0]) + pal.tobytes()
    o += b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00"
    delay = int(round(100.0 / fps))
    for f in frames:
        o += b"\x21\xF9\x04\x04" + delay.to_bytes(2, "little") + b"\x00\x00"
        o += b"\x2C\x00\x00\x00\x00" + w.to_bytes(2, "little") + h.to_bytes(2, "little") + b"\x00\x08"
        data = lzw(quant(f))
        for i in range(0, len(data), 255):
            blk = data[i:i + 255]
            o += bytes([len(blk)]) + blk
        o += b"\x00"
    o += b"\x3B"
    open(path, "wb").write(bytes(o))


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    out, fps = a[0], float(a[1])
    x0, y0, w, h = (int(v) for v in a[2].split(","))
    frames = [C.load_rgba(p)[y0:y0 + h, x0:x0 + w, :3].copy() for p in a[3:]]
    write_gif(out, frames, fps)
    print("saved", out, len(frames))


main()
