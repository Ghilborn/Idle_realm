"""Procedural A 2.0 fine-voxel weapon & offhand models for IdleRealm.

All 13 redesigned weapons and offhands are built on a crisp half-voxel grid
(VOX = U * 0.5 = 0.007615 world units, matching hero_base/rig.py U = 0.01523)
with greedy-merged faces split by PBR material group (ore-tintable metallic
steel/iron, bright warm gold trim, matte walnut wood, satin leather, royal-blue
heraldic cloth, cream parchment, and emissive sapphire/amethyst gems).

Grip / mount conventions match render_characters.py and hero_anims.py:
- 1H melee (dagger, sword, battle_axe, mace): along grip_r +Y
- Dual-wield offhand (dagger_offhand): along grip_l +Y
- 2H polearms & staves (spear, bardiche, quarterstaff, mage_staff): upright along grip_r +Z
- Bow: along grip_l Y (vertical when raised to shoot)
- Spell focus: hovering above open right hand (grip_r)
- Shield: strapped to left forearm (elbow_l)
- Quiver: worn diagonally across the hero's back (chest)
- Spellbook: held open in left hand (hand_l / grip_l)
"""
import math
import os
import bpy
import mathutils
import numpy as np

U = 0.01523          # hero_base/rig.py world units per model unit
VOX = U * 0.5        # 0.007615 world units (A 2.0 half-voxel detail)
VOX_CREST = VOX * 0.5  # 0.0038075 world units (quarter-voxel crest detail)
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
_SKUNK_LOGO = os.path.join(_REPO_ROOT, "assets", "ui", "skunk_season_logo.png")

# Material IDs inside VoxGrid
M_EMPTY = 0
M_STEEL = 1          # bright metallic steel (ore-tint maskable)
M_IRON = 2           # dark metallic iron (ore-tint maskable)
M_GOLD = 3           # warm gilded gold / brass trim
M_WOOD = 4           # matte walnut hardwood
M_LEATHER = 5        # satin dark leather wrap / straps / cover
M_CLOTH = 6          # matte royal-blue cloth / heraldic field / fletching / parchment
M_GEM_BLUE = 7       # glowing sapphire crystal / orb
M_GEM_PURPLE = 8     # deep royal-violet crystal body (faceted, moderate glow)
M_STRING = 9         # taut bowstring
M_FX_PURPLE = 10     # vibrant luminous violet-amethyst arcane wisps & sparks
M_FX_BLUE = 11       # vibrant luminous electric sapphire/cyan arcane wisps & sparks
M_FLAME = 12  # a torch's burning head (emissive)

# Blender material names — steel & iron include "blade"/"macehead" keywords for render_layers mask
MAT_NAMES = {
    M_STEEL: "weap_blade_steel",
    M_IRON: "weap_macehead_iron",
    M_GOLD: "weap_gold",
    M_WOOD: "weap_wood",
    M_LEATHER: "weap_leather",
    M_CLOTH: "weap_cloth",
    M_GEM_BLUE: "weap_gem_blue",
    M_GEM_PURPLE: "weap_gem_purple",
    M_STRING: "weap_string",
    M_FX_PURPLE: "weap_fx_purple",
    M_FX_BLUE: "weap_fx_blue",
    M_FLAME: "weap_fx_flame",
}

METAL_MATS = ("weap_blade_steel", "weap_macehead_iron")


def _lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


# Rich calibrated palettes (linear RGB)
COL_STEEL_HI = _lin("#e2e8f0")
COL_STEEL_MID = _lin("#b8c2ce")
COL_STEEL_DARK = _lin("#7d8794")
COL_STEEL_EDGE = _lin("#f2f6fa")

COL_IRON_HI = _lin("#6e737c")
COL_IRON_MID = _lin("#4a4f58")
COL_IRON_DARK = _lin("#2f333a")

COL_GOLD_HI = _lin("#ffe082")
COL_GOLD_MID = _lin("#dfa83a")
COL_GOLD_DARK = _lin("#9a6c1e")

COL_WOOD_HI = _lin("#7c4d2c")
COL_WOOD_MID = _lin("#5b341b")
COL_WOOD_DARK = _lin("#3d2110")

COL_LEATHER_HI = _lin("#643c24")
COL_LEATHER_MID = _lin("#492918")
COL_LEATHER_DARK = _lin("#311a0e")

COL_BLUE_HI = _lin("#3b5ea8")
COL_BLUE_MID = _lin("#274280")
COL_BLUE_DARK = _lin("#1a2d5c")

COL_SAPPHIRE_CORE = _lin("#1b58e8")
COL_SAPPHIRE_HI = _lin("#6ad0ff")
COL_SAPPHIRE_DEEP = _lin("#0c2484")
COL_CYAN_SPARK = _lin("#c8f4ff")

COL_AMETHYST_DEEP = _lin("#240658")
COL_AMETHYST_CORE = _lin("#5e14c4")
COL_AMETHYST_HI = _lin("#a43cff")
COL_AMETHYST_SPARK = _lin("#e0b0ff")

COL_PARCHMENT_HI = _lin("#eee2c2")
COL_PARCHMENT_MID = _lin("#d8c69c")
COL_PARCHMENT_DARK = _lin("#b59f72")
COL_INK_SEPIA = _lin("#3d2618")
COL_INK_CRIMSON = _lin("#6e241c")

COL_SKUNK_BLACK = _lin("#14151b")
COL_SKUNK_CHARCOAL = _lin("#20222a")
COL_SKUNK_WHITE = _lin("#f8f6ee")
COL_SKUNK_RIM = _lin("#e8d088")

COL_FLETCH_HI = _lin("#f2efe6")
COL_FLETCH_MID = _lin("#d4cebe")
COL_STRING = _lin("#ded6be")


