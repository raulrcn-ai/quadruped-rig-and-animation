# Houdini: animate the APEX rig by script, props and constraints

Rules: `method/blocking.md`, `method/polish.md`, `method/limits-and-twist.md`. This file holds the mechanics. Verified (Houdini 21.0.729 and 21.0.792); parts for 22.0.466 are marked.

## Where the keys live

The `animation` parameter of `apex::sceneanimate` is Data/Geometry, with nested packed geometries:

```
animation
└─ default.clip
   ├─ _<char>.char_Base      ChannelPrims named <parm><comp>, e.g. L_shoulder_fk_ry
   └─ layer.data                (a float parameter takes only the name)
```

To write: `merge` each level into a new `hou.Geometry`, edit it, `setEmbeddedGeometry` from the inside out, then `parm("animation").set(root)`. The `Clip` class in `scripts/houdini/scene_keys.py` does this:

```python
import scene_keys as SK
clip = SK.Clip(node)   # finds the only "_<node>.char_Base"; the name follows the Scene Add Character node's name
clip.set_channel("L_shoulder_fk_ry", [(1, 0.0, None), (12, 45.0, None)])  # (frame, value, slope per frame)
clip.commit()
```

Leave the Animate mode before writing: while the state is active, it rewrites the stash. **In 22, on a node the user edited in Animate, a scripted write goes back to what the node had, even with the viewer out of the state** (Verified, Houdini 22.0.466: the state rewrites the stash on every cook). Write to a new node and check the stash again after another cook. Evidence: cases.md, DOG-B.

**`Clip.channel(name)` erases every key of the channel.** Make one call per channel, with all of its keys: channels in the outer loop, frames in the inner loop. The other way round, each frame erases the one before and only the last key is left. To change only a few keys, use `clip.existing.get(name)`. Check by reading `keyFrames()` on the written node. Evidence: cases.md, DOG-B.

## Key API

- `geo.createChannelPrim()`, `insertKey(f, False)`, `setKeyValue(f, v)`, `setKeySlope(f, s)`.
- **`setKeySlope` is per second:** slope per frame × `hou.fps()`. With the per-frame value, the planted foot moves in jerks.
- **`setKeyAccel` is the length of the handle in (seconds, value)**, not a duration: `h/3/fps * sqrt(1 + slope_per_second²)`.
  - These units were measured, not taken from the manual (the manual does not say). Measured on Houdini 21 against the planned Hermite curve. Evidence: cases.md, OCT.
  - Verified (Houdini 22.0.466): two keys 30 frames apart with a slope of 1 per frame. A `Bezier` segment with this handle gives the Hermite curve; without the handle it does not. A `Cubic` segment follows the slope without the handle. Over a full cycle, the written curve stayed within a fraction of a degree of the planned one, sampled every 1/4 frame. `setKeySlope` and `setKeyAccel` accept `hou.keyHalf.In` or `Out`. Evidence: cases.md, ROD-H.
- `extractRotates` above 90° gives equivalent triples: take the one closest to the previous key (`check_pose.unwrap_euler`), checked with `euler_channels` (`method/limits-and-twist.md`, section 6).
- **Stepped keys (blocking):** `ch.setSegmentType(f, hou.segmentType.Constant)` on each key (Verified, Houdini 21.0.792; the enum is in the 22.0.466 manual).
- **Frame and second:** the ChannelPrim API takes frames at the current rate (`insertKey(frame)`, `eval(frame)`, `length()` in frames; 22.0.466 manual). Read back with `eval(frame)`, not `frameToTime`. The stored time is in seconds: after `hou.setFps` the keys keep their duration and land on fractional frames. Decide the fps first. If it changes, move each blocking key to the nearest whole frame, or regenerate the parametric cycle per phase. Evidence: cases.md, DOG-B.
  - Verified (Houdini 22.0.466): manual (`hou.ChannelPrim`) plus a test on a rig. Both halves hold: the API takes frames, the storage is in seconds.
- **Channel name is `<parm><comp>`, with no separator:** `L_frontfootAnkle_ik_tx`, not `..._t_x`. With a wrong name the stash accepts it, the rig does not read it, and the rig stays at rest with no error. Check with a flipbook.
- The `invokegraph` dict uses the whole parm (`L_frontfootAnkle_ik_t: [x, y, z]`); the `sceneanimate` stash uses one channel per component.
- **Retime:** `ChannelPrim.moveKeyframes(indices, offsets)` moves keys without touching their values (22.0.466 manual). In the UI, use the Retime tool of the curve editor (new in 22).

## Cycle: closing frame

Rule: `method/blocking.md`, E7. Export with key N+1: on the ROP, last frame = N+1.

## `sceneanimate` without a stash

From scratch: `Scene().loadFromGeometry` → `addControlGraphForRig` → `initializeAnimStack()` → `saveToGeometry(out, "/animation /animation/**", input)`. This creates `catalog.data`, `default.clip/_<char>_Base` and `layer.data`.

A stash can come back empty in the saved file, with traces of the Animate mode. Keep the scripts that generate the keys, not only the `.hip`.

