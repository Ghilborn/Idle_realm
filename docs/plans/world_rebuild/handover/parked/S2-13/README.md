S2-13, paused 2026-12-24 at the owner's word. The patch is on top of world3d c90617ac: `git apply s2_13_unfinished.patch`. NOT run or tested yet.
- actor_lit.gdshader: skin and hair of townsfolk dyed as the old pictures (ore_tint's formula) instead of the hero's studio values; to be compared with cmp.gd (4 skins, 4 hairs, card beside body).
- lod_actor.py: bright faces (buckles) laid out apart from the leather, against the last light dots on the leggings. The second layout (shape_method CONVEX) was still computing after 80 s: check its time.
- actor_layer.gd: townsfolk who sit take the rig's "sit" pose.
Scripts: cmp.gd/C.sh (old, full and light body side by side), shots.gd/sh.sh (the blacksmith in town), pose.gd, stride.gd (does not measure yet), m_blacksmith.json (parts list for lod_actor.py).