def _get_mat(mat_id):
    name = MAT_NAMES[mat_id]
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])

    if mat_id == M_STEEL:
        bsdf.inputs["Metallic"].default_value = 0.90
        bsdf.inputs["Roughness"].default_value = 0.26
        bsdf.inputs["Specular IOR Level"].default_value = 0.65
    elif mat_id == M_IRON:
        bsdf.inputs["Metallic"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.38
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    elif mat_id == M_GOLD:
        bsdf.inputs["Metallic"].default_value = 0.94
        bsdf.inputs["Roughness"].default_value = 0.22
        bsdf.inputs["Specular IOR Level"].default_value = 0.80
    elif mat_id == M_WOOD:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.72
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    elif mat_id == M_LEATHER:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Specular IOR Level"].default_value = 0.34
    elif mat_id == M_CLOTH:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.84
        bsdf.inputs["Specular IOR Level"].default_value = 0.14
    elif mat_id == M_GEM_BLUE:
        bsdf.inputs["Metallic"].default_value = 0.08
        bsdf.inputs["Roughness"].default_value = 0.14
        bsdf.inputs["Specular IOR Level"].default_value = 0.9
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.25
    elif mat_id == M_GEM_PURPLE:
        bsdf.inputs["Metallic"].default_value = 0.12
        bsdf.inputs["Roughness"].default_value = 0.12
        bsdf.inputs["Specular IOR Level"].default_value = 0.95
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.55
    elif mat_id == M_FX_PURPLE:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.2
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.15
    elif mat_id == M_FLAME:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.4
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.7
    elif mat_id == M_FX_BLUE:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.2
        nt.links.new(at.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 2.25
    elif mat_id == M_STRING:
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.75
    return m


class VoxGrid:
    """Compact 3D fine-voxel grid in local weapon space (world units, step = VOX)."""

    def __init__(self, xlim, ylim, zlim, step=VOX):
        self.step = float(step)
        self.x0 = math.floor(xlim[0] / step) - 1
        self.x1 = math.ceil(xlim[1] / step) + 1
        self.y0 = math.floor(ylim[0] / step) - 1
        self.y1 = math.ceil(ylim[1] / step) + 1
        self.z0 = math.floor(zlim[0] / step) - 1
        self.z1 = math.ceil(zlim[1] / step) + 1
        nx = self.x1 - self.x0 + 1
        ny = self.y1 - self.y0 + 1
        nz = self.z1 - self.z0 + 1
        self.shape = (nx, ny, nz)
        self.mat = np.zeros(self.shape, dtype=np.uint8)
        self.rgb = np.zeros(self.shape + (3,), dtype=np.float32)

        xs = (np.arange(self.x0, self.x1 + 1, dtype=np.float32)) * step
        ys = (np.arange(self.y0, self.y1 + 1, dtype=np.float32)) * step
        zs = (np.arange(self.z0, self.z1 + 1, dtype=np.float32)) * step
        self.X, self.Y, self.Z = np.meshgrid(xs, ys, zs, indexing="ij")

    def noise(self, seed=1.0, sx=2.0, sy=2.0, sz=2.0):
        ix = np.floor(self.X / (self.step * sx))
        iy = np.floor(self.Y / (self.step * sy))
        iz = np.floor(self.Z / (self.step * sz))
        n = np.sin(ix * 127.1 + iy * 311.7 + iz * 74.7 + seed * 19.3) * 43758.5453
        return ((n - np.floor(n)) * 2.0 - 1.0).astype(np.float32)

    def put(self, mask, mat_id, color, mix_color=None, mix_t=None):
        if not np.any(mask):
            return
        self.mat[mask] = mat_id
        if mix_color is not None and mix_t is not None:
            t = np.clip(mix_t[mask] if isinstance(mix_t, np.ndarray) else mix_t, 0.0, 1.0)
            if isinstance(t, np.ndarray):
                t = t[:, None]
            self.rgb[mask] = color * (1.0 - t) + mix_color * t
        else:
            self.rgb[mask] = color

    def box(self, cx, cy, cz, hx, hy, hz, mat_id, col, col2=None, t=None):
        m = (np.abs(self.X - cx) <= hx) & (np.abs(self.Y - cy) <= hy) & (np.abs(self.Z - cz) <= hz)
        self.put(m, mat_id, col, col2, t)
        return m

    def ell(self, cx, cy, cz, rx, ry, rz, mat_id, col, col2=None, t=None):
        d = ((self.X - cx) / rx) ** 2 + ((self.Y - cy) / ry) ** 2 + ((self.Z - cz) / rz) ** 2
        m = d <= 1.0
        self.put(m, mat_id, col, col2, t)
        return m

    def cyl_y(self, y0, y1, r, mat_id, col, cx=0.0, cz=0.0, r1=None, col2=None, t=None):
        if r1 is None:
            r1 = r
        u = np.clip((self.Y - y0) / max(1e-6, y1 - y0), 0.0, 1.0)
        rad = r + (r1 - r) * u
        m = (self.Y >= y0) & (self.Y <= y1) & (((self.X - cx) ** 2 + (self.Z - cz) ** 2) <= rad * rad)
        self.put(m, mat_id, col, col2, t)
        return m

    def cyl_z(self, z0, z1, r, mat_id, col, cx=0.0, cy=0.0, r1=None, col2=None, t=None):
        if r1 is None:
            r1 = r
        u = np.clip((self.Z - z0) / max(1e-6, z1 - z0), 0.0, 1.0)
        rad = r + (r1 - r) * u
        m = (self.Z >= z0) & (self.Z <= z1) & (((self.X - cx) ** 2 + (self.Y - cy) ** 2) <= rad * rad)
        self.put(m, mat_id, col, col2, t)
        return m

    def capsule(self, a, b, ra, rb, mat_id, col, col2=None, t=None):
        ax, ay, az = a
        bx, by, bz = b
        dx, dy, dz = bx - ax, by - ay, bz - az
        dd = dx * dx + dy * dy + dz * dz
        px, py, pz = self.X - ax, self.Y - ay, self.Z - az
        u = np.clip((px * dx + py * dy + pz * dz) / max(1e-8, dd), 0.0, 1.0)
        dist2 = (px - u * dx) ** 2 + (py - u * dy) ** 2 + (pz - u * dz) ** 2
        rad = ra + (rb - ra) * u
        m = dist2 <= rad * rad
        self.put(m, mat_id, col, col2, t)
        return m

    def to_blender(self, name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), role="show"):
        """Greedy-mesh every material group into crisp Blender mesh objects."""
        objs = []
        occ_all = self.mat > 0
        if not occ_all.any():
            return objs

        org = np.array([self.x0, self.y0, self.z0], dtype=np.float32)
        step = self.step

        for mat_id in np.unique(self.mat[occ_all]):
            mat_id = int(mat_id)
            sel = self.mat == mat_id
            # Quantize colours slightly so greedy meshing merges flat regions cleanly
            qrgb = np.round(np.clip(self.rgb[sel], 0.0, 1.0) * 64.0).astype(np.int32)
            pal, inv = np.unique(qrgb, axis=0, return_inverse=True)
            key = np.zeros(self.shape, dtype=np.int32)
            key[sel] = inv.ravel() + 1

            quads, cols = [], []
            for ax in range(3):
                u, v = [a for a in range(3) if a != ax]
                for sgn in (1, -1):
                    # Exposed face if neighbour in +sgn direction is empty (or different material for transparent/glow)
                    nb = np.roll(occ_all, -sgn, axis=ax)
                    if sgn > 0:
                        nb[(slice(None),) * ax + (-1,)] = False
                    else:
                        nb[(slice(None),) * ax + (0,)] = False
                    vis = np.where(sel & ~nb, key, 0)
                    for d in range(vis.shape[ax]):
                        s = np.take(vis, d, ax).copy()
                        if not s.any():
                            continue
                        for i, j in np.argwhere(s):
                            c = s[i, j]
                            if not c:
                                continue
                            w = hh = 1
                            while j + w < s.shape[1] and s[i, j + w] == c:
                                w += 1
                            while i + hh < s.shape[0] and (s[i + hh, j:j + w] == c).all():
                                hh += 1
                            s[i:i + hh, j:j + w] = 0
                            p = []
                            for du, dv in ((0, 0), (hh, 0), (hh, w), (0, w)):
                                q = np.zeros(3, dtype=np.float32)
                                q[ax], q[u], q[v] = d + (1 if sgn > 0 else 0), i + du, j + dv
                                p.append((q + org - 0.5) * step)
                            quads.append(p[::-1] if (sgn > 0) == (ax == 1) else p)
                            cols.append(pal[c - 1] / 64.0)

            if not quads:
                continue
            qarr = np.array(quads, dtype=np.float32)
            carr = np.array(cols, dtype=np.float32)
            n = len(qarr)
            me = bpy.data.meshes.new(f"{name}_{mat_id}")
            me.from_pydata(qarr.reshape(-1, 3).tolist(), [], np.arange(n * 4).reshape(-1, 4).tolist())
            ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
            ca.data.foreach_set("color", np.repeat(np.c_[carr, np.ones(n, np.float32)], 4, 0).astype(np.float32).ravel())
            me.materials.append(_get_mat(mat_id))
            o = bpy.data.objects.new(f"{name}_{mat_id}", me)
            bpy.context.scene.collection.objects.link(o)
            if parent is not None:
                o.parent = parent
            o.location = loc
            o.rotation_euler = rot
            o["tag"] = "weapon"
            o["role"] = role
            o["vox"] = True
            objs.append(o)
        return objs


# ---------------------------------------------------------------------------
# Shared decorative helpers
# ---------------------------------------------------------------------------

def _wrapped_grip_y(g, y0, y1, r, rib_pitch=0.022):
    """Leather-wrapped ribbed grip along Y with subtle diagonal wrap shading."""
    wrap = 0.5 + 0.5 * np.sin((g.Y * 2.0 * math.pi / rib_pitch) + np.arctan2(g.Z, g.X) * 1.0)
    g.cyl_y(y0, y1, r, M_LEATHER, COL_LEATHER_DARK, col2=COL_LEATHER_HI, t=wrap)


def _wood_haft_y(g, y0, y1, r):
    grain = 0.5 + 0.5 * g.noise(seed=3.0, sx=1.0, sy=5.0, sz=1.0)
    g.cyl_y(y0, y1, r, M_WOOD, COL_WOOD_DARK, col2=COL_WOOD_HI, t=grain)


def _wood_haft_z(g, z0, z1, r, r1=None):
    grain = 0.5 + 0.5 * g.noise(seed=7.0, sx=1.0, sy=1.0, sz=6.0)
    g.cyl_z(z0, z1, r, M_WOOD, COL_WOOD_DARK, r1=r1, col2=COL_WOOD_HI, t=grain)


def _gold_ring_y(g, yc, half_l, r):
    sh = 0.5 + 0.5 * (1.0 - np.abs(g.Y - yc) / max(1e-5, half_l))
    g.cyl_y(yc - half_l, yc + half_l, r, M_GOLD, COL_GOLD_DARK, col2=COL_GOLD_HI, t=sh)


def _gold_ring_z(g, zc, half_l, r):
    sh = 0.5 + 0.5 * (1.0 - np.abs(g.Z - zc) / max(1e-5, half_l))
    g.cyl_z(zc - half_l, zc + half_l, r, M_GOLD, COL_GOLD_DARK, col2=COL_GOLD_HI, t=sh)


def _diamond_gem(g, cx, cy, cz, rx, ry, rz, mat_id=M_GEM_BLUE):
    d = np.abs(g.X - cx) / rx + np.abs(g.Y - cy) / ry + np.abs(g.Z - cz) / rz
    m = d <= 1.0
    if mat_id == M_GEM_BLUE:
        g.put(m, mat_id, COL_SAPPHIRE_CORE, COL_SAPPHIRE_HI, 1.0 - d)
    else:
        g.put(m, mat_id, COL_AMETHYST_CORE, COL_AMETHYST_HI, 1.0 - d)


def _steel_blade_y(g, y_start, length, half_w, half_t, tip_len):
    """Double-edged diamond-section steel blade along +Y with fuller & bright bevels."""
    y_end = y_start + length
    y_tip0 = y_end - tip_len
    # Width profile along Y
    t_body = np.clip((g.Y - y_start) / max(1e-5, y_tip0 - y_start), 0.0, 1.0)
    w_body = half_w * (1.0 - 0.14 * t_body)
    t_tip = np.clip((g.Y - y_tip0) / max(1e-5, tip_len), 0.0, 1.0)
    w = np.where(g.Y <= y_tip0, w_body, w_body * (1.0 - t_tip))
    # Diamond cross-section thickness along X as a function of |Z|/w
    zn = np.abs(g.Z) / np.maximum(w, 1e-5)
    thick = half_t * np.clip(1.0 - zn * 0.85, 0.0, 1.0)
    # Slight fuller groove near center of blade
    in_fuller = (g.Y > y_start + 0.03) & (g.Y < y_tip0 - 0.04) & (zn < 0.28)
    m = (g.Y >= y_start) & (g.Y <= y_end) & (w > 0.002) & (np.abs(g.Z) <= w) & (np.abs(g.X) <= np.maximum(thick, VOX * 0.65))
    # Shading: bright bevel edges, darker fuller, mid-bright flats
    edge_t = np.clip((zn - 0.45) / 0.55, 0.0, 1.0)
    g.put(m, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, edge_t)
    g.put(m & in_fuller, M_STEEL, COL_STEEL_DARK)
    # Gold chevron accent at blade ricasso
    ric = m & (g.Y < y_start + 0.032) & (np.abs(g.Z) < half_w * 0.52)
    g.put(ric, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 1.0 - np.abs(g.Z) / (half_w * 0.52))


# ---------------------------------------------------------------------------
# 1. Dagger & Dagger Offhand
# ---------------------------------------------------------------------------

def _build_dagger_grid():
    g = VoxGrid((-0.05, 0.05), (-0.16, 0.40), (-0.10, 0.10))
    # Wrapped leather grip
    _wrapped_grip_y(g, -0.09, 0.06, 0.017, rib_pitch=0.018)
    _gold_ring_y(g, -0.09, 0.010, 0.021)
    _gold_ring_y(g, 0.055, 0.010, 0.021)
    # Diamond gold pommel with sapphire gem
    d_pom = np.abs(g.X) / 0.024 + np.abs(g.Y + 0.125) / 0.036 + np.abs(g.Z) / 0.034
    g.put(d_pom <= 1.0, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 1.0 - d_pom)
    _diamond_gem(g, 0.0, -0.125, 0.0, 0.026, 0.016, 0.016, M_GEM_BLUE)
    # Ornate gold crossguard
    g.box(0.0, 0.072, 0.0, 0.016, 0.015, 0.068, M_GOLD, COL_GOLD_MID, COL_GOLD_HI,
          1.0 - np.abs(g.Z) / 0.07)
    # Finials at guard tips
    for s in (-1, 1):
        g.ell(0.0, 0.072, s * 0.070, 0.016, 0.016, 0.016, M_GOLD, COL_GOLD_HI)
    # Diamond center boss + sapphire
    d_gd = np.abs(g.X) / 0.024 + np.abs(g.Y - 0.074) / 0.026 + np.abs(g.Z) / 0.028
    g.put(d_gd <= 1.0, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 1.0 - d_gd)
    _diamond_gem(g, 0.0, 0.074, 0.0, 0.026, 0.016, 0.016, M_GEM_BLUE)
    # Tapered steel blade
    _steel_blade_y(g, 0.085, 0.295, half_w=0.028, half_t=0.012, tip_len=0.105)
    return g


def weapon_dagger(rig, role="show"):
    g = _build_dagger_grid()
    return g.to_blender("dagger", parent=rig.j["grip_r"],
                        rot=(0.0, math.radians(-34), 0.0), role=role)


def weapon_dagger_offhand(rig, role="show"):
    g = _build_dagger_grid()
    # Slight upward pitch + outward blade-face turn in grip_l for crisp dual-wield stance
    return g.to_blender("dagger_offhand", parent=rig.j["grip_l"],
                        rot=(math.radians(26), math.radians(34), 0.0), role=role)


# ---------------------------------------------------------------------------
# 2. Sword (Knightly Broad Straight Sword)
# ---------------------------------------------------------------------------

def _build_sword_grid():
    # Sleek, heroic longsword proportions matching Figure D (longer ~28%, narrower ~28%)
    g = VoxGrid((-0.06, 0.06), (-0.22, 1.00), (-0.13, 0.13))
    # Sleek leather-wrapped grip
    _wrapped_grip_y(g, -0.125, 0.065, 0.018, rib_pitch=0.020)
    _gold_ring_y(g, -0.125, 0.011, 0.022)
    _gold_ring_y(g, 0.060, 0.011, 0.023)
    # Sleek diamond gold pommel + sapphire
    d_pom = np.abs(g.X) / 0.025 + np.abs(g.Y + 0.165) / 0.040 + np.abs(g.Z) / 0.036
    g.put(d_pom <= 1.0, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 1.0 - d_pom)
    _diamond_gem(g, 0.0, -0.165, 0.0, 0.027, 0.018, 0.018, M_GEM_BLUE)
    # Sleek knightly gold crossguard with steel finials
    g.box(0.0, 0.076, 0.0, 0.017, 0.015, 0.094, M_GOLD, COL_GOLD_MID, COL_GOLD_HI,
          1.0 - np.abs(g.Z) / 0.10)
    for s in (-1, 1):
        d_tip = np.abs(g.X) / 0.016 + np.abs(g.Y - 0.076) / 0.018 + np.abs(g.Z - s * 0.100) / 0.019
        g.put(d_tip <= 1.0, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 1.0 - d_tip)
    # Center diamond guard housing + sapphire gem
    d_gd = np.abs(g.X) / 0.024 + np.abs(g.Y - 0.078) / 0.028 + np.abs(g.Z) / 0.030
    g.put(d_gd <= 1.0, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 1.0 - d_gd)
    _diamond_gem(g, 0.0, 0.078, 0.0, 0.026, 0.019, 0.019, M_GEM_BLUE)
    # Long, sleek narrow double-edged steel blade (0.88m long, half_w=0.030)
    _steel_blade_y(g, 0.092, 0.880, half_w=0.030, half_t=0.013, tip_len=0.165)
    return g


def weapon_sword(rig, role="show"):
    # Turn blade face ~38 deg outward so the broad steel fuller & bevels read boldly in SE
    return _build_sword_grid().to_blender("sword", parent=rig.j["grip_r"],
                                          rot=(0.0, math.radians(-38), 0.0), role=role)


# ---------------------------------------------------------------------------
# 3. Battle Axe (1H Bearded Crescent Axe + Rear Spike)
# ---------------------------------------------------------------------------

def _build_battle_axe_grid():
    g = VoxGrid((-0.06, 0.06), (-0.28, 0.72), (-0.26, 0.16))
    # Wrapped walnut/leather haft
    _wood_haft_y(g, -0.22, 0.62, 0.020)
    _wrapped_grip_y(g, -0.14, 0.36, 0.022, rib_pitch=0.024)
    # Ornate gold bands along haft
    for yc in (-0.19, 0.12, 0.22, 0.46, 0.56):
        _gold_ring_y(g, yc, 0.013, 0.026)
    # Diamond steel butt finial
    d_butt = np.abs(g.X) / 0.024 + np.abs(g.Y + 0.245) / 0.036 + np.abs(g.Z) / 0.024
    g.put(d_butt <= 1.0, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 1.0 - d_butt)
    # Top socket finial
    d_top = np.abs(g.X) / 0.024 + np.abs(g.Y - 0.655) / 0.040 + np.abs(g.Z) / 0.026
    g.put(d_top <= 1.0, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 1.0 - d_top)
    # Heavy steel socket block with gold diamond inlay
    g.box(0.0, 0.54, 0.0, 0.027, 0.062, 0.032, M_IRON, COL_IRON_MID, COL_IRON_HI, 0.5)
    g.box(0.0, 0.54, 0.0, 0.029, 0.044, 0.022, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.6)
    # Bearded crescent axe blade extending in -Z (leads the chop!)
    # Center of outer arc at (y=0.52, z=-0.02), sweeping from y=0.38..0.66, z=-0.02..-0.23
    dy = g.Y - 0.52
    dz = g.Z - (-0.02)
    r_arc = np.sqrt(dy * dy + dz * dz)
    # Concave inner neck cutouts at top & bottom of blade
    neck_top = np.sqrt((g.Y - 0.63) ** 2 + (g.Z + 0.08) ** 2) > 0.065
    neck_bot = np.sqrt((g.Y - 0.37) ** 2 + (g.Z + 0.085) ** 2) > 0.082
    # Fan angle around -Z
    ang = np.arctan2(dy, -dz)
    in_fan = (g.Z <= -0.015) & (r_arc <= 0.215) & (ang >= -0.68) & (ang <= 0.58) & neck_top & neck_bot
    # Blade thickness tapers sharply toward outer cutting edge
    edge_u = np.clip((r_arc - 0.04) / 0.175, 0.0, 1.0)
    thick = 0.022 * (1.0 - 0.72 * edge_u)
    blade = in_fan & (np.abs(g.X) <= np.maximum(thick, VOX * 0.65))
    is_edge = blade & (r_arc >= 0.172)
    g.put(blade, M_STEEL, COL_STEEL_DARK, COL_STEEL_MID, edge_u)
    g.put(is_edge, M_STEEL, COL_STEEL_HI, COL_STEEL_EDGE, (r_arc - 0.172) / 0.043)
    # Gold cheek inlay filigree on the axe blade
    filigree = blade & (r_arc >= 0.055) & (r_arc <= 0.145) & (np.abs(ang) < 0.18) & (np.abs(g.X) >= thick * 0.45)
    g.put(filigree, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.7)
    # Rear spike (+Z side)
    u_sp = np.clip((g.Z - 0.02) / 0.115, 0.0, 1.0)
    sp_hy = 0.028 * (1.0 - u_sp * 0.92)
    sp_hx = 0.016 * (1.0 - u_sp * 0.75)
    spike = (g.Z >= 0.02) & (g.Z <= 0.135) & (np.abs(g.Y - 0.54) <= sp_hy) & (np.abs(g.X) <= np.maximum(sp_hx, VOX * 0.6))
    g.put(spike, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, u_sp)
    sp_gold = spike & (g.Z >= 0.03) & (g.Z <= 0.085) & (np.abs(g.Y - 0.54) <= 0.008)
    g.put(sp_gold, M_GOLD, COL_GOLD_HI)
    return g


def weapon_battle_axe(rig, role="show"):
    # Turn bearded crescent blade face ~38 deg outward so it reads boldly in SE
    return _build_battle_axe_grid().to_blender("battle_axe", parent=rig.j["grip_r"],
                                               rot=(0.0, math.radians(-38), 0.0), role=role)


# ---------------------------------------------------------------------------
# 4. Spear (2H Leaf-Bladed Spear, upright along grip_r +Z)
# ---------------------------------------------------------------------------

def _build_spear_grid():
    g = VoxGrid((-0.07, 0.07), (-0.12, 0.12), (-0.76, 1.30))
    # Long banded walnut shaft
    _wood_haft_z(g, -0.68, 0.78, 0.020)
    # Decorative gold bands along shaft
    for zc in (-0.64, -0.32, 0.04, 0.36, 0.64, 0.75):
        _gold_ring_z(g, zc, 0.015, 0.026)
    # Steel butt spike
    g.cyl_z(-0.75, -0.68, 0.004, M_STEEL, COL_STEEL_MID, r1=0.022, col2=COL_STEEL_EDGE, t=0.5)
    # Ornate flared gold socket collar + bright sapphire gem at base of spearhead
    g.cyl_z(0.75, 0.85, 0.028, M_GOLD, COL_GOLD_DARK, r1=0.032, col2=COL_GOLD_HI, t=0.65)
    _diamond_gem(g, 0.0, 0.0, 0.805, 0.034, 0.034, 0.026, M_GEM_BLUE)

    # Broad, dramatic leaf-shaped steel spearhead (z=0.83..1.28, 45cm tall, 19cm broad!)
    # Width along Y, diamond beveled thickness along X
    u = np.clip((g.Z - 0.83) / 0.45, 0.0, 1.0)
    # Leaf contour: flared winged base lugs around u=0.08..0.24, broad belly, sharp needle tip
    w_leaf = np.where(
        u < 0.28,
        0.024 + 0.074 * np.sin((u / 0.28) * math.pi * 0.5),
        0.098 * ((1.0 - (u - 0.28) / 0.72) ** 1.08),
    )
    # Flared winged base barbs curving outward & slightly down at z=0.82..0.91
    wing_u = np.clip((g.Z - 0.81) / 0.10, 0.0, 1.0)
    w_wing = np.where((g.Z >= 0.81) & (g.Z <= 0.91), 0.078 * np.sin(wing_u * math.pi), 0.0)
    w = np.maximum(w_leaf, w_wing)
    # Concave notch just under the flared wings so the winged base silhouette pops!
    notch = (g.Z >= 0.80) & (g.Z <= 0.86) & (np.abs(g.Y) > 0.032) & (np.abs(g.Y) < 0.056)

    yn = np.abs(g.Y) / np.maximum(w, 1e-5)
    # Crisp diamond cross-section bevel: thick central spine tapering sharply to razor edges
    thick = 0.022 * np.clip(1.0 - yn * 0.88, 0.0, 1.0) * (1.0 - 0.35 * u)
    head = (
        (g.Z >= 0.81) & (g.Z <= 1.28) & (w > 0.002) &
        (np.abs(g.Y) <= w) & (np.abs(g.X) <= np.maximum(thick, VOX * 0.65)) & ~notch
    )
    # Strong beveled facet shading: darker inner hollow/ridge contrast + gleaming bright edges
    edge_t = np.clip((yn - 0.38) / 0.62, 0.0, 1.0)
    g.put(head, M_STEEL, COL_STEEL_DARK, COL_STEEL_EDGE, edge_t)
    # Raised crisp central spine ridge
    ridge = head & (yn < 0.14) & (g.Z < 1.20)
    g.put(ridge, M_STEEL, COL_STEEL_HI)
    # Gold accent chevron hugging the socket base
    chev = head & (g.Z >= 0.82) & (g.Z <= 0.88) & (np.abs(g.Y) <= 0.042)
    g.put(chev, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.75)
    return g


def weapon_spear(rig, role="show"):
    # Rotate blade plane +40 deg around shaft so broad leaf spearhead reads boldly in SE view
    return _build_spear_grid().to_blender("spear", parent=rig.j["grip_r"],
                                          rot=(0.0, math.radians(11), math.radians(40)), role=role)


# ---------------------------------------------------------------------------
# 5. Mace (Spiked Dark-Iron Morningstar)
# ---------------------------------------------------------------------------

def _build_mace_grid():
    g = VoxGrid((-0.16, 0.16), (-0.24, 0.74), (-0.16, 0.16))
    # Wrapped haft
    _wood_haft_y(g, -0.18, 0.44, 0.020)
    _wrapped_grip_y(g, -0.10, 0.24, 0.022, rib_pitch=0.022)
    for yc in (-0.16, 0.16, 0.36):
        _gold_ring_y(g, yc, 0.013, 0.026)
    # Pointed steel butt cap
    d_butt = np.abs(g.X) / 0.024 + np.abs(g.Y + 0.215) / 0.036 + np.abs(g.Z) / 0.024
    g.put(d_butt <= 1.0, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 1.0 - d_butt)
    # Ornate gilded gold collar below head
    g.cyl_y(0.41, 0.49, 0.030, M_GOLD, COL_GOLD_DARK, r1=0.042, col2=COL_GOLD_HI, t=0.65)
    # Dark-iron morningstar sphere head
    yc = 0.565
    r_head = 0.078
    dist_h = np.sqrt(g.X ** 2 + (g.Y - yc) ** 2 + g.Z ** 2)
    g.put(dist_h <= r_head, M_IRON, COL_IRON_DARK, COL_IRON_HI, np.clip(dist_h / r_head, 0.0, 1.0))
    # Gilded equatorial band around the sphere
    band = (dist_h <= r_head + 0.005) & (dist_h >= r_head - 0.012) & (np.abs(g.Y - yc) <= 0.012)
    g.put(band, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.6)
    # Conical steel spikes: top spike + 2 rings of 6 spikes + 1 lower ring of 4
    spike_dirs = [(0.0, 1.0, 0.0)]
    for i in range(6):
        a = i * math.tau / 6.0
        spike_dirs.append((math.cos(a), 0.0, math.sin(a)))
    for i in range(6):
        a = (i + 0.5) * math.tau / 6.0
        spike_dirs.append((math.cos(a) * 0.72, 0.68, math.sin(a) * 0.72))
    for i in range(4):
        a = (i + 0.25) * math.tau / 4.0
        spike_dirs.append((math.cos(a) * 0.78, -0.62, math.sin(a) * 0.78))
    for dx, dy, dz in spike_dirs:
        p0 = (dx * (r_head - 0.012), yc + dy * (r_head - 0.012), dz * (r_head - 0.012))
        p1 = (dx * (r_head + 0.066), yc + dy * (r_head + 0.066), dz * (r_head + 0.066))
        g.capsule(p0, p1, 0.020, 0.004, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 0.7)
    return g


def weapon_mace(rig, role="show"):
    return _build_mace_grid().to_blender("mace", parent=rig.j["grip_r"], role=role)


# ---------------------------------------------------------------------------
# 6. Quarterstaff (2H Banded Hardwood Fighting Staff, upright along grip_r +Z)
# ---------------------------------------------------------------------------

def _build_quarterstaff_grid():
    g = VoxGrid((-0.06, 0.06), (-0.06, 0.06), (-0.78, 1.06))
    # Straight hardwood fighting shaft
    _wood_haft_z(g, -0.70, 0.88, 0.021)
    # Banded gold/bronze collars along shaft (matching reference #6)
    for zc in (-0.66, -0.18, 0.16, 0.50, 0.82):
        _gold_ring_z(g, zc, 0.016, 0.027)
    # Center iron/gold accent ring
    g.cyl_z(-0.22, -0.14, 0.024, M_IRON, COL_IRON_MID, col2=COL_IRON_HI, t=0.5)
    _gold_ring_z(g, -0.18, 0.010, 0.028)
    # Pointed steel/gold butt cap
    g.cyl_z(-0.76, -0.70, 0.005, M_STEEL, COL_STEEL_MID, r1=0.023, col2=COL_STEEL_EDGE, t=0.6)
    # Sculpted ornate bronze/gold top finial cap
    g.cyl_z(0.84, 0.90, 0.027, M_GOLD, COL_GOLD_DARK, r1=0.032, col2=COL_GOLD_HI, t=0.5)
    # Bulbed openwork crown at z=0.90..1.03
    d_crown = (g.X / 0.036) ** 2 + (g.Y / 0.036) ** 2 + ((g.Z - 0.96) / 0.068) ** 2
    shell = (d_crown <= 1.0) & (d_crown >= 0.42)
    g.put(shell, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, np.clip((g.Z - 0.89) / 0.14, 0.0, 1.0))
    # Dark wood core visible inside openwork finial
    g.put(d_crown < 0.42, M_WOOD, COL_WOOD_DARK)
    # Top gold cap knob
    g.ell(0.0, 0.0, 1.03, 0.020, 0.020, 0.018, M_GOLD, COL_GOLD_HI)
    return g


def weapon_quarterstaff(rig, role="show"):
    return _build_quarterstaff_grid().to_blender("quarterstaff", parent=rig.j["grip_r"],
                                                 rot=(0.0, math.radians(12), 0.0), role=role)


# ---------------------------------------------------------------------------
# 7. Mage Staff (Gnarled Twisted Hardwood + Gilded Claws + Glowing Sapphire Orb)
# ---------------------------------------------------------------------------

def _build_mage_staff_grid():
    g = VoxGrid((-0.20, 0.20), (-0.20, 0.20), (-0.78, 1.32))
    # Slightly gnarled twisting core shaft
    n_seg = 24
    z_pts = np.linspace(-0.70, 0.86, n_seg)
    for i in range(n_seg - 1):
        z0, z1 = z_pts[i], z_pts[i + 1]
        a0 = z0 * 4.5
        a1 = z1 * 4.5
        wob0 = 0.010 * (0.4 + 0.6 * max(0.0, (z0 + 0.7) / 1.56))
        wob1 = 0.010 * (0.4 + 0.6 * max(0.0, (z1 + 0.7) / 1.56))
        p0 = (math.cos(a0) * wob0, math.sin(a0) * wob0, z0)
        p1 = (math.cos(a1) * wob1, math.sin(a1) * wob1, z1)
        g.capsule(p0, p1, 0.019, 0.019, M_WOOD, COL_WOOD_DARK, COL_WOOD_MID, 0.5)
        # Coiling golden-brown vine wrapping helically around the shaft
        va0, va1 = z0 * 11.5, z1 * 11.5
        vr = 0.025
        vp0 = (math.cos(va0) * vr, math.sin(va0) * vr, z0)
        vp1 = (math.cos(va1) * vr, math.sin(va1) * vr, z1)
        g.capsule(vp0, vp1, 0.0085, 0.0085, M_WOOD, COL_WOOD_MID, COL_GOLD_DARK, 0.45)

    # Gold butt finial
    g.cyl_z(-0.76, -0.69, 0.006, M_GOLD, COL_GOLD_DARK, r1=0.024, col2=COL_GOLD_HI, t=0.6)
    # Small glowing blue sapphire accents nestled along the twists
    for zg, ang in ((-0.25, 0.4), (0.18, 2.2), (0.54, 4.1), (0.78, 1.1)):
        _diamond_gem(g, math.cos(ang) * 0.028, math.sin(ang) * 0.028, zg, 0.014, 0.014, 0.018, M_GEM_BLUE)

    # Gilded collar below the orb cradle
    _gold_ring_z(g, 0.84, 0.020, 0.034)
    # 4 gnarled gilded claws/branches curving out and cradling the glowing sapphire orb
    orb_z = 0.99
    for k in range(4):
        base_a = k * math.tau / 4.0 + 0.35
        pts = [
            (math.cos(base_a) * 0.025, math.sin(base_a) * 0.025, 0.85),
            (math.cos(base_a + 0.25) * 0.095, math.sin(base_a + 0.25) * 0.095, 0.94),
            (math.cos(base_a + 0.45) * 0.105, math.sin(base_a + 0.45) * 0.105, 1.03),
            (math.cos(base_a + 0.60) * 0.072, math.sin(base_a + 0.60) * 0.072, 1.10),
        ]
        for a, b in zip(pts, pts[1:]):
            g.capsule(a, b, 0.013, 0.009, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.65)
            g.capsule((a[0] * 1.08, a[1] * 1.08, a[2] - 0.006), (b[0] * 1.08, b[1] * 1.08, b[2] - 0.006),
                      0.010, 0.007, M_WOOD, COL_WOOD_DARK, COL_WOOD_MID, 0.5)

    # Multi-toned stepped glowing sapphire crystal nestled in the gilded cradle (matching mage_staff_magic_fx_ref)
    d_oct = (np.abs(g.X) + np.abs(g.Y) + np.abs(g.Z - orb_z) * 0.88) / 0.096
    d_sph = np.sqrt(g.X ** 2 + g.Y ** 2 + (g.Z - orb_z) ** 2) / 0.080
    d_crys = 0.55 * d_oct + 0.45 * d_sph
    orb = d_crys <= 1.0
    # Stepped multi-tone crystal: deep cobalt outer -> bright electric blue mid -> glowing cyan-white core
    g.put(orb, M_GEM_BLUE, COL_SAPPHIRE_DEEP)
    g.put(orb & (d_crys <= 0.78), M_GEM_BLUE, COL_SAPPHIRE_CORE)
    g.put(orb & (d_crys <= 0.54), M_FX_BLUE, COL_SAPPHIRE_HI)
    g.put(orb & (d_crys <= 0.30), M_FX_BLUE, COL_CYAN_SPARK)
    # Subtle stepped bright highlight facets on upper-front crown
    hi_fac = orb & (g.Z >= orb_z + 0.015) & (d_crys <= 0.85) & ((np.abs(g.X) < 0.024) | (np.abs(g.Y) < 0.024))
    g.put(hi_fac, M_FX_BLUE, COL_SAPPHIRE_HI)

    # Understated floating-voxel magic FX: 7 crisp tiny glowing blue cubes drifting gently around & above orb
    blue_cubes = [
        ( 0.115,  0.035, 1.125, 1.05, COL_SAPPHIRE_HI),
        (-0.105, -0.025, 1.155, 1.25, COL_CYAN_SPARK),
        ( 0.045, -0.085, 1.215, 0.85, COL_SAPPHIRE_HI),
        (-0.040,  0.070, 1.235, 0.90, COL_SAPPHIRE_CORE),
        ( 0.125, -0.035, 0.995, 0.85, COL_SAPPHIRE_CORE),
        (-0.115,  0.045, 0.960, 0.95, COL_SAPPHIRE_HI),
        ( 0.075,  0.065, 0.835, 0.90, COL_SAPPHIRE_HI),
    ]
    for sx, sy, sz, sc, col in blue_cubes:
        hs = VOX * 0.88 * sc
        g.box(sx, sy, sz, hs, hs, hs, M_FX_BLUE, col)
    return g


def weapon_mage_staff(rig, role="show"):
    return _build_mage_staff_grid().to_blender("mage_staff", parent=rig.j["grip_r"],
                                               rot=(0.0, math.radians(12), 0.0), role=role)


# ---------------------------------------------------------------------------
# 8. Bardiche (2H Heavy Crescent Cleaver Poleaxe, upright along grip_r +Z)
# ---------------------------------------------------------------------------

def _build_bardiche_grid():
    # Towering 2H poleaxe (~24% taller shaft so the heavy cleaver head rises well above hero's head!)
    g = VoxGrid((-0.06, 0.06), (-0.06, 0.30), (-0.78, 1.54))
    # Long imposing hardwood pole
    _wood_haft_z(g, -0.72, 1.32, 0.022)
    # Ornate gold bands along the long pole
    for zc in (-0.66, -0.28, 0.12, 0.50, 0.80, 1.04, 1.22, 1.30):
        _gold_ring_z(g, zc, 0.015, 0.028)
    # Iron butt cap
    g.cyl_z(-0.76, -0.71, 0.018, M_IRON, COL_IRON_MID, r1=0.024)
    # Top spear finial spike above socket (z=1.31..1.50)
    u_top = np.clip((g.Z - 1.31) / 0.19, 0.0, 1.0)
    w_top = 0.029 * (1.0 - u_top)
    top_sp = (g.Z >= 1.31) & (g.Z <= 1.50) & (np.abs(g.Y) <= w_top) & (np.abs(g.X) <= np.maximum(0.015 * (1.0 - u_top * 0.7), VOX * 0.6))
    g.put(top_sp, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, u_top)
    # Ornate gold socket housing at top of pole
    g.box(0.0, 0.005, 1.25, 0.027, 0.034, 0.065, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.6)
    # Heavy sweeping single-bearded crescent cleaver blade (+Y forward side, shifted up +0.34m!)
    dz_off = 0.34
    dy = g.Y - (-0.04)
    dz = g.Z - (0.72 + dz_off)
    r_out = np.sqrt(dy * dy + dz * dz)
    r_in = np.sqrt((g.Y - 0.02) ** 2 + (g.Z - (0.57 + dz_off)) ** 2)
    in_cleaver = (
        (g.Y >= 0.015) & (g.Z >= 0.38 + dz_off) & (g.Z <= 1.00 + dz_off) &
        (r_out <= 0.280) & (r_in >= 0.125) &
        (g.Z <= 0.97 + dz_off + 0.12 * (g.Y - 0.02)) &
        (g.Z >= 0.38 + dz_off + (0.20 - g.Y) * 0.55)
    )
    neck_hi = (g.Y >= 0.015) & (g.Y <= 0.12) & (g.Z >= 0.84 + dz_off) & (g.Z <= 0.96 + dz_off)
    tang_lo = (g.Y >= 0.015) & (g.Y <= 0.12) & (g.Z >= 0.48 + dz_off) & (g.Z <= 0.54 + dz_off)
    blade_area = in_cleaver | neck_hi
    edge_u = np.clip((r_out - 0.12) / 0.160, 0.0, 1.0)
    thick = 0.020 * (1.0 - 0.68 * edge_u)
    blade = blade_area & (np.abs(g.X) <= np.maximum(thick, VOX * 0.65))
    g.put(blade, M_STEEL, COL_STEEL_DARK, COL_STEEL_MID, edge_u)
    is_edge = blade & (r_out >= 0.236)
    g.put(is_edge, M_STEEL, COL_STEEL_HI, COL_STEEL_EDGE, (r_out - 0.236) / 0.044)
    inlay = blade & (g.Z >= 0.85 + dz_off) & (g.Z <= 0.92 + dz_off) & (g.Y >= 0.03) & (g.Y <= 0.16)
    g.put(inlay, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.6)
    g.put(tang_lo & (np.abs(g.X) <= 0.010), M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.5)
    return g


def weapon_bardiche(rig, role="show"):
    # Turn sweeping crescent cleaver ~40 deg outward so the broad blade reads boldly in SE
    return _build_bardiche_grid().to_blender("bardiche", parent=rig.j["grip_r"],
                                             rot=(0.0, math.radians(11), math.radians(-40)), role=role)


# ---------------------------------------------------------------------------
# 9. Bow (Recurved Dark-Wood Bow with Gold Brackets & Sapphire Center Gem)
# ---------------------------------------------------------------------------

def _build_bow_grid():
    # Built upright along Z with riser grip DEAD CENTER at (0, 0, 0) in the left fist!
    # Curved wood stave sits in front of the fist (+Y), limbs sweep back toward -Y,
    # recurved gold tips curl forward, and taut bowstring sits cleanly behind at y ~ -0.175.
    g = VoxGrid((-0.05, 0.05), (-0.24, 0.12), (-0.70, 0.70))
    half = 0.62
    n = 30
    pts = []
    for i in range(n + 1):
        t = -1.0 + 2.0 * i / n
        at = abs(t)
        # Riser at (0, 0, 0): smooth recurve arching forward at mid-limbs (+Y) and sweeping back to -0.165 at tips
        y = 0.045 * math.sin(at * math.pi) - 0.185 * (at ** 1.65) + 0.048 * (max(0.0, at - 0.72) / 0.28) ** 2
        pts.append((0.0, y, t * half))

    for i in range(n):
        a, b = pts[i], pts[i + 1]
        t_mid = abs((a[2] + b[2]) * 0.5) / half
        r = 0.021 * (1.05 - 0.44 * t_mid)
        g.capsule(a, b, r, r * 0.96, M_WOOD, COL_WOOD_DARK, COL_WOOD_HI, 0.55)

    # Ornate gold brackets along limbs (matching reference)
    for t_b in (-0.93, -0.46, 0.46, 0.93):
        idx = int((t_b + 1.0) * 0.5 * n)
        p = pts[min(n - 1, max(0, idx))]
        q = pts[min(n, idx + 1)]
        g.capsule(p, q, 0.024, 0.024, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.72)

    # Sculpted curled gold limb tips/nocks
    for s in (-1, 1):
        tip = pts[-1] if s > 0 else pts[0]
        g.ell(0.0, tip[1] + 0.014, tip[2] + s * 0.016, 0.015, 0.020, 0.020, M_GOLD, COL_GOLD_HI)

    # Central gilded riser grip right at (0, 0, 0) + sapphire gem on front (+Y)
    g.box(0.0, 0.004, 0.0, 0.022, 0.026, 0.056, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.65)
    _diamond_gem(g, 0.0, 0.022, 0.0, 0.020, 0.016, 0.024, M_GEM_BLUE)

    # Taut bowstring connecting the two tips cleanly behind the fist
    p_lo = (0.0, pts[0][1] - 0.012, pts[0][2])
    p_hi = (0.0, pts[-1][1] - 0.012, pts[-1][2])
    g.capsule(p_lo, p_hi, VOX * 0.65, VOX * 0.65, M_STRING, COL_STRING)
    return g


def weapon_bow(rig, role="show"):
    # In stance, grip_l has total rx ~ -36 deg, ry ~ +10 deg.
    # Pitching rot=(+14 deg, -16 deg, +16 deg) gives total rx ~ -22 deg so the bow stands
    # upright and slightly forward-outward in front of the left arm/shoulder with ZERO clipping in SE & NE!
    return _build_bow_grid().to_blender(
        "bow",
        parent=rig.j["grip_l"],
        loc=(-0.038, 0.035, 0.02),
        rot=(math.radians(14), math.radians(-16), math.radians(16)),
        role=role,
    )


# ---------------------------------------------------------------------------
# 10. Spell Focus (Deep Royal-Violet 3D Rhombus + Twin Spiraling Arcane Wisps)
# ---------------------------------------------------------------------------

def _build_spell_focus_grid():
    # Hovering above & slightly forward of the open right hand in grip_r space
    # Understated floating-voxel FX matching mage_staff_magic_fx_ref: ZERO rings, ZERO heavy ribbons!
    g = VoxGrid((-0.18, 0.18), (-0.10, 0.28), (-0.08, 0.34))
    cx, cy, cz = 0.0, 0.095, 0.115
    rx, ry, rz = 0.068, 0.068, 0.132
    # Crisp 3D Octahedral Rhombus crystal: |dx|/rx + |dy|/ry + |dz|/rz <= 1
    dx, dy, dz = g.X - cx, g.Y - cy, g.Z - cz
    d = np.abs(dx) / rx + np.abs(dy) / ry + np.abs(dz) / rz
    crys = d <= 1.0

    # Rich stepped amethyst shading: deep royal purple edges -> vibrant violet facets -> luminous orchid-white center
    r_core = np.sqrt((dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rz) ** 2)
    g.put(crys, M_GEM_PURPLE, COL_AMETHYST_DEEP)
    g.put(crys & (d <= 0.84), M_GEM_PURPLE, COL_AMETHYST_CORE)
    g.put(crys & (r_core <= 0.58), M_FX_PURPLE, COL_AMETHYST_HI)
    g.put(crys & (r_core <= 0.32), M_FX_PURPLE, COL_AMETHYST_SPARK)
    # Crisp stepped highlight bevel along central octahedral spine so 3D rhombus facets read sharply
    bevel = crys & (d >= 0.72) & ((np.abs(dx) < VOX * 1.15) | (np.abs(dy) < VOX * 1.15)) & (dz >= -0.02)
    g.put(bevel, M_FX_PURPLE, COL_AMETHYST_HI)

    # ONLY 7 fine, crisp tiny floating glowing purple/violet voxel cubes drifting lightly around & above
    purple_cubes = [
        ( 0.112,  0.030,  0.115, 1.05, COL_AMETHYST_HI),
        (-0.105, -0.025,  0.135, 1.20, COL_AMETHYST_SPARK),
        ( 0.045, -0.080,  0.175, 0.85, COL_AMETHYST_HI),
        (-0.040,  0.070,  0.185, 0.90, COL_AMETHYST_CORE),
        ( 0.120, -0.030, -0.015, 0.85, COL_AMETHYST_CORE),
        (-0.110,  0.040, -0.040, 0.95, COL_AMETHYST_HI),
        ( 0.068,  0.060, -0.095, 0.85, COL_AMETHYST_HI),
    ]
    for sx, sy, sz, sc, col in purple_cubes:
        hs = VOX * 0.88 * sc
        g.box(cx + sx, cy + sy, cz + sz, hs, hs, hs, M_FX_PURPLE, col)
    return g


def weapon_spell_focus(rig, role="show"):
    return _build_spell_focus_grid().to_blender("spell_focus", parent=rig.j["grip_r"], role=role)


# ---------------------------------------------------------------------------
# 11. Shield (Heater/Kite Shield with Riveted Gold Border & Fleur-de-lis)
# ---------------------------------------------------------------------------

def _build_shield_grid():
    # Built in shield local space: face normal = +Y, width = X, height = Z (center at 0,0,0)
    g = VoxGrid((-0.24, 0.24), (-0.08, 0.08), (-0.34, 0.34))
    # Heater/kite outline: gentle peaked top, curved tapering sides to a sharp point at bottom
    z_top = 0.27 - 0.14 * (g.X ** 2) / (0.20 ** 2) + 0.035 * np.maximum(0.0, 1.0 - np.abs(g.X) / 0.10)
    # Half-width as a function of Z
    u_z = np.clip((g.Z - (-0.31)) / 0.58, 0.0, 1.0)
    # Smooth kite/heater curve: pointed at bottom (u_z=0), broad shoulder at u_z=0.65..1.0
    hw = np.where(u_z < 0.68, 0.205 * ((u_z / 0.68) ** 0.68),
                  0.205 * (1.0 - 0.06 * ((u_z - 0.68) / 0.32)))
    inside = (g.Z >= -0.31) & (g.Z <= z_top) & (np.abs(g.X) <= hw)
    # Subtle cylindrical horizontal curve so the shield wraps naturally around the forearm
    curve_y = -0.045 * ((g.X / 0.205) ** 2)
    # Shield body thickness (wood/iron backing + royal-blue heraldic field)
    y_rel = g.Y - curve_y
    body = inside & (y_rel >= -0.018) & (y_rel <= 0.018)
    # Steel/iron backing (ore-tintable!)
    g.put(body & (y_rel < 0.0), M_STEEL, COL_STEEL_DARK, COL_STEEL_MID, 0.5)
    # Royal-blue heraldic front field with subtle vertical shading
    field_t = np.clip((g.Z + 0.31) / 0.60, 0.0, 1.0)
    g.put(body & (y_rel >= 0.0), M_CLOTH, COL_BLUE_DARK, COL_BLUE_HI, field_t)

    # Riveted gold border frame standing slightly proud (+Y)
    dist_edge = np.minimum(hw - np.abs(g.X), np.minimum(z_top - g.Z, g.Z - (-0.31)))
    rim = inside & (dist_edge <= 0.028) & (y_rel >= -0.018) & (y_rel <= 0.028)
    g.put(rim, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, np.clip((y_rel + 0.01) / 0.038, 0.0, 1.0))

    # Steel/iron outer edge trim (for ore-tint harmony with plate armor)
    outer_edge = inside & (dist_edge <= 0.010) & (y_rel >= -0.014) & (y_rel <= 0.024)
    g.put(outer_edge, M_STEEL, COL_STEEL_MID, COL_STEEL_EDGE, 0.7)

    # Diamond gold corner/apex bosses (top peak, bottom point, top-left, top-right)
    for bx, bz in ((0.0, 0.265), (0.0, -0.265), (-0.175, 0.205), (0.175, 0.205)):
        by = -0.045 * ((bx / 0.205) ** 2) + 0.022
        d_b = np.abs(g.X - bx) / 0.028 + np.abs(g.Y - by) / 0.018 + np.abs(g.Z - bz) / 0.032
        g.put(d_b <= 1.0, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 1.0 - d_b)
    # Sapphire accent gem in top diamond boss
    _diamond_gem(g, 0.0, 0.032, 0.265, 0.014, 0.012, 0.016, M_GEM_BLUE)

    # Leather arm straps on rear (-Y)
    for zs in (-0.07, 0.09):
        strap = (np.abs(g.Z - zs) <= 0.016) & (np.abs(g.X) <= 0.09) & (y_rel >= -0.045) & (y_rel <= -0.016)
        g.put(strap, M_LEATHER, COL_LEATHER_DARK, COL_LEATHER_MID, 0.5)
    return g


def _sample_skunk_logo():
    """Load skunk_season_logo.png, mask out center text & fishing hook, and return
    (ink_mask, white_stripe_mask) cropped tightly to the full skunk + circular tail."""
    img = bpy.data.images.load(_SKUNK_LOGO, check_existing=True)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # flip to top-down
    lum = 0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]
    ink = (lum < 0.48) & (px[..., 3] > 0.5)

    # Mask out ONLY center text ("SKUNK SEASON / TRAIL & AI CO.") and right-side fishing hook
    yy, xx = np.mgrid[0:h, 0:w]
    u, v = xx / float(w), yy / float(h)
    text_box = (u >= 0.235) & (u <= 0.775) & (v >= 0.432) & (v <= 0.818)
    hook_box = (u >= 0.775) & (u <= 0.960) & (v >= 0.402) & (v <= 0.542)
    ink[text_box | hook_box] = False

    # Identify enclosed/semi-enclosed white stripes & cheek/muzzle inside the upper skunk silhouette
    # (strictly above the open center circle: v < 0.395, bounded by black ink above AND below!)
    upper = v < 0.395
    ink_up = ink & upper
    has_above = np.maximum.accumulate(ink_up, axis=0)
    has_below = np.maximum.accumulate(ink_up[::-1], axis=0)[::-1]
    # Also allow horizontal enclosure for the white cheek/muzzle sweep on the right
    has_left = np.maximum.accumulate(ink_up, axis=1)
    has_right = np.maximum.accumulate(ink_up[:, ::-1], axis=1)[:, ::-1]
    white_in = (~ink) & upper & has_above & (has_below | (has_left & has_right & (v > 0.24) & (u > 0.58)))

    # Tight bounding box around the full skunk + sweeping circular tail
    ys, xs = np.nonzero(ink)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    return ink[y0:y1, x0:x1], white_in[y0:y1, x0:x1]


