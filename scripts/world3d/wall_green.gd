class_name WallGreen
extends RefCounted
## What grows at the foot of the house walls that the camera sees (docs/plans/world_rebuild, S2-36): the approved bushes and flowers, in
## patches with bare stretches between them; a bush where a wall ends. Low and close to the wall beside a street, deeper on grass.
## Doors, porches, shop fronts and all that hangs or stands at a wall stay clear: the places are read from the finished house itself.
## things.json, "walls", has the numbers. Approved by the owner on 2026-12-27 as it is (version 4); --wallgreen=0 leaves it out, to compare.

const SIDES := {"L": Vector2(0, 1), "R": Vector2(1, 0)}  # the last letter of a piece's id -> where its wall looks

const SUNK := 0.1  # levels. KitHouse.place() stands a house on its town's level; where the ground dips under it (dunes at the rim of a desert city) plants would lie a step before the wall

static var on := -1


static func wanted() -> bool:
	if on < 0:
		on = int(not "--wallgreen=0" in OS.get_cmdline_user_args())
	return on == 1


## The houses with a wall in this rectangle. A finished building has its own green.
static func houses(gen: WorldGenerator, rect: Rect2i) -> Array:
	var town: SettlementTown = null
	for c: Vector2i in [rect.get_center(), rect.position, rect.end - Vector2i.ONE, Vector2i(rect.end.x - 1, rect.position.y), Vector2i(rect.position.x, rect.end.y - 1)]:
		town = town if town != null else TerrainArt.town_at(gen, c)
	if town == null or DesertCity.at(gen, rect.get_center()):  # (nothing lush in a desert city)
		return []
	var out: Array = []
	for b: Dictionary in town.buildings:
		if (b.rect as Rect2i).grow(1).intersects(rect) and not b.has("set") and not bool(b.get("plot", false)):
			out.append([town, b])
	return out


## The runs of free wall of a house: {at: where it begins, out: where it looks, long, ends: [is there a corner of the house at its begin, at its end]}.
static func runs(view: Array) -> Array[Dictionary]:
	var c: Dictionary = PieceLayer.cfg().walls
	var out: Array[Dictionary] = []
	for f: String in SIDES:
		var way: Vector2 = SIDES[f]
		var along := Vector2(way.y, way.x)
		var lines := {}  # how far out the wall stands -> the places of its cells
		var shut := {}  # the same -> what is kept free: [from, to]
		for p: Dictionary in view:
			var id_ := String(p.id)
			if p.z >= 1.0 or not id_.ends_with("_" + f) and not (p.get("dir") is Vector2i and Vector2(p.dir) == way):
				continue
			var at := Vector2(p.u, p.v) + Vector2(0.5, 0.5)
			var line := roundi(at.dot(way) * 2.0)
			var u := at.dot(along)
			if p.role == "wall" or p.role == "door":
				if not lines.has(line):
					lines[line] = {}
				lines[line][u] = true
			var many := maxi(int(id_.trim_prefix("porch_long").trim_prefix("lean_to").left(1)), 1)
			var free := -1.0
			if p.role == "door" or id_.contains("door"):
				free = float(c.door)
			elif id_.begins_with("shop_") or id_.begins_with("porch") or id_.begins_with("lean") or id_.begins_with("awning"):
				free = float(c.porch)
			elif p.role in ["dressing", "addon"] and not id_.begins_with("post_"):
				free = float(p.get("keep", c.thing))  # (HouseShapes: a bay, a chimney)
			if free >= 0.0:
				if not shut.has(line):
					shut[line] = []
				shut[line].append([u - free, u + many - 1 + free])
		for line: int in lines:
			var cells: Array = lines[line].keys()
			cells.sort()
			var from: float = cells[0] - 0.5
			for i in cells.size():
				if i + 1 < cells.size() and cells[i + 1] - cells[i] < 1.01:
					continue
				_cut(out, way * line * 0.5, along, way, from, cells[i] + 0.5, shut)
				if i + 1 < cells.size():
					from = cells[i + 1] - 0.5
	return out


static func _cut(out: Array[Dictionary], foot: Vector2, along: Vector2, way: Vector2, from: float, to: float, shut: Dictionary) -> void:
	var free: Array = [[from, to]]
	for line: int in shut:  # (a porch's own line lies a little before the wall's)
		if absf(line * 0.5 - foot.dot(way)) > 1.1:
			continue
		for s: Array in shut[line]:
			var left: Array = []
			for r: Array in free:
				if s[1] <= r[0] or s[0] >= r[1]:
					left.append(r)
					continue
				if s[0] > r[0]:
					left.append([r[0], s[0]])
				if s[1] < r[1]:
					left.append([s[1], r[1]])
			free = left
	for r: Array in free:
		if r[1] - r[0] > 0.3:
			out.append({"at": foot + along * r[0], "along": along, "out": way, "long": r[1] - r[0], "ends": [is_equal_approx(r[0], from), is_equal_approx(r[1], to)]})


