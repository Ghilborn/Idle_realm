"""Contact sheet of the rig_body.py preview frames: rows = views, columns = frames. blender -b --python tools/blender/hero_test/sheet_anims.py -- <anim> <nframes> <out.png> [view ...]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); BL = os.path.dirname(HERE); REPO = os.path.dirname(os.path.dirname(BL)); sys.path[:0] = [BL]
import numpy as np, common as C
a = sys.argv[sys.argv.index("--") + 1:]; an, n, out = a[0], int(a[1]), a[2]; views = a[3:] or ["iso", "side", "front"]
D = os.path.join(REPO, "build", "mockups", "hero_test")
rows = [np.concatenate([C.load_rgba(os.path.join(D, f"anim{os.environ.get('ANIM_TAG', '')}_{an}_{v}_{f}.png"))[60:430, 90:390] for f in range(n)], 1) for v in views]
C.save_rgba(np.concatenate(rows, 0), out)
