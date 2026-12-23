# Blender: FK, IK, switch and controls

Rules: `method/ik-fk-controls.md` and `SKILL.md`, rule 8. Only the mechanics here. **Verified quadruped build** was proven in Blender 5.2.2 on a medium dog, and **IK-only limb and loose digits** and **Reverse foot and planted paw** on a small rodent (Blender 5.2.2); the rest is still **to be proven**.

## Mode per part (the default in Blender)

**Each part gets one mode, chosen from the actions planned at step 0; no IK/FK switch by default.** In Houdini rule 8 stays (IK/FK with a switch on every limb).

- **Choose per part** with the questions of `method/blocking.md`, "IK or FK: decide per part, in each animation", applied to all the actions of step 0 together: a part that stays fixed in the world in any action (paw in stance, hand on an object) → IK; a part carried by its root, that swings or whips (tail, ear) → FK; a long chain whose shape changes with few controls → spline.
- **Switch only when a planned action needs both modes on the same part** (an animal that walks on all fours and also grabs with the hand). Tell the user that part will have a switch, and prove the snap for its anatomy: the snap below was exact on a dog's paw (one metapodial and one toe bone); on a paw with loose digits it was not (below).
- **Record each decision** in `<character>/docs/rig_decisions.md`: part, mode, the actions it was weighed against, the reason, who decided (the user, or PROVISIONAL in autonomous mode). When a later action needs the other mode, it is a request to the rig session (rule 4) and a new contract version (`method/sessions-and-autonomy.md`, section 2).
- **Grow the table:** at the end of each character, add its parts here.

