class_name TownShapes
extends RefCounted
## Which shape a town gets, from its site (towns v2, docs/plans/towns_and_roads.md). Pure functions of the
## world seed through WorldSites (raw_ground, highways_near), tuned in data/world_sites.json towns.shapes.
##
## A candidate is {center, score, priority, axis, shape, fwd, side, dry_center, join}:
##   crossroads  two trade roads (straight city-to-city segments) cross or pass close, or two roads leave the
##               city one road starts at, one each side of it;
##   yjunction / tjunction  a second road leaves the same city: the town sits on the first road where it has gone
##               `fork_dist` from the city, the second joins it by a third street, leaning along the road (a Y, when
##               its direction from the fork is within y_lean of the road's) or straight across (a T);
##   lakefront   a lake lies across the road at `shore_dist` from the centre (a straight shoreline);
##   mining      a mountain face does (the foot of the range).
## fwd: +1 when the road's far city is towards +x (axis x) or +y (axis y); side: +-1 across the road,
## towards the lake, the rock face or the joining street.

const SHAPES: Array[String] = ["trader", "crossroads", "tjunction", "yjunction", "lakefront", "mining"]


static func cfg(ws: WorldSites) -> Dictionary:
	return (ws.town_config().get("shapes", {}) as Dictionary)


## The best shape candidate for the slot at `base` on the road a-b (direction `dir`), or {}.
static func pick(ws: WorldSites, a: Dictionary, b: Dictionary, base: Vector2, dir: Vector2, axis: String, home_min: float) -> Dictionary:
	var c := cfg(ws)
	if c.is_empty() or not bool(c.get("enabled", true)):
		return {}
	# A share of the slots (data shore_first) look for a shore or a mountain foot before a junction, so that lake and
	# mining towns are not all taken by junctions where a road passes both.
	var roll := float(hash([ws._g().world_seed, "shore_first", Vector2i(base.round())]) & 0xFFFF) / 65536.0
	if roll < float(c.get("shore_first", 0.0)):
		var sh := shore_candidate(ws, base, dir, axis, home_min)
		if not sh.is_empty():
			return sh
	var jn := junction_candidate(ws, a, b, base, dir, axis, home_min)
	if not jn.is_empty():
		return jn
	return shore_candidate(ws, base, dir, axis, home_min)


## A plain slot candidate made a crossroads or a Y-junction by a hash roll of the slot (data towns.shapes.bias: the share
## of otherwise plain towns that become each; with the natural T, lake and mining towns this makes about a quarter of
## all towns crossroads and a quarter Y). The second road of such a junction is not routed (a local spur).
static func biased(ws: WorldSites, key: String, cand: Dictionary) -> Dictionary:
	if cand.has("shape"):
		return cand
	var bias: Dictionary = cfg(ws).get("bias", {})
	if bias.is_empty():
		return cand
	var h := hash([ws._g().world_seed, "town_bias", key])
	var roll := float(h & 0xFFFF) / 65536.0
	var out := cand.duplicate()
	var cx := float(bias.get("crossroads", 0.0))
	var y := float(bias.get("yjunction", 0.0))
	if roll < cx:
		out["shape"] = "crossroads"
		out["fwd"] = 1
		out["side"] = 1
	elif roll < cx + y:
		out["shape"] = "yjunction"
		out["fwd"] = 1 if ((h >> 16) & 1) == 0 else -1
		out["side"] = 1 if ((h >> 17) & 1) == 0 else -1
	return out


# --- junctions -------------------------------------------------------------------------------------------

