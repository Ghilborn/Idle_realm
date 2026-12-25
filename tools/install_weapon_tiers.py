"""Put weapon models made by tools/blender/weapon_tiers into the game, as assets/hero3d/items/<item>_t<tier>.glb with their
pictures beside them (colour as made, relief / shine / glow at half size).

    python tools/install_weapon_tiers.py <folder with <item>_t<tier>.glb> [item ...]      then: Godot --headless --path . --import
"""
import glob
import io
import json
import os
import struct
import sys

from PIL import Image

ITEMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "hero3d", "items")
NAMES = {"mage_staff": "magic_staff"}  # model -> the game's name for it
KIND = {"col": 1024, "nrm": 512, "orm": 512, "glow": 512}


def install(path):
    item, tier = os.path.basename(path)[:-4].rsplit("_t", 1)
    name = f"{NAMES.get(item, item)}_t{tier}"
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    blob = raw[28 + n:]
    views = doc["bufferViews"]
    mat = doc["materials"][0]
    source = lambda t: (lambda x: x.get("extensions", {}).get("EXT_texture_webp", x).get("source", x.get("source")))(doc["textures"][t["index"]])  # noqa: E731
    use = {source(mat["pbrMetallicRoughness"]["baseColorTexture"]): "col", source(mat["normalTexture"]): "nrm", source(mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]): "orm"}
    if "emissiveTexture" in mat:
        use[source(mat["emissiveTexture"])] = "glow"
    gone = set()
    for k, im in enumerate(doc["images"]):
        v = views[im["bufferView"]]
        gone.add(im.pop("bufferView"))
        at = v.get("byteOffset", 0)
        pic = Image.open(io.BytesIO(blob[at:at + v["byteLength"]])).convert("RGB")
        kind = use[k]
        pic.thumbnail((KIND[kind],) * 2, Image.LANCZOS)
        file = f"{name}_{kind}.webp"
        pic.save(os.path.join(ITEMS, file), "WEBP", quality=88 if kind == "nrm" else 82, method=6)
        im.pop("mimeType", None)
        im.update(uri=file, name=f"{name}_{kind}")
    new, keep, out = {}, [], b""
    for k, v in enumerate(views):
        if k not in gone:
            at = v.get("byteOffset", 0)
            data = blob[at:at + v["byteLength"]]
            out += b"\0" * (-len(out) % 4)
            new[k] = len(keep)
            keep.append({**v, "byteOffset": len(out)})
            out += data
    for a in doc["accessors"]:
        a["bufferView"] = new[a["bufferView"]]
    out += b"\0" * (-len(out) % 4)
    doc["bufferViews"], doc["buffers"] = keep, [{"byteLength": len(out)}]
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * (-len(js) % 4)
    with open(os.path.join(ITEMS, name + ".glb"), "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(out)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(out), b"BIN\0") + out)
    tris = sum(doc["accessors"][p["indices"]]["count"] // 3 for m in doc["meshes"] for p in m["primitives"])
    return name, {"file": f"items/{name}.glb", "mesh_count": len(doc["meshes"]), "mesh_names": [m["name"] for m in doc["meshes"]], "total_polys": tris, "animations": []}


def main():
    want = sys.argv[2:]
    path = os.path.join(ITEMS, "..", "manifest.json")
    man = json.load(open(path, encoding="utf-8"))
    for f in sorted(glob.glob(os.path.join(sys.argv[1], "*_t[1-4].glb"))):
        if not want or os.path.basename(f)[:-7] in want:
            name, entry = install(f)
            old = man["items"].pop(name[:-3], None)  # (the one look the item had before the tiers)
            if old and "rule" in old:
                entry["rule"] = old["rule"]
            elif name[:-1] + "1" in man["items"] and "rule" in man["items"][name[:-1] + "1"]:
                entry["rule"] = man["items"][name[:-1] + "1"]["rule"]
            man["items"][name] = entry
            print(name, entry["total_polys"])
    man["items"] = dict(sorted(man["items"].items()))
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(man, fh, indent=2)


main()
