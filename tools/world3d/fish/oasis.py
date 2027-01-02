"""The five fish of the oases. Heights and breadths in lengths of the body (without the tail), s = along it from the snout (0) to the root of the tail (1)."""
import numpy as np
from shape import Shape
from paint import Skin, smooth, mix, hexa
from lake import bars
from marsh import _catfish, slime


def _cichlid(id, long, brow=0.0):
    f = {'id': id, 'long': long,
         'shape': Shape([(0, .010), (.04, .050 + brow * .3), (.11, .112 + brow), (.21, .172 + brow * .8), (.34, .204), (.48, .196), (.64, .148), (.80, .086), (.92, .062), (1, .064)],
                        [(0, -.018), (.04, -.050), (.12, -.090), (.25, -.142), (.40, -.170), (.55, -.160), (.70, -.120), (.84, -.072), (.93, -.059), (1, -.061)],
                        [(0, .014), (.04, .036), (.12, .062), (.25, .082), (.42, .082), (.62, .062), (.82, .032), (.94, .015), (1, .008)], mid=.48, body=.83),
         'gill': (.292, .036, -.1)}
    f['fins'] = {'tail': {'edge': [(0, .96), (.25, 1.0), (.5, .98), (.75, 1.0), (1, .96)], 'high': [(0, .118), (.25, .068), (.5, .002), (.75, -.066), (1, -.114)]},
                 'dorsal': {'s0': .275, 's1': .850, 'high': [(0, .050), (.15, .086), (.50, .092), (.76, .118), (.90, .120), (1, .030)], 'sweep': .62, 'fine': 27, 'rough': 7},
                 'anal': {'s0': .630, 's1': .835, 'high': [(0, .054), (.35, .092), (.78, .120), (1, .030)], 'sweep': .72, 'rough': 5},
                 'pec': {'s': .318, 'th': -.50, 'long': [(0, .175), (.35, .150), (1, .066)], 'way0': -6, 'way1': 34, 'out': 34, 'rough': 4},
                 'pel': {'s': .365, 'th': -1.22, 'long': [(0, .155), (.5, .115), (1, .056)], 'way0': 30, 'way1': 66, 'out': 20, 'rough': 3}}
    return f


def tilapia():
    f = _cichlid('tilapia', .34)

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f0e9d6'), (-.60, 'e3dcc4'), (-.22, 'c4c0a6'), (.15, 'a09d84'), (.50, '78786a'), (.78, '55584f'), (1, '3b3f3a')])
        k.dab(smooth(-.2, -.75, k.h) * smooth(.65, .30, k.s), 'd99a84', .38)
        wob = k.noise(30, 22) - .5
        bars(k, [(.345, .020), (.435, .020), (.525, .020), (.615, .019), (.705, .018), (.795, .016), (.885, .015)], '33372f', .46, wob, low=-.55)
        k.scales(28, deep=.36, edge='24261e', shimmer=.16)
        k.dab(k.head * smooth(.1, .7, k.h), '565a4e', .4)
        k.face((.128, .058, .0235), iris='c98a3a', mouth=[(.0, -.004), (.03, -.020), (.060, -.036)], lip='c5b698')
        d = np.hypot((k.s - .300) / .018, (k.y - .030) / .020)
        k.dab(smooth(1.2, .7, d), '1d211d', .7)
        o = dict(root='77786a', edge='8d8a78', rays=20, dark_ray=.20, clear=.1)
        return k.done({'tail': dict(o, band=[['43463c', .18, .26, .6], ['43463c', .38, .46, .6], ['43463c', .58, .66, .6], ['43463c', .78, .84, .5]], tip='c8694e'),
                       'dorsal': dict(o, rays=22, spiny=.08, tip='b8604a', band=[['43463c', .35, .45, .4], ['43463c', .62, .70, .4]]), 'anal': dict(o, rays=14),
                       'pec': dict(root='d2b698', edge='dcc8b0', rays=14, dark_ray=.16, clear=.45), 'pel': dict(root='b7a892', edge='8f8877', rays=10, dark_ray=.2)})
    f['skin'] = skin
    return f


