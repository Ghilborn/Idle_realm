class_name Life
extends RefCounted
## The hero's inner life (data/life.json): needs, mood and passing thoughts, short-term
## wishes, a lifelong aspiration, friendships and a daily rhythm. The player only ticks
## which activities the hero may spend time on (interests); how much the hero feels like
## each one right now comes from here, and is written into hero.priorities for the Brain.
##
##  - Needs (company, fun, comfort, purpose, safety) drain over time and are refilled by
##    what the hero does. A low need pushes up the drives that would refill it.
##  - Mood is the needs plus thoughts ("Had a good chat with Mara", "Died horribly").
##    Happy heroes learn a little faster.
##  - Wishes are small goals the hero sets for itself ("Reach 30% Mining", "A bed for
##    the house"). They boost the matching drives and feel good when they come true.
##  - The aspiration is the one big dream that colours which wishes come up.
##  - Doing one thing for too long palls (satiation), so the hero's day has variety.
##
## With `autonomy` off (tests of other systems) priorities are left exactly as set.

signal changed

const PATH := "res://data/life.json"
const MAIN_KEYS := ["explore", "gather", "combat", "craft", "build"]
const SHARE_KEYS := ["mining", "lumberjacking", "fishing", "smithing", "woodworking", "tailoring", "scribing"]
const EXTRA_KEYS := ["social", "train", "home"]
const ALWAYS := ["build", "social", "train", "home"]
const SHARES := {"gather": ["mining", "lumberjacking", "fishing"], "craft": ["smithing", "woodworking", "tailoring", "scribing"]}
const NEED_KEYS := ["social", "fun", "comfort", "purpose", "safety"]
## Which interests a skill belongs to (wishes about a skill boost these).
const SKILL_KEYS := {
	"mining": ["gather", "mining"], "lumberjacking": ["gather", "lumberjacking"], "fishing": ["gather", "fishing"],
	"blacksmithing": ["craft", "smithing"], "carpentry": ["craft", "woodworking"], "tailoring": ["craft", "tailoring"], "scribing": ["craft", "scribing"],
	"swordsmanship": ["combat", "train"], "mace_fighting": ["combat", "train"], "archery": ["combat", "train"], "wrestling": ["combat", "train"], "parrying": ["combat", "train"],
	"tactics": ["combat", "train"], "magery": ["combat", "train"], "exploration": ["explore"],
}

static var _data: Dictionary = {}

var hero: Hero
var autonomy := false  # true in the real game: this class sets hero.priorities
var interests: Dictionary = {}  # key -> bool (the player's checkboxes)
var levels: Dictionary = {}  # key -> base strength of a ticked interest (0-100)
var needs: Dictionary = {}  # key -> 0..1
var thoughts: Array = []  # [{id, text, mood, until}]
var wants: Array = []  # [{id, kind, text, keys, ...}]
var aspiration := ""
var aspiration_stage := 0  # quarters reached (0-4)
var friends: Dictionary = {}  # npc name -> {score, last, role}
var recent: Dictionary = {}  # main key -> seconds spent lately (decays)
var last_train := -1.0e9
var last_tavern := -1.0e9
var next_want_at := 0.0
var want_seq := 1
var day_offset := 0.0
var _tick_acc := 0.0


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


func _init(owner: Hero) -> void:
	hero = owner
	for k: String in NEED_KEYS:
		needs[k] = 0.8
	for k: String in MAIN_KEYS + SHARE_KEYS:
		interests[k] = false
		levels[k] = float(data()["interest_level"])
	for k: String in EXTRA_KEYS:
		interests[k] = true
		levels[k] = float(data()["interest_level"])
	for k: String in MAIN_KEYS:
		recent[k] = 0.0


## Takes the starting interests from the hero's priorities (an archetype's, or an old save's):
## anything above zero is ticked, at about that strength.
func adopt_priorities() -> void:
	for k: String in MAIN_KEYS + SHARE_KEYS:
		var v := float(hero.priorities.get(k, 0.0))
		interests[k] = v > 0.0
		levels[k] = clampf(v, 40.0, 90.0) if v > 0.0 else float(data()["interest_level"])
	# Nothing ticked at all (an old save with every slider at zero)? Don't leave the hero idle.
	var any := false
	for k: String in MAIN_KEYS:
		any = any or bool(interests[k])
	if not any:
		interests["explore"] = true
		interests["gather"] = true
	if aspiration == "":
		_pick_aspiration()
	day_offset =hero.rng().randf() * 0.15 * float(data()["day_seconds"])


func set_interest(key: String, on: bool) -> void:
	if not interests.has(key):
		return
	interests[key] = on
	# A share (Fishing...) is no use with its parent (Gather) off: ticking one ticks the other.
	if on and key in ["mining", "lumberjacking", "fishing"]:
		interests["gather"] = true
	if on and key in ["smithing", "woodworking", "tailoring", "scribing"]:
		interests["craft"] = true
	apply()
	changed.emit()


