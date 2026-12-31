"""The paint of the fine models: what weather, hands and years do to wood, iron, sackcloth, rope and stone, as Cycles materials read by bake.py.
They read from the dense mesh: grain (a place in the timber or block), par = (tone, age, end grain, wear)."""
import bpy


class Paint:
    """A short way to write node trees: every call gives back a socket."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.t = self.mat.node_tree
        self.t.nodes.clear()
        self.par = self._attr('par').outputs['Vector']
        self.age_wear = self._attr('par').outputs['Alpha']
        self.grain = self._attr('grain').outputs['Vector']
        self.place = self.t.nodes.new('ShaderNodeNewGeometry')

    def _attr(self, n):
        a = self.t.nodes.new('ShaderNodeAttribute')
        a.attribute_name = n
        return a

    def _in(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.t.nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = op, clamp
        for s, v in zip(n.inputs, (a, b, c)):
            self._in(s, v)
        return n.outputs[0]

    def sat(self, a):
        return self.m('ADD', a, 0.0, clamp=True)

    def step(self, x, lo, hi):
        """0 under lo, 1 over hi, smooth between."""
        n = self.t.nodes.new('ShaderNodeMapRange')
        n.interpolation_type = 'SMOOTHSTEP'
        self._in(n.inputs['Value'], x)
        n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = lo, hi
        return n.outputs['Result']

    def scale(self, v, s, add=(0, 0, 0)):
        n = self.t.nodes.new('ShaderNodeVectorMath')
        n.operation = 'MULTIPLY_ADD'
        self._in(n.inputs[0], v)
        n.inputs[1].default_value, n.inputs[2].default_value = s, add
        return n.outputs[0]

    def noise(self, v, scale=1.0, detail=3.0, rough=.55, distort=0.0):
        n = self.t.nodes.new('ShaderNodeTexNoise')
        self._in(n.inputs['Vector'], v)
        for k, q in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', distort)):
            n.inputs[k].default_value = q
        return n.outputs[0]

    def cells(self, v, scale, feature='F1'):
        n = self.t.nodes.new('ShaderNodeTexVoronoi')
        n.feature = feature
        self._in(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale
        return n.outputs[0]

    def mix(self, f, a, b, how='MIX'):
        n = self.t.nodes.new('ShaderNodeMix')
        n.data_type, n.blend_type = 'RGBA', how
        self._in(n.inputs[0], f)
        self._in(n.inputs[6], a if isinstance(a, bpy.types.NodeSocket) else (*lin(a), 1))
        self._in(n.inputs[7], b if isinstance(b, bpy.types.NodeSocket) else (*lin(b), 1))
        return n.outputs[2]

    def ramp(self, x, *stops):
        n = self.t.nodes.new('ShaderNodeValToRGB')
        self._in(n.inputs[0], x)
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (at, col) in zip(e, stops):
            q.position, q.color = at, (*lin(col), 1)
        return n.outputs[0]

    def part(self, i):
        n = self.t.nodes.new('ShaderNodeSeparateXYZ')
        self.t.links.new(self.par, n.inputs[0])
        return n.outputs[i]

    def xyz(self, i, normal=False):
        n = self.t.nodes.new('ShaderNodeSeparateXYZ')
        self.t.links.new(self.place.outputs['Normal' if normal else 'Position'], n.inputs[0])
        return n.outputs[i]

    def hollow(self, far, samples=5):
        """1 in corners and gaps, 0 in the open."""
        n = self.t.nodes.new('ShaderNodeAmbientOcclusion')
        n.samples = samples
        n.inputs['Distance'].default_value = far
        return self.m('SUBTRACT', 1.0, n.outputs['AO'])

    def edge(self, lo=.52, hi=.60):
        return self.step(self.place.outputs['Pointiness'], lo, hi)

    def done(self, colour, rough, height, strength=1.0, depth=.004):
        b = self.t.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = strength, depth
        self._in(b.inputs['Height'], height)
        s = self.t.nodes.new('ShaderNodeBsdfPrincipled')
        self._in(s.inputs['Base Color'], colour)
        self._in(s.inputs['Roughness'], rough)
        self.t.links.new(b.outputs[0], s.inputs['Normal'])
        o = self.t.nodes.new('ShaderNodeOutputMaterial')
        self.t.links.new(s.outputs[0], o.inputs[0])
        return self.mat


def lin(c):
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return tuple(c)


def foot(p, colour, rough, amount=1.0, high=.30):
    """Splashed mud, dust and moss near the ground."""
    z = p.xyz(2)
    n = p.noise(p.place.outputs['Position'], 7, 4)
    low = p.m('MULTIPLY', p.m('SUBTRACT', 1.0, p.step(p.m('ADD', z, p.m('MULTIPLY', p.m('SUBTRACT', n, .5), .22)), 0.0, high)), amount)
    colour = p.mix(p.m('MULTIPLY', low, .62), colour, '#5a4a35')
    green = p.m('MULTIPLY', p.step(p.noise(p.place.outputs['Position'], 7, 4, .6), .40, .64), p.m('MULTIPLY', p.m('SUBTRACT', 1.0, p.step(z, .02, high * .60)), .24 * amount))
    return p.mix(green, colour, '#4b4a33'), p.m('ADD', rough, p.m('MULTIPLY', low, .15), clamp=True)


def wood(name='wood', fresh=('#43301f', '#765940', '#a58865'), old=('#46413b', '#7d776f', '#aaa59b'), mud=1.0, moss=0.15, dark=1.0):
    p = Paint(name)
    g = p.grain
    warp = p.noise(p.scale(g, (1.1, 5, 5)), 1.0, 2)
    v = p.t.nodes.new('ShaderNodeVectorMath')  # the years' rings: far from the pith, bent by the warp
    v.operation = 'LENGTH'
    p.t.links.new(p.scale(g, (0.0, 1, 1)), v.inputs[0])
    knots = p.cells(p.scale(g, (2.3, 6.0, 6.0)), 1.0)
    knot = p.m('SUBTRACT', 1.0, p.step(knots, .10, .26))
    way = p.m('ADD', p.m('MULTIPLY', v.outputs['Value'], 46.0), p.m('ADD', p.m('MULTIPLY', warp, 7.0), p.m('MULTIPLY', p.step(knots, .55, .0), 2.2)))
    ring = p.m('PINGPONG', way, 1.0)
    fibre = p.noise(p.scale(g, (5, 130, 130)), 1.0, 3, .6)
    broad = p.noise(p.scale(g, (1.2, 14, 14)), 1.0, 3, .55)
    split = p.m('SUBTRACT', 1.0, p.step(p.m('ABSOLUTE', p.m('SUBTRACT', p.noise(p.scale(g, (1.4, 34, 34)), 1.0, 1), .5)), .004, .022))
    split = p.m('MULTIPLY', split, p.step(p.noise(p.scale(g, (1.5, 4, 4)), 1.0, 2), .46, .60))
    x = p.m('ADD', p.m('ADD', p.m('MULTIPLY', ring, .32), p.m('MULTIPLY', fibre, .74)), p.m('ADD', p.m('MULTIPLY', broad, .42), p.m('ADD', p.m('MULTIPLY', p.part(0), .45), -.27)))
    new, grey = p.ramp(x, (.18, fresh[0]), (.52, fresh[1]), (.88, fresh[2])), p.ramp(x, (.15, old[0]), (.50, old[1]), (.88, old[2]))
    up = p.step(p.xyz(2, True), -.2, .9)  # the sun and rain come from above
    age = p.m('ADD', p.m('MULTIPLY', p.part(1), .85), p.m('ADD', p.m('MULTIPLY', p.m('SUBTRACT', p.noise(p.place.outputs['Position'], 2.6, 4, .6), .5), 1.7), p.m('MULTIPLY', p.m('SUBTRACT', up, .5), .40)), clamp=True)
    colour = p.mix(age, new, grey)
    colour = p.mix(p.m('MULTIPLY', knot, .50), colour, '#2e1b10')
    end = p.part(2)  # end grain: darker, grey, with its rings
    colour = p.mix(p.m('MULTIPLY', end, .55), colour, p.ramp(p.m('ADD', p.m('MULTIPLY', ring, .5), p.m('MULTIPLY', fibre, .5)), (.2, '#3a281b'), (.8, '#8f745a')))
    edge = p.m('MULTIPLY', p.edge(.515, .60), p.m('ADD', p.m('MULTIPLY', p.age_wear, .8), .15), clamp=True)
    edge = p.m('MULTIPLY', edge, p.step(p.noise(p.place.outputs['Position'], 14, 3), .36, .60))
    colour = p.mix(p.m('MULTIPLY', edge, .62), colour, p.mix(age, fresh[2], '#c4baa8'))
    stain = p.step(p.noise(p.scale(p.place.outputs['Position'], (6, 6, 1.6)), 1.0, 4, .6), .56, .74)  # where rain runs
    colour = p.mix(p.m('MULTIPLY', stain, .20), colour, '#2b1e15')
    dirt = p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.09), 1.15 * dark), p.m('MULTIPLY', p.hollow(.018), .12)))
    colour = p.mix(p.m('MULTIPLY', dirt, .62), colour, '#2a1d13')
    colour = p.mix(p.m('MULTIPLY', split, .70), colour, '#1f140c')
    if moss:
        green = p.m('MULTIPLY', p.step(p.noise(p.place.outputs['Position'], 6.5, 5, .65), .57, .70), p.m('MULTIPLY', p.step(p.xyz(2, True), .1, .8), moss))
        colour = p.mix(green, colour, p.ramp(p.noise(p.place.outputs['Position'], 60, 2), (.3, '#434d1f'), (.7, '#7c843a')))
    rough = p.m('ADD', .66, p.m('ADD', p.m('MULTIPLY', age, .20), p.m('MULTIPLY', edge, -.16)))
    colour, rough = foot(p, colour, rough, mud)
    high = p.m('ADD', p.m('ADD', p.m('MULTIPLY', fibre, .45), p.m('MULTIPLY', ring, .22)), p.m('ADD', p.m('MULTIPLY', split, -1.6), p.m('MULTIPLY', knot, -.5)))
    return p.done(colour, rough, high, .9, .0035)


def iron(name='iron', rust=.22, tones=('#29292a', '#454546', '#6c6b69'), bright=.70):
    p = Paint(name)
    q = p.place.outputs['Position']
    beat = p.cells(p.scale(p.grain, (1, 1, 1)), 34, 'SMOOTH_F1')
    fine = p.noise(q, 60, 4, .6)
    colour = p.ramp(p.m('ADD', p.m('MULTIPLY', beat, .7), p.m('MULTIPLY', fine, .5)), (.2, tones[0]), (.55, tones[1]), (.95, tones[2]))
    rot = p.m('ADD', p.noise(q, 9, 5, .65), p.m('MULTIPLY', p.hollow(.05), .22))
    rot = p.step(rot, .62 - .16 * rust, .80 - .12 * rust)
    colour = p.mix(p.m('MULTIPLY', rot, .85), colour, p.ramp(p.noise(q, 45, 4, .7), (.3, '#3d1c0d'), (.55, '#74371a'), (.8, '#a45a2b')))
    edge = p.edge(.51, .58)
    colour = p.mix(p.m('MULTIPLY', edge, bright), colour, '#a39f95')
    colour = p.mix(p.m('MULTIPLY', p.hollow(.03), .5), colour, '#1c1612')
    rough = p.m('ADD', .48, p.m('ADD', p.m('MULTIPLY', rot, .36), p.m('MULTIPLY', edge, -.12)))
    colour, rough = foot(p, colour, rough, .7)
    return p.done(colour, rough, p.m('ADD', p.m('MULTIPLY', beat, .8), p.m('ADD', p.m('MULTIPLY', fine, .25), p.m('MULTIPLY', rot, .3))), .7, .003)


def enamel(name='enamel', metal=False, worn=.35):
    """Oil paint on carved wood, or gilt and bright iron: the colour is in par. worn: how much of the wood shows again."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    brush = p.noise(p.scale(g, (14, 160, 40)), 1.0, 3, .6)
    cloud = p.noise(g, 9, 4, .6)
    x = p.m('ADD', p.m('MULTIPLY', brush, .5), p.m('MULTIPLY', cloud, .5))
    lit = p.ramp(x, (.30, '#a8a8a8'), (.50, '#dddddd'), (.72, '#ffffff'))
    colour = p.mix(1.0, p.par, lit, 'MULTIPLY')
    edge = p.edge(.505, .56)
    colour = p.mix(p.m('MULTIPLY', edge, .55 if metal else .28), colour, p.mix(.45 if metal else .35, p.par, '#fff3d8'))
    gone = p.step(p.m('ADD', p.noise(p.scale(g, (7, 26, 9)), 1.0, 5, .68), p.m('MULTIPLY', edge, .10 * worn + .03)), .70 - .06 * worn, .74 - .05 * worn)
    if metal:
        colour = p.mix(p.m('MULTIPLY', gone, .55), colour, '#3a2b1c')
        beat = p.cells(q, 60, 'SMOOTH_F1')
        rough, high = p.m('ADD', .36, p.m('MULTIPLY', cloud, .20)), p.m('ADD', p.m('MULTIPLY', beat, .7), p.m('MULTIPLY', brush, .2))
    else:
        bare = p.ramp(p.noise(p.scale(g, (5, 150, 60)), 1.0, 3, .6), (.3, '#4a3423'), (.7, '#92704e'))
        colour = p.mix(p.m('MULTIPLY', gone, .80), colour, bare)
        rough, high = p.m('ADD', .50, p.m('MULTIPLY', gone, .28)), p.m('ADD', p.m('MULTIPLY', brush, .35), p.m('MULTIPLY', gone, -.8))
    colour = p.mix(p.m('MULTIPLY', p.hollow(.022), .85), colour, '#1d140d')
    return p.done(colour, rough, high, .8, .0022)


