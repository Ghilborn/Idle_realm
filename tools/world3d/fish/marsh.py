"""The five fish of the swamps. Heights and breadths in lengths of the body (without the tail), s = along it from the snout (0) to the root of the tail (1)."""
import numpy as np
from shape import Shape
from paint import Skin, smooth, mix, hexa


def _catfish(id, long, tail, stout=1.0):
    """a head broad and flat, feelers, a bare skin, a small fin of fat before the tail"""
    f = {'id': id, 'long': long,
         'shape': Shape([(0, .016), (.04, .036), (.12, .062), (.24, .094 * stout), (.36, .104 * stout), (.52, .094 * stout), (.70, .074), (.86, .054), (1, .050)],
                        [(0, -.018), (.04, -.040), (.12, -.064), (.24, -.088 * stout), (.38, -.104 * stout), (.52, -.098 * stout), (.70, -.072), (.86, -.050), (1, -.046)],
                        [(0, .038), (.03, .070), (.10, .096), (.20, .104), (.32, .094), (.50, .068), (.70, .042), (.88, .020), (1, .008)], mid=.44, square=.80, body=.84),
         'gill': (.285, .022, -.1), 'nostril': (.050, .030)}
    f['fins'] = {'tail': tail,
                 'dorsal': {'s0': .345, 's1': .445, 'high': [(0, .070), (.18, .112), (.6, .084), (1, .034)], 'sweep': .40, 'rough': 4},
                 'adipose': {'s0': .765, 's1': .850, 'high': [(0, .018), (.5, .042), (1, .040)], 'sweep': .8, 'fine': 9, 'rough': 3},
                 'anal': {'s0': .600, 's1': .860, 'high': [(0, .048), (.25, .078), (.7, .072), (1, .034)], 'sweep': .50, 'rough': 5},
                 'pec': {'s': .290, 'th': -.95, 'long': [(0, .115), (.4, .105), (1, .050)], 'way0': -2, 'way1': 42, 'out': 58, 'rough': 4},
                 'pel': {'s': .560, 'th': -1.20, 'long': [(0, .070), (.5, .074), (1, .044)], 'way0': 18, 'way1': 62, 'out': 36, 'rough': 3}}
    f['barbels'] = [{'s': .040, 'th': .05, 'long': .190, 'out': .85, 'down': .25, 'back': .55, 'thick': .0062},
                    {'s': .050, 'th': -1.05, 'long': .075, 'out': .35, 'down': .85, 'back': .25, 'thick': .0042},
                    {'s': .050, 'th': .85, 'long': .050, 'out': .45, 'down': -.55, 'back': .5, 'thick': .0036}]
    return f


def slime(k, much=.22):
    g = k.noise(1.8, 1.8)
    k.col = np.clip(k.col * (1 + (g - .5) * .16)[..., None], 0, 1)
    k.high += (k.noise(5, 4) - .5) * .10
    k.shine += much


def bullhead():
    f = _catfish('bullhead', .30, {'edge': [(0, .97), (.2, 1.0), (.5, .93), (.8, 1.0), (1, .97)], 'high': [(0, .098), (.2, .072), (.5, .002), (.8, -.070), (1, -.094)]}, 1.12)

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'ecd996'), (-.70, 'e2c56c'), (-.42, 'b39447'), (-.05, '7c6634'), (.35, '5a4a28'), (.72, '3e351f'), (1, '2a2517')])
        k.dab(smooth(.52, .72, k.noise(20, 14)) * smooth(-.45, -.1, k.h), '2c2514', .55)
        k.dab(smooth(.56, .74, k.noise(13, 10)) * smooth(-.5, -.1, k.h), '9a8040', .35)
        slime(k)
        k.lateral('2a2313', .35)
        k.face((.120, .036, .0150), iris='8a7434', mouth=[(.0, .000), (.02, -.014), (.045, -.022), (.085, -.026)], lip='c2a860', cheek=.22, pupil=.60)
        o = dict(root='5e4d2a', edge='3f3520', rays=14, dark_ray=.20)
        return k.done({'tail': dict(o, rays=18), 'dorsal': dict(o, rays=9), 'dorsal2': dict(o, rays=2, dark_ray=.05, ragged=0.0), 'anal': dict(o, rays=18, root='8a7038'), 'pec': o, 'pel': dict(o, root='a98d4c', edge='6a5930')})
    f['skin'] = skin
    return f


