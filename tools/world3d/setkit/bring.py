"""bring('dr_curtain_drawn', x, h, z): a finished piece that wears the library's surfaces, cut into a set (first made for tavern_garden)."""
import os
import numpy as np
from . import core as core_
from .core import M, R, add
from .build import turned

_glb = {}


def _file(name):
    """In pieces/, else in the houses' kit (sn_shelf_cloth, sn_blades: what wears the library's surfaces)."""
    return next(p for p in (os.path.join(core_.ROOT, 'assets', 'world3d', f, name + '.glb') for f in ('pieces', 'kit')) if os.path.isfile(p))


def _read(name):
    """A finished piece of the game (assets/world3d/pieces): corners, triangles, places in its picture, layer and tint of each triangle."""
    if name not in _glb:
        import json, struct
        b = open(_file(name), 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        d, raw = json.loads(b[20:20 + n]), b[28 + n:]

        def get(i):
            a = d['accessors'][i]
            t, k = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']], {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
            v = d['bufferViews'][a['bufferView']]
            at, step = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride', 0) or np.dtype(t).itemsize * k
            q = np.stack([np.frombuffer(raw, t, k, at + step * i_) for i_ in range(a['count'])]).astype(float)
            return q / np.iinfo(t).max if a.get('normalized') else q
        V, F, T, C, m = [], [], [], [], 0
        for q in (q for me in d['meshes'] for q in me['primitives']):
            p, c_, t, i = (get(j) for j in (q['attributes']['POSITION'], q['attributes']['COLOR_0'], q['attributes']['TEXCOORD_0'], q['indices']))
            i = i.astype(int).reshape(-1, 3)
            V.append(p), F.append(i + m), C.append(c_[i[:, 0]]), T.append(t[i] * (1, -1) + (0, 1))
            m += len(p)
        V, F, T, C = np.concatenate(V), np.concatenate(F), np.concatenate(T), np.concatenate(C)
        _, first, back = np.unique(V.round(4), axis=0, return_index=True, return_inverse=True)
        F = back.ravel()[F]
        whose = np.arange(len(first))  # which corners hang together: one board, one hoop
        for _ in range(60):
            low = np.minimum.reduce([whose[F[:, k]] for k in range(3)])
            was = whose.copy()
            for k in range(3):
                np.minimum.at(whose, F[:, k], low)
            if (was == whose).all():
                break
        _glb[name] = V[first], F, T, (C[:, 3] * 64).astype(int), C[:, :3], whose[F[:, 0]]
    return _glb[name]


OF_THE_STREET = {18: ('iron', 1.5), 28: ('oak', 1.0)}  # its house layers -> what a room has


def bring(name, x, h, z, turn=0, scale=1.0, wear=None, tint=(1, 1, 1), tones=(.78, .90, 1.0, 1.08), rx=0, low=None, least=0):
    """A piece the game has already, cut into this set. wear: the surface it gets where its own picture (models_fine) cannot be used in a set:
    then every board keeps its shape, and the grain runs along it. low: nothing that stands higher (a bench without its back); least: nothing
    smaller (the potatoes in a crate, 500 specks in the stored light)."""
    v, F, T, layer, col, whose = _read(name)
    if low or least:
        gone = np.zeros(len(v), bool)
        for k in np.unique(whose):
            i = np.unique(F[whose == k])
            gone[i] = (low and v[i, 1].max() > low) or np.ptp(v[i], axis=0).max() < least
        ok = ~gone[F[:, 0]]
        F, T, layer, col, whose = F[ok], T[ok], layer[ok], col[ok], whose[ok]
    p = v * scale @ turned(turn, rx).T + np.array((x, h, z))
    mats, uv, made, size = [], [], {}, float(np.mean(scale))
    for k in np.unique(whose):
        i = np.unique(F[whose == k])
        q = v[i] - v[i].mean(0)
        made[k] = np.linalg.eigh(q.T @ q)[1][:, ::-1], R.random(), R.random(), R.choice(tones)
    for f_, t, l, c_, k in zip(F, T, layer, col, whose):
        axes, ou, ov, tone = made[k]
        if wear:
            s = wear.tinted(*[a * b * tone for a, b in zip(wear.tint, tint)])
            n = np.cross(v[f_[1]] - v[f_[0]], v[f_[2]] - v[f_[0]])
            side = axes[:, 1] if abs(n @ axes[:, 2]) >= abs(n @ axes[:, 1]) else axes[:, 2]
            uv += [(v[j] @ axes[:, 0] * size / s.span + ou, v[j] @ side * size / s.span + ov) for j in f_]
        else:
            name_, up = OF_THE_STREET.get(l, (None, 1))
            g = [round(min(1.6, a * b * up) * 12) / 12 for a, b in zip(c_, tint)]
            s = M_of(l).tinted(*g) if not name_ else getattr(M, name_).tinted(*g)
            uv += [tuple(q) for q in t]
        mats.append(core_.material('%s%s.w' % (s.name, s.key), s.layer, s.tint, rough=core_.ROUGH.get(s.name, .8)))
    add(p, [list(f_) for f_ in F], uv, mats, True)


def M_of(layer):
    return next(getattr(M, n) for n, v in core_.LAYERS.items() if v['layer'] == layer and 'drawn' not in v)


def building(name, swaps=(), **new):
    """A finished building (sets/<name>.py) as a module, without building it: its walls, roofs and rooms, to be used again in another size and dress.
    swaps: (old, new) pieces of its text, its measures above all; each must stand there exactly once, or as often as a third number says. new: names given another meaning (thatch=shingles)."""
    import types
    m = types.ModuleType(name)
    m.__file__ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sets', name + '.py')
    s = open(m.__file__, encoding='utf-8').read()
    for a, b, *n in (('\nrun(make)', '\n'),) + tuple(swaps):
        assert s.count(a) == (n or [1])[0], (s.count(a), a)
        s = s.replace(a, b)
    exec(compile(s, m.__file__, 'exec'), m.__dict__)
    m.__dict__.update(new)
    return m


def swung(make, how):
    """What make() draws, its points moved by how(x, h, z): a piece of the kit that knows one wall only stands at another one. (A mirror turns faces round: swap two axes as well.)"""
    was = {n: len(p.v) for n, p in core_.PARTS.items()}
    make()
    for n, p in core_.PARTS.items():
        for q in range(was.get(n, 0), len(p.v)):
            v = np.asarray(p.v[q], float)
            p.v[q] = np.stack(how(v[..., 0], v[..., 1], v[..., 2]), axis=-1)


def mirrored(make):
    """What make() draws, mirrored over the diagonal of the back corner: what ran along the north wall runs along the west wall, and the other way round.
    The faces are turned as well, or one would look through them."""
    was = {n: (len(p.v), len(p.f), len(p.uv)) for n, p in core_.PARTS.items()}
    make()
    for n, p in core_.PARTS.items():
        v0, f0, u0 = was.get(n, (0, 0, 0))
        for q in range(v0, len(p.v)):
            p.v[q] = np.asarray(p.v[q], float)[..., [2, 1, 0]]
            if q in p.nor:
                p.nor[q] = np.asarray(p.nor[q], float)[..., [2, 1, 0]]
        at = u0
        for i in range(f0, len(p.f)):
            m = len(p.f[i])
            p.f[i] = p.f[i][::-1]
            p.uv[at:at + m] = p.uv[at:at + m][::-1]
            at += m


# what the game calls a piece (data/settlement/furniture.json)
TAGS = {'home_hutch': 'shelf', 'sn_shelf_jars': 'shelf', 'sn_shelf_cloth': 'shelf', 'sn_shelf_ropes': 'shelf', 'sn_seeds': 'shelf', 'home_wine_rack': 'shelf', 'fine_chest_shut': 'chest', 'fine_chest_open': 'chest',
        'home_jewel_case': 'strongbox', 'home_cask_rack': 'keg', 'home_barrel_flour': 'barrel', 'home_barrel_grain': 'barrel', 'fine_crates': 'crate', 'fine_sacks': 'sack', 'fine_one_sack': 'sack',
        'arms_figure': 'armour_stand', 'home_suit_plate': 'armour_stand', 'home_suit_steel': 'armour_stand', 'home_suit_leather': 'armour_stand', 'sn_blades': 'weapon_rack', 'archery_target': 'target',
        'sn_quench': 'quench_trough', 'st_quench': 'quench_trough', 'st_alchemist': 'alchemist_table', 'st_enchanter': 'enchanter_table', 'st_scribe': 'scribe_table', 'st_fletcher': 'fletching_bench', 'home_four_poster': 'bed_frame',
        'home_dining_bench': 'bench', 'fine_bench': 'pew', 'home_armchair': 'chair', 'sn_counter_2': 'counter', 'sn_goods_2': 'counter', 'home_saddle': 'saddle_rack', 'home_coal_bin': 'ore_bin',
        'home_cell_grille': 'cell_bars', 'home_cell_gate': 'cell_gate', 'floor_light': 'candle_stand', 'out_hay_bale': 'hay', 'out_hay_stack': 'hay', 'home_plank_stack': 'timber_stack', 'fine_boat': 'boat'}
CRAFT = {'forge': 'smithing', 'anvil': 'smithing', 'smelter': 'smelting', 'loom': 'tailoring', 'spinning_wheel': 'tailoring', 'fletching_bench': 'bowcraft', 'alchemist_table': 'alchemy', 'scribe_table': 'inscription',
         'enchanter_table': 'enchanting'}
TAGS.update({'sn_forge': 'forge', 'sn_anvil': 'anvil', 'st_anvil': 'anvil', 'sn_smelter': 'smelter', 'st_loom': 'loom', 'st_spinning': 'spinning_wheel'})


def own(S, i, x, z, way='S', tag=None, h=0.0, floor=0, scale=1.0, tint=None, wear=None, plan=True, role='', use=None, craft=None, seat=None):
    """A piece of the catalogue at (x, z) AND its cells in the plan, which come from its size. wear: for a piece that must take a surface of the library.
    Tables: tag 'table'. Stations get their craft and the cell in front of them."""
    from .models import FACING, place, size
    turn = FACING.get(way, way)
    big = np.array(scale if isinstance(scale, (tuple, list)) else (scale,) * 3, float)
    if wear is None and not i.startswith(('sn_', 'out_', 'cr_', 'fw_', 'mi_', 'dr_', 'fa_', 'ca_')):
        q = np.zeros(3)
        if i in ('fine_chest_open', 'fine_chest_shut'):          # these two models do not stand on their own middle
            q = np.array((-1.26, 0, 0)) * big @ turned(turn).T
        place(i, x - q[0], h, z - q[2], turn, tint, big)
        d = size(i) * big
    else:
        bring(i, x, h, z, turn, scale, wear=wear, tint=tint or (1, 1, 1))
        d = np.ptp(_read(i)[0], axis=0) * big
    if not plan:
        return
    w, e = (d[0], d[2]) if round(turn / 90) % 2 == 0 else (d[2], d[0])
    span = lambda m, s: (int(np.floor(m - s / 2 + .34)), int(np.floor(m + s / 2 - .34))) if s > .9 else (int(np.floor(m)),) * 2
    (x0, x1), (z0, z1) = span(x, w), span(z, e)
    if floor == 0:                                          # nothing stands in the row of a front wall: what leans on it takes the row before
        shut = lambda cs: all(not (0 <= b < S.d and 0 <= a < S.w) or S.solid[b][a] != '.' for a, b in cs)
        if x1 > 0 and shut([(x1, b) for b in range(z0, z1 + 1)]) and not shut([(x1 - 1, b) for b in range(z0, z1 + 1)]):
            x0, x1 = (x0, x1 - 1) if x1 > x0 else (x0 - 1, x1 - 1)
        if z1 > 0 and shut([(a, z1) for a in range(x0, x1 + 1)]) and not shut([(a, z1 - 1) for a in range(x0, x1 + 1)]):
            z0, z1 = (z0, z1 - 1) if z1 > z0 else (z0 - 1, z1 - 1)
        z0, x0 = max(z0, 0), max(x0, 0)
        z1, x1 = max(z1, z0), max(x1, x0)
    tag = tag or TAGS.get(i) or ('table' if 'table' in i or i in ('home_desk', 'st_workbench', 'home_sideboard', 'arms_swords', 'arms_armour') else i.split('_', 1)[-1] if i.split('_')[0] in ('home', 'fine', 'sn', 'st', 'out', 'arms', 'fa', 'cr') else i)
    side = 'SENW'[int((turn + 45) // 90) % 4]
    if tag in CRAFT:
        role, craft = role or 'workstation', craft or CRAFT[tag]
        a, b = {'S': (0, 1), 'N': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[side]
        use = use or ((x0 + x1) // 2 if not a else x1 + 1 if a > 0 else x0 - 1, (z0 + z1) // 2 if not b else z1 + 1 if b > 0 else z0 - 1)
    role = role or {'bed': 'bed', 'chair': 'seat', 'bench': 'seat', 'pew': 'seat', 'stool': 'seat', 'couch': 'seat'}.get(tag, '')
    # two pieces never share a cell: the later one keeps what is free beside the first, or stands there without a cell of its own
    held = {(e['cell'][0] + p, e['cell'][1] + q) for e in S.floors[floor]['furniture'] if e['tag'] not in core_.WALK_OVER for p in range(e['size'][0]) for q in range(e['size'][1])}
    held |= {tuple(q) for q in S.floors[floor].get('stairs', {}).get('cells', [])}
    free = [(p, q) for p in range(x0, x1 + 1) for q in range(z0, z1 + 1) if (p, q) not in held]
    if tag not in core_.WALK_OVER and len(free) < (x1 - x0 + 1) * (z1 - z0 + 1):
        if not free:
            return
        xs, zs = [p for p, _ in free], [q for _, q in free]
        if len(free) != (max(xs) - min(xs) + 1) * (max(zs) - min(zs) + 1):
            free = free[:1]
            xs, zs = [free[0][0]], [free[0][1]]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    S.piece(tag, (x0, z0), (x1 - x0 + 1, z1 - z0 + 1), side, role, use, None, craft, floor, (x, z))
