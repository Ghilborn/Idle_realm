class_name FishingLine
extends Node2D
## The fishing line, bobber and ripples (a child of the hero's visual). Drawn in code, always
## from the END OF THE ROD: the tip comes from a provider (set per frame) or from set_tip().
##
## States: "idle" (nothing drawn), "carried" (rod held, no cast: a short line hangs from the tip
## with the bobber hooked on the rod), "waiting" (tip to a floating bobber, slack curve),
## "nibble" (bobber dips, ripples), "fighting" (taut line, bobber under, fish splashing, the
## line shortens with set_reel()), "caught" (the line pulls up with the fish).
##   line.setup(water_offset, func(): return hero.rod_tip())   # or line.set_tip(v) every frame
##   line.set_state("waiting"); line.step(delta)   (called by _process when auto_step)

const STATES := ["idle", "carried", "waiting", "nibble", "fighting", "caught"]

var auto_step := true
var state := "idle"
var _target := Vector2.ZERO  # the bobber's rest position, relative to the hero's feet
var _tip := Vector2(0, -66)
var _tip_provider := Callable()
var _t := 0.0
var _dip := 0.0  # 0..1: the bobber pulled under
var _splash := 0.0  # 0..1: spray from a catch
var _reel := 0.0  # 0..1: how far the fish has been reeled in
var _lift := 0.0  # 0..1: the caught fish pulled up to the tip
var _strain := 0.0
var _cfg: Dictionary = {}


func setup(water_offset: Vector2, tip_provider: Callable = Callable()) -> void:
	z_index = 1
	var dir := water_offset.normalized() if water_offset.length() > 0.1 else Vector2(0, 1)
	_target = water_offset + dir * 9.0  # out in the water, not on the bank
	_tip_provider = tip_provider
	_t = 0.0 if not auto_step else randf() * 6.0
	_cfg = FishingShow.show_data().get("line", {})
	if state == "idle":
		state = "waiting"  # old callers never set a state


func set_tip(tip: Vector2) -> void:
	_tip = tip


func tip() -> Vector2:
	if _tip_provider.is_valid():
		_tip = _tip_provider.call()
	return _tip


func set_state(s: String) -> void:
	if not STATES.has(s) or s == state:
		return
	state = s
	match s:
		"nibble": _dip = maxf(_dip, 0.45)
		"fighting":
			_dip = 1.0
			_splash = 1.0
		"caught": _lift = 0.0
		"waiting", "carried", "idle":
			_reel = 0.0
			_lift = 0.0


## 0..1: how far the fish is reeled towards the hero (the line shortens).
func set_reel(r: float) -> void:
	_reel = clampf(r, 0.0, 1.0)


func set_strain(s: float) -> void:
	_strain = clampf(s, 0.0, 1.0)


## Old API: a bite at the end of a swing.
func bite(caught: bool) -> void:
	_dip = 1.0 if caught else 0.45
	if caught:
		_splash = 1.0


## Where the bobber is now (relative to the hero's feet).
func bobber_pos() -> Vector2:
	var t := tip()
	match state:
		"carried":
			return t + Vector2(2.0, float(_cfg.get("carried_drop", 12.0)) * 0.5)  # hooked on the rod
		"caught":
			return t.lerp(_water_pos(), 1.0 - _lift)
		"fighting":
			return _water_pos().lerp(t + Vector2(0, 30), _reel * 0.85) + Vector2(sin(_t * 17.0) * 3.0 * (0.4 + _strain), 0)
		_:
			return _water_pos() + Vector2(0, sin(_t * float(_cfg.get("bob_hz", 2.3))) * 1.4 + _dip * 6.0)


func _water_pos() -> Vector2:
	return _target


## The points of the line from the tip to the bobber (for drawing and tests).
func line_points() -> PackedVector2Array:
	var t := tip()
	var bob := bobber_pos()
	var pts := PackedVector2Array()
	if state == "idle":
		return pts
	var sag := float(_cfg.get("sag", 16.0))
	var mid := (t + bob) * 0.5
	match state:
		"carried":
			sag = 4.0
			mid = (t + bob) * 0.5 + Vector2(3, 0)
		"fighting", "caught":
			sag = 1.5 + (1.0 - _strain) * 2.0  # taut
			mid += Vector2(0, sag)
		"nibble":
			mid += Vector2(0, sag * 0.6)
		_:
			mid += Vector2(0, sag)
	for i in 17:
		var u := i / 16.0
		pts.append(t.lerp(mid, u).lerp(mid.lerp(bob, u), u))
	return pts


