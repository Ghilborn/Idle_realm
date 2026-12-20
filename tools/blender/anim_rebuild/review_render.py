"""Review frames of a saved clip: every frame from four views (contact sheets of 8 frames) and a motion table
(hand and weapon-head speeds per frame), for an animation reviewer.

  <blender python> review_render.py -- <sex> <clips dir> <clip> <out dir> [step]
"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import rk, Vector, Matrix
import bpy
pos, opt = core.args()
sex, SRC, clip, OUT = pos[:4]
STEP = int(pos[4]) if len(pos) > 4 else 1
QUICK = opt.get('quick') == '1' if isinstance(opt, dict) else False   # --quick=1: 2 views, small frames
os.makedirs(OUT, exist_ok=True)
st = core.Setup(sex, proxy=False)
rig = st.rig
with bpy.data.libraries.load(os.path.join(SRC, '%s_%s.blend' % (sex, clip))) as (s_, d_):
    d_.actions = list(s_.actions)
rig.arm.animation_data_create(); rig.arm.animation_data.action = d_.actions[0]
d = json.load(open(os.path.join(SRC, '%s_%s.json' % (sex, clip))))
N = d['frames']
HEADS = {'pickaxe': Vector((0.23, 0, 0.60)), 'bardiche': Vector((0.0, 0, 0.85)), 'bow': Vector((0, 0, 0.0))}
for pn, mats in d['props'].items():
    if pn in ('pickaxe', 'bardiche'):
        o = core.voxmesh.build(pn)
    elif pn == 'bow':
        o = core.bow_no_string()
    elif pn.startswith('string'):
        o = core.rod(pn, 0.0016, (0.9, 0.9, 0.8, 1))
    elif pn == 'arrow':
        o = core.make_arrow(d.get('arrow_len', 0.6))
    else:
        continue
    for f in range(N):
        rk.key_matrix(o, Matrix(mats[f]), f)
if d.get('rock'):
    loc, scl, r = d['rock']
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=loc); bpy.context.object.scale = scl
    rk.material(bpy.context.object, (0.38, 0.36, 0.34, 1))
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); rk.material(bpy.context.object, (0.25, 0.24, 0.22, 1))
# motion table
dg = bpy.context.evaluated_depsgraph_get()
rows = []
prev = None
for f in range(N):
    rig.sc.frame_set(f); dg.update()
    P, _ = rig.evaluated_pose(dg)
    rec = {'f': f}
    for s in rk.SIDES:
        rec[s] = P.pos(s + 'Hand')
        rec[s + 'E'] = P.pos(s + 'ForeArm')
    item = [k for k in d['props'] if k in HEADS]
    if item:
        rec['head'] = Matrix(d['props'][item[0]][f]) @ HEADS[item[0]]
    rows.append(rec)
fps = d.get('fps', 24)
lines = ['frame | head speed m/s | head height m | R hand speed | L hand speed | R elbow h | L elbow h | hands apart m']
for i, r in enumerate(rows):
    j = i - 1 if i > 0 else i
    sp = lambda k: ((r[k] - rows[j][k]).length * fps) if (k in r and i > 0) else 0.0
    lines.append('%3d | %5.2f | %5.2f | %5.2f | %5.2f | %5.2f | %5.2f | %4.2f' % (
        r['f'], sp('head') if 'head' in r else 0, r['head'].z if 'head' in r else 0, sp('Right'), sp('Left'),
        r['RightE'].z, r['LeftE'].z, (r['Right'] - r['Left']).length))
open(os.path.join(OUT, '%s_%s_motion.txt' % (sex, clip)), 'w').write('\n'.join(lines) + '\n')
# frames
tz = 1.0
vws = {'front': (Vector((0, -1, 0.12)), 2.6, Vector((0, -0.2, tz))),
       'right': (Vector((-1, 0, 0.12)), 2.6, Vector((0, -0.2, tz))),
       'threeq': (Vector((-0.7, -0.7, 0.35)), 2.6, Vector((0, -0.2, tz))),
       'back_left': (Vector((0.7, 0.7, 0.2)), 2.6, Vector((0, -0.2, tz)))}
if QUICK:
    vws = {k: vws[k] for k in ('right', 'threeq')}
frames = list(range(0, N, STEP))
RES = (200, 240) if QUICK else (300, 360)
from PIL import Image, ImageDraw
tmp = os.path.join(OUT, '_tmp_%s_%s' % (sex, clip)); os.makedirs(tmp, exist_ok=True)
for vn, (dv, scl, tgt) in vws.items():
    rig.camera(dv, scl, tgt, res=RES)
    for f in frames:
        rig.sc.frame_set(f)
        rig.sc.render.filepath = os.path.join(tmp, '%s_%03d.png' % (vn, f))
        bpy.ops.render.render(write_still=True)
W, H = RES
for ci in range(0, len(frames), 8):
    chunk = frames[ci:ci + 8]
    sheet = Image.new('RGB', (W * len(chunk), H * len(vws)), (40, 40, 40))
    dr = ImageDraw.Draw(sheet)
    for r, vn in enumerate(vws):
        for c, f in enumerate(chunk):
            sheet.paste(Image.open(os.path.join(tmp, '%s_%03d.png' % (vn, f))), (c * W, r * H))
            dr.text((c * W + 6, r * H + 4), '%s %s f%d' % (sex, vn, f), fill=(255, 255, 0))
    sheet.save(os.path.join(OUT, '%s_%s_f%02d-%02d.png' % (sex, clip, chunk[0], chunk[-1])))
print('REVIEW DONE', OUT)
