"""Monster rigs for render_characters.py (original, procedural art).

Each monster is one sheet in the same layout as the people (8 directions x 32 frames),
with its weapon built in, so data/monsters.json uses it as the only body layer:
    "body": ["goblin"], "weapon": ""

    blender -b --python tools/blender/render_characters.py -- <out_dir> <work_dir> goblin skeleton ...
"""
import math

import bpy

import common as C


def jobs(R):
    """Job specs for render_characters (R is that module)."""

    def feet(rig, mat, size=1.0):
        for side in ("l", "r"):
            R.ball(rig.j[f"ankle_{side}"], 0.045 * size, mat)
            R.box(rig.j[f"ankle_{side}"], (0.08 * size, 0.16 * size, 0.05 * size), mat, loc=(0, 0.04 * size, -0.03), bevel=0.02)

    def claws(rig, mat, side):
        h = rig.j[f"hand_{side}"]
        for k in (-1, 0, 1):
            c = C.cone(0.012, 0.0, 0.07, (0, 0, 0), verts=5)
            R.attach(c, h, (k * 0.022, 0.02, -0.08), rot=(math.radians(20), 0, 0), mat=mat)

    def eyes(rig, mat, r, z, spread=0.042, fwd=0.9):
        for s in (-1, 1):
            R.ball(rig.j["neck"], 0.016, mat, loc=(s * spread, r * fwd, z), subdiv=1)

    # --- Goblin: small, wiry, green, big ears, crude cleaver ---------------------------
    GOBLIN = R.Build(thigh=0.3, shin=0.28, ankle=0.06, spine=0.1, chest_h=0.27, shoulder_w=0.15,
                     upper_arm=0.24, forearm=0.22, head_r=0.13, girth=0.85, hunch=14)
    gskin = [(0.0, "#3e5222"), (0.5, "#5a7430"), (1.0, "#7a9440")]

    def goblin_body(rig, shaman=False):
        sk = R.cloth("gskin", gskin, scale=10.0, bump=0.3)
        hide = R.cloth("hide", [(0.0, "#3a2a1a"), (0.5, "#5a4028"), (1.0, "#76583a")], scale=12.0, bump=0.5)
        R.torso(rig, sk if not shaman else hide, top_r=0.17, waist_r=0.14)
        R.pelvis(rig, hide)
        lo = C.cone(0.15, 0.17, 0.16, (0, 0, 0), verts=7)
        R.attach(lo, rig.j["pelvis"], (0, 0, -0.06), scale=(1.0, 0.75, 1.0), mat=hide)
        if shaman:
            robe = C.cone(0.16, 0.26, 0.42, (0, 0, 0), verts=9)
            R.attach(robe, rig.j["pelvis"], (0, 0, -0.16), scale=(1.0, 0.8, 1.0), mat=hide)
        R.legs(rig, sk, sk, sk, boot=False)
        feet(rig, sk, 0.9)
        R.arms(rig, sk, sk, sk, pad=None if not shaman else hide)
        R.neck(rig, sk)
        # Head: wide skull, long nose, big pointed ears, yellow eyes, sharp teeth.
        r = rig.b.head_r
        n = rig.j["neck"]
        R.ball(n, r, sk, loc=(0, 0.02, 0.13), scale=(1.1, 1.0, 0.95), tag="body")
        nose = C.cone(0.03, 0.0, 0.1, (0, 0, 0), verts=6)
        R.attach(nose, n, (0, r * 1.05, 0.11), rot=(math.radians(-75), 0, 0), mat=sk)
        for s in (-1, 1):
            ear = C.cone(0.05, 0.0, 0.2, (0, 0, 0), verts=6)
            R.attach(ear, n, (s * r * 1.15, -0.01, 0.16), rot=(0, math.radians(s * 75), 0), scale=(1.0, 0.35, 1.0), mat=sk)
        eyes(rig, R.glow("geye", "#e8d040", 2.0), r, 0.15, spread=0.05)
        if shaman:
            for i in range(3):
                f = C.cone(0.025, 0.0, 0.18, (0, 0, 0), verts=4)
                R.attach(f, n, ((i - 1) * 0.04, -0.06, 0.26), rot=(math.radians(-25), math.radians((i - 1) * 20), 0),
                         mat=R.flat(f"feather{i}", ["#a02a20", "#d0b040", "#2a6a8a"][i]))

    def goblin_cleaver(rig):
        g = rig.j["grip_r"]
        rust = R.metal("rust", "#6a5040", roughness=0.6, dark="#3a2418")
        R.cyl(g, 0.016, 0.16, R.cloth("grip", R.BELT), rot=(math.radians(-90), 0, 0))
        R.box(g, (0.012, 0.36, 0.09), rust, loc=(0, 0.25, 0.02), bevel=0.01)

    def goblin(rig):
        goblin_body(rig)
        goblin_cleaver(rig)

    def bone_staff(rig):
        g = rig.j["grip_r"]
        bone = R.cloth("bone", [(0.0, "#a89a7a"), (0.6, "#cfc4a4"), (1.0, "#e4dcc0")], scale=20.0, bump=0.3)
        wood = C.bark_material("gnarl", ("#2a1a0e", "#46301c", "#634628", "#7a5a38"))
        R.cyl(g, 0.02, 1.2, wood, loc=(0, 0, 0.3), verts=7)
        R.ball(g, 0.06, bone, loc=(0, 0, 0.93), scale=(0.9, 1.0, 1.0))
        R.ball(g, 0.03, R.glow("gorb", "#60ff70", 3.0), loc=(0, 0.05, 0.94), subdiv=1)

    def goblin_shaman(rig):
        goblin_body(rig, shaman=True)
        bone_staff(rig)

    # --- Skeleton: bones, ribcage, skull, rusty sword -----------------------------------
    SKEL = R.Build(girth=0.6)

    def skeleton(rig):
        bone = R.cloth("bone", [(0.0, "#8a7e62"), (0.6, "#c4b896"), (1.0, "#e0d6b8")], scale=20.0, bump=0.4)
        b = rig.b
        # Spine and ribs.
        R.cyl(rig.j["pelvis"], 0.025, b.spine + 0.1, bone, loc=(0, -0.03, b.spine / 2.0))
        R.cyl(rig.j["chest"], 0.022, b.chest_h, bone, loc=(0, -0.05, b.chest_h / 2.0))
        for i in range(5):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.13 - abs(i - 1.5) * 0.012, minor_radius=0.013)
            rib = bpy.context.active_object
            C.smooth(rib)
            R.attach(rib, rig.j["chest"], (0, 0, 0.07 + i * 0.055), scale=(1.0, 0.7, 1.0), mat=bone)
        R.ball(rig.j["pelvis"], 0.11, bone, loc=(0, 0, -0.02), scale=(1.1, 0.6, 0.55))
        R.box(rig.j["chest"], (0.36, 0.04, 0.035), bone, loc=(0, -0.02, b.chest_h - 0.03), bevel=0.01)  # collar bones
        for side in ("l", "r"):
            R.ball(rig.j[f"shoulder_{side}"], 0.04, bone)
            R.seg(rig.j[f"shoulder_{side}"], b.upper_arm, 0.022, 0.018, bone)
            R.ball(rig.j[f"elbow_{side}"], 0.028, bone)
            R.seg(rig.j[f"elbow_{side}"], b.forearm, 0.018, 0.015, bone)
            R.ball(rig.j[f"hand_{side}"], 0.032, bone, loc=(0, 0, -0.03), scale=(0.8, 1.0, 1.2))
            R.ball(rig.j[f"hip_{side}"], 0.035, bone)
            R.seg(rig.j[f"hip_{side}"], b.thigh, 0.028, 0.022, bone)
            R.ball(rig.j[f"knee_{side}"], 0.035, bone)
            R.seg(rig.j[f"knee_{side}"], b.shin, 0.022, 0.018, bone)
        feet(rig, bone, 0.75)
        R.cyl(rig.j["neck"], 0.02, 0.1, bone, loc=(0, 0, 0.03))
        r = b.head_r
        n = rig.j["neck"]
        R.ball(n, r, bone, loc=(0, 0.0, 0.16), scale=(0.88, 1.0, 1.05))
        R.box(n, (0.1, 0.07, 0.05), bone, loc=(0, r * 0.55, 0.07), bevel=0.015)  # jaw
        sockets = R.flat("socket", "#0e0a08", 0.9)
        for s in (-1, 1):
            R.ball(n, 0.03, sockets, loc=(s * 0.042, r * 0.82, 0.17), subdiv=1)
        R.ball(n, 0.01, R.glow("seye", "#ff6030", 2.5), loc=(0.042, r * 0.95, 0.17), subdiv=1)
        R.ball(n, 0.01, R.glow("seye", "#ff6030", 2.5), loc=(-0.042, r * 0.95, 0.17), subdiv=1)
        # Rusty shortsword and a scrap of loincloth.
        rag = R.cloth("rag", [(0.0, "#2a2620"), (1.0, "#4a4234")], scale=10.0)
        lo = C.cone(0.12, 0.15, 0.18, (0, 0, 0), verts=6)
        R.attach(lo, rig.j["pelvis"], (0, 0, -0.08), scale=(1.0, 0.7, 1.0), mat=rag)
        g = rig.j["grip_r"]
        rust = R.metal("rust", "#7a6a5a", roughness=0.55, dark="#4a3020")
        R._blade(g, 0.46, 0.042, rust, "body")
        R.box(g, (0.02, 0.02, 0.1), rust, loc=(0, 0.06, 0), bevel=0.004)
        R.cyl(g, 0.015, 0.12, rag, rot=(math.radians(-90), 0, 0))

    # --- Bog ghoul: hunched, long-armed, grey-green, rags and claws --------------------
    GHOUL = R.Build(upper_arm=0.34, forearm=0.32, girth=0.85, hunch=30, head_r=0.105)

    def bog_ghoul(rig):
        sk = R.cloth("ghoul", [(0.0, "#3a4234"), (0.5, "#5a6450"), (1.0, "#7a8268")], scale=9.0, bump=0.6)
        rag = R.cloth("bograg", [(0.0, "#1e2018"), (0.5, "#2e3024"), (1.0, "#444632")], scale=10.0, bump=0.5)
        R.torso(rig, sk, top_r=0.19, waist_r=0.13)
        R.pelvis(rig, rag)
        lo = C.cone(0.15, 0.22, 0.34, (0, 0, 0), verts=7)
        R.attach(lo, rig.j["pelvis"], (0, 0, -0.12), scale=(1.0, 0.75, 1.0), mat=rag)
        R.legs(rig, sk, sk, sk, boot=False)
        feet(rig, sk)
        R.arms(rig, sk, sk, sk)
        claws(rig, R.flat("claw", "#1a1610", 0.4), "l")
        claws(rig, R.flat("claw", "#1a1610", 0.4), "r")
        R.neck(rig, sk)
        r = rig.b.head_r
        n = rig.j["neck"]
        R.ball(n, r, sk, loc=(0, 0.03, 0.12), scale=(0.85, 1.05, 1.0))
        R.box(n, (0.09, 0.08, 0.05), sk, loc=(0, r * 0.7, 0.05), bevel=0.02)  # slack jaw
        R.ball(n, 0.022, R.flat("maw", "#120c0a"), loc=(0, r * 1.05, 0.06), subdiv=1)
        eyes(rig, R.glow("geye2", "#c0ff80", 2.0), r, 0.15, spread=0.04)
        hair = R.cloth("lank", [(0.0, "#141410"), (1.0, "#2a2a20")], scale=40.0)
        R.ball(n, r * 0.95, hair, loc=(0, -0.05, 0.16), scale=(0.95, 0.9, 1.0))

    # --- Deadwood revenant: tall, gaunt, bark-skinned undead with a greatsword ---------
    REV = R.Build(thigh=0.5, shin=0.48, chest_h=0.4, upper_arm=0.33, forearm=0.3, girth=0.95, hunch=6)

    def deadwood_revenant(rig):
        bark = C.bark_material("revbark", ("#1a1410", "#2e241c", "#46382a", "#5a4a38"))
        cloak = R.cloth("revcloak", [(0.0, "#141218"), (0.5, "#221e2a"), (1.0, "#342e40")], scale=10.0, bump=0.4)
        R.torso(rig, bark, top_r=0.22, waist_r=0.14)
        R.pelvis(rig, bark)
        R.legs(rig, bark, bark, bark, boot=False)
        feet(rig, bark, 1.1)
        R.arms(rig, bark, bark, bark, pad=cloak)
        R.neck(rig, bark)
        # Tattered cloak hanging behind.
        cl = C.cone(0.2, 0.32, 0.95, (0, 0, 0), verts=9)
        R.attach(cl, rig.j["chest"], (0, -0.1, -0.12), scale=(1.0, 0.45, 1.0), mat=cloak)
        r = rig.b.head_r
        n = rig.j["neck"]
        R.ball(n, r, bark, loc=(0, 0.0, 0.15), scale=(0.85, 1.0, 1.15))
        for i, s in enumerate((-1, 1)):  # antler-like branches
            a = C.cone(0.022, 0.004, 0.24, (0, 0, 0), verts=6)
            R.attach(a, n, (s * 0.07, -0.02, 0.27), rot=(math.radians(-15), math.radians(s * 35), 0), mat=bark)
        eyes(rig, R.glow("reye", "#80c0ff", 3.0), r, 0.16, spread=0.04)
        g = rig.j["grip_r"]
        steel = R.metal("darksteel", "#6a6e78", roughness=0.4, dark="#2a2a30")
        R._blade(g, 0.95, 0.06, steel, "body")
        R.box(g, (0.022, 0.022, 0.18), steel, loc=(0, 0.06, 0), bevel=0.005)
        R.cyl(g, 0.016, 0.16, R.cloth("grip", R.BELT), rot=(math.radians(-90), 0, 0))

    # --- Stone warden: a hulking golem of mossy rock with a stone maul -----------------
    WARDEN = R.Build(thigh=0.42, shin=0.4, chest_h=0.46, shoulder_w=0.3, upper_arm=0.34, forearm=0.32,
                     girth=1.55, hunch=10, head_r=0.1, spine=0.14)

    def stone_warden(rig):
        stone = C.mossy_rock_material("warden", 3, moss=0.4)
        R.torso(rig, stone, top_r=0.24, waist_r=0.16, depth=0.75)
        R.pelvis(rig, stone)
        b = rig.b
        for side in ("l", "r"):
            j = rig.j
            R.ball(j[f"shoulder_{side}"], 0.16, stone, loc=(0, 0, 0.03), scale=(1.0, 0.95, 0.85))
            R.seg(j[f"shoulder_{side}"], b.upper_arm, 0.1, 0.09, stone, verts=7)
            R.ball(j[f"elbow_{side}"], 0.09, stone, subdiv=1)
            R.seg(j[f"elbow_{side}"], b.forearm, 0.1, 0.11, stone, verts=7)
            R.ball(j[f"hand_{side}"], 0.1, stone, loc=(0, 0, -0.04), subdiv=1)
            R.seg(j[f"hip_{side}"], b.thigh, 0.12, 0.1, stone, verts=7)
            R.ball(j[f"knee_{side}"], 0.1, stone, subdiv=1)
            R.seg(j[f"knee_{side}"], b.shin, 0.1, 0.12, stone, verts=7)
        feet(rig, stone, 1.6)
        n = rig.j["neck"]
        R.ball(n, 0.13, stone, loc=(0, 0.06, 0.06), scale=(1.0, 0.9, 0.8), subdiv=1)
        eyes(rig, R.glow("weye", "#ffb040", 4.0), 0.13, 0.08, spread=0.05, fwd=1.12)
        for i in range(4):  # rune cracks on the chest
            R.box(rig.j["chest"], (0.015, 0.01, 0.08), R.glow("rune", "#ffa030", 2.5),
                  loc=((i - 1.5) * 0.06, 0.18 * b.girth, 0.22 + (i % 2) * 0.05), rot=(0, math.radians(20 * (i % 2 * 2 - 1)), 0))
        g = rig.j["grip_r"]
        R.cyl(g, 0.035, 0.75, stone, loc=(0, 0.25, 0), rot=(math.radians(-90), 0, 0), verts=7)
        R.box(g, (0.22, 0.2, 0.3), stone, loc=(0, 0.66, 0), bevel=0.04)

    def job(build, fn):
        return dict(build=build, parts=[(fn, "body")], visible="body", shadow=True)

    return {
        "goblin": job(GOBLIN, goblin),
        "goblin_shaman": job(GOBLIN, goblin_shaman),
        "skeleton": job(SKEL, skeleton),
        "bog_ghoul": job(GHOUL, bog_ghoul),
        "deadwood_revenant": job(REV, deadwood_revenant),
        "stone_warden": job(WARDEN, stone_warden),
    }
