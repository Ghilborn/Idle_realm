extends RefCounted
## Roof planner (open cities): from a building's footprint parts, type and seed, one roof made of gable
## primitives on a height field (steps of height, one step per cell, 45 degree planes), and the cell pieces of
## the sheet "roofs_steep" (tools/blender/kit3_roofset.py) that draw it. Pure logic: BuildingKit turns the
## pieces into sprites, tests/test_roof_plan.gd checks the rules.
##
## Rules (owner, 2026-11-25): exactly one dominant ridge; every other roof is lower (at least one step) and
## either perpendicular to it or clearly shorter; the roofs cover the whole footprint. Wide roofs are capped
## at `hmax` steps of rise and get a flat deck (so a wide one-storey building does not hide the street).
##
## Frame: the planner works in the kit's render frame, where the game's v axis is mirrored (v = -y): make() mirrors
## the parts in and `_add` mirrors every piece back, so callers see game cells and (u, v). There cell (i, j) spans x i-0.5..i+0.5, y j-0.5..j+0.5; the camera is at +x, -y, so the planes drawn are
## the ones facing -y ("fy": ridge along x) and +x ("fx": ridge along y). Heights are steps above the eave line.
## A primitive: {own: Rect2i (its part), dom: Rect2i (own plus the run into a neighbouring part, where a valley
## forms), axis: 0 ridge along x, 1 ridge along y, hmax, hip_lo, hip_hi}.

const FAMILIES: Array[String] = ["A", "B", "C", "D"]
const DEFAULTS := {
	"sheets": [{"name": "roofs_steep", "hmax": 3, "wall_m": 2, "pitch": 1.0}, {"name": "roofs_shallow", "hmax": 6, "wall_m": 5, "pitch": 0.92}],
	"hmax": 3, "wall_m": 2, "family_weights": {"A": 0.55, "B": 0.3, "C": 0.05, "D": 0.1},
	"c_types": ["inn", "mages_guild", "warriors_guild", "rangers_guild", "town_hall", "temple", "manor", "hospital"],
	"d_types": ["villa", "blacksmith", "tavern", "bank", "general_store", "carpenter", "bowyer", "tailor", "stables"],
	"dormer_min_length": 5, "mid2_chance": 0.4, "chimney_chance": 0.7, "parallel_ratio": 0.0, "low_parallel_ratio": 0.0,
}
const SAMPLES: Array[Vector2] = [Vector2(-0.3, -0.1), Vector2(0.1, -0.3), Vector2(0.3, 0.1), Vector2(-0.1, 0.3)]
const EPS := 1e-6

var prims: Array[Dictionary] = []
var cells: Dictionary = {}  # Vector2i -> true: the footprint
var pieces: Array[Dictionary] = []
var family := "A"
var dominant := 0
var supported := true
var unsupported: Array[String] = []
var dormers := 0
var problems := 0  # rule problems of the chosen assignment (decks, long parallel ridges)
var sheet := "roofs_steep"
var pitch := 1.0
var chimney: Dictionary = {}
var class_map: Dictionary = {}  # game cell -> class of the cell (dev: tile, peak, hidden, val, hip, deck)
var cfg: Dictionary = {}
var origin := Vector2i.ZERO


static func config(c: Dictionary) -> Dictionary:
	var out := DEFAULTS.duplicate(true)
	out.merge(c, true)
	return out


## The plan of a building: `parts` (non-overlapping Rect2i), its `type`, a `seed` and the `door_side` ("+y"...).
static func make(parts: Array[Rect2i], type: String, seed_value: int, door_side: String, c: Dictionary = {}) -> RefCounted:
	var base := config(c)
	var last: RefCounted = null
	for sh: Dictionary in base["sheets"]:
		var p := new()
		p.cfg = base.duplicate(true)
		p.cfg["hmax"] = int(sh["hmax"])
		p.cfg["wall_m"] = int(sh["wall_m"])
		p.sheet = String(sh["name"])
		p.pitch = float(sh["pitch"])
		p._plan(parts, type, seed_value, door_side, "")
		if not p.supported and p.family != "A":
			var q := new()  # (hips next to another roof are not in the sheet: the same roof with gable ends)
			q.cfg = p.cfg
			q.sheet = p.sheet
			q.pitch = p.pitch
			q._plan(parts, type, seed_value, door_side, "A")
			p = q
		last = p
		if p.supported and p.problems == 0:
			return p
	return last


