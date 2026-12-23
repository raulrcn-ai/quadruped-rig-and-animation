# Blender: limits, twist and rotation without jumps

Rules, tables and cases: `method/limits-and-twist.md`. Here the Blender mechanics, with the same titles. Almost nothing has been measured yet: what has no measurement is marked **To be proven in Blender**, with the starting point. Do not treat it as certain.

Axis letters (`blender/orientation.md`, measured in Blender 5.2.2): **Y = bone axis** (fixed, from head to tail), **X = bend axis**, **Z = third axis** (Z = X × Y). Mapping to Houdini, role by role: Houdini (X, Y, Z) = Blender (Y, Z, X).

## 3. Range-of-motion table

- The twist sign is measured with +30° on the **Y** of the hand control. To be proven in Blender.

### Table from another rig or program

- Coming from Houdini, axes by role: B.X ← H.Z (bend), B.Y ← H.X (twist), B.Z ← H.Y (side), with the same sign (both conventions are right-handed and +bend turns the same way in both; which joints it flexes: the table in `blender/orientation.md`). Then readjust the range by the rest pose of the new rig (method, section 3, step 6).
- Verified (Blender 5.2.2): moving a table from Houdini to a Blender rig whose elbow and knee rest bends differ, the ranges shift by the difference in rest bend. Evidence: cases.md, ROD-B.
- **Table stored per control** (`limits` in the Houdini axes, with no parent and no movement name): `scripts/blender/per_control_table.py` converts it into the pose checker's `joints` format with the map above, parent = the bone's parent in the rig, names through a dictionary (L_shoulder → `DEF-upperarm.L` etc.). An entry with no bone in the rig: the script warns, it does not drop it silently. **Chain with a different number of segments** (a tail with 12 segments in the table and 10 in the rig): the name matches by mistake (the table's `tail10` took the rig's `DEF-tail10`, which is another stretch of the tail, with no warning). Match by the fraction of the length, not by the number. Evidence: cases.md, ROD-B.
- **Digit roots spread in a fan** (rule: `method/limits-and-twist.md`, section 3): check the digit that spreads the most when the digits are held by `MCH-digits` and the `IK-ball` turns in X. If no control twists those digits (Y = 0 in every key) and the close-ups show no twist, the twist reading is not a problem. Evidence: cases.md, ROD-B.

### R side of the table

**Symmetrize mirror, measured** (Blender 5.2.2, `blender/orientation.md`, "Mirror"): R comes out as `X_R = −M·X_L`. L with (rx, ry, rz) and R with (rx, −ry, −rz) give mirrored positions (0.0001 mm); with the same value on all three axes the error is large. So: **bend (X) with the same value; twist (Y) and third axis (Z) with the sign flipped.** It is the opposite of Houdini, where the same value on all three axes mirrors. Evidence: cases.md, DOG-A.

To be proven in Blender. Starting point (my own deduction): the R entry repeats the L entry with the `sign` flipped on twist and deviation (axes Y and Z) and the same `sign` on flexion; `rest`, `min` and `max` stay the same, because they are anatomical values. The palm axis of the R side also flips sign. Check with a mirrored pose passed through both sides of the pose checker: the anatomical values must come out equal.

## 4. How to measure

- `scripts/common/check_pose.py` expects the row convention (v' = v · M) and the bone axis in X. Blender uses columns (v' = M · v) and the bone axis in Y. Adapter `scripts/blender/checker_matrices.py`: transpose each matrix and reorder the axes, Blender (Y, Z, X) → pose checker (X, Y, Z). The hand stays right-handed, so the pose checker does not change. Verified (Blender 5.2.2): numbers and signs in `blender/INDEX.md`, "Pose checker".
- Evaluated world matrices: `pose_bone.matrix` (armature space) after `view_layer.update()`; rest: `bone.matrix_local`. Multiply by the object's `matrix_world` if the object is not at the origin.
- To be proven in Blender. **Local rotation relative to the rest**, in columns (deduction, the transpose of the Houdini formula): L = W_parent⁻¹ · W_joint, L0 = R_parent⁻¹ · R_joint, D = L0⁻¹ · L. With no constraints on the bone, D should be the rotation of `pose_bone.matrix_basis`: use that as a check of the adapter.
- **Twist:** 2·atan2(y, w) of the quaternion of D (`D.to_quaternion()`), around Y. Never from `rotation_euler[1]`. `Quaternion.to_swing_twist('Y')` returns (swing, twist angle): verified in 5.2.

