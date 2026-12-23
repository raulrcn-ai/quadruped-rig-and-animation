# Quadruped in Blender 5: the whole path, rig to polish

**For a four-legged animal this file replaces the step table of `SKILL.md`.** Read it, `method/anatomy-and-joints.md` (§0, "Support check", "Foot type") and `method/paw-test.md`. Open another reference only when a check fails.

Nothing here is a translation of the Houdini rig: the pieces below were tested in Blender itself (`scripts/blender/rig_lib.py -- --self-test`, about 3 s; run it once before starting). What has not been done yet on a whole animal says so.

| Stage | With | Passes when |
| --- | --- | --- |
| 1. Mesh | `rig_lib.clean_mesh` | one body island, volume positive, real height, on the floor, facing -Y |
| 2. Bones | a text table + `make_armature`, `leg_rows`, `mirror_rows` | every joint inside the skin, picture looked at |
| 3. Rig | `leg_constraints`, `limit` | rest pose 0.01 mm, no "Dependency cycle" in the log |
| 4. Skin | `bind`, `Skin` | no point without weight, no leak, folds looked at |
| 5. Paws | 7 phases x 4 legs, judged by `scripts/common/paw_phases.py` | 28 of 28, sheet looked at |
| 6. Blocking | `write_keys(constant=True)` | the checks of `method/blocking.md`, E5 |
| 7. Polish | `write_keys` with slopes | the same checks every 1/4 frame, and the loop seam |

One build script and one config per character; what is wrong is corrected there and built again, never by hand in the .blend. Everything in `blender -b`, on a new file version each time.

**Scripts of the whole path (a hoofed animal, 5 bones per leg; a paw of 4 bones still has to be added to `step_lib.Legs`).** Two files per animal: the character config (bones, limits, coronet, loose pieces) and the step config (events, speed, trunk waves, tail). Everything in `blender -b`, seconds per run. A filled example of both: `examples/blender/horse_trot/`.

| Stage | Script | Reads -> writes |
| --- | --- | --- |
| 1-2 look | `ortho_ruler.py`, then `scripts/common/ortho_grid.py` | mesh -> orthographic pictures with a ruler and the bones |
| 2-3 | `build_rig.py` | character config -> armature |
| 4 | `skin_quadruped.py`; `closeups.py` for the folds, `region_skin.py` for a region over a whole action | -> weights |
| 4b | `control_shapes.py` (before the keys), `shapes_picture.py` to look at them | -> one shape per visible control, locks |
| 5 | `scripts/common/step_ref.py` (marks -> targets per frame), `paw_test.py`, `scripts/common/paw_test_sheet.py` | -> 28 poses judged, sheet |
| 6-7 | `step_keys.py ... blocking` or `polish` (`step_polish.py`) | -> action |
| check | `clip_check.py` (`--frames keys`, or `--sub 4`), `dump_motion.py` + `scripts/common/motion_graph.py` | -> one table, graph |
| show | `render_action.py --texture`, `scripts/common/clip_movie.py` | -> MP4, pose sheet |

A change of a joint or a weight reruns stages 3 to 7 (about 20 s): try a grid of positions in parallel instead of guessing. **When a fetlock, carpus or hock moved, run `step_ref.py` again first:** its targets are places of those joints. An old `ref.json` passed every check with the paw 13 to 17 mm off in the air.

## What is different from Houdini, and costs a round when forgotten

| Topic | In Blender |
| --- | --- |
| UV seams | A GLB comes cut at the seams. UVs are per corner, so welding keeps them; the custom normals break (up to 137° on a real model) and are written back. `clean_mesh` does both |
| Connected bone | ignores its location channel and any location constraint, with no message. Body, paws, pivots and poles are never connected |
| Location axes | the channel moves along the bone's rest axes, not the world. A bone that points to +Y with bend +X has the world's axes: use it for every control that translates or pivots |
| Side of a limit | Limit Rotation cuts the pose and leaves the key: clamp the value before writing |
| Order | constraints and parents are evaluated by a graph. A pole that copies the location of a bone of its own IK chain is a dependency cycle (a warning in the log, a wrong pose on screen): read the hip from `MCH-hip` |
| Straight leg | the IK does not bend a leg that is straight at rest, whatever the pole: the target was missed by the whole distance. The rest pose needs the bend |
| Reading a pose | after setting channels, `view_layer.update()`. `pb.matrix = M` right after moving a parent gives a wrong value without an update in between |
| Rest positions | `bone.head_local`, `tail_local`, `matrix_local`. `bone.head`, `tail` and `vector` are relative to the parent |
| Mirror | X the same value, Y and Z flipped |
| Loop seam | `AUTO_CLAMPED` stops at the first and last key: the walk hiccups once per cycle. Write the slopes |