func _plan(game_parts: Array[Rect2i], type: String, seed_value: int, game_door_side: String, force_family: String) -> void:
	var parts: Array[Rect2i] = []
	for g in game_parts:
		parts.append(Rect2i(g.position.x, -g.position.y - g.size.y + 1, g.size.x, g.size.y))
	var door_side := game_door_side
	if game_door_side.ends_with("y"):
		door_side = ("-" if game_door_side.begins_with("+") else "+") + "y"
	for r in parts:
		for x in range(r.position.x, r.end.x):
			for y in range(r.position.y, r.end.y):
				cells[Vector2i(x, y)] = true
	origin = parts[0].position
	for r in parts:
		origin = Vector2i(mini(origin.x, r.position.x), mini(origin.y, r.position.y))
	family = force_family if force_family != "" else _pick_family(type, seed_value)
	var hmax := int(cfg["hmax"])
	# the roofs follow the walls' parts when they make a sound roof; else the footprint is cut again into its largest
	# rectangles (a wing next to the main part may be wider than the main roof can carry)
	var best_prims: Array[Dictionary] = []
	var best_bad := 1 << 20
	var dom_k := 0
	var best_parts: Array[Rect2i] = parts
	for attempt in 2:
		var cand_parts: Array[Rect2i] = parts if attempt == 0 else _decompose()
		var order: Array[int] = []
		for k in cand_parts.size():
			order.append(k)
		order.sort_custom(func(a: int, b: int) -> bool:
			var la := maxi(cand_parts[a].size.x, cand_parts[a].size.y)
			var lb := maxi(cand_parts[b].size.x, cand_parts[b].size.y)
			if attempt == 1 and cand_parts[a].get_area() != cand_parts[b].get_area():
				return cand_parts[a].get_area() > cand_parts[b].get_area()
			if la != lb:
				return la > lb
			if cand_parts[a].get_area() != cand_parts[b].get_area():
				return cand_parts[a].get_area() > cand_parts[b].get_area()
			return a < b)
		for cand in order:
			var res := _assign(cand_parts, cand, door_side, hmax)
			var bad: int = res["bad"]
			if bad < best_bad:
				best_bad = bad
				best_prims = res["prims"]
				dom_k = cand
				best_parts = cand_parts
			if bad == 0:
				break
		if best_bad == 0:
			break
	parts = best_parts
	prims = best_prims
	problems = best_bad
	dominant = dom_k
	# hips on the end the camera sees (+x for ridge x, -y for ridge y): family B, and the small roofs of D
	for k in prims.size():
		var pr: Dictionary = prims[k]
		var hip := bool(cfg.get("hips", false)) and (family == "B" or (family == "D" and k != dom_k) or bool(pr.get("hipend", false)))  # (the far edge of a hip has no art yet: it drew as steps)
		if hip:
			if int(pr["axis"]) == 0:
				pr["hip_hi"] = true
			else:
				pr["hip_lo"] = true
	# the run into a neighbouring part: a roof whose ridge end meets another part goes on into it (valley)
	for k in prims.size():
		var pr: Dictionary = prims[k]
		var own: Rect2i = pr["own"]
		var axis := int(pr["axis"])
		if k == dom_k:
			continue
		var across := own.size.y if axis == 0 else own.size.x
		var run := int(ceil(across / 2.0)) + 1
		var dom := own
		for sgn in [-1, 1]:
			var probe: Vector2i
			if axis == 0:
				probe = Vector2i(own.end.x if sgn > 0 else own.position.x - 1, own.position.y + own.size.y / 2)
			else:
				probe = Vector2i(own.position.x + own.size.x / 2, own.end.y if sgn > 0 else own.position.y - 1)
			# the neighbour across this end: any footprint cell along the end edge
			var touches := false
			for t in (own.size.y if axis == 0 else own.size.x):
				var q := Vector2i(probe.x, own.position.y + t) if axis == 0 else Vector2i(own.position.x + t, probe.y)
				if cells.has(q):
					touches = true
			if touches:
				# on into the neighbour as far as its centre line (the wing's slope meets the neighbour's rising
				# plane there; beyond the centre the neighbour falls again and the wing would show over it)
				var nb := own
				for t in (own.size.y if axis == 0 else own.size.x):
					var q2 := Vector2i(probe.x, own.position.y + t) if axis == 0 else Vector2i(own.position.x + t, probe.y)
					for q in parts:
						if q != own and q.has_point(q2):
							nb = q
				var run2 := run
				if nb != own:
					if axis == 0:
						run2 = (nb.position.x + nb.size.x / 2 - own.end.x + 1) if sgn > 0 else (own.position.x - (nb.position.x + (nb.size.x - nb.size.x % 2) / 2))
					else:
						run2 = (nb.position.y + nb.size.y / 2 - own.end.y + 1) if sgn > 0 else (own.position.y - (nb.position.y + (nb.size.y - nb.size.y % 2) / 2))
					run2 = clampi(run2, 1, run)
				if axis == 0:
					dom = dom.expand(Vector2i(own.end.x + run2 if sgn > 0 else own.position.x - run2, own.position.y))
				else:
					dom = dom.expand(Vector2i(own.position.x, own.end.y + run2 if sgn > 0 else own.position.y - run2))
				if axis == 0:
					pr["hip_hi" if sgn > 0 else "hip_lo"] = false
				else:
					pr["hip_hi" if sgn > 0 else "hip_lo"] = false
		# (clip: the domain stays inside the footprint; the run is only drawn where the part under it is footprint)
		pr["dom"] = dom
	_classify(seed_value)


