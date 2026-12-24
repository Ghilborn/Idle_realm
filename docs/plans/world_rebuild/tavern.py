# Proposal demo: one hand-dressed tavern, lit in three separable layers (fire, sky/moon, sun).
# blender -b --python tavern.py -- <out_prefix> <W> <H> <samples> <layers comma list>
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, Quaternion, noise
A = sys.argv[sys.argv.index('--') + 1:]
OUT, W, H, SPP, LAYERS = A[0], int(A[1]), int(A[2]), int(A[3]), A[4].split(',')
R = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = S.collection
HERO = 'A:/IdleRealm/assets/hero3d/'

# ---------------------------------------------------------------- materials
MATS = {}
EMIT = []  # (node, base strength): the fire layer
def mat(name, c1, c2=None, scale=(1, 1, 1), nscale=6.0, rough=.75, bump=.35, detail=8, jitter=.35, coat=0, metal=0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    oi = n.new('ShaderNodeObjectInfo'); add = n.new('ShaderNodeVectorMath'); mul = n.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 37.0
    l.new(oi.outputs['Random'], mul.inputs[0]); l.new(tc.outputs['Object'], mp.inputs['Vector'])
    l.new(mp.outputs[0], add.inputs[0]); l.new(mul.outputs[0], add.inputs[1])
    nt = n.new('ShaderNodeTexNoise'); nt.inputs['Scale'].default_value = nscale; nt.inputs['Detail'].default_value = detail
    nt.inputs['Roughness'].default_value = .62; l.new(add.outputs[0], nt.inputs['Vector'])
    cr = n.new('ShaderNodeValToRGB'); c2 = c2 or tuple(v * .45 for v in c1)
    cr.color_ramp.elements[0].position = .32; cr.color_ramp.elements[0].color = (*c2, 1)
    cr.color_ramp.elements[1].position = .68; cr.color_ramp.elements[1].color = (*c1, 1)
    l.new(nt.outputs[0], cr.inputs[0])
    hs = n.new('ShaderNodeHueSaturation'); mr = n.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1 - jitter; mr.inputs['To Max'].default_value = 1 + jitter
    l.new(oi.outputs['Random'], mr.inputs['Value']); l.new(mr.outputs[0], hs.inputs['Value'])
    l.new(cr.outputs[0], hs.inputs['Color']); l.new(hs.outputs[0], b.inputs['Base Color'])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .03
    l.new(nt.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    MATS[name] = m; return m
def emat(name, col, strength):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[v * .5 for v in col], 1); b.inputs['Emission Color'].default_value = (*col, 1)
    b.inputs['Emission Strength'].default_value = strength; EMIT.append((b.inputs['Emission Strength'], strength))
    MATS[name] = m; return m
OAK = mat('oak', (.30, .155, .07), (.10, .045, .02), (.7, 9, 9), 3, .6)
DARK = mat('dark', (.15, .075, .036), (.045, .022, .012), (.7, 9, 9), 3, .65)
FLOOR = mat('floor', (.27, .135, .06), (.11, .05, .024), (.6, 10, 10), 3, .42, .3, jitter=.42)
TABLE = mat('table', (.42, .22, .095), (.18, .085, .035), (.7, 9, 9), 3, .35, .25)
PLAS = mat('plaster', (.74, .60, .42), (.50, .37, .23), (1, 1, 1), 2.2, .9, .3, jitter=.04)
STONE = mat('stone', (.33, .30, .27), (.15, .135, .125), (1, 1, 1), 5, .82, .5, jitter=.4)
COBB = mat('cobble', (.155, .145, .14), (.06, .057, .06), (1, 1, 1), 5, .34, .45, jitter=.4)
MORT = mat('mortar', (.13, .11, .09), (.07, .06, .05))
SLATE = mat('slate', (.060, .066, .082), (.022, .025, .034), (1, 1, 1), 5, .55, .4, jitter=.5)
DIRT = mat('dirt', (.17, .105, .06), (.075, .045, .027), (1, 1, 1), 1.3, .95, .9, 12)
IRON = mat('iron', (.10, .095, .09), (.04, .04, .04), rough=.42, metal=.8)
RED = mat('leather', (.36, .035, .025), (.18, .015, .012), nscale=9, rough=.38)
CLOTH = mat('cloth', (.42, .07, .045), (.22, .03, .02), nscale=20)
GOLD = mat('gold', (.70, .42, .12), (.4, .2, .05), rough=.3, metal=.9)
CLAY = mat('clay', (.42, .21, .12), rough=.6)
FOOD = mat('food', (.55, .28, .09), (.3, .1, .03), nscale=14)
WAX = mat('wax', (.85, .74, .52), (.8, .66, .42), rough=.5)
PINE = mat('pine', (.045, .10, .055), (.014, .04, .026), nscale=9, rough=.7, jitter=.45)
LEAF = mat('leaf', (.10, .16, .04), (.03, .07, .02), nscale=3, rough=.6, jitter=.5)
AUT = mat('autumn', (.42, .17, .035), (.22, .07, .015), nscale=3, rough=.6, jitter=.5)
GRASS = mat('grass', (.12, .17, .045), (.045, .08, .02), nscale=3, rough=.7, jitter=.5)
BARK = mat('bark', (.12, .075, .05), (.04, .025, .018), (6, 6, 1), 3, .9, .8)
GLASS = [mat('gl%d' % i, c, rough=.12, coat=1, jitter=.3) for i, c in enumerate([(.03, .13, .05), (.22, .07, .015), (.3, .18, .03), (.05, .09, .14), (.25, .02, .02)])]
FLAME = emat('flame', (1, .42, .09), 26); CORE = emat('core', (1, .72, .3), 60)
WGLOW = emat('window', (1, .5, .16), 5.5); EMBER = emat('ember', (1, .16, .02), 9)

# ---------------------------------------------------------------- mesh helpers
def link(me, m, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1), smooth=False):
    o = bpy.data.objects.new(me.name, me); o.location = loc; o.scale = sc if hasattr(sc, '__len__') else (sc,) * 3
    o.rotation_mode = 'XYZ'
    o.rotation_euler = rot; COL.objects.link(o)
    if not me.materials: me.materials.append(m)
    if me.materials[0] != m: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
    return o
