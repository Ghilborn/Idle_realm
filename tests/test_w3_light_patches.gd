extends RefCounted
## The sun through the crowns (S4-05): spots of light on the floor of a wood, drawn by the ground itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: light patches: the ground knows the wood's floor, and the spots can be turned off", _floor]]


func _floor() -> void:
	var code := (load("res://shaders/world3d/ground.gdshader") as Shader).code
	runner.call("_check", code.contains("const int WOOD_FLOOR = %d;" % Ground3D.WOOD_FLOOR), "ground.gdshader and Ground3D name another floor of the wood")
	runner.call("_check", code.contains("uniform float patches = 0.0;"), "without WoodLayer the ground has no spots of sun")
	runner.call("_check", is_equal_approx(WoodLayer.patches(), WoodLayer.PATCHES) and WoodLayer.PATCHES > 0.0, "the spots of sun are on by themselves")
