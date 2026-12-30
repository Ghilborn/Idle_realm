extends RefCounted
## Headless unit tests for BogOasis3D (tasks S5-13 Swamp Cave & S5-14 Corrupted Oasis):
## config loading, missing-model inventory, room layout building, pulsing LightGrid lifecycle,
## and guaranteed zero leaked lights on cleanup.

var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: bog.json and corrupted.json load with missing model lists", _configs_load],
		["world3d: Swamp Cave room builds green lights and cleans up LightGrid", _swamp_cave_room],
		["world3d: Swamp Cave portals and multi-room layouts build and clean up LightGrid", _swamp_cave_portals_and_layout],
		["world3d: Corrupted Oasis room builds pulsing red/violet lights and cleans up", _corrupted_oasis_room],
	]


func _configs_load() -> void:
	var bog := BogOasis3D.bog_cfg()
	var oasis := BogOasis3D.oasis_cfg()
	_t.call("_check", not bog.is_empty() and String(bog.get("style_key", "")) == "swamp_cave", "bog.json did not load")
	_t.call("_check", not oasis.is_empty() and String(oasis.get("style_key", "")) == "corrupted_oasis", "corrupted.json did not load")
	_t.call("_check", not BogOasis3D.missing_models_for("swamp_cave").is_empty(), "swamp_cave missing_models list empty")
	_t.call("_check", not BogOasis3D.missing_models_for("corrupted_oasis").is_empty(), "corrupted_oasis missing_models list empty")


func _swamp_cave_room() -> void:
	var grid := LightGrid.new()
	var layer := BogOasis3D.new()
	var info := layer.build_swamp_cave_room(grid, 7)
	_t.call("_check", String(info.style) == "swamp_cave", "wrong room style")
	_t.call("_check", layer.room_count() == 1 and layer.active_light_count() == 5, "expected 5 bog lights, got %d" % layer.active_light_count())
	_t.call("_check", grid.lamps().size() == 5, "LightGrid should hold 5 bog lights, got %d" % grid.lamps().size())
	# Verify warm fire + emerald green witchfire light contrast in bog room.
	var warm_l: Vector3 = (grid.lamps()[0] as Dictionary).colour
	var green_l: Vector3 = (grid.lamps()[1] as Dictionary).colour
	_t.call("_check", warm_l.x > warm_l.z * 2.0, "swamp cave brazier light should be warm amber, got %s" % [warm_l])
	_t.call("_check", green_l.y > green_l.x * 1.5 and green_l.y > green_l.z * 1.5, "swamp cave cauldron light should be green, got %s" % [green_l])
	layer.step(0.25)
	layer.clear_rooms()
	_t.call("_check", layer.active_light_count() == 0 and grid.lamps().is_empty(), "leaked swamp cave lights: %d" % grid.lamps().size())
	layer.free()
	grid.free()


func _swamp_cave_portals_and_layout() -> void:
	var grid := LightGrid.new()
	var layer := BogOasis3D.new()
	for kind: String in ["entrance", "down", "up"]:
		var pinfo := layer.build_swamp_cave_portal(grid, kind, 7)
		_t.call("_check", String(pinfo.get("portal_kind", "")) == kind, "wrong portal_kind %s" % kind)
		_t.call("_check", layer.active_light_count() == 5 and grid.lamps().size() == 5, "portal %s expected 5 lights, got %d" % [kind, grid.lamps().size()])
		layer.step(0.15)
		layer.clear_rooms()
		_t.call("_check", layer.active_light_count() == 0 and grid.lamps().is_empty(), "leaked portal %s lights" % kind)
	var sample_lay := BogOasis3D.make_sample_layout("swamp_cave", 7)
	var linfo := layer.build_swamp_cave_layout(grid, sample_lay, 7)
	_t.call("_check", String(linfo.style) == "swamp_cave" and layer.room_count() == 1, "layout build failed")
	layer.clear_rooms()
	_t.call("_check", layer.active_light_count() == 0 and grid.lamps().is_empty(), "leaked layout lights")
	layer.free()
	grid.free()


func _corrupted_oasis_room() -> void:
	var grid := LightGrid.new()
	var layer := BogOasis3D.new()
	var info := layer.build_corrupted_oasis_room(grid, 7)
	_t.call("_check", String(info.style) == "corrupted_oasis", "wrong room style")
	_t.call("_check", layer.active_light_count() == 5 and grid.lamps().size() == 5, "expected 5 oasis lights, got %d" % layer.active_light_count())
	var c0: Vector3 = (grid.lamps()[0] as Dictionary).colour
	var c1: Vector3 = (grid.lamps()[2] as Dictionary).colour
	_t.call("_check", c0.x > c0.y * 2.0, "oasis focal light should be crimson/red, got %s" % [c0])
	_t.call("_check", c1.z > c1.y * 2.0 and c1.x > c1.y * 1.1, "oasis accent light should be indigo-violet, got %s" % [c1])
	# Step time and verify pulsing modulation changes light brightness cleanly.
	layer.step(0.1)
	var v_a: Vector3 = (grid.lamps()[0] as Dictionary).colour
	var lum_a: float = v_a.x * 0.30 + v_a.y * 0.55 + v_a.z * 0.15
	layer.step(1.8)
	var v_b: Vector3 = (grid.lamps()[0] as Dictionary).colour
	var lum_b: float = v_b.x * 0.30 + v_b.y * 0.55 + v_b.z * 0.15
	_t.call("_check", absf(lum_a - lum_b) > 0.05, "oasis pulsing light did not modulate: %.3f vs %.3f" % [lum_a, lum_b])
	layer.clear_rooms()
	_t.call("_check", layer.active_light_count() == 0 and grid.lamps().is_empty(), "leaked oasis lights: %d" % grid.lamps().size())
	layer.free()
	grid.free()
