extends SceneTree
## The part of check_house.py that needs the engine: takes the buildings of one type out of the cities of some worlds, checks them and
## takes their pictures. Run it through check_house.py.
##   ... --script res://tools/world3d/check_house.gd -- --type=house,tailor --seeds=7,9 --out=/tmp/houses [--style=timber] [--nth=0] [--only=open_night]

const SHOTS := [["closed", 12.0, 0.0], ["closed", 22.0, 0.0], ["closed", 12.0, 0.0625], ["closed", 22.0, 0.0625],
	["in", 12.0, 0.0], ["in", 22.0, 0.0], ["in", 12.0, 0.0625], ["in", 22.0, 0.0625]]
const MOST := {"house": 40000, "hall": 100000}  # (a castle is larger than the screen: about half of it is seen at once)
const HALLS := ["tavern", "inn", "castle", "temple", "warriors_guild", "mages_guild", "rangers_guild", "barracks", "jail", "hospital", "fighting_pit", "bank", "manor"]
const SMALL := 400  # pixels of a picture on the sheet

var clock := SkyClock.new()
var grid: LightGrid
var cam := Camera3D.new()
var house: KitHouse
var ground: MeshInstance3D
var opt := {"type": "house", "seeds": "1", "out": "/tmp/houses", "style": "", "nth": "0", "only": "", "size": "640"}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	for a in OS.get_cmdline_user_args():
		opt[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1)
	if opt.has("sheet"):
		for t: String in String(opt.sheet).split(","):
			_sheet(t)
		quit()
		return
	if opt.has("layout"):  # a world of that layout version (9: what new worlds of the 3D game get)
		BuildingShape.set_layout_version(int(opt.layout))
	var types := String(opt.type).split(",")
	WorldCache.test_dir = "res://.godot/test_worlds"
	DirAccess.make_dir_recursive_absolute(opt.out)
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	root.add_child(we)
	clock.sun = SkyClock.make_sun()
	root.add_child(clock.sun)
	clock.environment = we.environment
	clock.live_sun = true
	grid = LightGrid.new()
	root.add_child(grid)
	root.add_child(cam)
	var over := CanvasLayer.new()
	root.add_child(over)
	over.add_child(SkyClock.edge())
	KitHouse.begin()  # (as in the game: flat roofs of castle stone round any corner)
	var first := KitHouse.new()  # (loads what all houses need, so that the times below are those of a house)
	first.by_itself = false
	first.setup(KitHouse.sample("house", "S", Vector2i(900, 900), 1, "timber"))
	root.add_child(first)
	first.open("in")
	first.queue_free()
	for s: String in String(opt.seeds).split(","):
		for t: String in types:
			opt.type = t
			await _one(int(s))
	quit()


## All pictures of a type on one: a row for each world, the kinds side by side.
func _sheet(type: String) -> void:
	var names: Array = SHOTS.map(_name)
	names.append("upstairs_night")
	var worlds: Array[int] = []
	var used := {}
	for f in DirAccess.get_files_at(opt.out):
		if f.begins_with(type + "_") and f.ends_with(".png") and f.trim_prefix(type + "_").get_slice("_", 0).is_valid_int():
			var w := int(f.trim_prefix(type + "_").get_slice("_", 0))
			if not worlds.has(w):
				worlds.append(w)
			used[f.trim_suffix(".png").trim_prefix("%s_%d_" % [type, w])] = true
	worlds.sort()
	names = names.filter(func(n: String) -> bool: return used.has(n))
	if names.is_empty():
		return
	var all := Image.create(names.size() * SMALL, worlds.size() * SMALL, false, Image.FORMAT_RGB8)
	for y in worlds.size():
		for x in names.size():
			var file := "%s/%s_%d_%s.png" % [opt.out, type, worlds[y], names[x]]
			if not FileAccess.file_exists(file):
				continue
			var im := Image.load_from_file(file)
			im.convert(Image.FORMAT_RGB8)
			im.resize(SMALL, SMALL, Image.INTERPOLATE_LANCZOS)
			all.blit_rect(im, Rect2i(0, 0, SMALL, SMALL), Vector2i(x, y) * SMALL)
	all.save_jpg("%s/sheet_%s.jpg" % [opt.out, type], 0.88)
	print("SHEET %s/sheet_%s.jpg: worlds %s, across %s" % [opt.out, type, worlds, ", ".join(names)])


static func _name(shot: Array) -> String:
	return "%s_%s%s" % ["open" if shot[0] == "in" else "closed", "day" if shot[1] < 18.0 else "night", "_blocky" if shot[2] > 0.0 else ""]


