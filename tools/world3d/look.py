"""Four quick pictures of a set at the game's angle: closed_day, closed_night, open_day, open_night (540 x 960).

  blender -b <set.blend> --python look.py -- <out_dir> [--only=open_night,...] [--spp=16] [--wide=15.6] [--at=x,h,z] [--name=] [--size=540x960] [--bare]

Sky, sun and fires have the strengths the game uses, so what looks right here looks right there. "Open" is what the hero sees
inside: roof, front and upper storey gone; upstairs_night: only the upper floor's rooms. The camera looks at the set's `view` (its focal light unless the set says otherwise).
"""
import bpy, json, math, os, sys, time
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]
O = dict((a[2:].split('=', 1) + ['1'])[:2] for a in A[1:])
S = bpy.context.scene
T0 = time.time()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from setkit.core import material, LAYERS  # noqa: E402
w, d = S.get('size', (6, 5))
SKY = {'day': ((.35, .42, .55), (1.3, 1.15, .9), .25), 'night': ((.10, .14, .27), (.08, .12, .24), 1.0)}

# the ground: cobbles before the door, turf round it (only for the look; never in the .blend)
for n, layer, tint, x0, z0, x1, z1, up in (('g1', 'turf', (.40, .42, .36), -40, -40, 60, 60, -.10), ('g2', 'cobbles', (.34, .31, .29), -24, d + .9, w + 26, d + 4.3, -.088), ('g3', 'cobbles', (.40, .37, .35), 1.5, d - .5, w - 1, d + 1, -.086)):
    me = bpy.data.meshes.new(n)
    me.from_pydata([(x0, -z1, up), (x1, -z1, up), (x1, -z0, up), (x0, -z0, up)], [], [(0, 1, 2, 3)])
    sp = LAYERS[layer]['span']
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', [v / sp for p in ((x0, -z1), (x1, -z1), (x1, -z0), (x0, -z0)) for v in p])
    me.materials.append(material('look_' + layer, LAYERS[layer]['layer'], tint))
    S.collection.objects.link(bpy.data.objects.new(n, me))

if 'bare' not in O:
    from look_scene import around  # noqa: E402
    around(w, d)

S.world = S.world or bpy.data.worlds.new('w')
S.world.use_nodes = True
bg = next(n for n in S.world.node_tree.nodes if n.type == 'BACKGROUND')
suns = [o for o in S.objects if o.type == 'LIGHT' and o.name.startswith('SUN')]
fires = [(o.data, o.data.energy, o.location.z) for o in S.objects if o.type == 'LIGHT' and not o.name.startswith('SUN')]
glows = []
for m in bpy.data.materials:
    if m.name.startswith('emit_') and m.use_nodes:
        i = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
        glows.append((i, i.default_value))

spills = []  # what the light grid does in the game: light that falls out of doors and windows
for p in json.loads(S.get('spills', '[]')):
    l = bpy.data.lights.new('spill', 'POINT')
    l.color, l.shadow_soft_size = (1.6, .95, .45), .25
    o = bpy.data.objects.new('spill', l)
    o.location = (p['at'][0], -(p['at'][2] + 1.3), p['at'][1] + .5)
    S.collection.objects.link(o)
    spills.append((l, p['power'] * 42))

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
S.collection.objects.link(cam)
S.camera = cam
cam.data.type, cam.data.clip_end = 'ORTHO', 200
cam.rotation_euler = (math.radians(60), 0, math.radians(45))
back = Vector((.6124, -.6124, .5))
S.render.resolution_x, S.render.resolution_y = (int(v) for v in O.get('size', '540x960').split('x'))
S.render.engine = 'CYCLES'
if 'gpu' in O:                                       # on the graphics card: two pictures on the processor and one here go side by side
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'CUDA'
    pr.get_devices()
    for q in pr.devices:
        q.use = q.type == 'CUDA'
    S.cycles.device = 'GPU'
S.cycles.samples, S.cycles.use_denoising = int(O.get('spp', 16)), True
S.cycles.max_bounces, S.cycles.diffuse_bounces, S.cycles.glossy_bounces = 5, 4, 1
S.cycles.sample_clamp_indirect = 4
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.render.use_persistent_data = True
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
tall = S.get('height', 6)
for name in O.get('only', 'open_night,closed_night,open_day,closed_day').split(','):
    how, when = name.split('_')[:2]
    sky, sun, fire = SKY[when]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*sky, 1), 1
    for o in suns:
        o.data.color, o.data.energy = sun, math.pi
    for l, e, high in fires:  # upstairs, the lamps of the hidden ground floor are out
        l.energy = e * fire * (how != 'upstairs' or high > S.get('storey', 3.2))
    for l, e in spills:
        l.energy = e * fire * (how in ('closed', 'upstairs'))
    for i, v in glows:
        i.default_value = v * max(fire, .45)
    for o in S.objects:
        if o.type == 'MESH':
            o.hide_render = (how == 'open' and o.name.startswith(('roof', 'front', 'up_'))) or (how == 'closed' and o.name.startswith('up_in')) \
                or (how == 'upstairs' and o.name.startswith(('roof', 'up_front', 'in_')))
    at = [float(v) for v in O['at'].split(',')] if 'at' in O else list(S.get('view' if how == 'open' else 'none', (w / 2, tall * .35, d / 2)))
    wide = float(O.get('wide', 15.6 if how == 'open' else max(15.6, (w + d) * .7071 + 1.5)))
    cam.data.ortho_scale = wide * max(1, S.render.resolution_y / S.render.resolution_x)
    cam.location = Vector((at[0], -at[2], at[1])) + back * 90
    S.render.filepath = os.path.join(OUT, O.get('name', '') + name + '.png')
    bpy.ops.render.render(write_still=True)
    print('LOOK', S.render.filepath, '%.0f s' % (time.time() - T0), flush=True)
