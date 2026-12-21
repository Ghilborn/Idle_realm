extends Node
## Dev tool (run with --review=<jobs.json>, see tools/review/make_review.py): shows each job's layer stack on the
## hero in the live game and saves cropped screen frames. A job is {id, layers, mode: "run"|"front"}; a run job
## writes one frame per step of the run cycle (the hero runs on and the ground scrolls), a front job one frame of the
## hero standing and facing the camera. Quits when done.

const RUN_FRAMES := 16
const RUN_SPEED := 190.0  # screen pixels a second
const CROP := Vector2i(360, 480)
const FEET_UP := 390  # crop top, above the hero's feet

var _main: Node
var _hero: Hero


func start(main: Node, hero: Hero, path: String) -> void:
	_main = main
	_hero = hero
	_go(path)


func _go(path: String) -> void:
	var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	var out := String(spec["out"])
	DirAccess.make_dir_recursive_absolute(out)
	HeroSprites.disk_cache = false
	for _i in 30:
		await get_tree().process_frame
	_hero.set_process(false)
	var cam: Camera2D = _main.camera
	cam.position_smoothing_enabled = false
	cam.position = Vector2.ZERO
	for c in _main.get_children():
		if c is CanvasLayer:
			(c as CanvasLayer).visible = false
	var home := _hero.position
	for job: Dictionary in spec["jobs"]:
		if job.get("mode", "") == "anim":
			await _anim_job(job, out, home)
			continue
		var layers: Array[String] = []
		layers.assign(job["layers"])
		_hero.dev_layers.assign(layers)
		_hero.dev_weapon = ""
		_hero._refresh_look()
		var waited := 0
		while not HeroSprites.is_cached(layers, "") or _hero._sprite.sprite_frames == null:
			await get_tree().process_frame
			waited += 1
			if waited > 3000:
				push_warning("review: look never became ready: %s" % job["id"])
				break
		for _i in 4:
			await get_tree().process_frame
		var dir := "%s/%s" % [out, job["id"]]
		DirAccess.make_dir_recursive_absolute(dir)
		var sprite := _hero._sprite
		sprite.material = null
		if job["mode"] == "front":
			_hero.position = home
			sprite.stop()
			sprite.animation = "stance_s"
			sprite.frame = 0
			await _shoot("%s/front.png" % dir)
		else:
			var n := mini(RUN_FRAMES, sprite.sprite_frames.get_frame_count("run_se"))
			var dt := float(HeroSprites.DURATION["run"]) / float(n)
			_hero.position = home
			sprite.stop()
			sprite.animation = "run_se"
			for k in n:
				sprite.frame = k
				_hero.position = home + Vector2(1.0, 0.5).normalized() * RUN_SPEED * dt * k
				await _shoot("%s/r%02d.png" % [dir, k])
		_hero.position = home
	print("review: done")
	get_tree().quit()


func _shoot(path: String) -> void:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var feet := _hero.get_global_transform_with_canvas().origin
	var x0 := clampi(roundi(feet.x) - CROP.x / 2, 0, maxi(0, img.get_width() - CROP.x))
	var y0 := clampi(roundi(feet.y) - FEET_UP, 0, maxi(0, img.get_height() - CROP.y))
	img.get_region(Rect2i(x0, y0, CROP.x, CROP.y)).save_png(path)


## Dev (build/gifs): one animation of the hero as the game would draw it. Job: {id, mode "anim", weapon (item id),
## offhand (item id), tool (held tool layer), anim ("auto" = the weapon's attack, else a game anim), dirs}.
## Frames go to <out>/<id>/<dir>_NN.png; a line "GIFJOB ..." tells what was found.
var _prev_sig := ""


func _anim_job(job: Dictionary, out: String, home: Vector2) -> void:
	_hero.dev_layers.clear()
	_hero.equipment["weapon"] = String(job.get("weapon", ""))
	_hero.equipment["offhand"] = String(job.get("offhand", ""))
	_hero._held_tool = String(job.get("tool", ""))
	var sig := "%s|%s|%s" % [job.get("weapon", ""), job.get("offhand", ""), job.get("tool", "")]
	var old: SpriteFrames = _hero._sprite.sprite_frames
	_hero._refresh_look()
	var waited := 0
	if sig != _prev_sig:
		while (_hero._sprite.sprite_frames == old or _hero._sprite.sprite_frames == null) and waited < 3000:
			await get_tree().process_frame
			waited += 1
	_prev_sig = sig
	for _i in 6:
		await get_tree().process_frame
	var anim := String(job["anim"])
	var wl: String = _hero._weapon_layer()
	if anim == "auto":
		var a := HeroSprites.attack_of(wl)
		anim = "shoot" if a == "shoot" else ("cast" if a == "throw" else ("fish" if a == "fish" else "swing"))
	var dir := "%s/%s" % [out, job["id"]]
	DirAccess.make_dir_recursive_absolute(dir)
	var sprite := _hero._sprite
	sprite.material = null
	_hero.position = home
	sprite.stop()
	var frames := sprite.sprite_frames
	var info := "GIFJOB %s weapon_layer=%s class=%s anim=%s" % [job["id"], wl, _hero._look_class(), anim]
	for d: String in job["dirs"]:
		var an := "%s_%s" % [anim, d]
		if frames == null or not frames.has_animation(an):
			info += " MISSING(%s)" % an
			continue
		var n := mini(24, frames.get_frame_count(an))
		info += " %s:%d" % [d, n]
		sprite.animation = an
		for k in n:
			sprite.frame = k
			await _shoot("%s/%s_%02d.png" % [dir, d, k])
	print(info)
