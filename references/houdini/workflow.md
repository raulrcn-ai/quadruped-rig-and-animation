# Houdini 22: chain, components and pitfalls

Verified (Houdini 22.0.466): on a quadruped rig of 49 joints rebuilt from scratch, on a second dog rig and on a rodent rig that stands up and walks on all fours. Sources: the installed manual (`news/22/kinefx`, `character/kinefx/apexupdates_H22`, `autorigbuilder`, `rigcharacter`, the component pages), Houdini 22 code (`packages/apex/python3.13libs/apex/stateutils_2.py`, `viewer_states/apexanimate.py`) and measured tests. Forum posts and tutorials for 22 were few when this was written. Evidence: cases.md, DOG-A, DOG-B, ROD-H.

Here, what is specific to 22; the rest went to the reference of each step (`houdini/INDEX.md`, "Workflow").

Scripts that serve as templates for this chain: `examples/houdini/h22/rig_bench.py` (bench that evaluates the rig graph) and `examples/houdini/switch_real_h22.py` (switch test through the real click).

## KineFX or APEX only?

The logic can be all APEX: FK, IK, feet, switch and the **deformation** (Bone Deform component with the hi mesh inside the rig, no longer the `bonedeform` SOP after the pose; this reinforces the rule of fixing deformation in the rig). The preparation stays in KineFX SOPs (steps 1–4 below). The skeleton (`Base.skel`) also comes from a Skeleton SOP or from the Autorig Builder guide (it creates joints without an input skeleton); there is `skel::OrientJoints` in APEX; there is no APEX capture component.

## Chain that worked

1. Joint table (L side + center) → `kinefx::skeletonmirror` (22 already ships with `L_`→`R_` and "Update Existing Joints").
2. `kinefx::orientjoints::2.0` with one operation per chain (`houdini/orientation.md`, "Orient Joints 2.0 (Houdini 22)"). Replaces the `orient_convention.vfl` wrangle.
3. Tags wrangle.
4. `kinefx::jointcapturebiharmonic` on the low and the hi mesh, `skelgroup = @name!=root`.
5. `apex::packcharacter` with **Add FK and Bone Deform Components** (`addbaserig=1`): FK on every joint + Bone Deform. Promotion groups only with the FK that the animator rotates.
6. `packfolder` adds the hi mesh as `Hi.shp`: the same rig deforms it.
7. `apex::autorigcomponent::3.0`, in this order: **Root** → **Spine** → **Neck** → **Limb** (front legs, scapula as clavicle) → **Limb** (hind legs) → **Foot** (front) → **Foot** (hind).
8. `apex::configurecontrols` → `apex::sceneaddcharacter` (input 1) → `apex::sceneanimate`.

Evidence: cases.md, DOG-A (capture time).

## Components in 22 that replace older setups

| Before (H21) | In 22 |
| --- | --- |
| Multi IK + IK/FK Blend for a 3-joint leg | **Limb**: IK, FK, blend and switch in one piece. `clavicle="#clavicle"` (tag on the scapula and the shoulder) uses the scapula as the clavicle, with `Clav_fk` and `ClavTarget_ctrl`. On the hind leg, `clavicle=""`. **On a quadruped: `clavicleamount=0` and `leveltip=1`** (`houdini/ik-fk-limbs.md`) |
| Reverse Foot | **Foot**: same pivots (`Heel_ctrl`, `ToeTip_ctrl`, `TiltA/B_ctrl`, `Ball_ctrl`, `BallRot_ctrl`), plus the paw FK (`<ball>_fk`), and it rewrites the Limb switch for `Ankle_ik` and `BallRot`. Smaller rest error than the Reverse Foot (evidence: cases.md, DOG-A) |
| Own IK/FK switch SOP (`examples/houdini/ikfk_switch_sop.py`) | `<leg>_config_ikfk_switch` of the Limb: IK/FK toggle with `spaceSwitchControlAction`, maps in both directions, and "Switch Visibility" |
| `bonedeform` SOP for the hi mesh | Bone Deform component with `restgeo`/`outputgeo` = `Hi.shp`, or the extra shape in the character |
| Transform Driver for Main | **Root**: creates `C_main` and sets the `root` tag, which the Spine uses as parent (`rootparent=#root`) |

## Components: pitfalls

- **The dialog "Input Character has a Guides Skeleton. Do you want to use it?" freezes Houdini and the MCP** (verified again on Houdini 22.0.466). It comes from the `OnInputChanged` of `apex::autorigcomponent::3.0` when the input has `Guides.skel` (created by Pack Character). Order: `createNode("apex::autorigcomponent::3.0")` (without `::3.0` you get version 1) → `parm("inputguidename").set("Guides.skel")` → `componentsource` + `pressButton()` (changing `componentsource` does not load the interface) → **only then** `setInput(0, …)`. If it opens: close the "houdini" window of that process with `PostMessage(WM_CLOSE)` (user32), without waiting for the timeout.
- **Promotion in Pack Character is an APEX path pattern.** `@name=a,b,c` loses the first name without warning (an ear joint was left without a control). Use names separated by spaces.
- "hidden/disabled" warnings and slider range warnings when writing parameters by script: noise, not an error.

