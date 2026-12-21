"""Check the BAKED clips (clip_bake.py grip files): strict body-penetration + joint audit, optional Workbench frames of
the game's frame picks (front + side, 270x300). One Blender does every clip of one sex.

blender -b --factory-startup --python tools/blender/char_pipeline/clip_check.py -- <female|male> <key,key|all> [--render=1]
        [--baked=build/anim_new/baked] [--frames_out=build/anim_new/check/fr]
"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "meshy_anim"))
import bpy
from mathutils import Vector
import rigkit as rk, strict_audit as SA
import bow_parts as BP

ROOT = "A:/IdleRealm"
GLB = {"female": ROOT + "/art_src/characters/female/working/Rigged_Female_longarm.glb",
       "male": ROOT + "/reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb"}
a = sys.argv[sys.argv.index("--") + 1:]
opt = dict(x[2:].split("=", 1) for x in a[2:])
sex, keys = a[0], a[1]
N = json.load(open(ROOT + "/data/hero_anim.json"))["frames"]
BAKED = opt.get("baked", ROOT + "/build/anim_new/baked")
OUT = opt.get("frames_out", ROOT + "/build/anim_new/check/fr")
# key: (grip file stem, clip, cls, items, frames, mode)
JOBS = {"swing": ("swing_1h", "swing", "1h", ["pickaxe", "torch"], N["swing"], "loop"),
        "swing_axe": ("swing_axe_1h", "swing_axe", "1h", ["wood_axe", "torch"], N["swing"], "loop"),
        "chop_2h": ("chop_2h_1h", "chop_2h", "1h", ["pickaxe"], N["chop_2h"], "loop"),
        "heavy_2h": ("heavy_2h_1h", "heavy_2h", "1h", ["magic_staff"], N["heavy_2h"], "once"),
        "bardiche": ("heavy_2h_bardiche_pole", "heavy_2h", "pole", ["bardiche"], N["heavy_2h"], "once"),
        "quarterstaff": ("heavy_2h_quarterstaff_pole", "heavy_2h", "pole", ["quarterstaff"], N["heavy_2h"], "once"),
        "bow": ("bow_fire_bow", "bow_fire", "bow", ["bow"], N["shoot"], "once"),
        "hammer": ("hammer_1h", "hammer", "1h", ["smith_hammer"], N["hammer"], "loop"),
        "focus": ("focus_1h", "focus", "1h", ["spell_focus"], N["focus"], "once"),
        "book": ("focus_book", "focus", "book", ["spell_focus", "spellbook"], N["focus"], "once"),
        # the fishing solve (art_src/characters/anim/fish: --baked=that dir)
        **{c[6:]: ("fish", c, "fish", ["fishing_rod"], N[c[6:]], "once" if c[6:] in ("fish", "fish_hoist") else "loop")
           for c in ("Meshy_fish", "Meshy_fish_wait", "Meshy_fish_nibble", "Meshy_fish_fight", "Meshy_fish_hoist", "Meshy_fish_carry")}}

DOTS = {}


def dots(drawn):
    """string and arrow of this frame as curve tubes"""
    for o, pts, radius in drawn:
        M = o.matrix_world
        if M.to_scale().x < 0.01:
            if o.name in DOTS: DOTS[o.name].hide_render = True
            continue
        if o.name == "tongs":
            a_, b_ = M @ Vector((0, -0.07, 0)), M @ Vector((0, 0.43, 0))
        else: a_, b_ = (M @ Vector((0, 0, 0)), M @ Vector((0, 0, 1))) if o.name != "arrow" else (M @ Vector((0, 0, 0)), M @ Vector((0, 0, 0.62)))
        ob = DOTS.get(o.name)
        if ob is None or ob.name not in bpy.data.objects:
            cu = bpy.data.curves.new(o.name + "_c", "CURVE"); cu.dimensions = "3D"
            cu.bevel_depth = 0.006 if o.name == "arrow" else 0.01 if o.name == "tongs" else 0.0025
            sp = cu.splines.new("POLY"); sp.points.add(1)
            ob = bpy.data.objects.new(o.name + "_c", cu); bpy.context.scene.collection.objects.link(ob)
            m = bpy.data.materials.new(o.name + "_c"); m.diffuse_color = (0.55, 0.4, 0.2, 1) if o.name == "arrow" else (0.1, 0.1, 0.11, 1) if o.name == "tongs" else (0.95, 0.95, 0.9, 1)
            cu.materials.append(m); DOTS[o.name] = ob
        ob.hide_render = False
        for i, p in enumerate((a_, b_)):
            ob.data.splines[0].points[i].co = (*p, 1)


for key in (list(JOBS) if keys == "all" else keys.split(",")):
    stem, clip, cls, items, n, mode = JOBS[key]
    path = f"{BAKED}/{sex}_{stem}.blend"
    if not os.path.exists(path):
        print("CHECK %s %s: no baked file" % (sex, key), flush=True); continue
    rig = rk.Rig(GLB[sex]); sc = rig.sc
    DOTS.clear(); BP._mesh.clear()
    with bpy.data.libraries.load(path) as (s, d):
        d.actions = list(s.actions)
    acts = {x.name: x for x in d.actions}
    with bpy.data.libraries.load(ROOT + "/art_src/characters/items/working/items_sized.blend") as (s, d):
        d.objects = list(items)
    obs = d.objects
    name = f"{clip}__{cls}"

    def use(owner, act):
        owner.animation_data_create(); owner.animation_data.action = act
        if act.slots: owner.animation_data.action_slot = act.slots[0]
    for it, o in zip(items, obs):
        sc.collection.objects.link(o); o.parent = None; o.rotation_mode = "QUATERNION"
        use(o, acts[f"{it}__{name}"])
    use(rig.arm, acts[name])
    NF = int(acts[name].frame_range[1]) + 1
    if name + "__fist" in acts:
        import cpkit as C
        C.BODY = None
        C.add_fist_keys(rig.body, sex)
        use(rig.body.data.shape_keys, acts[name + "__fist"])
    drawn = []
    if "string_top__" + name in acts:           # the bow's drawn string and arrow (bow_parts.py), braced string cut away
        BP.strung(obs[0], False)
        length = json.load(open(f"{ROOT}/art_src/characters/anim/bow_fire/{sex}_bow_fire.json"))["arrow_len"]
        for o in BP.make():
            use(o, acts[f"{o.name}__{name}"])
            bpy.context.view_layer.update()
            if o.name == "arrow":
                p, c = BP._arrow(length, 0.004)
                drawn.append((o, p, 0.004))
            else:
                p = [(0, 0, k / 100) for k in range(101)]
                drawn.append((o, p, 0.0015))
    if "tongs__" + name in acts:
        for o in BP.make(("tongs",)):
            use(o, acts[f"tongs__{name}"])
            drawn.append((o, None, 0))
    for it, o in zip(items, obs):
        bad, _ = SA.check(rig, o, range(NF), f"{sex} {key} {it}")
        worst = {}
        for b in bad:
            d_ = float(b.split("deepest ")[1].split()[0])
            if d_ > 1.3:
                part = b.split("STRICT ")[1].split(":")[0]
                w = worst.setdefault(part, [[], 0.0]); w[0].append(int(b[1:3])); w[1] = max(w[1], d_)
        print("RESULT %s %s %s: %s" % (sex, key, it, {p: (v[1], v[0]) for p, v in worst.items()} or "PASS"), flush=True)
    rig.n_frames = NF; rig.log = []
    rig.audit(solids=list(obs), standing=False, frames=list(range(NF)))
    j = {}
    for b in rig.last_violations:
        j.setdefault("%s %s" % (b["check"], b["side"]), []).append(b)
    print("JOINTS %s %s: %s" % (sex, key, {k: (len(v), round(max(abs(x["value"]) for x in v), 2), [x["f"] for x in v][:6]) for k, v in j.items()} or "PASS"), flush=True)
    if opt.get("render") == "1":
        os.makedirs(OUT, exist_ok=True)
        for o in bpy.data.objects:
            if o.type == "MESH" and o != rig.body and o not in obs:
                o.hide_render = True
        for vn, dv in (("front", (-0.55, -1, 0.5) if key == "hammer" else (0, -1, 0.12)), ("side", (1 if key == "focus" else -1, 0, 0.12))):   # (focus: from its own, left, hand)
            rig.camera(Vector(dv), 2.8, Vector((0, -0.2, 1.12)), res=(270, 300))
            sc.display.render_aa = "OFF"; sc.display.shading.show_shadows = False; sc.display.shading.show_cavity = False
            sc.view_settings.view_transform = "Standard"
            for i in range(n):
                fr = (NF - 1) * (i / n if mode == "loop" else i / max(n - 1, 1))
                sc.frame_set(int(fr), subframe=fr - int(fr))
                dots(drawn)
                sc.render.filepath = f"{OUT}/{key}_{sex}_{vn}_{i:03d}.png"
                bpy.ops.render.render(write_still=True)
    print("CHECKED", sex, key, flush=True)
