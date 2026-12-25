class_name Settings
extends RefCounted
## Player settings that aren't part of a character (user://settings.cfg).

const PATH := "user://settings.cfg"
const DEFAULTS := {"see_through": true, "dev_mode": false, "graphics_quality": 2, "view3d": false, "block_size": 0}

## 6-tier 3D character graphics quality presets (Hero, NPCs, Enemies/Bosses).
const QUALITY_TIERS: Array[Dictionary] = [
	{"name": "Low", "res": 128, "msaa": 0, "normal_maps": false, "lod_bias": 4.0, "fps": 24},
	{"name": "Med-Low", "res": 160, "msaa": 0, "normal_maps": true, "lod_bias": 2.5, "fps": 30},
	{"name": "Med", "res": 190, "msaa": 1, "normal_maps": true, "lod_bias": 1.5, "fps": 30},
	{"name": "Med-High", "res": 256, "msaa": 2, "normal_maps": true, "lod_bias": 1.0, "fps": 60},
	{"name": "High", "res": 384, "msaa": 2, "normal_maps": true, "lod_bias": 0.5, "fps": 60},
	{"name": "Ultra", "res": 384, "msaa": 2, "normal_maps": true, "lod_bias": 0.3, "fps": 60},
]


static func quality_tier() -> int:
	return clampi(int(get_value("graphics_quality")), 0, QUALITY_TIERS.size() - 1)


static func quality_profile(tier: int = -1) -> Dictionary:
	var t := quality_tier() if tier < 0 else clampi(tier, 0, QUALITY_TIERS.size() - 1)
	return QUALITY_TIERS[t]

static var _cfg: ConfigFile


static func _load() -> ConfigFile:
	if _cfg == null:
		_cfg = ConfigFile.new()
		_cfg.load(PATH)  # missing file = defaults
	return _cfg


static func get_value(key: String) -> Variant:
	var cfg := _load()
	if not cfg.has_section_key("game", key):
		return DEFAULTS.get(key)
	return cfg.get_value("game", key)


## Has the player (or the first start) ever chosen this?
static func is_set(key: String) -> bool:
	return _load().has_section_key("game", key)


static func set_value(key: String, value: Variant) -> void:
	_load().set_value("game", key, value)
	_cfg.save(PATH)


static func clear(key: String) -> void:
	var cfg := _load()
	if cfg.has_section_key("game", key):
		cfg.erase_section_key("game", key)
		cfg.save(PATH)


## Bumped when the default camera zoom changes: a stored "zoom_level" saved under an older default
## is dropped once, then respected again (open cities: the default view is 1.4x further out).
const ZOOM_VERSION := 2


static func migrate_zoom() -> void:
	var cfg := _load()
	if migrate_zoom_in(cfg):
		cfg.save(PATH)


## The migration on any ConfigFile (tests): true when it changed something.
static func migrate_zoom_in(cfg: ConfigFile) -> bool:
	if int(cfg.get_value("game", "zoom_version", 0)) >= ZOOM_VERSION:
		return false
	if cfg.has_section_key("game", "zoom_level"):
		cfg.erase_section_key("game", "zoom_level")
	cfg.set_value("game", "zoom_version", ZOOM_VERSION)
	return true
