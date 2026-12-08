"""Merges the sit pose rendered by `render_layers.py ... --anims=sit` (default dir build/sit_out) into the hero layers
in assets/rendered/layers: the sit pages are copied as <layer>_sit[_k].png (and their marker masks) and the layer's json
gets an anims["sit"] entry whose page numbers continue after its own pages. Safe to run again (an old "sit" is replaced).
    python tools/merge_sit.py [src_dir] [layer ...]"""
import json, os, shutil, sys
src = sys.argv[1] if len(sys.argv) > 1 else "build/sit_out"
dst = "assets/rendered/layers"
only = sys.argv[2:]
n = 0
for fn in sorted(os.listdir(src)):
    if not fn.endswith(".json"):
        continue
    name = fn[:-5]
    if only and name not in only:
        continue
    j = json.load(open(os.path.join(src, fn)))
    if "sit" not in j.get("anims", {}):
        continue
    tp = os.path.join(dst, fn)
    if not os.path.exists(tp):
        continue
    t = json.load(open(tp))
    # drop an earlier merge
    own = [p for p in t["pages"] if not p.startswith(name + "_sit")]
    ownm = [p for p in t.get("masks", []) if not p.startswith(name + "_sit")]
    base = len(own)
    pages, masks = [], []
    for k, p in enumerate(j["pages"]):
        np_ = f"{name}_sit.png" if k == 0 else f"{name}_sit_{k}.png"
        shutil.copyfile(os.path.join(src, p), os.path.join(dst, np_))
        pages.append(np_)
    for k, p in enumerate(j.get("masks", [])):
        nm = f"{name}_sit_mask.png" if k == 0 else f"{name}_sit_mask_{k}.png"
        shutil.copyfile(os.path.join(src, p), os.path.join(dst, nm))
        masks.append(nm)
    sit = []
    for row in j["anims"]["sit"]:
        sit.append([[base + e[0]] + e[1:] if e[3] else e for e in row])
    t["pages"] = own + pages
    if ownm or masks:
        t["masks"] = ownm + masks
    t["anims"]["sit"] = sit
    json.dump(t, open(tp, "w"), separators=(",", ":"))
    n += 1
print("merged", n, "layers")