def void(name='void', rough=.9):
    """One flat colour, in par: still water, lit glass, a hole that nobody sees into."""
    p = Paint(name)
    return p.done(p.par, rough, 0.0, 0.0, .001)


def cloth(name='sack', tones=('#75654b', '#a99574', '#d2c5a6'), weave=370.0, stripe=None, wide=.52, stained=.42, soil=.58):
    """stripe: the colour of the bands woven into it, down the middle of both sides; wide: of the sack laid flat."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    sep = p.t.nodes.new('ShaderNodeSeparateXYZ')
    p.t.links.new(p.scale(g, (1, 1, 1)), sep.inputs[0])
    bend = p.m('MULTIPLY', p.noise(g, 9, 2), .02)
    warp_, weft = (p.m('ABSOLUTE', p.m('SINE', p.m('MULTIPLY', p.m('ADD', sep.outputs[i], bend), weave))) for i in (0, 1))
    thread = p.m('MULTIPLY', warp_, weft)
    slub = p.m('ADD', p.noise(p.scale(g, (6, 150, 1)), 1.0, 2), p.noise(p.scale(g, (150, 6, 1)), 1.0, 2))  # thick and thin yarn
    x = p.m('ADD', p.m('MULTIPLY', thread, .15), p.m('ADD', p.m('MULTIPLY', slub, .34), p.m('ADD', p.m('MULTIPLY', p.noise(q, 3.2, 4, .6), .42), p.m('ADD', p.m('MULTIPLY', p.part(0), .5), -.10))))
    colour = p.ramp(x, (.2, tones[0]), (.55, tones[1]), (.92, tones[2]))
    colour = p.mix(p.m('MULTIPLY', p.step(p.noise(p.scale(q, (4, 4, 3)), 1.0, 5, .62, .3), .46, .80), stained), colour, '#6b5234')  # damp marks
    if stripe:
        off = p.m('ABSOLUTE', p.m('SUBTRACT', p.m('FLOORED_MODULO', p.m('ADD', sep.outputs[0], bend), wide), wide / 2))
        band = p.m('MAXIMUM', p.m('SUBTRACT', 1.0, p.step(off, .017, .021)), p.m('MULTIPLY', p.step(off, .034, .037), p.m('SUBTRACT', 1.0, p.step(off, .043, .046))))
        colour = p.mix(p.m('MULTIPLY', band, p.m('ADD', .34, p.m('MULTIPLY', p.step(p.noise(q, 14, 4, .6), .35, .65), .44))), colour, stripe)
    colour = p.mix(p.m('MULTIPLY', p.edge(.51, .57), .34), colour, '#dccba2')
    colour = p.mix(p.m('MULTIPLY', p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.10), .8), p.m('MULTIPLY', p.hollow(.025), .4))), soil), colour, '#3a2a18')
    colour, rough = foot(p, colour, .92, .40, .14)
    return p.done(colour, rough, p.m('ADD', thread, p.m('MULTIPLY', slub, .5)), .8, .0020)


def rope(name='rope', pale=False):
    p = Paint(name)
    hair = p.noise(p.scale(p.grain, (60, 320, 60)), 1.0, 3, .6)
    x = p.m('ADD', p.m('MULTIPLY', hair, .6), p.m('ADD', p.m('MULTIPLY', p.noise(p.place.outputs['Position'], 6, 4), .5), p.m('MULTIPLY', p.part(0), .4)))
    colour = p.ramp(x, *(((.25, '#8a7a5c'), (.55, '#c4b28c'), (.85, '#e6dabb')) if pale else ((.25, '#5c4d37'), (.55, '#91805f'), (.85, '#bfae8b'))))
    colour = p.mix(p.m('MULTIPLY', p.sat(p.m('MULTIPLY', p.hollow(.02), 1.4)), .45 if pale else .75), colour, '#241707')
    colour, rough = foot(p, colour, .9, .8, .15)
    return p.done(colour, rough, hair, .7, .002)


def stone(name='stone', tones=('#5f5d57', '#8b887f', '#b6b2a7'), moss=.7, water=None, wet=()):
    """water: the height of the pool; under and near it the stone is dark, green and limed."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    big, mid, fine = p.noise(g, 2.4, 5, .6), p.noise(g, 11, 5, .65), p.noise(g, 70, 4, .7)
    x = p.m('ADD', p.m('MULTIPLY', big, .55), p.m('ADD', p.m('MULTIPLY', mid, .35), p.m('ADD', p.m('MULTIPLY', fine, .22), p.m('ADD', p.m('MULTIPLY', p.part(0), .55), -.08))))
    colour = p.ramp(x, (.22, tones[0]), (.52, tones[1]), (.85, tones[2]))
    colour = p.mix(p.m('MULTIPLY', p.step(p.noise(g, 1.6, 4, .6), .50, .72), .22), colour, '#9a8a6e')  # a warmer vein
    pits = p.m('MULTIPLY', p.m('SUBTRACT', 1.0, p.step(p.cells(g, 26), .06, .22)), p.step(p.noise(g, 5, 3), .45, .62))
    colour = p.mix(p.m('MULTIPLY', pits, .6), colour, '#3b362e')
    fresh = p.m('MULTIPLY', p.edge(.52, .60), p.step(p.noise(q, 9, 3), .38, .6))
    colour = p.mix(p.m('MULTIPLY', fresh, .55), colour, '#cfc8b8')
    run = p.step(p.noise(p.scale(q, (9, 9, 1.1)), 1.0, 5, .62), .52, .70)  # black streaks where water runs
    side = p.m('SUBTRACT', 1.0, p.step(p.xyz(2, True), .5, .9))
    colour = p.mix(p.m('MULTIPLY', p.m('MULTIPLY', run, side), .50), colour, '#37342b')
    dirt = p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.16), .9), p.m('MULTIPLY', p.hollow(.03), .7)))
    colour = p.mix(p.m('MULTIPLY', dirt, .55), colour, '#322d22')
    for lo, hi in wet:  # a lip that water runs over is dark and shines
        k = p.m('MULTIPLY', p.step(p.m('ADD', p.xyz(2), p.m('MULTIPLY', p.noise(q, 9, 3), .05)), lo - .02, lo + .02), p.m('SUBTRACT', 1.0, p.step(p.xyz(2), hi, hi + .015)))
        colour = p.mix(p.m('MULTIPLY', k, .55), colour, '#3d3b33')
    lichen = p.m('MULTIPLY', p.step(p.noise(q, 17, 5, .7), .62, .68), p.m('MULTIPLY', p.step(p.xyz(2, True), .2, .8), .55))
    colour = p.mix(lichen, colour, p.ramp(p.noise(q, 4, 1), (.4, '#b5a653'), (.6, '#a9ad93')))
    tuft = p.ramp(p.noise(q, 70, 3), (.3, '#39461a'), (.55, '#5f6f2a'), (.8, '#8a9440'))
    grow = p.m('ADD', p.m('MULTIPLY', p.noise(q, 4.4, 5, .65), 1.0), p.m('ADD', p.m('MULTIPLY', dirt, .30), p.m('MULTIPLY', p.xyz(2, True), .06)))
    wet = 0.0
    if water is not None:
        z = p.m('ADD', p.xyz(2), p.m('MULTIPLY', p.m('SUBTRACT', p.noise(q, 6, 3), .5), .12))
        near = p.m('SUBTRACT', 1.0, p.step(p.m('ABSOLUTE', p.m('SUBTRACT', z, water)), .01, .10))
        inside = p.part(1)  # par[1] = 1: the side that holds the water
        wet = p.m('MULTIPLY', inside, p.m('SUBTRACT', 1.0, p.step(z, water, water + .07)))
        colour = p.mix(p.m('MULTIPLY', wet, .72), colour, '#2d3a2a')
        grow = p.m('ADD', grow, p.m('MULTIPLY', p.m('MULTIPLY', near, inside), .20))
    green = p.m('MULTIPLY', p.step(grow, .74 - .10 * moss, .84 - .08 * moss), .92)
    colour = p.mix(green, colour, tuft)
    rough = p.m('ADD', .80, p.m('ADD', p.m('MULTIPLY', green, .12), p.m('MULTIPLY', wet, -.45)), clamp=True)
    colour, rough = foot(p, colour, rough, .8, .16)
    high = p.m('ADD', p.m('ADD', p.m('MULTIPLY', mid, .8), p.m('MULTIPLY', fine, .5)), p.m('ADD', p.m('MULTIPLY', pits, -.9), p.m('MULTIPLY', green, p.m('ADD', .5, p.noise(q, 90, 2)))))
    return p.done(colour, rough, high, .85, .006)


