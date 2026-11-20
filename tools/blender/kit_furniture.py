"""Furniture for the 14.11 kit: one builder per furniture tag in data/settlement/building_types.json.

Every builder makes the piece on the origin cell (-0.5..0.5), its front facing -Y and its back
toward +Y (where a wall would be). kit_render.py turns it for the 4 facings (S, E, N, W = front
toward -Y, +X, +Y, -X). SYMMETRIC pieces get one render. Multi-cell pieces extend toward +X
(and +Y) from the origin cell; CELLS gives their footprint. FIRE pieces get an animated flame
overlay (kit_render 'fire_small' / 'fire_big').
"""
import math
import os
import sys

sys.path.append(os.path.dirname(__file__))
import common as C  # noqa: E402
import kit_common as KC  # noqa: E402
import kit_pieces as K  # noqa: E402
import kit_slum as SL  # noqa: E402

B = K.box
SYMMETRIC = {"barrel", "keg", "sack", "bucket", "cauldron", "hay", "stone_pile", "ore_bin", "crate",
             "quench_tub", "anvil", "chopping_block", "candle_stand", "training_dummy"}
CELLS = {"bed": (1, 2), "sickbed": (1, 2), "bunk": (1, 2), "straw_bed": (1, 2), "table": (2, 1), "pew": (2, 1),
         "bar_counter": (2, 1), "counter": (2, 1), "stall": (2, 1), "couch": (2, 1), "carpet": (1, 2),
         "cart": (2, 1), "workbench": (2, 1), "timber_stack": (2, 1)}
FIRE = {"hearth": "small", "oven": "small", "kiln": "small", "forge": "big", "smelter": "big"}


def mats():
    m = KC.mats()
    b = K.banded
    m.update(
        wood=m["plank_x"], dark=m["frame"],
        cloth_red=b("f_cloth_red", [(0.0, "#5a1a12"), (1.0, "#8e3020")], scale=9.0),
        cloth_blue=b("f_cloth_blue", [(0.0, "#26304a"), (1.0, "#46587a")], scale=9.0),
        linen=b("f_linen", [(0.0, "#a89c80"), (1.0, "#d2c6a8")], scale=9.0),
        straw=b("f_straw", [(0.0, "#7a5a22"), (1.0, "#c09a4a")], scale=30.0),
        gold=C.flat_material("f_gold", "#c8a040", 0.35),
        steel=C.flat_material("f_steel", "#8a9098", 0.3),
        water=C.flat_material("f_water", "#1e2c34", 0.1),
        dye=C.flat_material("f_dye", "#4a2a6a", 0.2),
        hide=b("f_hide", [(0.0, "#6a4424"), (1.0, "#a2703e")], scale=8.0),
        paper=C.flat_material("f_paper", "#d8ccaa", 0.9),
        coal=b("f_coal", [(0.0, "#140e0a"), (1.0, "#3a1c0c")], scale=40.0),
        ember=SL._glow("f_ember"),
        clay=b("f_clay", [(0.0, "#7a3e22"), (1.0, "#a85c34")], scale=12.0),
        meat=b("f_meat", [(0.0, "#6a1a14"), (1.0, "#b04a3a")], scale=14.0),
    )
    return m


def legs(tag, x0, y0, x1, y1, h, m, w=0.06, mat="dark"):
    for x, y in ((x0, y0), (x1 - w, y0), (x0, y1 - w), (x1 - w, y1 - w)):
        B(f"{tag}_leg", x, y, 0, x + w, y + w, h, m[mat])


def table_top(tag, x0, y0, x1, y1, h, m, t=0.06, mat="wood"):
    B(f"{tag}_top", x0, y0, h - t, x1, y1, h, m[mat])
    legs(tag, x0 + 0.04, y0 + 0.04, x1 - 0.04, y1 - 0.04, h - t, m)


def barrel_shape(tag, x, y, h, r, m, mat="wood"):
    o = C.cylinder(r, h, (x, y, h / 2), verts=14)
    o.name = f"{tag}_body"
    o.data.materials.append(m[mat])
    for zz in (0.15, 0.85):
        o2 = C.cylinder(r + 0.012, 0.04, (x, y, h * zz), verts=14)
        o2.name = f"{tag}_hoop"
        o2.data.materials.append(m["iron"])
    return o


def cyl(tag, r, h, x, y, z, mat, verts=12):
    o = C.cylinder(r, h, (x, y, z + h / 2), verts=verts)
    o.name = tag
    o.data.materials.append(mat)
    return o


