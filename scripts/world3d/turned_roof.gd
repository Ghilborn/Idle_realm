extends "res://scripts/world3d/joined_roof.gd"
## Like JoinedRoof, for the styles that were approved before it (things.json "turned_roofs"): only a house with a small roof by itself is planned anew, all
## others stay as they are to the last piece. The covering stays too, also where the turned roof needs the shallow pitch, and a wing
## ends in a gable, not in a hip.

const JOINED := preload("res://scripts/world3d/joined_roof.gd")


static func make(parts: Array[Rect2i], type: String, seed_value: int, door_side: String, c: Dictionary = {}) -> RefCounted:
	var plain: RefCounted = PLAIN.make(parts, type, seed_value, door_side, c)
	if lone(plain).is_empty():
		return plain
	var p: RefCounted = JOINED.make(parts, type, seed_value, door_side, c.merged({"gabled": true}))
	if not lone(p).is_empty():
		return plain
	p.set_meta("cover_of", plain.sheet)
	return p
