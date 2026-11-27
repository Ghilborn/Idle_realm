"""Swamp Enemies — Shared Voxel Sculpting Helpers & Palettes (A 2.0, VOX_SIZE = 0.012).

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
    bake_undead_tactile_shading,
)
from meadow_neon_v2.animals.voxel_sculpt import (
    value_noise_3d,
    fbm_fur_noise,
    palette_lookup,
    palette_quantized,
    add_stepped_fur_shell,
    add_tapered_limb,
    add_curved_spike,
    add_voxel_polyline,
    bake_animal_tactile_shading,
)

# Material aliases (HeroV6 Principled BSDF materials)
MAT_SCALE = MAT_SKIN         # Reptilian scales / pale weathered skin
MAT_FUR = MAT_HAIR           # Shaggy dense moose fur
MAT_BONE = MAT_SKIN          # Matte pale ivory fangs, palmate antlers, teeth (no metallic sheen)
MAT_HORN = MAT_LEATHER       # Dark keeled spines, hooves, leather wraps
MAT_RAG = MAT_CLOTH          # Tattered dark loincloth, undead robes
MAT_FLESH = MAT_SKIN         # Crimson mouth interior, pale cannibal flesh
MAT_GLOW = MAT_EMISSIVE      # Bright necromantic green Lich eyes / flames / sparks

# -----------------------------------------------------------------------------
# Swamp Enemy Palettes (Matched to reference_art/enemies/swamp/swamp_enemies_reference.jpg)
# -----------------------------------------------------------------------------

# 1. Giant Serpent — mottled dark-espresso & warm-ochre viper/cobra with spiky dorsal spines
SERPENT_DARK_SCALE_PAL = ["#1c1510", "#2a2018", "#3d2e21", "#523e2c"]
SERPENT_OCHRE_SCALE_PAL = ["#6b4f31", "#8c6940", "#ad8552", "#c79e66", "#d9b57e"]
SERPENT_BELLY_PAL = ["#8f744c", "#ad8f60", "#c9ab78", "#dec390", "#edd7ab"]
SERPENT_SPINE_PAL = ["#15100d", "#241b15", "#382a20", "#4f3c2d"]
SERPENT_MOUTH_PAL = ["#4f121a", "#751b27", "#9c2737", "#bd3a4c"]
SERPENT_FANG_PAL = ["#bfb4a2", "#dbd1bf", "#f2eadc"]
SERPENT_TONGUE_PAL = ["#241016", "#3d1822", "#592230"]
SERPENT_EYE_HEX = "#e8a828"

# 2. Swamp Cannibal — crouching/knuckle-crawling gaunt feral semi-humanoid
CANNIBAL_SKIN_PAL = ["#6e5e54", "#8a786b", "#a69385", "#bfa999", "#d4c1b0"]
CANNIBAL_SCAR_PAL = ["#422622", "#5e3630", "#7a4940"]
CANNIBAL_PAINT_PAL = ["#121011", "#1f1b1d", "#302a2c"]
CANNIBAL_RAG_PAL = ["#161414", "#24201f", "#362f2d", "#4a413e"]
CANNIBAL_WRAP_PAL = ["#1c1816", "#2b2420", "#3d332d", "#52443c"]
CANNIBAL_TOOTH_PAL = ["#b8ae9c", "#d6ccb8", "#ebe3d3"]

# 3. Swamp Lich — exact Shade model recolored to bright necromantic green
LICH_ROBE_PAL = ["#0a1a10", "#112b1b", "#1a4228", "#255e38", "#35804d"]
LICH_ROBE_TRIM_PAL = ["#16632a", "#24993f", "#38d157", "#6eff7e"]
LICH_VOID_HEX = "#050d08"
LICH_SKULL_PAL = ["#1b291f", "#2e4534", "#486b50", "#6c9475", "#9bc2a3"]
LICH_CLAW_PAL = ["#247a36", "#3db854", "#68eb7b", "#b8ffc0"]
LICH_EYE_GLOW_HEX = "#39ff14"
LICH_EYE_CORE_HEX = "#e8ffdf"
LICH_FLAME_OUTER_PAL = ["#0a3d14", "#126322", "#1c8f32"]
LICH_FLAME_MID_PAL = ["#18a334", "#29d648", "#48f762", "#75ff88"]
LICH_FLAME_CORE_PAL = ["#6eff7a", "#a3ffa8", "#dcffd9"]
LICH_SPARK_PAL = ["#b0ffaa", "#42f554", "#1cb838"]

LICH_FX_RIBBON_OUTER = ["#0c4a18", "#167326", "#209c35"]
LICH_FX_RIBBON_MID = ["#24b83e", "#3de358", "#5eff72"]
LICH_FX_RIBBON_CORE = ["#a8ffad", "#d4ffd4", "#f0ffed"]
LICH_FX_RIBBON_DIM = ["#3de358", "#75ff88", "#b3ffb8"]
LICH_FX_CRESCENT_WAKE = ["#0a4515", "#146e24", "#1f9934"]
LICH_FX_CRESCENT_MID = ["#1fb338", "#36e052", "#5cff70", "#8aff96"]
LICH_FX_CRESCENT_LEAD = ["#a3ffab", "#d4ffd4", "#f2ffef"]
LICH_FX_CRESCENT_FRAC = ["#6bff7d", "#abffb3", "#d9ffdc"]
LICH_FX_SPARKS = ["#e6ffe8", "#c4ffc8", "#5cff70", "#3de358", "#24b83e", "#167326"]

# 4. Swamp Moose — massive shaggy dark-umber bull moose with wide cream palmate antlers
MOOSE_FUR_PAL = ["#221710", "#332318", "#473121", "#5e422c", "#755439", "#8c6747"]
MOOSE_DARK_PAL = ["#140e0a", "#1f150f", "#2e2017", "#3f2c1f"]
MOOSE_ANTLER_PAL = ["#7a6140", "#9c7f57", "#bda073", "#d6bd92", "#ead6b2"]
MOOSE_HOOF_PAL = ["#100d0b", "#1c1714", "#2b241f"]
MOOSE_NOSE_HEX = "#1a1310"
MOOSE_EYE_HEX = "#14100d"
