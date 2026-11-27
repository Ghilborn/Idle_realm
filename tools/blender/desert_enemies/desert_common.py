"""Desert Enemies — Shared Voxel Sculpting Helpers & Palettes (A 2.0, VOX_SIZE = 0.012).

Canonical Coordinate Contract (1 unit = 1 voxel, VOX_SIZE = 0.012u -> ~138v = 1.656u):
    - -Y: front facing viewer
    - +Y: back
    - +X: character's anatomical left (viewer's right in front view)
    - -X: character's anatomical right (viewer's left in front view)
    - +Z: up (Z = 0 ground plane)
"""

from __future__ import annotations

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (
    VoxelCanvas,
    MAT_EMPTY,
    MAT_SKIN,
    MAT_HAIR,
    MAT_EYE,
    MAT_CLOTH,
    MAT_LEATHER,
    MAT_STEEL,
    MAT_GOLD,
    MAT_EMISSIVE,
    hex_to_lin,
    smin,
    smax,
    sd_sphere,
    sd_ellipsoid,
    sd_rotated_ellipsoid,
    sd_capsule,
    sd_tapered_capsule,
    sd_elliptic_capsule,
    sd_box,
    sd_rounded_box,
    sd_curved_tuft,
)
from meadow_undead.humanoids.undead_common import (
    VOX_SIZE,
    mottled_fill,
)

# Material aliases (HeroV6 Principled BSDF materials)
MAT_CHITIN = MAT_LEATHER     # Semi-glossy segmented chitin carapace
MAT_SCALE = MAT_SKIN         # Reptilian scales with subtle sheen
MAT_RAG = MAT_CLOTH          # Matte desert linen / tattered wraps
MAT_IRON = MAT_STEEL         # Curved blades & spear tips
MAT_BRONZE = MAT_GOLD        # Desert bronze/gold armor trim & ornaments
MAT_WOOD = MAT_LEATHER       # Spear shafts & shaman staff
MAT_VENOM = MAT_EMISSIVE     # Glowing emerald venom stinger / staff orb / vial

# -----------------------------------------------------------------------------
# Desert Enemy Palettes (Sun-Baked & High-Contrast on Desert Sand #c8a86b)
# -----------------------------------------------------------------------------

# Giant Scorpion: dark burnt-amber / obsidian carapace, sandy underside, emerald venom
SCORP_CARAPACE_PAL = ["#1c130e", "#2d1c12", "#472916", "#63381c", "#824b24"]
SCORP_JOINT_PAL = ["#382417", "#523520", "#6e482b", "#8a5c38"]
SCORP_BELLY_PAL = ["#6b5336", "#8c6f4a", "#ad8c5f", "#c9a878"]
SCORP_VENOM_PAL = ["#148f42", "#22c95b", "#4ef07c", "#9effa8"]

# Dune Walker (Ref: dune_brigand_ref.jpg)
SAND_TUNIC_PAL = ["#6b5438", "#8a6e4a", "#a8895e", "#c4a574", "#d9bc8c"]
SAND_HOOD_PAL = ["#5c472f", "#7a6040", "#997a52", "#b59567"]
MASK_DARK_PAL = ["#161518", "#232126", "#333038", "#45414b"]
LEATHER_DARK_PAL = ["#261910", "#3a2618", "#523622", "#6b482e"]
TROUSER_DARK_PAL = ["#242120", "#353130", "#494341", "#5e5653"]
SKIN_TAN_PAL = ["#6e472f", "#8a5c3e", "#a6714f", "#bd8660"]
SCIMITAR_PAL = ["#464d57", "#636c7a", "#8590a0", "#aab6c7", "#ced8e6"]
VIAL_GREEN_PAL = ["#1c6e3d", "#2c9e58", "#48cf78", "#88f0a8"]

# Ophidians (Ref: ophidian_warrior_ref.jpg + crimson/gold shaman motif from ophidian_ornate_ref.jpg)
OPHID_SCALE_PAL = ["#1f301b", "#2d4526", "#3f5e33", "#547842", "#6d9454"]
OPHID_DARK_SCALE_PAL = ["#152113", "#20331c", "#2e4727", "#3f5e34"]
OPHID_BELLY_PAL = ["#7a6946", "#9c875c", "#bfa875", "#dbc592", "#ede0b4"]
OPHID_ARMOR_PAL = ["#331d12", "#4d2c1b", "#6b3e26", "#875133"]
BRONZE_GOLD_PAL = ["#5c431e", "#826029", "#a87f38", "#cfa34c", "#e8c46e"]
SILVER_SCALE_PAL = ["#4d545e", "#6e7785", "#939ead", "#bac4d4"]
CRIMSON_SASH_PAL = ["#380d12", "#59151c", "#7d1f28", "#a12c36"]
STAFF_WOOD_PAL = ["#241810", "#382518", "#4f3523", "#694730"]
SLING_PAL = ["#473624", "#664e34", "#856746", "#a3815b"]
STONE_PAL = ["#4a4a4e", "#66666b", "#85858c", "#a3a3ab"]