def _build_shield_crest_grid():
    """Quarter-voxel (VOX_CREST = U*0.25) proud crest of the full Skunk Season skunk + circular tail."""
    ink_img, white_img = _sample_skunk_logo()
    ih, iw = ink_img.shape

    # Crisp quarter-voxel grid covering the royal-blue heraldic field
    g = VoxGrid((-0.16, 0.16), (-0.04, 0.05), (-0.16, 0.20), step=VOX_CREST)
    # Viewed from front (+Y): vx = -g.X is viewer LEFT->RIGHT; vz = g.Z is DOWN->UP
    vx, vz = -g.X, g.Z
    curve_y = -0.045 * ((g.X / 0.205) ** 2)
    y_rel = g.Y - curve_y

    # Center squarely inside the royal-blue heraldic field with balanced margin inside the gold rim
    cx_v, cz_v = 0.0, 0.036
    crest_span = 0.248  # clean royal-blue margin on sides, top, and tapering bottom
    aspect = iw / float(ih)
    cw = crest_span if aspect >= 1.0 else crest_span * aspect
    ch = crest_span / aspect if aspect >= 1.0 else crest_span

    # Map world (vx, vz) -> logo pixel (ix, iy)
    fx = (vx - (cx_v - cw * 0.5)) / cw * iw
    fy = ((cz_v + ch * 0.5) - vz) / ch * ih
    in_bounds = (fx >= 0) & (fx < iw) & (fy >= 0) & (fy < ih)
    ix = np.clip(np.floor(fx).astype(np.int32), 0, iw - 1)
    iy = np.clip(np.floor(fy).astype(np.int32), 0, ih - 1)

    is_ink = in_bounds & ink_img[iy, ix]
    is_white = in_bounds & white_img[iy, ix]

    # 1-micro-voxel bright ivory-white outline around the outer perimeter of the black skunk + circular tail
    fg = is_ink | is_white
    dil = (
        np.roll(fg, 1, axis=0) | np.roll(fg, -1, axis=0) |
        np.roll(fg, 1, axis=2) | np.roll(fg, -1, axis=2)
    )
    is_rim = dil & ~fg

    # Mount proud on the curved shield front face (base shield front is y_rel <= 0.018)
    crest_front = (y_rel >= 0.017) & (y_rel <= 0.0255)
    rim_front = (y_rel >= 0.017) & (y_rel <= 0.0225)
    g.put(rim_front & is_rim, M_CLOTH, COL_SKUNK_WHITE)
    g.put(crest_front & is_ink, M_CLOTH, COL_SKUNK_BLACK)
    g.put(crest_front & is_white, M_CLOTH, COL_SKUNK_WHITE)
    return g