func is_interested(key: String) -> bool:
	if key in ALWAYS:
		return true  # building, company, training and home life happen behind the scenes
	return bool(interests.get(key, false))


# --- Time passing -----------------------------------------------------------------------------

## Called every frame (and in big steps while catching up on time away).
func tick(delta: float) -> void:
	var p := hero.personality
	var nd: Dictionary = data()["needs"]
	var drain := {
		"social": p.bias("town"), "fun": 1.0 + p.k("randomness"), "comfort": p.bias("home") * (1.0 if hero.house != null else 0.5), "purpose": 1.0,
	}
	for k: String in drain:
		var secs := float(nd[k]["drain_seconds"])
		needs[k] = clampf(float(needs[k]) - delta / secs * clampf(float(drain[k]), 0.5, 2.0), 0.0, 1.0)
	needs["safety"] = clampf(float(needs["safety"]) + delta / float(nd["safety"]["recover_seconds"]), 0.0, 1.0)
	if hero.house == null:
		needs["comfort"] = minf(float(needs["comfort"]), 0.6)  # an inn is never quite home
	if hero.health_fraction() < 0.4:
		needs["safety"] = minf(float(needs["safety"]), 0.25 + hero.health_fraction())
	# What the hero is doing now counts toward "done a lot of this lately".
	var key := activity_key(int(hero.plan.get("act", -1)))
	var window := float(data()["satiation"]["window_seconds"])
	for k: String in recent:
		recent[k] = maxf(0.0, float(recent[k]) - delta * float(recent[k]) / window)
	if key != "" and recent.has(key):
		recent[key] = float(recent[key]) + delta
	if key == "explore":
		needs["fun"] = minf(1.0, float(needs["fun"]) + delta / 420.0)  # a change of scene
	elif key == "gather" and int(hero.plan.get("act", -1)) == Brain.Act.FISH:
		needs["fun"] = minf(1.0, float(needs["fun"]) + delta / 900.0)  # fishing is restful
	_tick_acc += delta
	if _tick_acc >= 4.0:
		_tick_acc = 0.0
		_slow_tick()


func _slow_tick() -> void:
	var now := hero.clock
	var before := thoughts.size()
	thoughts = thoughts.filter(func(t: Dictionary) -> bool: return float(t["until"]) > now)
	_check_wants()
	if wants.size() < int(data()["wants"]["max"]) and now >= next_want_at:
		next_want_at = now + float(data()["wants"]["new_every_seconds"])
		_new_want()
	_check_aspiration()
	_morning_after()
	if hero.house == null and is_interested("build") and not _has_thought("homeless") and float(needs["comfort"]) < 0.3:
		think("homeless")
	hero.skills.mood_factor = lerpf(float(data()["mood_skill_gain"][0]), float(data()["mood_skill_gain"][1]), mood()) if autonomy else 1.0
	apply()
	if thoughts.size() != before:
		changed.emit()


## How much of the day has gone, from dawn: 0 to 1.
func day_share() -> float:
	var day := float(data()["day_seconds"])
	return fposmod(hero.clock + day_offset, day) / day


## The part of the day: {name, work, social, home} (see "phases").
func phase() -> Dictionary:
	var f := day_share()
	for ph: Dictionary in data()["phases"]:
		if f < float(ph["until"]):
			return ph
	return data()["phases"][0]


## Which main interest an act belongs to ("" for none).
static func activity_key(act: int) -> String:
	match act:
		Brain.Act.EXPLORE, Brain.Act.VISIT, Brain.Act.ENTER, Brain.Act.DESCEND:
			return "explore"
		Brain.Act.MINE, Brain.Act.CHOP, Brain.Act.FISH, Brain.Act.SEARCH_ORE, Brain.Act.SEARCH_TREES, Brain.Act.SEARCH_WATER, Brain.Act.FORAGE:
			return "gather"
		Brain.Act.FIGHT, Brain.Act.CHALLENGE:
			return "combat"
		Brain.Act.CRAFT:
			return "craft"
		Brain.Act.BUILD:
			return "build"
	return ""


# --- Drives -> priorities ----------------------------------------------------------------------