## The footprint cut into rectangles: the largest rectangle first, then the largest of what is left, and so on.
func _decompose() -> Array[Rect2i]:
	var left: Dictionary = cells.duplicate()
	var out: Array[Rect2i] = []
	while not left.is_empty():
		var best := Rect2i()
		var best_area := 0
		for c: Vector2i in left:
			var max_h := 1 << 20
			var w := 0
			while left.has(Vector2i(c.x + w, c.y)):
				var h := 0
				while h < max_h and left.has(Vector2i(c.x + w, c.y + h)):
					h += 1
				max_h = mini(max_h, h)
				w += 1
				var area := w * max_h
				if area > best_area or (area == best_area and maxi(w, max_h) > maxi(best.size.x, best.size.y)) 						or (area == best_area and maxi(w, max_h) == maxi(best.size.x, best.size.y) and (c.x < best.position.x or (c.x == best.position.x and c.y < best.position.y))):
					best_area = area
					best = Rect2i(c.x, c.y, w, max_h)
		out.append(best)
		for x in range(best.position.x, best.end.x):
			for y in range(best.position.y, best.end.y):
				left.erase(Vector2i(x, y))
	return out


## Owner rule (gate 2, 2026-11-25): no secondary ridge parallel to the main one, at all. Wings are perpendicular gables.
func parallel_ok(_length: int, _across: int, _dom_len: int, _dom_top: float) -> bool:
	return false


## The primitives of a plan with part `dom_k` dominant, and the number of rule problems: a roof that needs a deck
## (wider than twice its rise cap, or than the main roof leaves room for), a long parallel ridge.
func _assign(parts: Array[Rect2i], dom_k: int, door_side: String, hmax: int) -> Dictionary:
	var out: Array[Dictionary] = []
	var bad := 0
	var dr := parts[dom_k]
	var dom_axis := 0 if dr.size.x > dr.size.y else 1
	if dr.size.x == dr.size.y:
		dom_axis = 1 if door_side in ["+x", "-x"] else 0
	var dom_len := dr.size.x if dom_axis == 0 else dr.size.y
	var dom_across := dr.size.y if dom_axis == 0 else dr.size.x
	var dom_top := minf(float(dom_across) / 2.0, float(hmax))
	if float(dom_across) / 2.0 > float(hmax) + EPS:
		bad += 1
	for k in parts.size():
		var r := parts[k]
		var axis := dom_axis
		var top_limit := float(hmax)
		var hipend := false
		if k != dom_k:
			var long_axis := 0 if r.size.x > r.size.y else 1
			if r.size.x == r.size.y:
				long_axis = 1 - dom_axis
			var llen := r.size.x if long_axis == 0 else r.size.y
			axis = long_axis
			if axis == dom_axis and not parallel_ok(llen, r.size.y if axis == 0 else r.size.x, dom_len, dom_top):
				var acr := r.size.y if axis == 0 else r.size.x
				if false and float(llen) - float(acr) / 2.0 <= float(cfg["parallel_ratio"]) * float(dom_len) + EPS:
					hipend = true  # (a parallel wing hipped at the visible end: its ridge is shorter by half its width)
				else:
					axis = 1 - dom_axis
			top_limit = maxf(1.0, dom_top - 0.5)
			var across := r.size.y if axis == 0 else r.size.x
			if float(across) / 2.0 > top_limit + EPS:
				top_limit = dom_top  # (a cross gable as high as the main roof, ridge shorter)
				if float(across) / 2.0 > top_limit + EPS:
					bad += 1
		out.append({"own": r, "dom": r, "axis": axis, "hmax": top_limit, "hip_lo": hipend and axis == 1, "hip_hi": hipend and axis == 0, "hipend": hipend, "part": k})
	return {"prims": out, "bad": bad}



func _pick_family(type: String, seed_value: int) -> String:
	var forced := OS.get_environment("IDLE_ROOF_FAMILY")  # dev: force a family for screenshots
	if FAMILIES.has(forced):
		return forced
	var h := hash([seed_value, "roof_family"])
	var roll := float(posmod(h, 10000)) / 10000.0
	if (cfg["c_types"] as Array).has(type) and roll < 0.55:
		return "C"
	if (cfg["d_types"] as Array).has(type) and roll < 0.4:
		return "D"
	var w: Dictionary = cfg["family_weights"]
	var a := float(w.get("A", 0.0)) + float(w.get("B", 0.0))
	var r2 := float(posmod(hash([seed_value, "roof_b"]), 10000)) / 10000.0
	return "B" if r2 * a >= float(w.get("A", 0.0)) else "A"


# --- height field -------------------------------------------------------------------------------------------

