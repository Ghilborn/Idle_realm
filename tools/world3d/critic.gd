extends SceneTree
## The picture critic: measures game pictures the way an art director squints at them. PASS or FAIL per picture.
##   Godot --headless --path . --script res://tools/world3d/critic.gd -- [--kind=night|day|dusk|wild|wild_night|any] picture.png ...
## Prints one line per picture: contrast, focus, warm/cool split, empty share, repeat share. Exit code 1 if any fails.

const W := 270
## Limits per kind: [least contrast, least focus, least split, most empty, most repeat].
## Measured 2026-12-23: Firefly's Rest 0.50 3.11 0.48 0.00 0.07, Broken Barrel 0.51 3.46 0.71 0.00 0.07, Garden District
## 0.57 2.48 0.70 0.01 0.05, the demo tavern 0.61 5.22 0.52 0.05 0.09, the old inn by day 0.67 1.97 -0.13 0.06 0.11 (FAIL).
## The night limits come from those. They are for rooms.
## Out of doors, set 2026-12-28 (S2-20, the standard pictures of shots.json) so that what the owner approved passes and what was sent back fails.
## By day, streets: approved 0.50 1.86 -0.26 0.00 0.25 and better; failing: a camp on plain grass (0.38), decks of one plank (repeat 0.27). Warm
## against cool says nothing by day: green and grey are cooler than any shadow. "wild" is open land, where empty ground is right: approved
## dunes 0.56 1.51 0.67, swamp 0.38 2.08 0.30; failing: dunes sent back (focus 1.46, 1.46, repeat 0.21), the old swamp (0.34). "dusk" is a street from dusk to dawn:
## approved 0.33 2.60 0.34 0.05 0.19 and better; failing: a village with two lanterns (0.25).
const LIMITS := {"night": [0.42, 2.3, 0.35, 0.20, 0.20], "any": [0.42, 1.5, 0.05, 0.20, 0.20],
	"day": [0.45, 1.8, -0.35, 0.10, 0.28], "wild": [0.36, 1.48, -0.35, 0.70, 0.15], "dusk": [0.32, 2.5, 0.30, 0.10, 0.20], "wild_night": [0.36, 3.0, 0.25, 0.35, 0.15]}


func _init() -> void:
	var kind := "any"
	var bad := 0
	for a in OS.get_cmdline_user_args():
		if a == "--blocky":  # (a pattern of blocks may repeat a little more)
			continue
		if a.begins_with("--kind="):
			kind = a.trim_prefix("--kind=")
			continue
		var im := Image.load_from_file(a)
		if im == null:
			print("FAIL  cannot read ", a)
			bad += 1
			continue
		var m := measure(im)
		var lim: Array = LIMITS[kind]
		var why: PackedStringArray = []
		if m.contrast < lim[0]: why.append("too flat: brighten the focal light or darken the edges")
		if m.focus < lim[1]: why.append("no focal point: one light must win")
		if m.split < lim[2]: why.append("no warm against cool")
		if m.empty > lim[3]: why.append("empty areas: dress them or crop them into shadow")
		if m.repeat > lim[4] + (0.05 if "--blocky" in OS.get_cmdline_user_args() else 0.0) + (0.10 if "--logs" in OS.get_cmdline_user_args() else 0.0): why.append("a pattern repeats: vary the ground")  # (--logs: walls of long straight logs match themselves along their own length; the stables the owner approved have 0.25)
		print("%s  %-34s contrast %.2f  focus %.2f  split %.2f  empty %.2f  repeat %.2f  %s" % ["PASS" if why.is_empty() else "FAIL",
			a.get_file().left(34), m.contrast, m.focus, m.split, m.empty, m.repeat, "; ".join(why)])
		bad += 0 if why.is_empty() else 1
	quit(1 if bad > 0 else 0)


static func measure(im: Image) -> Dictionary:
	if im.is_compressed():
		im.decompress()
	im.convert(Image.FORMAT_RGB8)
	var h := int(im.get_height() * float(W) / im.get_width())
	im.resize(W, h, Image.INTERPOLATE_LANCZOS)
	var d := im.get_data()
	var lum := PackedFloat32Array()
	var warm := PackedFloat32Array()
	lum.resize(W * h)
	warm.resize(W * h)
	for i in W * h:
		var r := d[i * 3] / 255.0
		var g := d[i * 3 + 1] / 255.0
		var b := d[i * 3 + 2] / 255.0
		lum[i] = 0.3 * r + 0.59 * g + 0.11 * b
		warm[i] = (r - b) / maxf(0.08, maxf(r, maxf(g, b)))
	var s := lum.duplicate()
	s.sort()
	var n := s.size()
	var top := s[int(n * 0.97)]
	var mid := s[int(n * 0.5)]
	var mean := 0.0
	var bright := 0.0
	var bn := 0
	var w_hi := 0.0
	var w_lo := 0.0
	var ln := 0
	for i in n:
		mean += lum[i]
		if lum[i] >= top:
			bright += lum[i]
			w_hi += warm[i]
			bn += 1
		elif lum[i] <= mid:
			w_lo += warm[i]
			ln += 1
	mean /= n
	# empty: 9 x 9 squares with hardly any change in them, compared with how bright they are
	var flat := 0
	var squares := 0
	for y in range(0, h - 9, 9):
		for x in range(0, W - 9, 9):
			var a := 0.0
			var q := 0.0
			for yy in 9:
				for xx in 9:
					var v := lum[(y + yy) * W + x + xx]
					a += v
					q += v * v
			a /= 81.0
			var dev := sqrt(maxf(0.0, q / 81.0 - a * a))
			squares += 1
			if dev < 0.006 + 0.035 * a:
				flat += 1
	# repeat: does the fine detail of the picture match itself a little further along?
	var fine := PackedFloat32Array()
	fine.resize(n)
	for y in range(2, h - 2):
		for x in range(2, W - 2):
			var i := y * W + x
			fine[i] = lum[i] - (lum[i - 2] + lum[i + 2] + lum[i - 2 * W] + lum[i + 2 * W]) * 0.25
	var best := 0.0
	var e0 := 0.0
	for i in range(0, n, 3):
		e0 += fine[i] * fine[i]
	for dy in range(0, 26, 2):
		for dx in range(-40, 41, 2):
			if absi(dx) + dy < 10 or (dy == 0 and dx <= 0):
				continue
			var c := 0.0
			var ea := 0.0
			for y in range(0, h - dy, 5):
				for x in range(maxi(0, -dx), W - maxi(0, dx), 3):
					var p := fine[y * W + x]
					var r := fine[(y + dy) * W + x + dx]
					c += p * r
					ea += (p * p + r * r) * 0.5
			best = maxf(best, c / maxf(ea, 0.0001))
	return {"contrast": s[int(n * 0.98)] - s[int(n * 0.05)], "focus": bright / maxi(bn, 1) / maxf(mean, 0.01),
		"split": w_hi / maxi(bn, 1) - w_lo / maxi(ln, 1), "empty": float(flat) / maxi(squares, 1), "repeat": best}
