"""The set kit's ground floor: space, parts, materials, lights, the set object.

Everything outside this file speaks game axes in units: x along the street, h up, z towards the street. P() alone turns them
into Blender's. Geometry is collected per part (part() below) and becomes one mesh per part when the set is finished.
"""
import bpy, json, math, os, random, sys
from contextlib import contextmanager
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
LIB = os.path.join(ROOT, 'assets', 'world3d', 'library')
BUILD = os.path.join(ROOT, 'build', 'world3d')
TO_CAMERA = np.array((math.cos(math.radians(30)) * math.sqrt(.5), .5, math.cos(math.radians(30)) * math.sqrt(.5)))
SUN_DIR = (0.45, -0.77, 0.45)
WARM, CANDLE = (1.0, .37, .09), (1.0, .56, .22)  # hearth and lamp light, linear
NAMES = ('base', 'stub', 'front', 'roof_', 'in_', 'up_front', 'up_base', 'up_in_', 'up2_', 'up3_')  # GUIDE.md 3.5
R = random.Random(1)  # the set's own dice: Set() seeds them


def P(x, h, z):
    """Game axes -> Blender. The only place that knows both."""
    return (x, -z, h)


def hexcol(c):
    """Linear light colour -> the 'ffb066' of the json, brightest channel full."""
    m = max(c)
    return ''.join('%02x' % round(255 * (v / m) ** (1 / 2.2)) for v in c)


# ---- parts ---------------------------------------------------------------------------------------------------------------
class Part:
    def __init__(self, name):
        self.name, self.v, self.f, self.uv, self.m, self.s, self.n = name, [], [], [], [], [], 0
        self.tone, self.nor = {}, {}  # number in v -> the colour of each corner there, times the material's; the way its surface looks (dress())


PARTS = {}
_now = ['']


def _part(name):
    if not name.startswith(NAMES) and name not in ('base', 'stub', 'front'):
        raise ValueError('part "%s" is not in the table of GUIDE.md 3.5' % name)
    return PARTS.setdefault(name, Part(name))


@contextmanager
def part(name):
    """with part("in_furniture"): everything made inside goes there."""
    _part(name)
    _now.append(name)
    try:
        yield
    finally:
        _now.pop()


THINGS, WHERE, SLABS, _last = [], [], [], [None]     # WHERE: for each thing, the pieces it is made of: (part, number in its v)


def _note(verts, name, count):
    """Which call of the set's script made this, and how large it is: set_fit.py looks for things in doorways, in walls and in each other."""
    f, below = sys._getframe(2), None
    while f is not None and '/sets/' not in f.f_code.co_filename.replace(os.sep, '/'):
        if below is None or f.f_code.co_name not in ('row', 'bunk_row', 'swung', 'bales', 'paddock', 'mirrored', '<lambda>'):      # (a whole row of stalls is not one thing: what it is made of counts)
            below = f
        f = f.f_back
    if f is None or below is None or not len(verts):
        return
    v = np.asarray(verts, float)
    if _last[0] is not below:
        _last[0] = below
        q = below.f_locals
        what = next((q[a] for a in ('i', 'name', 'model') if isinstance(q.get(a), str)), '')
        THINGS.append([_now[-1], below.f_code.co_name, what, os.path.basename(f.f_code.co_filename)[:-3], f.f_lineno, v.min(0), v.max(0)])
        WHERE.append([])
    t = THINGS[-1]
    t[5], t[6] = np.minimum(t[5], v.min(0)), np.maximum(t[6], v.max(0))
    WHERE[-1].append((name, count))


def add(verts, faces, uvs, mat, smooth=False, twin=''):
    """verts: game coordinates; faces: lists of numbers, seen from outside anticlockwise; uvs: one (u, v) per corner of every face."""
    if not _now[-1]:
        raise ValueError('nothing may be made outside a part()')
    p = _part(_now[-1] + twin)
    _note(verts, p.name, len(p.v))
    p.v.append(np.asarray(verts, float))
    many = isinstance(mat, (list, np.ndarray))
    for k, f in enumerate(faces):
        p.f.append([i + p.n for i in f])
        p.m.append(mat[k] if many else mat)
        p.s.append(smooth)
    p.uv.extend(uvs)
    p.n += len(verts)


