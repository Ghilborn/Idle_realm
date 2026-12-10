"""Merges extra animations rendered by `render_layers.py ... --anims=a,b` (into a separate dir, e.g. build/fish_pose_out) into the
layers in assets/rendered/layers: the new pages are copied as <layer>_<suffix>[_k].png (and their marker masks, with the same
lossy-WebP import settings as the layer's own page) and the layer's json gets the new anims, whose page numbers continue after
its own pages. Safe to run again (the earlier pages of that suffix are replaced). Like tools/merge_sit.py, for any anims.

    python tools/merge_anims.py <src_dir> <suffix> <anim,anim,...> [layer ...]
    python tools/merge_anims.py build/fish_pose_out fish fish_wait,fish_nibble,fish_fight,fish_hoist,fish_carry

A source layer `fishing_rod_f` starts as a copy of `fishing_rod` (same pages) when it is not there yet: the female hero holds the
rod in her own hand. Page order matters: merge_sit.py (which drops and re-adds the sit pages) must not be run after this one
without running this again."""
import json
import os
import re
import shutil
import sys

DST = "assets/rendered/layers"
args = [a for a in sys.argv[1:]]
src, suffix, anims = args[0], args[1], args[2].split(",")
only = args[3:]
REF = os.path.join(DST, "hero_m_base.png.import")


def write_import(png, like):
    """The .import of a new page: the params of `like` (an existing page's import) and no uid/path (Godot adds them)."""
    text = open(like + ".import", encoding="utf-8").read() if os.path.exists(like + ".import") else open(REF, encoding="utf-8").read()
    params = text[text.index("[params]"):]
    res = "res://" + png.replace("\\", "/")
    out = ("[remap]\n\nimporter=\"texture\"\ntype=\"CompressedTexture2D\"\nmetadata={\n\"vram_texture\": false\n}\n\n[deps]\n\n"
           f"source_file=\"{res}\"\n\n" + params)
    open(png + ".import", "w", encoding="utf-8", newline="\n").write(out)


n = 0
for fn in sorted(os.listdir(src)):
    if not fn.endswith(".json"):
        continue
    name = fn[:-5]
    if only and name not in only:
        continue
    j = json.load(open(os.path.join(src, fn)))
    got = [a for a in anims if a in j.get("anims", {})]
    if not got:
        continue
    tp = os.path.join(DST, fn)
    if not os.path.exists(tp):
        if name == "fishing_rod_f" and os.path.exists(os.path.join(DST, "fishing_rod.json")):
            shutil.copyfile(os.path.join(DST, "fishing_rod.json"), tp)
        else:
            print("no layer", name)
            continue
    t = json.load(open(tp))
    mine = f"{name}_{suffix}"
    own = [p for p in t["pages"] if not p.startswith(mine)]
    ownm = [p for p in t.get("masks", []) if not p.startswith(mine)]
    base = len(own)
    pages, masks = [], []
    for k, p in enumerate(j["pages"]):
        np_ = f"{mine}.png" if k == 0 else f"{mine}_{k}.png"
        shutil.copyfile(os.path.join(src, p), os.path.join(DST, np_))
        write_import(os.path.join(DST, np_), os.path.join(DST, own[0]))
        pages.append(np_)
    for k, p in enumerate(j.get("masks", [])):
        nm = f"{mine}_mask.png" if k == 0 else f"{mine}_mask_{k}.png"
        shutil.copyfile(os.path.join(src, p), os.path.join(DST, nm))
        write_import(os.path.join(DST, nm), os.path.join(DST, ownm[0]) if ownm else os.path.join(DST, own[0]))
        masks.append(nm)
    for a in got:
        t["anims"][a] = [[[base + e[0]] + e[1:] if e[3] else e for e in row] for row in j["anims"][a]]
    t["pages"] = own + pages
    if ownm or masks:
        t["masks"] = ownm + masks
    json.dump(t, open(tp, "w"), separators=(",", ":"))
    n += 1
print("merged", n, "layers")
