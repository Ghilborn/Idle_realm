extends "res://tools/world3d/boat_shot.gd"
## Pictures of the travellers on a trade road in the running game (S4-06), day and night, with triangles and draws:
##   bash tools/world3d/road_shot.sh OUT --seed=7 --hour=14,22 [--away=7]     the wagon so many units from the hero, who stands beside the road; --film=120 as boat_shot.gd
##   --dice=1,2,3 or Grey:ochre,Bay:blue several parties one after the other (OUT_d1_h14.png ...); --roadfolk=0 the same road without them; --near=x,y where a road is looked for

var _folk: RoadFolk


func _run() -> void:
	seed(1)
	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame
	_m = current_scene
	_hero = _m.hero
	_view = _m.view3d
	_m.spawner.process_mode = Node.PROCESS_MODE_DISABLED
	await create_timer(1.0).timeout
	_hero.set_process(false)
	_view.set_process(false)
	var way := PackedVector2Array()
	var finder := RoadFolk.new()
	for l: Node in _view.layers:
		if l is WaysideLayer:
			finder.layer = l
			_folk = (l as WaysideLayer).folk
	var near := Vector2i(int(str(_o.get("near", "0,0")).get_slice(",", 0)), int(str(_o.get("near", "0,0")).get_slice(",", 1)))
	var gen: WorldGenerator = _m.generator
	for ring in range(0, 7):
		for i in maxi(1, ring * 6):
			if way.is_empty():
				var c := near + Vector2i(Vector2.from_angle(TAU * i / maxi(1, ring * 6)) * ring * 40.0)
				var q := gen.roads._nearest_net(c, 40)
				if q.x < 1 << 29:
					way = finder.way_near(q)
	if way.is_empty():
		print("NO TRIP: no road near")
		quit(1)
		return
	var mid := RoadFolk.along(way, RoadFolk.length_of(way) * float(_o.get("share", "0.5")))
	var at := Vector2i((mid[0] as Vector2).floor())
	var side := Vector2(-(mid[1] as Vector2).y, (mid[1] as Vector2).x)
	var stand := Vector2i(((mid[0] as Vector2) + side * float(_o.get("side", "3.2"))).floor())
	print("SHOT ROAD %d units, past %s, hero at %s" % [int(RoadFolk.length_of(way)), at, stand])
	_hero.teleport(stand)
	for h in str(_o.hour).split(","):
		_hour(h)
		for dice in str(_o.get("dice", "5")).split(","):
			await _stand()
			if _folk != null:
				if not _folk.party.is_empty():
					_folk.end()
				_folk._rng.seed = hash(dice) if dice.contains(":") else int(dice)
				var t := Time.get_ticks_usec()
				finder.way_near(at)
				var t1 := Time.get_ticks_usec()
				var comes := _folk.begin(way.duplicate(), float(_o.get("away", "9")), _o.get("back", "0") == "1")
				if dice.contains(":"):
					_folk.party.look = {"coat": dice.get_slice(":", 0), "dye": dice.get_slice(":", 1)}
					_folk.party.dice = hash(dice)
				for part in 4:
					_folk._make_on()
				print("SHOT COMES %s with %s, its way found in %.1f ms, made in %.1f ms" % [comes, _folk.party.get("look"), (t1 - t) / 1000.0, (Time.get_ticks_usec() - t1) / 1000.0])
			_o.warm = _o.get("warm", "30")
			if _folk != null and not _folk.party.is_empty() and _o.has("who"):
				for a: Actor3D in _folk.party.folk:
					var mi: MeshInstance3D = a.body._mounted_slots["crowd"][0]
					print("SHOT WHO %s mesh %d of %s, lod %.2f, step %d, children %s" % [mi.name, mi.get_meta("meshes").find(mi.mesh), mi.get_meta("meshes").map(func(m: Mesh) -> int: return m.surface_get_array_index_len(0) / 3), mi.lod_bias, Quality3D.step, mi.get_parent().get_children().map(func(n: Node) -> String: return n.name)])
			await _shoot("%s%s_h%s" % [_o.out, "_d" + dice.replace(":", "_") if str(_o.get("dice", "5")).contains(",") else "", h], "road", h)
	quit()