## How much the hero feels like a main activity right now, as a multiplier on its level.
func drive(key: String) -> float:
	var m := 1.0
	match key:
		"explore":
			m += 1.6 * (1.0 - float(needs["fun"]))  # boredom sends the hero wandering
		"gather":
			m *= 0.8 + 0.5 * (1.0 - float(needs["purpose"]))  # work matters most to a hero short of purpose
		"combat":
			m *= 0.45 + 0.75 * float(needs["safety"])
			m *= 0.8 + 0.5 * (1.0 - float(needs["purpose"]))
			m += 0.3 * (1.0 - float(needs["fun"]))  # and a fight is never dull
		"craft":
			m *= 0.75 + 0.6 * (1.0 - float(needs["purpose"]))
		"build":
			m += 1.0 * (1.0 - float(needs["comfort"]))
	m *= want_boost(key)
	if aspiration != "" and (aspiration_def()["keys"] as Array).has(key):
		m *= float(data()["aspiration_boost"])
	m *= variety(key)
	m *= float(phase()["work"])
	return m


func want_boost(key: String) -> float:
	for w: Dictionary in wants:
		if (w["keys"] as Array).has(key):
			return float(data()["wants"]["boost"])
	return 1.0


## Writes the drives into hero.priorities (the Brain's sliders of old).
func apply() -> void:
	if not autonomy:
		return
	var quest_needs := Quests.needs(hero)
	for k: String in MAIN_KEYS:
		var quest := float(quest_needs.get(k, 0.0))
		if is_interested(k):
			hero.priorities[k] = clampf(float(levels[k]) * drive(k) * (1.0 + 0.5 * quest), 0.0, 180.0)
		elif quest > 0.0:
			hero.priorities[k] = clampf(float(levels[k]) * drive(k) * quest, 0.0, 160.0)  # a quest needs it: done anyway
		else:
			# Unticked is a nudge, not a ban: a little of it now and then, more on a whim.
			var share := float(data()["whim"]["share"]) * (1.6 if on_a_whim(k) else 0.6)
			hero.priorities[k] = float(levels[k]) * share * drive(k)
	for parent: String in SHARES:
		var kinds: Array = SHARES[parent]
		var any := false
		for k: String in kinds:
			any = any or is_interested(k)
		for k: String in kinds:
			# With no kind ticked (a parent done only on a whim), any kind will do.
			var wanted := is_interested(k) or (not any and not is_interested(parent)) or quest_needs.has(k)
			hero.priorities[k] = float(levels[k]) * want_boost(k) * (2.0 if quest_needs.has(k) else 1.0) if wanted else 0.0


## Unticked, but the hero feels like it anyway (a need is pushing hard)?
func on_a_whim(key: String) -> bool:
	return not is_interested(key) and MAIN_KEYS.has(key) and drive(key) >= float(data()["whim"]["drive"])


## How dark it is, 0 (day) to 1 (the dead of night), with a short dusk and dawn.
func night_amount() -> float:
	var day := float(data()["day_seconds"])
	var f := fposmod(hero.clock + day_offset, day) / day
	var night_from := float(data()["phases"][2]["until"])
	var fade := 0.03
	if f >= night_from:
		return 1.0
	if f >= night_from - fade:
		return (f - (night_from - fade)) / fade
	if f < fade:
		return 1.0 - f / fade
	return 0.0


## An evening at the tavern: company, cheer and a seat by the fire (and the price of an ale).
func tavern_visit() -> void:
	var t: Dictionary = data()["tavern"]
	fill("social", float(t["social"]))
	fill("fun", float(t["fun"]))
	fill("comfort", float(t["comfort"]))
	Economy.pay(hero, int(t["ale_gold"]))
	think("tavern")


# --- Mood and thoughts -------------------------------------------------------------------------

func mood() -> float:
	var nd: Dictionary = data()["needs"]
	var total := 0.0
	var weight := 0.0
	for k: String in NEED_KEYS:
		total += float(needs[k]) * float(nd[k]["mood"])
		weight += float(nd[k]["mood"])
	var m := 0.2 + 0.6 * total / weight
	for t: Dictionary in thoughts:
		m += float(t["mood"])
	return clampf(m, 0.0, 1.0)


func mood_word() -> String:
	var m := mood()
	for row: Array in data()["mood_words"]:
		if m < float(row[0]):
			return String(row[1])
	return "Content"


## Adds a passing thought (data "thoughts"); a repeat refreshes the old one.
func think(id: String, params: Dictionary = {}) -> void:
	var def: Dictionary = (data()["thoughts"] as Dictionary).get(id, {})
	if def.is_empty():
		return
	var text := String(def["text"]).format(params)
	for t: Dictionary in thoughts:
		if t["id"] == id:
			t["text"] = text
			t["until"] = hero.clock + float(def["seconds"])
			changed.emit()
			return
	thoughts.append({"id": id, "text": text, "mood": float(def["mood"]), "until": hero.clock + float(def["seconds"])})
	if thoughts.size() > 8:
		thoughts.remove_at(0)
	changed.emit()


func _has_thought(id: String) -> bool:
	for t: Dictionary in thoughts:
		if t["id"] == id:
			return true
	return false


