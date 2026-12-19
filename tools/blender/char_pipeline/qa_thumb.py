"""Which side of each glove holds the thumb, measured (rest pose, fit blend), checked against the bare hand.

blender -b --python tools/blender/char_pipeline/qa_thumb.py -- <sex> <outfit> [...]
In the hand's own frame (wrist -> fingertips, front = the way the body faces) the fingers' band (70-95% of the hand)
gives the hand's middle and half width; at the knuckles and palm (20-65%) a thumb is the lump that sticks out past
that band on one side. Prints per hand the lump past the band on the front and on the back (cm, 98th percentile) and
which side wins, for the bare body's hand and for each glove: QA THUMB <piece> body FRONT glove BACK -> FAIL."""
import bpy, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import cpkit as C
import fit_outfit_lib as F

a = C.args(); sex = a[0]; outfits = a[1:]
tag = sex[0]; P = C.paths(sex)


def jw(rig, name):
    return np.array(rig.matrix_world @ rig.data.bones[C.PREFIX + name].head_local)


def hand_pts(body, bco, side):
    names = [side + "Hand"] + [side + f"Hand{f}{i}" for f in ("Thumb", "Index", "Middle", "Ring", "Pinky") for i in range(1, 5)]
    gi = {body.vertex_groups[C.PREFIX + n].index for n in names if C.PREFIX + n in body.vertex_groups}
    idx = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.5]
    return bco[np.array(idx, int)]


def lumps(pts, h, d, e1, L):
    s = (pts - h) @ d; e = (pts - h) @ e1
    tip = (s > 0.7 * L) & (s < 0.95 * L); base = (s > 0.2 * L) & (s < 0.65 * L)
    if tip.sum() < 10 or base.sum() < 10:
        return None
    c = (np.percentile(e[tip], 98) + np.percentile(e[tip], 2)) / 2
    w = (np.percentile(e[tip], 98) - np.percentile(e[tip], 2)) / 2
    eb = e[base] - c
    front = max(0.0, float(np.percentile(eb, 98)) - w); back = max(0.0, float(-np.percentile(eb, 2)) - w)
    return front, back


for outfit in outfits:
    bpy.ops.wm.open_mainfile(filepath=P["working"] + f"/outfit_{outfit}_fit.blend")
    rig = bpy.data.objects[f"rig_{tag}"]; body = bpy.data.objects[f"body_{tag}"]
    C.rest(rig); bco = F.getco(body)
    for o in bpy.data.objects:
        if o.type != "MESH" or "_hands_" not in o.name: continue
        co = F.getco(o); side = "Left" if co[:, 0].mean() > 0 else "Right"
        h = jw(rig, side + "Hand"); bh = hand_pts(body, bco, side)
        far = bh[np.argmax((bh - h) @ ((h - jw(rig, side + "ForeArm")) / np.linalg.norm(h - jw(rig, side + "ForeArm"))))]
        tipc = bh[((bh - h) @ (far - h)) > 0.85 * np.dot(far - h, far - h)].mean(0)
        d = tipc - h; L = float(np.linalg.norm(d)); d /= L
        e1 = np.cross([0, 0, 1.0], d); e1 /= np.linalg.norm(e1)
        if e1[1] > 0: e1 = -e1            # +e1 = front (-Y)
        lb = lumps(bh, h, d, e1, L); lg = lumps(co, h, d, e1, L)
        if lg is None:
            print("QA THUMB", outfit, o.name, "no hand part (bracer)"); continue
        sb = "FRONT" if lb[0] > lb[1] else "BACK"; sg = "FRONT" if lg[0] > lg[1] else "BACK"
        print("QA THUMB", outfit, o.name, "body", sb, "(f %.1f b %.1f)" % (lb[0] * 100, lb[1] * 100),
              "glove", sg, "(f %.1f b %.1f)" % (lg[0] * 100, lg[1] * 100), "->", "PASS" if sb == sg else "FAIL")
print("THUMB DONE")
