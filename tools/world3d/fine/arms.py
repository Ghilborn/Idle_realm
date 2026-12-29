"""The hero's own things on show in his home (the owner, 29 December 2026: "More weapons hanging on walls (using actual existing weapon models), display mannequins with armor (existing armor
models)"): his weapons of the third tier on boards at the wall, and suits he can wear on wooden figures. Nothing of them is modelled anew: his shape and paint, on a light mesh. Tile 'arms_a'."""
import math, os, subprocess, tempfile
import bpy
import numpy as np
from mathutils import Matrix, Vector
from shapes import *
import shapes
import home
from home import V, at, rot, P, lay, poses
from small import sculpt, ell, pill, turned_
import small, hall

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
TIERS = '02de5166'  # (the commit on main with the weapons in four tiers)
PLACE = tempfile.mkdtemp()
HIS = []


def fetch(path):
    """All meshes of one of his files as one, in the pose it is given, its metal as paint."""
    was = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in was]
    rig = next((o for o in new if o.type == 'ARMATURE'), None)
    if rig:  # arms down, a little out; elbows bent a little
        bpy.context.view_layer.update()
        for side, s in (('Left', 1), ('Right', -1)):
            for bone, axis, deg in (('Arm', 'Y', 66 * s), ('ForeArm', 'X', 16)):
                b = rig.pose.bones['mixamorig:%s%s' % (side, bone)]
                m = rig.matrix_world @ b.matrix
                h = m.translation.copy()
                b.matrix = rig.matrix_world.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ m
                bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    made = []
    for o in new:
        if o.type == 'MESH' and not o.name.startswith('Icosphere'):
            me = bpy.data.meshes.new_from_object(o.evaluated_get(deps), depsgraph=deps)
            me.transform(o.matrix_world)
            q = bpy.data.objects.new('his', me)
            bpy.context.scene.collection.objects.link(q)
            made.append(q)
    for o in new:
        bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for q in made:
        q.select_set(True)
        for k, m in enumerate(q.data.materials):
            if m and m.node_tree:
                p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if p:
                    for n in ('Metallic', 'Alpha'):
                        for l in list(p.inputs[n].links):
                            m.node_tree.links.remove(l)
                    p.inputs['Metallic'].default_value, p.inputs['Alpha'].default_value = 0, 1
    bpy.context.view_layer.objects.active = made[0]
    if len(made) > 1:
        bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def his(path, tris, move=None, skin=.0):
    """One of his models here: dense as it is, light with so many triangles."""
    o = fetch(path)
    if skin:  # the wooden figure that wears it, a little thinner than the hero
        b = fetch(os.path.join(REPO, 'assets', 'hero3d', 'body_m.glb'))
        n = np.array([q.normal for q in b.data.vertices])
        w = np.array([q.co for q in b.data.vertices]) - n * .012
        b.data.vertices.foreach_set('co', w.astype(np.float32).ravel())
        import paint
        for a, val in (('grain', w), ('par', np.tile((.1, .05, 0, .6), (len(w), 1)))):
            t = b.data.attributes.new(a, 'FLOAT_VECTOR' if a == 'grain' else 'FLOAT_COLOR', 'POINT')
            t.data.foreach_set('vector' if a == 'grain' else 'color', val.astype(np.float32).ravel())
        b.data.materials.clear()
        b.data.materials.append(paint.wood(name='figure', fresh=('#5a3f28', '#8f6a45', '#b8926a'), old=('#5a3f28', '#8f6a45', '#b8926a'), mud=0, moss=0))
        b.data.polygons.foreach_set('material_index', [0] * len(b.data.polygons))
        bpy.ops.object.select_all(action='DESELECT')
        b.select_set(True), o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
    v = np.array([p.co for p in o.data.vertices])
    v = shapes._there(move(v) if move else v)
    o.data.vertices.foreach_set('co', v.astype(np.float32).ravel())
    o.data.update()
    HIS.append(o)
    l = o.copy()
    l.data = o.data.copy()
    l.data.materials.clear()
    bpy.context.scene.collection.objects.link(l)
    bpy.context.view_layer.objects.active = l
    if skin:
        m = l.modifiers.new('s', 'SOLIDIFY')  # (thin plates and cloth would fall through the net)
        m.thickness, m.offset = .020, 0
        m = l.modifiers.new('r', 'REMESH')
        m.mode, m.voxel_size = 'VOXEL', skin
        l.data = bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        l.modifiers.clear()
    n = sum(p.loop_total - 2 for p in l.data.polygons)
    if n > tris:
        m = l.modifiers.new('d', 'DECIMATE')
        m.ratio = tris / n
    t = bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    w = np.array([p.co for p in t.vertices])
    was = list(shapes.XF)
    shapes.XF.clear()  # (it has its place already)
    low(w, [list(p.vertices) for p in t.polygons], True)
    shapes.XF.extend(was)
    bpy.data.objects.remove(l)


