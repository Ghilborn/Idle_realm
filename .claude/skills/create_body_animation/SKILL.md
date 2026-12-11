---
name: create_body_animation
description: Make a new animation (work loop, attack, emote, idle) for any Meshy rigged .glb body, female or male (a "mixamorig" / SmartRigArmature character from reference_art/characters/Meshy/), with props in the hands, checked joint by joint by a quality gate, previewed as a GIF and exported back into the .glb. Use when the owner says /create_body_animation, hands over a Meshy .glb and asks for a motion ("make her hammer / chop / mine / wave"), or asks to fix a Meshy animation that looks wrong (head at an odd angle, tiptoe feet, twisted or broken arms, bent wrists, limbs through the body).
---

# Meshy rigged .glb -> new animation (the blacksmith pipeline)

Proven on the blacksmith hammering loop (`tools/blender/meshy_anim/blacksmith_hammering.py`). All the maths is
in `tools/blender/meshy_anim/rigkit.py`, tested by `selftest.py`. **Your job is the motion design (key poses)
and judging the pictures; rigkit does the joints and the audit says whether the body is possible.** Every
earlier attempt that posed bones itself failed (see "Why" at the end).

## Hard rules (each one was a real failure)

1. **Pose only through rigkit's `Pose` methods:** `torso`, `clavicle`, `leg`, `arm`, `arm_by_forearm`, `hand`,
   `fist`. Never set `pose_bone.rotation_quaternion` / `location` yourself, never rotate a bone "by its own
   axes", never write `P.Q['Head']`, `P.Q['Neck']`, `P.Q['*ForeArm']` or `P.Q['*Foot']` by hand. If a pose
   needs something rigkit can't do, add a method to rigkit (and a case to `selftest.py`), don't hack it in
   the spec.
2. **`RESULT PASS` from `rig.audit()` before any GIF.** The audit reads Blender's own evaluated pose of every
   frame (in-betweens too), so it catches mistakes however they were made. A violation means the pose is
   wrong: **never widen `LIMITS`, skip a check, or call it a false alarm without showing the owner the
   picture and the number.**
3. **Look from three sides:** front, her right side and her **left side**. Each side view hides the far arm.
   (The first "passing" blacksmith had its left upper arm buried in her ribs; only the left view and the trunk
   check showed it.)
4. **Props and the worked object are placed FROM the pose** (solve where the hammer lands, then put the anvil
   there), never the other way round.
5. **Measure before you fix.** When the owner circles something, find the number in the audit table first.

## 0. Interview first

Collect what is already given (the request, attached images or GIFs, `reference_art/characters/Meshy/`), then ask
with `AskUserQuestion` for anything still open. Don't fill gaps with guesses:

1. **Which .glb** (the rigged one with animations, not a clothing .glb, which has no skeleton).
2. **The motion**, and whether it loops (work loop, idle) or plays once (attack, emote).
3. **A reference**: a GIF, video description or images. Without one, offer to work from written technique
   (search "how to <motion> technique body mechanics"). A reference GIF is far better.
4. **Props** in each hand (hammer, axe, pickaxe, tongs, nothing) and the object worked on (anvil, tree, rock).
5. **Length / timing** (frames at 24 fps) and the **camera views** wanted for the preview.

Read the spec back in 5-8 lines and wait for a yes.

## 1. Check the body model (cheap, always)

- `blender -b --python tools/blender/meshy_anim/selftest.py -- "<glb>" > build/selftest.log 2>&1` and grep
  `^SELFTEST`. It runs the rig check (bone names, bind pose, weights, our maths vs Blender) and then makes 16
  deliberately broken poses (head thrown back, head tilted, on the toes, elbow and knee bent backward, forearm
  off its hinge, hand inside the head, trunk thrown back, out of reach, wrist cocked, feet through the floor,
  sliding foot, off balance, a bone posed by its own axes, a bone moved off its joint, body through a prop).
  It must end `SELFTEST PASS`: the natural pose clean and every fault caught. **On a new body (a male model)
  this is the test that the library fits it.** If it fails, stop and tell the owner.