CACHE = {}
def boxm(x, y, z, bev=.012, rough=0.0):
    k = (round(x, 2), round(y, 3), round(z, 3), bev)
    if k in CACHE: return CACHE[k]
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts)
    b = min(bev, x * .3, y * .3, z * .3)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=2, affect='EDGES', profile=.6)
    me = bpy.data.meshes.new('box'); bm.to_mesh(me); bm.free(); CACHE[k] = me; return me
def box(x, y, z, sx, sy, sz, m, rz=0, bev=.012, rot=None):
    return link(boxm(sx, sy, sz, bev), m, (x, y, z), rot or (0, 0, rz))
def beam(p, q, w, h, m=DARK, bev=.02, roll=0):
    p, q = Vector(p), Vector(q); d = q - p; o = link(boxm(round(d.length, 2), w, h, bev), m, (p + q) / 2)
    o.rotation_mode = 'QUATERNION'; x = d.normalized(); up = Vector((0, 0, 1)) if abs(x.z) < .98 else Vector((0, 1, 0))
    y = up.cross(x).normalized(); z = x.cross(y)
    o.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion() @ Quaternion((1, 0, 0), roll); return o
def lathe(prof, seg=20, name='lathe'):
    k = ('l', tuple(prof), seg)
    if k in CACHE: return CACHE[k]
    v, f = [], []
    for r, z in prof: v += [(r * math.cos(a * math.tau / seg), r * math.sin(a * math.tau / seg), z) for a in range(seg)]
    for i in range(len(prof) - 1):
        for a in range(seg): b = (a + 1) % seg; f.append((i * seg + a, i * seg + b, (i + 1) * seg + b, (i + 1) * seg + a))
    f.append(tuple(range(seg))[::-1]); f.append(tuple((len(prof) - 1) * seg + a for a in range(seg)))
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.shade_smooth(); me.update(); CACHE[k] = me; return me
def rock(i, flat=1.0, sq=3.2):
    k = ('r', i, flat)
    if k in CACHE: return CACHE[k]
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for v in bm.verts:
        c = v.co; n = (abs(c.x) ** sq + abs(c.y) ** sq + abs(c.z) ** sq) ** (1 / sq)
        v.co = c / n * (1 + .16 * noise.noise(c * 1.7 + Vector((i * 7, 0, 0)))) * .5
        v.co.z *= flat
    me = bpy.data.meshes.new('rock'); bm.to_mesh(me); bm.free(); me.shade_smooth(); CACHE[k] = me; return me
def stonewall(p, q, z0, z1, th=.34, course=.2):
    p, q = Vector((*p, 0)), Vector((*q, 0)); d = q - p; L = d.length; x = d / L; a = math.atan2(x.y, x.x)
    mid = (p + q) / 2; box(mid.x, mid.y, (z0 + z1) / 2, L, th * .72, z1 - z0 - .03, MORT, a)
    z = z0; row = 0
    while z < z1 - .05:
        h = min(course * R.uniform(.85, 1.2), z1 - z); s = -R.uniform(0, .2)
        while s < L:
            w = R.uniform(.2, .46); c = p + x * min(max(s + w / 2, w * .4), L - w * .4)
            link(rock(R.randrange(8)), STONE, (c.x, c.y, z + h / 2), (R.uniform(-.06, .06), R.uniform(-.06, .06), a), (w * .98, th * R.uniform(.95, 1.12), h * .98)); s += w
        z += h; row += 1
def light(kind, loc, col, power, size=.05, layer='fire', rot=None):
    d = bpy.data.lights.new(layer, kind); d.color = col; d.energy = power
    if kind == 'SUN': d.angle = size
    elif kind == 'AREA': d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new('L_' + layer, d); o.location = loc; COL.objects.link(o)
    if rot: o.rotation_euler = rot
    return o
WARM = (1, .47, .155); CANDLE = (1, .55, .21)
def flame(x, y, z, s=1.0):
    me = lathe(((.004, 0), (.03, .025), (.038, .06), (.026, .11), (.01, .16), (.002, .2)), 10, 'flame')
    link(me, FLAME, (x, y, z), (R.uniform(-.12, .12), R.uniform(-.12, .12), 0), s)
    link(me, CORE, (x, y, z), (0, 0, 0), s * .55)
def candle(x, y, z, p=5, h=.11):
    link(lathe(((.024, 0), (.024, .1), (.016, .105)), 10), WAX, (x, y, z), sc=(1, 1, h / .1)); flame(x, y, z + h, .45)
    if p: light('POINT', (x, y, z + h + .1), CANDLE, p, .03)
def fire(x, y, z, r, p, n=9):
    for i in range(6):
        a = i * 1.05; beam((x + math.cos(a) * r, y + math.sin(a) * r, z + .04), (x - math.cos(a) * r * .5, y - math.sin(a) * r * .5, z + .15 + .03 * i), .09, .09, BARK)
    for i in range(n):
        a = R.uniform(0, 6.28); d = r * R.uniform(0, .6); flame(x + math.cos(a) * d, y + math.sin(a) * d, z + .08, R.uniform(1.6, 3.3) * r / .3)
    for i in range(12): link(rock(i % 8), EMBER, (x + R.uniform(-r, r) * .7, y + R.uniform(-r, r) * .7, z + .03), sc=.09)
    light('POINT', (x, y, z + .45), WARM, p, .16)

# ---------------------------------------------------------------- props
def barrel(x, y, z, s=1.0, rot=(0, 0, 0)):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[0], 4, 'X')
    for me, m in [(lathe(((.24, 0), (.29, .2), (.31, .4), (.29, .6), (.24, .8), (.22, .8), (.22, .77)), 18), OAK)] + [(lathe(((r, h), (r + .014, h + .005), (r + .014, h + .045), (r, h + .05)), 18), IRON) for r, h in ((.258, .08), (.294, .24), (.294, .5), (.258, .67))]:
        o = link(me, m, sc=s); o.matrix_world = M @ Matrix.Scale(s, 4)
def mug(x, y, z):
    link(lathe(((.045, 0), (.05, .06), (.046, .12), (.036, .12), (.036, .1)), 12), R.choice([OAK, CLAY, IRON]), (x, y, z))
def bottle(x, y, z, s=1.0):
    link(lathe(R.choice([((.036, 0), (.038, .15), (.014, .21), (.014, .28)), ((.05, 0), (.055, .08), (.018, .15), (.018, .2)), ((.03, 0), (.03, .2), (.012, .24), (.012, .3))]), 10), R.choice(GLASS), (x, y, z), sc=s)
