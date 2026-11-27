"""Assemble and render IdleRealm Hero V6 (300 voxels tall, stylized JRPG base).

Usage (Blender 5.3 headless):
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/build_hero_v6.py -- \
        A:/IdleRealm/build/mockups/hero_v6_male_a --samples=20
"""

from __future__ import annotations

import os
import sys
import time
import numpy as np

# Ensure tools/blender is on sys.path so `hero_v6` imports cleanly under Blender Python.
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (
    MAT_EYE,
    MAT_HAIR,
    VoxelCanvas,
    bake_stylized_shading,
)
from hero_v6.body_physique import sculpt_male_body
from hero_v6.head_hair import sculpt_male_head_and_hair


def build_male_hero_a(underwear: bool = True, clean_passes: int = 1) -> VoxelCanvas:
    """Build the complete 300-voxel Male Hero V6 Figure A canvas."""
    t0 = time.perf_counter()
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0,
        xmax=76.0,
        ymin=-56.0,
        ymax=56.0,
        zmin=0.0,
        zmax=304.0,
    )

    sculpt_male_body(canvas, underwear=underwear)
    sculpt_male_head_and_hair(canvas)

    # Protect delicate fine features (eyes, spiky hair tips, fingers, toes, face) during surface cleanup.
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_HAIR)
        | (gz < 10.0)
        | ((gz >= 104.0) & (gz <= 136.0))
        | ((gz >= 224.0) & (gz <= 258.0))
    )
    if clean_passes > 0:
        canvas.clean(protect_mask=protect, passes=clean_passes)

    bake_stylized_shading(canvas)

    dt = time.perf_counter() - t0
    st = canvas.stats()
    print(
        f"[HeroV6] Built Male Figure A in {dt:.2f}s | "
        f"height_v={st['height_v']} (exact300={st['height_v'] == 300}) | "
        f"solid={st['solid_voxels']:,} | exposed={st['exposed_voxels']:,}",
        flush=True,
    )
    return canvas


def _parse_args(argv: list[str]):
    if "--" in argv:
        args = argv[argv.index("--") + 1:]
    else:
        args = argv[1:]

    out_dir = "A:/IdleRealm/build/mockups/hero_v6_male_a"
    samples = 20
    render_ingame = True
    underwear = True
    ref_crop = "A:/IdleRealm/reference_art/characters/hero_itemization_refs/male_a_underwear.png"

    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a == "--no-ingame":
            render_ingame = False
        elif a == "--bare":
            underwear = False
        elif a.startswith("--ref="):
            ref_crop = a.split("=", 1)[1]
        elif not a.startswith("-"):
            out_dir = a

    return out_dir, samples, render_ingame, underwear, ref_crop


def main():
    out_dir, samples, render_ingame, underwear, ref_crop = _parse_args(sys.argv)
    os.makedirs(out_dir, exist_ok=True)

    canvas = build_male_hero_a(underwear=underwear)

    from hero_v6.render_engine import render_mockup_pack

    t_ren = time.perf_counter()
    meta = render_mockup_pack(
        canvas,
        out_dir=out_dir,
        ref_crop_path=ref_crop if os.path.exists(ref_crop) else None,
        samples=samples,
        render_ingame=render_ingame,
    )
    dt_ren = time.perf_counter() - t_ren
    print(
        f"[HeroV6] Rendered mockup pack to {out_dir} in {dt_ren:.1f}s | "
        f"quads={meta.get('quad_count', 0):,} | height_v={meta.get('height_v')}",
        flush=True,
    )


if __name__ == "__main__":
    main()
