"""Render chosen frames of a saved clip close up (review helper).
  <blender python> zoom.py -- <sex> <clips dir> <clip> <out.png> <frames a,b,c> [scale] [target z]
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
from core import rk, Vector, Matrix
import bpy
pos, opt = core.args()
sex, SRC, clip, out = pos[:4]
frames = [int(x) for x in pos[4].split(',')]
scl = float(pos[5]) if len(pos) > 5 else 1.3
tz = float(pos[6]) if len(pos) > 6 else 1.3
st = core.Setup(sex, proxy=False)
rig = st.rig
with bpy.data.libraries.load(os.path.join(SRC, '%s_%s.blend' % (sex, clip))) as (s_, d_):
    d_.actions = list(s_.actions)
rig.arm.animation_data_create(); rig.arm.animation_data.action = d_.actions[0]
d = json.load(open(os.path.join(SRC, '%s_%s.json' % (sex, clip))))
objs = {}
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
    for f in range(d['frames']):
        rk.key_matrix(o, Matrix(mats[f]), f)
vw = {'front': (Vector((0, -1, 0.15)), scl, Vector((0, -0.1, tz))), 'side': (Vector((-1, 0, 0.15)), scl, Vector((0, -0.1, tz))),
      'left': (Vector((1, 0.2, 0.15)), scl, Vector((0, -0.1, tz))), 'top': (Vector((0.1, 0.2, 1)), scl, Vector((0, -0.1, tz)))}
core.render_sheet(st, out, frames, vw, res=(420, 420))
