class_name BuildingShape
extends RefCounted
## Non-rectangular building footprints (roadmap 14.12 B1). A building dict keeps `rect` (the
## bounding box) and may carry `shape` ("L", "T", "U", "court"), `parts` (non-overlapping world
## Rect2i that together make the footprint) and `notches` (the bounding box cells that are not
## building). A building without `parts` is the rectangle `rect`.
##
## Shapes are laid out in a local frame (a along the front, d = depth from the front row, front
## row always full width, so the street door is always in the front part) and turned to the
## building's facing. Part sizes come from a hash of the world seed and the building.
## Gate: `layout_version` (1 = rectangles only, as in older saves; 2 = shapes, 3 = shapes and a clear gap between buildings, 4 = city kinds and highways between cities, 5 = open cities: about 70 buildings, each trade once,
## wide gaps, garden ground, no courtyard compounds; 6 = the same, but every settlement is all one level: no plateaus,
## stairs or ramps, SiteSampler.flat_settlements; 7 = big taverns: a lot of 16 x 11 with a taproom of booths, round tables, a bar and stools,
## data/settlements.json big_taverns; 8 = every two-storey building fits the turning corner stair: its shape is nudged, else
## it stays a rectangle, InteriorLayout.turn_stair_fits, owner 2026-12-20). New games use
## CURRENT; SaveGame.read sets it from the save.

const CURRENT := 8
const SHAPES: Array[String] = ["L", "T", "U", "court", "Z", "plus", "offset"]
## Layout 5 only (open cities, roadmap task 8): shapes added to what a type allows. Z = front bar, a stem on one side, a back bar
## on the other (an S in plan); plus = a cross (front arm, crossbar, back arm: the front arm must hold the door); offset = a
## back wing off the middle line (unequal side notches). Weights: share of each shape among those that fit the lot.
const EXTRA_SHAPES: Array[String] = ["Z", "plus", "offset"]
const SHAPE_WEIGHTS := {"L": 1.0, "T": 0.8, "U": 0.6, "court": 0.6, "Z": 0.8, "plus": 0.6, "offset": 1.0}
const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const DIR_NAMES: Array[String] = ["N", "E", "S", "W"]

static var layout_version := CURRENT
const DEFAULT_MIN := {"L": Vector2i(6, 7), "T": Vector2i(8, 7), "U": Vector2i(10, 7), "court": Vector2i(10, 10),
	"Z": Vector2i(8, 10), "plus": Vector2i(8, 9), "offset": Vector2i(10, 7)}
const SMALL_L := Vector2i(6, 5)
static var _min_sizes: Dictionary = {}


## Sets the layout version of the world being played; cached towns are dropped when it changes.
## `def` (a building type of data/settlement/building_types.json) with its "from_version" overrides applied: every entry
## {"7": {...}} whose version is at most the world's layout version replaces those keys (in ascending order). A type with none is
## returned as it is.
static func versioned(def: Dictionary) -> Dictionary:
	var fv: Variant = def.get("from_version", null)
	if not (fv is Dictionary):
		return def
	var out := def.duplicate()
	var vs: Array = (fv as Dictionary).keys()
	vs.sort_custom(func(a: Variant, b: Variant) -> bool: return int(a) < int(b))
	for v: Variant in vs:
		if layout_version >= int(v):
			out.merge(fv[v], true)
	return out


static func set_layout_version(v: int) -> void:
	if v == layout_version:
		return
	layout_version = v
	SettlementTown.clear_caches()


# --- reading a building dict --------------------------------------------------------------------

static func parts_of(b: Dictionary) -> Array[Rect2i]:
	var p: Array = b.get("parts", [])
	var out: Array[Rect2i] = []
	if p.is_empty():
		out.append(Rect2i(b["rect"]))
	else:
		for r in p:
			out.append(Rect2i(r))
	return out


static func is_shaped(b: Dictionary) -> bool:
	return (b.get("parts", []) as Array).size() > 1


static func contains(parts: Array, c: Vector2i) -> bool:
	for r: Rect2i in parts:
		if r.has_point(c):
			return true
	return false


static func area(parts: Array) -> int:
	var n := 0
	for r: Rect2i in parts:
		n += r.get_area()
	return n


static func part_of(parts: Array, c: Vector2i) -> int:
	for i in parts.size():
		if (parts[i] as Rect2i).has_point(c):
			return i
	return -1


