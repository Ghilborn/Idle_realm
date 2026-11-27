"""Assemble and render IdleRealm Hero V6 Style #1 Cloth Clothing mockups.

Renders:
1. Full 13-view mockup pack for the primary Classic Adventurer colorway
   (shirt + hat + gloves + pants) including side-by-side vs male_b_cloth.png,
   head/hat/collar close-up, front/side/back ortho, and 8-dir in-game strip.
2. 4-panel varying-color studio lineup (`cloth_colorways.png`) demonstrating
   independent per-slot dye flexibility and bare-headed vs hatted silhouettes:
     - Classic Adventurer (Full 4-Piece: Linen / Olive / Bark Hat / Walnut Gloves)
     - Classic Adventurer (No Hat — direct silhouette check vs Tier B ref)
     - Crimson Woodsman (Crimson / Charcoal / Forest Hat / Ochre Gloves)
     - Royal Traveller (Navy / Sand / Plum Hat / Slate Gloves)

Usage (Blender 5.3 headless):
    A:/Tools/blender/blender.exe -b --python A:/IdleRealm/tools/blender/hero_v6/build_cloth_mockup.py -- \
        A:/IdleRealm/build/mockups/hero_v6_cloth_adventurer --samples=22
"""

from __future__ import annotations

import math
import os
import sys
import time
import numpy as np

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_BLENDER_DIR = os.path.dirname(_THIS_DIR)
if _BLENDER_DIR not in sys.path:
    sys.path.insert(0, _BLENDER_DIR)

from hero_v6.sdf_core import (
    MAT_CLOTH,
    MAT_EYE,
    MAT_HAIR,
    VoxelCanvas,
    bake_stylized_shading,
)
from hero_v6.body_physique import sculpt_male_body
from hero_v6.head_hair import sculpt_male_head_and_hair
from hero_v6.clothing import equip_cloth_outfit


def build_clothed_hero(
    *,
    pants_color: str | None = "olive",
    shirt_color: str | None = "linen",
    gloves_color: str | None = "walnut",
    hat_color: str | None = "bark",
    sash_color: str | None = "bark",
    hat_trim: str | None = "ochre",
    gloves_trim: str | None = "sand",
    clean_passes: int = 1,
) -> VoxelCanvas:
    """Build Hero V6 Male with modular Style #1 Adventurer Cloth equipped."""
    t0 = time.perf_counter()
    canvas = VoxelCanvas.from_bounds(
        xmin=-76.0,
        xmax=76.0,
        ymin=-56.0,
        ymax=56.0,
        zmin=0.0,
        zmax=304.0,
    )

    # Keep underwear=False when pants are worn so base shorts never interact with trousers.
    rig = sculpt_male_body(canvas, underwear=(pants_color is None), return_sdfs=True)
    sculpt_male_head_and_hair(canvas)

    equip_cloth_outfit(
        canvas,
        rig,
        style="adventurer",
        pants_color=pants_color,
        shirt_color=shirt_color,
        gloves_color=gloves_color,
        hat_color=hat_color,
        sash_color=sash_color,
        hat_trim=hat_trim,
        gloves_trim=gloves_trim,
    )

    # Protect delicate fine details (eyes, hair, cloth trims/laces/cuffs, toes, hands, face).
    _, _, gz = canvas.coords()
    protect = (
        (canvas.mat == MAT_EYE)
        | (canvas.mat == MAT_HAIR)
        | (canvas.mat == MAT_CLOTH)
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
        f"[HeroV6-Cloth] Built outfit (shirt={shirt_color}, pants={pants_color}, "
        f"hat={hat_color}, gloves={gloves_color}) in {dt:.2f}s | "
        f"height_v={st['height_v']} | solid={st['solid_voxels']:,} | exposed={st['exposed_voxels']:,}",
        flush=True,
    )
    return canvas


