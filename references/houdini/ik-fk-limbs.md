# IK/FK per limb in Houdini 22

Verified (Houdini 22.0.466): on two quadruped rigs and on a rig of an animal that stands up and walks on all fours. Evidence: cases.md, DOG-A, DOG-B, ROD-H. Rules: `method/ik-fk-controls.md`. Piece by body type, quick Limb test and tail: `houdini/INDEX.md`. Shapes and the H21 switch: `houdini/controls-and-switch.md`.

**The full reverse foot is already the default here** (rule: `method/ik-fk-controls.md`, "Reverse foot and planted paw"): the Foot brings Heel, ToeTip, TiltA/B, Ball and BallRot; the own IK/FK leg (`examples/houdini/h22/leg_ikfk_sop.py`) brings heel, toe tip, both edges, the ball and the toes (`toes_ik`), and the own arm (`examples/houdini/h22/arm_ikfk_sop.py`) the planted front paw. Not covered in this text, to be verified on the rig: the swivel at the heel and at the toe tip, and the one-sided limit on each edge.

## Native Limb and Foot

- **The Limb's automatic clavicle sinks the chest of a quadruped.** The default `clavicleamount` 0.4 aims the "clavicle" at the IK target, as on a human. With the scapula in place, moving the IK paw forward threw the shoulder inward and backward by several cm, and `Root_ik` (child of the scapula) moved with the paw. `clavicleamount=0`: manual scapula (`Clav_fk`, `ClavTarget_ctrl`) until there is the Scapula component or a proportional rotation. Evidence: cases.md, DOG-A.
- **The Foot on top of the Limb inherits the frame of the Limb target.** Without `leveltip=1` on the **Limb**, `Ankle_ik` moves along the carpus/hock axis (a move in y turns into x, y and z), and L/R do not mirror. The Foot's "Level Root/Tip" do not act in this use, and the labels are swapped (`levelroot` shows as "Level Tip"). With the level, the switch uses a `<joint>_ikproxy` with the offset. Evidence: cases.md, DOG-A.
  - `leveltip=1` on every Limb with a Foot; `leveltip=0` on an arm with a hand that rotates like a hand (`method/limits-and-twist.md`, section 7); a limb with two roles (stands up and walks on all fours) uses the "own IK/FK". Verified (Houdini 22.0.466): on a quadruped (Foot) and on a rodent arm (hand). Evidence: cases.md, DOG-A, ROD-H.
