extends SceneTree
## A number for all rooms of worlds 7 and 9 at a layout version: the older worlds must keep theirs (4254606516/3465397737 and 2784420147/2136295816).  ... --script res://tools/world3d/room_hash.gd -- 8
func _init(): run.call_deferred()
func run():
	WorldCache.test_dir = "res://.godot/test_worlds"
	for ver in [int(OS.get_cmdline_user_args()[0])]:
		BuildingShape.set_layout_version(ver)
		for s in [7, 9]:
			var gen = WorldCache.shared(s, GameData.load_json("res://data/world_gen.json"))
			var all := []
			var n := 0
			var by := {}
			for b in gen.town.buildings:
				if not Interiors.handles(b): continue
				var l := Interiors.layout_of(b).duplicate(true)
				l.erase("ms")
				all.append(hash(var_to_str(l)))
				n += 1
				if b.type in ["house", "general_store"]: by[b.type] = by.get(b.type, []) + [hash(var_to_str(l))]
			print("HASH v", ver, " seed ", s, " n ", n, " ", hash(all), " others ", hash(by))
	quit()