def plate(x, y, z):
    link(lathe(((.05, 0), (.1, .015), (.095, .018), (.05, .008)), 16), CLAY, (x, y, z))
    for i in range(4): link(rock(i), FOOD, (x + R.uniform(-.045, .045), y + R.uniform(-.045, .045), z + .03), sc=R.uniform(.04, .075))
def stool(x, y, z):
    link(lathe(((.17, 0), (.18, .02), (.18, .045), (.16, .055)), 18), TABLE, (x, y, z + .6))
    for a in (.4, 2.5, 4.6): beam((x + math.cos(a) * .1, y + math.sin(a) * .1, z + .61), (x + math.cos(a) * .19, y + math.sin(a) * .19, z), .04, .04, OAK)
def table(x, y, z, L, D, rz=0, n=3):
    c, s = math.cos(rz), math.sin(rz); P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    k = 4
    for i in range(k): px, py = P(0, (i - (k - 1) / 2) * D / k); box(px, py, z + .74 + R.uniform(-.004, .004), L, D / k - .008, .055, TABLE, rz)
    for e in (-1, 1):
        px, py = P(e * L * .36, 0); box(px, py, z + .36, .09, D * .55, .7, OAK, rz); box(px, py, z + .04, .12, D * .85, .08, OAK, rz)
    a, b = P(-L * .36, 0), P(L * .36, 0); beam((*a, z + .25), (*b, z + .25), .06, .1, OAK)
    t = z + .77
    candle(*P(0, 0), t, 7, .14)
    for i in range(n):
        u = (i + .5) / n - .5
        for v in (-1, 1):
            plate(*P(u * L * .85, v * D * .26), t); mug(*P(u * L * .85 + .15, v * D * .2 + R.uniform(-.04, .04)), t)
    bottle(*P(L * .16, .04), t); bottle(*P(-L * .2, -.05), t)
def settle(x, y, z, L, rz, back=1.05):  # high-backed bench, red cushion; the back is on its local -y
    c, s = math.cos(rz), math.sin(rz); P = lambda u, v: (x + u * c - v * s, y + u * s + v * c)
    box(*P(0, 0), z + .2, L, .42, .38, DARK, rz); box(*P(0, .02), z + .43, L - .08, .38, .1, RED, rz, .035)
    n = max(3, int(L / .3))
    for i in range(n): box(*P((i + .5) / n * L - L / 2, -.21), z + back / 2 + .1, L / n - .008, .05, back, OAK, rz)
    for i in range(n): box(*P((i + .5) / n * (L - .1) - L / 2 + .05, -.165), z + .72, (L - .1) / n - .01, .05, .42, RED, rz, .02)
    beam((*P(-L / 2 - .03, -.21), z + back + .14), (*P(L / 2 + .03, -.21), z + back + .14), .1, .08, DARK)
def lantern(x, y, z, p=16, hang=0):
    box(x, y, z, .15, .15, .03, IRON); box(x, y, z + .25, .17, .17, .03, IRON); link(lathe(((.1, 0), (.02, .08)), 4), IRON, (x, y, z + .265), (0, 0, .785))
    for u in (-1, 1):
        for v in (-1, 1): beam((x + u * .065, y + v * .065, z), (x + u * .065, y + v * .065, z + .25), .014, .014, IRON)
    box(x, y, z + .13, .1, .1, .19, WGLOW); light('POINT', (x, y, z + .5 if not hang else z - .12), CANDLE, p, .06)
def torch(x, y, z, p=60):
    beam((x, y, z), (x + .02, y, z + 1.5), .06, .06, DARK); link(lathe(((.04, 0), (.09, .16), (.08, .16)), 10), IRON, (x + .02, y, z + 1.45))
    for i in range(4): flame(x + .02 + R.uniform(-.03, .03), y + R.uniform(-.03, .03), z + 1.55, R.uniform(1.3, 2.1))
    light('POINT', (x + .02, y, z + 1.95), WARM, p, .08)

import time; T0=time.time()
Z0 = .55
# ---------------------------------------------------------------- people (the game's own hero3d models)
ACTS = {}
def rot_x(arm, bone, deg):
    pb = arm.pose.bones.get(bone)
    if not pb: return
    T = Matrix.Translation(pb.head); pb.matrix = T @ Matrix.Rotation(math.radians(deg), 4, 'X') @ T.inverted() @ pb.matrix; bpy.context.view_layer.update()
def person(sex, outfit, hair, x, y, z, face, clip='Stand_and_Drink', fr=0, sit=False):
    files = ['body_%s.glb' % sex, 'outfits/%s_%s.glb' % (sex, outfit)] + (['hair/%s_%s.glb' % (sex, hair)] if hair else [])
    if sex not in ACTS:
        a0 = set(bpy.data.actions); b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=HERO + 'anim_%s.glb' % sex); ACTS[sex] = {a.name.split('.')[0]: a for a in set(bpy.data.actions) - a0}
        for o in set(bpy.data.objects) - b0: bpy.data.objects.remove(o)
    root = bpy.data.objects.new('P', None); COL.objects.link(root); root.location = (x, y, z); root.rotation_euler = (0, 0, math.radians(face)); arms = []; k = 1.0
    names = ''
    for fi, f in enumerate(files[::-1]):
        b0 = set(bpy.data.objects)
        try: bpy.ops.import_scene.gltf(filepath=HERO + f)
        except Exception as e: print('SKIP', f, e); continue
        new = set(bpy.data.objects) - b0
        if 'outfits' in f: names = ' '.join(o.name for o in new)
        for o in list(new):
            nm = o.name
            if nm.startswith('Icosphere') or (f.startswith('body') and o.type == 'MESH' and not ('head' in nm or ('hands' in nm and 'hands' not in names) or ('arms' in nm and 'hands' not in names))): bpy.data.objects.remove(o); continue
            if f.startswith('hair') and o.type == 'MESH':
                hm = mat('hair%d' % (len(outfit) % 4), [(.10, .05, .025), (.03, .02, .016), (.26, .14, .05), (.17, .06, .025)][len(outfit) % 4], nscale=30, rough=.5); o.data.materials.clear(); o.data.materials.append(hm)
            if o.type == 'ARMATURE': arms.append(o)
            if o.parent is None: M = o.matrix_world.copy(); o.parent = root; o.matrix_basis = M
    act = ACTS[sex].get(clip)
    for a in arms:
        ad = a.animation_data_create(); ad.action = act
        if act.slots: ad.action_slot = act.slots[0]
    S.frame_set(int(fr)); bpy.context.view_layer.update()
    for a in arms:
        snap = {pb.name: pb.matrix_basis.copy() for pb in a.pose.bones}; a.animation_data_clear()
        for pb in a.pose.bones: pb.matrix_basis = snap[pb.name]
        bpy.context.view_layer.update()
        if sit:
            g = lambda n: next((pb.name for pb in a.pose.bones if pb.name.endswith(n)), '')
            for sd in ('Left', 'Right'): rot_x(a, g(sd + 'UpLeg'), -84); rot_x(a, g(sd + 'Leg'), 84)
    print('PERSON', outfit, len(arms), [o.name for o in arms][:3])
