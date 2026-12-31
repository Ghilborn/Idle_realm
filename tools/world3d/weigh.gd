extends SceneTree
## Weighs places of the running game at a quality step: what each layer costs in triangles and draws, and what the scripts take while he walks to and fro
## (docs/plans/world_rebuild, S3-33; measurements.md). Use weigh.sh, which lists the options. Every frame counts as a thirtieth of a second
## (--fixed-fps 30), so two runs of the same place show the same moment of the same day.

const FRAMES := 24  # drawn frames until light grid, shadows and grass have settled
const GIVE_UP := 150000  # milliseconds a place may take to be drawn
const WALK := 90  # frames: to and fro once

var _o := {"at": "", "parts": "0", "script": "0", "step": "2", "pics": "", "settle": "60"}
var _first: Mark
var _last: Mark


class Mark:
	extends Node
	var t := 0
	func _process(_d: float) -> void:
		t = Time.get_ticks_usec()


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			_o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings._load().set_value("game", "graphics_quality", int(_o.step))  # (in memory only)
	_run.call_deferred()


func _count() -> Array:
	return [int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))]


## The mean of some frames.
func _weight(frames := 1, wait := 2) -> Array:
	for i in wait:
		await process_frame
	var sum := [0, 0]
	for i in frames:
		await RenderingServer.frame_post_draw
		var c := _count()
		sum = [sum[0] + c[0], sum[1] + c[1]]
	return [sum[0] / frames, sum[1] / frames]


func _run() -> void:
	seed(1)
	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame
	var m := current_scene
	var hero: Hero = m.hero
	_first = Mark.new()
	_first.process_priority = -1000000
	_last = Mark.new()
	_last.process_priority = 1000000
	m.add_child(_first)
	m.add_child(_last)
	root.mesh_lod_threshold *= root.size.y / 1280.0  # (as coarse as in a picture of 720 x 1280, however small this one is)
	hero.set_dev_mode(true)
	hero.dev_input = Vector2.ZERO
	m.hud.visible = false
	var view: World3DView = m.view3d
	for spec in str(_o.at).split("/"):  # x,y@hour@name
		var p := spec.split("@")
		hero.teleport(_walkable(m.generator, p[0]))
		hero.life.day_offset = World3DView.share_of(float(p[1])) * float(Life.data()["day_seconds"]) - hero.clock
		seed(1)
		(m.camera as Camera2D).reset_smoothing()
		var t0 := Time.get_ticks_msec()
		var ready := false
		while not ready and Time.get_ticks_msec() < t0 + GIVE_UP:
			await process_frame
			ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)
		Quality3D.apply(int(_o.step), root, view.clock, view.grid)
		for i in int(_o.settle):
			await process_frame
		var all := await _weight(6)
		print("WEIGH %-18s %s h %s  triangles %d draws %d  textures %d MB, buffers %d MB, nodes %d%s" % [p[2], p[0], p[1], all[0], all[1],
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576.0,
			Performance.get_monitor(Performance.OBJECT_NODE_COUNT), "" if ready else "  NOT READY"])
		if _o.pics != "":  # (large, and as fine as a phone's)
			var was := [root.size, root.mesh_lod_threshold]
			root.size = Vector2i(1080, 1920)
			root.mesh_lod_threshold = 1.0
			paused = true
			await _weight(1, 6)
			root.get_texture().get_image().save_png("%s/%s.png" % [_o.pics, p[2]])
			paused = false
			root.size = was[0]
			root.mesh_lod_threshold = was[1]
		if _o.get("textures", "0") == "1":
			print("WEIGH TEXTURES")  # (whoever listens as the debugger asks the engine for its list)
			for i in 30:
				await process_frame
		if _o.script == "1":
			await _script(m, hero, p[2])
		if _o.parts == "1":
			await _parts(view, p[2])
	if WorldCache.test_dir != "":  # (the next run in this world starts in seconds)
		WorldCache.save_shared(m.generator)
	quit()


func _walkable(gen: WorldGenerator, spec: String) -> Vector2i:
	if spec.begins_with("market"):  # market = by the fountain, market2 = before the third stall
		var stalls: Array = gen.town.market
		var i := int(spec.trim_prefix("market"))
		var c: Vector2i = gen.town.plaza.get_center() if spec == "market" or stalls.is_empty() else Vector2i(stalls[i % stalls.size()].cell)
		spec = "%d,%d" % [c.x, c.y]
	elif spec.begins_with("village"):  # village0 = in the tavern of the first village
		var list: Array = []
		var a := gen.pois.region_of(gen.world_bounds().position)
		var b := gen.pois.region_of(gen.world_bounds().end)
		for y in range(a.y, b.y + 1):
			for x in range(a.x, b.x + 1):
				if not gen.pois._extra_village_site(Vector2i(x, y)).is_empty():
					var v: Dictionary = gen.pois.poi_in_region(Vector2i(x, y))
					if not v.is_empty():
						list.append(v.town)
		var town: SettlementTown = list[int(spec.trim_prefix("village")) % list.size()]
		var at_ := town.plaza.get_center()
		for one: Dictionary in town.buildings:
			if String(one.get("type", "")) == "tavern":
				at_ = (one.rect as Rect2i).get_center()
		spec = "%d,%d" % [at_.x, at_.y]
	elif not spec.contains(","):  # (a kind of building: inside the first one of the home city)
		for b: Dictionary in gen.town.buildings:
			if String(b.get("type", "")) == spec and b.has("inside"):
				spec = "%d,%d" % [b.inside.x, b.inside.y]
				break
	var at := Vector2i(int(spec.get_slice(",", 0)), int(spec.get_slice(",", 1)))
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at


