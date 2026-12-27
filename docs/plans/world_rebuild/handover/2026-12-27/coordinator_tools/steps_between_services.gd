extends SceneTree
func _init() -> void:
	var cfg: Dictionary = GameData.load_json("res://data/world_gen.json")
	var use := ["bank", "blacksmith", "general_store", "tavern", "healer"]
	var seeds := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="): seeds = Array(a.get_slice("=", 1).split(",")).map(func(x: String) -> int: return int(x))
	for s: int in seeds:
		for v: int in [8, 9]:
			BuildingShape.set_layout_version(v)
			var t := WorldGenerator.new(s, cfg).town
			var from: Array[Vector2i] = [t.spawn_cell]
			var gate: Array[Vector2i] = []
			for e: Dictionary in t.exits: gate.append(e.cell)
			var row := "WK %d v%d" % [s, v]
			var between := 0
			var n := 0
			var from_gate := 0
			var m := 0
			for a: String in use:
				var b := t.service_nearest(a, t.spawn_cell)
				if b.is_empty():
					row += " no-" + a
					continue
				row += " %s:%d" % [a, t.service_steps(a, t.spawn_cell)]
				for c: String in use:
					if c != a:
						var d := t.service_steps(c, b.get("door_front", b.door) as Vector2i)
						if d >= 0: 
							between += d
							n += 1
				for g in gate:
					var d := t.service_steps(a, g)
					if d >= 0:
						from_gate += d
						m += 1
			print(row, " | between %.1f | gate to service %.1f" % [float(between) / maxi(1, n), float(from_gate) / maxi(1, m)])
	quit()