def bed_frame(tag, m, h=0.4, bunk=False, straw=False, sick=False):
    if straw:
        B(f"{tag}_mat", -0.4, -0.45, 0, 0.4, 1.4, 0.16, m["straw"])
        B(f"{tag}_bl", -0.35, 0.95, 0.16, 0.3, 1.35, 0.22, m["linen"])
        return
    B(f"{tag}_frame", -0.42, -0.45, 0.12, 0.42, 1.45, h - 0.1, m["dark"])
    legs(tag, -0.42, -0.45, 0.42, 1.45, 0.12, m)
    B(f"{tag}_head", -0.42, 1.38, 0, 0.42, 1.45, h + 0.4, m["dark"])
    B(f"{tag}_foot", -0.42, -0.45, 0, 0.42, -0.38, h + 0.15, m["dark"])
    B(f"{tag}_mat", -0.38, -0.38, h - 0.1, 0.38, 1.38, h + 0.04, m["linen"])
    B(f"{tag}_cover", -0.39, -0.38, h - 0.02, 0.39, 0.85, h + 0.07, m["cloth_blue" if sick else "cloth_red"])
    B(f"{tag}_pillow", -0.3, 1.05, h + 0.04, 0.3, 1.32, h + 0.13, m["linen"])
    if bunk:
        z = h + 0.85
        for x in (-0.42, 0.36):
            for y in (-0.45, 1.38):
                B(f"{tag}_post", x, y, 0, x + 0.06, y + 0.07, z + 0.2, m["dark"])
        B(f"{tag}_f2", -0.42, -0.45, z - 0.1, 0.42, 1.45, z, m["dark"])
        B(f"{tag}_m2", -0.38, -0.38, z, 0.38, 1.38, z + 0.1, m["linen"])
        B(f"{tag}_c2", -0.39, -0.38, z + 0.06, 0.39, 0.85, z + 0.12, m["cloth_red"])


def shelf_unit(tag, m, h=1.8, books=False, goods=True):
    B(f"{tag}_back", -0.45, 0.32, 0, 0.45, 0.45, h, m["wood"])
    for x in (-0.45, 0.39):
        B(f"{tag}_side", x, 0.05, 0, x + 0.06, 0.45, h, m["dark"])
    n = 4
    for i in range(n + 1):
        z = 0.05 + i * (h - 0.1) / n
        B(f"{tag}_board", -0.42, 0.05, z, 0.42, 0.42, z + 0.05, m["dark"])
        if i == n:
            break
        x = -0.38
        k = 0
        while x < 0.33:
            w = 0.05 + 0.07 * SL._h(tag, i, k) if books else 0.12 + 0.06 * SL._h(tag, i, k)
            hh = (0.22 + 0.12 * SL._h(tag, i, k, 1)) if books else (0.1 + 0.14 * SL._h(tag, i, k, 1))
            mat = [m["cloth_red"], m["cloth_blue"], m["hide"], m["clay"], m["linen"]][int(SL._h(tag, i, k, 2) * 5) % 5]
            if goods or books:
                B(f"{tag}_it", x, 0.12, z + 0.05, x + w - 0.01, 0.38, z + 0.05 + hh, mat)
            x += w + (0.0 if books else 0.04)
            k += 1


def rack(tag, m, items="weapons"):
    B(f"{tag}_back", -0.45, 0.38, 0.0, 0.45, 0.45, 1.6, m["dark"])
    for z in (0.25, 1.2):
        B(f"{tag}_rail", -0.45, 0.25, z, 0.45, 0.4, z + 0.06, m["wood"])
    for i in range(5):
        x = -0.36 + i * 0.18
        if items == "weapons":
            B(f"{tag}_blade", x - 0.015, 0.3, 0.3, x + 0.015, 0.34, 1.45 if i % 2 else 1.25, m["steel"])
            B(f"{tag}_hilt", x - 0.06, 0.29, 0.3, x + 0.06, 0.35, 0.34, m["dark"])
        else:
            B(f"{tag}_haft", x - 0.02, 0.3, 0.4, x + 0.02, 0.34, 1.3, m["wood"])
            B(f"{tag}_head", x - 0.07, 0.28, 1.15 + 0.08 * (i % 2), x + 0.07, 0.36, 1.3, m["steel" if i % 2 else "iron"])


def _fire_box(tag, m, x0, y0, x1, y1, z0, z1):
    B(f"{tag}_coal", x0, y0, z0, x1, y1, z0 + 0.06, m["coal"])
    B(f"{tag}_ember", x0 + 0.05, y0 + 0.05, z0 + 0.06, x1 - 0.05, y1 - 0.05, z0 + 0.1, m["ember"])


BUILD = {}


def piece(name):
    def deco(fn):
        BUILD[name] = fn
        return fn
    return deco


@piece("altar")
def _(m):
    B("al_base", -0.45, -0.1, 0, 0.45, 0.4, 0.15, m["stone"])
    B("al_top", -0.42, -0.05, 0.15, 0.42, 0.35, 0.95, m["trim"])
    B("al_cloth", -0.43, -0.07, 0.75, 0.43, 0.37, 0.98, m["cloth_red"])
    for x in (-0.3, 0.3):
        cyl("al_candle", 0.03, 0.2, x, 0.15, 0.98, m["linen"])
        B("al_flame", x - 0.015, 0.135, 1.18, x + 0.015, 0.165, 1.24, m["ember"])
    B("al_relic", -0.07, 0.1, 0.98, 0.07, 0.2, 1.2, m["gold"])


