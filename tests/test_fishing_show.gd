extends RefCounted
## Fishing presentation (scripts/hero/fishing_line.gd, fishing_show.gd, scripts/ui/catch_banner.gd,
## data/fishing_show.json, data/fishing_chat.json): rod-tip line, catch banner timeline, idle behaviours.
## Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## The line starts at the supplied tip in every state and facing, and the states differ.
func line_tip() -> void:
	var line := FishingLine.new()
	line.auto_step = false
	var cur := [Vector2.ZERO]
	line.setup(Vector2(40, 20), func() -> Vector2: return cur[0])
	for facing in 8:
		for anim in ["stance", "cast"]:
			cur[0] = FishingShow.rod_tip(facing, anim)
			for s in ["carried", "waiting", "nibble", "fighting", "caught"]:
				line.set_state(s)
				line.step(0.1)
				var pts := line.line_points()
				_check(pts.size() > 2 and pts[0].is_equal_approx(cur[0]), "line starts at the rod tip (%s, facing %d, %s)" % [s, facing, anim])
	_check(FishingShow.rod_tip(0) != FishingShow.rod_tip(4) and FishingShow.rod_tip(2, "cast").y < FishingShow.rod_tip(2).y, "tips differ by facing; the cast tip is higher")
	cur[0] = Vector2(0, -70)
	line.set_state("carried")
	line.step(0.1)
	_check(line.bobber_pos().distance_to(cur[0]) < 20.0, "carried: the bobber hangs on the rod")
	line.set_state("waiting")
	line.step(0.1)
	_check(line.bobber_pos().distance_to(Vector2(40, 20)) < 40.0, "waiting: the bobber floats at the water")
	var far := line.bobber_pos()
	line.set_state("fighting")
	line.set_reel(1.0)
	line.step(0.1)
	_check(line.bobber_pos().distance_to(cur[0]) < far.distance_to(cur[0]), "fighting: the line shortens as it is reeled in")
	line.set_state("idle")
	_check(line.line_points().is_empty(), "idle: no line")
	line.free()


## The catch timeline: hoist, leap, hang, drop, done; finishes; super rare holds longer.
func banner_timeline() -> void:
	var lens := {}
	for r in ["normal", "rare", "super_rare"]:
		var b := CatchBanner.new()
		b.auto_step = false
		b.play("trout", Vector2.ZERO, r, {"weight_kg": 1.5})
		var pops := [0]
		var whs := [0]
		b.popped.connect(func() -> void: pops[0] += 1)
		b.whoosh.connect(func() -> void: whs[0] += 1)
		var n := 0
		while not b.is_done() and n < 2000:
			b.step(0.01)
			n += 1
		lens[r] = b.t
		_check(b.is_done() and b.history == ["hoist", "leap", "hang", "drop", "done"], "%s: phases in order, got %s" % [r, b.history])
		_check(pops[0] == 1 and whs[0] == 1, "%s: one pop and one whoosh" % r)
		b.free()
	_check(lens["super_rare"] > lens["rare"] and lens["rare"] > lens["normal"], "rarer fish hang longer: %s" % lens)
	var e := CatchBanner.new()
	e.auto_step = false
	e.play_escape()
	var k := 0
	while not e.is_done() and k < 2000:
		e.step(0.01)
		k += 1
	_check(e.is_done() and e.escaped, "the escape animation finishes")
	e.free()


## 25+ behaviours, ale the heaviest (~30%), deterministic, no repeats, none during a bite or fight.
func behaviours() -> void:
	var all: Array = FishingShow.chat_data().get("behaviours", [])
	_check(all.size() >= 25, "at least 25 behaviours, got %d" % all.size())
	var total := 0.0
	var best := ""
	var best_w := 0.0
	for b: Dictionary in all:
		total += float(b["weight"])
		if float(b["weight"]) > best_w:
			best_w = float(b["weight"])
			best = b["id"]
		for key in ["id", "weight", "seconds", "anim", "effect", "lines"]:
			_check(b.has(key), "%s has %s" % [b.get("id", "?"), key])
	_check(best == "ale" and best_w / total > 0.25 and best_w / total < 0.36, "ale is the heaviest (~30%%): %s %.2f" % [best, best_w / total])
	var r1 := RandomNumberGenerator.new()
	r1.seed = 99
	var r2 := RandomNumberGenerator.new()
	r2.seed = 99
	var c1 := {"caught": 3}
	var c2 := {"caught": 3}
	var seq1: Array = []
	var seq2: Array = []
	var ale := 0
	var repeat := false
	for i in 400:
		var a := FishingShow.next_behaviour(r1, c1)
		c1["last"] = a["id"]
		var b := FishingShow.next_behaviour(r2, c2)
		c2["last"] = b["id"]
		seq1.append([a["id"], a["text"]])
		seq2.append([b["id"], b["text"]])
		if i > 0 and seq1[i][0] == seq1[i - 1][0]:
			repeat = true
		if a["id"] == "ale" or a["id"] == "toast":
			ale += 1
	_check(seq1 == seq2, "same RNG seed, same behaviours")
	_check(not repeat, "no behaviour twice in a row")
	_check(ale > 400 * 0.2, "ale and toasts are frequent (%d of 400)" % ale)
	# Needs: no counting when nothing was caught.
	var r3 := RandomNumberGenerator.new()
	r3.seed = 5
	var bad := false
	for i in 300:
		if FishingShow.next_behaviour(r3, {"caught": 0})["id"] == "count_fish":
			bad = true
	_check(not bad, "no counting fish when none were caught")
	# Phase gating.
	var show := FishingShow.new()
	show.auto_step = false
	show.rng.seed = 3
	var started := [0]
	var ended: Array = []
	show.behaviour_started.connect(func(_b: Dictionary) -> void: started[0] += 1)
	show.behaviour_ended.connect(func(id: String, interrupted: bool) -> void: ended.append([id, interrupted]))
	for i in 3000:
		show.step(0.02, "nibble" if i % 100 < 50 else "fighting")
	_check(started[0] == 0 and not show.is_busy(), "no behaviour during a nibble or a fight")
	for i in 3000:
		show.step(0.02, "waiting")
	_check(started[0] >= 2, "behaviours start while waiting (%d in 60 s)" % started[0])
	while not show.is_busy():
		show.step(0.1, "waiting")
	show.step(0.1, "nibble")
	_check(not show.is_busy() and not ended.is_empty() and ended[-1][1], "a nibble interrupts the behaviour")
	show.step(0.5, "fighting")
	_check(show.strain > 0.5, "strain rises while fighting")
	show.free()