## [height in steps, plane, primitive index] of the primitive `k` at (x, y), or [] outside its domain.
func _prim_at(k: int, x: float, y: float) -> Array:
	var pr: Dictionary = prims[k]
	var dom: Rect2i = pr["dom"]
	if x < float(dom.position.x) - 0.5 - EPS or x > float(dom.end.x) - 0.5 + EPS or y < float(dom.position.y) - 0.5 - EPS or y > float(dom.end.y) - 0.5 + EPS:
		return []
	var in_fp := false  # (a point on the border of cells is inside when any cell round it is)
	for dx in [-1e-7, 1e-7]:
		for dy in [-1e-7, 1e-7]:
			if cells.has(Vector2i(floori(x + 0.5 + dx), floori(y + 0.5 + dy))):
				in_fp = true
	if not in_fp:
		return []
		return []
	var own: Rect2i = pr["own"]
	var axis := int(pr["axis"])
	var a := x if axis == 0 else y
	var c := y if axis == 0 else x
	var c0 := float(own.position.y if axis == 0 else own.position.x) - 0.5
	var c1 := float(own.end.y if axis == 0 else own.end.x) - 0.5
	var rc := (c0 + c1) / 2.0
	var hw := (c1 - c0) / 2.0
	var d := c - rc
	var nat := hw - absf(d)
	var h := minf(nat, float(pr["hmax"]))
	var plane := ""
	if axis == 0:
		plane = "fy" if d < 0.0 else "by"
	else:
		plane = "fx" if d > 0.0 else "bx"
	if nat > float(pr["hmax"]) + EPS:
		plane = "flat"
	var a0 := float(own.position.x if axis == 0 else own.position.y) - 0.5
	var a1 := float(own.end.x if axis == 0 else own.end.y) - 0.5
	if bool(pr["hip_lo"]) and a - a0 < h:
		h = a - a0
		plane = "bx" if axis == 0 else "fy"
	if bool(pr["hip_hi"]) and a1 - a < h:
		h = a1 - a
		plane = "fx" if axis == 0 else "by"
	return [h, plane, k]


## The union surface at (x, y): [height, plane, primitive] (highest wins), or [] where there is no roof.
func at(x: float, y: float) -> Array:
	var best: Array = []
	for k in prims.size():
		var r := _prim_at(k, x, y)
		if r.is_empty():
			continue
		if best.is_empty() or float(r[0]) > float(best[0]) + EPS:
			best = r
	return best


func covered(c: Vector2i) -> bool:
	return not at(float(c.x), float(c.y)).is_empty()


func height_at(x: float, y: float) -> float:
	var r := at(x, y)
	return -1.0 if r.is_empty() else float(r[0])


## The highest point of the primitive (steps above the eave line).
func top_of(k: int) -> float:
	var pr: Dictionary = prims[k]
	var own: Rect2i = pr["own"]
	var across := own.size.y if int(pr["axis"]) == 0 else own.size.x
	return minf(float(across) / 2.0, float(pr["hmax"]))


## Length of the ridge (cells along the axis).
func ridge_length(k: int) -> int:
	var own: Rect2i = prims[k]["own"]
	var n := own.size.x if int(prims[k]["axis"]) == 0 else own.size.y
	var across := own.size.y if int(prims[k]["axis"]) == 0 else own.size.x
	if bool(prims[k]["hip_lo"]):
		n -= int(ceil(float(across) / 2.0))
	if bool(prims[k]["hip_hi"]):
		n -= int(ceil(float(across) / 2.0))
	return n


# --- cell classification ------------------------------------------------------------------------------------

func _add(id: String, u: float, v: float, m: float, rank: int, cell: Vector2i, extra: Dictionary = {}) -> void:
	var p := {"id": id, "u": u, "v": -v, "m": m, "rank": rank, "cell": Vector2i(cell.x, -cell.y),
		"key": float((cell.x - origin.x) - (cell.y - origin.y)) * 8.0 + float(rank)}
	p.merge(extra, true)
	pieces.append(p)


func _fail(msg: String) -> void:
	supported = false
	if unsupported.size() < 8:
		unsupported.append(msg)


func _classify(seed_value: int) -> void:
	pieces.clear()
	supported = true
	unsupported.clear()
	var tiles: Array[Dictionary] = []  # plain tiles of the dominant roof, for dormers
	var kinds: Dictionary = {}  # Vector2i -> class name
	var all_cells: Array[Vector2i] = []
	for k in prims.size():
		var dom: Rect2i = prims[k]["dom"]
		for x in range(dom.position.x, dom.end.x):
			for y in range(dom.position.y, dom.end.y):
				var c := Vector2i(x, y)
				if not kinds.has(c):
					kinds[c] = ""
					all_cells.append(c)
	for c in all_cells:
		kinds[c] = _cell(c, seed_value, tiles)
	class_map.clear()
	for c in all_cells:
		class_map[Vector2i(c.x, -c.y)] = kinds[c]
	_walls(all_cells)
	_caps(kinds, seed_value)
	_corners(all_cells, kinds)
	_dormers(tiles, seed_value)
	_chimney(seed_value)