def coal(name='coal'):
    """Live coals: a black and ashen crust, fire where they touch and in their cracks."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    crust = p.ramp(p.noise(g, 22, 5, .65), (.30, '#15110f'), (.52, '#332c28'), (.74, '#8f857b'))
    crack = p.m('SUBTRACT', 1.0, p.step(p.cells(g, 24, 'DISTANCE_TO_EDGE'), .02, .11))
    hot = p.m('ADD', p.m('MULTIPLY', p.hollow(.055), 1.5), p.m('ADD', p.m('MULTIPLY', crack, .30), p.m('MULTIPLY', p.m('SUBTRACT', p.noise(q, 11, 3), .5), 1.5)), clamp=True)
    fire = p.ramp(hot, (.30, '#5a1206'), (.52, '#d8400c'), (.72, '#ff8a1e'), (.95, '#ffd36a'))
    colour = p.mix(p.step(hot, .26, .52), crust, fire)
    return p.done(colour, .92, p.m('ADD', p.noise(g, 40, 4), p.m('MULTIPLY', crack, -.6)), .7, .004)


def embers(name='embers', bright=1.0):
    """A bed of coals that has burnt for hours: black and ashen lumps, a red glow only deep between them and in a few cracks."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    crust = p.ramp(p.noise(g, 26, 5, .65), (.30, '#100d0c'), (.55, '#2b2522'), (.80, '#7d736a'))
    crack = p.m('SUBTRACT', 1.0, p.step(p.cells(g, 20, 'DISTANCE_TO_EDGE'), .01, .07))
    where = p.step(p.noise(q, 7, 3), .36, .62)
    hot = p.m('MULTIPLY', p.m('ADD', p.m('MULTIPLY', p.hollow(.030), 1.35), p.m('MULTIPLY', crack, .55)), p.m('ADD', .35, p.m('MULTIPLY', where, bright)), clamp=True)
    fire = p.ramp(hot, (.22, '#4a0d04'), (.45, '#c4360a'), (.70, '#ff7d18'), (.95, '#ffc75a'))
    colour = p.mix(p.step(hot, .18, .42), crust, fire)
    return p.done(colour, .92, p.m('ADD', p.noise(g, 40, 4), p.m('MULTIPLY', crack, -.6)), .7, .004)


