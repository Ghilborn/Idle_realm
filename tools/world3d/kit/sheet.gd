extends SceneTree
## Pictures of the kit in the game's own light and angle (stages/stage_2.md, S2-09).
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 1280x1280 --script res://tools/world3d/kit/sheet.gd -- --out=/tmp/kit SHOT ...
## or shorter: bash tools/world3d/kit/sheet.sh SHOT ...       pictures in /tmp/kit/
##   SHOT  house:timber/tailor:22[:0.0625]      a planned building of that style and type (ids.gd keeps them), at that hour, blocks of that size
##         room:timber/tailor:22                the same, opened: far walls, low walls and floor
##         models:slate_steep:12                every model whose name begins so, side by side
##         things:st_tub_lo,adobe_oven:12       these, beside each other on plaster, as they stand on a roof
##         rows:sandstone,adobe:12              what must meet, every order of two beside each other (rows:12: timber and fieldstone)
##   A shot may end in @zoom, as house:timber/house:12@1.5, and a type in #2 for the second such building.

const Stand := preload("res://tools/world3d/kit/stand.gd")
const DIR := "res://build/world3d/kit/"

var clock := SkyClock.new()
var grid: LightGrid
var cam := Camera3D.new()
var place: Node3D
var kit: Dictionary
var samples: Array = []
var shop_types: Array = []
var out := "/tmp/kit"
var pan := Vector2.ZERO  # --pan=right,up: moves the picture's middle, in units on the screen
var lamps := 1.0
var lights: Array = []
var tris_seen := 0
var life_seen := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var shots: Array = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--pan="):
			pan = Vector2(float(a.trim_prefix("--pan=").get_slice(",", 0)), float(a.trim_prefix("--pan=").get_slice(",", 1)))
		elif not a.begins_with("--"):
			shots.append(a)
	DirAccess.make_dir_recursive_absolute(out)
	kit = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/kit.json"))
	shop_types = GameData.load_json("res://data/building_kit.json").shop_types
	for name_ in DirAccess.get_files_at(DIR):
		if name_.begins_with("ids_") and name_.ends_with(".json"):
			samples.append_array((JSON.parse_string(FileAccess.get_file_as_string(DIR + name_)) as Dictionary).samples)
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	root.add_child(we)
	var sun := SkyClock.make_sun()
	root.add_child(sun)
	clock.sun = sun
	clock.environment = we.environment
	clock.live_sun = true
	grid = LightGrid.new()
	root.add_child(grid)
	root.add_child(cam)
	var over := CanvasLayer.new()
	root.add_child(over)
	over.add_child(SkyClock.edge())
	Iso3D.origin = Vector2i.ZERO
	for s: String in shots:
		await _shot(s)
	quit()