From an FK rig built in Houdini 22.0.466:

- **Component tags = `s[]@tags` (plural), a point attribute on the skeleton.** Written as `tag`, the Twist ran without error and did nothing.
- **Twist component (source `twist`):** `segments` with the twist joints (`*_arm_twist_*`), `pinroot`, `pintag` `pin`, `addcontrol 0`. Its root is a LookAt that flips with the arm forward: fix in `houdini/limits-and-twist.md`, "Arm twist root".
- **Joint Rotate Corrective (source `rotatecorrective`) for the elbow half-rotation** (pointed to by the 22.0.466 manual for "the deformation of elbows and knees"; driven is a child of the driver; Max R = rotation of the driven at the Driver Max Angle): the sign of Max R is the opposite of what it looks like. With +Z = flexion, Max R = **+75 at 150°** (and Min R −15 at −30°, `usemin`) gave the exact half; −60 turned to the wrong side. Check on the bench: half = θ/2 of the elbow, over the whole range. Evidence: cases.md, ROD-H.

## Animate state by script

Measured in Houdini 22.0.466. Evidence: cases.md, DOG-B, ROD-H.

- **In 22 the `sceneanimate` does not store a copy of the character**: the `animation` parm only has the clip, and the rig comes live through the input (`refresh_scene_char.py` only works in 21). Verified (Houdini 22.0.466): the stash of every `sceneanimate` in a scene has only `animation` (and `scene.graph` in one of them), no `*.char`.
- `apex::sceneanimate` now requires a **scene** at its input (or turn on "Allow APEX Characters").
- **Enter Animate:** `sv.setPwd(network)`, `no.setCurrent(True, clear_all_selected=True)`, `sv.setCurrentState(no.type().defaultState())` (`apexanimate`); then `vp.changeType(hou.geometryViewportType.Right)`, `vp.frameAll()`, `state._selectControls([])` (state through `sv.runStateCommand("getState", d)`), PrintWindow, `vp.changeType(...Perspective)` and `sv.enterViewState()`.
- **Click by script** (the real click on the switch): `_executeControlCallback(path, code)` changed its signature. State through `sv.runStateCommand("getState", d)`; `state._selectControls([p], primary_control=p)` and `state.handleControlCallback(p)`; values in `state.scene.getData(RIG + "/graph_parms")`. `state.updateControls({rig: apex.Dict}, [paths])` requires `apex.Dict`, not `dict`.
- Leave Animate by script: `sceneViewer.enterViewState()`. `setCurrentState("view")` fails in 22.
- **Animate pose without a key:** the value lives in the `defaultValue()` of each `ChannelPrim` in the `animation` stash (`/animation/default.clip/_<char>.char_Base`, channel `<control>_<parm><comp>`, for example `R_frontlegTarget_ik_ty`). Write it with `ch.setDefaultValue(v)` (`Clip` class of `scripts/houdini/scene_keys.py`) and `commit()`, outside Animate, with the stash saved first to a `.bgeo.sc` and the channels with values listed before and after (only the requested ones change).
- **Check `rig.displayNode()` before capturing Animate:** opening Animate from the viewer creates a new `apex::sceneanimate` (`rig_animate1`) with the display flag, and its pose shows on top (an arm raised). **It may be the user's own test** (keys on the shoulder, on the spine): never delete it without asking; only give the display flag back.
- **Crash of the pick in a Python viewer state** (`_queryPrimOnDrawables` → `DM_Widget::Renderer::drawPick`), twice in one night, once without touching the stash: save at every step and leave Animate (`enterViewState`) after capturing. If you keep a log of Houdini crashes, record it there.

## Images: viewport, ROP and Animate

- **Image with the Animate controls: PrintWindow** (user32, flag 2) of the main window. The viewport `capture` and the flipbook do not draw the controls. Frame with `viewport.frameBoundingBox(hou.BoundingBox(...))`. In 22 it works without maximizing (in 21.0.792 it needed it): `scripts/houdini/printwin.ps1 -procId <pid> -out <png>`. Side view: `viewport.changeType(hou.geometryViewportType.Right)`, back to Perspective at the end.
  - **Only with the window visible:** when covered, Houdini does not redraw and you get the previous image. Check the view label in the image.
  - **Minimized**, it comes out at 160×28 px. `user32.IsIconic(hwnd)` to know; `ShowWindow(hwnd, 9)` restores, `ShowWindow(hwnd, 6)` minimizes again at the end.
  - **The viewport does not redraw in the middle of an `execute` call**, not even with `processEvents`: pose in one call and capture in the next. For video, the OpenGL ROP, which works inside a call.
  - Ready-made function: `examples/houdini/h22/window_capture.py`.
