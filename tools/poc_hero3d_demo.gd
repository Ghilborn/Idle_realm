extends SceneTree
## Standalone 8-direction showcase of Hero3DSprite (128px vs 192px, animations, slot toggles).
## Run: C:\Godot\Godot_v4.7.2-stable_win64.exe --path A:\IdleRealm_hero3d --script res://tools/poc_hero3d_demo.gd

var _heroes: Array[Hero3DSprite] = []
var _label: Label
var _anim_idx := 0
var _anims: Array[String] = ["walk", "run", "slash", "stance", "block", "cast"]
var _res_px := 128
var _helmet_on := true


func _initialize() -> void:
	var canvas := Node2D.new()
	root.add_child(canvas)

	var bg := ColorRect.new()
	bg.color = Color(0.16, 0.21, 0.15, 1.0)
	bg.size = Vector2(720, 1280)
	canvas.add_child(bg)

	# 4 columns x 2 rows portrait layout (fits 720x1280 cleanly)
	for i in 8:
		var col := i % 4
		var row := i / 4
		var pos := Vector2(105 + col * 170, 290 + row * 280)
		var h := Hero3DSprite.new()
		h.position = pos
		h.scale = Vector2(1.5, 1.5)
		canvas.add_child(h)
		h.set_facing(i)
		h.play_anim(_anims[_anim_idx])
		_heroes.append(h)

		var lbl := Label.new()
		lbl.text = HeroSprites.DIR_NAMES[i].to_upper()
		lbl.position = pos + Vector2(-14, 18)
		canvas.add_child(lbl)

	# Large 3x hero facing S (front) at the bottom for close inspection
	var big := Hero3DSprite.new()
	big.position = Vector2(360, 1020)
	big.scale = Vector2(3.0, 3.0)
	canvas.add_child(big)
	big.set_facing(6)
	big.play_anim(_anims[_anim_idx])
	_heroes.append(big)

	_label = Label.new()
	_label.position = Vector2(20, 24)
	_label.text = "Hero3D PoC | Anim: walk | Res: 128x128 | Space: anim | R: 128/192px | H: helm"
	canvas.add_child(_label)


func _process(_delta: float) -> bool:
	if Input.is_key_pressed(KEY_ESCAPE):
		quit()
		return true
	return false


func _input(event: InputEvent) -> void:
	if event is InputEventKey and (event as InputEventKey).pressed and not (event as InputEventKey).echo:
		var k := (event as InputEventKey).keycode
		if k == KEY_SPACE:
			_anim_idx = (_anim_idx + 1) % _anims.size()
			for h in _heroes:
				h.play_anim(_anims[_anim_idx])
		elif k == KEY_R:
			_res_px = 192 if _res_px == 128 else 128
			for h in _heroes:
				h.set_resolution(_res_px)
		elif k == KEY_H:
			_helmet_on = not _helmet_on
			for h in _heroes:
				h.set_slot_visible("f_head_plate", _helmet_on)
		_label.text = "Hero3D PoC | Anim: %s | Res: %dx%d | Helm: %s | Space: anim | R: res | H: helm" % [
			_anims[_anim_idx], _res_px, _res_px, "ON" if _helmet_on else "OFF"
		]