func _shot(what: String) -> void:
	var zoom := 1.0
	if what.contains("@"):
		zoom = float(what.get_slice("@", 1))
	var bits := what.get_slice("@", 0).split(":")
	if place != null:
		place.queue_free()
		grid.clear_walls(self)
	for n: int in lights:
		grid.remove(n)
	lights.clear()
	place = Node3D.new()
	root.add_child(place)
	var at := 2 if bits[0] != "rows" or not bits[1].is_valid_float() else 1
	var hour := float(bits[at]) if bits.size() > at else 12.0
	RenderingServer.global_shader_parameter_set("w3_voxel", float(bits[at + 1]) if bits.size() > at + 1 else 0.0)
	var now := clock.at(hour)
	clock.apply(now)
	lamps = now.lamps
	var look := Vector3.ZERO
	var high := 14.0
	match bits[0]:
		"house", "room":
			var s := _sample(bits[1])
			if s.is_empty():
				print("no such building: ", bits[1])
				return
			look = _house(s, bits[0] == "room")
			high = maxf(s.rect[2], s.rect[3]) * 0.75 + 9.0
		"models":
			look = _models(bits[1])
			high = look.y
			look.y = 0.0
		"things":
			look = _things(bits[1].split(","))
			high = look.y
			look.y = 0.5
		"stairs":  # stairs/wood:12  stairs/stone/40:12 (the camera turned by 40 degrees)
			_stairs(bits[1].get_slice("/", 0))
			high = 13.0
		"sample":  # sample:sample_timber_8-45:12  one model on bare ground (old_house.py)
			_show([{"mesh": bits[1], "at": Transform3D.IDENTITY, "roof": false, "id": ""}] as Array[Dictionary], _plain())
			for q: Array in JSON.parse_string(FileAccess.get_file_as_string(DIR + bits[1] + ".json")):  # its doors and windows
				var hung := MeshInstance3D.new()
				hung.mesh = (load("res://assets/world3d/pieces/%s.glb" % q[0]).instantiate().find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
				hung.material_override = _material()
				hung.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(q[4])), Vector3(q[1], q[2], q[3]))
				place.add_child(hung)
				hung.set_instance_shader_parameter("fire_b", KitHouse._mean_one(KitHouse.CANDLE) * lamps)
			_bare()
			look = Vector3(0.0, 2.2, 0.0)
			high = 13.0
		"rows":
			look = _rows(bits[1].split(",") if bits[1].contains("s") or bits[1].contains("g") else PackedStringArray(["timber", "fieldstone"]))
			high = look.y
			look.y = 0.0
	look += Vector3(0.7071068, 0.0, -0.7071068) * pan.x + Vector3(-0.3535534, 0.8660254, -0.3535534) * pan.y
	Iso3D.aim(cam, look, high / zoom * Iso3D.PX)
	cam.current = true
	if bits[0] == "stairs" and bits[1].contains("/"):
		cam.rotation_degrees.y += float(bits[1].get_slice("/", 1))
		cam.position = look + cam.basis.z * Iso3D.FAR
	for i in 14:  # (the light grid needs some drawings to settle)
		grid.step(0.05, Vector2(look.x, look.z))
		await process_frame
	await RenderingServer.frame_post_draw
	var file := "%s/%s.png" % [out, what.replace(":", "_").replace("/", "_").replace("#", "_").replace("@", "_x")]
	root.get_texture().get_image().save_png(file)
	print("SHOT ", file)


func _sample(want: String) -> Dictionary:
	var nth := int(want.get_slice("#", 1)) if want.contains("#") else 1
	want = want.get_slice("#", 0)
	for s: Dictionary in samples:
		if want == "%s/%s" % [s.style, s.type] or want == "%s/%d-%d" % [s.style, s.seed, s.sid] or (want.get_slice("/", 1) == "flat" and s.flat and s.style == want.get_slice("/", 0)):
			nth -= 1
			if nth <= 0:
				return s
	return {}


func _material(room := false) -> ShaderMaterial:
	var m := SetLibrary.outside(SetLibrary.set_material("library"))
	m.set_shader_parameter("stored", false)
	if room:
		m.set_shader_parameter("room", Vector2(0.10, 0.30))
	return m


