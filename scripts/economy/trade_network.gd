class_name TradeNetwork
extends RefCounted
## Simple trade prices between settlements (data/trade.json). No simulation: a price factor is a
## pure function of (world seed, node id, item, game time).
##
## Every settlement x item rolls a factor from a range each period (period_hours). The range
## depends on the settlement's role for the item: producer (cheap), importer (dear) or neutral,
## from its kind (city/town/village kind) and biome. The factor blends smoothly into the next
## period's roll over the last blend_fraction of each period, so prices never jump.
## The hero (trader career) buys where `best_trades` shows a low price and sells where it is high.
## `caravan_positions` gives deterministic, purely visual caravans between linked settlements.
##
## Nodes: {id, kind: city|town|village, village_kind: fishing|mining|farming|crossroads, biome, pos}.
## Edges: {a, b, distance}. Hero shops later multiply `price_factor()` into Economy prices.

const DATA_PATH := "res://data/trade.json"
const PRODUCER := "producer"
const IMPORTER := "importer"
const NEUTRAL := "neutral"

var cfg: Dictionary = {}
var seed_value: int = 0
var _nodes: Dictionary = {}  ## id -> node dict
var _node_ids: Array[String] = []
var _edges: Array = []
var _goods: Array[String] = []
var _roles: Dictionary = {}  ## node id -> {item -> role}


func _init(p_cfg: Dictionary = {}) -> void:
	cfg = p_cfg if not p_cfg.is_empty() else GameData.load_json(DATA_PATH)
	for g: String in (cfg.get("goods", {}) as Dictionary):
		_goods.append(g)


func setup(nodes: Array, edges: Array, p_seed: int) -> void:
	seed_value = p_seed
	_nodes.clear()
	_node_ids.clear()
	_roles.clear()
	_edges.clear()
	var sorted_nodes := nodes.duplicate()
	sorted_nodes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return String(a["id"]) < String(b["id"]))
	for nd: Dictionary in sorted_nodes:
		var id := String(nd["id"])
		_nodes[id] = nd
		_node_ids.append(id)
		_roles[id] = _roles_of(nd)
	for e: Dictionary in edges:
		if _nodes.has(String(e["a"])) and _nodes.has(String(e["b"])) and String(e["a"]) != String(e["b"]):
			_edges.append({"a": String(e["a"]), "b": String(e["b"]), "distance": maxf(1.0, float(e.get("distance", 1.0)))})


func node_ids() -> Array[String]:
	return _node_ids


func goods() -> Array[String]:
	return _goods


func has_node(id: String) -> bool:
	return _nodes.has(id)


func base_price(item_id: String) -> float:
	return float(((cfg.get("goods", {}) as Dictionary).get(item_id, {}) as Dictionary).get("base_price", 0.0))


func _roles_of(nd: Dictionary) -> Dictionary:
	var kind := String(nd.get("kind", "village"))
	var key := ("village_" + String(nd.get("village_kind", "crossroads"))) if kind == "village" else kind
	var kdef: Dictionary = (cfg.get("kinds", {}) as Dictionary).get(key, {})
	var out := {}
	for g in _goods:
		out[g] = NEUTRAL
	for g: String in kdef.get("imports", []):
		out[g] = IMPORTER
	for g: String in kdef.get("produces", []):
		out[g] = PRODUCER
	if kind != "city":
		for g: String in ((cfg.get("biomes", {}) as Dictionary).get(String(nd.get("biome", "")), {}) as Dictionary).get("produces", []):
			out[g] = PRODUCER
	return out


## "producer", "importer" or "neutral".
func role(node_id: String, item_id: String) -> String:
	if not _roles.has(node_id):
		return NEUTRAL
	return String((_roles[node_id] as Dictionary).get(item_id, NEUTRAL))


func range_of(role_name: String) -> Vector2:
	var r: Array = (cfg.get("ranges", {}) as Dictionary).get(role_name, [1.0, 1.0])
	return Vector2(float(r[0]), float(r[1]))


