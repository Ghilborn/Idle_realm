# Animation review 2 (Phase D0): retimed and new clips

GIFs: `build/anim_review2/<female|male>/<clip>.gif`. Left = before (old timing), right = after (retimed), each as stance x3 -> clip -> stance x3 (loops: two cycles). Side view, 1h sword unless named.

Pop measure = mean joint displacement (17 joints, metres) between the stance pose and the clip's first / last frame; step = the clip's own median frame-to-frame step. Target: pop <= 1.5 x step. Female numbers shown (male within 10%).

| clip | mode a/b | pop in before -> after | pop out before -> after | audit |
|---|---|---|---|---|
| slash | once 0.2/0.2 | 0.38 -> 0.01 (step 0.13) | 0.38 -> 0.01 | PASS (body); sword-in-thigh frames same as before |
| block | once 0.25/0.25 | 0.37 -> 0.01 (step 0.17) | 0.38 -> 0.01 | female: plate shield through body f4-12 (245 v) - residual; male: plate shield f4 165 v, wooden f4,11,33 - residual |
| heavy | once 0.1/0.2 | 0.17 -> 0.01 (step 0.13) | 0.40 -> 0.01 | PASS (sword f41-42 155 v, same kind as before) |
| shoot | once 0.3/0.25 | 0.21 -> 0.01 (step 0.04) | 0.19 -> 0.01 | 1 frame elbow_plane 25 deg (f22, was 24.9 before retime) |
| cast | once 0.2/0.2 | 0.21 -> 0.01 (step 0.09) | 0.21 -> 0.01 | PASS (female: elbow_down 1.8 cm f23, limit 2) |
| die | in 0.15/0.0 | 0.35 -> 0.01 (step 0.12) | 1.46 -> 1.46 | PASS (female inside_body 1.5 cm 2 frames) |
| walk | loop 0.0/0.0 shift 12 | 0.11 -> 0.09 (step 0.05) | 0.12 -> 0.11 | PASS (sword-in-thigh 127-148 v inherited) |
| run | loop 0.0/0.0 shift 2 | 0.23 -> 0.19 (step 0.08) | 0.28 -> 0.21 | PASS |
| pole slash | once 0.25/0.25 | 0.39 -> 0.01 (step 0.13) | 0.39 -> 0.01 | PASS (bardiche f16 72 v) |

Notes:
- walk and run are loops that cannot reach the stance pose by retiming alone (best phase shift: walk 12, run 2). They stay at about 1.7-2.8x a step: the game should cross-fade (one lead-in frame) when starting/stopping them.
- die ends on the floor by design (pop out is the fall); only the start is retimed.

- Class grips: pole_slash/pole_run (bardiche), bow_run/shoot, shield (block, shield_slash), book (cast). Shield residuals: see handoff_d0.md.
- Dagger/spear use slash (owner).

## Revision 2 (owner review 2026-12-18)

- **chop = mine = bash, new clip** `Meshy_chop` (tool_work.py `chop`, 24 frames; source audit PASS 0 faults both sexes): hands high behind the head, fast arc down, tool head ahead of the hero at 0.8 m (female) / 0.75 m (male) height at the strike (15.8 m/s), hold, recover. Edge / point direction is solved per item (`chop_items.json`, roll about the shaft): axe blade and pick point lead the downswing. GIFs: `chop_axe`, `mine_pickaxe`, `bash_quarterstaff` (front + side, stance - clip - stance).
  Sprite sheet (retimed, stance blend 35 % in / 30 % out): pop 0.42x of a step (was 6.7x); audit after blending: female axe clean except 2 blend frames (elbow 1.6 cm, forearm 1.9 cm in the trunk); pickaxe 1 frame 33 verts in the thigh; male: blend frame 5 right elbow -19.5 cm and left forearm 1.4 cm in the trunk. Wrist limit fixed (retime.py clamps the wrist in blends). The old -37 deg wrist is gone.
- **quarterstaff bash** with the 1h-arms chop clip: staff through the thigh at 5-14 blend frames (2 m shaft): a pole-class chop is needed for a clean bash (not done), or bash keeps pole slash.
- **walk** (male and female): the sword no longer passes through the leg: Walking is no longer a keep-arms clip (the carry grip places the sword), audit PASS, no solid hits (walk.gif = after).
- **bardiche_heavy.gif** (pole arms): see handoff_d0.md "bardiche heavy": the body swings but the pole stays nearly upright (it does not follow the swing) and the pole passes the face at the slam frame. Needs its own clip; audit PASS only because the old clip's faults are excluded.
- `heavy` is used by the bardiche only (hero_sprites.gd WEAPON_ANIM). New ATTACK_FALLBACK source list (for the wiring agent): chop -> [chop], bash -> [chop, heavy, slash], mine -> [chop, heavy, slash]; heavy -> [slash]; stab -> [slash].  WEAPON_ANIM: battle_axe/woodaxe chop, pickaxe mine, quarterstaff/mage_staff bash.