## What's on the hero's mind, most pressing first: low needs, then thoughts.
func mind_lines() -> Array[String]:
	var out: Array[String] = []
	var nd: Dictionary = data()["needs"]
	for k: String in NEED_KEYS:
		if float(needs[k]) < 0.3:
			out.append("Feeling %s" % nd[k]["low"])
	for i in range(thoughts.size() - 1, -1, -1):
		out.append(String(thoughts[i]["text"]))
	return out


func fill(need: String, amount: float) -> void:
	if needs.has(need):
		needs[need] = clampf(float(needs[need]) + amount, 0.0, 1.0)


# --- Things that happen to the hero ------------------------------------------------------------

func on_kill(risk: float) -> void:
	fill("fun", 0.05)
	fill("purpose", 0.02 + 0.08 * clampf(risk, 0.0, 1.0))
	if risk > 0.45:
		think("victory")
	_count("kills")


func on_death() -> void:
	needs["safety"] = 0.0
	think("died")


func on_quest_done() -> void:
	fill("purpose", 0.4)
	fill("social", 0.15)
	think("quest")


func on_rare_find() -> void:
	fill("fun", 0.2)
	fill("purpose", 0.15)
	think("rare")


func on_skill_milestone(skill_id: String) -> void:
	fill("purpose", 0.25)
	think("skill", {"what": Skills.display_name(skill_id)})


func on_new_place() -> void:
	fill("fun", 0.35)
	think("new_place")
	_count("places")


func on_town_visit() -> void:
	fill("social", 0.06)  # passing faces; real company takes a proper chat
	fill("comfort", 0.15 if hero.house == null else 0.1)  # an inn bed, for those without a home


func on_crafted() -> void:
	fill("purpose", 0.02)


## How freely the hero spends on everyday things: much less while wishing for a house (or a
## bigger one), so the gold for the deed isn't frittered away on materials.
func saving_factor() -> float:
	for w: Dictionary in wants:
		if String(w["kind"]) in ["house", "bigger_house"]:
			return 0.25
	return 0.6 if aspiration == "lord_of_the_manor" or (hero.house == null and is_interested("build")) else 1.0


## A stop at home: rest, comfort (more in a well-furnished house) and a little pottering.
func at_home() -> String:
	var h := hero.house
	if h == null:
		return ""
	var comfort := h.comfort()
	fill("comfort", 0.45 + 0.5 * clampf(comfort / 10.0, 0.0, 1.0))
	fill("safety", 0.3)
	think("home", {"what": h.kind_name().to_lower()})
	var chores: Array = data()["home_chores"]
	return String(chores[hero.rng().randi_range(0, chores.size() - 1)])


func on_decorated(piece_name: String) -> void:
	fill("comfort", 0.3)
	fill("purpose", 0.15)
	think("decor", {"what": piece_name.to_lower()})
	_count("decor")


func _count(what: String) -> void:
	for w: Dictionary in wants:
		if String(w.get("counts", "")) == what:
			w["have"] = int(w.get("have", 0)) + 1


# --- Wishes ------------------------------------------------------------------------------------

func _check_wants() -> void:
	var now := hero.clock
	var i := 0
	while i < wants.size():
		var w: Dictionary = wants[i]
		if _want_done(w):
			wants.remove_at(i)
			fill("purpose", 0.3)
			think("wish", {"what": w["text"]})
			hero.stats["wishes_fulfilled"] = int(hero.stats.get("wishes_fulfilled", 0)) + 1
			hero.say("life", {"text": "A wish comes true for %s: %s." % [hero.hero_name, String(w["text"]).to_lower()]})
			next_want_at = minf(next_want_at, now + 30.0)
			changed.emit()
		elif now > float(w["expires"]) or _want_dead(w):
			wants.remove_at(i)
			think("wish_lost", {"what": w["text"]})
			changed.emit()
		else:
			i += 1


func _want_done(w: Dictionary) -> bool:
	match String(w["kind"]):
		"skill":
			return hero.skills.base(String(w["skill"])) >= float(w["goal"])
		"gold":
			return hero.gold + hero.bank_gold >= int(w["goal"])
		"house":
			return hero.house != null
		"bigger_house":
			return hero.house != null and hero.house.tier() >= int(w["goal"])
		"furniture":
			return hero.house != null and hero.house.furniture_count(String(w["piece"])) >= int(w["goal"])
		"quest":
			var q := hero.quests.get_quest(String(w["quest"]))
			return not q.is_empty() and String(q["state"]) == "done"
		"friend":
			return friend_count() >= int(w["goal"])
		"count":
			return int(w.get("have", 0)) >= int(w["goal"])
		"train":
			return last_train > float(w["born"])
	return false


