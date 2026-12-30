"""Weapons and armour on show, all of the second tier, with one of the third here and there (the owner, 30 December 2026: "All weapons and armors on display should pull from the tier 2.
Occasionally they can pull from tier 3"). As in arms.py nothing is modelled anew: his shape and paint on a light mesh. Life size, the front to -y, what hangs or leans has its back at
y = .5. Tiles 'arms_b' and 'arms_c' (layers 16 and 17 of models_home); pieces home_t2_<name>."""
import os
import numpy as np
from shapes import *
import shapes
import home, hall, arms, trades
from home import V, at, rot, P, lay, poses
from small import sculpt, turned_, mixc, soft
from arms import REPO, his, weapon, hooks
from trades import lay_down

RED = (.17, .022, .020, 1)
OUTFIT = os.path.join(REPO, 'assets', 'hero3d', 'outfits', '%s.glb')


def cloth_table(w=1.72, d=.86, h=.80, long=None):
    """A stout table, red cloth over it."""
    z = trades.show_table(w, d, h, 'dark')
    long = long or w / 2 - .06

    def f(q):
        top = np.maximum(np.maximum(np.abs(q[:, 0]) - long, np.abs(q[:, 1]) - d / 2 - .012), np.abs(q[:, 2] - h - .004) - .008)
        fold = .010 * np.sin(q[:, 0] * 26) + .005 * np.sin(q[:, 0] * 61 + 1)
        hang = np.maximum(np.maximum(np.abs(q[:, 0]) - long, np.abs(np.abs(q[:, 1]) - d / 2 - .018 - fold * np.clip((h - q[:, 2]) * 6, 0, 1)) - .008), np.maximum(q[:, 2] - h - .01, h - .30 - q[:, 2]))
        return np.minimum(top, hang) * .8
    gold = lambda v: mixc(((v[:, 2] < h - .255) & (v[:, 2] > h - .285)) * 1.0, RED, (.46, .30, .08, 1))
    sculpt(f, (-long - .04, -d / 2 - .06, h - .33), (long + .04, d / 2 + .06, h + .04), 'gown', gold, 200, .010)
    return z + .004


def part_of(name, only, move, tris):
    his(OUTFIT % name, tris, move, skin=.010, only=only)


def armour_table():
    """His plate of the second tier taken apart: breastplate on a cross, helmet on a block, gauntlets, boots; his shield leans in front."""
    z = cloth_table()
    P((-.38, .10, z), (-.38, .10, z + .56), .07, .06, up=(0, -1, 0), kind='dark'), P((-.60, .10, z + .50), (-.16, .10, z + .50), .07, .05, kind='dark'), P((-.54, .10, z + .015), (-.22, .10, z + .015), .20, .03, up=(0, 0, 1), kind='dark')

    def on(x, y, h, s=1.0, turn=0):
        def move(v):
            c = (v.min(0) + v.max(0)) / 2
            v = (v - V(c[0], c[1], v[:, 2].min())) * s
            return v @ rot('z', turn).T + V(x, y, h)
        return move
    part_of('m_plate_tier_2', ('chest',), on(-.38, .06, z + .05, .98), 900)
    turned_block(.28, .12, z)
    part_of('m_plate_tier_2', ('head',), on(.28, .10, z + .10, 1.0, -14), 620)
    part_of('m_plate_tier_2', ('feet',), on(.66, .10, z, .92, 10), 520)
    for x, t in ((.12, 24), (.44, -18)):
        lay_down('dagger', x, -.26, z, t, 1.05, 200, tier=2)
    with at((-.05, -.20, z), rot('x', 14)):
        weapon('plate_shield', .0, .36, 0, 0, .74, 520, tier=2)


def turned_block(x, y, z):
    with at((x, y, z)):
        turned_([(.10, 0), (.105, .02), (.06, .04), (.05, .12), (.085, .17), (.09, .26), (.05, .32), (0, .33)], 'dark', (.1, .05, 0, .6), 12, dense=.006, lo_rows=[0, 1, 3, 5, 7])


def shield_wall():
    P((0, .485, 1.02), (0, .485, 1.68), .62, .028, up=(0, 1, 0), kind='dark', wear=.6, shape=lambda t: 1 - .10 * np.cos(t * 6.2832))
    weapon('sword', 0, 1.36, 44, .440, 1.22, 420, tier=2), weapon('sword', 0, 1.36, -44, .425, 1.22, 420, flip=True, tier=2)
    weapon('plate_shield', 0, 1.36, 0, .375, .62, 560, tier=2)


def axe_wall():
    """Two axes crossed under a bardiche, a mace at each side."""
    P((-.80, .485, 1.66), (.80, .485, 1.66), .13, .028, kind='dark'), P((-.62, .485, 1.12), (.62, .485, 1.12), .11, .028, kind='dark')
    weapon('bardiche', 0, 1.66, 90, .420, .86, tier=2)
    weapon('battle_axe', -.06, 1.27, 38, .440, 1.05, tier=2), weapon('battle_axe', .06, 1.27, -38, .420, 1.05, flip=True, tier=2)
    weapon('mace', -.55, 1.40, 180, .425, .86, 360, tier=2), weapon('mace', .55, 1.40, 180, .425, .86, 360, tier=2)
    hooks([(-.59, 1.62), (-.51, 1.62), (.51, 1.62), (.59, 1.62), (-.30, 1.12), (.30, 1.12)])