@piece("anvil")
def _(m):
    cyl("an_stump", 0.2, 0.45, 0, 0, 0, m["dark"])
    B("an_body", -0.22, -0.09, 0.45, 0.18, 0.09, 0.62, m["iron"])
    B("an_face", -0.26, -0.1, 0.62, 0.22, 0.1, 0.7, m["iron"])
    B("an_horn", 0.22, -0.05, 0.62, 0.34, 0.05, 0.69, m["iron"])


@piece("armour_stand")
def _(m):
    B("as_base", -0.22, -0.15, 0, 0.22, 0.15, 0.06, m["dark"])
    B("as_pole", -0.03, -0.03, 0.06, 0.03, 0.03, 1.5, m["dark"])
    B("as_chest", -0.2, -0.12, 0.85, 0.2, 0.12, 1.35, m["steel"])
    B("as_belt", -0.21, -0.13, 0.85, 0.21, 0.13, 0.92, m["hide"])
    B("as_sh", -0.3, -0.1, 1.25, 0.3, 0.1, 1.38, m["steel"])
    B("as_helm", -0.1, -0.1, 1.42, 0.1, 0.1, 1.62, m["steel"])


@piece("banner")
def _(m):
    B("bn_pole", -0.35, 0.4, 0, -0.31, 0.44, 2.3, m["dark"])
    B("bn_bar", -0.38, 0.38, 2.2, 0.35, 0.44, 2.25, m["dark"])
    K.surface("bn_cloth", lambda fu, fv: (-0.3 + 0.6 * fu, 0.4 - 0.03 * math.sin(fv * 5), 2.2 - 1.3 * fv
                                          - (0.12 * abs(fu - 0.5) * 2 if fv > 0.95 else 0)), 4, 6, 0.02, m["cloths"][0])


@piece("bar_counter")
def _(m):
    B("bc_body", -0.45, -0.1, 0, 1.45, 0.35, 0.95, m["wood"])
    B("bc_top", -0.5, -0.18, 0.95, 1.5, 0.4, 1.02, m["dark"])
    B("bc_kick", -0.45, -0.12, 0, 1.45, -0.08, 0.12, m["dark"])
    for i, x in enumerate((-0.2, 0.4, 1.1)):
        cyl(f"bc_mug{i}", 0.04, 0.1, x, 0.1, 1.02, m["clay"])


@piece("barrel")
def _(m):
    barrel_shape("ba", 0, 0, 0.62, 0.22, m)
    B("ba_lid", -0.18, -0.18, 0.62, 0.18, 0.18, 0.64, m["dark"])


@piece("bed")
def _(m):
    bed_frame("bd", m)


@piece("bench")
def _(m):
    B("be_seat", -0.45, -0.12, 0.38, 0.45, 0.14, 0.45, m["wood"])
    for x in (-0.38, 0.32):
        B("be_leg", x, -0.1, 0, x + 0.06, 0.12, 0.38, m["dark"])


@piece("bookshelf")
def _(m):
    shelf_unit("bk", m, books=True)


@piece("bucket")
def _(m):
    barrel_shape("bu", 0, 0, 0.28, 0.13, m)
    cyl("bu_w", 0.11, 0.02, 0, 0, 0.24, m["water"])


@piece("bunk")
def _(m):
    bed_frame("bk", m, bunk=True)


@piece("candle_stand")
def _(m):
    B("cs_base", -0.12, -0.12, 0, 0.12, 0.12, 0.05, m["iron"])
    B("cs_pole", -0.025, -0.025, 0.05, 0.025, 0.025, 1.3, m["iron"])
    B("cs_dish", -0.1, -0.1, 1.3, 0.1, 0.1, 1.34, m["iron"])
    cyl("cs_candle", 0.035, 0.18, 0, 0, 1.34, m["linen"])
    B("cs_flame", -0.02, -0.02, 1.52, 0.02, 0.02, 1.6, m["ember"])


@piece("carpet")
def _(m):
    B("cp_body", -0.45, -0.4, 0, 0.45, 1.4, 0.02, m["cloth_red"])
    B("cp_border", -0.38, -0.33, 0.02, 0.38, 1.33, 0.025, m["gold"])
    B("cp_in", -0.33, -0.28, 0.025, 0.33, 1.28, 0.03, m["cloth_red"])


@piece("cart")
def _(m):
    B("ct_bed", -0.4, -0.35, 0.45, 1.3, 0.35, 0.55, m["wood"])
    for y in (-0.35, 0.29):
        B("ct_side", -0.4, y, 0.55, 1.3, y + 0.06, 0.8, m["wood"])
    for y in (-0.42, 0.36):
        o = C.cylinder(0.32, 0.06, (0.45, y + 0.03, 0.32), rotation=(math.pi / 2, 0, 0), verts=14)
        o.name = "ct_wheel"
        o.data.materials.append(m["dark"])
    B("ct_shaft", -1.0, -0.05, 0.42, -0.4, 0.05, 0.48, m["dark"])
    for i in range(3):
        SL.sack(f"ct_s{i}", 0.0 + i * 0.35, 0.0, m, s=0.13)
        bpy_lift(f"ct_s{i}_sack", 0.55)


