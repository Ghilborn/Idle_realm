extends RefCounted
## World rebuild: the quality steps and the block size in the game (Quality3D, the settings page of Hud). Run from tests/run_tests.gd
## (cases() lists the tests).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: six quality steps, each dearer than the one before, Med never jagged", steps],
		["world3d: the first start picks a step by chip, memory and trying it", first_start],
		["world3d: a slow game gets a softer picture, never below the step's floor, and sharpens again", gives_way],
		["world3d: settings: block size and the 3D world are kept over a restart", settings],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func steps() -> void:
	var all := Quality3D.steps()
	_check(all.size() == Settings.QUALITY_TIERS.size(), "%d steps for %d stops of the slider" % [all.size(), Settings.QUALITY_TIERS.size()])
	for i in all.size():
		var s: Dictionary = all[i]
		_check(s.name == Settings.QUALITY_TIERS[i].name, "step %d is called %s here and %s there" % [i, s.name, Settings.QUALITY_TIERS[i].name])
		_check(float(s.least) <= float(s.scale), "%s: the floor lies over the scale" % s.name)
		if i > 0:
			_check(float(s.cost) > float(all[i - 1].cost) and float(s.scale) >= float(all[i - 1].scale), "%s is no more than the step before" % s.name)
	_check(float(all[2].least) >= 0.8 and int(all[2].smooth) == 1, "Med can get jagged again")
	_check(float(Quality3D.blocks()[0]) == 0.0, "the slider does not begin with smooth")


func first_start() -> void:
	for want: Array in [["Mali-G715-Immortalis MC10", 12000, 4], ["Mali-G715", 7600, 3], ["Mali-G57 MC2", 7600, 0], ["Mali-G78", 7600, 2], ["Adreno (TM) 740", 11000, 4],
			["Adreno (TM) 619", 5800, 0], ["Adreno (TM) 740", 5000, 1], ["Adreno (TM) 740", 3000, 0], ["NVIDIA GeForce RTX 3060", 32000, 5], ["never heard of", 0, 2]]:
		_check(Quality3D.guess(want[0], want[1]) == want[2], "%s with %d MB starts on %d, not %d" % [want[0], want[1], Quality3D.guess(want[0], want[1]), want[2]])
	_check(Quality3D.settle(3, 0.0) == 3, "a chip that cannot tell the time keeps the guess")
	_check(Quality3D.settle(3, 6.0) == 4, "room to spare gives one step more")
	_check(Quality3D.settle(3, 11.0) == 3, "just enough keeps it")
	_check(Quality3D.settle(3, 24.0) == 2, "too slow for 60 goes to 30")
	_check(Quality3D.settle(3, 200.0) == 0, "far too slow goes to the lowest")
	_check(Quality3D.settle(5, 1.0) == 5 and Quality3D.settle(0, 1.0) == 1, "the ends of the dial")


## So many seconds at so many pictures a second.
func _run(root: Viewport, seconds: float, fps: float) -> void:
	for i in int(seconds * fps):
		Quality3D.watch(1.0 / fps, root)


func gives_way() -> void:
	var was := [Quality3D.step, Engine.max_fps]
	var root := SubViewport.new()
	Quality3D.apply(4, root, null, null)
	_check(is_equal_approx(root.scaling_3d_scale, 1.0), "High starts at %.2f" % root.scaling_3d_scale)
	_run(root, 15.0, 40.0)
	_run(root, 5.0, 60.0)
	_run(root, 15.0, 40.0)
	_check(is_equal_approx(root.scaling_3d_scale, 1.0), "two short dips made it softer")
	_run(root, 10.0, 40.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.95), "after 25 slow seconds: %.2f" % root.scaling_3d_scale)
	_run(root, 200.0, 40.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.85), "it went to %.2f" % root.scaling_3d_scale)
	Quality3D.watch(30.0, root)  # (back from the background)
	_run(root, 65.0, 60.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.90), "after a good minute: %.2f" % root.scaling_3d_scale)
	_run(root, 25.0, 40.0)  # that was too much: the next try comes later
	_run(root, 70.0, 60.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.85), "it goes to and fro")
	_run(root, 60.0, 60.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.90), "it never tries again")
	Quality3D.apply(2, root, null, null)
	_run(root, 100.0, 15.0)
	_check(is_equal_approx(root.scaling_3d_scale, 0.80), "Med went below its floor: %.2f" % root.scaling_3d_scale)
	Quality3D.now = {}
	if int(was[0]) >= 0:
		Quality3D.apply(was[0], root, null, null)
	Engine.max_fps = was[1]
	root.free()


func settings() -> void:
	var keys := ["block_size", "view3d", "graphics_quality"]
	var had := {}
	for k: String in keys:
		if Settings.is_set(k):
			had[k] = Settings.get_value(k)
		Settings.clear(k)
	_check(int(Settings.get_value("block_size")) == 0 and not Settings.is_set("block_size"), "a new player does not begin with smooth")
	var hud := Hud.new()
	var page := VBoxContainer.new()
	hud._world_3d_settings(page)
	var blocks: HSlider = page.find_child("BlockSizeSlider", true, false)
	var world: CheckButton = page.find_child("World3DToggle", true, false)
	_check(blocks != null and world != null, "a control is missing")
	if blocks != null and world != null:
		_check(not blocks.visible and blocks.value == 0.0 and int(blocks.max_value) == Quality3D.blocks().size() - 1, "the slider starts wrong")
		world.button_pressed = true
		_check(blocks.visible and Settings.get_value("view3d") == true, "the switch does nothing")
		var asked := World3DView.wanted()
		blocks.value = 2
		blocks.value_changed.emit(2.0)  # (a slider outside the tree says nothing by itself)
		Settings.set_value("graphics_quality", 5)
		Settings._cfg = null  # the game starts again
		_check(int(Settings.get_value("block_size")) == 2 and int(Settings.get_value("graphics_quality")) == 5 and bool(Settings.get_value("view3d")), "a choice is lost at the next start: %s" % [keys.map(func(k: String) -> Variant: return Settings.get_value(k))])
		_check(World3DView.wanted() == asked, "the 3D world comes or goes in the middle of a run")
	page.free()
	hud.free()
	for k: String in keys:
		if had.has(k):
			Settings.set_value(k, had[k])
		else:
			Settings.clear(k)
