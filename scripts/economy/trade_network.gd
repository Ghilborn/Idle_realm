class_name TradeNetwork
extends RefCounted
## Headless trade simulation between abstract settlement nodes (data/trade.json).
##
## Nodes: {id, kind: city|town|village, village_kind: fishing|mining|farming|crossroads (villages),
## biome, pos: Vector2i}. Edges: {a, b, distance}. Each node produces and consumes goods by kind
## and biome; a good's price at a node is base_price x factor(stock) (scarce -> dear), always
## inside [factor_min, factor_max]. Abstract caravans buy where cheap and sell where dear along
## edges, which moves stock and so moves prices. Hero shops later multiply `price_factor()` in.
##
## `step(delta)` takes game seconds. The world is advanced in fixed ticks (tick_seconds), so one
## big step equals many small ones; offline catch-up is capped at max_catchup_hours of ticks
## (the economy has settled long before that). Randomness comes only from the network's own
## seeded RandomNumberGenerator, whose state is saved.

const DATA_PATH := "res://data/trade.json"

var cfg: Dictionary = {}
var seed_value: int = 0
var time: float = 0.0  ## game seconds simulated so far
var units_moved: float = 0.0
var trips_total: int = 0

var _rng := RandomNumberGenerator.new()
var _goods: Array[String] = []
var _nodes: Dictionary = {}  ## id -> state dict (see _make_node)
var _node_ids: Array[String] = []
var _edges: Array = []  ## [{a, b, distance}]
var _adj: Dictionary = {}  ## id -> [{to, dist}]
var _next_hop: Dictionary = {}  ## from id -> {to id -> first hop id}
var _base: Dictionary = {}  ## item id -> base price
var _inb: Dictionary = {}  ## node id -> {item id -> units on the way}
var _dist: Dictionary = {}  ## from id -> {to id -> shortest road distance}
var _caravans: Array[Caravan] = []
var _acc: float = 0.0  ## seconds not yet turned into a tick
var _ticks: int = 0

# cached config
var _tick: float = 120.0
var _el: float = 0.8
var _fmin: float = 0.35
var _fmax: float = 3.0
var _floor: float = 0.05
var _smooth: float = 0.01  ## share of the gap the shown price closes each tick
var _dem_el: float = 0.5
var _sup_el: float = 0.4
var _noise_amp: float = 0.15
var _noise_every: int = 180
var _noise_pull: float = 0.3


func _init(p_cfg: Dictionary = {}) -> void:
	cfg = p_cfg if not p_cfg.is_empty() else GameData.load_json(DATA_PATH)
	_cache_cfg()


func _cache_cfg() -> void:
	_tick = float(cfg.get("tick_seconds", 120))
	var pr: Dictionary = cfg.get("price", {})
	_el = float(pr.get("elasticity", 0.8))
	_fmin = float(pr.get("factor_min", 0.35))
	_fmax = float(pr.get("factor_max", 3.0))
	_floor = float(pr.get("empty_floor", 0.05))
	var fb: Dictionary = cfg.get("feedback", {})
	_dem_el = float(fb.get("demand_elasticity", 0.5))
	_sup_el = float(fb.get("supply_elasticity", 0.4))
	_smooth = clampf(_tick / (float(pr.get("smoothing_hours", 10)) * 3600.0), 0.0, 1.0)
	var nz: Dictionary = cfg.get("noise", {})
	_noise_amp = float(nz.get("amplitude", 0.15))
	_noise_pull = float(nz.get("pull", 0.3))
	_noise_every = maxi(1, roundi(float(nz.get("period_hours", 6)) * 3600.0 / _tick))
	_goods.clear()
	_base.clear()
	for g: String in (cfg.get("goods", {}) as Dictionary):
		_goods.append(g)
		_base[g] = float(((cfg["goods"] as Dictionary)[g] as Dictionary).get("base_price", 0.0))


