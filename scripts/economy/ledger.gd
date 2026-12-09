class_name Ledger
extends RefCounted
## A tally of what the hero made, sold, bought, smelted, banked and repaired, kept in
## `hero.ledger` (via Hero.note). Each town stop starts a fresh one and turns it into the
## trade log line; the time away keeps one for the whole absence and turns it into the
## "While you were away" summary. Entries are by item *name*:
##   made: {verb: {name: n}}   sold / bought / repaired: {name: [n, gold]}
##   botched, smelted, smelt_lost, banked, broke, equipped: {name: n}   begged, healed: gold


## Adds to a ledger dictionary (see Hero.note).
static func add(ledger: Dictionary, cat: String, item: String, n: int, gold: int = 0, verb: String = "") -> void:
	match cat:
		"made":
			var by_verb: Dictionary = ledger.get_or_add("made", {})
			var d: Dictionary = by_verb.get_or_add(verb if verb != "" else "made", {})
			d[item] = int(d.get(item, 0)) + n
		"sold", "bought", "repaired", "stall_sold":
			var d: Dictionary = ledger.get_or_add(cat, {})
			var a: Array = d.get(item, [0, 0])
			d[item] = [int(a[0]) + n, int(a[1]) + gold]
		"begged", "healed", "stall_rent":
			ledger[cat] = int(ledger.get(cat, 0)) + gold
		_:
			var d: Dictionary = ledger.get_or_add(cat, {})
			d[item] = int(d.get(item, 0)) + n


## Plural of an item name for counts above one ("Copper Dagger" -> "Copper Daggers").
static func plural(item: String) -> String:
	if item.begins_with("Bolt of "):
		return item.replace("Bolt of ", "Bolts of ")
	if item.contains("Scroll of "):
		return item.replace("Scroll of ", "Scrolls of ")
	for same in ["s", "Ore", "Armor", "Voidstone", "Cloth"]:
		if item.ends_with(same):
			return item
	if item.ends_with("Staff"):
		return item.trim_suffix("Staff") + "Staves"
	return item + "s"


## "1 Copper Dagger" / "10 Copper Daggers".
static func count_text(n: int, item: String) -> String:
	return "%d %s" % [n, item if n == 1 else plural(item)]


## "a, b and c".
static func join(parts: Array[String]) -> String:
	if parts.size() <= 1:
		return "".join(parts)
	return ", ".join(parts.slice(0, parts.size() - 1)) + " and " + parts[parts.size() - 1]


static func _counts(d: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var names := d.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return int(d[a] if not d[a] is Array else d[a][0]) > int(d[b] if not d[b] is Array else d[b][0]))
	for item: String in names:
		var v: Variant = d[item]
		out.append(count_text(int(v[0]) if v is Array else int(v), item))
	return out


