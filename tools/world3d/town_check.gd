extends SceneTree
## What is wrong with the settlements that the generator makes (world rebuild S3-08). Run:
##   Godot --headless --path . --script res://tools/world3d/town_check.gd -- [--seeds=7,9,12] [--tiers=city,town,village] [--layout=9]
## One line per rule and settlement, PASS or FAIL with what is wrong, then the views in which most is to be drawn. Ends with 1 on a fail.
## The weights are what the finished buildings, the kit's houses and the pieces have by themselves: the real number is measured in the game.

const SITES := {"city": ["river", "coast", "plain"], "town": ["plain"], "village": ["plain"]}
const SHAPES: Array[String] = ["trader", "crossroads", "tjunction", "yjunction", "lakefront", "mining"]
const SERVICES := {"city": ["bank", "tavern", "inn", "blacksmith", "hospital", "stables", "general_store"], "town": ["tavern", "blacksmith"], "village": ["tavern"]}
const PACE := 2.6  # cells a second: the hero's walk
const LONGEST := 60.0  # seconds from the square to a service
const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const VIEW := Vector2(8.5, 15.5)  # half of what the screen shows, in units along its own axes
const GROUP: Array[String] = ["house", "shack"]  # may stand three times with the same finished building

var _fails := {}  # rule -> how many settlements fail it
var _seen := {}


func _initialize() -> void:
	var o := {}
	for a in OS.get_cmdline_user_args():
		o[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1)
	var t0 := Time.get_ticks_msec()
	BuildingShape.set_layout_version(int(o.get("layout", SettlementLayout.NEW_LOTS)))
	var n := 0
	for tier: String in String(o.get("tiers", o.get("tier", "city,town,village"))).split(","):
		for s: String in String(o.get("seeds", "7,9,12")).split(","):
			var seed_value := int(s)
			var site: String = SITES[tier][seed_value % SITES[tier].size()]
			var shape: String = SHAPES[seed_value % SHAPES.size()] if tier == "town" else ""
			_check_one("%s %s %d" % [tier, shape if shape != "" else site, seed_value], _made(tier, site, seed_value, shape))
			n += 1
	print("\n%d settlements in %.1f s" % [n, (Time.get_ticks_msec() - t0) / 1000.0])
	for rule: String in _seen:
		print("  %-12s %s" % [rule, "PASS" if not _fails.has(rule) else "FAIL in %d of %d" % [_fails[rule], n]])
	quit(1 if not _fails.is_empty() else 0)


