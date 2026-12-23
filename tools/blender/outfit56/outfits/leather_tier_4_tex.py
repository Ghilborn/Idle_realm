"""Sheets of leather_tier_4 (dragon hide):  blender -b --factory-startup --python-exit-code 1 --python .../leather_tier_4_tex.py -- <tex dir> <palette.json>"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import texkit as T
from texkit import *

COPPER = np.array([0.47, 0.315, 0.230])
LEA = np.array([0.215, 0.143, 0.113]); HID = np.array([0.215, 0.165, 0.138]); IRON = np.array([0.235, 0.205, 0.188]); OLIVE = np.array([0.165, 0.145, 0.115])


def tileN(d, name, base, seed, N=1024, grain=0.05, cloud=0.05, crease=0.25, worn=0.18, rough=0.66, metal=0.0, nrm=1.1):
    """one calm hide: fine pores, long soft creases, a few places rubbed toward copper"""
    big, mid, pore = fbm(N, N, 110, seed, 3), fbm(N, N, 28, seed + 1, 3), np.abs(noise(N, N, 2.0, seed + 2)); cr = np.exp(-(np.abs(noise(N, N, 40, seed + 3, 22)) / 0.05)) * sstep(0.2, 1.4, noise(N, N, 60, seed + 4)); w = sstep(0.9, 2.4, fbm(N, N, 46, seed + 5, 4)) * worn
    col = ramp(base * 0.4, base, np.minimum(base * 1.7, 1), cloud * 2 * big + grain * mid + 0.05 * (pore - 0.8) - crease * cr); col = lerp(col, COPPER * 0.85, w)
    write(d, name, col, normal_map(0.30 * np.minimum(pore, 1.5) + 0.3 * mid - 1.1 * cr, nrm), np.clip(1 - 0.4 * cr, 0.4, 1), np.clip(rough - 0.04 * mid + 0.12 * cr - 0.1 * w, 0.3, 0.95), np.full((N, N), metal))


def dscale(d):
    """4 x 2 cells, one scale each: u across (keel in the middle), v 0 at the worn tip, 1 under the scale above. Lower row pointed dragon scales, upper row round leather scales with a rolled rim"""
    c = 512; C, H, R = np.zeros((2 * c, 4 * c, 3)), np.zeros((2 * c, 4 * c)), np.zeros((2 * c, 4 * c)); y, x = np.mgrid[0:c, 0:c]; x = (x + 0.5) / c * 2 - 1; y = (y + 0.5) / c
    for r in range(2):
        for k in range(4):
            s = 700 + 20 * r + 5 * k; g, m, p = fbm(c, c, 60, s, 3), fbm(c, c, 16, s + 1, 3), np.abs(noise(c, c, 2.0, s + 2)); wob = 0.04 * noise(c, c, 40, s + 3); e = np.minimum((1 - np.abs(x)) * 1.0, y * 1.5) + wob; tone = [0.0, 0.10, -0.08, 0.05][k]; root = sstep(0.30, 0.90, y)
            if r == 0:
                keel = np.exp(-(x / 0.07) ** 2) * sstep(1.05, 0.2, y); vein = 0 * x; rim = sstep(0.15, 0.04, e); base = HID
                t = tone + 0.05 * g + 0.06 * m - 0.40 * vein - 0.95 * root + 0.22; w = np.clip(0.70 * rim + 0.50 * keel + 0.10 * sstep(0.6, 2, m), 0, 0.8); h = 0.9 * keel + 0.5 * sstep(0.0, 0.2, e) - 0.35 * vein + 0.08 * m
            else:
                rim = sstep(0.24, 0.20, e); gro = np.exp(-((e - 0.25) / 0.035) ** 2); keel = np.exp(-(x / 0.05) ** 2) * sstep(0.5, 0.2, y) * 0.3; base = LEA * 1.08; t = tone + 0.10 * g + 0.06 * m - 0.95 * gro - 0.90 * root + 0.20 * rim + 0.10; w = np.clip(0.60 * sstep(0.12, 0.02, e) + 0.25 * rim + 0.10 * sstep(0.6, 2, m), 0, 0.7); h = 0.8 * rim - 0.7 * gro + 0.5 * keel + 0.06 * m
            q = (slice(r * c, r * c + c), slice(k * c, k * c + c)); C[q] = lerp(ramp(base * 0.35, base, np.minimum(base * 1.7, 1), t), COPPER, w); H[q] = h * 8 + 0.4 * p; R[q] = np.clip(0.60 - 0.10 * w + 0.03 * m, 0.4, 0.9)
    write(d, "dscale", C, normal_map(gaussian_filter(H, 1.2), 1.3, False), np.ones_like(R), R, np.zeros_like(R))


def rag(d):
    """the torn skirt: u once round, v = height 0.62 .. 1.18; olive black, browner and worn toward the hem"""
    h, w = 1024, 2048; Y = (np.arange(h)[:, None] + 0.5) / h; g, m = fbm(h, w, 90, 760, 3), fbm(h, w, 22, 761, 3); th = np.sin(2 * np.pi * (np.arange(w)[None] + np.arange(h)[:, None]) / 7); low = sstep(0.60, 0.05, Y + 0.05 * g); fall = noise(h, w, 120, 762, 9)
    base = lerp(np.broadcast_to(OLIVE, (h, w, 3)), np.broadcast_to(np.array([0.245, 0.175, 0.130]), (h, w, 3)), 0.50 * low + 0.05 * np.clip(g, 0, 1.5)); col = base * (1 + 0.10 * g + 0.07 * m + 0.06 * fall + 0.05 * th)[..., None]; col = lerp(col, COPPER * 0.7, 0.35 * low * sstep(0.8, 2.2, m))
    write(d, "rag", np.clip(col, 0, 1), normal_map(0.4 * m + 0.10 * th + 1.2 * fall, 1.2), np.ones((h, w)), np.clip(0.80 + 0.03 * m, 0.6, 0.95), np.zeros((h, w)))


def horn(d):
    """v 0 root (dark, brown) .. 1 tip (ivory); streaks along it"""
    N = 512; v = (np.arange(N)[:, None] + 0.5) / N; s = noise(N, N, 90, 770, 5); f = noise(N, N, 60, 771, 1.2); k = v + 0.05 * s; a, b, c = np.array([0.20, 0.135, 0.095]), np.array([0.53, 0.415, 0.275]), np.array([0.80, 0.70, 0.52]); col = lerp(lerp(np.broadcast_to(a, (N, N, 3)), b, sstep(0.0, 0.34, k)), c, sstep(0.30, 0.95, k)); col = col * (1 + 0.10 * s + 0.05 * f)[..., None]
    write(d, "horn", np.clip(col, 0, 1), normal_map(0.6 * s + 0.2 * f, 1.0, False), np.ones((N, N)), np.clip(0.44 + 0.05 * f, 0.3, 0.7), np.zeros((N, N)))


def trim(d):
    """texkit's trim sheet with our own straps (dark, edges rubbed to copper, no stitching), smooth dark iron, and a rolled copper-worn leather edge in the "rope" row"""
    old = T.write

    def mine(d_, name, C, nrm, O, R, M):
        H = np.zeros((128, 2048)); Y = np.abs((np.arange(128) + 0.5) / 64 - 1)[:, None]
        for y0, sd, base in ((768, 780, LEA * 0.98), (256, 784, LEA * 1.05)):
            g, m = fbm(128, 2048, 30, sd, 3), fbm(128, 2048, 8, sd + 1, 3); q = slice(y0, y0 + 128)
            if y0 == 768:
                ed = sstep(0.70, 0.86, Y + 0.05 * m); gr = np.exp(-((Y - 0.66) / 0.05) ** 2); C[q] = lerp(ramp(base * 0.4, base, base * 1.7, 0.10 * g + 0.06 * m - 0.45 * gr), COPPER, 0.62 * ed); h = 0.5 * ed - 0.5 * gr + 0.06 * m; R[q] = 0.62
            else:
                C[q] = lerp(ramp(base * 0.4, base, base * 1.7, 0.12 * g + 0.08 * m), COPPER, np.clip(0.55 + 0.12 * g, 0, 0.8) * sstep(1.0, 0.3, Y)); h = 0.1 * m; R[q] = 0.56
            M[q] = 0; O[q] = 1; nrm[q] = normal_map(h * 6, 1.0)
        q = slice(896, 1024); g, m = fbm(128, 2048, 40, 790, 3), fbm(128, 2048, 10, 791, 3); C[q] = ramp(T.GOLD * 0.4, T.GOLD, T.GOLD * 1.6, 0.10 * g + 0.05 * m); nrm[q] = normal_map(0.2 * m, 1.0); R[q] = 0.40; M[q] = 0.9; O[q] = 1
        old(d_, name, C, nrm, O, R, M)
    T.write = mine; T.trim_sheet(d); T.write = old


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; out = a[0]; set_palette(json.load(open(a[1], encoding="utf-8"))); only = a[2:]
    jobs = {"trim": lambda: trim(out), "mail": lambda: T.mail(out), "fur": lambda: T.fur(out), "dscale": lambda: dscale(out), "rag": lambda: rag(out), "horn": lambda: horn(out),
            "dleather": lambda: tileN(out, "dleather", LEA, 700), "dhide": lambda: tileN(out, "dhide", HID * 0.80, 710, crease=0.4, worn=0.22), "dsoft": lambda: tileN(out, "dsoft", LEA * 0.86, 720, crease=0.35, worn=0.10, rough=0.70),
            "ocloth": lambda: tileN(out, "ocloth", OLIVE, 730, crease=0.12, worn=0.10, rough=0.74, cloud=0.04), "hplate": lambda: tileN(out, "hplate", IRON, 740, crease=0.25, worn=0.16, rough=0.46, metal=0.45, nrm=0.55)}
    for k, f in jobs.items():
        if not only or k in only:
            f()
    print("TEX PASS")