def bpy_lift(name, dz):
    import bpy
    o = bpy.data.objects[name]
    o.location.z += dz


@piece("cauldron")
def _(m):
    o = C.ico(0.26, (0, 0, 0.32), subdiv=2)
    o.name = "cd_pot"
    o.scale = (1.0, 1.0, 0.85)
    o.data.materials.append(m["iron"])
    cyl("cd_soup", 0.2, 0.02, 0, 0, 0.5, m["meat"])
    for a in (0, 120, 240):
        x, y = 0.18 * math.cos(math.radians(a)), 0.18 * math.sin(math.radians(a))
        B("cd_leg", x - 0.03, y - 0.03, 0, x + 0.03, y + 0.03, 0.15, m["iron"])


@piece("cell_bars")
def _(m):
    B("cb_top", -0.5, 0.42, 2.0, 0.5, 0.5, 2.1, m["iron"])
    B("cb_bot", -0.5, 0.42, 0.0, 0.5, 0.5, 0.08, m["iron"])
    for i in range(9):
        x = -0.46 + i * 0.115
        B("cb_bar", x, 0.44, 0.08, x + 0.035, 0.48, 2.0, m["iron"])
    B("cb_mid", -0.5, 0.42, 1.0, 0.5, 0.5, 1.06, m["iron"])


@piece("chair")
def _(m):
    B("ch_seat", -0.2, -0.2, 0.42, 0.2, 0.2, 0.48, m["wood"])
    legs("ch", -0.2, -0.2, 0.2, 0.2, 0.42, m, w=0.05)
    B("ch_back", -0.2, 0.15, 0.48, 0.2, 0.2, 1.0, m["dark"])
    B("ch_rail", -0.2, 0.14, 0.85, 0.2, 0.21, 0.95, m["wood"])


@piece("chest")
def _(m):
    B("cs_body", -0.32, -0.05, 0, 0.32, 0.38, 0.38, m["wood"])
    B("cs_lid", -0.33, -0.06, 0.38, 0.33, 0.39, 0.48, m["dark"])
    for x in (-0.25, 0.2):
        B("cs_band", x, -0.07, 0, x + 0.05, 0.4, 0.49, m["iron"])
    B("cs_lock", -0.04, -0.08, 0.3, 0.04, -0.05, 0.4, m["gold"])


@piece("chopping_block")
def _(m):
    cyl("cb_block", 0.25, 0.5, 0, 0, 0, m["wood"], verts=14)
    SL.strut("cb_axe", (0.05, 0.0, 0.5), (0.3, 0.05, 0.85), m["dark"], w=0.025)
    B("cb_head", 0.0, -0.02, 0.47, 0.12, 0.02, 0.58, m["steel"])


@piece("couch")
def _(m):
    B("co_base", -0.45, -0.25, 0.1, 1.45, 0.35, 0.42, m["cloth_red"])
    B("co_back", -0.45, 0.2, 0.42, 1.45, 0.38, 0.85, m["cloth_red"])
    for x in (-0.45, 1.33):
        B("co_arm", x, -0.25, 0.42, x + 0.12, 0.35, 0.62, m["cloth_red"])
    legs("co", -0.45, -0.25, 1.45, 0.35, 0.1, m)
    for x in (-0.2, 0.5):
        B("co_cush", x, -0.2, 0.42, x + 0.6, 0.2, 0.5, m["linen"])


@piece("counter")
def _(m):
    B("cn_body", -0.45, -0.05, 0, 1.45, 0.35, 0.9, m["wood"])
    B("cn_top", -0.48, -0.1, 0.9, 1.48, 0.38, 0.96, m["dark"])
    for x in (-0.45, 0.48, 1.4):
        B("cn_post", x, -0.07, 0, x + 0.06, -0.03, 0.9, m["dark"])
    KC.SL.crate("cn_c", 1.1, 0.15, 0.2, m, z=0.96)
    B("cn_book", -0.2, 0.0, 0.96, 0.15, 0.25, 1.0, m["paper"])


@piece("crate")
def _(m):
    SL.crate("cr", 0, 0, 0.42, m)


@piece("desk")
def _(m):
    table_top("dk", -0.45, -0.1, 0.45, 0.45, 0.78, m, mat="dark")
    B("dk_drw", -0.42, -0.08, 0.5, -0.05, 0.42, 0.72, m["wood"])
    B("dk_paper", 0.0, 0.05, 0.78, 0.3, 0.3, 0.8, m["paper"])
    cyl("dk_ink", 0.03, 0.06, -0.25, 0.3, 0.78, m["iron"])
    B("dk_quill", -0.24, 0.29, 0.84, -0.23, 0.31, 0.98, m["linen"])


