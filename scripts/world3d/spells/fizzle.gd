extends SpellShow
## A cast that comes to nothing: the light in the hand chokes in black smoke.

func plan() -> void:
	life = 1.3


func begin() -> void:
	var m := SpellMotes.new(number)
	for i in 9:
		m.add(SpellMotes.PUFF, hand + m.ball(0.12), Vector3(m.any(-0.5, 0.5), m.any(0.3, 1.1), m.any(-0.5, 0.5)), m.any(0.0, 0.18), m.any(0.6, 1.1), m.any(0.28, 0.5), {"grow": 2.0, "drag": 1.6, "turn": m.any(-1.0, 1.0), "much": 0.8})
	for i in 10:
		m.add(SpellMotes.SPARK, hand, m.ball(1.6) + Vector3.UP * 0.6, 0.0, m.any(0.25, 0.6), 0.05, {"rise": -7.0, "stretch": 0.3})
	put_motes(m, -1)
