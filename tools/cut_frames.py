#!/usr/bin/env python3
"""Cut frames out of rendered character layer sheets after rendering (no Blender), so a heavy sheet set can be
slimmed without re-rendering. Works on a COPY: the source folder is never changed.

  python tools/cut_frames.py <source folder> <out folder> "walk=0.5,run=0.5,slash=0.7"
  spec: clip=fraction kept (0..1); `*` or `all` = every clip; `fish*` = every clip starting `fish`; `bow_fire` = shoot.
        Later entries win, so "*=0.5,walk=1" cuts all but walk. A clip keeps at least 5 frames (or all of them when
        it already has fewer).

The game builds each clip's frame rate from its frame count and a fixed duration (HeroSprites.DURATION), and head /
torch / aura tracks map by share of the clip, so a cut sheet plays the same length with no game change.
Every layer JSON in the folder gets the SAME kept indices per clip (kept_indices depends on the clip and its frame
count only), so body, hair, outfit, arm, weapon and pose sheets stay in step. Loops keep frame 0 and sample evenly;
once-clips keep first, last and the key frames of data/frame_keys.json. Pages are packed again (shelves, tallest
first, pages <= 4096 on each side, original page names), mask pages with the same layout.
"""
import json, os, shutil, sys, glob

from PIL import Image

PAGE = 4096
GAP = 2           # empty pixels between frames, so lossy compression does not bleed one frame into the next
MIN_FRAMES = 5
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALIAS = {"bow_fire": "shoot"}


def load_keys(path=None):
    return json.load(open(path or os.path.join(ROOT, "data", "frame_keys.json")))["clips"]


def key_info(clip, keys):
    if clip in keys:
        return keys[clip]
    if clip.startswith("fish") and "fish" in keys:
        return keys["fish"]
    return {"mode": "loop", "keys": []}


def parse_spec(spec):
    out = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        name, val = part.split("=")
        name = ALIAS.get(name.strip(), name.strip())
        out.append((name, float(val)))
    return out


def fraction_for(clip, spec):
    f = 1.0
    for name, val in spec:
        if name in ("*", "all") or name == clip or (name.endswith("*") and clip.startswith(name[:-1])):
            f = val
    return f


