# Blender: keys, blocking and polish by script

Rules: `method/blocking.md` and `method/polish.md`. Only the mechanics here. For a step cycle start from `blender/rig-build.md`, stages 6 and 7, and write keys with `rig_lib.write_keys`. Partly verified on a quadruped walk in Blender 5.2.2; the whole case, with the controls, is in `blender/quadrupeds.md`. The rest is **to be proven**.

## Key API

- Write: `pb.rotation_euler = ...; pb.keyframe_insert("rotation_euler", frame=f, group=pb.name)`. For many frames, creating the F-Curves and `keyframe_points.add(n)` + `foreach_set("co", ...)` is much faster.
- **Layered actions (4.4+). In 5.2 `action.fcurves` does not exist.** Verified (Blender 5.2.2): `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, rig.animation_data.action_slot).fcurves`. `ActionSlot` has no `.name`: use `.identifier` (for example "OBchar_rig", "OB" + the armature object name).
- **Handles in (frame, value) units**, not in seconds. For a handle of h/3 frames with slope s (value per frame): `handle_right = (f + h/3, v + s*h/3)`, `handle_left = (f - h/3, v - s*h/3)`, `handle_*_type = 'FREE'` (or `'ALIGNED'`). Separate handle on the way in and on the way out, with the h of each side (`method/polish.md`, "Curve"). Euler in radians.
- **Create curves in 5.x:** `act.fcurve_ensure_for_datablock(rig, data_path, index=i, group_name=pb.name)` creates the F-Curve in the rig's slot (`fc.evaluate(f)` already gives the right value). At the end, reconnect the action (`ad.action = None; ad.action = act; ad.action_slot = slot`): without this the pose does not change on `frame_set`; with it, it evaluates normally, also at subframes. Verified (Blender 5.2.2), on a walk polish. This replaces `action_ensure_channelbag_for_slot`, which was still to be proven.
- `AUTO_CLAMPED` is Blender's approximate Fritsch–Carlson. **It is not enough for a cycle:** without a Cycles modifier the first and last keys come out flat and the loop stops there (speed 0.005 against 0.17 per frame in the test). Write the planned slope with `'FREE'` handles of h/3: the F-curve is then exactly the cubic of `blocking_lib.curve` (0.0000001). Verified (Blender 5.2).
- Angles above 180°: write the raw value and run `bpy.ops.graph.euler_filter()` (or filter in the script) between keys (rule: `method/limits-and-twist.md`, section 6).
- Evaluate a pose without touching the user's timeline: `scene.frame_set(f)` changes the frame; save the user's frame and give it back at the end. Subframe: `scene.frame_set(int(f), subframe=f - int(f))` (verified, Blender 5.2.2), or `fcurve.evaluate(f)` for the channel only.

## Convert world pose to control value

- `pb.matrix = M_world_armature` and read `pb.rotation_euler` after `view_layer.update()`; or `pb.matrix_basis = arm.convert_space(pose_bone=pb, matrix=M, from_space='POSE', to_space='LOCAL')`. Verified (Blender 5.2): `pb.matrix = M` writes the channels in the bone's own order and lands on M, but only with a `view_layer.update()` after any change of a parent; without it the bone was 0.38 off.
- Euler closest to the previous key: `rotation_euler.make_compatible(previous_euler)` (verified in 5.2: −170° after 190° becomes 190°).
- IK paw at the point read (verified on a quadruped): `pose_bone.matrix = Translation(pivot) @ Rx(bend) @ rest`, pivot = target − Rx·(joint_rest − pivot_rest).

## Record the blocking

Rule: `method/blocking.md`, E7.
- One Action per animation (`anim_<name>`), linked to the armature by the slot.
- `keyframe_insert` of location, rotation and properties (`ik_fk`) on every control in every pose, then `CONSTANT` on all of them (`kp.interpolation = 'CONSTANT'`). Verified (Blender 5.2.2).
- **Limit Rotation cuts the key without warning** (the key stays beyond the limit, the visible pose does not): when writing, clamp each value to the control's limits. Verified (Blender 5.2.2): toe keys written past the limit were cut silently by the rig. Evidence: cases.md, ROD-B.
- Read back through the channelbag F-Curves ("Key API").

## Cycle: closing frame

Rule: `method/blocking.md`, E7. Play from 1 to N: `scene.frame_end = N`. This replaces the older practice "for the loop, repeat pose 1 on the last frame".

## Prop constraint in the hand

To be proven in Blender. Starting point: a Child Of constraint (or Copy Transforms) on the prop, with the wrist as target and the influence animated; measure in mm the jump when it switches on (offset on the grab frame).

## Correction made by the user in the UI

Rule: `method/blocking.md`, E8. To be proven in Blender. Starting point: copy the user's Action (`action.copy()`; the copy brings its slot and connects by itself, verified in 5.2) before writing by script, write the result into a new Action, swap `animation_data.action` and the slot, and check that the user's Action stayed intact.

## Review images

- Through the video camera. **EEVEE** when the reference is a render of the rig itself with a capture suit of colors (color attribute read by an Attribute node in the material): it gives the same image as the render, and the rig at 50% over the video can be compared color by color. Workbench only shows the attribute with `shading.color_type = 'VERTEX'` and without the render's light: only for quick looks, or with a texture (fast, 30 frames). Verified (Blender 5.2.2): EEVEE is fast enough for profile frames and many small close-ups per batch. Evidence: cases.md, ROD-B.
- A "video + rig outline | rig" sheet per key pose and a side-by-side mp4 with ffmpeg, at normal speed and half speed (verified). Playblast: `bpy.ops.render.opengl(animation=True)` to a file.
- Orthographic review cameras for the body sway (top, front, back), with an `ortho_scale` that fits the character in 16:9.
- `look` with an animation strip (several frames in one image) for a quick look.
- Many renders per process in `blender -b` are fine: 40 Workbench images in 1.2 s, verified in 5.2.

## Blocking pitfalls

- Script copies with variables at the top: regenerate the copy after editing the original.
- **`runpy.run_path` returns a copy of the globals:** a global created later by a function of the script only shows in `function.__globals__`; dicts that already exist are shared. Verified (Blender 5.2.2).
- Changing the fps (rule in `method/polish.md`, "Pose pitfalls"): `scene.render.fps`. To be proven; starting point: keys store the frame, so the duration changes and you have to resample.

## Blocking polish: breakdowns and spline

Rule: `method/polish.md`.
- The polish goes into a new Action generated from the blocking, without touching it.
- Measure every 1/4 frame with `frame_set` at a subframe ("Key API"). The skin against the ground comes from the evaluated mesh (`obj.evaluated_get(depsgraph)`) at the subframe: under a second per cycle on four paws. Plot speed and acceleration. Evidence: cases.md, ROD-B, DOG-A.
- A key on every frame for the paws follows the old rule (`method/polish.md`, "Keys").
