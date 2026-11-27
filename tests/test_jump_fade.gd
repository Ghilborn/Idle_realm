extends RefCounted
## Far jumps: the warmer's channel and background work, and that preparing the ground a step at a time gives the
## same roads as the lazy way. Registered in tests/run_tests.gd.

var runner: Object
var _cfg: Dictionary


func _init(the_runner: Object, cfg: Dictionary) -> void:
	runner = the_runner
	_cfg = cfg


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func warmer_channel() -> void:
	var warmer := JumpWarmer.new()
	var calls := [0]
	var fulls := [0]
	var went := [0]
	warmer.prepare = func(_to: Vector2i, _budget: int, full: bool) -> bool:
		calls[0] += 1
		if full:
			fulls[0] += 1
		return not full or fulls[0] >= 5
	warmer.begin(Vector2i(100, 100), func() -> void: went[0] += 1, 0.5)
	_check(warmer.is_channelling() and went[0] == 0, "a jump starts channelling, nothing moved yet")
	var frames := 0
	while warmer.is_channelling() and frames < 1000:
		warmer.step(1.0 / 60.0)
		frames += 1
	_check(went[0] == 1, "the jump is made exactly once (%d)" % went[0])
	_check(fulls[0] == 5, "ground is prepared until ready, then no more (%d calls)" % fulls[0])
	_check(frames >= 30 and frames <= 32, "and the hero channels the whole cast time (%d frames)" % frames)
	# Ready at once: still waits for the cast.
	var quick := [0]
	warmer.begin(Vector2i(1, 1), func() -> void: quick[0] += 1, 1.0)
	for i in 50:
		warmer.step(1.0 / 60.0)
	_check(quick[0] == 0, "a jump with warm ground still waits for its cast")
	for i in 20:
		warmer.step(1.0 / 60.0)
	_check(quick[0] == 1, "and goes once it is over")
	warmer.free()
	# Never ready: gives up after MAX_WAIT and still jumps.
	var stuck := JumpWarmer.new()
	stuck.prepare = func(_to: Vector2i, _budget: int, _full: bool) -> bool: return false
	var n := [0]
	stuck.begin(Vector2i.ZERO, func() -> void: n[0] += 1, 1.0)
	for i in int((JumpWarmer.MAX_WAIT + 3.0) * 10.0):
		stuck.step(0.1)
	_check(n[0] == 1 and not stuck.is_channelling(), "a ground that never gets ready does not hold the hero for ever")
	stuck.free()


func death_fade_phases() -> void:
	var fade := DeathFade.new()
	var calls := [0]
	var went := [0]
	var alpha_at_go := [-1.0]
	fade.prepare = func(_to: Vector2i, _budget: int) -> bool:
		calls[0] += 1
		return calls[0] >= 5
	fade.begin(Vector2i(100, 100), func() -> void:
		went[0] += 1
		alpha_at_go[0] = fade.alpha)
	_check(fade.is_busy() and went[0] == 0, "the death screen starts, nobody is moved yet")
	var frames := 0
	while fade.is_busy() and frames < 2000:
		fade.step(1.0 / 60.0)
		frames += 1
	_check(went[0] == 1 and is_equal_approx(alpha_at_go[0], 1.0), "the respawn is made once, behind black (%d, %.2f)" % [went[0], alpha_at_go[0]])
	_check(calls[0] >= 5 and is_equal_approx(fade.alpha, 0.0), "the ground is prepared meanwhile, and the screen is clear again")
	fade.free()


func warmer_background() -> void:
	var warmer := JumpWarmer.new()
	var asked: Array[Vector2i] = []
	var goals: Array[Vector2i] = [Vector2i(500, 0), Vector2i(0, 900)]
	var left := [3]
	warmer.targets = func() -> Array[Vector2i]: return goals
	warmer.prepare = func(to: Vector2i, _budget: int, full: bool) -> bool:
		_check(not full, "the background never prepares chunks")
		asked.append(to)
		if to == Vector2i(500, 0):
			left[0] -= 1
			return left[0] <= 0
		return true
	for i in 10:
		warmer.step(0.1)
	_check(asked.size() >= 3 and asked[0] == Vector2i(500, 0), "the soonest goal is prepared first")
	_check(warmer.is_warm(Vector2i(500, 0)) and warmer.is_warm(Vector2i(0, 900)), "then the next")
	var n := asked.size()
	for i in 30:
		warmer.step(0.1)
	_check(asked.size() == n, "a prepared goal costs nothing more")
	warmer.free()


func roads_warm_steps_match_lazy() -> void:
	var far := Vector2i(-250, 200)
	var a := WorldGenerator.new(42, _cfg)
	_check(not a.roads.is_warm(far), "far ground starts cold")
	var steps := 0
	var slowest := 0
	var t_start := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t_start < 120000:
		var t0 := Time.get_ticks_usec()
		var done := a.roads.warm_step(far, 4000)
		slowest = maxi(slowest, Time.get_ticks_usec() - t0)
		steps += 1
		if done:
			break
		OS.delay_msec(2)  # (villages are laid out on a worker thread: real time passes between frames)
	_check(a.roads.is_warm(far), "stepwise preparing gets there (%d steps)" % steps)
	_check(steps > 1, "and takes more than one frame (%d steps)" % steps)
	var area := Rect2i(far - Vector2i(150, 150), Vector2i(300, 300))
	var b := WorldGenerator.new(42, _cfg)
	b.tile_at(far)  # (the lazy way)
	b.roads.warm_around(far)
	var ca := a.roads.cells_in(area)
	var cb := b.roads.cells_in(area)
	ca.sort()
	cb.sort()
	_check(ca == cb, "the same road cells as the lazy way (%d vs %d)" % [ca.size(), cb.size()])


func spawner_slices() -> void:
	var sync_cw: Array = runner.call("_combat_world", 808, Vector2i(150, 150), [], true)
	var sync_n: int = (sync_cw[2] as MonsterSpawner).alive_count()
	var cw: Array = runner.call("_combat_world", 808, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	var spawner := MonsterSpawner.new()
	spawner.slice_spawns = true
	(runner.get("root") as Node).add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = spawner
	_check(spawner.alive_count() == 0 and spawner.pending_chunks() > 0, "loading chunks queues them instead of spawning at once (%d alive, %d queued)" % [spawner.alive_count(), spawner.pending_chunks()])
	var steps := 0
	var slowest := 0
	while not spawner.spawn_step(100) and steps < 20000:
		steps += 1
	_check(spawner.pending_chunks() == 0, "the queue drains")
	_check(steps > 10, "in several steps, not one (%d)" % steps)
	var n := spawner.alive_count()
	_check(n > 5 and absf(float(n - sync_n)) <= maxf(6.0, 0.3 * sync_n), "about as many monsters as spawning at once (%d vs %d)" % [n, sync_n])
	# A chunk that goes away before its turn is dropped from the queue.
	var far := Vector2i(900, 900)
	spawner._on_chunk_loaded(far)
	_check(spawner.pending_chunks() == 1, "a new chunk is queued")
	spawner._on_chunk_unloaded(far)
	_check(spawner.pending_chunks() == 0, "and dropped when it unloads")