def dress(tones=None, normals=None):
    """For the corners that add() was given last: a colour for each (bake_piece.py multiplies it in), and the way each looks, for surfaces
    that go on in the next piece."""
    p = PARTS[_now[-1]]
    for to, what in ((p.tone, tones), (p.nor, normals)):
        if what is not None:
            to[len(p.v) - 1] = np.asarray(what, float).reshape(-1, 3)


# ---- materials -----------------------------------------------------------------------------------------------------------
LAYERS = json.load(open(os.path.join(LIB, 'library.json')))
LAYERS.update(json.load(open(os.path.join(LIB, 'library_faces.json'))))  # face_stone and the others, for the outside only: library.py, FACES
MATS = {}
PLAIN = '--plain' in sys.argv  # for the bake: no bumps, they come from the library in the game
_atlas = {}


def _tile(name, n, per, kind):
    """One tile of a picture pair as its own file, for the quick looks. kind: c colour (joints darkened), n normal."""
    path = os.path.join(BUILD, 'tiles', '%s_%d_%s.png' % (name, n, kind))
    src = [os.path.join(LIB, name + s) for s in ('_albedo.png', '_nrm.png')]
    if not os.path.isfile(path) or os.path.getmtime(path) < max(map(os.path.getmtime, src)):
        if name not in _atlas:
            both = []
            for s in src:
                im = bpy.data.images.load(s)
                im.colorspace_settings.name, im.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
                high = im.size[1]  # (the outside's own layers stand under the first 64)
                a = np.empty(4096 * high * 4, np.float32)
                im.pixels.foreach_get(a)
                bpy.data.images.remove(im)
                both.append(a.reshape(high, 4096, 4))
            _atlas[name] = both
        t = 4096 // per
        r, c = _atlas[name][0].shape[0] // t - 1 - n // per, n % per  # (Blender counts rows from below)
        col, nrm = (a[r * t:r * t + t, c * t:c * t + t].copy() for a in _atlas[name])
        if kind == 'c':
            out = col
            out[:, :, :3] *= (nrm[:, :, 3:4] ** (1 / 2.2))
        else:
            out = nrm
            xy = out[:, :, :2] * 2 - 1
            out[:, :, 2] = np.sqrt(np.clip(1 - (xy ** 2).sum(axis=2), 0, 1)) * .5 + .5
        out[:, :, 3] = 1
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = bpy.data.images.new('t', t, t, alpha=False)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(out.astype(np.float32).ravel())
        im.filepath_raw, im.file_format = path, 'PNG'
        im.save()
        bpy.data.images.remove(im)
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if kind == 'c' else 'Non-Color'
    return im


def material(name, layer, tint=(1, 1, 1), array='library', per=8, rough=.7):
    """A Blender material that carries layer and tint for the game and shows the library's picture in our renders."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m['layer'], m['tint'] = layer, tuple(tint)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = rough
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = _tile(array, layer, per, 'c')
    mul = nt.nodes.new('ShaderNodeMix')
    mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
    mul.inputs[0].default_value = 1
    mul.inputs[7].default_value = (*tint, 1)
    nt.links.new(im.outputs[0], mul.inputs[6])
    nt.links.new(mul.outputs[2], b.inputs['Base Color'])
    if not PLAIN:
        nm, nn = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeNormalMap')
        nm.image = _tile(array, layer, per, 'n')
        nn.inputs[0].default_value = .8
        nt.links.new(nm.outputs[0], nn.inputs[1])
        nt.links.new(nn.outputs[0], b.inputs['Normal'])
    MATS[name] = m
    return m


ROUGH = {'slate': .5, 'table': .4, 'iron': .45, 'brass': .3, 'copper': .32, 'glass': .1, 'wax': .4, 'marble': .25, 'leather': .5, 'cobbles': .6, 'window_dark': .2}


class Surface:
    """M.oak and so on. pick() gives one of eight slightly different tints (8% brightness, 2% hue), the dice are the set's."""
    def __init__(self, name, tint=(1, 1, 1), key=''):
        self.name, self.layer, self.span, self.tint, self.key = name, LAYERS[name]['layer'], LAYERS[name]['span'], tint, key

    def tinted(self, r, g, b):
        """The same surface in another colour: M.cloth.tinted(.8, .3, .25). Multiplies the picture."""
        return Surface(self.name, (r, g, b), '_%02x%02x%02x' % tuple(int(min(v, 2) * 127) for v in (r, g, b)))

    def pick(self):
        k = R.randrange(8)
        q = random.Random(k * 7 + 3)
        lum, hue = 1 + (k - 3.5) / 3.5 * .08, q.uniform(-.02, .02)
        t = tuple(min(v * lum * (1 + d), 1.0) if max(self.tint) <= 1 else v * lum * (1 + d) for v, d in zip(self.tint, (hue, 0, -hue)))
        return material('%s%s.%d' % (self.name, self.key, k), self.layer, t, rough=ROUGH.get(self.name, .8))


