extends SceneTree
## A workshop for the spells of the 3D world (scripts/world3d/spells/): the running game stands still at a place, and every spell is cast there
## and photographed at chosen moments, as often as asked, with its shaders and scripts read anew each time.
##   xvfb-run -a godot --path . --resolution 1080x1920 --script res://tools/world3d/spell_studio.gd -- --view3d=1 --nosave --seed=7 --orders=/tmp/x
## It reads /tmp/x/order.json, writes /tmp/x/done, and waits for the next. An order: {"n": 1, "cell": [x, y], "hour": 22, "zoom": 1.6,
##   "voxel": 0, "quit": false, "fresh": true, "shots": [{"spell": "lash", "ages": [-0.4, 0.1, 0.3], "out": "/tmp/x/lash", "way": [3, 1], "foes": [[4, 0]], "crop": [x, y, w, h]}]}
## Films: "films": [{"spell", "out", "wind", "secs", "foes", "way", "hits": [seconds], "walk": [[dx, dy]]}] writes out_0000.png and on, one picture a
## step of time: start the engine with --fixed-fps F, then all that moves by itself keeps the same time, however slowly it draws.
## An age below 0 lies in the wind-up. Its cost (draws and triangles over the empty place) is printed.

const KINDS := {"lash": "flamestroke", "chain": "chain_lightning", "frost_wave": "frost_wave", "gas": "poison", "bolt": "fireball", "strike": "lightning", "nova": "frost_nova", "heal": "heal", "cure": "cure", "bubble": "mage_armour", "blink": "blink"}
var _o := {}
var _foes: Array[Monster] = []
var m: Node
var hero: Hero
var view: World3DView
var fx: CombatFx


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		_o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _run() -> void:
	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame
	m = current_scene
	hero = m.hero
	await create_timer(2.0).timeout
	hero.set_process(false)
	m.hud.visible = false
	view = m.view3d
	for l in view.layers:
		if l is CombatFx:
			fx = l
	print("STUDIO ready, hero at %s" % hero.cell)
	var last := 0
	var path := String(_o.orders) + "/order.json"
	while true:
		await create_timer(0.3).timeout
		var text := FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""
		var order: Variant = JSON.parse_string(text) if text != "" else null
		if not order is Dictionary or int(order.n) == last:
			continue
		last = int(order.n)
		if bool(order.get("quit", false)):
			quit()
			return
		if bool(order.get("fresh", false)):
			_read_anew()
		await _place(order)
		if bool(order.get("probe", false)):
			_probe()
		for shot: Dictionary in order.get("shots", []):
			await _shoot(shot, order)
		for film: Dictionary in order.get("films", []):
			await _film(film, order)
		var f := FileAccess.open(String(_o.orders) + "/done%d" % last, FileAccess.WRITE)
		f.store_string("ok")
		f.close()


## Shaders, colours and the scripts of the spells, as they are on the disk now.
func _read_anew() -> void:
	fx.clear_effects()
	CombatFx.reload_cfg()
	SpellShow._mats.clear()
	SpellShow._meshes.clear()
	CombatFx._mat_cache.clear()
	for dir: String in ["res://shaders/world3d/spells/", "res://shaders/world3d/"]:
		for f in DirAccess.get_files_at(dir):
			if f.ends_with(".gdshaderinc") and dir.ends_with("spells/"):
				(load(dir + f) as ShaderInclude).code = FileAccess.get_file_as_string(dir + f)
		for f in DirAccess.get_files_at(dir):
			if f.ends_with(".gdshader") and (dir.ends_with("spells/") or f.begins_with("spell_")):
				var s: Shader = load(dir + f)
				var code := FileAccess.get_file_as_string(dir + f)
				s.code = code
	for f in DirAccess.get_files_at("res://scripts/world3d/spells/"):
		if f.ends_with(".gd"):
			var g: GDScript = load("res://scripts/world3d/spells/" + f)
			var code := FileAccess.get_file_as_string("res://scripts/world3d/spells/" + f)
			if g.source_code != code:
				g.source_code = code
				if g.reload(true) != OK:
					print("STUDIO script broken: ", f)


