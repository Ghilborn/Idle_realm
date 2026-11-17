class_name AdventureLog
extends RefCounted
## Progress Quest-style narrated log of the hero's life. Lines come from data/log.json;
## lines tagged with one of the hero's traits are preferred, so a Lazy hero "takes a nap"
## where a Diligent one "allows exactly one short break".

signal entry_added(entry: Dictionary)

const DATA_PATH := "res://data/log.json"
const MAX_ENTRIES := 300

## {time: float (hero clock), text: String, event: String}, oldest first.
var entries: Array[Dictionary] = []

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


## Adds a line for `event`, filling {placeholders} from `params`. Returns the text.
func add(event: String, params: Dictionary, time: float, personality: Personality, rng: RandomNumberGenerator) -> String:
	var text := compose(event, params, personality, rng)
	if text == "":
		return ""
	var entry := {"time": time, "text": text, "event": event}
	if params.has("item_id"):
		entry["item_id"] = params["item_id"]  # (so the on-screen line can take the item's rarity colour)
	entries.append(entry)
	if entries.size() > MAX_ENTRIES:
		entries.pop_front()
	entry_added.emit(entry)
	return text


## Picks a line for an event, preferring ones tagged with the hero's traits.
static func compose(event: String, params: Dictionary, personality: Personality, rng: RandomNumberGenerator) -> String:
	var lines: Array = (data().get("events", {}) as Dictionary).get(event, [])
	if lines.is_empty():
		return ""
	var plain: Array[String] = []
	var flavoured: Array[String] = []
	for line in lines:
		if line is Dictionary:
			if personality != null and personality.has_trait(String(line.get("trait", ""))):
				flavoured.append(String(line["text"]))
		else:
			plain.append(String(line))
	var pool := plain
	if not flavoured.is_empty() and (plain.is_empty() or rng.randf() < float(data().get("trait_line_preference", 0.7))):
		pool = flavoured
	var text := pool[rng.randi_range(0, pool.size() - 1)]
	for k: String in params:
		text = text.replace("{%s}" % k, str(params[k]))
	return text


## "1h 05m" style timestamp for a hero-clock time.
static func stamp(time: float) -> String:
	var minutes := int(time / 60.0)
	if minutes < 60:
		return "%dm" % minutes
	return "%dh %02dm" % [minutes / 60, minutes % 60]
