class_name ForageView
extends Node2D
## Placeholder pictures of the wild plants (Foraging) round the hero: small flat shapes drawn from each plant's
## `art` block in data/foraging.json (shape, colour, dot colour). All plant drawing is in this one class, so the final
## art (docs/plans/foraging_art.md) replaces `_draw_plant` only. Plants lie on the ground under the walkers (z -1);
## a spot just picked is not drawn until it regrows.

const SCAN_RADIUS := 20  # cells round the hero kept (the screen shows about 10 each way)
const REFRESH_STEP := 4  # re-scan when the hero has moved this far from the last centre

var _world: WorldMap
var _center := Vector2i(1 << 29, 0)
var _spots: Array[Dictionary] = []  # [{cell, id}]
var _timer := 0.0
## Headless runs (tests) draw nothing and scan nothing unless a test turns this on.
var active := DisplayServer.get_name() != "headless"


func setup(world: WorldMap) -> void:
	_world = world
	name = "ForageView"
	z_index = -1
	y_sort_enabled = false
	set_process(active)


## Called when the hero moves: re-scan for plants when the centre has drifted.
func refresh(cell: Vector2i) -> void:
	if not active:
		return
	if maxi(absi(cell.x - _center.x), absi(cell.y - _center.y)) < REFRESH_STEP:
		return
	rescan(cell)


func rescan(cell: Vector2i) -> void:
	_center = cell
	_spots.clear()
	var gen := _world.generator
	for dy in range(-SCAN_RADIUS, SCAN_RADIUS + 1):
		for dx in range(-SCAN_RADIUS, SCAN_RADIUS + 1):
			var c := cell + Vector2i(dx, dy)
			var id := Foraging.plant_at(gen, c)
			if id != "":
				_spots.append({"cell": c, "id": id})
	queue_redraw()


## The spots that have something to pick now (tests, diagnostics).
func visible_spots() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for s in _spots:
		if _world.resources.available(s["cell"], _world.resources.last_now):
			out.append(s)
	return out


func _process(delta: float) -> void:
	_timer += delta
	if _timer >= 1.0:
		_timer = 0.0
		queue_redraw()  # (something picked, something regrown)


func _draw() -> void:
	if _world == null:
		return
	for s in visible_spots():
		var def := Foraging.plant_def(String(s["id"]))
		var art: Dictionary = def.get("art", {})
		_draw_plant(_world.map_to_local(s["cell"]), String(art.get("shape", "bush")),
			Color(String(art.get("color", "#4f8a3a"))), Color(String(art.get("dot", "#d6283c"))))


## One plant, feet at `p`. The shapes: bush, cap (mushroom), clump (herb), tuft (grass-like root), pad (cactus), palm.
func _draw_plant(p: Vector2, shape: String, color: Color, dot: Color) -> void:
	match shape:
		"cap":
			draw_rect(Rect2(p + Vector2(-1.5, -6), Vector2(3, 6)), Color(0.93, 0.9, 0.8))
			_ellipse(p + Vector2(0, -7), 6.0, 4.0, color)
			draw_circle(p + Vector2(-2, -8), 1.2, dot)
			draw_circle(p + Vector2(2, -7), 1.0, dot)
		"clump":
			for i in 5:
				var a := -0.9 + 0.45 * float(i)
				draw_line(p, p + Vector2(sin(a) * 8.0, -9.0 - cos(a) * 3.0), color, 2.0)
			draw_circle(p + Vector2(0, -12), 2.0, dot)
		"tuft":
			for i in 6:
				var a := -1.0 + 0.4 * float(i)
				draw_line(p, p + Vector2(sin(a) * 7.0, -10.0), color, 1.5)
			draw_circle(p + Vector2(0, -1), 2.5, dot)
		"pad":
			_ellipse(p + Vector2(0, -5), 6.0, 5.0, color)
			_ellipse(p + Vector2(5, -11), 4.0, 4.0, color)
			draw_circle(p + Vector2(-2, -9), 1.5, dot)
			draw_circle(p + Vector2(5, -15), 1.5, dot)
		"palm":
			draw_line(p, p + Vector2(0, -16), Color(0.45, 0.32, 0.18), 2.5)
			for i in 4:
				var a := -1.2 + 0.8 * float(i)
				draw_line(p + Vector2(0, -16), p + Vector2(sin(a) * 11.0, -14.0 + absf(a) * 3.0), color, 2.0)
			draw_circle(p + Vector2(-2, -14), 1.5, dot)
			draw_circle(p + Vector2(2, -14), 1.5, dot)
		_:  # bush
			_ellipse(p + Vector2(0, -6), 9.0, 6.0, color)
			for i in 4:
				draw_circle(p + Vector2(-5.0 + 3.3 * float(i), -7.0 + float(i % 2) * 3.0), 1.6, dot)


func _ellipse(c: Vector2, rx: float, ry: float, color: Color) -> void:
	var pts := PackedVector2Array()
	for i in 14:
		var a := TAU * float(i) / 14.0
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	draw_colored_polygon(pts, color)
