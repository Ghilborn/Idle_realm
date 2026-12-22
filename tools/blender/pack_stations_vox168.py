"""Pack 1/168 voxelized station sprites (build/stations_vox168/stations_meta.json)
into atlas page(s) st_vox168_*.png in assets/rendered/buildings3/ and update
furniture.json, furniture_glow.json, and furniture_shadow.json.

Usage:
    python tools/blender/pack_stations_vox168.py
"""
import json
import os
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
IN_DIR = os.path.join(REPO, "build", "stations_vox168")
OUT_DIR = os.path.join(REPO, "assets", "rendered", "buildings3")

PAGE_PREFIX = "st_vox168_"
MAX_W = 2048
MAX_H = 2048
PAD = 2


def pack_pages(items):
    """Simple shelf packer into <= 2048x2048 RGBA pages."""
    # Sort tallest first for tight shelves
    ordered = sorted(items, key=lambda kv: (-kv[1].height, -kv[1].width, kv[0]))
    pages = []  # list of (page_name, PIL.Image)
    rects = {}  # pid -> (page_name, [x, y, w, h])

    cur_placements = []
    x = y = row_h = 0

    def flush(idx):
        if not cur_placements:
            return
        pw = max(px + im.width for _, im, px, py in cur_placements)
        ph = max(py + im.height for _, im, px, py in cur_placements)
        sheet = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        pname = f"{PAGE_PREFIX}{idx}.png"
        for pid, im, px, py in cur_placements:
            sheet.paste(im, (px, py))
            rects[pid] = (pname, [px, py, im.width, im.height])
        pages.append((pname, sheet))

    for pid, im in ordered:
        w, h = im.size
        if x > 0 and x + w > MAX_W:
            x = 0
            y += row_h + PAD
            row_h = 0
        if y > 0 and y + h > MAX_H:
            flush(len(pages) + 1)
            cur_placements = []
            x = y = row_h = 0
        cur_placements.append((pid, im, x, y))
        x += w + PAD
        row_h = max(row_h, h)

    flush(len(pages) + 1)
    return pages, rects


def main():
    meta_path = os.path.join(IN_DIR, "stations_meta.json")
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)

    items = []
    cropped_anchors = {}
    for pid, info in sorted(meta.items()):
        im = Image.open(info["file"]).convert("RGBA")
        # Tight alpha trim while keeping anchor exact
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
            ax = info["anchor"][0] - bb[0]
            ay = info["anchor"][1] - bb[1]
        else:
            ax, ay = info["anchor"]
        cropped_anchors[pid] = [int(ax), int(ay)]
        items.append((pid, im))

    # Remove old st_vox168_*.png files first
    for fn in os.listdir(OUT_DIR):
        if fn.startswith(PAGE_PREFIX) and fn.endswith(".png"):
            os.remove(os.path.join(OUT_DIR, fn))

    pages, rects = pack_pages(items)
    for pname, sheet in pages:
        p = os.path.join(OUT_DIR, pname)
        sheet.save(p)
        print(f"Saved {p} ({sheet.width}x{sheet.height})")

    replaced_tags = sorted(set(info["tag"] for info in meta.values()))

    # 1. Update furniture.json
    fj_path = os.path.join(OUT_DIR, "furniture.json")
    with open(fj_path, encoding="utf-8") as fh:
        fj = json.load(fh)

    fj["pages"] = [p for p in fj["pages"] if not p[0].startswith(PAGE_PREFIX)]
    for pname, sheet in pages:
        fj["pages"].append([pname, sheet.width, sheet.height])

    for pid, info in sorted(meta.items()):
        pname, rect = rects[pid]
        fj["pieces"][pid] = {
            "anchor": cropped_anchors[pid],
            "cells": info["cells"],
            "facing": info["facing"],
            "fixed": True,
            "kind": "furniture",
            "page": pname,
            "rect": rect,
            "scale": float(info["scale"]),
            "shadow": False,
            "st": True,
            "tag": info["tag"],
        }

    with open(fj_path, "w", encoding="utf-8") as fh:
        json.dump(fj, fh, indent=1, sort_keys=True)
    print(f"Updated {fj_path} ({len(meta)} station facings across {len(replaced_tags)} tags)")

    # 2. Remove stale glow entries for replaced stations so old shapes don't ghost
    gj_path = os.path.join(OUT_DIR, "furniture_glow.json")
    with open(gj_path, encoding="utf-8") as fh:
        gj = json.load(fh)
    removed_g = 0
    for k in list(gj["pieces"].keys()):
        for t in replaced_tags:
            if k.startswith(t + "_") or k == t + "_glow":
                gj["pieces"].pop(k, None)
                removed_g += 1
                break
    with open(gj_path, "w", encoding="utf-8") as fh:
        json.dump(gj, fh, indent=1, sort_keys=True)
    print(f"Updated {gj_path} (removed {removed_g} stale glow entries)")

    # 3. Remove stale shadow entries for replaced stations
    sj_path = os.path.join(OUT_DIR, "furniture_shadow.json")
    with open(sj_path, encoding="utf-8") as fh:
        sj = json.load(fh)
    removed_s = 0
    for k in list(sj["pieces"].keys()):
        for t in replaced_tags:
            if k.startswith(t + "_") or k == t + "_ground":
                sj["pieces"].pop(k, None)
                removed_s += 1
                break
    with open(sj_path, "w", encoding="utf-8") as fh:
        json.dump(sj, fh, indent=1, sort_keys=True)
    print(f"Updated {sj_path} (removed {removed_s} stale shadow entries)")


if __name__ == "__main__":
    main()