## 1. Mesh

Import, `clean_mesh(obj)`, turn to face -Y, scale to H (withers), feet at z = 0. Look at the islands: eyes, teeth, mane and tail are often loose pieces with open edges. Gaps of 1-2 mm left by the generator open as black lines when the skin bends: weld them by distance on a copy, only the border points. **Look closely behind the elbow and at the groin now:** a step in the mesh there is not fixed by weights later.

## 2. Bones

The table: name, head, tail, parent, bend. Measure on slices and pictures of this mesh (`blender/anatomy-and-joints.md`). Legs through `leg_rows`, left side only; right by `mirror_rows`.

- **Trunk:** `root` on the ground (never deforms) > `CTL-body` (world axes, center of volume) > pelvis and spine, not connected to the body control. Scapula child of the chest; it is the root of the front leg.
- **Hoof (unguligrade):** five bones per leg, the last one from the **coffin joint** (center of the coronet ring, the top edge of the hoof) to the tip. Without that joint the fetlock cannot sink over a flat hoof. The coffin joint lies in the vertical plane of fetlock and tip.
- **Paw:** four bones, the last one the toes (or one chain per toe under `MCH-toes`).
- **Compare the lengths of the segments with the real animal** before the rig (`method/anatomy-and-joints.md`, "What the mesh does not show"). On the horse of cases.md, a femur 22% shorter than the tibia went with a hip placed too low.
- The knee goes forward and the elbow backward, each clearly off the line of the leg.

## 3. Rig

`leg_rows` + `leg_constraints` give one IK-only leg with the reverse foot: heel, toe tip, ball and toes. The two edges (bank in and out) are not in the script: add them by `blender/ik-fk-controls.md` when the action leans the foot sideways. The order is from the ground up, so whatever is below a pivot stays still when it turns:

`IK-paw > IK-heel > IK-tip > [hoof > IK-pastern at the coffin joint >] IK-ball at the toe base > metapodial, which is the IK target`

| Wanted | Channel (rotation X) |
| --- | --- |
| roll over the toe tip | `IK-tip` + |
| lean back at the touch | `IK-heel` − |
| wrist or hock moves over planted toes | `IK-ball` |
| **fetlock sinks, hoof flat** | `IK-pastern` −a and `IK-ball` +a (the cannon keeps its angle) |
| toes lift or curl (paw) | `IK-toes` − / + |

- **Pole angle: measured per leg, −90 or +90.** With every bend axis on world +X the hind legs gave −90 and the front legs +90, because the elbow goes backward. `leg_constraints` tries both and returns the error.
- **The pole lies exactly on the plane hip-knee-hock** (project it): one that is a few mm off turned the rest pose by 0.05 mm. `build_rig.py` does it, and uses the normal of that plane as the bend axis.
- The turn of the hoof is one number: below zero it goes to `IK-heel`, above to `IK-tip`, on the ground and in the air. `IK-paw` only translates, so no pivot unwinds against another. The hoof turns more than 100 deg in the world at mid-swing: the lock of `IK-tip` is a control range (0 to 125), not anatomy.
- The pole hangs from a frame in the middle of hip and paw, child of the body, with its rest exactly there. It does not follow the yaw of the paw (not needed for an animal that goes straight).
- Pulled past its reach, the leg lifts the paw off the ground with no gap in the mesh. Asking for a pose out of reach shows as a paw that floats, so check the paw height, not only the gap.
- One mode per part: legs IK, everything else FK, no switch (`blender/ik-fk-controls.md`, "Mode per part"). Spine, neck, head, tail, ears and scapula: the deform bone is the control.
- Limits with `limit()` from the animal's range table; the pose checker reads through `checker_matrices.py`.

## 4. Skin