## What the scripts of a frame take while he goes to and fro, the mean and the slowest, and the triangles and draws on the way.
func _script(m: Node, hero: Hero, title: String) -> void:
	var took := PackedFloat32Array()
	var sum := [0, 0]
	var most := [0, 0]
	print("WEIGH PROFILE ON")
	Prof.on = true
	Prof.take()
	for i in WALK * int(_o.get("rounds", "2")):
		hero.dev_input = Vector2(1.0, 0.5) if i / (WALK / 2) % 2 == 0 else Vector2(-1.0, -0.5)
		await process_frame
		took.append((_last.t - _first.t) / 1000.0)  # (of the frame before)
		var c := _count()
		for k in 2:
			sum[k] += c[k]
			most[k] = maxi(most[k], c[k])
	print("WEIGH PROFILE OFF")
	var spans := Prof.take()
	Prof.on = false
	hero.dev_input = Vector2.ZERO
	var n := took.size()
	var mean := 0.0
	for t in took:
		mean += t / n
	took.sort()
	print("WEIGH SCRIPT %-18s mean %.2f  median %.2f  95%% %.2f  longest %.1f ms;  walking: triangles %d (most %d) draws %d (most %d)" % [title, mean, took[n / 2], took[int(n * 0.95)], took[n - 1],
		sum[0] / n, most[0], sum[1] / n, most[1]])
	var names := spans.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return spans[a] > spans[b])
	print("WEIGH SPANS  %s: %s" % [title, ", ".join(names.slice(0, 22).map(func(k: String) -> String: return "%s %.2f" % [k, spans[k] / n]))])


## Each layer left out in turn, in the picture and in the sun's shadow map.
func _parts(view: World3DView, title: String) -> void:
	paused = true
	view.process_mode = Node.PROCESS_MODE_DISABLED
	var all := await _weight()
	var suns: Array = root.find_children("*", "Light3D", true, false).filter(func(l: Node) -> bool: return (l as Light3D).is_visible_in_tree() and (l as Light3D).shadow_enabled)
	var lit: Array = []
	for shade: bool in [true, false]:
		for l: Light3D in suns:
			l.shadow_enabled = shade
		var here := await _weight()
		lit.append([here, {}])
		for l: Node in view.layers + [view.front]:
			if not l is Node3D or not (l as Node3D).visible:
				continue
			(l as Node3D).visible = false
			var left := await _weight(1, 1)
			(l as Node3D).visible = true
			lit[-1][1][l.name] = [here[0] - left[0], here[1] - left[1]]
	for l: Light3D in suns:
		l.shadow_enabled = true
	print("WEIGH PARTS  %s: all %s, the sun's shadows %s" % [title, all, [lit[0][0][0] - lit[1][0][0], lit[0][0][1] - lit[1][0][1]]])
	for k: String in lit[0][1]:
		var a: Array = lit[1][1][k]
		var b: Array = [lit[0][1][k][0] - a[0], lit[0][1][k][1] - a[1]]
		if a[0] + b[0] > 300 or a[1] + b[1] > 0:
			print("WEIGH PART   %-16s picture %7d %4d   shadows %7d %4d" % [k, a[0], a[1], b[0], b[1]])
	if _o.get("nodes", "0") == "1":
		await _dearest(view, title)
	view.process_mode = Node.PROCESS_MODE_INHERIT
	paused = false


## What each thing costs, in the picture and for the shadows together: it is left out for one frame. Alike ones are added up.
func _dearest(view: Node, title: String) -> void:
	var sum := {}
	var all := await _weight()
	for n: GeometryInstance3D in view.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree() or n.layers == 0:
			continue
		var was := n.layers
		n.layers = 0
		var left := await _weight(1, 0)
		n.layers = was
		if left == all:
			continue
		var mesh: Mesh = n.mesh if n is MeshInstance3D else (n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh != null else null)
		var from := n.get_parent()
		while from != null and from.get_parent() != view and from.get_parent() != root:
			from = from.get_parent()
		var file := mesh.resource_path.get_file().get_slice(".", 0) if mesh != null else ""
		var key := "%s%s/%s" % ["SHADE " if n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY else "", from.name if from != null else &"", file if file != "" else String(n.name).rstrip("0123456789")]
		var had: Array = sum.get(key, [0, 0, 0, key])
		sum[key] = [had[0] + all[0] - left[0], had[1] + all[1] - left[1], had[2] + 1, key]
	var list: Array = sum.values()
	list.sort()
	list.reverse()
	print("WEIGH NODES %s [triangles, draws, how many]" % title)
	for one: Array in list.slice(0, 60):
		print("WEIGH NODE  %7d %3d  x%d  %s" % one)