In 22.0.466: `addControlGraphForRig("/<char>.char/Base.rig")` (it warns that it is deprecated, but it works) plus `initializeAnimStack()` create only `catalog.data` and `default.clip/layer.data`. The character folder, which Animate creates on the first channel, has to be made by hand: a `_<char>.char_Base` package in `default.clip`, with the detail attribute `rig_path = "/<char>.char/Base.rig"` and one ChannelPrim per channel.
- **Check what was written through the rig itself:** `apex::sceneinvoke::2.0` after the animation node, `outputmode` unpacked, `frame = $FF`, `shapepattern = Base*`. It gives the animated mesh for render and flipbook.

## Convert world pose to control value

Poses in world rotation, converted (row vectors):
- FK: `local = Rrest · Wc · Wp⁻¹ · Rrestᵀ`. APEX FK controls follow `local · restlocal · parent`.
- IK target: `t = d · Rrestᵀ`.

Verified (Houdini 21) over a walk cycle: 0.1 mm error.

## Alternative path: `sceneaddanimation`

The documented path Control Extract → Rig Pose fails on a rig with Limb ("Cycle detected", a cycle of the Limb itself). This works:
- a Detail wrangle with animated spare parms writes the `parms` dict;
- the dict goes into `apex::sceneaddanimation::2.0` (inputtype `parms`, character = name of the Scene Add Character), before the `sceneanimate`;
- evaluate with `apex::sceneinvoke::2.0` (outputmode `unpacked`, animationclip `default`). For the skeleton, use the extra output `/<char>.char/Base.rig/output` with the key `Base.skel`;
- in `apex::controlextract`, `graphgeopath` needs the trailing slash: `/Base.rig/`.

## Pose pitfalls

Rule: `method/polish.md`, "Pose pitfalls". Examples: a leg at rest can already be almost at full reach, which leaves the IK no room; the thumb opposition is the local +Y of the first thumb joint. Evidence: cases.md, HUM.

## Prop in the scene

`apex::sceneaddprop`: input 0 = scene, 1 = geometry. `propname` carries the expression `$OS`: run `deleteAllKeyframes` before `set`. The control is `/<prop>.char/Base.rig/Control`.

## Prop constraint in the hand

The SOPs `apex::sceneconstraint` and `sceneaddconstraint` have no documentation and build an incomplete graph. Use the path of the animate state, `apex.constraintutils` (model in `examples/houdini/grab_constraint.py`):

1. `Scene().loadFromGeometry(node.geometry())`, then `addControlGraphForRig` for each `*.rig`.
2. `acu.buildConstraint(sc, driven, {"Driver": driver}, "Offset", parms, compute_matrices=False)`. With `compute_matrices=True` it fails without a viewport.
3. `pushConstraint`, then `loadConstraint`.
4. `sc.saveToGeometry(out, "/constraints/** /scene.graph", input_geo)` over the current stash, and `parm("animation").set(out)`.

Offset parms with no jump: `blend`, `components=7`, `offsettype="static"`, `static_driver_xform` (the wrist at the grab frame, evaluated on the rig), `static_driven_xform` (the prop at rest), `static_driver_local`. Measured: 0.0 mm error.

**Animated blend:** in `default.clip`, the folder `_constraints_<prop>_Base` with the detail `rig_path="/constraints/<prop>/Base.rig"` and the ChannelPrim `Control_blend`. Without `rig_path` the Scene refuses to load it.

## Blocking mechanics notes (quadruped, H22.0.466)

- **One node per animation:** its own `apex::sceneanimate` (`anim_NN_name`) coming out of `apex::sceneaddcharacter`, with the rest stash copied from the main node. The user picks one with the display flag.
- **Measure the sign of each channel on the bench** (1° or 1 cm) before blocking: which way is + for the COG, chest, pelvis, head, neck, spine, jaw and the paw controls. Signs depend on the rig; measure them on every new rig. Evidence: cases.md, DOG-B.
- **Planted paws through the IK:** Newton on `<leg>footAnkle_ik_t` (with `leveltip` it moves along the world axis, 2–3 iterations). An elbow or knee at 180° is a locked leg: lower the body or shorten the stride.
- **Cycles from parameters measured in the video** (period from the difference between frames in the leg region, phase and stance of each paw, stride), instead of reading all 4 paws on every frame.
- **Turning or rolling the whole character (`C_main`):** the pivot of `C_main` is the world origin, and the IK targets are its children. Rotate the target with it and correct by Newton in the axes of `C_main`. In a roll, keep the paws attached to the body (offset in `C_main` space) and raise the character at each angle until the trunk clears the ground. Evidence: cases.md, DOG-B.
- **Paws in the air with the body tilted or high:** target = shoulder or hip + offset. A target in world space ends up out of reach and the leg locks straight.
- **Numerical review of the written keys** (read the stash, rebuild the pose on the bench): leg above the animal's **fail** value (dog: 168°; `method/quadrupeds.md`, "How straight a leg may get") = IK out of reach; paw ball below rest = it goes through the ground; a paw on the ground moving between keys while `C_main` does not move = sliding (expected in an in-place cycle).
- **Gallop without locking the hind legs:** push on the toe tips at the end of stance (`Ankle_ik r.x` from 0 to the push value), plus the pelvis lowering and rotating at the peak with the hind legs back; the chest lowers on the push of the front legs. Evidence: cases.md, DOG-B.
- **Mesh in the review:** edge length against the rest pose and against frame 1 of the animation (this separates what the animation adds from what comes from the base pose). Count both stretch and squash (|log ratio|), per edge next to the nearest joint, per region, without merging loose pieces (claws, fur).
- Get the deformed mesh from the bench by applying the bench pose on a temporary `bonedeform` (the pose text does not accept `np.float64`).