## A wish that can no longer come true (its quest was dropped, its interest unticked).
func _want_dead(w: Dictionary) -> bool:
	if String(w["kind"]) == "quest":
		var q := hero.quests.get_quest(String(w["quest"]))
		return q.is_empty() or String(q["state"]) == "failed"
	for k: String in w["keys"]:
		if interests.has(k) and not is_interested(k):
			return true
	return false


## Thinks up a new wish from what the hero is like and what it's been doing.
func _new_want() -> void:
	var rng := hero.rng()
	var options: Array = []  # [weight, Dictionary]
	var asp_keys: Array = aspiration_def().get("keys", []) if aspiration != "" else []
	var have := {}
	for w: Dictionary in wants:
		have[String(w["kind"]) + String(w.get("skill", "")) + String(w.get("piece", "")) + String(w.get("counts", ""))] = true
	# Skills the hero practises (and may practise): the next step up.
	for sid: String in SKILL_KEYS:
		var keys: Array = SKILL_KEYS[sid]
		var allowed := true
		for k: String in keys:
			if k != "train" and not is_interested(k):
				allowed = false
		var v := hero.skills.base(sid)
		if not allowed or v >= Skills.cap() or have.has("skill" + sid):
			continue
		if v <= 0.0 and not (sid in ["mining", "lumberjacking", "fishing", "exploration"]):
			continue
		var goal := minf(Skills.cap(), float(floori(v / 5.0) + 1) * 5.0)
		var wgt := (1.0 + v / 40.0) if v > 0.0 else 0.3  # mostly about what the hero already does
		for k: String in keys:
			if asp_keys.has(k):
				wgt *= 1.8
		options.append([wgt, {"kind": "skill", "skill": sid, "goal": goal, "keys": keys,
			"text": "Reach %d%% %s" % [int(goal), Skills.display_name(sid)]}])
	# Money in the purse.
	if not have.has("gold"):
		var total := hero.gold + hero.bank_gold
		var step := maxi(100, int(total * 0.35 / 50.0) * 50)
		options.append([1.0 + maxf(0.0, hero.personality.bias("trade") - 1.0) * 2.0 + (1.5 if aspiration == "tycoon" else 0.0),
			{"kind": "gold", "goal": total + step, "keys": ["gather", "craft", "combat"], "text": "Save up %d gold" % (total + step)}])
	# The house: a home, then things for it, then a bigger one.
	if is_interested("build"):
		var home_w := 2.0 + (2.0 if asp_keys.has("build") else 0.0) + 2.0 * (1.0 - float(needs["comfort"]))
		if hero.house == null:
			if not have.has("house"):
				options.append([home_w * 1.5, {"kind": "house", "keys": ["build"], "text": "A home of my own"}])
		else:
			var piece := Housing.wish_piece(hero)
			if not piece.is_empty() and not have.has("furniture" + String(piece["id"])):
				options.append([home_w, {"kind": "furniture", "piece": piece["id"], "goal": hero.house.furniture_count(String(piece["id"])) + 1,
					"keys": ["build", "home"], "text": "%s for the house" % _a(String(piece["name"]))}])
			var nd := Housing.next_deed(hero)
			if not nd.is_empty() and not have.has("bigger_house") and hero.house.comfort() >= 4.0:
				options.append([home_w * 0.5, {"kind": "bigger_house", "goal": int(nd["tier"]), "keys": ["build"], "text": "Move up to %s" % _a(String(nd["name"]))}])
	# Somewhere new.
	if is_interested("explore") and not have.has("countplaces"):
		options.append([1.5 + 1.5 * (1.0 - float(needs["fun"])) + (1.5 if asp_keys.has("explore") else 0.0),
			{"kind": "count", "counts": "places", "goal": 1, "have": 0, "keys": ["explore"], "text": "See somewhere new"}])
	# Company.
	if is_interested("social"):
		if not have.has("friend"):
			options.append([1.0 + 2.0 * (1.0 - float(needs["social"])) + (2.0 if asp_keys.has("social") else 0.0),
				{"kind": "friend", "goal": friend_count() + 1, "keys": ["social"], "text": "Make a new friend"}])
	# A fight or three.
	if is_interested("combat") and float(needs["safety"]) > 0.5 and not have.has("countkills"):
		var n := rng.randi_range(3, 8)
		var txt := "Defeat %d monsters" % n
		if hero.grudge_kind != "":
			n = 1
			txt = "Get even with the %s" % String(Combat.monster_def(hero.grudge_kind).get("name", hero.grudge_kind))
		options.append([1.2 + maxf(0.0, hero.personality.bias("combat") - 1.0) * 2.0 + (1.5 if asp_keys.has("combat") else 0.0),
			{"kind": "count", "counts": "kills", "goal": n, "have": 0, "keys": ["combat"], "text": txt}])
	if is_interested("train") and is_interested("combat") and not have.has("train") and train_skill() != "":
		options.append([0.8, {"kind": "train", "keys": ["train"], "text": "Train at the guild"}])
	# A quest in hand.
	for q: Dictionary in hero.quests.active():
		if not have.has("quest"):
			options.append([2.0, {"kind": "quest", "quest": q["id"], "keys": ["quest"], "text": "See \"%s\" through" % q["title"]}])
			break
	if options.is_empty():
		return
	var total_w := 0.0
	for o: Array in options:
		total_w += float(o[0])
	var x := rng.randf() * total_w
	var pick: Dictionary = options[0][1]
	for o: Array in options:
		x -= float(o[0])
		if x <= 0.0:
			pick = o[1]
			break
	pick["id"] = want_seq
	want_seq += 1
	pick["born"] = hero.clock
	pick["expires"] = hero.clock + float(data()["wants"]["expire_seconds"])
	wants.append(pick)
	changed.emit()