## Plants one house's green into `into` (piece -> Array of Transform3D, places in the chunk `rect`). What stands there already keeps its place.
static func plant(gen: WorldGenerator, town: SettlementTown, b: Dictionary, view: Array, rect: Rect2i, into: Dictionary) -> void:
	var c: Dictionary = PieceLayer.cfg().walls
	var there := []  # what grows here already: [place, how wide]
	for id: String in into:
		if not Plants3D.is_tree(id):
			for t: Transform3D in into[id]:
				there.append([Vector2(rect.position) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5), (0.62 if id.contains("bush") else 0.42) * t.basis.x.length()])
	for q: Dictionary in town.props:  # (a pile of crates is wider than its cell)
		if rect.grow(1).has_point(q.cell):
			there.append([Vector2(q.cell) + Vector2(0.5, 0.5), float(c.prop)])
	var least := lerpf(float(c.least), 1.0, minf(float(Quality3D.now.get("grass", 1.0)), 1.0))
	for r: Dictionary in runs(view):
		r["level"] = int(b.get("level", 0))
		var u := 0.0
		var k := 0
		var start := Vector2i(((r.at as Vector2) * 2.0).round())
		while u < float(r.long):
			var dice := start * 7 + Vector2i(k * 13, k)
			var kind: Dictionary = c[ground(gen, town, Vector2i((r.at + r.along * minf(u + 0.6, float(r.long) * 0.5 + u * 0.5) + r.out * 0.3 as Vector2).floor()))]
			var long := lerpf(kind.long[0], kind.long[1], gen.cell_random(dice, 341))
			if float(r.long) - u - long < 0.6:  # (no single plant at the end)
				long = float(r.long) - u
			if gen.cell_random(dice, 342) < float(kind.share):
				var mixes: Array = kind.mixes
				var roll := gen.cell_random(dice, 343)
				var mix: Array = mixes[-1]
				for m: Array in mixes:
					roll -= float(m[0])
					if roll < 0.0:
						mix = m
						break
				for row: Array in mix.slice(1):
					_row(gen, town, r, u, long, dice, row, least, rect, there, into)
			if (k == 0 and r.ends[0]) or (u + long > float(r.long) - 0.01 and r.ends[1]):  # the house's corner
				if gen.cell_random(dice, 344) < float(kind.corner) * least:
					var q: Array = kind.at_corner
					_put(gen, town, r, float(q[5]) if k == 0 and r.ends[0] else float(r.long) - float(q[5]), dice, q, rect, there, into)
			u += long
			k += 1


## [piece, nearest and farthest from the wall, smallest and largest, step along the wall, share of the places left out]
static func _row(gen: WorldGenerator, town: SettlementTown, r: Dictionary, from: float, long: float, dice: Vector2i, row: Array, least: float, rect: Rect2i, there: Array, into: Dictionary) -> void:
	var n := maxi(1, roundi(long / float(row[5])))
	for i in n:
		var d := dice * 31 + Vector2i(i, int(float(row[1]) * 100.0))
		if gen.cell_random(d, 345) >= 1.0 - (1.0 - float(row[6])) * least:
			_put(gen, town, r, from + long * (i + 0.5 + (gen.cell_random(d, 346) - 0.5) * 0.6) / n, d, row, rect, there, into)


## (Where the way along the wall is one cell wide it stays free.)
static func _put(gen: WorldGenerator, town: SettlementTown, r: Dictionary, u: float, dice: Vector2i, row: Array, rect: Rect2i, there: Array, into: Dictionary) -> void:
	if u < 0.12 or u > float(r.long) - 0.12:
		return
	var p: Vector2 = r.at + r.along * u + r.out * lerpf(row[1], row[2], gen.cell_random(dice, 347))
	var cell := Vector2i(p.floor())
	if not rect.has_point(cell) or not gen.is_walkable(cell + Vector2i(r.out)) or not is_free(gen, town, cell) or there.any(func(o: Array) -> bool: return p.distance_to(o[0]) < o[1]):
		return
	if absf(gen.height_at(cell) + gen.land_level(p - Vector2(0.5, 0.5)) - float(r.level)) > SUNK:
		return
	if not into.has(row[0]):
		into[row[0]] = []
	var up := Iso3D.up_of_px((gen.height_at(cell) + gen.land_level(p - Vector2(0.5, 0.5))) * Heights.level_px())
	into[row[0]].append(Transform3D(Basis(Vector3.UP, gen.cell_random(dice, 348) * TAU).scaled(Vector3.ONE * lerpf(row[3], row[4], gen.cell_random(dice, 349))), Vector3(p.x - rect.position.x - 0.5, up, p.y - rect.position.y - 0.5)))


## Which line of "walls" a cell has: grass, bare earth or a paved street.
static func ground(gen: WorldGenerator, town: SettlementTown, cell: Vector2i) -> String:
	if town.is_street(cell) or gen.roads.is_road(cell):
		return "earth" if town.is_village else "paved"
	return "lawn" if gen.tile_at(cell) in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS] else "earth"


## Nothing stands on this cell, it is no way in and no bare sand, where these plants would not grow.
static func is_free(gen: WorldGenerator, town: SettlementTown, cell: Vector2i) -> bool:
	return gen.tile_at(cell) != WorldGenerator.Tile.SAND and town.building_at(cell).is_empty() and FlowerBeds._free(gen, town, cell)
