# Review GIFs, final animation check

Each GIF: left = front, right = side (fishing: side | 45 deg back; no front frames exist). Female = long-arm body, male = original body. 12 fps, grey background. Sources: new renders in work/ (grip_poses stills, --retime=1, held weapon); chop/mine/pole chop and fishing re-assembled from build/anim_review3 and build/anim_review (not redone). Audit = Rig.audit violations caused by our grip/clip (`ours`), as printed by grip_poses; 'own' = the untouched source clip's inherited faults.

Torch GIFs: flame layer not drawn in this preview; torch tilt clamped to 22 deg as in torch_upright.py.

| gif | frames | audit |
|---|---|---|
| stance_female.gif | 25 | PASS (0 own; clip faults sink only) |
| walk_female.gif | 13 | PASS (0 ours) |
| run_female.gif | 11 | PASS (0 ours) |
| slash_female.gif | 19 | PASS (0 ours) |
| heavy_female.gif | 23 | PASS (0 ours; clip own faults 146 frames, inherited) |
| die_female.gif | 37 | FAIL 4 (sword solid f2,4 36 v; right arm inside body f3-4 2.4 cm) |
| sit_drink_female.gif | 135 | FAIL 119 ours (sword solid 117 frames worst 410 v, arm inside body 2 fr); clip own faults 1041 frames |
| block_female.gif | 29 | NO SHIELD GIF: shield grip solver CRASHES on longarm (shield_plan min() of empty candidates, plate, wooden and batch-style runs all). GIF shown = body clip with sword only (1h grip), audit FAIL 2 (sword solid f25-26 51 v). Shield f18 contact open. |
| shoot_female.gif | 13 | PASS (0 ours) |
| cast_female.gif | 41 | PASS (0 ours) |
| torch_stance_female.gif | 25 | PASS (0) |
| torch_walk_female.gif | 13 | FAIL 12 (left arm_twist f2-13 worst -104 deg) |
| torch_run_female.gif | 11 | FAIL 15 (left arm_twist f0-18 worst -120 deg) |
| chop_axe_female.gif | 24 | PASS (audit json 0 problems; see review_log.txt) |
| mine_pickaxe_female.gif | 24 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_bardiche_female.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_quarterstaff_female.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_magic_staff_female.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| fish_female.gif | 16 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| fish_wait_female.gif | 36 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| fish_nibble_female.gif | 14 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| fish_fight_female.gif | 12 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| fish_hoist_female.gif | 12 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| fish_carry_female.gif | 20 | PASS (old audit json, 0 problems); female on the OLD body (not longarm), not re-solved |
| stance_male.gif | 25 | PASS (0) |
| walk_male.gif | 13 | PASS (0 ours) |
| run_male.gif | 11 | PASS (0 ours) |
| slash_male.gif | 19 | PASS (0 ours) |
| heavy_male.gif | 23 | PASS (0 ours; clip own faults 130 frames, inherited) |
| die_male.gif | 37 | FAIL 2 (sword solid f4-5, 45 v) |
| sit_drink_male.gif | 135 | FAIL 124 ours (sword solid 124 frames worst 246 v); clip own faults 983 frames |
| block_male.gif | 29 | FAIL 20 (plate shield solid 15 frames worst 433 v at f26; elbow_plane f26 27.7; forearm_twist f32 144 deg; reach 3 frames 16 cm) |
| shoot_male.gif | 13 | PASS (0 ours) |
| cast_male.gif | 41 | PASS (0 ours) |
| torch_stance_male.gif | 25 | PASS (0) |
| torch_walk_male.gif | 13 | FAIL 5 (left arm_twist f4-8 worst -98 deg) |
| torch_run_male.gif | 11 | FAIL 13 (left arm_twist worst -115 deg) |
| chop_axe_male.gif | 24 | PASS (audit json 0 problems; see review_log.txt) |
| mine_pickaxe_male.gif | 24 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_bardiche_male.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_quarterstaff_male.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| pole_chop_magic_staff_male.gif | 28 | PASS (audit json 0 problems; see review_log.txt) |
| fish_male.gif | 16 | PASS (old audit json, 0 problems) |
| fish_wait_male.gif | 36 | PASS (old audit json, 0 problems) |
| fish_nibble_male.gif | 14 | PASS (old audit json, 0 problems) |
| fish_fight_male.gif | 12 | PASS (old audit json, 0 problems) |
| fish_hoist_male.gif | 12 | PASS (old audit json, 0 problems) |
| fish_carry_male.gif | 20 | PASS (old audit json, 0 problems) |