## The building of this type in the home city of a world.
func _find(seed_: int) -> Dictionary:
	if SetCatalogue.from_kit(opt.type):  # a drawn plan by its name; the world's number turns it: 0 S, 1 E, 2 N, 3 W
		var side: String = SetCatalogue.SIDES[seed_ % 4]
		var b := SetCatalogue.building_dict(opt.type, side, Vector2i(900, 900), 1, "residential")
		b["stories"] = int(SetCatalogue.info(opt.type).stories)
		b["box_stories"] = b.stories
		b["vseed"] = seed_
		return b
	var gen := WorldCache.shared(seed_, GameData.load_json("res://data/world_gen.json"))
	var left := int(opt.nth)
	for b: Dictionary in gen.town.buildings:
		if b.type == opt.type and bool(b.get("placeholder", false)) and not bool(b.get("plot", false)):
			left -= 1
			if left < 0:
				return b
	return {}


func _say(ok: bool, seed_: int, what: String, text: String) -> void:
	print("%s %s %d %s: %s" % ["PASS" if ok else "FAIL", opt.type, seed_, what, text])


func _one(seed_: int) -> void:
	var b := _find(seed_)
	if b.is_empty():
		_say(false, seed_, "building", "the city of this world has none")
		return
	var own := KitHouse.style_of(b)
	if opt.style != "":
		b = KitHouse.in_style(b, opt.style)
	var style := KitHouse.style_of(b)
	var lacks := KitHouse.lacks(b)
	_say(lacks.is_empty(), seed_, "pieces", "all of %s%s" % [style, "" if style == own else ", dressed over: its own is " + own] if lacks.is_empty() else ", ".join(lacks))
	Iso3D.origin = b.rect.position
	house = KitHouse.new()
	house.by_itself = false
	house.clock = clock
	if not house.setup(b):
		_say(false, seed_, "stands", house.problem)
		house.free()
		return
	var t := "outside %.0f ms, main thread %.1f ms" % [house.make_ms, house.main_ms]
	root.add_child(house)
	house.join(grid)
	var size: Vector2 = house.size
	# (a narrow lane before the door only: the critic judges the house, not the paving)
	var step_: Vector2 = Vector2(house.outside() - house.cell) + Vector2(0.5, 0.5)
	var road := func(x: float, z: float) -> float:
		return clampf(1.7 - Vector2(x, z).distance_to(step_) * 0.55, 0.0, 1.0)
	ground = GroundPatch.make(Rect2(-16, -16, size.x + 32, size.y + 32), Rect2(-90, -90, 1, 1), road, 5)
	root.add_child(ground)
	for i in SHOTS.size():
		var name_ := _name(SHOTS[i])
		if opt.only == "" or name_ in String(opt.only).split(","):
			await _shot(seed_, name_, SHOTS[i][0], SHOTS[i][1], SHOTS[i][2])
	if house.floors().size() > 1:
		if opt.only == "" or "upstairs_night" in String(opt.only).split(","):
			await _shot(seed_, "upstairs_night", "up_in", 22.0, 0.0)
		if "upstairs_day" in String(opt.only).split(","):
			await _shot(seed_, "upstairs_day", "up_in", 13.0, 0.0)
	house.open("in")
	var tri := house.triangles()
	var most: int = MOST["hall" if String((SetCatalogue.info(opt.type).get("types", [opt.type]) as Array)[0]) in HALLS else "house"]
	_say(maxi(tri.closed, tri.open) <= most, seed_, "triangles", "closed %d, open %d, most %d" % [tri.closed, tri.open, most])
	print("NOTE %s %d time: %s, rooms %.0f ms, main thread %.1f ms; stand-ins: %s" % [opt.type, seed_, t, house.make_ms, house.main_ms, ", ".join(tri.stand_ins) if not tri.stand_ins.is_empty() else "none"])
	for f: Dictionary in Interiors.layout_of(b).floors:
		print("ROOMS %s %d floor %d: %s" % [opt.type, seed_, f.level, ", ".join((f.rooms as Array).map(func(r: Dictionary) -> String: return "%s %d%s" % [r.type, r.cells.size(), "" if (InteriorLayout.furnish_plan(opt.type).get("rooms", {}) as Dictionary).get(r.type, {}).has("sets") else " (no sets)"]))])
	_lamps(seed_)
	_reach(seed_, b)
	house.queue_free()
	ground.queue_free()
	await process_frame


