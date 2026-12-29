extends RefCounted
## The doors of the pieces (docs/plans/world_rebuild/stages/stage_2.md, S2-30): every kind has a leaf that hangs right, a frame it fits and
## sensible numbers for the game.

const LOOK := preload("res://tools/world3d/pieces/doors_look.gd")
const LIST := "res://data/world3d/pieces/doors.json"
const KINDS := ["plank", "panelled", "iron", "barn", "grille", "curtain", "bar"]


func cases() -> Array:
	return [
		["world3d: every kind of door has its leaves, its frame and its numbers", _t_list],
		["world3d: a door leaf hangs on its hinge, is light to draw and is finished on both sides", _t_leaves],
		["world3d: a door fills its opening when closed and clears it when open", _t_opening],
	]


func _book() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(LIST))


func _t_list() -> String:
	var book := _book()
	for k: String in KINDS:
		if not book.has(k):
			return "no door called " + k
	for k: String in book:
		var d: Dictionary = book[k]
		for id: String in d.leaves + [d.frame] + ([d.drawn] if d.has("drawn") else []):
			if not ResourceLoader.exists(Pieces3D.file_of(id)):
				return "%s: no file for %s" % [k, id]
		if d.hinges.size() != d.leaves.size():
			return k + ": every leaf needs its hinge"
		if d.seconds < 0.2 or d.seconds > 2.0 or d.light < 0.0 or d.light > 1.0:
			return k + ": odd time or light"
		if d.moves == "swing" and (d.opens < 80 or d.opens > 110):
			return k + ": odd angle"
		if d.moves == "draw" and (d.opens <= 0.0 or d.opens > 0.4):
			return k + ": a drawn curtain should be a narrow bundle"
	return ""


func _t_leaves() -> String:
	var book := _book()
	for k: String in book:
		for n in book[k].leaves.size():
			var id: String = book[k].leaves[n]
			var mesh := Pieces3D.mesh_of(id)
			var tris := 0
			var faces := {1: 0.0, -1: 0.0}
			for s in mesh.get_surface_count():
				var a := mesh.surface_get_arrays(s)
				var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
				tris += ix.size() / 3
				for i in range(0, ix.size(), 3):
					var up := (v[ix[i + 2]] - v[ix[i]]).cross(v[ix[i + 1]] - v[ix[i]]) * 0.5
					faces[1 if up.z > 0.0 else -1] += absf(up.z)
			if tris > 700:
				return "%s has %d triangles" % [id, tris]
			var box := mesh.get_aabb()
			if box.size.z < 0.08:
				return "%s is only %.2f thick" % [id, box.size.z]
			var hinge := box.position.x if n == 0 else box.end.x
			if absf(hinge) > 0.03:
				return "%s: the hinge is %.2f off" % [id, hinge]
			if box.position.y < 0.0:
				return id + " drags on the floor"
			var whole := box.size.x * box.size.y
			var least := 0.35 if k == "grille" else 0.75
			if faces[1] < whole * least or faces[-1] < whole * least:
				return "%s is not finished on both sides (%.2f and %.2f of %.2f)" % [id, faces[1], faces[-1], whole]
	return ""


func _t_opening() -> String:
	var book := _book()
	for k: String in book:
		var d: Dictionary = book[k]
		var wide: float = d.opening[0]
		var shut := AABB()
		var free := [-wide * 0.5, wide * 0.5]
		for n in d.leaves.size():
			var box := Pieces3D.mesh_of(d.leaves[n]).get_aabb()
			var closed := LOOK.leaf_at(d, n, 0.0) * box
			shut = closed if n == 0 else shut.merge(closed)
			var open := LOOK.leaf_at(d, n, 1.0) * box
			if n == 0:
				free[0] = maxf(free[0], open.end.x)
			else:
				free[1] = minf(free[1], open.position.x)
			if d.moves == "swing" and absf(open.position.z) < absf(open.end.z):
				return k + " swings to the street, not into the room"
		var most := wide if d.moves == "swing" else wide * 1.4  # (a curtain hangs before its frame and covers it)
		var high: float = d.opening[1] if d.moves == "swing" else 9.0
		if shut.size.x < wide * 0.94 or shut.size.x > most + 0.001 or shut.end.y > high or shut.end.y < float(d.opening[1]) * 0.88:
			return "%s: closed it is %s in an opening of %s" % [k, shut.size, d.opening]
		if d.has("hole"):  # the wall runs into the frame: its hole is smaller than the frame and larger than the leaf
			var frame := Pieces3D.mesh_of(d.frame).get_aabb()
			if d.hole[0] < wide or d.hole[1] < d.opening[1] or frame.size.x < d.hole[0] + 0.1 or frame.end.y < d.hole[1] + 0.05:
				return "%s: a hole of %s does not suit its frame %s" % [k, d.hole, frame.size]
		if free[1] - free[0] < wide * 0.7:
			return "%s: open it leaves only %.2f of %.2f" % [k, free[1] - free[0], wide]
	return ""
