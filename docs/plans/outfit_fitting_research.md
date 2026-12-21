# Outfit fitting and skinning: research and improvement plan (review pass 3, parts 1 and 2)

Status 2026-12-13: research, code reading and the visual review of every fitted outfit (part 2, section 8) are done.
Section 8 re-ranks the plan and splits it into (A) tonight and (B) later. Nothing in the pipeline was changed for
this note.

Scope: Meshy outfit .glb (unrigged, modelled on an A-pose mannequin of other proportions) -> our Meshy hero bodies
(T-pose rest, mixamo-like rig), in `tools/blender/char_pipeline/` (`split_outfit.py`, `auto_place.py`,
`fit_outfit.py` + `fit_outfit_lib.py`, `skin_outfit.py`, gates and review renders). Fixed rules: body and skeleton
never change; owner references are looked at, never measured; everything runs headless in Blender 5.3 (numpy, bpy;
no scipy in Blender's Python; **OpenVDB's Python module is bundled** and has `FloatGrid.createLevelSetFromPolygons`
and `copyToArray`, checked 2026-12-12).

## 1. Sources (one-line takeaways)

| # | Source | Takeaway for us |
|---|---|---|
| 1 | Abdrashitov, Raichstat, Monsen, Hill, *Robust Skin Weights Transfer via Weight Inpainting*, SIGGRAPH Asia 2023 TC ([project](https://www.dgp.toronto.edu/~rinat/projects/RobustSkinWeightsTransfer/), [code](https://github.com/rin-23/RobustSkinWeightsTransferCode)) | Copy body weights only where the match is trustworthy (closest point within 5 % of the bbox diagonal AND normals within 30 deg), solve the rest by minimising a smoothness energy with the matched weights fixed (Q = -L + L M^-1 L), then smooth only round the unmatched area (10 passes, alpha 0.2). Built for loose garments: it removes the sleeve and armpit stretching that nearest-point copy gives. |
| 2 | Huang, Araujo, Kunz, Zorin, Panozzo, Zordan, *Intersection-Free Garment Retargeting*, SIGGRAPH 2025 ([page](https://huangzizhou.github.io/research/cloth.html)) | No surface match between source mannequin and target is needed. Shrink the target onto its skeleton, map that skeleton into the source mannequin's pose so every limb starts inside its sleeve or trouser leg, then inflate it back (IPC barrier) while the garment keeps its shape, positions relative to the bones, and hem/cuff curves. The skeleton is the link between bodies. |
| 3 | Brouet, Sheffer, Boissieux, Cani, *Design Preserving Garment Transfer*, SIGGRAPH 2012 ([archive](https://history.siggraph.org/?p=110515)) | Treat transfer as constrained optimisation with three criteria: keep the shape (design), scale in proportion to the body (ease relative to the body part), and keep tight where it was tight. Layers are transferred together. |
| 4 | *Bolt: Clothing Virtual Characters at Scale*, 2025 ([arXiv 2504.17614](https://arxiv.org/abs/2504.17614)) | A production pipeline with no human steps: (1) move vertices onto the new body, (2) drape/untangle by simulation, (3) rig. Rigging comes after the shape is settled, not before. |
| 5 | Epic, Parametric clothing / Outfit Asset and Mesh Resizing RBF ([docs](https://dev.epicgames.com/documentation/unreal-engine/getting-started-with-parametric-clothing), [RBF API](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/MeshResizingCore/FRBFInterpolation)) | Clothing keeps the body it was made for. Resizing is an RBF warp from source body to target body sampled at N points, and Epic says it gets worse as the bodies differ more. So the source body matters. |
| 6 | Roblox layered clothing, cages ([caging best practices](https://create.roblox.com/docs/art/accessories/caging-best-practices)) | Each garment carries an inner cage (where it touches the body) and an outer cage (what the next layer wraps over). The deformer works from cage differences, and every body shares one template cage. The same idea: a body proxy is the link, and layer order is explicit. |
| 7 | Joshi, Meyer, DeRose, Green, Sanocki, *Harmonic Coordinates for Character Articulation*, SIGGRAPH 2007 ([paper](https://graphics.pixar.com/library/HarmonicCoordinatesB/paper.pdf)) | Cage deformation with weights that stay positive and local even in concave cages (mean value coordinates are not local). A good way to drive a skirt or robe from a coarse cage. Needs a solve and a closed cage. |
| 8 | Sorkine & Alexa, *As-Rigid-As-Possible Surface Modeling*, SGP 2007; Sorkine et al., *Laplacian Surface Editing*, SGP 2004 ([ARAP](https://diglib.eg.org/handle/10.2312/SGP.SGP07.109-116), [LSE](https://diglib.eg.org/handle/10.2312/SGP.SGP04.179-188)) | Shape-preserving relaxation: a local step (best rotation per one-ring) alternates with a global sparse solve. It keeps folds and panel lengths while constraints (no penetration, sleeve on the arm) move the mesh. Better than spreading a displacement uniformly. |
| 9 | Jacobson, Kavan, Sorkine-Hornung, *Robust Inside-Outside Segmentation using Generalized Winding Numbers*, SIGGRAPH 2013 ([page](https://users.cs.utah.edu/~ladislav/jacobson13robust/jacobson13robust.html)) | "Inside the body" from the nearest face's normal fails on open, self-intersecting or many-part meshes (our body has 432 loose parts). Winding number, or a level set built from it, is the robust test. |
| 10 | Baraff, Witkin, Kass, *Untangling Cloth*, SIGGRAPH 2003 ([Pixar](https://graphics.pixar.com/library/UntanglingCloth)) | Global intersection analysis: find the intersection curves, flood-fill both sides, and treat the SMALLER side as the part that is through. Never decide by depth alone. |
| 11 | Baran & Popovic, *Automatic Rigging and Animation of 3D Characters* (Pinocchio), SIGGRAPH 2007 ([pdf](https://people.csail.mit.edu/ibaran/papers/2007-SIGGRAPH-Pinocchio.pdf)) | Embed a KNOWN skeleton into a shape by minimising penalties (discrete search, then continuous refinement), rather than extracting axes from the geometry. Extracted axes go wrong (ears read as arms). Our PCA sleeve axis is an extracted axis. |
| 12 | Dionne & de Lasa, *Geodesic Voxel Binding*, SCA 2013; Maya docs ([Autodesk](https://help.autodesk.com/cloudhelp/2017/ENU/Maya/files/GUID-5EFDB81B-E332-4D6C-B1BB-0B989AD2F2C7.htm)) | Weights computed in a voxel volume handle non-manifold, open, intersecting, many-part meshes. Several meshes bound together get continuous weights, so layers, straps and buckles move as one. |
| 13 | Pan et al., *Predicting Loose-Fitting Garment Deformations Using Bone-Driven Motion Networks*, 2022 ([arXiv 2205.01355](https://arxiv.org/abs/2205.01355)) | Loose dresses are driven by extra "virtual bones" fitted to simulations (skinning decomposition). Linear skinning to body bones alone cannot make a skirt hem flow; the follow-up work notes hems stay stiff. |
| 14 | Blender manual, Surface Deform ([manual](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/surface_deform.html), [issue 69339](https://projects.blender.org/blender/blender/issues/69339)) | Binds each vertex to the target surface so it keeps its offset as the target deforms (proxy-driven cloth). The target must have no concave polygons, doubles or collinear edges. A vertex group limits the bind. |
| 15 | Marvelous Designer / CLO fit maps ([MD](https://support.marvelousdesigner.com/hc/ja/articles/47358286228505-Garment-Fit-Maps), [CLO](https://support.clo3d.com/hc/en-us/articles/360000436368-Garment-Fit-Maps)) | Industry QA reads strain (stretch %), stress and contact maps, and tests poses beyond the rest pose. Our automated gates should do the same with numbers. |
| 16 | Reallusion CC4, *Skin Rigging Improvements* ([manual](https://manual.reallusion.com/Character-Creator-4/Content/ENU/4.0/05_Character/Skin-Rigging-Improvements.htm)); CC Transfer Skin Weights threads ([forum](https://forum.reallusion.com/PrintTopic523903.aspx)) | CC moved its bind pose to A-pose for armpit and shoulder quality. Users report that automatic weight transfer fails at the armpits and crotch and needs smoothing there. These are exactly our weak areas. |
| 17 | Daz Transfer Utility / smoothing modifier ([forum](https://www.daz3d.com/forums/discussion/comment/115055)) | Daz fits by projection plus a smoothing/collision modifier that wraps clothing to the figure. Loose clothing needs room between layers, or the projection shrinks it. |
| 18 | Meshy rigging guide ([docs](https://docs.meshy.ai/en/webapp/guides/3d-model/rigging)) | Meshy generates and rigs in A-pose or T-pose. Outfits made "for a mannequin" come in its A-pose, so an A-to-T conversion is always needed. |
| 19 | Forum practice, MD -> CC / Daz re-posing ([CC forum](https://forum.reallusion.com/PrintTopic438616.aspx)) | Common practice: fit or simulate the garment in the pose it was made in, bind it there, then re-pose it to the target bind pose by animating the body (or re-simulating), not by rotating parts of the mesh. |
| 20 | OpenVDB Python ([docs](https://openvdb.org/documentation/doxygen/python.html)) | `FloatGrid.createLevelSetFromPolygons(points, triangles, quads, transform, halfWidth)` makes a narrow-band signed distance grid from a mesh. With `copyToArray` it is a numpy SDF of the body, built once per body. It is bundled in Blender 5.3. |

### What the field agrees on
1. **Re-pose, don't re-shape.** Carry the garment from its authoring pose to the bind pose through a skeleton, either the
   real one posed to match (sources 2, 11, 19) or a body or cage proxy (5, 6, 14). Rotating parts of the mesh found by
   geometric analysis is not used anywhere.
2. **Body correspondence decides the size.** Ease (garment-to-body distance) is kept *relative to the body part*
   (3, 5, 6). One uniform scale per piece is never enough when proportions differ.
3. **Weights:** copy them only where trustworthy and inpaint the rest (1). Volumetric binding keeps layers and loose
   parts together (12). Loose skirts and capes need extra degrees of freedom: virtual bones, a cage, or simulation
   (7, 13).
4. **Penetration:** use a robust inside test (9) and global or topological analysis (10), then shape-preserving
   relaxation (8). Resolve it per frame in motion (4, Bolt drapes after the transfer).
5. **QA is numeric:** strain and contact maps over several poses (15).

## 2. How our code works today (the parts that matter)

- `auto_place.py`: per piece one similarity transform `world = dst + s R (p - src)` (legs: separate height scale
  `svec`). It is solved by coordinate descent on `cost_of`: body points mapped into the sheet, a signed distance by
  `find_nearest` with the face normal's sign, trimmed mean. Size safeguards are added afterwards (chest restarts +
  `ray_cover`, head grid search, cuff radius, glove breadth, `scale_fix`).
- Limbs (`# ---- limbs`, l.729-826): the sleeve is "every vertex past a plane" `x > joint_x - 3 cm` on the sheet axis
  (l.751-760). Its PCA main axis is turned onto shoulder -> hand (l.768-772). The turned cloth's centroid is
  shifted onto the arm line, clamped to `limb_shift_max` 8 cm (l.776-781). An elbow second stage follows.
  `fit_outfit.place` blends base and limb similarities linearly with a smoothstep ramp 9 cm long along the sheet
  axis (fit_outfit l.157-169).
- `fit_outfit.py`: `drop_inside` deletes faces seeded > 3.5 cm inside the body and grown through faces > 0.5 cm
  inside (l.202-226), with the inside test again by nearest-face normal. `push` moves violators out along the nearest
  normal and spreads the move by mesh-edge Laplacian smoothing (+1.2 cm links for small parts, + thickness links)
  (l.229-266). `slim` pulls cloth in by distance percentiles. Boots `align` by shaft slices + the farthest 3 % toe.
- `skin_outfit.py`: weights from the nearest body surface point (barycentric) for every vertex, whatever the
  distance or normal. Then allowed bones, no cross-side bones, 12 passes of edge smoothing, `small_rigid`, `flaps`,
  `match` (outer layer copies inner layer's weights within 3-4.5 cm), top-4, normalise. `skirt` rule: Hips -> thighs
  by height x side (linear in height, smoothstep in x), set only on legs/waist pieces in `skin_rules.json`.
- Motion: plain LBS (Armature modifier) on body and garments. There is no per-frame collision handling and no
  secondary motion.

## 3. Failure classes -> root causes -> proven technique

| Failure (reviews 1-2) | Root cause in our code | Technique that fixes it |
|---|---|---|
| A-pose sleeves droop 20-25 deg, bare armpit (male fancy2: PCA turn 53 deg, needed shift 24 cm, clamped to 8 cm) | (a) The sleeve is chosen by a plane on the sheet x axis, so for a coat or flared top it also takes torso and hem cloth that lies outboard of the shoulder; the PCA axis is then the axis of *that* blob, not of the sleeve (the 24 cm centroid offset shows the selection is mostly not sleeve). (b) The pivot is the *body's* shoulder mapped into the sheet, not the mannequin's. (c) Two rigid transforms blended over 9 cm with a planar ramp: the underarm cloth, which crosses the ramp diagonally in A-pose, is half-turned and opens the armpit. | Skeleton embedding instead of axis extraction (11, 2): pose OUR arm (shoulder 2-3 DOF, elbow 1-2 DOF) so its skin lies inside the sleeve, using the cost we already trust. Then bring the garment to T-pose by skinning it to the posed body and un-posing it (19). The underarm cloth then gets the body's own Spine2/Shoulder/Arm blend, the same weights that shape the body's armpit. |
| Oversized pieces: cuffs/bracers 2x, cowls 1.5-1.8x, hoods too tall | One uniform scale per piece. The cost only punishes skin showing through, so a too-big piece scores like a good one (noted in the code). Cuffs: radius = 5th percentile of distances from the *bbox centre* of the bottom band, so decorations shift the centre and inner bits shrink the radius. Hoods and cowls take the sheet's torso/head scale, but the mannequin's head and neck proportions differ from ours. | Proportional ease per body part (3, 5): measure the ease (rays from skin to the piece's inner face) and solve the size so the ease lies in a band per slot; per-axis scale for head pieces; cuff opening from the inner-facing surface (circle fit), not percentiles. |
| Skirts/robes: rigid drum (fixed), robe front panels accordion between the thighs in a run, inner skirt panels rigid | Skirt weights exist only for pieces with a `skirt` rule (legs/waist). A robe is a *chest* piece, so below the hips it gets nearest-thigh weights + smoothing (to verify per outfit from its hem height). Even with `skirt`, centre front/back verts get 50/50 thighs, so with legs apart they stay mid while neighbours follow each leg: LBS compression = accordion. Inner panels: `small_rigid` or `match`, and nearest-body weights per layer that differ between layers. | Weights on a volumetric field shared by all layers (12); skirt cage or angular weights with Hips at the centre lines (7); best: per-clip cloth simulation of the loose part with the top pinned to the skinned result (13, 4). Per-frame collision correction against the posed legs. |
| Missing back panels | `drop_inside` decides by depth from a nearest-normal test. A back panel placed too deep (wrong torso depth after a uniform scale) is > 3.5 cm "inside" and is deleted as a membrane. | Robust inside test (9) + decide by topology/size (10): a membrane is a small, flat cap spanning an opening; a large region inside is a placement error and gets pushed out, never deleted. |
| Floating strips/straps | Push, slim and limb blends move cloth by mesh-edge smoothing; parts > 1.2 cm from other cloth (`link`) are not linked, so the cloth under them moves and they stay. Weights: nearest body point, so a strap far from the skin takes the weights of some distant body part. | Displacement and weights from a volumetric field (`GridField`, already in `fit_outfit_lib.py`, unused by push), so everything in a cell moves alike (12). Inpaint weights for low-confidence (far) vertices from their cloth neighbours (1). Gate: any part > 5 mm from body and cloth = FAIL. |
| Boots splayed / offset from the legs | Toe direction from the farthest 3 % of sole points on both boot and body; a short shaft gives a poor axis (solved by the sole plane, but tilt and yaw only from heuristics); L and R solved independently. | Rigid registration of the boot's inside to the foot + shin skin (the same signed-distance cost with yaw/pitch free, started from `align`), then L/R mirror-symmetry enforced (average the mirrored transforms). |
| Head wraps sit like a helmet over the eyes | The head search rewards covering crown/forehead/face; nothing forbids cloth in front of the eyes; uniform scale. | Hard keep-out cone in front of each eye (eye centres from the body's eye parts) + per-axis scale; rim pulled above the brow with a falloff (like `drape`). A rule per piece, with a general detector and gate. |
| Capes as stiff planks | Nearest-body weights = Spine2 everywhere: rigid. LBS cannot swing. | Per-clip cloth simulation pinned at the shoulders (13, 4), or a cheap numpy lag/spring on skinned positions. |
| Torn flaps | Loose flap parts take the weights of different bones vertex by vertex (nearest body) and are pulled apart, or `drop_inside` holes. | Volumetric or per-part weights (12) and inpainting (1); gate on edge stretch per part. |
| Balloon shoulders in motion | LBS rotates the cloth's *offset* from the bone with a blended (non-rigid) matrix: shoulder cloth 1-3 cm off the skin is thrown out when the arm drops from T to the side (about 80 deg). The T-pose bind makes it worst (16). | Bind tight cloth to the deforming body *surface* (Surface Deform-style: barycentric + offset in the triangle's frame) so the offset length is kept (14); per-frame collision correction. |

## 4. Ranked plan

Order = expected visual effect across 21 outfits x 2 bodies, per unit of cost, with enablers first where others
depend on them. Every item ends with an automatic test; all gates print `PASS/FAIL` lines like `Rig.audit`, so
cheaper models can run them (memory: skills for cheaper models).

### P1. Pose-space limb fit + un-posing (replaces PCA limb turns) - `auto_place.py`, `fit_outfit.py`
Method:
1. Keep the torso similarity as today (it works).
2. **Pose fit:** a small numpy LBS of the body (bone rest matrices from `rig`, weights `gw`) poses ~700 sampled arm skin
   points. Search per arm: shoulder abduction + flexion (+ twist, small), elbow bend; per leg: hip abduction +
   flexion. Optionally add a per-bone length scale 0.85-1.2, done as a pose-bone scale; the skeleton data is not
   changed. Cost = the existing `cost_of` (skin inside the garment, `gap` off its inner face) plus a containment
   term: points along the bone segment (the "shrunk body" of source 2) must be inside the sleeve tube, by the
   garment's winding number or ray parity. Start from a coarse grid (abduction 0-60 deg in 5 deg steps), then the
   same coordinate descent `solve` uses (Pinocchio: discrete, then continuous).
3. **Un-pose:** weights for the garment from the *posed* body (robust transfer, P4). Then either
   (a) numpy inverse LBS: `v_T = (sum_b w_b M_b)^-1 v_A`, with batched 4x4 inverses, or (b) Blender only: duplicate the
   rig, pose it, Apply Pose as Rest *on the duplicate*, add an Armature modifier to the garment with the duplicate,
   pose the duplicate back to the original rest, and apply the modifier. (b) is plain forward LBS, the way MD/CC
   users re-pose. The hero rig is never touched.
4. Relax afterwards (P8 light: a few ARAP or Laplacian passes against the original edge lengths) and push (P3 SDF).

Expected effect: sleeves and trouser legs on the limbs with no droop; the armpit closed by the body's own blend;
elbow and knee bends handled by the same fit; `limb_shift_max` and the elbow stage can go. It also gives the
source-pose angles per outfit (useful report data).
Cost: ~1.5-2 agent-days; runtime +20-60 s per outfit. Risk: medium. Inverse LBS at a 40-50 deg shoulder change can fold
the underarm cloth, which is why step 4 is there. A coat whose sleeve is not a closed tube needs the containment
term from the bone segment, not from the skin.
Test: a new `limb_gate` per piece with sleeves or legs: sleeve centreline (centroids of slices taken perpendicular
to the bone) within 2 cm of the bone line and within 5 deg of its direction; underarm coverage (rays up from
armpit skin hit cloth) >= 0.9; armpit stretch p99.5 in Walking/Run_03 <= 1.35. Run it on all 21 outfits, both bodies,
before and after.

### P2. Fit QA gate suite (enabler; makes every later change measurable) - new `fit_gate.py`, extend `anim_test.py`
Per piece, rest pose and every clip (cheap: 8-12 frames, no render):
- **penetration**: % garment verts with body SDF < -2 mm (posed body per frame), and **show-through**: hidden body
  verts (the `hide.<piece>` group) seen from the game camera views (30 deg down, 8 directions) per frame;
- **stretch/squash**: edge ratio p99.5 / p0.5 (exists) + triangle area ratio + **accordion** = mean dihedral-angle
  change per frame on the piece's lower half;
- **ease**: ray gap skin -> inner face, median/p90 against a slot band (sleeves 0.5-3 cm, cuffs 0.3-1.5, hoods
  1.5-3.5, trousers per sex);
- **coverage**: share of the slot's skin rays that hit the piece (exists for chest/head: generalise);
- **symmetry**: mirrored L/R Chamfer distance of symmetric pieces <= 1 cm; L/R pair transforms agree within 3 deg / 5 mm;
- **floating**: every loose part within 5 mm of body or other cloth;
- **lost geometry**: area after fit / area before >= 0.97 (catches deleted back panels);
- **size**: piece extent / body-segment extent per slot (cowl width <= 1.35 x shoulder width, cuff radius <= 1.6 x
  forearm radius, hood top <= 12 cm over the crown, as `head_gate`).
Expected effect: the review's visual classes become numbers; regressions show in minutes, not in a render pass.
Cost: ~1 agent-day. Risk: low (thresholds set against the owner-approved pieces, the way `head_gate` was).

### P3. One robust body SDF for every inside/outside question - `fit_outfit_lib.py` (new `BodySDF`)
Method: once per body (and per posed frame for P5), use OpenVDB `createLevelSetFromPolygons` on the body
triangles (voxel 3-4 mm, half-width ~10 voxels). Then numpy trilinear sampling for value and gradient. Its sign
does not depend on the nearest face's normal, so it is right in the armpit, crotch, between the fingers and at the
body's 432 loose parts. If a narrow band is too narrow for a test, fall back to the winding number on a decimated
body (source 9). Use it in `push`, `slim`, `drop_inside`, `auto_place.sdist`/`inside_cost`, `tuck` and the gates.
Expected effect: fewer wrong-way pushes in concave areas (cloth pushed *into* the armpit); much faster, because
the per-vertex Python `find_nearest` loops become vectorised lookups (the push rounds and the solve's cost calls
take most of the run time).
Cost: ~0.5 day. Risk: low. Check that the level set is closed at the neck and wrists; the body is not watertight.
Test: unit test on the body. 10k random points: the SDF sign agrees with winding number >= 99.5 %. Gradient
direction in the armpit points away from both arm and torso.

### P4. Robust weight transfer + volumetric weights - `skin_outfit.py`
Method:
1. Match = nearest body point with distance < `d_max` (slot-dependent; source 1 uses 5 % of the bbox diagonal,
   about 9 cm for us, too loose for sleeves: start at 3 cm) AND |angle(normal_cloth, normal_body)| < 30 deg
   (flip-tolerant for the inner faces of a shell).
2. Inpaint the unmatched verts: fix the matched weights and solve a harmonic (or biharmonic, as source 1) system on
   the garment graph. No scipy: Jacobi/Gauss-Seidel or conjugate gradient in numpy on the edge list, or solve on the
   decimated piece and copy back by barycentric lookup. (Installing scipy into Blender's Python would allow
   `spsolve`, but it is a toolchain change for the owner.)
3. **Volumetric pass:** splat the per-vertex weights of *all* pieces of the outfit into one `GridField` (1-1.5 cm
   cells), blur 1-2 passes, sample back. Layers, straps, buckles and both faces of a shell then move together. This
   replaces most of `small_rigid` and `match` (source 12). Exception: weights never cross the body's mid-plane
   between the legs (keep the side rule).
4. Skirt/robe classification by **geometry, not slot**: any cloth below the crotch that spans both legs (the
   `skirt_like` test, applied to chest pieces too) gets the skirt treatment (P7).
Expected effect: no armpit or sleeve-underside stretch from torso weights, floating straps follow their cloth, inner
skirt layers move with the outer, flaps stop tearing, and balloon shoulders are reduced (smoother Spine2/Arm
blends).
Cost: ~1 day. Risk: low-medium (inpainting over large unmatched regions such as a cape gives smooth but dull
weights; that is P7's job).
Test: P2 stretch/accordion and penetration in Run_03/Roll_Dodge, before/after, all outfits; plus a "weight
roughness" number (mean |grad w| along edges) must not rise.

### P5. Per-clip garment bake with collision correction (and surface binding for tight cloth) - new `bake_clip.py`, used by `anim_test.py`, `review_renders.py` and the final sprite render
Because heroes are *pre-rendered*, garment motion can be computed per clip offline and stored (MeshCache `.pc2`
per piece and clip). Per frame:
1. Deform by LBS (as now). For tight regions (vertex group "bind_surface": sleeves, shoulders, trousers, gloves,
   bodices), use **surface-offset binding** to the posed body instead: each vertex = barycentric point on its rest
   nearest body triangle + offset in that triangle's frame (tangent, bitangent, normal). This is numpy, from the
   posed body triangles each frame (Surface Deform does the same in Blender, but needs a non-concave target and a
   context override to bind headless). It keeps the offset length, so the shoulders do not balloon.
2. Collision correction: posed-body SDF (P3, per frame), move verts with SDF < clearance out along the gradient,
   spread by the volumetric field (so a fold moves as one), layer order inner -> outer.
3. Temporal smoothing of the corrections (1-2 frame blend), with clip loops treated as cyclic.
Expected effect: legs no longer through robe fronts, arms through capes or cloth through the chest in the slash;
shoulders keep their shape. It gives P7 its natural place.
Cost: ~1.5-2 days; runtime per outfit per clip ~10-40 s numpy. Risk: medium (popping between frames if the push is
large: the temporal blend and the clearance ramp are the guard).
Test: P2 penetration and show-through per frame <= 0.2 % / 0 verts in all four clips; loop seam = max vertex jump
first vs last frame <= the median per-frame motion.

### P6. Closed-loop size per slot (ease band) - `auto_place.py`
Method: after the solve, measure the ease (P2 rays) of the piece's region. If its median is above the slot band,
run a 1-D bisection on scale (about the region's skin centroid), or per axis for head pieces (width from ear to ear,
height from the crown gap, depth from the forehead gap), until it is in the band with coverage kept (the chest
already does a crude version with restarts + `ray_cover`, head with `head_gate`). Cuffs/bracers: the opening radius
from a circle fit to the *inward-facing* faces of the bottom band (normals toward the axis), the centre from the fit
and not the bbox; cross-check by the measured forearm gap after placement. Cowls/collars: the neck opening ring
(boundary loop or inner-face circle) against the neck circumference + ease.
Expected effect: cuffs, cowls and hoods at plausible sizes on both bodies without `scale_fix` / `glove_scale_mul`
per outfit.
Cost: ~0.5-1 day. Risk: low. Owner taste on "loose vs fitted" lives in the band values per slot and sex
(female form-fitting), not in per-outfit numbers.
Test: P2 ease + size gates on all outfits; the owner-approved pieces must still PASS.

### P7. Loose garments that move: skirts, robe skirts, capes, tabards - `bake_clip.py` (cloth sim) or skin cage
Two levels, to choose after P4/P5 are seen:
- **Cheap (weights):** skirt weights by angle round the body axis instead of x: centre front and centre back lines
  stay Hips-led (leg weight -> ~0.2), the leg weight rises toward each leg's own side with a wide smooth
  transition, hem leg weight capped (`leg_max`). Or drive the skirt from a coarse cone cage (12-16 columns x 4
  rings) whose columns are skinned that way, with harmonic coordinates or mean-value binding from cage to cloth
  (source 7). The cage's smoothness removes the accordion. Capes: weights Spine2 at the shoulders, fading to a
  Spine/Hips blend at the hem.
- **Best (simulation):** Blender cloth per clip, headless: the top ring (shoulders for a cape, waist band for a
  skirt) pinned to the P5 skinned positions, a collision object = posed body (and the legs' proxy), 2 warm-up
  loops, keep the 3rd; cross-fade the last 4 frames into the first for a seamless loop; bake to `.pc2`. Pin weights
  come from the skirt weights (1 at the band, 0 below the hip line). Self-collision off (cost), thickness from
  the clearance.
Expected effect: capes swing, robe fronts fold instead of making an accordion, skirts clear the legs in the run.
Cost: cheap level 0.5 day; simulation 2-3 days + runtime (per outfit x 4 clips, minutes on CPU). Risk:
medium-high for simulation (tuning, stability on Meshy's dense non-manifold meshes, which need a decimated sim proxy
driving the render mesh by Surface Deform; loops).
Test: P2 accordion metric on the lower half, stretch p99.5 <= 1.25, penetration per frame, loop seam.

### P8. Shape-preserving relax instead of uniform displacement smoothing - `fit_outfit.py` (push, slim, after P1)
Method: after each constraint step (un-pose, push, slim, tuck), run a few local-global ARAP iterations (source 8)
on a decimated proxy of the piece (5-10k verts; drive the full mesh by barycentric or `GridField` transfer).
Constraints are soft: SDF >= clearance, cuff and hem rings on their limbs. No scipy: conjugate gradient over the
edge list (cotangent or uniform weights). Cheaper first step: compute the push/slim displacement on `GridField`
(already written, used only by the hair) instead of mesh edges, so disconnected parts move with the cloth.
Expected effect: fewer crumpled folds and stretched panels at rest; floating straps gone; torn flaps reduced.
Cost: GridField switch 0.5 day; ARAP 1.5 days. Risk: medium (ARAP on 100k+ vert Meshy pieces needs the proxy).
Test: P2 edge-ratio distribution at rest vs the sheet (p1/p99 within 0.9-1.12 except where push had to move
>1 cm), floating gate.

### Also (smaller, mostly rules)
- **`drop_inside` -> membrane classifier** (`fit_outfit.py`, ~0.5 day, low risk). A face region is a membrane only
  if (a) it is inside by the SDF (P3), (b) it is nearly flat (plane-fit residual < 1 cm), (c) its border lies on the
  piece's openings (waist, neck, cuffs, boot top: rings near the joint planes), and (d) its area is under ~6 % of
  the piece's. Anything else inside is a placement error: push it out and report it, never delete it. Following
  source 10: of two sides of an intersection, only the smaller can be "through". Gate: lost-geometry (P2). This
  fixes the missing back panels directly, so it could be done first, as a quick win.
- **Boots:** rigid ICP of the boot's inside onto foot + shin skin (yaw, pitch and roll free from `align`'s start),
  then mirror-average L and R. ~0.5 day.
- **Head wraps:** eye keep-out cones (eye parts of the body found as the two small near-spherical loose parts in the
  front of the head); rim lifted above the brow by a falloff like `drape`. Gate: no cloth in the cones. Rule-driven
  per piece.

## 5. General method vs rule per piece

| Change | General (all outfits, no per-outfit numbers) | Rule per piece (design intent, owner taste) |
|---|---|---|
| Sleeve/leg orientation, A->T | P1 pose fit + un-posing | none (drop `limb_shift_max`, `adjust.d` for tops) |
| Size | P6 ease bands per slot and sex | band overrides when the design is meant to be loose (a puffed sleeve, a bell cuff, a big hood) |
| Weights | P4 transfer + inpaint + volumetric | `allow` lists; which parts are rigid (belt plaques, armour plates); skirt vs trousers override where the geometry test is ambiguous |
| Penetration | P3 SDF + P5 per frame + P8 relax | layer order (`over`), clearance per material (plate vs cloth) |
| Membranes | classifier (Also) | none |
| Loose motion | P7 level chosen per *kind* (skirt/cape/tabard) | which parts simulate, pin height, stiffness per material |
| Head | P6 per-axis size + eye gate | brow height, which wraps cover the mouth (desert) |
| Boots | ICP + symmetry | `flare` and tuck (design) |

## 6. Suggested order of work (part 1; superseded by 8.3-8.5)
1. P2 gates + P3 SDF (measure first; both are cheap enablers). Membrane classifier as a quick win.
2. P1 on the worst sleeves (male fancy2, desert), then all outfits.
3. P4 weights, then P5 bake with collision.
4. P6 size bands.
5. P7 cheap level; simulation only for capes and long skirts if the owner wants motion.
6. P8 as needed by the gates.

## 7. Open questions / uncertainties
- **Least sure: P7 simulation** (Meshy meshes are dense and non-manifold, so a sim proxy is needed; tuning, looping
  and runtime across 21 outfits are unknown). Second least sure: the armpit after inverse LBS in P1. It may need
  P8 to look clean.
- Can the owner get the Meshy mannequin the outfits were generated on? With it, body-to-body correspondence (RBF
  resize as Epic, cage as Roblox) would replace much of the fitting search. Worth asking.
- Is `pip install scipy` into Blender's Python acceptable? It is not needed (numpy CG works), but it is cheaper to
  write and faster to run.
- Part 2 (visual review of all sheets) may move items: if most remaining errors are in motion, P5/P7 rise; if in the
  rest pose, P1/P6 stay on top.

## 8. Visual review of every fitted outfit (part 2, 2026-12-12/13)

### 8.1 How it was looked at
- **Sheets:** `art_src/characters/review/<sex>_<outfit>.png` and the `_only_<slot>` sheets. For each outfit I looked
  at the front, the side and the back: the rest pose, and Run_03 and Roll_Dodge (all 6 frames, zoomed where unclear).
  - Female gypsy was reviewed from its 23:50 render.
  - Female mage was reviewed last, from its 23:53-23:55 render.
- **Owner decisions:** owner-decided items are not flagged (chainmail coif, desert face wrap and goggles, fancy veil,
  bald heads, underwear).
- **Numbers read beside the pictures (no Blender):**
  - `*_autoplace.json`: scale, limb turn and clamped shift.
  - `*_split.json`: sheet bounding boxes.
  - `*_fit.json`: `caps_dropped` and the fitted bounding boxes.
  - `anim_*.json`: per-clip edge stretch, p99.5 and max.
  - `*_skin.json`: bone shares.
- **The game only shows the clips.** The T-pose rest is never drawn. A rest-only fault matters only where it causes a
  clip fault: a drooped sleeve sits inside the arm, which shows as bare skin.

**Numbers that match what the pictures show** (they are the basis of the gate in A1):

| Signal | Good outfits | Bad ones (what the picture shows) |
|---|---|---|
| chest fitted depth = sheet depth x scale | f 0.26-0.35 m, m 0.31-0.38 m | **f desert 0.17** (front bib, bare back) |
| boot fitted length (sheet depth x scale) | f 0.23-0.36, m 0.27-0.39 | **f desert 0.15**, **f fancy2 0.17** |
| boot sole height (fit bbox min z) | -0.007..0.023 | **f desert 0.114 / 0.125** (floating), m beggar 0.034 |
| chest stretch, Run/Roll p99.5 | 2.2-3.8 | **f desert 12.2**, **f gypsy 6.6 (max 109)**, **f chainmail 6.3** |
| skirt/waist stretch, Run/Roll p99.5 / max | 2.7-4.8 / <60 | f mage 10.9/127, f fancy2 8.8/156, f desert 8.1/136, f fancy 7.8, f alchemist 7.2, m fancy2 7.3/86 |
| legs stretch max | <65 | m fancy 267 (coat tails / cape), m common 154, f desert 127, f alchemist 115 |
| chest limb turn (deg) with clamped shift | <10 deg | m beggar 81, m desert 76, m fancy2 53 (raw shift 0.24 -> 0.08), m fancy 46 |

**Root cause of the female desert pair.** The size search scored the chest at scale 0.57 as a near-perfect fit
(cost 0.0006). The cost only punishes skin that shows through, and a tunic shrunk into a bib in front of the body
shows no skin. Because the cost was so low, the restarts (`cst > 0.15`) never ran. Then the boots and belt took
`median(sheet_s)` of the chest (0.57) and the head (0.68), which is 0.625. So the boots are 60% size and float.
Female fancy2's boots are small for the same reason: its tiara scale (0.54) pulls the median to 0.72.

**The rules file was overwritten (process, not method).** The current `fit_rules.json` (23:49) has **no**
`drop_inside: 0` on `f_chest_{tailor,chainmail,gypsy,desert}`. This was confirmed by reading the four pieces' keys.
- The gypsy, chainmail and desert fits that ran before 23:49 dropped no caps, so the setting was there then.
- Female tailor was re-fitted at 23:52 with `caps_dropped: 6470`.
- Likely cause: a run that loaded the whole file earlier and wrote it back. `auto_place.py` reads `RULES` at
  start and writes all of it at the end, l.867-886. Hand edits made meanwhile were overwritten.
- Before trusting any re-render tonight, check the other recent hand edits too: the gypsy band, the mage belt, the
  slimmed head pieces.

### 8.2 Per-outfit, per-slot table
`FIX` rows name the view and clip/frame and the item that fixes it. A-items are tonight (8.4), B-items later (8.5),
P-items from section 4. Frames are numbered 1-6 left to right.

| Outfit | Slot | Verdict | Problem (view, clip/frame) | Fixed by |
|---|---|---|---|---|
| f alchemist | all | OK | waist stretch p99.5 7.2 is not visible | A1 watch |
| f beggar | chest | FIX | forearm sleeve parts hang below the arm like a second forearm (front, rest; limb 23 deg); inner pale skirt panel shows as a slab (front, Run 3); skirt back pulled to the rear leg (side, Run 3-4) | B1 (P1), A5 |
| f beggar | head | FIX | hood scarf fringe juts forward and down (side, rest + Run all) | A6 drape |
| f beggar | legs, waist, feet, hands | OK | | |
| f blacksmith | waist (apron) | FIX (moderate) | apron back stretched between the legs (side, Run 3-4); drum in Roll (back, 3-5) | A5 |
| f blacksmith | feet | CHECK | the outfit has no feet piece: bare toes in every clip. Ask the owner if intended | owner |
| f blacksmith | chest, legs, hands | OK | | |
| f chainmail | chest | FIX | skin over the upper back, shoulder blades and backs of the upper arms, ragged edge (back, rest + Run all); stretch p99.5 6.3 | A0 (restore `drop_inside: 0`), then B1/B3 |
| f chainmail | legs, waist, feet, hands, head | OK | coif by design | |
| f common | all | OK | the reference fit | |
| f desert | chest | **FIX (severe)** | tunic shrunk to scale 0.57: a bib about 10 cm in front of the chest, nothing on the back (side + back, rest and every clip); p99.5 12.2 | A2, A1 gate |
| f desert | feet | **FIX (severe)** | boots at scale 0.625: 15 cm long, sole 11-12 cm above the floor, offset forward of the shin; the legs' foot wraps show as bare pointed feet below (front/side/iso, every clip) | A3, then `covers` to hide the wraps |
| f desert | waist | FIX (minor) | p99.5 8.1, max 136 (no skirt rule) | A5 |
| f desert | legs, hands, head | OK | face wrap by design | |
| f fancy | chest | FIX | bell sleeves droop 20-30 deg, gap at the armpit (front, rest) | B1 (P1) |
| f fancy | legs (skirt in the legs piece) | FIX | inner skirt is a stiff dark slab between the knees (side, Run 1/3/4; front, Run 3-4); drum in Roll | A5b (skirt rule on the skirt part), B2 (P7) |
| f fancy | feet | OK? | no feet piece: bare toes and heel stirrups. Probably by design | owner |
| f fancy | waist, hands, head | OK | veil by design | |
| f fancy2 | waist (skirt) | FIX | skirt is a stiff flared sheet sticking out back and front (side, Run 3-4, 6); p99.5 8.8, max 156; no skirt rule | A5 |
| f fancy2 | feet | FIX (check) | boots at scale 0.72, 17 cm long (other females 23-36 cm); toes may poke out | A3 |
| f fancy2 | chest, legs, hands, head | OK | | |
| f gypsy | chest | **FIX (severe)** | bodice collapses with the arms: a dark blob in front of the chest and the collar standing up as a plank in front of the face (front, Run 1-6; side, Roll 1); p99.5 6.6, max 109. The rest pose looks good | A4 (diagnose), B3 (P4/P5) |
| f gypsy | chest (back) | CHECK | bare back above a low frill (back, rest + Run). Compare with the reference: if it is meant to be a full blouse, a back panel is missing | A0, owner |
| f gypsy | waist | FIX | skirt front panel becomes a flat plate between the legs (side, Run 3-4) | A5 |
| f gypsy | legs, feet, hands, head | OK | band now on the brow | |
| f leather | all | OK | | |
| f mage | legs (robe skirt) | FIX | robe skirt tears into stretched strips with fanned gold trim (side, Run 1, 3, 6; Roll 2-6); bare knee skin between the hem and the boot cuff (front, Run 1-6) | A5, B2 (P7) |
| f mage | waist | FIX (known) | pouches stand out; p99.5 10.9, max 127 | B (pouches: `small_rigid` on Hips only) |
| f mage | chest | FIX (minor) | open vent at the back hem with lining showing (back, rest); hood peak sits forward like a beak (side, Run) | B |
| f mage | feet, hands, head | OK | | |
| f plate | all | OK | | |
| f tailor | chest | FIX | ragged hole across the upper back; the back half of each upper sleeve is missing, leaving only a band at the shoulder and the cuff (back, rest + Run all) | A0 (`drop_inside: 0` was lost), then B1 |
| f tailor | legs, waist, feet | OK | | |
| m alchemist | all | OK | boots wide and clunky (design); legs p99.5 8.3 is not visible | A1 watch |
| m beggar | chest | **FIX** | torn flap stretched from the shoulder to the bracer, bare right upper arm, flank hole with rib skin (front/iso, rest; limb turn 81 deg); balloon shoulder (front, Run 2-4) | B1 (P1), A1 gate on limb turn |
| m beggar | head | FIX | hood apex tall, pate visible (front, rest + Run) | B (P6 head band) |
| m beggar | feet | FIX (minor) | sole 3.4 cm above the floor | A6 |
| m beggar | legs, waist, hands | OK | | |
| m common | all | OK | legs max 154 is not visible | |
| m desert | chest | **FIX** | sleeve-hem straps hang like hammocks from the shoulders to the bracers, grey plates under the arms (front/back, rest; limb turn 76 deg). In the clips the arms are down and it reads as loose cloth | B1 (P1) |
| m desert | head | FIX (known) | keffiyeh fringe reads as a beard at the jaw (side, rest + Run) | A6 drape |
| m desert | legs, waist, feet, hands | OK | bracers slimmed | |
| m fancy | chest/legs (cape, coat tails) | FIX (known) | cape is a rigid plank standing off the back (side, rest; Run 6; Roll 3-4); legs max 267 | B2 (P7, virtual bones / sim) |
| m fancy | chest | FIX (minor) | puff shoulders big in Run | B1 |
| m fancy | waist, feet, hands, head | OK | | |
| m fancy2 | chest | **FIX (known)** | short puff sleeves droop about 20 deg, bare armpit and upper arm (front, rest); balloon puffs (front, Run 1-6); coat tail a stiff plank (side, Run 6; Roll) | B1 (P1: raw shift 0.24 clamped to 0.08), B2 |
| m fancy2 | legs, waist, feet, hands | OK | | |
| m gypsy | head | FIX (minor) | head-wrap tail is a stiff fin (side, Roll) | B2 |
| m gypsy | legs | FIX (minor) | baggy crotch webbing (side, Run 3); p99.5 8.4 | A5 (applies only if made a skirt), B3 |
| m gypsy | chest, waist, feet, hands | OK | | |
| m leather | all | OK | | |
| m mage | legs (robe skirt) | FIX | large flat web between the legs (side, Run 3-4); back panel follows the legs like trousers (back, Run); vent with lining (back, rest) | A5 (centre factor), B2 |
| m mage | chest, feet, hands, head | OK | | |
| m plate | all | OK | tabard front flap juts slightly (side); waist max 185 is not visible | |

**What the pictures say about the ranking.** Most outfits are OK. The bad ones fall into five groups:
1. **Size or coverage solved wrong, then passed on to other pieces** (female desert, female fancy2 boots). These are
   cheap to catch and cheap to fix.
2. **A rules edit lost** (tailor, chainmail backs). The cheapest to fix.
3. **Skirts as slabs or sheets** (female fancy, fancy2, gypsy, mage, blacksmith; male mage). A rule-level fix now,
   simulation later.
4. **Male sleeves turned by big angles** (fancy2, beggar, desert, fancy). This is P1, not tonight.
5. **Gypsy's arms dragging the bodice.** Weights or LBS sweep; diagnose first.

### 8.3 Re-ranked plan (after the review)
| Rank | Item | Why it moved |
|---|---|---|
| 1 | **A0** guard the rules file (and restore the lost keys) | 2 outfits are broken by a lost setting; a 10-minute fix |
| 2 | **P2 -> A1** gate, first as pure-Python checks on the existing JSON reports | each signal above matches a visible fault; it catches the next desert-type failure before anyone looks |
| 3 | **P6 (part) -> A2/A3** coverage-aware chest size and foot-sized boots | the two worst faults in the whole set |
| 4 | **P7 cheap level -> A5** skirt-rule centre factor and skirt rule on the skirts without one | 6 outfits; rule-level change, measured by the waist stretch numbers |
| 5 | **P1** pose-space limb fit (B1) | 4 male tops; a real method change, not for tonight |
| 6 | **P4 + P5** robust weights, per-clip bake (B3) | gypsy bodice, chainmail/tailor sleeves, beggar balloon shoulders |
| 7 | **P7 full** sim or virtual bones (B2) | capes, coat tails, robe skirts in motion |
| 8 | P3 SDF, P8 relax | enablers for P1/P5; no fault seen tonight needs them first |

### 8.4 (A) Tonight: about 4 hours, low risk, each step measured
Do them in this order. Re-run only the affected outfits: `auto_place` -> `fit_outfit` -> `skin_outfit` ->
`anim_test` -> `review_sheet`.

**A0. Guard `fit_rules.json` (10 min).**
- Restore `"drop_inside": 0` in `fit_rules.json` on `f_chest_tailor`, `f_chest_chainmail`, `f_chest_gypsy` and
  `f_chest_desert`. Re-check the other hand edits made since 22:00:
  - `f_gypsy.head_w` (present);
  - the mage belt `slim` and the robe skin rules;
  - the `slim` on the male keffiyeh, beret and gypsy wrap, and on the desert bracers.
- In `auto_place.py`, just before the merge at l.867, re-read the file: `RULES = json.load(open(RULES_PATH))`. Then
  `old = RULES.get(key, ...)`. One run then only rewrites its own outfit key.
- Never run two writers of `fit_rules.json` or `skin_rules.json` at once.
- Measured: after `fit_outfit.py`, `outfit_tailor_fit.json` has no `caps_dropped` on `f_chest_tailor`, and the back
  views of tailor and chainmail show no ragged hole.

**A1. `fit_gate_lite.py` (new, plain Python, no Blender, 60 min).**
- Reads, per sex and outfit:
  - `art_src/characters/<sex>/working/outfit_<o>_{split,autoplace,fit,skin}.json`;
  - `anim_<o>.json`.
- Prints PASS/WARN/FAIL per piece and exits non-zero on any FAIL.
- Thresholds (from the good/bad split in 8.1):
  - **chest depth:** `split.depth * scale` within [0.85, 1.40] x that sex's median over all outfits (f median about
    0.284, m about 0.343). FAIL outside.
  - **boot length:** `split.depth * scale` of `*_feet_*.L` >= 0.85 x the sex's median (f about 0.267, m about
    0.30). FAIL below.
  - **boot sole:** `fit.bbox[0][2]` in [-0.012, 0.025]. FAIL outside; WARN over 0.02.
  - **clip stretch:** Run_03 and Roll_Dodge `stretch_p995`:
    - chest/legs/hands/feet: WARN > 4.0, FAIL > 6.0;
    - waist and skirts: WARN > 5.0, FAIL > 8.0;
    - any `max` > 100: WARN.
  - **limb turn:** `limb_*.deg` > 30 together with `limb_*_shift_raw` > 2 x `limb_*_shift`: WARN "sleeve
    under-reached (P1)". This is a WARN only: female leather and plate turn 50 deg and look fine.
  - **size prior source:** if a feet/hands/waist `prior` differs from that outfit's chest scale by more than 15%,
    WARN and name the piece that pulled it (head).
  - **missing slot:** an outfit with no feet piece gets a WARN (an owner question, not a fail).
- Expected on today's data:
  - FAIL: f desert chest/feet, f fancy2 feet, f gypsy chest (6.6), f chainmail chest (6.3), f mage, f fancy2 and
    f desert waists.
  - WARN: m beggar sole, the male sleeve turns.
  - Everything the review called OK passes. If it does not, fix the threshold, not the outfit.

**A2. A chest that does not enclose the torso restarts its size search (`auto_place.py`, about l.444, 45 min).**
- Today the restart runs only on `cst > 0.15`. Also run it when coverage is poor:
  ```python
  CP = pts[::3]; CN = skin_normals(CP)
  cov, _ = ray_cover(T, x, frame, CP, CN)
  back = CN[:, 1] > 0.3                      # skin facing the back (+y is the back: the desert bib sat at -y)
  cov_b, _ = ray_cover(T, x, frame, CP[back], CN[back])
  if slot == "chest" and 0 not in fixed and (cst > 0.15 or cov < 0.85 or (cov_b < 0.5 and not open_back)):
  ```
  `open_back` comes from a new per-outfit rule flag (`"open_back": true`), set only on an owner-confirmed open
  back.
- Add `k_ = 1.15, 1.3, 1.6` to the restart list (the existing list starts at 1.3). Keep the existing pick: among
  the starts covering at least 0.9 x the best, the smallest gap.
- For female desert, drop the hand-set `adjust.f_chest_desert.d` (z -0.1107). It compensated for the wrong size.
  Re-run auto_place for `female desert` only.
- Measured:
  - `CHEST-PICK` scale about 0.88-0.95 (fitted depth 0.27-0.29 m);
  - A1 chest-depth PASS;
  - the back view covered;
  - chest stretch p99.5 down from 12.2 to under 4.
- If the pick still loses the back, set `scale_fix` about 0.92 for this piece (as female fancy's 1.22) and note it
  in the rule's `_scale_doc`.

**A3. Boots sized by the foot, not by the sheet median (`auto_place.py` l.372-375, 40 min).**
- In the `prior` block, for `slot == "feet"`:
  ```python
  bz = bco[:, 2]; foot = bco[(bz < J["LeftFoot"][2]) & (bco[:, 0] > 0)]       # left foot skin below the ankle
  Lf = float(np.ptp(foot[:, 1]))                                             # heel -> toe (y)
  sole = p[p[:, 2] < p[:, 2].min() + 0.12 * np.ptp(p[:, 2])]                 # bottom 12% of the boot (sheet units)
  Lb = float(np.ptp(sole[:, 1]))
  pf = (Lf + 0.02) / Lb                                                      # 1 cm toe room + 1 cm heel/thickness
  if abs(pf / prior - 1) > 0.15: print("FEET-PRIOR", name, round(prior, 4), "->", round(pf, 4)); prior = pf; x0[0] = pf
  ```
  The 15% gate keeps every boot that looks right today unchanged: only desert (0.625) and fancy2 (0.716) should
  move.
- Sole: the z offset is already fixed (`fixed = (3,)`), so the boot floats only because it is small. After the
  rescale, if A1 still reports sole > 0.02, set `adjust.<boot>.d[2] = -(sole - 0.005)`.
- For female desert, add the legs' foot wraps to the boots' `covers` (hide groups) so the bare-foot wraps under
  the boot are not drawn.
- Measured:
  - A1 boot length and sole PASS for f desert and f fancy2;
  - nothing else changes (diff the `autoplace.json` scales of the other outfits: identical);
  - side view: shin inside the shaft.

**A4. Diagnose the gypsy bodice before changing weights (`anim_test.py`, 30 min, no fit change).**
- Extend the stretch report: for the worst 200 edges of each clip (by stretch), write each edge's rest midpoint,
  its distance to the skin and the top 2 bones of its two vertices to `anim_<o>_worst.json`. Edge
  stretch is already computed there.
- Expected (my best guess, not proven): far-from-skin vertices of the puff sleeves and the stiff collar weighted to
  Arm/Shoulder sweep a big arc in LBS.
  - If the worst edges sit more than 3 cm off the skin on Arm or Shoulder weights, that confirms it. The fix is B3:
    weights by surface offset (P4), or a bake with collision (P5).
  - If they sit on the bodice front with Hand weights, the weight transfer picked the forearm under the bust.
    Then the cheap fix is to remove `Hand` and `ForeArm` from the chest `allow` list for vertices with |x| <
    0.12 m, and re-run only `skin_outfit` for f gypsy.
- Measured: f gypsy chest Run p99.5 from 6.6 to under 4, max under 40. Same check on f chainmail (6.3).

**A5. Skirt rule: centre factor, and the rule on the skirts that lack it (`skin_outfit.py` l.79-92 + `skin_rules.json`, 40 min).**
- In the `skirt` branch, after `a` and `side` are computed:
  ```python
  cw = sk.get("centre_width", 0.0)
  if cw > 0:      # front/back centre panels follow the hips: a 50/50 thigh blend there is the flat slab
      t = np.clip(np.abs(co[:, 0]) / cw, 0, 1); t = t * t * (3 - 2 * t)
      a = a * (sk.get("centre_keep", 0.35) + (1 - sk.get("centre_keep", 0.35)) * t)
  ```
- Rule values:
  - `centre_width 0.07`, `centre_keep 0.35`, `leg_max 0.55` (from 0.7) on `f_waist_{gypsy,fancy,blacksmith}`;
  - add `"skirt": {"leg_max": 0.55, "power": 1.0, "half_width": 0.16, "centre_width": 0.07, "centre_keep": 0.35}`
    to `f_waist_fancy2` and `f_waist_desert` (no rule today: max 156 and 136);
  - on `f_legs_mage` and `m_legs_mage` (robe skirts), add `centre_width 0.07` and keep their `leg_max`;
  - **A5b, if time allows:** female fancy's skirt is inside `f_legs_fancy` together with the leggings. Give it a
    `skirt_below` split: the skirt rule only for vertices more than 3 cm off the leg skin. That is a new branch,
    about 20 min; else leave it to B2.
- Measured:
  - waist/robe Run p99.5 under 5 and max under 60 on those 7 pieces;
  - side view, Run 3-4: no flat slab between the knees.
  - Expected trade-off: the thigh may show through the front panel at full stride. If it does, lower
    `centre_keep` to 0.5, not further.

**A6. Small per-piece rules (`fit_rules.json`, 15 min).**
- `f_head_beggar`: add the hood-scarf drape that worked on the male keffiyeh:
  `"drape": {"below": -0.03, "blend": 0.06, "k_r": 0.8, "k_z": 0.62}`.
- `m_head_desert`: `drape.k_z` from 0.62 to 0.45 and `k_r` from 0.8 to 0.7. The fringe still hangs under the jaw:
  pull it closer and shorter.
- `m_beggar`: `adjust.m_feet_beggar.L/R.d = [0, 0, -0.03]` (sole 3.4 cm up).
- Measured: A1 sole PASS; side views of the beggar and the keffiyeh, rest and Run 1.

**After A0-A6 (about 45 min).**
- Run `anim_test` and `review_sheet` for the touched outfits:
  - female desert, fancy2, gypsy, tailor, chainmail, fancy, blacksmith, mage;
  - male mage, desert and beggar.
- Then `fit_gate_lite.py` over all outfits. It should report no new FAIL on outfits that were OK.

### 8.5 (B) Later (method work, in order)
- **B1 = P1, pose-space limb fit.**
  - Targets: male fancy2, beggar, desert and fancy sleeves; female fancy and beggar.
  - Today's planar sheet-x ramp plus PCA turn, with the shift clamped at 0.08 (raw 0.19-0.24 on m fancy2 and
    f gypsy), cannot bring an A-pose sleeve up 50-80 deg without tearing the side panel (the beggar flank hole) or
    leaving the sleeve short (the fancy2 droop).
  - Fix: un-pose the garment by inverse LBS with weights from the A-posed body.
  - Gate: the A1 limb-turn WARN goes away, and no skin shows at the armpit.
- **B2 = P7, loose cloth.**
  - Targets: capes (m fancy), coat tails (m fancy, fancy2), robe skirts in motion (mages), head-wrap tails
    (m gypsy).
  - First the cheap level: virtual bones driven by the hips and thigh angles with a lag. Then cloth simulation per
    clip if the owner wants movement.
- **B3 = P4 + P5, weights and bake.**
  - Targets: the gypsy bodice (if A4 confirms the offset sweep), chainmail and tailor sleeve backs, beggar balloon
    shoulders.
  - Robust transfer with inpainting, offset-aware weights, then a per-clip bake with collision correction.
- **B4 = P6 rest, size bands.**
  - Hood apex (m beggar), cuffs, and the remaining `scale_fix` pieces replaced by measured ease bands.
- **B5 = P3 + P8.**
  - The SDF and the relax, as the enablers for B1/B3.
- **Owner questions.**
  - Female blacksmith and female fancy have no feet pieces (bare toes). Intended?
  - Is female gypsy's bare back by design?
  - Is the mage robe back vent wanted?
