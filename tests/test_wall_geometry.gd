extends SceneTree
## The DRAWN geometry of building walls, not the cell data (owner report 2026-11-30, Tavern: outside paving between the
## back wall and the room, floor outside the front wall's foot, a see-through slit at a corner). It reads the kit
## sprites' real alpha at the screen positions BuildingKit.assemble puts them at, and checks, in every view the game
## draws (full, inside with and without cut-away, occluded):
##   * foot: along every drawn wall edge the sprites reach the footprint boundary (the line the floor and the ground
##     stop at), so no floor shows outside the front and no outside ground shows inside at the back (the kit's wall
##     pieces are modelled from the plinth top up: without the plinth drawn under them they float);
##   * corners: at every outline vertex whose edges are all drawn, the wall column is closed from the plinth top up
##     (the kit's wall bodies stop short of the vertex, a post fills it: without posts there is a slit).
## Standalone: Godot --headless --path . --script res://tests/test_wall_geometry.gd [-- --seed=7 --verbose]
## tests/run_tests.gd runs check_walls() too.

const HALF_W := 32.0
const HALF_H := 16.0
const WALL_ROLES: Array[String] = ["wall", "door", "stub", "interior", "plinth", "post"]
const FOOT_TOLERANCE := 1.5  # map px above the boundary line a wall foot may stop at
const CORNER_DX: Array[float] = [-3.0, 0.0, 3.0]  # map px either side of a corner (the kit's wall ends stop 4.5 px short of it)
## Where two pieces of a straight run meet the bodies overlap by half a px at best (a piece's left end starts 4.5 px before its vertex,
## the next one's body ends 4.5 px before): look 1.5 px either side. (The slum set's boards_door / boards_window pieces start 2 px late:
## a 2 px slit at their seams; it needs a re-render of walls_slum, not a code change.)
const SEAM_DX: Array[float] = [-1.5, 0.0, 1.5]

static var _images := {}