## Widest factor range any role can give (prices always stay inside it).
func factor_bounds() -> Vector2:
	var lo := 99.0
	var hi := 0.0
	for r: String in (cfg.get("ranges", {}) as Dictionary):
		var v := range_of(r)
		lo = minf(lo, v.x)
		hi = maxf(hi, v.y)
	return Vector2(lo, hi)


# ---- hashing -------------------------------------------------------------------------

## FNV-1a over the bytes of a string, continuing from `h` (64-bit wrap-around).
static func _fnv(h: int, s: String) -> int:
	for b in s.to_utf8_buffer():
		h = (h ^ int(b)) * 1099511628211
	return h


## Deterministic value in [0, 1) from the world seed, a node id, an item id and a period index.
static func roll01(p_seed: int, node_id: String, item_id: String, period: int) -> float:
	var h := _fnv(-3750763034362895579 ^ p_seed, node_id)
	h = _fnv(h ^ 0x5851F42D, item_id)
	h = _fnv(h, str(period))
	h ^= h >> 29
	h *= -4658895280553007687
	h ^= h >> 32
	return float(h & 0xFFFFFF) / 16777216.0


# ---- prices --------------------------------------------------------------------------

func period_seconds() -> float:
	return float(cfg.get("period_hours", 24)) * 3600.0


## The raw roll of one period (no blending).
func period_factor(node_id: String, item_id: String, period: int) -> float:
	var r := range_of(role(node_id, item_id))
	return lerpf(r.x, r.y, roll01(seed_value, node_id, item_id, period))


## Price multiplier at game time `time_s` (seconds). 1.0 for unknown node or item.
func price_factor(node_id: String, item_id: String, time_s: float) -> float:
	if not _nodes.has(node_id) or not _goods.has(item_id):
		return 1.0
	var per := period_seconds()
	var idx := int(floor(time_s / per))
	var frac := time_s / per - float(idx)
	var f := period_factor(node_id, item_id, idx)
	var blend := clampf(float(cfg.get("blend_fraction", 0.25)), 0.0, 1.0)
	if blend > 0.0 and frac > 1.0 - blend:
		var t := (frac - (1.0 - blend)) / blend
		t = t * t * (3.0 - 2.0 * t)
		f = lerpf(f, period_factor(node_id, item_id, idx + 1), t)
	return f


func price(node_id: String, item_id: String, time_s: float) -> float:
	if not _goods.has(item_id):
		return 0.0
	return base_price(item_id) * price_factor(node_id, item_id, time_s)


## The best things to buy at `from_node` and sell at another of `node_ids` (all nodes if empty),
## one entry per item (its best market), by profit per unit, best first. An entry:
## {item, buy_at, sell_at, buy_price, sell_price, margin} (margin = coins per unit).
func best_trades(from_node: String, node_ids_to_check: Array, limit: int, time_s: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not _nodes.has(from_node):
		return out
	var targets: Array = node_ids_to_check if not node_ids_to_check.is_empty() else _node_ids
	for g in _goods:
		var buy := price(from_node, g, time_s)
		var best := ""
		var best_price := 0.0
		for other: String in targets:
			if other == from_node or not _nodes.has(other):
				continue
			var p := price(other, g, time_s)
			if p > best_price:
				best_price = p
				best = other
		if best != "" and best_price > buy:
			out.append({"item": g, "buy_at": from_node, "sell_at": best, "buy_price": buy, "sell_price": best_price, "margin": best_price - buy})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["margin"]) > float(b["margin"]))
	if out.size() > limit:
		out.resize(limit)
	return out


# ---- visual caravans -----------------------------------------------------------------

