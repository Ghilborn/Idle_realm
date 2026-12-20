"""Kit v4 chimneys (owner 2026-12-20: "redesign chimneys, use the brick style you created earlier"): a brick stack in
wall3d's red brick (stretcher bond, the bricks interlocking at the corners, raked mortar), a corbelled band and a stone
cap, clay pots with soot in their mouths. Same three variants, heights and anchors as kit v3's chimney, chimney2 and
chimney3 (kit3_style.chimney: the stack from the eave line up), so they replace those pieces id for id.

    chimney(var) -> a part (.solids) for kit4_walls.render_piece / kit4_voxel
"""
import math

import numpy as np

import kit4_mat as KM
import kit4_solid as KS
import wall3d as W
from wall3d import hsh, srgb_lin

BH, BL, J = 0.058, 0.17, 0.014      # brick course, brick length, joint (smaller than the wall bricks: a slim stack)
DEPTH = 0.05                        # how deep the face bricks are laid
RECESS = 0.016                      # mortar raked back


class _Part:
    def __init__(self):
        self.solids, self.sheets, self.glow = [], [], []

    def add(self, o):
        self.solids += o.solids
        return self


def _dims():
    import kit3_style as K3
    c = K3.dims("common")
    return c["zeave"], c["slope"]


def chimney(var=0):
    ZE, SL = _dims()
    hgt = (ZE + 1.9 * SL * 0.6, ZE + 1.9 * SL * 0.75, ZE + 1.9 * SL * 0.5)[var]
    w = (0.36, 0.42, 0.32)[var]
    d = w * 0.8
    st = W.STYLES["brick"]
    mortar = srgb_lin(st["mortar"])
    part = _Part()
    z0 = ZE - 0.1
    band = hgt - 0.17                # the corbelled band: two courses standing out
    # the mortar core
    part.solids.append(KS.box((0.0, 0.0, (z0 + hgt) / 2), (w - 2 * RECESS - 0.004, d - 2 * RECESS - 0.004, hgt - z0), srgb_lin("#6b3a2a"), KM.K_STONE,
                              bev=0.0))
    # four faces: (corner A, along U, outward N, length)
    faces = (((-w / 2, -d / 2, 0), (1, 0, 0), (0, -1, 0), w), ((w / 2, -d / 2, 0), (0, 1, 0), (1, 0, 0), d),
             ((w / 2, d / 2, 0), (-1, 0, 0), (0, 1, 0), w), ((-w / 2, d / 2, 0), (0, -1, 0), (-1, 0, 0), d))
    k = 0
    z = z0
    while z < hgt - 0.01:
        zt = min(hgt, z + BH + J)
        out = 0.022 if band <= z < band + 2 * (BH + J) else 0.0
        for fi, (A, U, N, L) in enumerate(faces):
            wf = W.WF(np.asarray(A, float) + np.asarray(N, float) * out, U, N)
            # corners: on even courses the long faces run past the corner, on odd ones the short faces do
            own = (fi % 2 == 0) == (k % 2 == 0)
            a0, a1 = (-DEPTH - out, L + DEPTH + out) if own else (-out, L + out)
            cuts = W.course_cuts(a0, a1, k * 4 + fi, 3.0 + var, BL, 0.0, offset=(0.0 if k % 2 == 0 else BL / 2))
            for i in range(len(cuts) - 1):
                s, e = cuts[i], cuts[i + 1]
                if e - s < 0.03:
                    continue
                pk = (round(s * 100), k, fi)
                bw, bh = e - s - J, zt - z - J
                cs = [(0.002 + hsh(*pk, j) * 0.006) if hsh(*pk, j, 7) < 0.3 else 0.0 for j in range(4)]
                pl = W.chipped(bw, bh, *cs)
                tone = (hsh(*pk, 1) - 0.5) * 0.24 - (0.16 if hsh(*pk, 13) > 0.9 else 0.0)
                tone -= 0.22 * max(0.0, (z - (hgt - 0.35)) / 0.35)      # soot darkening toward the top
                proud = (hsh(*pk, 5) - 0.5) * 0.006
                c = wf.p((s + e) / 2, -DEPTH / 2 + proud, (z + zt) / 2)
                part.solids.append(KS.Solid(c, wf.R("U"), pl, DEPTH / 2, srgb_lin(st["brick"], tone), KM.K_BRICK,
                                            hsh(*pk, 3), bev=0.008))
            # raked joints behind the bricks
            part.solids.append(wf.blk(0.0, L, z, zt, -DEPTH - 0.002, -RECESS, mortar, KM.K_STONE, 2.0, bev=0.0))
        z = zt
        k += 1
    # stone cap with a drip edge
    stone = srgb_lin("#a29c90")
    ct = 0.065
    part.solids.append(KS.box((0.0, 0.0, hgt + ct / 2), (w + 0.09, d + 0.09, ct), stone, KM.K_STONE, 4.0, bev=0.012))
    part.solids.append(KS.box((0.0, 0.0, hgt + ct + 0.004), (w - 0.04, d - 0.04, 0.008), srgb_lin("#3a3430"), KM.K_STONE,
                              5.0, bev=0.0))  # soot on the cap's top
    # clay pots: tapered octagons, a rolled rim, a black mouth
    clay = "#a65a3a"
    pots = ((-w * 0.22, w * 0.22), (-w * 0.28, 0.0, w * 0.28), (0.0,))[var]
    for i, dx in enumerate(pots):
        ph = 0.15 + 0.05 * hsh(i, var) - (0.05 if var == 0 and i == 1 else 0.0)
        zb = hgt + ct
        n = 4
        for j in range(n):
            t0, t1 = j / n, (j + 1) / n
            r = 0.05 - 0.012 * (t0 + t1) / 2
            poly = [(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8]
            zc = zb + ph * (t0 + t1) / 2
            part.solids.append(KS.Solid((dx, 0.0, zc), np.eye(3), poly, ph / n / 2, srgb_lin(clay, (hsh(i, 5) - 0.5) * 0.14),
                                        KM.K_PLAIN, 6.0 + i, bev=0.0))
        rr = 0.048
        poly = [(rr * math.cos(a), rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8]
        part.solids.append(KS.Solid((dx, 0.0, zb + ph + 0.012), np.eye(3), poly, 0.012, srgb_lin(clay, 0.06), KM.K_PLAIN,
                                    8.0 + i, bev=0.004))
        rm = 0.026
        poly = [(rm * math.cos(a), rm * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1] + math.pi / 8]
        part.solids.append(KS.Solid((dx, 0.0, zb + ph + 0.022), np.eye(3), poly, 0.004, srgb_lin("#161210"), KM.K_PLAIN,
                                    9.0, bev=0.0))
    return part
