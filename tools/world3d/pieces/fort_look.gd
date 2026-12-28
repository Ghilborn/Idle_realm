extends SceneTree
## Pictures of the city walls alone in the game's light and angle, beside a castle house (S3-09): --full=0 with the light stones of older phones.
##   SIZE=1080x1920 bash tools/world3d/pieces/fort_look.sh OUT.png [--hour=14,22] [--plan=corner|inner|gate|gate_in] [--full=0|1] [--voxel=0.0625] [--zoom=1] [--pan=right,up] [--desert=1]

var _o := {"out": "/tmp/fort.png", "hour": "14", "plan": "corner", "full": "1", "zoom": "1", "pan": "0,0", "voxel": "0", "desert": "0", "house": "1"}
var grid := LightGrid.new()


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			_o[a.get_slice("=", 0).substr(2)] = a.get_slice("=", 1)
	_run.call_deferred()


func _run() -> void:
	WallLayer.on = 1
	Iso3D.origin = Vector2i.ZERO
	var clock := SkyClock.new()
	var air := WorldEnvironment.new()
	air.environment = SkyClock.film()
	root.add_child(air)
	clock.sun = SkyClock.make_sun()
	clock.environment = air.environment
	clock.live_sun = true
	root.add_child(clock.sun)
	root.add_child(grid)
	var cam := Camera3D.new()
	root.add_child(cam)
	var over := CanvasLayer.new()
	over.add_child(SkyClock.edge())
	root.add_child(over)
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	RenderingServer.global_shader_parameter_set("w3_voxel", float(_o.voxel))
	var place := Node3D.new()
	root.add_child(place)
	_ground(place)
	var walls := _walls(place)
	var houses: Array[Node3D] = []
	if _o.house == "1":
		KitHouse.read_sheets()
		var b := KitHouse.sample("jail", "S", Vector2i(-3, -2), 5, "castlestone", Vector2i(8, 7), 2)
		var k := KitHouse.new()
		k.clock = clock
		k.by_itself = false
		k.setup(b)
		place.add_child(k)
		k.join(grid)
		houses.append(k)
	var at := Vector3(6.0, 1.0, 6.0) + Vector3(0.7071068, 0.0, -0.7071068) * float(str(_o.pan).get_slice(",", 0)) + Vector3(-0.3535534, 0.8660254, -0.3535534) * float(str(_o.pan).get_slice(",", 1))
	Iso3D.aim(cam, at, root.size.y / 1.5 / float(_o.zoom))
	cam.current = true
	for h: String in str(_o.hour).split(","):
		var now := clock.at(float(h))
		clock.apply(now)
		for k: KitHouse in houses:
			k.lamps = float(now.lamps)
			k.step(0.0)
		for mi: MeshInstance3D in walls:
			mi.set_instance_shader_parameter("fire_b", KitHouse._mean_one(KitLight.CANDLE) * float(now.lamps))
		for f: Array in _torches:
			grid.tint(f[0], (WallLayer.FLAME[1] as Color).srgb_to_linear() * float(f[1] if f.size() > 1 else WallLayer.FLAME[3]) * LampKeeper.POWER * float(now.lamps))
		for i in 16:
			grid.step(0.05, Vector2(at.x, at.z))
			await process_frame
		await RenderingServer.frame_post_draw
		var file := str(_o.out).get_basename() + ("_h%s" % h if str(_o.hour).contains(",") else "") + ".png"
		root.get_texture().get_image().save_png(file)
		print("SHOT ", file)
	quit()


var _torches: Array = []


func _ground(place: Node3D) -> void:
	var f := Grey3D.Faces.new()
	f.face(Vector3(-40, 0, -40), Vector3.RIGHT * 80, Vector3.BACK * 80, "grass", Vector3(0.42, 0.50, 0.30))
	f.face(Vector3(-40, 0.01, 14), Vector3.RIGHT * 80, Vector3.BACK * 4, "cobbles", Vector3(0.62, 0.57, 0.52))
	f.face(Vector3(2 if str(_o.plan).begins_with("gate") else 14, 0.012, -40), Vector3.RIGHT * (7 if str(_o.plan).begins_with("gate") else 4), Vector3.BACK * 80, "cobbles", Vector3(0.62, 0.57, 0.52))
	place.add_child(f.node())


