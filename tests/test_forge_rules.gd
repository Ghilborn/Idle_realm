extends RefCounted
## Owner rules for blacksmiths (2026-12-07), checked on the layout of every size, door side and L shape:
## - every blacksmith gets a forge;
## - a forge faces only SW or SE (S or E);
## - a forge stands with its whole back against the wall, no gap (every cell behind it is wall);
## - a forge always has its anvil attached: in front of one end of its front row, the other front cell
##   left clear for the smith.
## Run from tests/run_tests.gd:
##   _run("forge rules: ...", preload("res://tests/test_forge_rules.gd").new(self).all)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


static func buildings() -> Array:
	var out: Array = []
	var id := 100
	for w in range(6, 13):
		for h in range(6, 13):
			for f in ["N", "E", "S", "W"]:
				var rect := Rect2i(10, 10, w, h)
				var door := Vector2i(10 + w / 2, 10 + h / 2)
				for st in [1, 2]:
					id += 1
					out.append({"id": id, "sid": 1, "type": "blacksmith", "rect": rect, "door": door, "facing": f, "stories": st})
				# L shapes: a 3x3 notch cut from each corner (the door side keeps its middle).
				if w < 8 or h < 8:
					continue
				for corner in 4:
					var nx := 10 if corner % 2 == 0 else 10 + w - 3
					var ny := 10 if corner < 2 else 10 + h - 3
					var notch := Rect2i(nx, ny, 3, 3)
					var parts: Array = []
					if corner < 2:
						parts = [Rect2i(10 + (3 if corner == 0 else 0), 10, w - 3, 3), Rect2i(10, 13, w, h - 3)]
					else:
						parts = [Rect2i(10, 10, w, h - 3), Rect2i(10 + (3 if corner == 2 else 0), 10 + h - 3, w - 3, 3)]
					id += 1
					out.append({"id": id, "sid": 1, "type": "blacksmith", "rect": rect, "door": door, "facing": f, "stories": 1,
						"parts": parts, "notches": [notch]})
	return out


## Every broken rule in layout `lay` of building b, as text ("" when all hold).
static func broken(b: Dictionary, lay: Dictionary) -> String:
	var forge := {}
	var anvil := {}
	var fl: Dictionary = lay["floors"][0]
	for p: Dictionary in fl["furniture"]:
		if String(p["tag"]) == "forge":
			forge = p
		elif String(p["tag"]) == "anvil":
			anvil = p
	if forge.is_empty():
		return "no forge"
	var f := String(forge["facing"])
	if not (f in ["S", "E"]):
		return "forge faces %s" % f
	var inside := {}
	for rm: Dictionary in fl["rooms"]:
		for c: Vector2i in rm["cells"]:
			inside[c] = true
	var fd: Vector2i = {"S": Vector2i(0, 1), "E": Vector2i(1, 0)}[f]
	var fr := Rect2i(forge["cell"], forge["size"])
	var fronts: Array = []
	for y in range(fr.position.y, fr.end.y):
		for x in range(fr.position.x, fr.end.x):
			var c := Vector2i(x, y)
			if not fr.has_point(c - fd) and inside.has(c - fd):
				return "gap behind the forge at %s" % (c - fd)
			if not fr.has_point(c + fd):
				fronts.append(c + fd)
	if anvil.is_empty():
		return "no anvil"
	var ac: Vector2i = anvil["cell"]
	fronts.sort()
	if fronts.size() < 2 or not (ac == fronts[0] or ac == fronts[fronts.size() - 1]):
		return "anvil at %s, not at a front corner of the forge %s" % [ac, fronts]
	var work: Vector2i = fronts[fronts.size() - 1] if ac == fronts[0] else fronts[0]
	if not inside.has(work):
		return "no cell for the smith"
	for p: Dictionary in fl["furniture"]:
		if bool(p.get("blocks", true)) and Rect2i(p["cell"], p["size"]).has_point(work):
			return "the smith's cell %s is taken by %s" % [work, p["tag"]]
	return ""


func all() -> void:
	var total := 0
	var bad := 0
	var sample := ""
	for b: Dictionary in buildings():
		for sd in 3:
			var lay: Dictionary = InteriorLayout.generate(b, 7 + sd)
			if bool(lay.get("empty", true)):
				continue
			total += 1
			var why := broken(b, lay)
			if why != "":
				bad += 1
				if sample.length() < 600:
					sample += "
    %s %s %s parts=%d: %s" % [b["rect"].size, b["facing"], b["stories"], (b.get("parts", []) as Array).size(), why]
	_check(total > 500, "forge rules: enough blacksmiths tried (%d)" % total)
	_check(bad == 0, "forge rules: every blacksmith has a forge facing SW/SE, its back on the wall, its anvil at a front corner (%d of %d break a rule)%s" % [bad, total, sample])
