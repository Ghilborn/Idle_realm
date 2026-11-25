class_name ThreadJobs
extends RefCounted
## Every background job of the game (worker-pool tasks) is started through here, so that all of them can
## be waited for before the process quits: a worker still running while the world, its generator or the
## statics are torn down crashes at exit. Owners wait for their own jobs with `wait` (a job is waited
## for once); the test runner and the game's exit call `finish_all`.

static var _live: Dictionary = {}  # task id -> true


## Starts `job` on a worker thread; returns the task id.
static func start(job: Callable, description: String = "") -> int:
	var id := WorkerThreadPool.add_task(job, false, description)
	_live[id] = true
	return id


## Is the job done (so that `wait` returns at once)?
static func is_done(id: int) -> bool:
	return not _live.has(id) or WorkerThreadPool.is_task_completed(id)


## Waits for one job (a second call, or a job not started here, does nothing).
static func wait(id: int) -> void:
	if _live.erase(id):
		WorkerThreadPool.wait_for_task_completion(id)


## Jobs started and not yet waited for.
static func pending() -> int:
	return _live.size()


## Waits for every job still going (before quitting).
static func finish_all() -> void:
	for id: int in _live.keys():
		WorkerThreadPool.wait_for_task_completion(id)
	_live.clear()
