extends SceneTree
## Pictures of the running game in the 3D view, with their triangles and draws: use shot_game.sh, which lists the options.

const READY_FRAMES := 12  # drawn frames after everything stands, so that light grid, shadows and grass have settled
const GIVE_UP := 150.0  # seconds a place may take to be drawn

var _o := {"seed": "1", "hour": "14", "step": "2", "wait": "2", "hud": "0", "hero": "1", "sharp": "0", "cell": "", "out": "/tmp/game.png"}


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			_o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings._load().set_value("game", "graphics_quality", int(_o.step))  # (in memory only)
	_run.call_deferred()


func _run() -> void:
	var t0 := Time.get_ticks_msec()
	seed(1)
	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame
	var m := current_scene
	var hero: Hero = m.hero
	if str(_o.get("beasts", "1")) == "0":
		m.spawner.process_mode = Node.PROCESS_MODE_DISABLED
	await create_timer(float(_o.wait)).timeout
	hero.set_process(false)  # (stays where it is; its clock stands too)
	if _o.has("room"):  # (of the crypt he stands in: the middle of its rooms, "boss" or numbers)
		var lay: Dictionary = {}
		for l: Node in m.view3d.layers:
			if l is Crypt3D:
				lay = l._crypt_layout_for(Vector2i((Vector2(hero.cell) / Crypt3D.CHUNK).floor()))
		var spots: PackedStringArray = []
		for r in str(_o.room).split(","):
			if r == "boss" or int(r) < (lay.get("rooms", []) as Array).size():
				var c: Vector2i = (lay.boss_room if r == "boss" else lay.rooms[int(r)]).get_center()
				spots.append("%d,%d" % [c.x, c.y])
		_o.cell = "/".join(spots)
	var hours: PackedStringArray = str(_o.hour).split(",")
	var cells: PackedStringArray = str(_o.cell).split("/")
	if str(_o.get("hole", _o.hero)) == "0":  # (the view sets it anew every frame)
		RenderingServer.frame_pre_draw.connect(_no_hole)
	print("game ready after %.0f s, hero at %s" % [(Time.get_ticks_msec() - t0) / 1000.0, hero.cell])
	for c in cells.size():
		var own := cells[c].split("@")  # (shots3d.py: cell@hour@name)
		if own.size() == 3:
			hero.teleport(_walkable(m.generator, own[0]))
			hero.life.day_offset = World3DView.share_of(float(own[1])) * float(Life.data()["day_seconds"]) - hero.clock
			await _shoot(m, hero, str(_o.out).get_base_dir() + "/" + own[2] + ".png", own[1])
			continue
		if cells[c] != "":
			hero.teleport(_walkable(m.generator, cells[c]))
		for h in hours:
			hero.life.day_offset = World3DView.share_of(float(h)) * float(Life.data()["day_seconds"]) - hero.clock
			var name := str(_o.out).get_basename() + ("_c%d" % (c + 1) if cells.size() > 1 else "") + ("_h%s" % h if hours.size() > 1 else "") + ".png"
			await _shoot(m, hero, name, h)
	if RenderingServer.frame_pre_draw.is_connected(_no_hole):
		RenderingServer.frame_pre_draw.disconnect(_no_hole)
	if str(_o.get("sheet", "0")) == "1":
		_sheet(cells)
	if WorldCache.test_dir != "" and str(_o.get("save", "1")) == "1":  # (the next pictures of this world start in seconds)
		WorldCache.save_shared(m.generator)
	quit()


## All the pictures of a run side by side, five in a row.
func _sheet(cells: PackedStringArray) -> void:
	const SIZE := Vector2i(360, 640)
	var all := Image.create(SIZE.x * mini(cells.size(), 5), SIZE.y * ceili(cells.size() / 5.0), false, Image.FORMAT_RGB8)
	for i in cells.size():
		var im := Image.load_from_file(str(_o.out).get_base_dir() + "/" + cells[i].get_slice("@", 2) + ".png")
		if im != null:
			im.convert(Image.FORMAT_RGB8)
			im.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_LANCZOS)
			all.blit_rect(im, Rect2i(Vector2i.ZERO, SIZE), Vector2i(i % 5 * SIZE.x, i / 5 * SIZE.y))
	all.save_png(str(_o.out).get_base_dir() + "/sheet.png")


func _no_hole() -> void:
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)