- In the stills run, look at `rig_check_joints.png`: red dots on the shoulders, elbows, wrists, hips, knees, ankles.
- Facts for every Meshy model: faces **-Y**, its right hand is **-X**, Z up, floor z = 0, T-pose palms down.
  The importer adds an `Icosphere` (bone display shape); rigkit hides it and never exports it.

## 2. Study the reference

- GIF: split it into frames (`PIL.Image.open(gif).seek(i)`) and make a contact sheet; **look at it**. Write
  down, per phase, the frame span and what the body does (hold, fast drop, impact, settle, lift).
  The blacksmith reference (19 frames x 60 ms) gave: hold high 4, drop 2, impact 2 + sparks, rest on the work 8,
  lift 3.
- Convert to 24 fps frame numbers for your keys. Fast actions are **2-3 frames**; holds and settles are long.
- Note what the whole body does at the accent (lean in, knees dip, shoulders rise, head follows the eyes to the
  work) as well as the arms. The head looks where the work is: nod 10-20 deg at most, never thrown back.

## 3. Design the keys (copy blacksmith_hammering.py)

Copy `blacksmith_hammering.py` to `tools/blender/meshy_anim/<motion>.py`; change the key table, layout and
props. Its pattern:

- **A held prop leads the motion.** Each key gives the prop's grip point `G`, handle direction `H`
  (`swing_dir(angle)`: 0 = forward level, 90 = up, 180 = back) and the **wrist angle `dev`** (radial = toward
  the thumb +, ulnar -). The wrist comes from the grip (`grip_frame`, `wrist_from_grip`), the forearm from `dev`
  (`forearm_line`), the elbow from both (`arm_by_forearm`). Realistic `dev`: up to +22 cocked at the top of a
  swing, about -20 at impact, 0 between.
- **Contact keys are solved from the contact** (`place_anvil`): design the impact pose, then put the object
  where the prop lands.
- **Free keys** slide their grip so the arm fits exactly (`solve_keys`); **contact keys** keep the prop on the
  work and nudge the lean by up to +-2 deg.
- **The other hand** (`solve_tongs`): ONE prop angle for the whole loop (a held tool doesn't wander between
  keys), searched so that the arm fits, the elbow bends about 70 deg (never locked straight), the upper arm isn't
  rolled past 70 deg, and the elbow, wrist and the prop itself stay out of the body (`P.volumes()` once per pose,
  then `P.clearance(point, vols)` in the cost). An empty hand: `P.arm(side, wrist, pole)` (pole = where the
  elbow points: down/out/back) + `P.hand(side, d, t)` + `P.fist(side, open_deg=15)`.
- **Body per key:** `P.torso(lean, yaw, hip_shift, head_pitch)` (hips back about 3 cm as she leans),
  `P.clavicle(side, raise_, forward)`, `P.leg(side, ankle, foot_yaw)` (planted, flat; keep the ankle targets
  fixed so the feet never slide).
- `Keys(K, N, holds)` interpolates; put holds, the impact and rest frames in `holds` (zero tangent: no
  overshoot into the anvil).
- Model props with the **grip at the origin, +Y along the handle, +Z the working face**. Key them every frame from
  `P.held(side)`, never by parenting to a bone.
- Pass every solid thing to the audit: `rig.audit(planted=..., standing=True, solids=[anvil parts, hammer,
  tongs])` (hands may touch them, nothing else may pass through). For walking or jumping use `standing=False`
  and leave out `planted` for the feet that move.

## 4. Check run, then stills: the gate

1. `blender -b --python tools/blender/meshy_anim/<motion>.py -- <out dir> check > <log> 2>&1` (no renders,
   about 1 min), grep `^(RIG prob|AUDIT|  VIOL|      ->|CONTACT|RESULT)|Error|Traceback`.
