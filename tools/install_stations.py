"""Merge the tier-1 station sheet (build/stations_t5) into assets/rendered/buildings3/furniture{,_glow}.json
as per-piece scale-4 entries. Usage: python tools/install_stations.py [src_dir]
After installing, run python tools/fix_station_art.py (facing labels and anchors of the benches and tables)."""
import json, shutil, sys, os
src = sys.argv[1] if len(sys.argv) > 1 else "build/stations_t5"
dst = "assets/rendered/buildings3/"
TAG = {"forge": "forge", "anvil": "anvil", "smelter": "smelter", "carpenter_bench": "workbench", "loom": "loom",
       "oven": "oven", "spinning_wheel": "spinning_wheel", "tanning_rack": "drying_rack", "cauldron": "cauldron",
       "training_dummy": "training_dummy", "fletching_bench": "fletching_bench", "leather_bench": "leather_bench",
       "alchemist_table": "alchemist_table", "scribe_table": "scribe_table", "enchanter_table": "enchanter_table", "cooking_pot": "cooking_pot", "chair": "chair",
       "booth": "booth", "round_table": "round_table", "bar_stool": "stool"}
SYMMETRIC = ("round_table", "stool")   # taproom pieces drawn the same from every side: one render serves all four facings
PRE = "st_" + os.path.basename(src.rstrip("/")) + "_"
FAC = {"": "E", "_S": "S", "_W": "W", "_N": "N"}   # rendered turn -> game facing (front toward +x=E, +y=S, -x=W, -y=N); S faces the camera (south-west on screen)
GLOW_K = 0.3
# Forge anchors measured so the art's 2x1 base lies on its 2x1 footprint (back flush on the wall, owner 2026-12-07).
FORGE_SHIFT = {"N": (304, 0), "E": (278, 48), "S": (276, -28), "W": (298, 0)}
LONG2 = ("oven", "spinning_wheel", "enchanter_table", "fletching_bench", "scribe_table")   # 2 along the wall in every facing
LONG_ALONG = ("workbench", "loom", "drying_rack", "leather_bench", "alchemist_table")
def conv(name):
    n = "carpenter_bench" if name == "carpenter_bench_E" else name
    for suf in ("_N", "_W", "_S"):
        if n.endswith(suf) and n[:-2] in TAG: return n[:-2], suf
    return (n, "") if n in TAG else (None, None)
def merge(kind, jf, gl):
    PRE_ = PRE
    S = json.load(open(src + "/" + jf)); T = json.load(open(dst + kind + ".json"))
    for pg in S["pages"]:
        if gl:
            from PIL import Image
            im = Image.open(src + "/" + pg[0]).convert("RGBA")
            r, g, b, a = im.split()
            k = lambda ch: ch.point(lambda v: int(v * GLOW_K))
            im = Image.merge("RGBA", (k(r), k(g), k(b), a))
            from PIL import ImageChops
            def ramp(n, f):
                return [int(255 * min(1.0, min(i + 0.5, n - i - 0.5) / f) ** 2) for i in range(n)]
            for nm, m in S["pieces"].items():       # fade every glow sprite to nothing at its frame edge (no visible box)
                if m["page"] != pg[0]:
                    continue
                x, y, w, h = m["rect"]
                rg = Image.radial_gradient("L").resize((w, h), Image.BILINEAR)
                mk = rg.point(lambda v: int(255 * max(0.0, 1.0 - v / 255.0 * 1.12) ** 1.6))
                box = im.crop((x, y, x + w, y + h))
                rr, gg, bb, aa = box.split()
                box = Image.merge("RGBA", (ImageChops.multiply(rr, mk), ImageChops.multiply(gg, mk), ImageChops.multiply(bb, mk), aa))
                im.paste(box, (x, y))
            im.save(dst + PRE + pg[0])
        else:
            shutil.copy(src + "/" + pg[0], dst + PRE + pg[0])
    T["pages"] = [p for p in T["pages"] if not p[0].startswith(PRE)] + [[PRE + p[0], p[1], p[2]] for p in S["pages"]]
    for name, m in S["pieces"].items():
        base = name[:-5] if gl else name
        b, suf = conv(base)
        if b is None: continue
        tag = TAG[b]; f = FAC[suf]
        for old in [k for k in T["pieces"] if k.startswith(tag + "_") and k[len(tag) + 1:] in "NESW" and len(k) == len(tag) + 2] + ([tag] if tag in T["pieces"] else []):
            if (old == tag or old.endswith("_" + f)) and not T["pieces"][old].get("st"):
                T["pieces"].pop(old, None)
        id_ = "%s_%s" % (tag, f) + ("_glow" if gl else "")
        e = dict(m); e.update({"page": PRE + m["page"], "scale": 4.0, "tag": tag, "st": True, "kind": "furniture", "facing": f})
        if gl: e["of"] = "%s_%s" % (tag, f)
        e["shadow"] = False
        if (f in "EW" and tag in LONG_ALONG or tag in LONG2) and e.get("cells") == [1, 2]:
            e["cells"] = [2, 1]  # the game's cells are [along the wall, deep]: a loom (1 deep, 2 along) facing E or W, else it is turned a quarter
        if tag == "forge":  # the art's base is 2 along the wall and 1 deep
            e["cells"] = [2, 1]
        if tag == "forge":  # (the forge renders were framed off-centre: centre them like the other stations)
            e["anchor"] = [e["anchor"][0] + FORGE_SHIFT[f][0], e["anchor"][1] + FORGE_SHIFT[f][1]]
        if tag == "booth":
            e["cells"] = [3, 2]     # along the wall x deep, whichever way it faces
        T["pieces"][id_] = e
        if tag in SYMMETRIC:
            for ff in "ENSW":
                e2 = dict(e); e2["facing"] = ff
                if gl: e2["of"] = "%s_%s" % (tag, ff)
                T["pieces"]["%s_%s" % (tag, ff) + ("_glow" if gl else "")] = e2
    if os.environ.get("PREVIEW_SW") == "1":     # dev preview: every facing draws the south-west facing art
        for k, v in list(T["pieces"].items()):
            if v.get("st") and k.endswith("_S" + ("_glow" if gl else "")):
                for F in "ENW":
                    w = dict(v); w["facing"] = F
                    if gl: w["of"] = v["of"][:-1] + F
                    T["pieces"][k.replace("_S", "_" + F, 1)] = w
    json.dump(T, open(dst + kind + ".json", "w"))
merge("furniture", "stations.json", False)
if os.path.exists(src + "/stations_glow.json"):
    merge("furniture_glow", "stations_glow.json", True)
print("ok")
