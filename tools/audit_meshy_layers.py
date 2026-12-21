"""Audit: is every kept piece of the Meshy hero voxelised and rendered into a game layer?

Reads docs/plans/piece_manifest.json (pieces, hair, body/arms per sex) and checks that each layer
has its files in assets/rendered/layers/: <layer>.json, every page and mask it names, and the
.import next to each PNG (Godot must have imported it). Also lists the animations a layer has
against the wave-1 set, and meshy_* layers on disk that the manifest does not name.

    python tools/audit_meshy_layers.py            # report; exit 1 when a kept layer is missing
    python tools/audit_meshy_layers.py --json     # the same as JSON
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYERS = os.path.join(ROOT, "assets", "rendered", "layers")
MANIFEST = os.path.join(ROOT, "docs", "plans", "piece_manifest.json")
WAVE1 = ["stance", "run", "slash", "walk", "die", "block", "heavy", "shoot", "cast", "sit"]


def expected():
    """[(sex, kind, layer)] for every kept layer, and [(sex, slot, note)] for entries with no layer."""
    m = json.load(open(MANIFEST, encoding="utf-8"))
    out, skipped = [], []
    for sex, d in m["sexes"].items():
        s = sex[0]
        out.append((sex, "body", "meshy_%s_body" % s))
        out.append((sex, "arms", "meshy_%s_arms" % s))
        for slot, arr in d["slots"].items():
            for e in arr:
                if not e.get("layer"):
                    skipped.append((sex, slot, e.get("game", "?"), ",".join(e.get("flags", []))))
                    continue
                out.append((sex, slot, e["layer"]))
        for layer in d["hair"]["layers"]:
            out.append((sex, "hair", layer))
    return out, skipped


def check(layer):
    """List of problems with one layer ([] = fine), and its animation names."""
    problems = []
    js = os.path.join(LAYERS, layer + ".json")
    if not os.path.exists(js):
        return ["no %s.json" % layer], []
    meta = json.load(open(js, encoding="utf-8"))
    for page in meta.get("pages", []) + meta.get("masks", []):
        p = os.path.join(LAYERS, page)
        if not os.path.exists(p):
            problems.append("missing page " + page)
        elif not os.path.exists(p + ".import"):
            problems.append("not imported " + page)
    if not meta.get("masks"):
        problems.append("no mask page")
    anims = list(meta.get("anims", {}).keys())
    lacking = [a for a in WAVE1 if a not in anims]
    if lacking:
        problems.append("lacks anims " + ",".join(lacking))
    return problems, anims


def main():
    want, skipped = expected()
    names = {l for _, _, l in want}
    rows = []
    for sex, kind, layer in want:
        problems, _ = check(layer)
        rows.append({"sex": sex, "kind": kind, "layer": layer, "problems": problems})
    on_disk = sorted(f[:-5] for f in os.listdir(LAYERS) if f.startswith("meshy_") and f.endswith(".json"))
    extra = [l for l in on_disk if l not in names]
    bad = [r for r in rows if r["problems"]]
    if "--json" in sys.argv:
        print(json.dumps({"checked": len(rows), "bad": bad, "skipped": skipped, "extra": extra}, indent=1))
    else:
        print("Kept layers in the manifest: %d, with problems: %d" % (len(rows), len(bad)))
        for r in bad:
            print("  %-7s %-6s %-45s %s" % (r["sex"], r["kind"], r["layer"], "; ".join(r["problems"])))
        print("Manifest entries with no layer (not voxelised on purpose):")
        for s in skipped:
            print("  %s %s %s (%s)" % s)
        print("meshy_* layers on disk the manifest does not name: %s" % (", ".join(extra) or "none"))
    missing = [r for r in bad if any(p.startswith("no ") and p.endswith(".json") for p in r["problems"])]
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