class _M:
    def __getattr__(self, name):
        if name not in LAYERS:
            raise AttributeError('no surface "%s" in library.json' % name)
        return Surface(name)


M = _M()


PANE = (.24, .215, .19)  # lit glass as the game draws it: any brighter and the film washes the amber out to white


def glow(group, colour=None, strength=None, level=1.0, tint=None, shown=None):
    """The material of a flame or lit window: emit_A, emit_B or emit_C. Shines with its fire group; level dims it (a curtain).
    shown: what the game draws of its brightness (PANE), the light it gives in the bake stays the same."""
    n = 'emit_' + group + ('' if level == 1 else '_%02d' % round(level * 100)) + ('' if not tint else '_%02d%02d%02d' % tuple(min(99, round(v * 60)) for v in tint)) + ('' if not shown else '_s%02d%02d%02d' % tuple(min(99, round(v * 60)) for v in shown))
    tint = tint or (1, 1, 1)  # glass in front of the lamp
    if n not in MATS:
        colour = colour or {'A': (1.0, .27, .03), 'B': (1.0, .42, .09), 'C': (.25, .8, .5)}[group]  # deeper than its light: bright colours wash out to white
        k = sum(colour) / 3
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        m['layer'], m['tint'] = {'A': 61, 'B': 62, 'C': 63}[group], tuple(level * v * s for v, s in zip(tint, shown or (1, 1, 1)))
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.5, .4, .3, 1) if tint == (1, 1, 1) else (*[.32 * v for v in tint], 1)
        b.inputs['Emission Color'].default_value = (*[v / k * t for v, t in zip(colour, tint)], 1)
        b.inputs['Emission Strength'].default_value = level * (strength or {'A': 1.5, 'B': .95, 'C': 1.0}[group])
        MATS[n] = m
    return MATS[n]


def solid(mat):
    """A Surface or a ready material -> material."""
    return mat.pick() if isinstance(mat, Surface) else mat


def span_of(mat):
    return mat.span if isinstance(mat, Surface) else 1.0


