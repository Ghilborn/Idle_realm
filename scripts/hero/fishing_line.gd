class_name FishingLine
extends Node2D
## The fishing line, bobber and ripples while the hero fishes (a child of the hero, so it
## sorts with them). Drawn in code: a sagging line from the rod tip to a bobber that
## bobs on the water, ripples spreading round it, and a dip and splash on a bite.

var _target := Vector2.ZERO  # the bobber's rest position, relative to the hero's feet
var _t := 0.0
var _dip := 0.0  # 0..1: the bobber pulled under
var _splash := 0.0  # 0..1: spray from a catch


func setup(water_offset: Vector2) -> void:
	z_index = 1
	var dir := water_offset.normalized() if water_offset.length() > 0.1 else Vector2(0, 1)
	_target = water_offset + dir * 9.0  # out in the water, not on the bank
	_t = randf() * 6.0


## A bite: a small tug for a nibble, a deep pull and splash for a catch.
func bite(caught: bool) -> void:
	_dip = 1.0 if caught else 0.45
	if caught:
		_splash = 1.0


func _process(delta: float) -> void:
	_t += delta
	_dip = maxf(0.0, _dip - delta * 1.4)
	_splash = maxf(0.0, _splash - delta * 1.1)
	queue_redraw()


func _draw() -> void:
	var dir := _target.normalized() if _target.length() > 0.1 else Vector2(0, 1)
	var tip := Vector2(0, -66) + dir * 28.0  # about where the rod's tip is
	var bob := _target + Vector2(0, sin(_t * 2.3) * 1.4 + _dip * 6.0)
	# Ripples on the water: soft rings that grow and fade.
	for k in 3:
		var phase := fposmod(_t * 0.45 + k / 3.0, 1.0)
		var r := 4.0 + phase * 20.0 + _dip * 4.0
		draw_set_transform(_target, 0.0, Vector2(1.0, 0.5))
		draw_arc(Vector2.ZERO, r, 0.0, TAU, 28, Color(0.9, 0.97, 1.0, (1.0 - phase) * 0.55), 1.3)
	draw_set_transform(Vector2.ZERO)
	# The line: a shallow curve that tightens when a fish pulls.
	var sag := 16.0 * (1.0 - _dip * 0.6)
	var mid := (tip + bob) * 0.5 + Vector2(0, sag)
	var pts := PackedVector2Array()
	for i in 17:
		var u := i / 16.0
		pts.append(tip.lerp(mid, u).lerp(mid.lerp(bob, u), u))
	draw_polyline(pts, Color(0.95, 0.93, 0.84, 0.85), 1.1)
	# The bobber: white above, red below the waterline.
	var below := 1.5 + _dip * 2.5
	draw_circle(bob + Vector2(0, below), 3.2, Color(0.8, 0.15, 0.12))
	draw_circle(bob + Vector2(0, below - 2.6), 2.6, Color(0.96, 0.96, 0.94))
	# Spray from a catch.
	if _splash > 0.0:
		var s := 1.0 - _splash
		for i in 7:
			var a := -PI * (0.12 + 0.76 * i / 6.0)
			var p := _target + Vector2(cos(a), sin(a)) * (4.0 + s * 18.0) + Vector2(0, s * s * 14.0)
			draw_circle(p, 1.6 * _splash + 0.4, Color(0.88, 0.96, 1.0, _splash))
