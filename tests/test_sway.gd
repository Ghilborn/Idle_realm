extends RefCounted
## Grass sway trail logic (scripts/world/grass_sway.gd): the spring-back eases, the trail fades and clears.


static func check_all() -> Array[String]:
	var bad: Array[String] = []
	var cfg := GrassSway.load_config()
	var t: Dictionary = cfg["trail"]
	var k := float(t["k"])
	var life := float(t["life"])
	if absf(GrassSway.spring(0.0, k, life) - 1.0) > 0.001:
		bad.append("spring starts at 1")
	if GrassSway.spring(life, k, life) != 0.0:
		bad.append("spring ends at 0")
	var prev := 2.0
	for i in 50:
		var v := GrassSway.spring(life * i / 50.0, k, life)
		if v > prev + 0.0001:
			bad.append("spring is monotonic (step %d)" % i)
			break
		prev = v
	var s := GrassSway.new(cfg)
	var pos := Vector2.ZERO
	for i in 40:  # walk 4 px a frame at 60 fps
		pos.x += 4.0
		s.step(1.0 / 60.0, pos)
	if s.trail_size() == 0 or s.trail_size() > int(t["max"]) - 1:
		bad.append("walking leaves a bounded trail (%d)" % s.trail_size())
	var list := s.pushers_at(pos, 1.0, true)
	if list.size() != int(t["max"]):
		bad.append("pusher list is fixed size")
	if list[0].z != 1.0 or list[1].z <= 0.0 or list[1].z > 1.0:
		bad.append("hero first, trail strengths in (0, 1]")
	for i in int(life * 60.0) + 5:  # stand still: the trail springs back and is gone
		s.step(1.0 / 60.0, pos)
	if s.trail_size() != 0:
		bad.append("trail gone after the life time (%d)" % s.trail_size())
	for i in 10:
		pos.x += 4.0
		s.step(1.0 / 60.0, pos)
	pos.x += 5000.0
	s.step(1.0 / 60.0, pos)
	if s.trail_size() != 0:
		bad.append("a jump clears the trail")
	return bad
