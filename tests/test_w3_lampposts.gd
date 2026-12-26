extends RefCounted
## Lampposts of the towns (scripts/world3d/street_lamps.gd; owner, 2026-12-26): on the strip behind a kerb or at the corner of a house, never
## out on the paving. The places are looked at from the ground's own kinds and the buildings, not by the rule that found them.

const SEEDS := [7, 11, 20260706]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: every lamppost stands behind a kerb or at a wall", stand]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func stand() -> void:
	var c := StreetLamps.cfg()
	var towns := 0
	for seed_: int in SEEDS:
		var g := WorldCache.shared(seed_, runner.get("_world_cfg"))
		var world := WorldMap.new()
		world.draws = false
		world.setup(g, runner.get("_world_cfg"))
		var ground := Ground3D.new()
		ground.world = world
		var kerb := KerbLines.of_world(g, func(q: Vector2i) -> int: return ground.world_kind(q))
		var town := g.town
		var middle := Vector2i((Vector2(town.plaza.get_center()) / 16.0).floor())
		var lamps: Array = []
		for y in range(-2, 2):
			for x in range(-2, 2):
				lamps.append_array(StreetLamps.all_in(g, kerb, middle + Vector2i(x, y)))
		towns += 1
		_check(lamps.size() >= 6, "seed %d: %d lampposts round the market" % [seed_, lamps.size()])
		var doors: Array = town.buildings.filter(func(b: Dictionary) -> bool: return b.get("door") is Vector2i and not bool(b.get("plot", false)))
		for l: Dictionary in lamps:
			var p: Vector2 = l.at
			var cell := Vector2i(p.floor())
			var at := "seed %d: the lamppost at %s " % [seed_, p.snapped(Vector2(0.1, 0.1))]
			_check(town.building_at(cell).is_empty(), at + "stands in a house")
			if l.wall:
				var wall := Vector2i((p - l.out * (float(c.from_wall) + 0.1)).floor())
				var beside := Vector2(-l.out.y, l.out.x) * 0.2
				_check(not town.building_at(Vector2i((Vector2(wall) + Vector2(0.5, 0.5) + beside).floor())).is_empty() or not town.building_at(Vector2i((p - l.out * 0.5 + beside).floor())).is_empty()
						or not town.building_at(Vector2i((p - l.out * 0.5 - beside).floor())).is_empty(), at + "has no wall behind it")
			else:
				_check(town.is_island(cell) or not kerb.kind(cell) in [KerbLines.PAVED, KerbLines.LANE], at + "stands on the road")
				var far := KerbLines.nearest(kerb, p).x
				_check(far < 0.6 and far > 0.3, at + "is %.2f from the kerb" % far)
			var lantern: Vector2 = p + l.out * float(c.arm)  # (what hangs over the street; an island's round kerb cuts through its cells)
			var over := kerb.kind(Vector2i((p + l.out).floor())) == KerbLines.PAVED
			if town.is_island(cell):
				var lines := kerb.rings_in(Rect2(lantern, Vector2.ZERO)).filter(func(r: Dictionary) -> bool: return Geometry2D.is_point_in_polygon(p, r.at))
				over = lines.size() == 1 and not Geometry2D.is_point_in_polygon(lantern, lines[0].at)
			_check(over, at + "turns its arm from the street")
			for b: Dictionary in doors:
				var door := Vector2(b.door) + Vector2(0.5, 0.5) + Vector2(KerbLines._way_out(b)) * 0.5
				_check(p.distance_to(door) > 1.2, at + "stands before a door")
			var plant := town.plant_at(cell)
			_check(not SettlementPlanting.is_blocking(plant) and not plant in [SettlementPlanting.BUSH_SMALL, SettlementPlanting.BUSH_BERRY], at + "stands in a bush or a tree")
			for t: Dictionary in town.props:
				_check((t.cell as Vector2i) != cell, at + "stands in a " + String(t.kind))
			for o: Dictionary in lamps:
				_check(o == l or p.distance_to(o.at) >= float(c.apart) - 0.01, at + "has another right beside it")
		var again := StreetLamps.all_in(g, kerb, middle)
		StreetLamps._spots.clear()
		_check(str(again) == str(StreetLamps.all_in(g, kerb, middle)), "seed %d: other lamps the second time" % seed_)
		ground.free()
		world.free()
	_check(towns == SEEDS.size(), "a town is missing")
