"""IdleRealm Hero V6 — Varying-Color Cloth Dye & Palette Engine.

Generates painterly, AgX-safe linear RGB cloth shading ramps (deep, shadow, mid,
light, trim, cord) from either curated RPG dye presets or arbitrary `#RRGGBB`
hex colors. All perceptual hue/saturation/lightness shifts are computed in sRGB
HSL space before converting to linear float32 via `hero_v6.sdf_core.srgb_to_lin`.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass
import random
import re

import numpy as np

from ..sdf_core import srgb_to_lin

# -----------------------------------------------------------------------------
# Clothing Part IDs (Canonical Hero V6 Modular Garment Slots)
# -----------------------------------------------------------------------------

PART_PANTS = 20
PART_SHIRT = 21
PART_GLOVES = 22
PART_HAT = 23

# -----------------------------------------------------------------------------
# Curated Medieval-Fantasy RPG Cloth Dye Presets (sRGB Hex)
# -----------------------------------------------------------------------------

DYE_PRESETS: dict[str, str] = {
    "linen": "#DED3C3",
    "cream": "#EAE0CE",
    "olive": "#58543B",
    "moss": "#465C3B",
    "forest": "#2F5638",
    "crimson": "#9C2C2A",
    "burgundy": "#6B222C",
    "rust": "#A34E2E",
    "ochre": "#C28A38",
    "sand": "#BFA982",
    "navy": "#29416B",
    "cobalt": "#345C94",
    "teal": "#2B666B",
    "slate": "#556270",
    "plum": "#5D3B68",
    "charcoal": "#3B3C40",
    "bark": "#734F37",
    "walnut": "#5A4234",
}

_HEX_RE = re.compile(r"^#?([0-9a-fA-F]{6})$")

# Painterly temperature anchors in normalized hue [0, 1)
_HUE_COOL = 0.65       # ~234 deg (indigo / cool shadow)
_HUE_WARM = 1.0 / 6.0  # 60 deg (sunlit warm yellow highlight peak)
_HUE_TRIM = 0.11       # ~40 deg (warm parchment / woven hemp trim)
_HUE_UMBER = 0.075     # ~27 deg (warm waxed leather / woven cord)


# -----------------------------------------------------------------------------
# Internal Color-Space Helpers
# -----------------------------------------------------------------------------

def _resolve_color(color: str) -> tuple[str, str]:
    """Resolve a preset name or `#RRGGBB` hex string to `(name, '#RRGGBB')`."""
    if not isinstance(color, str) or not color.strip():
        raise ValueError(f"Expected preset name or hex color string, got {color!r}")

    key = color.strip().lower()
    if key in DYE_PRESETS:
        return key, DYE_PRESETS[key].upper()

    m = _HEX_RE.match(color.strip())
    if m:
        hx = f"#{m.group(1).upper()}"
        return hx, hx

    raise ValueError(
        f"Unknown cloth dye {color!r}. Use a preset in DYE_PRESETS or a 6-digit '#RRGGBB' hex."
    )


def _hex_to_srgb_tuple(hex_str: str) -> tuple[float, float, float]:
    s = hex_str.lstrip("#")
    return (
        int(s[0:2], 16) / 255.0,
        int(s[2:4], 16) / 255.0,
        int(s[4:6], 16) / 255.0,
    )


def _hsv_to_lin(h: float, s: float, v: float) -> np.ndarray:
    """Convert normalized sRGB HSV (h in [0, 1), s, v in [0, 1]) to (3,) linear float32 RGB."""
    hh = h % 1.0
    ss = min(1.0, max(0.0, float(s)))
    vv = min(1.0, max(0.0, float(v)))
    r, g, b = colorsys.hsv_to_rgb(hh, ss, vv)
    lin = srgb_to_lin(np.array([r, g, b], dtype=np.float32))
    return np.clip(lin, np.float32(0.0), np.float32(1.0)).astype(np.float32)


def _hsl_to_lin(h: float, s: float, l: float) -> np.ndarray:
    """Convert normalized sRGB HSL (h in [0, 1), s, l in [0, 1]) to (3,) linear float32 RGB."""
    hh = h % 1.0
    ss = min(1.0, max(0.0, float(s)))
    ll = min(1.0, max(0.0, float(l)))
    r, g, b = colorsys.hls_to_rgb(hh, ll, ss)
    lin = srgb_to_lin(np.array([r, g, b], dtype=np.float32))
    return np.clip(lin, np.float32(0.0), np.float32(1.0)).astype(np.float32)


def _shift_hue_toward(h: float, target: float, max_step: float, pull: float = 0.35) -> float:
    """Smoothly shift hue `h` toward `target` along the shortest circular arc."""
    diff = (target - h + 0.5) % 1.0 - 0.5
    step = max(-max_step, min(max_step, diff * pull))
    return (h + step) % 1.0


def _auto_trim_hsl(h: float, s: float, l: float) -> tuple[float, float, float]:
    """Derive a clean, contrasting stitched cuff / collar / hatband color in sRGB HSL."""
    if l >= 0.62:
        # Light cloth (linen, cream, sand) -> warm earthy tanned-leather/woven border
        h_trim = _shift_hue_toward(h, _HUE_UMBER, max_step=0.06, pull=0.55)
        s_trim = min(0.55, max(0.24, s * 1.15 + 0.08))
        l_trim = max(0.24, l - 0.34)
        return h_trim, s_trim, l_trim

    if l <= 0.32:
        # Dark cloth (charcoal, navy, burgundy, walnut) -> lighter warm woven/hemp trim
        h_trim = _shift_hue_toward(h, _HUE_TRIM, max_step=0.14, pull=0.50)
        s_trim = min(0.32, max(0.10, s * 0.52))
        l_trim = min(0.76, l + 0.28)
        return h_trim, s_trim, l_trim

    # Golden/ochre midtones -> darker walnut/chestnut trim for strong visual separation
    if 0.07 <= h <= 0.16 and l >= 0.44:
        h_trim = _shift_hue_toward(h, _HUE_UMBER, max_step=0.05, pull=0.55)
        s_trim = min(0.52, max(0.28, s * 0.78))
        l_trim = max(0.20, l - 0.25)
        return h_trim, s_trim, l_trim

    # Saturated / cool / midtone fabrics -> crisp warm parchment / oatmeal woven trim
    h_trim = _shift_hue_toward(h, _HUE_TRIM, max_step=0.16, pull=0.55)
    s_trim = min(0.38, max(0.14, s * 0.48))
    l_trim = min(0.78, l + 0.24)
    return h_trim, s_trim, l_trim


def _auto_cord_hsl(h: float, s: float, l: float) -> tuple[float, float, float]:
    """Derive a dark woven lace / cord / stitching accent in sRGB HSL."""
    if l < 0.22:
        # Very dark cloth: dark warm umber leather cord stays subtly readable
        h_cord = _shift_hue_toward(h, _HUE_UMBER, max_step=0.20, pull=0.65)
        s_cord = min(0.30, max(0.18, s * 0.8 + 0.14))
        l_cord = max(0.11, min(0.19, l * 0.85 + 0.04))
        return h_cord, s_cord, l_cord

    h_cord = _shift_hue_toward(h, _HUE_UMBER, max_step=0.10, pull=0.50)
    s_cord = min(0.45, max(0.16, s * 0.70 + 0.08))
    l_cord = max(0.08, min(0.22, l * 0.34))
    return h_cord, s_cord, l_cord


# -----------------------------------------------------------------------------
# ClothDye Dataclass & Factory
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class ClothDye:
    """Linear-RGB cloth shading ramp and accent colors for a single dyed garment."""

    name: str
    base_hex: str
    deep: np.ndarray
    shadow: np.ndarray
    mid: np.ndarray
    light: np.ndarray
    trim: np.ndarray
    cord: np.ndarray

    def sample_ramp(self, tone: np.ndarray | float) -> np.ndarray:
        """Vectorized float32 cloth ramp sampling across `[deep, shadow, mid, light]`.

        Parameters
        ----------
        tone : array-like or float
            Normalized fold/lighting tone in `[0.0, 1.0]` of arbitrary shape `(...)`:
            `0.0 -> deep`, `1/3 -> shadow`, `2/3 -> mid`, `1.0 -> light`.

        Returns
        -------
        np.ndarray
            Linear RGB float32 array of shape `(..., 3)` with values in `[0.0, 1.0]`.
        """
        stops = np.stack((self.deep, self.shadow, self.mid, self.light), axis=0)
        t = np.clip(np.asarray(tone, dtype=np.float32), np.float32(0.0), np.float32(1.0))
        u = t * np.float32(3.0)
        idx0 = np.minimum(u.astype(np.int32), np.int32(2))
        frac = (u - idx0.astype(np.float32))[..., None]
        c0 = stops[idx0]
        c1 = stops[idx0 + 1]
        return (c0 + frac * (c1 - c0)).astype(np.float32)


def make_cloth_dye(
    color: str,
    trim_color: str | None = None,
    cord_color: str | None = None,
) -> ClothDye:
    """Build a painterly `ClothDye` ramp from a preset name or `#RRGGBB` hex string.

    Handles very light fabrics (`#EAE0CE`, `#F2ECE0`), rich saturated midtones
    (`#9C2C2A`, `#29416B`, `#FF6622`), and deep darks (`#3B3C40`, `#1E1E22`)
    without flattening highlights or clipping linear RGB outside `[0, 1]`.
    """
    name, base_hex = _resolve_color(color)
    r, g, b = _hex_to_srgb_tuple(base_hex)
    hv, sv, v = colorsys.rgb_to_hsv(r, g, b)
    hl, l, sl = colorsys.rgb_to_hls(r, g, b)

    # For near-achromatic colors, anchor hue toward cool slate so shadows pick up
    # a subtle cool depth instead of arbitrary red hue=0.0 drift.
    h_eff = _HUE_COOL if sv < 0.015 else hv

    # Perceptual sRGB HSV value curve: multiplicative near black, bounded near white
    delta_shadow = min(v * 0.28, 0.110 + 0.040 * v)
    delta_deep = min(v * 0.50, 0.200 + 0.060 * v)
    delta_light = min((1.0 - v) * 0.65, 0.115 + 0.025 * v)

    v_deep = max(0.0, v - delta_deep)
    v_shadow = max(0.0, v - delta_shadow)
    v_light = min(1.0, v + delta_light)

    # Painterly hue shifts: cool-shifted crevices/shadows, softly warmed lit ridges
    h_deep = _shift_hue_toward(h_eff, _HUE_COOL, max_step=0.032, pull=0.35)
    h_shadow = _shift_hue_toward(h_eff, _HUE_COOL, max_step=0.016, pull=0.30)
    light_hue_step = 0.018 * (1.0 - 0.55 * sv * v)
    h_light = _shift_hue_toward(h_eff, _HUE_WARM, max_step=light_hue_step, pull=0.30)

    # Saturation curve: richer shadows (never muddy grey), softly desaturated sunlit ridges
    if sv >= 0.02:
        s_deep = min(0.98, sv * 1.22 + 0.05)
        s_shadow = min(0.98, sv * 1.10 + 0.025)
        s_light = max(0.0, sv * (0.80 - 0.14 * v) - 0.015)
    else:
        s_deep = min(0.14, sv + 0.05)
        s_shadow = min(0.09, sv + 0.025)
        s_light = max(0.0, sv * 0.75)

    deep_lin = _hsv_to_lin(h_deep, s_deep, v_deep)
    shadow_lin = _hsv_to_lin(h_shadow, s_shadow, v_shadow)
    mid_lin = np.clip(
        srgb_to_lin(np.array([r, g, b], dtype=np.float32)),
        np.float32(0.0),
        np.float32(1.0),
    ).astype(np.float32)
    light_lin = _hsv_to_lin(h_light, s_light, v_light)

    h_hsl_eff = _HUE_COOL if sl < 0.015 else hl
    if trim_color is not None:
        _, trim_hex = _resolve_color(trim_color)
        tr, tg, tb = _hex_to_srgb_tuple(trim_hex)
        trim_lin = np.clip(
            srgb_to_lin(np.array([tr, tg, tb], dtype=np.float32)),
            np.float32(0.0),
            np.float32(1.0),
        ).astype(np.float32)
    else:
        th, ts, tl = _auto_trim_hsl(h_hsl_eff, sl, l)
        trim_lin = _hsl_to_lin(th, ts, tl)

    if cord_color is not None:
        _, cord_hex = _resolve_color(cord_color)
        cr, cg, cb = _hex_to_srgb_tuple(cord_hex)
        cord_lin = np.clip(
            srgb_to_lin(np.array([cr, cg, cb], dtype=np.float32)),
            np.float32(0.0),
            np.float32(1.0),
        ).astype(np.float32)
    else:
        ch, cs, cl = _auto_cord_hsl(h_hsl_eff, sl, l)
        cord_lin = _hsl_to_lin(ch, cs, cl)

    return ClothDye(
        name=name,
        base_hex=base_hex,
        deep=deep_lin,
        shadow=shadow_lin,
        mid=mid_lin,
        light=light_lin,
        trim=trim_lin,
        cord=cord_lin,
    )


# -----------------------------------------------------------------------------
# Harmonious NPC Outfit Color Randomizer
# -----------------------------------------------------------------------------

# Curated complementary / neutral-paired RPG tunic -> compatible (pants, gloves, hat) pools
_NPC_OUTFIT_SCHEMES: tuple[dict[str, tuple[str, ...]], ...] = (
    # 1. Classic Villager (light linen/cream/sand shirt + earthy trousers)
    {
        "shirt": ("linen", "cream", "sand"),
        "pants": ("walnut", "bark", "charcoal", "olive", "slate"),
        "gloves": ("walnut", "bark", "charcoal", "olive"),
        "hat": ("bark", "walnut", "olive", "moss", "ochre", "navy", "burgundy", "slate"),
    },
    # 2. Woodland Ranger / Herbalist (forest/moss/olive tunic + bark/walnut leathers)
    {
        "shirt": ("forest", "moss", "olive"),
        "pants": ("walnut", "bark", "charcoal", "sand"),
        "gloves": ("walnut", "bark", "charcoal"),
        "hat": ("forest", "moss", "bark", "walnut", "ochre", "olive"),
    },
    # 3. Harbor / Guard / Scholar (navy/cobalt/teal tunic + slate/charcoal/sand bottoms)
    {
        "shirt": ("navy", "cobalt", "teal"),
        "pants": ("charcoal", "slate", "walnut", "sand", "bark"),
        "gloves": ("charcoal", "walnut", "bark", "slate"),
        "hat": ("navy", "charcoal", "slate", "ochre", "bark", "sand"),
    },
    # 4. Crimson / Rust / Burgundy Adventurer (warm red/rust tunic + dark neutrals)
    {
        "shirt": ("crimson", "burgundy", "rust"),
        "pants": ("charcoal", "walnut", "slate", "bark", "sand"),
        "gloves": ("charcoal", "walnut", "bark"),
        "hat": ("charcoal", "walnut", "burgundy", "bark", "ochre", "slate"),
    },
    # 5. Merchant / Apothecary (ochre/plum/slate tunic + grounded neutral pairings)
    {
        "shirt": ("ochre", "plum", "slate"),
        "pants": ("charcoal", "walnut", "bark", "navy", "cream"),
        "gloves": ("walnut", "charcoal", "bark"),
        "hat": ("walnut", "charcoal", "plum", "slate", "ochre", "bark"),
    },
)


def _pick(seq: tuple[str, ...], rng) -> str:
    if isinstance(rng, np.random.Generator):
        return seq[int(rng.integers(0, len(seq)))]
    return rng.choice(seq)


def random_npc_outfit_colors(
    rng: np.random.Generator | random.Random | int | None = None,
) -> dict[str, str]:
    """Pick a harmonious, non-clashing RPG `(hat, shirt, gloves, pants)` preset palette.

    Parameters
    ----------
    rng : np.random.Generator | random.Random | int | None
        Optional random generator or integer seed for reproducible NPC wardrobes.

    Returns
    -------
    dict[str, str]
        Mapping with keys `("hat", "shirt", "gloves", "pants")` whose values are
        preset names in `DYE_PRESETS`.
    """
    if rng is None:
        gen = np.random.default_rng()
    elif isinstance(rng, (int, np.integer)):
        gen = np.random.default_rng(int(rng))
    else:
        gen = rng

    if isinstance(gen, np.random.Generator):
        scheme = _NPC_OUTFIT_SCHEMES[int(gen.integers(0, len(_NPC_OUTFIT_SCHEMES)))]
    else:
        scheme = gen.choice(_NPC_OUTFIT_SCHEMES)

    shirt = _pick(scheme["shirt"], gen)
    pants_pool = tuple(c for c in scheme["pants"] if c != shirt) or scheme["pants"]
    pants = _pick(pants_pool, gen)
    gloves = _pick(scheme["gloves"], gen)
    hat = _pick(scheme["hat"], gen)

    return {
        "hat": hat,
        "shirt": shirt,
        "gloves": gloves,
        "pants": pants,
    }
