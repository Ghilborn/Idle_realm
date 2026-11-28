extends SceneTree
## Runs a sample trade network (~3 cities, ~6 towns, ~8 villages) for N game hours and prints
## price spread over time, final prices per node, caravan trips and how fast prices settle.
##   Godot --headless --path . --script res://tools/sim_trade.gd -- --hours=168 --seed=7 [--noise=0] [--cities=3 --towns=6 --villages=8]

func _init() -> void:
	var hours := 168
	var seed_value := 7
	var cities := 3
	var towns := 6
	var villages := 8
	var noise := true
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = int(a.trim_prefix("--hours="))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--cities="):
			cities = int(a.trim_prefix("--cities="))
		elif a.begins_with("--towns="):
			towns = int(a.trim_prefix("--towns="))
		elif a.begins_with("--villages="):
			villages = int(a.trim_prefix("--villages="))
		elif a == "--noise=0":
			noise = false
	var cfg := GameData.load_json(TradeNetwork.DATA_PATH)
	if not noise:
		(cfg["noise"] as Dictionary)["amplitude"] = 0.0
	var map := TradeNetwork.sample_network(seed_value, cities, towns, villages)
	var net := TradeNetwork.new(cfg)
	net.setup(map["nodes"], map["edges"], seed_value)
	var ids := net.node_ids()
	var goods := net.goods()
	print("Trade sim: seed %d, %d nodes, %d edges, %d caravans, %d game hours, noise %s" % [seed_value, ids.size(), (map["edges"] as Array).size(), net.caravan_count(), hours, "on" if noise else "off"])
	print("")
	print("Price factor (price / base) by good: min..max across nodes (mean) at each checkpoint")
	var header := "hour  "
	for g in goods:
		header += "%-18s" % g
	print(header)
	var checkpoints := [0, 1, 3, 6, 12, 24, 48, 72, 96, 120, 144, 168, 336, 720]
	var daily_prev := _factors(net)
	var daily_change: Array[float] = []
	var lo_all := 99.0
	var hi_all := 0.0
	for h in range(0, hours + 1):
		if h > 0:
			net.step(3600.0)
		var f := _factors(net)
		for v in f.values():
			lo_all = minf(lo_all, float(v))
			hi_all = maxf(hi_all, float(v))
		if h > 0 and h % 24 == 0:
			var sum := 0.0
			for k in f:
				sum += absf(float(f[k]) - float(daily_prev[k])) / float(daily_prev[k])
			daily_change.append(sum / float(f.size()))
			daily_prev = f
		if checkpoints.has(h) or h == hours:
			var line := "%-6d" % h
			for g in goods:
				var mn := 99.0
				var mx := 0.0
				var sm := 0.0
				for id in ids:
					var v: float = f[id + "/" + g]
					mn = minf(mn, v)
					mx = maxf(mx, v)
					sm += v
				line += "%-18s" % ("%.2f..%.2f (%.2f)" % [mn, mx, sm / ids.size()])
			print(line)
	print("")
	print("Final prices (coins) at hour %d:" % hours)
	var h2 := "%-14s%-10s%-10s" % ["node", "kind", "biome"]
	for g in goods:
		h2 += "%-14s" % g.left(12)
	print(h2)
	for id in ids:
		var nd: Dictionary = net._nodes[id]
		var kind := String(nd["kind"]) + ("/" + String(nd["village_kind"]).left(4) if String(nd["village_kind"]) != "" else "")
		var line2 := "%-14s%-10s%-10s" % [id, kind, nd["biome"]]
		for g in goods:
			line2 += "%-14s" % ("%.1f(%d)" % [net.price(id, g), roundi(net.stock(id, g))])
		print(line2)
	print("(price, stock in brackets)")
	print("")
	print("Caravans: %d trips, %.0f units moved" % [net.trips_total, net.units_moved])
	var tl := ""
	for i in net.caravan_count():
		var c := net.caravan_at(i)
		tl += "#%d home=%s trips=%d profit=%.0f | " % [c.id, c.home, c.trips, c.profit]
	print(tl)
	print("")
	var line3 := "Mean daily change of price factor: "
	for i in daily_change.size():
		if i < 8 or i == daily_change.size() - 1 or i % 7 == 6:
			line3 += "d%d=%.1f%% " % [i + 1, daily_change[i] * 100.0]
	print(line3)
	var settled := -1
	for i in daily_change.size():
		var ok := true
		for j in range(i, daily_change.size()):
			ok = ok and daily_change[j] < 0.03
		if ok:
			settled = i + 1
			break
	print("Settled (daily mean change stays under 3%%) from day: %s" % (str(settled) if settled > 0 else "not within the run"))
	print("Factor range seen: %.2f .. %.2f (bounds %.2f .. %.2f)" % [lo_all, hi_all, net.factor_bounds().x, net.factor_bounds().y])
	quit()


func _factors(net: TradeNetwork) -> Dictionary:
	var out := {}
	for id in net.node_ids():
		for g in net.goods():
			out[id + "/" + g] = net.price_factor(id, g)
	return out
