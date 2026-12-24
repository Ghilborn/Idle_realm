class_name Quality3D
extends RefCounted
## The quality dial of the 3D world: six steps from data/world3d/quality.json (docs/plans/world_rebuild/GUIDE.md 8.5), the same
## numbers as Settings.quality_tier(). The stored light is the same on every step; the HUD is always at full sharpness.

const FILE := "res://data/world3d/quality.json"

static var step := -1
static var now := {}  # the values of the step, for grass, mist and water to read

static var _steps: Array = []


static func steps() -> Array:
	if _steps.is_empty():
		_steps = (JSON.parse_string(FileAccess.get_file_as_string(FILE)) as Dictionary).steps
	return _steps


## `root`: the window the world is drawn in. `clock` and `grid` may be null.
static func apply(to: int, root: Viewport, clock: SkyClock, grid: LightGrid) -> Dictionary:
	step = clampi(to, 0, steps().size() - 1)
	now = steps()[step]
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = now.scale
	root.msaa_3d = int(now.msaa) as Viewport.MSAA
	Engine.max_fps = int(now.fps)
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