func _show(list: Array[Dictionary], how: RefCounted, room := false) -> int:
	var mi := MeshInstance3D.new()
	mi.mesh = Stand.melt(kit, list, how, room)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED  # (the 2D kit has no back walls and no far slopes: the sun comes in there)
	place.add_child(mi)
	mi.set_instance_shader_parameter("fire_b", KitHouse._mean_one(KitHouse.CANDLE) * lamps)
	var many := 0
	for i in (mi.mesh as ArrayMesh).get_surface_count():
		many += (mi.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
	return many


## What stands on a flat roof in pictures of its own, made and shown as KitHouse does it.
func _roof_things(life: Array[Dictionary], how: KitHouse.Lie) -> int:
	var m := KitHouse.Made.new()
	life_seen = 0
	tris_seen = 0
	if life.is_empty():
		return 0
	KitHouse._add(m, "whole_life", life, how, true)
	for part: String in m.parts:
		var mi := MeshInstance3D.new()
		mi.mesh = m.parts[part][0]
		for i in (m.parts[part][1] as Array).size():
			mi.set_surface_override_material(i, KitHouse._material(m.parts[part][1][i], false))
		mi.position.y = float(m.lifted.get(part, 0.0))
		place.add_child(mi)
	for n: String in m.triangles:
		life_seen += int(m.triangles[n])
	tris_seen = life_seen
	return life_seen


func _lamp(at: Vector2, power: float, reach: float) -> void:
	lights.append(grid.add(at, KitHouse.CANDLE.srgb_to_linear() * power * lamps, reach, 1.0))


func _house(s: Dictionary, open: bool) -> Vector3:
	var corner := Vector2(s.rect[0], s.rect[1])
	var dice := hash([s.seed, s.sid])
	var full: Array = KitHouse.put_right(s.views.full, s.type, shop_types, dice)  # (as the game does)
	var how := Stand.lie(full, corner, dice)
	var t0 := Time.get_ticks_usec()
	var list := Stand.spots(kit, Stand.steps(s.views.inside) if open else full, corner, dice)
	KitHouse.warm()
	KitHouse._refresh()
	var life := list.filter(func(q: Dictionary) -> bool: return q.get("life", false) and KitHouse.apart(q) != "")
	list = list.filter(func(q: Dictionary) -> bool: return not life.has(q))
	var tris := _show(list.filter(func(q: Dictionary) -> bool: return q.part != "in_walls"), how) + _roof_things(life, KitHouse.lie(full, corner, dice))
	if not open:
		tris_seen += (KitHouse.melt(list, null, true)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	if open:
		tris += _show(list.filter(func(q: Dictionary) -> bool: return q.part == "in_walls"), how, true)
		tris += _show(Stand.floors(kit, s.parts, corner, {"timber": "planks", "log": "planks", "sandstone": "tiles", "adobe": "tiles"}.get(s.style, "flagstone")), how, true)
	print("%s %s: %d pieces, %d triangles (%d as the game draws it, %d of them on the roof in pictures of their own), %.0f ms, %d storeys, parts %s, sid %d-%d" % [s.style, s.type, list.size(), tris, tris_seen, life_seen, (Time.get_ticks_usec() - t0) / 1000.0, s.storeys, s.parts, s.seed, s.sid])
	var rects: Array[Rect2] = []
	var size := Vector2(s.rect[2], s.rect[3])
	for p: Array in s.parts:
		rects.append(Rect2(p[0] - corner.x + 0.15, p[1] - corner.y + 0.15, p[2] - 0.3, p[3] - 0.3))
	if not open:
		grid.set_walls(self, rects)
		for q in list:
			var out_ := Vector2(q.at.basis.z.x, q.at.basis.z.z)
			var here := Vector2(q.at.origin.x, q.at.origin.z)
			if String(q.id).begins_with("wall_door"):
				_lamp(here + out_ * 0.8, 1.6, 4.5)
			elif String(q.id).begins_with("shop_open"):
				_lamp(here + out_ * 0.9, 1.9, 4.5)
			elif String(q.id).begins_with("wall_window") and lights.size() < 14:
				_lamp(here + out_ * 0.7, 0.75, 2.6)
	else:
		for p: Array in s.parts:
			_lamp(Vector2(p[0] - corner.x + p[2] * 0.5, p[1] - corner.y + p[3] * 0.5), 3.0, 7.0)
	_street(size)
	return Vector3(size.x * 0.5, 0.0, size.y * 0.5) + Vector3(1, 0, 1) * (-0.35 * (s.storeys + 1.0) if not open else 0.0)


## The game's own ground: grass, and a paved street with its kerb round the two sides that show.
func _street(size: Vector2) -> void:
	var kind := func(c: Vector2i) -> int:
		var d := maxf(c.x + 0.5 - size.x, c.y + 0.5 - size.y)
		return KerbLines.PAVED if d > 1.0 and d < 5.0 else KerbLines.LOOSE
	var ground := Ground3D.new()
	place.add_child(ground)
	ground.low = -0.01
	ground.setup_made(Rect2i(-2, -2, 5, 5), func(c: Vector2i) -> int: return Ground3D.MAIN_STREET if kind.call(c) == KerbLines.PAVED else GroundBlend.TURF)
	ground.set_kerb(KerbLines.new(kind))
	ground.work(size * 0.5, 0)
	var kerb := Kerb3D.new()
	place.add_child(kerb)
	kerb.follow(ground)
	ground.changed(Rect2i(-40, -40, 80, 80))
	ground.work(size * 0.5, 0)
	for c: Vector2i in ground._chunks:
		kerb.is_ready(c)


func _plain() -> RefCounted:
	var how := Stand.Lie.new()
	how.low = 1000.0
	how.high = 1001.0
	return how


func _slab(x: float, z: float) -> void:
	var g := GroundPatch.make(Rect2(-14, -14, x + 28, z + 28), Rect2(-99, -99, 1, 1), func(_x: float, _z: float) -> float: return 1.0, 3)
	g.position.y = -0.012
	place.add_child(g)


func _things(names: PackedStringArray) -> Vector3:
	KitHouse.warm()
	KitHouse._refresh()
	var wide := ceili(sqrt(names.size() * 1.4))
	var plain: Array[Dictionary] = []
	var life: Array[Dictionary] = []
	for i in names.size():
		var u := (i % wide - (wide - 1) * 0.5) * 2.0
		var v := (i / wide - (ceili(names.size() / float(wide)) - 1) * 0.5) * 3.2
		var q := {"mesh": names[i], "at": Transform3D(Basis.IDENTITY, Vector3((u + v) * 0.70711, 0.0, (v - u) * 0.70711)), "roof": true, "id": "", "part": "roof", "life": true}
		if not KitHouse._numbers.has(names[i]):
			KitHouse._numbers[names[i]] = KitHouse.read_model(names[i])
		(plain if KitHouse.apart(q) == "" else life).append(q)
	for i in 144:
		plain.append({"mesh": "flat_deck_adobe_a", "at": Transform3D(Basis.IDENTITY, Vector3(i % 12 - 6.0, 0.0, i / 12 - 6.0)), "roof": true, "id": "", "slide": Vector2(i % 12, -(i / 12)) * 0.3333})
	_show(plain, _plain())
	_roof_things(life, KitHouse.Lie.new())
	return Vector3(0.0, wide * 2.0 * 1.25, 0.0)


## The stairs of one kind on bare ground: straight ones the four ways they climb, and turning ones.
func _stairs(kind: String) -> void:
	var view: Array = []
	var ways := {"px": Vector2(1, 0), "py": Vector2(0, -1), "nx": Vector2(-1, 0), "ny": Vector2(0, 1)}
	for i in 4:
		var way: String = ways.keys()[i]
		var d: Vector2 = ways[way]
		var foot := Vector2(-6.0 + i * 4.0, 6.0 - i * 4.0) - Vector2(2.0, 2.0) - d
		for k in 3:
			view.append({"sheet": "stairs4", "id": "stair_%s_%s_%s" % [kind, way, ["bottom", "mid", "top"][k]], "u": foot.x + d.x * k, "v": foot.y + d.y * k, "z": 0.0, "role": ""})
		var hand: String = ["l", "r"][i % 2]
		var t := Vector2(d.y, -d.x) if hand == "l" else Vector2(-d.y, d.x)
		foot = Vector2(-6.0 + i * 4.0, 6.0 - i * 4.0) + Vector2(2.4, 2.4) - d - t * 0.5
		for k in 3:
			var c: Vector2 = foot + [Vector2.ZERO, d, d + t][k]
			view.append({"sheet": "stairs4_l", "id": "stairL_%s_%s_%s_%s" % [kind, way, hand, ["foot", "turn", "head"][k]], "u": c.x, "v": c.y, "z": 0.0, "role": ""})
	_show(Stand.spots(kit, view, Vector2(0.5, 0.5), 1), _plain())
	_bare()


func _bare() -> void:
	var g := MeshInstance3D.new()
	var t := SurfaceTool.new()
	t.begin(Mesh.PRIMITIVE_TRIANGLES)
	for c: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, 1), Vector2(-1, 1)]:
		t.set_color(Color(0.42, 0.62, 0.95, 0.5 / 64.0))
		t.set_uv(Vector2(0.172, 0.047) + c * 0.001)
		t.set_normal(Vector3.UP)
		t.set_tangent(Plane(1, 0, 0, 1))
		t.add_vertex(Vector3(c.x * 30.0, -0.01, c.y * 30.0))
	g.mesh = t.commit()
	g.material_override = _material()
	place.add_child(g)