def ore(name='ore'):
    """Broken ironstone: dark grey breaks, rust on the old faces, a thin vein that shines."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    big, mid, fine = p.noise(g, 4, 4, .6), p.noise(g, 15, 5, .65), p.noise(g, 75, 4, .7)
    x = p.m('ADD', p.m('MULTIPLY', mid, .55), p.m('ADD', p.m('MULTIPLY', fine, .35), p.m('ADD', p.m('MULTIPLY', p.part(0), .40), .05)))
    colour = p.ramp(x, (.25, '#2b2a2b'), (.52, '#55524f'), (.85, '#8d8882'))
    rust = p.step(p.m('ADD', big, p.m('MULTIPLY', p.part(0), .35)), .46, .62)
    colour = p.mix(p.m('MULTIPLY', rust, .80), colour, p.ramp(mid, (.30, '#33211a'), (.52, '#5f4031'), (.75, '#86654e')))
    vein = p.m('SUBTRACT', 1.0, p.step(p.m('ABSOLUTE', p.m('SUBTRACT', p.noise(g, 7, 3, .5, .6), .5)), .003, .011))
    vein = p.m('MULTIPLY', vein, p.step(p.noise(q, 5, 2), .50, .60))
    colour = p.mix(p.m('MULTIPLY', vein, .60), colour, '#d9b36a')
    glint = p.m('SUBTRACT', 1.0, p.step(p.cells(g, 30), .10, .17))
    colour = p.mix(p.m('MULTIPLY', glint, p.m('MULTIPLY', p.step(p.noise(q, 6, 2), .46, .58), .85)), colour, '#e6d3a4')
    colour = p.mix(p.m('MULTIPLY', p.edge(.52, .60), .50), colour, '#b7ada2')
    colour = p.mix(p.m('MULTIPLY', p.hollow(.07), .85), colour, '#17120f')
    rough = p.m('ADD', .78, p.m('MULTIPLY', vein, -.35))
    return p.done(colour, rough, p.m('ADD', p.m('MULTIPLY', mid, .8), p.m('MULTIPLY', fine, .5)), .85, .005)


def corn(name='corn'):
    """A heap of grain: every kernel a small cell."""
    p = Paint(name)
    q = p.place.outputs['Position']
    k = p.cells(p.scale(q, (1, 1.6, 1)), 72)
    colour = p.ramp(p.m('ADD', p.m('MULTIPLY', p.noise(q, 160, 1), .6), p.m('MULTIPLY', p.noise(q, 9, 3), .45)), (.3, '#a98446'), (.55, '#d2ae68'), (.8, '#efdaa6'))
    colour = p.mix(p.step(k, .42, .78), colour, '#6e4c22')
    colour = p.mix(p.m('MULTIPLY', p.hollow(.10), .6, clamp=True), colour, '#4a3216')
    return p.done(colour, .62, p.m('MULTIPLY', k, -1.0), 1.0, .009)


def straw(name='straw', tones=('#7d6a3c', '#ab9459', '#cfbd84'), dark=1.0):
    p = Paint(name)
    colour = p.ramp(p.m('ADD', p.m('MULTIPLY', p.part(0), .5), p.noise(p.grain, 30, 2)), *zip((.2, .5, .8), tones))
    return p.done(p.mix(p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.02), .8 * dark), p.m('MULTIPLY', p.hollow(.006), .5 * dark))), colour, '#3a2a12'), .8, 0.0)


def apple(name='apple'):
    p = Paint(name)
    q = p.place.outputs['Position']
    streak = p.noise(p.scale(q, (70, 70, 18)), 1.0, 2)
    ripe = p.m('ADD', p.m('MULTIPLY', p.noise(q, 9, 1), .80), p.m('ADD', p.m('MULTIPLY', p.part(0), .52), p.m('MULTIPLY', streak, .22)))
    colour = p.ramp(ripe, (.05, '#a9a647'), (.20, '#c08f3c'), (.36, '#a83c25'), (.72, '#7a1a18'))
    colour = p.mix(p.m('MULTIPLY', p.hollow(.03), .5), colour, '#2a100a')
    return p.done(colour, .34, streak, .1, .001)


def log(name='log', bark=('#2b2019', '#57463a', '#8d7c69'), cut=('#86633c', '#b99561', '#dfc495'), old=('#5d5146', '#94877a', '#b8ac9c'), dashes=False):
    """Firewood: bark (par, last), torn split faces and sawn ends (par, third) with their rings. The heart of the tree is at 0 of the grain's y and z."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    v = p.t.nodes.new('ShaderNodeVectorMath')
    v.operation = 'LENGTH'
    p.t.links.new(p.scale(g, (0.0, 1, 1)), v.inputs[0])
    far = v.outputs['Value']
    end, coat = p.part(2), p.step(p.age_wear, .30, .50)
    ridge = p.step(p.age_wear, .58, 1.0)  # 0 in a furrow of the bark, 1 on its plates
    ring = p.m('PINGPONG', p.m('ADD', p.m('MULTIPLY', far, 210.0), p.m('MULTIPLY', p.noise(g, 14, 2), 2.0)), 1.0)
    fibre = p.noise(p.scale(g, (7, 150, 150)), 1.0, 3, .6)
    broad = p.noise(p.scale(g, (3, 26, 26)), 1.0, 3)
    x = p.m('ADD', p.m('MULTIPLY', fibre, .50), p.m('ADD', p.m('MULTIPLY', broad, .42), p.m('ADD', p.m('MULTIPLY', p.part(0), .45), .04)))
    split = p.ramp(x, (.2, cut[0]), (.5, cut[1]), (.85, cut[2]))
    grey = p.ramp(x, (.2, old[0]), (.5, old[1]), (.85, old[2]))
    weather = p.m('MULTIPLY', p.sat(p.m('ADD', p.part(1), p.m('MULTIPLY', p.m('SUBTRACT', p.noise(q, 5, 3), .5), .9))), .72)
    split = p.mix(weather, split, grey)
    face = p.m('ADD', p.m('MULTIPLY', ring, .26), p.m('ADD', p.m('MULTIPLY', p.noise(q, 22, 4, .6), .34), p.m('ADD', p.m('MULTIPLY', p.part(0), .40), .22)))
    sawn = p.mix(p.m('MULTIPLY', weather, .95), p.ramp(face, (.2, cut[0]), (.5, cut[1]), (.85, cut[2])), p.ramp(face, (.2, old[0]), (.5, old[1]), (.85, old[2])))
    sawn = p.mix(p.m('MULTIPLY', p.m('SUBTRACT', 1.0, p.step(far, .008, .030)), .55), sawn, '#6b3f1f')  # the dark heart
    colour = p.mix(end, split, sawn)
    crust = p.noise(p.scale(g, (30, 55, 55)), 1.0, 4, .65)
    b = p.m('ADD', p.m('MULTIPLY', crust, .75), p.m('ADD', p.m('MULTIPLY', p.noise(q, 8, 3), .35), p.m('ADD', p.m('ADD', p.m('MULTIPLY', p.part(0), .22), p.m('MULTIPLY', ridge, .42)), -.30)))
    if dashes:
        b = p.m('ADD', p.m('MULTIPLY', p.noise(q, 6, 3), .55), p.m('MULTIPLY', p.noise(p.scale(g, (90, 12, 12)), 1.0, 2), .35))
    skin = p.ramp(b, (.25, bark[0]), (.52, bark[1]), (.80, bark[2]))
    if dashes:  # birch: white, with black lenticels across it
        line = p.m('MAXIMUM', p.step(p.noise(p.scale(g, (190, 22, 22)), 1.0, 1), .62, .68), p.step(p.noise(p.scale(g, (34, 13, 13)), 1.0, 3, .6), .66, .70))
        skin = p.mix(p.m('MULTIPLY', line, .88), skin, '#26201c')
    green = p.m('MULTIPLY', p.step(p.noise(q, 9, 4, .65), .56, .70), p.m('MULTIPLY', p.step(p.xyz(2, True), .1, .8), .55))
    skin = p.mix(green, skin, '#626b30')
    colour = p.mix(coat, colour, skin)
    dark = p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.10), .85), p.m('MULTIPLY', p.hollow(.02), .25)))
    colour = p.mix(p.m('MULTIPLY', dark, .84), colour, '#180f09')
    colour, rough = foot(p, colour, .86, .25, .10)
    return p.done(colour, rough, p.m('ADD', p.m('MULTIPLY', fibre, .7), p.m('ADD', p.m('MULTIPLY', ring, p.m('MULTIPLY', end, .5)), p.m('MULTIPLY', crust, coat))), .8, .0028)


