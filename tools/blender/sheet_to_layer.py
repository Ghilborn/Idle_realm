"""Converts a full-frame sprite sheet (8 direction rows) into a trimmed layer atlas + json
like render_layers.py writes.

    blender -b --python tools/blender/sheet_to_layer.py -- <sheet.png> <out_dir> <name> <frame> <anchor_x> <anchor_y> <anim:first:count,...>
"""
import os
import sys

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402

sys.argv = [sys.argv[0], "--", "x", "x", "list"] if False else sys.argv
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("RL_pack", os.path.join(os.path.dirname(__file__), "render_layers.py"))

a = sys.argv[sys.argv.index("--") + 1:]
src, out_dir, name, F, ax, ay, anims = a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5]), a[6]
sheet = C.load_rgba(src)
work = os.path.join(out_dir, "_" + name)
os.makedirs(work, exist_ok=True)
order, f = [], 1
for row in range(8):
    for part in anims.split(","):
        anim, first, count = part.split(":")
        for i in range(int(count)):
            col = int(first) + i
            C.save_rgba(sheet[row * F:(row + 1) * F, col * F:(col + 1) * F], os.path.join(work, f"f_{f:04d}.png"))
            order.append((row, anim, i, f))
            f += 1
os.environ["RL_NO_MAIN"] = "1"
RL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(RL)
RL.pack(name, order, work, out_dir, (ax, ay), False)
