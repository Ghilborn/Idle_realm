"""Kit v3 catalogue: the kit v2 sheets and ids (kit2_families.CATALOG through kit3_pieces), plus what kit v3 adds
per piece (docs/art/building_kit_v3.md):

  context(sheet, pid, meta) -> Ctx: the standard neighbourhood the piece is rendered in (approach C), which of
      those neighbours also cast in the shadow pass (only with a partition; vertical walls cast alone, since the
      ground shadows of neighbouring wall planes never overlap), the proxy wall bodies under roofs, the ground height, the
      shadow partition (edge runs and roof slices: each sprite keeps the shadow that falls inside its own cell
      interval along the run, so a run of pieces tiles to the run's real shadow) and the glow context (lit edge
      pieces: the same piece at +-1, for the share-normalised glow).
  OMIT: ids kit v3 leaves out on purpose (trees, shrubs, hedges: owner, G7).
  scene(): the Garden District remodel's native builders (kit3_style) for the sheets they cover, else kit v2's.
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import kit3_pieces as P  # noqa: E402
import kit3_style as ST  # noqa: E402
import kit3_props as PR  # noqa: E402
import kit3_dungeon as DG  # noqa: E402
import kit3_cemetery as CM  # noqa: E402
import kit3_camp as CP  # noqa: E402
import kit3_stations as STN  # noqa: E402
import kit3_bog_dungeon as BD  # noqa: E402

FAM, CAT = P.FAM, P.CAT
SHEETS = list(FAM.CATALOG) + list(DG.SHEETS) + list(CM.SHEETS) + list(CP.SHEETS) + list(STN.SHEETS) + list(BD.SHEETS)
OMIT = {"greenery": ("tree_", "shrub_", "hedge")}
PLASTER = (0.80, 0.74, 0.64)          # proxy wall body under roofs (only seen as bounce / shadow catcher)

# batches for kit_render_all.sh --v3 (each <= ~15 min on the 4 GB card; see the doc for measured times)
BATCHES = {
    "c01": ["walls_common"], "c02": ["roofs_common"], "c03": ["props"], "c04": ["greenery", "dressing"],
    "c05": ["walls_slum"], "c06": ["walls_farm"], "c07": ["walls_wealthy"], "c08": ["walls_civic"],
    "c09": ["walls_castle"], "c10": ["roofs_slum"], "c11": ["roofs_wealthy"], "c12": ["roofs_civic"],
    "c13": ["roofs_castle"], "c14": ["roofs_farm"], "c15": ["furniture"], "c16": ["terrain"], "c17": ["fort"],
    "c18": ["docks_farm"],
    "c19": ["dungeon_stone"], "c20": ["dungeon_props"],
    "c21": ["cemetery"],
    "c22": ["camp"],
    "c23": ["bog_dungeon"],
}
PILOT = ["c01", "c02", "c03", "c04"]


def district(sheet):
    """(district of the sheet's walls / roofs, config name of its builders)."""
    d = sheet.split("_", 1)[1] if sheet.startswith(("walls_", "roofs_")) else "common"
    return d, ("castle_hall" if sheet == "roofs_castle" else d)


_LISTS = {}


def pieces(sheet):
    if sheet not in _LISTS:
        if DG.has(sheet):
            _LISTS[sheet] = DG.pieces(sheet)
        elif CM.has(sheet):
            _LISTS[sheet] = CM.pieces(sheet)
        elif CP.has(sheet):
            _LISTS[sheet] = CP.pieces(sheet)
        elif STN.has(sheet):
            _LISTS[sheet] = STN.pieces(sheet)
        elif BD.has(sheet):
            _LISTS[sheet] = BD.pieces(sheet)
        else:
            om = OMIT.get(sheet, ())
            _LISTS[sheet] = [p for p in FAM.CATALOG[sheet]() if not p[0].startswith(om)]
    return _LISTS[sheet]


def omitted(sheet):
    if DG.has(sheet) or CM.has(sheet) or CP.has(sheet) or STN.has(sheet) or BD.has(sheet):
        return []
    om = OMIT.get(sheet, ())
    return sorted(p[0] for p in FAM.CATALOG[sheet]() if om and p[0].startswith(om))


_SCN = {}


def scene(sheet, pid):
    """Built (cached) kit v2 scene of a piece at kit v3 density."""
    key = (sheet, pid)
    if key not in _SCN:
        if DG.has(sheet):
            nb = DG.builder(sheet, pid)
            if nb is None:
                raise KeyError(f"Unknown dungeon piece: {sheet}/{pid}")
            _SCN[key] = nb()
            return _SCN[key]
        if CM.has(sheet):
            nb = CM.builder(sheet, pid)
            if nb is None:
                raise KeyError(f"Unknown cemetery piece: {sheet}/{pid}")
            _SCN[key] = nb()
            return _SCN[key]
        if STN.has(sheet):
            nb = STN.builder(sheet, pid)
            if nb is None:
                raise KeyError(f"Unknown station piece: {sheet}/{pid}")
            _SCN[key] = nb()
            return _SCN[key]
        if CP.has(sheet):
            nb = CP.builder(sheet, pid)
            if nb is None:
                raise KeyError(f"Unknown camp piece: {sheet}/{pid}")
            _SCN[key] = nb()
            return _SCN[key]
        if BD.has(sheet):
            nb = BD.builder(sheet, pid)
            if nb is None:
                raise KeyError(f"Unknown bog_dungeon piece: {sheet}/{pid}")
            sc = nb()
            sc.glow_albedo = True
            _SCN[key] = sc
            return _SCN[key]
        b = {p[0]: p[1] for p in pieces(sheet)}.get(pid)
        if b is None:
            b = {p[0]: p[1] for p in FAM.CATALOG[sheet]()}[pid]
        if isinstance(b, str):
            return scene(sheet, b[1:])
        # Garden District remodel (kit3_style): native builders for the sheets it covers; KIT3_NATIVE=0 forces the
        # kit v2 designs (the G9 pilot look) for comparison
        nb = ST.builder(sheet, pid) if ST.has(sheet) and os.environ.get("KIT3_NATIVE", "1") != "0" else None
        if nb is None and os.environ.get("KIT3_NATIVE", "1") != "0":
            nb = PR.builder(sheet, pid)       # props, dressing, planters, furniture, terrain, docks (kit3_props.py)
        _SCN[key] = nb() if nb is not None else b()
    return _SCN[key]


def has(sheet, pid):
    if DG.has(sheet):
        return DG.builder(sheet, pid) is not None
    if CM.has(sheet):
        return CM.builder(sheet, pid) is not None
    if STN.has(sheet):
        return STN.builder(sheet, pid) is not None
    if CP.has(sheet):
        return CP.builder(sheet, pid) is not None
    if BD.has(sheet):
        return BD.builder(sheet, pid) is not None
    return pid in {p[0] for p in FAM.CATALOG[sheet]()}


class Ctx:
    def __init__(self):
        self.parts = []      # (sheet, pid, dx, dy, dz, role)  role "n": neighbour (also casts), "c": catcher only
        self.boxes = []      # (x0, x1, y0, y1, z0, z1, rgb)
        self.ground = 0.0
        self.shadow = True
        self.part_axis = None   # (axis 0/1, lo, hi) shadow partition along a run
        self.glow_copies = []   # (dx, dy) copies of the piece itself in the glow context
        self.facing = None
        self.body_part = None   # wall runs: body shadow cast with the run neighbours, partitioned to the own cell
        self.lamp_color = None  # optional RGB tuple for glow point lamps (default warm amber)
        self.glow_boost = None  # optional lamp energy multiplier override


def _along(f):
    return (1, 0) if f == "L" else (0, 1)


def _rot_rect(x0, x1, y0, y1, r):
    pts = [(x0, y0), (x1, y1)]
    for _ in range(r % 4):
        pts = [(-y, x) for (x, y) in pts]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


NO_SHADOW = ("floor_", "puddle", "fountain_water", "passage_floor", "porch_floor", "interior_", "stub_", "cliff",
             "ramp_", "stairs_", "ivy_", "vine_", "carpet", "crop_", "trapdoor", "terrain")
WALL_EDGE_PROPS = ("sign_", "lantern_wall", "awning", "ale_stake", "flower_box", "ivy_", "vine_")


def context(sheet, pid, meta):
    c = Ctx()
    f = meta.get("facing") if meta.get("facing") in ("L", "R") else None
    c.facing = f
    c.shadow = not pid.startswith(NO_SHADOW) and meta.get("kind") != "fx"
    d, cfg = district(sheet)
    if sheet.startswith("walls_"):
        _walls(c, sheet, pid, meta, f, d)
    elif sheet.startswith("roofs_"):
        _roofs(c, sheet, pid, meta, cfg)
    elif sheet == "dungeon_stone":
        _dungeon_stone(c, sheet, pid, meta, f)
    elif sheet == "dungeon_props":
        _dungeon_props(c, sheet, pid, meta, f)
    elif sheet == "cemetery":
        _cemetery(c, sheet, pid, meta, f)
    elif sheet == "bog_dungeon":
        _bog_dungeon(c, sheet, pid, meta, f)
    elif f and pid.startswith(WALL_EDGE_PROPS):
        c.parts.append(("walls_common", f"wall_plain_{f}", 0, 0, 0, "c"))
        if meta.get("lit"):
            c.glow_copies = []
    return c


def _dungeon_stone(c, sheet, pid, meta, f):
    if pid.startswith("floor_"):
        c.shadow = False
        return
    if f is None:
        if pid == "corner_stub":
            c.shadow = False
        return
    ax, ay = _along(f)
    axis = 0 if f == "L" else 1
    run = lambda nb, role="n": [(sheet, nb, ax * k, ay * k, 0, role) for k in (-1, 1)]  # noqa: E731
    if pid.startswith("stub_"):
        c.parts += run(f"stub_plain_1_{f}")
        c.shadow = False
    else:
        c.parts += run(f"wall_plain_1_{f}")
        c.body_part = (axis, -0.5, 0.5)
        if meta.get("lit"):
            c.glow_copies = [(ax, ay), (-ax, -ay)]


def _dungeon_props(c, sheet, pid, meta, f):
    if pid.startswith("iron_rail_") and f:
        ax, ay = _along(f)
        c.parts += [(sheet, f"iron_rail_{f}", ax * k, ay * k, 0, "n") for k in (-1, 1)]
        c.shadow = True
    elif pid.startswith("cobweb_") and f:
        c.parts.append(("dungeon_stone", f"wall_plain_1_{f}", 0, 0, 0, "c"))
        c.shadow = False
    elif pid == "stairs_up":
        c.shadow = True
    elif pid.startswith(("stairs_down", "bones_")):
        c.shadow = False


def _cemetery(c, sheet, pid, meta, f):
    if pid.startswith("iron_fence_") and f:
        ax, ay = _along(f)
        c.parts += [(sheet, f"iron_fence_{f}", ax * k, ay * k, 0, "n") for k in (-1, 1)]
        c.shadow = True
    elif pid.startswith("iron_gate_") and f:
        ax, ay = _along(f)
        c.parts += [(sheet, f"iron_fence_{f}", ax * k, ay * k, 0, "n") for k in (-2, 2)]
        c.shadow = True


def _bog_dungeon(c, sheet, pid, meta, f):
    if pid in ("bog_plank_walkway", "bog_skull_sludge") or meta.get("shadow") is False:
        c.shadow = False
    if pid == "bog_rot_fungi":
        c.lamp_color = (0.78, 0.56, 0.40)   # subtle dim bruised-ochre / rust-amber spore glow
        c.glow_boost = 0.35
    elif pid == "bog_iron_brazier":
        c.lamp_color = (0.88, 0.94, 0.98)   # stark cool ghostly bone-white witch fire
        c.glow_boost = 2.5
    elif pid == "bog_cave_entrance":
        c.lamp_color = (0.45, 1.0, 0.55)    # green witch-light out of the mouth (lanterns too)
        c.glow_boost = 2.0


def _walls(c, sheet, pid, meta, f, d):
    top = P.set_top("barn" if pid.startswith("barn_") else d)
    if f is None:
        # posts and corner stones: no wall context. A post is shared by every corner and run end (aliases
        # post_pp / post_t ...), so its sprite must be whole; it is drawn over the wall ends, as in v2.
        if pid in ("porch_floor", "passage_floor"):
            c.shadow = False
        return
    ax, ay = _along(f)
    axis = 0 if f == "L" else 1
    base = pid[:-2]
    run = lambda nb, role="n": [(sheet, nb, ax * k, ay * k, 0, role) for k in (-1, 1)]  # noqa: E731
    plain = f"wall_plain_{f}"
    if base.startswith(("upper_", )):
        c.parts += run(f"upper_plain_{f}")
        c.parts.append((sheet, plain, 0, 0, -top, "c"))
        c.ground = -top
    elif base.startswith(("stub_", "interior_")):
        c.parts += run(f"{base.split('_')[0]}_plain_{f}")
        c.shadow = False
    elif base.startswith(("wall_", "shop_", "cart_door", "boards_", "passage_arch", "barn_wall_", "barn_cart_door")):
        pre = "barn_" if base.startswith("barn_") else ""
        c.parts += run(f"{pre}wall_plain_{f}")
        c.parts.append((sheet, f"{pre}plinth_{f}", 0, 0, 0, "c"))
        if meta.get("lit"):
            c.glow_copies = [(ax, ay), (-ax, -ay)]
    elif base.startswith(("plinth", "barn_plinth", "base")):
        pre = "barn_" if base.startswith("barn_") else ""
        c.parts += run(pid if not base.startswith("base") else f"plinth_{f}")
        c.parts.append((sheet, f"{pre}wall_plain_{f}", 0, 0, 0, "n"))
    elif base.startswith(("jetty_joists", "jetty")) and not base.startswith("jetty_posts"):
        c.parts += run(pid)
        c.parts.append((sheet, plain, 0, 0, 0, "c"))
        if has(sheet, f"upper_plain_{f}"):
            c.parts.append((sheet, f"upper_plain_{f}", 0, 0, top, "n"))
        c.part_axis = (axis, -0.5, 0.5)
    elif base.startswith(("porch_roof", "lean_roof")):
        c.parts += run(pid)
        c.parts.append((sheet, plain, 0, 0, 0, "c"))
        c.part_axis = (axis, -0.5, 0.5)
    elif base.startswith(("porch_long", "lean_to")):
        n = int(meta.get("span", 1))
        c.parts += [(sheet, plain, ax * k, ay * k, 0, "c") for k in range(n)]
        if meta.get("lit"):
            c.glow_copies = []
    elif base.startswith(("balcony", )):
        c.parts.append((sheet, plain, 0, 0, 0, "c"))
        if has(sheet, f"upper_plain_{f}"):
            c.parts.append((sheet, f"upper_plain_{f}", 0, 0, top, "c"))
    elif base.startswith(("porch_steps", "buttress")):
        c.parts.append((sheet, plain, 0, 0, 0, "c"))
    elif base.startswith("crenel"):
        c.parts += run(pid)
        c.part_axis = (axis, -0.5, 0.5)
    if c.part_axis is None and any(r == "n" and dz == 0 and (dx, dy) != (0, 0) for (_s, _c, dx, dy, dz, r) in c.parts):
        c.body_part = (axis, -0.5, 0.5)
    if meta.get("lit") and not c.glow_copies and base.startswith(("wall_", "upper_", "boards_", "barn_wall_", "shop_")):
        c.glow_copies = [(ax, ay), (-ax, -ay)]


def _roofs(c, sheet, pid, meta, cfg):
    top = P.set_top("barn" if pid.startswith("barn_") else cfg)
    k = meta.get("kind")
    if k in ("roof_slice", "hip_end"):
        span, ridge = int(meta["span"]), meta["ridge"]
        for (cid, dx, dy) in FAM_CTX(pid):
            if has(sheet, cid):
                c.parts.append((sheet, cid, dx, dy, 0, "n"))
        h = span / 2.0
        x0, x1, y0, y1 = (-h, h, -0.5, 0.5) if ridge == "y" else (-0.5, 0.5, -h, h)
        if k == "hip_end":
            sg = -1 if meta.get("part") == "near" else 1
            if ridge == "y":
                y0, y1 = (-h, 0) if sg < 0 else (0, h)
            else:
                x0, x1 = (0, h) if sg < 0 else (-h, 0)
        # proxy wall body: inset on the eave sides and at real end walls only, never at a cut line (an exposed end
        # face there caught the eave shadow: dark fins over the roof in game, G11)
        part = meta.get("part")
        # (a cut end runs on 1 unit past the slice: a flush end face there faced the camera and caught the
        # neighbours' eave shadow, which the 8-bit position pass then kept at the partition line)
        ext = lambda is_end: -0.1 if is_end else 1.0  # noqa: E731
        if ridge == "y":
            ends = (part == "near", part == "far")              # (-y end, +y end)
            c.boxes.append((x0 + 0.1, x1 - 0.1, y0 - ext(ends[0]), y1 + ext(ends[1]), 0.0, top - 0.05, PLASTER))
        else:
            ends = (part == "far", part == "near")              # (-x end, +x end): the y model turned CCW
            c.boxes.append((x0 - ext(ends[0]), x1 + ext(ends[1]), y0 + 0.1, y1 - 0.1, 0.0, top - 0.05, PLASTER))
        # shadow partition along the ridge: a mid slice keeps its cell, an end keeps everything beyond its inner cut
        part = meta.get("part")
        lo, hi = -0.5, 0.5
        if part in ("near", "far"):
            # ridge y: near = -y end, far = +y end; ridge x is the y model turned CCW: near = +x end, far = -x end
            outer_neg = (part == "near") == (ridge == "y")
            cut = 0.0 if k == "hip_end" else 0.5
            lo, hi = (-9.0, cut) if outer_neg else (-cut, 9.0)
        c.part_axis = (1 if ridge == "y" else 0, lo, hi)
    elif k == "roof_valley":
        r = int(meta.get("view", 0))
        x0, x1, y0, y1 = _rot_rect(-1.5, 1.5, -1.5, 1.5, r)
        c.boxes.append((x0 + 0.1, x1 - 0.1, y0 + 0.1, y1 - 0.1, 0.0, top - 0.05, PLASTER))
    elif k == "roof_inner_corner":
        # drawn after the other roof pieces over the inner corner of an L: rendered whole (its context slices
        # cover all of it, so approach C would leave it empty)
        c.shadow = False
    elif pid.startswith("chimney"):
        # rendered whole: a stand-in roof round it sliced the stack diagonally, as the roofs it stands on in game
        # are drawn from other sheets and are not as high
        c.shadow = False
    elif pid.startswith("mono_"):
        c.boxes.append((-0.4, 0.4, -0.4, 0.4, 0.0, 1.4, PLASTER))


def FAM_CTX(pid):
    """kit2's standard roof neighbourhood (adjacent mid slices along the ridge; the inner corner's L)."""
    import kit2_render
    return kit2_render.context_for(pid)