def leather(name='leather', tones=('#3a1d10', '#6b3a22', '#94583a')):
    """Old hide drawn over a chair: dark in its folds, rubbed pale where arms and heads have lain."""
    p = Paint(name)
    q = p.place.outputs['Position']
    pore = p.cells(q, 210, 'DISTANCE_TO_EDGE')
    x = p.m('ADD', p.m('MULTIPLY', p.noise(q, 6, 5, .62), .75), p.m('ADD', p.m('MULTIPLY', p.noise(q, 60, 3), .20), p.m('MULTIPLY', p.part(0), .4)))
    colour = p.ramp(x, (.25, tones[0]), (.50, tones[1]), (.78, tones[2]))
    colour = p.mix(p.m('MULTIPLY', p.edge(.505, .56), .50), colour, '#b98a62')
    colour = p.mix(p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.07), .9), p.m('MULTIPLY', p.hollow(.015), .4))), colour, '#1c0d07')
    return p.done(colour, p.m('ADD', .42, p.m('MULTIPLY', p.noise(q, 14, 3), .25)), p.m('ADD', p.m('MULTIPLY', p.step(pore, .0, .10), .5), p.m('MULTIPLY', p.noise(q, 30, 3), .5)), .5, .0016)


def black_coal(name='black_coal'):
    """Coal that nobody has lit: black, with flat breaks that shine."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    colour = p.ramp(p.m('ADD', p.m('MULTIPLY', p.noise(g, 14, 4, .6), .8), p.m('MULTIPLY', p.part(0), .4)), (.30, '#121214'), (.55, '#25262a'), (.85, '#4a4c53'))
    colour = p.mix(p.m('MULTIPLY', p.edge(.52, .60), .5), colour, '#74777f')
    colour = p.mix(p.m('MULTIPLY', p.hollow(.05), .9), colour, '#060505')
    return p.done(colour, .38, p.noise(g, 40, 3), .6, .003)


def greens(name='greens', tones=('#2c3a17', '#55692b', '#8a9a4c')):
    """Dried herbs: stalks and small leaves."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    leaf = p.cells(p.scale(q, (1, 1, .55)), 58)
    x = p.m('ADD', p.m('MULTIPLY', p.noise(q, 11, 3), .7), p.m('ADD', p.m('MULTIPLY', leaf, -.35), p.m('ADD', .28, p.m('MULTIPLY', p.part(0), .4))))
    colour = p.ramp(x, (.2, tones[0]), (.5, tones[1]), (.8, tones[2]))
    colour = p.mix(p.m('MULTIPLY', p.hollow(.03), .8), colour, '#12170a')
    return p.done(colour, .85, p.m('MULTIPLY', leaf, -1.0), 1.0, .012)


