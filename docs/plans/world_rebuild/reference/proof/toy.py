import bpy, sys, math
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
def mat(n, layer, tint, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.5, .4, .3, 1)
    if emit: b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = emit
    m['layer'] = layer; m['tint'] = tint; return m
WOOD, WALL, ROOF, STONE = mat('wood', 0, (1, .8, .6)), mat('wall', 1, (1, .95, .85)), mat('roof', 2, (.6, .7, .9)), mat('stone', 3, (.8, .8, .8))
FA, FB = mat('emit_A', 3, (1, .6, .2), 20), mat('emit_B', 3, (1, .8, .4), 12)
def col(n):
    c = bpy.data.collections.get('part_' + n)
    if not c: c = bpy.data.collections.new('part_' + n); S.collection.children.link(c)
    return c
def box(part, a, b, m):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.scale = [b[i] - a[i] for i in range(3)]; o.location = [(a[i] + b[i]) / 2 for i in range(3)]
    for c in list(o.users_collection): c.objects.unlink(o)
    col(part).objects.link(o); o.data.materials.append(m)
def light(n, loc, e, r=.1):
    d = bpy.data.lights.new(n, 'POINT'); d.energy = e; d.shadow_soft_size = r; o = bpy.data.objects.new(n, d); o.location = loc; S.collection.objects.link(o)
# room: 6 x 5 cells; game cell (x, y) = Blender (x, -y); back walls at north (Blender y 0) and west (x 0)
W, D, H = 6, 5, 2.0
box('in_floor', (0, -D, -.1), (W, 0, 0), WOOD)
box('in_walls', (0, -.12, 0), (W, 0, H), WALL); box('in_walls', (0, -D, 0), (.12, 0, H), WALL)
box('in_props', (2.5, -.7, 0), (3.7, -.12, 1.1), STONE); box('in_props', (2.8, -.72, .1), (3.4, -.6, .5), FA)
box('in_props', (2.4, -3.2, .55), (3.8, -2.4, .65), WOOD); box('in_props', (2.5, -2.9, 0), (2.7, -2.7, .55), WOOD); box('in_props', (3.5, -2.9, 0), (3.7, -2.7, .55), WOOD)
box('in_props', (5.0, -4.3, 1.5), (5.15, -4.15, 1.7), FB)
box('front_wall', (0, -D, .35), (W, -D + .12, H), WALL); box('front_wall', (W - .12, -D, .35), (W, 0, H), WALL)
box('stub', (0, -D, 0), (2.4, -D + .12, .35), WALL); box('stub', (3.4, -D, 0), (W, -D + .12, .35), WALL); box('stub', (W - .12, -D, 0), (W, 0, .35), WALL)
for i in range(5): box('roof_%d' % i, (-.2 + 0, -D - .2 + i * (D + .4) / 5, H + .05 * i), (W + .2, -D - .2 + (i + 1) * (D + .4) / 5, H + .05 * i + .12), ROOF)
light('A.hearth', (3.1, -.95, .4), 60); light('B.lamp', (5.07, -4.22, 1.35), 14)
s = bpy.data.lights.new('SUN', 'SUN'); s.energy = math.pi; s.angle = .03; so = bpy.data.objects.new('SUN', s); so.rotation_euler = (math.radians(38), math.radians(-28), 0); S.collection.objects.link(so)
for m in bpy.data.meshes: pass
bpy.ops.wm.save_as_mainfile(filepath=A[0])