## Height of primitive `k` alone at (x, y) (a tile's own plane: a taller roof standing against it does not lift it), else the union.
func _own_h(k: int, x: float, y: float) -> float:
	var r := _prim_at(k, x, y)
	if OS.get_environment("IDLE_OLDM") != "":
		return height_at(x, y)
	return float(r[0]) if not r.is_empty() else height_at(x, y)


func _cell(c: Vector2i, seed_value: int, tiles: Array[Dictionary]) -> String:
	var planes: Dictionary = {}
	var ks: Dictionary = {}
	var sample_planes: Array[String] = []
	for off in SAMPLES:
		var r := at(float(c.x) + off.x, float(c.y) + off.y)
		if r.is_empty():
			return ""
		planes[String(r[1])] = true
		ks[int(r[2])] = true
		sample_planes.append(String(r[1]))
	var cx := float(c.x)
	var cy := float(c.y)
	var prim_of: Dictionary = {}
	for off in SAMPLES:
		var rr := at(float(c.x) + off.x, float(c.y) + off.y)
		prim_of[String(rr[1])] = int(rr[2])
	var out_x := not covered(Vector2i(c.x + 1, c.y))
	var out_ym := not covered(Vector2i(c.x, c.y - 1))
	var var2 := float(posmod(hash([seed_value, c]), 1000)) / 1000.0 < float(cfg["mid2_chance"])
	var vis: Array[String] = []
	for pl: String in planes:
		if pl == "fy" or pl == "fx":
			vis.append(pl)
	var prim_k := int((ks.keys() as Array)[0])
	if planes.has("flat") and planes.size() == 1:
		var ax := int(prims[prim_k]["axis"])
		_add("r%s_deck" % ("x" if ax == 0 else "y"), cx, cy, float(prims[prim_k]["hmax"]), 2, c)
		return "deck"
	if planes.has("flat"):
		_fail("flat with a plane in cell %s" % c)
		return "?"
	if vis.size() == 2:
		# a corner to corner crease: valley (highest wins: fy on the right) or hip (lowest wins)
		var fy_sum := 0.0
		var fx_sum := 0.0
		var nfy := 0
		var nfx := 0
		for i in SAMPLES.size():
			var s := SAMPLES[i].x + SAMPLES[i].y
			if sample_planes[i] == "fy":
				fy_sum += s
				nfy += 1
			elif sample_planes[i] == "fx":
				fx_sum += s
				nfx += 1
		var valley := fy_sum / maxf(1.0, float(nfy)) > fx_sum / maxf(1.0, float(nfx))
		var hidden := planes.size() > 2
		var m := minf(minf(height_at(cx - 0.5, cy - 0.5), height_at(cx + 0.5, cy - 0.5)), minf(height_at(cx - 0.5, cy + 0.5), height_at(cx + 0.5, cy + 0.5)))
		if valley:
			_add("val_top" if hidden else "val_mid", cx, cy, roundf(m), 2, c)
			return "val_top" if hidden else "val"
		if hidden and planes.has("bx") and planes.has("by") and not out_x and not out_ym:
			# the apex where a hip's two front slopes meet both back slopes of a wing: the back planes are out of
			# sight behind the crease, so the hip tile draws the cell as an inner hip
			_add("hip_mid", cx, cy, roundf(m), 2, c)
			return "hip"
		if hidden:
			_fail("hip with a hidden plane in cell %s" % c)
			return "?"
		if out_x and out_ym:
			_add("hip_eave", cx, cy, roundf(m), 2, c)
		elif not out_x and not out_ym:
			_add("hip_mid", cx, cy, roundf(m), 2, c)
		else:
			_fail("hip cell with one open side %s" % c)
			return "?"
		return "hip"
	if vis.is_empty():
		return "hidden"
	if vis.size() == 1 and planes.size() > 1:
		# a lone visible sample among hidden planes (a wing's slope just peeking out over the back slope of the main roof
		# at a valley end): a whole tile there would stand out above the roof as a floating slab
		var n_vis := 0
		for sp in sample_planes:
			if sp == vis[0]:
				n_vis += 1
		if n_vis <= 1 and not out_x and not out_ym:
			return "hidden"
	var pl: String = vis[0]
	prim_k = int(prim_of[pl])
	# the far edge of a hipped end: the end face's visible half cell, under a crease that falls away behind it
	var hp: Dictionary = prims[prim_k]
	var far_x := int(hp["axis"]) == 0 and bool(hp["hip_hi"]) and pl == "fx" and planes.has("by") and planes.size() == 2 and ks.size() == 1
	var far_y := int(hp["axis"]) == 1 and bool(hp["hip_lo"]) and pl == "fy" and planes.has("bx") and planes.size() == 2 and ks.size() == 1
	if far_x or far_y:
		var mf := minf(minf(height_at(cx - 0.5, cy - 0.5), height_at(cx + 0.5, cy - 0.5)), minf(height_at(cx - 0.5, cy + 0.5), height_at(cx + 0.5, cy + 0.5)))
		_add("hip_far_%s_%s" % ["x" if far_x else "y", "eave" if (out_x if far_x else out_ym) else "mid"], cx, cy, roundf(mf), 2, c)
		return "hip"
	var axis_s := "x" if pl == "fy" else "y"
	var peak := planes.size() > 1 and ((pl == "fy" and planes.has("by")) or (pl == "fx" and planes.has("bx")))
	if planes.size() > 1 and not peak:
		# a visible plane next to a hidden one (a crease the camera cannot see): the visible tile whole
		pass
	var eave := out_ym if pl == "fy" else out_x
	if not eave:  # a valley below the tile: the neighbour's plane slopes away from the shared edge (a hidden plane): the tile keeps its overhang
		var nb := at(cx, cy - 1.0) if pl == "fy" else at(cx + 1.0, cy)
		if not nb.is_empty() and String(nb[1]) == ("by" if pl == "fy" else "bx"):
			eave = true
	var endf := out_x if pl == "fy" else out_ym
	var m_low: float
	var h1 := _own_h(prim_k, cx - 0.5, cy - 0.5) if pl == "fy" else _own_h(prim_k, cx + 0.5, cy - 0.5)
	var h2 := _own_h(prim_k, cx + 0.5, cy - 0.5) if pl == "fy" else _own_h(prim_k, cx + 0.5, cy + 0.5)
	m_low = minf(h1, h2)
	var id := "r%s_" % axis_s
	if peak:
		if eave:
			_fail("peak at the eave %s" % c)
			return "?"
		id += "peak_end" if endf else "peak"
	elif eave and endf:
		id += "eave_end"
	elif eave:
		id += "eave"
	elif endf:
		id += "end"
	else:
		id += "mid2" if var2 else "mid"
	if peak:  # (the half row under the ridge is rendered about its own middle: a quarter cell below the cell's centre)
		cx += 0.25 if pl == "fx" else 0.0
		cy -= 0.25 if pl == "fy" else 0.0
	_add(id, cx, cy, roundf(m_low), 2, c, {"prim": prim_k})
	if prim_k == dominant and (id.ends_with("mid") or id.ends_with("mid2")):
		if roundf(m_low) >= 1.0:
			tiles.append({"cell": c, "m": roundf(m_low), "axis": axis_s})
	return "peak" if peak else "tile"


