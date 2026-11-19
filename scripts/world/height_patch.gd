class_name HeightPatch
extends HeightProvider
## A height provider made of stamped cells: raised rectangles plus ramps and stairs. Used by
## the --demo=heights test patch and by the tests. Cells not stamped are level 0.

var _cells: Dictionary = {}  # Vector2i -> relief byte
var _bounds := Rect2i()


func relief_at(cell: Vector2i) -> int:
	return int(_cells.get(cell, 0))


func bounds() -> Rect2i:
	return _bounds


## Raises (or lowers) every cell of `rect` to `level`, without connectors.
func set_level(rect: Rect2i, level: int) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			_put(Vector2i(x, y), Heights.pack(level))


## Makes `cell` a ramp or stairs (Heights.Connector) joining it to its neighbour `dir`
## (index into Heights.DIRS), keeping the cell's level.
func set_connector(cell: Vector2i, kind: int, dir: int) -> void:
	_put(cell, Heights.pack(relief_at(cell) & 3, kind, dir))


func _put(cell: Vector2i, r: int) -> void:
	if r == 0:
		_cells.erase(cell)
	else:
		_cells[cell] = r
	var one := Rect2i(cell, Vector2i.ONE)
	_bounds = one if _bounds.size == Vector2i.ZERO else _bounds.merge(one)


## The --demo=heights patch with its top-left corner at `origin` (layout in data/heights.json
## "demo"): a level-1 terrace reached by a ramp from the ground, a level-2 plateau on it
## reached by stairs, and cliffs everywhere else. Returns the patch and its landmarks:
## {patch, foot (cliff foot), ramp_low, terrace, stairs_low, top (plateau middle), size}.
static func demo(origin: Vector2i) -> Dictionary:
	var cfg: Dictionary = Heights.data().get("demo", {})
	var p := HeightPatch.new()
	var t: Array = cfg.get("terrace", [1, 1, 12, 11])
	var terrace := Rect2i(origin + Vector2i(int(t[0]), int(t[1])), Vector2i(int(t[2]), int(t[3])))
	var q: Array = cfg.get("plateau", [5, 3, 6, 6])
	var plateau := Rect2i(origin + Vector2i(int(q[0]), int(q[1])), Vector2i(int(q[2]), int(q[3])))
	p.set_level(terrace, 1)
	p.set_level(plateau, 2)
	var ramp := _run(p, origin, cfg.get("ramp", {}), Heights.Connector.RAMP)
	var stairs := _run(p, origin, cfg.get("stairs", {}), Heights.Connector.STAIRS)
	var sz: Array = cfg.get("size", [16, 14])
	return {
		"patch": p,
		"origin": origin,
		"size": Vector2i(int(sz[0]), int(sz[1])),
		"terrace": terrace,
		"plateau": plateau,
		"ramp": ramp,
		"stairs": stairs,
		"ramp_low": ramp[0] - Heights.dir_of(p.relief_at(ramp[0])),  # the ground before the ramp
		"stairs_low": stairs[0] - Heights.dir_of(p.relief_at(stairs[0])),
		"top": plateau.position + plateau.size / 2,
		"terrace_spot": Vector2i(terrace.position.x + 1, terrace.end.y - 2),
		"foot": Vector2i(terrace.end.x, terrace.position.y + terrace.size.y / 2),  # level 0, at the terrace's +x cliff
	}


## Stamps a row of `width` connector cells starting at `from` (offset from origin), running
## across their direction. Returns the cells.
static func _run(p: HeightPatch, origin: Vector2i, spec: Dictionary, kind: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if spec.is_empty():
		return out
	var f: Array = spec.get("from", [0, 0])
	var dir := Heights.dir_from_key(String(spec.get("dir", "-y")))
	var along := Vector2i(1, 0) if Heights.DIRS[dir].x == 0 else Vector2i(0, 1)
	for i in int(spec.get("width", 1)):
		var c := origin + Vector2i(int(f[0]), int(f[1])) + along * i
		p.set_connector(c, kind, dir)
		out.append(c)
	return out
