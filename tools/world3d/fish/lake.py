"""The five fish of the lakes and ponds. Heights and breadths in lengths of the body (without the tail), s = along it from the snout (0) to the root of the tail (1)."""
import numpy as np
from shape import Shape
from paint import Skin, smooth, mix, hexa


def bars(k, at, tone, much, wob, low=-.6, lean=.02, top=1.2):
    """dark bands across its flanks: at = [(s, half as wide), ...]"""
    for i, (s, w) in enumerate(at):
        d = np.abs(k.s + wob * .035 - s - lean * (1 - k.h)) / (w * (1.0 - .45 * smooth(.4, low, k.h)))
        k.dab(smooth(1.3, .45, d) * smooth(low - .15, low + .3, k.h + wob * .5) * smooth(top + .2, top - .1, k.h) * (1 - k.head), tone, much)


def bluegill():
    f = {'id': 'bluegill', 'long': .22,
         'shape': Shape([(0, .010), (.04, .052), (.12, .125), (.24, .208), (.38, .250), (.52, .238), (.68, .170), (.82, .092), (.93, .064), (1, .066)],
                        [(0, -.014), (.04, -.050), (.12, -.112), (.25, -.180), (.40, -.218), (.55, -.205), (.70, -.142), (.83, -.080), (.93, -.060), (1, -.062)],
                        [(0, .010), (.04, .034), (.12, .064), (.25, .086), (.40, .088), (.60, .064), (.80, .032), (.93, .015), (1, .008)], mid=.50, body=.82),
         'gill': (.290, .040, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .96), (.5, .80), (.8, .96), (1, 1.0)], 'high': [(0, .145), (.2, .095), (.5, .002), (.8, -.092), (1, -.140)]},
                 'dorsal': {'s0': .27, 's1': .62, 'high': [(0, .050), (.15, .090), (.5, .094), (.85, .078), (1, .070)], 'sweep': .40, 'rough': 6},
                 'dorsal2': {'s0': .61, 's1': .83, 'high': [(0, .078), (.3, .125), (.7, .105), (1, .045)], 'sweep': .60, 'rough': 4},
                 'anal': {'s0': .58, 's1': .82, 'high': [(0, .060), (.35, .112), (.7, .100), (1, .045)], 'sweep': .62, 'rough': 4},
                 'pec': {'s': .315, 'th': -.40, 'long': [(0, .150), (.35, .145), (1, .070)], 'way0': -18, 'way1': 30, 'out': 36, 'rough': 4},
                 'pel': {'s': .36, 'th': -1.20, 'long': [(0, .140), (.5, .115), (1, .060)], 'way0': 35, 'way1': 72, 'out': 18, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'e59a3c'), (-.70, 'dd8a34'), (-.40, 'b98a48'), (-.08, '7f8553'), (.30, '566a4c'), (.66, '36493d'), (1, '26342e')])
        front = smooth(.60, .28, k.s)
        k.dab(smooth(-.10, -.62, k.h) * front, 'd9711f', .72)
        k.dab(smooth(.05, -.5, k.h) * (1 - front), 'a8a468', .55)
        wob = k.noise(36, 24) - .5
        bars(k, [(.37, .026), (.47, .026), (.57, .025), (.67, .023), (.77, .021), (.87, .020)], '24342c', .55, wob, low=-.45)
        k.scales(36, deep=.34, edge='17201b', shimmer=.15)
        k.dab(smooth(.3, .9, k.noise(28, 18)) * smooth(-.5, .0, k.h) * smooth(.7, .3, k.h), '6c8fa8', .28)  # a breath of blue
        k.dab(k.head * smooth(.1, .7, k.h), '2c4038', .5)
        k.dab(k.head * np.exp(-((k.y + .075 + .10 * (k.s - .2)) / .014) ** 2) * smooth(.04, .10, k.s), '4f9ac0', .62)
        k.dab(k.head * np.exp(-((k.y + .112 + .14 * (k.s - .2)) / .010) ** 2) * smooth(.05, .12, k.s), '56a5c8', .50)
        k.face((.120, .040, .0330), iris='b8622a', mouth=[(.0, -.004), (.03, -.016), (.062, -.040)], lip='8c8456')
        d = np.hypot((k.s - .318) / .030, (k.y - .034) / .026)  # the dark flap at its gills
        k.dab(smooth(1.1, .8, d), '0b0f12', .95)
        o = dict(root='5f6c4c', edge='6f7a58', ray='2f3a2c', clear=.25)
        return k.done({'tail': dict(o, rays=20, tip='8c8a62'), 'dorsal': dict(o, rays=12, spiny=.12), 'dorsal2': dict(o, rays=12, blotch=['10161a', .78, .30, .20, .24, .85]),
                       'anal': dict(root='8a7a44', edge='6b6b4a', rays=12, dark_ray=.24, clear=.2), 'pec': dict(root='c9a45c', edge='d8c088', rays=14, dark_ray=.18, clear=.5),
                       'pel': dict(root='c07a34', edge='4a4a38', rays=10, dark_ray=.22)})
    f['skin'] = skin
    return f


