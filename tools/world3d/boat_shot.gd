extends SceneTree
## Pictures of the hero's boat under way in the running game (S5-09), day and night, with triangles and draws:
##   bash tools/world3d/boat_shot.sh OUT --seed=7 --at=3,14 --hour=14,22        OUT_s3_h14.png ...: so many seconds after he goes aboard
##   SHOT_FPS=20 SIZE=540x960 bash tools/world3d/boat_shot.sh OUT --at=12 --hour=14 --film=100      OUT_s12_h14_f000.jpg ...: every picture a 20th of a second of the game
##   --at=fish+5   5 seconds into the fishing; --at=back+3 on the way home; --at=before on the plank. --step, --sharp, --hud as shot_game.gd; --boat3d=0 the game without it

var _o := {"seed": "7", "hour": "14", "step": "2", "hud": "0", "sharp": "1", "at": "3", "out": "/tmp/boat", "film": "0", "zoom3d": "1"}
var _gone := 0.0
var _m: Node
var _hero: Hero
var _view: World3DView


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			_o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings._load().set_value("game", "graphics_quality", int(_o.step))
	_run.call_deferred()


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
	var trip := {}
	for pier: Dictionary in _m.generator.town.piers():
		for bi in (pier.berths as Array).size():
			if trip.is_empty():
				trip = Sailing.trip_for(_m.generator, pier, bi)
	if trip.is_empty():
		print("NO TRIP from this city")
		quit(1)
		return
	print("SHOT TRIP embark %s berth %s axis %s rect %s, %d cells to %s" % [trip.embark, trip.berth, trip.axis, trip.rect, trip.path.size(), trip.cast], " first ", trip.path.slice(0, 10))
	_hero.teleport(trip.embark)
	_hero.bag.add("fishing_rod")
	_hour(str(_o.hour).get_slice(",", 0))
	await _stand()
	for at in str(_o.at).split(","):
		if at != "before":
			if _hero.voyage == null and _gone == 0.0:
				_hero.teleport(trip.embark)
				_hero.plan = {"act": Brain.Act.FISH, "dest": trip.embark, "node": trip.node, "score": 1.0, "label": "Fishing at sea", "reasons": [] as Array[String], "work": 1.0, "anim": "swing", "trip": trip}
				_hero._begin_work()
				print("SHOT ABOARD %s state %d" % [_hero.voyage != null, _hero.state])
			_go_on(at)
		for h in str(_o.hour).split(","):
			_hour(h)
			await _stand()
			await _shoot("%s_s%s_h%s" % [_o.out, at.replace("+", ""), h], at, h)
	quit()


func _hour(h: String) -> void:
	_hero.life.day_offset = World3DView.share_of(float(h)) * float(Life.data()["day_seconds"]) - _hero.clock
	_view.hour = -1.0


## The game goes on without being drawn, in steps of a 30th of a second.
func _go_on(at: String) -> void:
	var v := _hero.voyage
	var until := float(at)
	if at.contains("+"):
		var phase: int = {"fish": Sailing.Phase.FISH, "back": Sailing.Phase.BACK, "land": Sailing.Phase.LAND}[at.get_slice("+", 0)]
		for i in 20000:
			if v.phase >= phase or _hero.voyage == null:
				break
			if v.phase == Sailing.Phase.FISH and phase > Sailing.Phase.FISH:
				_hero._work_left = minf(_hero._work_left, 0.1)
			_tick()
		until = _gone + float(at.get_slice("+", 1))
	while _gone < until and _hero.voyage != null:
		_tick()


func _tick(t := 1.0 / 30.0) -> void:
	var was := _hero.clock
	if _hero.voyage != null:
		_hero.step(t)
		if _hero.voyage == null:
			print("SHOT ASHORE after %.1f s, plan %s" % [_gone, _hero.plan])
	_hero.life.day_offset -= _hero.clock - was  # (the hour stands still)
	_gone += t
	_view._step(t)
	for l: Node in _view.layers:
		if l is ActorLayer:
			var b: Actor3D = (l as ActorLayer).bodies.get(_hero)
			if b != null and b.body != null:
				b.body._anim_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
				b.body._anim_player.advance(t)


func _stand() -> void:
	(_m.camera as Camera2D).reset_smoothing()
	var until := Time.get_ticks_msec() + 120000
	while Time.get_ticks_msec() < until:
		await process_frame
		_view._step(0.0)
		_view.work()
		if _m.world.finish_view(_m.world.view_chunks(_m._view_rect()), 400000):
			break


func _shoot(path: String, at: String, hour: String) -> void:
	_m.hud.visible = _o.hud == "1"
	_hero.visible = true
	var calls := 0
	var triangles := 0
	if at != "before":  # (the water round it takes some seconds to get going, and is only stirred when it is drawn)
		Quality3D.apply(int(_o.step), root, _view.clock, _view.grid)
		root.msaa_3d = Viewport.MSAA_DISABLED
		root.scaling_3d_scale = 0.25
		for i in int(_o.get("warm", "90")):
			_tick(1.0 / 20.0)
			await process_frame
	for sharp: bool in ([false, true] if _o.sharp == "1" else [false]):
		Quality3D.apply(int(_o.step), root, _view.clock, _view.grid)
		if sharp:
			root.scaling_3d_scale = 1.0
			root.msaa_3d = Viewport.MSAA_4X
		for i in (8 if not sharp else 4):  # (the water round it gets going)
			_tick(1.0 / 20.0)
			(_m.camera as Camera2D).reset_smoothing()
			await process_frame
		await RenderingServer.frame_post_draw
		if not sharp:
			calls = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			triangles = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	if int(_o.film) == 0:
		root.get_texture().get_image().save_png(path + ".png")
	for i in int(_o.film):
		_tick(1.0 / 20.0)
		(_m.camera as Camera2D).reset_smoothing()
		if i % 20 == 0:
			_m.world.finish_view(_m.world.view_chunks(_m._view_rect()), 400000)
		_view.work()
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg(path + "_f%03d.jpg" % i, 0.95)
	print("SHOT %s at %s hour %s cell %s phase %d triangles %d draws %d" % [path, at, hour, _hero.cell, _hero.voyage.phase if _hero.voyage != null else -1, triangles, calls])