## Gable end walls: the cells whose +x (or -y) neighbour has no roof and whose edge is above the eave line.
func _walls(all_cells: Array[Vector2i]) -> void:
	for c in all_cells:
		var cx := float(c.x)
		var cy := float(c.y)
		if _face_open(c, true):
			var ha := height_at(cx + 0.45, cy - 0.5)
			var hb := height_at(cx + 0.45, cy + 0.5)
			var hm := height_at(cx + 0.45, cy)
			_wall("gx", cx + 0.5, cy, ha, hb, hm, c)
		if _face_open(c, false):
			# along x: rising toward -x is "up" (the frame of ridge y is turned: along grows toward -x)
			var ha2 := height_at(cx + 0.5, cy - 0.45)
			var hb2 := height_at(cx - 0.5, cy - 0.45)
			var hm2 := height_at(cx, cy - 0.45)
			_wall("gy", cx, cy - 0.5, ha2, hb2, hm2, c)


## True when the +x (or -y) side of cell `c` is a wall the camera can see: there is no roof next to it, or the roof next to
## it is lower there (a high gable end standing over a low wing: the wall column is drawn under the wing's tiles).
func _face_open(c: Vector2i, gx: bool) -> bool:
	if not covered(Vector2i(c.x + 1, c.y) if gx else Vector2i(c.x, c.y - 1)):
		return true
	var cx := float(c.x)
	var cy := float(c.y)
	for t in [-0.4, 0.0, 0.4]:
		var own := height_at(cx + 0.45, cy + t) if gx else height_at(cx + t, cy - 0.45)
		var nb := height_at(cx + 0.55, cy + t) if gx else height_at(cx + t, cy - 0.55)
		if own > nb + 0.3:
			return true
	return false


