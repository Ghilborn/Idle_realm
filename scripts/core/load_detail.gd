class_name LoadDetail
extends RefCounted
## What the loading screen is doing right now, down to the file or the piece of work ("data/fishing.json",
## "World: rivers and lakes"). Anything, on any thread, calls `note`; the loading screen shows `text` under its
## step and says how long it has stayed on one thing, so a hang is seen at once (and says where).
## Only counts while the loading screen is up (`enabled`), so play pays nothing.

static var enabled := false
static var _mutex := Mutex.new()
static var _text := ""
static var _since := 0


static func note(text: String) -> void:
	if not enabled:
		return
	_mutex.lock()
	if text != _text:
		_text = text
		_since = Time.get_ticks_msec()
	_mutex.unlock()


static func text() -> String:
	_mutex.lock()
	var t := _text
	_mutex.unlock()
	return t


## Seconds since the note last changed.
static func quiet_seconds() -> float:
	_mutex.lock()
	var s := (Time.get_ticks_msec() - _since) / 1000.0
	_mutex.unlock()
	return s


static func clear() -> void:
	_mutex.lock()
	_text = ""
	_since = Time.get_ticks_msec()
	_mutex.unlock()
