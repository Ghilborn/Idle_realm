"""Builds data/torch_flame.json: where the torch's flame starts (the rag head) per torch sheet, animation, direction
row and frame, in world pixels from the sprite's origin (the same frame the sheet rects use).
The anchor is the top-centre of the torch's own rect plus a fixed drop and sideways shift (`rag`) measured on the
rendered flame sheets (meshy_torch_flame_torch_*: the flame rect's bottom-centre minus the torch rect's top-centre).
Sheets: the shipped torch layers (assets/rendered/layers/meshy_{f,m}_torch.json; run with the new art OFF) and the
new 2x female batch (build/batch_2x/layers/female/meshy_torch_torch_*.json, stored under meshy_f_torch, newer anims win).
Run: python tools/torch_flame_anchors.py"""
import glob, json, os, re, statistics

ROOT = "A:/IdleRealm"
TEX = 2.0
L = lambda p: json.load(open(p))


def tops(m):
    k = TEX * m.get("art_scale", 1.0)
    out = {}
    for a, rows in m["anims"].items():
        o = []
        for row in rows:
            fr = []
            last = None
            for e in row:
                if e[3] > 0:
                    last = [(e[5] + e[3] / 2) / k, e[6] / k]
                fr.append(last)
            first = next((f for f in fr if f), [0.0, 0.0])
            o.append([f or first for f in fr])
        out[a] = o
    return out


# calibration on the female batch: flame bottom-centre minus torch top-centre
dx, dy = [], []
B = ROOT + "/build/batch_2x/layers/female/"
for p in glob.glob(B + "meshy_torch_flame_torch_*.json"):
    fl = L(p); to = L(p.replace("torch_flame_torch", "torch_torch"))
    kf, kt = TEX * fl.get("art_scale", 1.0), TEX * to.get("art_scale", 1.0)
    for a in fl["anims"]:
        if a not in to["anims"]:
            continue
        for r in range(8):
            for e, g in zip(fl["anims"][a][r], to["anims"][a][r]):
                if e[3] and g[3]:
                    dx.append((e[5] + e[3] / 2) / kf - (g[5] + g[3] / 2) / kt)
                    dy.append((e[6] + e[4]) / kf - g[6] / kt)
rag = [round(statistics.median(dx), 2), round(statistics.median(dy), 2)]
print("rag shift", rag, "spread x", round(statistics.pstdev(dx), 2), "y", round(statistics.pstdev(dy), 2), "n", len(dx))

layers = {}
for lay in ("meshy_f_torch", "meshy_m_torch"):
    layers[lay] = tops(L(f"{ROOT}/assets/rendered/layers/{lay}.json"))
for p in sorted(glob.glob(B + "meshy_torch_torch_*.json")):
    layers["meshy_f_torch"].update(tops(L(p)))


def rnd(a):
    return [[[round(f[0] + rag[0], 2), round(f[1] + rag[1], 2)] for f in row] for row in a]


out = {"_comment": "Torch flame anchors (tools/torch_flame_anchors.py): layer -> sheet animation -> 8 direction rows -> per-frame [x, y] of the rag head in world pixels from the sprite origin. 'rag' is the shift already added.",
       "rag": rag, "layers": {l: {a: rnd(v) for a, v in d.items()} for l, d in layers.items()}}
json.dump(out, open(ROOT + "/data/torch_flame_anchors.json", "w"), separators=(",", ":"))
print({l: list(d) for l, d in out["layers"].items()})