func _walkable(gen: WorldGenerator, spec: String) -> Vector2i:
	if not spec.contains(","):  # (a kind of building: inside the first one of the home city)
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


func _shoot(m: Node, hero: Hero, path: String, hour: String) -> void:
	m.hud.visible = _o.hud == "1"
	hero.call("_update_lift")  # (its own steps stand still)
	hero.visible = _o.hero != "0"
	(m.camera as Camera2D).reset_smoothing()
	var view: World3DView = m.view3d
	var t0 := Time.get_ticks_msec()
	var until := t0 + int(GIVE_UP * 1000.0)
	var ready := false
	while not ready and Time.get_ticks_msec() < until:
		await process_frame
		ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)
	_put(view, hero)
	if view.ground != null and view.ground.kind_drawn(hero.cell) != Ground3D.NOTHING:
		var foot := view.place_of(hero)
		var under := view.ground.height_at(Vector2(foot.x, foot.z) + Vector2(Iso3D.origin))
		if absf(foot.y - under) > 0.25:
			print("SHOT FEET %.2f over the ground at %.2f; lift %.2f, land %.2f, tile %d" % [foot.y - under, under, Iso3D.up_of_px(hero.lift()), m.generator.land_level(Vector2(hero.cell)), m.generator.tile_at(hero.cell)])
	print("%s: everything stands after %.0f s" % [path.get_file(), (Time.get_ticks_msec() - t0) / 1000.0])
	if _o.has("walk"):
		_walk(hero, view)
	if _o.has("watched"):  # (watch mode as it stands after so many seconds; =1: after a minute. Needs --watch=1000)
		var w: WatchMode = m.watch
		m.hud.visible = true
		if not w.on:
			w.start()
		if _o.has("does"):  # --does=rest | work
			hero.state = Walker.State.RESTING if _o.does == "rest" else Walker.State.WORKING
			w.scene = str(_o.does)
		for i in int(maxf(float(_o.watched), 60.0) * 10.0):
			w.step(0.1)
		print("watched: %s, zoom %.2f, moved %s, towards %s, on %s" % [w.scene, m.camera.zoom.x, w.shift, w.toward(), w.on])
	var calls := 0
	var triangles := 0
	for sharp: bool in ([false, true] if _o.sharp == "1" else [false]):
		view.ground.grass.work(Vector2(hero.cell), 0)
		Quality3D.apply(int(_o.step), root, view.clock, view.grid)  # (a slow machine lowers its picture by itself: put back)
		if sharp:
			root.scaling_3d_scale = 1.0
			root.msaa_3d = Viewport.MSAA_4X
		for i in READY_FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		if not sharp:  # (of the step itself)
			calls = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			triangles = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	root.get_texture().get_image().save_png(path)
	for i in int(_o.get("many", "0")):  # (what moves: so many more pictures, half a second apart)
		await create_timer(float(_o.get("gap", "0.5"))).timeout
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(path.get_basename() + "_m%02d.png" % i)
		for l: Node in view.layers:
			if l is AmbientLife:
				print("SHOT LIFE %d triangles %d draws %d people %d birds %s at %s, leaves %d, moths %d" % [i, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), view.find_children("crowd_*", "MeshInstance3D", true, false).filter(func(n: Node) -> bool: return (n as Node3D).is_visible_in_tree()).size(), l.flock, l._birds.position, l._leaves.multimesh.visible_instance_count, l._moths.multimesh.visible_instance_count])
	if _o.has("film"):
		await _film(hero, view, path.get_basename())
	if str(_o.get("parts", "0")) == "1":
		var parts := {}
		for l: Node in view.layers:
			if not l is Node3D or not (l as Node3D).visible:
				continue
			(l as Node3D).visible = false
			for i in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			parts[l.name] = [calls - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
				triangles - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))]
			(l as Node3D).visible = true
		print("SHOT PARTS %s [draws, triangles] %s" % [path.get_file(), parts])
		var suns: Array = root.find_children("*", "Light3D", true, false).filter(func(l: Node) -> bool: return (l as Light3D).is_visible_in_tree() and (l as Light3D).shadow_enabled)
		for l: Light3D in suns:
			l.shadow_enabled = false
		for i in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		print("SHOT SHADOWS %s [draws, triangles] %s" % [path.get_file(), [calls - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
			triangles - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))]])
		for l: Light3D in suns:
			l.shadow_enabled = true
		_dearest(view, path.get_file())
		for l: Node in view.layers:
			if l is ActorLayer:
				print("SHOT PEOPLE %s [who, where on the picture]" % path.get_file(), (l as ActorLayer).bodies.values().filter(func(b: Actor3D) -> bool: return b != null and b.is_visible_in_tree()).map(func(b: Actor3D) -> Array: return [b.kind, Vector2i(root.get_camera_3d().unproject_position(b.global_position))]))
	print("SHOT %s seed %d cell %d,%d hour %s step %s triangles %d draws %d (%.0f s)%s" % [path, m.world_seed, hero.cell.x, hero.cell.y, hour, Quality3D.now.name, triangles, calls, (Time.get_ticks_msec() - t0) / 1000.0, "" if ready else " NOT READY: things are missing"])