| Character | Part | Mode | Actions | Result |
| --- | --- | --- | --- | --- |
| Small rodent (ROD-B) | 4 legs | IK only, full reverse foot | walk | approved walk, paws held to 0.0001 mm |
| Small rodent (ROD-B) | tail | FK only | walk | approved |
| Medium dog (DOG-A) | 4 legs | IK and FK with switch | walk | snap exact (thousandths of a mm), FK rotated on three axes |
| Raccoon (RAC, Blender) | 4 legs | IK only, full reverse foot (the user's choice after the switch failed) | gallop | in test |
| Raccoon (RAC, Blender) | tail | FK only | gallop | in test |

**Why the switch failed on the raccoon** (it explains the old report that the switch "does not work" in Blender): with five loose digits per paw, the FK→IK snap placed the paw by the digits and put the whole hand-to-digits relation on `IK-ball`, which turns only on X (limited −30 to 75°). The twist and side of the FK hand were cut: up to 9.8 mm and 14° after the switch, while IK→FK was exact. A fix (split that relation into the ball X and the digits' Z and X) was proposed and not tested. Evidence: cases.md, RAC.

**IK-only or FK-only limbs** (method, "Structure per limb"; for example legs IK-only and tail FK-only): "IK-only limb and loose digits".

## Verified quadruped build (Blender 5.2.2)

Typical build scripts, to write per character: one that builds everything (idempotent), one with the rig UI (snap + panel), one that solves the `pole_angle` and installs the panel, and a measured switch test. Evidence: cases.md, DOG-A.

**Structure per leg** (front: upper_arm, forearm, hand, f_toe with the scapula as parent; hind: thigh, shin, foot, r_toe with the pelvis as parent):
- The bones that already had weights became the deformation layer (without renaming them to `DEF-`): two Copy Transforms, "IK" from `MCH-IK-*` and "FK" from `FK-*`, with the FK influence = the switch's `ik_fk`. They live in a hidden bone collection.
- **2-bone** IK down to the carpus/hock, simple reverse foot: `IK-paw_<limb>.<s>` on the ground under the ball (parent: root), `IK-ball_<limb>.<s>` at the ball (child of the paw; X lifts the carpus/hock with the toes on the ground), `MCH-foot_aim` (= metapodial at rest, child of IK-ball) is the IK target, `MCH-toe_aim` (= toes, child of the paw). `MCH-IK-<metapodial>` and `MCH-IK-<toes>` copy those two with Copy Transforms.
- **Put the limb in the name** of every extra bone (`IK-paw_front.L`): without it the hind leg collides with the front leg in the same Edit Mode session and becomes `.001`.
- **pole_angle = −90° exactly** on all four legs of that rig, whose front legs had X toward world −X (with X toward world +X on every leg, as `blender/orientation.md` asks, the front legs take **+90°**: `rig_lib.leg_constraints` measures it) (5° search and 0.1° refinement; knee back on its rest position to a thousandth of a mm).
- **Reach:** Limit Distance (INSIDE) on `MCH-foot_aim`, target an `MCH-hip` child of the chain's parent, radius = (A + B) × 0.999. Verified: pulling the paw well past the reach, the carpus/hock stops at the reach radius. The toes stay attached to the metapodial (Copy Transforms does not move the head of a connected bone), with no gap opening.
- FK elbow and knee locked in Y and Z.

**Snap, measured on the deformation bones:**
- IK→FK: `FK.matrix = MCH-IK.matrix`, from parent to child, with `view_layer.update()` between them. Exact (thousandths of a mm, 0.000°).
- FK→IK: `IK-paw.matrix = FK_toes @ inv(rest_toes) @ rest_paw`; `IK-ball.matrix = FK_metapodial @ inv(rest_metapodial) @ rest_ball` (the rest relations are rigid in the reverse foot); pole by the method's formula. Exact (thousandths of a mm) with poses ~10 cm from rest, including FK rotated on all three axes.
- Round trip at rest: exact. Key on the switch (Shift): frame−1 stores the old mode, the current frame the new one, with no visible jump (thousandths of a mm).

**Viewport and UI in 5.2 (what did not work the first time):**
- Per-bone color only shows with `armature.show_bone_colors = True`. `pose_bone.color` applies in Pose Mode; `bone.color` in Object/Edit Mode: write both. In captures in Object Mode everything comes out black.
- **A driver on color does not exist:** `driver_add` on `pose_bone.color.custom.normal` gives "could not make path" / "property not found". The gear color (orange IK, green FK) is changed by the switch function.
- **Visibility:** since 5.0 Object/Pose Mode use `pose_bone.hide` (per instance), separate from `bone.hide`. Driver **only on the pose bone**, simple expression `v < 0.5` / `v > 0.5` (runs without allowing scripts). A driver on `bone.hide` (armature) does not hide in Pose Mode and only hides bones in Edit Mode: remove it. Verified: in IK the FK disappears and the other way round.
- `custom_shape_wire_width = 2` to make it readable; `use_custom_shape_bone_size = False` and scale in meters.
- Panel and operator in a Text in the .blend with `use_module = True`. On reopening the file, it only registers if the user allows the file's scripts (Trust); otherwise, Text Editor → Run Script. Do not change that preference for the user.
- `spine` (pelvis) with free location acts as a provisional COG (the whole body moves with the IK paws planted).

## IK-only limb and loose digits

Rule: `method/ik-fk-controls.md`, "Structure per limb" (IK only) and "Reverse foot and planted paw" (loose toes).
- **IK only:** no `FK-` and no gear; the `DEF-` (or the bone with weights) has a single Copy Transforms, from the `MCH-IK-`. Verified (Blender 5.2.2): pole_angle −90° exactly on all four (knee and elbow at 0.000 mm from rest); Limit Distance stopped the wrist exactly at the radius; paws held to 0.0001 mm with the cog going down, forward and rolling; mirror of the controls 0.0001 mm. Evidence: cases.md, ROD-B.
- **Loose digits** (each finger or toe in its own chain, its base at the MCP, far from the tip of the hand bone): an `MCH-digits` with the pivot at the base of the hand, child of the `IK-paw` (it gives the rotation; with a full reverse foot, child of the last reverse-foot pivot), with a **Copy Location from the tip of `MCH-hand_aim`** (`head_tail = 1`); the FK chains of the digits under it and the digits' `DEF-` with Copy Transforms from the FK. Verified (Blender 5.2.2): with the ball at +20°, the digit tips stay put (0.000 mm) while the wrist lifts; with the reach limited, the base of the digit stays on the hand (0.000 mm). Before, with the DEF bones copying only the FK rotation, the tips drifted by several mm. Evidence: cases.md, ROD-B.

## Reverse foot and planted paw

Rule: `method/ik-fk-controls.md`, "Reverse foot and planted paw". Record the controls, the signs and the pivot positions in the rig's table and in the handoff record. Evidence: cases.md, ROD-B (a first reverse foot with heel and toe tip, then a rebuild with edges and toes).
- **Chain per paw:** `IK-paw` (world axes, on the ground under the base of the toes) → `IK-heel` → `IK-tip` → `IK-bank_in` → `IK-bank_out` → `IK-ball`; and `IK-bank_out` → `MCH-digits` → `IK-toes` → the toes' FK. Pivots with world axes, Euler XZY, translation locked, side color, "IK" collection.
- **One-sided Limit Rotation:** `IK-heel` only −X (up to −90°, rolls back); `IK-tip` only +X (up to 90°, over the claw of the middle toe); both with Z ±60° (swivel); `IK-bank_out` only Y, L +Y / R −Y; `IK-bank_in` only Y, L −Y / R +Y; edges up to 60°. `IK-toes`: −X lifts, +X bends toward the palm or the sole.
- **Sign, by the method's rule** (`method/ik-fk-controls.md`, "Reverse foot and planted paw", sign of the pivots): this layout passes. Heel, tip and toes have the same sign on both sides (the useful heel motion is −X, written in the rig's table); the edges flip (L +Y / R −Y), as Symmetrize produces, and Paste X-Flipped does the flip by itself. Pivots at the exact contact of each paw, even when L and R do not mirror (method rule); tell the user how much the sides differ.
- **Pivots:** lowest skin point in the planted rest (tip: claw of the middle toe; heel: back half of the hand or foot; edges: edge of the sole), brought to the rig's rest by subtracting the `IK-paw` translation.
- **On a rig that is already animated:** insert the new bones between `IK-paw` and `IK-ball` with a rest equal to identity; the action stays valid.
- Verified (Blender 5.2.2), on all four paws: tip +30°, claw fixed (0.000 mm) while wrist and ankle lift; heel −30°, fixed on the bone (0.000 mm) and on the skin within hundredths of a mm, the toe tip lifts; edges at 20°, the other edge lifts; toes −30°, the tip lifts with hand and foot fixed (0.000 mm). Evidence: cases.md, ROD-B.

## Structure per limb

Duplicate the deformation chain in Edit Mode (same roll):

| Chain | Prefix | Role |
| --- | --- | --- |
| Deformation | `DEF-` | The only one with `use_deform=True`, weighted on the mesh. Copy Transforms from the FK and the IK |
| FK | `FK-` | Controls the animator rotates (rotation; translation only where it makes sense) |
| IK | `MCH-IK-` | Chain the IK constraint solves; not a control |
| IK controls | `IK-` | Target (foot/hand), pole; without `use_deform` and without a parent in the chain |

- On each `DEF-`: two **Copy Transforms**, the first from the `MCH-IK-` and the second from the `FK-`, with the influence of the second driven by the switch property (0 = IK, 1 = FK).
- Switch property: custom property `ik_fk` (0–1, animatable) on the gear bone, e.g. `pose.bones["SW-leg.L"]["ik_fk"]`, with `id_properties_ui(...).update(min=0, max=1)`.

## IK

- **IK** constraint on the last bone of the `MCH-IK-` chain (shin, forearm), `chain_count = 2`, `target` = `IK-foot.L`, `pole_target` = `IK-pole.L`.
- **Pole angle:** depends on the roll; with bend = X it is −90° or +90° by the side the joint bends to: **measure**: apply, `view_layer.update()`, compare the knee with the rest; test −90, 90, 0, 180 and keep the one with ~0 mm error. Where to put the pole: `method/ik-fk-controls.md`, "Pole and reach".
- **Automatic + manual pole** (the skill's default with the leg in IK; rule above). Proven in 5.2 without the yaw of the foot, in `rig_lib.leg_rows` (frame at the middle of hip and paw, zero offset at rest). With the yaw, to be proven. Starting point: an `MCH-pole_frame.L` bone with no parent in the chain, **Copy Location** from an `MCH-hip.L` (child of the pelvis, at the hip; **never a bone of the IK chain itself**, such as `MCH-IK-thigh.L`: the pole then depends on the chain it steers and Blender reports a dependency cycle, verified in 5.2) and a second Copy Location from `IK-foot.L` with influence 0.5 (the middle of the line), then **Damped Track** to `IK-foot.L` (one axis along the line) and **Locked Track** on that axis toward a child of `IK-foot.L` placed on the foot's side (the side axis that does not change with flexion); `IK-pole.L` is a child of `MCH-pole_frame.L`, with its rest in the leg's plane on the bending side, ≥ `pole_clearance` (scale card) outside the skin; its location is the manual offset (zero = automatic). Test as in the rule: pole outside the mesh, constant distance to the line, plane following the foot's turn, offset adding up, switch without error, each measured after `view_layer.update()`.
- Foot with the target's rotation: the last bone (`MCH-IK-foot`) with **Copy Rotation** from `IK-foot`, or `use_tail=False` + inherited rotation. Full reverse foot from the first version: "Reverse foot and planted paw", above.
- **Reach limit:** **Limit Distance** on the IK target, mode `LIMITDIST_INSIDE`, target an `MCH-hip` ("Verified quadruped build", above), with the constraint before the IK reads the target.

## Switch that preserves the pose

Copy Transforms only blends; the switch that matches the pose is an operator (Python) called by the control.

- **IK → FK:** `fk.matrix = ik.matrix.copy()` (as in "Verified quadruped build", above); then `ik_fk = 1`.
- **FK → IK:** `IK-foot.matrix` = world matrix of `FK-foot` with the rest offset; `IK-pole` = `knee + normalize(knee - mid(hip, ankle)) * L`, then measure the knee and correct; zero the reverse-foot pivots, if any; then `ik_fk = 0`.
- **Shift + click:** `keyframe_insert` on the limb's channels (which ones: method, "Switch that preserves the pose").
- **How the animator calls it:** a button in a panel (N → the rig's tab) and a shortcut, in a small add-on such as `rig_ui.py` in the project folder, loaded in the `.blend` as a Text with "Register" on.
- **Test without clicking:** call the operator through `execute_blender_code` and measure. Targets: `method/ik-fk-controls.md`, "Switch that preserves the pose".

## Visible controls (custom shapes)

- Shapes are mesh objects in a hidden `WGT` collection (`hide_viewport` on the collection, out of the render). `pose_bone.custom_shape = obj`; `custom_shape_scale_xyz`, `custom_shape_translation`, `custom_shape_rotation_euler` adjust it without touching the object.
- **FK:** the bone aims along Y, so the ring is a circle of 1 m radius in the local XZ plane, scaled by the radius of the cross-section.
- **IK:** the ring or the foot box goes down to the ground with `custom_shape_translation`.
- **Gear:** mesh generated by script (tooth by tooth around a circle), child of the pelvis or the chest.
- **Color:** `pose_bone.color.palette = 'CUSTOM'` and `pose_bone.color.custom.normal/select/active`; by mode, through the switch operator (a driver on color does not exist, above).
- **Hide the inactive mode:** driver on `pose_bone.hide` ("Verified quadruped build", above). Untested alternatives: driver on `custom_shape_scale_xyz` → 0 (the bone can still be selected from the list); two bone collections `IK.L`/`FK.L` swapped by the operator.
- **Organization:** bone collections `DEF` and `MCH` hidden, `FK`, `IK`, `Switch`.
- Channels locked with `lock_location`, `lock_rotation`. `rotation_mode`: Euler in an order that keeps the twist axis Y out of the middle; test `'XZY'`/`'ZXY'` against gimbal in the most extreme pose of the cycle.