P = person; Q = Z0
SEAT = Q - .44
P('m', 'common_2', 'm_swept'[2:], 4.4, 5.85, Q, 0, fr=0)
P('m', 'farmer', 'shaggy_on_farmer', 3.5, 4.3, Q, 185, fr=12)
P('f', 'farmer', 'loose_ponytail_on_farmer', 5.9, 4.25, Q, 165, fr=26)
P('m', 'leather_tier_2', 'braids', 5.2, 4.2, Q, 200, fr=36)
P('f', 'common_1', 'loose_ponytail_on_common_1', 5.35, 1.7, Q, 60, 'Walking', 8)
P('m', 'common', 'short', 1.35, 3.25, SEAT, 0, fr=20, sit=True)
P('f', 'noble', 'loose_ponytail_on_noble', .95, 2.1, SEAT, 180, fr=4, sit=True)
P('m', 'beggar', 'long', 1.0, 1.55, SEAT, 0, fr=30, sit=True)
P('m', 'nomad', None, 6.45, 2.4, SEAT, 0, fr=14, sit=True)
P('m', 'healer', 'short', 5.9, -3.3, 0, 205, 'Walking', 4)
P('m', 'leather_tier_3', 'braids', 9.2, -2.75, 0, 20, fr=22); P('f', 'tailor', 'loose_ponytail_on_tailor', 12.7, -.7, 0, 120, 'Walking', 14); P('m', 'cleric', None, 8.3, -6.4, 0, 300, 'Walking', 2)

print('people', round(time.time()-T0,1))
# ---------------------------------------------------------------- the tavern: x 0..LX, y 0..LY, floor at Z0
LX, LY, Z0, WT, RY = 8.4, 6.8, .55, 2.6, 4.5
RZ = Z0 + WT + (LY - RY) * 1.4
stonewall((0, 0), (LX, 0), 0, Z0 - .06); stonewall((LX, 0), (LX, LY), 0, Z0 - .06)
box(LX / 2, LY / 2, Z0 / 2 - .1, LX - .2, LY - .2, Z0 - .1, MORT)
y = 0.0
while y < LY:
    w = .23; x = -R.uniform(0, 1.6)
    while x < LX:
        L = R.choice([1.6, 2.0, 2.4]); a, b = max(x, 0), min(x + L, LX)
        if b - a > .1: box((a + b) / 2, y + w / 2, Z0 - .03 + R.uniform(-.005, .005), round(b - a - .008, 2), w - .01, .06, FLOOR, bev=.008)
        x += L
    y += w
def panel(ax, fixed, a, b, z0, z1): # plaster bay in a wall along x (ax 0) or y (ax 1)
    m = (a + b) / 2
    if ax == 0: box(m, fixed, (z0 + z1) / 2, b - a, .16, z1 - z0, PLAS)
    else: box(fixed, m, (z0 + z1) / 2, .16, b - a, z1 - z0, PLAS)
# north wall (behind the bar)
panel(0, LY, 0, LX, Z0, Z0 + WT)
for x in (0, 2.1, 4.2, 6.3, LX): beam((x, LY - .06, Z0), (x, LY - .06, Z0 + WT), .2, .2)
beam((-.1, LY - .06, Z0 + WT), (LX + .1, LY - .06, Z0 + WT), .24, .24); beam((0, LY - .07, Z0 + .1), (LX, LY - .07, Z0 + .1), .16, .18)
# west wall: gable at the back, cut low towards the front
panel(1, 0, RY - .9, LY, Z0, Z0 + WT); panel(1, 0, 0, RY - .9, Z0 + .0, Z0 + 1.75)
bm = bmesh.new(); vs = [bm.verts.new(p) for p in ((-.07, RY - .55, Z0 + WT), (-.07, LY, Z0 + WT), (-.07, RY, RZ - .1), (-.07, RY - .55, RZ - .8))]; bm.faces.new(vs)
gm = bpy.data.meshes.new('gable'); bm.to_mesh(gm); bm.free(); link(gm, PLAS)
beam((.03, RY - .55, Z0 + WT), (.03, LY, Z0 + WT), .2, .22); beam((.03, RY, Z0 + WT), (.03, RY, RZ), .18, .18)
beam((.03, LY, Z0 + WT), (.03, RY, RZ), .2, .2); beam((.03, RY - .55, RZ - .75), (.03, RY, RZ), .2, .2)
beam((.03, LY - .9, Z0 + WT), (.03, RY + .1, Z0 + WT + 1.4), .14, .14)
for y, t in ((0, 1.85), (1.75, 1.85), (3.6, WT), (LY, WT)): beam((.03, y, Z0), (.03, y, Z0 + t), .2, .22)
beam((.03, -.1, Z0 + 1.8), (.03, 3.6, Z0 + 1.8), .24, .16, OAK); beam((.05, .05, Z0 + .75), (.05, 3.5, Z0 + .75), .12, .12)
for a, b in ((.1, .75), (1.65, 1.0), (1.85, 2.5), (3.5, 2.85)): beam((.06, a, Z0 + .85), (.06, b, Z0 + 1.72), .1, .11)
# roof: back slope over the bar (seen from below), a cut strip of slate at the ridge, bare rafters
sl = Vector((0, LY + .45 - RY, -(LY + .45 - RY) * 1.4)); n = 11
for i in range(n):
    t = (i + .5) / n; p = Vector((0, RY, RZ + .12)) + sl * t; beam((-.35, p.y, p.z), (LX + .35, p.y, p.z), sl.length / n - .012, .04, OAK, roll=0).rotation_quaternion @= Quaternion((1, 0, 0), -math.atan(1.4))
for i in range(8):
    x = .1 + i * (LX - .2) / 7; beam((x, RY, RZ), (x, LY + .4, RZ - (LY + .4 - RY) * 1.4), .12, .16); beam((x, RY, RZ), (x, RY - R.uniform(.75, 1.25), RZ - 1.2), .12, .16)