## 6. Rotation without jumps

### Rotation fraction

To be proven in Blender. Blender has no twist piece with ready-made distribution, like the Houdini Limb. Starting points:
- **Damped Track** makes the smallest rotation that aims at the target, that is, the swing without twist (my own deduction): a candidate for the twist root.
- Driver with a Transform Channel variable in "Swing and Y Twist" mode, to read only the twist (from memory of the documentation: in 5.2 the variable is `transform_type = 'ROT_Y'` with `rotation_mode = 'SWING_TWIST_Y'`, verified that it exists).
- B-Bones (segments with in and out roll) distribute the twist inside a single bone. For games, check in the exporter (glTF): a B-Bone does not become a joint in the file, so it may not work for a real-time target.
- Measure everything with the sweep test (method, section 6).

### 3-axis half-rotation

To be proven in Blender. Starting point: Copy Rotation from the bone with influence 0.5, or the method's math in a driver or a script. Check with the sweep test whether the blend picks the hemisphere (the method's jump, section 6).

### Blends

To be proven in Blender. The measured IK/FK switch blends by Copy Transforms with the `ik_fk` influence (`blender/ik-fk-controls.md`, "Structure per limb"). At 0 and 1 there is no rotation blend. An influence in between two very different rotations falls under the method's rule.

### IK that flips

To be proven in Blender. The IK constraint has no "rest twist" option like Houdini's Twist Rest. Measured (`blender/ik-fk-controls.md`, "IK"): `pole_angle` −90° or +90°, by the side the joint bends to (−90° hind and +90° front with every bend axis on world +X), pole in front of the knee or elbow at rest, in the limb plane, and constant through the cycle.

### Rotation order

To be proven in Blender. `pose_bone.rotation_mode` (the pose bone default is `'QUATERNION'`; the per-channel animator asks for Euler).
- **Wrist and hand:** the order equivalent to Houdini's ZYX (flexion innermost, deviation in the middle, twist outermost) is my own deduction. Role by role it gives **`'XZY'`** (flexion X innermost, deviation Z in the middle, twist Y outermost). The other candidate, **`'ZXY'`**, also keeps the twist outermost, but puts the flexion (up to 80°) on the middle axis, closer to gimbal lock. Prove both with the method's request, (twist, 0, flexion), which in Blender is `rotation_euler = (flexion, twist, 0)`, and measure in the pose checker.
- **Shoulder:** the equivalent of Houdini's XYZ (twist innermost, third axis in the middle, flexion outermost) would be `'YZX'`. My own deduction, to be proven with the gimbal table.
- `blender/ik-fk-controls.md` ("Visible controls", FK joints) already says to test `'XZY'`/`'ZXY'` against gimbal in the most extreme pose of the cycle.
- Verified (Blender 5.2): the first letter of the order is the innermost axis. With `(flexion, twist, 0)` both `'XZY'` and `'ZXY'` read back the exact twist and bend, up to 120° + 60°; the difference is only which axis sits in the middle (Z or X), so `'XZY'` stays the choice.

### Shoulder control zero

To be proven in Blender. In Blender the zero of the pose bone is the rest (Edit Mode), which is also the bind pose. Starting point: the FK control on its own bone with its rest on the arm hanging down (or in A), and the deformation bone following by Copy Transforms, with the bind and the weights in T. It is the same chain layout as the measured quadruped (deformation + FK + IK, `blender/ik-fk-controls.md`, "Structure per limb").
- Converting the poses when the zero changes, in columns (deduction, the transpose of the Houdini formula): R_new = turn(Z, old_zero − new_zero) · R_old, checked as in the method.

### Sweep test

To be proven in Blender. Starting point: rotate the control by script (`execute_blender_code`), `view_layer.update()`, read the evaluated mesh (`obj.evaluated_get(depsgraph)`) and measure the skin jump per step. A long sweep in `blender -b` on a copy of the `.blend`, so as not to freeze the Blender of other sessions.

