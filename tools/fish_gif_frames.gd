extends SceneTree
## Dev: plays the angler's animations (wait, nibble, fight, hoist, carry) for the male and female default
## hero, side by side, with the line from the rod tip to a bobber. For a GIF: frames with the movie writer, then
## python tools/fish_gif.py.
##   Godot --path . --resolution 405x720 --write-movie build/fish_gif/f.png --fixed-fps 12 --quit-after 150 --script res://tools/fish_gif_frames.gd

const STEPS: Array = [
	["fish_wait", "Waiting for a bite", 24], ["fish_nibble", "A nibble!", 18],
	["fish_fight", "Fighting the fish", 36], ["fish_hoist", "Hoist!", 18], ["fish_carry", "Carrying the catch", 24],
]
const FACING := 5  # south-east, towards the water
var _t := 0.0
var _sprites: Array[AnimatedSprite2D] = []
var _lines: Array[Line2D] = []
var _label: Label
var _step := -1
var _frame_count := 0


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.33, 0.40, 0.30)
	bg.size = Vector2(1000, 800)
	root.add_child(bg)
	var water := ColorRect.new()
	water.color = Color(0.22, 0.42, 0.58)
	water.position = Vector2(0, 400)
	water.size = Vector2(1000, 200)
	root.add_child(water)
	for sex in 2:
		var layers := HeroLook.layers({}, sex == 1, "", HeroSprites.has_layer)
		var frames := HeroSprites.build_cached(layers, "fishing_rod")
		var sp := AnimatedSprite2D.new()
		sp.sprite_frames = frames
		HeroSprites.fit(sp)
		sp.scale *= 1.7
		sp.position = Vector2(95 + sex * 215, 330)
		root.add_child(sp)
		_sprites.append(sp)
		var ln := Line2D.new()
		ln.width = 1.5
		ln.default_color = Color(0.95, 0.95, 0.9)
		root.add_child(ln)
		_lines.append(ln)
	_label = Label.new()
	_label.position = Vector2(20, 14)
	_label.add_theme_font_size_override("font_size", 22)
	root.add_child(_label)
	process_frame.connect(_tick)


func _tick() -> void:
	var f := _frame_count
	_frame_count += 1
	var acc := 0
	var idx := STEPS.size() - 1
	var local := 0
	for i in STEPS.size():
		if f < acc + int(STEPS[i][2]):
			idx = i
			local = f - acc
			break
		acc += int(STEPS[i][2])
	if idx != _step:
		_step = idx
		var n := "%s_%s" % [STEPS[idx][0], HeroSprites.DIR_NAMES[FACING]]
		for sp in _sprites:
			if sp.sprite_frames.has_animation(n):
				sp.play(n)
		_label.text = String(STEPS[idx][1])
	for i in _sprites.size():
		var tip := FishingShow.rod_tip_of(_sprites[i])
		_lines[i].clear_points()
		if tip != Vector2.INF and idx < 4:
			var bob := _sprites[i].position + Vector2(75, 90)
			if idx == 1:
				bob.y += 5.0 * sin(local * 1.6)
			if idx == 2:
				bob += Vector2(-15, -20) * (0.5 + 0.5 * sin(local * 0.8))
			if idx == 3:
				bob = tip + Vector2(15, 60 - local * 3)
			_lines[i].add_point(tip)
			_lines[i].add_point(bob)
