class_name SettlementPlanting
extends RefCounted
## Planting of an open city (layout version 5): what grows on the garden ground between the houses and
## on the planted islands, using the meadow assets only (TerrainArt trees, bushes, ferns, wildflowers,
## short grass). Pure data from the layout and data/settlement/planting.json, deterministic from the
## layout's seed; the art lives in TerrainArt (plant codes) and IslandKerb.
##
## Codes per layout cell: 0 not managed (the old rules), EMPTY plain short grass, FLOWERS, BUSH_SMALL,
## BUSH_BERRY, FERN, TREE_TALL / TREE_MID / TREE_BIG (blocking),
## BARE earth. Cells of islands (all of them) and trees block walking (SettlementTown makes them props).
##
## Visibility: a tree is only planted where nothing that must stay visible (street, plaza, door front,
## porch, the plot for sale, a door) lies up-screen of it (-x, -y: `tall_behind` / `mid_behind` cells, a
## cell either side), nor next to such a cell, nor within `building_clear` of a building or `door_clear`
## of a door front, so the way round every building stays free and every door reachable.

const PATH := "res://data/settlement/planting.json"
const EMPTY := 100
const FLOWERS := 1
const BUSH_SMALL := 2
const BUSH_BERRY := 3
const FERN := 4
const TREE_TALL := 5
const TREE_MID := 6
const TREE_BIG := 7
const BARE := 12

static var _data: Dictionary = {}

var layout: SettlementLayout
var codes := PackedByteArray()
var _seed := 0
var _must_see := PackedByteArray()  # 1 = street, plaza, door front, porch, plot: keep visible
var _near_door := PackedByteArray()  # 1 = within door_clear of a door front
var _near_building := PackedByteArray()  # 1 = within building_clear of a building
var _cfg: Dictionary


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


static func is_blocking(code: int) -> bool:
	return code == TREE_TALL or code == TREE_MID or code == TREE_BIG


func _init(lay: SettlementLayout) -> void:
	layout = lay
	_cfg = data()
	_seed = lay.seed_value
	codes.resize(lay.kind.size())
	codes.fill(0)
	_mark_zones()
	_plant_ground()
	_plant_islands()


## Cheap deterministic roll 0..1 for a cell and a purpose.
func _r(i: int, salt: int) -> float:
	var x: int = (i * 374761393 + salt * 668265263 + _seed * 1442695041 + 12345) & 0x7fffffff
	x = ((x ^ (x >> 13)) * 1274126177) & 0x7fffffff
	x = x ^ (x >> 16)
	return float(x & 0xffff) / 65536.0


func _mark_zones() -> void:
	var n := layout.kind.size()
	_must_see.resize(n)
	_must_see.fill(0)
	_near_door.resize(n)
	_near_door.fill(0)
	_near_building.resize(n)
	_near_building.fill(0)
	var bclear := int(_cfg.get("building_clear", 2))
	for i in n:
		var k := layout.kind[i]
		if SettlementLayout.is_street_kind(k) or k == SettlementLayout.Kind.PORCH or k == SettlementLayout.Kind.GATE:
			_must_see[i] = 1
		elif k == SettlementLayout.Kind.BUILDING or k == SettlementLayout.Kind.WALL or k == SettlementLayout.Kind.TOWER:
			_stamp(_near_building, i, bclear)
	for r: Rect2i in layout.yards:  # (version 9: no tree in a yard, nor before it)
		var wide := r.grow(2).intersection(Rect2i(Vector2i.ZERO, layout.size))  # (a crown is wider than its trunk)
		for y in range(wide.position.y, wide.end.y):
			for x in range(wide.position.x, wide.end.x):
				_must_see[layout.idx(Vector2i(x, y))] = 1
				if r.has_point(Vector2i(x, y)):
					_near_door[layout.idx(Vector2i(x, y))] = 1
	for l in layout.lights:  # (version 9: no tree before a strong light)
		if int(l.rank) <= 2 and layout.has(l.cell):
			var at: Vector2i = l.get("stand", l.cell)
			_stamp(_must_see, layout.idx(at), 2)  # (nor before the ground that it lights)
			_stamp(_near_door, layout.idx(at), 2)
	for b in layout.buildings:
		var door: Vector2i = b.door
		var front := layout.door_front(b)
		if layout.has(door):
			_must_see[layout.idx(door)] = 1
		if layout.has(front):
			_must_see[layout.idx(front)] = 1
			_stamp(_near_door, layout.idx(front), int(_cfg.get("door_clear", 3)))
		if String(b.type) == "plot_for_sale":
			var r: Rect2i = b.rect
			for y in range(r.position.y - 1, r.end.y + 1):
				for x in range(r.position.x - 1, r.end.x + 1):
					if layout.has(Vector2i(x, y)):
						_must_see[layout.idx(Vector2i(x, y))] = 1