static func _a(noun: String) -> String:
	return ("an " if noun.substr(0, 1).to_lower() in ["a", "e", "i", "o", "u"] else "a ") + noun.to_lower()


## Progress of a wish, 0..1 (for the UI).
func want_progress(w: Dictionary) -> float:
	match String(w["kind"]):
		"skill":
			var goal := float(w["goal"])
			return clampf(1.0 - (goal - hero.skills.base(String(w["skill"]))) / 5.0, 0.0, 1.0)
		"gold":
			return clampf(float(hero.gold + hero.bank_gold) / maxf(1.0, float(w["goal"])), 0.0, 1.0)
		"count":
			return clampf(float(w.get("have", 0)) / maxf(1.0, float(w["goal"])), 0.0, 1.0)
	return 0.0


# --- The lifelong aspiration ---------------------------------------------------------------------

func aspiration_def() -> Dictionary:
	for a: Dictionary in data()["aspirations"]:
		if a["id"] == aspiration:
			return a
	return {}


func _pick_aspiration() -> void:
	var rng := hero.rng()
	var options: Array = []
	var total := 0.0
	for a: Dictionary in data()["aspirations"]:
		var w := 0.6
		var likes: Dictionary = a["likes"]
		for k: String in likes:
			if k.begins_with("bias."):
				w += maxf(0.0, hero.personality.bias(k.trim_prefix("bias.")) - 1.0) * float(likes[k]) * 3.0
			elif k == "int":
				w += maxf(0.0, float(hero.stat("int")) - 25.0) / 12.0 * float(likes[k])
			elif is_interested(k):
				w += float(likes[k]) * float(levels.get(k, 60.0)) / 60.0
		options.append([w, a["id"]])
		total += w
	var x := rng.randf() * total
	aspiration = String(options[0][1])
	for o: Array in options:
		x -= float(o[0])
		if x <= 0.0:
			aspiration = String(o[1])
			break


func aspiration_progress() -> float:
	var a := aspiration_def()
	if a.is_empty():
		return 0.0
	var v := 0.0
	match String(a["metric"]):
		"best_craft":
			for s in ["blacksmithing", "carpentry", "tailoring", "scribing"]:
				v = maxf(v, hero.skills.base(s))
		"best_gather":
			for s in ["mining", "lumberjacking", "fishing"]:
				v = maxf(v, hero.skills.base(s))
		"house":
			if hero.house != null:
				v = hero.house.tier() * 12.0 + minf(40.0, hero.house.comfort() * 2.5)
		"kills":
			v = float(hero.stats.get("monsters_killed", 0)) + 25.0 * float(hero.stats.get("bosses_defeated", 0))
		"explored":
			v = float(hero.stats.get("tiles_explored", 0))
		"gold":
			v = float(hero.gold + hero.bank_gold)
		"magery":
			v = hero.skills.base("magery")
		"renown":
			v = float(hero.stats.get("quests_done", 0)) + 3.0 * friend_count()
	return clampf(v / float(a["target"]), 0.0, 1.0)


func _check_aspiration() -> void:
	if aspiration == "":
		return
	var stage := floori(aspiration_progress() * 4.0 + 0.0001)
	if stage > aspiration_stage:
		aspiration_stage = stage
		think("milestone")
		fill("purpose", 0.5)
		var a := aspiration_def()
		var words: String = ["", "a quarter of the way to", "halfway to", "three quarters of the way to", "at last"][stage]
		hero.say("life", {"text": "%s is %s the dream: %s" % [hero.hero_name, words, a["name"]] if stage < 4 else "%s has done it: %s. %s" % [hero.hero_name, a["name"], a["text"]]})


# --- Friends -------------------------------------------------------------------------------------

func friendship(npc_name: String) -> float:
	return float((friends.get(npc_name, {}) as Dictionary).get("score", 0.0))


