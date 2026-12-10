class_name GameData
extends RefCounted
## Loads balancing data from JSON files in res://data/.


## Returns the parsed JSON object at `path`, or an empty Dictionary (with an error) on failure.
static func load_json(path: String) -> Dictionary:
	LoadDetail.note("Reading " + path.trim_prefix("res://"))
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		push_error("GameData: cannot open %s (error %d)" % [path, FileAccess.get_open_error()])
		return {}
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("GameData: %s is not a JSON object" % path)
		return {}
	return parsed


## Reads `key` from `cfg` as a float, falling back to `default`.
static func num(cfg: Dictionary, key: String, default: float) -> float:
	return float(cfg.get(key, default))