def tinted(name='tinted', rough=.55, mottle=.35, grain=(26, 26, 26), bump=.0016, dark='#1d120a', rub=.25, soil=.80):
    """A colour from par with life in it: food, fur, glaze, wax, bone, horn. mottle: how much lighter and darker it gets from place to place; grain: how fine, along
    each way; rub: how much paler its edges have become."""
    p = Paint(name)
    g, q = p.grain, p.place.outputs['Position']
    fine, wide = p.noise(p.scale(g, grain), 1.0, 4, .62), p.noise(g, 5.5, 4, .6)
    x = p.m('ADD', p.m('MULTIPLY', fine, .55), p.m('MULTIPLY', wide, .45))
    lit = p.ramp(x, (.28, '#%02x%02x%02x' % ((int(255 * (1 - .62 * mottle)),) * 3)), (.50, '#dcdcdc'), (.70, '#ffffff'))
    colour = p.mix(1.0, p.par, lit, 'MULTIPLY')
    colour = p.mix(p.m('MULTIPLY', p.edge(.505, .57), rub), colour, p.mix(.5, p.par, '#fff1d6'))
    colour = p.mix(p.m('MULTIPLY', p.sat(p.m('ADD', p.m('MULTIPLY', p.hollow(.09), .6), p.m('MULTIPLY', p.hollow(.022), .5))), soil), colour, dark)
    return p.done(colour, p.m('ADD', rough - .10, p.m('MULTIPLY', wide, .20)), fine, .7, bump)