func friendship_word(npc_name: String) -> String:
	var s := friendship(npc_name)
	var word := "Stranger"
	for row: Array in data()["friendship"]["levels"]:
		if s >= float(row[0]):
			word = String(row[1])
	return word


func friend_count() -> int:
	var n := 0
	var need := float(data()["friendship"]["levels"][2][0])
	for k: String in friends:
		if float(friends[k]["score"]) >= need:
			n += 1
	return n


## A chat with a townsperson has just ended. Returns what came of it (for the log).
func chatted(npc_name: String, role: String) -> String:
	var f: Dictionary = data()["friendship"]
	var rng := hero.rng()
	var was := friendship_word(npc_name)
	var gain: Array = f["chat_gain"]
	var entry: Dictionary = friends.get(npc_name, {"score": 0.0, "last": 0.0, "role": role})
	entry["score"] = minf(100.0, float(entry["score"]) + rng.randf_range(float(gain[0]), float(gain[1])) * clampf(hero.personality.bias("town"), 0.6, 1.8) * (1.0 - float(entry["score"]) / 140.0))  # the closer, the slower
	entry["last"] = hero.clock
	entry["role"] = role
	friends[npc_name] = entry
	fill("social", 0.4)
	fill("fun", 0.15)
	think("chat", {"who": npc_name})
	var now := friendship_word(npc_name)
	var note := "passed the time of day with %s" % npc_name
	if now != was:
		note = "%s is now %s" % [npc_name, _a(now)]
		if now == "Friend":
			think("new_friend", {"who": npc_name})
	elif float(entry["score"]) >= float(f["levels"][2][0]) and rng.randf() < 0.3:
		var gifts: Array = f["gift_items"]
		var gift := String(gifts[rng.randi_range(0, gifts.size() - 1)])
		if not hero.bag.is_full():
			hero.bag.add(gift)
			think("gift", {"who": npc_name})
			note = "%s pressed %s into %s's hands" % [npc_name, _a(Inventory.item_name(gift)), hero.hero_name]
	changed.emit()
	return note


## Friendships fade slowly when neglected (called once per game day).
func fade_friendships(days: float) -> void:
	var per_day := float(data()["friendship"]["decay_per_day"])
	for k: String in friends:
		friends[k]["score"] = maxf(0.0, float(friends[k]["score"]) - per_day * days)


# --- Training ------------------------------------------------------------------------------------

## The combat skill the hero would train now ("" for none): that of the weapon he owns and holds (bare hands:
## Wrestling), or Magery for a caster; never one already at the training cap.
func train_skill() -> String:
	var guilds: Dictionary = data()["training"]["guild"]
	var weapon_skill := String(hero.weapon_def().get("skill", "wrestling"))
	var top := train_cap()
	if hero.skills.base("magery") > hero.skills.base(weapon_skill) and hero.skills.base("magery") < top:
		return "magery"
	if guilds.has(weapon_skill) and hero.skills.base(weapon_skill) < top:
		return weapon_skill
	return ""


## Practice at a guild raises no skill past this (owner 2026-12-08: the dummy only teaches the basics).
static func train_cap() -> float:
	return minf(float(data()["training"].get("cap", Skills.cap())), Skills.cap())


## One use of `id` in practice, never past the training cap.
func _practise(id: String, seconds: float, rng: RandomNumberGenerator) -> void:
	var top := train_cap()
	var before := hero.skills.base(id)
	if before >= top or not hero.skills.values.has(id):
		return
	hero.skills.use(id, seconds, rng)
	if hero.skills.base(id) > top:
		hero.skills.values[id] = top


func trained(skill_id: String) -> void:
	var t: Dictionary = data()["training"]
	last_train = hero.clock
	var rng := hero.rng()
	_practise(skill_id, float(t["skill_seconds"]), rng)
	if skill_id != "magery":
		_practise("tactics", float(t["skill_seconds"]) * 0.5, rng)
		_practise("defense", float(t["skill_seconds"]) * 0.5, rng)
	hero.fatigue = minf(1.0, hero.fatigue + float(t["fatigue"]))
	fill("purpose", 0.2)
	fill("social", 0.1)
	think("trained")


# --- Saving --------------------------------------------------------------------------------------

func to_dict() -> Dictionary:
	return {"interests": interests.duplicate(), "levels": levels.duplicate(), "needs": needs.duplicate(), "thoughts": thoughts.duplicate(true),
		"wants": wants.duplicate(true), "aspiration": aspiration, "aspiration_stage": aspiration_stage, "friends": friends.duplicate(true),
		"recent": recent.duplicate(), "last_train": last_train, "last_tavern": last_tavern, "next_want_at": next_want_at, "want_seq": want_seq, "day_offset": day_offset}


