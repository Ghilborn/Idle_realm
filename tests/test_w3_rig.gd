extends RefCounted
## World rebuild: the body of a person (ActorRig), as the 2D hero and the 3D world share it. Found by tests/run_tests.gd itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: on horseback arms are put away, torch and quiver stay", put_away]]


func put_away() -> void:
	if not ResourceLoader.exists(ActorRig.ROOT_DIR + "items/torch.glb"):
		return  # (a helper's small download without the people)
	for off: String in ["shield:iron_ore", "torch:logs"]:
		var rig := ActorRig.new()
		rig.apply_look(false, {"weapon": "sword:iron_ore", "offhand": off}, "short", "", "")
		runner.call("_check", not rig._mounted_weapon.is_empty() and not rig._mounted_offhand.is_empty(), "sword and %s are in hand" % off)
		rig.riding = true
		runner.call("_check", rig._mounted_weapon.all(func(n: Node3D) -> bool: return not n.visible), "the sword is away")
		runner.call("_check", rig._mounted_offhand.all(func(n: Node3D) -> bool: return n.visible == Gear.is_torch(off)), "%s on horseback" % off)
		rig.riding = false
		runner.call("_check", rig._mounted_weapon.all(func(n: Node3D) -> bool: return n.visible), "the sword is back")
		rig.free()