## Exactly one focal light in every room, few on a floor, and no table burnt white.
func _lamps(seed_: int) -> void:
	var bad: Array[String] = []
	var n := 0
	var lay := Interiors.layout_of(house.b)
	for level in (lay.get("floors", []) as Array).size():
		var many := {}
		for l: Dictionary in house.lights(level):
			many[l.room] = int(many.get(l.room, 0)) + int(l.focal)
			n += 1
		if house.lights(level).size() > KitLight.most_of(lay.floors[level]):
			bad.append("%d lamps on floor %d" % [house.lights(level).size(), level])
		for r: Dictionary in lay.floors[level].rooms:
			if int(many.get(r.id, 0)) != 1 and (lay.floors[level].rooms as Array).size() <= KitLight.MOST:
				bad.append("%s has %d focal lights" % [r.type, many.get(r.id, 0)])
		for f: Dictionary in lay.floors[level].furniture:
			if KitLight.rank(f.tag) >= 0 and KitLight.sum_at(house.lights(level), f.room, Vector2(f.cell - house.cell) + Vector2(f.size) * 0.5) > KitLight.BLEACH + 0.01:
				bad.append("%s is bleached" % f.tag)
	_say(bad.is_empty(), seed_, "light", "one focal light in each room, %d lamps in all" % n if bad.is_empty() else ", ".join(bad))


## Every seat, bed and station can be walked to from the street door (upstairs: from the landing).
func _reach(seed_: int, b: Dictionary) -> void:
	var lost: Array[String] = []
	var n := 0
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		_say(false, seed_, "reach", "no rooms")
		return
	for level in (lay.floors as Array).size():
		var f: Dictionary = lay.floors[level]
		var room_of := {}
		var blocked := {}
		var gates := {}
		for r: Dictionary in f.rooms:
			for c: Vector2i in r.cells:
				room_of[c] = r.id
		for d: Dictionary in f.doors:
			gates[[d.cell, d.to]] = true
			gates[[d.to, d.cell]] = true
		for p: Dictionary in f.furniture:
			if Interiors.blocks(p):
				for c in Interiors.piece_cells(p):
					blocked[c] = true
		for s: Dictionary in f.stairs:
			for c: Vector2i in s.cells:
				blocked[c] = true
		var stair: Dictionary = {} if (lay.floors[0].stairs as Array).is_empty() else lay.floors[0].stairs[0]
		var start: Vector2i = b.inside if level == 0 else stair.get("landing_in", stair.get("landing", b.inside))
		var seen := {start: true}
		var todo: Array[Vector2i] = [start]
		while not todo.is_empty():
			var c: Vector2i = todo.pop_back()
			for d in Interiors.DIRS:
				var o := c + d
				if not seen.has(o) and room_of.has(o) and not blocked.has(o) and (room_of[o] == room_of.get(c) or gates.has([c, o])):
					seen[o] = true
					todo.append(o)
		for p: Dictionary in f.furniture:
			if p.role_anchor in ["seat", "bed", "workstation", "counter"]:
				n += 1
				var got := false
				for c in Interiors.piece_cells(p):
					for d in Interiors.DIRS:
						got = got or seen.has(c) or (seen.has(c + d) and (room_of.get(c + d) == p.room))
				if not got:
					lost.append("%s at %s" % [p.tag, p.cell - (b.rect as Rect2i).position])
		if level == 0 and not stair.is_empty() and not seen.has(stair.get("foot_in", stair.foot)):
			lost.append("the stair")
	_say(lost.is_empty(), seed_, "reach", "%d seats, beds and stations" % n if lost.is_empty() else "nobody gets to " + ", ".join(lost))


func _shot(seed_: int, name_: String, state: String, hour: float, voxel: float) -> void:
	RenderingServer.global_shader_parameter_set("w3_voxel", voxel)
	var now := clock.at(hour)
	clock.apply(now)
	house.lamps = now.lamps
	house.open(state)
	house.step(3.0)
	var size: Vector2 = house.size
	var tall: float = KitHouse.EAVES + (BuildingKit.look(house.b).storeys - 1) * 2.14 + 2.4 if state == "closed" else (2.4 if state == "in" else 4.6)
	var wide := (size.x + size.y) * 0.7072 + 0.7
	var high: float = wide * 0.5 + tall * 0.87 + 0.8
	var look := Vector3(size.x * 0.5, tall * 0.42, size.y * 0.5)
	Iso3D.aim(cam, look, maxf(wide, high) * Iso3D.PX)
	cam.current = true
	for i in 8:  # (the light grid needs some drawings to settle)
		grid.step(0.05, Vector2(look.x, look.z))
		house.step(0.03)
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("%s/%s_%d_%s.png" % [opt.out, opt.type, seed_, name_])