beam((-.4, RY, RZ + .05), (LX + .4, RY, RZ + .05), .2, .22)
for z in (.33, .66): beam((-.2, RY + z * 2.3, RZ - z * 3.2 - .1), (LX + .2, RY + z * 2.3, RZ - z * 3.2 - .1), .14, .14)
for x in (2.1, 6.3): beam((x, RY - .3, Z0 + WT + .55), (x, LY, Z0 + WT + .55), .16, .18)
def slates(x0, x1, ry, rz, side, rows, pitch, run=.21, wd=.24, skip=0):
    a = math.atan(pitch) * -side
    for r in range(rows):
        x = x0 - (r % 2) * wd / 2
        while x < x1:
            w = wd * R.uniform(.85, 1.1)
            if R.random() > skip * (r / max(1, rows - 1)):
                d = (r + .5) * run * math.cos(math.atan(pitch))
                link(boxm(.24, .34, .03, .008), SLATE, (x + w / 2, ry + side * d, rz + .19 - d * pitch + R.uniform(0, .015)), (a + R.uniform(-.04, .04) + .06 * side, R.uniform(-.02, .02), R.uniform(-.04, .04)), (w / .24, 1, 1))
            x += w
slates(-.45, LX + .45, RY, RZ, -1, 4, 1.4, skip=.75)
x = -.45
while x < LX + .45: link(boxm(.3, .26, .05, .02), SLATE, (x, RY, RZ + .24), (0, R.uniform(-.05, .05), 0)); x += .28
# cut-away front edge and steps
for p, q in (((0, .06), (3.0, .06)), ((4.7, .06), (LX, .06)), ((LX - .06, 0), (LX - .06, LY))):
    beam((*p, Z0 + .06), (*q, Z0 + .06), .22, .14, OAK)
for x, y in ((0, .06), (3.0, .06), (4.7, .06), (LX - .06, .06), (LX - .06, 3.2), (LX - .06, LY)): beam((x, y, 0), (x, y, Z0 + (.9 if y < 6 else WT)), .2, .2)
for p, q in (((4.7, .06), (LX, .06)), ((LX - .06, 0), (LX - .06, 3.2))): beam((*p, Z0 + .82), (*q, Z0 + .82), .1, .1, OAK)
for i in range(9): x = 5.05 + i * .4; beam((x, .06, Z0 + .1), (x, .06, Z0 + .8), .05, .05, OAK)
for i in range(7): y = .4 + i * .4; beam((LX - .06, y, Z0 + .1), (LX - .06, y, Z0 + .8), .05, .05, OAK)
for i in range(3): box(3.85, -.18 - i * .3, Z0 - .09 - i * .18, 1.7, .36, .14, STONE, bev=.03)
# hearth on the west wall, under the gable
hy = 4.95; hx = .1
for s in (-1, 1): stonewall((hx + .02, hy + s * .72 - .17), (hx + .02, hy + s * .72 + .17), Z0, Z0 + 1.25, .8, .2)
stonewall((hx - .02, hy - .88), (hx - .02, hy + .88), Z0 + 1.42, Z0 + 2.7, .55, .22); stonewall((hx - .1, hy - .5), (hx - .1, hy + .5), Z0 + 2.7, RZ - .3, .45, .22)
beam((hx + .2, hy - 1.05, Z0 + 1.33), (hx + .2, hy + 1.05, Z0 + 1.33), .6, .17, DARK, .03); box(hx - .12, hy, Z0 + .6, .12, 1.2, 1.2, MORT)
box(hx + .45, hy, Z0 + .03, 1.0, 1.9, .07, STONE, bev=.03); fire(hx + .22, hy, Z0 + .07, .3, 260, 13); light('AREA', (hx + .75, hy, Z0 + .7), WARM, 95, .7, rot=(0, -math.pi / 2, 0))
for i in range(4): candle(hx + .3, hy - .8 + i * .22 + (i > 1) * .7, Z0 + 1.42, 2.5 if i % 2 else 0, R.uniform(.08, .2))
link(lathe(((.0, 0), (.3, .02), (.34, .05), (.33, .06), (.06, .1), (.0, .13)), 28), GOLD, (.32, hy, Z0 + 2.15), (0, math.pi / 2, 0))
for s in (-1, 1): beam((.34, hy - s * .5, Z0 + 1.75), (.34, hy + s * .5, Z0 + 2.6), .05, .02, IRON)
# bar along the north wall, shelves of bottles lit from behind
bx0, bx1, by = 2.6, 7.7, 5.05
for i in range(int((bx1 - bx0) / .26)): box(bx0 + .13 + i * .26, by, Z0 + .5, .25, .5, 1.0, OAK)
for i in range(4): box(bx0 + .25 + 1.28 * i + .4, by - .27, Z0 + .52, 1.12, .04, .66, DARK, bev=.015)
for k in range(3): box((bx0 + bx1) / 2, by - .22 + k * .22, Z0 + 1.04, bx1 - bx0 + .3, .215, .08, TABLE, bev=.02)
beam((bx0, by - .42, Z0 + .2), (bx1, by - .42, Z0 + .2), .05, .05, GOLD)
box(bx1 - .1, by + .55, Z0 + .5, .4, .7, 1.0, OAK); box(bx1 - .1, by + .55, Z0 + 1.04, .5, .75, .08, TABLE)
for i in range(9): mug(bx0 + .3 + i * .55 + R.uniform(-.1, .1), by + R.uniform(-.2, .1), Z0 + 1.08)
for x in (3.2, 5.0, 6.9): candle(x, by + .1, Z0 + 1.08, 6, .16)
for i in range(6): bottle(bx0 + .6 + i * .82, by + R.uniform(0, .15), Z0 + 1.08)
for r in range(4):
    z = Z0 + .95 + r * .42; box(5.2, LY - .27, z, 4.3, .3, .045, DARK)
    if r < 3 or 1:
        x = 3.15
        while x < 7.3:
            if abs((x - 3.1) % 1.4) > .09: bottle(x, LY - .24 + R.uniform(-.05, .05), z + .022, R.uniform(.85, 1.1))
            x += R.uniform(.085, .13)
        for x in (3.8, 5.2, 6.6): light('POINT', (x, LY - .2, z + .36), CANDLE, 1.6, .05)