def _render_colorway_lineup(out_dir: str, samples: int = 20) -> str:
    """Render 4 distinct studio 3/4 colorways side by side into cloth_colorways.png."""
    import common as C
    from hero_v6.render_engine import (
        build_blender_mesh,
        render_view,
        setup_dark_studio_scene,
    )

    variants = [
        (
            "classic_full",
            dict(
                shirt_color="linen",
                sash_color="walnut",
                pants_color="olive",
                hat_color="bark",
                hat_trim="#A67B3E",
                gloves_color="walnut",
                gloves_trim="#8C6D4E",
            ),
        ),
        (
            "classic_nohat",
            dict(
                shirt_color="linen",
                sash_color="walnut",
                pants_color="olive",
                hat_color=None,
                hat_trim=None,
                gloves_color="walnut",
                gloves_trim="#8C6D4E",
            ),
        ),
        (
            "burgundy_mercenary",
            dict(
                shirt_color="#822626",
                sash_color="charcoal",
                pants_color="charcoal",
                hat_color="#353130",
                hat_trim="#9E7647",
                gloves_color="walnut",
                gloves_trim="#6B523E",
            ),
        ),
        (
            "royal_traveller",
            dict(
                shirt_color="navy",
                sash_color="#A87E3E",
                pants_color="sand",
                hat_color="#23375A",
                hat_trim="#B58A44",
                gloves_color="slate",
                gloves_trim="#8A939C",
            ),
        ),
    ]

    # Match render_engine.py studio_34 framing exactly (az=30 deg, el=16 deg, dist=4.6, ortho=2.12).
    az = math.radians(30.0)
    el = math.radians(16.0)
    dist = 4.6
    target = (0.0, 0.0, 0.84)
    cam_loc = (
        target[0] - dist * math.cos(el) * math.sin(az),
        target[1] - dist * math.cos(el) * math.cos(az),
        target[2] + dist * math.sin(el),
    )

    imgs = []
    for name, kwargs in variants:
        canvas = build_clothed_hero(**kwargs)
        scene = setup_dark_studio_scene(samples=samples)
        build_blender_mesh(canvas, target_world_height=1.65)
        p = os.path.join(out_dir, f"colorway_{name}.png")
        render_view(scene, p, cam_loc, target, res=(480, 780), ortho_scale=2.12)
        imgs.append(C.load_rgba(p))

    # Stitch cleanly side by side with subtle dark divider bars.
    pad = 12
    h, w = imgs[0].shape[:2]
    total_w = len(imgs) * w + (len(imgs) + 1) * pad
    total_h = h + 2 * pad
    board = np.zeros((total_h, total_w, 4), dtype=np.float32)
    board[..., :3] = np.array([0.11, 0.115, 0.125], dtype=np.float32)
    board[..., 3] = 1.0

    for i, im in enumerate(imgs):
        x0 = pad + i * (w + pad)
        board[pad:pad + h, x0:x0 + w] = im

    out_path = os.path.join(out_dir, "cloth_colorways.png")
    C.save_rgba(board, out_path)
    print(f"[HeroV6-Cloth] Saved 4-colorway lineup: {out_path}", flush=True)
    return out_path


def _parse_args(argv: list[str]):
    args = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    out_dir = "A:/IdleRealm/build/mockups/hero_v6_cloth_adventurer"
    samples = 22
    render_ingame = True
    render_lineup = True
    ref_crop = "A:/IdleRealm/reference_art/characters/hero_itemization_refs/male_b_cloth.png"

    for a in args:
        if a.startswith("--samples="):
            samples = int(a.split("=", 1)[1])
        elif a == "--no-ingame":
            render_ingame = False
        elif a == "--no-lineup":
            render_lineup = False
        elif not a.startswith("-"):
            out_dir = a

    return out_dir, samples, render_ingame, render_lineup, ref_crop


def main():
    out_dir, samples, render_ingame, render_lineup, ref_crop = _parse_args(sys.argv)
    os.makedirs(out_dir, exist_ok=True)

    # 1. Primary Classic Adventurer full mockup pack (shirt + hat + gloves + pants).
    canvas = build_clothed_hero(
        shirt_color="linen",
        sash_color="walnut",
        pants_color="olive",
        hat_color="bark",
        hat_trim="#A67B3E",
        gloves_color="walnut",
        gloves_trim="#8C6D4E",
    )

    from hero_v6.render_engine import render_mockup_pack

    t0 = time.perf_counter()
    meta = render_mockup_pack(
        canvas,
        out_dir=out_dir,
        ref_crop_path=ref_crop if os.path.exists(ref_crop) else None,
        samples=samples,
        render_ingame=render_ingame,
    )
    print(
        f"[HeroV6-Cloth] Primary pack rendered in {time.perf_counter() - t0:.1f}s | "
        f"quads={meta.get('quad_count', 0):,} | height_v={meta.get('height_v')}",
        flush=True,
    )

    # 2. Multi-colorway + no-hat studio lineup proving varying-color flexibility.
    if render_lineup:
        t1 = time.perf_counter()
        _render_colorway_lineup(out_dir, samples=max(16, samples - 4))
        print(
            f"[HeroV6-Cloth] 4-colorway lineup rendered in {time.perf_counter() - t1:.1f}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
