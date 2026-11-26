class_name Settings
extends RefCounted
## Player settings that aren't part of a character (user://settings.cfg).

const PATH := "user://settings.cfg"
const DEFAULTS := {"see_through": true, "dev_mode": false}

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
