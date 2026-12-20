"""Prints fort3d's piece ids (comma separated) for a render helper: `castle` (the castle set) or `town` (the town set
and the water gate). Plain Python, no Blender."""
import sys

pre = sys.argv[1] if len(sys.argv) > 1 else "town"
parts = ("wall_outer_plain", "wall_outer_loop", "wall_inner_plain", "wall_corner", "wall_stairs", "gate",
         "gate_leaves_closed", "gate_leaves_open", "portcullis_down", "portcullis_up", "machicolation")
faced = set(parts) - {"wall_corner"}
ids = []
for p in parts:
    ids += [f"{pre}_{p}_L", f"{pre}_{p}_R"] if p in faced else [f"{pre}_{p}"]
ids += [f"{pre}_tower_{t}" for t in ("base", "mid", "top", "cap")]
if pre == "town":
    ids += ["water_gate_L", "water_gate_R"]
print(",".join(ids))
