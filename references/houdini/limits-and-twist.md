# Houdini: limits, twist and rotation without jumps

Rules: `method/limits-and-twist.md`. This file holds the mechanics of Houdini 22 (KineFX + APEX) and what was measured on it, under the same titles. Axes (`houdini/orientation.md`): **X = bone axis, Z = bend axis, Y = third axis**. Base: the 22.0.466 manual (Limb, Twist and Ulna components, `rig::MultiBoneIK`, APEX Configure Controls, limits in the Animate state) and two rigs of a small rodent (cases.md, ROD-H).

## 1. What went wrong (names on the rig)

On the rig where it went wrong, the palm was the **−Y of the wrist**, and the forearm twist joint is `forearmTwist`. Evidence: cases.md, ROD-H.

## 3. Range-of-motion table

Sign of the twist: **+30° on X** of the hand control.

### Table from another rig or program

Coming from Blender: H.Z ← B.X (bend), H.X ← B.Y (twist), H.Y ← B.Z (side), with the same sign (the inverse of the conversion measured in `blender/limits-and-twist.md`). Re-fitting to the rest pose of the new rig follows the method.

### R side of the table

The R side mirrors by behaviour (rows `(x, −y, −z)` of the L side, `houdini/orientation.md`, "Mirror"): **the same value on all three axes** gives the mirrored motion. The R entry repeats the L entry with the same sign, only with the `R_` name (header of `scripts/common/check_pose.py`).

## 4. How to measure

