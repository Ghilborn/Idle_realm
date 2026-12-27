extends SceneTree
## Real worlds in version 8 and 9: the city, what stands near it, time.
func _init() -> void:
	var cfg: Dictionary = GameData.load_json("res://data/world_gen.json")
	var seeds := [7]
	var vers := [8, 9]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="): seeds = Array(a.get_slice("=", 1).split(",")).map(func(x: String) -> int: return int(x))
	for s: int in seeds:
		for v: int in vers:
			BuildingShape.set_layout_version(v)
			var t0 := Time.get_ticks_msec()
			var g := WorldGenerator.new(s, cfg)
			var t := g.town
			var l: SettlementLayout = t.settlement.layout
			var ms := Time.get_ticks_msec() - t0
			var homes := l.count_type("house") + l.count_type("villa") + l.count_type("shack")
			var wet := 0
			for b: Dictionary in t.buildings:
				for y in range(b.rect.position.y, b.rect.end.y):
					for x in range(b.rect.position.x, b.rect.end.x):
						if BuildingShape.contains(BuildingShape.parts_of(b), Vector2i(x, y)) and l.kind[l.idx(Vector2i(x, y) - t.origin)] in [SettlementLayout.Kind.WATER, SettlementLayout.Kind.ROCK]: wet += 1
			var guard := 0
			while not g.roads.warm_step(t.spawn_cell, 60000) and guard < 100000: guard += 1
			var joined := 0
			for ex: Dictionary in t.exits:
				var e: Vector2i = ex.get("cell", ex.get("at", Vector2i.ZERO))
				var ok := false
				for dy in range(-6, 7):
					for dx in range(-6, 7):
						ok = ok or g.roads.is_road(e + Vector2i(dx, dy))
				joined += int(ok)
			var near: Array = g.pois.pois_in_rect(t.bounds.grow(-4)).map(func(p: Dictionary) -> String: return p.type)
			print("W %d v%d site %d: %d buildings %d homes, problems %s, wet %d, exits %d of %d on a road, docks %d, places inside the site %s, %d ms" % [s, v, l.size.x, l.buildings.size(), homes, l.problems, wet, joined, t.exits.size(), l.docks.size(), near, ms])
	quit()
