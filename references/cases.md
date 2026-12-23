# Cases: the evidence behind the rules

The rules in this skill were measured on the rigs below. This file keeps what happened on each one: the numbers, what worked, what failed and why. It is for Claude to consult (to calibrate a value, to see a failure mode, to check in which program a rule was measured), not to narrate to the user. See `SKILL.md`, "How to talk about the rules".

Each rule in the references that rests on a case ends with `Evidence: cases.md, <ID>.` Each entry below says which reference file and section it backs.

| ID | Body and setup |
| --- | --- |
| HUM | Humanoid test rig, 65 joints with fingers, Houdini 21 |
| OCT | Octopus, 8 tentacles, Houdini 21 |
| DOG-A | Medium dog, AI-generated mesh (~10k quads); first rig in Houdini 21, rebuilt in Houdini 22, and one rig in Blender 5.2; walk and gallop blocked from AI-generated video |
| DOG-B | Dog, AI-generated mesh, Houdini 22; native Limb/Foot components with scapula; face rig (jaw, lips, eyelids, nose, tongue); walk, run, attack, digging, backward jump and tail actions |
| ROD-H | Small tree-squirrel-type rodent (head–body ~20 cm) that stands up and also walks on all fours; Houdini 22, own IK/FK per limb |
| ROD-B | The same rodent body in Blender 5.2; IK-only legs, full reverse foot on all four, walk cycle with polish |
| RAT | Rat (plantigrade paws), Houdini 22; orientation test of the paws |
| GOAT | Goat (unguligrade, cloven hoof, withers ~0.76 m), AI-generated mesh (multiview, ~10k quads), Houdini 22.0.466; native Limb/Foot; trot cycle of 12 frames at 24 fps blocked from an AI-generated video, then polished |
| RAC | Raccoon (plantigrade, 5 digits on every foot, withers 0.30 m), AI-generated mesh remeshed to ~11.7k quads, Houdini 22.0.466; native Limb/Foot; pace (walk on same-side pairs) cycle of 36 frames at 24 fps blocked from an AI-generated video, then polished; rig and animation done by autonomous sessions |
| FOX | Fox (digitigrade, withers 0.39 m), AI-generated mesh, Houdini 22.0.466; full reverse foot on all four; lateral walk cycle of 20 frames at 24 fps blocked in autonomous mode, with the user approving only the concept |
| HORSE | Horse (unguligrade, one hoof, withers 1.65 m), AI-generated mesh; trot cycle of 18 frames at 30 fps from an AI-generated video; the same horse and marks rigged twice, in Houdini 22.0.466 and in Blender 5.2 |

Numbers are as measured on those rigs: scale them to your character, and measure again.

## HUM

### Joints placed from mesh landmarks went wrong (from references/method/anatomy-and-joints.md, "Check")
- Houdini 21.0.729; humanoid test rig. Knee placed from the bend of the center line came out 9 cm too low; shoulder placed from a sphere fitted to the deltoid came out 6 cm too low and 3 cm too far out. The animator's hand marks were right.

### Forgotten tip joint tore the mesh (from references/method/deformation.md, "Tips in the capture")
- Houdini 21; a leftover tip joint at the big toe, not deleted before the capture, tore the mesh when the toe flexed.

### Shoulder with the arm raised (from references/method/deformation.md, "Ugly shoulder with the arm raised")
- Houdini 21; the bad shoulder came from the still clavicle, not from the weights. An automatic clavicle in the rig (taking about 1/3 of the elevation, as in the scapulohumeral rhythm) fixed it.

### Limb component validated (from research/quadrupeds.md, "3. What Houdini 21 offers")
- Houdini 21; the APEX Limb component (3-joint IK with twist, clavicle and IK/FK blend) was validated on this rig.

### Assembly verified in Houdini 21 (from houdini/assembly.md, header)
- Houdini 21.0.729 and 21.0.792; the H21 node chain (attribadjustarray tags, packcharacter, autorigcomponent::3.0 with limb, sceneaddcharacter, sceneanimate) and the invokegraph bench were built and tested on this rig. In 21.0.729 the Dynamic Motion HUD broke (`DynamicMotionParmManager` without the `tool` property); fixed in 21.0.792.

### Orientation wrangle names (from houdini/orientation.md, "Houdini 21")
- Houdini 21; `scripts/houdini/orient_convention.vfl` was written for this rig's joint names (`hips`, `spine1`, `L_hip`, `L_index1`…), so it must be adapted for any other naming.

### Leg near full reach at rest (from houdini/animation.md, "Pose pitfalls")
- Houdini 21; the leg in the rest pose measured 0.846 m against a 0.849 m chain length, so the IK had almost no room before locking straight. The thumb opposition turned out to be the local +Y of the first thumb joint.

### Forgotten tip joint (from houdini/deformation.md, "Tips in the capture")
- Houdini 21; an old `toe_end` tip joint was left in the skeleton and went into the capture.