## Sets up the network. Same seed and input give the same economy.
func setup(nodes: Array, edges: Array, p_seed: int) -> void:
	seed_value = p_seed
	_rng.seed = p_seed
	time = 0.0
	_acc = 0.0
	_ticks = 0
	units_moved = 0.0
	trips_total = 0
	_build_graph(nodes, edges)
	var spread := float((cfg.get("stock", {}) as Dictionary).get("start_spread", 0.3))
	for id in _node_ids:
		var n: Dictionary = _nodes[id]
		for g in _goods:
			var t := float((n["target"] as Dictionary)[g])
			(n["stock"] as Dictionary)[g] = t * (1.0 + _rng.randf_range(-spread, spread))
	_reset_smoothed()
	_make_caravans()
	_rebuild_inbound()


func _build_graph(nodes: Array, edges: Array) -> void:
	_nodes.clear()
	_node_ids.clear()
	_edges.clear()
	_adj.clear()
	var sorted_nodes := nodes.duplicate()
	sorted_nodes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return String(a["id"]) < String(b["id"]))
	for nd: Dictionary in sorted_nodes:
		var id := String(nd["id"])
		_nodes[id] = _make_node(nd)
		_node_ids.append(id)
		_adj[id] = []
	for e: Dictionary in edges:
		var a := String(e["a"])
		var b := String(e["b"])
		if not _nodes.has(a) or not _nodes.has(b) or a == b:
			continue
		var d := maxf(1.0, float(e.get("distance", 1.0)))
		_edges.append({"a": a, "b": b, "distance": d})
		(_adj[a] as Array).append({"to": b, "dist": d})
		(_adj[b] as Array).append({"to": a, "dist": d})
	_compute_next_hops()


func _kind_key(nd: Dictionary) -> String:
	var kind := String(nd.get("kind", "village"))
	if kind == "village":
		return "village_" + String(nd.get("village_kind", "crossroads"))
	return kind


func _make_node(nd: Dictionary) -> Dictionary:
	var kinds: Dictionary = cfg.get("kinds", {})
	var def: Dictionary = kinds.get(_kind_key(nd), kinds.get("village_crossroads", {}))
	var biome_def: Dictionary = (cfg.get("biomes", {}) as Dictionary).get(String(nd.get("biome", "")), {})
	var prod := {}
	var cons := {}
	for g in _goods:
		prod[g] = float((def.get("produce", {}) as Dictionary).get(g, 0.0))
		cons[g] = float((def.get("consume", {}) as Dictionary).get(g, 0.0))
		prod[g] = float(prod[g]) * float((biome_def.get("mult", {}) as Dictionary).get(g, 1.0))
		if String(nd.get("kind", "")) != "city":
			prod[g] = float(prod[g]) + float((biome_def.get("add", {}) as Dictionary).get(g, 0.0))
	var sc: Dictionary = cfg.get("stock", {})
	var target := {}
	var cap := {}
	var stock := {}
	var mult := {}
	for g in _goods:
		var flow := maxf(float(prod[g]), float(cons[g]))
		target[g] = maxf(float(sc.get("min_target", 30)), float(sc.get("target_hours", 24)) * flow)
		cap[g] = float(target[g]) * float(sc.get("cap_mult", 3.0))
		stock[g] = float(target[g])
		mult[g] = 1.0
	var p: Variant = nd.get("pos", Vector2i.ZERO)
	return {"id": String(nd["id"]), "kind": String(nd.get("kind", "village")), "village_kind": String(nd.get("village_kind", "")), "biome": String(nd.get("biome", "")), "pos": p, "prod": prod, "cons": cons, "target": target, "cap": cap, "stock": stock, "mult": mult, "pf": {}}