def kept_indices(clip, n, frac, keys):
    """Frame indices (sorted) kept from a clip of n frames. Depends only on (clip, n, frac, keys)."""
    m = n if frac >= 1.0 else min(n, max(MIN_FRAMES, int(round(n * frac))))
    if m >= n:
        return list(range(n))
    info = key_info(clip, keys)
    once = info.get("mode") == "once"
    must = {0}
    if once:
        must.add(n - 1)
    for k in info.get("keys", []):
        must.add(min(n - 1, max(0, int(round(k * (n - 1))))))
    if len(must) == 1 or (once and len(must) == 2):
        if not once:      # plain loop: even steps, no wrap frame repeated
            return sorted({i * n // m for i in range(m)})
        return sorted({int(round(i * (n - 1) / (m - 1))) for i in range(m)})
    chosen = sorted(must)
    while len(chosen) > m:  # more must-keep frames than room (tiny m): drop the interior ones nearest their neighbour
        gaps = [(chosen[i + 1] - chosen[i - 1], i) for i in range(1, len(chosen) - 1)]
        chosen.pop(min(gaps)[1])
    while len(chosen) < m:  # put the next frame in the middle of the widest gap (a loop's gap wraps round to frame 0)
        ext = chosen + ([n] if not once else [])
        g, i = max((ext[i + 1] - ext[i], i) for i in range(len(ext) - 1))
        if g < 2:
            break
        chosen.insert(i + 1, ext[i] + g // 2)
    return chosen


def cut_json(d, spec, keys, report):
    """Returns the new JSON dict (frames still pointing at the OLD pages) and the kept index lists."""
    new = {k: v for k, v in d.items()}
    new["anims"] = {}
    kept = {}
    for clip, rows in d["anims"].items():
        n = max(len(r) for r in rows)
        idx = kept_indices(clip, n, fraction_for(clip, spec), keys)
        kept[clip] = (n, idx)
        new["anims"][clip] = [[r[i] for i in idx if i < len(r)] if len(r) == n else r for r in rows]
        report.setdefault(clip, (n, len(idx)))
    for k, v in d.items():  # per-frame tracks (the head track): cut the same way
        if k in ("anims", "pages", "masks") or not isinstance(v, dict):
            continue
        nv = {}
        for clip, rows in v.items():
            if clip in kept and isinstance(rows, list) and rows and all(isinstance(r, list) and len(r) == kept[clip][0] for r in rows):
                nv[clip] = [[r[i] for i in kept[clip][1]] for r in rows]
            else:
                nv[clip] = rows
        new[k] = nv
    return new


def pack(rects):
    """rects: list of (w, h). Shelf packing, tallest first. Returns ([(page, x, y)], page heights)."""
    order = sorted(range(len(rects)), key=lambda i: (-rects[i][1], -rects[i][0]))
    pos = [None] * len(rects)
    page, x, y, shelf = 0, 0, 0, 0
    heights = [0]
    for i in order:
        w, h = rects[i]
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf + GAP, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
            heights.append(0)
        pos[i] = (page, x, y)
        x += w + GAP
        shelf = max(shelf, h)
        heights[page] = max(heights[page], y + h)
    return pos, heights


def process_json(src_dir, out_dir, name, spec, keys, report):
    d = json.load(open(os.path.join(src_dir, name)))
    nd = cut_json(d, spec, keys, report)
    pages = [Image.open(os.path.join(src_dir, p)).convert("RGBA") for p in d["pages"]]
    masks = [Image.open(os.path.join(src_dir, p)).convert("RGBA") for p in d.get("masks", [])]
    uniq = {}   # (page, x, y, w, h) -> index
    for rows in nd["anims"].values():
        for row in rows:
            for e in row:
                if e[3] > 0:
                    uniq.setdefault((e[0], e[1], e[2], e[3], e[4]), len(uniq))
    keys_l = list(uniq)
    pos, heights = pack([(k[3], k[4]) for k in keys_l])
    n_pages = len(heights)
    names = list(d["pages"])
    mnames = list(d.get("masks", []))
    base = d["pages"][0]
    while len(names) < n_pages:  # (cannot happen when only frames are dropped; kept for safety)
        names.append(base[:-4] + "_x%d.png" % len(names))
        if masks:
            mnames.append(names[-1][:-4] + "_mask.png")
    names, mnames = names[:n_pages], mnames[:n_pages] if masks else []
    for src_set, nms in ((pages, names), (masks, mnames)):
        if not src_set:
            continue
        outs = [Image.new("RGBA", (PAGE if heights[i] else 1, max(1, heights[i]))) for i in range(n_pages)]
        # width: the widest used x extent of the page
        for k, (pg, x, y) in zip(keys_l, pos):
            outs[pg].paste(src_set[k[0]].crop((k[1], k[2], k[1] + k[3], k[2] + k[4])), (x, y))
        for i, im in enumerate(outs):
            used_w = max([x + k[3] for k, (pg, x, y) in zip(keys_l, pos) if pg == i] or [1])
            im.crop((0, 0, used_w, im.size[1])).save(os.path.join(out_dir, nms[i]), optimize=True)
    where = {k: pos[i] for k, i in uniq.items()}
    for rows in nd["anims"].values():
        for row in rows:
            for e in row:
                if e[3] > 0:
                    pg, x, y = where[(e[0], e[1], e[2], e[3], e[4])]
                    e[0], e[1], e[2] = pg, x, y
    nd["pages"] = names
    if masks:
        nd["masks"] = mnames
    json.dump(nd, open(os.path.join(out_dir, name), "w"), separators=(",", ":"))
    return nd


def cut_folder(src, out, spec_text, keys=None):
    if os.path.abspath(src) == os.path.abspath(out):
        raise SystemExit("the out folder must be a different folder (never cut in place)")
    keys = keys or load_keys()
    spec = parse_spec(spec_text)
    os.makedirs(out, exist_ok=True)
    jsons = sorted(os.path.basename(p) for p in glob.glob(os.path.join(src, "*.json")))
    pagefiles = set()
    for j in jsons:
        d = json.load(open(os.path.join(src, j)))
        if "anims" in d and "pages" in d:
            pagefiles.update(d["pages"] + d.get("masks", []))
    report = {}
    for j in jsons:
        d = json.load(open(os.path.join(src, j)))
        if "anims" in d and "pages" in d:
            process_json(src, out, j, spec, keys, report)
        else:
            shutil.copyfile(os.path.join(src, j), os.path.join(out, j))
    for f in os.listdir(src):  # anything else (not a page) is copied as is
        if f not in pagefiles and not f.endswith(".json") and os.path.isfile(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(out, f))
    return report


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    rep = cut_folder(sys.argv[1], sys.argv[2], sys.argv[3])
    for clip, (n, m) in sorted(rep.items()):
        print(f"{clip:12s} {n:3d} -> {m:3d}")


if __name__ == "__main__":
    main()
