"""Export the comparison viewer's data: per body one .glb with the body and every rebuilt clip (current / scratch / lib, the
shipped clips left out), the weapons as small .glb files, and the props' per-frame matrices (.json, copied).

  <blender python> tools/blender/anim_rebuild/export_viewer.py -- <clips dir> <viewer data dir> [tex px]
"""
import sys, os, glob, json, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import rk
import bpy

pos, opt = core.args()
SRC, DST = os.path.abspath(pos[0]), os.path.abspath(pos[1])
TEX = int(pos[2]) if len(pos) > 2 else 1024
os.makedirs(DST, exist_ok=True)
index = {}
for sex in ('female', 'male'):
    files = sorted(glob.glob(os.path.join(SRC, '%s_*.blend' % sex)))
    if not files:
        continue
    st = core.Setup(sex, proxy=False)
    rig = st.rig
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    names = []
    for fp in files:
        with bpy.data.libraries.load(fp) as (s_, d_):
            d_.actions = list(s_.actions)
        for a in d_.actions:
            a.use_fake_user = True
            names.append(a.name)
    for im in bpy.data.images:
        if im.size[0] > TEX:
            im.scale(TEX, TEX * im.size[1] // im.size[0])
    rig.arm.animation_data_create(); rig.arm.animation_data.action = bpy.data.actions[names[0]]
    bpy.ops.object.select_all(action='DESELECT')
    rig.arm.select_set(True); rig.body.select_set(True)
    bpy.context.view_layer.objects.active = rig.arm
    out = os.path.join(DST, '%s.glb' % sex)
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_animations=True, export_animation_mode='ACTIONS',
                              export_force_sampling=True, export_image_format='JPEG', export_jpeg_quality=85)
    print('EXPORTED', out, os.path.getsize(out) // 1024, 'KB', names, flush=True)
    clips = {}
    for js in sorted(glob.glob(os.path.join(SRC, '%s_*.json' % sex))):
        d = json.load(open(js))
        shutil.copy(js, os.path.join(DST, os.path.basename(js)))
        clips[d['name']] = {'frames': d['frames'], 'fps': d['fps'], 'summary': d['summary'], 'json': os.path.basename(js)}
    index[sex] = {'glb': '%s.glb' % sex, 'clips': clips, 'height': rig.height}
# weapons
bpy.ops.wm.read_factory_settings(use_empty=True)
items = {'pickaxe': core.voxmesh.build('pickaxe'), 'bardiche': core.voxmesh.build('bardiche'), 'bow': core.bow_no_string()}
for n, o in items.items():
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    p = os.path.join(DST, 'item_%s.glb' % n)
    bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_animations=False, export_yup=True)
    print('EXPORTED', p, os.path.getsize(p) // 1024, 'KB')
index['items'] = {n: 'item_%s.glb' % n for n in items}
json.dump(index, open(os.path.join(DST, 'index.json'), 'w'), indent=1)
print('INDEX', json.dumps(index)[:400])
