class_name DoorNode
extends Node2D
## A door of a settlement building (roadmap 14.4): one per entry in the ground floor's doors[]
## of the building's InteriorLayout, a child of the Building (Y-sorted with the walkers). It
## swings open while someone passes (DoorState, driven by step(delta) from the walkers'
## cells in Interiors.occupied) and the street door of a shop or home is locked at night.
## Drawn as a plain wooden leaf on the cell edge, hinged at one side, swinging inward; until the
## art kit (14.11) it is a placeholder like the building boxes.

const HALF_W := 32.0
const HALF_H := 16.0
const LEAF := 0.68  # leaf width, in cells
const WOOD := Color("6b4a2c")
const WOOD_DARK := Color("4a3220")
const IRON := Color("2b2b30")

var door: Dictionary  # {id, cell, to, dir, between, kind} (InteriorLayout)
var state := DoorState.new()
var holder: Building
var _gen: WorldGenerator
var _origin := Vector2.ZERO  # world-local position of map cell (0, 0)
var _lift := 0.0
var _a := Vector2i.ZERO  # the inner cell of the edge the leaf sits on
var _b := Vector2i.ZERO  # the outer cell (the street, or the room it opens from)
var _shown_h := -1.0


func setup(world: WorldMap, building: Building, d: Dictionary) -> void:
	door = d
	holder = building
	_gen = world.generator
	_origin = world.map_to_local(Vector2i.ZERO)
	_lift = Heights.level_px() * int(building.info.get("level", 0))
	name = "Door%d" % int(d["id"])
	if is_street():
		_a = d["cell"]
		_b = building.info.get("door_front", (d["cell"] as Vector2i) * 2 - (d["to"] as Vector2i))
	else:
		_a = d["to"]  # it swings into the room it opens to
		_b = d["cell"]
	var rect: Rect2i = building.info["rect"]
	var anchor := rect.end - Vector2i.ONE
	if is_street():
		var out := _b - _a
		# A door in a front wall draws over the front part (which sorts at the anchor), one in a
		# back wall over the back part.
		var at := anchor if (out.x > 0 or out.y > 0) else rect.position
		position = world.map_to_local(at) - building.position
	else:
		var lo := _a if (_a.x + _a.y) < (_b.x + _b.y) else _b
		position = world.map_to_local(lo) - building.position + Vector2(0, HALF_H * 0.5)
	set_process(true)


func is_street() -> bool:
	return String(door.get("kind", "")) == "street"


var _owed := 0.0  # seconds
var _wait := int(get_instance_id() % 8)  # frames


## A door out of the picture looks every eighth frame whether somebody passes (a town has a hundred).
func _process(delta: float) -> void:
	_owed += delta
	if _wait > 0 and Npc.use_view:
		_wait -= 1
		return
	if Npc.use_view and not Npc.on_screen_at(holder.position + position):
		_wait = 7
	step(_owed)
	_owed = 0.0


## Opens for anyone passing, shuts behind them, locks at night (street doors of shops and homes).
func step(delta: float) -> void:
	if _gen == null:
		return
	var ins := _gen.interiors
	var occ := ins.occupied
	var cell: Vector2i = door["cell"]
	var to: Vector2i = door["to"]
	var inner := occ.has(cell) or occ.has(to)
	var someone := inner or (is_street() and occ.has(_b))
	var lock := is_street() and holder != null and ins.is_locked(holder.info)
	if lock and (ins.keyed.has(cell) or ins.keyed.has(to) or ins.keyed.has(_b)):
		inner = true  # townsfolk have keys: it opens for them from either side
	var h := holder.door_leaf_height(self) if holder != null else 0.0
	if state.update(delta, someone, inner, lock) or h != _shown_h:
		_shown_h = h
		queue_redraw()


func _p(u: float, v: float, z: float) -> Vector2:
	return _origin + Vector2((u - v) * HALF_W, (u + v) * HALF_H - z - _lift) - (holder.position + position)


func _draw() -> void:
	if holder == null:
		return
	var h := holder.door_leaf_height(self)
	if h <= 0.0:
		return
	var mid := (Vector2(_a) + Vector2(_b)) * 0.5
	var d := _b - _a
	var along := Vector2(absf(d.y), absf(d.x))
	var inward := Vector2(-d)
	var t := state.open * 1.6  # radians of swing
	var hinge := mid - along * (LEAF * 0.5)
	var tip := hinge + along * (LEAF * cos(t)) + inward * (LEAF * sin(t))
	var pts := PackedVector2Array([_p(hinge.x, hinge.y, 0.0), _p(tip.x, tip.y, 0.0), _p(tip.x, tip.y, h), _p(hinge.x, hinge.y, h)])
	var fill := WOOD.lerp(WOOD_DARK, 0.35 * state.open) if not state.locked else WOOD_DARK
	draw_colored_polygon(pts, fill)
	draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), Color(0, 0, 0, 0.45), 1.0)
	if state.locked and state.is_shut():
		# An iron bar across the leaf and a lock.
		var z := h * 0.5
		draw_line(_p(hinge.x, hinge.y, z), _p(tip.x, tip.y, z), IRON, 3.0)
		var c := (hinge + tip) * 0.5
		draw_circle(_p(c.x, c.y, z), 3.0, Color("b08a3a"))
