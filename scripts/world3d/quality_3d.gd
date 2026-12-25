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


## The engine's own brake for so many pictures a second: a little above them, so that only the screen (on Android with Swappy) keeps
## the beat. With both at 60 two clocks that are never quite equal hold the same frame: it wakes too late for the screen again and again.
static func pace(fps: int) -> int:
	return ceili(fps * 1.06) if fps > 0 else 0


## `root`: the window the world is drawn in. `clock` and `grid` may be null.
static func apply(to: int, root: Viewport, clock: SkyClock, grid: LightGrid) -> Dictionary:
	step = clampi(to, 0, steps().size() - 1)
	now = steps()[step]
	root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	root.scaling_3d_scale = now.scale
	root.msaa_3d = int(now.msaa) as Viewport.MSAA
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