- `check_pose.py` takes evaluated world matrices (bench, `sceneinvoke` or the SOP skeleton), as `hou.Matrix4` or a 4×4/3×3 array, in **row convention** (v' = v · M).
- D = (W_joint · W_parent⁻¹) · (R_joint · R_parent⁻¹)⁻¹: what the APEX FK adds to the rest pose.
- Twist: 2·atan2(x, w) of the quaternion of D, around local X. **Never from the x of an Euler** (`extractRotates`).
- The Z of the wrist may not lie in the palm plane: that is why the table has `"flexion_toward"` (bend toward).

## 6. Rotation without jumps

### Rotation fraction

Native components: Limb (Twist tab), Twist, Ulna. Or `quaternion::SwingTwistDecompose` + `atan2`, or `quaternion::Power`/`Slerp`. A known elbow pop came from taking half of the Euler x.

### 3-axis half-rotation

APEX graph: `quaternion::FromMatrix<Matrix4>` of the rotation since rest → `DotProduct<Vector4>(q, (0,0,0,1))` (w is the last component) → `LessThan<Float>(w, 0)` → `TwoWaySwitch<Vector4>(q, Negate<Vector4>(q))` → `quaternion::Power` 0.5 → `quaternion::ToMatrix<Matrix4>` → `local` input of the half joint (an offset over the `restlocal`: `houdini/assembly.md`, "Editing the rig graph in a Python SOP"). Model: `examples/houdini/h22/half_rotations_3d_sop.py`. Evidence: cases.md, ROD-H.

### Blends

Example: a `transform::Blend` between the rotation of the tail base and that of the tail tip. Evidence: cases.md, DOG-B.

### IK that flips

**Use Twist Rest** on the Limb (`usetwistrest=1`), or `usetwistrest`/`twistmax` on `rig::MultiBoneIK`.

### Rotation order

- **Wrist and hand: ZYX** (`rord` 5 on the TransformObject): X outermost, Z and Y inside. The default XYZ is what caused a large error at the wrist. Check with (X = twist, Y = 0, Z = bend). Evidence: cases.md, ROD-H.
- **Shoulder:** `rord` 0 = XYZ (X inside, Z outermost); Y locks at 90° from zero.
- Write the `rord` without erasing the `restlocal` (`setNodeParms` replaces the whole dictionary): `houdini/assembly.md`, "Editing the rig graph in a Python SOP".

### Shoulder control zero

- Rotate the `restlocal` of the control (`buildRotateAboutAxis(Y, angle) · restlocal`), with bind and capture in the model pose (same section of `houdini/assembly.md`). Model: `examples/houdini/h22/zero_and_order_sop.py`. Use the default and ask only if the user animates by hand (`method/limits-and-twist.md`, section 6); the example uses −45° about Y (an A pose); −70° leaves the arm hanging.
- Converting poses: the rotation is about **Y**. With the zero in an A pose, the twist flips 180° at a large positive Y angle: find where on your rig. Evidence: cases.md, ROD-H.

### Sweep test

Use the bench that evaluates the graph directly, without Animate: `examples/houdini/h22/apex_bench.py` (`houdini/assembly.md`, "Testing without the Animate mode").

### In animation

`extractRotates` above 90° gives equivalent triples: `houdini/animation.md`, "Key API".

## 7. For whoever builds the rig

Native pieces of 22 (Limb with Twist and Twist Rest, Twist, Ulna, Foot, Configure Controls with limits, `rig::MultiBoneIK` with limits): `houdini/workflow.md`.

### Twist joints

- **Twist documentation (22.0.466):** joints on the straight line root→tip, children of the root, and **one at the root position** (that is the one the skin attaches to). On the forearm, 2–3 between elbow and wrist **plus one at the elbow**. The docs do not say how the twist is distributed.
- Tag `#twist` and, on the Limb, the Twist tab, **Use Lower Twist** and **Use Upper Twist**. For an anatomical forearm: the **Ulna** component.
- **How the Limb of 22.0.466 distributes the twist:** each twist joint takes **k/N by order**, not by position (with 4: 0; 0.25; 0.5; 0.75), so place the joints at those positions along the bone. It works the same in IK and FK, with the elbow bent and on the R side. Evidence: cases.md, ROD-H.
- **No twist joint at the tip position:** with one exactly at the wrist, the Limb took it as the tip of the twist curve and the graph got a cycle (nothing in the rig evaluated, with no error on the node).
- Parameters of the `autorigcomponent` limb: `usetwist=1`, `twist="#twist"`, `twistupper=1`, `twistlower=1`, `usetwistrest=1`. Twist component: `houdini/workflow.md`, "Components: pitfalls".

### Ramp weights

- The automatic capture is the biharmonic one, without the twist joints; the twist ramp is added afterwards.
- Check the twist ring by ring along the forearm. Evidence: cases.md, ROD-H.
- Ramp by thickness: `examples/houdini/h22/capture_twist_sop.py`.

### Arm twist root

- **FK rig with the Twist component (no Limb):** the root of the Twist is a LookAt with a constant world "up". It flips when the arm goes forward, as on all fours. Evidence: cases.md, ROD-H.
- Fix, in place of the LookAt: `quaternion::SwingTwistDecompose<Vector4>` (X axis, with the hemisphere switch of "3-axis half-rotation") · `restlocal` · world of the clavicle.
- Singularity: limit **Y and Z** of the shoulder to ±170° in Configure Controls. Model: `examples/houdini/h22/twist_swing_sop.py`.

### Rotation limits

- **APEX Configure Controls**, Use Limits, `Min Lock`/`Max Lock` in degrees. **They only apply to the handles of the Animate state:** scripts and the bench do not respect them.
- **Reconfiguring the list (`controls` 0 → N) erases the limits:** write them in the same script as the control rings. Names: `use_parmlimits<i>`, `parmlimits<i>` (= 1), `parmname_<i>_1`, `use_minlockv3_<i>_1`, `minlockv3_<i>_1`, `use_maxlockv3_<i>_1`, `maxlockv3_<i>_1`. Model: `examples/houdini/h22/controls.py`.
- **`parmname` = the name of the TransformObject PORT (`r`, `t`), not the promoted parameter** (`L_elbow_r`) (Verified, Houdini 22.0.466). The limit becomes the node property `min_lock:<parmname>`, and Animate only reads `min_lock:r` (that is how `glidetool` and `graphscriptutils` write it). With `L_elbow_r` the limit is stored (`min_lock:L_elbow_r`), but `r_use_min_lock` stays False and nothing locks. This is why shoulder and eyelid limits did nothing at first. **Translation is the same, with `t`** (lip): with `t` the control comes out with `t_use_min_lock` True and its limits; with `<joint>_t`, False and no limit (Verified, Houdini 22.0.466: a one-joint rig in an empty scene, both names, read through `apex.Scene().control_manager`). Evidence: cases.md, ROD-H, DOG-B.
  - **Without the window (hython):** `sc = apex.Scene(); sc.loadFromGeometry(<sceneaddcharacter geometry>); sc.addRigToEvaluation("/<node>.char/Base.rig"); sc.control_manager.addControlsFromRig(sc, "/<node>.char/Base.rig")`, then `sc.control_manager.controls[path].r_use_min_lock` / `.t_use_min_lock` (import `apex.control_2` first). A control with the limit stored and the lock False has the wrong `parmname`.
  - Check in the state: `st.scene.control_manager.controls.get(path, None).r_use_min_lock` / `.r_min_lock` (`st.control_manager` is another map, with few controls).
  - "Lock" (`minlockv3`) always locks; min/max without lock only with "Enforce Transform Limits" on.
  - Test without the mouse: `st._selectControls([p], primary_control=p)`, `st._updateHandleLimits()`, and the request through `st.xform_gadget.applyTransformLimits(0, matrix)` in steps from zero (`_setBaseRotations(0, zero)`). The gadget picks the Euler closest to the previous one (`smoothRotation`); a single isolated request can fall on the other solution and "lock" at an odd rotation.
  - Shoulder in XYZ: it locks at Y = 90.
- IK with a limit inside the solver: `rig::MultiBoneIK` with **IK with Constraints** (`solver = 1`, limits per joint in radians, XYZ order). The Limb uses the default solver.

### Hand control in IK

`leveltip=0` on the Limb of the arms. A Limb that carries a Foot (legs, front legs of a quadruped) keeps `leveltip=1`: `houdini/ik-fk-limbs.md`, "Native Limb and Foot" ("The Foot over the Limb inherits the frame of the Limb's target"). Check with 40° in X, Z and Y.

## 8. Protocol

### Fixed rig

In 22, `apex::sceneanimate` reads the rig live through its input: the new rig shows up directly. `scripts/houdini/refresh_scene_char.py` is only for 21 (`houdini/workflow.md`, "Animate state by script").

## Sources

- Houdini 22.0.466 manual: Limb (Twist tab, Use Twist Rest), Twist and Ulna components; `rig::MultiBoneIK` (IK with Constraints, twistrest/twistmax); APEX Configure Controls (Use Limits); Animate state (Transform limits, handles only); APEX updates for H22 (`quaternion::Power`, `Logarithm`).
- SideFX forum: "Configure Joints - How make work?" (topic 99542): limits go on the controls, not on the joints; they do not apply inside the IK. "APEX - Twist setup (with FK/IK)" (topic 99458): the flip comes from extracting the rotation from the matrix.
