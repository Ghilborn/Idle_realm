"""Piece ids of an installed kit v4 sheet, split into n shares for render helpers (every n-th id, so heavy and light
pieces mix):  python3 tools/blender/kit4_ids.py roofs_steep_clay 1/2   ->  id,id,...  (aliases left out)"""
import json
import os
import sys

sheet, share = sys.argv[1], sys.argv[2]
k, n = (int(x) for x in share.split("/"))
here = os.path.dirname(os.path.abspath(__file__))
idx = json.load(open(os.path.join(here, "..", "..", "assets", "rendered", "kit4", sheet + ".json")))
ids = sorted(pid for pid, m in idx["pieces"].items() if "alias_of" not in m)
print(",".join(pid for i, pid in enumerate(ids) if i % n == k - 1))
