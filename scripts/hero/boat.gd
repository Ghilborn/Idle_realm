class_name Boat
extends Node2D
## The sailboat the hero sails in (Sailing): the harbour sheet's cog (cog_u / cog_v: 3 x 8 cells, mast and full sails), a
## Y-sorted child of WorldMap that follows the hero and bobs on the water like the moored ones (DockView). `position`
## is the hull's centre on the water. The art has one bow per axis (u: down-right, v: down-left), so a leg heading the
## other way sails stern first. While it moves, foam spreads from its leading end and along its sides (a wake).

const SHEET := "harbour"
const KIND := "cog"

var bob := 0.0:
	set(v):
		if v != bob:
			bob = v
			queue_redraw()
var axis := "u"
var wake_on := false  # (true while under way: Sailing sets it)
var _world: WorldMap
var _foam: Array[Dictionary] = []  # {p: Vector2 (px from the centre), age: float, size: float}
var _acc := 0.0
var _rng := RandomNumberGenerator.new()


func setup(world: WorldMap, the_axis: String, at: Vector2) -> void:
	_world = world
	axis = the_axis
	position = at
	name = "SailBoat"
	_rng.seed = 7
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## Turns the hull to lie along the way it sails (u = along the map's x axis, v = along y).
func face(dir_px: Vector2) -> void:
	var a := axis_for(dir_px, axis)
	if a != axis:
		axis = a
		queue_redraw()


## The hull axis after a step of `dir_px` (a straight horizontal or vertical step keeps the hull as it lies).
static func axis_for(dir_px: Vector2, current: String) -> String:
	if absf(dir_px.x) < 0.01 or absf(dir_px.y) < 0.01:
		return current
	return "u" if dir_px.x * dir_px.y > 0.0 else "v"


## Unit px vector along the hull toward its bow (u: down-right, v: down-left).
static func bow_dir(the_axis: String) -> Vector2:
	return Vector2(2.0, 1.0).normalized() if the_axis == "u" else Vector2(-2.0, 1.0).normalized()


## The wake: foam is born at the end of the hull the boat is heading for and drifts off, spreading and fading.
## `heading` is the direction of travel in px (zero when still: the foam just dies away).
func step_fx(delta: float, heading: Vector2) -> void:
	var cfg: Dictionary = Sailing.data().get("wake", {})
	var life := float(cfg.get("life", 1.6))
	var i := 0
	while i < _foam.size():
		_foam[i]["age"] = float(_foam[i]["age"]) + delta
		if float(_foam[i]["age"]) >= life:
			_foam.remove_at(i)
		else:
			i += 1
	if wake_on and heading.length() > 0.01:
		_acc += delta * float(cfg.get("rate", 14.0))
		var along := bow_dir(axis)
		if along.dot(heading) < 0.0:
			along = -along
		var side := Vector2(-along.y, along.x)
		while _acc >= 1.0:
			_acc -= 1.0
			var s := _rng.randf_range(-1.0, 1.0)
			var lead: float = float(cfg.get("bow_px", 96.0)) * _rng.randf_range(0.55, 1.0)
			_foam.append({"p": along * lead + side * s * 18.0 + Vector2(0.0, 4.0), "age": 0.0, "size": float(cfg.get("size_px", 7.0)) * _rng.randf_range(0.7, 1.2), "v": side * s * 7.0 - heading.normalized() * 4.0})
	if not _foam.is_empty() or wake_on:
		queue_redraw()


func foam_count() -> int:
	return _foam.size()


func _draw() -> void:
	var life := float(Sailing.data().get("wake", {}).get("life", 1.6))
	for f in _foam:  # (under the hull, on the water)
		var k := float(f["age"]) / life
		var p: Vector2 = (f["p"] as Vector2) + (f["v"] as Vector2) * float(f["age"]) + Vector2(0.0, bob)
		var r := float(f["size"]) * (0.6 + k)
		var col := Color(1.0, 1.0, 1.0, 0.55 * (1.0 - k))
		var pts := PackedVector2Array()
		for a in 10:
			var ang := TAU * float(a) / 10.0
			pts.append(p + Vector2(cos(ang) * r, sin(ang) * r * 0.5))
		draw_colored_polygon(pts, col)
	var id := "%s_%s" % [KIND, axis]
	if not BuildingKit.has_piece(SHEET, id):
		return
	var m: Dictionary = BuildingKit.sheet(SHEET).get(id, {})
	var tex := BuildingKit.page(m) if not m.is_empty() else null
	if tex == null:
		return
	var r2 := BuildingKit.dest_rect(m, Vector2.ZERO)
	r2.position += Vector2(0.0, bob)
	draw_texture_rect_region(tex, r2, BuildingKit.src_rect(m))