func _place(order: Dictionary) -> void:
	view.set_process(true)
	if order.has("cell"):
		var c := Vector2i(int(order.cell[0]), int(order.cell[1]))
		if hero.cell != c:
			hero.teleport(hero.nearest_walkable(c, 6))
	hero.life.day_offset = World3DView.share_of(float(order.get("hour", 22.0))) * float(Life.data()["day_seconds"]) - hero.clock
	hero.call("_update_lift")
	RenderingServer.global_shader_parameter_set("w3_voxel", float(order.get("voxel", 0.0)))
	(m.camera as Camera2D).zoom = Vector2.ONE * float(order.get("zoom", 1.0))
	(m.camera as Camera2D).reset_smoothing()
	hero.equipment["offhand"] = String(order.get("offhand", "spellbook:apprentice_primer"))
	hero.equipment["chest"] = "outfit_mage_chest:cloth"
	hero._held_tool = ""
	hero._update_lights()
	for i in 200:
		await process_frame
		if m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000) and i > 6:
			break
	_foes = _foes.filter(func(f: Variant) -> bool: return is_instance_valid(f))
	for n: Node in m.world.get_children():
		if (n is Npc or n is Monster or n is Animal) and not n in _foes and (n as Node2D).position.distance_to(hero.position) < 330.0 and bool(order.get("empty", true)):
			(n as Node2D).visible = false
			n.set_process(false)
	ActorLayer.names = 0.0
	view.set_process(false)


func _stand_foes(at: Array) -> void:
	_foes = _foes.filter(func(f: Variant) -> bool: return is_instance_valid(f))  # (the game clears away who is far off)
	while _foes.size() < at.size():
		var f := Monster.new()
		m.world.add_child(f)
		f.setup(m.world, ["orc", "cutpurse", "cutpurse", "orc"][_foes.size() % 4], hero.cell + Vector2i(2, 0), hero, 77 + _foes.size())
		f.max_hp = 5000.0
		f.hp = 5000.0
		f.set_process(false)
		_foes.append(f)
	for i in _foes.size():
		var f := _foes[i]
		f.visible = i < at.size()
		if f.visible:
			f.cell = hero.cell + Vector2i(int(at[i][0]), int(at[i][1]))
			f.position = m.world.map_to_local(f.cell)
			f.call("_update_lift")
			f.self_modulate.a = 0.0


func _shoot(shot: Dictionary, order: Dictionary) -> void:
	var kind := String(shot.spell)
	_stand_foes(shot.get("foes", []))
	var spots: Array = []
	for f in _foes:
		if f.visible:
			spots.append(f.position)
	var way := Vector2(shot.get("way", [1, 0])[0], shot.get("way", [1, 0])[1])
	if not spots.is_empty():
		way = Vector2(_foes[0].cell - hero.cell)
	hero._facing = HeroSprites.dir_for(Vector2((way.x - way.y) * 32.0, (way.x + way.y) * 16.0))
	fx.clear_effects()
	hero.glow_left = 0.0
	var body: Actor3D = null
	for l in view.layers:
		if l is ActorLayer:
			body = (l as ActorLayer).bodies.get(hero)
	hero.state = Walker.State.WORKING
	hero._work_anim = String(shot.get("pose", "cast"))
	if body != null and body.body != null:
		body.body._current_kind = ""
	var none := await _render(shot, order, "")
	var wind := float(shot.get("wind", 0.8))
	var id := String(KINDS.get(kind, ""))
	if id != "":
		hero._casting = {"id": id, "target": null, "left": wind}
		CombatFx.charge(id, wind)
	var now := -wind
	var cast := false
	var i := 0
	var ages: Array = shot.ages
	while i < ages.size():
		if not cast and now >= -0.0001:
			cast = true
			hero._casting = {}
			_cast(kind, spots, shot, way)
			for more: String in shot.get("with", []):  # several at once: what they cost together
				_cast(more, spots, shot, way)
		if now >= float(ages[i]) - 0.0001:
			var cost: Array = await _render(shot, order, "%s_%02d.png" % [String(shot.out), i])
			print("STUDIO %s %.2f s: +%d draws, +%d triangles, %d lamps" % [kind, now, cost[0] - none[0], cost[1] - none[1], view.grid._lamps.size()])
			i += 1
			continue
		var d := minf(1.0 / 30.0, float(ages[i]) - now)
		if now < 0.0:
			d = minf(d, -now)
		view._step(d)
		now += d
	fx.clear_effects()
	hero.glow_left = 0.0
	hero.state = Walker.State.RESTING


