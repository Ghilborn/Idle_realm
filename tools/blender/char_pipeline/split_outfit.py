"""Split a Meshy flat-laid outfit sheet (one mesh, garments side by side) into one object per garment.

blender -b --python tools/blender/char_pipeline/split_outfit.py -- <sex> <outfit> [--list]

Reads  source/outfits/outfit_<f|m>_<outfit>.glb (never written)
Writes working/outfit_<outfit>_split.blend, working/outfit_<outfit>_split.json,
       working/preview/split_<outfit>.png (each garment in its own colour)

Garments = clusters of loose parts whose boxes touch (a garment's buttons, laces, straps stay with it).
Each cluster is named from config/garment_rules in split_rules.json by where it lies on the sheet, so a new
outfit sheet needs only a rules entry; --list prints the clusters so the rules can be written.
"""
import bpy, bmesh, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
from mathutils import Vector

a = C.args()
sex, outfit = a[0], a[1]
list_only = "--list" in a
tag = sex[0]
P = C.paths(sex)
C.clean_scene()
objs = C.import_glb(f"{P['source']}/outfits/outfit_{tag}_{outfit}.glb")
src = max((o for o in objs if o.type == "MESH"), key=lambda o: len(o.data.vertices))
src.name = f"{tag}_{outfit}_sheet"

