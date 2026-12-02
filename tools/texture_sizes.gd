extends SceneTree
## Lists every exported PNG under res://assets with its size, flagging those over 4096 px (see scripts/core/texture_sizes.gd):
##   Godot --headless --path . --script res://tools/texture_sizes.gd [-- --all]
func _initialize() -> void:
	var all := OS.get_cmdline_user_args().has("--all")
	var list := TextureSizes.list_exported()
	for e in list:
		var s: Vector2i = e["size"]
		var big := maxi(s.x, s.y) > TextureSizes.LIMIT
		if all or big:
			print("%s %dx%d%s" % ["OVER" if big else "    ", s.x, s.y, "  (allowed for now)" if big and TextureSizes.is_allowed(e["path"]) else ""], "  ", e["path"])
	var bad := TextureSizes.violations(list)
	print("%d exported PNGs, %d over %d px, %d violations" % [list.size(), list.filter(func(e: Dictionary) -> bool: return maxi(e["size"].x, e["size"].y) > TextureSizes.LIMIT).size(), TextureSizes.LIMIT, bad.size()])
	for b in bad:
		print("VIOLATION ", b)
	quit(1 if not bad.is_empty() else 0)
