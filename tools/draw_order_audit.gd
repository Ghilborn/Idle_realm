extends SceneTree
## Dev: what is drawn over the hero? Puts the hero (frozen) at many spots of the city, takes a picture of the game
## three ways and counts, per kind of thing, the pixels where that thing covers the hero:
##   A  as played, B  the hero forced on top of everything, C  one kind of thing hidden.
## A pixel where A differs from B (something is drawn over the hero) AND from C (that kind of thing is what is there)
## is "kind c covers the hero". Whether that is right is then judged from where the hero's feet are
## (see FEET_NOTE below): a thing standing in FRONT of the hero (its feet nearer the viewer) may cover him,
## a flat thing on the ground (paving, kerb tops, grass) never.
##   Godot --path . --resolution 540x960 --script res://tools/draw_order_audit.gd -- --seed=7 --mode=kerb --kerbs=12 --out=build/draw_order
## Needs a window (it reads the rendered picture); --mode=kerb samples round street kerbs, --mode=area round the spawn.

const OFFSETS: Array[Vector2] = [Vector2(0, 0), Vector2(0.3, 0.3), Vector2(-0.3, -0.3), Vector2(0.3, -0.3), Vector2(-0.3, 0.3)]

var main: Node
var hero: Hero
var world: WorldMap
var _kinds: Dictionary = {}  # kind name -> Array[CanvasItem]
var _rows: Array[String] = []
var _saved := 0
var _out := "build/draw_order"
var _max_saves := 40


func _initialize() -> void:
	_run()


func _arg(name: String, fallback: String = "") -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % name):
			return a.substr(name.length() + 3)
	return fallback


func _run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	_out = _arg("out", _out)
	_max_saves = int(_arg("saves", str(_max_saves)))
	DirAccess.make_dir_recursive_absolute(_out)
	main = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in 400:
		await process_frame
		if main.get("hero") != null and main.get("world") != null:
			break
	hero = main.hero
	world = main.world
	for i in 240:
		await process_frame
	hero.process_mode = Node.PROCESS_MODE_DISABLED
	main.camera.position_smoothing_enabled = false
	for n in world.get_children():  # (nothing moves while we look)
		if n is Walker and n != hero:
			n.process_mode = Node.PROCESS_MODE_DISABLED
	var spots := _spots()
	print("draw_order_audit: %d spots" % spots.size())
	var t0 := Time.get_ticks_msec()
	for s: Dictionary in spots:
		await _sample(s)
	print("draw_order_audit: %d spots in %.1f s" % [spots.size(), (Time.get_ticks_msec() - t0) / 1000.0])
	var f := FileAccess.open(_out + "/audit.tsv", FileAccess.WRITE)
	f.store_line("cell\toff\tkind\tpixels\tfeet_dy\tkind_dy")
	for r in _rows:
		f.store_line(r)
	f.close()
	_summary()
	quit()


func _spots() -> Array:
	var out: Array = []
	var gen: WorldGenerator = world.generator
	var cells: Array[Vector2i] = []
	if _arg("mode", "kerb") == "kerb":
		var keys: Array = gen.town.street_kerbs.keys()
		keys.sort()
		var want := int(_arg("kerbs", "12"))
		var step := maxi(1, keys.size() / maxi(1, want))
		for i in range(0, keys.size(), step):
			var k: Vector2i = keys[i]
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var c := k + Vector2i(dx, dy)
					if gen.is_walkable(c) and not cells.has(c):
						cells.append(c)
	else:
		var at: Vector2i = gen.town.spawn_cell
		var r := int(_arg("radius", "8"))
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if gen.is_walkable(at + Vector2i(dx, dy)):
					cells.append(at + Vector2i(dx, dy))
	for c in cells:
		for o in OFFSETS:
			out.append({"cell": c, "off": o})
	return out


func _collect() -> void:
	_kinds.clear()
	for n in world.get_children():
		if n == hero:
			continue
		var kind := ""
		if n is IslandKerb:
			kind = "kerb"
		elif n is PropArt:
			kind = "prop"
		elif n is Building:
			kind = "building"
		elif n is Walker:
			kind = "walker"
		elif n is DockView:
			kind = "dock"
		elif n is TileMapLayer:
			var l := n as TileMapLayer
			if l.z_index >= 0 and l.y_sort_enabled:
				kind = "layer:" + String(l.name)
		elif n is CanvasItem and not (n is Camera2D):
			kind = "other:" + n.get_class()
		if kind != "":
			if not _kinds.has(kind):
				_kinds[kind] = []
			(_kinds[kind] as Array).append(n)


func _grab() -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()


