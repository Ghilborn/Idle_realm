extends SceneTree
## Dev: walks the hero in a direction through the grass (or a field) for a few seconds, so the sway can be filmed:
##   Godot --path . --resolution 720x1280 --write-movie out\f.png --fixed-fps 30 --quit-after 330 --script res://tools/shoot_sway.gd -- --seed=7 --start-biome=grassland --dir=1,0.5 [--wait=120]
## (frame ~ --wait is when the hero starts walking; before it, the screen shows the grass in the wind.)

var _t := 0
var _wait := 120
var _dir := Vector2(1, 0.5)
var _then := Vector2.ZERO  # --then=dx,dy@frame: change direction at that frame
var _then_at := -1
var _main: Node


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--wait="):
			_wait = int(a.trim_prefix("--wait="))
		if a.begins_with("--dir="):
			var p := a.trim_prefix("--dir=").split(",")
			_dir = Vector2(float(p[0]), float(p[1]))
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--then="):
			var q := a.trim_prefix("--then=").split("@")
			var p2 := q[0].split(",")
			_then = Vector2(float(p2[0]), float(p2[1]))
			_then_at = int(q[1])
	change_scene_to_file("res://scenes/main.tscn")


func _process(_delta: float) -> bool:
	_t += 1
	if current_scene == null:
		return false
	_main = current_scene
	var hero: Hero = _main.get("hero")
	var hud: Node = _main.get("hud")
	if hero == null or hud == null or hud.get("dev_joystick") == null:
		return false
	if _t == _wait:
		hero.set_dev_mode(true)
	if _t >= _wait:
		hud.dev_joystick.visible = true
		hud.dev_joystick.vector = (_then if _then_at >= 0 and _t >= _then_at else _dir).normalized()
	return false