### In animation

To be proven in Blender. Unwrap the Euler between keys: `bpy.ops.graph.euler_filter()` or filter in the script (`blender/animation.md`), besides the pose checker's `unwrap_euler`.

## 7. For whoever builds the rig

### Twist joints

To be proven in Blender. Starting point: twist bones as children of the segment root, each with Copy Rotation only on Y (twist) from the wrist and influence k/N, or a B-Bone with segments (see "Rotation fraction"). Measure the share of each one, as was done with the Houdini Limb.

### Ramp weights

To be proven in Blender. The weights are vertex groups with the Armature modifier. The automatic one (Bone Heat) leaked and needed cleanup by region (`blender/deformation.md`). Starting point for the ramp: a numpy script that takes weight from the root and shares it among the vertex groups of the twist bones by position along the bone (or by thickness, method). Limit of 4 influences for real time: `bpy.ops.object.vertex_group_limit_total(limit=4)` (check in 5.2).

### Arm twist root

To be proven in Blender. Starting point: the twist root by Damped Track aiming at the elbow (pure swing), on a bone whose rest is the arm hanging down: not the bind in T and not the control's zero, which may be another pose (`method/limits-and-twist.md`, section 6). Run the sweep test with the arm 90° forward, which is where the aim with a constant "up" flipped in Houdini.

### Rotation limits

To be proven in Blender. Known difference from Houdini: **Limit Rotation** acts on the rig evaluation, also by script, and not only on the interface handles like Configure Controls.
- Starting point: Limit Rotation constraint on the FK control (`use_limit_x/y/z`, `min_*`/`max_*` in radians, `owner_space = 'LOCAL'`); the "Affect Transform" option (`use_transform_limit`) makes the handle stop at the limit.
- The channel can store a value beyond the limit while the evaluated pose stays cut (seen in a walk: `blender/animation.md`, "Record the blocking"). So the pose checker and the switch snap read the evaluated pose (`pose_bone.matrix`), never `rotation_euler`, and the written key must stay inside the limit.
- Check whether Limit Rotation decomposes the Euler in an order of its own and match it to the bone's `rotation_mode`.
- **R side:** by the Symmetrize mirror, on twist (Y) and third axis (Z), `min_R = −max_L` and `max_R = −min_L`; on bend (X), the same values. Deduction from the measured mirror.
- Verified (Blender 5.2.2): FK with `LIMIT_ROTATION` in local space, `euler_order = 'XZY'` and `use_transform_limit`: a head asked for 70° stopped at its 40.0° limit. Evidence: cases.md, ROD-B.
- IK that respects the limit in the solver: the pose bone's own IK limits (`use_ik_limit_x/y/z`, `ik_min_*`/`ik_max_*`, `lock_ik_*`), read by the IK constraint. Verified (Blender 5.2.2): on the MCH-IK bones with `ik_min/max`, Y and Z locked on elbow and knee.
- **Wrist and ankle without a limit in IK:** they follow the paw control, and Blender does not limit the end of the IK chain (verified, Blender 5.2.2). The method's rule for an IK-only limb applies (section 7, "Rotation limits").
- FK elbow and knee locked in Y and Z (hinge) make the FK→IK snap exact (`blender/ik-fk-controls.md`).

### Hand control in IK

To be proven in Blender. Starting point: the IK target bone with the same roll as the wrist (wrist orientation), and the last bone of the IK chain following the target's rotation by Copy Rotation (`blender/ik-fk-controls.md`, "IK", "Foot with the target's rotation"). The planted paw of the measured quadruped stays level (the `IK-paw` on the ground, child of the root).

## 8. Protocol

### Fixed rig

To be proven in Blender. Starting point: the Action lives on the armature object (`animation_data.action` and the slot, `action_slot`). A rig fixed in the same object shows up directly. A rig rebuilt in a new object: link the Action and the slot again and check that the bone names of the channels (`pose.bones["name"]`) are still the same.

## Sources

- `blender/orientation.md` (axis letters, "Mirror", measured in Blender 5.2.2).
- `blender/ik-fk-controls.md` (IK, pole, chains, `rotation_mode` to test; measured in Blender 5.2.2).