## Full cycle from the blocking

- **Measure in the video relative to the chest**, with the scale from the withers height (or the body length): where each pair of paws lands and leaves the ground. Give the "paw on the ground" filter a tolerance of a couple of centimetres when the toes have light markings that read as ground contact. Evidence: cases.md, DOG-B.
- **Test the parameters on every frame**, not only on the key poses: largest elbow or knee angle and IK error. A leg that locks at the end of stance needs the scapula or hip to follow the paw (the IK root moves in z in proportion to the paw position), a push on the toe tips (`Ankle_ik r.x`) and a good stride centre.
- **Continuity in the cycle:** the paw rotation in swing starts from the push at the end of stance; jumping back to 0 sinks the paw between keys. A swing shaped with `sin^1.6` lands and takes off with no vertical speed. At lift-off this drags the toes: see `method/polish.md`, "Leaving the ground" (under "Physics after the curve, checked every 1/4 or 1/2 frame"). Evidence: cases.md, DOG-B.
- **Complete** with keys every 1–2 frames, slope taken from the curve itself (cyclic central difference). Check the written curves every half frame: sliding in stance, swing, below the ground, angles. Default: prefer the polish of `method/polish.md`; use dense keys only in the special cases listed there. Evidence: cases.md, DOG-B.
- Gallop: swing advance below 1 (the paw goes forward early and waits extended), neck stretched and head low, tail back.

## Blocking polish: breakdowns and spline

Rule: `method/polish.md`. Evidence: cases.md, DOG-B (run, approved).
- The polish goes on a new `apex::sceneanimate`.
- On a dog rig with native Limb and Foot, the controls of the planted extremity (the tertiaries) are `Ankle_ik` t/r, `BallRot` and the clavicle.
- Slope: derivative per frame × `hou.fps()` ("Key API").
- By script: `Clip.set_curve(name, [(frame, value, slope_in, slope_out)])`, slopes per frame (`scripts/houdini/scene_keys.py`). Read a written slope back with one-sided differences of 0.05 frame: closer than ~0.001 frame to the key, `eval` returns the key itself.
- Handle (`setKeyAccel` with `hou.keyHalf.In` and `Out`): h/3/fps · √(1 + slope²), with h in frames to the neighbouring key on that side and the slope per second.
- Written pose: `ch.eval(t)` on each ChannelPrim of the stash, at subframes (1/8 or 1/4).

## Record the blocking

Rule: `method/blocking.md`, E7. Its own node (`anim_<name>`, or `anim_NN_name` when numbered), as in "Blocking mechanics notes"; keys in `hou.segmentType.Constant`; write with `Clip` and read the stash back (0 difference). A new node has no stash: `ensure_animation(node, template, ikfk)` copies the folder from another node and clears its keys; it returns the channels that still carry the template's.
- **Write the mode of the clip on every IK/FK switch channel** (`clip.clear_all(ikfk=<value of the mode>)`, value from the handoff record), and read it back with the other keys. A clip keyed in FK with the switch left at the IK value plays in IK with no warning. Evidence: cases.md, RAC.

## Correction made by the user in the UI

Rule: `method/blocking.md`, E8. Leave Animate (`sceneViewer.enterViewState()`, `houdini/workflow.md`, "Animate state by script"), save the stash (`.bgeo.sc`) and write to a new node (the reason is in "Where the keys live"). Check the stash again after another cook.

## Review images

Rule: `method/blocking.md`, E6, and `method/blocking-special-cases.md`, "Pitfalls that already cost rounds".
- **One OpenGL render per hython process** in 22, with no window: the 2nd one crashes.
- Without a light, OpenGL comes out dark: put a light in the scene of the sheet.
- OpenGL ROP and viewport capture: `houdini/workflow.md`, "Images: viewport, ROP and Animate".

## Blocking pitfalls

Rule: `method/blocking-special-cases.md`, "Hard pose" and "Pitfalls that already cost rounds". Cases:
- **Hard pose:** follow the method (zero the pose, find the extreme, derive). Evidence: cases.md, DOG-B.
- **Hands in front of the body:** the search for the humerus twist ran with no pole. Pass the pole from the anatomy. Evidence: cases.md, ROD-H.
- **Hands that touch:** give the pose solver the hand direction (fingers forward) explicitly.