func _stamp(arr: PackedByteArray, i: int, rad: int) -> void:
	var w := layout.size.x
	var x := i % w
	var y := i / w
	for dy in range(-rad, rad + 1):
		for dx in range(-rad, rad + 1):
			var xx := x + dx
			var yy := y + dy
			if xx >= 0 and yy >= 0 and xx < w and yy < layout.size.y:
				arr[yy * w + xx] = 1


func _must(c: Vector2i) -> bool:
	return layout.has(c) and _must_see[layout.idx(c)] == 1


## Would a tree `behind` cells tall at `c` hide anything that must stay visible, or crowd it?
func _tree_ok(c: Vector2i, behind: int) -> bool:
	var i := layout.idx(c)
	if _near_door[i] == 1 or _near_building[i] == 1:
		return false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if _must(c + Vector2i(dx, dy)):
				return false
	for a in range(0, behind + 1):
		for b in range(0, behind + 1):
			if (a > 0 or b > 0) and absi(a - b) <= 1 and _must(c - Vector2i(a, b)):
				return false
	return true


func _district_cfg(i: int) -> Dictionary:
	var t := layout.district_type(int(layout.district[i]))
	var ds: Dictionary = _cfg.get("districts", {})
	return ds.get(t, ds.get("default", {}))


func _pick(weights: Dictionary, r: float) -> String:
	var total := 0.0
	for k: String in weights:
		total += maxf(0.0, float(weights[k]))
	var x := r * total
	var last := ""
	for k: String in weights:
		if float(weights[k]) <= 0.0:
			continue
		last = k
		x -= float(weights[k])
		if x < 0.0:
			return k
	return last


func _plant_ground() -> void:
	var K := SettlementLayout.Kind
	var w := layout.size.x
	var n := layout.kind.size()
	var tall := int(_cfg.get("tall_behind", 3))
	var mid := int(_cfg.get("mid_behind", 2))
	for i in n:
		if layout.kind[i] == K.YARD and layout.island[i] == 0 and layout.inside[i] == 1:
			codes[i] = EMPTY  # lot yards inside the wall: a tended lawn, not meadow grass
			continue
		if layout.kind[i] != K.GARDEN or layout.island[i] != 0:
			continue
		var c := Vector2i(i % w, i / w)
		var dc := _district_cfg(i)
		var edge := false
		for q in [i - 1, i + 1, i - w, i + w]:
			if q < 0 or q >= n or layout.kind[q] != K.GARDEN:
				edge = true
		var near_door := _near_door[i] == 1
		if _r(i, 1) < float(dc.get("bare", 0.0)) and not near_door:
			codes[i] = BARE
			continue
		var bush_ch := 0.0 if near_door else float(dc.get("bush_edge" if edge else "bush_open", 0.0))
		var flower_ch := float(dc.get("flower_edge" if edge else "flower_open", 0.0))
		var r2 := _r(i, 2)
		var art := EMPTY
		if r2 < bush_ch:
			var bk := _pick(dc.get("bushes", {}), _r(i, 3))
			art = BUSH_BERRY if bk == "berry" else (FERN if bk == "fern" else BUSH_SMALL)
		elif r2 < bush_ch + flower_ch:
			art = FLOWERS
		if not edge and art == EMPTY:
			# groves: a coarse noise picks where the trees stand together
			var grove := _r((c.x / 6) * 977 + (c.y / 6) * 131, 5)
			var tchance := float(dc.get("tree", 0.0))
			tchance *= 3.2 if grove < float(dc.get("tree_cluster", 0.0)) else 0.25
			if _r(i, 4) < tchance:
				var tk := _pick(dc.get("trees", {}), _r(i, 6))
				var code := TREE_BIG if tk == "big" else (TREE_TALL if tk == "tall" else TREE_MID)
				if _tree_ok(c, tall if code != TREE_MID else mid):
					codes[i] = code
					continue
		codes[i] = art