func step(delta: float) -> void:
	_t += delta
	_dip = maxf(0.0, _dip - delta * (0.0 if state == "fighting" else 1.4))
	_splash = maxf(0.0, _splash - delta * (0.0 if state == "fighting" else 1.1))
	if state == "caught":
		_lift = minf(1.0, _lift + delta / 0.45)
	if state == "fighting" and _reel <= 0.0:
		pass
	queue_redraw()


func _process(delta: float) -> void:
	if auto_step:
		step(delta)


func _draw() -> void:
	if state == "idle":
		return
	var bob := bobber_pos()
	var floating := state == "waiting" or state == "nibble" or state == "fighting"
	if floating:
		# Ripples on the water: soft rings that grow and fade.
		var spots := _water_pos().lerp(tip() + Vector2(0, 30), _reel * 0.85) if state == "fighting" else _water_pos()
		for k in 3:
			var phase := fposmod(_t * (0.45 if state != "fighting" else 1.6) + k / 3.0, 1.0)
			var r := 4.0 + phase * 20.0 + _dip * 4.0
			draw_set_transform(spots, 0.0, Vector2(1.0, 0.5))
			draw_arc(Vector2.ZERO, r, 0.0, TAU, 28, Color(0.9, 0.97, 1.0, (1.0 - phase) * 0.4), 0.8)
		draw_set_transform(Vector2.ZERO)
	var pts := line_points()
	if pts.size() > 1:
		draw_polyline(pts, Color(0.95, 0.93, 0.84, 0.7), 0.6, true)
	# The bobber: white above, red below the waterline (under, with a splash, when fighting).
	var below := 1.5 + _dip * 2.5
	if state == "fighting":
		below = 6.0
	if state == "carried":
		below = 0.0
	if floating:  # its shade on the water, and what of it is under
		draw_set_transform(bob + Vector2(0.6, below + 1.2), 0.0, Vector2(1.0, 0.45))
		draw_circle(Vector2.ZERO, 3.0, Color(0.05, 0.12, 0.16, 0.35))
		draw_set_transform(Vector2.ZERO)
	draw_line(bob + Vector2(0, below - 5.2), bob + Vector2(0, below - 1.0), Color(0.25, 0.17, 0.1), 0.6, true)
	for ring: Array in [[2.1, Color(0.42, 0.06, 0.05), Vector2.ZERO], [1.8, Color(0.72, 0.12, 0.09), Vector2(-0.2, -0.2)], [0.7, Color(0.95, 0.5, 0.42), Vector2(-0.7, -0.6)]]:
		draw_circle(bob + Vector2(0, below) + ring[2], ring[0], ring[1], true, -1.0, true)
	for ring: Array in [[1.5, Color(0.62, 0.6, 0.55), Vector2.ZERO], [1.25, Color(0.93, 0.92, 0.88), Vector2(-0.15, -0.15)]]:
		draw_circle(bob + Vector2(0, below - 1.7) + ring[2], ring[0], ring[1], true, -1.0, true)
	if _splash > 0.0 or state == "fighting":
		var amt := maxf(_splash, 0.6 if state == "fighting" else 0.0)
		var s := fposmod(_t * (2.2 if state == "fighting" else 0.9), 1.0) if state == "fighting" else 1.0 - _splash
		var base := bob if state == "fighting" else _water_pos()
		for i in 7:
			var a := -PI * (0.12 + 0.76 * i / 6.0)
			var p := base + Vector2(cos(a), sin(a)) * (4.0 + s * 18.0) + Vector2(0, s * s * 14.0)
			draw_circle(p, 0.9 * amt + 0.2, Color(0.88, 0.96, 1.0, amt * (1.0 - s * 0.5)))