for x in (3.08, 4.5, 5.9, 7.33): box(x, LY - .27, Z0 + 1.3, .07, .32, 2.3, DARK)
for i in range(4): barrel(3.5 + i * 1.02, LY - .12, Z0 + .42, .62, (math.pi / 2, 0, 0))
for x in (3.1, 3.9, 4.7, 5.5, 6.3, 7.1): stool(x + R.uniform(-.06, .06), by - .72 + R.uniform(-.05, .05), Z0)
# seating: two booths on the west wall, tables on the open floor
for y0 in (.95, 2.65): table(1.15, y0, Z0, 1.5, .8, 0, 2)
settle(1.1, .27, Z0, 1.75, 0); settle(1.1, 1.72, Z0, 1.75, math.pi); settle(1.1, 1.98, Z0, 1.75, 0, 1.05); settle(1.1, 3.42, Z0, 1.75, math.pi)
table(6.7, 1.55, Z0, 1.7, .85, .1, 3); table(4.2, 2.7, Z0, 1.3, .8, -.25, 2)
for x, y, r in ((6.3, .85, 0), (7.0, .9, .1), (6.4, 2.3, 3.1), (4.45, 2.0, .1), (3.9, 3.35, 2.8)):
    box(x, y, Z0 + .44, .42, .42, .05, OAK, r); c, s = math.cos(r), math.sin(r)
    for u in (-.17, .17):
        for v in (-.17, .17): px, py = x + u * c - v * s, y + u * s + v * c; beam((px, py, Z0), (px, py, Z0 + (.98 if v < 0 else .44)), .045, .045, DARK)
    for h in (.65, .78, .92): beam((x - .17 * c + .17 * s, y - .17 * s - .17 * c, Z0 + h), (x + .17 * c + .17 * s, y + .17 * s - .17 * c, Z0 + h), .02, .07, OAK)
barrel(7.95, 3.75, Z0); barrel(7.9, 4.35, Z0, .9); barrel(7.92, 4.0, Z0 + .8, .8)
box(3.9, 1.0, Z0 + .008, 2.0, 1.25, .012, CLOTH, -.05); box(3.9, 1.0, Z0 + .012, 1.75, 1.0, .012, GOLD, -.05); box(3.9, 1.0, Z0 + .016, 1.65, .9, .012, CLOTH, -.05)
# chandelier, banners, hanging sign
cx, cy, cz = 4.3, 3.6, Z0 + 2.75
link(lathe(((.5, 0), (.55, .0), (.55, .06), (.5, .06)), 28), IRON, (cx, cy, cz)); beam((cx, cy, cz + .7), (cx, cy, RZ - .9), .02, .02, IRON)
for i in range(8): a = i * .785; candle(cx + math.cos(a) * .52, cy + math.sin(a) * .52, cz + .06, 0, .1)
for i in range(4): a = i * 1.571; beam((cx + math.cos(a) * .52, cy + math.sin(a) * .52, cz + .05), (cx, cy, cz + .7), .015, .015, IRON)
light('POINT', (cx, cy, cz - .15), CANDLE, 75, .35)
lantern(2.1, RY + .4, Z0 + 2.1, 22, 1); lantern(6.3, RY + .2, Z0 + 2.1, 22, 1)
for i in range(16): # string lights along the cut roof edge
    t = i / 15; x = .2 + t * 8; z = RZ - 1.55 - .3 * math.sin(math.pi * ((t * 3) % 1)); link(rock(1), CORE, (x, RY - .75, z), sc=.055)
    if i: beam(pv, (x, RY - .75, z + .03), .012, .012, IRON)
    pv = (x, RY - .75, z + .03)
# outside: signpost, torches, campfire, woodpile, cobbled street
def text(s, loc, rot, size, m):
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = .012; c.align_x = 'CENTER'; c.align_y = 'CENTER'; o = bpy.data.objects.new('t', c); o.location = loc; o.rotation_euler = rot; COL.objects.link(o); c.materials.append(m)
gxs, gys = 6.3, -1.7
beam((gxs - 1, gys, 0), (gxs - 1, gys, 2.5), .16, .16); beam((gxs - 1.2, gys, 2.35), (gxs + .95, gys, 2.35), .13, .13); box(gxs, gys, 1.72, 1.55, .08, .85, OAK, bev=.03)
text('THE\nBRASS STAG', (gxs, gys - .055, 1.72), (math.pi / 2, 0, 0), .27, GOLD); lantern(gxs - .6, gys - .25, 0, 14); lantern(gxs + .9, gys, 1.98, 24, 1); light('POINT', (gxs + .3, gys - .75, 2.1), CANDLE, 16, .1)
torch(2.6, -.9, 0); torch(5.2, -.9, 0); torch(9.4, 1.4, 0)
fire(9.6, -3.6, 0, .34, 260, 12)
for i in range(13): a = i * math.tau / 13; link(rock(i % 8), STONE, (9.6 + math.cos(a) * .62, -3.6 + math.sin(a) * .62, .08), (0, 0, a), (.24, .32, .24))
beam((8.9, -2.3, .2), (10.1, -2.0, .2), .34, .34, BARK, .1); beam((10.9, -4.3, .2), (11.1, -3.0, .2), .34, .34, BARK, .1)
def logs(x, y, n, rz):
    c, s = math.cos(rz), math.sin(rz)
    for r in range(5):
        for i in range(n - r):
            u = (i + r / 2 - n / 2) * .2; o = link(lathe(((.095, 0), (.095, .55)), 10), BARK, (x + u * c, y + u * s, .1 + r * .17), (math.pi / 2, 0, rz)); link(lathe(((.08, 0), (.08, .01)), 10), TABLE, (x + u * c + s * .555, y + u * s - c * .555, .1 + r * .17), (math.pi / 2, 0, rz))
logs(1.3, -.35, 8, 0); logs(9.3, 4.4, 8, math.pi / 2); barrel(9.1, 2.6, 0); barrel(9.65, 2.95, 0, .9); barrel(9.0, 6.4, 0)
def road(x, y): # signed distance to the street's middle (runs across the lower right)
    return ((x - 11.2) * .82 + (y + 2.4) * -.57) + .5 * math.sin((x + y) * .35)
def path(x, y): return (x - 3.85 - (-y - .9) * 1.05 - .35 * math.sin(y * 1.1)) * .72 if y < -.9 else 9
for i in range(2600):
    u, v = R.uniform(-9, 9), 0
