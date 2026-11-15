class_name Settings
extends RefCounted
## Player settings that aren't part of a character (user://settings.cfg).

const PATH := "user://settings.cfg"
const DEFAULTS := {"see_through": true}

static var _cfg: ConfigFile


static func _load() -> ConfigFile:
	if _cfg == null:
		_cfg = ConfigFile.new()
		_cfg.load(PATH)  # missing file = defaults
	return _cfg


static func get_value(key: String) -> Variant:
	return _load().get_value("game", key, DEFAULTS.get(key))


static func set_value(key: String, value: Variant) -> void:
	_load().set_value("game", key, value)
	_cfg.save(PATH)
