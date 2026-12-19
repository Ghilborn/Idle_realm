"""Kit v4 surface shader (docs/art/building_kit_v4.md): one Cycles material for every 3D kit piece. Each face carries
its colour and the frame of the solid it belongs to, so wood grain runs along every board and beam, stone and brick
get pits, rounded wear and grain, plaster a fine stucco relief, marble its veins, iron a dull metal sheen and glass a
sky reflection, without any image textures.

Face attributes (FLOAT_COLOR, set by kit4_solid.to_mesh):
    Col  linear albedo
    Fo   solid origin (rgb) + per-solid random (a)
    Fu   solid long axis / grain direction (rgb) + material kind (a)
    Fv   solid second axis (rgb)
    Em   emission colour (lit window panes, the glow pass)

Kinds: 0 plain, 1 wood, 2 stone, 3 plaster, 4 metal, 5 glass, 6 marble, 7 brick, 8 straw, 9 cloth.
"""
import bpy

K_PLAIN, K_WOOD, K_STONE, K_PLASTER, K_METAL, K_GLASS, K_MARBLE, K_BRICK, K_STRAW, K_CLOTH = range(10)


class NB:
    """Tiny node-building helper."""

    def __init__(self, nt):
        self.nt = nt
        self.x = 0

    def n(self, kind, **kw):
        node = self.nt.nodes.new(kind)
        node.location = (self.x, 0)
        self.x += 60
        for k, v in kw.items():
            if k.startswith("i_"):
                key = k[2:].replace("_", " ")
                node.inputs[key].default_value = v
            else:
                setattr(node, k, v)
        return node

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        m = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.link(v, m.inputs[i])
        return m.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        m = self.n("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (tuple, list)):
                m.inputs[i].default_value = v
            else:
                self.link(v, m.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                m.inputs["Scale"].default_value = scale
            else:
                self.link(scale, m.inputs["Scale"])
        return m.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else m.outputs["Vector"]

    def mix(self, fac, a, b, blend="MIX"):
        m = self.n("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        for key, v in (("Factor", fac), ("A", a), ("B", b)):
            if isinstance(v, (int, float)):
                m.inputs[key].default_value = v
            elif isinstance(v, tuple):
                m.inputs[key].default_value = v
            else:
                self.link(v, m.inputs[key])
        return m.outputs["Result"]

    def mixf(self, fac, a, b):
        m = self.n("ShaderNodeMix", data_type="FLOAT")
        for key, v in (("Factor", fac), ("A", a), ("B", b)):
            if isinstance(v, (int, float)):
                m.inputs[key].default_value = v
            else:
                self.link(v, m.inputs[key])
        return m.outputs["Result"]

    def maprange(self, v, a, b, c, d, clamp=True):
        m = self.n("ShaderNodeMapRange", clamp=clamp)
        m.inputs["From Min"].default_value = a
        m.inputs["From Max"].default_value = b
        m.inputs["To Min"].default_value = c
        m.inputs["To Max"].default_value = d
        self.link(v, m.inputs["Value"])
        return m.outputs["Result"]

    def attr(self, name):
        a = self.n("ShaderNodeAttribute", attribute_name=name)
        return a

    def is_kind(self, kind_val, k):
        """1 where kind == k."""
        d = self.math("SUBTRACT", kind_val, float(k))
        d = self.math("ABSOLUTE", d)
        return self.math("LESS_THAN", d, 0.5)


def make(name="kit4", emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(nd)
    out = nt.nodes["Material Output"]
    B = NB(nt)
    bsdf = B.n("ShaderNodeBsdfPrincipled")
    col = B.attr("Col").outputs["Color"]
    fo = B.attr("Fo")
    fu = B.attr("Fu")
    fv = B.attr("Fv")
    kind = fu.outputs["Alpha"]
    rnd = fo.outputs["Alpha"]
    geo = B.n("ShaderNodeNewGeometry")
    P = geo.outputs["Position"]
    rel = B.vmath("SUBTRACT", P, fo.outputs["Vector"])
    u = B.vmath("NORMALIZE", fu.outputs["Vector"])
    v = B.vmath("NORMALIZE", fv.outputs["Vector"])
    w = B.vmath("CROSS_PRODUCT", u, v)
    lu = B.vmath("DOT_PRODUCT", rel, u)
    lv = B.vmath("DOT_PRODUCT", rel, v)
    lw = B.vmath("DOT_PRODUCT", rel, w)
    roff = B.math("MULTIPLY", rnd, 37.0)
    comb = B.n("ShaderNodeCombineXYZ")
    B.link(B.math("ADD", lu, roff), comb.inputs["X"])
    B.link(lv, comb.inputs["Y"])
    B.link(lw, comb.inputs["Z"])
    L = comb.outputs["Vector"]                           # local coordinates (+ a random shift per solid)

    # ---- wood: tree rings round the long axis, stretched, with fine pores ------------------------------------------
    wn = B.n("ShaderNodeTexNoise", i_Scale=3.0, i_Detail=4.0)
    B.link(B.vmath("MULTIPLY", L, (0.6, 4.0, 4.0)), wn.inputs["Vector"])
    wpos = B.vmath("ADD", L, B.vmath("SCALE", wn.outputs["Color"], scale=0.035))
    wave = B.n("ShaderNodeTexWave", wave_type="RINGS", rings_direction="X", i_Scale=6.0, i_Distortion=2.5,
               i_Detail=3.0, i_Detail_Scale=1.5)
    B.link(B.vmath("ADD", wpos, (0.0, 0.31, 0.17)), wave.inputs["Vector"])
    ring = B.maprange(wave.outputs["Fac"], 0.15, 0.95, 0.0, 1.0)
    pore = B.n("ShaderNodeTexNoise", i_Scale=260.0, i_Detail=1.0)
    B.link(B.vmath("MULTIPLY", L, (0.08, 1.0, 1.0)), pore.inputs["Vector"])
    wood_dark = B.math("MULTIPLY", ring, 0.38)
    wood_dark = B.math("ADD", wood_dark, B.math("MULTIPLY", pore.outputs["Fac"], 0.22))
    wood_f = B.maprange(wood_dark, 0.0, 0.6, 1.18, 0.66)
    wood_bump = B.math("ADD", B.math("MULTIPLY", ring, 0.6), B.math("MULTIPLY", pore.outputs["Fac"], 0.4))

    # ---- stone: mottling, fine grain, pits ------------------------------------------------------------------------
    sn1 = B.n("ShaderNodeTexNoise", i_Scale=7.0, i_Detail=6.0, i_Roughness=0.6)
    B.link(L, sn1.inputs["Vector"])
    sn2 = B.n("ShaderNodeTexNoise", i_Scale=90.0, i_Detail=3.0)
    B.link(L, sn2.inputs["Vector"])
    vor = B.n("ShaderNodeTexVoronoi", feature="F1", i_Scale=55.0)
    B.link(L, vor.inputs["Vector"])
    pit = B.maprange(vor.outputs["Distance"], 0.0, 0.18, 1.0, 0.0)
    stone_f = B.math("ADD", B.maprange(sn1.outputs["Fac"], 0.3, 0.7, 0.80, 1.16),
                     B.math("MULTIPLY", B.math("SUBTRACT", sn2.outputs["Fac"], 0.5), 0.22))
    stone_f = B.math("SUBTRACT", stone_f, B.math("MULTIPLY", pit, 0.16))
    stone_bump = B.math("ADD", B.math("MULTIPLY", sn2.outputs["Fac"], 0.5), B.math("MULTIPLY", pit, -0.7))
    stone_bump = B.math("ADD", stone_bump, B.math("MULTIPLY", sn1.outputs["Fac"], 0.6))

    # ---- brick: porous, burnt patches -----------------------------------------------------------------------------
    bn = B.n("ShaderNodeTexNoise", i_Scale=140.0, i_Detail=2.0)
    B.link(L, bn.inputs["Vector"])
    bp = B.n("ShaderNodeTexNoise", i_Scale=11.0, i_Detail=2.0)
    B.link(L, bp.inputs["Vector"])
    brick_f = B.math("ADD", B.maprange(bp.outputs["Fac"], 0.35, 0.65, 0.82, 1.12),
                     B.math("MULTIPLY", B.math("SUBTRACT", bn.outputs["Fac"], 0.5), 0.3))
    # dents and chipped hollows: a few soft pits per brick face (cells of a coarse voronoi, about half of them)
    dv = B.n("ShaderNodeTexVoronoi", feature="F1", i_Scale=24.0, i_Randomness=1.0)
    B.link(B.vmath("MULTIPLY", L, (1.0, 1.6, 1.0)), dv.inputs["Vector"])
    dsel = B.maprange(dv.outputs["Color"], 0.45, 0.55, 0.0, 1.0)
    dent = B.math("MULTIPLY", B.maprange(dv.outputs["Distance"], 0.05, 0.32, 1.0, 0.0), dsel)
    brick_f = B.math("SUBTRACT", brick_f, B.math("MULTIPLY", dent, 0.14))
    brick_bump = B.math("ADD", bn.outputs["Fac"], B.math("MULTIPLY", pit, -0.5))
    brick_bump = B.math("ADD", brick_bump, B.math("MULTIPLY", dent, -1.6))

    # ---- plaster / stucco: fine trowel relief ---------------------------------------------------------------------
    pn = B.n("ShaderNodeTexNoise", i_Scale=45.0, i_Detail=8.0, i_Roughness=0.7)
    B.link(P, pn.inputs["Vector"])
    pl2 = B.n("ShaderNodeTexNoise", i_Scale=4.0, i_Detail=3.0)
    B.link(P, pl2.inputs["Vector"])
    plaster_f = B.math("ADD", B.maprange(pl2.outputs["Fac"], 0.35, 0.65, 0.93, 1.05),
                       B.math("MULTIPLY", B.math("SUBTRACT", pn.outputs["Fac"], 0.5), 0.12))
    plaster_bump = pn.outputs["Fac"]

    # ---- marble: veins --------------------------------------------------------------------------------------------
    mn = B.n("ShaderNodeTexNoise", i_Scale=2.2, i_Detail=8.0, i_Roughness=0.62, i_Distortion=1.5)
    B.link(L, mn.inputs["Vector"])
    vein = B.math("ABSOLUTE", B.math("SUBTRACT", mn.outputs["Fac"], 0.5))
    vein = B.maprange(vein, 0.0, 0.014, 1.0, 0.0)
    marble_f = B.math("SUBTRACT", B.maprange(sn1.outputs["Fac"], 0.3, 0.7, 0.96, 1.04), B.math("MULTIPLY", vein, 0.2))

    # ---- straw: fibres along u ------------------------------------------------------------------------------------
    sf = B.n("ShaderNodeTexNoise", i_Scale=180.0, i_Detail=2.0)
    B.link(B.vmath("MULTIPLY", L, (0.05, 1.0, 1.0)), sf.inputs["Vector"])
    straw_f = B.maprange(sf.outputs["Fac"], 0.3, 0.7, 0.72, 1.2)

    # ---- choose by kind -------------------------------------------------------------------------------------------
    kw_ = B.is_kind(kind, K_WOOD)
    ks_ = B.is_kind(kind, K_STONE)
    kp_ = B.is_kind(kind, K_PLASTER)
    km_ = B.is_kind(kind, K_METAL)
    kg_ = B.is_kind(kind, K_GLASS)
    kmb = B.is_kind(kind, K_MARBLE)
    kb_ = B.is_kind(kind, K_BRICK)
    kst = B.is_kind(kind, K_STRAW)
    f = 1.0
    f = B.mixf(kw_, f, wood_f)
    f = B.mixf(ks_, f, stone_f)
    f = B.mixf(kp_, f, plaster_f)
    f = B.mixf(kmb, f, marble_f)
    f = B.mixf(kb_, f, brick_f)
    f = B.mixf(kst, f, straw_f)
    f = B.mixf(km_, f, B.maprange(sn1.outputs["Fac"], 0.3, 0.7, 0.85, 1.12))
    base = B.mix(1.0, col, f, blend="MULTIPLY")
    # crevices darken (AO of the real geometry: mortar joints, gaps between boards, under sills)
    ao = B.n("ShaderNodeAmbientOcclusion", samples=8, i_Distance=0.06)
    ao.inputs["Color"].default_value = (1, 1, 1, 1)
    aof = B.maprange(ao.outputs["AO"], 0.0, 1.0, 0.62, 1.0)
    base = B.mix(1.0, base, aof, blend="MULTIPLY")
    # (no Bevel shader node: at a piece's cut it rounds the cut face in as if it were a worn edge, a light seam on
    # every cell edge; the geometry's own bevels give the worn edges)
    B.link(base, bsdf.inputs["Base Color"])
    # bump: one height from the kind's pattern, on the bevelled normal
    h = B.mixf(kw_, 0.0, wood_bump)
    h = B.mixf(ks_, h, stone_bump)
    h = B.mixf(kp_, h, plaster_bump)
    h = B.mixf(kb_, h, brick_bump)
    h = B.mixf(kst, h, sf.outputs["Fac"])
    strength = B.mixf(kw_, 0.0, 0.25)
    strength = B.mixf(ks_, strength, 0.55)
    strength = B.mixf(kp_, strength, 0.35)
    strength = B.mixf(kb_, strength, 0.6)
    strength = B.mixf(kst, strength, 0.5)
    bump = B.n("ShaderNodeBump", i_Distance=0.004)
    B.link(strength, bump.inputs["Strength"])
    B.link(h, bump.inputs["Height"])
    B.link(geo.outputs["Normal"], bump.inputs["Normal"])
    B.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # roughness / metal / gloss
    rough = B.mixf(kw_, 0.82, 0.7)
    rough = B.mixf(km_, rough, 0.45)
    rough = B.mixf(kg_, rough, 0.06)
    rough = B.mixf(kmb, rough, 0.32)
    rough = B.mixf(kp_, rough, 0.95)
    B.link(rough, bsdf.inputs["Roughness"])
    B.link(B.math("MULTIPLY", km_, 0.85), bsdf.inputs["Metallic"])
    spec = B.mixf(kg_, 0.3, 1.0)
    spec = B.mixf(kmb, spec, 0.6)
    B.link(spec, bsdf.inputs["Specular IOR Level"])
    if emission > 0:
        B.link(B.attr("Em").outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission
    # cut faces (Fv alpha 1, set by kit4_solid.clip) are held out: transparent in the piece's picture
    hold = B.n("ShaderNodeHoldout")
    mixs = B.n("ShaderNodeMixShader")
    B.link(B.math("GREATER_THAN", fv.outputs["Alpha"], 0.5), mixs.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mixs.inputs[1])
    nt.links.new(hold.outputs["Holdout"], mixs.inputs[2])
    nt.links.new(mixs.outputs["Shader"], out.inputs["Surface"])
    return m


MATS = {}


def get(name="kit4", emission=0.0):
    key = (name, emission)
    if key not in MATS:
        MATS[key] = make(f"{name}_{emission}", emission)
    return MATS[key]