### Prop grabbed by the hand (from examples/houdini/grab_constraint.py, header)
- Houdini 21; a ball picked up by the right wrist at frame 15. Offset constraint built through apex.constraintutils (the animate state's path), with static_driver_xform = the wrist evaluated at the grab frame and static_driven_xform = the ball at rest; Control_blend keyed 0 until frame 14 and 1 from frame 15. The ball did not move on the grab frame and rode with the hand afterwards.

## OCT

### Polish curve (from references/method/polish.md, "Curve")
- Program not recorded (an earlier version of the method); octopus hug: flat tangents on every key made the motion stop at each pose (rejected); a lag that reset at each key made the tentacle tips rush. With DOG-A, origin of the constant per-segment lag rule and of the move away from the C2-with-contact-limit curve.

### Long chains per tentacle (from references/method/creatures.md, "Skeleton")
- Houdini 21; 8 arms of 13 joints each, each segment 7% shorter than the previous one so the tip has resolution to curl.

### Curve per limb (from references/method/creatures.md, "Curve per limb")
- Houdini 21; 7 controls per arm curve could not curl the arm tips; FK was added for that.

### Contact with a sphere (from references/method/creatures.md, "Contact of a limb with a surface")
- Houdini 21; arms wrapped on a sphere with curvature w/ρ, ρ = R + ventral thickness. The thickness measured at rest overestimated; calibrated in a closed loop with a smooth correction along the arm (a joint-by-joint correction oscillated).

### Overlapping parts (from references/method/anatomy-and-joints.md, "Overlapping parts")
- Houdini 21; back arms under the mantle: the top of each slice belonged to the mantle and the joints came out 6 cm high.

### Proxy needed (from references/method/deformation.md, "Proxy to animate, full mesh for the result")
- Houdini 21; the mesh had about 319 thousand points and needed a light proxy to animate, with the full mesh deformed for the result.

### Spline component and `{segment}` naming (from research/quadrupeds.md, "3. What Houdini 21 offers"; research/non-humanoids.md, "2. Long chains")
- Houdini 21; the APEX Spline component worked for the tentacles (validated long chain, with a spline/FK switch).
- `{segment}` typed in the Spline's Name field came out as a literal `_segment_`, although the Spine 2.0 doc says it is replaced by the segment name. Possibly a difference between the Name field and the Driver tab fields; unresolved.

### Spline/FK switch template (from houdini/controls-and-switch.md, "IK/FK switch step by step")
- Houdini 21; `examples/houdini/spline_fk_switch_sop.py` was made for this rig's tentacles (spline per limb with FK and switch).

### Port lookup speed (from houdini/assembly.md, "Editing the rig graph in a Python SOP")
- Houdini 21; on this 8-limb rig, sweeping `allPorts()` took 75 s; looking up ports per node with `getInputPorts` / `getOutputPorts` took 0.1 s.

### Units of setKeyAccel (from houdini/animation.md, "Key API")
- Houdini 21; the handle length units of `setKeyAccel` (seconds, value) were found by measuring the written curves against the planned Hermite curve on the octopus animation. The manual does not state them.

### Proxy and full mesh (from houdini/deformation.md, "Proxy to animate, full mesh for the result")
- Houdini 21; proxy made with `polyreduce` to about 4% (12.7k points). Biharmonic capture took about 15 s on the full mesh and 6 s on the proxy. The full mesh was deformed by a `bonedeform` SOP outside the rig.

### Spline with FK switch (from houdini/creatures.md, "FK together with the curve")
- Houdini 21.0.792; 7 spline controls per tentacle. Through `invokegraph`: rest pose in both modes 0.07 mm; exclusivity 0 mm; spline → FK 0.004 mm; FK → spline from a rotation-only pose up to 5.8 mm. The click in the Animate state was not tested. The octopus was not rebuilt in Houdini 22.

### Per-arm spline/FK switch (from examples/houdini/spline_fk_switch_sop.py, header)
- Houdini 21; 8 arms, each with 12 joints plus an end joint and 7 spline controls (two cubic Bezier segments). FK chain with t and r promoted so the switch can match the spline's segment lengths exactly; middle spline controls fitted to the FK joints by least squares on the rest arc length. This switch was later the base of the dog's tail switch (DOG-A).

## DOG-A

One dog, three Houdini rigs and one in Blender: two in Houdini 21.0.792 (the second rebuilt after lowering the body), one rebuilt from scratch in Houdini 22.0.466, and one in Blender 5.2. Each block says which.

### Rest pose with all controls at zero (from SKILL.md, "Rig ready")
- Houdini 22.0.466 rebuild: difference to the rest skeleton ≤ 0.03 mm on every joint except the IK with the Foot, which left 1.2 mm at the hock (0.0022·H for this 0.55 m dog). The Houdini 21 rigs left 1.3 mm with the Reverse Foot.

### Blocking polish: keys on every frame (from references/method/polish.md, "Keys")
- Houdini 22; walk and gallop from AI-generated video. The first polish keyed the paws and the ball roll on every frame, with tertiary keys sampled from the curve. Judged "too many keyframes" once a sparser approach (one breakdown per interval) was approved on DOG-B. The rule now keeps tertiary keys only on the support extremity during stance.

### Curve and tangents (from references/method/polish.md, "Curve")
- Program not recorded; an earlier curve method used C2 per channel with the Fritsch–Carlson limit only at contact poses; later replaced by a monotonic cyclic cubic on all keys.
- Flat tangents on every key made the motion stop at each pose: rejected.
- A lag that went back to zero at each key forced the tip to rush (speed up and brake); a constant lag per segment fixed it.
- Retiming the whole cycle with sparse keys looked worse than spreading the contact poses in time: rejected.

### Polish check (from references/method/polish.md, "Check")
- Too much acceleration and deceleration from a certain frame on was rejected; it only showed in the speed/acceleration curve, not in the poses. Tertiary keys were missing on the support extremity.
- Small reversals of 2–6° near the contact created jolts: rejected.

### Skeleton by eye (from references/method/quadrupeds.md, "Skeleton")
- Houdini 22; without a rig guide, joints placed by eye put the shoulder and knee too high; canine conformation (scapula ≈ humerus, scapula ~45°, shoulder 90–120°, femur ≈ tibia, vertical metatarsus) was used to check.

### Hanging-tail orientation (from references/method/quadrupeds.md, "Orientation"; references/method/orientation.md, "Joint with several children")
- Blender 5.2.2; a nearly vertical hanging tail made `aim × ventral` degenerate; fixed with the world lateral axis projected onto the bone's plane. The orientation convention was measured on this rig in Blender.

### Plane per trio (from references/method/orientation.md, "Plane per trio")
- One plane for the whole leg left the knee bend ~8° off (dot 0.990); the FK→IK switch came out 1–2 mm and 2–3° twisted at hip/shoulder. One plane per trio gave 1.000.

### Capture (from references/method/quadrupeds.md, "Capture")
- Houdini; AI-generated mesh, about 10k quads, captured directly without a proxy. Without leaf tips in the capture, the jaw pulled the muzzle.

### Straight leg in the rest pose (from references/method/quadrupeds.md, "Straight leg in the rest pose: pose and rebuild the rig")
- AI-generated mesh came with a bend ratio of 1.06–1.11 (nearly straight); the animator chose a 3.5 cm drop.
- On the built rig, lowering the body by 5 cm gave ratio 1.25 front, 1.24 hind (only knee and elbow change); with 5 cm the body could rise 7 cm (before, rising 4 cm lifted a paw 12.6 mm off the ground). The animator preferred 3.5 cm: ratio 1.20/1.19, elbow 114°, knee 106°, body rises 6 cm. Low and hi meshes stayed within 6 mm of each other (median 0, p99 3.5 mm; at rest 3 mm). Rig rebuilt on another object from the exported low, hi and skeleton.

### Walk from generative video (from references/method/quadrupeds.md, "Walk from generative video")
- Houdini 21.0.792, both rigs of that version (the second redid the blocking on the same video). AI-generated walk in place, camera following; profile camera 85 mm, 16:9.
- The video generator cropped 6 px (x) and 4 px (y) from 1920×1080 before reducing to 854×480.
- Period from frame difference in the leg region: 30 frames.
- The hind leg was assumed at 1/4 cycle from the front; the 1st harmonic of the front-hind difference gave 1.2 frames in 30 (almost a pace), which produced a trunk moving as a block.
- In the air, carpus→paw angle from the video ~45°; trying 80° raised the elbow.
- Locked straight front leg (elbow 180°, carpus reversed, 117°) rejected; turning the ball roll 22.5° gave elbow 146°, carpus 156°. Reach trigger lowered from 99.5% to 98.5%.
- Feet within 2.2 mm of target in all 8 poses.

### Walk polish without jerks (from references/method/quadrupeds.md, "Walk polish without jerks")
- Rounding pose times to whole frames gave 4-4-3-4 on one side and 4-3-4-4 on the other; the side with 4 locked the leg. Keys on every frame were later replaced by tertiary keys only in stance.

### Run (gallop) from generative video (from references/method/quadrupeds.md, "Run (gallop) from generative video")
- Houdini 21.0.792; AI-generated video; not reviewed by the animator.
- Frame-difference minima at 11, 23 and 34 = 3 strides (11.33 frames); on the rig, 12 frames, 6 key poses every 2 frames.
- Fitting the body control together with chest and pelvis height was almost singular; the solver ran off to meters.
- Free fit asked for 114 mm/frame and put the hind leg at 100% reach; used 88 mm/frame (stride 1.06 m) and lowered the pelvis at the hind landings.
- Front pole keyed per key flipped the IK plane in swing: the elbow jumped 7 cm sideways in 1/4 frame, mesh twisted like a candy wrapper. A single pole with the elbow behind kept deviation ≤ 5 mm.

### Body sway, earlier walk versions (from references/method/quadrupeds.md, "Body sway in the walk")
- First walk: pelvis and chest in the same phase looked strange. Second, research-based version: pelvis axial pitch larger than rotation, chest almost still and delayed, etc. (rules kept in the main text).

### Tail curve/FK switch (from references/method/creatures.md, "Tail: curve with curve/FK switch")
- Houdini 22; linear FK → curve error: 21 mm with 4 controls, 12 mm with 7. With 7 controls the optimum was 0.7 mm but 20–80 mm away from the linear estimate.
- Levenberg-Marquardt switch, real click with 7 controls: curve → FK 0.000 mm; FK → curve ≤ 1.5 mm (sway, raise, strong S, 3-axis curl, between the legs); ~0.75 s; each mode ignores the other (0 mm).
- The animator found 7 controls too many, and the tail stretched when pulling the tip. Final: order-3 curve with 3 controls (base, middle, tip), no stretch. Following the blend of rotations made the middle flip 180° with 0.2° of pelvis roll and jump 9.5 cm. Fixed length loses ≤ 0.5%; pulling the tip drags `tail4` by 40–60% of the tip's motion.
- FK → curve by number of controls (real click): 3: 2.9–12.7 mm (simple curve 0.4 mm); 4: 1.6–8.5 mm; 7: ≤ 1.5 mm.
- Loose curve root: raised tail left `tail1` still, the first segment 23–25° to another side, base flattened and twisted (seen by the animator). Root aiming at the curve fixed it.

### No proxy needed (from references/method/deformation.md, "Proxy to animate, full mesh for the result")
- ~10 thousand points: the rig stayed fast enough without a proxy.

### Region cleanup (from references/method/deformation.md, "Clean and limit the weight per region")
- What helped: a ramp that zeroes the bones of one side as they cross the midline; ear weighted only to its own bones and the head; tongue and the inside of the jaw only on the jaw; upper muzzle with no jaw weight.
- Blender 5.2.2; the cleanup took the side leak from 446 to 0 vertices with more than 5% weight from the other side, and the ear error from 12.9 to 4.9 mm, but left 335 vertices with zero weight sum (fixed afterwards by filling from neighbors before normalizing).
- The generated mesh was not symmetric; the midline ramps avoided weights crossing sides, where mirroring by neighbor would have needed care.

### Hard mask seam at the tail (from references/method/deformation.md, "Hard mask creates a seam")
- A hard tail mask left a membrane at the buttock (one side still, the other moving).

### Tail root moved to the center of the thickness (from references/method/deformation.md, "Tail root at the center of the thickness")
- Blender 5.2.2; thickness where the tail separates ~4.5 cm; the root moved down 1.6 cm from the top skin; the membrane disappeared with the same weights.

### Tip joints in the capture (from references/method/deformation.md, "Tips in the capture")
- Houdini 21; without the tip joints in the capture, head and jaw became one-point handles and the jaw pulled the muzzle. Tips kept in.

### Constant pole in the gallop (from references/method/ik-fk-controls.md, "Pole and reach")
- A different pole per key in the gallop cycle turned the IK plane during the swing and twisted the mesh. Fixed with a constant pole across the cycle.

### Native leg chain tested (from research/quadrupeds.md, status line)
- Houdini; the chain Multi IK → Reverse Foot → IK/FK Blend, plus Spine and Neck Head, was tested on this dog and moved to the method file.

### First rig: controls and switch recipe in Houdini 21 (from houdini/controls-and-switch.md, "Applying to a scene (recipe)")
- Houdini 21.0.792; first rig of this dog, with the own switch on top of the IK/FK Blend. The full recipe was tested end to end on a backup of the scene from before the switch: same result as the main scene.
- Controls connected to input 0 of `sceneaddcharacter` (the scene) instead of input 1: Animate drew the shapes at rest and only the gizmo moved.

### Control sizes without the size formula (from houdini/controls-and-switch.md, "Controls step by step", step 4)
- Houdini 21.0.792; scale 0.05 made the IK paw control 6 mm wide, and the IK/FK Blend crosses at scale 1 came out 25 cm wide. Gear of 3 cm = `buildScale(0.115)`.

### Paw outside the blend and the switch targets (from houdini/controls-and-switch.md, "IK/FK switch step by step")
- Houdini 21.0.792; the paw got `r` only from the reverse foot lookat, even in FK, so it had to get its own `<ball>_fk`.
- Using the evaluated rest pose instead of the product of restlocals removed an IK rest error of 1.3 mm at the hock.
- C (lookat paw rotation vs BallRot rotation) matched to 0.000° up to 40° of rotation.
- Real click result: IK→FK 0.000 mm, FK→IK 0.009 mm and ≤ 0.04°.
- The script imitation of the callback, with the automatic clavicle on, failed (163° off) because it resolved t/r from parent to child outside the state.
- On a spine joint with scale (the spline stretches), the trace formula gave 3.8° for equal matrices.

### Rebuild in Houdini 22: chain and native components (from houdini/workflow.md, header and "Chain that worked")
- Houdini 22.0.466; rebuilt from scratch, 49 joints, chain Root → Spine → Neck → Limb (front, scapula as clavicle) → Limb (hind) → Foot (front) → Foot (hind). `jointcapturebiharmonic` on the low and the hi mesh took 9.5 s for both.
- Rest error with the Foot: 1.2 mm at the hock, against 1.3 mm with the Reverse Foot of the Houdini 21 rigs. (An earlier note said 0.8 mm; no measurement record of it was found.)
- Template scripts for this rebuild (full build, orient setup, foot pivot fit, bench, real-click switch test, pose preview through a temporary bonedeform, configure controls for 22) were not included in the public skill except the bench and the real-click test.

### Limb automatic clavicle and leveltip (from houdini/ik-fk-limbs.md, "Native Limb and Foot")
- Houdini 22.0.466; with the default `clavicleamount` 0.4 and the scapula in place, moving the IK paw 8 cm forward threw the shoulder 11 cm inward and 14.5 cm back, and `Root_ik` moved with the paw. `clavicleamount=0` fixed it (shoulder 0.00 mm with the paw 8 cm forward).
- Without `leveltip=1` on the Limb, moving the IK target 5 cm in y gave −14, 22, 42 mm at the ankle, and L/R were 126 mm off from mirroring.
- `toeoffset` y = −0.008 put 7 mm at the tip of the hind toe at rest.

### Measured result of Limb + Foot (from houdini/ik-fk-limbs.md, "Measured result")
- Houdini 22.0.466. Rest pose: 1.2 mm at the hock (IK of Limb + Foot); Root/Spine/Neck/Limb ≤ 0.03 mm.
- Paws still with the COG ±4 cm in y and 5 cm in z: ≤ 0.02 mm. IK target 5 cm in y (`leveltip=1`): carpus/hock moved 5.0 cm in y. Shoulder with the IK paw 8 cm forward (`clavicleamount=0`): 0.00 mm. L/R symmetry: 0.9 mm. Fitted Foot pivots: 0.00 mm from the measured footprint.
- Native switch only, real click, FK→IK with knee and paw rotated: leg 0.6–1.5 mm and 1.8–3.3°; paw 6–10 mm, 9–13°.
- Native switch + `paw_switch_sop_h22.py` + plane per trio, real click, 4 legs, IK→FK and rotated FK→IK: leg and paw ≤ 0.02 mm, ≤ 0.01°.

### Quadruped switch fixes (from houdini/ik-fk-limbs.md, "Quadruped IK/FK switch in 22")
- Houdini 22.0.466; C was 105–140° away from identity on this dog.
- The native `<joint>_ikproxy` used the bind rest pose, so the 1.2 mm IK rest error added up at each switch; one round trip already gave 1.2 mm.
- Debugging: every control reached its target after the click and the paw was still wrong, so the error was in the map, not in the controls.

### Joint table split bug (from houdini/anatomy-and-joints.md, "Joint table")
- Houdini 22.0.466; this rig's skeleton-table wrangle had the VEX `split()` defect (consecutive separators merged, `root` dropped). Fixed later on DOG-B.

### Rig summary (from houdini/quadrupeds.md, header)
- Houdini 21.0.792; AI-generated mesh, about 10k quads, 48 joints. Skeleton, orientation by wrangle, Multi IK + Reverse Foot, `invokegraph` test bench, walk and run, all without the Animate mode.

### Control directions on the H21 rig (from houdini/quadrupeds.md, "Roles and controls")
- `C_cog_ctrl` `t.y` negative goes up. Pelvis and chest controls use the joint axes (Y toward the belly), `t.y` negative goes up. Head `r.z` raises the muzzle. `Ankle_ik r.x` positive bends the paw back. Jacobian of the `Ankle_ik` `t`: front ≈ world axes, hind rotated about 11° in Y. `Ball_ctrl r.x` positive brings the carpus forward. Toe control named `Toe_ctrl` plus `TiltA/B_ctrl`.

### Capture time (from houdini/quadrupeds.md, "Capture")
- `kinefx::jointcapturebiharmonic` on the 10k-quad mesh: 3.6 s, no point left without weight.

### Reverse Foot offsets (from houdini/quadrupeds.md, "Assembly")
- `toeoffset.x` moved about 0.93 m per unit (scale not 1). Offsets were solved by a fixed-point script.
- Not verified on this rig: toes moving together, swivel at heel and toe tip, one-sided limit on the edges.

### Bench results (from houdini/quadrupeds.md, "Test bench")
- Rest pose, IK only (up to the Multi IK): 0.04 mm. With the Reverse Foot: 1.3 mm at the hock and the knee, unchanged by dampen, resist straight, twist or threshold. Paws while moving the COG: ≤ 0.02 mm. COG raised 4 cm: the planted paw slid 12.6 mm. Crouch, knee forward and elbow back behaved correctly. L and R with the same value gave mirrored poses. FK (`_ikfk_x=1`) matched IK.

### Straight leg at rest (from houdini/quadrupeds.md, "Straight leg in the rest pose: pose and rebuild the rig")
- The generated mesh had straight legs. Fix: low mesh (`Base.shp`), high mesh with its own capture and a `bonedeform` driven by the posed `Base.skel`, skeleton exported in the new pose; the whole rig was rebuilt by script in about 4 s.

### Walk from generative video (from houdini/quadrupeds.md, "Walk from generative video")
- Houdini 21; blocking from an AI-generated video, using scripts for the cycle period, a zoom grid and a comparison sheet. Pole found by search on `<seg>Polevec_ik_t`: `(0, -0.575, 0.135)`. Ground at y=0. The second blocking and the polish of this walk were done in the Blender rig.

### Run from generative video (from houdini/quadrupeds.md, "Run (gallop) from generative video")
- Houdini 21.0.792; one pole value per side for the whole run: L `[0,-0.4,0]`, R `[0,-0.6,-0.6]`.

### Tail spline with curve/FK switch (from houdini/creatures.md, "Tail: curve with curve/FK switch")
- Houdini 22.0.466; `spline::2.0` tail, rest pose ≤ 0.04 mm. The default `pinroot=1` flattened and twisted the tail base in the Animate state; `pinroot=0` fixed it.

### Open issue (from houdini/quadrupeds.md, "Known open issues")
- Scapula by FK only, no slide.

### Automatic weights through the MCP (from blender/deformation.md, "Automatic weights")
- Blender 5.2.2; `parent_set(type='ARMATURE_AUTO')` in a `temp_override`; mesh of 23.6k vertices, one island (the generated mesh coming from Houdini was already merged): 0.7 s, no vertex left without weight.

### Bone heat leakage (from blender/deformation.md, "Automatic weights")
- Blender 5.2.2; 1305 vertices on the L side with more than 5% of R bones (R thigh pulling the L belly); ears spread over the skull; tail pulling the thigh (up to 80%) and the other way round; tongue with 34% head. Cleaned by measuring per mesh part (each leg, ears, tail, jaw, tongue).

### Weight cleanup by region (from blender/deformation.md, "Clean and limit the weight per region")
- Blender 5.2.2; cleanup done in numpy outside Blender and loaded back into the vertex groups by script. Side ramp reaching zero at x > +1.5 cm; outside influence on the ear fading within 1.5 cm; upper muzzle without `jaw`; tongue and inner jaw 100% `jaw`; 3-pass Laplacian smoothing with the masks re-applied, cut below 0.5%. Symmetry between vertex and mirror: median 2 mm, max 20 mm; with the masks, 0 vertices crossing.

### Tail seam (from blender/deformation.md, "Hard mask creates a seam")
- Blender 5.2.2; ramp by distance on `tail.001`/`tail.002` up to 2 cm; perineum skin following `tail.001` up to 50% within 4 cm.

### Deformation review setup (from blender/deformation.md, "Where it is needed and how to measure")
- Blender 5.2.2; Solid light gray, cavity on, no X-ray; view rotations (70°, 0, 45°) and (70°, 0, 135°); test poses by script with Euler from the axis table.

### Orientation by `align_roll` (from blender/orientation.md, "Apply")
- Blender 5.2.2 LTS; 38-bone skeleton; `align_roll` left X aligned on 38 of 38 bones (worst dot product 1.000000).

### Symmetrize mirror (from blender/orientation.md, "Mirror"; blender/limits-and-twist.md, "R side of the table")
- Blender 5.2.2; Symmetrize gave exactly `X_R = −M·X_L` (dot product 1.000000 on the 11 R bones). L (rx, ry, rz) and R (rx, −ry, −rz): mirrored positions to 0.0001 mm (forearm, arm, scapula, paw, thigh, shin, metatarsus, ear). Same values on all three axes: error of 10–257 mm.

### Quadruped axis table (from blender/orientation.md, "Quadruped")
- Blender 5.2.2; every direction in the table measured with +20° per chain. Only elbow and knee flex with +X.

### Skeleton axes image (from blender/anatomy-and-joints.md, "Skeleton image")
- Blender 5.2.2; Blender's axis arrows were small and black; an own PIL diagram (X red, Z blue at the middle of each bone, from `bone.matrix_local`) read better.

### Own quadruped build (from blender/ik-fk-controls.md, "Verified quadruped build")
- Blender 5.2.2; scripts: one to build all controls (idempotent), one for the rig UI (snap + panel), one to solve pole angles and install the panel, one measured IK/FK test.
- The bones that already had weights stayed as the deformation layer, without the `DEF-` prefix; 2-bone IK to carpus/hock with a simple reverse foot (`IK-paw`, `IK-ball`, `MCH-foot_aim`, `MCH-toe_aim`).
- pole_angle −90° exact on all four legs (5° search, 0.1° refinement; knee at 0.001 mm from rest).
- Reach: Limit Distance radius = (A + B) × 0.999; pulling the paw to 45 cm, the carpus/hock stopped at 355.6 / 369.1 mm; toes stayed on the metapodial with no gap.
- Snap measured on the deformation bones: IK→FK ≤ 0.0035 mm, 0.000°; FK→IK ≤ 0.0022 mm with poses 100–144 mm from rest, FK rotated on all three axes; round trip at rest 0.0012 mm; switch key with Shift (frame−1 old mode, current frame new mode): 0.003 mm jump.
- 28 visibility drivers on `bone.hide` (armature) were created first; they did not hide in Pose Mode and were removed; the pose-bone drivers alone worked (in IK the FK hides and vice versa).

### Audit of the finished rig (from blender/good-practices.md, "Audit of a finished rig")
- Blender 5.2.2; matched: objects without transform, mesh child of the armature, one Armature modifier; one `root` on the ground aiming +Y; no deform bone under MCH/FK/IK; 37 deform bones, all with weights; no orphan vertex group; weights normalized (1.000); limbs copy from FK and MCH-IK by Copy Transforms World→World; roll bend in X, behavior mirror, pole angle −90° on all four, pre-bend elbow 125°, knee 114°; all controls visible with shapes, widgets in a hidden collection, bone collections by function, every L/R paired; 72 drivers, all simple expressions; 0 invalid constraints.
- Diverged: no `DEF-` prefix, and spine/neck/head/tail/scapula/ears are deform and control at once (keys on the DEF bones); 28 `bone.hide` drivers (later removed, and the build script stopped creating them); Euler XYZ on all 98 bones, including free-rotation ones (IK paw, pelvis/COG, head); no B-Bones on spine and tail; no separate torso/hip/chest control (pelvis as COG), no IK parent switch, no FK follow, no bake of the snap; up to 7 influences per vertex (3126 vertices with more than 4); Preserve Volume off (linear), inherited from the Houdini choice, untested on this dog; script auto-run off, so the rig panel only appears on reopening if the file is trusted.

### Tail in FK (from blender/creatures.md, "Tail: curve with curve/FK switch"; blender/quadrupeds.md, "Tail animated in FK")
- Blender 5.2.2; tail is plain FK on the deformation bones themselves, no curve and no B-Bones; +X curls it toward the belly.

### Walk from AI-generated video (from blender/quadrupeds.md, "Walk from generative video")
- Blender 5.2.2; same AI-generated walk video as the Houdini walk; camera from the Houdini render frame. Scripts: camera setup, walk blocking, frame rendering, blocking-versus-video comparison.
- Roll on the `IK-ball` of −20° and −45°, scapula −7.5°; maximum reach ratio 98% afterwards.
- `ortho_scale` ≥ 1.4 for the front and back review cameras to fit the dog in 16:9.
- Review: "video + rig outline | rig" sheet per key pose and side-by-side mp4 at normal and half speed worked; Workbench with texture was fast for 30 frames.
- Blocking keys written on every control and set to CONSTANT; `action.fcurves` missing in 5.2, F-Curves read through the channelbag; subframe `frame_set` worked.

### Walk polish (from blender/quadrupeds.md, "Walk polish without jerks"; blender/animation.md, "Blocking polish: breakdowns and spline")
- Blender 5.2.2; new action generated from the blocking; scapula reach pass; check every 1/4 frame with a speed and acceleration plot.
- Poses rounded to frames 1, 5, 9, 12, 16, 20, 23, 27 (the side with 4 frames locked the leg at 99.8%, knee acceleration peak 283 mm/frame²); stance at 19.83 mm/frame, stance keys moved ≤ 11.5 mm; without the lift-off, toes −23 mm into the ground (same as in Houdini) and bend from 0 → 40° in 1.5 frames; elbow brought back to ≥ 26 mm of bend on landing; result: pelvis 3, carpus 54, hock 73, knee 108 mm/frame², toes 0.0 mm.
- Paws and `IK-ball` keyed on every frame (older rule, later replaced).

### Body sway in the walk (from blender/quadrupeds.md, "Body sway in the walk")
- Blender 5.2.2, two passes; `spine` rotated and half undone on each lumbar vertebra. First pass (v02), **rejected** ("strange that clavicle and pelvis go together"), with the amplitudes approved on the first rig in Houdini: hip turn 7°, tilt 3°, shift 8 mm; chest turn 5°, tilt 3°, same phase, neck undoing 80%; scapula 0.225 × (leg angle − mean); tail sideways 10° → 4° with 0.06-cycle delay per bone.
- Second pass (v03), **approved**, and the polish made from it too: pelvis tilt 4°, turn 2°, shift 6 mm; chest turn and tilt 1.5°, 1/8 of the cycle after the pelvis; scapula unchanged (about ±4.5°); tail sideways 10° → 4° against the rump, and up and down 4° → 2° twice per cycle. In the reference the front paw came only 1.2 frames in 30 after the hind paw of the same side (almost a pace). With the chest still, the front leg in the air was almost straight at two keys: scapula 3° back there.

### Control sizes (from examples/houdini/configure_controls_sop.py, comments)
- Houdini 21, apex::configurecontrols. Root ring circle_wires at s=7.2, about 90 cm, flat under the dog. IK paw torus scaled to a ring of about 9 x 12 cm on the ground. Switch gear (cogwheel) at scale 0.115, about 3 cm, sized against the paw.

### IK rest error and the FK -> IK targets (from examples/houdini/ikfk_switch_sop.py, header; examples/houdini/paw_switch_sop_h22.py, comment)
- Houdini 21, IK/FK Blend with reverse foot: at rest the IK left about 1.3 mm of error at the hock. Tying the FK -> IK targets to the FK chain in the relation of the IK's evaluated rest (not the product of the restlocals) made the IK hook land on the FK hock and removed that error from the switch.
- Houdini 22, native Limb + Foot: the native ikproxy uses the bind rest, and the IK rest error (about 1.2 mm at the hock) added up on every round-trip switch. Same fix: targets in the evaluated-rest relation.

### Paw jump on the native switch (from examples/houdini/paw_switch_sop_h22.py, header)
- Houdini 22, native Limb + Foot switch. Before the paw fix, FK -> IK with the paw turned made the toe tips jump 6 to 10 mm. Cause: the native map sends BallRot_ctrl to a rigid proxy of the FK paw, but the IK paw comes from a lookat that does not turn as a rigid body with BallRot (paw turn = C^T . BallRot turn . C). Reading each control's xform after the click against its target showed every leg control arriving and only the paw missing: the error was in the map.

### Switch test without Animate (from examples/houdini/ikfk_switch_check.py, __main__)
- Houdini 21. Blend 0 of the new switch rig compared with the old IK/FK rig on walk frames 1, 11, 21 and run frames 1, 6, 9; IK -> FK and FK -> IK on run frame 6 and walk frame 21, plus FK poses with extra knee bend (+15, -10 degrees) and paw side, twist and bend (15 to 30 degrees); rest pose IK -> FK and IK -> FK -> IK.

### Tail spline/FK switch (from examples/houdini/tail_switch_sop_h22.py, header)
- Houdini 22; tail of 7 joints plus tail_end on a Spline component, FK chain tied to the pelvis. Adapted from the per-arm switch of OCT. The linear least-squares targets are only an approximation for FK -> spline, so the toggle callback (examples/houdini/tail_switch_callback_h22.py) refines the middle CVs by Levenberg-Marquardt on the rig graph until the tail joints land on the FK pose.

## DOG-B

### Two controls on the scapula (from SKILL.md, rule 8 "One part, one control")
- Houdini 22: the control created on the previous joint and the scapula's own control both moved the scapula, with conflicting rotations. The fix was one control per part. The first wording of the rule ("clavicle and hind-leg root in a world-aligned sphere") described the symptom, not the rule.
### Tail in FK (from SKILL.md, rule 8)
- Houdini 22: the tail was animated in FK through walk, run and other actions; FK gave direct control of each segment and was kept as the default.

### Tail mode (from references/method/blocking.md, "IK or FK: decide per part, in each animation")
- Houdini 22; a 3-control spline tail did not produce the wave or the lag from base to tip. Default switched to FK for the tail; another mode only if the action needs the tail to touch, wrap or hold.

### Key count (from references/method/blocking-special-cases.md, "How many keys: the practice")
- Houdini 22; a run blocking with 22 keys per channel (curve sampled on every frame) was rejected as not being blocking.

### Reference physics (from references/method/blocking-special-cases.md, "Physics of the reference: how to measure and retime")
- Houdini 22; the AI-generated jump/run video came out in slow motion; checked against the real animal's stride frequency for its mass, then retimed (see method/quadrupeds.md).

### Self-review of closed angles (from references/method/blocking-special-cases.md, "Self-review of a suspicious angle")
- Houdini 22; paws in digging, backward jump and bow poses at extreme and closed angles looked like a broken rig. This led to the four-question self-review instead of a fixed angle limit.

### Hard pose method (from references/method/blocking-special-cases.md, "Hard pose: zero, find the extreme and derive")
- Houdini 22; backward jump: a part did not reach the pose after corrections. Zeroing the part's controls, measuring each axis from zero (30° turns), building the extreme on one axis spread among joints, showing 3–4 variations and deriving the neighbors as fractions of the path solved it.

### Polish keys (from references/method/polish.md, "Keys")
- Houdini 22; run cycle of 22 frames: one breakdown per interval, 17 keys per channel, approved. A key on every frame in an ordinary cycle was judged "too many keyframes".

### Leg return spacing (from references/method/polish.md, "Physics after the curve, checked every 1/4 or 1/2 frame")
- Houdini 22; a sudden leg return fixed by a time map (cosine target on the thigh angle, inverted on the old curve, only paw controls resampled): from 27 to 14°/frame.

### Toe rotation speed (from references/method/polish.md, "Check")
- Houdini 22; quadruped toe: releasing the dorsiflexion at 30% with a plain sine gave 21°/frame and looked like a pop; 45% with sine^1.5 gave 12–15°/frame and looked natural.

### Locomotion values (from references/method/quadrupeds.md, "Locomotion for animating")
- Walk: diagonality 31, duty factor 0.62, 35 frames at 24 fps, later 44 frames at 30 fps (+0.6% to keep whole frames). Blocking: 8 key poses, paws through IK with the target on the ball.

### Assembly (from references/method/quadrupeds.md, "Assembly")
- Houdini 22, native components; controls at the same point were hidden (spine end on the chest, main head on the head). Spine stretch was created off by default and had to be turned on.

### Straight leg and leg joints (from references/method/quadrupeds.md, "Straight leg in the rest pose: pose and rebuild the rig")
- AI-generated mesh with ratio about 1.06–1.11; the animator chose a 3.5 cm drop, done before the animation rig in the model-fix rig (two-bone IK, ARAP on joint skin).
- Moving the elbow from the olecranon to the forearm axis lowered the ratio from 1.12–1.15 to 1.06–1.10; with the body 4 cm up, a paw dragged 22 mm.

### Tail in FK (from references/method/quadrupeds.md, "Tail animated in FK")
- The animator asked for FK for more fluid motion in the run and asked to always use FK for the tail; later relaxed to default FK, decided per animation.
- From video to FK (jump): error ≤ 3 mm, skin p99 11–22%; through the curve instead, 57%, with the base rotating 60° sideways. Curve → FK copy ≤ 1.8 mm.
- Side sway in the transverse gallop: tip from −46 to +48 mm.
- The animator asked for a more circular tail motion and noted the top view did not show a circle; asked to spread the points on the circle. Upright ↔ lying already moves the tip ~21 cm forward and back. Circle center −16 cm, radius 10.5 cm (forward at the upright key); result < 1 mm error, height ≤ 1.1 cm, base skin unchanged.
- Curve with a free base stretched the skin 43–77%.

### Toes MCP/PIP (from references/method/quadrupeds.md, "Toes in stance and swing: MCP and PIP")
- Walk; the animator noted the paws needed toe rotation adjustment. Without keys on the toes, during the push the paw rotated around the contact and the claw sank 15 mm. MCP dorsiflexion reached −34° front, −42° hind. A 30% plain-sine release gave 21°/frame (snap); 45% with sine^1.5 gave 12–15°/frame.

### Ball roll unused (from references/method/quadrupeds.md, "Segment above the toes: ball roll and angle from the 3/4 video")
- Attack animation: paws looked half-curled; the inverted-foot control existed but was at zero on every key.

### Paw without a Z (from references/method/quadrupeds.md, "Paw without a Z")
- Digging and backward jump: the animator asked to avoid sharp Z angles in the paws. Rest pose angles forearm → metacarpus → toes: 81° → 53° → 29°. The digging put toes +8° (a small Z); interpolation created a Z in 8 frames of the backward jump.

### Body sway in the walk (from references/method/quadrupeds.md, "Body sway in the walk")
- Parametric walk only rolled pelvis ±3° and chest ±2°; the animator asked to check from front and top.
- Final: roll ±6° pelvis, ±4° chest; yaw gain 5 gave ±4.1°; 6.1 for ±5° on the pelvis, 4.85 for ±4° on the chest. Spine ±4° from above, paws pinned, trunk skin +3 points at p99. The shoulder line rotated 23° without the chest rotating (scapula slide).

### Run and walk checklist (from references/method/quadrupeds.md, "Run and walk: what makes it work")
- The animator asked to write down the key points. The generator put the run in slow motion (21 frames per stride, 1.1 Hz) against ~2.9 Hz expected for 20–25 kg; the animator chose 22 frames at 30 fps.
- Trunk/withers 1.09 in the video vs. 1.22 on the rig; leg scale 1.64 mm/px, body 1.76. A body too low was the complaint about the old run. Hind legs came out swapped at K8.
- Hock in gallop stance below ~85°: the animator chose a compromise.
- Run treadmill −80.1 mm/frame.
- Ears: drooped at K1, finishing the fall at K8; a per-key compromise was rejected by the animator.
- Jump for a game: the animator wanted size not fixed, controllable by game speed; bake for the engine (with few keys the curve drifted up to 38 mm). Compressed take-off scraped the front toes 4 cm per frame; 1.5 cm clearance.
- Jump: on a large image the head mark was off by 64 px; going by the withers at landing was off ~100 px; the animator noted the reference hind leg was more stretched. Neck without limits went to 103°/187°. A stretched front leg in the video raised the trunk during the fall.
- Lost brush weight: `sternum1` in 523 points of the hind paw; stretch 1375% in flight, 619% on the ground.
- Skin bound to `root` (genitals/perineum): fix moved the weight to `pelvis`; trunk skin in flight 450–530% → ~35% at p99.
- Bow from 3/4 video: reach correction pulled the pelvis down by up to 20 cm when using the withers/croup average; zoomed grid put the muzzle off by 120 px; deep bow armpit p99 ~240%. Pole parented to root at ~30 cm with the chest at ~13 cm flipped the leg plane 180°, read as twist and breakage. Pitch only gave ~4.5 cm.

### Jaw and mouth test (from references/method/anatomy-and-joints.md, "Rule: first what is anatomically correct", "Mouth test")
- Jaw pivot first copied from DOG-A at the mouth corner, then moved 6 cm forward by a teeth test grid; lips behind the pivot dropped. The animator pointed out the jaw rotates at the TMJ.
- Upper lip weight came from the jaw weight of the piece separation; fixed by the mouth line (the neck stopped pulling the chin).
- Pivot grid search: 12–15 gaps over the whole grid; the TMJ worked, mouth closed at −18°.

### Drooping ear (from references/method/anatomy-and-joints.md, "Mouth test" and "Check")
- Ear from the top of the head, fused into the cheek: the old tip was 10 cm below the real one.

### Joint clearance check (from references/method/anatomy-and-joints.md, "Check")
- Clearance in 6 directions caught: elbow 3 mm from the back skin, pelvis over the perineum, hip on the back skin of the thigh (the animator saw the elbow first).
- Perpendicular cut near the trunk at elbow and hip: a 6–9 cm ray gave 10–14 cm width and pulled the center 1.5–2.7 cm inward.

### Extremity self-assessment (from references/method/limits-and-twist.md, "3. Range-of-motion table per character (required before animating)")
- Extreme, closed wrists and paws on this dog and on ROD-H looked like a broken rig; the animator replaced the old fixed cap of 25° with self-assessment.

### Tail blend flip (from references/method/limits-and-twist.md, "6. Rotation without jumps (Euler, quaternion, flip)")
- Blend between tail base and tip rotations flipped 180° with 0.2° of pelvis roll.

### Corrections before measuring made it worse (from references/method/deformation.md, "Automatic weights")
- Corrections made before measuring (rigid weights per piece, a painted jaw, a smoothed band) made head, mouth and ear worse than the plain automatic weights.

### Lip seam (from references/method/deformation.md, "Hard mask creates a seam")
- A hard border on the lip stretched the corner about 6×.

### Upper lip by the mouth line (from references/method/deformation.md, "Lip by the mouth line")
- Goal was to fix the upper lip without modeling. 4 joints per side, children of the head; transition to the jaw 4 mm below the mouth line.

### Eyelids (from references/method/deformation.md, "Eyelid with pivot at the center of the eyeball")
- Eyeball ~1 cm; eyelid weight full up to 1.2 cm, zero at 2.2 cm. A 3.2 cm falloff pulled the forehead and was rejected.
- Closing angles measured by rays: 60° upper, 25° lower; the skin above stretches ~2×, unavoidable.

### Nose (from references/method/deformation.md, "Nose")
- Pivot and control at the end of the nasal bone, about 3 cm behind the tip on this dog; skin joint as child. Nostrils by blendshape researched, not built.

### Tongue was a loose piece (from references/method/deformation.md, "Tongue")
- The tongue was a separate piece with a wrong name (a pink sheet between the lower teeth). Separating a tongue-like patch from the skin first was wasted work: that patch sat inside the teeth.

### Helper joints at hip and shoulder (from references/method/deformation.md, "Helper joints at the hip and shoulder")
- Houdini 22; the thigh was crushing, so helper joints were added at the hip and then at the shoulder; the hip result was approved.
- Muscle joint parented to the half-rotation joint made the shoulder skin rotate half and lag behind (it pulled too much); parented to the humerus, zero push looked natural.
- The automatic weights swapped sides between neighboring points under the tail and tore the skin 12×; fixed by blending with the mirrored point up to 1.5 cm from the mid plane.
- A spherical muscle weight left the front still and the back moving (edge ratio 0.25); a cylinder along the push direction fixed it. Forward reach limited to 4 cm; without the limit the thigh muscle reached the muzzle.
- The natural shoulder was almost good; shoulder push capped at 6 mm.

### Loose pieces (from references/method/deformation.md, "Loose pieces rigid on one joint")
- The automatic weights spread the weight of eyes, corneas, teeth, gums, tongue and nails, and the eye joint grabbed the eyelid.
- Dewclaw (center more than ~12 mm above the ball) assigned to the carpus or hock; toe nails to the ball. Nearest bone got it wrong: hock→ball grabbed the nail of the outer toe.
- Jaw: a jaw painted beforehand pulled the upper lip; the automatic weights with the pivot at the mouth corner were better (compared by image with the mouth open ~20°).

### Pole space switch kept all animation (from references/method/ik-fk-controls.md, "Control spaces (parent switching)")
- Houdini 22; a space switch added to the pole with weight 0 = previous behavior; mesh checked in all 21 existing animations: 0.0 mm difference.

### Mesh-dependent control shape (from references/method/ik-fk-controls.md, "Visible controls")
- Eyelid control drawn as a small ball 3 mm inside the skin. On the R side, with axes mirrored by behavior, the offset was not negated and the R shapes sat 2–2.4 cm inside the head until caught.

### Animate state by script and images (from houdini/workflow.md, "Animate state by script" and "Images: viewport, ROP and Animate")
- Houdini 22.0.466; the Animate-by-script recipe (enter, click by script, pose without a key) was measured on this rig.
- After a scripted switch test, the controls showed yellow-orange: selection highlight left by the test script.

### Geometry by script (from houdini/workflow.md, "Skeleton and geometry by script")
- Houdini 22.0.466; without storing the original point number before `deletePoints`, a point map was off by 0.92 m and the lip test gave absurd results.
- The mouth pivot search gave the same result over the whole grid because `hou.Geometry.intersect` kept the old ray tree.
- Grouping the mesh-preparation network into subnets: hit the 4-input limit and a copnet `sopimport` path rewritten by the collapse.

### Pack Character promotion pattern (from houdini/workflow.md, "Components: pitfalls")
- Houdini 22; promotion with `@name=a,b,c` lost the first name: the ear joint `L_ear1` got no control.

### Limb root box and levelroot (from houdini/ik-fk-limbs.md, "Native Limb and Foot")
- Houdini 22.0.466; with tilted joints the root box X axis was (0.05, −0.92, −0.39), so moving up needed X and Z of the control. `levelroot=1` changed the rest pose by 0.007 mm, and Y +2 cm then raised the shoulder exactly 20 mm.

### Scapula that aims at the shoulder (from houdini/ik-fk-limbs.md, "Scapula that aims at the shoulder (Houdini 22.0.466)")
- Houdini 22.0.466; native Limb with the scapula as clavicle. The auto-clav took the shoulder 46 mm out of the rest pose. With `scapula_aim_sop.py`: aim 0.00° with the shoulder ±2 cm in y and z; the bone stretches or shrinks ~11% (scapula slide).
- Before the fix, a world-aligned sphere on the clavicle and hind root was written down as the rule; it was the symptom. The rule is one part, one control.

### Shape on R mirrored by behavior (from houdini/controls-and-switch.md, "In Houdini 22")
- Houdini 22.0.466; using the same shape `t` on R as on L put the eyelid balls and the eye ring of R behind the eye. Fixed with `sx * t`.

### Mouth test (from houdini/anatomy-and-joints.md, "Mouth test")
- Houdini 22.0.466; face rig with `jaw` at the TMJ, `jaw_end` at the chin, ears `ear1`–`ear3`; the mouth scripts (gap, pivot search, close lips, jaw weight) were made on this rig.

### Joint table split bug (from houdini/anatomy-and-joints.md, "Joint table")
- Houdini 22.0.466; `root||0 0 0` arrived with 2 fields and the wrangle dropped `root` with no error: 63 joints out of 64. Fixed with `if (len(fields) == 2) insert(fields, 1, "")`.

### Model pose fixed with a full rig (from houdini/model-fixes.md, "Pose-correction rig before the retopology")
- Houdini 22.0.466; lowering the body by Rig Pose + IK by script + an ARAP of 16 cm radius bent the forearm (deviation 2.6 → 8.3 mm), seen only in the animation rig several rounds later. After that, the default became a full APEX rig (Root, Spine, Limb with scapula as clavicle, FK neck/head) for any model fix beyond one or two rotations.
- Rig Pose in local mode with the world-to-local conversion: legs to their targets within 5–8 mm (the rest is bone length), tail 0.0 mm.

### Tail bent to one side (from houdini/model-fixes.md, "Pose-correction rig before the retopology")
- Houdini 22.0.466; AI-generated dog with the tail to one side. Rotating from the root needed 54° on one joint and pinched the base; minimizing only the lateral offset threw the tail over the back; moving each segment's horizontal part to Z made a corner.
- What worked: edge stretch p99 went from 25% to 9% with a dense chain (one joint every ~2.5 cm); with 8 joints each joint took 15–40° and LBS stretched 30%; dual quaternion changed nothing (not a twist problem). Plus Levenberg-Marquardt smallest rotations, a `tail0` inside the rump, and ARAP at the junction.

### Lowering the body to bend the legs (from houdini/model-fixes.md, "Pose-correction rig before the retopology")
- Houdini 22.0.466; analytic two-bone IK per leg: IK and paw error 0.00 mm. Biharmonic weights stretched the skin up to 10× in a few triangles at elbow and knee; ARAP with a 16 cm radius (elbow/shoulder) and 15 cm (knee) brought the maximum from 1032% down to 55%; 40 iterations were enough.

### Lattice after the pose (from houdini/model-fixes.md, "Taking mesh, joints and lattice to the corrected pose")
- Houdini 22.0.466; moving the head lattice cage only in height moved the chin 4–9 mm when the head moved back and rotated; the cage must follow the full head transform.

### Animate state overwrites scripted keys (from houdini/animation.md, "Where the keys live")
- Houdini 22.0.466; on a node the animator had edited in the Animate state, keys written by script went back to the old values on the next cook, even with the viewer out of the state. Writing to a new node fixed it.

### Loop order of Clip.channel (from houdini/animation.md, "Where the keys live")
- Tail of a jump animation: looping frames on the outside and channels inside erased every key but the last one, because `Clip.channel` clears the channel on each call.

### fps change (from houdini/animation.md, "Key API")
- After `hou.setFps`, the keys kept their duration in seconds and landed on fractional frames.

### Channel signs measured on the bench (from houdini/animation.md, "Blocking mechanics notes (quadruped, H22.0.466)")
- Measured with 1° or 1 cm: COG `r.x` + lowers the front; chest and pelvis `t.y` + moves **down**; head, neck and spine `r.z` + lowers; `jaw r.z` + opens; `Ankle_ik r.x` + bends the paw back.

### Roll of the whole character (from houdini/animation.md, "Blocking mechanics notes (quadruped, H22.0.466)")
- In a roll, the character was raised at each angle until the trunk was about 12 cm above the ground.

### Gallop without locking the hind legs (from houdini/animation.md, "Blocking mechanics notes (quadruped, H22.0.466)")
- Push on the toe tips: `Ankle_ik r.x` from 0 to a push value at the end of stance. Pelvis lowered about 4.5 cm and rotated about −14° at the peak with the hind legs back.

### Full walk cycle from the blocking (from houdini/animation.md, "Full cycle from the blocking")
- Houdini 22.0.466; measured in the video relative to the chest: front paws from +0.11 to −0.22 m, hind paws from −0.34 to −0.74 m. The "paw on the ground" filter had to accept the white toe patch about 2 cm above the ground.
- Jumping the swing rotation from 40° back to 0 sank the paw 5 mm between keys. A swing shaped with `sin^1.6` landed and took off with no vertical speed.
- Completing with dense keys left 3.5 mm of slide, only in the landing half-frame. For the second version of the run, the polish method was chosen instead of dense keys.

### Run polish (from houdini/animation.md, "Blocking polish: breakdowns and spline")
- Houdini 22.0.466; the run polish (breakdowns + spline on a new `sceneanimate`) was approved. Tertiary controls of the planted extremity: `Ankle_ik` t/r, `BallRot` and the clavicle.

### Hard pose (from houdini/animation.md, "Blocking pitfalls")
- Backward jump: solved with the hard-pose method (zero, find the extreme, derive); an ear arc test script was used for the ears.

### Control directions on the H22 rig (from houdini/quadrupeds.md, "Roles and controls")
- IK root `t` slides the scapula up to about 5 cm. `footBall_ctrl r.x` at 20° kept the toes still within 0.2 mm. Tail: 10° on `r.y` of tail3 moved the tip 2.7 cm to the left.

### Tail animated in FK (from houdini/quadrupeds.md, "Tail animated in FK")
- Houdini 22.0.466; tail of a jump converted from video to FK (`r.z` per `tailN_fk`) and from spline to FK through a small FK library. Its evaluate function returned a closure that read the graph live; reading positions late gave two identical poses.

### Toes in stance and swing (from houdini/quadrupeds.md, "Toes in stance and swing: MCP and PIP")
- Walk: `Ankle_ik_r` rotated around the `claw` and the `claw_end` sank below the ground. Fixed with the secant formula on `BallRot` r.x and the excess on `claw` r.z.

### Segment above the toes (from houdini/quadrupeds.md, "Segment above the toes: ball roll and angle from the 3/4 video")
- Attack action: `Ankle`, `Ball` and `BallRot` had been left at zero; the angle was then measured in the 3/4 video.

### Paw without a Z (from houdini/quadrupeds.md, "Paw without a Z")
- Digging and backward-jump actions; a paw alignment step on the carpus used about +8°; checked frame by frame on the written node.

### Body sway (from houdini/quadrupeds.md, "Body sway in the walk")
- Walk: head `r.y` = −0.8 · chest yaw worked.

### Saving and pole space switch (from houdini/quadrupeds.md, "Run and walk: what makes it work")
- Picking viewer states crashed Houdini several times, so the stash was saved and a new version made at each step.
- Pole space switch added to the rig: all 21 existing animations still gave the same pose (0.0 mm).

### Lip weights (from houdini/deformation.md, "Face by region")
- Houdini 22.0.466; the biharmonic capture gave the upper lip joint the upper teeth, gum and lower lip over an 11 cm band, without the lip edge, and more than 50% jaw at the front of the upper edge.

### Tongue piece (from houdini/deformation.md, "Face by region")
- The tongue came from the generated mesh as a piece named as a lower gum.

### Biharmonic method comparison (from houdini/deformation.md, "Biharmonic Embed with 5 iterations")
- Houdini 22.0.466; whole mesh with open mouth (84 open borders), eyes, teeth and gums; 7 poses; edges with ratio outside 0.6–1.6: embed `maxiter` 5: 318 (10 iterations the same, 3 iterations 325; lower teeth 95% on the jaw); embed default `maxiter` 1: 378; exact: 476 (14 s); adaptive (node default): 588, tearing about 10× in the head and mouth; Proximity: 2,095, 2 joints per point, corners up to 25×.
- `enlarge offset`, `maxtetscale` 0.05 and `mintriscale` 0.0025 changed nothing on this mesh.

### Support and muscle joints (from houdini/deformation.md, "Helper joints at the hip and shoulder")
- Thigh volume ratio: front 0.88 → 0.94–1.06, buttock 0.92 → 1.00–1.08. Shoulder: triceps 0.77 → 0.90, lower front 0.70 → 0.76. The shoulder rotates only 6–11° against the chest in a step, so it got twice the thigh gain (0.0025 against 0.0012 m per degree). Moving the scapula with the trunk made it worse. A muscle joint that was a child of the half joint inflated the shoulder up to 1.36×. Without the `Value<Float>` on subport `b0`, the muscle joint moved 32 m.

### Loose pieces (from houdini/deformation.md, "Loose pieces rigid on one joint")
- The biharmonic capture gave the upper gum 52% on `R_eye`, teeth about 100% on the eye, the left eyeball 56% on the head, and full eye weight (1.0) on about 1,400 eyelid points.

### Blend between tail base and tip (from houdini/limits-and-twist.md, "Blends")
- A `transform::Blend` between the rotation of the tail base and that of the tail tip.

### Face rig models (from examples/houdini/h22/README.md, "Face" rows)
- Houdini 22.0.466. Lip, eyelid, nose, tongue, jaw and loose-piece capture VEX, mouth gap and jaw pivot search, lip closing, and the face tests (lip, eyelid, nose, tongue, mouth) were built on this rig; the scapula aim SOP was built on its native Limb/Foot components (frontleg, hindleg).
- The AI generator named the tongue piece "gum_lower" (lower gum), so the tongue capture's piece-name parameter had to be set to that wrong name. Check generated piece names before weighting.

### Mouth gap, jaw pivot and mouth test (from examples/houdini/h22/mouth_gap.py, mouth_pivot_search.py, test_mouth.py)
- Houdini 22.0.466. AI-generated low mesh with a half-open mouth; skin prims named "body", separate teeth and gum pieces.
- Mouth test rules agreed with the animator: a tooth going through a tooth does not count; a tooth showing outside the skin counts. On this rig a negative jaw r.z closes the mouth.
- The jaw pivot was searched on a grid near the estimated TMJ (y 0.555..0.615, z 0.25..0.305, angles -8..-24) by counting rays that reach the inner mouth skin.

### Upper lip weights (from examples/houdini/h22/capture_lip.vfl)
- 4 upper-lip joints per side. The automatic capture gave more than 50% jaw to the edge of the upper lip at the front, so the jaw weight could not separate the lip.
- The hanging ear tip fell inside the lip region and took up to 32% of upperLip1, and then did not follow the ear; points the capture gave to the ear now get no lip weight.

### Tongue piece name (from examples/houdini/h22/capture_tongue.vfl)
- In the AI-generated mesh the tongue piece was named "gum_lower" (lower gum) by the piece-splitting step; the tongue piece name is a parm for that reason.

### Eyelids by eyeball elevation (from examples/houdini/h22/capture_eyelid.vfl)
- First version: full weight on the whole eyelid up to a radius, fading by distance. The eyelid came down as a block, sank in and the closing line was crooked.
- Second version (the animator asked to fix the jagged line and the hole at the inner corner): pivot at the eyeball center, weight from the elevation angle of each point measured on the final shape, upper and lower edges meeting on a line, overlap in the middle.

### Jaw weight by mouth line and jaw outline (from examples/houdini/h22/jaw_mouth_weight.vfl)
- The earlier jawWeight took the front of the upper lip, which moved with the jaw; the mouth line from the measured lip gap fixed it.
- The weight went from 0 to 1 within 1 cm under the jaw angle and the throat made a step (an edge stretched 6x with the mouth closed); the jaw outline with a falloff fixed it.

### Dewclaw claws (from examples/houdini/h22/capture_pieces.vfl)
- Attached to the ball, the dewclaw claw came off the skin when the carpus bent; it goes to the carpus/hock when it sits above the ball by a set height. The closest bone does not work: the claw of the outer toe is closer to the hock -> ball bone.

### Upper-lip controls (from examples/houdini/h22/test_lip.py, header)
- Houdini 22.0.466, measured on the low mesh through the test bench. L_upperLip1..4 were moved one at a time by y +1 cm, then all four together down by 8 mm.
- What was checked: how many skin points moved more than 1 mm and where, how far the lip edge moved, whether the lower lip and the other pieces stayed still, and the stretch of the edges.
- The lip edge band was taken between z 0.31 and 0.385. An edge stretch between 0.6x and 1.6x was accepted as healthy.

### Closing the mouth and sealing the lips (from examples/houdini/h22/close_lips.py, header and comments)
- Houdini 22.0.466. The mouth was closed by turning the jaw on its x axis through the pivot (jawWeight). Rays were cast from outside in five views (front, both sides, 3/4 below on both sides). A ray that crossed the face and reached the inner faces of the mouth counted as a hole.
- First pivot: at the mouth corner, chosen so that the generated model, which has the mouth open, fit the joint. Moved to the temporomandibular joint (TMJ): on the line of the upper tooth tips (y 0.535), 2.2 cm behind the mouth corner, below the base of the ear. Reason: the jaw is one rigid bone, so the real hinge is the TMJ.
- A pivot at y 0.535 / z 0.347, in front of the corner, was tried and dropped: the lip line went down and the sides of the mouth never sealed.
- Angles were swept from 0 to -30 degrees. Tooth-on-tooth contact was left out of the hole count.

### Tongue (from examples/houdini/h22/test_tongue.py, header)
- Houdini 22.0.466. Poses of the tongue1..4 chain measured on the low mesh: rest, tucked in (root -1 cm), out (root +4 cm), out and curled (+4 cm, 20 degrees on each joint), out and hanging (+5 cm, 25 degrees at the root).
- Checked: where the tip goes, whether the tongue passes through the lower teeth (1 point in 3 sampled), how much the rest of the head moves, and the tongue edge stretch.
- The mesh generator named the tongue piece "gum_lower" (lower gum) instead of "tongue". The test takes the piece name from a parameter (tonguePiece) for that reason.

### Nose (from examples/houdini/h22/test_nose.py, header)
- Houdini 22.0.466. nose control poses: down, up and sideways by 15 degrees; pushed 5 mm (t.x) and raised 5 mm (t.y negative).
- Checked: how far the nose tip moves, whether the lower lip, the eyes and the other pieces stay still, and whether skin more than 4 cm from the tip moves.

### Eyelids (from examples/houdini/h22/test_eyelid.py, header)
- Houdini 22.0.466. Eyelid poses as (upper, lower) Z rotation: (0, 0), (30, 10), (60, 25).
- Checked: how much of the eye still shows, how many skin points end up inside the eyeball, how many edges move and their stretch.
- The rest shape of the eyelids was sculpted by hand and the eye position was adjusted before these tests.

### Joint table measured on the mesh (from examples/houdini/h22/rig_joint_table.py, header and comments)
- Houdini 22.0.466. Dog with withers at 55 cm. Each joint was placed from a cut of the mesh (centre of the cut) or estimated from anatomy, and the table says which (MEASURED / ESTIMATED).
- The left and right legs of the generated mesh differ by up to 9 mm, so the table was not mirrored: each side was measured.
- First rig: the scapula was at 69 degrees from the ground; moved to 50 degrees. The shoulder was 5 cm behind the front of the chest; moved to 2.7 cm. The elbow sat 3 mm from the skin of the back of the leg; moved onto the forearm axis.
- First rig: the hip sat on the skin at the back of the thigh. Moved 3.5 cm inward, x +-0.060, which leaves 17 mm of flesh in the right thigh.
- Tail: one joint about every 2.2 cm.
- A variant with the joints posed down by the rig itself (COG 4 cm lower, paws still) was tried as a rest pose and rejected.
- The final variant moved the joints onto the mesh in the pose of the control rig, by a rigid fit of the skin. The 0.903 scale came from the correction rig.
- The jaw pivot of the final variant is the TMJ (see "Closing the mouth" above).

### Helper joints that push the skin (from examples/houdini/h22/limb_support_sop.py, comments)
- Houdini 22.0.466. Gain 0.0012 m per degree of bend, capped at 0.03 m.
- The sign that points the push outward (front or back of the limb) depends on the side and the limb. It was found by a test (bend the joint, see which way the helper joint moves), not by reasoning.

### Scapula that aims at the shoulder (from examples/houdini/h22/scapula_aim_sop.py, header and comments)
- Houdini 22.0.466, on an earlier rig of the same dog.
- The native auto-clavicle of the Limb component moved the shoulder 46 mm away from its rest position.
- The first own version let the scapula-to-shoulder bone change length: +38 mm / -26 mm. The shoulder skin edges stretched from 0.37x to 1.91x, and the chest was pulled in a run.
- The hip used a sphere constraint that pulled the hip 40 mm out of the pelvis.
- Fix: the scapula aims at the shoulder, and its top follows only a fraction of the sphere's displacement (SLIDE 0.5; 0 = rotates only, 1 = translates with it).

### Pole space (from examples/houdini/h22/pole_space_sop.py, header and comments)
- Houdini 22.0.466. A pole fixed in the world flipped the front leg in the low bow pose (chest down, front legs forward). The fix blends the pole parent between C_main and the body frame, with a weight slider (default 0).
- With the new weight at 0, every saved animation stayed the same. This was checked by comparing every animation before and after the change.

### Capture fixes on the posed mesh (from examples/houdini/h22/pose_mesh.py, comments)
- Houdini 22.0.466. The chain of capture fixes runs in this order: the form fix, the hand-painted weights, root weights moved to the pelvis, a single influence for the upper lip, and the sternum1 weight removed from the hind paws.
- The tests read the last fix of this chain that exists, so they deform the same captured mesh as the rig.

## ROD-H

### Time limits became checkpoints (from references/method/blocking.md, "Time: checkpoints and alerts")
- Houdini 22; the original time limits came from a run blocking that went silent and looped; later, time-only stops were found to punish long legitimate animations, so time became checkpoints and alerts, and only error triggers stop the work.

### Handoff record (from references/method/blocking.md, "Handoff record (once per rig)")
- Houdini 22; two walk tests of the rodent on all fours (with generated video). In three animations of two characters, small parts with their own control had no keys and the extremity turned as one block. With the handoff record, the extremities were keyed at blocking without raising total time.
- Measuring every channel of every control on the test bench took under 1 min of computation for ~150 channels.
- Reading an image of the rig got wrong where a pivot turns; the bench measurement corrected it.

### Clip range (from references/method/blocking.md, "E0. Clip range")
- Houdini 22; a game clip included a stretch (entry/exit) nobody asked for; it cost one correction round.

### Same image as first and last frame (from references/method/blocking.md, "E1. Reference")
- Houdini 22; talking, idle and reaction clips, and a run with a slow-motion prompt, generated from rig prints (video generator A), approved. Using the same print as first and last frame locked the camera and closed the loop.

### Discarded frames (from references/method/blocking.md, "E2. Marks")
- Houdini 22; reaction to a play bow: the animator crossed out frames on a sheet; those frames were left out and the proposal was approved.

### Neighbor-frame check (from references/method/blocking-special-cases.md, "A mark looks wrong: check it against the next frame")
- Houdini 22; two generated videos of a color-suit test. In the first, the next frame decided 3 suspects (1 key error, 2 errors in the previous frame); in the second, 4 suspects, no key error. Cost ~1 min per clip.

### Oblique view (from references/method/blocking-special-cases.md, "Oblique view")
- Houdini 22; tail in an idle "look around" clip: screen displacement read on the wrong axis until it was decomposed into the body's axes, with px→degrees gain measured on the rig; corrected and approved.

### Secondary body motion (from references/method/blocking-special-cases.md, "Secondary body motion")
- Houdini 22; waist motion in the same idle clip, measured from fur patches by frame-to-frame correlation and applied as a layer; approved.

### Self-review of closed angles (from references/method/blocking-special-cases.md, "Self-review of a suspicious angle")
- Houdini 22; wrists at extreme and closed angles looked like a broken rig; part of the origin of the four-question self-review.

### Correction over the whole stretch (from references/method/blocking.md, "E8. When the user corrects")
- Houdini 22; talking clip: the arm pointed out in one frame was broken over the whole stretch with arms open; measuring the whole clip found it.

### Hands in front of the body (from references/method/blocking-special-cases.md, "Pitfalls that already cost rounds")
- Houdini 22; hands together on the chest: the automatic humerus-rotation search flipped the humerus as the hand moved away from the chest (shoulder at 176°, crossed forearms). With the elbow placed by anatomy (down, a little out and back), the shoulder came out at 82°.

### Secondary keys from the reference (from references/method/polish.md, "Keys")
- Houdini 22; where motion is not linear (locked contact, heel rising before lift-off, swing arc), the reference differed 14 to 37 mm from the interpolated curve.

### One pivot per rotation (from references/method/polish.md, "Physics after the curve, checked every 1/4 or 1/2 frame")
- Houdini 22; two walk tests: switching the extremity rotation between controls mid-motion crossed the channels in the swing and stopped the extremity; in one, the pivot unwound (25° → 0) while the IK turned (0 → 46°), and the joint went from almost still to ~115 mm/frame in half a frame.

### Joint rotation speed (from references/method/polish.md, "Check")
- Houdini 22; contact pivot and IK both moving the toes: each channel stayed ≤ 15°/frame, but the toes turned 43–59°/frame against the palm and popped. The tip at ~33°/frame in the world was approved; the reference did ~31°/frame against the palm.

### Generated reference, first round (from references/method/generated-reference.md, several sections)
- Houdini 22 OpenGL render of the rig print; video generator A (cloud, takes loose references), 480p, 6 s, 16:9, no audio; first = last frame on the left profile + 3 references (right profile, left 3/4, right 3/4) + a natural-motion sentence. Output 864×496, 24 fps, 145 frames. Approved.
- The 3/4 "leg plane" pushed the paws forward in an earlier blocking; the profile camera avoided it.
- Without references the far leg took the near leg's color when going back; with one 3/4 the near leg took the far leg's color; with all three, color right in 2 of 3 generations, the 3rd taken over by the references (other view and a cut).
- One hue (cyan) became green in one generation and blue in another.
- Color boundary to joint offset: 1–2 cm.
- Frame-1 IoU against the print, measured later with the video-check script: approved video 0.95; rejected video 0.50.
- Rejected video: the view change was a ~4-frame dissolve (frames 109–113) that the mean frame difference missed; the wall strip showed slides up to 45.9 px and jumps > 3 px at frames 109, 111, 132, 135.
- Approved video: camera ≤ 0.2 px, 32 jumps and 12 near-repeated frames from the double step; autocorrelation 0.93 every 4 frames.
- Calibration boundary → joint: a fixed frame-1 correction rotated with the bone left 9 of 100 joints outside the extremity; with two calibration poses, 3 of 100 and then 0 of 104.
- A marking that only followed the skill came out simplified (no limb base, no paw boundaries, almost no far side); this led to the 5-points-per-leg table.
- Houdini OpenGL ROP shows `Cd` unconverted: body palette 0.72/0.30/0.12 came out 227/101/47 in the print.

### Methods under test (from references/method/methods-under-test.md)
- Houdini 22; two walk tests in two sessions. The stall check found the small hitches the animator saw in one session; the other session did not run it and ended with 3 stalls in the swing, found only by the outside measurement.
- Upscale x2 before marking: extremity marking jitter 3.15 → 1.58 px, together with new marking rules; image offset after downscaling back < 0.1 px; x4 did not help more.
- Skeleton map on the rest frame: used by both sessions for frame-1 calibration and to anchor a hidden extremity; no isolated number.

### Model check (from references/method/anatomy-and-joints.md, "0. Check the model's anatomy against the real animal (before any joint)")
- Red squirrel generated by AI came with 4 toes on the foot and no thumb on the hand (real: 4 fingers + reduced thumb, 5 toes). The animator then made this check the default for every project.

### Upper lip over the lower one (from references/method/anatomy-and-joints.md, "Mouth test")
- Splitting by height made the upper edge drop like a curtain. Geodesic weights worked. A plane for roof/floor missed 26% of the walls. Result: eye and nose 0 mm, chin 31 mm with the mouth at 30°.

### Real indices on a stylized model (from references/method/anatomy-and-joints.md, "What the mesh does not show")
- Hip or knee from the real crural index made the extended hip worse (volume 0.85 → 0.78 / 0.71) and was undone; elbow from the brachial index stayed the same (0.57 → 0.55) and was kept.
- Pre-bend in T pose with palm forward: elbow 4 mm back, height interpolated; a first attempt 5 mm off the line tilted the arm plane 55°.

### Escaping ray and section centering (from references/method/anatomy-and-joints.md, "Check")
- Index finger MCP 3.3 mm above the hand (finger line built from points closest to each claw picked up thumb points). Thumb base of the generated mesh crosses itself.
- Bases centered in the palm plane merged in the middle of the hand. Ear root without the max-clearance point sank 2.6 cm into the skull.

### Orientation (from references/method/orientation.md)
- Wrist aimed at the thumb by default, 50.8° off. Wrist alone in an operation copied the elbow.
- Scapula with pivot on the back, aiming at the shoulder: positive bend = protraction, positive third axis opens outward.
- Root/cog had the bone pointing up; moved to world axes with poses equal within 0.0001 mm.
- First rig: wrist copying the elbow (17° off), fingers bending down in world space (27–35° off).

### What went wrong in the blockings (from references/method/limits-and-twist.md, "1. What went wrong (so as not to repeat it)")
- Measured with the pose checker on the first rig's recorded keys (cute pose, conversation, walk, run).
- Cute pose, hands on the face (K3–K7): forearm pronation 104–106° (limit 80°); palm 71–88° away from the face. The fit charged twist above 90° at 1.5 px/°, cheaper than the wrong palm; palm was a fixed wrist axis 17° off the face normal (finger-closing side 25° off).
- Cute pose K1 = base pose P3: wrist already at 63° flexion and 25° side deviation.
- Conversation: palm 14–36° from target with forearm twist 140–178°.
- First rig: forearm twist joint carried half the twist, with weights 0.15–0.55 of the forearm. At 90° wrist twist the skin near the wrist lagged 23–26° behind the ideal ramp; at 160–180°, 60–70°.

### Rotation without jumps (from references/method/limits-and-twist.md, "6. Rotation without jumps (Euler, quaternion, flip)")
- An elbow pop came from taking half of the Euler x (an earlier rig version).
- 3-axis half-rotation on the rebuild: without the hemisphere flip the half joint jumped 180° with the shoulder at 120°.
- First rig: with twist on the inside, the wrist flexion channel mixed flexion and deviation, error up to 49°.
- Shoulder zero, degrees left before the lock (rebuild, order twist inside / least used middle / flexion outside):

  | Pose | zero with arm hanging | zero in T |
  | --- | --- | --- |
  | arm hanging | 90 | 20 |
  | hand on mouth | 80 | 54 |
  | on all fours | 82 | 68 |
  | stretched run | 90 | 44 |
  | above the head | 90 | 25 |
  | opening to T | 20 | 90 |

- The animator chose a zero in A pose (45° below T, skin bound in T): hanging 65, hand on mouth 67, on all fours 74, run 76, above 67, opening to T 45 (every use ≥ 65).
- Changing the zero: saved poses converted within 0.0003 mm. With the swing-twist reference following the zero (from A), false twist was 46° in the run and 103° with the arm above. With zero in A, the 180° twist point moved to +145° on the third axis.

### Twist and weights (from references/method/limits-and-twist.md, "7. For whoever builds the rig: twist, limits and stress test")
- First rig: weight stopping mid-forearm concentrated twist at the wrist.
- Rebuild, weight fix 3: ramp by position left a 230 mm crease at 170° pronation, near the elbow; the ring next to the elbow, held by the half-rotation (55% of the weight), rotated 7°, the next 76°. Ramp by thickness: 230 → 55 mm at the limit, 64 → 0 in the planted paw.
- Arm twist root aiming at the elbow with a constant world up: 90–133° of twist in the sweep at 90° forward. From the bind in T, flexing the hanging arm gave 70° false twist.
- Shoulder and eyelid limits recorded but without effect for days.
- First rig: the animator saw that the IK hand control leveled to the world did not match the hand.
- Model rest: hand came with 34° pronation, 13.5° side deviation.

### Export validation (from references/method/export.md, "Validate on three levels")
- Houdini 22.0.466; rebuild exported to GLB; all three levels within 0.001 mm.

### Density sampling (from references/method/deformation.md, "Where it is needed and how to measure")
- The low-resolution mesh (~4 thousand points) gave only 6–7 samples at the hip; scattering ~80 thousand points carried by the deformation was needed to measure.
- Battery poses used: standing and on all fours, plus extremes.

### T pose and armpit (from references/method/deformation.md, "Where it is needed and how to measure")
- Bind in T: the arm lay over the flank skin and took weight from it; with the arm down, the flank sank. It was weight, not a missing joint.

### Volumes inside the torso and ring smoothing (from references/method/deformation.md, "Clean and limit the weight per region")
- Volumes inside the torso pulled hip and arm weights out of the belly and flank. Smoothing past the middle of the humerus ruined the elbow.

### Dry pruning seam (from references/method/deformation.md, "Hard mask creates a seam")
- Dry pruning by nearest bone created seams with 4–6× stretch and points moving 160 mm.

### Tip joints left out (from references/method/deformation.md, "Tips in the capture")
- Measured with and without tip joints in the capture: nothing changed; they stayed out.

### Linear skin collapse at the shoulder (from references/method/deformation.md, "Linear skin collapse and mesh resolution")
- Houdini 22; the front-of-armpit crease was traced to the linear-skin average falling inside the arc. With the bind in T, a run put the shoulder at ~140° from bind and the raised arm at ~164°.
- Resolution at the joint: 21 vertices in the patch, 15 mm edges on a 5 cm shoulder.
- A corrective by translation (molds from the Unreal 5 mannequin), coarse or subdivided, did not solve the front of the armpit above ~120°: the best fit went into the chest; with a lock, nothing changed.

### Scapula did not fix the shoulder (from references/method/deformation.md, "Ugly shoulder with the arm raised")
- Letting the scapula take part of the angle made the shoulder the same or worse (it dragged the back); the cause was linear skin collapse. Dual quaternion changed little and worsened the back fold of the armpit; linear skin kept.

### Bulging eye (from references/method/deformation.md, "Bulging eye")
- Orbit rim inside the eyeball radius: 9 mm upper, 6–7 mm lower, eyeball radius 12.6 mm. Rotate and scale from the eyeball center; smax 1.45 upper, 1.30 lower worked.

### Nails (from references/method/deformation.md, "Loose pieces rigid on one joint")
- Nails rigid with the skin weight at their root.

### Hand target rotation order (from references/method/ik-fk-controls.md, "Structure per limb")
- Houdini 22; with different rotation orders between the IK hand target and the FK wrist, single axes matched but (70, 0, 60) gave another rotation; with the same order, IK = FK (0.0000°) in any combination.

### Reverse foot pivots (from references/method/ik-fk-controls.md, "Reverse foot and planted paw")
- Houdini 22; edge order outer > inner passed the test.
- Pivots placed on the sole in the planted pose and brought to the rest pose: pivot still 0.0000 mm, switch 0.0002 mm.

### Planted front paw (from references/method/ik-fk-controls.md, "Reverse foot and planted paw")
- Constraining both position and rotation of the finger roots to the finger control made a root come loose from the hand by 1.4 mm (the 4 roots are not on a line) and the switch erred 8 mm; rotation only fixed it.
- The stored on-all-fours pose supported nothing: wrist 72 mm above the ground, hand hanging.

### Arm pole (from references/method/ik-fk-controls.md, "Pole and reach")
- Pole pinned to the hand target: in a common arc in front of the body the pole fell on the shoulder–hand line and the arm turned 176°. Pinned to the chest: sweeps in front and to the side smooth (1.1–1.3× the median).
- On all fours the arms sat at 98% of their length: IK without stretch was close to dragging the tip.

### Spine switch with stale target (from references/method/ik-fk-controls.md, "Switch that preserves the pose")
- A target that depended on another control of the same switch came out stale: mid-spine off by 20 mm, until all targets were read first and applied at once.

### Space switch matrix order (from references/method/ik-fk-controls.md, "Control spaces (parent switching)")
- Swapped matrix order: exact at weight 0, but at weight 1 the hand ended 295 mm from the chest. Only the "at 1, follows the other parent" test caught it.

### FK ring sizes (from references/method/ik-fk-controls.md, "Visible controls")
- FK ring radius from a skin slice at 35% of the way to the child, × 1.3 on thin parts, × 1.12 on thick ones; clavicle at a fixed size.

### Component pitfalls on the FK rig (from houdini/workflow.md, "Components: pitfalls")
- Houdini 22.0.466; the Guides Skeleton dialog froze Houdini again on this rig.
- Tags written as `tag` (singular): the Twist component ran without error and did nothing.
- Joint Rotate Corrective for the elbow half-rotation: with +Z = flexion, Max R = +75 at 150° (Min R −15 at −30°, `usemin`) gave the exact half; −60 turned to the wrong side.

### Animate state by script (from houdini/workflow.md, "Animate state by script")
- Houdini 22.0.466; in a scene with 3 `sceneanimate` nodes, every stash had only `animation` (and `scene.graph` in one), no `*.char`.
- Opening Animate from the viewer created `rig_animate1` with the display flag; its pose (an arm raised, from a test with keys on the shoulder and spine) showed on top of the capture.
- The viewer-state pick crash happened twice in one night, once without touching the stash.

### OpenGL ROP skeleton images (from houdini/workflow.md, "Images: viewport, ROP and Animate")
- Houdini 22.0.466; merged edges + polywire bones showed ~4 cm "capsules" on the arms; one layer per ROP, overlaid with PIL, worked.

### Graph editing by script (from houdini/assembly.md, "Editing the rig graph in a Python SOP")
- Houdini 22.0.466; `setNodeParms` with only `rord` erased `restlocal`: the wrist ended 27 cm from the shoulder.
- Connecting a desired local matrix directly to the `local` input put the rest pose in twice: shoulder 54 mm and 116° off.
- Accessories that add rotation (hand close, tail curl, blink, spine curl) through `restlocal`: matched the direct sum at 0.0000 mm.

### Limb did not create the elbow FK (from houdini/ik-fk-limbs.md, "Native Limb and Foot")
- Houdini 22.0.466; this is why the rodent got its own IK/FK per limb. `leveltip=0` on the arm with a hand was verified on the first rig and on the rebuild.

### Own IK/FK per limb (from houdini/ik-fk-limbs.md, "Own IK/FK (when the Limb fails the quick test)")
- Houdini 22.0.466. Arm switch through the real click: 0.0001 mm. Planted front paw: pivot still 0.0000 mm; fingers do not rotate with the knuckles at +20 (0.0000°); switch 0.0000 mm.
- Spine FK/spline: tangents ≤ 0.02 mm; straight distance between joints shrank up to 1 mm in a strong curve; spline→FK 0.0001 mm; FK→spline 0.4–0.5 mm in this character's poses.
- Pole of the own IK tied to the chest.
- Control spaces: two-space switch through the real click 0.0001 mm; `star` shape needed scale ~0.16 (0.05 was a dot); a space built from a `Lerp` of promoted `t` values was 18 mm off after inversion.

### Wrist orientation (from houdini/orientation.md, "Orient Joints 2.0 (Houdini 22)")
- Houdini 22.0.466; with `multichildincludeoutsidegroup = 0`, the wrist aimed at the thumb, 50.8° off.
- First rig: wrist as the tip of the arm trio and fingers in World Up with the world Y gave wrong axes. The rebuild used its own World Up operation for the wrist (group wrist + middle finger) and world up = −palm for the fingers.

### Range-of-motion template values (from houdini/INDEX.md, "Workflow: the mechanics of each step")
- Houdini 22.0.466; all values in `examples/houdini/h22/range_of_motion.py` are this rodent's.

### setKeyAccel check (from houdini/animation.md, "Key API")
- Houdini 22.0.466; 2 keys 30 frames apart, slope 1 per frame: a `Bezier` segment with the handle gave the Hermite value (4.241 against 4.241 at frame 8); without the handle, 2.387. On a full idle cycle (looking around, 454 channels), the written curve stayed within ≤ 0.31° of the planned one, sampled every 1/4 frame.

### Hands in front of the body (from houdini/animation.md, "Blocking pitfalls")
- The search for the humerus twist in an anatomical pose library ran with no pole (`pole=None`); the hands went wrong until the pole came from the anatomy. Hands that touch needed an explicit hand-direction option (fingers forward).

### Where deformation needs help (from houdini/deformation.md, "Where it is needed and how to measure")
- Houdini 22.0.466; the arm weight reached the flank 3–6 cm below the shoulder. A shoulder half-rotation joint changed the p5 volume only from 0.30 to 0.34. Hip at 80° extension: 0.69 → 0.82 with a half-rotation joint (solved). Elbow at 120°: 0.51 → 0.57. Knee, ankle, spine, neck, tail, jaw and ear stayed ≥ 0.75 without anything.

### Weight method checked (from houdini/deformation.md, "Weight method checked")
- 30 test poses. `useenlargeoffset` on: shoulder stretch 3.2 → 2.6. Exact: fingers the same, folds 81 → 103. Capture shapes on the trunk: leaking −62%. Smoothing ring at the shoulder: folds 32 → 18. Max. 4 influences: shoulder in the run 2.5 → 3.0, the rest the same.
- Enlarge Offset improved the shoulder on this rig (it did nothing on DOG-B).

### Trunk capture shapes (from houdini/deformation.md, "Clean and limit the weight per region")
- Half-width capped at 3.5 cm, because the side radius reached the arm in the T pose. The pelvis shape copied spine1, because a shape behind the pelvis reached into the tail.

### Linear skin collapse at the shoulder (from houdini/deformation.md, "Linear skin collapse and mesh resolution")
- Corrective joint (child of the scapula, moved by flexion, like Unreal 5 `upperarm_correctiveRoot`): unconstrained, its best position went 2–3 cm inside the chest; constrained to ≤ 8 mm outside the skin, folds stayed the same (8/16/17). Edge length p90 21 mm.
- Local subdivision (7 cm radius per shoulder) and Ray back (max deviation 0.12 mm): edges 15 → 6 mm, 120 vertices in the patch; with the constraint, folds 37→38, 88→93, 95→91. The crease had 97% of its points at the front, with about 50% of their weight on `shoulderHalf`. It only reduced the black slits at 160° and made the top of the shoulder jagged in the run. A script that recomputes the weighted average explained the crease.
- The 389 "open edges" after the subdivision were transition triangles that had dropped out of every primitive group.

### Bulging eye (from houdini/deformation.md, "Face by region")
- The upper eyelid covered 100% of the eyeball at 70° (limit 80°; at 110° it went through). Corner weights at 0.5: 15–17 front rays hit the eyeball at the inner corner; at 0.15: zero, with the same stretch.

### Helper joint axes (from houdini/deformation.md, "Helper joints at the hip and shoulder")
- Orient Joints 2.0 with `rootonly` and `groupindex` sources gave 0.000° error on the helper joint axes.

### Scatter crash on weighted mesh (from houdini/deformation.md, "Weighted mesh: pitfalls")
- Houdini 22.0.466; 3 crashes in one day from Scatter on a mesh with `boneCapture`. After deleting the capture attributes first, 20 version switches with no crash.

### Limits and twist (from houdini/limits-and-twist.md)
- First rig: the palm was the −Y of the wrist; twist joint `forearmTwist`.
- Limb twist distribution k/N by order, checked in IK and FK, elbow bent, R side. A twist joint exactly at the wrist made the Limb take it as the curve tip and the graph got a silent cycle.
- Twist component without Limb: the LookAt twist root flipped 90–133° with the arm forward on all fours.
- `parmname` set to the promoted name (`L_elbow_r`): shoulder and eyelid limits were stored but did not lock.
- Wrist rotation order: the default XYZ caused a 49° error; ZYX fixed it.
- Shoulder control zero in an A pose (−70° about Y): the twist flipped 180° at Y +145.

### Export check (from houdini/export.md)
- Houdini 22.0.466; GLB export validated at three levels with scripts for a clip test, a GLB inspector, a GLB vs Houdini comparison, and an HTML test viewer.

### Origin of the Houdini 22 models (from examples/houdini/h22/README.md, intro and table)
- Houdini 22.0.466. Assembly, weights, controls and limits, tests, checks and image scripts in examples/houdini/h22 were built on this rig: own IK/FK per limb (arm, leg, spine), spaces, half-rotations, swing-twist, control zero and rotation order, capture weights, ROM table, axis audit, skin clearance, joint centring.
- The shoulder control's zero angle (SHOULDER_ANGLE in zero_and_order_sop.py) was a taste decision put to the animator, not a measurement.
- The capture weights script (capture_weights_sop.py), the ROM table values (range_of_motion.py) and the joint centring limits (center_joints.py) carry this rodent's own piece names, joint names and values.

### Range-of-motion table (from examples/houdini/h22/range_of_motion.py, header and comments)
- Houdini 22.0.466. The table was written per channel, in control values, with a basis (paper or estimate) per row, then shown to the animator, approved and applied as lock limits (controls.py).
- Shoulder Y was capped at +85 instead of +90: +90 is the lock of the middle axis of the XYZ rotation order. The animator picked the lower value.
- Spine: a first proposal of +-40 per joint over pelvis + 4 spine joints summed to +-180 and the body bent backward into a ring. Final sums: forward 160 (curled up, sleeping), backward 70, sideways +-86, twist +-63; checked on images.
- Tail: +-90 per joint on 12 joints made a spiral. Final: base joint +-90 (Z) / +-60 (Y), the other joints +-25 (sum about 365); the tail pose uses up to 25.
- Neck + head sums: turn +-110, sideways +-75, down 110, up 100.
- Rest pose of the rig: elbow bent 7 degrees, knee bent 115 degrees (inner angle 65), ankle inner angle 67. The planted-paw pose uses wrist pronation 152 and bend -60. The running poses already used 160 degrees at the hip (Z -65..95). Jaw poses use 18 degrees.

### Own arm IK/FK instead of the Limb component (from examples/houdini/h22/arm_ikfk_sop.py, header comment)
- Houdini 22.0.466: the Limb component did not create the elbow FK on this skeleton ("Failed to parent L_shoulder_fk to L_shoulder_fk"), with a joint list, with tags and with a clean guide. Built by hand with rig::TwoBoneIK, same mechanism as the Limb graph.
- Pole attached to the hand target (the Limb default) fell on the shoulder-hand line in a common arc in front of the body and the arm flipped 176 degrees in a sweep test. Fix: pole attached to the chest, 7 cm behind the elbow on the bend plane.
- The IK hand needs the same rotation order as the FK wrist (ZYX); with another order the same (twist, deviation, flexion) values gave a different rotation than in FK (measured by the wrist IK test).
- Gear control: 3 cm was too big on this ~20 cm rodent; about 2 cm used. Placed in front of the shoulder it fell over the snout in the 3/4 view; moved 6 cm outward and 6 cm back.
- Palm pivots: the pad (heel) and pinky-edge pivots came out with reversed direction on one side; turned 180 degrees on Y so positive is the useful motion on both sides (measured by the paw IK test).
- Finger roots in IK: pinning their position to the ground made the hand drift up to 1.4 mm (the 4 roots are not on one line) and FK could not copy that; kept the FK local position and only the rotation follows the finger control.

### Final weights pass (from examples/houdini/h22/capture_weights_sop.py)
- Houdini 22.0.466, Joint Capture Biharmonic as the base.
- The trunk-to-arm transition of the biharmonic capture was short: the shoulder bent in facets (flipped faces) on all fours, above the head and when running. Fixed with smoothing on a ring around the shoulder (full 4.0 cm, zero 7.5 cm, 60 iterations); the ring first reached the elbow and spoiled its bend, so it stops at half the next bone.
- Mouth (method taken from the DOG-B rig): the automatic capture gave up to 49% jaw to the upper lip, which dropped 11-22 mm with the mouth open. A first fix by distance to the mouth center left the nose with 55% jaw and it dropped too. A geodesic distance that could cross the mouth pocket made the nose drop 39 mm with the mouth at 30 degrees. A geodesic limit of 8 cm left the eye without a distance and it went to 50% jaw; 25 cm covers the head. Classifying roof and floor of the pocket by a plane got 26% of the walls wrong; the surface normal works. Without a height lock (skin 1.5 cm above the mouth line goes to the head) the lower eyelid dropped 7-15 mm.
- Eyelid corners: the corner threshold 0.5 used on the dog rig (DOG-B) left 15-17 rays hitting the eyeball at the inner corner with the eye closed; 0.15 left 0, with the same stretch.
- The biharmonic capture gave hip weight to the flank up to the armpit, and the R hip skin moved with the L hip (leak up to 57 mm).
- Hard pruning by closest bone (keep only the owner bone, parent and children) created seams: stretch 4-6x, points moving 160 mm. Turned off until there is a smooth method.

### Forearm twist ramp by thickness (from examples/houdini/h22/capture_twist_sop.py)
- Houdini 22.0.466. The forearm is 66 mm long with only 5 skin rings of 14 points. With the wrist at X 170, the old hat-function ramp rotated the rings 7 / 76 / 124 / 141 / 164 degrees: 69 degrees on a single face, between the ring next to the elbow (held by the half-rotation joint) and the middle ring. The crease (230 mm in the diagnostic's measurement) sat there, not at the wrist.
- Fix: target rotation grows with the integral of dt / radius from T0 = -0.15 (elbow skin) to the wrist.
- A fixed band of t split a ring in half (half at 12 mm radius, half at 20 mm); the profile is now taken per ring.
- Verified: the Houdini 22 Twist component puts the joints at t = 0, 0.25, 0.5, 0.75 of the spline; X 70 gives 0 / 17.5 / 35 / 52.5 degrees.

### Spine FK / spline switch (from examples/houdini/h22/spine_ikfk_sop.py)
- Houdini 22.0.466. The animator chose an FK / spline switch for the spine.
- The middle control space built from parameter links came out with the old space after a switch by real click (18 mm error): the native callback inversion (setControlXforms / rig::ControlRigExtract) uses the old parameters. Built from the control xforms (parenting) instead.
- The fixed-length spline measures along the curve: on a strong curve the straight distance between joints shrank by up to 1 mm and the FK could not copy it. From spine2 on, the spline gives only rotation and the local position stays at rest.
- The rest tangents make the curve pass through the 4 joints within 0.02 mm.

### Controls and limits (from examples/houdini/h22/controls.py)
- Houdini 22.0.466. A limit with parmname "L_elbow_r" (the promoted parameter) was stored but off in Animate; parmname "r" (the TransformObject port) makes the property "min_lock:r" that Animate reads.
- Eyelid limits measured with rays: the upper eyelid alone covers 100% of the eyeball at 70 degrees and overshoots at 110; limit 80. Lower eyelid up to 35.
- Without flipping the shape offset sign on R, the R eye disc sat behind the eye, inside the head.
- Foot IK plate drawn at the measured middle of the sole: 15.7 mm outward, 50 mm forward, 28 mm down from the ankle.
- Colors chosen: L blue, R red, center yellow (light = FK, strong = IK).

### Spaces (from examples/houdini/h22/spaces_sop.py)
- Houdini 22.0.466. The animator chose two spaces per control with the native callback (hand world/chest, foot world/cog, head rotation neck/world).
- Star switch at scale 0.05 became a tiny dot in Animate; 0.16 used.

### Joint centering (from examples/houdini/h22/center_joints.py)
- Maximizing the clearance in the palm pulled the finger bases to the middle; they are now moved only along the palm normal.
- The pinky MCP sat 1.7 mm from the lower edge of the hand. The index finger line picked up thumb points and its MCP ended 3.3 mm ABOVE the top skin of the hand; moved down to 3.5 mm below it and centered with a 6-ray test.
- The inside test by rays failed near the thumb, where the model's skin crosses itself; the closest-face normal test is used.
- The ear is solid with the shell on the outside: the center of a slice falls on the shell, so the point of largest clearance in the slice is used.

### Capture shapes on the trunk (from examples/houdini/h22/capture_shapes_sop.py)
- Houdini 22.0.466, SideFX method with capture geometry shapes. Aim: stop the hip and arm from taking belly, flank and chest (the 57 mm leak above).
- The side ray hit the arm in T pose (chest, neck) and the thigh: half-width capped at 3.5 cm. At the pelvis height the back ray goes into the tail, so the pelvis shape copies spine1 at 0.8 size.

### Reverse-foot pivots measured on the sole (from examples/houdini/h22/leg_ikfk_sop.py, comments)
- Houdini 22.0.466. Pivots measured on the sole of the left foot (x, y, z): heel (0.0775, 0, -0.0543), toe tip (0.0924, 0, 0.0569). Outer edge at x 0.1229 and inner edge at x 0.0607, both at z 0.0131.
- The sign of each pivot axis was chosen so that a positive value is the useful motion on both sides (heel lifts the toe tip, toe tip lifts the heel, edges roll the foot outward and inward).
- The pole formula taken from the arm put the knee pole below the bent leg, so the knee pointed the wrong way. The leg needs its own pole placement in front of the knee.

### Eyelids that slide on the eyeball (from examples/houdini/h22/eyelids_sop.py, comments)
- Houdini 22.0.466. Eyeball radius 12.6 mm. The skin edge of the eyelids sat inside the eyeball radius: 9 mm at the top, 6-7 mm at the bottom. Turning the lids around the eyeball centre made them cut through the eye.
- Fix: the lids turn around the eyeball centre and also scale from it. The scale takes the edge out to the eyeball radius + 1 mm early in the closing (up to FRACTION 0.3 of the closing angle), then the rotation slides the skin over the eye. Closing angles 100 degrees (upper) and 35 degrees (lower); maximum scales 1.45 (upper) and 1.30 (lower).

### Render layers (from examples/houdini/h22/render_layers.py, comments)
- Houdini 22.0.466. Putting the mesh edges and the bone tubes in one merge made OpenGL draw "capsules" on the arms that do not exist in the geometry. Fix: each layer (SOP node) is rendered alone and the images are composited in order.
- Transparency kept geometry from the previous render. Fix: a new OpenGL ROP for each view, with transparency off.

### Twist root by swing-twist (from examples/houdini/h22/twist_swing_sop.py, header and comments)
- Houdini 22.0.466. The LookAt of the Twist component flipped by 90-133 degrees with the arm raised 90 degrees forward.
- Codman's paradox: measured from the A pose, the false twist was 46 degrees in the run, 103 degrees with the arm up and 12 degrees on all fours. Measured from the T pose, bending the hanging arm forward gave 70 degrees.
- Fix: swing-twist decomposition against a reference direction, with TWIST_REF -70 (the reference turned 70 degrees from the T pose, near the arm hanging down).

### Zero pose and rotation order of the controls (from examples/houdini/h22/zero_and_order_sop.py, header and comments)
- Houdini 22.0.466. The shoulder zero was first set at -70 (arm hanging down). It was changed to -45 (the A pose), by the animator's decision on the zero pose.
- Rotation orders: default XYZ (main bend Z outermost) on limbs, spine, tail and fingers; ZYX on the wrist (forearm twist outermost) and on the pelvis; XZY on root and cog (turning outermost).

### Half rotation on bend joints (from examples/houdini/h22/half_rotations_3d_sop.py, comments)
- Houdini 22.0.466. Above about 120 degrees of bend the quaternion changes sign. Raising it to the power 0.5 then took the long way round, and the half joint jumped 180 degrees.
- Fix: put the quaternion in the same hemisphere as the identity (w >= 0) before taking the half.

### Pose checker on the wrist (from scripts/common/check_pose.py, comments)
- Houdini 22. The hand axis sat 13.6 degrees off the forearm axis. Measuring the wrist twist around the hand axis made a pure forearm turn read as a false bend of the hand. Fix: on the wrist the twist is measured around the forearm axis (elbow to wrist).
- With the bend measured on the rest axes, a large twist swapped flexion and deviation: 45 degrees of flexion with 94 degrees of twist read as deviation. Fix: the bend is measured in the frame already turned by the twist (D = S · T).

### Reloading the character in the animation scene (from scripts/houdini/refresh_scene_char.py, docstring)
- In Houdini 21 the stash of apex::sceneanimate kept a full copy of each character, so rig changes did not show in Animate until the character was swapped.
- In Houdini 22 the stash keeps only the animation and the rig comes live through the input. The script finds nothing to swap. Checked on an animation scene.

## ROD-B

### Paw roll switching pivots mid-roll (from SKILL.md, rule 8 "One part, one control")
- Blender 5.2.2, walk: switching pivot in the middle of the paw's roll dragged the claws up to 2 mm below the ground and forced the paw to be lifted 29 mm in the swing. Keeping the roll on one pivot, from contact through lift-off and swing, fixed it.
### Rest pose (from SKILL.md, "Rig ready")
- Blender 5.2.2: difference to the rest skeleton about 0 mm with all controls at zero.

### Stance wrist with noisy marks (from references/method/blocking.md, "E4. Build the keys")
- Blender 5.2.2; in stance the wrist oscillated 0 → 11° → 0 → 11° following noisy marks; a monotonic regression (only rises in stance) fixed it.

### Thick paw (from references/method/blocking.md, "E4. Build the keys")
- Blender 5.2.2; the rig paw is thicker than the video's; in the swing the paw had to rise as the skin asked, toe bend from the knuckle → tip distance.

### Mirrored half cycle (from references/method/blocking.md, "E4. Build the keys")
- Blender 5.2.2; without averaging the body channels with the mirrored half cycle, the right-front elbow jittered 34° → 49° → 40°.

### Independent measurement of the blocking (from references/method/blocking.md, "E5. Check")
- Blender 5.2.2; stance sliding 0.000 mm/frame between keys against 10.4 mm/frame per frame in stepped blocking. The measurement by a session that did not animate found drag on lift-off, 24 toe keys beyond the limit (the rig clamped 2°) and the right-front touch at 1.17 mm above the ground.

### Video breakdowns in the swing (from references/method/polish.md, "Keys")
- Blender 5.2.2; with one breakdown from the video per interval, the paw stopped and started at each key (0–5 mm/frame); without them, the left-front paw dropped from 40 to 22 mm/frame peak speed and from 79 to 28 mm/frame² acceleration.

### Lift-off on the tip rotation (from references/method/polish.md, "Pose pitfalls")
- Blender 5.2.2; an abrupt lift-off in the front tip rotation (straight-line tangent on the rotation), found by an independent measurement.

### Generated reference slides the paw (from references/method/polish.md, "Physics after the curve, checked every 1/4 or 1/2 frame")
- Blender 5.2.2; the video's paw moved 17 to 7 mm/frame in stance against a still body; swing marks up to 10 mm off the straight line; without the join, the paw reached the ground 3× faster than the treadmill.

### Leaving the ground (from references/method/polish.md, "Physics after the curve, checked every 1/4 or 1/2 frame")
- Blender 5.2.2; independent measurement: ~1.75 frames at 0.3–1.1 mm from the ground while moving 11–19 mm/frame (toe drag on lift-off).

### One pivot per rotation, second rig (from references/method/polish.md and methods-under-test.md)
- Blender 5.2.2; tip pivot at lift-off and paw pivot in the swing took the claws up to 2 mm below the ground and required 29 mm more lift in the swing; keeping every positive rotation on the tip pivot solved it. This confirmed the rule on a second rig.

### Generated reference, second round (from references/method/generated-reference.md, several sections)
- Blender 5.2.2 prints, same camera, same palette, same prompt word for word, video generator A, 480p 6 s: 2 of 2 taken over by the references. One: profile and four leg colors right from frame 1 to 70, cut to the right profile at frame 71 (good stretch ~2 cycles). The other: starts on the right profile, passes the front 3/4 and reaches the print only at frame 118. Combined with the first round: 2 good out of 5. The video-check script caught both (frame-1 IoU 0.50; wall jump at frame 71). In another video of generator A, 29 jumps at frames ≡ 1 and 3 mod 4.
- Near hind leg brightness step ~0.1 in the render (12 px bands) against 0.30 in the palette.
- Tail with 10 segments and 12 rings: reading by the rings made the index jump near the low-contrast base and the 1st point jump 180 px; a root at a fixed image column slid ~50 px between keys. By fraction of length from the anatomical root: jumps of 3.8 px at the root and 10.2 px at the 1st point between neighboring frames (x2 upscale).
- Palette without converting to linear: body 204/138/92; converted: 221/98/52, and the blue forearm 94/110/255 against 90/106/255 in the Houdini print. Weight threshold > 0.3 on humerus and thigh: 263 → 326 faces on the left leg, and the elbow boundary showed in profile. Light calibrated against the approved print (ground 219, wall 161, checker 214/128, minimum shadow 27–40) with sun 7.24 and ambient 0.052. Per-face paint stair-stepped ~10 px at 720p, ~4 px at 480p.
- Video generator B (local, keyframes only; first/last guides at 1.0, prompt enhancer off, 864×480, 6 s, 24 fps), first video: frame-1 IoU 0.97, profile throughout, no cut, camera ≤ 0.16 px, 0 jumps (no double step). Walked in a pace (same-side legs lifting together at frames 11, 27, 59, 75), swing in 2–3 blurred frames; far hind leg right color (frames 41–47); magenta bleeding onto the near front leg in some frames.
- Video generator C (local, takes loose references; 4 images + 2 guides), one generation: frame-1 IoU 0.96, no cut, camera ≤ 0.23 px, all four legs in the right color, 0 jumps, 0 repeated frames. Judged viable (colors kept, fluid); the animation continued with generator A. Far front leg and near hind leg moved forward almost together (footfall to be checked).

### Finger section by rays (from references/method/anatomy-and-joints.md, "Prepare the mesh for measuring")
- Blender 5.2.2; 0.7 mm slices oscillated 0–12 mm; by rays ~9–12 mm, jumping to ~20 mm where the finger enters the palm (MCP/MTP). Done by a project script.

### Quad Remesh landmarks (from references/method/anatomy-and-joints.md, "Landmarks the geometry gives")
- Only one valence-3 pole under the thigh helped at the knee.

### Joint position by deformation (from references/method/anatomy-and-joints.md, "What the mesh does not show")
- Blender 5.2.2; 11 hip and 8 knee positions; tucked thigh 113 → 11 crushed faces, paw in the air 200 → 122.

### Inward normals (from references/method/anatomy-and-joints.md, "Check")
- Blender 5.2.2; mesh brought from Houdini by arrays had inward normals: 97 of 97 joints reported outside the skin.

### False twist on fanned toes (from references/method/limits-and-twist.md, "3. Range-of-motion table per character (required before animating)")
- Blender 5.2.2; false twist of 11–24° on the toes with the paw roll control at 27–50°; the fifth toe, most spread, gave the largest number.

### Zero-sum fill and loose pieces (from references/method/deformation.md, "Clean and limit the weight per region"; "Loose pieces rigid on one joint")
- Blender 5.2.2; filling zero-sum vertices from neighbors before normalizing, and automatic weights on a body-only copy with pieces by rule: 0 vertices without weight.

### IK-only legs, FK-only tail (from references/method/ik-fk-controls.md, "Structure per limb")
- Blender 5.2.2; legs IK only, tail FK only, chosen for this rig; the deformation copies the existing mode directly.

### Full reverse foot added late (from references/method/ik-fk-controls.md, "Reverse foot and planted paw")
- Blender 5.2.2; the full reverse foot was not in the first Blender rig and had to be added on an already animated rig, which is why it is now required from the first version.
- Edge order inner > outer passed the test in the rebuild.
- Pivot test in the rebuild: 0.000 mm on bone and skin at the edges and the tip; wrong side 0.000 mm.
- First Blender rig: front heel slid 0.54–0.62 mm on the skin at −30° because the pad mixes forearm weight; restricting the pivot point to skin with ≥ 0.9 hand weight gave 0.5–0.7 mm and, on the R hind foot, a point 6 mm above the ground. Weight, not pivot.
- Asymmetric mesh: L/R contact difference 0.60 mm in the first Blender rig; 2.2 mm in the rebuild, with the R front sole 55 mm and the L 63 mm.
- New pivots inserted between existing controls with neutral zero: blocking against the reference 0.00076 mm (first Blender rig) and 0.00079 mm (rebuild).
- Claw slip without a tip pivot, r = 35 mm: 1.16 / 2.58 / 4.54 mm at 30 / 45 / 60°; ≤ 0.5 mm needs a key every ~19° of rotation. With the pivot: 0.000–0.001 mm at every quarter frame (before: up to 0.47 mm per 19°).

### Separate fingers (from references/method/ik-fk-controls.md, "Reverse foot and planted paw")
- Fingers following only the paw rotation: tips moved 6.0 mm with the ball at +20°. Following the metapodial tip position plus the paw rotation: 0.000 mm.

### Add-on installed but disabled (from blender/INDEX.md, "Connection")
- Blender 5.2.2 opened with the MCP add-on installed but disabled: `addon_utils.check` gave `(False, False)`, no tab and no auto-start. It had to be enabled in Preferences.

### Pose checker through the adapter (from blender/INDEX.md, "Pose checker")
- Blender 5.2.2; 30° on one axis: `DEF-neck1` +X → flexion 30.000, twist 0; `DEF-neck1` Y → twist 30.000, bend 0; `FK-middle1.L` +X → flexion 30.000 (Y stopped at the rig limit). The other turns stopped at the rig limits.

### Mesh from Houdini by arrays (from blender/anatomy-and-joints.md, "Bring the mesh from another program")
- Blender 5.2.2; mesh brought from Houdini as arrays arrived with inward normals: 97 of 97 joints flagged "outside the skin"; all inside after `flip_normals()`.

### Mesh measurement (from blender/anatomy-and-joints.md, "Scatter points and cast rays"; "Skeleton image"; "What the mesh does not show")
- Blender 5.2.2; ~400k samples by area in numpy + `BVHTree` rays (6-ray clearance, cross-section by rays, fingers by cross-section). Skeleton sheet rendered in Workbench (mesh X-ray 35%, joint spheres, 1 cm ruler) read well. Moving a bone and redoing the whole skin took ~2 s.

### Automatic weights on a mesh with loose parts (from blender/deformation.md, "Automatic weights"; "Loose pieces rigid on one joint")
- Blender 5.2.2; bone heat on a copy of the body only (one closed island, 0 non-manifold edges), weights returned by original vertex index: 1.4 s. In numpy: eye and whiskers 100% head; nail rigid with the skin weight at its root; ear fur with the weight of the closest skin vertex; vertices with zero sum (only ear fur far from the flap) took a weighted neighbor's weight.

### Key API and limit cutting (from blender/animation.md, "Key API", "Record the blocking", "Blocking pitfalls")
- Blender 5.2.2, walk polish: `fcurve_ensure_for_datablock` + reconnecting the action made `frame_set` evaluate correctly, also at subframes.
- 24 toe keys at −12° with a −10° limit on phalanges 2 and 3, at landing: the rig cut 2° silently.
- `runpy.run_path` global created later by a function (`REST_LOC`) only appeared in `function.__globals__`.

### Review render speed (from blender/animation.md, "Review images")
- Blender 5.2.2; EEVEE 0.24 s per frame at 1280×720 (Workbench 0.08 s); 18 profile frames + 128 close-ups of 360 px in 20 s.

### Ground contact check speed (from blender/animation.md, "Blocking polish: breakdowns and spline")
- Blender 5.2.2; skin against the ground from the evaluated mesh at subframes: ~0.7 s per cycle of 73 samples on the 4 paws.

### Legs IK-only, tail FK-only (from blender/ik-fk-controls.md, intro and "IK-only limb and loose digits")
- Blender 5.2.2; legs built IK-only and tail FK-only for this character, no switch. pole_angle −90° exact on all four (knee and elbow 0.000 mm from rest); Limit Distance stopped the wrist at 124.43 mm (radius 124.43); paws held to 0.0001 mm with the cog going down, forward and rolling; mirror of the controls 0.0001 mm.

### Loose digits (from blender/ik-fk-controls.md, "IK-only limb and loose digits")
- Blender 5.2.2; `MCH-digits` with Copy Location from the tip of `MCH-hand_aim`: ball +20°, tips 0.000 mm, wrist lifts 9.9 mm; with reach limited, digit base stays on the hand (0.000 mm). Before, with the DEF bones copying only the FK rotation, the tips moved 6.0 mm.

### Full reverse foot (from blender/ik-fk-controls.md, "Reverse foot and planted paw")
- Blender 5.2.2; first rig with heel and toe tip only, rebuild adding edges and toes; controls and measurements recorded in a rig table and JSON files.
- Pivots at each paw's exact contact: L and R differ by 2.2 mm in the rebuild. Front pivots taken to the rig rest by subtracting the `IK-paw` translation: front drops 6.2 mm (L) / 6.0 mm (R).
- Sign check by the method rule: passes (heel, tip, toes same sign both sides, useful heel = −X; edges flip L +Y / R −Y as Symmetrize gives, Paste X-Flipped handles it).
- All four paws: tip +30° claw 0.000 mm, wrist lifts 31.2 mm, ankle 34.4–34.8 mm; heel −30° on the bone 0.000 mm, toe tip lifts 26–27 mm (front) / 26–30 mm (hind), on the skin hind 0.02–0.05 mm; edges at 20° the other lifts 18.7–22.3 mm; toes −30° tip lifts 16.1 mm (front) / 17.0 mm (hind), hand and foot 0.000 mm.
- New bones inserted between `IK-paw` and `IK-ball` with identity rest: the existing walk action stayed valid.

### Range-of-motion table moved from Houdini (from blender/limits-and-twist.md, "Table from another rig or program")
- Blender 5.2.2; rest elbow bend 57° (43° on the first Blender rig) and knee 66° (99° on the first Blender rig); new ranges elbow X −55..95, knee X −46..89.
- Converting the per-control table: 13 entries with no bone in the rig (`L/R_ball` and 11 tail entries). Tail with 12 segments in the table and 10 in the rig: the table's `tail10` matched the rig's `DEF-tail10` (a different stretch) with no warning.
- Digit roots in a fan: digits held by `MCH-digits` with `IK-ball` turning in X; `toe5` gave the largest number. No control twists those digits (Y = 0 in every key) and the close-ups showed no twist.

### Rotation limits (from blender/limits-and-twist.md, "Rotation order", "Rotation limits")
- Blender 5.2.2; FK controls built with `'XZY'` and Limit Rotation `euler_order = 'XZY'`, local space, `use_transform_limit`: head asked for 70° stopped at 40.0°. MCH-IK bones with `ik_min/max`, Y and Z locked on elbow and knee. Wrist and ankle not limited at the end of the IK chain.

### Tail in FK (from blender/creatures.md, "Tail: curve with curve/FK switch")
- Blender 5.2.2; tail FK-only.

### Blender matrices for the pose checker (from scripts/blender/checker_matrices.py, docstring)
- Blender 5.2.2. With the default swing-twist settings of the checker, a 30-degree rotation on one axis read correctly: DEF-neck1 +X gave flexion 30.000 and twist 0; Y gave twist 30.000 and bend 0; FK-middle1.L +X gave flexion 30.000. The other rotations stopped at the rig's limits.

### Range-of-motion table stored per control (from scripts/blender/per_control_table.py, docstring)
- Blender 5.2.2. The range-of-motion table of this rig was stored per control, in control values on the Houdini axes, not per bone and motion. The converter was written to run the walk check with the common checker: it maps each control to its DEF bone, takes the parent from the rig, and reports the table entries that have no bone.

## RAT

### Plantigrade paw orientation (from references/method/orientation.md, "Cases that do not follow the general rule")
- Houdini 22.0.466; rat (*Rattus norvegicus*) rig. Flipping bend and third axis on wrist, ankle, toes and tips: rest and mirror 0.0000/0.0004 mm. The animator first read the dorsiflexion as broken, then approved it.

## GOAT

### Generated model (from references/method/generated-model.md)
- 2×2 reference sheet, then multiview generation (~10k quads). The sheet had the legs straight and vertical: bend ratio 1.08 (front) / 1.10 (hind). The user chose not to lower the body (a goat stands with nearly straight legs), but no options with a descent × rise table were shown. The scale was set by a breed minimum (withers 0.76 m) instead of asking, the hind hooves floated 6 mm until much later, and the long cannon bones (+36% and more against the real metacarpus/metatarsus) were not flagged as over 15%.

### Way of working (from SKILL.md, rule 6)
- Houdini 22.0.466; goat. Stopping at every rig step made the user approve things they could not follow (axis orientation, the "joint or weight" list); after step 4 the user asked to go on to the complete rig and check it at the end. Later, after approving the body sway of the blocking, the recording of the keys stopped with a long report and nothing new to see, and the user asked why the process stopped.

### Pivot where the part is grabbed (from SKILL.md, rule 8; references/method/ik-fk-controls.md, "Visible controls"; references/houdini/ik-fk-limbs.md)
- The user went to animate the hoof IK and its gizmo was at the carpus: the Foot put `Ankle_ik` on the joint tagged `ankle`, 238 mm (front) and 301 mm (hind) above the hoof. The audit found three more: COG 161 mm behind the center of mass (it rotated around the croup), main 166 mm off the middle of the hooves (turning the animal made it walk in an arc), and a scapula FK ring drawn 86.5 mm from its pivot. After the fix (pivot moved, rest local of the direct children compensated): 82 of 82 controls within 15 mm; rest 0.0000 mm; switch, mirror and channels unchanged.

### Automatic + manual pole (from references/method/ik-fk-controls.md, "Pole and reach"; references/houdini/ik-fk-limbs.md)
- Before: both poles were children of the root; the front one sat 19 cm behind the elbow and 67 mm inside the belly (the user thought there was no pole); neither followed the body or the hoof. On an older rig, animation by script had sent the poles far away, in the way of manual adjustment.
- After (automatic + manual): rest 0.0000 mm; distance to the line constant (160/197 mm) with the hoof walking, the COG lowered and the main turned; the leg plane turned 94–99% of the hoof's turn; 10 cm of manual offset moved the elbow/knee ~40 mm, also with the hoof displaced; mirror 0.0000 mm; real switch 0.030 mm. At 1.5 segments the four poles met in the middle of the belly; 1 segment kept them apart.

### Chain in one direction (from references/method/orientation.md, "Chain in one direction")
- With Orient Joints in Plane per trio, the bend axis alternated along the leg (scapula +X, shoulder and elbow −X, carpus +X; knee +X, hock −X in world space). Flipping Y/Z on the hoof, as for a plantigrade paw, made it worse. The user rejected it: rotating the chain together must turn every joint the same way. Fixed with a wrangle that turns 180° around X each joint whose Z pointed away from world +X; the audit then passed dot(Z, parent Z) > 0 and dot(Y, parent Y) > 0 (only the tail has Y opposite to the pelvis's, as expected).

### Body motion and a steady head (from references/method/blocking.md, E5)
- The trot blocked from the generated video had only legs and bounce; the user liked it but found the body stiff, and asked for more motion still in the blocking. Sway layer: chest shifted 10 mm toward the supporting front leg and rolled 2.5°; pelvis shifted 12 mm toward the supporting hind leg and rolled 3°; COG tilted ±1.2°; neck lagging 1.5 frames (±4°); tail dragging the pelvis (±10–14°).
- In the polish the user found the head bobbing too much: 60 mm up and down, almost all from the body's bounce (chest 48 mm); reducing the neck alone gave 58 mm. Solving the neck for half the amplitude (30 mm) looked too still and made the sideways motion (26 mm) stand out; 0.75 of the amplitude (45 mm) with the neck's sideways turn halved (14 mm) was approved.

### Reading a video with hooves in another color (from references/method/generated-reference.md, section 5)
- `video_check.py` on two generated trots: double step found (0.53 and 0.79), period 13 and 19 frames. The hooves are not in the color of the leg, so the touches it reports are those of the leg above and the gait name is unreliable; the script now says so.

## RAC

### Thresholds copied from the dog (from references/method/scale-and-structure.md)
- Houdini 22.0.466; raccoon, withers 0.30 m. Copied as they were, the dog's numbers failed on the small body: a pole "≥ 5 cm outside the skin" put the hind pole under the floor (the rig used 2.0 cm); a leak radius of 20 cm reached the paw of the leg being bent; `suspicious_angles.py` flagged the rest zigzag of every leg in every pose (shoulder ~82°, elbow ~71°, knee ~75°, hock ~107°), so it was read by hand against the rest.
- The ankle: "near 90° for a plantigrade" did not fit (the shin slants forward with the sole flat), and a human dorsiflexion ceiling (20°) would have blocked the walk; the range of motion came from dog goniometry, marked as such.
- Rotation speed: the video raised the hind heel ~48° in 3 frames, 22.8°/frame at the hind ball against the dog's ~21°/frame alarm. Spreading the rise over 5 frames gave 13.7°/frame. Scaled by size (√(0.55/0.30)), the dog's alarm is ~36°/frame for this body at 24 fps (the ~28 used at the time took the dog's value as measured at 24 fps; it was 30).
- Support: in a later trot on the same body, the hind soles rested on the floor (0.08 mm) and the toe pads stayed 4.3 mm (high mesh) to 4.9 mm (low) above it, already in the still model. Contact measured on the pivot passed; only the reviewer, measuring the mesh, saw the toes in the air in every stance. Hence the "Support check" before the skeleton.

### Gait and keys (from references/method/quadrupeds.md, "Locomotion for animating"; references/method/generated-reference.md, section 5)
- The chosen video walked as a pace (same-side pairs), which the skill treats as a generator error on a dog; for a raccoon it matches the species (tracking guides). Blocking needed 12 keys (a phase change every 2–4 frames with four paws), not the dog's 8.
- Body sway had no raccoon data: the dog's starting values were used and stated as such.

### Blender rig, test 4: switch with loose digits and mode per part (from references/blender/ik-fk-controls.md, "Mode per part")
- Blender 5.2, new rig from the generated mesh, five loose digits per paw. IK→FK snap exact (0.0001 mm) on all four legs; FK→IK left 1.07–9.81 mm and 4.2–14.1°, because the hand-to-digits relation went only to a ball that turns on X. The gate A of the autonomous mode made the switch blocking and stopped the rig there. The user decided: in Blender, one mode per part by default (legs IK only, tail FK only), with a switch only where an action needs both.

### Autonomous mode that kept asking (from references/method/sessions-and-autonomy.md, section 3)
- Test 4: "only the user releases a blocking item" sent the user the skin leak twice, a switch failure stopped by a wrong failure type, and each decision again because a session does not take another session's message as the user's approval. Several questions in the first hour. Since then, in autonomous mode the sessions decide (the coordinator, by a fixed table, PROVISIONAL), and the user sees the lists at the stop point.
- Test 4, end: both rigs reached milestone A in both programs, but no reviewer, video or animation session ever opened. The coordinators were woken by other sessions' messages, and in such a turn the app refused to start a session; both asked the user for "any message" at each gate, and the test was stopped there. The video subagent ran ~40 web searches inside the video job and wrote no research file. A test the day before, with only "go on alone" and no gates, moved faster but approved its own work. Hence: sessions opened in the first turn, everything later as a subagent of the coordinator (the reviewer too), BLOCKING only for a very critical error, one path on failure (2 attempts, search the skill's record then official sources, one different approach, best version PROVISIONAL), a 15-minute limit on any question to the user, and the type of failure as a note that never stops the path.

### Skin as a blocking item stopped both rigs (from references/method/sessions-and-autonomy.md, section 2)
- Test 4, autonomous mode: gate A had the skin leak as BLOCKING with the final-skin threshold (≤ 1.5–1.6 mm beyond `leak_far`). Both rigs stopped there (Houdini: 28.8 mm and 36 inverted faces in the hind-paw-forward pose; Blender: 36.1 mm, a fix attempt made it 60.4 mm), and the reference video, which only needs the IK and the reverse foot, waited in line behind the whole gate. The user's rule: the skin never blocks; a skin that works on average is enough, and it is fixed at the end.

### Contact in FK and the generator rhythm (from references/method/blocking.md, "IK or FK: decide per part, in each animation"; references/method/polish.md, "Keys" and "Curve"; references/method/generated-reference.md, section 6; references/houdini/animation.md, "Record the blocking")
- The clip was keyed in FK (the user's choice at step 0). The skill assumed IK on the planted paw, so every stance frame was solved by script: two-bone solve in the leg's plane, then a position pass on the contact joint, measured on the mesh. With one key per stance frame and the slope from the same solve at ±0.1 frame, slip in stance stayed at 0.01–0.09 mm; with the slope from the monotonic cubic it reached 3.2 mm.
- `scene_keys.py` failed on a Scene Add Character node with a name other than the default (the packed character is `_<node name>.char_Base`), and `clear_all` set every IK/FK switch to IK: the first recording of the FK clip came out with no switch channel and would have played in IK.
- The jump threshold (> 1.8 × the median change) missed the double step in 4 of 4 videos of generator A; the autocorrelation of the change showed it as a peak of 0.84–0.87 at lag 4.

### Sessions, self-approval and parallel work (from references/method/sessions-and-autonomy.md; references/method/review.md)
- Rig and animation ran in two autonomous sessions, with a third coordinating. The rig session reached 150–360 thousand tokens of context per call and compacted six times, rereading the skill after each one (about 144 thousand tokens of skill files over the job); the animation session, about 93 thousand.
- Where a number and a script had been written before, the sessions decided well (body descent, choice of the video stretch, a blocking with 10 criteria and 0 failures after 3 rounds). Where the skill asked for the user's ok, they approved themselves: defaults for the scope, "nothing critical" in the anatomy, a range-of-motion table applied with `"approved": false`, a skin item delivered marked NOT PASSED. In the polish, a landing criterion was loosened after it failed and still failed.
- An outside measurement by a subagent caught real problems in the blocking, and also raised a false alarm (fused claws counted as missing toes).
- Parallel work held: the blocking was built on the first rig version while the rig redid the skin, and moved to the new version with no loss. The risk showed too: a later version changed the direction of the chest and pelvis rotation (a contract change); no key used those channels.

### Token use in the autonomous mode (from references/method/token-budget.md; references/method/sessions-and-autonomy.md, section 1)
- Houdini 22.0.466 and Blender 5.2, both programs at once: 2 coordinators, 4 sessions (rig and animation per program) and up to 6 subagents. Counted from the session transcripts, weighting input 1, cache write 1.25, cache read 0.1 and output 5 (the price ratios): the first 16 minutes spent about a fifth of a 5-hour window of a personal plan.
- Floor: the first call of each session and of each general-purpose subagent was 100–128 thousand tokens (tools, MCP tools and instructions of several servers, memory and project files, skill list). Two web-only research subagents started at ~4 thousand; general-purpose research subagents of 10–20 searches cost 10–20 times more for the same job.
- Growth: rig and animation sessions went from the floor to 300–366 thousand tokens per call in about 25 minutes (context window 400 thousand). One compaction brought a rig session from 335 to 152 thousand; it was back at 308 thousand 13 minutes later. Cache reads of the whole context on each call were most of the cost; output was about a seventh.
- Waste found: the gait of the species was searched in four contexts (two animations, a rig, the video job); the video subagent polled the generator 10 times every 15 s at ~200 thousand tokens per poll and wrote again the capture suit, print measurement, video check, crop, loop and footfall scripts (70 calls in all). The reads of `cases.md` in this round were by offset and limit (8–12 lines), as the rule asks.
- What worked: the gate-A reviewer on a cheaper model reran every BLOCKING item in its own Houdini process and gave the full verdict in 39 calls.

### Tokens, tests 5 to 7 (from references/method/token-budget.md, rules 1, 3 and 7 to 12)
- Weighted tokens: input 1, cache write 1.25, cache read 0.1, output 5. The 1.25 is the write price of the 5-minute cache; a write to a 1-hour cache costs 2, so where the sessions used it, the writes weigh more than counted here. Counted from the session transcripts.
- **Roles split in subagents (test 6, trot) against big sessions (test 5, gallop), reference video to blocking E6, Houdini:** 15.1 → 7.54 million (−50%); per call ~40 → ~29 thousand (−28%); median context ~250 → 113–147 thousand; one review round in each. Not a clean comparison: another action, and test 5 had a pause that cost ~1.5 million. The floor was ~57% of the cost of test 6, and the animation compacted 6 times.
- **Ready subagent types (test 7) against general-purpose ones (test 6), same job:** 7.54 → 7.04 million (−7%); first call of a subagent 85–90 → 24–35 thousand; no compaction, but contexts grew to 250–300 thousand, which ate most of the gain.
- **Two marking subagents on the main model (test 5, Blender):** 211 calls, 6.9 million, ~12% of the round. They started at the same time as the reading of the video, which chose the stride 17 minutes later; the range changed on the way. The Houdini side had already marked the same clip on another stride: with its files, ~0.5 million instead of ~7.4.
- **A pause longer than the cache (85 minutes, test 5):** 6 contexts rewrote themselves on the next call, 115–253 thousand tokens each, ~1.5 million in 6 calls.
- **Folder:** first call ~104 thousand tokens in a clean folder, ~127 thousand in one with a large memory index and project instructions (probes after test 5).
- **Research:** in test 5 the gait was searched in 4 contexts, 37 searches; two general-purpose subagents started at ~102 thousand tokens, the web-only one at ~4 thousand. In test 6 the research went to `web-fetch`, which has no search: it came back empty and the search was redone in the session (~137 thousand tokens lost).

### Trot from researched footfalls, and what the video gave (from references/method/blocking.md, E1b; references/method/generated-reference.md, section 8)
- Video generator A did not give the gait asked for: a gallop came out as a trot, a trot as a four-beat walk and as a pace (test 6), a trot as a walk again (test 7: Froude 0.10; the body bobbed at 1.94 Hz and the paws stepped at 1.53 Hz).
- The trots were built on footfalls from research and each passed the blocking review in one round. Test 6: 12 frames at 24 fps (2.0 Hz), 0.768 m/s, Froude 0.33, duty factor 0.42. The research pointed to ~1.68 m/s for a trot of this size (an estimate, by the body-mass equation of Heglund & Taylor; Froude ~1.6): the legs of the model do not reach that stride, so the speed is less than half the real one. Recorded, not hidden.
- Double step (1 frame in 5 thrown away), autocorrelation of the change at lag 4: 0.605 and 0.757 (test 5), 0.849 (test 7).
- Test 3: 4 videos, changing the references each time; the sheet with three views gave the best one.

### Review without the window (from references/method/review.md)
- Test 5: a general-purpose reviewer, with a Houdini window, repeated the real click of the switches itself (worst 0.00098 mm).
- Test 7: the ready `reviewer` type has no tool to open Animate, so items 5 and 8 of "Rig ready" were left without a rerun, and the skill did not say whether the earlier click on the same file (same hash) was enough. The proof rule of section 2 comes from this; it has not been used in a review yet.

### Pole clearance in the gallop poses (from references/method/ik-fk-controls.md, "Pole and reach")
- Blender 5.2, new rig, automatic + manual pole built as in `blender/ik-fk-controls.md` ("IK": Copy Location from the IK root and, at 0.5, from the paw; Damped Track to the paw; Locked Track to a side point that is a child of the paw). Distance from pole to leg line: 70.0 mm in all 9 test poses, so the automatic part held in Blender.
- The first placement, at knee height, was 8.7 mm from the skin at rest and went into the body in the tucked pose; moved down to 80% of the root–paw line and 7 cm to the bending side. Clearance then: 35.7–36.7 mm at rest (minimum 27 mm, 0.09·H), but 17.5 mm (hind, front support) and 6.9 mm (front) / 0.3 mm (hind) in the tucked pose of the gallop.
- The user's rule: the pole touching or entering the belly in an extreme pose is not serious (the pole deforms nothing and the animation is keyed by script), so it is QUALITY: measured and recorded, never blocking. Outside the skin is required at rest only.

### The build script on a second animal (from references/houdini/rig-build.md; references/method/generated-reference.md, sections 3 and 5)
- Houdini 22.0.466, plantigrade hind feet, joints placed again from the pictures. The first build failed the hind paw in settle, heel up, tip off and mid-swing, and the switch drifted 15–21° sideways. Two causes: hock, ball and toes nearly on one line gave the toes an unstable bend plane (now horizontal and square to the foot), and the poses were those of a digitigrade (now `"plantigrade"` in `rig.json`).
- After that: 8 of 8 in 37 s and 28 of 28 in 32 s. Bend ratio 1.13 front, 1.27 hind.
- Skin of the thick lower hind leg: 59–60% its own, 26% of the pelvis. Fixed in the script; the shin follows the leg when the paw is lifted. The skin between the inner toe and the front paw still stretches (up to 9×, foot far back): fine weight work, milestone B.
- Suit cut by the weights: no dark upper part, so no edge at the elbow and the knee (brightness step below 0). Cut by the nearest bone: steps 0.21–0.34, edges on the joints. On the fox 0.24–0.42.
- `video_check.py` on a generated run: double step every 4 frames, 0.79 (by hand 0.757); stride 14 frames (by hand 13.3); the wall scrolls 7 px per frame (the same by hand). It first took that even scroll for cuts on every frame; now it compares each frame with the median scroll.

## FOX

### Paw rigid in the swing, passed by the letter of the rules (from references/method/blocking.md, E3 "What can never go to later", E5 items 4 and 8, E6; references/method/review.md; references/method/sessions-and-autonomy.md, section 3; SKILL.md, rules 6 and 7)
- Houdini 22.0.466; autonomous mode. The walk blocking keyed 265 channels at 13 frames. On all four paws `Heel`, `BallRot`, `TiltA/B` and the rotation of the paw in the air stayed at 0 in every key; only `ToeTip` rX moved (30–35°), plus the front `Ball` rX (10.8°). The paw crossed the swing with the shape it had on the ground.
- Each step used a rule that allows something: the open item ("Heel and BallRot: polish, the paws blur in the video") met the letter of E3; E5.4 accepted "a key or a written reason"; the polish rule for secondary body motion was stretched to the paw's own controls; the blur was given as the reason, which is the case the skill tells to solve with anatomy, the mirror or the continuity. In autonomous mode no one replaced the user's ok on the intents, and the coordinator read only the short reports.
- The reviewer passed "essential controls keyed": 243 essential lines of the handoff record, every channel with keys (at the rest value), the 209 still ones each with a written reason. No frozen criterion measured the shape of the paw. The user saw it in the MP4.
- The close-ups of the paws were of the planted paw, where it is flat either way.
- Fix: a closed list of what may go to the polish and of what never may; "still" measured on the values, not on the presence of keys; the shape of each paw measured at lift-off, mid-swing and touch; a reviewer gate on the proposal in autonomous mode.

### The marks were right, the paw was not (second test; from SKILL.md, "Order of priority"; references/method/blocking.md, E3, E4.4, E5 items 4, 8, 9 and 10, E6; references/method/limits-and-twist.md, sections 2, 3 and 5; references/method/quadrupeds.md, "Paw without a Z"; references/method/sessions-and-autonomy.md, section 3)
- Same fox, new rig, autonomous mode, with the fixes above. The walk blocking passed every gate, and the user saw in the side view a front paw in a Z, folded at a single joint, with no twist and almost no reverse-foot roll. The reference with the marks drawn showed the right fold and the reverse foot working.
- What took the pose away from the marks, a little at each step: the range-of-motion row of the toe base was ESTIMATED from dog anatomy ("no fox or dog number found") and cut the fold at 60°, where the reference folded 74–130°, so the animation keyed +30° front and +18° hind; the rig's ball roll was locked at the same table (31°, and no roll the other way), so the settle under load the reference shows could not be keyed and was written down as "the rig does not do this"; "contact before reference" turned the reference's touch (toes one frame before the ball) into a flat touch; the paw in the air was a single 80° rotation at the ankle control, with the heel at 2°; twist was allowed to stay still on a straight path; FK channels under IK carried keys (carpus up to 102°) that moved nothing and still counted as motion.
- The reviewer measured the distance to the marks (mean 17–19° on the toes, up to 102°) but it sat in the MEASURED list; `suspicious_angles` flagged the Z (elbow and carpus in opposite directions, carpus "inverted" at 67° against 38.5° at rest) and the self-review kept it as "the fox folds the carpus in the swing". The shape check passed at 16.9° against 15°.
- The coordinator also asked the user a technical question at the stop point (how much of the body's bob the head keeps), which case GOAT already answers.
- Fix: high-certainty marks are the target of the pose and measured per segment (`marks_match.py`, blocking E5.9); an ESTIMATED row widens to the marks before the first key; a pose the rig cannot reach goes back to the rig; contact is solved inside the marked pose; a front-paw Z fails by script (`paw_chain.py`, E5.10; the fox reference shows no Z in 124 frames); the paw's twist is never NOT USED; each channel's effect is measured in the clip's mode; the reference frame sits next to each paw close-up.
- Result (third test, same fox, a new coordinator that did not know the complaints): the proposal found that the rig could not reach the marked toe fold and sent it back to the rig (new limits from the widened table) before the first key; the reviewer held the delivery once, for the paw sliding between stance keys; the second delivery passed and the user approved the blocking. About 3.5 hours to E6, four review rounds. The marks covered few segments with both ends at high certainty (about 14 per side), so the check by marks held only part of the paw.

### The paw test and the clip scripts, tried on purpose (from references/method/paw-test.md and references/method/blocking.md, E4 and E5)
- Houdini 22.0.466, the rig whose walk was approved: 28 of 28 poses pass, 19–32 s with the 140 close-ups. The evaluated skin against the scene's `sceneinvoke`: 0.05 mm at most, on displacements of 88–163 mm.
- Defects planted on the rig, each one caught: toes locked at half the curl asked, a stride 32–67 mm too long, a paw with no toe control (10 of 28 pass), weights moved to the wrong joint on one paw (22 of 28, flipped faces on that paw only).
- Defects planted on the keys, each one caught by `clip_check.py`: a paw sliding 12 mm, a paw floating 15 mm, a paw 12 mm through the floor, a closing key that is not the first, toes that never curl (9 fails), ball and toe tip never used in the push-off (4 fails).
- The limit of the marks was 10° and failed one key of the approved walk (11.3°, a settling front paw). Raised once to 12°, from that clip, before judging a new one.
- `step_keys.py` rounded the video frame first and used it for the treadmill too: planted paws slid 3.5–7.9 mm per frame. The treadmill uses the exact time of the clip frame; only the marks use the nearest frame.
- `os._exit()` at the end of a hython script crashed Houdini on the way out; `hou.exit(code, suppress_save_prompt=True)` does not.
- A new worker, reading only the skill, blocked the same walk with the same rig, reading and marks: 14 frames, 12 keys, 0 FAIL, first movie after 3 min, recorded after 11 min, 1.06 M weighted tokens. The scripts had been written on this same fox and video, so this measures the process, not a new character.
- What it had to fix in its copy of `step_keys.py`, now in the script: the pelvis yaw flipped for one key just before the touch (tail tip travel 89 mm, 24 after); toes folded more than the metapodial over-rotated the metatarsus at the tip off (12°); the settle lean was fixed at 8/5/4° and the marks showed 16–24°; the scapula returned in one frame. Croup and tail marks hopped 13 px and nothing warned.
- Between the keys the same clip fails 23 items every 1/4 frame (slides up to 13.8 mm per frame around the touch and the tip off): the curve is the polish's work, not the blocking's.

### The rig rebuilt by one script (from references/houdini/rig-build.md; references/method/generated-reference.md, section 5)
- Houdini 22.0.466. In the test before, the same rig took three jobs of 48 to 63 min each: pivots, rest pose, world axes and weights were repaired by hand in each version (five failed builds in a row for the world axes), and the faults showed up only in the review.
- `build_quadruped.py` from the finished mesh, joint table and mouth line: ~20 s, pivots within 0.0001 mm. `rig_check.py`: 8 of 8 in ~30 s. `paw_phase_test.py`: 28 of 28 in ~25 s. The model, the joints and the design of the script had been worked out on this fox: this measures the build, not a new animal. The same animal twice as big and 10% longer passed too: 8 of 8 and 28 of 28.
- Five defects planted in the rig, each caught by `rig_check.py` in under 30 s. The rig approved in the test before fails two items (channels, switches), both real.
- The skin of the bushy tail followed the pelvis up to its middle (tail 38, 51 and 64% its own on the first three bones), with every check passing: seen in the rings of the capture suit, which are painted by weight. Cause: the tail is thicker than the distance at which the weight mask cuts. Now the skin that wraps the tail goes to the tail, and `rig_check.py` fails when a tail, an ear or a lower leg follows another part.
- `video_check.py` on the approved walk video, 8 s: first frame 0.95 against 0.952 by hand, no cut, period 30 against 29.84, the same stride (frames 49–78), duty 0.63–0.70 against 0.66–0.70. The same video with its second half mirrored from frame 71: cut reported at 71.

## HORSE

### A hoof is not a paw (from references/method/paw-test.md; references/method/polish.md; Houdini)
- The skill only knew paws: the hoof needed its own phases, its own range of the fetlock and its own joint. With hoof and pastern as one segment the fetlock did not sink; with the coffin joint it went down 44 mm in front from touch to mid-stance (video 46).
- The coffin joint 0.6 mm off the vertical plane fetlock-tip turned the fetlock 0.24 deg at rest; the build projects it.
- The raw curve of the blocking failed 37 items every 1/4 frame; solving each planted hoof against the floor and storing the slopes of the solved motion left 1.
- The tail copied from the video swung 9 deg base to tip and the user saw a still tail, with every check passing. Driven by the croup it was approved.
- A dent behind the elbow was a step in the mesh; weights did not fix it, smoothing 56 points of the mesh did.

### The whole path in Blender (from references/blender/rig-build.md)
- Blender 5.2, `blender -b` only, a new worker with the skill, the model and the marks given: rig, skin, paw test, blocking and polish in 17 min and about 2 M weighted tokens, of which 0.43 M went into scripts the skill did not have. Marking the video is not in that number, so it does not compare with the Houdini run.
- Paw test 22 of 28 at first. Causes: the control range of the hoof tip (95 deg, asked 107), an ESTIMATED fetlock row narrower than a high-certainty mark, and skin folds behind fetlock and carpus. 28 of 28 after moving those joints back 6 to 16 mm and bending over a wider radius.
- Pole a few mm off the leg plane: rest error 0.047 mm; projected: 0.0084 mm.
- Polish every 1/4 frame: 0 fails; slide 0.00 mm, 0.15 mm into the floor at most, worst segment 6.0 deg from the marks, loop 0.00 mm.
- What the checks did not catch: a bulge with a crease on the chest above the far front leg in four frames (seen by a second look at the frames); a hind fetlock that turns 28 deg per frame at the touch against about 20 in the marks (the speed is reported, not judged); a tibia of 46 cm on a femur of 36.
- Corrected in a second version, approved by the user. Breast: `trunk_hold` and local smoothing, 6 turned faces to 0; a variant with fewer folds in the count (34 against 56) had a lip on the breast, so the close-up decided. Hip: six positions of hip and stifle, rig to polish, in 26 s; 6 cm higher and the stifle 2 cm forward gave a femur of 42.6 cm and the least strain in the thigh. The tibia (46.9) stays longer: it is the proportion of the model. The marks could not find the hip: the marked tibia varied from 44 to 52 cm. Touch: a lead centred on the touch changed nothing (26 deg per frame), centred 1.5 frames before it gave 21.