func _compute_next_hops() -> void:
	var inf := 1.0e18
	var n := _node_ids.size()
	var dist: Array = []
	var nxt: Array = []
	for i in n:
		var row: Array[float] = []
		var nrow: Array[int] = []
		row.resize(n)
		row.fill(inf)
		nrow.resize(n)
		nrow.fill(-1)
		row[i] = 0.0
		nrow[i] = i
		dist.append(row)
		nxt.append(nrow)
	var index := {}
	for i in n:
		index[_node_ids[i]] = i
	for e: Dictionary in _edges:
		var a: int = index[e["a"]]
		var b: int = index[e["b"]]
		var d := float(e["distance"])
		if d < float((dist[a] as Array)[b]):
			(dist[a] as Array)[b] = d
			(dist[b] as Array)[a] = d
			(nxt[a] as Array)[b] = b
			(nxt[b] as Array)[a] = a
	for k in n:
		for i in n:
			var dik: float = (dist[i] as Array)[k]
			if dik >= inf:
				continue
			for j in n:
				var nd2: float = dik + float((dist[k] as Array)[j])
				if nd2 < float((dist[i] as Array)[j]):
					(dist[i] as Array)[j] = nd2
					(nxt[i] as Array)[j] = (nxt[i] as Array)[k]
	_next_hop.clear()
	_dist.clear()
	for i in n:
		var m := {}
		var dm := {}
		for j in n:
			var h: int = (nxt[i] as Array)[j]
			if h >= 0 and i != j:
				m[_node_ids[j]] = _node_ids[h]
				dm[_node_ids[j]] = (dist[i] as Array)[j]
		_next_hop[_node_ids[i]] = m
		_dist[_node_ids[i]] = dm


func _make_caravans() -> void:
	_caravans.clear()
	var cc: Dictionary = cfg.get("caravans", {})
	var count := maxi(1, roundi(float(_node_ids.size()) * float(cc.get("per_node", 0.6))))
	if _node_ids.is_empty():
		return
	var weights: Dictionary = cc.get("home_weight", {})
	var seq: Array[String] = []
	for id in _node_ids:
		for _i in maxi(1, int(weights.get(String((_nodes[id] as Dictionary)["kind"]), 1))):
			seq.append(id)
	var caps: Dictionary = cc.get("capacity", {})
	var retry := float(cc.get("retry_seconds", 1800))
	for i in count:
		var c := Caravan.new()
		c.id = i
		c.home = seq[i % seq.size()]
		c.from_id = c.home
		c.to_id = c.home
		c.dest = c.home
		c.capacity = int(caps.get(String((_nodes[c.home] as Dictionary)["kind"]), 40))
		c.wait_left = _rng.randf_range(0.0, retry)
		_caravans.append(c)


# ---- queries -------------------------------------------------------------------------

func node_ids() -> Array[String]:
	return _node_ids


func goods() -> Array[String]:
	return _goods


func has_node(id: String) -> bool:
	return _nodes.has(id)


func base_price(item_id: String) -> float:
	return float(_base.get(item_id, 0.0))


func stock(node_id: String, item_id: String) -> float:
	if not _nodes.has(node_id):
		return 0.0
	return float(((_nodes[node_id] as Dictionary)["stock"] as Dictionary).get(item_id, 0.0))


func target(node_id: String, item_id: String) -> float:
	if not _nodes.has(node_id):
		return 0.0
	return float(((_nodes[node_id] as Dictionary)["target"] as Dictionary).get(item_id, 0.0))


func _factor_at(t: float, s: float) -> float:
	return clampf(pow(t / maxf(s, t * _floor), _el), _fmin, _fmax)


## Local price multiplier for an item at a node (1.0 = base price; 1.0 for unknown node/item).
## A later wave multiplies this into Economy.buy_price / sell_price.
func price_factor(node_id: String, item_id: String) -> float:
	if not _nodes.has(node_id) or not _goods.has(item_id):
		return 1.0
	return float(((_nodes[node_id] as Dictionary)["pf"] as Dictionary)[item_id])


## The price factor stock alone would give right now (the shown price lags this by smoothing_hours).
func raw_factor(node_id: String, item_id: String) -> float:
	if not _nodes.has(node_id) or not _goods.has(item_id):
		return 1.0
	var n: Dictionary = _nodes[node_id]
	return _factor_at(float((n["target"] as Dictionary)[item_id]), float((n["stock"] as Dictionary)[item_id]))


func _reset_smoothed() -> void:
	for id in _node_ids:
		var n: Dictionary = _nodes[id]
		for g in _goods:
			(n["pf"] as Dictionary)[g] = raw_factor(id, g)


## Price in coins at the node (base price x factor), 0 for goods the network does not trade.
func price(node_id: String, item_id: String) -> float:
	if not _goods.has(item_id):
		return 0.0
	return base_price(item_id) * price_factor(node_id, item_id)