func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var t0 := Time.get_ticks_msec()
	var fails := check_walls(WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")), OS.get_cmdline_user_args().has("--verbose"))
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("wall geometry: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


## One building per (type, door side, shape) of the city, in every view.
static func sample_buildings(gen: WorldGenerator) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var seen := {}
	for b: Dictionary in gen.town.buildings:
		if bool(b.get("plot", false)) or not bool(b.get("placeholder", false)):
			continue
		var door: Vector2i = b.get("door", Vector2i.ZERO)
		var front: Vector2i = b.get("door_front", door)
		var key := "%s %s %d" % [b.get("type", ""), front - door, BuildingShape.parts_of(b).size()]
		if not seen.has(key):
			seen[key] = true
			out.append(b)
	return out


static func check_walls(gen: WorldGenerator = null, verbose := false) -> Array[String]:
	var fails: Array[String] = []
	if gen == null:
		gen = WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	BuildingKit.reset()
	var list := sample_buildings(gen)
	if list.size() < 10:
		fails.append("only %d sample buildings" % list.size())
	var views: Array[Dictionary] = [
		{"mode": "full"},
		{"mode": "inside", "cut": func(_a: Vector2i, _d: Vector2i) -> bool: return true},
		{"mode": "inside", "cut": func(_a: Vector2i, _d: Vector2i) -> bool: return false},
		{"mode": "occluded"},
	]
	var samples := 0
	for b in list:
		for view in views:
			if fails.size() > 40:
				return fails
			samples += _check_view(b, view, fails)
	if verbose:
		print("wall geometry: %d buildings, %d samples" % [list.size(), samples])
	return fails


static func _check_view(b: Dictionary, view: Dictionary, fails: Array[String]) -> int:
	var tag := "%s #%d %s %s%s" % [b.get("type", "?"), int(b.get("sid", -1)), b["rect"], view["mode"], (" cut" if view.has("cut") and (view["cut"] as Callable).call(Vector2i.ZERO, Vector2i.ZERO) else "")]
	var parts := BuildingShape.parts_of(b)
	var pieces: Array[Dictionary] = []
	for p in BuildingKit.assemble(b, view):
		if WALL_ROLES.has(String(p["role"])):
			pieces.append(p)
	var edges: Array[Dictionary] = []
	edges.append_array(BuildingKit.near_edges(parts))
	if view["mode"] != "full":
		edges.append_array(BuildingKit.far_edges(parts))  # (a full view hides the back walls under the roof)
	var door: Vector2i = b.get("door", Vector2i(-999999, -999999))
	var out_dir: Vector2i = (b.get("door_front", door) as Vector2i) - door
	var n := 0
	# foot: the sprites come down to the footprint boundary along every edge
	for e in edges:
		if e["cell"] == door and e["dir"] == out_dir:
			continue  # (the doorway)
		for t in [-0.3, 0.0, 0.3]:
			var u: float = e["u"] + (t if String(e["f"]) == "L" else 0.0)
			var v: float = e["v"] + (t if String(e["f"]) == "R" else 0.0)
			n += 1
			if not _covered(pieces, (u - v) * HALF_W, (u + v) * HALF_H - FOOT_TOLERANCE):
				fails.append("%s: no wall at the foot of the %s edge of %s at (%.1f, %.1f): floor or ground shows through below the wall" % [tag, e["f"], e["cell"], u, v])
				break
	# corners and seams: closed from the plinth top up at every vertex whose edges are all drawn
	var ends := {}  # vertex -> the drawn edges there
	for e in edges:
		for w in _ends(e):
			(ends.get_or_add(w, []) as Array).append(e)
	var all_count := {}
	for e in BuildingKit.near_edges(parts) + BuildingKit.far_edges(parts):
		for w in _ends(e):
			all_count[w] = int(all_count.get(w, 0)) + 1
	var lk := BuildingKit.look(b)
	var pl := float(BuildingKit.wall_dims(lk)["pl"])
	var zs: Array[float] = [pl + 3.0, pl + 12.0, pl + 24.0]
	if view["mode"] != "full":  # (a cut-away stub is only 16 px of wall above the plinth)
		var sm: Dictionary = BuildingKit.sheet("walls_" + String(lk["wall_set"])).get("stub_plain_L", {})
		var top := float((sm["anchor"] as Array)[1]) / float(sm.get("scale", 1.0)) - HALF_H - 2.0
		zs = [pl + 3.0, minf(pl + 12.0, top)]
	for w: Vector2 in ends:
		var here: Array = ends[w]
		if here.size() != int(all_count[w]):
			continue
		var kind := "corner"
		if here.size() == 2 and String(here[0]["f"]) == String(here[1]["f"]) and here[0]["dir"] == here[1]["dir"]:
			kind = "seam"  # (two pieces of one straight run meet)
		var bad := false
		for z in zs:
			for dx in (SEAM_DX if kind == "seam" else CORNER_DX):
				n += 1
				if not bad and not _covered(pieces, (w.x - w.y) * HALF_W + dx, (w.x + w.y) * HALF_H - z):
					bad = true
					fails.append("%s: slit at the %s (%.1f, %.1f): nothing drawn %.0f px up, %+.0f px across" % [tag, kind, w.x, w.y, z, dx])
	return n


static func _ends(e: Dictionary) -> Array[Vector2]:
	var u: float = e["u"]
	var v: float = e["v"]
	if String(e["f"]) == "L":
		return [Vector2(u - 0.5, v), Vector2(u + 0.5, v)]
	return [Vector2(u, v - 0.5), Vector2(u, v + 0.5)]


## True when some piece has an opaque pixel at map point (x, y) (x, y relative to the ground origin).
static func _covered(pieces: Array[Dictionary], x: float, y: float) -> bool:
	for p in pieces:
		var m := BuildingKit.meta(p)
		if m.is_empty():
			continue
		var at := Vector2((float(p["u"]) - float(p["v"])) * HALF_W, (float(p["u"]) + float(p["v"])) * HALF_H - float(p["z"]))
		var d := BuildingKit.dest_rect(m, at)
		if not d.has_point(Vector2(x, y)):
			continue
		var img := _image(m)
		if img == null:
			continue
		var s := BuildingKit.src_rect(m)
		var k := s.size.x / d.size.x
		var px := int(s.position.x + (x - d.position.x) * k)
		var py := int(s.position.y + (y - d.position.y) * k)
		if px >= 0 and py >= 0 and px < img.get_width() and py < img.get_height() and img.get_pixel(px, py).a > 0.5:
			return true
	return false


static func _image(m: Dictionary) -> Image:
	var path := String(m.get("dir", BuildingKit.dir())) + String(m.get("page", ""))
	if not _images.has(path):
		_images[path] = Image.load_from_file(ProjectSettings.globalize_path(path)) if FileAccess.file_exists(path) else null
	return _images[path]
