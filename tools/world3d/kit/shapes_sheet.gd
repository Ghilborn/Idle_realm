extends "res://tools/world3d/kit/sheet.gd"
## Houses of a home city as the game makes them, with and without their shapes (HouseShapes, S2-34), on a bare street:
##   OUT=/tmp/x bash tools/world3d/kit/shapes_sheet.sh 7/20:14 7/20,45,46:22:0.0625 7/20:14@2        seed/houses:hour[:blocks][@zoom]
##   --plain: without their shapes     --plan=20:{"jetty":true,...}: other shapes than the town gave them     --city=1: the seed's next city
##   --only=chimney,bay: only houses with one of these, whatever houses the shot names
## The cells that are solid beside a house are printed. In the game itself: tools/world3d/shot_game.sh ... --shapes=0

const APART := 13.0  # units from house to house, across the picture

var towns := {}


func _shot(what: String) -> void:
	var zoom := float(what.get_slice("@", 1)) if what.contains("@") else 1.0
	var bits := what.get_slice("@", 0).split(":")
	if place != null:
		for k in place.get_children():
			grid.clear_walls(k)
		place.free()
	place = Node3D.new()
	root.add_child(place)
	RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[2]) if bits.size() > 2 else 0.0)
	var now := clock.at(float(bits[1]))
	clock.apply(now)
	var args := OS.get_cmdline_user_args()
	var town := _town(int(bits[0].get_slice("/", 0)), int(_value(args, "--city=", "0")))
	var only := _value(args, "--only=", "").split(",", false)
	var list: Array = town.buildings.filter(func(b: Dictionary) -> bool: return b.has("shapes") and Array(only).any(func(k: String) -> bool: return b.shapes.has(k))) if not only.is_empty() \
		else Array(bits[0].get_slice("/", 1).split(",")).map(func(s: String) -> Dictionary: return town.buildings.filter(func(b: Dictionary) -> bool: return int(b.sid) == int(s))[0])
	var wide := ceili(sqrt(list.size() * 0.5)) if list.size() > 2 else list.size()
	var sum := Vector3.ZERO
	var asked := _value(args, "--plan=", "")
	for i in list.size():
		var b: Dictionary = (list[i] as Dictionary).duplicate()
		b["level"] = 0
		if args.has("--plain"):
			b.erase("shapes")
		if asked != "":
			b["shapes"] = str_to_var(asked)
		var k := KitHouse.new()
		k.clock = clock
		if not k.setup(b):
			print("NOT BUILT ", k.problem)
			continue
		k.by_itself = false
		k.lamps = now.lamps
		var across := (i % wide) - (wide - 1) * 0.5
		k.position = (Vector3(1, 0, -1) * across + Vector3(1, 0, 1) * (i / wide) * 1.35) * APART / sqrt(2.0) - Vector3(k.size.x, 0.0, k.size.y) * 0.5
		place.add_child(k)
		k.join(grid)
		k.step(0.0)
		sum += k.position + Vector3(k.size.x, 0.0, k.size.y) * 0.5
		print("HOUSE sid%d %s at %s: %s, %d triangles, solid %s" % [b.sid, b.type, b.rect.position, b.get("shapes", {}), k.triangles().closed, HouseShapes.solid(b)])
	_bare()
	var look := sum / maxi(list.size(), 1) + Vector3(1, 0, 1) * -0.9
	look += Vector3(0.7071068, 0.0, -0.7071068) * pan.x + Vector3(-0.3535534, 0.8660254, -0.3535534) * pan.y
	Iso3D.aim(cam, look, maxf(16.0, wide * APART * 1.05) / zoom * Iso3D.PX)
	cam.current = true
	for i in 14:
		grid.step(0.05, Vector2(look.x, look.z))
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s%s.png" % [out, what.replace(":", "_").replace("/", "_").replace(",", "-").replace("@", "_x"), "_plain" if args.has("--plain") else ""]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)


static func _value(args: PackedStringArray, name_: String, or_else: String) -> String:
	for a in args:
		if a.begins_with(name_):
			return a.trim_prefix(name_)
	return or_else


func _town(seed_value: int, nth: int) -> SettlementTown:
	var key := [seed_value, nth]
	if not towns.has(key):
		HouseShapes.put(1)
		KitHouse.read_sheets()
		SetLibrary.hold(SetLayer.ARRAYS)
		var gen := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
		towns[key] = gen.town if nth == 0 else gen.sites.town_for(gen.sites.city_plans_in(Rect2i(-2600, -2600, 5200, 5200))[nth - 1])
	return towns[key]