def build_shield_objects(name="shield", parent=None, loc=(0, 0, 0), rot=(0, 0, 0), role="show"):
    """Build both the half-voxel shield body and quarter-voxel Skunk Season crest."""
    objs = _build_shield_grid().to_blender(name, parent=parent, loc=loc, rot=rot, role=role)
    objs += _build_shield_crest_grid().to_blender(f"{name}_crest", parent=parent, loc=loc, rot=rot, role=role)
    return objs


def weapon_shield(rig, role="show"):
    # Mounted to left forearm (elbow_l): local +Y is shield front face, so rz=+44 deg points (-X, +Y) outward-left & forward!
    return build_shield_objects(
        "shield",
        parent=rig.j["elbow_l"],
        loc=(-0.088, 0.055, -0.175),
        rot=(math.radians(-22), math.radians(-8), math.radians(44)),
        role=role,
    )


# ---------------------------------------------------------------------------
# 12. Quiver (Back-Mounted Leather & Royal-Blue Fleur-de-lis Quiver + Arrows)
# ---------------------------------------------------------------------------

def _build_quiver_grid():
    # Built upright along Z in quiver local space (opening at +Z, bottom at -Z, back face at -Y)
    g = VoxGrid((-0.11, 0.11), (-0.11, 0.11), (-0.28, 0.44))
    # Slightly tapered cylindrical leather quiver body
    r_cyl = 0.062 + 0.014 * np.clip((g.Z + 0.24) / 0.46, 0.0, 1.0)
    rc = np.sqrt(g.X ** 2 + g.Y ** 2)
    body = (g.Z >= -0.24) & (g.Z <= 0.22) & (rc <= r_cyl)
    # Hollow interior near top mouth so arrows visibly emerge from inside!
    hollow = (g.Z >= 0.17) & (rc < r_cyl - 0.014)
    body = body & ~hollow
    l_grain = 0.5 + 0.5 * g.noise(seed=11.0, sx=2.0, sy=2.0, sz=2.0)
    g.put(body, M_LEATHER, COL_LEATHER_DARK, COL_LEATHER_HI, l_grain)

    # Royal-blue heraldic cloth wrap band around middle (z=-0.12..+0.12)
    wrap = body & (g.Z >= -0.12) & (g.Z <= 0.12) & (rc >= r_cyl - 0.012)
    g.put(wrap, M_CLOTH, COL_BLUE_DARK, COL_BLUE_HI, np.clip((g.Z + 0.12) / 0.24, 0.0, 1.0))

    # Riveted gold trim bands at mouth, wrap borders, and base
    for zb in (-0.22, -0.125, 0.125, 0.205):
        ring = (np.abs(g.Z - zb) <= 0.014) & (rc <= r_cyl + 0.008) & (rc >= r_cyl - 0.010)
        g.put(ring, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.7)

    # Gold Fleur-de-lis emblem on the outward (-Y) face of the quiver!
    em_m = (g.Y <= -(r_cyl - 0.012)) & (rc <= r_cyl + 0.009)
    fc = em_m & (g.Z >= -0.05) & (g.Z <= 0.08) & (np.abs(g.X) <= 0.016)
    fb = em_m & (np.abs(g.Z + 0.015) <= 0.010) & (np.abs(g.X) <= 0.036)
    fs = em_m & (np.abs(g.X) >= 0.016) & (np.abs(g.X) <= 0.048) & (g.Z >= -0.02) & (g.Z <= 0.05)
    g.put(fc | fb | fs, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.85)

    # Side leather strap loop
    g.capsule((0.068, 0.0, 0.14), (0.088, 0.0, -0.02), 0.010, 0.010, M_LEATHER, COL_LEATHER_MID)
    g.capsule((0.088, 0.0, -0.02), (0.066, 0.0, -0.16), 0.010, 0.010, M_LEATHER, COL_LEATHER_MID)

    # 7 arrows with dark hardwood shafts & crisp white/gold fletching poking out the top
    arrow_pos = [
        (0.0, 0.0, 0.40, 0.0),
        (-0.028, 0.018, 0.37, 0.6),
        (0.028, 0.015, 0.38, 1.3),
        (-0.026, -0.022, 0.36, 2.1),
        (0.026, -0.020, 0.39, 2.8),
        (0.0, 0.032, 0.35, 3.7),
        (0.0, -0.032, 0.37, 4.4),
    ]
    for ax, ay, z_top, ang in arrow_pos:
        # Slight fan-out at top
        tx, ty = ax * 1.35, ay * 1.35
        g.capsule((ax, ay, 0.16), (tx, ty, z_top), 0.0055, 0.0055, M_WOOD, COL_WOOD_MID, COL_WOOD_HI, 0.5)
        # Gold nock tip
        g.ell(tx, ty, z_top + 0.005, 0.008, 0.008, 0.008, M_GOLD, COL_GOLD_HI)
        # White feather fletching vanes (2 crossed vanes)
        for va in (ang, ang + math.pi * 0.5):
            dx, dy = math.cos(va) * 0.020, math.sin(va) * 0.020
            g.capsule((tx - dx, ty - dy, z_top - 0.045), (tx + dx, ty + dy, z_top - 0.045),
                      0.006, 0.006, M_CLOTH, COL_FLETCH_MID, COL_FLETCH_HI, 0.8)
            g.capsule((tx - dx * 0.85, ty - dy * 0.85, z_top - 0.022), (tx + dx * 0.85, ty + dy * 0.85, z_top - 0.022),
                      0.0055, 0.0055, M_CLOTH, COL_FLETCH_HI)
    return g