## The cells of a building (all parts).
static func cells(parts: Array) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for r: Rect2i in parts:
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				out.append(Vector2i(x, y))
	return out


static func bounds(parts: Array) -> Rect2i:
	var r: Rect2i = parts[0]
	for p: Rect2i in parts:
		r = r.merge(p)
	return r


## Outer edges: [{cell, dir}] for every building cell with a step (DIRS index) leading outside.
static func edges(parts: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for c in cells(parts):
		for d in 4:
			if not contains(parts, c + DIRS[d]):
				out.append({"cell": c, "dir": d})
	return out


## Cell pairs {a, b, pa, pb} that touch across the border between two different parts.
static func inner_joins(parts: Array) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i in parts.size():
		for c in cells([parts[i]]):
			for d in [1, 2]:  # E and S: each pair once
				var n: Vector2i = c + DIRS[d]
				var j := part_of(parts, n)
				if j >= 0 and j != i:
					out.append({"a": c, "b": n, "pa": i, "pb": j})
	return out


## The notch cells of a shaped building (inside `rect`, not in a part).
static func notch_cells(b: Dictionary) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if not is_shaped(b):
		return out
	var parts := parts_of(b)
	var r: Rect2i = b["rect"]
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if not contains(parts, Vector2i(x, y)):
				out.append(Vector2i(x, y))
	return out


## Same building, moved by `off` (layout -> world cells).
static func shifted(b: Dictionary, off: Vector2i) -> Dictionary:
	var out := {}
	if b.has("shape"):
		out["shape"] = b["shape"]
	var parts: Array[Rect2i] = []
	for r in b.get("parts", []):
		parts.append(Rect2i(Rect2i(r).position + off, Rect2i(r).size))
	var notches: Array[Rect2i] = []
	for r in b.get("notches", []):
		notches.append(Rect2i(Rect2i(r).position + off, Rect2i(r).size))
	if not parts.is_empty():
		out["parts"] = parts
		out["notches"] = notches
	return out


# --- making shapes -----------------------------------------------------------------------------

## Smallest bounding size (along the front, depth) a shape can have: every room-bearing part
## stays at least 2 cells wide inside its walls.
## Read from data/settlements.json "shapes"."min_size" (a lot this big, front x depth, still leaves
## every part 4 cells across so its rooms fit); the built-in numbers are the fallback.
static func min_size(shape: String) -> Vector2i:
	if _min_sizes.is_empty():
		var table: Dictionary = (GameData.load_json("res://data/settlements.json").get("shapes", {}) as Dictionary).get("min_size", {})
		for k: String in DEFAULT_MIN:
			var a: Array = table.get(k, [])
			_min_sizes[k] = Vector2i(int(a[0]), int(a[1])) if a.size() == 2 else DEFAULT_MIN[k]
	return _min_sizes.get(shape, Vector2i(99, 99))


## Notch rects in the local frame (a, d) for a W x D building: array of Rect2i.
## `p` holds the dice: `mirror` (bool), `n1` and `n2` (sizes, 0..1 fractions).
static func local_notches(shape: String, w: int, d: int, mirror: bool, f1: float, f2: float) -> Array[Rect2i]:
	var out: Array[Rect2i] = []
	match shape:
		"L":
			var nw := clampi(roundi(lerpf(2.0, float(w - 4), f1)), 2, w - 4)
			var nd := 2  # (a small lot, depth 5 or 6, layout 5 only: a two cell deep wing behind a front bar of 3 or 4)
			if d >= 7 or layout_version < 5:
				nd = clampi(roundi(lerpf(3.0, float(d - 4), f2)), 3, d - 4)
			out.append(Rect2i(w - nw if mirror else 0, d - nd, nw, nd))
		"T":
			var nw := clampi(roundi(lerpf(2.0, float((w - 4) / 2), f1)), 2, (w - 4) / 2)
			var nd := clampi(roundi(lerpf(3.0, float(d - 4), f2)), 3, d - 4)
			out.append(Rect2i(0, d - nd, nw, nd))
			out.append(Rect2i(w - nw, d - nd, nw, nd))
		"U":
			var gw := clampi(roundi(lerpf(2.0, float(w - 8), f1)), 2, w - 8)
			var gd := clampi(roundi(lerpf(3.0, float(d - 4), f2)), 3, d - 4)
			var left := (w - gw) / 2
			out.append(Rect2i(left, d - gd, gw, gd))
		"court":
			var hw := clampi(roundi(lerpf(2.0, float(w - 8), f1)), 2, w - 8)
			var hh := clampi(roundi(lerpf(2.0, float(d - 8), f2)), 2, d - 8)
			var hx := (w - hw) / 2
			var hy := (d - hh + 1) / 2  # a little deeper than centred: the front bar is the thick one
			out.append(Rect2i(hx, hy, hw, hh))
		"Z":
			# bands front to back: full width / stem (right side) / back bar (left side), overlapping by at least 4 cells
			var d2 := clampi(roundi(lerpf(3.0, float(d - 7), f2)), 3, d - 7)
			var d3 := (d - d2) / 2
			var d1 := d - d2 - d3
			var x0 := clampi(roundi(lerpf(2.0, float(w - 6), f1)), 2, w - 6)  # the stem starts here
			var x1 := clampi(roundi(lerpf(float(x0 + 4), float(w - 2), 1.0 - f1)), x0 + 4, w - 2)  # the back bar ends here
			if mirror:
				out.append(Rect2i(w - x0, d1, x0, d2))
				out.append(Rect2i(0, d1 + d2, w - x1, d3))
			else:
				out.append(Rect2i(0, d1, x0, d2))
				out.append(Rect2i(x1, d1 + d2, w - x1, d3))
		"plus":
			var cw := clampi(roundi(lerpf(2.0, float((w - 4) / 2), f1)), 2, (w - 4) / 2)
			var cb := clampi(roundi(lerpf(3.0, float(d - 6), f2)), 3, d - 6)
			var rest := d - cb
			var fd := rest / 2
			var bd := rest - fd
			out.append(Rect2i(0, 0, cw, fd))
			out.append(Rect2i(w - cw, 0, cw, fd))
			out.append(Rect2i(0, d - bd, cw, bd))
			out.append(Rect2i(w - cw, d - bd, cw, bd))
		"offset":
			# a back wing, at least 4 wide, with unequal notches at its sides (2 or more, differing by 2 or more)
			var nd := clampi(roundi(lerpf(3.0, float(d - 4), f2)), 3, d - 4)
			var ww := clampi(roundi(lerpf(4.0, float(w - 6), 1.0 - f1)), 4, w - 6)
			var total := w - ww
			var nl := clampi(roundi(float(total) * f1), 2, total - 2)
			if absi(2 * nl - total) < 2:
				nl -= 1
			var nr := total - nl
			if mirror:
				var t := nl
				nl = nr
				nr = t
			out.append(Rect2i(0, d - nd, nl, nd))
			out.append(Rect2i(w - nr, d - nd, nr, nd))
	return out


## Splits the cells of `area` (a Rect2i) that lie outside every notch into rectangles: bands of
## rows between the notch edges, each cut into runs, equal runs of neighbouring bands merged.
static func decompose(region: Rect2i, notches: Array) -> Array[Rect2i]:
	var ys: Array[int] = [region.position.y, region.end.y]
	for n: Rect2i in notches:
		var c := n.intersection(region)
		if c.has_area():
			ys.append(c.position.y)
			ys.append(c.end.y)
	ys.sort()
	var runs_by_band: Array = []  # [[y0, y1, [[x0, x1], ...]]]
	for k in ys.size() - 1:
		var y0 := ys[k]
		var y1 := ys[k + 1]
		if y1 <= y0:
			continue
		var runs: Array = []
		var x := region.position.x
		var cuts: Array = []
		for n: Rect2i in notches:
			var c := n.intersection(region)
			if c.has_area() and c.position.y <= y0 and c.end.y >= y1:
				cuts.append([c.position.x, c.end.x])
		cuts.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		for cut: Array in cuts:
			if cut[0] > x:
				runs.append([x, cut[0]])
			x = maxi(x, cut[1])
		if x < region.end.x:
			runs.append([x, region.end.x])
		runs_by_band.append([y0, y1, runs])
	var out: Array[Rect2i] = []
	var open: Array = []  # [x0, x1, y0]
	var prev_y1 := -1
	for band: Array in runs_by_band:
		var still: Array = []
		for o: Array in open:
			var kept := false
			for r: Array in band[2]:
				if r[0] == o[0] and r[1] == o[1] and band[0] == prev_y1:
					kept = true
			if kept:
				still.append(o)
			else:
				out.append(Rect2i(o[0], o[2], o[1] - o[0], prev_y1 - o[2]))
		for r: Array in band[2]:
			var found := false
			for o: Array in still:
				if o[0] == r[0] and o[1] == r[1]:
					found = true
			if not found:
				still.append([r[0], r[1], band[0]])
		open = still
		prev_y1 = band[1]
	for o: Array in open:
		out.append(Rect2i(o[0], o[2], o[1] - o[0], prev_y1 - o[2]))
	return out


## Turns a local rect (a0, d0, aw, dd) of a building with bounding `r` and facing index f (DIRS
## order N, E, S, W) into a world rect.
static func to_world(lr: Rect2i, r: Rect2i, f: int) -> Rect2i:
	match f:
		0: return Rect2i(r.position.x + lr.position.x, r.position.y + lr.position.y, lr.size.x, lr.size.y)
		1: return Rect2i(r.end.x - lr.position.y - lr.size.y, r.position.y + lr.position.x, lr.size.y, lr.size.x)
		2: return Rect2i(r.position.x + lr.position.x, r.end.y - lr.position.y - lr.size.y, lr.size.x, lr.size.y)
	return Rect2i(r.position.x + lr.position.y, r.position.y + lr.position.x, lr.size.y, lr.size.x)


## Bounding size in the local frame (a along the front, d depth) of world rect r facing f.
static func local_size(r: Rect2i, f: int) -> Vector2i:
	return r.size if f % 2 == 0 else Vector2i(r.size.y, r.size.x)


## A shape for a building: {shape, parts, notches} in world cells, or {} (stays a rectangle).
## `allowed` = shape ids the type may take, `rng` = dice from the world seed and the building.
## `check` (optional): a further test of a made shape (layout 8: a two-storey building's turning stair fits a corner);
## a shape that fails it is nudged like a roof, else the building stays a rectangle.
static func make(r: Rect2i, facing: int, allowed: Array, rng: RandomNumberGenerator, door := Vector2i(-1, -1), extend := true,
		check := Callable()) -> Dictionary:
	var ls := local_size(r, facing)
	var list: Array = allowed
	if extend and layout_version >= 5 and not allowed.is_empty():
		list = allowed.duplicate()
		for e in EXTRA_SHAPES:
			if not list.has(e):
				list.append(e)
	var fits: Array[String] = []
	for s in list:
		var m := min_size(String(s))
		if String(s) == "L" and layout_version >= 5:
			m = SMALL_L  # open cities: houses and small shops get an L too (fewer plain boxes)
		if ls.x >= m.x and ls.y >= m.y:
			fits.append(String(s))
	if fits.is_empty():
		return {}
	var shape := ""
	if layout_version < 5:
		shape = fits[rng.randi_range(0, fits.size() - 1)]
	else:
		var total := 0.0
		for s in fits:
			total += float(SHAPE_WEIGHTS.get(s, 1.0))
		var roll := rng.randf() * total
		shape = fits[fits.size() - 1]
		for s in fits:
			roll -= float(SHAPE_WEIGHTS.get(s, 1.0))
			if roll < 0.0:
				shape = s
				break
	var mirror := rng.randf() < 0.5
	var f1 := rng.randf()
	var f2 := rng.randf()
	if layout_version >= 9:  # (the steps of data/roof_ok.json: nothing is planned live while a city is laid out)
		f1 = snappedf(f1, 0.25)
		f2 = snappedf(f2, 0.25)
	if shape == "plus" and (door.x < 0 or not _door_in_front_arm(r, facing, ls, door, f1)):
		return {}  # (a plus has no whole front row: it needs the street door inside its front arm)
	var made := _shape_of(shape, r, facing, ls, mirror, f1, f2)
	var roof_free := layout_version < 5 or not roof_check
	if (roof_free or roofs_ok(made["parts"])) and (not check.is_valid() or check.call(made)):
		return made
	# open cities (owner rule: no building has two long roof sections): the notch sizes are nudged (no more dice are
	# drawn) until the roof planner can make one dominant ridge with the wings crossing it (and the stair fits), else
	# the building stays a rectangle
	for a in ROOF_TRIES:
		for b in ROOF_TRIES:
			if shape == "plus" and not _door_in_front_arm(r, facing, ls, door, a):
				continue
			var alt := _shape_of(shape, r, facing, ls, mirror, a, b)
			if (roof_free or roofs_ok(alt["parts"])) and (not check.is_valid() or check.call(alt)):
				return alt
	return {}


## True when the street door (a world cell of the front row) stands in the front arm of a plus made with dice f1, with a
## cell of margin so that the door's own inner cell is a room cell.
static func _door_in_front_arm(r: Rect2i, facing: int, ls: Vector2i, door: Vector2i, f1: float) -> bool:
	var a := (door.x - r.position.x) if facing % 2 == 0 else (door.y - r.position.y)
	var cw := clampi(roundi(lerpf(2.0, float((ls.x - 4) / 2), f1)), 2, (ls.x - 4) / 2)
	return a >= cw + 1 and a <= ls.x - cw - 2


static var roof_check := true  # dev: false = shapes as first diced (count rectangles with and without the roof nudge)
const ROOF_TRIES: Array[float] = [0.0, 0.5, 1.0, 0.25, 0.75]
static var _roof_cfg: Dictionary = {}
static var _roof_ok: Dictionary = {}
static var _roof_table: Dictionary = {}
static var compute_roofs := false  # dev: true ignores data/roof_ok.json (tools/roof_ok_table.gd, the roof test)


static func _shape_of(shape: String, r: Rect2i, facing: int, ls: Vector2i, mirror: bool, f1: float, f2: float) -> Dictionary:
	var notches_l := local_notches(shape, ls.x, ls.y, mirror, f1, f2)
	var parts_l := decompose(Rect2i(Vector2i.ZERO, ls), notches_l)
	var parts: Array[Rect2i] = []
	for p in parts_l:
		parts.append(to_world(p, r, facing))
	var notches: Array[Rect2i] = []
	for n in notches_l:
		notches.append(to_world(n, r, facing))
	return {"shape": shape, "parts": parts, "notches": notches}


## True when the roof planner (scripts/world/roof_plan.gd) makes a sound roof for these parts whichever way the door
## faces: one dominant ridge, no long parallel one, nothing flat, every piece in the sheet.
static func roofs_ok(parts: Array[Rect2i]) -> bool:
	var lo := Vector2i(1 << 20, 1 << 20)
	for p in parts:
		lo = Vector2i(mini(lo.x, p.position.x), mini(lo.y, p.position.y))
	var norm: Array[Rect2i] = []
	for p in parts:
		norm.append(Rect2i(p.position - lo, p.size))
	var key := str(norm)
	if _roof_ok.has(key):
		return _roof_ok[key]
	if _roof_table.is_empty():  # (precomputed by tools/roof_ok_table.gd: the planner takes ~30 ms per footprint, a city has dozens)
		_roof_table = {"ok": {}, "bad": {}}
		var t: Dictionary = GameData.load_json("res://data/roof_ok.json")
		for k: String in t.get("ok", []):
			_roof_table["ok"][k] = true
		for k: String in t.get("bad", []):
			_roof_table["bad"][k] = true
	var short := key.md5_text().substr(0, 12)
	if not compute_roofs and _roof_table["ok"].has(short):
		_roof_ok[key] = true
		return true
	if not compute_roofs and _roof_table["bad"].has(short):
		_roof_ok[key] = false
		return false
	if _roof_cfg.is_empty():
		_roof_cfg = (GameData.load_json("res://data/building_kit.json") as Dictionary).get("roofs", {})
	var ok := true
	for door in ["+y", "+x"]:
		var plan: RefCounted = preload("res://scripts/world/roof_plan.gd").make(norm, "house", 1, door, _roof_cfg)
		if not plan.supported or not (plan.check() as Array).is_empty():
			ok = false
	_roof_ok[key] = ok
	return ok


## The cells walls and rooms can stand on inside a building: the footprint without its outer wall
## ring, where the ring is every cell within one step (8 neighbours) of the outside.
static func inner_region(r: Rect2i, notches: Array) -> Array[Rect2i]:
	var grown: Array[Rect2i] = []
	for n: Rect2i in notches:
		grown.append(n.grow(1))
	return decompose(r.grow(-1), grown)
