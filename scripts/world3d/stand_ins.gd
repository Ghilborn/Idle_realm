class_name StandIns
extends RefCounted
## What still stands in the 3D world for something that has no model of its own yet (S3-32): a plain block for a prop, the pier made of boards.
## `--standins=1` prints which of them are round the hero whenever that changes, so that stages 4 and 5 can see what is left.

const ROUND := 16.0  # cells: about what the screen shows

static var _all: Array = []  # [WeakRef of the node, what it stands for, its cell]
static var _said := ""
static var _on := -1


static func note(node: Node, what: String, cell: Vector2i) -> void:
	if wanted():
		_all.append([weakref(node), what, cell])


static func wanted() -> bool:
	if _on < 0:
		_on = int(OS.get_cmdline_user_args().has("--standins=1"))
	return _on == 1


## What it stands for -> how many of them are within ROUND of the hero.
static func round_(hero: Vector2i) -> Dictionary:
	_all = _all.filter(func(e: Array) -> bool: return (e[0] as WeakRef).get_ref() != null and not ((e[0] as WeakRef).get_ref() as Node).is_queued_for_deletion())
	var out := {}
	for e: Array in _all:
		if Vector2(e[2]).distance_to(Vector2(hero)) <= ROUND:
			out[e[1]] = int(out.get(e[1], 0)) + 1
	return out


static func tell(hero: Vector2i) -> void:
	if not wanted():
		return
	var now := round_(hero)
	var kinds := now.keys()
	kinds.sort()
	var words := ", ".join(kinds.map(func(k: String) -> String: return "%s x%d" % [k, now[k]]))
	if words != _said:
		_said = words
		print("STAND-INS round %s: %s" % [hero, words if words != "" else "none"])


## Tests.
static func forget(on := -1) -> void:
	_all = []
	_said = ""
	_on = on