func factor_bounds() -> Vector2:
	return Vector2(_fmin, _fmax)


## One entry per caravan, for placing walkers: {id, state, from, to, progress, cargo}.
func caravan_views() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for c in _caravans:
		out.append(c.view())
	return out


func caravan_count() -> int:
	return _caravans.size()


func caravan_at(i: int) -> Caravan:
	return _caravans[i]


func total_stock(item_id: String) -> float:
	var s := 0.0
	for id in _node_ids:
		s += stock(id, item_id)
	return s


# ---- simulation ----------------------------------------------------------------------

## Advances the economy by `delta` game seconds.
func step(delta: float) -> void:
	if delta <= 0.0 or _node_ids.is_empty():
		return
	_acc += delta
	var n := int((_acc + 0.001) / _tick)  # (the epsilon keeps many small steps equal to one big one)
	_acc -= float(n) * _tick
	var cap_ticks := roundi(float(cfg.get("max_catchup_hours", 96)) * 3600.0 / _tick)
	if n > cap_ticks:
		time += float(n - cap_ticks) * _tick  # (time passes; the settled economy is not replayed)
		n = cap_ticks
	for _i in n:
		_tick_once()


func _tick_once() -> void:
	var dt_h := _tick / 3600.0
	_ticks += 1
	if _ticks % _noise_every == 0 and _noise_amp > 0.0:
		_update_noise()
	for id in _node_ids:
		var n: Dictionary = _nodes[id]
		var stock_d: Dictionary = n["stock"]
		var prod: Dictionary = n["prod"]
		var cons: Dictionary = n["cons"]
		var tgt: Dictionary = n["target"]
		var cap: Dictionary = n["cap"]
		var mult: Dictionary = n["mult"]
		for g in _goods:
			var p: float = prod[g]
			var c: float = cons[g]
			if p == 0.0 and c == 0.0:
				continue
			var s: float = stock_d[g]
			var f := _factor_at(float(tgt[g]), s)
			var net := p * float(mult[g]) * pow(f, _sup_el) - c * pow(f, -_dem_el)
			stock_d[g] = clampf(s + net * dt_h, 0.0, float(cap[g]))
	for c in _caravans:
		_advance_caravan(c, _tick)
	for id in _node_ids:  # shown prices follow stock with a lag
		var n2: Dictionary = _nodes[id]
		var pf: Dictionary = n2["pf"]
		var st: Dictionary = n2["stock"]
		var tg: Dictionary = n2["target"]
		for g in _goods:
			var cur: float = pf[g]
			pf[g] = cur + (_factor_at(float(tg[g]), float(st[g])) - cur) * _smooth
	time += _tick


func _update_noise() -> void:
	for id in _node_ids:
		var mult: Dictionary = (_nodes[id] as Dictionary)["mult"]
		var prod: Dictionary = (_nodes[id] as Dictionary)["prod"]
		for g in _goods:
			if float(prod[g]) == 0.0:
				continue
			var m: float = mult[g]
			m += (1.0 - m) * _noise_pull + _rng.randf_range(-_noise_amp, _noise_amp) * 0.5
			mult[g] = clampf(m, 1.0 - _noise_amp * 2.0, 1.0 + _noise_amp * 2.0)


func _advance_caravan(c: Caravan, dt: float) -> void:
	var cc: Dictionary = cfg.get("caravans", {})
	var speed := float(cc.get("speed_tiles_per_sec", 0.5))
	var load_s := float(cc.get("load_seconds", 300))
	var retry := float(cc.get("retry_seconds", 1800))
	var rem := dt
	var guard := 0
	while rem > 0.0 and guard < 64:
		guard += 1
		if c.state == Caravan.IDLE:
			if c.wait_left > rem:
				c.wait_left -= rem
				return
			rem -= c.wait_left
			c.wait_left = 0.0
			if not _plan(c):
				c.wait_left = retry
		else:
			var need := (1.0 - c.progress) * c.distance / speed
			if need > rem:
				c.progress += rem * speed / c.distance
				return
			rem -= need
			if _arrive(c):
				c.wait_left = load_s


