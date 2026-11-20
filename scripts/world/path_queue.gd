class_name PathQueue
extends RefCounted
## Budgeted path requests (roadmap 14.5, docs/plans/14_5_nav.md). Townsfolk don't search on the
## spot: they ask for a path (request), get a Ticket and wait a frame or two. The queue serves
## tickets in the order they came, spending at most `queue_budget_ms` (data/nav.json) a frame:
## first building the NavGrid chunks the search will read (a chunk the world hasn't generated yet
## is slow, so they are built one by one, across frames), then the search itself. At least one
## step of work is done every frame, so nothing waits for ever. The hero and monsters still call
## GridPathfinder.find_path directly (synchronously).
##
## There is no node driving it: whoever waits on a ticket calls poll() every frame, and the first
## poll of a frame does that frame's work. A "frame" is an engine frame; when tests and tools step
## walkers by hand in a loop (no engine frames pass), a ticket polled a second time starts the next.
##
## One per WorldGenerator (PathQueue.of).

## A path request. `done` turns true once `path` holds the answer (empty: no way).
class Ticket:
	var from: Vector2i
	var to: Vector2i
	var margin := 10
	var ignore_locks := false
	var done := false
	var cancelled := false
	var path: Array[Vector2i] = []
	var asked_frame := 0  # (stats: the frame it was asked in)
	var job: GridPathfinder.Job = null  # the search under way (resumed frame by frame)


var budget_usec := 2000
## Stats.
var served := 0
var frames_worked := 0
var max_frame_usec := 0  # the most work done in one frame
var max_wait_frames := 0
var total_usec := 0
var max_search_usec := 0  # the longest one slice of searching (chunk building not counted)
var slices := 0  # search slices worked (a search over budget takes several)

var _queue: Array[Ticket] = []
var _frame := -1  # engine frame of the current budget window
var _polled: Dictionary = {}  # tickets polled in this frame (a second poll: a new frame by hand)
var _used := 0  # usec of work done in this window
var _window := 0  # windows so far (a frame counter that also ticks when tests step by hand)
var _did_work := false  # this window has done its (at least one) step of work


static func of(gen: WorldGenerator) -> PathQueue:
	if gen.has_meta("path_queue"):
		return gen.get_meta("path_queue")
	var q := PathQueue.new()
	gen.set_meta("path_queue", q)
	return q


func _init() -> void:
	var d := NavGrid.data()
	budget_usec = int(GameData.num(d, "queue_budget_ms", 2.0) * 1000.0)


## Asks for a path from `from` to `to` (as GridPathfinder.find_path; `ignore_locks` for walkers with
## keys).
func request(from: Vector2i, to: Vector2i, margin: int = 10, ignore_locks: bool = false) -> Ticket:
	var t := Ticket.new()
	t.from = from
	t.to = to
	t.margin = margin
	t.ignore_locks = ignore_locks
	t.asked_frame = _window
	_queue.append(t)
	return t


## Drops a ticket that is no longer wanted (its walker was freed, or chose something else).
func cancel(t: Ticket) -> void:
	if t == null:
		return
	t.cancelled = true
	_queue.erase(t)


func pending() -> int:
	return _queue.size()


## True once `t` is answered. Does this frame's queued work first (if there is budget left).
func poll(gen: WorldGenerator, t: Ticket) -> bool:
	if not t.done:
		if _polled.has(t) and Engine.get_process_frames() == _frame:
			new_frame()  # (stepped by hand: this ticket's walker is on its next frame)
		_polled[t] = true
		pump(gen)
	return t.done


## Serves waiting tickets, oldest first, until this frame's budget is spent.
func pump(gen: WorldGenerator) -> void:
	_roll_window()
	if _queue.is_empty() or (_used >= budget_usec and _did_work):
		return
	var t0 := Time.get_ticks_usec()
	var deadline := t0 + maxi(0, budget_usec - _used)
	while not _queue.is_empty():
		var t: Ticket = _queue[0]
		if t.job == null:
			if not _prepare(gen, t, deadline):
				break  # its chunks are still being built (next frame)
			var ins := gen.interiors
			ins.ignore_locks = t.ignore_locks
			t.job = GridPathfinder.begin(gen, t.from, t.to, t.margin)
			ins.ignore_locks = false
		var ts := Time.get_ticks_usec()
		if not t.job.done:
			t.job.step(deadline)
		slices += 1
		max_search_usec = maxi(max_search_usec, Time.get_ticks_usec() - ts)
		if not t.job.done:
			break  # out of budget: the search carries on next frame
		_queue.pop_front()
		t.path = t.job.path
		t.job = null
		t.done = true
		served += 1
		max_wait_frames = maxi(max_wait_frames, _window - t.asked_frame)
		if Time.get_ticks_usec() >= deadline:
			break
	var used := Time.get_ticks_usec() - t0
	_used += used
	_did_work = true
	total_usec += used
	max_frame_usec = maxi(max_frame_usec, _used)



## Starts a new frame's budget now (tests).
func new_frame() -> void:
	_frame = -1
	_roll_window()


func _roll_window() -> void:
	var f := Engine.get_process_frames()
	if f != _frame:
		_frame = f
		_polled.clear()
		_used = 0
		_did_work = false
		_window += 1
		frames_worked += 1


## Builds the NavGrid chunks `t`'s search will read, one at a time until `deadline` (at least one
## per frame). True when they are all there.
func _prepare(gen: WorldGenerator, t: Ticket, deadline: int) -> bool:
	if t.from == t.to or not NavGrid.enabled or not gen.is_walkable(t.to):
		return true
	var region := GridPathfinder.search_region(t.from, t.to, t.margin)
	if not GridPathfinder.cacheable(region):
		return true  # (too big to search, or dungeon space: find_path answers at once)
	var nav := NavGrid.of(gen)
	var first := true
	while true:
		var k := nav.missing_chunk(gen, region)
		if k == NavGrid.NONE:
			return true
		if not first and Time.get_ticks_usec() >= deadline:
			return false
		if not first and _used >= budget_usec:
			return false
		nav.build_chunk(gen, k)
		first = false
	return true


func stats() -> String:
	return "%d served, max wait %d frames, most work in a frame %.2f ms, longest search slice %.2f ms, all %.0f ms" % [
		served, max_wait_frames, max_frame_usec / 1000.0, max_search_usec / 1000.0, total_usec / 1000.0]