## Where the hands are through the clips a caster plays (to see when the spell should leave).
func _probe() -> void:
	for l in view.layers:
		if l is ActorLayer:
			var b: ActorRig = ((l as ActorLayer).bodies.get(hero) as Actor3D).body
			for kind: String in ["cast", "swing", "stance"]:
				var clip := String(ActorRig.CLIP_MAP[kind])
				var secs: float = b._anim_player.get_animation(clip).length
				var line := ""
				for i in 21:
					b._anim_player.play(clip, 0.0)
					b._anim_player.seek(secs * i / 20.0, true)
					var hips := b._skeleton.get_bone_global_pose(b._find_bone("mixamorig_Hips")).origin
					var out := []
					for h: String in CombatFx.HANDS:
						var p := b._skeleton.get_bone_global_pose(b._find_bone(h)).origin - hips
						out.append("%.2f %.2f %.2f" % [p.x, p.y, p.z])
					line += "\nSTUDIO   %.2f s  hips %.2f %.2f  R %s  L %s" % [secs * i / 20.0, hips.y, hips.z, out[0], out[1]]
				print("STUDIO %s = %s, %.2f s, speed %.2f%s" % [kind, clip, secs, b._anim_player.speed_scale, line])


func _film(film: Dictionary, order: Dictionary) -> void:
	var fps := float(order.get("fps", 25))
	var dt := 1.0 / fps
	var kind := String(film.spell)
	root.msaa_3d = Viewport.MSAA_4X if bool(order.get("smooth", false)) else Viewport.MSAA_DISABLED
	_stand_foes(film.get("foes", []))
	var spots: Array = []
	for f in _foes:
		if f.visible:
			spots.append(f.position)
			f._facing = HeroSprites.dir_for(hero.position - f.position)
	var way := Vector2(film.get("way", [1, 0])[0], film.get("way", [1, 0])[1])
	if not spots.is_empty() and not film.has("way"):
		way = Vector2(_foes[0].cell - hero.cell)
	(m.camera as Camera2D).zoom = Vector2.ONE * float(film.get("zoom", order.get("zoom", 1.0)))
	(m.camera as Camera2D).reset_smoothing()
	var aside: Array = film.get("shift", [0, 0])  # the middle of the picture beside the hero, in units
	view.rig.camera.h_offset = float(aside[0])
	view.rig.camera.v_offset = float(aside[1])
	fx.clear_effects()
	hero.glow_left = 0.0
	hero.hp = hero.max_hp
	var home := hero.cell
	if film.has("walk"):  # he comes back to where he stands now
		hero.state = Walker.State.RESTING
	hero._facing = HeroSprites.dir_for(Vector2((way.x - way.y) * 32.0, (way.x + way.y) * 16.0))
	var wind := float(film.get("wind", 1.2))
	var id := String(KINDS.get(kind, ""))
	var lead := float(film.get("lead", 0.6))
	var all := int((lead + wind + float(film.secs)) * fps)
	var hits: Array = film.get("hits", [])
	var stage := 0
	hero.state = Walker.State.RESTING
	for i in 40:  # everybody finds his feet
		view._step(dt)
		await process_frame
	var still := view.place_of(hero)
	var held := Vector2.ZERO
	for i in all:
		var t := i * dt - lead - wind
		if stage == 0 and t >= -wind:
			stage = 1
			if id != "":
				hero._casting = {"id": id, "target": null, "left": wind}
				CombatFx.charge(id, wind)
			hero.state = Walker.State.WORKING
			hero._work_anim = "stance"
		if stage == 1 and t >= 0.0:
			stage = 2
			hero._casting = {}
			if film.has("goes"):  # he is set down over there, and the picture stays where it was
				hero.teleport(home + Vector2i(int(film.goes[0]), int(film.goes[1])))
				(m.camera as Camera2D).reset_smoothing()
				SpellFx.spawn(m.world, kind, m.world.map_to_local(home), [hero.position], Color.WHITE)
			else:
				_cast(kind, spots, film, way)
		if stage == 2 and t >= float(film.get("after", 0.5)):
			stage = 3
			hero.state = Walker.State.RESTING
			if film.has("walk"):
				var path: Array[Vector2i] = []
				for c: Array in film.walk:
					path.append(home + Vector2i(int(c[0]), int(c[1])))
				hero.follow(path)
		if not hero._casting.is_empty():
			hero._casting["left"] = maxf(-t, 0.0)
		for h: float in hits:
			if absf(t - (h - 0.35)) < dt * 0.5:  # he draws back and strikes
				_foes[0].state = Walker.State.WORKING
				_foes[0]._work_anim = "swing"
				_foes[0]._animate()
			if absf(t - h) < dt * 0.5:
				hero.hp -= 6.0
			if absf(t - (h + 0.4)) < dt * 0.5:
				_foes[0].state = Walker.State.RESTING
				_foes[0]._animate()
		if film.has("off") and t >= float(film.off):
			hero.glow_left = 0.0
		if hero.state == Walker.State.WALKING:
			hero._walk(dt)
			hero._update_lift()
			(m.camera as Camera2D).reset_smoothing()
		view._step(dt)
		if film.has("goes"):
			var c := view.rig.camera
			var seen := c.global_transform.affine_inverse() * still
			if t < 0.0:
				held = Vector2(seen.x - c.h_offset, seen.y - c.v_offset)
			else:
				c.h_offset = seen.x - held.x
				c.v_offset = seen.y - held.y
		await process_frame
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image()
		if film.has("crop"):
			im = im.get_region(Rect2i(int(film.crop[0]), int(film.crop[1]), int(film.crop[2]), int(film.crop[3])))
		im.save_png("%s_%04d.png" % [String(film.out), i])
	print("STUDIO film %s: %d pictures" % [kind, all])
	fx.clear_effects()
	hero.glow_left = 0.0
	if hero.cell != home:
		hero.teleport(home)
	hero.state = Walker.State.RESTING