- **The Limb root box (`<leg>Root_ik`) inherits the axis of the shoulder/hip.** With tilted joints, moving up in Y needed X and Z of the control. `levelroot=1` aligns the box to the world without changing the rest pose, and Y +2 cm moves the shoulder up exactly 20 mm; also check in Animate (PrintWindow, side view). `ClavTarget_ctrl` already comes out aligned (child of the levelled target). Evidence: cases.md, DOG-B.
- **The y of `toeoffset` rotates the paw at rest.** Pivots only in x and z, with y = 0. Evidence: cases.md, DOG-A.
- **`Ankle_ik` on the ground:** the Foot puts the control on the joint tagged `ankle`; on an unguligrade animal (and any animal with a high ankle) it ends up at the carpus/hock, far above the hoof. After the Foot, move the pivot down to the center of the contact, compensating the `restlocal` of the direct children to keep the rest pose; audit shape ≤ 0.02·H from the pivot and pivot ≤ 0.02·H from the target (`control_pivot_audit` of the scale card; 15 mm on the 0.76 m goat). Evidence: cases.md, GOAT.
- The Foot/Reverse Foot pivots come from a human foot: fit them to the paw. Pivot = rest position of the control, `getNodeOutputData(<foot>Heel_ctrl, "xform")`; least squares on the offset, 3 iterations.
- **The Limb may not create the FK of the middle joint.** With `driven` explicit or by tag, with or without the helpers in the guide (twist, half-rotations, Joint Rotate Corrective guides), it creates only `L_shoulder_fk` and `L_wrist_fk`, with the warning `CreateFkJoints/.../SetParent: Failed to parent 'L_shoulder_fk' to 'L_shoulder_fk'`; the elbow stays tied to the IK (`xform <- L_elbow_ik_rest_offset`). Without a guide (`inputguidename` empty) it is worse (`MultiBoneIK must have at least 3 input joints`). Cause not found. Limb mechanism, read in the graph: it creates `<joint>_fk` (TransformObject with `r` promoted, parent = previous FK) and connects the `local` of the deformation joint to a subnet `<joint>_ikfk_blend` (a = IK helper, b = FK, blend from `_config`); solver `rig::MultiBoneIK` with `rootdriver` = `Root_ik` (child of the chain's parent), `twist` = `Polevec_ik` (child of the target), `goal` = `Target_ik`. Evidence: cases.md, ROD-H.

### Measured result

What to measure on a Limb + Foot quadruped, and the goal:

- Rest pose (parms at zero): Root/Spine/Neck/Limb at hundredths of a mm; the IK with the Foot leaves a small rest error at the hock.
- Paws standing still with the COG moved in y and z: hundredths of a mm. IK target moved in y (`leveltip=1`): carpus/hock move the same amount in y. Shoulder with the IK paw moved forward (`clavicleamount=0`): 0.00 mm. L/R symmetry under 1 mm. Fitted Foot pivots: 0.00 mm from the measured footprint.
- Native switch only, real click, FK→IK with the knee and paw rotated: errors of mm and degrees on the leg, and of about a cm and ten degrees on the paw.
- **Native switch + `paw_switch_sop_h22.py` + plane per trio**, real click, 4 legs, IK→FK and rotated FK→IK: **leg and paw ≤ 0.02 mm, ≤ 0.01°**.

Evidence: cases.md, DOG-A.

### Quadruped IK/FK switch in 22

The native switch of Limb + Foot does the switch, the visibility by mode and the toggle on the gear. Three fixes are missing, in a Python SOP after the last Foot (`examples/houdini/paw_switch_sop_h22.py`); the first two are the H21 ones (`houdini/controls-and-switch.md`, "IK/FK switch step by step", step 4):

1. **BallRot target with C.** The native map takes `BallRot_ctrl` to a rigid proxy of the FK paw, but the IK paw is a lookat (`Ball_ctrl` → a point that is a child of BallRot). C can be far from identity (over 100°). The SOP measures C and creates `<BallRot>_swmatch` with r = Explode(C·P0ᵀ·FK_rotation·Cᵀ).
2. **Leg targets at the evaluated rest pose.** The native `<joint>_ikproxy` uses the bind rest pose: the IK rest error added up at each switch (one round trip already gave the full rest error). The SOP creates `<Root_ik/Polevec_ik/Ankle_ik>_swmatch`.
3. **IK→FK of the paw through the real paw.** The native BallRot proxy ignores the roll of `Ball_ctrl`. The SOP creates `<ball>_swproxy` (identity, child of the paw) and adds it to `reset_b` with Heel, ToeTip, TiltA/B and Ball.

The SOP edits `properties["control"]["script_callback:settings"]` of `<leg>_config_ikfk_switch` (mapping_a, mapping_b, reset_b). Test through the real click: `examples/houdini/switch_real_h22.py`. To find the culprit: read the xform of each control after the click against its target; when every control reaches its target and the paw is still wrong, the error is in the map. Evidence: cases.md, DOG-A.

### Scapula that aims at the shoulder (Houdini 22.0.466)

A case of the rule "one part, one control" (`SKILL.md`, rule 8; the symptom is not the rule: a world-aligned sphere on the clavicle was a misreading). With the scapula as the clavicle, `ClavTarget_ctrl` does nothing with `clavicleamount=0`, and the auto-clav (`<leg>AutoClav_swt`) takes the shoulder out of the rest pose; `<leg>Root_ik`, child of the scapula, moves the shoulder along the world axis (`levelroot=1`), but the scapula stays still and the bone comes apart. Evidence: cases.md, DOG-B.

Solution (`examples/houdini/h22/scapula_aim_sop.py`, Python SOP after the last Foot): `Root_ik` reparented to `chest` (same rest pose) and the scapula aiming at it. In chest space, `transform::Dihedral<Matrix3>` from the rest direction (scapula→shoulder) to scapula→Root_ik, around the scapula pivot (`T(−s)·R·T(s)`), multiplied into the `local` of `<leg>Clav_fk` (which feeds the scapula in IK). Goal: aim at 0.00° with the shoulder moved in y and z; the bone stretches or shrinks a little (this gives the scapula slide). Shapes: `ball_wires` without rotation on `frontlegRoot_ik` and `hindlegRoot_ik`; `Clav_fk`, `ClavTarget_ctrl` and `AutoClav_swt` with shape `none`.
- The gear at the center of the root sphere is the Limb menu `<leg>_config_main` (icon `gear.png`), positioned by the promoted parm `<leg>_config_main_position`; moving the `xform` of `ikfk_switch` moves nothing.

## Own IK/FK (when the Limb fails the quick test)

Houdini 22.0.466. Templates and tests in `examples/houdini/h22/`. Evidence: cases.md, ROD-H.
- **Arm** (`arm_ikfk_sop.py` + `test_arm_ikfk.py`): FK in new `<joint>_fk` nodes (copy restlocal, rord and properties without `mapping:*`; **move the existing promoted port** to the FK, with the same name, and poses and keys stay valid); IK with `rig::TwoBoneIK` (root/mid/tip = rest chain tied to the chain's parent; rootdriver = root of that chain; twist = pole; goal = target); IK wrist = orientation of the target with the position of `tipout`; `TwoWaySwitch<Matrix4>` per joint on the `local` (with the inverse of the restlocal); `rig::AbstractControl` with `x` promoted stores the mode; gear with `spaceSwitchControlAction` (mapping_a = FK → proxies that are children of the deformation joints; mapping_b = target and pole → matching targets that are children of the joints). Switch through the real click: 0.0001 mm.
- **Rotation order of the hand target** (`test_wrist_ik.py`): target XYZ and wrist ZYX were wrong; copy the wrist's `rord` to the target.
- **Reverse foot** (`leg_ikfk_sop.py` + `test_leg_ikfk.py`): foot control as child of the root; toe rotation `toes_ik` (ball axes); ankle target = goal of the TwoBoneIK. Foot ball in IK: `local = xform(toes_ik) × inverse(IK ankle in world)`. FK→IK matching: foot target tied to the ankle, pole to the knee, toes to the ball; `reset_b` = the 5 pivots.
- **Pivot sign:** with world axes, heel +X pushes the toe tip into the ground. Rotate by 180° in Y the reference frame of the heel, of the outer edge on L and of the inner edge on R.
- **Planted front paw** (`arm_ikfk_sop.py` + `test_paw_ikfk.py`): wrist target = goal of the TwoBoneIK; finger control as child of the inner edge. Finger roots: own FK (`<finger>1_fk`, same parameter name) and, in IK, `local = local_FK × C`, `C = (K × finger control) × inverse(IK wrist in world)`, `K = wrist_rest × inverse(control_rest)`, with the position of the result replaced by that of the FK local (Explode/Subtract/Build). Matching: proxies on the roots (mapping_a) and finger control tied to the wrist (mapping_b); `reset_b` = 5 pivots of the palm. Measured: pivot still at 0.0000 mm; fingers do not rotate with the knuckles at +20 (0.0000°); switch through the real click 0.0000 mm.
- **Spine with FK / spline switch** (`spine_ikfk_sop.py` + `test_spine_ikfk.py`):
  - `rig::SplineInterpolateTransforms::3.0` (without `::3.0` you get an old version, with only `cvs/twists/order/smooth`); fixed length: `restlengths` (`Value<Float>` subports) = distances between joints, `stretch` 0, `overshoot` on.
  - Bézier CVs: the end on each side tied to the hip or chest control; rest tangents solved so the curve passes through the joints (≤ 0.02 mm).
  - Even with fixed length, the straight distance between joints shrank up to 1 mm in a strong curve and the FK did not copy it: from the 2nd vertebra on, the local uses the spline rotation with the rest local position (Explode/Subtract/Build).
  - New `pelvis_t` and `spine1_t` in the FK make spline→FK exact (0.0001 mm). FK→spline: approximate, about half a mm in the test poses.

## Switches: the native callback and how to test

- **Native callback** (`apex.stateutils_2.spaceSwitchControlAction`, read in 22.0.466): it takes the `xform` of all targets in `control_data` in the current state, changes the mode and calls `setControlXforms`, which inverts the whole graph (`rig::ControlRigExtract`). Hence the rule of reading the targets first (`method/ik-fk-controls.md`): use the matching targets of the other controls.
  - **A space connected through a parameter comes out stale in the inversion:** a `Lerp` of the promoted `t` values was off by 18 mm. Build the space from the controls' `xform`.
- Do not read `graph_parms` right after `spaceSwitchControlAction` expecting the applied values (they diverged): compute the starting point in the graph (`_match` targets).
- The imitation that failed (163°) resolved t/r from parent to child outside the state, with the automatic clavicle.

## Pole and reach

Rule: `method/ik-fk-controls.md`, "Pole and reach". The Limb pole comes tied to the target (on the own IK/FK, tied to the chest). **The skill's default (leg in IK): automatic + manual pole**, built after the Limb/Foot: a reference frame (`transform::LookAt`) in the middle of the line IK root → target, one axis aiming at the target and the other at the foot's side (the X axis of the foot control, which does not change with flexion); the pole is its child, and the pole's `t` adds the manual offset in the frame's axes (zero = automatic). Pole rest: in the leg's plane, on the bending side, at 1 segment from the line, slid down along it until ≥ 0.09·H outside the skin and above the floor (`pole_clearance` of the scale card; 5 cm on a 0.55 m dog). The Animate state keeps the old rig until you leave the state with another node as current. `pole_space_sop.py` stays as an option for an older rig that already has animation. Evidence: cases.md, GOAT. Paws on the ground: add the lowest point to `*legTarget_ik_ty`; straight leg = elbow at 180°. Reach sphere: `houdini/assembly.md`.

## Control spaces (parent switching)

Houdini 22.0.466; `examples/houdini/h22/spaces_sop.py` + `examples/houdini/h22/test_spaces_click.py`. Rule: `method/ik-fk-controls.md`, "Control spaces (parent switching)". Evidence: cases.md, ROD-H.
- **Native:** no component with several spaces in Autorig Component; `component::AddSpaceSwitchControl` and `spaceSwitchControlAction` only switch between two states (`x` between 0 and 1). To pin only over a stretch of time, Animate has its own constraints (offset/parent, pin, lookat and transient), converted into keys.
- **More than two spaces** (not tested): the `python` action of `AddControlAction` writes the code to the control (`control` → `script_callback:<event>`); Animate runs it with `exec`, passing `state`, `rig_path`, `control_name`, `apex`, `hou` and `device` (read in `apexanimate.py`).
- **Two spaces:** parent of the control = `transform::Blend(a = default parent, b = other parent, blend = x)`, `accurate` on; the `x` on a `rig::AbstractControl` with the `xform` coming from the root (connecting the control itself closes a cycle); `parentlocal` off.
- **`components` of the Blend:** 1 = translation, 2 = rotation, 4 = scale; with 2, the position stays that of `a`.
- **Matrix order (row vector):** space tied to joint J = `O × xform(J)`, `O = default_parent_rest × inverse(J_rest)`.
- **Head isolation:** blend the joint's world at zero (`restlocal × parent`) against `O × root`, `components` 2, and connect to `parent` `inverse(restlocal) × blend`.
- **Gear:** `mapping_a` = `mapping_b` = `{control: control}`; the callback reads the control's own `xform`, changes `x` and reapplies. Real click: 0.0001 mm.
- **`star` shape:** scale ~0.16 (0.05 became a dot in Animate).
- **A test that reads the parent by node name:** the parent may be the `result` output of a blend; read the port that is actually connected (otherwise `getNodeOutputData(node, "xform")` gives `None`).