def catfish():
    f = _catfish('catfish', .85, {'edge': [(0, 1.0), (.2, .90), (.5, .60), (.8, .90), (1, 1.0)], 'high': [(0, .124), (.2, .080), (.5, .002), (.8, -.078), (1, -.118)]}, .95)

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f4f1ea'), (-.62, 'e9e5da'), (-.30, 'c0bdb0'), (.05, '8b8d86'), (.38, '666b69'), (.72, '484e50'), (1, '33393c')])
        k.spots(70, .0060, '262b2c', lambda s, h: smooth(-.35, -.1, h) * smooth(.9, .7, h) * smooth(.28, .36, s), much=.72)
        slime(k, .30)
        k.lateral('3c4244', .35)
        k.face((.125, .034, .0135), iris='b6a468', mouth=[(.0, .000), (.02, -.014), (.045, -.022), (.085, -.026)], lip='d8d0c0', cheek=.18, pupil=.60)
        o = dict(root='646a68', edge='474d4e', rays=14, dark_ray=.20)
        return k.done({'tail': dict(o, rays=20), 'dorsal': dict(o, rays=9), 'dorsal2': dict(o, rays=2, dark_ray=.05, ragged=0.0), 'anal': dict(o, rays=22, root='a9a89c', edge='6c706c'), 'pec': o, 'pel': dict(o, root='cfcabc', edge='9a9a90')})
    f['skin'] = skin
    return f


def barbel():
    f = {'id': 'barbel', 'long': .58,
         'shape': Shape([(0, .008), (.04, .026), (.12, .058), (.22, .090), (.34, .110), (.46, .108), (.62, .084), (.80, .054), (.92, .040), (1, .042)],
                        [(0, -.022), (.04, -.036), (.12, -.050), (.24, -.066), (.40, -.076), (.56, -.076), (.72, -.064), (.85, -.045), (.93, -.038), (1, -.039)],
                        [(0, .014), (.04, .032), (.12, .052), (.24, .066), (.42, .068), (.62, .054), (.82, .028), (.94, .013), (1, .007)], mid=.40, square=.84, body=.85),
         'gill': (.218, .018, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .88), (.5, .54), (.8, .86), (1, .96)], 'high': [(0, .124), (.2, .076), (.5, .002), (.8, -.072), (1, -.112)]},
                 'dorsal': {'s0': .395, 's1': .525, 'high': [(0, .100), (.12, .126), (.5, .076), (1, .040)], 'sweep': .46, 'rough': 4},
                 'anal': {'s0': .740, 's1': .810, 'high': [(0, .070), (.3, .106), (.7, .074), (1, .030)], 'sweep': .7, 'rough': 3},
                 'pec': {'s': .232, 'th': -1.0, 'long': [(0, .120), (.4, .112), (1, .056)], 'way0': 2, 'way1': 44, 'out': 52, 'rough': 4},
                 'pel': {'s': .465, 'th': -1.22, 'long': [(0, .092), (.5, .088), (1, .050)], 'way0': 20, 'way1': 62, 'out': 34, 'rough': 3}}
    f['barbels'] = [{'s': .022, 'th': -.75, 'long': .048, 'out': .30, 'down': .85, 'back': .25, 'thick': .0042}, {'s': .068, 'th': -.72, 'long': .058, 'out': .38, 'down': .80, 'back': .35, 'thick': .0046}]

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f6efd8'), (-.66, 'f0e2b6'), (-.32, 'ddc07a'), (.04, 'bd9650'), (.38, '91703a'), (.72, '64502d'), (1, '45391f')])
        k.dab(smooth(.60, .78, k.noise(6, 5)) * smooth(-.1, .3, k.h), '4a3a1c', .40)
        k.scales(40, deep=.34, edge='33270f', shimmer=.16)
        k.lateral('5c4620', .30)
        k.dab(k.head * smooth(.0, .6, k.h), '755a2e', .4)
        k.face((.110, .022, .0150), iris='c98f34', mouth=[(.0, -.016), (.025, -.029), (.055, -.034)], lip='ecc69a', cheek=.22)
        red = dict(root='d98a4a', edge='d06a34', rays=13, dark_ray=.20, clear=.12)
        return k.done({'tail': dict(root='a67c40', edge='b8683a', rays=22, dark_ray=.22, tip='6e4424'), 'dorsal': dict(root='8d7040', edge='8a5c36', rays=12, dark_ray=.24), 'anal': red, 'pec': red, 'pel': red})
    f['skin'] = skin
    return f