func _models(start: String) -> Vector3:
	var names: Array = []
	for f in DirAccess.get_files_at("res://assets/world3d/kit"):
		if f.ends_with(".glb") and f.begins_with(start):
			names.append(f.trim_suffix(".glb"))
	var wide := ceili(sqrt(names.size()))
	var list: Array[Dictionary] = []
	for i in names.size():
		var up := 0.0
		if String(names[i]).contains("gable") or String(names[i]).contains("slate") or String(names[i]).contains("thatch") or String(names[i]).contains("chimney"):
			up = 1.4
		var at := Vector3((i % wide) * 2.3, up, (i / wide) * 2.3)
		list.append({"mesh": names[i], "at": Transform3D(Basis.IDENTITY, at), "roof": false, "id": ""})
	_show(list, _plain())
	print("MODELS ", ", ".join(names))
	_slab(wide * 2.3, wide * 2.3)
	return Vector3(wide * 1.15 - 1.0, wide * 3.4 + 2.0, wide * 1.15 - 1.0)


## Each of n things beside each, itself included, in the shortest row that holds every order of two.
static func orders(n: int) -> Array:
	var used := {}
	var way: Array = []
	var stack := [0]
	while not stack.is_empty():
		var v: int = stack[-1]
		var w := 0
		while w < n and used.has(v * n + w):
			w += 1
		if w < n:
			used[v * n + w] = true
			stack.append(w)
		else:
			way.append(stack.pop_back())
	way.reverse()
	return way


