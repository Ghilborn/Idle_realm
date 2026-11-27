"""IdleRealm Hero V6 — Modular Clothing & Dye Package.

Registry-driven modular clothing architecture built to support both hero
itemization (independent per-slot colors & styles) and randomized NPC outfit
generation.
"""

from __future__ import annotations

from .adventurer_hat_gloves import equip_adventurer_gloves, equip_adventurer_hat
from .adventurer_torso_legs import equip_adventurer_pants, equip_adventurer_shirt
from .dye_system import (
    DYE_PRESETS,
    PART_GLOVES,
    PART_HAT,
    PART_PANTS,
    PART_SHIRT,
    ClothDye,
    make_cloth_dye,
    random_npc_outfit_colors,
)

# Style registry: each slot maps style_name -> sculptor callable.
CLOTH_STYLES = {
    "pants": {
        "adventurer": equip_adventurer_pants,
    },
    "shirt": {
        "adventurer": equip_adventurer_shirt,
    },
    "gloves": {
        "adventurer": equip_adventurer_gloves,
    },
    "hat": {
        "adventurer": equip_adventurer_hat,
    },
}


def equip_cloth_outfit(
    canvas,
    rig: dict,
    *,
    style: str = "adventurer",
    pants_color: str | None = "olive",
    shirt_color: str | None = "linen",
    gloves_color: str | None = "walnut",
    hat_color: str | None = "bark",
    pants_trim: str | None = None,
    shirt_trim: str | None = None,
    sash_color: str | None = None,
    gloves_trim: str | None = None,
    hat_trim: str | None = None,
    pants_style: str | None = None,
    shirt_style: str | None = None,
    gloves_style: str | None = None,
    hat_style: str | None = None,
) -> None:
    """Equip any modular subset of cloth slots with independent colors & styles.

    Pass `None` for any `*_color` to leave that slot unequipped.
    """
    if pants_color is not None:
        fn = CLOTH_STYLES["pants"][pants_style or style]
        fn(canvas, rig, color=pants_color, trim_color=pants_trim)
    if shirt_color is not None:
        fn = CLOTH_STYLES["shirt"][shirt_style or style]
        fn(canvas, rig, color=shirt_color, trim_color=shirt_trim, sash_color=sash_color)
    if gloves_color is not None:
        fn = CLOTH_STYLES["gloves"][gloves_style or style]
        fn(canvas, rig, color=gloves_color, trim_color=gloves_trim)
    if hat_color is not None:
        fn = CLOTH_STYLES["hat"][hat_style or style]
        fn(canvas, rig, color=hat_color, trim_color=hat_trim)


__all__ = [
    "PART_PANTS",
    "PART_SHIRT",
    "PART_GLOVES",
    "PART_HAT",
    "DYE_PRESETS",
    "CLOTH_STYLES",
    "ClothDye",
    "make_cloth_dye",
    "random_npc_outfit_colors",
    "equip_adventurer_pants",
    "equip_adventurer_shirt",
    "equip_adventurer_gloves",
    "equip_adventurer_hat",
    "equip_cloth_outfit",
]