gx = -10.0
import itertools
pts = []
for i, j in itertools.product(range(-26, 80), range(-60, 44)):
    x, y = i * .29 + (j % 2) * .145 + R.uniform(-.04, .04), j * .25 + R.uniform(-.03, .03)
    if x < -.3 + LX + .5 and x > -.4 and -.75 < y < LY + .3: continue
    d = abs(road(x, y))
    if d < 1.45 + R.uniform(-.2, .15): pts.append((x, y, 1.0))
    elif abs(path(x, y)) < .75 + R.uniform(-.3, .1) and y > -9.5 and R.random() < .72: pts.append((x, y, 1.12))
for x, y, s in pts: link(rock(R.randrange(8), .5), COBB, (x, y, -.01 + R.uniform(-.015, .015)), (R.uniform(-.05, .05), R.uniform(-.05, .05), R.uniform(0, 3.1)), (.28 * s, .245 * s, .3))
# ground
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=170, y_segments=170, size=26)
for v in bm.verts:
    x, y = v.co.x + 4, v.co.y; v.co = Vector((x, y, -.02 + .10 * noise.noise(Vector((x * .5, y * .5, 0))) + .03 * noise.noise(Vector((x * 2.5, y * 2.5, 3))) - (.05 if abs(road(x, y)) < 1.6 else 0)))
    if -.2 < x < LX + .2 and -.6 < y < LY: v.co.z = -.08
gme = bpy.data.meshes.new('ground'); bm.to_mesh(gme); bm.free(); gme.shade_smooth(); link(gme, DIRT)
# foliage
def leafmesh(n, r, size, squash=.8, seed=0, blobs=7):
    q = random.Random(seed); v, f = [], []; B = [(Vector((q.gauss(0, .42), q.gauss(0, .42), q.gauss(0, .3))) * r, r * q.uniform(.4, .62)) for _ in range(blobs)]
    for i in range(n):
        c, br = q.choice(B); d = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized(); p = c + d * br * q.uniform(.75, 1.05); p.z *= squash
        t = (d + Vector((q.gauss(0, .6), q.gauss(0, .6), q.gauss(0, .6)))).normalized(); a = t.orthogonal().normalized(); a.rotate(Quaternion(t, q.uniform(0, 6.3))); b = t.cross(a); s = size * q.uniform(.6, 1.3); k = len(v)
        v += [p - a * s, p + b * s * .45, p + a * s, p - b * s * .45]; f.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('leaves'); me.from_pydata(v, [], f); me.update(); return me
def pinemesh(seed, h=7.5):
    q = random.Random(seed); v, f = [], []; z = 1.0
    while z < h:
        t = (z - 1) / (h - 1); rad = (1 - t) ** .85 * 1.9 + .06; nb = int(8 + 9 * (1 - t))
        for i in range(nb):
            a = q.uniform(0, 6.283); L = rad * q.uniform(.75, 1.1); dr = -.32 * L; ca, sa = math.cos(a), math.sin(a)
            for s in range(int(6 + L * 13)):
                u = q.uniform(.1, 1); w = .34 * L * (1 - u) + .07; o = q.uniform(-w, w); p = Vector((ca * L * u - sa * o, sa * L * u + ca * o, z + dr * u * u + q.uniform(-.04, .04)))
                d = Vector((ca - sa * o / w * .9, sa + ca * o / w * .9, -.25)).normalized() * q.uniform(.12, .24); e = d.cross(Vector((0, 0, 1))).normalized() * .03; k = len(v)
                v += [p - e, p + e, p + d]; f.append((k, k + 1, k + 2))
        z += .19 + .1 * (1 - t)
    me = bpy.data.meshes.new('pine'); me.from_pydata(v, [], f); me.update(); return me
PN = [pinemesh(i) for i in range(3)]; TR = [leafmesh(5200, 1.5, .11, .85, i, 9) for i in range(3)]; BU = [leafmesh(1500, .5, .07, .75, 9 + i, 5) for i in range(3)]
def pine(x, y, s): link(R.choice(PN), PINE, (x, y, 0), (0, 0, R.uniform(0, 6)), s); beam((x, y, -.1), (x, y, 6.6 * s), .2 * s, .2 * s, BARK)
def tree(x, y, s, m=LEAF): link(R.choice(TR), m, (x, y, 3.3 * s), (0, 0, R.uniform(0, 6)), s); beam((x, y, -.1), (x + .1, y, 3.2 * s), .26 * s, .26 * s, BARK); beam((x, y, 1.7 * s), (x + .8 * s, y + .3, 3.1 * s), .12, .12, BARK); beam((x, y, 1.5 * s), (x - .7 * s, y - .2, 3 * s), .12, .12, BARK)
def bush(x, y, s, m=LEAF): link(R.choice(BU), m, (x, y, .25 * s), (0, 0, R.uniform(0, 6)), s)
for i in range(70):
    x, y = R.uniform(-9, 12), R.uniform(8.2, 21)
    if (x - y < -4 or y > 10) and not (-12 < x < -4 and y < 13.5): pine(x, y, R.uniform(.8, 1.35)) if abs(road(x, y)) > 2.4 else 0
for i in range(26):
    x, y = R.uniform(-12, -2.2), R.uniform(-6, 9); (pine if R.random() < .7 else lambda a, b, s: tree(a, b, s, R.choice([LEAF, AUT])))(x, y, R.uniform(.75, 1.15)) if x < -2.4 - max(0, -y) * .25 else 0

for i in range(46):
    x, y = R.uniform(-20, -3), R.uniform(12.5, 24); pine(x, y, R.uniform(.85, 1.3))
