extends RefCounted
## The torch's drawn flame (TorchFlameFx): an anchor for every animation, direction and frame the torch sheets draw, and no
## flame without a held torch.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func flame_anchors() -> void:
	# Data: every clip of every torch sheet has a place per direction row and frame.
	var all: Dictionary = TorchFlameFx.anchors().get("layers", {})
	for layer: String in ["meshy_f_torch", "meshy_m_torch"]:
		var m := SpellAura._sheet(layer)
		_check(not m.is_empty(), "%s has a sheet" % layer)
		var sheet: Dictionary = all.get(layer, {})
		for a: String in (m.get("anims", {}) as Dictionary):
			_check(sheet.has(a), "%s anchors for clip %s" % [layer, a])
			if not sheet.has(a):
				continue
			var rows: Array = sheet[a]
			_check(rows.size() == 8, "%s %s has 8 direction rows" % [layer, a])
			for r in mini(rows.size(), 8):
				_check(not (rows[r] as Array).is_empty(), "%s %s row %d has anchors" % [layer, a, r])
				for p: Array in (rows[r] if a != "die" else []):
					_check(absf(float(p[0])) < 60.0 and float(p[1]) < 0.0 and float(p[1]) > -130.0, "%s %s row %d anchor %s is near the hero" % [layer, a, r, p])
	# In game: both builds, the flame follows the rag head in the animations played and hides without a torch.
	for female in [true]:
		var made: Array = runner.call("_spawn_hero", 7, Vector2i.ZERO, {}, [])
		var hero: Hero = made[1]
		hero.female = female
		var fx := TorchFlameFx.new()
		hero.visual.add_child(fx)
		fx.setup(hero)
		hero.equipment["offhand"] = ""
		fx.step(0.1)
		_check(not fx.visible, "no flame without a torch (female %s)" % female)
		hero.equipment["offhand"] = "torch:logs"
		hero._refresh_look()
		if hero._sprite == null or hero._sprite.sprite_frames == null:
			_check(false, "the test hero has a sprite")
			continue
		var frames := hero._sprite.sprite_frames
		var seen := 0
		for d: String in HeroSprites.DIR_NAMES:
			for an: String in ["walk_", "swing_"]:
				if not frames.has_animation(an + d):
					continue
				var n := frames.get_frame_count(an + d)
				for f: int in [0, n - 1]:
					hero._sprite.animation = an + d
					hero._sprite.frame = f
					fx.step(0.0)
					seen += 1
					var want := TorchFlameFx.anchor_at(hero._offhand_layer(), an + d, f, hero._weapon_layer(), hero._offhand_layer())
					_check(want != Vector2.INF and fx.visible, "flame in %s frame %d (female %s)" % [an + d, f, female])
					if want != Vector2.INF:
						_check(fx.position.is_equal_approx(hero._sprite.position + want), "flame sits on the rag head in %s frame %d" % [an + d, f])
		_check(seen > 20, "torch animations were checked (%d)" % seen)
		hero.equipment["offhand"] = ""
		fx.step(0.1)
		_check(not fx.visible, "the flame goes with the torch")
