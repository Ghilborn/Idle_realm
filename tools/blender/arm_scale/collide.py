"""Hands / forearms against the rest of the body, per clip frame: blender -b --python collide.py -- <glb> <out.json> [clips]
Per frame: deepest penetration (cm, + = inside) and nearest distance of the hand vertices and of the forearm vertices
to the non-arm body (trunk, legs, head), from the evaluated mesh. {clip: [[f, hand_pen_cm, hand_gap_cm, fore_pen_cm], ..]}"""
import sys, os, json
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "meshy_anim"))
import rigkit as rk
a = sys.argv[sys.argv.index('--') + 1:]
glb, outp = a[0], a[1]
CLIPS = a[2].split(',') if len(a) > 2 else ['Combat_Stance', 'Run_03', 'Walking', 'Right_Hand_Sword_Slash', 'Shield_Push_Left',
        'Heavy_Hammer_Swing', 'Archery_Shot_1', 'mage_soell_cast_3', 'Dead', 'Sit_and_Drink']
r = rk.Rig(glb)
me = r.body.data
gname = {g.index: g.name.split(':')[-1] for g in r.body.vertex_groups}
armw = np.zeros(len(me.vertices)); handw = np.zeros(len(me.vertices)); forew = np.zeros(len(me.vertices))
for v in me.vertices:
    for g in v.groups:
        n = gname[g.group]
        if n.endswith('Arm') or n.endswith('ForeArm') or n.endswith('Shoulder') or 'Hand' in n: armw[v.index] += g.weight
        if 'Hand' in n and n.startswith('Right') or 'Hand' in n and n.startswith('Left'): handw[v.index] += g.weight
        if n.endswith('ForeArm'): forew[v.index] += g.weight
polys = [p for p in me.polygons]
keep = [p.index for p in polys if all(armw[i] < 0.5 for i in p.vertices)]
hand_i = np.where(handw > 0.5)[0]; fore_i = np.where(forew > 0.5)[0]
hand_i = hand_i[::2]; fore_i = fore_i[::3]
tris = [list(polys[i].vertices) for i in keep]
res = {}
dg = bpy.context.evaluated_depsgraph_get()
for c in CLIPS:
    act = bpy.data.actions.get(c)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    r.arm.animation_data_create(); r.arm.animation_data.action = act
    rows = []
    for f in range(f0, f1 + 1, 2 if f1 - f0 > 40 else 1):
        r.sc.frame_set(f); dg.update()
        em = r.body.evaluated_get(dg).to_mesh()
        co = np.empty(len(em.vertices) * 3); em.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        r.body.evaluated_get(dg).to_mesh_clear()
        bvh = BVHTree.FromPolygons([Vector(x) for x in co], tris)
        def meas(idx):
            pen, gap = 0.0, 9.9
            for i in idx:
                p = Vector(co[i]); loc, nor, _, d = bvh.find_nearest(p)
                if loc is None: continue
                s = (p - loc).dot(nor)
                if s < 0: pen = max(pen, d)
                gap = min(gap, d)
            return pen * 100, gap * 100
        hp, hg = meas(hand_i); fp, fg = meas(fore_i)
        rows.append([f, round(hp, 2), round(hg, 2), round(fp, 2)])
    res[c] = rows
    print('CLIP', c, 'maxpen hand %.1f fore %.1f cm, min gap %.1f' % (max(r_[1] for r_ in rows), max(r_[3] for r_ in rows), min(r_[2] for r_ in rows)), flush=True)
    json.dump(res, open(outp, 'w'))