## A big island, laid out like a garden bed: lawn to the kerb, a spine of bushes along the middle (the cells
## deepest inside, spaced `bush_gap` apart) and flower clumps (3+, `clump_radius` wide, spaced apart) on the
## ground between the spine and the kerb. `depth`: each cell's distance to the outline.
func _plant_big_island(isl: Dictionary, depth: Dictionary, keep: float, cfg: Dictionary) -> void:
	var cells: Array = isl.cells
	var spine_min := float(cfg.get("spine_depth", 1.7))
	var gap := int(cfg.get("bush_gap", 2))
	var inner: Array[Vector2i] = []
	for c: Vector2i in cells:
		if float(depth[c]) >= keep:
			inner.append(c)
			codes[layout.idx(c)] = EMPTY
	# Bushes down the middle: spaced along the island by a hash-shifted lattice.
	var bushes: Array[Vector2i] = []
	for c in inner:
		if float(depth[c]) < spine_min:
			continue
		var near := false
		for b in bushes:
			if maxi(absi(b.x - c.x), absi(b.y - c.y)) < gap + 1 and (b - c).length() < gap + 0.5:
				near = true
				break
		if not near:
			bushes.append(c)
			codes[layout.idx(c)] = BUSH_BERRY if _r(layout.idx(c), 22) < float(cfg.get("berry_share", 0.7)) else BUSH_SMALL
	# Flower clumps: the cells whose hash is lowest, at least `clump_gap` apart from each other and from the bushes.
	var order := inner.duplicate()
	order.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _r(layout.idx(a), 31) < _r(layout.idx(b), 31))
	var centres: Array[Vector2i] = []
	var want := maxi(int(cfg.get("clump_count", 3)), inner.size() / int(cfg.get("clump_per", 14)))
	var cgap := float(cfg.get("clump_gap", 3.2))
	for c in order:
		if centres.size() >= want:
			break
		var ok := true
		for o in centres:
			if (o - c).length() < cgap:
				ok = false
		for b in bushes:
			if (b - c).length() < 1.2:
				ok = false
		if ok:
			centres.append(c)
	var rad := float(cfg.get("clump_radius", 1.25))
	for c in inner:
		if bushes.has(c):
			continue
		for o in centres:
			if (o - c).length() <= rad and _r(layout.idx(c), 33) < float(cfg.get("clump_fill", 0.85)):
				codes[layout.idx(c)] = FLOWERS
				break


func _plant_islands() -> void:
	var isl_cfg: Dictionary = _cfg.get("island", {})
	for i in layout.island.size():
		if layout.island[i] != 0:  # (the rim cells carry plants too: IslandKerb draws the stone edge over them)
			var r := _r(i, 21)
			var fl := float(isl_cfg.get("flower", 0.55))
			var bu := float(isl_cfg.get("bush", 0.3))
			var fe := float(isl_cfg.get("fern", 0.1))
			if r < fl:
				codes[i] = FLOWERS
			elif r < fl + bu:
				codes[i] = BUSH_BERRY if _r(i, 22) < 0.5 else BUSH_SMALL
			elif r < fl + bu + fe:
				codes[i] = FERN
			else:
				codes[i] = FLOWERS
	# Nothing but lawn near the kerb: a flower or bush needs its cell's centre `flower_inset` + half a tile
	# inside the outline, or its sprite pokes over the kerb (the back edge especially).
	var keep := float(IslandCurve.cfg().get("width", 0.22)) + float(IslandCurve.cfg().get("flower_inset", 0.33))
	for isl: Dictionary in layout.islands:
		var depth := {}
		for c: Vector2i in isl.cells:
			var ed := IslandShape.edge_distance(isl.outline, Vector2(c))
			depth[c] = ed
			if ed < keep:
				codes[layout.idx(c)] = EMPTY
		if (isl.cells as Array).size() >= int(isl_cfg.get("clump_min_cells", 30)):
			_plant_big_island(isl, depth, keep, isl_cfg)
	# One tree in an island big enough: the inner cell with the most room round it, with nothing that
	# must stay visible up-screen of it (the island's own rim does not count), a mid-size tree.
	for isl: Dictionary in layout.islands:
		var cells: Array = isl.cells
		if cells.size() < int(isl_cfg.get("tree_min_cells", 14)):
			continue
		var best := -1
		var best_score := -1
		var centre := Vector2i(Vector2(isl.centre))
		for c: Vector2i in cells:
			var i := layout.idx(c)
			if layout.island[i] != 1:
				continue
			var inner := 0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var q := c + Vector2i(dx, dy)
					if layout.has(q) and layout.island[layout.idx(q)] == 1:
						inner += 1
			if inner < 9:
				continue
			var ok := true
			for a in range(0, 3):
				for b in range(0, 3):
					if (a > 0 or b > 0) and absi(a - b) <= 1:
						var q := c - Vector2i(a, b)
						if _must(q) and layout.island[layout.idx(q)] == 0:
							ok = false
			if ok:
				var sc := inner * 10 - absi(c.x - centre.x) - absi(c.y - centre.y)
				if sc > best_score:
					best_score = sc
					best = i
		if best >= 0:
			codes[best] = TREE_MID