func _wall(prefix: String, u: float, v: float, ha: float, hb: float, hm: float, c: Vector2i) -> void:
	if maxf(ha, hb) < 0.25 and hm < 0.25:
		return
	var id := ""
	var m := 0.0
	if hm > maxf(ha, hb) + 0.25:
		m = roundf(minf(ha, hb))
		id = "%s_pk%d" % [prefix, int(m)]
		if m > float(cfg["wall_m"]) or m < 0.0:
			_fail("wall peak at %s" % c)
			return
	elif absf(ha - hb) < 0.25:
		if roundf(ha) >= 1.0 and roundf(ha) <= 3.0 and int(cfg["hmax"]) <= 3:
			m = roundf(ha)
			id = "%s_flat%d" % [prefix, int(m)]
		else:
			_fail("flat wall of height %.1f at %s" % [ha, c])
			return
	elif hb > ha:
		m = roundf(ha)
		id = "%s_up%d" % [prefix, int(m)]
	else:
		m = roundf(hb)
		id = "%s_dn%d" % [prefix, int(m)]
	if (id.contains("_up") or id.contains("_dn")) and (m < 0.0 or m > float(cfg["wall_m"])):
		_fail("wall step %s at %s" % [id, c])
		return
	_add(id, u, v, m, 0, c)


## Ridge caps along every ridge (and the edges of a flat deck) that is not under a higher roof.
func _caps(kinds: Dictionary, _seed_value: int) -> void:
	for k in prims.size():
		var pr: Dictionary = prims[k]
		var own: Rect2i = pr["own"]
		var axis := int(pr["axis"])
		var c0 := float(own.position.y if axis == 0 else own.position.x) - 0.5
		var c1 := float(own.end.y if axis == 0 else own.end.x) - 0.5
		var rc := (c0 + c1) / 2.0
		var hw := (c1 - c0) / 2.0
		var lines: Array[float] = []
		if hw > float(pr["hmax"]) + EPS:
			lines = [rc - (hw - float(pr["hmax"])), rc + (hw - float(pr["hmax"]))]
		else:
			lines = [rc]
		var top := minf(hw, float(pr["hmax"]))
		for line in lines:
			var a_lo := own.position.x if axis == 0 else own.position.y
			var a_hi := own.end.x if axis == 0 else own.end.y
			for a in range(a_lo, a_hi):
				var pt := Vector2(float(a), line) if axis == 0 else Vector2(line, float(a))
				var r := at(pt.x, pt.y)
				var mine := _prim_at(k, pt.x, pt.y)
				if r.is_empty() or mine.is_empty() or float(mine[0]) < top - 0.01 or float(r[0]) > float(mine[0]) + 0.01:
					continue
				# the visible end: +x for ridge x, -y for ridge y
				var nxt := Vector2i(a + 1, int(floor(line + 0.4999))) if axis == 0 else Vector2i(int(ceil(line - 0.4999)), a - 1)
				var cell := Vector2i(a, int(floor(line + 0.4999))) if axis == 0 else Vector2i(int(ceil(line - 0.4999)), a)
				if String(kinds.get(cell, "")) == "val_top":
					continue
				var endf := not covered(nxt)
				_add("r%s_cap%s" % ["x" if axis == 0 else "y", "_end" if endf else ""], pt.x, pt.y, top, 3, cell)


## Concave eave corners (valley meets the eaves of both roofs): one piece on the lattice corner.
func _corners(all_cells: Array[Vector2i], kinds: Dictionary) -> void:
	for c in all_cells:
		if String(kinds.get(c, "")) != "val":
			continue
		if covered(Vector2i(c.x + 1, c.y)) and covered(Vector2i(c.x, c.y - 1)) and not covered(Vector2i(c.x + 1, c.y - 1)):
			_add("val_corner", float(c.x) + 0.5, float(c.y) - 0.5, roundf(height_at(float(c.x) + 0.5, float(c.y) - 0.5)), 6, c)


## Dormers (family A and D) on the dominant roof's visible plane, chimney on the ridge.
func _dormers(tiles: Array[Dictionary], seed_value: int) -> void:
	dormers = 0
	if family != "A" and family != "D":
		return
	if ridge_length(dominant) < int(cfg["dormer_min_length"]) or tiles.is_empty():
		return
	# a dormer's roof runs back into the slope for its rise / the pitch; it must die in the plane, below the ridge
	var need := 0.45 + 1.2 / pitch + 0.35
	var need_small := 0.3 + 0.9 / pitch + 0.25  # (the small dormer2_ piece: 2.5 to 3 step slopes)
	var ok_tiles: Array[Dictionary] = []
	for t in tiles:
		if float(t["m"]) >= (1.0 if pitch >= 1.0 else 2.0) and float(t["m"]) + need <= top_of(dominant) + EPS:
			ok_tiles.append(t)
		elif float(t["m"]) >= 1.0 and float(t["m"]) + need_small <= top_of(dominant) + EPS:
			var ts := t.duplicate()
			ts["small"] = true
			ok_tiles.append(ts)
	tiles = ok_tiles
	if tiles.is_empty():
		return
	var want := 2 if ridge_length(dominant) >= 7 else 1
	var picks: Array[Dictionary] = []
	var rows := {}
	for t in tiles:
		var c: Vector2i = t["cell"]
		var a: int = c.x if String(t["axis"]) == "x" else c.y
		rows[a] = t
	var keys: Array = rows.keys()
	keys.sort()
	if keys.is_empty():
		return
	var lo: int = keys[0]
	var hi: int = keys[keys.size() - 1]
	var span := hi - lo
	var targets: Array[int] = []
	if want == 1:
		targets.append(lo + int(round(span * 0.3)))
	else:
		targets.append(lo + int(round(span * 0.2)))
		targets.append(lo + int(round(span * 0.8)))
	for t in targets:
		var best := keys[0] as int  # (cells can have negative coordinates)
		for a: int in keys:
			if absi(a - t) < absi(best - t):
				best = a
		if not picks.has(rows[best]):
			picks.append(rows[best])
	for t in picks:
		var c: Vector2i = t["cell"]
		_add(("dormer2_" if bool(t.get("small", false)) else "dormer_") + String(t["axis"]), float(c.x), float(c.y), float(t["m"]), 4, c)
		dormers += 1


