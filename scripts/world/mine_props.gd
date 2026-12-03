class_name MineProps
extends RefCounted
## Mine props as 1/32-cube sprites (sheet assets/rendered/mine/mine_props.png + .json, made by
## tools/blender/mine_props_mockup.py psprites at art scale 2.0): wall torch, timber shoring, tunnel mouth, decline
## (each with a "_a" facing +y and a "_b" facing +x wall), stalagmite groups, minecart. Rails are not sprites:
## `plan_track` turns the level's track cells into one smooth curve whose pieces each cell draws (no gaps at turns).

const SHEET := "res://assets/rendered/mine/mine_props.png"
const INDEX := "res://assets/rendered/mine/mine_props.json"
const GAUGE := 0.1875      # half the rail gauge, in cells (6 cubes of 1/32)
const TIE_STEP := 0.2      # sleeper spacing along the track, in cells

static var _index: Dictionary = {}
static var _tex: Texture2D = null
static var _tried := false


static func ready() -> bool:
	if not _tried:
		_tried = true
		var f := FileAccess.open(INDEX, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary and ResourceLoader.exists(SHEET):
				_index = parsed
				_tex = load(SHEET) as Texture2D
	return _tex != null


## Sprite facing for a wall whose floor-side normal is `face` (the direction from the rock to the floor): "a" for +y, "b" for +x, "" for a wall seen from behind (a low rim: no prop there).
static func facing(face: Vector2i) -> String:
	if face == Vector2i(0, 1):
		return "a"
	if face == Vector2i(1, 0):
		return "b"
	return ""


## {tex, rect: Rect2 (art px), anchor: Vector2 (art px), scale: float (art px per world px)} or {}.
static func piece(name: String) -> Dictionary:
	if not ready() or not (_index["pieces"] as Dictionary).has(name):
		return {}
	var p: Array = _index["pieces"][name]
	return {"tex": _tex, "rect": Rect2(float(p[0]), float(p[1]), float(p[2]), float(p[3])), "anchor": Vector2(float(p[4]), float(p[5])), "scale": float(_index.get("scale", 2.0))}


## Flame point of a torch sprite, in world px from its origin (zero when none).
static func flame(name: String) -> Vector2:
	var fl: Dictionary = _index.get("flames", {})
	if not fl.has(name):
		return Vector2.ZERO
	var a: Array = fl[name]
	return Vector2(float(a[0]), float(a[1])) / float(_index.get("scale", 2.0))


## Stalagmite variant of a cell: 0-2 are groups (rare), 3-5 single spires and a pair (the common ones).
static func stalagmite_variant(cell: Vector2i) -> int:
	var r := posmod(hash([cell.x * 7 + 3, cell.y * 13 + 5]), 100)
	if r < 4:
		return 0
	if r < 8:
		return 1
	if r < 12:
		return 2
	return 3 + posmod(r, 3)


static func to_px(rel: Vector2) -> Vector2:
	return Vector2((rel.x - rel.y) * 32.0, (rel.x + rel.y) * 16.0)


## Smooth curve through the track cells: {cell: {"seg": PackedVector2Array (cell-relative, in cells), "ties": Array of [pos, tangent]}}.
## A moving average (radius 2) and three Chaikin passes round every turn to a radius of about 1.5 cells; the piece of each
## cell overlaps its neighbours by a point, so the rails run through without breaks.
static func plan_track(track: Array) -> Dictionary:
	var out := {}
	if track.size() < 2:
		return out
	var pts: Array[Vector2] = []
	for c: Vector2i in track:
		pts.append(Vector2(c))
	var avg: Array[Vector2] = []
	for i in pts.size():
		var r := mini(2, mini(i, pts.size() - 1 - i))
		var sum := Vector2.ZERO
		for k in range(-r, r + 1):
			sum += pts[i + k]
		avg.append(sum / float(2 * r + 1))
	pts = avg
	for _pass in 3:
		var nxt: Array[Vector2] = [pts[0]]
		for i in pts.size() - 1:
			nxt.append(pts[i] * 0.75 + pts[i + 1] * 0.25)
			nxt.append(pts[i] * 0.25 + pts[i + 1] * 0.75)
		nxt.append(pts[pts.size() - 1])
		pts = nxt
	var owner_cell: Array[Vector2i] = []
	for p in pts:
		owner_cell.append(Vector2i(roundi(p.x), roundi(p.y)))
	for i in pts.size():
		var c := owner_cell[i]
		if not out.has(c):
			out[c] = {"seg": PackedVector2Array(), "ties": []}
		var seg: PackedVector2Array = out[c]["seg"]
		if seg.is_empty() and i > 0:
			seg.append(pts[i - 1] - Vector2(c))
		seg.append(pts[i] - Vector2(c))
		if i + 1 < pts.size() and owner_cell[i + 1] != c:
			seg.append(pts[i + 1] - Vector2(c))
		out[c]["seg"] = seg
	var acc := 0.0
	var next_tie := TIE_STEP * 0.5
	for i in pts.size() - 1:
		var d := pts[i + 1] - pts[i]
		var seg_len := d.length()
		while seg_len > 0.0 and acc + seg_len >= next_tie:
			var p := pts[i] + d * ((next_tie - acc) / seg_len)
			var c := Vector2i(roundi(p.x), roundi(p.y))
			if out.has(c):
				(out[c]["ties"] as Array).append([p - Vector2(c), d / seg_len])
			next_tie += TIE_STEP
		acc += seg_len
	return out