static func _made(tier: String, site: String, seed_value: int, shape: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	if tier == "town":
		data = SettlementLayout.town_data(data, {"axis": "x" if seed_value % 2 == 0 else "y", "shape": shape, "side": 1, "fwd": 1})
	return SettlementLayout.generate(seed_value, tier, SettlementSite.synthetic(site, SettlementLayout.site_size_for(tier, data), seed_value), data)


func _say(rule: String, tag: String, wrong: Array) -> void:
	_seen[rule] = true
	if not wrong.is_empty():
		_fails[rule] = int(_fails.get(rule, 0)) + 1
		print("FAIL %-12s %s: %s%s" % [rule, tag, ", ".join(wrong.slice(0, 8)), " and %d more" % (wrong.size() - 8) if wrong.size() > 8 else ""])


func _check_one(tag: String, lay: SettlementLayout) -> void:
	print("\n== %s: %d buildings, %d lamps, light %.2f" % [tag, lay.buildings.size(), lay.lamps.size(), lay.light_score])
	_say("plan", tag, Array(lay.problems))
	_say("models", tag, _models(lay))
	_say("overlap", tag, _overlap(lay))
	var way := _walked(lay)
	_say("doors", tag, lay.buildings.filter(func(b: Dictionary) -> bool: return not _near_door(lay, b, way)).map(func(b: Dictionary) -> String: return "%s at %s" % [b.type, b.door]))
	_say("services", tag, _services(lay, way))
	_say("repeats", tag, _repeats(lay))
	_say("light", tag, [] if lay.light_score >= 0.55 or not tag.begins_with("city") else ["only %.2f of the views have one strong light" % lay.light_score])
	_say("yards", tag, _yards(lay))
	if lay.gates.any(func(g: Dictionary) -> bool: return String(g.type) in ["gate", "castle_gate"]):
		_say("gates", tag, _gates(lay))
	if lay.open_city:
		_say("trees", tag, _trees(lay))
	_views(lay)


## An arch spans every gate (WallLayer.plan): it lies straight and has a tower or a gatehouse at both ends.
func _gates(lay: SettlementLayout) -> Array:
	var towers := {}
	for t: Dictionary in lay.towers:
		var r: Rect2i = t.rect
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				towers[Vector2i(x, y)] = true
	var bad := []
	for g: Dictionary in lay.gates:
		if not String(g.type) in ["gate", "castle_gate"] or (g.members as Array).is_empty():
			continue
		var r := Rect2i(lay.cell(int(g.members[0])), Vector2i.ONE)
		for j in g.members:
			r = r.merge(Rect2i(lay.cell(int(j)), Vector2i.ONE))
		var way := Vector2i(1, 0) if r.size.x > r.size.y else Vector2i(0, 1)
		var straight := mini(r.size.x, r.size.y) == 1 and maxi(r.size.x, r.size.y) in range(5, 10)
		if not straight or not towers.has(r.position - way) or not towers.has(r.end - Vector2i.ONE + way):
			bad.append("%s %s%s" % [g.type, r, "" if straight else " not straight"])
	return bad


## A finished building whose files are there, or a house for which the kit has every piece.
func _models(lay: SettlementLayout) -> Array:
	var bad := {}
	for b: Dictionary in lay.buildings:
		var id := String(b.get("set", ""))
		if id != "":
			if not id in SetCatalogue.ids():
				bad["%s is no finished building" % id] = true
		elif String(b.type) != "castle":
			for lack in KitHouse.lacks(_standing(lay, b)):
				bad["%s lacks %s" % [b.type, lack]] = true
	return bad.keys()


## A house of the plan as SettlementTown hands it to the view.
static func _standing(lay: SettlementLayout, sb: Dictionary) -> Dictionary:
	var b := {"id": sb.type, "type": sb.type, "sid": lay.buildings.find(sb), "rect": sb.rect, "door": sb.door, "door_front": lay.street_front(sb), "sign": "",
		"door_side": SettlementTown.FACING_SIDE.get(str(sb.facing), "+y"), "stories": 1, "box_stories": maxi(1, int(sb.get("stories", 1))), "district": str(sb.get("district", "")),
		"vseed": lay.seed_value, "placeholder": true}
	for k: String in ["shape", "parts", "notches", "yard", "style", "skin", "dress", "lot", "yard_kind"]:
		if sb.has(k):
			b[k] = sb[k]
	return b


## Trees and bushes of the town in a street, or in a house.
func _trees(lay: SettlementLayout) -> Array:
	var out := []
	var codes := SettlementPlanting.new(lay).codes
	for i in codes.size():
		if SettlementPlanting.is_blocking(codes[i]) and (lay.occupant[i] != 0 or lay.is_street_kind(lay.kind[i])):
			out.append("one at %s" % lay.cell(i))
	return out


func _overlap(lay: SettlementLayout) -> Array:
	var out := []
	for i in lay.buildings.size():
		var r: Rect2i = lay.buildings[i].rect
		for j in i:
			if r.intersects(lay.buildings[j].rect):
				out.append("%s on %s at %s" % [lay.buildings[i].type, lay.buildings[j].type, r.position])
	return out


## Steps from the square along streets to every street cell.
static func _walked(lay: SettlementLayout) -> Dictionary:
	var next: Array[Vector2i] = []
	var from: Rect2i = lay.plazas[0].rect if not lay.plazas.is_empty() else Rect2i(Vector2i(lay.centre), Vector2i.ONE).grow(6)
	var seen := {}
	for y in range(from.position.y, from.end.y):
		for x in range(from.position.x, from.end.x):
			var c := Vector2i(x, y)
			if lay.has(c) and lay.is_street_kind(lay.kind[lay.idx(c)]):
				seen[c] = 0
				next.append(c)
	while not next.is_empty():
		var after: Array[Vector2i] = []
		for c in next:
			for d in SIDES:
				var n := c + d
				if not seen.has(n) and lay.has(n) and lay.is_street_kind(lay.kind[lay.idx(n)]):
					seen[n] = int(seen[c]) + 1
					after.append(n)
		next = after
	return seen


func _near_door(lay: SettlementLayout, b: Dictionary, way: Dictionary) -> bool:
	return way.has(lay.street_front(b)) or b.type in ["farmhouse", "barn"]


func _services(lay: SettlementLayout, way: Dictionary) -> Array:
	var out := []
	for type: String in SERVICES[lay.tier]:
		var best := 1 << 30
		for b: Dictionary in lay.buildings:
			if b.type == type:
				best = mini(best, int(way.get(lay.street_front(b), 1 << 30)))
		if best == 1 << 30:
			out.append("no %s" % type)
		elif best / PACE > LONGEST:
			out.append("%s is %.0f s away" % [type, best / PACE])
	return out


func _repeats(lay: SettlementLayout) -> Array:
	var many := {}
	for b: Dictionary in lay.buildings:
		if String(b.get("set", "")) != "":
			many[[b.set, b.type]] = int(many.get([b.set, b.type], 0)) + 1
	return many.keys().filter(func(k: Array) -> bool: return many[k] > (3 if k[1] in GROUP else 2)).map(func(k: Array) -> String: return "%s %d times" % [k[0], many[k]])


func _yards(lay: SettlementLayout) -> Array:
	return lay.buildings.filter(func(b: Dictionary) -> bool: return b.has("lot") and lay.yard_cells(b).is_empty()).map(func(b: Dictionary) -> String: return "%s at %s has none" % [b.type, b.door])


## The five street views with most houses, yards and lamps.
func _views(lay: SettlementLayout) -> void:
	var all := []
	var step := 6
	for y in range(0, lay.size.y, step):
		for x in range(0, lay.size.x, step):
			var c := Vector2i(x, y)
			if not lay.is_street_kind(lay.kind[lay.idx(c)]):
				continue
			var houses := 0
			for b: Dictionary in lay.buildings:
				if _shown(c, (b.rect as Rect2i).get_center()):
					houses += 1
			var lamps := lay.lamps.filter(func(l: Dictionary) -> bool: return _shown(c, l.cell)).size()
			all.append([houses, lamps, c])
	all.sort_custom(func(a: Array, b: Array) -> bool: return a[0] * 100 + a[1] > b[0] * 100 + b[1])
	print("   most to draw: " + ", ".join(all.slice(0, 5).map(func(v: Array) -> String: return "%s (%d houses, %d lamps)" % [v[2], v[0], v[1]])))


func _shown(from: Vector2i, c: Vector2i) -> bool:
	var d := Vector2(c - from)
	return absf(d.x - d.y) * 0.7071 <= VIEW.x + 4.0 and absf(d.x + d.y) * 0.7071 <= VIEW.y + 6.0