@piece("drying_rack")
def _(m):
    for x in (-0.4, 0.34):
        B("dr_post", x, 0.0, 0, x + 0.06, 0.06, 1.5, m["dark"])
    for z in (0.9, 1.4):
        B("dr_bar", -0.42, 0.0, z, 0.42, 0.06, z + 0.04, m["dark"])
    for i, x in enumerate((-0.3, -0.05, 0.2)):
        K.surface(f"dr_c{i}", lambda fu, fv, x=x: (x + 0.18 * fu, 0.07, 1.4 - 0.6 * fv), 2, 3, 0.012,
                  m["cloths"][i % 3])


@piece("dye_vat")
def _(m):
    barrel_shape("dv", 0, 0, 0.6, 0.36, m, mat="dark")
    cyl("dv_dye", 0.32, 0.02, 0, 0, 0.56, m["dye"])
    SL.strut("dv_stick", (0.1, 0.0, 0.5), (0.3, 0.15, 1.1), m["wood"], w=0.02)


@piece("fish_tub")
def _(m):
    B("ft_tub", -0.4, -0.3, 0, 0.4, 0.3, 0.4, m["wood"])
    B("ft_w", -0.36, -0.26, 0.3, 0.36, 0.26, 0.36, m["water"])
    for i in range(4):
        x = -0.28 + i * 0.16
        B(f"ft_fish{i}", x, -0.06 + 0.08 * (i % 2), 0.36, x + 0.13, 0.0 + 0.08 * (i % 2), 0.4, m["steel"])


@piece("forge")
def _(m):
    B("fg_base", -0.48, -0.2, 0, 0.48, 0.48, 0.75, m["stone"])
    _fire_box("fg", m, -0.32, -0.08, 0.32, 0.38, 0.75, 0.85)
    B("fg_hood", -0.48, 0.1, 1.6, 0.48, 0.48, 1.9, m["stone"])
    B("fg_flue", -0.2, 0.25, 1.9, 0.2, 0.48, 2.6, m["stone"])
    B("fg_bell", 0.48, 0.1, 0.4, 0.75, 0.42, 0.7, m["hide"])


@piece("hay")
def _(m):
    B("hy_bale", -0.38, -0.25, 0, 0.38, 0.25, 0.38, m["straw"])
    for x in (-0.2, 0.15):
        B("hy_tie", x, -0.26, 0, x + 0.03, 0.26, 0.39, m["dark"])


@piece("hearth")
def _(m):
    B("hh_base", -0.5, 0.0, 0, 0.5, 0.48, 0.2, m["stone"])
    for x in (-0.5, 0.3):
        B("hh_jamb", x, 0.0, 0.2, x + 0.2, 0.48, 1.2, m["stone"])
    B("hh_lintel", -0.55, -0.05, 1.2, 0.55, 0.48, 1.42, m["trim"])
    B("hh_back", -0.3, 0.38, 0.2, 0.3, 0.48, 1.2, m["coal"])
    _fire_box("hh", m, -0.25, 0.08, 0.25, 0.36, 0.2, 0.3)
    B("hh_flue", -0.4, 0.15, 1.42, 0.4, 0.48, 2.3, m["stone"])


@piece("keg")
def _(m):
    o = C.cylinder(0.18, 0.5, (0, 0, 0.32), rotation=(0, math.pi / 2, 0), verts=14)
    o.name = "kg_body"
    o.data.materials.append(m["wood"])
    for x in (-0.15, 0.15):
        B("kg_cradle", x - 0.04, -0.18, 0, x + 0.04, 0.18, 0.15, m["dark"])
    B("kg_tap", 0.25, -0.02, 0.24, 0.32, 0.02, 0.3, m["gold"])


@piece("kiln")
def _(m):
    o = C.cylinder(0.42, 1.1, (0, 0.05, 0.55), verts=16)
    o.name = "kl_body"
    o.data.materials.append(m["clay"])
    o2 = C.cone(0.42, 0.15, 0.5, (0, 0.05, 1.35))
    o2.name = "kl_top"
    o2.data.materials.append(m["clay"])
    B("kl_mouth", -0.15, -0.4, 0.1, 0.15, -0.3, 0.45, m["coal"])
    _fire_box("kl", m, -0.12, -0.42, 0.12, -0.36, 0.1, 0.15)


@piece("loom")
def _(m):
    for x in (-0.45, 0.39):
        B("lm_side", x, -0.3, 0, x + 0.06, 0.3, 1.5, m["dark"])
    for z in (0.3, 1.45):
        B("lm_beam", -0.45, -0.05, z, 0.45, 0.05, z + 0.06, m["wood"])
    K.surface("lm_warp", lambda fu, fv: (-0.38 + 0.76 * fu, 0.0, 0.36 + 1.08 * fv), 4, 4, 0.01, m["cloths"][1])
    B("lm_bench", -0.3, -0.55, 0.38, 0.3, -0.35, 0.44, m["wood"])