## A crossing or a fork of the road a-b with another trade road near `base`, as a town candidate, or {}.
## Only the road with the smaller pair key owns the junction (so it is one town, whoever asks first).
static func junction_candidate(ws: WorldSites, a: Dictionary, b: Dictionary, base: Vector2, dir: Vector2, axis: String, home_min: float) -> Dictionary:
	var c := cfg(ws)
	var reach := float(c.get("junction_reach", 340))
	var end_margin := float(c.get("junction_end_margin", 220))
	var fork_dist := float(c.get("fork_dist", 320))
	var y_lean := float(c.get("y_lean", 0.6))
	var min_cross := sin(deg_to_rad(float(c.get("cross_min_angle", 30))))
	var near_dist := float(c.get("near_dist", 220))
	var key1 := "%s|%s" % [str(a["id"]), str(b["id"])]
	var ca := Vector2(a["center"] as Vector2i)
	var cb := Vector2(b["center"] as Vector2i)
	var best := {}
	var best_d := 1e9
	var forks := {}  # side (+-1) -> the fork candidate of a road that leaves the same city on that side
	# Only another road that leaves a city of this one (a fork), or passes close enough to cross or join it
	# within `reach` of the slot, can make a junction here.
	var close := reach + near_dist + 16.0
	var wanted := func(n_a: Dictionary, n_b: Dictionary) -> bool:
		if n_a["id"] == a["id"] or n_b["id"] == a["id"] or n_a["id"] == b["id"] or n_b["id"] == b["id"]:
			return true
		return Geometry2D.get_closest_point_to_segment(base, Vector2(n_a["center"] as Vector2i), Vector2(n_b["center"] as Vector2i)).distance_to(base) <= close
	for hw: Dictionary in ws.highways_near(Rect2i(Vector2i(base) - Vector2i(int(reach), int(reach)), Vector2i(int(reach) * 2, int(reach) * 2)), wanted):
		var key2: String = hw["key"]
		if key2 == key1 or key1 > key2:
			continue
		var n1: Dictionary = hw["a"]
		var n2: Dictionary = hw["b"]
		var cc := Vector2(n1["center"] as Vector2i)
		var cd := Vector2(n2["center"] as Vector2i)
		var cand := {}
		var other := Vector2.ZERO
		var near_a: bool = n1["id"] == a["id"] or n2["id"] == a["id"]
		var near_b: bool = n1["id"] == b["id"] or n2["id"] == b["id"]
		if near_a or near_b:
			var city := ca if near_a else cb
			var far := cb if near_a else ca
			other = cd if (n1["id"] == a["id"] or n1["id"] == b["id"]) else cc
			var d1 := (far - city).normalized()
			var d2 := (other - city).normalized()
			var ang := absf(d1.angle_to(d2))
			if ang < deg_to_rad(float(c.get("fork_min_angle", 20))) or ang > deg_to_rad(float(c.get("fork_max_angle", 125))):
				continue
			if city.distance_to(far) < fork_dist + end_margin:
				continue
			var f := city + d1 * fork_dist
			# The second road leaves the first one at the fork: leaning along it (a Y, the stem on the far side from where
			# it leans) or straight across (a T).
			var to_other := other - f
			var along_c := (to_other.x if axis == "x" else to_other.y)
			var side_v := (to_other.y if axis == "x" else to_other.x)
			var shape := "yjunction" if absf(along_c) >= y_lean * absf(side_v) else "tjunction"
			var d1_along := (d1.x if axis == "x" else d1.y)
			var fwd_v := (1 if along_c >= 0.0 else -1) if shape == "yjunction" else (1 if d1_along >= 0.0 else -1)
			cand = {"at": f, "shape": shape, "fwd": fwd_v, "side": 1 if side_v >= 0.0 else -1, "join": key2, "d1fwd": 1 if d1_along >= 0.0 else -1}
			if not forks.has(cand["side"]) or (forks[cand["side"]]["at"] as Vector2).distance_to(base) > f.distance_to(base):
				forks[cand["side"]] = cand
		else:
			# Two roads that cross, or pass close without meeting (their routes merge into one trunk there).
			var cp := Geometry2D.get_closest_points_between_segments(ca, cb, cc, cd)
			var p1 := cp[0]
			var q1 := cp[1]
			var gap := p1.distance_to(q1)
			if gap > near_dist:
				continue
			var d1 := (cb - ca).normalized()
			var d2 := (cd - cc).normalized()
			var sin_a := absf(d1.cross(d2))
			if sin_a < min_cross and gap < 1.0:
				continue
			var ok := true
			for p: Vector2 in [ca, cb]:
				if p.distance_to(p1) < end_margin:
					ok = false
			for p: Vector2 in [cc, cd]:
				if p.distance_to(q1) < end_margin * 0.5:
					ok = false
			if not ok:
				continue
			var perp_axis := Vector2(0, 1) if axis == "x" else Vector2(1, 0)
			var side_sign := 1
			var shape := "crossroads"
			var fwd_sign := 1 if (d1.x if axis == "x" else d1.y) >= 0.0 else -1
			if gap >= 1.0:
				# Not a crossing: the other road joins from one side.
				var s_v := (q1 - p1).dot(perp_axis)
				side_sign = 1 if s_v >= 0.0 else -1
				# (a road that passes by at a steep angle becomes a crossing, a shallow one a Y where it merges)
				shape = "crossroads" if sin_a >= sin(deg_to_rad(float(c.get("pass_cross_angle", 50)))) else "yjunction"
				if shape == "yjunction":
					var away := d2 if d2.dot(perp_axis) * float(side_sign) >= 0.0 else -d2
					fwd_sign = 1 if (away.x if axis == "x" else away.y) >= 0.0 else -1
			cand = {"at": p1, "shape": shape, "fwd": fwd_sign, "side": side_sign, "join": key2}
		if cand.is_empty():
			continue
		var at: Vector2 = cand["at"]
		var dist := at.distance_to(base)
		if dist > reach or dist >= best_d:
			continue
		# Land under it: the best scoring spot within `slide` of the junction.
		var spot := _land_near(ws, at, axis, home_min, int(c.get("junction_slide", 60)))
		if spot.is_empty():
			continue
		best_d = dist
		best = {"center": spot["center"], "score": float(spot["score"]) + 1.0, "axis": axis, "shape": cand["shape"], "fwd": cand["fwd"], "side": cand["side"], "join": cand["join"], "junction": Vector2i(at.round())}
	# Roads leaving the city on both sides of this one: the fork is a crossroads (four arms).
	if forks.has(1) and forks.has(-1):
		var fa: Vector2 = forks[1]["at"]
		if fa.distance_to(base) <= reach:
			var spot := _land_near(ws, fa, axis, home_min, int(c.get("junction_slide", 60)))
			if not spot.is_empty():
				return {"center": spot["center"], "score": float(spot["score"]) + 1.0, "axis": axis, "shape": "crossroads", "fwd": forks[1]["d1fwd"], "side": 1,
					"join": "%s+%s" % [forks[1]["join"], forks[-1]["join"]], "junction": Vector2i(fa.round())}
	return best


