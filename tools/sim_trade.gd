extends SceneTree
## Prints a short table for a sample trade network (~3 cities, 6 towns, 8 villages): price per
## node and item at three periods, plus the best five trades from each city.
##   Godot --headless --path . --script res://tools/sim_trade.gd -- --seed=7

func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var map := TradeNetwork.sample_network(seed_value)
	var net := TradeNetwork.new()
	net.setup(map["nodes"], map["edges"], seed_value)
	var per := net.period_seconds()
	var bounds := net.factor_bounds()
	print("Trade prices: seed %d, %d nodes, period %.0f h, price factor range %.2f..%.2f" % [seed_value, net.node_ids().size(), per / 3600.0, bounds.x, bounds.y])
	print("Cell: price in coins; marker p = producer (cheap), i = importer (dear), blank = neutral")
	for period in [0, 1, 2]:
		var t := (float(period) + 0.3) * per
		print("")
		print("--- period %d (game hour %d) ---" % [period, roundi(t / 3600.0)])
		var header := "%-12s" % "node"
		for g in net.goods():
			header += "%-14s" % g.left(12)
		print(header)
		for id in net.node_ids():
			var line := "%-12s" % id
			for g in net.goods():
				var mark := "p" if net.role(id, g) == TradeNetwork.PRODUCER else ("i" if net.role(id, g) == TradeNetwork.IMPORTER else " ")
				line += "%-14s" % ("%.1f %s" % [net.price(id, g, t), mark])
			print(line)
	print("")
	var t_trade := 0.3 * per
	print("--- best 5 trades from each node of the first villages and cities (period 0) ---")
	var shown := 0
	for id in net.node_ids():
		if not (id.begins_with("city") or id.begins_with("village")) or shown >= 6:
			continue
		shown += 1
		for tr in net.best_trades(id, [], 5, t_trade):
			print("%-10s buy %-13s at %.1f, sell at %-10s for %.1f  (+%.1f per unit)" % [id, tr["item"], tr["buy_price"], tr["sell_at"], tr["sell_price"], tr["margin"]])
	print("")
	print("--- visual caravans at hour 5 ---")
	for v in net.caravan_positions(5.0 * 3600.0):
		print("caravan %d: %s -> %s  progress %.2f" % [v["id"], v["from"], v["to"], v["progress"]])
	quit()
