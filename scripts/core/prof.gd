class_name Prof
extends RefCounted
## Dev: named time spans of the current frame (tools/prof_frames.gd). Costs next to nothing when off.

static var on := false
static var _spans: Dictionary = {}


## Adds the time since `t0` (Time.get_ticks_usec()) to a span; returns the time now.
static func add(what: String, t0: int) -> int:
	var now := Time.get_ticks_usec()
	if on:
		_spans[what] = float(_spans.get(what, 0.0)) + (now - t0) / 1000.0
	return now


static func take() -> Dictionary:
	on = true
	var out := _spans
	_spans = {}
	return out