def cichlid():
    f = _cichlid('cichlid', .26, .018)

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f2c53c'), (-.62, 'f0b62e'), (-.25, '7fb6b0'), (.10, '3b93b8'), (.45, '2a72a8'), (.78, '1f4f86'), (1, '16345e')])
        wob = k.noise(26, 20) - .5
        bars(k, [(.345, .024), (.455, .025), (.565, .024), (.675, .022), (.785, .019), (.890, .016)], '10233f', .82, wob, low=-.70, lean=.0)
        k.dab(smooth(-.05, -.55, k.h) * smooth(.62, .34, k.s), 'f6c234', .60)
        k.scales(30, deep=.30, edge='0d1c33', shimmer=.22)
        k.dab(k.head * smooth(-.3, .5, k.h), '1f5f92', .55)
        for y0 in (.085, .020, -.040):  # bright lines over its face
            k.dab(k.head * np.exp(-((k.y - y0 - .25 * (k.s - .14)) / .0060) ** 2) * smooth(.07, .12, k.s), '6fe0e6', .70)
        k.face((.132, .058, .0265), iris='e8b02c', mouth=[(.0, -.004), (.03, -.020), (.060, -.036)], lip='79c6d2')
        o = dict(root='2a6fa4', edge='3a8fc0', rays=20, dark_ray=.18, spots=['8fe6ea', 60, 3.6, .7])
        egg = ['f4a52a', 5, 9.0, .95]
        return k.done({'tail': dict(o, tip='e2622c'), 'dorsal': dict(o, rays=22, spiny=.08, tip='ee7a2c'), 'anal': dict(o, rays=13, spots=egg, tip='16345e'),
                       'pec': dict(root='d9c25a', edge='e6d88c', rays=14, dark_ray=.16, clear=.45), 'pel': dict(root='14284a', edge='1f4f86', rays=10, tip='8fd8e4')})
    f['skin'] = skin
    return f


def golden_mahseer():
    f = {'id': 'golden_mahseer', 'long': .95,
         'shape': Shape([(0, .010), (.03, .030), (.09, .058), (.18, .090), (.30, .118), (.43, .122), (.60, .100), (.78, .066), (.91, .046), (1, .048)],
                        [(0, -.020), (.03, -.040), (.09, -.062), (.20, -.088), (.36, -.108), (.52, -.106), (.68, -.084), (.82, -.056), (.92, -.044), (1, -.046)],
                        [(0, .018), (.03, .036), (.09, .056), (.20, .074), (.38, .080), (.58, .064), (.80, .033), (.93, .015), (1, .008)], mid=.48, body=.84),
         'gill': (.232, .024, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .86), (.5, .48), (.8, .86), (1, 1.0)], 'high': [(0, .150), (.2, .096), (.5, .002), (.8, -.092), (1, -.144)]},
                 'dorsal': {'s0': .400, 's1': .530, 'high': [(0, .104), (.12, .132), (.5, .084), (1, .042)], 'sweep': .48, 'rough': 4},
                 'anal': {'s0': .735, 's1': .810, 'high': [(0, .072), (.3, .108), (.7, .076), (1, .030)], 'sweep': .7, 'rough': 3},
                 'pec': {'s': .248, 'th': -1.0, 'long': [(0, .135), (.4, .125), (1, .062)], 'way0': 2, 'way1': 46, 'out': 48, 'rough': 4},
                 'pel': {'s': .455, 'th': -1.22, 'long': [(0, .110), (.5, .104), (1, .058)], 'way0': 20, 'way1': 62, 'out': 32, 'rough': 3}}
    f['barbels'] = [{'s': .020, 'th': -.60, 'long': .050, 'out': .32, 'down': .80, 'back': .35, 'thick': .0042}, {'s': .060, 'th': -.70, 'long': .060, 'out': .40, 'down': .75, 'back': .45, 'thick': .0042}]

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'fff0c6'), (-.62, 'fbdc86'), (-.24, 'eeb63c'), (.14, 'd6942a'), (.46, '9c7428'), (.76, '5f5426'), (1, '3c3a1e')])
        k.scales(15, deep=.42, edge='4a3208', shimmer=.20)
        k.col = np.clip(k.col + (k.scale_rim * .12)[..., None] * np.array([1, .72, .25]), 0, 1)
        k.shine += .20
        k.lateral('fff0b0', .25)
        k.dab(k.head * smooth(.1, .7, k.h), '6a5a28', .5)
        k.dab(k.head * smooth(-.1, -.6, k.h), 'fbe3a4', .4)
        k.face((.104, .024, .0165), iris='f0c048', mouth=[(.0, -.006), (.03, -.026), (.066, -.040)], lip='f6cf8a', cheek=.20)
        o = dict(root='f0982a', edge='e2661c', rays=15, dark_ray=.20, clear=.10, tip='f8c860')
        return k.done({'tail': dict(o, rays=24), 'dorsal': dict(o, root='b98a34', rays=12), 'anal': o, 'pec': o, 'pel': o})
    f['skin'] = skin
    return f


ALL = [tilapia, catfish, barbel, cichlid, golden_mahseer]