# --- The presentation wired into the hero (headless, driven by hero.step) ---------------------------

func _fishing_hero(skill: float) -> Array:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var shore: Vector2i = runner.call("_find_shore", g, Vector2i(160, 160), 200)
	_check(shore.x != 99999, "no shore near the test area")
	if shore.x == 99999:
		return []
	var h := runner.call("_spawn_hero", 4242, shore, {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 0, "fishing": 100, "combat": 0}, []) as Array
	var hero: Hero = h[1]
	hero.bag.add("fishing_rod")
	hero.skills.values["fishing"] = skill
	return h


## The hero's fishing, headless: the line follows the cast's phase and starts at the rod tip in every state, a
## catch plays the banner, behaviours happen while waiting only, and nothing is built while catching up.
func hero_presentation() -> void:
	var h := _fishing_hero(50.0)
	if h.is_empty():
		return
	var hero: Hero = h[1]
	var seen := {}
	var banners := 0
	var escapes := 0
	var tips_ok := true
	var started := [0, 0]  # behaviours begun in waiting, in other phases
	var hooked: Array = []
	var was := ""  # the line's state before
	var throws := 0
	var no_throw := 0
	for i in 3000:
		hero.step(0.1)
		var show: FishingShow = hero._fish_show
		if show != null and is_instance_valid(show):
			if not hooked.has(show):
				hooked.append(show)
				show.behaviour_started.connect(func(_b: Dictionary) -> void: started[0 if hero.fish_phase == "waiting" else 1] += 1)
			if hero.fish_phase in ["nibble", "fighting"]:
				_check(not show.is_busy(), "no behaviour in %s" % hero.fish_phase)
		var line: FishingLine = hero._fishing_line
		if line == null or not is_instance_valid(line):
			continue
		var ph := hero.fish_phase
		if hero.state == Walker.State.WORKING and ph != "idle":
			var want := ph if not hero._throws() and ph in ["waiting", "nibble", "fighting", "caught"] else "carried"
			seen[line.state] = true
			if line.state != was:  # (owner 2027-01-01: he has to cast again after a catch)
				if was in ["caught", "fighting"] and line.state in ["waiting", "nibble"]:
					no_throw += 1
				throws += int(was == "carried" and line.state == "waiting" and hero._work_anim == "fish")
				was = line.state
			_check(line.state == want, "line state %s matches the phase %s" % [line.state, ph])
			var tip_for: Vector2 = FishingShow.rod_tip_of(hero._sprite, hero.female)  # (read off the drawn rod, whatever the pose)
			if tip_for == Vector2.INF:
				tip_for = FishingShow.rod_tip(hero._facing, "cast" if hero._work_anim == "cast" else "stance")
			if not line.tip().is_equal_approx(tip_for):
				tips_ok = false
		var b: CatchBanner = hero.catch_banner
		if b != null and is_instance_valid(b) and b.t < 0.2:
			if hero.fish_result == "caught" and b.item_id == hero.fish_caught_id and not b.escaped:
				banners += 1
			elif hero.fish_result == "escaped" and b.escaped:
				escapes += 1
	_check(no_throw == 0 and throws >= 3 and throws >= hero._session_swings - 1, "each of %d casts is thrown out anew: %d throws, %d without" % [hero._session_swings, throws, no_throw])
	_check(tips_ok, "the line's tip is the rod tip for the facing and pose, in every state")
	for s in ["waiting", "nibble", "fighting", "caught"]:
		_check(seen.has(s), "the line was in state %s (saw %s)" % [s, seen.keys()])
	_check(banners >= 1, "a catch plays the banner for the item caught")
	_check(escapes >= 1, "a fish that gets off plays the escape")
	_check(started[0] >= 1 and started[1] == 0, "behaviours start in waiting only: %s" % [started])
	# Catching up (hero.away set): the casts go on, but no show, banner or shake is built.
	hero.away = {"gathered": {}, "rares": []}
	hero._drop_line()
	if hero.catch_banner != null and is_instance_valid(hero.catch_banner):
		hero.catch_banner.free()
	hero.catch_banner = null
	var casts := [0]
	hero.fish_caught.connect(func(_id: String) -> void: casts[0] += 1)
	for i in 1500:
		hero.step(0.1)
	_check(hero._fish_show == null and hero.catch_banner == null, "no presentation nodes while catching up")
	_check(casts[0] >= 1, "the casts themselves still run while catching up")
	(h[0] as WorldMap).free()