func _rows(styles: PackedStringArray) -> Vector3:
	var list: Array[Dictionary] = []
	var z := 0.0
	var long := 0
	for style: String in styles:
		var cover: String = {"timber": "slate", "fieldstone": "thatch", "sandstone": "clay", "adobe": "clay", "log": "log", "castlestone": "slate"}[style]
		for row: Array in [["wall_a", "wall_b", "wall_c", "wall_d", "window_a", "window_b"], ["upper_a", "upper_b", "upper_c", "upper_d", "upper_window_a"]]:
			var ids: Array = orders(row.size())
			long = maxi(long, ids.size())
			for i in ids.size():
				list.append({"mesh": style + "_" + row[ids[i]], "at": Transform3D(Basis.IDENTITY, Vector3(i, 0.0, z)), "roof": false, "id": ""})
				if String(row[0]).begins_with("wall"):
					list.append({"mesh": style + "_plinth_" + "ab"[(i / 2) % 2], "at": Transform3D(Basis.IDENTITY, Vector3(i, 0.0, z)), "roof": false, "id": ""})
			z += 2.6
		for pitch: String in (["steep", "shallow"] if cover != "log" else ["shallow"]):
			var ids: Array = orders(3)
			for k in 3:
				for i in ids.size() * 3:
					var a: int = ids[(i + k * 4) % ids.size()]
					var p := 1.0 if pitch == "steep" else 0.92
					var mesh := "%s_%s_%s_%s" % [cover, pitch, "eave" if k == 2 else "mid", "abc"[a]]
					list.append({"mesh": mesh, "at": Transform3D(Basis.IDENTITY, Vector3(i, 0.6 + (2 - k) * p, z + k)), "roof": true, "id": ""})
			z += 4.6
	_show(list, _plain())
	_slab(long, z)
	return Vector3(long * 0.5, 34.0, z * 0.5)