@piece("meat_hook")
def _(m):
    B("mh_bar", -0.45, 0.3, 1.85, 0.45, 0.36, 1.9, m["iron"])
    for x in (-0.45, 0.39):
        B("mh_post", x, 0.3, 0, x + 0.06, 0.36, 1.9, m["dark"])
    for i, x in enumerate((-0.25, 0.05, 0.28)):
        B(f"mh_hook{i}", x - 0.01, 0.32, 1.6, x + 0.01, 0.34, 1.85, m["iron"])
        B(f"mh_meat{i}", x - 0.08, 0.27, 1.05 + 0.1 * (i % 2), x + 0.08, 0.39, 1.6, m["meat"])


@piece("mirror")
def _(m):
    B("mr_frame", -0.25, 0.4, 0.4, 0.25, 0.47, 1.8, m["gold"])
    B("mr_glass", -0.19, 0.39, 0.48, 0.19, 0.41, 1.72, m["steel"])
    B("mr_foot", -0.28, 0.3, 0, 0.28, 0.48, 0.4, m["dark"])


@piece("ore_bin")
def _(m):
    B("ob_box", -0.4, -0.35, 0, 0.4, 0.35, 0.45, m["dark"])
    for i in range(12):
        x = -0.32 + (i % 4) * 0.16
        y = -0.26 + (i // 4) * 0.17
        B(f"ob_ore{i}", x, y, 0.4, x + 0.13, y + 0.13, 0.48 + 0.06 * SL._h("ore", i), m["stone"] if i % 3 else m["iron"])


@piece("oven")
def _(m):
    B("ov_base", -0.48, -0.3, 0, 0.48, 0.48, 0.6, m["stone"])
    o = C.ico(0.48, (0, 0.1, 0.6), subdiv=2)
    o.name = "ov_dome"
    o.scale = (1.0, 0.85, 0.85)
    o.data.materials.append(m["clay"])
    B("ov_mouth", -0.16, -0.36, 0.62, 0.16, -0.25, 0.9, m["coal"])
    _fire_box("ov", m, -0.13, -0.38, 0.13, -0.3, 0.62, 0.67)
    B("ov_peel", 0.3, -0.45, 0.0, 0.34, -0.41, 1.2, m["wood"])


@piece("pew")
def _(m):
    B("pw_seat", -0.45, -0.2, 0.42, 1.45, 0.15, 0.48, m["wood"])
    B("pw_back", -0.45, 0.12, 0.48, 1.45, 0.2, 0.95, m["dark"])
    for x in (-0.45, 0.45, 1.39):
        B("pw_end", x, -0.2, 0, x + 0.06, 0.2, 0.95, m["dark"])


@piece("potters_wheel")
def _(m):
    cyl("pt_kick", 0.3, 0.06, 0, 0, 0.05, m["dark"], verts=14)
    B("pt_shaft", -0.03, -0.03, 0.11, 0.03, 0.03, 0.62, m["dark"])
    cyl("pt_head", 0.2, 0.05, 0, 0, 0.62, m["wood"], verts=14)
    o = C.ico(0.11, (0, 0, 0.75), subdiv=2)
    o.name = "pt_pot"
    o.data.materials.append(m["clay"])
    B("pt_seat", -0.15, 0.3, 0.35, 0.15, 0.48, 0.42, m["wood"])


@piece("privy_seat")
def _(m):
    B("pv_box", -0.4, 0.0, 0, 0.4, 0.48, 0.45, m["wood"])
    B("pv_hole", -0.12, 0.12, 0.45, 0.12, 0.32, 0.46, m["coal"])
    B("pv_back", -0.4, 0.42, 0.45, 0.4, 0.48, 0.9, m["dark"])


@piece("quench_tub")
def _(m):
    barrel_shape("qt", 0, 0, 0.42, 0.3, m, mat="dark")
    cyl("qt_w", 0.27, 0.02, 0, 0, 0.38, m["water"])
    B("qt_tongs", -0.05, -0.02, 0.4, 0.25, 0.02, 0.43, m["iron"])


@piece("ring")
def _(m):
    """Fighting-pit ring: posts and ropes along the cell's back edge."""
    for x in (-0.48, 0.42):
        B("rg_post", x, 0.38, 0, x + 0.08, 0.46, 1.1, m["dark"])
    for z in (0.45, 0.8):
        B("rg_rope", -0.45, 0.41, z, 0.45, 0.43, z + 0.03, m["linen"])


@piece("sack")
def _(m):
    SL.sack("sk", 0, 0, m, s=0.2)


@piece("saddle_rack")
def _(m):
    B("sr_wall", -0.4, 0.4, 0.4, 0.4, 0.46, 0.5, m["dark"])
    B("sr_beam", -0.08, -0.2, 0.85, 0.08, 0.46, 0.95, m["wood"])
    B("sr_leg", -0.06, 0.3, 0, 0.06, 0.42, 0.85, m["dark"])
    B("sr_saddle", -0.25, -0.18, 0.92, 0.25, 0.3, 1.1, m["hide"])
    B("sr_flap", -0.27, -0.1, 0.65, -0.22, 0.22, 0.95, m["hide"])
    B("sr_flap2", 0.22, -0.1, 0.65, 0.27, 0.22, 0.95, m["hide"])


@piece("scales")
def _(m):
    table_top("sc", -0.35, -0.25, 0.35, 0.3, 0.75, m)
    B("sc_post", -0.02, 0.0, 0.75, 0.02, 0.04, 1.15, m["gold"])
    B("sc_beam", -0.25, 0.0, 1.12, 0.25, 0.04, 1.15, m["gold"])
    for x in (-0.22, 0.22):
        cyl("sc_pan", 0.08, 0.02, x, 0.02, 0.88, m["gold"])
        B("sc_str", x - 0.005, 0.015, 0.9, x + 0.005, 0.025, 1.12, m["gold"])


@piece("shelf")
def _(m):
    shelf_unit("sh", m, h=1.6)


@piece("sickbed")
def _(m):
    bed_frame("sb", m, sick=True)
    B("sb_bowl", 0.45, 1.0, 0, 0.45 + 0.01, 1.01, 0.01, m["linen"])


@piece("smelter")
def _(m):
    B("sm_base", -0.48, -0.4, 0, 0.48, 0.48, 0.5, m["stone"])
    o = C.cone(0.45, 0.25, 1.6, (0, 0.05, 1.3))
    o.name = "sm_stack"
    o.data.materials.append(m["stone"])
    B("sm_mouth", -0.15, -0.42, 0.2, 0.15, -0.3, 0.48, m["coal"])
    _fire_box("sm", m, -0.12, -0.44, 0.12, -0.36, 0.2, 0.26)
    B("sm_spout", -0.05, -0.62, 0.45, 0.05, -0.4, 0.52, m["iron"])


@piece("spinning_wheel")
def _(m):
    o = C.cylinder(0.3, 0.04, (0.1, 0.0, 0.55), rotation=(0, math.pi / 2, 0), verts=16)
    o.name = "sw_wheel"
    o.data.materials.append(m["wood"])
    B("sw_bench", -0.35, -0.12, 0.25, 0.35, 0.12, 0.32, m["dark"])
    legs("sw", -0.33, -0.12, 0.33, 0.12, 0.25, m, w=0.04)
    B("sw_dist", -0.3, -0.03, 0.32, -0.26, 0.03, 0.85, m["dark"])
    B("sw_wool", -0.33, -0.05, 0.75, -0.23, 0.05, 0.9, m["linen"])


@piece("stall")
def _(m):
    B("st_ctr", -0.45, -0.3, 0, 1.45, 0.2, 0.8, m["wood"])
    B("st_top", -0.48, -0.35, 0.8, 1.48, 0.25, 0.86, m["dark"])
    for i in range(5):
        x = -0.35 + i * 0.38
        B(f"st_g{i}", x, -0.25, 0.86, x + 0.25, 0.15, 0.95 + 0.06 * (i % 2),
          [m["meat"], m["linen"], m["clay"], m["steel"], m["straw"]][i])


@piece("stone_pile")
def _(m):
    for i in range(9):
        x = -0.32 + (i % 3) * 0.22 + 0.05 * SL._h("sp", i)
        y = -0.3 + (i // 3) * 0.22
        z = 0.0 if i < 6 else 0.2
        B(f"sp{i}", x, y, z, x + 0.2, y + 0.18, z + 0.18 + 0.05 * SL._h("sp", i, 1), m["stone"])


@piece("straw_bed")
def _(m):
    bed_frame("sw", m, straw=True)


@piece("strongbox")
def _(m):
    B("sb_body", -0.25, 0.0, 0, 0.25, 0.4, 0.35, m["iron"])
    for x in (-0.2, 0.15):
        B("sb_band", x, -0.02, 0, x + 0.05, 0.42, 0.37, m["dark"])
    B("sb_lock", -0.05, -0.03, 0.15, 0.05, 0.0, 0.28, m["gold"])


@piece("table")
def _(m):
    table_top("tb", -0.45, -0.35, 1.45, 0.35, 0.78, m)
    for i, x in enumerate((-0.2, 0.5, 1.1)):
        cyl(f"tb_bowl{i}", 0.07, 0.04, x, 0.0, 0.78, m["clay"])
    B("tb_bread", 0.15, -0.1, 0.78, 0.3, 0.1, 0.84, m["straw"])


@piece("tanning_vat")
def _(m):
    B("tv_vat", -0.45, -0.4, 0, 0.45, 0.4, 0.55, m["stone"])
    B("tv_liq", -0.38, -0.33, 0.45, 0.38, 0.33, 0.5, m["clay"])
    K.surface("tv_hide", lambda fu, fv: (-0.35 + 0.7 * fu, -0.38, 0.55 - 0.45 * fv), 3, 3, 0.012, m["cloths"][1])


@piece("target")
def _(m):
    o = C.cylinder(0.42, 0.12, (0, 0.3, 0.75), rotation=(math.pi / 2, 0, 0), verts=18)
    o.name = "tg_straw"
    o.data.materials.append(m["straw"])
    o = C.cylinder(0.25, 0.02, (0, 0.235, 0.75), rotation=(math.pi / 2, 0, 0), verts=16)
    o.name = "tg_ring"
    o.data.materials.append(m["cloth_red"])
    o = C.cylinder(0.08, 0.03, (0, 0.225, 0.75), rotation=(math.pi / 2, 0, 0), verts=12)
    o.name = "tg_eye"
    o.data.materials.append(m["linen"])
    SL.strut("tg_leg1", (-0.25, 0.5, 0), (-0.1, 0.38, 0.9), m["dark"], w=0.03)
    SL.strut("tg_leg2", (0.25, 0.5, 0), (0.1, 0.38, 0.9), m["dark"], w=0.03)


@piece("throne")
def _(m):
    B("th_dais", -0.5, -0.5, 0, 0.5, 0.5, 0.15, m["trim"])
    B("th_seat", -0.32, -0.2, 0.15, 0.32, 0.3, 0.6, m["gold"])
    B("th_cush", -0.28, -0.18, 0.6, 0.28, 0.25, 0.68, m["cloth_red"])
    B("th_back", -0.32, 0.25, 0.6, 0.32, 0.4, 1.9, m["gold"])
    B("th_backc", -0.24, 0.23, 0.75, 0.24, 0.26, 1.7, m["cloth_red"])
    for x in (-0.36, 0.26):
        B("th_arm", x, -0.2, 0.6, x + 0.1, 0.3, 0.9, m["gold"])
    for x in (-0.34, 0.24):
        B("th_spire", x, 0.28, 1.9, x + 0.1, 0.38, 2.15, m["gold"])


@piece("timber_stack")
def _(m):
    for k in range(3):
        for i in range(4 - k):
            y = -0.3 + i * 0.17 + k * 0.085
            o = C.cylinder(0.08, 1.8, (0.5, y, 0.08 + k * 0.15), rotation=(0, math.pi / 2, 0), verts=10)
            o.name = f"ts{k}{i}"
            o.data.materials.append(m["wood"])


@piece("tool_rack")
def _(m):
    rack("tr", m, items="tools")


@piece("training_dummy")
def _(m):
    B("td_post", -0.04, -0.04, 0, 0.04, 0.04, 1.2, m["dark"])
    o = C.ico(0.2, (0, 0, 1.0), subdiv=2)
    o.name = "td_body"
    o.scale = (1.0, 0.8, 1.6)
    o.data.materials.append(m["straw"])
    o = C.ico(0.12, (0, 0, 1.48), subdiv=2)
    o.name = "td_head"
    o.data.materials.append(m["linen"])
    B("td_arm", -0.38, -0.04, 1.15, 0.38, 0.04, 1.22, m["dark"])
    B("td_base", -0.2, -0.2, 0, 0.2, 0.2, 0.08, m["dark"])


@piece("trough")
def _(m):
    B("tr_body", -0.45, -0.22, 0.05, 0.45, 0.22, 0.45, m["wood"])
    B("tr_w", -0.4, -0.17, 0.3, 0.4, 0.17, 0.4, m["water"])
    for x in (-0.4, 0.34):
        B("tr_leg", x, -0.24, 0, x + 0.06, 0.24, 0.1, m["dark"])


@piece("wardrobe")
def _(m):
    B("wd_body", -0.42, 0.0, 0.05, 0.42, 0.45, 1.95, m["wood"])
    B("wd_crown", -0.46, -0.04, 1.95, 0.46, 0.48, 2.05, m["dark"])
    B("wd_split", -0.015, -0.02, 0.1, 0.015, 0.0, 1.9, m["dark"])
    for x in (-0.08, 0.04):
        B("wd_knob", x, -0.04, 1.0, x + 0.04, -0.01, 1.06, m["gold"])
    B("wd_base", -0.44, -0.02, 0, 0.44, 0.46, 0.08, m["dark"])


@piece("weapon_rack")
def _(m):
    rack("wr", m, items="weapons")


@piece("workbench")
def _(m):
    table_top("wb", -0.45, -0.3, 1.45, 0.35, 0.85, m, t=0.1, mat="dark")
    B("wb_shelf", -0.4, -0.25, 0.2, 1.4, 0.3, 0.25, m["wood"])
    B("wb_vice", 1.2, -0.32, 0.85, 1.38, -0.18, 1.0, m["iron"])
    B("wb_plank", -0.2, -0.1, 0.85, 0.6, 0.12, 0.9, m["wood"])
    B("wb_saw", 0.8, 0.05, 0.85, 1.1, 0.15, 0.87, m["steel"])
