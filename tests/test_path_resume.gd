extends RefCounted
## Resumable path searches (roadmap 14.5): a GridPathfinder.Job worked in many tiny slices, and a
## PathQueue ticket served under a tiny budget, give the very path a one-shot find_path gives.
## Wire in tests/run_tests.gd:
##   _run("path resume", load("res://tests/test_path_resume.gd").new(_check, _world_cfg, root).resumed_equals_one_shot)
## or just this: Godot --headless --path . --script res://tests/run_tests.gd -- --only="path resume"

var _check: Callable
var _cfg: Dictionary
var _root: Node


func _init(check: Callable, world_cfg: Dictionary, root: Node) -> void:
	_check = check
	_cfg = world_cfg
	_root = root


func _ok(cond: bool, msg: String) -> void:
	_check.call(cond, msg)


func _pick(g: WorldGenerator, rng: RandomNumberGenerator, area: Rect2i) -> Vector2i:
	for _i in 200:
		var c := Vector2i(rng.randi_range(area.position.x, area.end.x - 1), rng.randi_range(area.position.y, area.end.y - 1))
		if g.is_walkable(c):
			return c
	return area.get_center()


func resumed_equals_one_shot() -> void:
	WorldGenerator.biome_scale = 2  # (routes in the home city, tuned on the scale-2 terrain: scale 3's lakes change the home site)
	SettlementTown._home_cache.clear()  # (kept per seed, whatever the scale)
	var g := WorldGenerator.new(7, _cfg)
	SettlementTown._home_cache.clear()
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var plaza: Vector2i = g.town.plaza.get_center()
	g.interiors.register_town(g.town)
	var area := Rect2i(plaza - Vector2i(40, 40), Vector2i(81, 81))
	for b in g.town.buildings:
		if Interiors.handles(b) and area.intersects(b["rect"]):
			g.interiors.activate(b)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2024
	var city := Rect2i(plaza - Vector2i(35, 35), Vector2i(71, 71))
	var cases := 0
	var same := 0
	var sliced := 0
	var nonempty := 0
	var queue_same := 0
	var q := PathQueue.new()
	q.budget_usec = 1  # the smallest budget: one batch of work a frame
	var tickets: Array = []
	for k in 30:
		var a := _pick(g, rng, city)
		var b := _pick(g, rng, city)
		var margin := 24 if k % 2 == 0 else 6
		var want := GridPathfinder.find_path(g, a, b, margin)
		var job := GridPathfinder.begin(g, a, b, margin)
		var guard := 0
		while not job.step(Time.get_ticks_usec() + 1):  # (a deadline already gone: one batch a call)
			guard += 1
			if guard > 100000:
				break
		cases += 1
		if job.path == want:
			same += 1
		if job.steps > 1:
			sliced += 1
		if not want.is_empty():
			nonempty += 1
		var t := q.request(a, b, margin)
		tickets.append([t, want])
	var frames := 0
	var pending := tickets.size()
	while pending > 0 and frames < 200000:
		q.new_frame()
		q.pump(g)
		pending = 0
		for e in tickets:
			if not (e[0] as PathQueue.Ticket).done:
				pending += 1
		frames += 1
	for e in tickets:
		var t: PathQueue.Ticket = e[0]
		if t.done and t.path == e[1]:
			queue_same += 1
	_ok(same == cases, "resumed searches equal one-shot find_path (%d of %d)" % [same, cases])
	_ok(nonempty >= 20, "most of the test routes have a path (%d of %d)" % [nonempty, cases])
	_ok(sliced >= 5, "some searches really took several slices (%d)" % sliced)
	_ok(queue_same == tickets.size(), "queued tickets under a tiny budget equal find_path (%d of %d, %d slices)" % [
		queue_same, tickets.size(), q.slices])
	_ok(q.slices > tickets.size(), "the queue split searches across frames (%d slices for %d tickets)" % [q.slices, tickets.size()])
