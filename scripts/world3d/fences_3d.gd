class_name Fences3D
## The owner's fences laid along rows of cells (2026-12-26: "use my Google colab fences instead of these wood and iron fence"): each straight row
## gets whole panels from post to post, drawn out a little so that they come out even. A gap of `gate` cells in a row gets the gate.

const WOOD := {"panel": "st_fence_wood", "pitch": 1.45, "gate": "st_fence_wood_gate", "gap": 1}
const IRON := {"panel": "st_fence_iron", "pitch": 1.93, "gate": "st_fence_iron_open", "gap": 3}


## {cell: [[piece, x, z, turn, size, up, stretch], ...]}: what each cell of the fence carries, as a line of things.json. only: the one cell that is a gate.
static func plan(cells: Dictionary, kind: Dictionary, only := Vector2i.MAX) -> Dictionary:
	var out := {}
	for c: Vector2i in cells:
		out[c] = []
	for way: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
		var turn := 0.0 if way == Vector2i.RIGHT else -90.0
		for c: Vector2i in cells:
			if cells.has(c - way):
				continue
			var n := 1
			while cells.has(c + way * n):
				n += 1
			if n > 1:
				var count := maxi(1, roundi((n - 1) / float(kind.pitch)))
				var long := (n - 1.0) / count
				for i in count:
					var at := (i + 0.5) * long
					var own := mini(roundi(at), n - 1)
					var off := Vector2(way) * (at - own)
					out[c + way * own].append([kind.panel, off.x, off.y, turn, 1.0, 0.0, long / float(kind.pitch)])
			var last := c + way * (n - 1)
			var gap: int = kind.gap
			if (only == Vector2i.MAX or only == last + way) and cells.has(last + way * (gap + 1)) and (n > 1 or cells.has(last + way * (gap + 2))):
				var off := Vector2(way) * (gap + 1) * 0.5
				out[last].append([kind.gate, off.x, off.y, turn, 1.0])
	return out


## Writes the plan into the props of a place that has an iron fence (Pois).
static func iron(props: Array) -> void:
	var cells := {}
	for pr: Dictionary in props:
		if pr["kind"] == "fence":
			cells[pr["cell"]] = true
	var all := plan(cells, IRON)
	for pr: Dictionary in props:
		if pr["kind"] == "fence":
			pr["pieces"] = all[pr["cell"]]