static func _land_near(ws: WorldSites, at: Vector2, axis: String, home_min: float, slide: int) -> Dictionary:
	# The nearest spot (offsets every half `slide`, nearest first) with land under it.
	var offs: Array[Vector2i] = []
	var step := maxi(10, slide / 2)
	for dy in range(-slide, slide + 1, step):
		for dx in range(-slide, slide + 1, step):
			offs.append(Vector2i(dx, dy))
	offs.sort_custom(func(x: Vector2i, y: Vector2i) -> bool: return x.length_squared() < y.length_squared())
	for o in offs:
		var c := Vector2i((at + Vector2(o)).round())
		if Vector2(c).length() < home_min or Dungeons.is_dungeon(c) or c.x + ws.town_half() >= Dungeons.BASE_X:
			continue
		var s := ws.score_town(c, axis)
		if bool(s["ok"]):
			return {"center": c, "score": float(s["score"]) - 0.001 * Vector2(o).length()}
	return {}


# --- shores ----------------------------------------------------------------------------------------------

static func side_vec(axis: String, sd: int) -> Vector2i:
	return Vector2i(0, sd) if axis == "x" else Vector2i(sd, 0)


## A lakefront or mining spot near `base`, or {}: the shore (water) or rock face (mining) lies across the road at
## `shore_dist` from the centre and runs straight along it. Starting points are tried nearest the slot first (one
## scan out from each says whether water or rock comes first) and the first one that fits wins, so a slot with no
## shore near costs only the scans.
## `want` ("lakefront" or "mining") accepts only that shape, `offset` replaces the across-the-road search width (the home city's
## first towns look much further, see WorldSites.home_roles).
static func shore_candidate(ws: WorldSites, base: Vector2, dir: Vector2, axis: String, home_min: float, want: String = "", offset: int = -1, reach_override: float = -1.0) -> Dictionary:
	var c := cfg(ws)
	var g := ws._g()
	var perp := Vector2(-dir.y, dir.x)
	var slide := int(c.get("slide", 90))
	var off := int(c.get("offset", 360)) if offset < 0 else offset
	var off_step := maxi(10, int(c.get("offset_step", 60)))
	var scan_step := maxi(2, int(c.get("scan_step", 8)))
	var max_eval := int(c.get("max_eval", 6))
	var reach := float(c.get("reach", 400)) if reach_override < 0.0 else reach_override
	var scan_max := int(c.get("scan_max", 96))  # how far from a start the shore or the foot may be
	var starts: Array[Vector3i] = []  # (stray, ds, dp)
	for ds in [0, -slide / 2, slide / 2, -slide, slide]:
		for dp in range(-off, off + 1, off_step):
			starts.append(Vector3i(absi(ds) + absi(dp), ds, dp))
	starts.sort_custom(func(x: Vector3i, y: Vector3i) -> bool: return x.x < y.x)
	var evaluated := 0
	for st in starts:
		var c0 := Vector2i((base + dir * float(st.y) + perp * float(st.z)).round())
		if Vector2(c0).length() < home_min or Dungeons.is_dungeon(c0) or c0.x + ws.town_half() >= Dungeons.BASE_X:
			continue
		for sd in [-1, 1]:
			var sv := side_vec(axis, sd)
			var hit := -1
			var hit_tile := -1
			for d in range(8, scan_max, scan_step):
				var t := ws.raw_ground_in(g, c0 + sv * d)
				if t == WorldGenerator.Tile.GRASS:
					continue
				if t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.ROCK:
					hit = d
					hit_tile = t
				break
			if hit < 0:
				continue
			var shape := "lakefront" if hit_tile == WorldGenerator.Tile.WATER else "mining"
			if want != "" and shape != want:
				continue
			var sc: Dictionary = c.get(shape, {})
			var target_d := int(sc.get("shore_dist", 40))
			var c1 := c0 + sv * (hit - target_d)
			if Vector2(c1).length() < home_min:
				continue
			if absf((Vector2(c1) - base).dot(perp)) > reach:
				continue  # (a town stays within `reach` of its road)
			evaluated += 1
			if evaluated > max_eval:
				return {}
			if shore_score(ws, shape, c1, axis, sd, target_d, sc).is_empty():
				continue
			return {"center": c1, "score": 1.0 - 0.0004 * float(st.x), "axis": axis, "shape": shape, "fwd": 1 if (dir.x if axis == "x" else dir.y) >= 0.0 else -1,
				"side": sd, "dry_center": c1 - sv * int(sc.get("dry_back", 20))}
	return {}