func _sample(s: Dictionary) -> void:
	var cell: Vector2i = s["cell"]
	var off: Vector2 = s["off"]
	hero.cell = cell
	hero.position = world.map_to_local(cell) + Vector2((off.x - off.y) * 32.0, (off.x + off.y) * 16.0)
	hero.z_index = 0
	world.update_around(cell)
	for i in 2:
		await process_frame
	_collect()
	var a := await _grab()
	var xf := hero.get_global_transform_with_canvas()
	var sc := Vector2(a.get_size()) / root.get_visible_rect().size
	var feet := xf.origin * sc
	var box := Rect2i(Vector2i(int(feet.x - 70 * sc.x), int(feet.y - 170 * sc.y)), Vector2i(int(140 * sc.x), int(210 * sc.y))).intersection(Rect2i(Vector2i.ZERO, a.get_size()))
	hero.z_index = 100
	var b := await _grab()
	hero.z_index = 0
	var a2 := await _grab()
	var diff: Array[Vector2i] = []
	for p: Vector2i in _diff(a, b, box):  # (pixels that change on their own, a sway or a shimmer, are not counted)
		if not _differs(a.get_pixelv(p), a2.get_pixelv(p)):
			diff.append(p)
	if diff.is_empty():
		return
	var hero_feet := hero.position
	for kind: String in _kinds:
		var nodes: Array = (_kinds[kind] as Array).filter(func(n: Variant) -> bool: return is_instance_valid(n))
		for n: CanvasItem in nodes:
			if is_instance_valid(n):
				n.visible = false
		var c := await _grab()
		for n: CanvasItem in nodes:
			if is_instance_valid(n):
				n.visible = true
		var count := 0
		for p: Vector2i in diff:
			if _differs(a.get_pixelv(p), c.get_pixelv(p)) and not _differs(b.get_pixelv(p), c.get_pixelv(p)):  # (hiding the kind shows the hero)
				count += 1
		if count > 0:
			var ky := 0.0
			var nearest := 1e9
			var front := 9.0
			for n: CanvasItem in nodes:
				if not is_instance_valid(n):
					continue
				if n is Node2D:
					var d := ((n as Node2D).position - hero_feet).length()
					if d < nearest:
						nearest = d
						ky = (n as Node2D).position.y - hero_feet.y
				if n is IslandKerb:
					var fk := _kerb_front(n as IslandKerb, hero_feet)
					if absf(fk) < absf(front):
						front = fk
			_rows.append("%s	%s	%s	%d	%.2f	%.1f" % [cell, off, kind, count, front if kind == "kerb" else 0.0, ky])
			if kind == "kerb" and _saved < _max_saves:
				_saved += 1
				a.get_region(box).save_png("%s/%s_%d_%d_%d_A.png" % [_out, kind, cell.x, cell.y, _saved])
				b.get_region(box).save_png("%s/%s_%d_%d_%d_B.png" % [_out, kind, cell.x, cell.y, _saved])


## How far (tile units) the hero's feet are in FRONT of the nearest kerb segment that lies beside him: > 0 he stands on
## the viewer's side of it (the kerb must not cover him), < 0 he is behind it. 9 = no segment near.
func _kerb_front(k: IslandKerb, feet: Vector2) -> float:
	var dp := feet - (k.position + Vector2(0, IslandKerb.KERB_SORT))
	var t := Vector2((dp.x / 32.0 + dp.y / 16.0) * 0.5, (dp.y / 16.0 - dp.x / 32.0) * 0.5)
	var best := 9.0
	var best_abs := 9.0
	for sg: PackedVector2Array in k._segs:
		var d := sg[1] - sg[0]
		if d.length_squared() < 0.000001:
			continue
		var n := Vector2(d.y, -d.x).normalized()
		if n.x + n.y < 0.0:
			n = -n
		var along := (t - sg[0]).dot(d.normalized())
		if along < -0.4 or along > d.length() + 0.4:
			continue
		var dist := (t - sg[0]).dot(n)
		if absf(dist) < best_abs:
			best_abs = absf(dist)
			best = dist
	return best


func _differs(p: Color, q: Color) -> bool:
	return absf(p.r - q.r) > 0.01 or absf(p.g - q.g) > 0.01 or absf(p.b - q.b) > 0.01


func _diff(a: Image, b: Image, box: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in range(box.position.y, box.end.y):
		for x in range(box.position.x, box.end.x):
			if _differs(a.get_pixel(x, y), b.get_pixel(x, y)):
				out.append(Vector2i(x, y))
	return out


func _summary() -> void:
	var by_kind: Dictionary = {}
	for r in _rows:
		var f := r.split("\t")
		var k := f[2]
		var e: Array = by_kind.get(k, [0, 0])
		e[0] += 1
		e[1] += int(f[3])
		by_kind[k] = e
	print("kind\tspots\tpixels")
	for k in by_kind:
		print("%s\t%d\t%d" % [k, by_kind[k][0], by_kind[k][1]])
