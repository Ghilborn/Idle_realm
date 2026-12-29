class_name FortShape
extends RefCounted
## The walls of a fort in the wild, told to WallLayer the way a city tells its own: a town without houses, whose layout knows its wall, its
## four towers and the gate between two gatehouses. From layout 9 on (Pois._layout_fort).

const GATE := 2  # cells of the gate on each side of its middle

static var _towns := {}  # [world, id of the place] -> SettlementTown


## The town or the fort whose wall stands on a cell; null without one.
static func at(gen: WorldGenerator, cell: Vector2i) -> SettlementTown:
	var town := TerrainArt.town_at(gen, cell)
	if town != null:
		return town
	var p := gen.pois.poi_at(cell)
	return of(gen, p) if p.has("fort_3d") else null


static func of(gen: WorldGenerator, p: Dictionary) -> SettlementTown:
	var key := [gen.get_instance_id(), p["id"]]
	if not _towns.has(key):
		_towns[key] = _made(p["center"], p["radius"])
	return _towns[key]


static func _made(c: Vector2i, r: int) -> SettlementTown:
	var K := SettlementLayout.Kind
	var lay := SettlementLayout.new(0, "", null, {})
	lay.size = Vector2i.ONE * (2 * r + 3)
	lay.kind.resize(lay.size.x * lay.size.y)
	lay.kind.fill(K.GRASS)
	lay.height.resize(lay.kind.size())
	lay.wall_owner.resize(lay.kind.size())
	lay.wall_owner.fill(1)
	var m := Vector2i.ONE * (r + 1)  # the middle
	lay.wall_polygon.assign([m + Vector2i(-r, -r), m + Vector2i(r, -r), m + Vector2i(r, r), m + Vector2i(-r, r)])
	for i in range(-r, r + 1):
		for at_: Vector2i in [Vector2i(i, -r), Vector2i(i, r), Vector2i(-r, i), Vector2i(r, i)]:
			lay.kind[lay.idx(m + at_)] = K.WALL
	for t: Array in [[Vector2i(-r, -r), "corner"], [Vector2i(r - 1, -r), "corner"], [Vector2i(-r, r - 1), "corner"], [Vector2i(r - 1, r - 1), "corner"],
			[Vector2i(-GATE - 2, r - 1), "gatehouse"], [Vector2i(GATE + 1, r - 1), "gatehouse"]]:
		var rect := Rect2i(m + t[0], Vector2i(2, 2))
		lay.towers.append({"rect": rect, "type": t[1], "wall": "town"})
		for i in 4:
			lay.kind[lay.idx(rect.position + Vector2i(i % 2, i / 2))] = K.TOWER
	var members: Array[int] = []
	for i in range(-GATE, GATE + 1):
		members.append(lay.idx(m + Vector2i(i, r)))
		lay.kind[members[-1]] = K.GATE
	lay.gates.append({"type": "gate", "cell": m + Vector2i(0, r), "members": members})
	var town := SettlementTown.new(null, "", false, 0)
	town.layout = lay
	town.origin = c - m
	town._make_walls()
	return town
