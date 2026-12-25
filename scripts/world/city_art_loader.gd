class_name CityArtLoader
extends Node
## The home city's art (prop atlases, building kit pages, townsfolk sheets), loaded a piece at a time
## during play when the hero starts away from the city, so the game opens without waiting for it and
## no frame stalls. One piece is under way at any moment; slow work is on worker threads, and only
## the main thread writes into PropArt, BuildingKit and HeroSprites (villages use them meanwhile).
## Anything asked for before its turn is still loaded on the spot, as before.

## How far outside the city's land (tiles) a hero counts as at the city.
const NEAR_TILES := 96
## Seconds of rest between pieces.
const GAP := 0.25

var _steps: Array[Callable] = []  # each: starts a piece and returns a Callable() -> bool (done)
var _running: Callable
var _rest := 1.0
var _hurry := false


static func is_near(town: SettlementTown, cell: Vector2i) -> bool:
	return town != null and town.bounds.grow(NEAR_TILES).has_point(cell)


## `scenery` false: only the townsfolk (the 3D view shows no 2D props and houses).
func setup(town: SettlementTown, scenery := true) -> void:
	if scenery:
		_steps.append_array(PropArt.warm_steps())
		_steps.append_array(BuildingKit.warm_steps())
	for look: Array in SettlementStreamer.townsfolk_looks(town):
		_steps.append(_look_step.bind(look))


func done() -> bool:
	return _steps.is_empty() and not _running.is_valid()


## No more resting between pieces (the screen is black: the hero is arriving at the city).
func hurry() -> void:
	_hurry = true


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	if _running.is_valid():
		if not bool(_running.call()):
			return
		_running = Callable()
		_rest = GAP
	if _steps.is_empty():
		return
	_rest -= delta
	if _rest > 0.0 and not _hurry:
		return
	var next: Callable = _steps.pop_front()
	_running = next.call()


func _look_step(look: Array) -> Callable:
	if HeroSprites.is_cached(look[0], look[1], HeroSprites.WALK_ONLY_COLUMNS):
		return func() -> bool: return true
	var made: Array = []
	var task := ThreadJobs.start(func() -> void: made.append(HeroSprites.build(look[0], look[1], HeroSprites.WALK_ONLY_COLUMNS)), "city look")
	return func() -> bool:
		if not ThreadJobs.is_done(task):
			return false
		ThreadJobs.wait(task)
		HeroSprites.put_cached(look[0], look[1], made[0], HeroSprites.WALK_ONLY_COLUMNS)
		return true