def largemouth_bass():
    f = {'id': 'largemouth_bass', 'long': .42,
         'shape': Shape([(0, .018), (.04, .044), (.12, .080), (.22, .118), (.34, .146), (.47, .148), (.63, .118), (.80, .074), (.92, .054), (1, .056)],
                        [(0, -.022), (.04, -.055), (.10, -.088), (.22, -.128), (.38, -.148), (.53, -.140), (.68, -.106), (.82, -.066), (.92, -.051), (1, -.053)],
                        [(0, .022), (.04, .046), (.12, .068), (.25, .084), (.42, .084), (.60, .066), (.80, .033), (.93, .016), (1, .008)], mid=.50, body=.84),
         'gill': (.295, .030, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .97), (.5, .82), (.8, .97), (1, 1.0)], 'high': [(0, .126), (.2, .086), (.5, .002), (.8, -.084), (1, -.122)]},
                 'dorsal': {'s0': .345, 's1': .575, 'high': [(0, .030), (.25, .072), (.55, .068), (.85, .036), (1, .012)], 'sweep': .45, 'rough': 6},
                 'dorsal2': {'s0': .590, 's1': .800, 'high': [(0, .055), (.25, .108), (.65, .092), (1, .035)], 'sweep': .55, 'rough': 4},
                 'anal': {'s0': .655, 's1': .800, 'high': [(0, .050), (.3, .092), (.7, .078), (1, .030)], 'sweep': .6, 'rough': 4},
                 'pec': {'s': .322, 'th': -.55, 'long': [(0, .098), (.4, .120), (1, .070)], 'way0': -8, 'way1': 46, 'out': 40, 'rough': 4},
                 'pel': {'s': .37, 'th': -1.22, 'long': [(0, .100), (.5, .095), (1, .055)], 'way0': 32, 'way1': 70, 'out': 24, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f2efdc'), (-.68, 'e9e5c8'), (-.34, 'c5c790'), (.02, '97a557'), (.34, '6b8038'), (.68, '45592a'), (1, '2c3b1f')])
        n = k.noise(16, 10) - .5
        mid = np.exp(-((k.h - .03 + n * .34) / (.15 + .05 * np.sin(k.s * 47))) ** 2)
        k.dab(mid * smooth(.20, .34, k.s) * smooth(1.01, .96, k.s), '1b2613', .88)  # the broad ragged band along it
        k.dab(np.exp(-((k.y - .010 - .10 * (.13 - k.s)) / .009) ** 2) * k.head * smooth(.14, .17, k.s), '1f2a16', .6)
        k.dab(smooth(.60, .78, k.noise(10, 7)) * smooth(.25, .5, k.h) * (1 - k.head), '27351b', .55)
        k.scales(44, deep=.28, edge='1c2413', shimmer=.13)
        k.spots(70, .0055, '5f7038', lambda s, h: float(s > .3) * smooth(-.70, -.5, h) * smooth(-.15, -.35, h), much=.6)
        k.dab(k.head * smooth(.1, .6, k.h), '46592b', .4)
        k.face((.118, .036, .0215), iris='a97a2e', mouth=[(.0, .002), (.04, -.016), (.09, -.033), (.150, -.052)], lip='b9bd86')
        o = dict(root='66743a', edge='7f8a52', ray='37431f', clear=.25)
        return k.done({'tail': dict(o, rays=22, tip='4d5a30'), 'dorsal': dict(o, rays=10, spiny=.20), 'dorsal2': dict(o, rays=13), 'anal': dict(root='9fa56c', edge='8b9560', rays=12, dark_ray=.22, clear=.2),
                       'pec': dict(root='b7b87e', edge='c9c894', rays=14, dark_ray=.18, clear=.45), 'pel': dict(root='ced0a4', edge='b6ba88', rays=10, dark_ray=.20, clear=.2)})
    f['skin'] = skin
    return f


def walleye():
    f = {'id': 'walleye', 'long': .55,
         'shape': Shape([(0, .012), (.04, .030), (.12, .058), (.22, .088), (.34, .108), (.48, .106), (.64, .086), (.80, .058), (.92, .040), (1, .042)],
                        [(0, -.016), (.04, -.036), (.12, -.062), (.24, -.088), (.40, -.104), (.55, -.100), (.70, -.078), (.83, -.052), (.92, -.040), (1, -.041)],
                        [(0, .012), (.04, .030), (.12, .050), (.25, .064), (.42, .068), (.62, .054), (.82, .027), (.94, .013), (1, .007)], mid=.50, body=.85),
         'gill': (.262, .020, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .92), (.5, .68), (.8, .92), (1, 1.0)], 'high': [(0, .118), (.2, .074), (.5, .002), (.8, -.074), (1, -.114)]},
                 'dorsal': {'s0': .315, 's1': .545, 'high': [(0, .040), (.18, .094), (.45, .096), (.8, .050), (1, .014)], 'sweep': .42, 'rough': 6},
                 'dorsal2': {'s0': .605, 's1': .800, 'high': [(0, .066), (.2, .088), (.6, .060), (1, .028)], 'sweep': .50, 'rough': 4},
                 'anal': {'s0': .655, 's1': .780, 'high': [(0, .056), (.25, .080), (.6, .056), (1, .026)], 'sweep': .6, 'rough': 3},
                 'pec': {'s': .280, 'th': -.75, 'long': [(0, .088), (.4, .100), (1, .055)], 'way0': 0, 'way1': 46, 'out': 42, 'rough': 4},
                 'pel': {'s': .345, 'th': -1.20, 'long': [(0, .096), (.5, .090), (1, .050)], 'way0': 28, 'way1': 66, 'out': 26, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f6f4e8'), (-.66, 'f0ebd2'), (-.34, 'd8c684'), (.02, 'b39a45'), (.38, '87732c'), (.72, '584c20'), (1, '3a3319')])
        k.dab(smooth(.54, .70, k.noise(15, 9)) * smooth(-.25, .1, k.h), '3b3317', .62)
        k.dab(smooth(.58, .72, k.noise(9, 7)) * smooth(-.35, .0, k.h), 'dcb84e', .45)
        wob = k.noise(30, 20) - .5
        bars(k, [(.34, .030), (.48, .032), (.62, .030), (.76, .027), (.89, .022)], '35301a', .42, wob, low=.05)
        k.scales(56, deep=.24, edge='2b2510', shimmer=.13)
        k.lateral('e9d48a', .30)
        k.dab(k.head * smooth(.2, .7, k.h), '4a4120', .45)
        k.face((.110, .021, .0215), iris='b9b48a', mouth=[(.0, -.004), (.04, -.017), (.085, -.029), (.118, -.038)], lip='cdbd80', pupil=.56, ring='e9efe2')
        o = dict(root='8a7836', edge='a18c48', ray='4b401e', clear=.25)
        sp = ['3c3216', 46, 5.0, .75]
        return k.done({'tail': dict(o, rays=22, spots=sp, tip='5c5024'), 'dorsal': dict(o, rays=13, spiny=.16, spots=sp, blotch=['14110a', .93, .45, .10, .40, .9]),
                       'dorsal2': dict(o, rays=14, spots=sp), 'anal': dict(root='d0b872', edge='e6dcb8', rays=12, dark_ray=.20, clear=.2),
                       'pec': dict(root='c4a75a', edge='d2bc7c', rays=13, dark_ray=.20, clear=.4), 'pel': dict(root='dccb94', edge='ece3c4', rays=10, dark_ray=.18, clear=.2)})
    f['skin'] = skin
    return f


def _carp(id, long):
    f = {'id': id, 'long': long,
         'shape': Shape([(0, .010), (.03, .036), (.09, .068), (.18, .112), (.30, .158), (.42, .166), (.58, .138), (.76, .090), (.90, .060), (1, .062)],
                        [(0, -.022), (.03, -.046), (.09, -.070), (.20, -.108), (.36, -.138), (.52, -.136), (.68, -.106), (.82, -.070), (.92, -.055), (1, -.057)],
                        [(0, .014), (.03, .034), (.09, .058), (.20, .082), (.38, .096), (.58, .076), (.80, .038), (.93, .017), (1, .008)], mid=.48, body=.83),
         'gill': (.248, .028, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .90), (.5, .58), (.8, .90), (1, 1.0)], 'high': [(0, .148), (.2, .096), (.5, .002), (.8, -.092), (1, -.142)]},
                 'dorsal': {'s0': .395, 's1': .795, 'high': [(0, .060), (.10, .122), (.28, .092), (.65, .070), (1, .042)], 'sweep': .42, 'rough': 6},
                 'anal': {'s0': .725, 's1': .820, 'high': [(0, .060), (.25, .096), (.6, .066), (1, .028)], 'sweep': .6, 'rough': 3},
                 'pec': {'s': .262, 'th': -.98, 'long': [(0, .125), (.4, .125), (1, .065)], 'way0': 4, 'way1': 50, 'out': 44, 'rough': 4},
                 'pel': {'s': .445, 'th': -1.22, 'long': [(0, .110), (.5, .105), (1, .060)], 'way0': 24, 'way1': 66, 'out': 30, 'rough': 3}}
    f['barbels'] = [{'s': .030, 'th': -.30, 'long': .050, 'out': .30, 'down': .75, 'back': .35, 'thick': .0042}]
    return f