## Goods on their way to a node (caravans already loaded), kept up to date as they leave and arrive.
func _inbound(node_id: String, item_id: String) -> float:
	return float((_inb[node_id] as Dictionary).get(item_id, 0.0))


func _add_inbound(node_id: String, item_id: String, qty: float) -> void:
	var d: Dictionary = _inb[node_id]
	d[item_id] = maxf(0.0, float(d.get(item_id, 0.0)) + qty)


func _rebuild_inbound() -> void:
	_inb.clear()
	for id in _node_ids:
		_inb[id] = {}
	for c in _caravans:
		if c.state == Caravan.TRAVEL and _inb.has(c.dest):
			for g: String in c.cargo:
				_add_inbound(c.dest, g, float(c.cargo[g]))


## Picks the best trade from the caravan's node, or sends it empty towards home. False if idle.
func _plan(c: Caravan) -> bool:
	var cc: Dictionary = cfg.get("caravans", {})
	var speed := float(cc.get("speed_tiles_per_sec", 0.5))
	var load_s := float(cc.get("load_seconds", 300))
	var reserve := float(cc.get("reserve_frac", 0.6))
	var fill := float(cc.get("fill_frac", 1.0))
	var min_load := float(cc.get("min_load", 4))
	var min_margin := float(cc.get("min_margin", 0.06))
	var per_tile := float(cc.get("cost_per_tile", 0.0002))
	var here := c.from_id
	var src: Dictionary = _nodes[here]
	var best_score := 0.0
	var best_to := ""
	var best_g := ""
	var best_qty := 0.0
	var reach: Dictionary = _dist[here]
	for g in _goods:
		var t_src: float = (src["target"] as Dictionary)[g]
		var s_src: float = (src["stock"] as Dictionary)[g]
		var avail := s_src - reserve * t_src
		if avail < min_load:
			continue  # (most goods at most nodes: nothing to spare)
		for other: String in _node_ids:
			if not reach.has(other):
				continue
			var dist: float = reach[other]
			var dst: Dictionary = _nodes[other]
			var t_dst: float = (dst["target"] as Dictionary)[g]
			var s_dst: float = float((dst["stock"] as Dictionary)[g]) + _inbound(other, g)
			var room := t_dst * fill - s_dst
			if room < min_load:
				continue
			var qty := minf(float(c.capacity), minf(avail, room))
			var base := base_price(g)
			var p_src := base * _factor_at(t_src, s_src)
			var p_dst := base * _factor_at(t_dst, s_dst + qty * 0.5)
			var margin := p_dst - p_src - base * (min_margin + per_tile * dist)
			if margin <= 0.0:
				continue
			var score := margin / base * qty / (dist / speed + load_s)  # (margin relative to the good, so cheap staples are carried as often as luxuries)
			if score > best_score:
				best_score = score
				best_to = other
				best_g = g
				best_qty = qty
	if best_to != "":
		var t0: float = (src["target"] as Dictionary)[best_g]
		var s0: float = (src["stock"] as Dictionary)[best_g]
		c.unit_cost = base_price(best_g) * _factor_at(t0, s0)
		(src["stock"] as Dictionary)[best_g] = s0 - best_qty
		c.idle_fails = 0
		c.cargo = {best_g: best_qty}
		_add_inbound(best_to, best_g, best_qty)
		c.dest = best_to
		_depart(c)
		return true
	# nothing worth carrying here: after a few fruitless waits, walk empty towards home
	c.idle_fails += 1
	if here != c.home and c.idle_fails >= int(cc.get("reposition_after", 3)) and (_next_hop[here] as Dictionary).has(c.home):
		c.cargo = {}
		c.dest = c.home
		_depart(c)
		return true
	return false


## Sets off from c.from_id on the next road towards c.dest.
func _depart(c: Caravan) -> void:
	var hop := String((_next_hop[c.from_id] as Dictionary)[c.dest])
	c.to_id = hop
	c.distance = 1.0
	for e: Dictionary in (_adj[c.from_id] as Array):
		if String(e["to"]) == hop:
			c.distance = float(e["dist"])
			break
	c.progress = 0.0
	c.state = Caravan.TRAVEL