1. `bind` on the body island (bone heat works in `-b`, no window needed). It fails on open or loose geometry: bind a closed copy and bring the weights back by index; loose pieces by rule (eyes, teeth: head; mane: the weights of the closest skin; a tail that is a loose piece: shared along its bones, never all on one).
2. Clean the leaks by region in numpy on `Skin.W`, then `Skin.write()`: left leg on the right side, leg on the belly, ears on the skull, tail on the thigh.
3. The hoof is rigid below the coronet line: 100% on the hoof bone. Claws the same on their toe.
   **Lower leg by distance along the bones, not by bone heat:** each joint bends over its own radius (1.1 to 1.7 times the half width) and the shaft stays rigid. The fold behind fetlock and carpus closes when the joint sits a little behind the middle of the section (6 to 12 mm on a 1.65 m horse): the front of the section flipped 0.8-1.9% of the faces in the air, the back none that count.
   **The breast belongs to the trunk.** Bone heat gave the skin between the forelegs up to 77% of the humerus, and it bulged with each step. `"trunk_hold"` in the config gives it to the chest, with a ramp to the limb (4 to 17 cm from the middle on a 1.65 m horse), then `"smooth_weights"`. Look from the front and at 3/4 with one foreleg forward.
4. Measure on `Skin.points()`, the same result as the modifier (0.0002 mm) without evaluating the mesh. Folds at elbow, stifle, armpit and groin in the poses of use, and **the stiffness of the forearm and the cannon next to them**: smoothing until the fold is gone makes the bone look like rubber.
5. **Preserve Volume** (dual quaternion) keeps more volume on a tube: 99% against 96% at a 90° bend, 98% against 87% at a 150° twist. It may bulge at the shoulder and hip, and a game engine does not have it. Start linear; compare both on the final folds. Corrective Smooth **lost** volume in the same test (91%).
6. A mesh with the same points and a corrected shape goes into the finished file by its coordinates: weights and keys stay. Never bind again for that.

## 5. Paw test

`method/paw-test.md`. Pose with the channels of stage 3, body still, judge with `paw_phases.judge` (points through `y_up`). For a hoof the metapodial turns over a flat hoof both ways, the fetlock sinks from settle to stance and comes back before heel-up, then the hoof rolls over the toe. The size of each angle comes from the marks of the reference.

## 6. Blocking

`method/blocking.md`. Order: trunk, planted paws, paws in the air, head and tail. In stance the pivot of the phase moves on a straight line at the speed of the treadmill (+Y, the ground goes back). Solve the paw controls for the marked angles (`blocking_lib.solve`, about 0.1 ms per pose without the mesh). The far side is the near side half a cycle later, Y and Z flipped. The tail gets its wave here (`blocking_lib.drive` and `tail_wave`), not from a stiff reference.

## 7. Polish

`method/polish.md`. A new action; the blocking stays.
- Slopes from `blocking_lib.slopes(..., period=N)`, written by `write_keys`: the F-curve is then the same cubic, to 0.0001.
- **A planted paw is solved against the floor on every stance frame**, with the slope of the solved motion (solve again at ±0.1 frame), not the slope of the curve. Only the paw controls get those keys.
- **Swing of a marked video:** smooth the marks over the cycle (second difference, periodic cubic spline) and take the slopes from that function; then add keys only where the curve misses it. The path joins the stance in place and speed by an offset that fades out in about 5 frames: spread over the whole swing it lowered the paw by 8 cm.
- After lift-off the turning toe goes through the floor (6 mm) even with the right speed: raise the path by the smallest early bump that clears it.
- Touch: the paw arrives slowly and already moving with the ground. Lift-off: with the speed of the swing. A jerk in the elbow or stifle there is spacing, not pose.
- **A hoof that lands stops turning, and the pastern takes the whole turn of the marks, twice as fast** (28 deg per frame against about 20 marked). `"touch_lead"` in the step config makes the pastern turn earlier: 21 deg per frame, at the price of up to 9 deg from the marks near the touch.
- Joint speed is judged against the same joint in the reference when it is marked, before the fixed number of the scale card.
- Fps before the keys: keys store frames, and changing it later changes the speed.
- Review: `scripts/blender/render_action.py`, many frames in one process (40 small Workbench images in 1.2 s), side and 3/4.