def flat_light(name, colour, strength):
    """Only for the quick pictures: one flat glowing colour."""
    if name not in MATS:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m['layer'], m['tint'] = 61, (1.0, 1.0, 1.0)
        nt = m.node_tree
        nt.nodes.clear()
        em, out = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
        em.inputs[0].default_value, em.inputs[1].default_value = (*colour, 1), strength
        uv, sep, fade = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeMapRange')
        clear, mix = nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader')
        for i, v in enumerate((.35, 1.0, .92, .25)):  # thinner towards the tip
            fade.inputs[1 + i].default_value = v
        for a, b in ((uv.outputs['UV'], sep.inputs[0]), (sep.outputs[1], fade.inputs[0]), (fade.outputs[0], mix.inputs[0]),
                     (clear.outputs[0], mix.inputs[1]), (em.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
            nt.links.new(a, b)
        MATS[name] = m
    return MATS[name]


def painted(name, kind):
    """Only for the quick pictures (--preview): soft flames and smoke on a plane, standing in for the game's moving effects.
    The plane's UV runs 0..1 from the lower left; kind: 'flame' or 'smoke'."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m['layer'], m['tint'] = 61, (1.0, 1.0, 1.0)
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    uv, sep, no, out = new('ShaderNodeTexCoord'), new('ShaderNodeSeparateXYZ'), new('ShaderNodeTexNoise'), new('ShaderNodeOutputMaterial')
    geo = new('ShaderNodeNewGeometry')
    link(uv.outputs['UV'], sep.inputs[0])
    link(geo.outputs['Position'], no.inputs['Vector'])

    def math_(op, a, b=0.0):
        n = new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if hasattr(v, 'links') or hasattr(v, 'is_linked'):
                link(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    x, y = sep.outputs[0], sep.outputs[1]
    no.inputs['Scale'].default_value, no.inputs['Detail'].default_value = (7.0, 3.0) if kind == 'flame' else (1.6, 5.0)
    wob = math_('MULTIPLY', math_('SUBTRACT', no.outputs[0], .5), math_('MULTIPLY', y, .95 if kind == 'flame' else .8))
    side = math_('ABSOLUTE', math_('ADD', math_('SUBTRACT', x, .5), wob))
    if kind == 'flame':  # a tongue: wide at a third of its height, thin at the tip
        wide = math_('MULTIPLY', math_('POWER', math_('SUBTRACT', 1.0, y), .75), math_('MULTIPLY', math_('POWER', math_('ADD', y, .04), .35), .62))
        body = math_('DIVIDE', math_('SUBTRACT', wide, side), .20)
    else:
        body = math_('MULTIPLY', math_('SUBTRACT', math_('ADD', .10, math_('MULTIPLY', y, .34)), side), math_('MULTIPLY', math_('SUBTRACT', 1.0, y), math_('MULTIPLY', no.outputs[0], 3.2)))
    dens = math_('MINIMUM', math_('MAXIMUM', body, 0.0), 1.0)
    ramp = new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    if kind == 'flame':
        e[0].position, e[0].color = 0.0, (.75, .06, .0, 1)
        e[1].position, e[1].color = 1.0, (1, .56, .05, 1)
        k = ramp.color_ramp.elements.new(.45)
        k.color = (1, .19, .003, 1)
    else:
        e[0].color, e[1].color = (.62, .60, .58, 1), (.80, .78, .76, 1)
    link(dens, ramp.inputs[0])
    mix, clear = new('ShaderNodeMixShader'), new('ShaderNodeBsdfTransparent')
    if kind == 'flame':
        em = new('ShaderNodeEmission')
        link(ramp.outputs[0], em.inputs[0])
        link(math_('ADD', math_('MULTIPLY', dens, 1.5), .45), em.inputs[1])
        link(math_('MINIMUM', math_('MULTIPLY', dens, 1.6), .95), mix.inputs[0])
    else:
        em = new('ShaderNodeBsdfDiffuse')
        link(ramp.outputs[0], em.inputs[0])
        link(math_('MINIMUM', math_('MULTIPLY', dens, 1.5), .8), mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(em.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs[0])
    MATS[name] = m
    return m


# ---- lights --------------------------------------------------------------------------------------------------------------
LAMPS, SPILLS = [], []
_n = {}


def lamp(group, at, power, colour=None, size=.08, kind='POINT', to=None, flicker=None, always=False, spread=1.0, note=True):
    """A lamp of fire group A, B or C at (x, h, z). power: watts in Blender. kind AREA shines along `to` (game axes)."""
    colour = colour or {'A': WARM, 'B': CANDLE, 'C': (.35, .8, .6)}[group]
    _n[group] = _n.get(group, -1) + 1
    name = '%s.%d' % (group, _n[group])
    d = bpy.data.lights.new(name, kind)
    k = sum(colour) / 3
    d.color, d.energy = [v / k for v in colour], power  # (the bake keeps the mean of the three: so it is the plain power)
    if kind == 'AREA':
        d.size = size
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d)
    o.location = P(*at)
    if to:
        from mathutils import Vector
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = Vector(P(*to)).to_track_quat('-Z', 'Y')
    bpy.context.scene.collection.objects.link(o)
    if note:
        LAMPS.append({'group': group, 'at': [round(v, 2) for v in at], 'colour': hexcol(colour), 'power': round(power / 100, 2),
                      'flicker': flicker if flicker is not None else {'A': .16, 'B': .05, 'C': .08}[group], **({'always': True} if always and group != 'B' else {})})  # (B holds the lamps and windows: a hearth in it would keep them lit at noon)
    return o


def sun():
    from mathutils import Vector
    d = bpy.data.lights.new('SUN', 'SUN')
    d.energy, d.angle = math.pi, .03
    o = bpy.data.objects.new('SUN', d)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector(P(*SUN_DIR)).to_track_quat('-Z', 'Y')
    bpy.context.scene.collection.objects.link(o)
    return o


# ---- the set -------------------------------------------------------------------------------------------------------------
DIR = {'N': (0, -1), 'E': (1, 0), 'S': (0, 1), 'W': (-1, 0)}
WALK_OVER = ('carpet', 'banner', 'ring')


class Set:
    """The plan of one building and its json. Furniture is placed through furniture.py, which calls piece() below, so the
    picture and the plan cannot disagree."""
    def __init__(self, sid, w, d, storeys=1, seed=1, storey=2.6, height=6.0, types=None, plan='front', res=None):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        MATS.clear(), PARTS.clear(), LAMPS.clear(), _n.clear()
        R.seed(seed)
        np.random.seed(seed)
        self.id, self.w, self.d, self.plan, self.res = sid, w, d, plan, res
        self.info = {'types': types or [sid.split('_')[0]], 'size': [w, d], 'stories': storeys, 'storey': storey, 'height': height}
        self.solid = [['#' if x in (0, w - 1) or z in (0, d - 1) else '.' for x in range(w)] for z in range(d)]
        self.floors = [{'rooms': [], 'doors': [], 'furniture': []} for _ in range(storeys)]
        self.door, self.inside = None, None
        self.spills, self.fxs, self.props, self.signs = [], [], [], None
        self.skins, self.dress, self.focal, self.view = {}, ['poor', 'common', 'rich'], None, None

    # the plan
    def wall(self, x0, z0, x1, z1, what='#'):
        for z in range(z0, z1 + 1):
            for x in range(x0, x1 + 1):
                self.solid[z][x] = what

    def set_door(self, x, z, inside):
        self.solid[z][x] = '.'
        self.door, self.inside = [x, z], list(inside)

    def room(self, kind, cells='auto', public=False, floor=0):
        """cells: 'auto' (all floor not in another room), a rectangle (x0, z0, x1, z1), corners included, or a list of cells."""
        if cells != 'auto' and not isinstance(cells[0], (list, tuple)):
            x0, z0, x1, z1 = cells
            cells = [[x, z] for z in range(z0, z1 + 1) for x in range(x0, x1 + 1)]
        self.floors[floor]['rooms'].append({'type': kind, 'cells': cells, **({'public': True} if public else {})})

    def room_door(self, cell, to, floor=0):
        self.floors[floor]['doors'].append({'cell': list(cell), 'to': list(to)})

    def stairs(self, cells, foot, landing, way, turn, floor=0):
        self.floors[floor]['stairs'] = {'cells': [list(c) for c in cells], 'foot': list(foot), 'landing': list(landing), 'dir': way, 'turn': turn}

    def piece(self, tag, cell, size=(1, 1), facing='S', role='', use=None, staff=None, craft=None, floor=0, at=None):
        """at: where it really stands (x, z), when that is not the middle of its cells."""
        if not isinstance(facing, str):  # (set down at an angle: the game knows four sides only)
            facing = 'SENW'[int((facing + 45) // 90) % 4]
        e = {'tag': tag, 'cell': list(cell), 'size': list(size), 'facing': facing}
        for k, v in (('role', role), ('use', use), ('staff', staff), ('craft', craft)):
            if v:
                e[k] = list(v) if isinstance(v, tuple) else v
        if at and math.dist(at, (cell[0] + size[0] / 2, cell[1] + size[1] / 2)) > .05:
            e['at'] = [round(at[0], 2), round(at[1], 2)]
        self.floors[floor]['furniture'].append(e)

    # what the game adds
    def spill(self, at, reach=5.0, colour=CANDLE, power=1.4):
        self.spills.append({'at': [round(v, 2) for v in at], 'reach': reach, 'colour': hexcol(colour), 'power': power})

    def fx(self, kind, at, size=None):
        self.fxs.append({'kind': kind, 'at': [round(v, 2) for v in at], **({'size': size} if size else {})})

    def prop_slot(self, slot, at, room=.3):
        """A place the game puts loose things on (dress.json). room: how far from the middle they may stand."""
        self.props.append({'slot': slot, 'at': [round(v, 3) for v in at], 'room': room})

    def sign(self, at):
        self.signs = [round(v, 2) for v in at]

    def count(self):
        """Triangles per part, printed and returned."""
        out = {n: sum(len(f) - 2 for f in p.f) for n, p in PARTS.items()}
        outside = sum(v for n, v in out.items() if n.startswith(('base', 'stub', 'front', 'roof', 'up_front', 'up_base')))
        os.makedirs(os.path.join(BUILD, self.id), exist_ok=True)
        roof = [[round(self.roof_at(x / 4, z / 4), 2) for x in range(self.w * 4 + 1)] for z in range(self.d * 4 + 1)] if getattr(self, 'roof_at', None) else []
        json.dump({'roof': roof, 'things': [t[:5] + [np.round(t[5], 3).tolist(), np.round(t[6], 3).tolist(), getattr(self, 'through', {}).get(i, 0)] for i, t in enumerate(THINGS)], 'slabs': SLABS}, open(os.path.join(BUILD, self.id, 'fit_%s.json' % self.plan), 'w'))
        print('COUNT %d triangles, %d from outside, %d parts from outside; %s' % (
            sum(out.values()), outside, sum(n.startswith(('base', 'stub', 'front', 'roof', 'up_front', 'up_base')) for n in out), out), flush=True)
        return out

    def data(self):
        one = {'door': self.door, 'inside': self.inside, 'floors': self.floors, 'solid': [''.join(r) for r in self.solid], 'lamps': list(LAMPS),
               'spills': self.spills, 'fx': self.fxs, 'props': self.props, 'sign': self.signs, 'focal': self.focal}
        return one

    def write(self):
        """data/world3d/sets/<id>.json. The front plan writes the whole file; the back plan only its own things."""
        path = os.path.join(ROOT, 'data', 'world3d', 'sets', self.id + '.json')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        was = json.load(open(path, encoding='utf-8')) if os.path.isfile(path) else {}
        d = self.data()
        shared = ('solid', 'lamps', 'spills', 'fx', 'props', 'sign', 'focal')
        out = {**was, **self.info, 'skins': self.skins, 'dress': self.dress, **({'res': self.res} if self.res else {})}
        plan = {k: v for k, v in d.items() if k not in shared}
        if self.plan == 'front':
            out.update({k: d[k] for k in shared})
        else:  # the back plan keeps only what differs
            plan.update({k: d[k] for k in shared if d[k] != was.get(k)})
        out[self.plan] = plan
        if out.get('front_only'):  # (the owner, 30 December 2026: the further shapes of a type have their door on the south and east side only)
            out.pop('back', None)
        first = [k for k in ('types', 'size', 'stories', 'storey', 'height', 'res', 'solid', 'front', 'back') if k in out]
        lines = []
        for k in first + [k for k in out if k not in first]:
            v = out[k]
            if k in ('front', 'back'):
                v = '{\n' + ',\n'.join('  %s: %s' % (json.dumps(a), '[\n' + ',\n'.join('   {' + ', '.join(
                    '%s: %s' % (json.dumps(p), ('[\n' + ',\n'.join('     ' + json.dumps(q) for q in w) + ']') if p in ('furniture', 'rooms') and w else json.dumps(w))
                    for p, w in fl.items()) + '}' for fl in b) + ']' if a == 'floors' else json.dumps(b)) for a, b in v.items()) + '\n }'
            elif isinstance(v, list) and v and isinstance(v[0], (dict, str)) and k not in ('types', 'dress'):
                v = '[\n' + ',\n'.join('  ' + json.dumps(q) for q in v) + '\n ]'
            else:
                v = json.dumps(v)
            lines.append(' %s: %s' % (json.dumps(k), v))
        open(path, 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join(lines) + '\n}\n')
        json.load(open(path, encoding='utf-8'))
        print('DATA', path, flush=True)

    def sunk(self, face=.30, most=.07):
        """Says which furniture stands in a back wall: nothing may reach more than `most` behind the wall's drawn face."""
        for name, p in PARTS.items():
            if not name.startswith(('in_furniture', 'in_props', 'in_shelves', 'in_preview')):
                continue
            seen = set()
            for v in p.v:
                lo, hi = v.min(0), v.max(0)
                for k, way in ((0, 'west'), (2, 'north')):
                    if lo[k] < face - most and hi[k] > face and lo[1] < 3.0:
                        at = (way, round((lo[0] + hi[0]) / 2), round((lo[2] + hi[2]) / 2))
                        if at not in seen:
                            seen.add(at)
                            print('NOTE sunk %.2f into the %s wall: %s at %s' % (face - lo[k], way, name, tuple(round(float(q), 1) for q in (lo + hi) / 2)), flush=True)

    def walk(self):
        """Says which seat, use or staff cell nobody can reach from the door."""
        if not self.inside:
            return
        shut = {(x, z) for z, r in enumerate(self.solid) for x, c_ in enumerate(r) if c_ != '.'}
        for e in self.floors[0]['furniture']:
            if e.get('role') != 'seat' and e['tag'] not in WALK_OVER:
                shut |= {(e['cell'][0] + i, e['cell'][1] + j) for i in range(e['size'][0]) for j in range(e['size'][1])}
        shut |= {tuple(c_) for c_ in self.floors[0].get('stairs', {}).get('cells', [])}
        seen, todo = set(), [tuple(self.inside)]
        while todo:
            x, z = todo.pop()
            if (x, z) in seen or (x, z) in shut or not (0 <= x < self.w and 0 <= z < self.d):
                continue
            seen.add((x, z))
            todo += [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
        self.reached = seen
        for e in self.floors[0]['furniture']:
            for k in ('use', 'staff'):
                if e.get(k) and tuple(e[k]) not in seen:
                    print('NOTE nobody reaches the %s cell %s of %s' % (k, e[k], e['tag']), flush=True)
            if e.get('role') == 'seat' and not any((e['cell'][0] + i, e['cell'][1] + j) in seen for i in range(e['size'][0]) for j in range(e['size'][1])):
                print('NOTE nobody reaches the seat %s at %s' % (e['tag'], e['cell']), flush=True)
        for r in self.floors[0]['rooms']:
            if r['cells'] != 'auto' and not any(tuple(c_) in seen for c_ in r['cells']):
                print('NOTE nobody reaches the room', r['type'], flush=True)

    def finish(self, blend=None):
        """Parts become meshes, faces nobody can see go, the file is saved."""
        self.sunk()
        self.walk()
        few_parts()
        trim_unseen()
        self.count()
        for p in PARTS.values():
            build(p)
        S = bpy.context.scene
        S['set'], S['size'], S['height'] = self.id, (self.w, self.d), self.info['height']
        S['focal'] = tuple(self.focal or (self.w / 2, .8, self.d / 2))
        S['spills'] = json.dumps(self.spills)
        S['view'] = tuple(self.view or S['focal'])
        if blend:
            os.makedirs(os.path.dirname(blend), exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=blend)
            print('SAVED', blend, flush=True)


OUTSIDE = ('base', 'stub', 'front', 'roof', 'up_front', 'up_base')


def few_parts(most=8):
    """A house with more parts outside than the game draws in one go (check_set.py) gets its two roofs in one part: they then dissolve together, .05 s earlier."""
    if sum(bool(p.f) for n, p in PARTS.items() if n.startswith(OUTSIDE)) <= most or not all(n in PARTS and PARTS[n].f for n in ('roof_0', 'roof_1')):
        return
    a, b = PARTS['roof_0'], PARTS.pop('roof_1')
    k, n = len(a.v), sum(len(v) for v in a.v)
    a.v += b.v
    a.f += [[int(i) + n for i in f] for f in b.f]
    a.uv, a.m, a.s = [*a.uv, *b.uv], [*a.m, *b.m], [*a.s, *b.s]
    a.n += b.n
    a.tone.update({q + k: t for q, t in b.tone.items()}), a.nor.update({q + k: t for q, t in b.nor.items()})
    print('NOTE both roofs in one part', flush=True)


def trim_unseen(limit=-.03):
    """The camera never turns, and a swapped set (x and z exchanged) is seen from the same side: a face that looks away from it
    is never seen by anyone. Light still stops at what is left, since a single face blocks it."""
    for p in PARTS.values():
        v = np.concatenate(p.v) if p.v else np.zeros((0, 3))
        f, uv, m, s, k = [], [], [], [], 0
        for face, mat, sm in zip(p.f, p.m, p.s):
            n = len(face)
            q = v[face]
            nrm = np.cross(q - np.roll(q, -1, 0), np.roll(q, -1, 0) - np.roll(q, -2, 0)).sum(axis=0) if n > 3 else np.cross(q[1] - q[0], q[2] - q[0])
            if n > 3:  # Newell: right for any flat polygon
                w = np.roll(q, -1, 0)
                nrm = np.array((((q[:, 1] - w[:, 1]) * (q[:, 2] + w[:, 2])).sum(), ((q[:, 2] - w[:, 2]) * (q[:, 0] + w[:, 0])).sum(), ((q[:, 0] - w[:, 0]) * (q[:, 1] + w[:, 1])).sum()))
            L = np.linalg.norm(nrm)
            if L > 1e-10 and nrm @ TO_CAMERA / L > limit:
                f.append(face), m.append(mat), s.append(sm), uv.extend(p.uv[k:k + n])
            k += n
        p.v, p.f, p.uv, p.m, p.s = [v], f, uv, m, s


def build(p):
    if not p.f:
        return None
    v = np.concatenate(p.v)
    used = np.unique(np.concatenate([np.asarray(f) for f in p.f]))
    new = np.full(len(v), -1)
    new[used] = np.arange(len(used))
    me = bpy.data.meshes.new(p.name)
    b = np.stack([v[used, 0], -v[used, 2], v[used, 1]], axis=1)  # P(), all at once
    me.from_pydata(b.tolist(), [], [[int(new[i]) for i in f] for f in p.f])
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(p.uv, np.float32).ravel())
    slot = {}
    for m in p.m:
        if m.name not in slot:
            slot[m.name] = len(slot)
            me.materials.append(m)
    me.polygons.foreach_set('material_index', [slot[m.name] for m in p.m])
    me.polygons.foreach_set('use_smooth', p.s)
    me.set_sharp_from_angle(angle=math.radians(48))
    me.update()
    if p.tone:
        t = np.concatenate([p.tone.get(k, np.ones((len(q), 3))) for k, q in enumerate(p.v)])[used]
        me.attributes.new('Tone', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[t, np.ones(len(t))].astype(np.float32).ravel())
    if p.nor:
        t = np.concatenate([p.nor.get(k, np.zeros((len(q), 3))) for k, q in enumerate(p.v)])[used]
        me.normals_split_custom_set_from_vertices(np.stack([t[:, 0], -t[:, 2], t[:, 1]], axis=1).tolist())  # (0, 0, 0: as it is)
    col = bpy.data.collections.new('part_' + p.name)
    bpy.context.scene.collection.children.link(col)
    o = bpy.data.objects.new(p.name, me)
    col.objects.link(o)
    return o
