"""A picture of baked fine models, light mesh with its own tile, in a warm sun.  blender -b --python look.py -- OUT.png SIZE id [id ...] [--dense] [--zoom=1] [--az=45]"""
import bpy, math, os, sys
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
O = dict((a[2:].split('=') + ['1'])[:2] for a in A if a.startswith('--'))
A = [a for a in A if not a.startswith('--')]
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'build', 'world3d', 'models')
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
x, boxes = 0.0, []
for i in A[2:]:
    with bpy.data.libraries.load(os.path.join(D, i + ('_dense' if 'dense' in O else '') + '.blend')) as (src, dst):
        dst.objects = [n for n in src.objects if (n.startswith('hi_') if 'dense' in O else n == i)]
    obs = dst.objects
    co = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in obs])
    r = np.hypot(np.ptp(co[:, 0]), np.ptp(co[:, 1])) / 2
    x += r
    for o in obs:
        S.collection.objects.link(o)
        a = math.radians(45)
        o.location = (x * math.cos(a), x * math.sin(a), 0)
        if 'dense' not in O:
            m = bpy.data.materials.new(i)
            m.use_nodes = True
            t = m.node_tree
            b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
            c, n = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeTexImage')
            c.image = bpy.data.images.load(os.path.join(D, i + '_col.png'))
            n.image = bpy.data.images.load(os.path.join(D, i + '_nrm.png'))
            n.image.colorspace_settings.name, n.image.alpha_mode = 'Non-Color', 'CHANNEL_PACKED'
            sep, com, nm = t.nodes.new('ShaderNodeSeparateColor'), t.nodes.new('ShaderNodeCombineColor'), t.nodes.new('ShaderNodeNormalMap')
            t.links.new(c.outputs[0], b.inputs['Base Color'])
            t.links.new(n.outputs[0], sep.inputs[0])
            t.links.new(sep.outputs[0], com.inputs[0])
            t.links.new(sep.outputs[1], com.inputs[1])
            com.inputs[2].default_value = 1
            t.links.new(com.outputs[0], nm.inputs['Color'])
            t.links.new(nm.outputs[0], b.inputs['Normal'])
            t.links.new(sep.outputs[2], b.inputs['Roughness'])
            o.data.materials.clear()
            o.data.materials.append(m)
    boxes.append((x, r, co[:, 2].max()))
    x += r + .15
mid, wide, high = x / 2, x, max(b[2] for b in boxes)
bpy.ops.mesh.primitive_plane_add(size=60)
g = bpy.data.materials.new('g')
g.use_nodes = True
next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.16, .165, .17, 1)
bpy.context.object.data.materials.append(g)
az, el = math.radians(float(O.get('az', 45))), math.radians(float(O.get('el', 30)))
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
S.collection.objects.link(cam)
cam.data.type = 'ORTHO'
w, h = [int(q) for q in A[1].split('x')]
S.render.resolution_x, S.render.resolution_y = w, h
cam.data.ortho_scale = max(wide * 1.12, (high * .87 + wide * .5 + .15) * w / h) / float(O.get('zoom', 1))
c = np.array([mid * math.cos(math.radians(45)), mid * math.sin(math.radians(45)), high * float(O.get('at', .45))])
d = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
cam.location = c + d * 20
cam.rotation_euler = (math.pi / 2 - el, 0, az)
S.camera = cam
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN'))
sun.data.energy, sun.data.angle, sun.data.color = 4.2, .03, (1, .93, .82)
sun.rotation_euler = (math.radians(48), 0, math.radians(-18))
S.collection.objects.link(sun)
S.world = bpy.data.worlds.new('w')
S.world.use_nodes = True
S.world.node_tree.nodes['Background'].inputs[0].default_value = (.55, .66, .85, 1)
S.world.node_tree.nodes['Background'].inputs[1].default_value = .75
S.render.engine = 'CYCLES'
S.cycles.samples = int(O.get('spp', 40))
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.render.filepath = os.path.abspath(A[0])
bpy.ops.render.render(write_still=True)
