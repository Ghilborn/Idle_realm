class_name Caravan
extends RefCounted
## One abstract trade caravan (see TradeNetwork). It is pure data plus a state flag, so a
## walker can later be placed along its road: `from_id` -> `to_id`, `progress` 0..1.

const IDLE := "idle"
const TRAVEL := "travel"

var id: int = 0
var home: String = ""
## While idle: the node it waits at (`from_id`). While travelling: edge from_id -> to_id.
var from_id: String = ""
var to_id: String = ""
var progress: float = 0.0
var distance: float = 0.0
var state: String = IDLE
var wait_left: float = 0.0
var capacity: int = 40
## Goods carried: item id -> units (empty on a repositioning trip).
var cargo: Dictionary = {}
var unit_cost: float = 0.0
var trips: int = 0
var profit: float = 0.0
var idle_fails: int = 0
## Final destination of the trip (to_id is the next stop on the way).
var dest: String = ""


func to_dict() -> Dictionary:
	return {"id": id, "home": home, "from": from_id, "to": to_id, "progress": progress, "distance": distance, "state": state, "wait": wait_left, "capacity": capacity, "cargo": cargo.duplicate(), "unit_cost": unit_cost, "trips": trips, "profit": profit, "fails": idle_fails, "dest": dest}


static func from_dict(d: Dictionary) -> Caravan:
	var c := Caravan.new()
	c.id = int(d.get("id", 0))
	c.home = String(d.get("home", ""))
	c.from_id = String(d.get("from", ""))
	c.to_id = String(d.get("to", ""))
	c.progress = float(d.get("progress", 0.0))
	c.distance = float(d.get("distance", 0.0))
	c.state = String(d.get("state", IDLE))
	c.wait_left = float(d.get("wait", 0.0))
	c.capacity = int(d.get("capacity", 40))
	c.cargo = {}
	var src: Dictionary = d.get("cargo", {})
	for k: String in src:
		c.cargo[k] = float(src[k])
	c.unit_cost = float(d.get("unit_cost", 0.0))
	c.trips = int(d.get("trips", 0))
	c.profit = float(d.get("profit", 0.0))
	c.idle_fails = int(d.get("fails", 0))
	c.dest = String(d.get("dest", ""))
	return c


## What a visual walker needs: where on which road it is, and what it carries.
func view() -> Dictionary:
	return {"id": id, "state": state, "from": from_id, "to": to_id, "dest": dest, "progress": progress, "cargo": cargo.duplicate()}