def carp():
    f = _carp('carp', .60)

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'e9d79c'), (-.66, 'dfc47a'), (-.30, 'c99f4b'), (.08, 'a67d35'), (.44, '7c5f2b'), (.76, '544322'), (1, '3a3019')])
        k.dab(smooth(.5, .8, k.noise(40, 24)), '6b4f22', .25)
        k.scales(21, deep=.46, edge='2c200c', shimmer=.13)
        on = k.scale_rim
        k.dab(on * .6, 'e6c878', .22)
        k.lateral('3a2c12', .35)
        k.dab(k.head * smooth(-.1, .6, k.h), '6d5527', .5)
        k.face((.108, .030, .0170), iris='c99a38', mouth=[(.0, -.012), (.025, -.030), (.050, -.046)], lip='d7b377', cheek=.25)
        o = dict(root='7d6430', edge='5e4b27', ray='40321a', clear=.12)
        red = dict(root='b47a38', edge='a4592a', rays=14, dark_ray=.22, clear=.12)
        return k.done({'tail': dict(root='8a6a30', edge='9a5a2a', rays=22, dark_ray=.24, tip='5e3c1e'), 'dorsal': dict(o, rays=24), 'anal': red, 'pec': red, 'pel': red})
    f['skin'] = skin
    return f


