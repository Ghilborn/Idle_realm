extends SceneTree
func _init() -> void:
	BuildingShape.set_layout_version(9)
	for a in OS.get_cmdline_user_args():
		for x in a.get_slice("=", 1).split(","):
			var t0 := Time.get_ticks_msec()
			var town: SettlementTown = WorldGenerator.new(int(x), GameData.load_json("res://data/world_gen.json")).town
			var n := 0; var fenced: Array = []; var by := {}
			for b in town.buildings:
				if b.has("lot"): n += 1
				if b.has("fenced"):
					fenced.append(b); by[b.type] = by.get(b.type, 0) + 1
			var props := town.props.filter(func(p): return String(p.kind) in TownYards.KINDS).size()
			print("Y %s: %d of %d lots fenced, %d things; %s; %d ms" % [x, fenced.size(), n, props, by, Time.get_ticks_msec() - t0])
			for b in fenced.slice(0, 40): print("  %s %s %s rect %s" % [b.type, b.fenced.theme, b.fenced.round, b.fenced.rect])
	quit()