## Plain-English phrases for everything in a ledger, in a sensible order, e.g.
## ["smelted 18 Copper Ingots (2 Copper Ore lost in the fire)",
##  "forged 10 Copper Daggers and sold them for 100 gold", "banked 12 Iron Ingots"].
## `brief`: group crafted and sold goods by kind ("forged 4 Swords"), for the time-away summary.
static func describe(ledger: Dictionary, brief: bool = false) -> Array[String]:
	if brief:
		ledger = ledger.duplicate(true)
		var made_b: Dictionary = ledger.get("made", {})
		for verb: String in made_b:
			made_b[verb] = _grouped(made_b[verb])
		if ledger.has("sold"):
			ledger["sold"] = _grouped(ledger["sold"])
	var out: Array[String] = []
	var sold: Dictionary = (ledger.get("sold", {}) as Dictionary).duplicate(true)
	var smelted: Dictionary = ledger.get("smelted", {})
	if not smelted.is_empty():
		var t := "smelted ore into " + join(_counts(smelted))
		var lost: Dictionary = ledger.get("smelt_lost", {})
		if not lost.is_empty():
			t += " (%s lost in the fire)" % join(_counts(lost))
		out.append(t)
	elif not (ledger.get("smelt_lost", {}) as Dictionary).is_empty():
		out.append("lost %s in the forge" % join(_counts(ledger["smelt_lost"])))
	var made: Dictionary = ledger.get("made", {})
	for verb: String in made:
		var d: Dictionary = made[verb]
		for item: String in d:
			var n := int(d[item])
			var t := "%s %s" % [verb, count_text(n, item)]
			if sold.has(item):
				var s: Array = sold[item]
				if int(s[0]) == n:
					t += " and sold %s for %d gold" % ["it" if n == 1 else "them", int(s[1])]
				else:
					t += " (sold %d for %d gold)" % [int(s[0]), int(s[1])]
				sold.erase(item)
			elif (ledger.get("equipped", {}) as Dictionary).has(item):
				t += " and put %s on" % ("it" if n == 1 else "one")
			out.append(t)
	var botched: Dictionary = ledger.get("botched", {})
	if not botched.is_empty():
		out.append("botched " + join(_counts(botched)))
	if not sold.is_empty():
		var parts: Array[String] = []
		var total := 0
		for item: String in sold:
			parts.append(count_text(int(sold[item][0]), item))
			total += int(sold[item][1])
		out.append("sold %s for %d gold" % [join(parts), total])
	var stocked: Dictionary = ledger.get("stocked", {})
	if not stocked.is_empty():
		out.append("set out " + join(_counts(stocked)) + " on your market stall")
	if int(ledger.get("stall_rent", 0)) > 0:
		out.append("paid the king's steward %d gold at the castle to rent the market stall for a week" % int(ledger["stall_rent"]))
	var cleared: Dictionary = ledger.get("stall_cleared", {})
	if not cleared.is_empty():
		out.append("took " + join(_counts(cleared)) + " off the stall, the rent having run out")
	var stall: Dictionary = ledger.get("stall_sold", {})
	if not stall.is_empty():
		var parts: Array[String] = []
		var total := 0
		for item: String in stall:
			parts.append(count_text(int(stall[item][0]), item))
			total += int(stall[item][1])
		out.append("townsfolk bought %s from your stall for %d gold" % [join(parts), total])
	var fetched: Dictionary = ledger.get("fetched", {})
	if not fetched.is_empty():
		out.append("fetched " + join(_counts(fetched)) + " from the bank")
	var bought: Dictionary = ledger.get("bought", {})
	for item: String in bought:
		out.append("bought %s for %d gold" % [count_text(int(bought[item][0]), item), int(bought[item][1])])
	var repaired: Dictionary = ledger.get("repaired", {})
	for item: String in repaired:
		out.append("had the %s repaired for %d gold" % [item, int(repaired[item][1])])
	var broke: Dictionary = ledger.get("broke", {})
	if not broke.is_empty():
		out.append("wore out " + join(_counts(broke)))
	if int(ledger.get("healed", 0)) > 0:
		out.append("paid the Healer %d gold" % int(ledger["healed"]))
	if int(ledger.get("begged", 0)) > 0:
		out.append("begged %d gold" % int(ledger["begged"]))
	var banked: Dictionary = ledger.get("banked", {})
	if not banked.is_empty():
		var parts := _counts(banked)
		if parts.size() > 4:
			var rest := parts.size() - 4
			parts = parts.slice(0, 4)
			parts.append("%d other kind%s of goods" % [rest, "" if rest == 1 else "s"])
		out.append("banked " + join(parts))
	return out


## The general kind of an item name: "Iron Short Sword" -> "Sword", "Bolt of Cloth" -> "Bolt".
static func kind_of(item: String) -> String:
	var head := item.get_slice(" of ", 0) if item.contains(" of ") else item
	var words := head.split(" ", false)
	return words[words.size() - 1] if words.size() > 0 else item


## A name-keyed tally ({name: n} or {name: [n, gold]}) folded into kinds.
static func _grouped(d: Dictionary) -> Dictionary:
	var out := {}
	for item: String in d:
		var k := kind_of(item)
		var v: Variant = d[item]
		if v is Array:
			var a: Array = out.get(k, [0, 0])
			out[k] = [int(a[0]) + int(v[0]), int(a[1]) + int(v[1])]
		else:
			out[k] = int(out.get(k, 0)) + int(v)
	return out


## Adds everything in `from` to `into`.
static func merge(into: Dictionary, from: Dictionary) -> void:
	for cat: String in from:
		var v: Variant = from[cat]
		if v is int or v is float:
			into[cat] = int(into.get(cat, 0)) + int(v)
		elif cat == "made":
			for verb: String in v:
				for item: String in v[verb]:
					add(into, "made", item, int(v[verb][item]), 0, verb)
		else:
			for item: String in v:
				var e: Variant = v[item]
				if e is Array:
					add(into, cat, item, int(e[0]), int(e[1]))
				else:
					add(into, cat, item, int(e))
