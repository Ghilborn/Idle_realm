"""Kit v3 Garden District remodel of the furniture sheet (the pieces InteriorView draws). Frames as kit v2: built
facing -Y (S), turned CCW for E, N, W; multi-cell pieces extend toward +X / +Y from the origin cell. Pieces not
remodelled here (loom, kiln, smelter, oven, cart, ...) still use the kit v2 builders, retinted by
kit3_props.restyle().
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import kit3_props as PR  # noqa: E402
from kit3_props import (m, planks, lathe, post, stone_mass, ball, beam_between, ring, barrel, crate, sack,  # noqa: E402
                        stall_piece)
from kit3_style import Vox, sub, put, erase, box, rot, hsh, GV  # noqa: E402

FAM = PR.FAM
CELLS = FAM.CELLS
SYMMETRIC = FAM.SYMMETRIC


def legs(S, x0, x1, y0, y1, h, r=0.034, name="woodd", inset=0.05):
    for x in (x0 + inset, x1 - inset):
        for y in (y0 + inset, y1 - inset):
            lathe(S, x, y, 0.0, h, lambda Z: r * (1.0 - 0.25 * np.clip(Z / h, 0, 1)) + 0.008 * (np.abs(Z - h * 0.82) < 0.02),
                  name, lambda s, rd, a: (hsh(np.floor(a * 2), 5) - 0.5) * 0.1, rmax=r + 0.012)


def table_top(S, x0, x1, y0, y1, h, name="wood", th=0.045, apron=True, run="x", seed=1):
    planks(S, x0, x1, y0, y1, h - th, h, name, run=run, pw=0.1, seed=seed, tone=0.02)
    box(S, x0 - 0.008, x1 + 0.008, y0 - 0.008, y1 + 0.008, h - 0.012, h, m(name), tone=0.06)
    if apron:
        planks(S, x0 + 0.03, x1 - 0.03, y0 + 0.03, y1 - 0.03, h - th - 0.07, h - th, "woodd", run="x", pw=0.07, seed=seed + 1)
    legs(S, x0, x1, y0, y1, h - th)


def flame(S, cx, cy, z0, r, h, seed=0):
    s = sub(S, cx - r, cx + r, cy - r, cy + r, z0, z0 + h)
    f = (s.Z - z0) / h
    rad = np.hypot(s.X - cx, s.Y - cy)
    put(S, s, rad <= r * (1 - f) ** 0.8, np.where(f < 0.35, m("lamp"), m("fire")), 0.0, glow=True, noise=0.05)


def coals(S, x0, x1, y0, y1, z, h=0.03):
    s = sub(S, x0, x1, y0, y1, z, z + h)
    hot = hsh(np.floor(s.X / 0.025), np.floor(s.Y / 0.025), 5) > 0.45
    put(S, s, True, np.where(hot, m("ember"), m("coal")), 0.0, glow=hot, noise=0.1)


def candle(S, x, y, z0, h=0.12, lit=True):
    lathe(S, x, y, z0, z0 + h, lambda Z: 0.014, "cream", 0.0, rmax=0.02)
    if lit:
        flame(S, x, y, z0 + h, 0.012, 0.045)


# --- builders ------------------------------------------------------------------------------------------------
def F_table(S):
    table_top(S, -0.42, 1.42, -0.32, 0.32, 0.76, seed=2)
    for x in (0.0, 1.0):                                    # stretchers between the leg pairs
        box(S, x - 0.012 + (-0.37 if x == 0.0 else 0.37), x + 0.012 + (-0.37 if x == 0.0 else 0.37), -0.24, 0.24, 0.22, 0.25, m("woodd"), tone=0.0)
    lathe(S, 0.0, 0.0, 0.76, 0.86, lambda Z: 0.04 + 0.04 * np.sin(np.clip((Z - 0.76) / 0.1, 0, 1) * math.pi * 0.9), "pot",
          lambda s, r, a: (hsh(np.floor(a * 2), 3) - 0.5) * 0.1)
    box(S, 0.04, 0.075, 0.0, 0.015, 0.8, 0.84, m("pot"), tone=0.0)
    ball(S, 0.6, 0.05, 0.795, 0.14, 0.085, 0.045, "ochre", seed=2, rough=0.2)
    lathe(S, 1.1, -0.1, 0.76, 0.775, lambda Z: 0.12, "cream", 0.0)
    lathe(S, 1.1, -0.1, 0.775, 0.79, lambda Z: 0.1, "paper", 0.0, mask=lambda s, r, a: r > 0.075)


def F_chair(S):
    box(S, -0.19, 0.19, -0.19, 0.19, 0.4, 0.45, m("woodl"), tone=0.0)
    planks(S, -0.19, 0.19, -0.19, 0.19, 0.4, 0.45, "wood", run="y", pw=0.095, seed=4)
    legs(S, -0.19, 0.19, -0.19, 0.19, 0.4, r=0.026, inset=0.03)
    for x in (-0.15, 0.15):
        post(S, x, 0.155, 0.45, 0.98, 0.022, "woodd", seed=3)
    for z in (0.62, 0.8):
        box(S, -0.15, 0.15, 0.145, 0.175, z, z + 0.05, m("woodd"), tone=0.0)
    box(S, -0.18, 0.18, 0.14, 0.18, 0.92, 0.99, m("woodd"), tone=0.02)


def F_bench(S):
    planks(S, -0.44, 0.44, -0.15, 0.15, 0.37, 0.44, "wood", run="x", pw=0.15, seed=3, tone=0.02)
    for x in (-0.33, 0.33):
        s = sub(S, x - 0.03, x + 0.03, -0.13, 0.13, 0.0, 0.37)
        hole = (np.hypot(s.Y / 0.08, (s.Z - 0.15) / 0.15) < 1.0)
        put(S, s, ~hole, m("woodd"), (hsh(np.floor(s.Z / 0.05), 3) - 0.5) * 0.1)
    box(S, -0.33, 0.33, -0.012, 0.012, 0.1, 0.13, m("woodd"), tone=0.0)


def F_bed(S, kind="bed"):
    if kind == "straw":
        box(S, -0.4, 0.4, -0.45, 1.4, 0.0, 0.06, m("woodd"), tone=0.0)
        s = sub(S, -0.4, 0.4, -0.45, 1.4, 0.04, 0.22)
        st = hsh(np.floor(s.X / 0.025), np.floor(s.Y / 0.07), np.floor(s.Z / 0.03))
        put(S, s, (s.Z < 0.2 - 0.05 * np.abs(s.X / 0.4) ** 3), np.where(st > 0.7, m("straw"), m("hay")), (st - 0.5) * 0.2, noise=0.05)
        box(S, -0.36, 0.36, -0.2, 0.95, 0.2, 0.26, m("blue"), tone=lambda s: (hsh(np.floor(s.Y / 0.06)) - 0.5) * 0.1)
        ball(S, 0, 1.2, 0.26, 0.2, 0.15, 0.06, "linen", seed=2)
        return
    h = 0.42
    # posts with turned finials, side rails, headboard (+Y) and low footboard
    for x in (-0.42, 0.42):
        for y, top in ((-0.45, h + 0.22), (1.45, h + 0.5)):
            post(S, x, y, 0.0, top, 0.032, "woodd", seed=int(x * 5 + y * 3))
            ball(S, x, y, top + 0.02, 0.034, 0.034, 0.034, "woodl", seed=3, rough=0.0)
    for x in (-0.41, 0.41):
        box(S, x - 0.016, x + 0.016, -0.45, 1.45, h - 0.17, h - 0.08, m("woodd"), tone=0.0)
    planks(S, -0.42, 0.42, 1.41, 1.46, 0.12, h + 0.47, "plank", run="z", pw=0.12, seed=3)
    box(S, -0.45, 0.45, 1.4, 1.47, h + 0.44, h + 0.5, m("woodd"), tone=0.02)
    planks(S, -0.42, 0.42, -0.46, -0.41, 0.12, h + 0.17, "plank", run="z", pw=0.12, seed=5)
    box(S, -0.45, 0.45, -0.47, -0.4, h + 0.14, h + 0.2, m("woodd"), tone=0.02)
    box(S, -0.4, 0.4, -0.4, 1.4, h - 0.13, h - 0.06, m("woodd"), tone=0.0)                    # base boards
    box(S, -0.38, 0.38, -0.38, 1.38, h - 0.06, h + 0.02, m("linen"), tone=0.0)                # mattress
    blanket = "linen" if kind == "sick" else "red"
    s = sub(S, -0.41, 0.41, -0.38, 0.95, h + 0.0, h + 0.09)
    put(S, s, s.Z <= h + 0.06 + 0.02 * np.sin((s.Y + 0.38) / 0.1) * 0.5 + 0.0, m(blanket),
        (hsh(np.floor(s.Y / 0.12)) - 0.5) * 0.08 - 0.06 * (np.abs(((s.Y + 0.38) % 0.38) - 0.02) < 0.012), noise=0.03)
    box(S, -0.41, 0.41, 0.93, 0.99, h, h + 0.07, m("cream"), tone=0.03)                      # turned-down sheet
    ball(S, 0, 1.2, h + 0.08, 0.26, 0.15, 0.06, "cream", seed=1, rough=0.06)                  # pillow
    if kind == "bunk":
        box(S, -0.42, 0.42, -0.45, 1.45, 1.17, 1.24, m("woodd"), tone=0.0)
        for x in (-0.42, 0.42):
            for y in (-0.45, 1.45):
                post(S, x, y, h + 0.2, 1.58, 0.032, "woodd", seed=int(x * 7 + y))
        box(S, -0.4, 0.4, -0.4, 1.4, 1.24, 1.3, m("linen"), tone=0.0)
        s = sub(S, -0.4, 0.4, -0.4, 0.95, 1.28, 1.36)
        put(S, s, True, m("blue"), (hsh(np.floor(s.Y / 0.12)) - 0.5) * 0.1)
        ball(S, 0, 1.2, 1.34, 0.25, 0.14, 0.05, "cream", seed=3)


def F_bookshelf(S):
    planks(S, -0.43, 0.43, 0.2, 0.42, 0.0, 1.92, "woodd", run="z", pw=0.2, seed=2, seam=0.0)
    box(S, -0.45, 0.45, 0.18, 0.44, 1.88, 1.96, m("woodl"), tone=0.0)                          # cornice
    box(S, -0.45, 0.45, 0.18, 0.44, 0.0, 0.07, m("woodl"), tone=0.0)
    bk = ["red", "blue", "ochre", "leather", "cream", "purple", "clay"]
    for k in range(4):
        z = 0.1 + k * 0.45
        s = sub(S, -0.39, 0.39, 0.2, 0.4, z, z + 0.4)
        erase(S, s, True)
        box(S, -0.39, 0.39, 0.2, 0.4, z + 0.4 - 0.025, z + 0.4, m("woodl"), tone=0.0)
        s2 = sub(S, -0.39, 0.39, 0.215, 0.4, z, z + 0.36)
        bid = np.floor((s2.X + 0.39) / 0.035)
        ht = 0.24 + 0.1 * hsh(bid, k)
        has = hsh(bid, k + 9) > 0.1
        put(S, s2, ((s2.Z - z) < ht) & has & (s2.Y > 0.24), np.array([m(b) for b in bk])[(hsh(bid, k + 3) * 7).astype(int) % 7],
            (hsh(bid, k + 5) - 0.5) * 0.12 - 0.08 * (((s2.X + 0.39) / 0.035) % 1 < 0.1), noise=0.04)
    box(S, -0.39, -0.37, 0.2, 0.4, 0.1, 1.86, m("woodd"), tone=0.0)


def F_shelf(S):
    for z in (0.9, 1.35):
        planks(S, -0.43, 0.43, 0.24, 0.43, z, z + 0.035, "wood", run="x", pw=0.1, seed=int(z * 5))
        for x in (-0.38, 0.38):
            beam_between(S, (x, 0.43, z - 0.1), (x, 0.3, z), 0.012, "woodd", 0.0)
        for k, x in enumerate((-0.3, -0.1, 0.12, 0.3)):
            lathe(S, x, 0.33, z + 0.035, z + 0.035 + 0.17 + 0.05 * (k % 2),
                  lambda Z, k=k, z=z: 0.05 + 0.04 * np.sin(np.clip((Z - z - 0.035) / 0.2, 0, 1) * math.pi * 0.8),
                  ("pot", "cream", "blue", "clay")[k], lambda s, r, a: (hsh(np.floor(s.Z / 0.04), 4) - 0.5) * 0.1)
    box(S, -0.4, -0.37, 0.4, 0.43, 0.78, 1.5, m("woodd"), tone=0.0)
    box(S, 0.37, 0.4, 0.4, 0.43, 0.78, 1.5, m("woodd"), tone=0.0)


def F_wardrobe(S):
    planks(S, -0.4, 0.4, 0.0, 0.42, 0.06, 1.85, "woodd", run="z", pw=0.2, seed=3, seam=0.0)
    for sx in (-1, 1):                                       # panelled doors: raised frames + recessed panels
        x0 = 0.0 if sx > 0 else -0.4
        for (z0_, z1_) in ((0.12, 0.6), (0.68, 1.76)):
            box(S, x0 + 0.03, x0 + 0.37, -0.012, 0.0, z0_, z1_, m("wood"), tone=0.02)
            box(S, x0 + 0.07, x0 + 0.33, -0.012, -0.004, z0_ + 0.04, z1_ - 0.04, m("woodd"), tone=-0.02)
    box(S, -0.013, 0.013, -0.02, 0.0, 0.1, 1.78, m("coal"), tone=0.0)
    for x in (-0.07, 0.07):
        box(S, x - 0.012, x + 0.012, -0.03, -0.01, 0.92, 1.0, m("gold"), tone=0.0)
    box(S, -0.44, 0.44, -0.04, 0.46, 1.85, 1.95, m("woodl"), tone=0.0)
    box(S, -0.42, 0.42, -0.02, 0.44, 1.95, 1.99, m("wood"), tone=0.0)
    for x in (-0.38, 0.38):
        ball(S, x, 0.04, 0.03, 0.045, 0.045, 0.045, "woodl", seed=2, rough=0.0)
        ball(S, x, 0.38, 0.03, 0.045, 0.045, 0.045, "woodl", seed=2, rough=0.0)


def F_chest(S):
    planks(S, -0.3, 0.3, -0.18, 0.2, 0.0, 0.32, "wood", run="x", pw=0.08, seed=4)
    s = sub(S, -0.32, 0.32, -0.2, 0.22, 0.32, 0.46)
    put(S, s, (np.hypot((s.Y - 0.01) / 0.21, (s.Z - 0.3) / 0.14) <= 1.0) & (s.Z >= 0.32), m("woodd"),
        (hsh(np.floor(s.X / 0.1), 2) - 0.5) * 0.1)
    for x in (-0.2, 0.2):
        s = sub(S, x - 0.016, x + 0.016, -0.205, 0.225, 0.0, 0.47)
        put(S, s, (np.hypot((s.Y - 0.01) / 0.215, (s.Z - 0.3) / 0.15) <= 1.0) | (s.Z < 0.32), m("iron"), 0.03)
    box(S, -0.02, 0.02, -0.21, -0.19, 0.25, 0.36, m("gold"), tone=0.0)
    for (x, y) in ((-0.3, -0.18), (0.3, -0.18), (-0.3, 0.2), (0.3, 0.2)):
        box(S, x - 0.02, x + 0.02, y - 0.02, y + 0.02, 0.0, 0.34, m("iron"), tone=0.02)


def F_strongbox(S):
    box(S, -0.24, 0.24, -0.16, 0.18, 0.0, 0.34, m("iron"), tone=0.06)
    for x in (-0.16, 0.0, 0.16):
        box(S, x - 0.016, x + 0.016, -0.175, 0.195, 0.0, 0.35, m("iron2"), tone=0.0)
    for z in (0.08, 0.26):
        box(S, -0.25, 0.25, -0.17, -0.16, z, z + 0.02, m("iron2"), tone=0.0)
    box(S, -0.04, 0.04, -0.19, -0.16, 0.2, 0.29, m("gold"), tone=0.0)
    box(S, -0.012, 0.012, -0.195, -0.19, 0.22, 0.26, m("coal"), tone=0.0)


def F_crate(S):
    crate(S, 0, 0, 0, 0.5, 0.45, seed=3)


def F_barrel(S):
    barrel(S, 0, 0, 0.0, r=0.25, h=0.62, seed=5)


def F_keg(S):
    for x in (-0.19, 0.19):
        s = sub(S, x - 0.04, x + 0.04, -0.17, 0.17, 0.0, 0.14)
        put(S, s, np.abs(s.Y) < 0.17 - s.Z * 0.5, m("woodd"), 0.0)
    s = sub(S, -0.31, 0.31, -0.21, 0.21, 0.08, 0.5)
    rr = np.hypot(s.Y, s.Z - 0.29)
    prof = 0.19 + 0.03 * np.cos(s.X / 0.31 * 1.5)
    hoop = (np.abs(np.abs(s.X) - 0.19) < 1.3 * GV) | (np.abs(np.abs(s.X) - 0.27) < 1.3 * GV)
    st = np.floor(np.arctan2(s.Z - 0.29, s.Y) / (2 * math.pi) * 14)
    put(S, s, rr <= prof + hoop * GV, np.where(hoop & (rr > prof - 3 * GV), m("iron"), m("barrel")),
        (hsh(st, 4) - 0.5) * 0.15, noise=0.025)
    box(S, -0.34, -0.3, -0.02, 0.02, 0.26, 0.3, m("iron"), tone=0.04)                          # tap


def F_sack(S):
    sack(S, 0, 0, 0.0, r=0.2, h=0.46, seed=2)


def F_bucket(S):
    lathe(S, 0, 0, 0.0, 0.26, lambda Z: 0.11 + 0.03 * Z / 0.26 + GV * ((np.abs(Z - 0.06) < 1.3 * GV) | (np.abs(Z - 0.2) < 1.3 * GV)),
          lambda s, r, a: np.where((np.abs(s.Z - 0.06) < 1.3 * GV) | (np.abs(s.Z - 0.2) < 1.3 * GV), m("iron"), m("barrel")),
          lambda s, r, a: (hsh(np.floor(a / (2 * math.pi) * 12), 3) - 0.5) * 0.15,
          mask=lambda s, r, a: ~((s.Z > 0.245) & (r < 0.12)))
    lathe(S, 0, 0, 0.2, 0.24, lambda Z: 0.125, "water", 0.0)
    ring(S, 0, 0, 0.26, 0.13, 0.008, "xz", "iron", tone=0.03, arc=(0.0, math.pi))


def F_anvil(S):
    PR.D_anvil(S)


def F_hearth(S):
    top = lambda s: 1.7 - 0.0 * s.X
    stone_mass(S, -0.45, 0.45, 0.0, 0.45, 0.0, 1.7, "stone", "stoned", rowh=0.14, bw=0.24, seed=6)
    box(S, -0.5, 0.5, -0.07, 0.45, 0.62, 0.72, m("log"), tone=lambda s: (hsh(np.floor(s.X / 0.06)) - 0.5) * 0.14)
    s = sub(S, -0.28, 0.28, -0.08, 0.3, 0.0, 0.6)
    op = (np.abs(s.X) < 0.25) & ((s.Z < 0.4) | (np.hypot(s.X / 0.25, (s.Z - 0.4) / 0.15) < 1.0)) & (s.Z < 0.56)
    erase(S, s, op)
    put(S, s, op & (s.Y > 0.27), m("coal"), -0.02)
    box(S, -0.28, 0.28, -0.02, 0.3, 0.0, 0.03, m("stoned"), tone=0.0)                           # hearthstone
    coals(S, -0.2, 0.2, 0.02, 0.25, 0.0, 0.05)
    beam_between(S, (-0.22, 0.05, 0.1), (0.22, 0.05, 0.1), 0.016, "iron", 0.03)
    for x in (-0.2, 0.2):
        beam_between(S, (x, 0.05, 0.0), (x, 0.05, 0.14), 0.016, "iron", 0.03)


def F_forge(S):
    stone_mass(S, -0.45, 0.45, -0.35, 0.4, 0.0, 0.75, "stone", "stoned", rowh=0.15, bw=0.25, seed=7)
    coals(S, -0.3, 0.3, -0.25, 0.25, 0.71, 0.04)
    stone_mass(S, -0.3, 0.3, 0.1, 0.4, 0.75, 2.4, "brick", "mortar", rowh=0.075, bw=0.17, seed=8, amp=0.2)
    s = sub(S, -0.45, 0.45, -0.3, 0.4, 1.3, 1.75)
    put(S, s, (s.Y > -0.3 + (s.Z - 1.3) * 0.9) & (np.abs(s.X) < 0.45 - (s.Z - 1.3) * 0.25), m("brick"),
        (hsh(np.floor(s.X / 0.1), np.floor(s.Z / 0.075)) - 0.5) * 0.2)
    box(S, -0.46, 0.46, -0.32, -0.28, 1.28, 1.34, m("iron"), tone=0.02)
    s = sub(S, 0.45, 0.62, -0.12, 0.25, 0.3, 0.6)
    put(S, s, (s.X - 0.45) < 0.17 * (1 - (s.Z - 0.3) / 0.3), m("leather"), (hsh(np.floor(s.Y / 0.05)) - 0.5) * 0.14)
    beam_between(S, (0.6, 0.05, 0.4), (0.78, 0.05, 0.5), 0.012, "iron2", 0.0)


def F_workbench(S):
    table_top(S, -0.42, 1.42, -0.28, 0.3, 0.8, "woodl", th=0.06, seed=4)
    box(S, -0.38, 1.38, -0.24, 0.26, 0.15, 0.2, m("woodd"), tone=0.0)
    box(S, 1.2, 1.38, -0.31, -0.18, 0.8, 0.96, m("iron"), tone=0.05)
    box(S, 1.24, 1.34, -0.34, -0.31, 0.84, 0.92, m("iron2"), tone=0.0)
    box(S, 0.1, 0.5, -0.1, -0.04, 0.8, 0.83, m("steel"), tone=0.0)
    planks(S, 0.6, 0.9, 0.0, 0.08, 0.8, 0.85, "log", run="x", pw=0.05, seed=3)


def F_counter(S):
    box(S, -0.45, 1.45, -0.08, 0.35, 0.05, 0.8, m("woodd"), tone=0.0)
    for k in range(4):                                        # raised panels
        x0 = -0.4 + k * 0.48
        box(S, x0, x0 + 0.42, -0.1, -0.08, 0.14, 0.74, m("wood"), tone=0.03)
        box(S, x0 + 0.05, x0 + 0.37, -0.115, -0.1, 0.2, 0.68, m("woodd"), tone=-0.03)
    planks(S, -0.49, 1.49, -0.14, 0.38, 0.8, 0.865, "woodl", run="x", pw=0.13, seed=5)
    box(S, -0.45, 1.45, -0.1, 0.35, 0.0, 0.05, m("woodd"), tone=0.0)


def F_bar_counter(S):
    box(S, -0.45, 1.45, -0.04, 0.4, 0.05, 0.92, m("woodd"), tone=0.0)
    for k in range(5):
        x0 = -0.4 + k * 0.38
        box(S, x0, x0 + 0.32, -0.06, -0.04, 0.12, 0.84, m("wood"), tone=0.03)
    planks(S, -0.49, 1.49, -0.1, 0.43, 0.92, 0.985, "woodl", run="x", pw=0.13, seed=3)
    box(S, -0.49, 1.49, -0.12, -0.1, 0.88, 0.92, m("iron"), tone=0.02)
    for x in (-0.1, 0.5, 1.1):
        lathe(S, x, 0.15, 0.985, 1.09, lambda Z: 0.045 + 0.01 * (Z > 1.06), "clay", lambda s, r, a: (hsh(np.floor(a * 2), 5) - 0.5) * 0.1,
              mask=lambda s, r, a: ~((s.Z > 1.075) & (r < 0.04)))
        ball(S, x, 0.15, 1.03, 0.03, 0.03, 0.0, "pot", seed=1, rough=0.0) if False else None


def F_desk(S):
    table_top(S, -0.42, 0.42, -0.2, 0.25, 0.75, "woodl", th=0.05, seed=6)
    box(S, 0.12, 0.4, -0.18, 0.23, 0.08, 0.7, m("woodd"), tone=0.0)
    for k in range(3):
        box(S, 0.15, 0.37, -0.2, -0.18, 0.12 + k * 0.19, 0.27 + k * 0.19, m("wood"), tone=0.04)
        box(S, 0.24, 0.28, -0.205, -0.2, 0.18 + k * 0.19, 0.2 + k * 0.19, m("gold"), tone=0.0)
    box(S, -0.25, 0.05, -0.1, 0.12, 0.75, 0.765, m("paper"), tone=0.0)
    box(S, 0.25, 0.29, 0.05, 0.09, 0.75, 0.8, m("paper"), tone=0.0)
    candle(S, 0.27, 0.07, 0.8, 0.09)


def F_couch(S):
    box(S, -0.45, 1.45, -0.25, 0.3, 0.14, 0.4, m("red"), tone=lambda s: (hsh(np.floor(s.X / 0.1)) - 0.5) * 0.1)
    box(S, -0.45, 1.45, 0.14, 0.3, 0.4, 0.85, m("red"), tone=lambda s: (hsh(np.floor(s.X / 0.1), 2) - 0.5) * 0.1)
    for k in range(4):
        box(S, -0.43 + k * 0.47, -0.04 + k * 0.47, -0.22, 0.14, 0.4, 0.5, m("red"), tone=0.05)
    for x in (-0.45, 1.33):
        box(S, x, x + 0.12, -0.25, 0.3, 0.14, 0.6, m("woodd"), tone=0.0)
        ball(S, x + 0.06, -0.2, 0.62, 0.06, 0.06, 0.04, "woodl", seed=1, rough=0.0)
    legs(S, -0.45, 1.45, -0.25, 0.3, 0.14, r=0.028, inset=0.04)


def F_pew(S):
    planks(S, -0.45, 1.45, -0.15, 0.15, 0.4, 0.46, "wood", run="x", pw=0.15, seed=3)
    planks(S, -0.45, 1.45, 0.11, 0.17, 0.46, 0.95, "woodd", run="x", pw=0.1, seed=4)
    box(S, -0.45, 1.45, 0.1, 0.19, 0.93, 0.99, m("woodl"), tone=0.0)
    for x in (-0.45, 0.45, 1.39):
        s = sub(S, x, x + 0.06, -0.15, 0.19, 0.0, 0.99)
        put(S, s, (s.Z < 0.7) | (s.Y > 0.1), m("woodd"), (hsh(np.floor(s.Z / 0.1), 3) - 0.5) * 0.1)


def F_altar(S):
    stone_mass(S, -0.4, 0.4, -0.2, 0.25, 0.0, 0.8, "stonel", "stone", rowh=0.2, bw=0.4, seed=3, recess=1.0)
    box(S, -0.43, 0.43, -0.23, 0.28, 0.8, 0.85, m("stonel"), tone=0.04)
    box(S, -0.12, 0.12, -0.235, 0.28, 0.5, 0.86, m("red"), tone=0.0)
    box(S, -0.13, 0.13, -0.24, -0.235, 0.5, 0.52, m("gold"), tone=0.0)
    for x in (-0.3, 0.3):
        candle(S, x, 0.02, 0.85, 0.16)
    box(S, -0.025, 0.025, 0.12, 0.16, 0.85, 1.3, m("gold"), tone=0.0)
    box(S, -0.1, 0.1, 0.12, 0.16, 1.08, 1.13, m("gold"), tone=0.0)


def F_candle_stand(S):
    lathe(S, 0, 0, 0.0, 1.05, lambda Z: 0.04 - 0.02 * np.clip((Z - 0.1) / 0.9, 0, 1) + 0.12 * (Z < 0.04) * 0.5
          + 0.014 * (np.abs(Z - 0.5) < 0.02), "iron", 0.02, rmax=0.14)
    lathe(S, 0, 0, 1.05, 1.08, lambda Z: 0.1, "iron", 0.03)
    for k in range(3):
        a = k * 2 * math.pi / 3
        candle(S, 0.07 * math.cos(a), 0.07 * math.sin(a), 1.08, 0.14)


def F_banner(S):
    box(S, -0.17, 0.17, 0.08, 0.32, 0.0, 0.06, m("stonel"), tone=0.0)
    post(S, 0, 0.2, 0.0, 2.15, 0.022, "iron", seed=1)
    box(S, -0.25, 0.25, 0.185, 0.215, 1.98, 2.03, m("iron"), tone=0.03)
    s = sub(S, -0.22, 0.22, 0.175, 0.19, 1.15, 2.0)
    cut = (s.Z < 1.4 + 0.13 * np.abs(s.X) / 0.22 * -1 + 0.13)  # notched hem
    put(S, s, (s.Z > 1.2 + 0.0) & ~((s.Z < 1.42) & (np.abs(s.X) < 0.22 * (1.42 - s.Z) / 0.22 * 0.9 + 0.0) & False),
        m("red"), (hsh(np.floor(s.X / 0.03)) - 0.5) * 0.08, noise=0.03)
    box(S, -0.22, 0.22, 0.17, 0.175, 1.9, 1.96, m("gold"), tone=0.0)
    s = sub(S, -0.06, 0.06, 0.168, 0.175, 1.48, 1.78)
    put(S, s, np.abs(s.X) < 0.06 * (1 - np.abs(s.Z - 1.63) / 0.15) + 0.01, m("gold"), 0.0)


def F_carpet(S):
    s = sub(S, -0.4, 0.4, -0.45, 1.45, 0, 0.02)
    edge = (np.abs(s.X) > 0.33) | (s.Y < -0.38) | (s.Y > 1.38)
    band = (np.abs(s.X) > 0.28) & ~edge
    pat = (np.abs(((s.Y + 0.45) % 0.5) - 0.25) + np.abs(s.X) * 0.8) < 0.12
    put(S, s, True, np.where(edge, m("gold"), np.where(band, m("woodd"), np.where(pat, m("ochre"), m("red")))),
        (hsh(np.floor(s.X / 0.02), np.floor(s.Y / 0.02)) - 0.5) * 0.12, noise=0.04)


def F_cauldron(S):
    for a in (0.5, 2.6, 4.7):
        beam_between(S, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.0), (0.12 * math.cos(a), 0.12 * math.sin(a), 0.2), 0.016, "iron", 0.02)
    coals(S, -0.14, 0.14, -0.14, 0.14, 0.0, 0.05)
    lathe(S, 0, 0, 0.16, 0.56, lambda Z: 0.3 * np.sqrt(np.clip(1 - ((Z - 0.4) / 0.26) ** 2, 0.2, 1)), "iron",
          lambda s, r, a: (hsh(np.floor(a * 3), np.floor(s.Z / 0.05)) - 0.5) * 0.08,
          mask=lambda s, r, a: ~((s.Z > 0.5) & (r < 0.25)))
    lathe(S, 0, 0, 0.5, 0.54, lambda Z: 0.25, "ochre", 0.0)
    ring(S, 0, 0, 0.56, 0.29, 0.011, "xy", "iron", tone=0.04)


def F_trough(S):
    for x in (-0.36, 0.36):
        planks(S, x - 0.04, x + 0.04, -0.2, 0.2, 0.0, 0.12, "woodd", run="x", pw=0.05, seed=2)
    planks(S, -0.46, 0.46, -0.2, 0.2, 0.1, 0.46, "plank", run="x", pw=0.06, seed=4)
    box(S, -0.42, 0.42, -0.16, 0.16, 0.37, 0.43, m("water"), tone=0.0)
    for x in (-0.3, 0.3):
        box(S, x - 0.012, x + 0.012, -0.205, 0.205, 0.1, 0.46, m("iron"), tone=0.02)


def F_hay(S):
    s = sub(S, -0.32, 0.32, -0.22, 0.22, 0, 0.4)
    st = hsh(np.floor(s.X / GV) * 1.3, np.floor(s.Y / 0.06), np.floor(s.Z / 0.05))
    put(S, s, True, np.where(st > 0.7, m("straw"), m("hay")), (st - 0.5) * 0.2, noise=0.05)
    for x in (-0.15, 0.15):
        box(S, x - 0.012, x + 0.012, -0.225, 0.225, 0, 0.405, m("rope"), tone=0.0)


def F_stone_pile(S):
    for k in range(6):
        x, y = (hsh(k, 1) - 0.5) * 0.5, (hsh(k, 2) - 0.5) * 0.5
        ball(S, x, y, 0.12 + (k > 2) * 0.15, 0.17, 0.14, 0.12, ("stone", "stoned", "stonel")[k % 3], seed=k, rough=0.12)


def F_chopping_block(S):
    PR.D_chopping_block(S)


def F_quench_tub(S):
    PR.D_quench(S)


def F_weapon_rack(S):
    box(S, -0.42, 0.42, 0.2, 0.3, 0.0, 0.1, m("woodd"), tone=0.0)
    box(S, -0.42, 0.42, 0.24, 0.3, 1.0, 1.08, m("woodd"), tone=0.0)
    for x in (-0.42, 0.38):
        box(S, x, x + 0.04, 0.2, 0.3, 0.0, 1.12, m("woodd"), tone=0.0)
    for k, x in enumerate((-0.3, -0.15, 0.0, 0.15, 0.3)):
        top = 1.62 if k % 2 == 0 else 1.2
        box(S, x - 0.012, x + 0.012, 0.225, 0.255, 0.1, top, m("steel") if k % 2 else m("log"), tone=0.0)
        if k % 2 == 0:
            s = sub(S, x - 0.04, x + 0.04, 0.225, 0.255, top, top + 0.16)
            put(S, s, np.abs(s.X - x) < 0.04 * (1 - (s.Z - top) / 0.16), m("steel"), 0.05)


def F_armour_stand(S):
    box(S, -0.2, 0.2, -0.2, 0.2, 0.0, 0.05, m("woodd"), tone=0.0)
    post(S, 0, 0, 0.05, 1.5, 0.022, "woodd", seed=2)
    box(S, -0.19, 0.19, -0.1, 0.1, 0.8, 1.35, m("steel"), tone=0.0)
    box(S, -0.26, 0.26, -0.1, 0.1, 1.25, 1.38, m("steel"), tone=0.04)
    s = sub(S, -0.12, 0.12, -0.12, 0.12, 1.4, 1.65)
    put(S, s, np.hypot(s.X / 0.115, s.Y / 0.115) <= np.sqrt(np.clip(1 - ((s.Z - 1.5) / 0.14) ** 2, 0, 1)), m("steel"), 0.06)
    box(S, -0.19, 0.19, -0.115, -0.09, 1.0, 1.07, m("leather"), tone=0.0)


def F_tool_rack(S):
    PR.D_tool_rack(S)


def furn_scene(tag):
    cx, cy = CELLS.get(tag, (1, 1))
    S = Vox(-0.75, cx - 0.25, -0.75, cy - 0.25, 2.6)
    FURN[tag](S)
    return S


FURN = dict(table=F_table, chair=F_chair, bench=F_bench, bed=lambda S: F_bed(S), sickbed=lambda S: F_bed(S, "sick"),
            bunk=lambda S: F_bed(S, "bunk"), straw_bed=lambda S: F_bed(S, "straw"), bookshelf=F_bookshelf, shelf=F_shelf,
            wardrobe=F_wardrobe, chest=F_chest, strongbox=F_strongbox, crate=F_crate, barrel=F_barrel, keg=F_keg,
            sack=F_sack, bucket=F_bucket, anvil=F_anvil, hearth=F_hearth, forge=F_forge, workbench=F_workbench,
            counter=F_counter, bar_counter=F_bar_counter, desk=F_desk, couch=F_couch, pew=F_pew, altar=F_altar,
            candle_stand=F_candle_stand, banner=F_banner, carpet=F_carpet, cauldron=F_cauldron, trough=F_trough,
            hay=F_hay, stone_pile=F_stone_pile, chopping_block=F_chopping_block, quench_tub=F_quench_tub,
            weapon_rack=F_weapon_rack, armour_stand=F_armour_stand, tool_rack=F_tool_rack, stall=lambda S: None)

import kit3_old as OLD  # noqa: E402
FURN.update(OLD.FURN_NEW)


def builder(pid):
    face = None
    base = pid
    for sfx, k in (("_S", 0), ("_E", 1), ("_N", 2), ("_W", 3)):
        if pid.endswith(sfx) and pid[:-2] in FURN:
            base, face = pid[:-2], k
            break
    if face is None and pid not in FURN:
        return None
    if base == "stall":
        return lambda: rot(stall_piece("red"), face or 0) if face else stall_piece("red")
    fn = lambda: furn_scene(base)
    return (lambda: rot(fn(), face)) if face else fn