func _chimney(seed_value: int) -> void:
	chimney = {}
	if float(posmod(hash([seed_value, "chimney"]), 1000)) / 1000.0 >= float(cfg["chimney_chance"]):
		return
	var pr: Dictionary = prims[dominant]
	var own: Rect2i = pr["own"]
	var axis := int(pr["axis"])
	var c0 := float(own.position.y if axis == 0 else own.position.x) - 0.5
	var c1 := float(own.end.y if axis == 0 else own.end.x) - 0.5
	var rc := (c0 + c1) / 2.0
	var a_lo := own.position.x if axis == 0 else own.position.y
	var a_hi := own.end.x if axis == 0 else own.end.y
	# a third of the way along from the far end (the camera sees the near end first)
	var a := a_lo + int(round(float(a_hi - a_lo - 1) * 0.3))
	var top := top_of(dominant)
	var line := rc
	var pt := Vector2(float(a), line) if axis == 0 else Vector2(line, float(a))
	if height_at(pt.x, pt.y) < top - 0.01:
		return
	var cell := Vector2i(a, int(floor(line + 0.4999))) if axis == 0 else Vector2i(int(ceil(line - 0.4999)), a)
	chimney = {"u": pt.x, "v": pt.y, "m": top, "cell": cell}
	_add("chimney", pt.x, pt.y, top, 5, cell)


# --- rules (tests) -----------------------------------------------------------------------------------------

## True when some roof is capped flat (wider than twice its rise cap).
func has_deck() -> bool:
	for p in pieces:
		if String(p["id"]).ends_with("_deck"):
			return true
	return false


## Problems with the plan against the owner's rules; empty when it is sound.
func check() -> Array[String]:
	var out: Array[String] = []
	for c: Vector2i in cells:
		if not covered(c):
			out.append("cell %s has no roof" % c)
	if prims.is_empty():
		out.append("no roof")
		return out
	if has_deck():
		out.append("the roof has a flat deck")
	var dt := top_of(dominant)
	var dl := ridge_length(dominant)
	for k in prims.size():
		if k == dominant:
			continue
		if top_of(k) > dt + EPS and prims.size() > 1:
			if dt > 1.0 + EPS:
				out.append("roof %d (top %.1f) is not lower than the dominant (top %.1f)" % [k, top_of(k), dt])
		var own_k: Rect2i = prims[k]["own"]
		var acr_k := own_k.size.y if int(prims[k]["axis"]) == 0 else own_k.size.x
		if int(prims[k]["axis"]) == int(prims[dominant]["axis"]) and not parallel_ok(ridge_length(k), acr_k, dl, dt):
			out.append("roof %d runs parallel to the dominant ridge and longer than the allowed share of it (%d of %d)" % [k, ridge_length(k), dl])
	for c: Vector2i in class_map:  # (game cell) a cell the plan leaves undrawn must not be seen
		if String(class_map[c]) == "hidden" and visible_from_camera(float(c.x), -float(c.y)):
			out.append("the undrawn cell %s can be seen" % c)
	# the dominant ridge must be the highest (and then the longest)
	for k in prims.size():
		if k != dominant and (top_of(k) > dt + EPS or (absf(top_of(k) - dt) < EPS and ridge_length(k) > dl)):
			out.append("roof %d outranks the dominant ridge" % k)
	return out


## True when the point (x, y) of the roof surface can be seen by the camera: no roof between it and the camera
## (the render frame: the camera looks from +x, -y and 30 degrees up; the height field is in steps of one cell).
func visible_from_camera(x: float, y: float) -> bool:
	var h := height_at(x, y)
	if h < 0.0:
		return false
	var z := h + 0.02
	var px := x
	var py := y
	for _i in 160:
		px += 0.612 * 0.05
		py -= 0.612 * 0.05
		z += 0.5 * 0.05 / pitch  # (the view direction is 0.612, -0.612, 0.5: 30 degrees up)
		var hh := height_at(px, py)
		if hh >= 0.0 and hh > z + 0.001:
			return false
	return true