## {score} when the site at `c` fits: dry land on the landward side and along the street, the target (water or rock)
## across at roughly `target_d` along five lines parallel to the road and beyond it.
static func shore_score(ws: WorldSites, shape: String, c: Vector2i, axis: String, sd: int, target_d: int, sc: Dictionary) -> Dictionary:
	var g := ws._g()
	var sv := side_vec(axis, sd)
	# u runs along the road: x for axis x, y for axis y.
	var uv := Vector2i(1, 0) if axis == "x" else Vector2i(0, 1)
	var target := WorldGenerator.Tile.WATER if shape == "lakefront" else WorldGenerator.Tile.ROCK
	var half := ws.town_half()
	var tol := int(sc.get("shore_tol", 7))
	var front_ok := 0
	var dev := 0.0
	for u in [-30, -15, 0, 15, 30]:
		var hit := -1
		for d in range(8, target_d + 3 * tol, 2):
			var t := ws.raw_ground_in(g, c + uv * u + sv * d)
			if t == WorldGenerator.Tile.GRASS:
				continue
			if t == target:
				hit = d
			break
		if hit >= 0 and absi(hit - target_d) <= tol:
			front_ok += 1
			dev += absf(float(hit - target_d))
	if front_ok < int(sc.get("front_min", 4)):
		return {}
	# Dry land landward and along the street; the target beyond the shore.
	var bad := 0
	var n := 0
	var beyond := 0
	var beyond_n := 0
	for du in range(-half, half + 1, 12):
		for dv in range(-half, half + 1, 12):
			var off := uv * du + sv * dv
			var cell := c + off
			var t := ws.raw_ground_in(g, cell)
			if dv < target_d - tol * 2:
				n += 1
				if t != WorldGenerator.Tile.GRASS:
					bad += 1
	for du in range(-half, half + 1, 12):
		for dv in range(target_d + tol + 6, target_d + 60, 12):
			beyond_n += 1
			if ws.raw_ground_in(g, c + uv * du + sv * dv) == target:
				beyond += 1
	if float(bad) > float(maxi(n, 1)) * float(sc.get("bad_share", 0.0)) or beyond_n == 0 or float(beyond) / float(beyond_n) < float(sc.get("beyond_share", 0.7)):
		return {}
	var strip := int(ws.town_config().get("strip_half", 12))
	for u in range(-half, half + 1, 6):
		for v in range(-strip, strip + 1, 6):
			if ws.raw_ground_in(g, c + uv * u + sv * v) != WorldGenerator.Tile.GRASS:
				return {}
	return {"score": 1.0 - 0.01 * dev / maxf(1.0, float(front_ok)) + 0.2 * float(beyond) / float(beyond_n)}
