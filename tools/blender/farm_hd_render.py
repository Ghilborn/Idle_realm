"""Render the detailed farm crops (farm_hd.py) through the kit's camera, sun and sky (kit3_render), smooth, with
real materials, supersampled and box-filtered down to art scale 2.0.

    python tools/blender/farm_hd_render.py -- <out_dir> [--only=wheat,hops] [--samples=64] [--ss=3] [--nolawn]
                                              [--stage=young|maturing|mature] [--single]

Writes <out_dir>/<crop>.png and <crop>.json (anchor: sheet px of the world origin, cells, scale 2.0); with --single,
one plant (what one seed grows into) at every stage: <crop>_<stage>.png.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)

import bpy  # noqa: E402
import kit3_render as KR  # noqa: E402
import farm_hd as FH  # noqa: E402

PATCH = {"field": (3, 3), "wheat": (3, 3), "barley": (3, 3), "flax": (3, 3), "jute": (3, 3), "tomatoes": (3, 3),
         "potatoes": (3, 3), "cotton": (3, 3), "apple": (3, 3), "peach": (3, 3),
         "hops": (3, 4), "grapes": (4, 4)}
SINGLE = {"apple": (3, 3), "peach": (3, 3)}      # a single plant's patch (else one cell)
FIELD_STAGE = {"flax": "maturing"}                # flax fields shown in flower


# ------------------------------------------------------------------------------------------------------ materials --
def _veins(N, L, col, amt):
    """Leaf detail from the LUV attribute (u along the leaf, v across it, k = 1 on a leaf): a pale raised midrib,
    side veins slanting out towards the tip, a darker rim. Returns (colour socket, height socket for the bump)."""
    luv = N.new("ShaderNodeAttribute")
    luv.attribute_type = "GEOMETRY"
    luv.attribute_name = "LUV"
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(luv.outputs["Vector"], sep.inputs["Vector"])
    u, v, k = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]

    def math(op, a, b=None, c=None):
        m = N.new("ShaderNodeMath")
        m.operation = op
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                m.inputs[i].default_value = float(x)
            else:
                L.new(x, m.inputs[i])
        return m.outputs[0]

    def ramp(x, a, b, lo=0.0, hi=1.0):
        mr = N.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        L.new(x, mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = a, b
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
        return mr.outputs["Result"]

    av = math("ABSOLUTE", v)
    mid = ramp(av, 0.0, 0.09, 1.0, 0.0)                                     # the midrib
    ph = math("SUBTRACT", math("MULTIPLY", u, 9.0), math("MULTIPLY", av, 2.6))
    wave = math("SINE", math("MULTIPLY", ph, 6.2832))
    side = math("MULTIPLY", ramp(wave, 0.72, 0.98), math("MULTIPLY", ramp(av, 0.07, 0.16), ramp(av, 0.97, 0.78)))
    side = math("MULTIPLY", side, ramp(u, 0.05, 0.15))
    rim = ramp(av, 0.82, 1.0)
    out = []
    for cm, cs, cr in ((0.30, 0.15, -0.16), (0.38, 0.19, -0.12), (0.06, 0.03, -0.2)):
        f = math("ADD", math("MULTIPLY", mid, cm), math("MULTIPLY", side, cs))
        f = math("ADD", f, math("MULTIPLY", rim, cr))
        f = math("MULTIPLY_ADD", math("MULTIPLY", f, k), amt, 1.0)
        out.append(f)
    cmb = N.new("ShaderNodeCombineColor")
    for sock, name in zip(out, ("Red", "Green", "Blue")):
        L.new(sock, cmb.inputs[name])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    L.new(col, mix.inputs[6])
    L.new(cmb.outputs["Color"], mix.inputs[7])
    h = math("MULTIPLY", math("ADD", math("MULTIPLY", mid, 0.7), math("MULTIPLY", side, 0.45)), k)
    return mix.outputs[2], h


def _mat(name, rough=0.6, trans=0.0, coat=0.0, sheen=0.0, sss=0.0, spec=0.5, bump=0.0, bump_scale=200.0,
         noise=0.12, noise_scale=60.0, metal=0.0, alpha_tips=False, veins=0.0, dots=0.0, dots_scale=900.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    attr = N.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "Col"
    col = attr.outputs["Color"]
    if noise:
        tex = N.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 4.0
        rmp = N.new("ShaderNodeMapRange")
        rmp.inputs["From Min"].default_value = 0.3
        rmp.inputs["From Max"].default_value = 0.7
        rmp.inputs["To Min"].default_value = 1 - noise
        rmp.inputs["To Max"].default_value = 1 + noise
        L.new(tex.outputs["Fac"], rmp.inputs["Value"])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        L.new(col, mix.inputs[6])
        cmb = N.new("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            L.new(rmp.outputs["Result"], cmb.inputs[k])
        L.new(cmb.outputs["Color"], mix.inputs[7])
        col = mix.outputs[2]
    vh = None
    if veins:
        col, vh = _veins(N, L, col, veins)
    if dots:      # lenticels: fine pale specks (apples)
        vor = N.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = dots_scale
        dmr = N.new("ShaderNodeMapRange")
        L.new(vor.outputs["Distance"], dmr.inputs["Value"])
        dmr.inputs["From Min"].default_value, dmr.inputs["From Max"].default_value = 0.06, 0.16
        dmr.inputs["To Min"].default_value, dmr.inputs["To Max"].default_value = 1 + dots, 1.0
        dm = N.new("ShaderNodeMix")
        dm.data_type = "RGBA"
        dm.blend_type = "MULTIPLY"
        dm.inputs["Factor"].default_value = 1.0
        L.new(col, dm.inputs[6])
        dc = N.new("ShaderNodeCombineColor")
        for kk in ("Red", "Green", "Blue"):
            L.new(dmr.outputs["Result"], dc.inputs[kk])
        L.new(dc.outputs["Color"], dm.inputs[7])
        col = dm.outputs[2]
    p = N.new("ShaderNodeBsdfPrincipled")
    L.new(col, p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Specular IOR Level"].default_value = spec
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.25
    if sheen:
        p.inputs["Sheen Weight"].default_value = sheen
        p.inputs["Sheen Roughness"].default_value = 0.4
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.01, 0.006, 0.004)
        p.inputs["Subsurface Scale"].default_value = 0.02
    if vh is not None and not bump:
        bn = N.new("ShaderNodeBump")
        bn.invert = True
        bn.inputs["Strength"].default_value = 0.6
        bn.inputs["Distance"].default_value = 0.004
        L.new(vh, bn.inputs["Height"])
        L.new(bn.outputs["Normal"], p.inputs["Normal"])
    if bump:
        bt = N.new("ShaderNodeTexNoise")
        bt.inputs["Scale"].default_value = bump_scale
        bt.inputs["Detail"].default_value = 8.0
        bn = N.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        L.new(bt.outputs["Fac"], bn.inputs["Height"])
        L.new(bn.outputs["Normal"], p.inputs["Normal"])
    sh = p.outputs["BSDF"]
    if trans:
        tr = N.new("ShaderNodeBsdfTranslucent")
        hue = N.new("ShaderNodeMix")
        hue.data_type = "RGBA"
        hue.blend_type = "MULTIPLY"
        hue.inputs["Factor"].default_value = 1.0
        L.new(col, hue.inputs[6])
        hue.inputs[7].default_value = (1.1, 1.25, 0.55, 1)      # light through a leaf goes yellow-green
        L.new(hue.outputs[2], tr.inputs["Color"])
        ms = N.new("ShaderNodeMixShader")
        ms.inputs["Fac"].default_value = trans
        L.new(sh, ms.inputs[1])
        L.new(tr.outputs["BSDF"], ms.inputs[2])
        sh = ms.outputs["Shader"]
    L.new(sh, out.inputs["Surface"])
    return m


def materials():
    return {
        "soil": _mat("f_soil", rough=0.95, bump=0.35, bump_scale=180, noise=0.18, noise_scale=25, spec=0.3),
        "lawn": _mat("f_lawn", rough=0.9, noise=0.2, noise_scale=8, spec=0.3),
        "grass": _mat("f_grass", rough=0.6, trans=0.3, noise=0.1, noise_scale=40),
        "stone": _mat("f_stone", rough=0.8, bump=0.3, bump_scale=300, noise=0.15),
        "straw": _mat("f_straw", rough=0.6, noise=0.1, trans=0.06),
        "leaf_dry": _mat("f_leafdry", rough=0.6, trans=0.08, noise=0.1, veins=0.8),
        "ear": _mat("f_ear", rough=0.5, sss=0.05, noise=0.08, spec=0.6),
        "awn": _mat("f_awn", rough=0.5, trans=0.12, noise=0.05),
        "stem": _mat("f_stem", rough=0.5, trans=0.15, noise=0.08),
        "leaf": _mat("f_leaf", rough=0.42, trans=0.32, noise=0.14, noise_scale=70, spec=0.55, veins=1.0),
        "petal": _mat("f_petal", rough=0.45, trans=0.4, noise=0.08, sheen=0.3, veins=0.35),
        "fruit": _mat("f_fruit", rough=0.26, coat=0.5, sss=0.12, noise=0.06, spec=0.6),
        "apple": _mat("f_apple", rough=0.3, coat=0.55, sss=0.1, noise=0.1, noise_scale=30, spec=0.6, dots=0.35, dots_scale=700),
        "peach": _mat("f_peach", rough=0.6, sheen=0.9, sss=0.15, noise=0.08),
        "berry": _mat("f_berry", rough=0.25, coat=0.6, noise=0.1, spec=0.7),
        "berry_bloom": _mat("f_grape", rough=0.42, sheen=0.55, coat=0.2, sss=0.15, noise=0.06),
        "cotton": _mat("f_cotton", rough=0.9, sheen=0.6, sss=0.35, noise=0.05, bump=0.25, bump_scale=600),
        "bark": _mat("f_bark", rough=0.85, bump=0.6, bump_scale=120, noise=0.18, noise_scale=30),
        "wood": _mat("f_wood", rough=0.8, bump=0.35, bump_scale=160, noise=0.15, noise_scale=20),
        "twine": _mat("f_twine", rough=0.9, noise=0.08, sheen=0.4),
        "wire": _mat("f_wire", rough=0.35, metal=0.8, noise=0.05),
        "cone": _mat("f_cone", rough=0.55, trans=0.35, noise=0.08, sheen=0.2, veins=0.5),
        "tuber": _mat("f_tuber", rough=0.75, bump=0.3, bump_scale=300, noise=0.12, sss=0.1),
        "mud": _mat("f_mud", rough=0.25, noise=0.2, noise_scale=10, spec=0.6),
        "garlic": _mat("f_garlic", rough=0.45, sheen=0.4, sss=0.2, noise=0.05),
        "mushroom": _mat("f_mushroom", rough=0.6, sss=0.2, noise=0.08, bump=0.15, bump_scale=300),
        "morel": _mat("f_morel", rough=0.8, bump=0.8, bump_scale=220, noise=0.15, noise_scale=80),
        "velvet": _mat("f_velvet", rough=0.75, sheen=0.8, trans=0.15, noise=0.08, veins=0.8),
        "fleshy": _mat("f_fleshy", rough=0.4, coat=0.25, sss=0.15, noise=0.08, noise_scale=40),
        "spine": _mat("f_spine", rough=0.5, noise=0.0),
        "cocoon": _mat("f_cocoon", rough=0.85, sheen=0.9, sss=0.35, noise=0.04, bump=0.2, bump_scale=500),
        "moss": _mat("f_moss", rough=0.7, sheen=0.3, trans=0.25, noise=0.15, noise_scale=120),
    }


def _holdout():
    m = bpy.data.materials.get("f_holdout")
    if m is None:
        m = bpy.data.materials.new("f_holdout")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        h = nt.nodes.new("ShaderNodeHoldout")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(h.outputs[0], o.inputs["Surface"])
    return m


def _down(img, ss, zoom):
    """Box-filter the supersampled image down (premultiplied); zoom keeps zoom x the art-scale pixels."""
    f = ss // zoom
    h, w = img.shape[0] // f, img.shape[1] // f
    img = img[:h * f, :w * f]
    a = img[..., 3:4]
    pm = np.concatenate([img[..., :3] * a, a], -1)
    return pm.reshape(h, f, w, f, 4).mean((1, 3))           # premultiplied


def _unpm(pm):
    rgb = np.where(pm[..., 3:4] > 1e-6, pm[..., :3] / np.maximum(pm[..., 3:4], 1e-6), 0)
    return np.concatenate([rgb, pm[..., 3:4]], -1)


def render(scene, mats, crop, cu, cv, samples, ss, tmp, lawn, stage="mature", single=False, zoom=1, batches=None, fruit=None):
    """One image (img, anchor); with `fruit` (Batches of the fruit alone) a dict of three images on one anchor:
    plant (no fruit), fruit (only the fruit the plant leaves in view: the plant drawn as a holdout) and both."""
    t0 = time.time()
    if batches is not None:
        B = batches
    else:
        F = FH.Farm(crop, cu, cv, stage=stage, single=single)
        B = F.build(lawn=lawn)
    st = B.stats()
    lo, hi = B.bounds()
    if fruit is not None and fruit.parts:
        flo, fhi = fruit.bounds()
        lo, hi = np.minimum(lo, flo), np.maximum(hi, fhi)
    else:
        fruit = None
    objs = B.build(mats, prefix=crop)
    fobjs = fruit.build(mats, prefix=crop + "_fr") if fruit is not None else []
    tb = time.time() - t0
    KR.RIG["bounce"].location.z = lo[2] - 0.02
    KR.RIG["ground"].location.z = lo[2] - 0.02
    KR.RIG["ground"].hide_render, KR.RIG["bounce"].hide_render = True, False
    KR.set_mode(scene, "day", [], [])
    win = KR.win_of(KR.corners(lo, hi))
    KR.window(scene, win)
    scene.render.resolution_percentage = 100 * ss
    scene.render.filter_size = 0.75 * ss
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.transmission_bounces = 4
    for ob in fobjs:
        ob.hide_render = True
    img, dt = KR.rnd(scene, tmp, seed=7, tag=crop)
    pics = {"plant": _down(img, ss, zoom)}
    if fobjs:
        for ob in fobjs:
            ob.hide_render = False
        keep = [(ob, list(ob.data.materials)) for ob in objs]
        for ob in objs:
            ob.data.materials.clear()
            ob.data.materials.append(_holdout())
        img2, dt2 = KR.rnd(scene, tmp, seed=7, tag=crop + "_fruit")
        dt += dt2
        pics["fruit"] = _down(img2, ss, zoom)
        pics["mature"] = pics["fruit"] + pics["plant"] * (1 - pics["fruit"][..., 3:4])
    for ob in objs + fobjs:
        me = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
    print(f"  {crop}: {sum(st.values())} faces, build {tb:.1f}s, render {dt:.1f}s", flush=True)
    wz = [v * zoom for v in win]
    if not fobjs:
        return KR.trim(_unpm(pics["plant"]), wz)
    full = pics["mature"]
    r = KR.trim(_unpm(full), wz)
    if r is None:
        return None
    _, anc = r
    x0, y0 = -wz[0] - anc[0], -wz[1] - anc[1]
    h, w = r[0].shape[:2]
    return {k: (_unpm(v)[y0:y0 + h, x0:x0 + w].copy(), anc) for k, v in pics.items()}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = os.path.abspath(argv[0])
    o = dict((a[2:].split("=", 1) + [""])[:2] for a in argv[1:] if a.startswith("--"))
    samples, ss = int(o.get("samples", 64)), int(o.get("ss", 3))
    only = o["only"].split(",") if "only" in o else list(PATCH)
    os.makedirs(out, exist_ok=True)
    scene = KR.setup(samples)
    mats = materials()
    tmp = os.path.join(out, "_tmp.png")
    from PIL import Image
    single = "single" in o
    jobs = []
    for crop in only:
        if single:
            jobs += [(crop, st, f"{crop}_{st}") for st in (o["stage"].split(",") if "stage" in o else FH.Farm.STAGES)]
        else:
            jobs.append((crop, o.get("stage", FIELD_STAGE.get(crop, "mature")), crop))
    for crop, st, name in jobs:
        cu, cv = SINGLE.get(crop, (1, 1)) if single else PATCH[crop]
        zoom = int(o.get("zoom", 1))
        r = render(scene, mats, crop, cu, cv, samples, ss, tmp, 0.0 if "nolawn" in o else (0.45 if single else 0.7), st, single, zoom)
        if r is None:
            print(f"EMPTY {name}")
            continue
        img, anc = r
        Image.fromarray(np.clip(np.round(img * 255), 0, 255).astype(np.uint8), "RGBA").save(os.path.join(out, f"{name}.png"))
        json.dump({"anchor": [float(anc[0]), float(anc[1])], "cells": [cu, cv], "scale": 2.0, "zoom": zoom, "stage": st},
                  open(os.path.join(out, f"{name}.json"), "w"))
        print(f"saved {name}", flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)


if __name__ == "__main__":
    main()
