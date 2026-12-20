class_name WallBlock
extends Node2D
## One piece of a settlement's fortifications: a stretch of wall one cell long, a tower, a
## gatehouse tower or a water gate. Sits on its front-most cell (Y-sorted with everyone else),
## lifted by its ground's level.
##
## Roadmap 14.11: drawn with the modular kit's fort sheet (assets/rendered/buildings/fort.*): a
## wall cell is a run piece along x (L) or y (R), or a corner piece where the run turns, with the
## outer face (arrow loops) or the inner face (wall walk) toward the viewer; towers stack base,
## mid and top storeys (2x2 town / 3x3 castle pieces, by size), gatehouses one storey more. The
## streamer adds what the piece needs to know of its neighbours (kit_info). Water gates, and
## anything whose pieces are missing, stay the old flat placeholder block.

const HEIGHTS := {"wall": 72.0, "tower": 112.0, "gatehouse": 124.0, "water_gate": 56.0}
const CASTLE_EXTRA := 16.0
const TOWN_STONE := Color(0.52, 0.52, 0.54)
const CASTLE_STONE := Color(0.46, 0.44, 0.5)
const STOREY := 84.0
const NB_PX := 1  # neighbour bits: +x, -x, +y, -y
const NB_NX := 2
const NB_PY := 4
const NB_NY := 8

var piece: Dictionary
var _u0: float
var _u1: float
var _v0: float
var _v1: float
var _h: float
var _lift: float
var _kit: Array[Dictionary] = []  # kit pieces to draw ([] = the placeholder block)


## Is this world cell wall, tower, gate or water gate in the settlement's layout? (Not `town.kind_at`:
## that is the town's own, coarser Kind enum, where walls, towers and gates share or lose their kinds.)
static func is_wall_cell(town: SettlementTown, cell: Vector2i) -> bool:
	var lay := town.layout
	var lc := cell - town.origin
	if lay == null or not lay.has(lc):
		return false
	var K := SettlementLayout.Kind
	var k := int(lay.kind[lay.idx(lc)])
	return k == K.WALL or k == K.TOWER or k == K.GATE or k == K.WATER_GATE


## What a wall piece needs to know to pick its kit art: "nb" (which neighbours are wall, tower,
## gate or water-gate cells) and "out_l" / "out_r" (its +y / +x side is outside the town wall).
static func kit_info(town: SettlementTown, p: Dictionary) -> Dictionary:
	var c: Vector2i = (p["rect"] as Rect2i).position
	var nb := 0
	var bits := [[Vector2i(1, 0), NB_PX], [Vector2i(-1, 0), NB_NX], [Vector2i(0, 1), NB_PY], [Vector2i(0, -1), NB_NY]]
	for e: Array in bits:
		if is_wall_cell(town, c + (e[0] as Vector2i)):
			nb |= int(e[1])
	return {"nb": nb, "out_l": not town.inside_walls(c + Vector2i(0, 1)), "out_r": not town.inside_walls(c + Vector2i(1, 0))}


