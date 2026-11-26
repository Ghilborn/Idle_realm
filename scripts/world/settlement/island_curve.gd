class_name IslandCurve
extends RefCounted
## The kerb of a planted island of an open city (pure geometry, no nodes). The island's outline is a true
## shape (IslandShape: an arc band round the fountain, or a stadium in a street), picked when the layout is
## made; the blocked cells were chosen from it, so the outline lies inside them. The kerb is a ring of
## constant `width` just inside the outline, cut up per cell (for Y-sorting) into quads.
##
## `build(island)` returns {cell: {"segs": [PackedVector2Array(a_out, b_out, b_in, a_in)], "grass": [polygon]}}
## for every cell that holds a piece of kerb or is an edge cell of the island (8-neighbourhood), all points
## relative to that cell's centre; the grass polygons are the outline's part in the cell.
## Tunables: data/settlement/island_kerb.json.

const PATH := "res://data/settlement/island_kerb.json"

static var _cfg: Dictionary = {}


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = GameData.load_json(PATH)
	return _cfg


## The kerb loop of an island: {"outer": the outline, "inner": the kerb's inner edge} (same length).
static func loop(island: Dictionary) -> Dictionary:
	var o: PackedVector2Array = island["outline"]
	var w := float(cfg().get("width", 0.22))
	var inner := PackedVector2Array()
	var n := o.size()
	for i in n:
		var t := (o[(i + 1) % n] - o[(i - 1 + n) % n]).normalized()
		inner.append(o[i] + Vector2(-t.y, t.x) * w)  # (the island is on the right: inwards)
	return {"outer": o, "inner": inner}


## Pieces per cell (see the class comment).
static func build(island: Dictionary) -> Dictionary:
	var pieces := {}
	var inside := {}
	for cell: Vector2i in island["cells"]:
		inside[cell] = true
	for cell: Vector2i in inside:  # edge cells: any of the eight neighbours outside
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				if not inside.has(cell + Vector2i(dx, dy)):
					_piece(pieces, cell)
	var cv := loop(island)
	var o: PackedVector2Array = cv["outer"]
	var inner: PackedVector2Array = cv["inner"]
	var n := o.size()
	for i in n:
		var j := (i + 1) % n
		var cell := _cell_of((o[i] + o[j]) * 0.5, inside)
		var at := Vector2(cell)
		(_piece(pieces, cell)["segs"] as Array).append(PackedVector2Array([o[i] - at, o[j] - at, inner[j] - at, inner[i] - at]))
	for cell: Vector2i in pieces:
		var at := Vector2(cell)
		var sq := PackedVector2Array([at + Vector2(-0.5, -0.5), at + Vector2(0.5, -0.5), at + Vector2(0.5, 0.5), at + Vector2(-0.5, 0.5)])
		for part in Geometry2D.intersect_polygons(o, sq):
			var rel := PackedVector2Array()
			for p in part:
				rel.append(p - at)
			if rel.size() >= 3:
				(pieces[cell]["grass"] as Array).append(rel)
	return pieces


static func _piece(pieces: Dictionary, cell: Vector2i) -> Dictionary:
	if not pieces.has(cell):
		pieces[cell] = {"segs": [], "grass": []}
	return pieces[cell]


## The island cell holding a point (the nearest one when rounding puts it in another).
static func _cell_of(p: Vector2, inside: Dictionary) -> Vector2i:
	var base := Vector2i(roundi(p.x), roundi(p.y))
	if inside.has(base):
		return base
	var best := base
	var bd := INF
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var q := base + Vector2i(dx, dy)
			if inside.has(q) and p.distance_squared_to(Vector2(q)) < bd:
				bd = p.distance_squared_to(Vector2(q))
				best = q
	return best
