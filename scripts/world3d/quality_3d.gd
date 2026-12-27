class_name Quality3D
extends RefCounted
## The quality dial of the 3D world: six steps from data/world3d/quality.json (docs/plans/world_rebuild/GUIDE.md 8.5), the same
## numbers as Settings.quality_tier(). The stored light is the same on every step; the HUD is always at full sharpness.

const FILE := "res://data/world3d/quality.json"

static var step := -1
static var now := {}  # the values of the step, for grass, mist and water to read

## The scale of the picture gives way when it is too slow (watch), nothing else does.
const SLOW := 0.8  # of the pictures a second it should have: less than this is slow
const SLOW_FOR := 20.0  # seconds
const GOOD := 0.97
const GOOD_FOR := 60.0  # seconds; twice as long each time that raising it was too much
const NOTCH := 0.05

static var _about := {}
static var _slow := 0.0
static var _good := 0.0
static var _good_for := GOOD_FOR
static var _raised := false
static var _span := 0.0
static var _pictures := 0


static func about() -> Dictionary:
	if _about.is_empty():
		_about = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _about


static func steps() -> Array:
	return about().steps


# --- the block size ---------------------------------------------------------------------------------------------------

## The stops of the block size slider in units; the first is 0 = smooth.
static func blocks() -> Array:
	return about().blocks


## Draws buildings, ground, plants and things in blocks of this stop (people and animals stay smooth). `--voxel=0.0625` goes before it.
static func set_blocks(stop: int) -> void:
	var size := float(blocks()[clampi(stop, 0, blocks().size() - 1)])
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--voxel="):
			size = float(a.get_slice("=", 1))
	RenderingServer.global_shader_parameter_set("w3_voxel", size)


# --- the first start --------------------------------------------------------------------------------------------------

## The step to begin with on a machine nobody has chosen one for: by its graphics chip and its memory in megabytes (0 = unknown).
static func guess(chip: String, memory: int) -> int:
	var out := 2
	for c: Array in about().chips:
		if chip.containsn(c[0]):
			out = int(c[1])
			break
	if memory > 0 and memory < 3500:
		return 0
	return mini(out, 1) if memory > 0 and memory < 5500 else out


## The step after trying `tried` on the loading screen, where the chip took `took` milliseconds a picture (0 = it cannot tell): the
## highest that leaves a quarter of the time free, at most one above the guess.
static func settle(tried: int, took: float) -> int:
	if took <= 0.0:
		return tried
	for s in range(mini(tried + 1, steps().size() - 1), 0, -1):
		if took * float(steps()[s].cost) / float(steps()[tried].cost) <= 750.0 / float(steps()[s].fps):
			return s
	return 0


# --- when it is too slow ----------------------------------------------------------------------------------------------

## Every frame, with the seconds it took: too slow for SLOW_FOR seconds lowers the picture's scale a notch, at most to the step's
## `least`; a good while of room raises it again.
static func watch(delta: float, root: Viewport) -> void:
	if now.is_empty() or delta > 0.5:  # (a jump, a loading screen, back from the background)
		_span = 0.0
		_pictures = 0
		return
	_span += delta
	_pictures += 1
	if _span < 1.0:
		return
	var share := _pictures / _span / float(now.fps)
	_slow = _slow + _span if share < SLOW else 0.0
	_good = _good + _span if share >= GOOD else 0.0
	_span = 0.0
	_pictures = 0
	var least := float(now.least)
	if _slow >= SLOW_FOR:
		_slow = 0.0
		if root.scaling_3d_scale > least + 0.001:
			if _raised:
				_raised = false
				_good_for = minf(_good_for * 2.0, 960.0)
			root.scaling_3d_scale = maxf(root.scaling_3d_scale - NOTCH, least)
	elif _good >= _good_for:
		_good = 0.0
		if root.scaling_3d_scale < float(now.scale) - 0.001:
			root.scaling_3d_scale = minf(root.scaling_3d_scale + NOTCH, float(now.scale))
			_raised = true


## The engine's own brake for so many pictures a second: a little above them, so that only the screen (on Android with Swappy) keeps
## the beat. With both at 60 two clocks that are never quite equal hold the same frame: it wakes too late for the screen again and again.
static func pace(fps: int) -> int:
	return ceili(fps * 1.06) if fps > 0 else 0


## How many samples a pixel really has with this Viewport.MSAA: some chips know 4 but not 2, and Godot then goes on with 1.
static func samples(msaa: int, chip: String) -> float:
	if msaa == Viewport.MSAA_2X and (about().no_pairs as Array).any(func(c: String) -> bool: return chip.containsn(c)):
		return 1.0
	return float(1 << msaa)


## `root`: the window the world is drawn in. `clock` and `grid` may be null.
static func apply(to: int, root: Viewport, clock: SkyClock, grid: LightGrid) -> Dictionary:
	step = clampi(to, 0, steps().size() - 1)
	now = steps()[step]
	_slow = 0.0
	_good = 0.0
	_good_for = GOOD_FOR
	_raised = false
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = now.scale
	root.msaa_3d = int(now.msaa) as Viewport.MSAA
	RenderingServer.global_shader_parameter_set("w3_samples", samples(int(now.msaa), RenderingServer.get_video_adapter_name()))
	root.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA if int(now.smooth) > 0 else Viewport.SCREEN_SPACE_AA_DISABLED
	Engine.max_fps = pace(int(now.fps))
	var map := int(now.sun_map)
	if map > 0:
		RenderingServer.directional_shadow_atlas_set_size(map, true)
		RenderingServer.directional_soft_shadow_filter_set_quality(int(now.sun_soft) as RenderingServer.ShadowQuality)
	if clock != null:
		clock.live_sun = map > 0
		if clock.sun != null:
			clock.sun.shadow_enabled = map > 0
	if grid != null:
		grid.rate = float(now.grid_rate)
		grid.resize(int(now.grid))
	return now
