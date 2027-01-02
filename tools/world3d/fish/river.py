"""The five fish of the rivers. Heights and breadths in lengths of the body (without the tail), s = along it from the snout (0) to the root of the tail (1)."""
import numpy as np
from shape import Shape
from paint import Skin, smooth, mix, hexa


def perch():
    f = {'id': 'perch', 'long': .36,
         'shape': Shape([(0, .012), (.04, .045), (.12, .088), (.22, .135), (.33, .165), (.45, .160), (.62, .125), (.80, .072), (.92, .046), (1, .046)],
                        [(0, -.012), (.04, -.040), (.12, -.078), (.25, -.115), (.38, -.130), (.52, -.122), (.66, -.095), (.80, -.060), (.92, -.042), (1, -.043)],
                        [(0, .008), (.04, .030), (.12, .058), (.25, .078), (.40, .080), (.60, .058), (.80, .029), (.92, .014), (1, .007)], mid=.50, body=.83),
         'gill': (.262, .030, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.18, .97), (.5, .74), (.82, .97), (1, 1.0)], 'high': [(0, .125), (.2, .085), (.5, .003), (.8, -.080), (1, -.118)]},
                 'dorsal': {'s0': .27, 's1': .60, 'high': [(0, .035), (.12, .092), (.30, .115), (.55, .098), (.8, .060), (1, .015)], 'sweep': .42, 'fine': 27, 'rough': 7},
                 'dorsal2': {'s0': .63, 's1': .82, 'high': [(0, .060), (.15, .078), (.6, .056), (1, .028)], 'sweep': .55, 'rough': 4},
                 'anal': {'s0': .66, 's1': .79, 'high': [(0, .055), (.2, .072), (.6, .050), (1, .025)], 'sweep': .6, 'rough': 4},
                 'pec': {'s': .285, 'th': -.45, 'long': [(0, .085), (.4, .125), (1, .070)], 'way0': -12, 'way1': 42, 'out': 38, 'rough': 4},
                 'pel': {'s': .36, 'th': -1.22, 'long': [(0, .105), (.5, .100), (1, .055)], 'way0': 35, 'way1': 72, 'out': 22, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'eadfb4'), (-.72, 'e6d79a'), (-.35, 'c9b254'), (.15, '93922f'), (.55, '56621f'), (.82, '333f19'), (1, '262f16')])
        wob = k.noise(40, 24) - .5
        for i, (s, w, low) in enumerate([(.335, .020, -.30), (.435, .023, -.55), (.545, .022, -.60), (.650, .021, -.62), (.755, .019, -.60), (.860, .018, -.55)]):
            d = np.abs(k.s + wob * .030 - s - .018 * (1 - k.h) * (1 if i % 2 else -.4)) / (w * (1.05 - .55 * smooth(.4, low, k.h)))
            k.dab(smooth(1.25, .55, d) * smooth(low - .12, low + .25, k.h + wob * .5) * (1 - k.head), '1f2a12', .86)
        k.scales(40, deep=.34, edge='1a1d0c', shimmer=.13)
        k.lateral('e8dc9a', .35)
        k.dab(k.head * smooth(.1, .7, k.h), '39441d', .5)
        k.dab(k.head * smooth(-.1, -.7, k.h), 'efe6bd', .45)
        k.face((.098, .030, .0235), iris='d99a2c', mouth=[(.0, -.002), (.03, -.014), (.072, -.033), (.088, -.045)], lip='b9a763')
        red = dict(root='d8531f', edge='c42d14', rays=13, dark_ray=.22)
        return k.done({'tail': dict(root='a8531e', edge='cf3415', rays=20, dark_ray=.20, tip='8e2312'),
                       'dorsal': dict(root='6f7440', edge='8b8a5c', rays=14, ray='3c4524', spiny=.13, clear=.35, blotch=['12140c', .90, .52, .13, .42, .92]),
                       'dorsal2': dict(root='7d7a3c', edge='a59c62', rays=14, ray='4c5028', clear=.35),
                       'anal': red, 'pel': red, 'pec': dict(root='d9a640', edge='e5c070', rays=13, dark_ray=.22, clear=.45)})
    f['skin'] = skin
    return f