def crappie():
    f = {'id': 'crappie', 'long': .30,
         'shape': Shape([(0, .004), (.04, .036), (.11, .084), (.20, .138), (.32, .194), (.45, .208), (.60, .172), (.77, .096), (.90, .060), (1, .062)],
                        [(0, -.022), (.04, -.056), (.11, -.098), (.22, -.152), (.37, -.198), (.52, -.198), (.67, -.152), (.81, -.086), (.91, -.060), (1, -.061)],
                        [(0, .012), (.04, .030), (.12, .050), (.25, .064), (.42, .066), (.62, .050), (.82, .026), (.94, .013), (1, .007)], mid=.50, body=.82),
         'gill': (.285, .036, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .96), (.5, .80), (.8, .96), (1, 1.0)], 'high': [(0, .148), (.2, .098), (.5, .002), (.8, -.096), (1, -.146)]},
                 'dorsal': {'s0': .375, 's1': .765, 'high': [(0, .050), (.18, .085), (.38, .110), (.60, .158), (.82, .138), (1, .050)], 'sweep': .55, 'rough': 7},
                 'anal': {'s0': .475, 's1': .790, 'high': [(0, .050), (.20, .088), (.50, .148), (.80, .130), (1, .050)], 'sweep': .58, 'rough': 6},
                 'pec': {'s': .310, 'th': -.45, 'long': [(0, .130), (.4, .130), (1, .070)], 'way0': -10, 'way1': 36, 'out': 34, 'rough': 4},
                 'pel': {'s': .345, 'th': -1.22, 'long': [(0, .135), (.5, .115), (1, .060)], 'way0': 34, 'way1': 72, 'out': 18, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f0f0e0'), (-.62, 'e6e8d4'), (-.25, 'cdd3bc'), (.12, 'a9b397'), (.46, '76856a'), (.76, '475645'), (1, '2b3830')])
        n, m = k.noise(9, 7), k.noise(30, 26)
        k.dab(smooth(.50, .62, n * .7 + m * .3) * smooth(-.80, -.45, k.h) * (1 - k.head * .5), '1d2a24', .84)
        k.dab(smooth(.55, .70, m) * (1 - k.head), '9fb8a8', .18)
        k.scales(40, deep=.24, edge='1c2620', shimmer=.20)
        k.dab(k.head * smooth(.3, .8, k.h), '35443a', .5)
        k.face((.108, .034, .0305), iris='c8b45c', mouth=[(.0, .006), (.03, -.014), (.066, -.044)], lip='a4ab8e')
        o = dict(root='6d7a64', edge='8c9880', rays=20, dark_ray=.20, clear=.2, spots=['1b2721', 130, 5.6, .86])
        return k.done({'tail': dict(o, spots=['1b2721', 120, 5.6, .84]), 'dorsal': dict(o, rays=18, spiny=.05), 'anal': dict(o, rays=18, spots=['1b2721', 46, 5.2, .84]),
                       'pec': dict(root='b9bf9c', edge='c8cdb0', rays=14, dark_ray=.18, clear=.45), 'pel': dict(root='6c7864', edge='4b574a', rays=10, dark_ray=.20, clear=.1)})
    f['skin'] = skin
    return f


def bowfin():
    f = {'id': 'bowfin', 'long': .60,
         'shape': Shape([(0, .018), (.04, .036), (.12, .058), (.22, .078), (.36, .088), (.54, .086), (.72, .074), (.88, .060), (1, .058)],
                        [(0, -.018), (.04, -.040), (.12, -.060), (.24, -.082), (.40, -.090), (.56, -.086), (.74, -.068), (.88, -.052), (1, -.048)],
                        [(0, .020), (.04, .042), (.12, .060), (.24, .070), (.42, .070), (.60, .058), (.78, .036), (.92, .018), (1, .008)], mid=.50, square=.84, body=.875),
         'gill': (.238, .018, -.1)}
    f['fins'] = {'tail': {'edge': [(0, .62), (.14, .84), (.34, .98), (.56, 1.0), (.80, .88), (1, .62)], 'high': [(0, .094), (.14, .088), (.34, .046), (.56, -.008), (.80, -.060), (1, -.080)], 'bend': .9},
                 'dorsal': {'s0': .325, 's1': .955, 'high': [(0, .026), (.08, .056), (.5, .060), (.92, .058), (1, .030)], 'sweep': .55, 'fine': 31, 'rough': 8},
                 'anal': {'s0': .680, 's1': .790, 'high': [(0, .040), (.3, .062), (.7, .054), (1, .024)], 'sweep': .55, 'rough': 3},
                 'pec': {'s': .250, 'th': -.95, 'long': [(0, .090), (.4, .100), (1, .060)], 'way0': 0, 'way1': 52, 'out': 46, 'rough': 4},
                 'pel': {'s': .485, 'th': -1.20, 'long': [(0, .070), (.5, .074), (1, .046)], 'way0': 18, 'way1': 62, 'out': 34, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'dcd9a4'), (-.66, 'c6c684'), (-.32, '92985a'), (.05, '6b743e'), (.42, '4e5831'), (.74, '384124'), (1, '272e1a')])
        k.dab(smooth(.50, .62, k.noise(13, 9)) * smooth(-.62, -.25, k.h) * (1 - k.head), '252c17', .66)
        k.dab(smooth(.56, .70, k.noise(9, 6)) * smooth(-.6, -.2, k.h) * (1 - k.head), 'a6ab62', .35)
        k.scales(30, deep=.32, edge='181c0e', shimmer=.12)
        for h, t in ((.20, '262c18'), (-.16, '262c18')):  # the dark streaks across its cheek
            k.dab(k.head * np.exp(-((k.h - h) / .09) ** 2) * smooth(.10, .14, k.s), t, .62)
        k.dab(k.head * smooth(-.35, -.7, k.h), 'c9d09a', .4)
        k.face((.090, .026, .0150), iris='c08a34', mouth=[(.0, -.002), (.04, -.016), (.09, -.026), (.140, -.036)], lip='b6ba7e')
        o = dict(root='4f5a33', edge='5f6b3c', rays=40, dark_ray=.26, band=[['222815', .30, .48, .55], ['222815', .78, .95, .5]])
        g = dict(root='5c8f58', edge='4a8a56', rays=13, dark_ray=.22)
        t = k.done({'tail': dict(o, rays=24), 'dorsal': o, 'anal': g, 'pec': g, 'pel': g})
        col = t[0]  # a black eye ringed with orange at the root of its tail
        from paint import BODY, FINS, W, H
        a, b = FINS['tail']
        yy, xx = np.mgrid[0:H - BODY, 0:b - a]
        d = np.hypot((xx - (b - a) * .20) / 26, (yy - 36) / 15)
        for out, inn, c in ((1.9, 1.4, 'e39a3c'), (1.15, .9, '0d0f0a')):
            col[BODY:, a:b, :3] = mix(col[BODY:, a:b, :3], hexa(c), smooth(out, inn, d) * .92)
        return t
    f['skin'] = skin
    return f