def weapon_quiver(rig, role="show"):
    # Back-mounted diagonally on chest: arrows poke over right shoulder (+X, +Z),
    # base rests near lower-left back (-X, -Z), safely clear of torso back (y = -0.145)
    return _build_quiver_grid().to_blender(
        "quiver",
        parent=rig.j["chest"],
        loc=(0.025, -0.155, 0.165),
        rot=(math.radians(8), math.radians(32), math.radians(0)),
        role=role,
    )


# ---------------------------------------------------------------------------
# 13. Spellbook (Thick Aged Arcane Tome Held OPEN in Left Hand)
# ---------------------------------------------------------------------------

def _build_spellbook_grid():
    # Built in open-book space: spine along Y (length 0.23m), pages splay open along +/-X,
    # open face pointing +Z (toward reader/sky), left hand cradles spine at (0, 0, -0.02)
    g = VoxGrid((-0.18, 0.18), (-0.14, 0.14), (-0.04, 0.12))
    # Splay angle: each cover tilts upward by ~24 degrees from horizontal spine
    ax = np.abs(g.X)
    slope = 0.42 * ax
    # Leather spine + splayed weathered dark-leather covers
    cover_z0 = slope - 0.016
    cover_z1 = slope
    cover = (ax <= 0.155) & (np.abs(g.Y) <= 0.118) & (g.Z >= cover_z0) & (g.Z <= cover_z1)
    # Rounded leather spine ridge along x=0
    spine = (ax <= 0.024) & (np.abs(g.Y) <= 0.120) & (g.Z >= -0.024) & (g.Z <= 0.010)
    l_n = 0.5 + 0.5 * g.noise(seed=17.0, sx=2.0, sy=2.0, sz=2.0)
    g.put(cover | spine, M_LEATHER, COL_LEATHER_DARK, COL_LEATHER_HI, l_n)

    # Riveted brass/gold corner brackets on all 4 outer corners + gold spine bands
    corners = cover & (ax >= 0.115) & (np.abs(g.Y) >= 0.080)
    g.put(corners, M_GOLD, COL_GOLD_DARK, COL_GOLD_HI, 0.75)
    for ys in (-0.075, 0.0, 0.075):
        s_band = spine & (np.abs(g.Y - ys) <= 0.010)
        g.put(s_band, M_GOLD, COL_GOLD_MID, COL_GOLD_HI, 0.7)

    # Thick splayed aged cream parchment page blocks with gentle arched open-page curve
    # Page top rises smoothly away from center crease then levels slightly
    arch = 0.026 * np.sin(np.clip(ax / 0.140, 0.0, 1.0) * math.pi)
    page_z0 = slope
    page_z1 = slope + 0.026 + arch * 0.65
    pages = (ax >= 0.006) & (ax <= 0.140) & (np.abs(g.Y) <= 0.104) & (g.Z >= page_z0) & (g.Z <= page_z1)
    # Subtle stepped page-edge shading along outer edges
    p_shade = np.clip((g.Z - page_z0) / np.maximum(page_z1 - page_z0, 1e-4), 0.0, 1.0)
    g.put(pages, M_CLOTH, COL_PARCHMENT_DARK, COL_PARCHMENT_HI, p_shade)
    # Center gutter crease
    gutter = (ax < 0.010) & (np.abs(g.Y) <= 0.102) & (g.Z >= 0.0) & (g.Z <= 0.020)
    g.put(gutter, M_CLOTH, COL_PARCHMENT_DARK)

    # Matte dark-brown / sepia ink script & arcane diagram markings (ZERO glow/emission!)
    top_surf = pages & (g.Z >= page_z1 - VOX * 1.15)
    # Left page: matte sepia-inked arcane circle diagram + crosshairs + caption line
    d_circ = np.sqrt((g.X + 0.075) ** 2 + (g.Y - 0.010) ** 2)
    ink_l = top_surf & (g.X < -0.018) & (
        (np.abs(d_circ - 0.036) <= VOX * 0.80) |
        ((np.abs(g.X + 0.075) <= VOX * 0.65) & (np.abs(g.Y - 0.010) <= 0.034)) |
        ((np.abs(g.Y + 0.056) <= VOX * 0.65) & (g.X >= -0.115) & (g.X <= -0.035))
    )
    g.put(ink_l, M_CLOTH, COL_INK_SEPIA)

    # Right page: matte sepia handwritten ink script rows + muted crimson illuminated initial
    row_y = np.abs(((g.Y + 0.08) % 0.028) - 0.014) < VOX * 0.58
    ink_r = top_surf & (g.X >= 0.028) & (g.X <= 0.118) & (g.Y >= -0.074) & (g.Y <= 0.030) & row_y
    g.put(ink_r, M_CLOTH, COL_INK_SEPIA)
    illum = top_surf & (g.X >= 0.034) & (g.X <= 0.068) & (g.Y >= 0.044) & (g.Y <= 0.078)
    g.put(illum, M_CLOTH, COL_INK_CRIMSON)
    header_line = top_surf & (g.X >= 0.076) & (g.X <= 0.118) & (np.abs(g.Y - 0.060) <= VOX * 0.65)
    g.put(header_line, M_CLOTH, COL_INK_SEPIA)
    return g