def trout():
    f = {'id': 'trout', 'long': .44,
         'shape': Shape([(0, .010), (.03, .034), (.09, .060), (.20, .090), (.35, .112), (.50, .110), (.68, .086), (.84, .058), (.94, .046), (1, .049)],
                        [(0, -.014), (.03, -.040), (.09, -.066), (.22, -.096), (.40, -.114), (.55, -.108), (.70, -.082), (.84, -.055), (.94, -.044), (1, -.046)],
                        [(0, .010), (.03, .028), (.09, .046), (.22, .062), (.42, .066), (.62, .052), (.82, .027), (.94, .013), (1, .007)], mid=.50, body=.855),
         'gill': (.215, .022, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .97), (.5, .86), (.8, .97), (1, 1.0)], 'high': [(0, .108), (.2, .070), (.5, .002), (.8, -.068), (1, -.104)]},
                 'dorsal': {'s0': .43, 's1': .575, 'high': [(0, .070), (.15, .092), (.6, .064), (1, .032)], 'sweep': .50, 'rough': 4},
                 'adipose': {'s0': .800, 's1': .835, 'high': [(0, .022), (.5, .034), (1, .030)], 'sweep': 1.0, 'fine': 7, 'rough': 2},
                 'anal': {'s0': .720, 's1': .820, 'high': [(0, .058), (.2, .075), (.6, .050), (1, .025)], 'sweep': .55, 'rough': 3},
                 'pec': {'s': .235, 'th': -.95, 'long': [(0, .115), (.4, .110), (1, .055)], 'way0': 8, 'way1': 50, 'out': 46, 'rough': 4},
                 'pel': {'s': .53, 'th': -1.25, 'long': [(0, .078), (.5, .075), (1, .040)], 'way0': 25, 'way1': 65, 'out': 30, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f1eee6'), (-.60, 'ecebe2'), (-.25, 'd5d6c8'), (.12, 'b3b692'), (.42, '7f8a4e'), (.72, '4c5a2b'), (1, '33401f')])
        n = k.noise(70, 10) - .5
        k.dab(np.exp(-((k.h - .02 + n * .30) / .27) ** 2) * smooth(.06, .20, k.s) * smooth(1.02, .86, k.s), 'cf5470', .72)
        k.dab(np.exp(-((k.h + .02) / .30) ** 2) * k.head * smooth(.10, .17, k.s), 'd2405c', .55)
        k.scales(58, deep=.20, edge='2b2f22', shimmer=.12)
        k.spots(270, .0062, '17180f', lambda s, h: (.15 + .85 * smooth(.25, 1.0, s)) * smooth(-.25, .25, h) * (.25 if s < .2 else 1), much=.90)
        k.lateral('7d3a44', .30)
        k.dab(k.head * smooth(.35, .8, k.h), '3d4a24', .5)
        k.face((.083, .018, .0195), iris='c7a24a', mouth=[(.0, -.006), (.03, -.018), (.078, -.034), (.108, -.046)], lip='c9bfa4')
        low = dict(root='c98a62', edge='d8a184', rays=12, dark_ray=.20, clear=.30, tip='efe2d2')
        sp = ['1b1c12', 42, 4.2, .85]
        return k.done({'tail': dict(root='7f7f4c', edge='9a8f62', rays=22, dark_ray=.22, spots=['1b1c12', 60, 4.4, .88]),
                       'dorsal': dict(root='79804a', edge='a29c70', rays=13, dark_ray=.24, spots=sp, tip='d9cda6'),
                       'dorsal2': dict(root='6b7340', edge='7c8048', rays=2, dark_ray=.05, spots=['1b1c12', 4, 7, .8], ragged=.0),
                       'anal': low, 'pel': low, 'pec': low})
    f['skin'] = skin
    return f


def salmon():
    f = {'id': 'salmon', 'long': .62,
         'shape': Shape([(0, .008), (.03, .030), (.09, .056), (.20, .088), (.34, .112), (.48, .114), (.66, .088), (.82, .052), (.93, .036), (1, .040)],
                        [(0, -.014), (.03, -.038), (.09, -.062), (.22, -.096), (.40, -.120), (.54, -.114), (.70, -.082), (.83, -.049), (.93, -.035), (1, -.038)],
                        [(0, .009), (.03, .026), (.09, .046), (.22, .064), (.42, .070), (.62, .054), (.82, .025), (.94, .012), (1, .006)], mid=.50, body=.845),
         'gill': (.205, .022, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .90), (.5, .66), (.8, .90), (1, 1.0)], 'high': [(0, .130), (.2, .076), (.5, .002), (.8, -.074), (1, -.126)]},
                 'dorsal': {'s0': .42, 's1': .545, 'high': [(0, .072), (.15, .096), (.6, .056), (1, .024)], 'sweep': .52, 'rough': 4},
                 'adipose': {'s0': .795, 's1': .828, 'high': [(0, .018), (.5, .030), (1, .028)], 'sweep': 1.0, 'fine': 7, 'rough': 2},
                 'anal': {'s0': .705, 's1': .805, 'high': [(0, .060), (.2, .078), (.6, .044), (1, .020)], 'sweep': .6, 'rough': 3},
                 'pec': {'s': .222, 'th': -.95, 'long': [(0, .118), (.4, .105), (1, .050)], 'way0': 8, 'way1': 46, 'out': 44, 'rough': 4},
                 'pel': {'s': .525, 'th': -1.25, 'long': [(0, .080), (.5, .070), (1, .038)], 'way0': 25, 'way1': 62, 'out': 28, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f5f5f3'), (-.55, 'eef0f0'), (-.15, 'd3dadd'), (.22, 'a9b6bd'), (.48, '66808f'), (.75, '35505f'), (1, '22363f')])
        k.scales(50, deep=.26, edge='2d3a42', shimmer=.20)
        k.dab(smooth(.0, .35, k.h) * smooth(.75, .4, k.h), '7f8fb0', .18)
        k.spots(64, .0082, '10161a', lambda s, h: smooth(.10, .42, h) * smooth(.97, .8, h) * smooth(.06, .2, s), much=.88)
        k.lateral('5b6a72', .45)
        k.dab(k.head * smooth(.2, .7, k.h), '2b424d', .45)
        k.dab(k.head * smooth(.1, -.3, k.h), 'e9edee', .35)
        k.face((.076, .016, .0165), iris='c9bd8c', mouth=[(.0, -.005), (.03, -.016), (.075, -.030), (.102, -.041)], lip='aab3b4')
        low = dict(root='8f9a9c', edge='66757c', rays=12, dark_ray=.22, clear=.30)
        return k.done({'tail': dict(root='4d626d', edge='33474f', rays=22, dark_ray=.24, tip='22323a'),
                       'dorsal': dict(root='4f6570', edge='3c5059', rays=13, dark_ray=.24, tip='2a3c44'),
                       'dorsal2': dict(root='3f5763', edge='2f444e', rays=2, dark_ray=.05, ragged=.0),
                       'anal': dict(low, root='c9cfcf'), 'pel': dict(low, root='d8dcdc', edge='aab4b6'), 'pec': low})
    f['skin'] = skin
    return f


def pike():
    f = {'id': 'pike', 'long': .74,
         'shape': Shape([(0, .010), (.05, .018), (.12, .027), (.18, .046), (.27, .068), (.42, .080), (.60, .080), (.74, .070), (.86, .043), (.94, .032), (1, .035)],
                        [(0, -.014), (.05, -.026), (.12, -.040), (.20, -.056), (.30, -.072), (.45, -.084), (.62, -.082), (.75, -.066), (.86, -.041), (.94, -.031), (1, -.034)],
                        [(0, .026), (.05, .034), (.12, .037), (.19, .047), (.30, .056), (.48, .061), (.66, .053), (.82, .027), (.94, .012), (1, .006)], mid=.50, square=.80, body=.875),
         'gill': (.262, .018, -.1)}
    f['fins'] = {'tail': {'edge': [(0, 1.0), (.2, .90), (.5, .62), (.8, .90), (1, 1.0)], 'high': [(0, .098), (.2, .066), (.5, .002), (.8, -.066), (1, -.098)]},
                 'dorsal': {'s0': .735, 's1': .875, 'high': [(0, .046), (.3, .088), (.7, .080), (1, .040)], 'sweep': .55, 'rough': 4},
                 'anal': {'s0': .760, 's1': .875, 'high': [(0, .040), (.3, .076), (.7, .070), (1, .035)], 'sweep': .60, 'rough': 4},
                 'pec': {'s': .272, 'th': -1.0, 'long': [(0, .070), (.4, .085), (1, .050)], 'way0': 2, 'way1': 48, 'out': 42, 'rough': 4},
                 'pel': {'s': .525, 'th': -1.22, 'long': [(0, .066), (.5, .074), (1, .042)], 'way0': 18, 'way1': 62, 'out': 34, 'rough': 3}}

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'f0ecd2'), (-.74, 'e5dfb2'), (-.45, 'a8a658'), (-.10, '75802f'), (.35, '56661f'), (.72, '38491a'), (1, '253313')])
        k.dab(k.noise(30, 20), '4a5a1c', .18)
        ly = f['shape'].round_mid()
        rng = k.rng
        for row, h in enumerate([-.58, -.36, -.13, .10, .33, .56]):  # rows of pale drops along its flanks
            s = .29 + .02 * (row % 2)
            while s < .97:
                long = rng.uniform(.011, .020) * (1.1 - .35 * s)
                hh = h + rng.uniform(-.055, .055)
                v = np.arcsin(np.clip(hh, -1, 1)) / np.pi + .5
                d = np.hypot((k.s - s) / long, (k.v - v) * ly / (.0056 * (1.2 - .5 * s)))
                k.dab(smooth(1.5, 1.05, d), '33401a', .32)
                k.dab(smooth(1.12, .72, d), 'e3dc96', .88)
                s += long * rng.uniform(2.3, 3.2)
        k.scales(54, deep=.20, edge='20280f', shimmer=.12)
        k.spots(60, .0075, 'd9d28c', lambda s, h: float(s < .27) * smooth(-.6, -.2, h) * smooth(.8, .4, h), much=.55, shape=2.0)
        k.dab(np.exp(-((k.y + .012 + .18 * (k.s - .15)) / .006) ** 2) * k.head * smooth(.13, .15, k.s) * smooth(.235, .215, k.s), '1b2410', .55)
        k.face((.137, .0125, .0125), iris='e0b23c', mouth=[(.0, -.004), (.04, -.009), (.085, -.013), (.128, -.024)], lip='b7b06c', pupil=.50)
        m = ['2a2412', 22, 7.5, .72]
        o = dict(root='8d7a35', edge='b06a2c', rays=16, dark_ray=.24, spots=m)
        return k.done({'tail': dict(o, rays=20, spots=['2a2412', 34, 7.5, .75]), 'dorsal': dict(o, spots=['2a2412', 30, 8.0, .75]), 'anal': o,
                       'pec': dict(root='a98b45', edge='bb7a3a', rays=13, dark_ray=.22, clear=.25), 'pel': dict(root='ad8843', edge='bd7436', rays=12, dark_ray=.22, clear=.25)})
    f['skin'] = skin
    return f