## --walk=wade: out of the nearest marsh; --pace=2: twice as fast.
## --walk=8,3/0,5: he goes so many cells on from there, stretch by stretch, before the picture is taken, in mid stride.
func _walk(hero: Hero, view: World3DView) -> void:
	if _o.has("offhand"):  # --offhand=torch:logs
		hero.equipment["offhand"] = str(_o.offhand)
		hero._update_lights()
	var at := hero.cell
	var path: Array[Vector2i] = []
	for leg: String in ([] if _o.walk == "wade" else Array(str(_o.walk).split("/"))):
		var to := at + Vector2i(int(leg.get_slice(",", 0)), int(leg.get_slice(",", 1)))
		while at != to:
			at += (to - at).sign()
			path.append(at)
	if _o.walk == "wade":  # out of the nearest marsh onto dry land
		path = _out_of_marsh(view.world.generator, hero)
	hero.follow(path)
	view.set_process(false)
	var body: Actor3D = null
	for l: Node in view.layers:
		if l is ActorLayer:
			body = (l as ActorLayer).bodies[hero]
	var frames := 0
	while hero._path.size() > 1 and frames < 1800 or frames % 15 != 7:  # (a picture is never of the same moment of a step twice)
		hero._walk(float(_o.get("pace", "1")) / 30.0)
		view._step(1.0 / 30.0)
		var player: AnimationPlayer = body.horse._player if body.horse != null and "_player" in body.horse else body.body._anim_player
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		player.advance(1.0 / 30.0)
		frames += 1
	view.set_process(true)
	hero.process_mode = Node.PROCESS_MODE_DISABLED  # (he stays where his last step was drawn)
	for l: Node in view.layers:
		if l is HeroFx:
			(l as HeroFx).prints = null  # (his dust stands still for the picture)
	print("walked %d frames to %s" % [frames, hero.cell])


func _out_of_marsh(gen: WorldGenerator, hero: Hero) -> Array[Vector2i]:
	var marsh := func(c: Vector2i) -> bool: return gen.tile_at(c) == WorldGenerator.Tile.MARSH
	for r in range(0, 14):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var c := hero.cell + Vector2i(dx, dy)
				if maxi(absi(dx), absi(dy)) != r or not marsh.call(c) or not marsh.call(c + Vector2i.UP):
					continue
				for d: Vector2i in [Vector2i(4, 4), Vector2i(-4, 4), Vector2i(6, 0), Vector2i(0, 6)]:
					if not marsh.call(c + d) and gen.is_walkable(c + d) and gen.is_walkable(c + d / 2 * 3):
						var path := GridPathfinder.find_path(gen, c, c + d / 2 * 3, 10)
						if path.size() > 6:
							hero.teleport(c)
							return path
	return []


## --put=pl_morel:1,2;pl_ginseng:0,3,45,1.2   pieces set down for the picture: so many cells right and down on the screen from the hero, how far turned, how large.
func _put(view: World3DView, hero: Hero) -> void:
	for n in get_nodes_in_group("put"):
		n.free()
	for one in str(_o.get("put", "")).split(";", false):
		var q := one.get_slice(":", 1).split_floats(",")
		var c := Vector2(hero.cell) + Vector2(0.5, 0.5) + Vector2(1, -1) * q[0] * 0.7071 + Vector2(1, 1) * q[1] * 0.7071
		var it := PieceLayer.piece(one.get_slice(":", 0), Vector3(c.x - 0.5 - Iso3D.origin.x, 0.012 if Dungeons.is_dungeon(hero.cell) else view.foot_at(c), c.y - 0.5 - Iso3D.origin.y), q[2] if q.size() > 2 else 0.0, q[3] if q.size() > 3 else 1.0)
		if it.name.begins_with("pl_") or it.name.begins_with("de_"):
			preload("res://scripts/world3d/forage_layer.gd").dress_up(it)
		it.add_to_group("put")
		view.add_child(it)