def weapon_spellbook(rig, role="show"):
    # Cradled OPEN in the left hand (hand_l / grip_l), pitched up so open pages face up & outward
    return _build_spellbook_grid().to_blender(
        "spellbook",
        parent=rig.j["grip_l"],
        loc=(0.0, 0.065, 0.035),
        rot=(math.radians(34), math.radians(-14), math.radians(-12)),
        role=role,
    )


# ---------------------------------------------------------------------------
# Public registry of all 13 redesigned weapons & offhands (+ offhand dagger)
# ---------------------------------------------------------------------------

def weapon_torch(rig, role="show"):
    """A hand torch held upright in the left hand: ash handle, pitch-soaked wrap, a teardrop of flame."""
    g = VoxGrid((-0.07, 0.07), (-0.07, 0.07), (-0.10, 0.36))
    wood = np.array((0.23, 0.13, 0.06), np.float32)
    wrap = np.array((0.16, 0.10, 0.06), np.float32)
    band = np.array((0.35, 0.24, 0.13), np.float32)
    g.cyl_z(-0.085, 0.150, 0.016, M_WOOD, wood, col2=wood * 1.5, t=(g.noise(3.0, 1.0, 1.0, 5.0) + 1.0) * 0.5)
    g.cyl_z(0.140, 0.200, 0.029, M_LEATHER, wrap, r1=0.036)
    g.cyl_z(0.146, 0.158, 0.034, M_LEATHER, band)
    g.cyl_z(0.180, 0.190, 0.037, M_LEATHER, band)
    flick = g.noise(7.0, 2.0, 2.0, 3.0) * 0.012
    u = np.clip((g.Z - 0.196) / 0.150, 0.0, 1.0)
    rad = 0.043 * np.sin(np.clip(u * 0.82 + 0.18, 0.0, 1.0) * math.pi) + 0.003
    lick = 0.016 * np.sin(g.Z * 70.0) * u
    d = np.sqrt((g.X - lick) ** 2 + g.Y ** 2) + flick
    flame = (g.Z >= 0.196) & (g.Z <= 0.346) & (d <= rad)
    g.put(flame, M_FLAME, np.array((0.95, 0.22, 0.02), np.float32))
    g.put(flame & (d <= rad * 0.68), M_FLAME, np.array((1.0, 0.55, 0.05), np.float32))
    g.put(flame & (d <= rad * 0.36) & (u < 0.6), M_FLAME, np.array((1.0, 0.92, 0.45), np.float32))
    return g.to_blender("torch", parent=rig.j["grip_l"], rot=(math.radians(14), math.radians(8), 0.0), role=role)