## A corner towards the camera, its two arms going back past the house.
func _walls(place: Node3D) -> Array[MeshInstance3D]:
	var far := 11
	var kind := func(c: Vector2i) -> String: return "wall" if c.x == far and c.y <= far or c.y == far and c.x <= far else ""
	var out := func(c: Vector2i) -> bool: return c.x > far or c.y > far
	if _o.plan == "inner":  # the same seen from inside: the arms come towards the camera
		kind = func(c: Vector2i) -> String: return "wall" if c.x == -6 and c.y >= -6 or c.y == -6 and c.x >= -6 else ""
		out = func(c: Vector2i) -> bool: return c.x < -6 or c.y < -6
	var gate: bool = str(_o.plan).begins_with("gate")
	if gate:  # a gate that looks to the south, or away from the camera
		kind = func(c: Vector2i) -> String: return "wall" if c.y == 6 and absi(c.x - 5) > 5 else "tower" if c.y == 6 and absi(c.x - 5) == 5 else "gate" if c.y == 6 else ""
		out = func(c: Vector2i) -> bool: return c.y > 6 if _o.plan == "gate" else c.y < 6
	var list: Array[WallLayer.Piece] = []
	var dark := PackedVector3Array()
	for y in range(-20, 21):
		for x in range(-20, 21):
			var c := Vector2i(x, y)
			if kind.call(c) != "wall":
				continue
			var p := WallLayer.Piece.new()
			for q: Array in WallLayer.pieces(c, kind, out, _o.full == "0"):
				var t := WallLayer.lies(q[1])
				t.origin += Vector3(c.x + 0.5 + WallLayer.BACK, 0.0, c.y + 0.5 + WallLayer.BACK)
				p.list.append({"mesh": "fw_" + q[0] + " wall", "model": WallLayer.numbers()[q[0]], "at": t, "lead": q.size() > 2, "hung": false})
				if String(q[0]).begins_with("torch"):
					var d: Vector2i = WallLayer.SIDES[q[1]]
					_torches.append([grid.add(Vector2(c) + Vector2(0.5, 0.5) + Vector2(d) * WallLayer.FLAME_OUT, Color.BLACK, float(WallLayer.FLAME[0]) / LampKeeper.PX * LampKeeper.REACH)])
			list.append(p)
			dark.append_array(WallLayer.shade(c, kind, out, Vector3(c.x, 0.0, c.y)))
	var hung: Array = []
	if gate:
		var end := "_lo" if _o.full == "0" else ""
		var g := {"rect": Rect2i(2, 6, 7, 1), "castle": false}
		var parts: Array = [["gate_%s%s" % ["out" if _o.plan == "gate" else "in", end], Transform3D(Basis.IDENTITY, Vector3(5.5, 0, 6.5))], ["shield" + end, Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * WallLayer.SHIELD), Vector3(5.5, 0, 6.5) + WallLayer.SHIELD_AT)]]
		dark.append_array(WallLayer.gate_shade(g, Vector3(2, 0, 6)))
		for n in 2:
			var r := Rect2i(-1 if n == 0 else 9, 5, 3, 3)
			parts.append_array(WallLayer.tower_list({"rect": r, "gate": true}, [["torch", 12.0 if n == 0 else -12.0], ["tapestry", -4.0 if n == 0 else 4.0]], [false, n == 1], _o.full == "0").map(func(q: Array) -> Array: return [q[0], (q[1] as Transform3D).translated(Vector3(r.position.x, 0, r.position.y))]))
			dark.append_array(WallLayer.tower_shade({"rect": r, "gate": true}, Vector3(r.position.x, 0, r.position.y)))
			var a := deg_to_rad(12.0 if n == 0 else -12.0)
			_torches.append([grid.add(Vector2(r.position) + Vector2(1.5, 1.5) + Vector2(sin(a), cos(a)) * 1.9, Color.BLACK, float(WallLayer.GATE_FLAME[0]) / LampKeeper.PX * LampKeeper.REACH), WallLayer.GATE_FLAME[3]])
		var p := WallLayer.Piece.new()
		p.cell = Vector2i(5, 6)
		for q: Array in parts:
			p.list.append({"mesh": "fw_" + q[0] + " wall", "model": WallLayer.numbers()[q[0]], "at": (q[1] as Transform3D).translated(Vector3(WallLayer.BACK, 0, WallLayer.BACK)), "lead": false, "hung": String(q[0]).begins_with("tapestry") or String(q[0]).begins_with("shield")})
		list.append(p)
	var mi := MeshInstance3D.new()
	mi.mesh = WallLayer._surface(WallLayer.join(list, Vector2i.ZERO))
	for q in list:
		if not q.hung.is_empty():
			var h := MeshInstance3D.new()
			h.mesh = WallLayer._surface(q.hung)
			h.position = -Vector3(WallLayer.BACK, 0, WallLayer.BACK)
			h.material_override = KitHouse._material("models_in", false)
			place.add_child(h)
	mi.position = -Vector3(WallLayer.BACK, 0, WallLayer.BACK)
	mi.material_override = KitHouse._material("library", false, _o.desert == "1")
	if _o.desert == "1":
		mi.material_override.set_shader_parameter("stone_hue", DesertCity.hue())
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	place.add_child(mi)
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = dark
	var shade := MeshInstance3D.new()
	shade.mesh = WallLayer._surface(a)
	shade.material_override = KitHouse._plain()
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	place.add_child(shade)
	print("triangles of %d cells: %d, shadow %d" % [list.size(), (mi.mesh as ArrayMesh).surface_get_array_index_len(0) / 3, dark.size() / 3])
	return [mi]