## The models that cost most in the picture, by their file's name or their node's: what lies in the camera's view, shadows not counted.
func _dearest(view: Node, title: String) -> void:
	var cam := root.get_camera_3d()
	var planes := cam.get_frustum()
	var sum := {}
	for n: GeometryInstance3D in view.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree() or n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		var box := n.global_transform * n.get_aabb()
		if planes.any(func(p: Plane) -> bool: return p.is_point_over(box.get_support(-p.normal))):
			continue
		var mesh: Mesh = n.mesh if n is MeshInstance3D else ((n as MultiMeshInstance3D).multimesh.mesh if n is MultiMeshInstance3D and n.multimesh != null else null)
		if mesh == null:
			continue
		var times: int = 1 if n is MeshInstance3D else (n.multimesh.visible_instance_count if n.multimesh.visible_instance_count >= 0 else n.multimesh.instance_count)
		var each := 0
		for i in mesh.get_surface_count():
			each += (mesh.surface_get_array_index_len(i) if mesh.surface_get_array_index_len(i) > 0 else mesh.surface_get_array_len(i)) / 3 if mesh is ArrayMesh else 0
		var from := n.get_parent()
		while from != null and from.get_parent() != view and from.get_parent() != root:
			from = from.get_parent()
		var key := ("" if n.layers & cam.cull_mask else "before him ") + "%s/%s" % [from.name if from != null else &"", mesh.resource_path.get_file() if mesh.resource_path.contains(".glb") else (mesh.resource_name if mesh.resource_name != "" else String(n.name).rstrip("0123456789"))]
		var had: Array = sum.get(key, [0, 0, key])
		sum[key] = [had[0] + each * times, had[1] + times, key]
	var list: Array = sum.values()
	list.sort()
	list.reverse()
	print("SHOT DEAREST %s [triangles, times, what] %s" % [title, list.slice(0, 25)])


class Still:
	extends WorldLayer3D
	var cam: Camera3D
	var stands: Transform3D
	func step(_delta: float) -> void:
		cam.global_transform = stands


## --film=160: so many pictures one after the other as OUT_f000.jpg..., for a moving picture at true speed. Start the game with --fixed-fps F (SHOT_FPS=F for
## shot_game.sh): then every drawn frame is one Fth of a second of the game, however slow the machine. The camera stands still. --from=-7,9 --to=7,-9: he walks
## from there to there meanwhile (cells from where the camera looks), and stays off the picture before and after if these lie outside.
func _film(hero: Hero, view: World3DView, name: String) -> void:
	var step := 1.0 / float(_o.get("fps", "20"))
	var cam := view.rig.camera
	var stands := cam.global_transform
	var mid := hero.cell
	for k: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1)]:
		print("SHOT CELL %s at %s" % [mid + k, cam.unproject_position(view.place_of(hero) + Vector3(k.x, 0.0, k.y))])
	var body: Actor3D = null
	for l: Node in view.layers:
		if l is ActorLayer:
			body = (l as ActorLayer).bodies[hero]
	if _o.has("from"):
		hero.teleport(mid + Vector2i(int(str(_o.from).get_slice(",", 0)), int(str(_o.from).get_slice(",", 1))))
		var at := hero.cell
		var path: Array[Vector2i] = []
		for leg in str(_o.to).split("/"):
			var to := mid + Vector2i(int(leg.get_slice(",", 0)), int(leg.get_slice(",", 1)))
			while at != to:
				at += (to - at).sign()
				path.append(at)
		hero.follow(path)
	view.set_process(false)
	var still := Still.new()  # (before the layers look what is in the picture)
	still.cam = cam
	still.stands = stands
	view.layers.push_front(still)
	var player: AnimationPlayer = body.body._anim_player
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	for i in int(_o.film):
		if hero._path.size() > 0:
			hero._walk(step)
		view._step(step)
		player.advance(step)
		cam.global_transform = stands
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg(name + "_f%03d.jpg" % i, 0.96)
		if i % 10 == 0:
			print("SHOT FILM %d hero %s on the picture at %s" % [i, hero.cell, cam.unproject_position(view.place_of(hero))])
	view.layers.erase(still)
	still.free()
	view.set_process(true)