- **Yellow-orange controls after a test by script:** selection highlight (`switch_real_h22.py` leaves the controls selected). Call `state._selectControls([])` first; the real color is in `properties["control"]["color"]` of the promoted nodes.
- **Template flag on the `sceneanimate`** (the user's) draws a second copy, in wireframe on top: turn it off only to capture, then back on.
- **OpenGL ROP for skeleton images** (Houdini 22.0.466):
  - with `transparency` and `Alpha` on the mesh, the ROP kept the transparent geometry of the previous render (with an empty node on display, the previous mesh came out, cut);
  - in a merge, mesh edges (Convert Line) and bone tubes (Polywire) came out with "capsules" of a few cm on the arms that do not exist in the geometry;
  - what worked: each layer alone (edges, bones, joints, axes), a new ROP for each view, overlaid with PIL (`examples/houdini/h22/render_layers.py`).
- **OpenGL ROP for comparison images:** with a square camera in a viewport of another aspect ratio, the viewport capture comes out stretched ~20% vertically. In the ROP, turn off `shadows`: the shadow map made a black rectangular stain that looked like skin going through the forearm.
- Deformation preview without Animate (the state's pose does not come out in the cook): apply the bench pose in a temporary `bonedeform`. A similar library: `examples/houdini/h22/pose_mesh.py` (rig mesh in a pose without Animate, bench + Bone Deform). With the window covered: only `capture` in `sheet` mode (OpenGL ROP) renders; `viewport` and `camera` give an old image. Hide the other objects in the scene and restore them.

## Skeleton and geometry by script

- **Posed skeleton of an APEX rig as a SOP:** `apex::sceneinvoke::2.0`, `outputmode=1`, extra output `/<char>.char/Base.rig/output`, key `Base.skel`.
- **`hou.Geometry.deletePoints` changes the order** of the points that remain: store `originalPoint` (original point number) before deleting. Without it, a point map was off by almost a meter and the lip test gave absurd results. `deletePrims` deletes the points left without a face: same thing.
- **`hou.Geometry.intersect` keeps its ray tree**: after `setPointFloatAttribValues("P", ...)` on the same geometry, the rays hit the old shape, with no error (a pivot search gave the same result over the whole grid). Make a new `hou.Geometry()` (`merge`) for each evaluation. It also ignores hits closer than 1 cm by default (`min_hit=1e-2`): for a ray leaving the surface, `min_hit=0.0002` and `max_hit`.
- **Grouping into a subnet** (`collapseIntoSubnet`, Houdini 22.0.466):
  - a SOP subnet takes at most 4 inputs (11 outputs); a group with 5 inputs has to be split;
  - the collapse **rewrites relative paths** of nodes inside a copnet taken along (a `sopimport` "high" became `../../../rebake_high`, pointing to nothing) with no error until the bake: check every path;
  - prove the reorganization by a hash of the output positions; a per-piece Quad Remesh is not deterministic, stays out of the comparison and needs a cache.

## New features not used yet

- **Autorig Builder** redesigned: templates (Biped, Mocap Biped and your own from the 2nd output), auto-orientation, selection sets. It is interactive; by script, the way is `autorigcomponent`.
- **Scapula** (component): asks for a "ray" geometry (`ScapulaRay.shp`) and a Limb clavicle; it would give the scapula slide that a quadruped built on Limb + Foot is missing. Chain (images in the 22.0.466 manual): **clavicle** near the spine with two children, the **shoulder** and a **"scapula" leaf** at the tip of the scapula; segment tag (`L_scapula`) on all three; `segments` without `#`. On a quadruped, the upper pivot of the scapula plays the clavicle; only the leaf is missing.
- **Multi IK 2.0**: Jacobian or CCD solver, twist rest against flips. In `rig::MultiBoneIK` there is an "IK with Constraints" solver with limit and damping per joint.
- **Set Driven Keys** + `apex::rigpose`, **Character Picker** (`apex::addcharacterpicker`), **Secondary Motion** in Animate (lag, jiggle, spring), Ragdoll with forces, animation cache and parallel evaluation on by default.
- **Spline**: new stretch/squash types (`stretchsquashtype`). Candidate for the tail.
- `apex::controlextract::2.0` for rig inversion (mocap → controls), now with the full skeleton.

## Good practices that changed

Orient Joints 2.0 instead of a wrangle (the audit `scripts/houdini/orient_audit.py` still applies); Limb, Foot and the native switch instead of the H21 setups, adding only what is missing (the paw). Still valid: measure in mm, tags and names are case sensitive, input 1 of `sceneaddcharacter`.
