extends RefCounted
## TradeNetwork (scripts/economy/trade_network.gd): bounded prices and stock, big steps equal
## small steps, saves round-trip, the economy settles, caravan states are usable by a visual.
## Registered in tests/run_tests.gd as one test; `check()` returns the list of failures.

const DAY := 86400.0


static func _net(seed_value: int, noise: bool = true) -> TradeNetwork:
	var cfg := GameData.load_json(TradeNetwork.DATA_PATH)
	if not noise:
		(cfg["noise"] as Dictionary)["amplitude"] = 0.0
	var map := TradeNetwork.sample_network(seed_value)
	var net := TradeNetwork.new(cfg)
	net.setup(map["nodes"], map["edges"], seed_value)
	return net


static func _max_diff(a: TradeNetwork, b: TradeNetwork) -> float:
	var worst := 0.0
	for id in a.node_ids():
		for g in a.goods():
			worst = maxf(worst, absf(a.stock(id, g) - b.stock(id, g)) / maxf(1.0, a.target(id, g)))
			worst = maxf(worst, absf(a.price_factor(id, g) - b.price_factor(id, g)))
	return worst


static func check() -> Array[String]:
	var fails: Array[String] = []
	var map := TradeNetwork.sample_network(7)
	if (map["nodes"] as Array).size() != 17 or (map["edges"] as Array).size() < 16:
		fails.append("sample network should have 17 nodes and a connected set of edges")

	# bounded prices and stock, on two seeds, with noise on
	for s in [7, 19]:
		var days := 10 if s == 7 else 4
		var net := _net(s)
		var bounds := net.factor_bounds()
		var bad := 0
		for hour in 24 * days:
			net.step(3600.0)
			if hour % 6 != 0:
				continue
			for id in net.node_ids():
				for g in net.goods():
					var f := net.price_factor(id, g)
					var st := net.stock(id, g)
					if is_nan(f) or f < bounds.x - 0.0001 or f > bounds.y + 0.0001 or is_nan(st) or st < -0.0001 or st > net.target(id, g) * 3.0 + 0.001:
						bad += 1
		if bad > 0:
			fails.append("seed %d: %d price or stock values left their bounds" % [s, bad])
		if net.trips_total < 100 or net.units_moved < 1000.0:
			fails.append("seed %d: caravans should be moving goods (trips %d, units %.0f)" % [s, net.trips_total, net.units_moved])
		if net.price_factor("nowhere", "logs") != 1.0 or net.price_factor(net.node_ids()[0], "unobtainium") != 1.0:
			fails.append("unknown node or item should give price factor 1.0")

	# same seed, same economy; another seed, another one
	var a := _net(7)
	var b := _net(7)
	var c := _net(8)
	a.step(1.0 * DAY)
	b.step(1.0 * DAY)
	c.step(1.0 * DAY)
	if _max_diff(a, b) != 0.0:
		fails.append("the same seed should give identical economies")
	if _max_diff(a, c) < 0.01:
		fails.append("different seeds should give different economies")

	# one big step equals many small ones (also with an odd step length)
	var big := _net(7)
	var hourly := _net(7)
	var odd := _net(7)
	big.step(2.0 * DAY)
	for _i in 48:
		hourly.step(3600.0)
	var left := 2.0 * DAY
	while left > 0.0:
		var d := minf(left, 777.7)
		odd.step(d)
		left -= d
	if _max_diff(big, hourly) > 0.001:
		fails.append("one 2-day step differs from 48 hourly steps by %.4f" % _max_diff(big, hourly))
	if _max_diff(big, odd) > 0.02:
		fails.append("one 2-day step differs from odd-sized small steps by %.4f" % _max_diff(big, odd))

	# offline catch-up: a very long step is quick and still valid
	var long_net := _net(7)
	var t0 := Time.get_ticks_msec()
	long_net.step(20.0 * DAY)
	var ms := Time.get_ticks_msec() - t0
	if ms > 20000:
		fails.append("20 days of catch-up took %d ms" % ms)
	if absf(long_net.time - 20.0 * DAY) > 400.0:
		fails.append("catch-up should still advance game time by the whole step")
	for id in long_net.node_ids():
		for g in long_net.goods():
			var f2 := long_net.price_factor(id, g)
			if is_nan(f2) or f2 < long_net.factor_bounds().x - 0.0001 or f2 > long_net.factor_bounds().y + 0.0001:
				fails.append("catch-up price out of bounds at %s/%s" % [id, g])
				break

	# save round trip, through JSON, then both carry on identically
	var orig := _net(7)
	orig.step(0.7 * DAY + 123.0)
	var parsed: Variant = JSON.parse_string(JSON.stringify(orig.to_dict()))
	if typeof(parsed) != TYPE_DICTIONARY:
		fails.append("to_dict should survive JSON")
	else:
		var copy := TradeNetwork.from_dict(parsed as Dictionary, orig.cfg)
		if _max_diff(orig, copy) > 1.0e-9 or copy.caravan_count() != orig.caravan_count() or copy.trips_total != orig.trips_total:
			fails.append("a loaded network should equal the saved one")
		orig.step(1.0 * DAY)
		copy.step(1.0 * DAY)
		if _max_diff(orig, copy) > 1.0e-6 or copy.trips_total != orig.trips_total:
			fails.append("a loaded network should carry on exactly like the original (diff %.6f)" % _max_diff(orig, copy))

	# the economy settles (noise off): prices drift less than 3% a day from day 7 on
	var settle := _net(7, false)
	for _d in 7:
		settle.step(DAY)
	for day in 3:
		var before := {}
		for id in settle.node_ids():
			for g in settle.goods():
				before[id + "/" + g] = settle.price_factor(id, g)
		settle.step(DAY)
		var sum := 0.0
		for id in settle.node_ids():
			for g in settle.goods():
				sum += absf(settle.price_factor(id, g) - float(before[id + "/" + g])) / float(before[id + "/" + g])
		var mean := sum / float(before.size())
		if mean > 0.03:
			fails.append("day %d: prices still move %.1f%% a day on average" % [8 + day, mean * 100.0])

	# caravan states are usable by a visual walker
	var vis := _net(7)
	vis.step(5.0 * 3600.0)
	var views := vis.caravan_views()
	var travelling := 0
	for v in views:
		if String(v["state"]) == Caravan.TRAVEL:
			travelling += 1
			var p := float(v["progress"])
			if p < 0.0 or p > 1.0 or not vis.has_node(String(v["from"])) or not vis.has_node(String(v["to"])) or String(v["from"]) == String(v["to"]):
				fails.append("a travelling caravan needs two nodes and progress 0..1: %s" % [v])
	if views.size() != vis.caravan_count() or vis.caravan_count() < 10:
		fails.append("caravans should scale with node count (17 nodes -> %d caravans)" % vis.caravan_count())
	if travelling == 0:
		fails.append("some caravans should be on the road after 5 hours")
	return fails
