"""What a smith shows his customers (S3-19): a table of swords, a table of armour, and a suit of plate on a wooden figure, as furniture for the houses.
The arms and the armour are the heroes' own, the same light skins that lie on the market stalls (armour_in.py, market_paint.py), so they cost no picture.

  blender -b --python tools/world3d/pieces/arms_shop.py                 writes build/world3d/pieces/arms_shop.blend
  blender -b build/world3d/pieces/arms_shop.blend --python tools/world3d/bake_piece.py -- assets/world3d/kit --spp=48
  godot --headless --path . --import;  godot --headless --path . --script res://tools/world3d/kit_numbers.gd

Names: arms_swords, arms_armour (2 x 1 cells), arms_figure (1 x 1); kit.json "own" says that arms_ wears models_big. The front is z.
"""
import bpy, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import stalls as s
from setkit.core import BUILD, PARTS, R, build, part
from stalls import Thing, slab, round_, cloth_on, lie, stand, ware, turn

H = .78


def lighter(name, share):
    """Four of them lie side by side: each has fewer faces than the one on a stall."""
    with bpy.data.libraries.load(os.path.join(HERE, '..', 'models_light', 'goods.blend')) as (_, here):
        here.objects = [name]
    o = here.objects[0]
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.006)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=.002)
    bm.to_mesh(o.data)
    bm.free()
    o.modifiers.new('d', 'DECIMATE').ratio = share
    bpy.ops.object.modifier_apply(modifier='d')
    me, t = o.data, Thing()
    (x, y, w), k = s.WARES[name], 1 / 1024
    a, b, w = x * k, 1 - (y + w) * k, w * k
    t.v = [np.array([(p.co.x, p.co.z, -p.co.y) for p in me.vertices])]
    t.f = [list(p.vertices) for p in me.polygons]
    t.uv = [(a + d.uv[0] * w, b + d.uv[1] * w) for d in me.uv_layers[0].data]
    s._arms[name] = t
    print('PIECE', name, sum(len(p.vertices) - 2 for p in me.polygons))
    bpy.data.objects.remove(o)


def table(w=1.86, d=.98, cloth=(.62, .34, .30)):
    """Heavy boards on square legs with a shelf under them; a cloth hangs over the front."""
    t = Thing()
    for k in range(4):
        slab(t, 0, H - .025, (k - 1.5) * d / 4, w, .05, d / 4 - .008)
    for x in (-1, 1):
        for z in (-1, 1):
            slab(t, x * (w / 2 - .10), (H - .05) / 2, z * (d / 2 - .10), .095, H - .05, .095, long='y')
        slab(t, x * (w / 2 - .10), H - .10, 0, .06, .09, d - .24, long='z')
        slab(t, x * (w / 2 - .10), .20, 0, .06, .07, d - .24, long='z')
    for z in (-1, 1):
        slab(t, 0, H - .10, z * (d / 2 - .10), w - .24, .10, .05)
    for k in range(3):
        slab(t, 0, .245, (k - 1) * .22, w - .16, .03, .205)
    t.put(0, 0, 0, None, 1, (.88, .80, .72), smooth=False)
    cloth_on(w - .22, d - .10, .20).put(0, H, .045, None, 1, cloth)


def swords():
    table()
    h = H + .012
    for i, x in enumerate((-.70, -.48, -.26, -.04)):
        lie('sword', x, h, .30, 0 + (i % 2) * 3 - 1.5, .90)
    lie('battle_axe', .24, h, .28, 4, .88)
    lie('mace', .50, h, .20, -3, .82)
    lie('dagger', .73, h, -.10, 6, 1.0)
    lie('dagger', .73, h, .28, -5, 1.0)
    lie('plate_shield', -.30, .275, .10, 90, .85)


def armour():
    table(cloth=(.36, .42, .58))
    h = H + .012
    s.on_stand('bust', -.58, h, -.10, .05, 0, .92, .13)
    s.on_stand('bust', .56, h, -.10, .05, 0, .92, .13)
    for x, z, yaw in ((-.22, .20, 14), (.20, .22, -12), (.0, -.22, 0)):
        ware('helm', x, h, z, yaw, .95)
    lie('plate_shield', .0, .275, .10, 90, .85)


def figure():
    """The suit on a wooden figure, on a round step."""
    t = Thing()
    round_(t, [(.40, 0, 0), (.40, .09, .6), (.36, .115, .8), (0, .115, 1)], 16, 'plank')
    for x in (-.10, .10):  # its legs
        round_(t, [(.050, .11, 0), (.075, .42, .4), (.065, .62, .6), (.095, 1.00, 1)], 8, 'plank')
        v = t.v[-1]
        v[:, 0] += x
    round_(t, [(.17, .90, 0), (.18, 1.06, .5), (.12, 1.16, 1)], 10, 'plank')
    t.put(0, 0, 0, None, 1, (.95, .82, .70))
    ware('suit', 0, .86, 0, 0, 1.0)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    lighter('sword', .5), lighter('dagger', .45)
    for i, make in {'arms_swords': swords, 'arms_armour': armour, 'arms_figure': figure}.items():
        R.seed(i)
        with part('in_' + i):
            make()
    for name, p in list(PARTS.items()):
        o = build(p) if p.f else None
        if o is None:
            continue
        o.users_collection[0].name = 'piece_' + name[3:]
        size = [round(max(v[k] for v in o.bound_box) - min(v[k] for v in o.bound_box), 2) for k in (0, 2, 1)]
        print('PIECE', name[3:], size, sum(len(f) - 2 for f in p.f), flush=True)
    out = os.path.join(BUILD, 'pieces', 'arms_shop.blend')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)


main()
