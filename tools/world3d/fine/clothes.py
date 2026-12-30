"""Clothes and armour laid out flat on a table, taken from the outfits the heroes wear (the owner, 30 December 2026: "Can you replace clothing on table with actual clothing outfit
pieces (lying flat)"; "Armor on display table should lie flat"). His shape and paint on a light mesh, as in arms2.py. Life size, the front to -y. Tile 'clothes_a', layer 18 of models_home."""
import numpy as np
from shapes import *
import shapes
import home, hall, arms, trades
from home import V, rot, P, lay, poses
from arms import his
from arms2 import OUTFIT, cloth_table
from trades import lay_down


def laid(name, parts, x, y, z, turn=0, s=1.0, tris=700, thin=.24, down=0):
    """A garment on its back at (x, y), its collar away from the viewer: the sleeves, stretched out on the hero, folded down beside it; thin: how much of its depth is left, for nobody is in it.
    down: how far the sleeves come down, in degrees."""
    def move(v):
        v = v.copy()
        side, a = np.sign(v[:, 0]), np.abs(v[:, 0])
        k = np.clip((a - .16) / .10, 0, 1)
        k = np.radians(down) * k * k * (3 - 2 * k) * (v[:, 2] > 1.12)                      # the sleeves only: they stand out at shoulder height
        px, pz = .185, 1.47
        dx, dz = a - px, v[:, 2] - pz
        v[:, 0], v[:, 2] = side * (px + dx * np.cos(k) + dz * np.sin(k)), pz - dx * np.sin(k) + dz * np.cos(k)
        v = np.stack([v[:, 0], v[:, 2], -v[:, 1] * thin], 1)                             # on its back
        lo, hi = v.min(0), v.max(0)
        v = (v - V((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])) * s
        return v @ rot('z', turn).T + V(x, y, z + .004)
    his(OUTFIT % name, tris, move, skin=.009, only=parts)


def standing(name, parts, x, y, z, turn=0, s=1.0, tris=420, tip=0):
    """A hat, a helmet, a pair of boots as they stand; tip: laid over on the side by so much."""
    def move(v):
        v = (v - (v.min(0) + v.max(0)) / 2) * s @ rot('y', tip).T @ rot('z', turn).T
        return v + V(x, y, z - v[:, 2].min() + .002)
    his(OUTFIT % name, tris, move, skin=.009, only=parts)


def wear_gown_table():
    """A lady's gown at full length, a blouse, her hat and shoes."""
    z = trades.show_table(w=1.86, d=1.00)
    laid('f_noble', ('chest', 'waist', 'legs'), -.04, .17, z, 90, 1.0, 1700)
    laid('f_common_1', ('chest',), -.52, -.29, z, 8, .86, 700)
    standing('f_fancy', ('head',), .12, -.29, z, -20, 1.0, 420)
    standing('f_noble', ('feet',), .64, -.29, z, 14, 1.0, 460)


def wear_coat_table():
    """A gentleman's doublet, a tunic, breeches and boots."""
    z = trades.show_table(w=1.86, d=1.00)
    laid('m_fancy', ('chest',), -.50, .17, z, 4, .84, 1000)
    laid('m_fancy', ('legs',), .13, .22, z, -4, .80, 700)
    laid('m_nomad', ('chest',), .62, .20, z, -7, .80, 900)
    standing('m_fancy', ('feet',), -.42, -.36, z, 0, .95, 420)
    standing('m_fancy', ('head',), .20, -.36, z, 190, .84, 420)


def t2_armour_flat():
    """His plate of the second tier, piece by piece on red cloth, all of it lying down: breastplate, leg plates, gauntlets, helmet; the shield on its back, a dagger beside it."""
    z = cloth_table(1.86, 1.00)
    laid('m_plate_tier_2', ('chest',), -.50, .15, z, 5, .84, 900, thin=.66)
    laid('m_plate_tier_2', ('legs',), .10, .12, z, -3, .84, 760, thin=.62)
    laid('m_plate_tier_2', ('hands',), -.50, -.36, z, 0, .80, 520, thin=.8)
    standing('m_plate_tier_2', ('head',), .42, -.35, z, -30, .86, 560, tip=78)
    lay_down('plate_shield', .62, .16, z, 90, .66, 520, roll=180, tier=2), lay_down('dagger', .02, -.40, z, 18, 1.05, 200, tier=2)


OF = {n: globals()[n] for n in ('wear_gown_table', 'wear_coat_table', 't2_armour_flat')}
home.OTHER.update(OF)


def build(mesh, join, paint, spec):
    arms.HIS.clear()
    lay(list(OF))
    v, f, sm = join(shapes.LO)
    return list(arms.HIS), mesh('clothes_a', v, f, sm)


THINGS = {'clothes_a': {**hall._all, 'build': build, 'poses': poses(list(OF)), 'seed': 157, 'cage': .020, 'reach': .055, 'tile': 2048, 'shade': .25}}
THINGS['clothes_a'].pop('make', None)
