class_name JumpWarmer
extends Node
## Keeps far jumps (waystone, Teleport, respawn) from stalling the game, without a black screen.
##  - Ahead of time: the places the hero may jump to next (`targets`, soonest first) are prepared a
##    little a frame during normal play (roads, nearby cities, service walk fields, monster sheets;
##    not the chunks, which would stay loaded while the hero is elsewhere).
##  - At the jump (`Hero.jump_gate` points at `begin`): the hero stands channelling for `min_wait`
##    seconds while whatever is left is prepared with a bigger budget (the game keeps animating),
##    then `go` makes the move. If it is still not ready it keeps channelling; the log says so once.
## All timing runs through `step(delta)` so tests can drive it.

const BG_BUDGET_USEC := 1500  # a frame's share of the background preparing
const CHANNEL_BUDGET_USEC := 24000  # a frame's share while the hero channels (frames of 50-60 ms: the game stays animated)
const MAX_WAIT := 30.0  # give up preparing after this long and jump anyway
const LOG_AFTER := 4.0  # a wait longer than this is logged once
const SCAN_EVERY := 1.0  # how often the target list is asked for again
const COOLDOWN_PER_MS := 0.005  # seconds of rest per ms of a background step that took long (an indivisible lookup)

## Callable(to: Vector2i, budget_usec: int, full: bool) -> bool: prepares the ground a little, true
## when ready. `full` (at the jump) includes the chunks and monster sheets round the goal.
var prepare: Callable
## Callable() -> Array[Vector2i]: the likely next jump goals, soonest first.
var targets: Callable
var _warm: Dictionary = {}  # goal -> true once prepared in the background
var _queue: Array[Vector2i] = []
var _scan := 0.0
var _rest := 0.0
var _wanted := Vector2i(-1000000000, 0)  # asked for by want(): kept first in the queue
var _to := Vector2i.ZERO
var _go: Callable
var _min := 0.0
var _t := 0.0
var _ready := false
var _logged := false
var channel_seconds := 0.0  # how long the last jump waited (tests, profiling)


## Starts a jump to `to`; `go` makes the move once the hero has channelled `min_wait` seconds and the
## ground is ready.
func begin(to: Vector2i, go: Callable, min_wait: float = 0.0) -> void:
	if is_channelling():
		go.call()  # (already waiting: do not stack)
		return
	_to = to
	_go = go
	_min = min_wait
	_t = 0.0
	_ready = false
	_logged = false


func is_channelling() -> bool:
	return _go.is_valid()


func is_warm(goal: Vector2i) -> bool:
	return _warm.has(goal)


## Asks for `goal` to be prepared before the other likely goals (a jump the hero wants to make).
func want(goal: Vector2i) -> void:
	if _warm.has(goal):
		return
	_queue.erase(goal)
	_queue.push_front(goal)
	_wanted = goal
	_rest = 0.0


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	if _go.is_valid():
		_t += delta
		if not _ready:
			_ready = not prepare.is_valid() or bool(prepare.call(_to, CHANNEL_BUDGET_USEC, true))
		if _t > LOG_AFTER and not _ready and not _logged:
			_logged = true
			print("JumpWarmer: still preparing the jump to %s after %.1f s" % [_to, _t])
		if (_ready and _t >= _min) or _t > MAX_WAIT:
			var go := _go
			_go = Callable()
			channel_seconds = _t
			go.call()
		return
	if not prepare.is_valid() or not targets.is_valid():
		return
	_scan -= delta
	if _scan <= 0.0:
		_scan = SCAN_EVERY
		_queue.clear()
		if not _warm.has(_wanted) and _wanted.x > -900000000:
			_queue.append(_wanted)
		for c: Vector2i in targets.call():
			if not _warm.has(c) and c != _wanted:
				_queue.append(c)
	_rest -= delta
	if _queue.is_empty() or _rest > 0.0:
		return
	var t0 := Time.get_ticks_usec()
	if bool(prepare.call(_queue[0], BG_BUDGET_USEC, false)):
		_warm[_queue[0]] = true
		_queue.pop_front()
	var took_ms := (Time.get_ticks_usec() - t0) / 1000.0
	if took_ms > 8.0:
		_rest = took_ms * COOLDOWN_PER_MS  # (a 100 ms lookup: half a second of ordinary frames after it)
	Prof.add("jump.background", t0)
