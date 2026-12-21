extends RefCounted
## The Spell Focus's drawn glow, and the market stall's reading of the hero (PropArt).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func glow_and_stall() -> void:
	var made: Array = runner.call("_spawn_hero", 7, Vector2i.ZERO, {}, [])
	var world: WorldMap = made[0]
	var hero: Hero = made[1]
	_check(world.hero == hero, "the world knows its hero")
	var stall := PropArt.new()
	world.add_child(stall)
	stall.setup(world, hero.cell, "stall")
	_check(not stall._is_hero_stall(), "a stall that is not rented is a merchant's")
	hero.stall = {"cell": hero.cell, "face": hero.cell, "paid_until": hero.clock + 100.0}
	_check(stall._is_hero_stall(), "the rented stall is the hero's")

	if HeroSprites.has_layer("meshy_spell_focus") or HeroSprites.has_layer("meshy_m_spell_focus"):
		for anim: String in ["stance_s", "walk_e", "cast_se", "lead_in_cast_nw"]:
			var at := SpellAura.hand_at(["meshy_spell_focus", "meshy_m_spell_focus", "meshy_m_wand"], anim, 2)
			_check(at != Vector2.INF and at.y < -10.0 and at.length() < 90.0, "a hand place for %s (%s)" % [anim, at])
	var aura := SpellAura.new()
	hero.visual.add_child(aura)
	aura.setup(hero)
	hero.equipment["weapon"] = "sword:iron_ore"
	aura.step(0.1)
	_check(not aura.visible, "no glow without the focus")
	hero.equipment["weapon"] = "spell_focus:iron_ore"
	hero._refresh_look()
	if hero._sprite != null and hero._sprite.sprite_frames != null:
		aura.step(0.1)
		_check(aura.visible and aura.strength > 0.0, "the held focus glows")
		var idle := aura.strength
		hero._casting = {"id": "fireball", "left": 1.0}
		aura.step(0.1)
		_check(aura.strength > idle, "brighter while a spell is spoken")
		# In every direction and across the cast the glow sits on the hand (the clip the game plays decides, not a stand-in).
		var layer := hero._weapon_layer()
		var lays := aura.hand_layers(layer, hero._offhand_layer(), hero.female, HeroSprites.has_layer)
		for d: String in HeroSprites.DIR_NAMES:
			var an := "swing_" + d
			if not hero._sprite.sprite_frames.has_animation(an):
				continue
			var n := hero._sprite.sprite_frames.get_frame_count(an)
			for f: int in [0, n / 2, n - 1]:
				hero._sprite.animation = an
				hero._sprite.frame = f
				aura.step(0.0)
				var want := SpellAura.hand_at(lays, an, f, layer, hero._offhand_layer())
				_check(want != Vector2.INF and aura.visible, "the glow has a hand place in %s frame %d" % [an, f])
				if want != Vector2.INF:
					var off := aura.position - hero._sprite.position - want
					_check(absf(off.x) < 0.01 and absf(off.y + float(aura._cfg["lift"])) < 0.01, "the glow follows the hand in %s frame %d (%s)" % [an, f, off])
					_check(want.length() < 90.0, "the hand stays near the hero in %s frame %d (%s)" % [an, f, want])
	else:
		_check(false, "the test hero has a sprite")