def blade_wall():
    """Swords in a row, points down, daggers between them."""
    P((-.50, .485, 1.66), (.50, .485, 1.66), .10, .030, kind='dark'), P((-.46, .485, 1.12), (.46, .485, 1.12), .07, .028, kind='dark')
    for x in (-.36, 0, .36):
        weapon('sword', x, 1.32, 180, .435, .96, 340, tier=2)
    for x in (-.18, .18):
        weapon('dagger', x, 1.50, 180, .440, 1.05, 200, tier=2)
    hooks([(x + s, 1.66) for x in (-.36, 0, .36) for s in (-.05, .05)])


def spear_wall():
    """Spears and a bardiche upright in a rail."""
    for z in (.62, 1.38):
        P((-.46, .478, z), (.46, .478, z), .085, .045, kind='dark')
    for x, n in ((-.34, 'spear'), (-.12, 'bardiche'), (.12, 'bardiche'), (.34, 'spear')):
        weapon(n, x, 1.08 if n == 'spear' else .98, 0, .425, .80 if n == 'spear' else 1.06, 1100 if n == 'spear' else 380, tier=2)


def bow_wall():
    for z in (1.70, 1.02):
        P((-.46, .485, z), (.46, .485, z), .10, .028, kind='dark')
    weapon('bow', -.30, 1.36, 0, .430, .90, 700, tier=2), weapon('bow', .02, 1.36, 0, .430, .90, 700, tier=2)
    weapon('quiver', .32, 1.32, 10, .390, 1.0, 420, tier=2)
    hooks([(-.30, 1.70), (.02, 1.70), (.32, 1.02)])


def weapon_rack():
    """A rack on the floor against the wall: what a guard takes in passing. One axe is of the third tier."""
    with at((0, -.05, 0)):
        for x in (-.46, .46):
            P((x, .40, 0), (x, .40, 1.16), .080, .070, kind='dark'), P((x, .18, .045), (x, .49, .045), .09, .085, up=(0, 0, 1), kind='dark')
        P((-.46, .30, .14), (.46, .30, .14), .22, .040, up=(0, 0, 1), kind='dark'), P((-.51, .40, 1.06), (.51, .40, 1.06), .11, .055, kind='dark'), P((-.46, .27, .26), (.46, .27, .26), .07, .030, kind='dark')
        for n, x, z, s, t, tier, tris in (('sword', -.34, .63, .96, 180, 2, 340), ('battle_axe', -.17, .60, 1.12, 0, 3, 720), ('mace', .02, .56, 1.08, 0, 2, 320), ('sword', .17, .63, .96, 180, 2, 340), ('bardiche', .34, .98, 1.0, 0, 2, 420)):
            weapon(n, x, z, t, .335, s, tris, tier=tier)


def quiver():
    """His quiver, upright: to stand against a wall or a table's leg."""
    weapon('quiver', 0, .33, 0, 0, 1.06, 460, tier=2)


def sword_table():
    """Blades on red cloth; the sword in the middle is of the third tier."""
    z = cloth_table()
    lay_down('sword', -.36, .18, z, 4, 1.0, 360, tier=2), lay_down('sword', -.30, -.04, z, -3, 1.0, 460, tier=3), lay_down('sword', -.38, -.27, z, 3, 1.0, 360, tier=2)
    lay_down('battle_axe', .44, .20, z, 170, 1.0, 340, tier=2), lay_down('mace', .47, -.03, z, 6, .9, 300, tier=2)
    lay_down('dagger', .30, -.27, z, 14, 1.1, 220, tier=2), lay_down('dagger', .66, -.26, z, -10, 1.1, 220, tier=2)


def bow_table():
    """A bowyer's table: three finished bows, a quiver, arrows in a row."""
    z = trades.show_table(cloth=(.050, .085, .045, 1))
    for y, t in ((-.24, 2), (-.04, -2), (.16, 3)):
        lay_down('bow', -.10, y, z, t, .90, 700, tier=2)
    lay_down('quiver', .56, .10, z, 84, .85, 420, tier=2)
    for i in range(6):
        y = -.30 + i * .024
        P((.02, y, z + .006), (.66, y, z + .006), .009, .009, kind='maple', chips=0, split=0)
        P((.04, y, z + .008), (.12, y, z + .008), .020, .018, kind='maple', tone=.5, chips=0, split=0)


OF = {'t2_suit_plate': arms.suit('m_plate_tier_2'), 't2_suit_leather': arms.suit('m_leather_tier_2'), 't2_armour_table': armour_table, 't2_shield_wall': shield_wall, 't2_axe_wall': axe_wall, 't2_bow_wall': bow_wall,
      't2_blade_wall': blade_wall, 't2_spear_wall': spear_wall, 't2_weapon_rack': weapon_rack, 't2_sword_table': sword_table, 't2_bow_table': bow_table, 't2_quiver': quiver}
home.OTHER.update(OF)
B, C = list(OF)[:6], list(OF)[6:]


def build_(names, tile):
    def build(mesh, join, paint, spec):
        arms.HIS.clear()
        lay(names)
        v, f, sm = join(shapes.LO)
        return list(arms.HIS), mesh(tile, v, f, sm)
    return build


THINGS = {t: {**hall._all, 'build': build_(n, t), 'poses': poses(n), 'seed': 151 + k, 'cage': .020, 'reach': .055, 'tile': 2048, 'shade': .25} for k, (t, n) in enumerate((('arms_b', B), ('arms_c', C)))}
for t in THINGS.values():
    t.pop('make', None)
