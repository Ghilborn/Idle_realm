extends RefCounted
## TradeNetwork (scripts/economy/trade_network.gd): per-role price ranges, determinism, period
## re-roll, smooth blend, best_trades, visual caravans. Registered in tests/run_tests.gd as one
## test; `check()` returns the list of failures.

const HOUR := 3600.0


static func _net(seed_value: int) -> TradeNetwork:
	var map := TradeNetwork.sample_network(seed_value)
	var net := TradeNetwork.new()
	net.setup(map["nodes"], map["edges"], seed_value)
	return net


static func check() -> Array[String]:
	var fails: Array[String] = []
	var net := _net(7)
	var per := net.period_seconds()

	# every roll lies inside its role's range; all three roles occur
	var seen := {"producer": 0, "importer": 0, "neutral": 0}
	var bad := 0
	for period in 12:
		for id in net.node_ids():
			for g in net.goods():
				var r := net.range_of(net.role(id, g))
				var f := net.period_factor(id, g, period)
				if f < r.x - 0.00001 or f > r.y + 0.00001:
					bad += 1
				seen[net.role(id, g)] = int(seen[net.role(id, g)]) + 1
	if bad > 0:
		fails.append("%d rolls left their role's range" % bad)
	for k: String in seen:
		if int(seen[k]) == 0:
			fails.append("no %s role in the sample network" % k)
	var pr := net.range_of(TradeNetwork.PRODUCER)
	var ir := net.range_of(TradeNetwork.IMPORTER)
	if pr.y > ir.x:
		fails.append("producer range should sit below the importer range")

	# blended prices stay inside the global bounds, over many times
	var bounds := net.factor_bounds()
	var out_of := 0
	for step in 400:
		var t := float(step) * 5.3 * HOUR
		for id in net.node_ids():
			for g in net.goods():
				var f2 := net.price_factor(id, g, t)
				if f2 < bounds.x - 0.00001 or f2 > bounds.y + 0.00001:
					out_of += 1
	if out_of > 0:
		fails.append("%d blended prices left the bounds" % out_of)

	# determinism: same seed same prices, other seed other prices, a pure function of time
	var same := _net(7)
	var other := _net(8)
	var diff_seed := 0
	for id in net.node_ids():
		for g in net.goods():
			var t2 := 100.0 * HOUR + 17.0
			if net.price_factor(id, g, t2) != same.price_factor(id, g, t2):
				fails.append("same seed should give the same price (%s/%s)" % [id, g])
				break
			if absf(net.price_factor(id, g, t2) - other.price_factor(id, g, t2)) > 0.01:
				diff_seed += 1
	if diff_seed < 20:
		fails.append("a different seed should give different prices")

	# period re-roll: prices change from one period to the next (mostly), and are constant within
	# a period before the blend window
	var changed := 0
	var total := 0
	for id in net.node_ids():
		for g in net.goods():
			total += 1
			var p0 := net.price_factor(id, g, 0.1 * per)
			var p0b := net.price_factor(id, g, 0.6 * per)
			var p1 := net.price_factor(id, g, 1.1 * per)
			if p0 != p0b:
				fails.append("price should be constant early in a period")
				break
			if absf(p1 - p0) > 0.005:
				changed += 1
	if changed < total / 2:
		fails.append("most prices should change when the period rolls over (%d of %d)" % [changed, total])

	# blend continuity: no jump at the period boundary, and the boundary value is the next roll
	var worst := 0.0
	for id in net.node_ids():
		for g in net.goods():
			var prev := net.price_factor(id, g, 2.0 * per - 1.0)
			var next := net.price_factor(id, g, 2.0 * per)
			worst = maxf(worst, absf(prev - next))
			if absf(next - net.period_factor(id, g, 2)) > 0.00001:
				fails.append("at the boundary the factor should equal the new period's roll")
				break
	if worst > 0.001:
		fails.append("prices jump %.4f at a period boundary" % worst)
	var step_worst := 0.0
	var tt := 3.0 * per
	var last := net.price_factor("city0", "wheat", tt)
	for _i in 2000:
		tt += per / 500.0
		var cur := net.price_factor("city0", "wheat", tt)
		step_worst = maxf(step_worst, absf(cur - last))
		last = cur
	if step_worst > 0.02:
		fails.append("a price moves %.3f in one small step; the blend should be smooth" % step_worst)

	# unknown node or item
	if net.price_factor("nowhere", "logs", 0.0) != 1.0 or net.price_factor("city0", "unobtainium", 0.0) != 1.0:
		fails.append("unknown node or item should give factor 1.0")

	# best_trades: sorted, sensible, real profits, honours the limit
	var found := false
	for id in net.node_ids():
		var trades := net.best_trades(id, [], 5, 10.0 * HOUR)
		if trades.size() > 5:
			fails.append("best_trades ignored its limit")
		var prev_margin := 1.0e9
		for tr in trades:
			found = true
			var m := float(tr["margin"])
			if m <= 0.0 or m > prev_margin + 0.00001:
				fails.append("best_trades should list positive margins, best first")
			prev_margin = m
			if absf(net.price(String(tr["sell_at"]), String(tr["item"]), 10.0 * HOUR) - float(tr["sell_price"])) > 0.0001 or String(tr["sell_at"]) == id or String(tr["buy_at"]) != id:
				fails.append("best_trades entry does not match the prices: %s" % [tr])
	if not found:
		fails.append("best_trades should find something to trade somewhere")
	# a producer village of sardines should buy sardines cheap and have it among its best trades
	var fish_village := ""
	for id in net.node_ids():
		if net.role(id, "sardine") == TradeNetwork.PRODUCER and net.role("city0", "sardine") == TradeNetwork.IMPORTER:
			fish_village = id
			break
	if fish_village != "":
		var avg_buy := 0.0
		var avg_city := 0.0
		for period in 20:
			avg_buy += net.price_factor(fish_village, "sardine", (float(period) + 0.3) * per)
			avg_city += net.price_factor("city0", "sardine", (float(period) + 0.3) * per)
		if avg_buy >= avg_city:
			fails.append("a sardine producer should be cheaper than a city importing sardines on average")
	if not net.best_trades("nowhere", [], 5, 0.0).is_empty():
		fails.append("best_trades from an unknown node should be empty")

	# visual caravans: deterministic, valid, they move
	var c1 := net.caravan_positions(5.0 * HOUR)
	var c2 := same.caravan_positions(5.0 * HOUR)
	var c3 := net.caravan_positions(5.0 * HOUR + 600.0)
	if c1.is_empty() or c1.size() != c2.size():
		fails.append("there should be caravans, the same for the same seed")
	var moved := 0
	for i in c1.size():
		var v := c1[i]
		if v != c2[i]:
			fails.append("caravans should be a pure function of seed and time")
			break
		var p := float(v["progress"])
		if p < 0.0 or p > 1.0 or not net.has_node(String(v["from"])) or not net.has_node(String(v["to"])) or v["from"] == v["to"]:
			fails.append("bad caravan state %s" % [v])
		if absf(float(c3[i]["progress"]) - p) > 0.0001 or c3[i]["from"] != v["from"]:
			moved += 1
	if moved == 0:
		fails.append("caravans should move over time")
	return fails
