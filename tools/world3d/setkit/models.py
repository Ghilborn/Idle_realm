"""The owner's models: place("chair", x, h, z, turn=90) puts a light copy into the part's twin (in_furniture -> in_furniture_m)."""
import bpy, os
import numpy as np
from .core import BUILD, R, add, material
from .build import turned

FACING = {'S': 0, 'E': 90, 'N': 180, 'W': 270}
LIFT = {'home_t2_suit_plate': (2.0, 1.95, 1.9), 'home_t2_suit_leather': (1.7, 1.6, 1.5), 'home_t2_armour_table': (2.0, 1.95, 1.9), 'home_t2_armour_flat': (2.0, 1.95, 1.9), 'home_wear_gown_table': (1.6, 1.55, 1.5), 'home_wear_coat_table': (1.45, 1.4, 1.35), 'home_t2_shield_wall': (1.35, 1.35, 1.35),
        'home_t2_bow_table': (1.75, 1.7, 1.6), 'home_t2_bow_wall': (1.7, 1.6, 1.5), 'home_t2_quiver': (1.6, 1.6, 1.6)}  # (dark plates and leather would be black in lamplight)
TWIN = {'models_in': '_m', 'models_out': '_o', 'models_big': '_b', 'models_fine': '_f', 'models_home': '_h'}
_have = {}


LESS = {'home_sideboard': .42, 'home_potted_tree': .48, 'home_mirror': .55, 'home_washstand': .72, 'home_key_board': .5, 'home_desk': .7,
        'home_suit_plate': .42, 'home_suit_steel': .42, 'home_suit_leather': .42, 'home_column_banner': .6, 'home_jewel_case': .6, 'home_shield_wall': .5, 'home_axe_wall': .5, 'home_bow_wall': .3,
        'arms_armour': .6}  # small things seen from far: this share of their triangles


GOODS = ('bowl bowl_stew bread cheese jug goblet wine basket apples books dice coins cards sack keg lute cloak flowers cat map rag').split()  # pieces/, in the picture of the homes


def _where(i):
    """The folder and the pictures of a finished piece that lies as its own file: home_, fine_, arms_ and the small goods. None: look in all.blend."""
    return ('kit', 'models_home') if i.startswith('home_') else ('kit', 'models_fine') if i.startswith('fine_') else ('kit', 'models_big') if i.startswith('arms_') else ('pieces', 'models_home') if i in GOODS else None


def _load_home(i):
    """A finished piece of the rooms, assets/world3d/kit/home_<id>.glb or fine_<id>.glb: place('home_wardrobe', ...). Its layer is in its corners' colour."""
    from .core import ROOT
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'world3d', _where(i)[0], i + '.glb'))
    new = [o for o in bpy.data.objects if o not in old]
    ob = next(o for o in new if o.type == 'MESH')
    if i in LESS:
        bpy.context.view_layer.objects.active = ob
        ob.modifiers.new('less', 'DECIMATE').ratio = LESS[i]
        bpy.ops.object.modifier_apply(modifier='less')
    me = ob.data
    v = np.array([ob.matrix_world @ q.co for q in me.vertices])
    alpha = np.array([int(q.color[3] * 64) for q in me.color_attributes[0].data])
    kinds = [alpha[p.loop_start] if me.color_attributes[0].domain == 'CORNER' else alpha[p.vertices[0]] for p in me.polygons]
    layer = int(max(set(kinds), key=kinds.count))
    assert all(k == layer or k >= 60 for k in kinds), i + ' wears more than one picture'
    keep = [n for n, k in enumerate(kinds) if k == layer]  # (its small flames are left out: clutter.candle puts lit ones)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    _have[i] = (id(bpy.data), np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1).astype(float), [list(me.polygons[n].vertices) for n in keep], [tuple(uv[2 * q:2 * q + 2].tolist()) for n in keep for q in me.polygons[n].loop_indices], layer, _where(i)[1])
    for o in new:
        bpy.data.objects.remove(o)


def _load(i):
    if _where(i) and (i not in _have or _have[i][0] != id(bpy.data)):
        _load_home(i)
    if i not in _have or _have[i][0] != id(bpy.data):
        path = os.path.join(BUILD, 'models', 'all.blend')
        if not os.path.exists(path):  # (nothing converted on this machine: the copy in git)
            path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models_light', 'all.blend')
        with bpy.data.libraries.load(path) as (there, here):
            if i not in there.objects:
                raise KeyError('no model "%s" in %s: run convert_models.py --all' % (i, path))
            here.objects = [i]
        ob = here.objects[0]
        if i in LESS:
            bpy.context.collection.objects.link(ob)
            bpy.context.view_layer.objects.active = ob
            ob.modifiers.new('less', 'DECIMATE').ratio = LESS[i]
            bpy.ops.object.modifier_apply(modifier='less')
            bpy.context.collection.objects.unlink(ob)
        me = ob.data
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3)
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get('uv', uv)
        _have[i] = (id(bpy.data), np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1).astype(float), [list(p.vertices) for p in me.polygons],
                    [tuple(q) for q in uv.reshape(-1, 2).tolist()], int(me.materials[0]['layer']), ob['array'])
    return _have[i]


def size(i):
    """Width, height, depth of a model with its front to the south."""
    return np.ptp(_load(i)[1], axis=0)


def place(i, x, h, z, turn=0, tint=None, scale=1.0, rx=0, rz=0):
    """turn: degrees from above, anticlockwise; 0 = the front to the street (south), or 'S', 'E', 'N', 'W'."""
    _, v, f, uv, layer, array = _load(i)
    k = R.randrange(5)
    t = tint or LIFT.get(i, (1.0,) * 3)
    t = tuple(round(a * (1 - k * .03), 3) for a in t)
    m = material('%s_%d_%s' % (array, layer, '%02x%02x%02x' % tuple(int(min(a, 2) * 127) for a in t)), layer, t, array, 4 if array in ('models_big', 'models_fine', 'models_home') else 8, .75)
    v = v * scale @ turned(FACING.get(turn, turn), rx, rz).T + np.array((x, h, z))
    add(v, f, uv, m, True, TWIN[array])
