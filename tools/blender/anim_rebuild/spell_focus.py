"""spell_focus: cast clip with the orb floating over an upturned palm, aura effects (EEVEE). -- female|male check|render"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weapons_lib import *
from bpy_extras.object_utils import world_to_camera_view
sex, MODE = sys.argv[sys.argv.index('--') + 1:][:2]
rig = rk.Rig(GLB[sex]); sc = rig.sc
CLIP = 'mage_soell_cast_3'
N = int(bpy.data.actions[CLIP].frame_range[1]) + 1
poses = [rk.Pose.from_frame(rig, CLIP, f) for f in range(N)]
orb = items(rig, ['spell_focus'])[0]
UP = Vector((0, 0, 1))


def palm_up(P, side, off, swivel):
    S, W = P.pos(side + 'Arm'), P.pos(side + 'Hand')
    L = level(P); Li = L.inverted()
    r = Li @ (W - S)                    # x: her left +, y: back +, z: up
    r = Vector((min(r.x, -0.10) - off[0], min(r.y, -0.20) - off[1], max(-0.42, min(r.z, -0.22)) + off[2] * 0.6))
    reach = sum(P.r.L[side])
    if r.length > 0.93 * reach:
        r = r.normalized() * 0.93 * reach
    Wn = S + L @ r
    ax = nrm(Wn - S)
    pole = L @ Vector((-0.6, 0.45, -1.0)); pole = nrm(pole - ax * pole.dot(ax))
    pole = rk.rot(ax, math.radians(swivel)) @ pole
    P.arm(side, Wn, pole)
    fa = nrm(Wn - P.pos(side + 'ForeArm'))
    d = nrm(Vector((fa.x, fa.y, fa.z * 0.45)))
    n = nrm(UP - d * d.z)
    P.hand(side, d, d.cross(n))
    P.fist(side, open_deg=16)


def orb_pos(P, f):
    d, t, n, W = P.hand_axes('Right')
    return W + d * 0.075 + n * 0.02 + UP * (0.14 + 0.018 * math.sin(2 * math.pi * f / 27.0))


def orb_matrix(P, f):
    M = Matrix.Rotation(2 * math.pi * f / N, 4, 'Z') @ Matrix.Rotation(0.25, 4, 'X')
    M.translation = orb_pos(P, f)
    return M


rig.new_action('base', N)
for f, P in enumerate(poses):
    rig.key(P, f)
joints(rig, sex + ' spell_focus SOURCE-CLIP', [], standing=False)
declip(rig, poses, 'Right', apply_fn=palm_up, extra=(-40, -20, 0, 20, 40), name=sex, face=True, margin=0.012 if sex == 'male' else 0.0)
# the orb (its centre does not depend on the frame's bob for the search) against the body
declip(rig, poses, 'Left', name=sex)
rig.new_action('focus_cast', N)
for f, P in enumerate(poses):
    rig.key(P, f); rk.key_matrix(orb, orb_matrix(P, f), f)
strict(rig, [orb], N, sex + ' spell_focus')
joints(rig, sex + ' spell_focus', [orb], standing=False)
# palm check
up = []
for f, P in enumerate(poses):
    up.append(P.hand_axes('Right')[2].z)
print('PALM up-ness min %.2f mean %.2f' % (min(up), sum(up) / N))
# release = the frame the casting hand is furthest forward
fwd = [-(level(P).inverted() @ (P.pos('RightHand') - P.pos('RightArm'))).y for P in poses]
REL = max(range(8, N - 14), key=lambda f: fwd[f])
print('RELEASE frame', REL, 'of', N)
if MODE == 'bake':       # batch source (the aura effects are a preview only: sprites have none)
    bake(rig, sex, 'focus', N, {'spell_focus': [orb_matrix(P, f) for f, P in enumerate(poses)]})
    sys.exit(0)
if MODE == 'check':
    sys.exit(0)


def emit(name, rgb, strength, alpha=1.0, rim=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*rgb, 1); em.inputs[1].default_value = strength
    if alpha >= 1.0 and not rim:
        nt.links.new(em.outputs[0], out.inputs[0]); return m
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mix = nt.nodes.new('ShaderNodeMixShader')
    if rim:
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = alpha
        nt.links.new(lw.outputs['Facing'], mul.inputs[0]); nt.links.new(mul.outputs[0], mix.inputs[0])
    else:
        mix.inputs[0].default_value = alpha
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.surface_render_method = 'BLENDED'
    return m


def ball(r, mat, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r)
    o = bpy.context.object; o.data.materials.append(mat); return o


def put(o, f, p, s):
    o.location = p; o.scale = (s, s, s)
    o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)


cyan, violet, white = emit('cy', (0.10, 0.75, 1.0), 4.0), emit('vi', (0.55, 0.18, 1.0), 5.0), emit('wh', (0.8, 0.95, 1.0), 6.0)
shell = emit('shell', (0.25, 0.45, 1.0), 2.0, alpha=0.75, rim=True)
rng = random.Random(5)
halo = ball(0.125, shell, 3)
motes = []
for i in range(18):
    ring = i % 3
    ax = Matrix.Rotation((0.35, -0.7, 1.25)[ring], 4, 'X') @ Matrix.Rotation(ring * 2.1, 4, 'Z')
    motes.append((ball(0.0105 if i % 2 else 0.0085, (cyan, violet, white)[i % 3]), ax, i / 18.0 * 6.283 * 3, (0.135, 0.165, 0.195)[ring], (2, -1, 1)[ring]))
sparks = []
for i in range(70):
    d = Vector((rng.gauss(0, 1), rng.gauss(0, 1) - 0.4, rng.gauss(0, 1))).normalized()
    sparks.append((ball(rng.uniform(0.007, 0.015), (cyan, violet, white)[i % 3], 1), d, rng.uniform(0.22, 0.55), rng.randint(0, 2)))
lamp = bpy.data.objects.new('orblight', bpy.data.lights.new('orblight', 'POINT'))
lamp.data.color = (0.35, 0.6, 1.0); lamp.data.shadow_soft_size = 0.08; sc.collection.objects.link(lamp)
POS = []
for f, P in enumerate(poses):
    c = orb_pos(P, f); POS.append(c)
    since = f - REL
    charge = max(0.0, 1.0 - (REL - f) / 14.0) if f <= REL else 0.0
    flash = max(0.0, 1.0 - since / 9.0) if since >= 0 else 0.0
    put(halo, f, c, 1.0 + 0.06 * math.sin(f * 0.9) + 0.3 * charge + 0.35 * flash)
    for o, ax, ph, r, sp in motes:
        a = ph + sp * 2 * math.pi * f / N * 2
        rr = r * (1.0 - 0.3 * charge) + 0.14 * flash
        put(o, f, c + (ax @ Vector((math.cos(a) * rr, math.sin(a) * rr, 0))), 1.0 + 0.6 * charge)
    for o, d, reach, delay in sparks:
        k = (since - delay) / 11.0
        if 0 <= k <= 1:
            put(o, f, c + d * (0.06 + reach * (1 - (1 - k) ** 2)), 1.0 - k * 0.85)
        else:
            put(o, f, c, 0.0001)
    lamp.location = c + UP * 0.02; lamp.keyframe_insert('location', frame=f)
    lamp.data.energy = 3.0 + 6.0 * charge + 8.0 * flash; lamp.data.keyframe_insert('energy', frame=f)
# look
rig.camera(Vector((-1, 0, 0.12)), 2.9, Vector((0, -0.25, 1.1)), res=(360, 400))
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'
w = sc.world; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.055, 0.065, 0.11, 1); bg.inputs[1].default_value = 1.0
for nm, e, rot, col in (('key', 2.5, (0.75, -0.55, 0.0), (1, 0.96, 0.9)), ('fill', 1.3, (1.3, 0.9, 0.0), (0.8, 0.85, 1.0))):
    l = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); l.data.energy = e; l.data.color = col; l.rotation_euler = rot
    sc.collection.objects.link(l)
proj = {}
for vn, dv in (('front', (-0.55, -1, 0.2)), ('side', (-1, 0, 0.12))):
    cam = rig.camera(Vector(dv), 2.9, Vector((0, -0.25, 1.1)), res=(360, 400))
    sc.render.engine = 'BLENDER_EEVEE'
    bpy.context.view_layer.update()
    pr = []
    for f in range(N):
        sc.frame_set(f); sc.render.filepath = '%s/fr2/raw_focus_%s_%s_%03d.png' % (O, sex, vn, f); bpy.ops.render.render(write_still=True)
        v = world_to_camera_view(sc, cam, POS[f])
        pr.append((v.x * 360, (1 - v.y) * 400))
    proj[vn] = pr
json.dump({'proj': proj, 'rel': REL, 'N': N}, open('%s/fr2/focus_%s.json' % (O, sex), 'w'))
print('DONE', sex, N)
