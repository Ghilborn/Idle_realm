extends SceneTree
## Interior layouts (roadmap 14.4), standalone and verbose: lays out a whole city (seed 1, plain
## site) and the interior of every building, then runs the checks in tests/interior_checks.gd
## (also part of tests/run_tests.gd).
##   Godot --headless --path . --script res://tests/test_interiors.gd [-- --seed=1 --verbose]
## `--sweep` instead lays out every min_footprint type at its smallest lot (+1/+2 each way, both
## door sides, 20 seeds each, about 20 s): the full version of run_tests' quick sweep.

const Checks := preload("res://tests/interior_checks.gd")
const TARGET_MS := 2.5  ## average per building


func verbose_arg() -> bool:
	return OS.get_cmdline_user_args().has("--verbose")


func _init() -> void:
	var seed_value := 1
	var verbose := false
	if OS.get_cmdline_user_args().has("--sweep"):
		var sweep := Checks.new()
		var t0 := Time.get_ticks_msec()
		var n := sweep.sweep_min_footprints(20, true)
		print("sweep: %d buildings in %.1f s, %d required rooms left out on tight lots" % [n, (Time.get_ticks_msec() - t0) / 1000.0, sweep.dropped.size()])
		if verbose_arg():
			for d in sweep.dropped:
				print("  dropped ", d)
		for f in sweep.failures.slice(0, 60):
			print("  FAIL ", f)
		print("PASS" if sweep.failures.is_empty() else "FAIL (%d)" % sweep.failures.size())
		quit(0 if sweep.failures.is_empty() else 1)
		return
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a == "--verbose":
			verbose = true
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), seed_value)
	var lay := SettlementLayout.generate(seed_value, "city", site, data)
	var checks := Checks.new()
	var st := checks.run_city(lay, seed_value, 1)
	if verbose:
		for res: Dictionary in st.results:
			if not res.problems.is_empty():
				print("  %s #%d %s: %s" % [res.type, res.id, Rect2i(res.rect).size, res.problems])
	print("interiors: %d buildings (%d with 2 floors), %d rooms, %d pieces, %d soft problems" % [st.n, st.two_floor, st.rooms, st.pieces, st.problems])
	print("timing: %.1f ms total, %.3f ms average per building (target < %.1f ms), slowest %s #%s %.2f ms" % [
		st.total_ms, st.avg_ms, TARGET_MS, st.slowest.get("type", "?"), st.slowest.get("id", "?"), st.slowest.ms])
	if verbose:
		var per := {}
		for res: Dictionary in st.results:
			var e: Array = per.get(res.type, [0, 0.0])
			per[res.type] = [e[0] + 1, e[1] + res.ms]
		var line := ""
		for t: String in per:
			line += "%s %.2f  " % [t, per[t][1] / per[t][0]]
		print("  ms by type: ", line)
	var failures: Array = checks.failures
	if st.avg_ms >= TARGET_MS:
		failures.append("average %.2f ms per building, over the %.1f ms target" % [st.avg_ms, TARGET_MS])
	for f in failures.slice(0, 40):
		print("  FAIL ", f)
	if failures.size() > 40:
		print("  ... %d more" % (failures.size() - 40))
	print("PASS" if failures.is_empty() else "FAIL (%d)" % failures.size())
	quit(0 if failures.is_empty() else 1)