def eel():
    f = {'id': 'eel', 'long': .80,
         'shape': Shape([(0, .008), (.03, .018), (.08, .026), (.16, .033), (.30, .037), (.50, .036), (.72, .029), (.90, .018), (1, .010)],
                        [(0, -.012), (.03, -.020), (.08, -.028), (.16, -.034), (.30, -.038), (.50, -.036), (.72, -.028), (.90, -.016), (1, -.009)],
                        [(0, .010), (.03, .018), (.08, .025), (.16, .031), (.30, .034), (.50, .031), (.72, .022), (.90, .011), (1, .005)], mid=.5, square=.96, body=.93),
         'gill': (.138, .006, -.1), 'nostril': (.010, .004)}
    f['wave'] = (.040, 1.25)
    f['rings'] = [0, .03, .14, .32, .50, .68, .84, 1.0]
    f['fins'] = {'tail': {'root': .985, 'edge': [(0, .70), (.25, .92), (.5, 1.0), (.75, .92), (1, .70)], 'high': [(0, .020), (.25, .016), (.5, 0.0), (.75, -.016), (1, -.020)]},
                 'dorsal': {'s0': .300, 's1': .995, 'high': [(0, .004), (.10, .018), (.5, .024), (.9, .022), (1, .012)], 'sweep': .5, 'fine': 31, 'rough': 9},
                 'anal': {'s0': .440, 's1': .995, 'high': [(0, .004), (.10, .017), (.5, .022), (.9, .020), (1, .012)], 'sweep': .5, 'fine': 31, 'rough': 8},
                 'pec': {'s': .145, 'th': -.25, 'long': [(0, .036), (.4, .046), (1, .030)], 'way0': -14, 'way1': 38, 'out': 42, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f1e7bd'), (-.62, 'e9d998'), (-.28, 'c3ac5c'), (.05, '857a3e'), (.38, '59562f'), (.70, '3c3d25'), (1, '2a2c1d')])
        k.dab(smooth(.55, .75, k.noise(26, 12)) * smooth(-.2, .2, k.h), '2a2b19', .4)
        slime(k, .40)
        k.lateral('d6cd90', .30)
        k.face((.046, .010, .0078), iris='d6b04a', mouth=[(.0, -.002), (.02, -.007), (.050, -.012)], lip='b0a25a', cheek=.16)
        o = dict(root='5d5830', edge='6f6838', rays=70, dark_ray=.14, clear=.1)
        return k.done({'tail': dict(o, rays=14), 'dorsal': o, 'anal': dict(o, root='bba65e', edge='b9a868', rays=60), 'pec': dict(o, rays=11, root='8b7f45', edge='a69a5c')})
    f['skin'] = skin
    return f


def alligator_gar():
    f = {'id': 'alligator_gar', 'long': 1.50,
         'shape': Shape([(0, .010), (.05, .012), (.12, .016), (.18, .030), (.25, .050), (.38, .066), (.56, .068), (.74, .060), (.90, .040), (1, .036)],
                        [(0, -.014), (.05, -.017), (.12, -.024), (.18, -.038), (.26, -.056), (.40, -.068), (.58, -.068), (.76, -.056), (.90, -.036), (1, -.030)],
                        [(0, .024), (.05, .027), (.12, .030), (.18, .042), (.26, .054), (.42, .062), (.60, .058), (.78, .040), (.92, .020), (1, .009)], mid=.50, square=.80, body=.875),
         'gill': (.262, .014, -.1), 'nostril': (.012, .008)}
    f['fins'] = {'tail': {'edge': [(0, .66), (.14, .86), (.34, .98), (.56, 1.0), (.80, .86), (1, .62)], 'high': [(0, .084), (.14, .080), (.34, .044), (.56, -.006), (.80, -.056), (1, -.074)], 'bend': .9},
                 'dorsal': {'s0': .810, 's1': .900, 'high': [(0, .050), (.25, .088), (.7, .070), (1, .026)], 'sweep': .60, 'rough': 4},
                 'anal': {'s0': .785, 's1': .875, 'high': [(0, .046), (.25, .084), (.7, .066), (1, .024)], 'sweep': .62, 'rough': 4},
                 'pec': {'s': .275, 'th': -.98, 'long': [(0, .080), (.4, .088), (1, .052)], 'way0': 0, 'way1': 48, 'out': 48, 'rough': 4},
                 'pel': {'s': .530, 'th': -1.18, 'long': [(0, .072), (.5, .076), (1, .046)], 'way0': 16, 'way1': 58, 'out': 36, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'e9e1be'), (-.66, 'd8cc9c'), (-.32, 'a3996a'), (.05, '766f49'), (.42, '575337'), (.74, '403e2a'), (1, '2e2d20')])
        k.dab(smooth(.50, .75, k.noise(30, 18)), '4a4630', .30)
        # its armour: rhombs of bone in slanting rows
        ly = f['shape'].round_mid()
        n = 22
        a, b = k.s / ly * n, k.v * n
        p, q = a * .62 + b * .5, a * .62 - b * .5
        fp, fq = np.modf(p + 99)[0], np.modf(q + 99)[0]
        rim = np.minimum(np.minimum(fp, 1 - fp), np.minimum(fq, 1 - fq))
        on = 1 - k.head
        plate = smooth(.02, .16, rim)
        rnd = np.modf(np.sin(np.floor(p) * 12.7 + np.floor(q) * 78.2) * 43758.5)[0]
        k.col = mix(k.col, hexa('211e12'), on * (1 - plate) * .62)
        k.col = np.clip(k.col * (1 + on * plate * (.10 + .16 * rnd))[..., None], 0, 1)
        k.high += on * plate * .55
        k.shine += on * plate * .25
        k.spots(34, .0120, '221f13', lambda s, h: smooth(.45, .75, s) * smooth(-.6, -.2, h), much=.70)
        g = k.noise(3, 2)
        k.col = np.clip(k.col * (1 + k.head * (g - .5) * .5)[..., None], 0, 1)
        k.face((.178, .016, .0098), iris='cfa83c', mouth=[(.0, -.004), (.06, -.006), (.12, -.011), (.170, -.022)], lip='c6bb8c', cheek=.25)
        teeth = np.modf(k.s * 62)[0]
        k.dab(smooth(.34, .14, np.abs(teeth - .5)) * smooth(.0052, .0020, np.abs(k.y + .0035 + .04 * np.maximum(k.s - .05, 0))) * smooth(.165, .155, k.s) * smooth(.006, .012, k.s), 'f3eed6', .95)
        o = dict(root='6a6344', edge='7c6a44', rays=14, dark_ray=.24, spots=['2a2615', 26, 8.0, .72])
        return k.done({'tail': dict(o, rays=18, spots=['2a2615', 30, 8.5, .74]), 'dorsal': o, 'anal': o, 'pec': dict(o, spots=None, root='8a7f58'), 'pel': dict(o, spots=None, root='9a8f66')})
    f['skin'] = skin
    return f


ALL = [bullhead, crappie, bowfin, eel, alligator_gar]