func _cast(kind: String, spots: Array, shot: Dictionary, way: Vector2) -> void:
	var w := way.normalized()
	match kind:
		"lash":
			SpellFx.spawn(m.world, kind, hero.position, [spots[0], 4.5, 140.0] + spots.slice(1), Color.WHITE)
		"chain", "bolt", "strike":
			SpellFx.spawn(m.world, kind, hero.position, spots, Color.WHITE)
		"frost_wave":
			SpellFx.spawn(m.world, kind, hero.position, [hero.position + Vector2((w.x - w.y) * 32.0, (w.x + w.y) * 16.0) * 7.0, 3.0, 9.0, 4.0], Color.WHITE)
		"gas":
			SpellFx.spawn(m.world, kind, hero.position, [spots[0], _foes[0], 5.0], Color.WHITE)
		"blink":
			var gone := Vector2((w.x - w.y) * 32.0, (w.x + w.y) * 16.0) * float(shot.get("far", 8.0))
			SpellFx.spawn(m.world, kind, hero.position - gone, [hero.position], Color.WHITE)
		"glow":
			hero.glow_left = 600.0
			hero._update_lights()
		"nova":
			SpellFx.spawn(m.world, kind, hero.position, [4.0], Color.WHITE)
		"bubble":
			SpellFx.spawn(hero, kind, Vector2.ZERO, [float(shot.get("stays", shot.get("secs", 60.0)))], Color.WHITE)
		_:
			SpellFx.spawn(m.world, kind, hero.position, spots, Color.WHITE)


func _render(shot: Dictionary, order: Dictionary, path: String) -> Array:
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X if bool(order.get("smooth", false)) else Viewport.MSAA_DISABLED
	for i in 4:
		view._step(0.0)
		view.grid._wait = 0.0
		view.grid.step(0.05, Vector2(view.place_of(hero).x, view.place_of(hero).z))
		await process_frame
	await RenderingServer.frame_post_draw
	var out := [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)]
	if path != "":
		var im := root.get_texture().get_image()
		if shot.has("crop"):
			var c: Array = shot.crop
			im = im.get_region(Rect2i(int(c[0]), int(c[1]), int(c[2]), int(c[3])))
		im.save_png(path)
	return out