def golden_koi():
    f = _carp('golden_koi', .62)
    f['fins']['tail'] = {'edge': [(0, 1.0), (.2, .92), (.5, .62), (.8, .92), (1, 1.0)], 'high': [(0, .168), (.2, .108), (.5, .002), (.8, -.104), (1, -.162)]}
    f['fins']['pec']['long'] = [(0, .150), (.4, .155), (1, .080)]

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'fff3cf'), (-.62, 'ffe69a'), (-.20, 'fbc23c'), (.24, 'f0a01c'), (.64, 'dd8412'), (1, 'c46e10')])
        n = k.noise(44, 34)
        k.dab(smooth(.56, .62, n + .10 * (k.h - .2)) * smooth(-.15, .2, k.h) * smooth(.98, .9, k.s), 'e2470f', .80)  # clouds of red gold on its back
        k.scales(21, deep=.34, edge='8c4a08', shimmer=.20)
        k.col = np.clip(k.col + (k.scale_rim * .16)[..., None] * np.array([1, .86, .42]), 0, 1)
        k.dab(k.head * smooth(.55, .35, np.hypot((k.s - .13) / .10, (k.h - .9) / .9)), 'e2470f', .75)
        k.dab(k.head * smooth(.2, -.5, k.h), 'ffeebc', .5)
        k.face((.108, .030, .0170), iris='3a2410', mouth=[(.0, -.012), (.025, -.030), (.050, -.046)], lip='ffd89a', cheek=.14, pupil=.62)
        o = dict(root='f6b234', edge='fff0c4', rays=22, dark_ray=.13, clear=.28)
        return k.done({'tail': o, 'dorsal': dict(o, rays=24), 'anal': dict(o, rays=12), 'pec': dict(o, rays=15), 'pel': dict(o, rays=12)})
    f['skin'] = skin
    return f


ALL = [bluegill, largemouth_bass, walleye, carp, golden_koi]
