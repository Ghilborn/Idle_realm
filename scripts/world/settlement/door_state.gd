class_name DoorState
extends RefCounted
## One door's state (roadmap 14.4): how far it stands open (0 shut .. 1 wide open), and whether it
## is locked. It swings open while someone is in the doorway or about to step through, and shuts a
## moment after they have gone. A locked door (a shop or home at night) opens only for someone
## leaving from inside; nobody gets in (Interiors closes the step in for the pathfinder).

const OPEN_SPEED := 3.5  # of a full swing per second
const CLOSE_DELAY := 0.8  # seconds it stays open after the doorway clears

var open := 0.0
var locked := false
var _hold := 0.0


## Advances the door by `delta` seconds. `someone`: a walker in the doorway or on either side of
## it; `from_inside`: one on the inner side or in the doorway itself. Returns true if anything
## that is drawn changed.
func update(delta: float, someone: bool, from_inside: bool, lock: bool) -> bool:
	var was_open := open
	var was_locked := locked
	locked = lock
	var want := from_inside if lock else someone
	if want:
		_hold = CLOSE_DELAY
	else:
		_hold = maxf(0.0, _hold - delta)
	open = move_toward(open, 1.0 if _hold > 0.0 else 0.0, OPEN_SPEED * delta)
	return absf(open - was_open) > 0.0001 or locked != was_locked


func is_shut() -> bool:
	return open <= 0.0