# ---- loose parts (vertex labels) with bmesh BFS
bm = bmesh.new(); bm.from_mesh(src.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
label = [-1] * len(bm.verts)
parts = []          # [min, max, n_verts]
for v in bm.verts:
    if label[v.index] >= 0:
        continue
    pid = len(parts); stack = [v]; mn = Vector(v.co); mx = Vector(v.co); n = 0
    label[v.index] = pid
    while stack:
        x = stack.pop(); n += 1
        co = x.co
        mn.x = min(mn.x, co.x); mn.y = min(mn.y, co.y); mn.z = min(mn.z, co.z)
        mx.x = max(mx.x, co.x); mx.y = max(mx.y, co.y); mx.z = max(mx.z, co.z)
        for e in x.link_edges:
            o = e.other_vert(x)
            if label[o.index] < 0:
                label[o.index] = pid; stack.append(o)
    parts.append([mn, mx, n])

# ---- cluster parts whose boxes touch (eps), union-find
EPS = 0.004
par = list(range(len(parts)))
def find(i):
    while par[i] != i:
        par[i] = par[par[i]]; i = par[i]
    return i
order = sorted(range(len(parts)), key=lambda i: parts[i][0].x)
for ii, i in enumerate(order):          # sweep on x
    mi, xi = parts[i][0], parts[i][1]
    for j in order[ii + 1:]:
        mj, xj = parts[j][0], parts[j][1]
        if mj.x > xi.x + EPS:
            break
        if mj.y <= xi.y + EPS and mi.y <= xj.y + EPS and mj.z <= xi.z + EPS and mi.z <= xj.z + EPS:
            par[find(i)] = find(j)
clusters = {}
for i in range(len(parts)):
    clusters.setdefault(find(i), []).append(i)
info = []
for root, ps in clusters.items():
    mn = Vector(map(min, *[parts[p][0] for p in ps])) if len(ps) > 1 else parts[ps[0]][0]
    mx = Vector(map(max, *[parts[p][1] for p in ps])) if len(ps) > 1 else parts[ps[0]][1]
    info.append({"root": root, "parts": ps, "verts": sum(parts[p][2] for p in ps), "min": mn, "max": mx,
                 "centre": (mn + mx) / 2, "size": mx - mn})
info.sort(key=lambda c: -c["verts"])
print("CLUSTERS", len(info))
for k, c in enumerate(info):
    print(f"  #{k} parts={len(c['parts'])} verts={c['verts']} centre={C.v3(c['centre'],3)} size={C.v3(c['size'],3)}")

rules_path = os.path.join(os.path.dirname(__file__), "split_rules.json")
rules = json.load(open(rules_path)).get(f"{tag}_{outfit}") if os.path.exists(rules_path) else None
if list_only or not rules:
    print("NO RULES for", f"{tag}_{outfit}" if not rules else "(list only)")
    sys.exit(0)

# ---- name clusters: each rule is a box on the sheet (x0,x1,z0,z1) -> piece name; small clusters below
# min_verts that fall in no box are reported as strays and joined to the nearest named piece.
def rule_for(c):
    for name, box in rules["boxes"].items():
        x0, x1, z0, z1 = box
        if x0 <= c["centre"].x <= x1 and z0 <= c["centre"].z <= z1:
            return name
    return None

# "partcut": boxes [x0, x1, z0, z1]; the loose parts of a cluster lying wholly inside a box become a cluster of
# their own (male blacksmith/tailor/chainmail sheet: the tailor belt touches the coat, a chain boot the leggings)
for x0, x1, z0, z1 in (rules or {}).get("partcut", []):
    for c in list(info):
        ins = [p for p in c["parts"] if x0 <= parts[p][0].x and parts[p][1].x <= x1 and z0 <= parts[p][0].z and parts[p][1].z <= z1]
        if not ins or len(ins) == len(c["parts"]):
            continue
        info.remove(c)
        for ps in (ins, [p for p in c["parts"] if p not in set(ins)]):
            mn = Vector(map(min, *[parts[p][0] for p in ps])) if len(ps) > 1 else parts[ps[0]][0]
            mx = Vector(map(max, *[parts[p][1] for p in ps])) if len(ps) > 1 else parts[ps[0]][1]
            info.append({"parts": ps, "verts": sum(parts[p][2] for p in ps), "min": mn, "max": mx,
                         "centre": (mn + mx) / 2, "size": mx - mn})
            print(f"  partcut: {len(ps)} parts, centre {C.v3((mn + mx) / 2, 3)} size {C.v3(mx - mn, 3)}")
named = {}
strays = []
# a cluster holding two garments that touch on the sheet (robe top + skirt): its loose parts go above / below z
for cut in rules.get("zcuts", []):
    x0, x1, z0, z1 = cut["box"]
    for c in [c for c in info if x0 <= c["centre"].x <= x1 and z0 <= c["centre"].z <= z1]:
        info.remove(c)
        side = {"above": [], "below": []}
        for p in c["parts"]:
            # "below" only when the whole part is under the cut: bell-sleeve cuffs hang across it, the skirt does not
            side["above" if parts[p][1].z >= cut["z"] else "below"].append(p)
        if side["below"]:   # small strips of the cuffs: below the cut but beside the skirt
            bl = sorted(side["below"], key=lambda p: (parts[p][0].x + parts[p][1].x) / 2)
            tot = sum(parts[p][2] for p in bl); acc = 0; xs = []
            for p in bl:
                acc += parts[p][2]; xs.append((acc / tot, p))
            lo = next(p for f, p in xs if f >= 0.03); hi = next(p for f, p in xs if f >= 0.97)
            bx0, bx1 = parts[lo][0].x, parts[hi][1].x
            # a sleeve-cuff trim strip can lie inside the skirt's x range: it reaches above the skirt's waistband
            cx, hw = (bx0 + bx1) / 2, (bx1 - bx0) / 4      # waistband height, measured in the skirt's middle half
            top = max(parts[p][1].z for p in side["below"] if abs((parts[p][0].x + parts[p][1].x) / 2 - cx) < hw) + 0.005
            for p in list(side["below"]):
                if not (bx0 <= (parts[p][0].x + parts[p][1].x) / 2 <= bx1) or parts[p][1].z > top:
                    side["below"].remove(p); side["above"].append(p)
            # a cuff tip can hang beside the flared hem, inside its box: a small part must touch the skirt itself
            import numpy as np
            lab_ = np.array(label); co_ = np.array([v.co[:] for v in bm.verts])
            inb = np.isin(lab_, side["below"]); skirt = co_[inb][::5]; skl = lab_[inb][::5]
            for p in [p for p in side["below"] if parts[p][2] < 5000]:
                own = co_[lab_ == p]; own = own[::max(1, len(own) // 12)]
                oth = skirt[skl != p]
                gap = min(float(np.min(np.linalg.norm(oth - q, axis=1))) for q in own)
                if gap > 0.03:
                    side["below"].remove(p); side["above"].append(p)
                    print(f"  zcut: part {p} ({parts[p][2]} verts) is {gap:.3f} from the skirt -> {cut['above']}")
        for k, ps in side.items():
            if ps:
                mn = Vector(map(min, *[parts[p][0] for p in ps])) if len(ps) > 1 else parts[ps[0]][0]
                mx = Vector(map(max, *[parts[p][1] for p in ps])) if len(ps) > 1 else parts[ps[0]][1]
                named.setdefault(cut[k], []).append({"parts": ps, "verts": sum(parts[p][2] for p in ps),
                                                     "centre": (mn + mx) / 2, "min": mn, "max": mx})
                print(f"  zcut {cut[k]}: {len(ps)} parts, z {mn.z:.3f}..{mx.z:.3f}")
for c in list(info):   # "drop": boxes of garments left out (replaced by a borrowed piece)
    for box in rules.get("drop", []):
        x0, x1, z0, z1 = box
        if x0 <= c["centre"].x <= x1 and z0 <= c["centre"].z <= z1:
            info.remove(c); print(f"DROP cluster verts={c['verts']} centre={C.v3(c['centre'],3)}"); break
for c in info:
    n = rule_for(c)
    if n:
        named.setdefault(n, []).append(c)
    else:
        strays.append(c)
for c in strays:     # nearest named cluster by box distance
    best = min(named, key=lambda n: min((c["centre"] - d["centre"]).length for d in named[n]))
    print(f"  stray cluster verts={c['verts']} centre={C.v3(c['centre'],3)} -> {best}")
    named[best].append(c)

# ---- build one object per piece from the face sets
vpiece = {}
for n, cs in named.items():
    for c in cs:
        for p in c["parts"]:
            vpiece[p] = n
face_piece = [vpiece.get(label[f.verts[0].index]) for f in bm.faces]   # None: a dropped garment's face
out = {"sex": sex, "outfit": outfit, "source": f"source/outfits/outfit_{tag}_{outfit}.glb", "pieces": {}}
coll = bpy.data.collections.new(f"{tag}_{outfit}_pieces"); bpy.context.scene.collection.children.link(coll)
for n in sorted(named):
    b2 = bm.copy()
    kill = [f for f, fp in zip(b2.faces, face_piece) if fp != n]
    bmesh.ops.delete(b2, geom=kill, context="FACES")
    me = bpy.data.meshes.new(n); b2.to_mesh(me); b2.free()
    for m in src.data.materials:
        me.materials.append(m)
    o = bpy.data.objects.new(n, me); coll.objects.link(o)
    mn, mx = C.world_bbox([o])
    out["pieces"][n] = {"verts": len(me.vertices), "faces": len(me.polygons), "clusters": len(named[n]),
                        "min": C.v3(mn), "max": C.v3(mx)}
    print("PIECE", n, out["pieces"][n])
bm.free()
bpy.data.objects.remove(src)
# a glove pair laid left/right swapped on the sheet (auto_place prints "MISMATCH"): each side takes the other mesh
if (rules or {}).get("swap_hands"):
    hl, hr = bpy.data.objects.get(f"{tag}_hands_{outfit}.L"), bpy.data.objects.get(f"{tag}_hands_{outfit}.R")
    if hl and hr:
        hl.name = "_swap_tmp"; hr.name = f"{tag}_hands_{outfit}.L"; hl.name = f"{tag}_hands_{outfit}.R"
        out["pieces"][hl.name], out["pieces"][hr.name] = out["pieces"][hr.name], out["pieces"][hl.name]
        print("SWAP hands L <-> R")
# pieces taken from another outfit's split (owner choice, e.g. the male mage wears the female mage boots):
# "borrow": {"<our piece name>": ["<sex>", "<outfit>", "<their piece name>"]}
for mine, (bsex, bout, theirs) in (rules or {}).get("borrow", {}).items():
    old_ = bpy.data.objects.get(mine)
    if old_: bpy.data.objects.remove(old_)
    with bpy.data.libraries.load(f"{C.paths(bsex)['working']}/outfit_{bout}_split.blend") as (bsrc, bdst):
        bdst.objects = [theirs]
    bo = bdst.objects[0]; bo.name = mine; bo.data.name = mine; coll.objects.link(bo)
    mn, mx = C.world_bbox([bo])
    out["pieces"][mine] = {"verts": len(bo.data.vertices), "faces": len(bo.data.polygons), "borrowed": [bsex, bout, theirs],
                           "min": C.v3(mn), "max": C.v3(mx)}
    named.setdefault(mine, [])
    print("BORROW", mine, "<-", bsex, bout, theirs)
C.save_json(f"{P['working']}/outfit_{outfit}_split.json", out)

# ---- preview: each piece a flat colour, on the sheet
cols = [(0.85, 0.3, 0.25, 1), (0.3, 0.7, 0.3, 1), (0.3, 0.45, 0.9, 1), (0.9, 0.75, 0.2, 1), (0.7, 0.35, 0.8, 1),
        (0.2, 0.8, 0.8, 1), (0.95, 0.55, 0.15, 1), (0.6, 0.6, 0.6, 1), (0.5, 0.25, 0.1, 1)]
pieces = [bpy.data.objects[n] for n in sorted(named)]
for o, col in zip(pieces, cols * 3):
    o.color = col
C.setup_preview(res=(900, 1000), color="OBJECT")
mn, mx = C.world_bbox(pieces)
C.shoot(f"{P['working']}/preview/split_{outfit}.png", (mn + mx) / 2, C.VIEWS["front"], max(mx.x - mn.x, mx.z - mn.z) * 1.05)
for o in pieces:
    o.color = (1, 1, 1, 1)
bpy.ops.wm.save_as_mainfile(filepath=f"{P['working']}/outfit_{outfit}_split.blend", compress=True)
print("SPLIT OK", len(pieces))