WEAPONS = {
    "torch": weapon_torch,
    "dagger": weapon_dagger,
    "dagger_offhand": weapon_dagger_offhand,
    "sword": weapon_sword,
    "battle_axe": weapon_battle_axe,
    "spear": weapon_spear,
    "mace": weapon_mace,
    "quarterstaff": weapon_quarterstaff,
    "mage_staff": weapon_mage_staff,
    "bardiche": weapon_bardiche,
    "bow": weapon_bow,
    "spell_focus": weapon_spell_focus,
    "shield": weapon_shield,
    "quiver": weapon_quiver,
    "spellbook": weapon_spellbook,
}

# Standalone grid builders (for studio lineup & inspection renders without a hero rig)
GRIDS = {
    "sword": _build_sword_grid,
    "dagger": _build_dagger_grid,
    "battle_axe": _build_battle_axe_grid,
    "spear": _build_spear_grid,
    "mace": _build_mace_grid,
    "quarterstaff": _build_quarterstaff_grid,
    "mage_staff": _build_mage_staff_grid,
    "shield": _build_shield_grid,
    "bardiche": _build_bardiche_grid,
    "bow": _build_bow_grid,
    "quiver": _build_quiver_grid,
    "spell_focus": _build_spell_focus_grid,
    "spellbook": _build_spellbook_grid,
}