## At the end of one road. Passes on towards the destination, or unloads there (true).
func _arrive(c: Caravan) -> bool:
	c.from_id = c.to_id
	if c.to_id != c.dest:
		_depart(c)
		return false
	var dst: Dictionary = _nodes[c.to_id]
	for g: String in c.cargo:
		var qty: float = c.cargo[g]
		_add_inbound(c.to_id, g, -qty)
		var s: float = (dst["stock"] as Dictionary)[g]
		var cap: float = (dst["cap"] as Dictionary)[g]
		var added := minf(qty, cap - s)
		(dst["stock"] as Dictionary)[g] = s + added
		var unit := base_price(g) * _factor_at(float((dst["target"] as Dictionary)[g]), s)
		c.profit += added * (unit - c.unit_cost)
		units_moved += added
	if not c.cargo.is_empty():
		c.trips += 1
		trips_total += 1
	c.cargo = {}
	c.progress = 0.0
	c.distance = 0.0
	c.state = Caravan.IDLE
	return true


# ---- saving --------------------------------------------------------------------------

func to_dict() -> Dictionary:
	var nodes_out: Array = []
	var stocks := {}
	var mults := {}
	var pfs := {}
	for id in _node_ids:
		var n: Dictionary = _nodes[id]
		var p: Vector2i = n["pos"]
		nodes_out.append({"id": id, "kind": n["kind"], "village_kind": n["village_kind"], "biome": n["biome"], "pos": [p.x, p.y]})
		stocks[id] = (n["stock"] as Dictionary).duplicate()
		mults[id] = (n["mult"] as Dictionary).duplicate()
		pfs[id] = (n["pf"] as Dictionary).duplicate()
	var cars: Array = []
	for c in _caravans:
		cars.append(c.to_dict())
	return {"seed": seed_value, "rng_state": str(_rng.state), "time": time, "acc": _acc, "ticks": _ticks, "units_moved": units_moved, "trips_total": trips_total, "nodes": nodes_out, "edges": _edges.duplicate(true), "stock": stocks, "mult": mults, "pf": pfs, "caravans": cars}


## Rebuilds a network from to_dict() (also after a JSON round trip). Uses the current data/trade.json.
static func from_dict(d: Dictionary, p_cfg: Dictionary = {}) -> TradeNetwork:
	var t := TradeNetwork.new(p_cfg)
	var nodes: Array = []
	for nd: Dictionary in (d.get("nodes", []) as Array):
		var pos: Array = nd.get("pos", [0, 0])
		var copy := nd.duplicate()
		copy["pos"] = Vector2i(int(pos[0]), int(pos[1]))
		nodes.append(copy)
	t.seed_value = int(d.get("seed", 0))
	t._build_graph(nodes, d.get("edges", []))
	var stocks: Dictionary = d.get("stock", {})
	var mults: Dictionary = d.get("mult", {})
	var pfs: Dictionary = d.get("pf", {})
	for id in t._node_ids:
		var n: Dictionary = t._nodes[id]
		var st: Dictionary = stocks.get(id, {})
		var mu: Dictionary = mults.get(id, {})
		for g in t._goods:
			if st.has(g):
				(n["stock"] as Dictionary)[g] = float(st[g])
			if mu.has(g):
				(n["mult"] as Dictionary)[g] = float(mu[g])
	t._reset_smoothed()
	for id in t._node_ids:
		var pf_in: Dictionary = pfs.get(id, {})
		for g in t._goods:
			if pf_in.has(g):
				((t._nodes[id] as Dictionary)["pf"] as Dictionary)[g] = float(pf_in[g])
	t._rng.seed = t.seed_value
	t._rng.state = int(String(d.get("rng_state", "0")))
	t.time = float(d.get("time", 0.0))
	t._acc = float(d.get("acc", 0.0))
	t._ticks = int(d.get("ticks", 0))
	t.units_moved = float(d.get("units_moved", 0.0))
	t.trips_total = int(d.get("trips_total", 0))
	for cd: Dictionary in (d.get("caravans", []) as Array):
		t._caravans.append(Caravan.from_dict(cd))
	t._rebuild_inbound()
	return t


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
