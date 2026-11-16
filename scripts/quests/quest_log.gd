class_name QuestLog
extends RefCounted
## The hero's quests: what's on offer, what they've taken on, and what they've finished.
## A quest is a plain Dictionary (see Quests.generate for its fields) so it saves as is.
## The player picks one active quest as the priority: the hero works toward it first,
## but still chooses when.

signal changed

var quests: Array[Dictionary] = []
var priority_id := ""
var next_id := 1
var npc_seen: Dictionary = {}  # npc name -> game time they last offered something
var last_overheard := -1.0e9
var last_offer := -1.0e9  # game time of the latest offer (offers are rationed to a few a day)
var since_uncommon := 0  # offers since one was uncommon or better


func offered() -> Array[Dictionary]:
	return _in_state("offered")


func active() -> Array[Dictionary]:
	return _in_state("active")


func finished() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for q in quests:
		if String(q["state"]) in ["done", "failed"]:
			out.append(q)
	out.reverse()  # newest first
	return out


func _in_state(state: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for q in quests:
		if String(q["state"]) == state:
			out.append(q)
	return out


func get_quest(id: String) -> Dictionary:
	for q in quests:
		if String(q["id"]) == id:
			return q
	return {}


func priority() -> Dictionary:
	return get_quest(priority_id) if priority_id != "" else {}


## Puts a freshly generated quest on offer (the oldest unaccepted offer makes room).
func offer(q: Dictionary) -> void:
	q["id"] = "q%d" % next_id
	next_id += 1
	q["state"] = "offered"
	quests.append(q)
	var limit := int(Quests.data().get("limits", {}).get("offered", 6))
	var extra := offered()
	while extra.size() > limit:
		quests.erase(extra[0])
		extra.remove_at(0)
	_trim()
	changed.emit()


func accept(id: String) -> bool:
	var q := get_quest(id)
	var limit := int(Quests.data().get("limits", {}).get("active", 5))
	if q.is_empty() or String(q["state"]) != "offered" or active().size() >= limit:
		return false
	q["state"] = "active"
	if priority_id == "":
		priority_id = id  # the first quest taken is the priority until the player says otherwise
	changed.emit()
	return true


func decline(id: String) -> void:
	var q := get_quest(id)
	if not q.is_empty() and String(q["state"]) == "offered":
		quests.erase(q)
		changed.emit()


func abandon(hero: Hero, id: String) -> void:
	var q := get_quest(id)
	if q.is_empty() or String(q["state"]) != "active":
		return
	q["state"] = "failed"
	Quests.drop_quest_items(hero, q)
	if priority_id == id:
		priority_id = ""
	changed.emit()


func set_priority(id: String) -> void:
	var q := get_quest(id)
	if not q.is_empty() and String(q["state"]) == "active":
		priority_id = id
		changed.emit()


func finish(q: Dictionary, state: String) -> void:
	q["state"] = state
	if priority_id == String(q["id"]):
		priority_id = ""
		var rest := active()
		if not rest.is_empty():
			priority_id = String(rest[0]["id"])  # the next one steps up
	_trim()
	changed.emit()


## Keeps only the last few finished quests.
func _trim() -> void:
	var keep := int(Quests.data().get("limits", {}).get("history", 12))
	var done: Array[Dictionary] = []
	for q in quests:
		if String(q["state"]) in ["done", "failed"]:
			done.append(q)
	while done.size() > keep:
		quests.erase(done[0])
		done.remove_at(0)


func to_dict() -> Dictionary:
	return {"quests": quests.duplicate(true), "priority": priority_id, "next_id": next_id,
		"npc_seen": npc_seen.duplicate(), "last_overheard": last_overheard, "last_offer": last_offer, "since_uncommon": since_uncommon}


func from_dict(d: Dictionary) -> void:
	quests.clear()
	for q: Dictionary in d.get("quests", []):
		quests.append(q)
	priority_id = String(d.get("priority", ""))
	next_id = int(d.get("next_id", 1))
	npc_seen = (d.get("npc_seen", {}) as Dictionary).duplicate()
	last_overheard = float(d.get("last_overheard", -1.0e9))
	last_offer = float(d.get("last_offer", -1.0e9))
	since_uncommon = int(d.get("since_uncommon", 0))


## Quests done in the field whose rewards are waiting for the player (Finish).
func waiting() -> Array[Dictionary]:
	return _in_state("ready")


## Is there already a quest like this one on offer, under way or waiting? (The same job twice
## at once would look like a mistake.) Same kind and the same target, place, item or title.
func has_similar(q: Dictionary) -> bool:
	for o in quests:
		if not (String(o["state"]) in ["offered", "active", "ready"]):
			continue
		if String(o["title"]) == String(q["title"]):
			return true
		if String(o["kind"]) != String(q["kind"]):
			continue
		for key in ["item", "monster", "dest_name", "villain", "thing", "place"]:
			var a := str(o.get(key, ""))
			if a != "" and not a.begins_with("quest_") and a == str(q.get(key, "")):
				return true
	return false