## The kit pieces of a wall piece (`p` with kit_info merged in): [{sheet, id, u, v, z}] with u, v
## relative to the piece's front-most cell; [] when it has no kit art (water gates).
static func kit_pieces(p: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var kind := String(p.get("kind", "wall"))
	var owner := "castle" if String(p.get("owner", "")) == "castle" else "town"
	var rect: Rect2i = p["rect"]
	if kind == "wall":
		var nb := int(p.get("nb", 0))
		var along_x := nb & (NB_PX | NB_NX) != 0
		var along_y := nb & (NB_PY | NB_NY) != 0
		var id := ""
		if along_x and along_y:
			id = "%s_wall_corner" % owner
		else:
			var f := "R" if along_y else "L"
			var outer := owner == "castle" or bool(p.get("out_r" if f == "R" else "out_l", true))
			var c := rect.position
			var loop := outer and posmod(c.x + c.y, 3) == 0
			id = "%s_wall_%s_%s_%s" % [owner, "outer" if outer else "inner", "loop" if loop else "plain", f]
		out.append({"sheet": BuildingKit.fort_sheet(), "id": id, "u": 0.0, "v": 0.0, "z": 0.0})
	elif kind == "tower" or kind == "gatehouse":
		var n := mini(rect.size.x, rect.size.y)
		var set_name := "castle" if n >= 3 else "town"
		var cfg: Dictionary = BuildingKit.cfg().get("walls", {})
		var storeys := int(cfg.get("gatehouse_storeys" if kind == "gatehouse" else "tower_storeys", 3))
		var cu := -(rect.size.x - 1) * 0.5
		var cv := -(rect.size.y - 1) * 0.5
		for st in storeys:
			var part := "base" if st == 0 else ("top" if st == storeys - 1 else "mid")
			out.append({"sheet": BuildingKit.fort_sheet(), "id": "%s_tower_%s" % [set_name, part], "u": cu, "v": cv, "z": st * STOREY})
	return out


func setup(world: WorldMap, the_piece: Dictionary) -> void:
	piece = the_piece
	var rect: Rect2i = piece["rect"]
	position = world.map_to_local(rect.end - Vector2i.ONE)
	material = WorldMap.see_through
	var inset := 0.02
	_u0 = -(rect.size.x - 1) - 0.5 + inset
	_u1 = 0.5 - inset
	_v0 = -(rect.size.y - 1) - 0.5 + inset
	_v1 = 0.5 - inset
	var kind := String(piece.get("kind", "wall"))
	_h = float(HEIGHTS.get(kind, 72.0)) + (CASTLE_EXTRA if String(piece.get("owner", "")) == "castle" else 0.0)
	_lift = Heights.level_px() * int(piece.get("level", 0))
	name = "Wall_%s_%d_%d" % [kind, rect.position.x, rect.position.y]
	_kit = kit_pieces(piece)
	for k in _kit:
		var m := BuildingKit.meta(k)
		if m.is_empty() or BuildingKit.page(m) == null:
			_kit.clear()
			break
	queue_redraw()


func _p(u: float, v: float, z: float) -> Vector2:
	return Vector2((u - v) * 32.0, (u + v) * 16.0 - z - _lift)


func _draw() -> void:
	if not _kit.is_empty():
		for k in _kit:
			var m := BuildingKit.meta(k)
			var at := _p(float(k["u"]), float(k["v"]), float(k["z"])).round()
			draw_texture_rect_region(BuildingKit.page(m), BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m))
		return
	var stone := CASTLE_STONE if String(piece.get("owner", "")) == "castle" else TOWN_STONE
	var lit := stone
	var shade := stone.darkened(0.32)
	var top := stone.lightened(0.12)
	var h := _h
	draw_colored_polygon(PackedVector2Array([_p(_u0, _v1, 0), _p(_u1, _v1, 0), _p(_u1, _v1, h), _p(_u0, _v1, h)]), lit)
	draw_colored_polygon(PackedVector2Array([_p(_u1, _v1, 0), _p(_u1, _v0, 0), _p(_u1, _v0, h), _p(_u1, _v1, h)]), shade)
	var lid := PackedVector2Array([_p(_u0, _v0, h), _p(_u1, _v0, h), _p(_u1, _v1, h), _p(_u0, _v1, h)])
	draw_colored_polygon(lid, top)
	var outline := lid.duplicate()
	outline.append(lid[0])
	draw_polyline(outline, Color(0, 0, 0, 0.3), 1.0)
	draw_line(_p(_u1, _v1, 0), _p(_u1, _v1, h), Color(0, 0, 0, 0.25), 1.0)
	if String(piece.get("kind", "")) == "water_gate":
		# The arch the water runs under: a dark opening along the foot.
		draw_colored_polygon(PackedVector2Array([_p(_u0 + 0.2, _v1, 0), _p(_u1 - 0.2, _v1, 0), _p(_u1 - 0.2, _v1, 30), _p(_u0 + 0.2, _v1, 30)]), Color(0.08, 0.1, 0.14, 0.85))