def sturgeon():
    f = {'id': 'sturgeon', 'long': 1.05,
         'shape': Shape([(0, .004), (.04, .014), (.10, .029), (.17, .054), (.26, .080), (.38, .084), (.55, .068), (.72, .045), (.88, .027), (1, .024)],
                        [(0, -.008), (.04, -.016), (.10, -.027), (.17, -.042), (.28, -.058), (.42, -.062), (.58, -.052), (.74, -.036), (.88, -.022), (1, -.018)],
                        [(0, .006), (.04, .020), (.10, .036), (.17, .053), (.28, .066), (.42, .064), (.60, .048), (.76, .028), (.90, .014), (1, .008)], mid=.36, square=.95, body=.86),
         'gill': (.232, .020, -.1), 'nostril': (.108, .016)}
    f['fins'] = {'tail': {'root': .93, 'edge': [(0, 1.0), (.08, .97), (.30, .66), (.55, .46), (.80, .52), (1, .60)], 'high': [(0, .128), (.08, .118), (.30, .052), (.55, .004), (.80, -.034), (1, -.066)], 'bend': .95, 'fine': 25},
                 'dorsal': {'s0': .795, 's1': .895, 'high': [(0, .050), (.2, .076), (.6, .046), (1, .022)], 'sweep': .55, 'rough': 4},
                 'anal': {'s0': .825, 's1': .890, 'high': [(0, .036), (.25, .056), (.6, .036), (1, .018)], 'sweep': .65, 'rough': 3},
                 'pec': {'s': .250, 'th': -1.05, 'long': [(0, .120), (.35, .112), (1, .055)], 'way0': -4, 'way1': 30, 'out': 66, 'rough': 4, 'root': .05},
                 'pel': {'s': .715, 'th': -1.1, 'long': [(0, .056), (.5, .060), (1, .035)], 'way0': 8, 'way1': 48, 'out': 48, 'rough': 3}}
    f['barbels'] = [{'s': .078, 'th': -1.20, 'long': .036, 'out': .22, 'back': .15, 'thick': .0032}, {'s': .088, 'th': -.95, 'long': .036, 'out': .42, 'back': .15, 'thick': .0032}]
    f['rings'] = [0, .05, .17, .30, .52, .76, 1.0]
    ROWS = [(1.50, 13, .24, .80, .0105, .17), (.10, 30, .24, .97, .0060, .10), (-1.02, 11, .27, .70, .0060, .12)]  # where round it (radians), how many, from, to, how high, how broad

    def scute(S, T):
        """-> how high the bone stands at a place, and 1 on a plate"""
        high, on = np.zeros(S.shape), np.zeros(S.shape)
        for th, n, a, b, up, wide in ROWS:
            u = (S - a) / (b - a) * n
            f_ = np.modf(np.clip(u, 0, n))[0]
            within = (u > 0) & (u < n)
            across = np.abs(T - th) / wide
            tooth = np.clip(f_ / .74, 0, 1) ** .8 * smooth(1.0, .80, f_)  # rises to the tail, ends in a hook
            shape = np.clip(1 - across / np.maximum(.25 + .75 * np.sin(np.clip(f_, .02, .98) * np.pi), .05), 0, 1)
            fade = smooth(0, 2.0, u) * smooth(n, n - 2.0, u) * (.55 + .45 * smooth(n, 0, u))
            high = np.maximum(high, within * up * tooth * shape ** .7 * fade)
            on = np.maximum(on, within * smooth(.0, .22, shape) * smooth(.0, .10, f_) * smooth(1.0, .92, f_) * np.minimum(fade * 1.6, 1))
        return high, on

    def bumps(S, T, X, Y):
        up, _ = scute(S, T)
        n = np.stack([np.cos(T), np.sin(T)], -1)
        return X + up * n[..., 0], Y + up * n[..., 1]
    f['bumps'] = bumps

    def skin(f):
        k = Skin(f)
        k.base([(-1, 'ebe6da'), (-.62, 'ded6c4'), (-.30, 'a39a84'), (.10, '6f6a59'), (.50, '4f4c42'), (.82, '3a3932'), (1, '302f2a')])
        k.dab(k.noise(18, 12), '3d3a31', .28)
        g = k.noise(1.6, 1.6)  # a skin like sandpaper, without scales
        k.col = np.clip(k.col * (1 + (g - .5) * .34)[..., None], 0, 1)
        k.high += (g - .5) * .22
        up, on = scute(k.s, k.th)
        k.dab(smooth(.0, 1.0, on), 'b9b09a', .70)
        k.col = np.clip(k.col * (1 + (up / .0105 - .25) * on * .55)[..., None], 0, 1)
        k.high += up * 130
        k.shine += on * .25
        k.dab(np.exp(-((np.abs(k.s - .150) + np.abs(k.h - .55) * .05) / .014) ** 2), '8c8472', .25)
        k.face((.128, .012, .0078), iris='c9a94e', mouth=None, cheek=.22)
        d = np.hypot((k.s - .138) / .016, (k.v - .0) * .42 / .030)  # its mouth lies under the head
        k.dab(smooth(1.1, .7, d), 'c9a596', .8)
        k.dab(smooth(.55, .3, d), '2a1714', .8)
        o = dict(root='6a6454', edge='4c483d', rays=18, dark_ray=.22)
        return k.done({'tail': dict(o, rays=30), 'dorsal': o, 'anal': dict(o, root='8d8573', edge='6b6556'), 'pec': dict(o, root='7d7564', edge='5b5548', rays=16), 'pel': dict(o, root='938a78', edge='6b6556', rays=12)})
    f['skin'] = skin
    return f


ALL = [perch, trout, salmon, pike, sturgeon]
