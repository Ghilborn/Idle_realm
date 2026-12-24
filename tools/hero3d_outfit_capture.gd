extends Node
## Pictures of an installed outfit in game (docs/outfit_install_guide.md, step 4): front, side and back, then 12 frames of every
## animation with the weapon or tool that goes with it.
##   Godot --path A:\IdleRealm --resolution 1440x2560 -- --hero3d-capture=<out dir> --hero3d-outfit=nomad --female=1 --seed=7 --zoom=1.5
## Fewer animations, much faster: --hero3d-clips=Walking,Run_03 (none given: all of them).
## Close-ups need another frame: --zoom=2 --hero3d-crop=250,240,75 (width, height, middle above the feet).
## Several outfits in one launch: --hero3d-outfit=fancy,plate:plate_tier_1 with "@" in the out dir, which stands for the name (after ":" if given).

const FRAMES := 12
const HELD := {
	"Right_Hand_Sword_Slash": {"weapon": "sword:iron_ore"},
	"swing": {"weapon": "sword:iron_ore"},
	"heavy_2h": {"weapon": "quarterstaff:oak"},
	"shoot": {"weapon": "bow:oak", "offhand": "quiver:leather"},
	"Shield_Push_Left": {"weapon": "sword:iron_ore", "offhand": "wooden_shield:oak"},
	"shield": {"weapon": "sword:iron_ore", "offhand": "wooden_shield:oak"},
}
const TOOLS := {"chop_2h": "pickaxe", "swing_axe": "wood_axe", "hammer": "smith_hammer", "fish": "fishing_rod", "focus": "spell_focus"}

var out_dir := ""
var outfit := ""
var female := true
var hero: Hero
var _jobs: Array[Dictionary] = []
var _job := 0
var _frame := 0
var _wait := 6


func setup(the_hero: Hero, dir: String, outfit_id: String, is_female: bool) -> void:
	hero = the_hero
	out_dir = dir
	outfit = outfit_id
	female = is_female


func _ready() -> void:
	var hud := get_parent().get_node_or_null("Hud")
	if hud != null:
		hud.set("visible", false)
	hero._hero3d.reel_active = true  # the hero no longer drives the figure
	hero._hero3d.apply_quality_tier(4)
	for v: Array in [["front", 6], ["side", 4], ["back", 2]]:
		_jobs.append({"clip": "Stand_and_Drink", "facing": v[1], "still": String(v[0])})
	_dress("")  # loads the skeleton of this sex, whose animations are listed next
	var clips := Array(hero._hero3d._anim_player.get_animation_list())
	clips.sort()
	var only := PackedStringArray()
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--hero3d-clips="):
			only = arg.get_slice("=", 1).split(",", false)
	var all := outfit.split(",", false)
	for clip: String in clips:
		if clip != "RESET" and (only.is_empty() or clip in only):
			_jobs.append({"clip": clip, "facing": 5, "still": ""})
	var one := _jobs.duplicate()
	_jobs.clear()
	for o: String in all:
		for j: Dictionary in one:
			_jobs.append(j.merged({"outfit": o.get_slice(":", 0), "dir": out_dir.replace("@", o.get_slice(":", 1) if o.contains(":") else o)}))
	print("Hero3D capture: ", outfit, ", ", _jobs.size(), " jobs")


func _process(_delta: float) -> void:
	hero.rest(60.0)
	if _job >= _jobs.size():
		print("Hero3D capture: DONE")
		get_tree().quit()
		return
	var job := _jobs[_job]
	var h := hero._hero3d
	outfit = String(job["outfit"])
	out_dir = String(job["dir"])
	DirAccess.make_dir_recursive_absolute(out_dir)
	if _wait == 4:
		_dress(String(job["clip"]))
		h.set_facing(int(job["facing"]))
	if _wait > 0:
		_wait -= 1
		if _wait == 0:
			_pose(job)
		return
	if _wait == 0:
		_wait = -1  # one frame for the figure's own viewport to draw the pose
		return
	if String(job["still"]) != "":
		_save("%s/%s.png" % [out_dir, job["still"]])
		_next()
		return
	var dir := "%s/%s" % [out_dir, job["clip"]]
	DirAccess.make_dir_recursive_absolute(dir)
	_save("%s/f%02d.png" % [dir, _frame])
	_frame += 1
	if _frame >= FRAMES:
		_next()
	else:
		_pose(job)
		_wait = 0


func _next() -> void:
	_job += 1
	_frame = 0
	_wait = 4


func _dress(clip: String) -> void:
	var worn := HeroLook.dress({}, outfit, female)
	var tool_id := ""
	for key: String in HELD:
		if clip.begins_with(key):
			worn.merge(HELD[key] as Dictionary)
	for key: String in TOOLS:
		if clip.begins_with(key):
			tool_id = String(TOOLS[key])
	hero._hero3d.apply_look(female, worn, "", "e5c4a1", "57381f", tool_id)


func _pose(job: Dictionary) -> void:
	var p := hero._hero3d._anim_player
	var clip := String(job["clip"])
	p.play(clip, 0.0)
	p.seek(0.2 if String(job["still"]) != "" else p.get_animation(clip).length * float(_frame) / float(FRAMES), true)
	p.pause()


func _save(path: String) -> void:
	var img := get_viewport().get_texture().get_image()
	var k := maxf(1.0, float(img.get_width()) / 720.0)
	var crop := PackedFloat64Array([210.0, 250.0, 20.0])  # width, height, how far above the hero's feet the middle lies
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("--hero3d-crop="):
			crop = arg.get_slice("=", 1).split_floats(",")
	var w := mini(int(crop[0] * k), img.get_width())
	var ht := mini(int(crop[1] * k), img.get_height())
	img.get_region(Rect2i((img.get_width() - w) / 2, (img.get_height() - ht) / 2 - int(crop[2] * k), w, ht)).save_png(path)