def weapon(name, x, z, turn, y=.40, s=1.0, tris=320, flip=False, up=0):
    """One of his weapons flat on the wall, its middle at x, z; turn: from upright."""
    path = os.path.join(PLACE, name + '_t3.glb')
    if not os.path.exists(path):  # (the model and its three pictures)
        for end in ('_col.webp', '_nrm.webp', '_orm.webp', '.glb'):
            with open(path[:-4] + end, 'wb') as f:
                subprocess.run(['git', '-C', REPO, 'show', '%s:assets/hero3d/items/%s_t3%s' % (TIERS, name, end)], stdout=f, check=True)

    def move(v):
        c = (v.min(0) + v.max(0)) / 2
        v = (v - c) * s
        v[:, 2] += up
        if flip:
            v = v * (-1, -1, 1)
        return v @ rot('y', turn).T + V(x, y, z)
    his(path, tris, move)


def hooks(pts):
    for x, z in pts:
        P((x, .47, z), (x, .385, z), .018, .018, up=(0, 0, 1), kind='iron', chips=0, split=0, tone=0), P((x, .385, z - .005), (x, .380, z + .030), .018, .012, kind='iron', chips=0, split=0, tone=0)


def shield_wall():
    """His shield over crossed swords on a carved board."""
    P((0, .485, 1.02), (0, .485, 1.68), .62, .028, up=(0, 1, 0), kind='dark', wear=.6, shape=lambda t: 1 - .10 * np.cos(t * math.tau))
    weapon('sword', 0, 1.36, 44, .440, 1.02), weapon('sword', 0, 1.36, -44, .425, 1.02, flip=True)
    weapon('plate_shield', 0, 1.36, 0, .375, .78, 620)


def axe_wall():
    """Two axes crossed under a pole arm that lies along a board, a dagger at each side."""
    P((-.80, .485, 1.66), (.80, .485, 1.66), .13, .028, kind='dark'), P((-.62, .485, 1.12), (.62, .485, 1.12), .11, .028, kind='dark')
    weapon('bardiche', 0, 1.66, 90, .420, .86)
    weapon('battle_axe', -.06, 1.27, 38, .440, 1.05), weapon('battle_axe', .06, 1.27, -38, .420, 1.05, flip=True)
    weapon('dagger', -.55, 1.27, 180, .440, 1.1, 220), weapon('dagger', .55, 1.27, 180, .440, 1.1, 220)
    hooks([(-.55, 1.66), (.45, 1.66), (-.55, 1.40), (.55, 1.40), (-.30, 1.12), (.30, 1.12)])


def bow_wall():
    """His bow and quiver between two spears."""
    for z in (1.70, 1.02):
        P((-.46, .485, z), (.46, .485, z), .10, .028, kind='dark')
    weapon('spear', -.40, 1.22, 0, .430, .92, 900), weapon('spear', .40, 1.22, 0, .430, .92, 900)
    weapon('bow', -.10, 1.34, 0, .430, .84), weapon('quiver', .16, 1.30, 12, .390, .95, 420)
    hooks([(-.10, 1.72), (.18, 1.72)])


def suit(name):
    """A suit of his armour on a wooden figure on a round foot."""
    def make():
        turned_([(.30, 0), (.31, .02), (.30, .05), (.27, .07), (0, .072)], 'dark', (.1, .05, 0, .6), 18, dense=.006, lo_rows=[0, 1, 2, 3, 4])
        with at((0, 0, .070)):
            his(os.path.join(REPO, 'assets', 'hero3d', 'outfits', name + '.glb'), 3000, lambda v: v, skin=.010)
    return make


suit_plate, suit_steel, suit_leather = suit('m_plate_tier_3'), suit('m_plate_tier_1'), suit('m_leather_tier_3')
ARMS = ['shield_wall', 'axe_wall', 'bow_wall', 'suit_plate', 'suit_steel', 'suit_leather']
home.OTHER.update({n: globals()[n] for n in ARMS})


def build(mesh, join, paint, spec):
    HIS.clear()
    lay(ARMS)
    v, f, sm = join(shapes.LO)
    return list(HIS), mesh('arms_a', v, f, sm)


THINGS = {'arms_a': {**hall._all, 'build': build, 'poses': poses(ARMS), 'seed': 121, 'cage': .020, 'reach': .055, 'tile': 2048, 'shade': .25}}
THINGS['arms_a'].pop('make', None)