func from_dict(d: Dictionary) -> void:
	if d.is_empty():
		adopt_priorities()  # an older save: tick whatever had its slider above zero
		return
	for k: String in d.get("interests", {}):
		if interests.has(k):
			interests[k] = bool(d["interests"][k])
	for k: String in d.get("levels", {}):
		if levels.has(k):
			levels[k] = float(d["levels"][k])
	for k: String in d.get("needs", {}):
		if needs.has(k):
			needs[k] = float(d["needs"][k])
	thoughts = (d.get("thoughts", []) as Array).duplicate(true)
	wants = (d.get("wants", []) as Array).duplicate(true)
	for w: Dictionary in wants:
		w["id"] = int(w.get("id", 0))
	aspiration = String(d.get("aspiration", ""))
	aspiration_stage = int(d.get("aspiration_stage", 0))
	friends = (d.get("friends", {}) as Dictionary).duplicate(true)
	for k: String in d.get("recent", {}):
		if recent.has(k):
			recent[k] = float(d["recent"][k])
	last_train = float(d.get("last_train", -1.0e9))
	last_tavern = float(d.get("last_tavern", -1.0e9))
	next_want_at = float(d.get("next_want_at", 0.0))
	want_seq = int(d.get("want_seq", 1))
	day_offset = float(d.get("day_offset", 0.0))
	if aspiration == "":
		_pick_aspiration()


## Is the hero wishing for this piece of furniture? (Decorations are only bought to grant a wish.)
func wants_piece(piece_id: String) -> bool:
	for w: Dictionary in wants:
		if String(w["kind"]) == "furniture" and String(w["piece"]) == piece_id:
			return true
	return false


# --- Saying why ------------------------------------------------------------------------------------

var _last_key := ""
var _last_musing := -1.0e9

## The hero has started on a new plan: when it is a change of activity, say what moved them.
func on_plan(plan: Dictionary) -> void:
	if not autonomy:
		return
	var act := int(plan.get("act", -1))
	var key := activity_key(act)
	if act == Brain.Act.SOCIAL:
		key = "social"
	elif act == Brain.Act.TRAIN:
		key = "train"
	elif act == Brain.Act.HOME:
		key = "home"
	if key == "" or key == _last_key:
		return
	_last_key = key
	var gap := float(data().get("musing_gap_seconds", 240))
	if hero.clock - _last_musing < gap:
		return
	var lines: Array = (data()["musings"] as Dictionary).get(key, [])
	if lines.is_empty():
		return
	_last_musing = hero.clock
	hero.say("life", {"text": String(lines[hero.rng().randi_range(0, lines.size() - 1)]).format({"name": hero.hero_name})})


## Variety: the hero likes a balanced life. An activity that has filled more than its fair
## share of the last while palls; one that has been neglected grows more tempting.
## (Committed heroes mind less.)
func variety(key: String) -> float:
	var total := 0.0
	var ticked := 0
	for k: String in MAIN_KEYS:
		total += float(recent.get(k, 0.0))
		if is_interested(k):
			ticked += 1
	if total < 90.0 or ticked <= 1:
		return 1.0
	var sat: Dictionary = data()["satiation"]
	var share := float(recent.get(key, 0.0)) / total
	var fair := 1.0 / float(ticked)
	var power := float(sat["strength"]) * clampf(1.0 - hero.personality.k("commitment") * 0.8, 0.4, 1.0)
	return clampf(pow(fair / maxf(share, 0.03), power), float(sat["min"]), float(sat["max"]))


## Is the hero saving every coin (a wish for a house, or a bigger one)?
func saving_hard() -> bool:
	for w: Dictionary in wants:
		if String(w["kind"]) in ["house", "bigger_house"]:
			return true
	return false


var drinks_tonight := 0


## A drink: with company it fills Company and Fun; alone, Comfort and a little Fun. Too many in
## one night leave a sore head in the morning.
func drink(solo: bool) -> void:
	var t: Dictionary = data()["tavern"]
	var merry := 1.5 if hero.mod("tankard") > 0.0 else 1.0  # the Tankard of Plenty
	if solo:
		fill("comfort", (0.3) * merry)
		fill("fun", (0.15) * merry)
		think("quiet_drink")
	else:
		fill("social", (float(t["social"])) * merry)
		fill("fun", (float(t["fun"])) * merry)
		fill("comfort", (float(t["comfort"])) * merry)
		think("tavern")
	Economy.pay(hero, int(t["ale_gold"]))
	drinks_tonight += 1
	hero.stats["drinks"] = int(hero.stats.get("drinks", 0)) + 1


func _morning_after() -> void:
	if String(phase()["name"]) != "Morning":
		return
	if drinks_tonight >= 3 and hero.mod("tankard") <= 0.0:
		think("sore_head")
		hero.fatigue = minf(1.0, hero.fatigue + 0.2)
	drinks_tonight = 0
