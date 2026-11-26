extends RefCounted
## The market fountain's rendered art (FountainArt): the sheet, its frames and anchors load, every rect lies inside
## the page, the loop steps and wraps, and the off-screen / reduced-motion rules hold. Returns failure messages.


static func check() -> Array[String]:
	var fails: Array[String] = []
	FountainArt.warm()
	var m := FountainArt.meta
	if m.is_empty():
		return ["fountain4.json did not load"]
	if FountainArt.frame_count() != 12:
		fails.append("the fountain should have 12 water frames, has %d" % FountainArt.frame_count())
	if not is_equal_approx(float(m.get("scale", 0.0)), 2.0):
		fails.append("fountain sheet should be art scale 2.0")
	var img := Image.load_from_file(ProjectSettings.globalize_path(FountainArt.SHEET))
	if img == null:
		return fails + ["fountain4.png did not load"]
	var parts: Array = [m["stone"], m["shadow"]] + (m["water"] as Array)
	for e: Dictionary in parts:
		var r: Array = e["rect"]
		if int(r[2]) <= 0 or int(r[3]) <= 0 or int(r[0]) < 0 or int(r[1]) < 0 or int(r[0]) + int(r[2]) > img.get_width() or int(r[1]) + int(r[3]) > img.get_height():
			fails.append("a fountain rect lies outside the page: %s" % str(r))
		var a: Array = e["anchor"]
		if int(a[0]) < 0 or int(a[0]) > int(r[2]) + 400 or int(a[1]) < 0:
			fails.append("odd fountain anchor %s for rect %s" % [str(a), str(r)])
	var st: Dictionary = m["stone"]
	var sr: Array = st["rect"]
	var sa: Array = st["anchor"]
	if absf(float(sa[0]) - float(sr[2]) * 0.5) > 8.0:
		fails.append("the stone anchor should be about the sprite's horizontal centre (the footprint centre)")
	# bounds: about 4 tiles across (4 x 64 / sqrt(2) map px for a round basin), and not taller than ~2 heroes
	var b := FountainArt.bounds()
	if b.size.x < 150.0 or b.size.x > 260.0:
		fails.append("fountain width should suit a 4x4 footprint, is %.0f px" % b.size.x)
	if b.size.y > 260.0:
		fails.append("fountain too tall: %.0f px" % b.size.y)
	# looping: wraps, steps, one frame per 1/fps
	var n := FountainArt.frame_count()
	var fr := 1.0 / FountainArt.fps()
	if FountainArt.frame_at(0.0) != 0 or FountainArt.frame_at(fr * 1.5) != 1:
		fails.append("frame_at should step one frame per 1/fps")
	if FountainArt.frame_at(fr * float(n) + 0.001) != 0 or FountainArt.frame_at(fr * (float(n) - 0.5)) != n - 1:
		fails.append("frame_at should wrap after the last frame")
	if FountainArt.next_frame(n - 1) != 0 or FountainArt.next_frame(3) != 4:
		fails.append("next_frame should wrap")
	FountainArt.animate = false
	if FountainArt.frame_at(5.0) != 0:
		fails.append("with animate off (reduced motion) the fountain stays on frame 0")
	FountainArt.animate = true
	# the texture arrives from the worker thread
	var waited := 0
	while not FountainArt.ready() and waited < 3000:
		OS.delay_msec(5)
		waited += 5
	if not FountainArt.ready():
		fails.append("the fountain texture should finish loading on its worker thread")
	return fails
