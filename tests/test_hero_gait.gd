extends RefCounted
## The hero's steps cover the ground walked (HeroGait), numbers from data/hero.json.

var _t: Variant


func _init(runner: Variant) -> void:
	_t = runner


func all() -> void:
	var size := Hero3DSprite.RIG_HEIGHT_SCALE_F
	for female: bool in [true, false]:
		for kind: String in ["walk", "run", "fish_carry"]:
			var own := float(HeroGait.data()[HeroGait.LEGS[kind]]["speed_f" if female else "speed_m"]) * size
			for speed: float in [1.26, 2.1, 8.4]:
				var p := HeroGait.pace(kind, female, speed, size)
				_t._check(is_equal_approx(p.x * p.y * own, speed) and p.y <= 1.0, "hero gait: %s at %.2f covers the ground (%s)" % [kind, speed, p])
	_t._check(HeroGait.pace("stance", true, 2.1, size) == Vector2.ONE, "hero gait: standing keeps its own pace")
	_t._check(HeroGait.kind_for(2.1) == "run" and HeroGait.kind_for(1.26) == "walk", "hero gait: a slow hero walks")
	_t._check(HeroSprites.hero_clips(false).has_animation("walk_s"), "hero gait: the hero has a walk")
	# Half steps: the foot goes half as far, stays on the ground when planted and is lifted less.
	var planted := HeroGait.drawn_in(Vector3(0.1, 0.02, 0.6), -0.05, 0.02, 0.5)
	_t._check(planted.is_equal_approx(Vector3(0.1, 0.02, 0.275)), "hero gait: a planted foot in half a step (%s)" % planted)
	var lifted := HeroGait.drawn_in(Vector3(0.1, 0.52, -0.6), -0.05, 0.02, 0.5).y
	_t._check(lifted > 0.02 and lifted < 0.52, "hero gait: a shorter step is lifted less (%.2f)" % lifted)