for i in range(12): x, y = R.uniform(-16, -9), R.uniform(3, 9); pine(x, y, R.uniform(.7, 1.0)) if x < -11.5 or y < 5 else 0
tree(12.4, -12.0, .8, AUT); tree(20.6, -5.2, .85, LEAF); tree(15.2, 2.6, .8, AUT); tree(-2.4, 5.6, 1.15, AUT); tree(-3.4, 1.0, 1.0, AUT);  pine(-2.8, -5.2, .7); pine(15.6, 1.4, .8)
for x, y, s in ((-.7, .6, 1), (-.8, 2.2, 1.2), (-.7, 4.0, 1), (-.6, 6.0, 1.2), (8.9, -.2, .9), (.5, -1.5, .6), (-1.6, -2.9, .9), (1.6, -5.6, 1.1), (2.2, -6.6, .9), (6.0, -5.6, 1), (5.4, -4.9, .7), (9.0, 7.4, 1.1), (-1.5, -1.2, 1.0), (11.0, -9.6, 1.1), (12.0, -10.2, 1.3), (13.2, -10.8, 1.1), (14.6, -9.6, .9), (16.4, -8.6, 1.2), (17.6, -7.6, 1.2), (18.8, -7.2, 1.4), (19.4, -6.0, 1.2), (15.6, -10.2, 1.4), (17.2, -9.4, 1.3), (9.2, -8.8, .9), (12.2, -1.2, 1.0), (13.0, -.2, 1.2), (12.0, 1.6, .9), (7.3, -5.6, .8), (8.0, -6.4, 1.0)): bush(x, y, s, R.choice([LEAF, LEAF, AUT]))
def tuft(seed):
    q = random.Random(seed); v, f = [], []
    for i in range(26):
        a, r = q.uniform(0, 6.3), q.uniform(0, .13); p = Vector((math.cos(a) * r, math.sin(a) * r, 0)); d = Vector((math.cos(a) * .07, math.sin(a) * .07, q.uniform(.1, .24))); e = Vector((-math.sin(a), math.cos(a), 0)) * .009; k = len(v); v += [p - e, p + e, p + d]; f.append((k, k + 1, k + 2))
    me = bpy.data.meshes.new('tuft'); me.from_pydata(v, [], f); me.update(); return me
TU = [tuft(i) for i in range(5)]; LF = boxm(.07, .05, .006, .002)
for i in range(12500):
    x, y = R.uniform(-9, 22), R.uniform(-14, 11)
    if -.3 < x < LX + .4 and -.7 < y < LY + .2: continue
    if abs(road(x, y)) < 1.5 or abs(path(x, y)) < .8: continue
    g = noise.noise(Vector((x * .55, y * .55, 9)))
    if g > -.16: link(R.choice(TU), GRASS, (x, y, -.03), (0, 0, R.uniform(0, 6)), R.uniform(.7, 1.5))
for i in range(1500): x, y = R.uniform(-6, 21), R.uniform(-11, 8); link(LF, AUT, (x, y, .055 if not (0 < x < LX and 0 < y < LY) else Z0 + .004), (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6)), R.uniform(.7, 1.4)) if not (0 < x < LX and .8 < y < LY) else 0
# neighbour cottage up the street, lit windows
def cottage(x, y, w, d, h):
    stonewall((x, y), (x + w, y), 0, 1.1); stonewall((x + w, y), (x + w, y + d), 0, 1.1); box(x + w / 2, y + d / 2, h / 2, w - .1, d - .1, h, PLAS)
    for u in (0, w / 3, 2 * w / 3, w): beam((x + u, y - .02, 1.05), (x + u, y - .02, h), .16, .14)
    for u in (0, d / 2, d): beam((x + w + .02, y + u, 1.05), (x + w + .02, y + u, h), .14, .16)
    for z in (1.1, h): beam((x - .1, y - .03, z), (x + w + .1, y - .03, z), .16, .16); beam((x + w + .03, y - .1, z), (x + w + .03, y + d + .1, z), .16, .16)
    top = h + d / 2 * 1.3
    bm = bmesh.new(); v = [bm.verts.new(p) for p in ((x + w - .02, y, h), (x + w - .02, y + d, h), (x + w - .02, y + d / 2, top))]; bm.faces.new(v); me = bpy.data.meshes.new('g'); bm.to_mesh(me); bm.free(); link(me, PLAS)
    for s in (0, d): beam((x + w + .03, y + s, h), (x + w + .03, y + d / 2, top), .16, .16)
    slates(x - .3, x + w + .35, y + d / 2, top, -1, int((d / 2 + .4) / .122), 1.3); box(x + w / 2, y + d * .5, h + .4, w, .1, 1.5, MORT)
    for wx in (w / 6, w * 5 / 6): box(x + wx, y - .06, h - .75, .5, .06, .7, WGLOW); beam((x + wx, y - .11, h - 1.12), (x + wx, y - .11, h - .38), .04, .04); beam((x + wx - .28, y - .11, h - .75), (x + wx + .28, y - .11, h - .75), .04, .04)
    box(x + w + .04, y + d / 2, h + .5, .06, .45, .6, WGLOW); box(x + w / 2, y - .08, .95, .85, .08, 1.9, DARK); light('POINT', (x + w / 2, y - .8, 1.9), CANDLE, 45, .1); light('POINT', (x + w + .8, y + d / 2, 2), CANDLE, 30, .1)
    stonewall((x + .6, y + d * .72), (x + 1.2, y + d * .72), h, top + .6, .55)
cottage(-9.6, 8.6, 3.8, 3.2, 2.9); torch(-5.0, 7.6, 0); torch(13.9, -2.2, 0); torch(11.0, -7.2, 0); torch(6.4, -7.2, 0, 40)

# ---------------------------------------------------------------- light layers, camera, render
light('SUN', (0, 0, 20), (.36, .54, 1), 1.0, .03, 'sky', (math.radians(48), math.radians(14), math.radians(-150)))
light('SUN', (0, 0, 20), (1, .87, .68), 4.2, .012, 'sun', (math.radians(46), 0, math.radians(-62)))
wd = bpy.data.worlds.new('w'); S.world = wd; wd.use_nodes = True; BG = wd.node_tree.nodes['Background']
ctr = Vector((4.75, 2.55, 1.0)); el = math.radians(31); fov = math.radians(19); hh = 20.8
d = Vector((math.cos(el) * .7071, -math.cos(el) * .7071, math.sin(el))); dist = hh / 2 / math.tan(fov / 2)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); COL.objects.link(cam); S.camera = cam
cam.location = ctr + d * dist; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = fov; cam.data.clip_end = 300
S.render.engine = 'CYCLES'; c = S.cycles; c.samples = SPP; c.use_denoising = True; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transparent_max_bounces = 6; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
S.render.use_simplify = True
try: c.texture_limit_render = '1024'
except Exception: pass
pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = t; pr.get_devices()
        for dv in pr.devices: dv.use = dv.type == t
        c.device = 'GPU'; break
    except Exception as e: print(t, e)
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = W, H, 100
S.view_settings.view_transform = 'Raw'; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '16'
print('OBJECTS', len(S.objects), 'pieces')
print('built', round(time.time()-T0,1)); bpy.ops.wm.save_as_mainfile(filepath=OUT)