## Deterministic caravans for a walker, no simulation: each one shuttles to and fro along one
## edge (a road between linked settlements). Returns [{id, from, to, progress}]; a caravan
## waiting at a settlement has progress 0 (or 1) and from/to as for its next/last leg.
func caravan_positions(time_s: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _edges.is_empty():
		return out
	var cc: Dictionary = cfg.get("caravans", {})
	var count := maxi(1, roundi(float(_node_ids.size()) * float(cc.get("per_node", 0.5))))
	var speed := float(cc.get("speed_tiles_per_sec", 1.0))
	var dwell := float(cc.get("dwell_seconds", 300))
	for i in count:
		var e: Dictionary = _edges[int(roll01(seed_value, "caravan", "edge", i) * float(_edges.size())) % _edges.size()]
		var leg := float(e["distance"]) / speed
		var cycle := 2.0 * (leg + dwell)
		var t := fposmod(time_s + roll01(seed_value, "caravan", "phase", i) * cycle, cycle)
		var a := String(e["a"])
		var b := String(e["b"])
		if t >= leg + dwell:
			t -= leg + dwell
			a = String(e["b"])
			b = String(e["a"])
		out.append({"id": i, "from": a, "to": b, "progress": clampf(t / leg, 0.0, 1.0)})
	return out


# ---- sample networks -----------------------------------------------------------------

## A made-up map for tests and tools/sim_trade.gd: scattered nodes joined by a minimum
## spanning tree plus a few short extra roads. Deterministic in `p_seed`.
static func sample_network(p_seed: int, cities: int = 3, towns: int = 6, villages: int = 8) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = p_seed ^ 0x7ADE
	var biomes: Array[String] = ["grassland", "forest", "hills", "swamp", "deadwood", "peaks"]
	var vkinds: Array[String] = ["fishing", "mining", "farming", "crossroads"]
	var nodes: Array = []
	var total := cities + towns + villages
	for i in total:
		var kind := "city" if i < cities else ("town" if i < cities + towns else "village")
		var nd := {"id": "%s%d" % [kind, i], "kind": kind, "biome": biomes[rng.randi() % biomes.size()]}
		if kind == "village":
			nd["village_kind"] = vkinds[(i - cities - towns) % vkinds.size()]
		var tries := 0
		var pos := Vector2i.ZERO
		while true:
			pos = Vector2i(rng.randi_range(0, 2400), rng.randi_range(0, 2400))
			var ok := true
			for o: Dictionary in nodes:
				if Vector2((o["pos"] as Vector2i) - pos).length() < 260.0:
					ok = false
			tries += 1
			if ok or tries > 200:
				break
		nd["pos"] = pos
		nodes.append(nd)
	var edges: Array = []
	var linked := {}
	var in_tree: Array[int] = [0]
	while in_tree.size() < total:
		var best := 1.0e18
		var ba := 0
		var bb := 0
		for a in in_tree:
			for b in total:
				if in_tree.has(b):
					continue
				var d := Vector2(((nodes[a] as Dictionary)["pos"] as Vector2i) - ((nodes[b] as Dictionary)["pos"] as Vector2i)).length()
				if d < best:
					best = d
					ba = a
					bb = b
		in_tree.append(bb)
		edges.append({"a": (nodes[ba] as Dictionary)["id"], "b": (nodes[bb] as Dictionary)["id"], "distance": best * 1.2})
		linked["%d_%d" % [mini(ba, bb), maxi(ba, bb)]] = true
	for a in total:
		for b in range(a + 1, total):
			var d2 := Vector2(((nodes[a] as Dictionary)["pos"] as Vector2i) - ((nodes[b] as Dictionary)["pos"] as Vector2i)).length()
			if d2 < 650.0 and not linked.has("%d_%d" % [a, b]) and rng.randf() < 0.5:
				linked["%d_%d" % [a, b]] = true
				edges.append({"a": (nodes[a] as Dictionary)["id"], "b": (nodes[b] as Dictionary)["id"], "distance": d2 * 1.2})
	return {"nodes": nodes, "edges": edges}