2. Every violation prints the check, the frames, the worst value and **what to change** (`->` line). Fix the
   keys and re-run until `RESULT PASS`. Common ones:

   | violation | usual cause and fix |
   |---|---|
   | `head_pitch` / `head_roll` | head set by hand or `head_pitch` too big: lower it; let `torso` carry the head |
   | `heel_up`, `foot_tilt`, `sink`, `drift` | feet not posed with `Pose.leg`, or ankle targets / hips moved: keep ankles fixed, hips within reach |
   | `arm_twist`, `elbow_bend` negative | elbow pointing the wrong way: change the IK pole (elbows point down/out/back) |
   | `elbow_plane`, `knee_plane` | a forearm/shin rotated off its hinge: use `arm`/`leg`, never set those Q by hand |
   | `wrist_dev`, `wrist_flex`, `forearm_twist` | grip angle / `dev` / thumb direction: see step 3 |
   | `reach` | target too far: move the object, step in, lean; never a locked arm |
   | `inside_body` | hand/elbow inside head, trunk or thigh: elbow out to the side, target forward; add clearance to the solve |
   | `solid` | body through a prop: move the prop (or solve it from the pose) |
   | `balance`, `torso_lean` | she would fall: hips back over the feet when leaning forward, lean less |
   | `stretch` | a location key on a bone other than the root: remove it |

3. `... <motion>.py -- <out dir> stills`, then
   `python tools/blender/meshy_anim/make_gif.py <out dir> sheet front side left` and **look at all three
   sheets** (Read the PNGs). The audit can't see these, you must:
   - the hands close round the handles and the props follow the hands;
   - the prop hits where it should, on the frame it should (reference timing);
   - the head looks at the work; shoulders, hips and knees take part (not just an arm moving);
   - nothing looks stiff or robotic between keys (compare with the reference sheet side by side);
   - nothing in the far side of the body that the front view hides.
4. Send the owner the front, side and left sheets (`SendUserFile`) at this tier, before the full render.

## 5. GIF and export

`... <motion>.py -- <out dir> gif` (3-5 min, in the background; it refuses to render while the audit fails),
then `python tools/blender/meshy_anim/make_gif.py <out dir> gif <file.gif>`. Send the GIF. The export
(`rig.export`) writes the .glb with **all** actions: the model's own plus the new one. Check it with a glTF
JSON read (`meshes == ['Mesh_0']`, one skin with every joint, the new animation listed with the right
duration). `build/` is not committed; keep deliverables in `build/female_anims/` or wherever the owner asks.

## 6. Owner feedback

When the owner circles a problem: find its number in the `AUDIT` table (every joint, every frame), say the
number and the cause, fix the cause (usually a key value), re-run `check`, then stills from three sides, and
only then re-render. If the owner sees a fault the audit passed, add a check for it to rigkit and a case to
`selftest.py` (so the next model is caught automatically), then fix the animation.

## A different body (a male model, another Meshy character)

The same skill and library work unchanged: rigkit reads every joint position, bone length and limb direction
from the model itself. Run `selftest.py` on the new .glb first. The key values in a spec are in metres for the
1.9 m female model; the solvers re-fit the arms, the anvil and the tongs to the new body, but check the audit
and the stills, and scale the key grip positions by the height ratio if the body is much taller or shorter.

## Why (what went wrong before, so you don't repeat it)

1. **Bone axes:** Blender's glTF import leaves each bone's own axes pointing anywhere (median 87 deg off the
   limb, feet about 155 deg). Rotating bones by those axes twisted the arms, tipped the head and put her on
   her toes. rigkit uses world rotations on the rest pose and limb directions from the joint positions.
2. **Stale pose reads:** reading `pose_bone.matrix` after setting other bones gave stale values (a 45 deg
   request became 94 deg). rigkit computes its own maths; `check()` proves it matches Blender.
3. **Targets out of reach** locked the arm straight and left the tool floating.
4. **Unnatural wrists:** letting the elbow land anywhere bent the wrists 37-89 deg (real: about 25-30). The
   forearm must come from the wanted wrist angle.
5. **Hidden arm in the body:** the tongs arm went into her ribs; the front and right views hid it. Now caught by
   `inside_body` and the left-side view.
6. **Judging by eye at thumbnail size, from one side**, missed all of the above. Numbers first, then pictures
   from three sides.
