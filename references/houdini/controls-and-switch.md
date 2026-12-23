# Visible controls and IK/FK switch

Verified (Houdini 21.0.792): the recipes, on a quadruped rig; the Houdini 22.0.466 sections point to their case. Rules: `method/ik-fk-controls.md` and `SKILL.md`, rule 8. Evidence: cases.md, DOG-A, DOG-B, ROD-H.

Houdini 21 templates (copy and adapt names, "What to adapt in each template"): `examples/houdini/configure_controls_sop.py` (`apex::configurecontrols` from a table of group, shape, t, r, s, color), `examples/houdini/ikfk_switch_sop.py` (H21 switch on top of the IK/FK Blend), `examples/houdini/ikfk_switch_check.py` (test through the graph), `scripts/houdini/refresh_scene_char.py` (21 only: the character stored in the `sceneanimate` nodes, without touching the keys).

## Applying to a scene (recipe)

_Houdini 21, with the own switch on top of the IK/FK Blend._

Run it through `execute` in the session with a window where the scene is open, showing each step to the user.

```python
import hou
SK = "<path-to-skill>/"                            # installed skill folder (change)
NET = hou.node("/obj/<rig>")                       # rig network
sv = hou.ui.paneTabOfType(hou.paneTabType.SceneViewer)

# 0. store the user's view and a backup (does not change the .hip path)
cam = sv.curViewport().defaultCamera()
hou.session.view0 = dict(state=sv.currentState(), frame=hou.frame(),
    display=[n.name() for n in NET.children() if n.isDisplayFlagSet()],
    template=[n.name() for n in NET.children() if n.isTemplateFlagSet()],
    cam=(cam.translation(), cam.rotation(), cam.pivot()))
print(hou.hipFile.saveAsBackup())

# 1. leave the Animate mode: it rewrites the stash when it exits
sv.setCurrentState("select")

# 2. IK/FK switch: Python SOP after the IK/FK Blend
sw = NET.createNode("python", "rig_c06b_ikfk_switch")
sw.parm("python").set(open(SK + "examples/houdini/ikfk_switch_sop.py", encoding="utf-8").read())
sw.setInput(0, NET.node("<ikfkblend node>"))
sw.cook(force=True); print(sw.errors(), sw.geometry().attribValue("ikfk_switch_legs"))

# 3. controls: configurecontrols after the switch, output to INPUT 1 of sceneaddcharacter
#    (the template creates or reuses the node; adjust names and table first)
exec(open(SK + "examples/houdini/configure_controls_sop.py", encoding="utf-8").read(), {"__name__": "x"})

# 4. Houdini 21 only (skip in 22): update the character stored in the sceneanimate nodes
anims = [n.path() for n in NET.children() if n.type().name().startswith("apex::sceneanimate")]
exec(open(SK + "scripts/houdini/refresh_scene_char.py", encoding="utf-8").read(), {"args": anims})

# 5. test: blend 0 equal to the old rig, IK->FK, FK->IK
exec(open(SK + "examples/houdini/ikfk_switch_check.py", encoding="utf-8").read(), {"__name__": "x"})

# 6. give the user's view back
v = hou.session.view0
for nm in v["display"]: NET.node(nm).setDisplayFlag(True)
for nm in v["template"]: NET.node(nm).setTemplateFlag(True)
hou.setFrame(v["frame"]); NET.node(v["display"][0]).setCurrent(True, clear_all_selected=True)
if v["state"] == "apexanimate": sv.enterCurrentNodeState()
cam = sv.curViewport().defaultCamera(); cam.setTranslation(v["cam"][0]); cam.setRotation(v["cam"][1]); cam.setPivot(v["cam"][2])

# 7. only with the user's ok
# hou.hipFile.save()
```

To show before applying: save a copy (`hou.hipFile.save(<copy>.hip)` in a Houdini without a window) and open it in a second Houdini with a window ("Showing in the Animate mode").

**Tested end to end** on a backup of the rig from before the switch: same result as the main scene. Evidence: cases.md, DOG-A.
- **Copy opened from another folder:** the `$HIP/geo/...` paths break ("Error while cooking", `Invalid source mesh_low`). First, `hou.hscript("set -g HIP = <folder of the original .hip>")` and `hou.hscript("varchange")`.
- **Step 4 goes through every `sceneanimate`**, including the user's test ones; it only replaces a character with the same name, and the keys stay the same.
- To change only the size or rotation of the gear: edit `SW_SCALE` and `SW_ROT`, reload the code into the Python SOP (`parm("python").set(...)`, `cook(force=True)`) and repeat step 4.

## What to adapt in each template

**`examples/houdini/ikfk_switch_sop.py`** (reads the character that enters the SOP):
- `LEGS`, one dict per limb: `leg` (Multi IK segment: `<leg>Root_ik`, `<leg>Polevec_ik`, abstract `<leg>_ikfk_abst`); `foot` (Reverse Foot segment: `<foot>Ankle_ik`, `<foot>BallRot_ctrl`); `chain` (the 3 IK joints; the IK/FK Blend creates `<joint>_fk` for each); `ball` (paw or foot joint); `body` (parent of the gear, pelvis or chest); `sw` (gear position in the world, in meters).
- `PIVOTS_RESET` (pivots zeroed when going back to IK); `SW_SCALE` and `SW_ROT` (size and facing of the gear, step 5 of the switch); `IK_COLOR`, `FK_COLOR`.
- **Prerequisites in the graph:** blend with 0 = IK and 1 = FK; the paw gets `r` from a lookat node (the template takes `connectedPorts(ball.r)[0]`); the BallRot is the parent of the aim target. Without a reverse foot (only Multi IK or Limb), remove the paw block and the BallRot block: mapping_b keeps only Root, Polevec and the IK target.
- A node without that name gives `KeyError` on cook; an empty `reset_b` = pivot names that do not exist.

**`examples/houdini/configure_controls_sop.py`** (runs through `execute` and builds the node):
- `NET` (the network); `rig_c06b_ikfk_switch` / `rig_c06_ikfk` (the input: the switch if it exists, otherwise the last component) and `rig_scene_add`.
- `CONFIG` through `add(group, shape, t, r, s, color)` and `sides("{S}_pattern")`: the group takes an APEX pattern (`L_*Ankle_ik`, `#tag`); `t` and `s` in meters, from the size table; `r` in degrees.
- IK paw offset (in the template, `t` with -0.075 and -0.155 in y) = height of the hock or carpus above the ground, in control space.

**`examples/houdini/ikfk_switch_check.py`:** `NET`, the names `rig_c06b_ikfk_switch` (new) and `rig_c06_ikfk` (old); `LEGS` (3 joints and the paw); the character in the clip (`_<char>.char_Base`); the animation nodes and the frames in `__main__`.

**`scripts/houdini/refresh_scene_char.py`** (21 only) is generic: it gets the paths of the `sceneanimate` nodes and replaces every `*.char` prim that exists in the input.

## Controls step by step

**1. Choose which joints get a control** (official Electra tutorial, `rigcharacter`): Main and Cog through Transform Driver (on the root and the pelvis); spine (root, tip, CVs) through Spline, parented to Cog; root, pole and target of each limb through Multi IK or Limb (segment tags per side: `L_leg`, `R_arm`...); ankle, heel, ball, ball rot, tilt A/B, toe and the abstract roll through Reverse Foot or Foot (tags `ankle` and `ball` on the joints, `L_foot`/`R_foot` on the limb); abstract and position of each limb through the IK/FK Blend; head through Look At; pin through Twist (up vector of the pin).

- **FK:** the tutorial empties the promote groups of Pack Character.
- **Names:** name and tag are case sensitive. `Segments` takes a tag name directly (`*leg`); `Driven` takes an APEX pattern (`#bind & #L_leg`).

**2. Write name, tag and shape on the skeleton itself, whenever possible** (`preparingskeletons`).
- `tags`: string array (Attribute Adjust Array).
- `properties`: dictionary (Attribute Adjust Dictionary) with the keys `promote` (`"t r"`), `shape`, `shapetranslate`, `shaperotate`, `shapescale`, `shapecolor`, `rord`, `xord`, `scaleinheritance`.
- The FK Transform reads these properties with **Use Shape Data**.

**3. Fill in the Shape tab of each component:** Multi IK (shape, color and scale, the same for root, pole and target); Transform Driver (shape, color and scale, per setup); FK Transform (shape, color through Use Node Color, scale); Foot (shape, color, rotation and scale); Reverse Foot (**scale only**). The rest, in step 5.

**4. Size:** `scale = desired diameter / size at scale 1` (the default is meant for a human; holds in 21 and 22). Measured in the library `$HFS/packages/apex/geo/3dTransform_ctrl.bgeo`, folder `/library`:

| Shape | Scale 1 | Note |
| --- | --- | --- |
| ball, star, cone | 10 cm | |
| ball_wires, box_wires, circle_wires | 12.5 cm | circle_wires in the XY plane, normal Z |
| cross_wires, *planes_wires | 25 cm | |
| torus | 14.6 cm | flat, in the XZ plane |
| box | 1 cm | |
| cogwheel | ~26 cm | not in the library; measured on screen |

Evidence: cases.md, DOG-A (sizes that came out wrong without this formula).

**5. Adjust the rest with `apex::configurecontrols`** after the last component. Template: `examples/houdini/configure_controls_sop.py`.
- **Parameters per item:** `control_group#` (name pattern); `use_shapeoverride#` + `shapename#`; `use_shapeoffset#` + `mode#=override` + `t#`/`r#`/`s#`; `use_color#` + `color#`.
- **Where it writes:** `properties["control"]` of each point of `Base.rig` (`shapeoverride`, `color`, `shapeoffset` as Matrix4), which is what Animate uses; the keys above (`shape`, `shapescale`) go stale and do **not** serve for checking. Check: `rig.points()` → `p.attribValue("properties")["control"]`.
- **Shapes used:** IK with a flat torus on the ground around the paw, a box on the root, `ball_wires` on the pole; FK with `circle_wires`, `r = 0 90 0` (the joints aim along X). The shapeoffset of the IK paw (levelled, at the hock) goes down to the ground with `t`.

**6. Connect to input 1 of `apex::sceneaddcharacter`.** On input 0 (the scene), the character comes in frozen: Animate draws the shapes at rest and only the gizmo moves.

**7. Update the `sceneanimate` nodes that already exist (21 only).** In 21 the stash keeps a **full copy of the character**, next to `animation` and `scene.graph`, and does not see changes in the rig (not in 22: `houdini/workflow.md`, "Animate state by script"). "Reload Scene" (N key) or `scripts/houdini/refresh_scene_char.py` (replaces only the `*.char` and checks the keys), outside Animate. Quick test that the rig changed: a new `sceneanimate` is born with the input character.

**8. Check that the animation did not change:** channels equal before and after; the new rig differs only in `properties["control"]`, with the same number of points and prims, the same connections and `P`; `Base.shp` and `Base.skel` identical.

## IK/FK switch step by step

_Houdini 21. In 22 the Limb and the Foot already create the switch (`<leg>_config_ikfk_switch`) with the same callback and matching targets; what is missing: `houdini/ik-fk-limbs.md`, "Quadruped IK/FK switch in 22"._

The H21 IK/FK Blend only blends (0 = IK, 1 = FK, `transform::Blend` on each joint); the switch below matches the pose with the same callback as the Limb. Template: `examples/houdini/ikfk_switch_sop.py` (paws with reverse foot). With a spline (tentacles): `examples/houdini/spline_fk_switch_sop.py`.

**1. Read the graph.** Per leg: the blend abstract (`<leg>_ikfk_abst`, parm `x`), the `<joint>_fk` chains, what feeds each joint, and whether the end paw or hand enters the blend. It may **not** enter: on a quadruped rig the paw got `r` only from the reverse foot lookat, even in FK. Evidence: cases.md, DOG-A.

**2. Give FK to what was left out.** Create `<ball>_fk` (child of the last FK, same restlocal) and connect it to the paw's `r`: `Lerp<Vector3>(r of the lookat, Explode(localxform of the FK · inv(restlocal)).r, blend)`.

**3. IK → FK targets:** proxies with identity restlocal, children of each rig joint. The callback reads the target's xform in `control_data`: every target is a TransformObject with `s` promoted and `shapeoverride="none"`. Exact.

**4. FK → IK targets**, tied to the FK chain: **Root_ik** on the FK hip or shoulder; **Polevec_ik** on the FK knee or elbow; **Ankle_ik** on the FK hock or carpus; **BallRot_ctrl** through the FK rotation of the paw. When switching to IK, `reset_b` zeroes Heel, Toe, TiltA, TiltB and **Ball_ctrl**. Care points:
- **Evaluated rest pose, not the product of the restlocals.** The relation of each target is `REAL(control) · inv(REAL(IK joint))`, with the graph evaluated at rest through `compileProgram` → `setParms` → `executeProgram` → `getNodeOutputData(node, "xform")`, on a **copy** of the graph. This removes the IK rest error. Evidence: cases.md, DOG-A.
- **Do not bring the hock into place through Ball_ctrl:** the paw aim uses its orientation, and rotating it twists the paw ~97% around its own axis. Ankle tied to the hock and Ball_ctrl zeroed: exact.
- **The aim (lookat) does not follow the BallRot as a rigid body.** It rotates the paw by the same angle, on another axis: `paw_rotation = Cᵀ · BallRot_rotation · C`, with C fixed per paw (evidence: cases.md, DOG-A).
  - Measure C in the SOP itself: three 2° rotations on the BallRot, the axis of each paw rotation, and orthonormalization by SVD.
  - BallRot target: `C · (P0ᵀ · FK_rotation) · Cᵀ`, with `Value<Matrix4>`, `Multiply<Matrix4>` and `transform::Explode` on the `r` of a TransformObject that is the child of a frame tied to the FK hock.

**5. Switch gear:** `rig::AbstractControl` with a promoted `__spare__` toggle.
- **Control properties:** `type="__toggle__"`, `shapeoverride="cogwheel"`; `parms.entries = ["IK", "FK"]`, `animatable=True`; `script_callback:selection`: code that calls `apex.stateutils_2.spaceSwitchControlAction(state, setkeys)`, with `setkeys = device.isShiftKey()`; `script_callback:settings` = `parm` `"<leg>_ikfk_abst:x"`, `mapping_a` {FK control: proxy}, `mapping_b` {IK control: target}, `reset_b` (the zeroed pivots), `setparmvalue` `True`.

- **Size and facing:** 3 cm = `buildScale(0.115)`; `buildRotate(0, 90, 0)` makes it face the side view, with the character looking toward +Z (with `(0, 0, 90)` it appeared edge-on, like a line). Child of the pelvis or the chest.
- **Color by mode:** `rig::ControlShape.color` ← `TwoWaySwitch<Vector3>(orange, green, blend > 0.5)`.
- **Hide the inactive mode:** `rig::ControlShape.visibility` on each FK control (visible with `is_fk`) and on each IK control or pivot (visible with `is_ik`). As the Limb does it (read in 21; the 22 switches in `examples/houdini/h22/` use the same): `rig::ControlShape` with `control` ← the control's `xform`, loose in the graph, with no outputs connected.

**6. Node order:** switch after the IK/FK Blend and before `configurecontrols` (to adjust the shape of the new controls); then step 7 of the controls.

**7. Test** (goals: `method/ik-fk-controls.md`, "Switch that preserves the pose").
- **Without Animate:** `examples/houdini/ikfk_switch_check.py` imitates the callback (reads the target, resolves t and r from parent to child, re-evaluates and changes the blend) and proves blend 0 equal to the old rig on frames of the animations. With the automatic clavicle, the imitation failed.
- **Real click, by script:** as in 22 (`houdini/workflow.md`, "Animate state by script"), but in 21 the click was `state._executeControlCallback(state._findControlCallback(control_path=path), device=None)` and the FK pose before the click back, `state.updateControls({rig: {parm: value}}, [paths])`. Goal reached: IK→FK and FK→IK at hundredths of a mm and of a degree. Evidence: cases.md, DOG-A.
- **Angle:** on a spine joint with scale (the spline stretches), the trace formula gave 3.8° for equal matrices. Do not use the trace formula when the matrices carry scale.
- **Not tested:** Shift+click (key on the current frame and on the previous one).

## Showing in the Animate mode

PrintWindow, framing and template: `houdini/workflow.md`, "Images: viewport, ROP and Animate". Also:
- Projecting the shape onto the render was misleading.
- In 21.0.792 the window had to be **maximized** (`hou.qt.mainWindow().showMaximized()`). In the user's window, do not maximize or cover it: use a copy in a second Houdini, and store and give back the user's view (steps 0 and 6 of the recipe).
- **Do not use** `runStateCommand("frameSelectedControls")`: in 21.0.792 it breaks (`'State' object has no attribute 'frameSelectedControls'`) and opens a modal dialog that freezes the MCP. If it freezes: `PostMessage(WM_CLOSE)` only on the "Houdini" window of the dialog, in that process.
- Changing the current node in the network editor takes the viewer out of Animate.

## From the SideFX forum (posts from the Houdini 20 era, APEX still changing)

- Well-oriented joints make it easier to place the shape. Pole in front of the knee: `method/ik-fk-controls.md`.
- Configure Controls once had problems when packing the character to bgeo: test the rig saved in another scene.
- In those posts IK/FK matching did not exist ready-made; the expected way was the callback in a control script, the one used here.

Sources:
- H21 docs: `character/kinefx/preparingskeletons`, `rigcharacter`, `rig_components/multiik`, `reversefoot`, `foot`, `fktransform`, `ikfkblend`, `nodes/apex/rig--ControlShape`, `nodes/sop/apex--configurecontrols`.
- Code: `$HFS/packages/apex/python3.13libs/apex/stateutils_2.py` (`spaceSwitchControlAction`) and `$HFS/packages/apex/viewer_states/apexanimate.py` (`onCommand`, `_executeControlCallback`).
- Forum: https://www.sidefx.com/forum/topic/96677/, https://www.sidefx.com/forum/topic/93900/, https://www.sidefx.com/forum/topic/97084/, https://www.sidefx.com/forum/topic/100523/.

## In Houdini 22

- Shapes: `examples/houdini/configure_controls_sop.py` still applies (`configurecontrols` with the same interface). The names change (`ToeTip_ctrl`, `C_main`, `<joint>_fk` coming from Limb/Foot, `ClavTarget_ctrl`). Without configuring, the components all come out yellow, with 12 cm IK boxes and a Main of ~2 m.
- **FK ring:** `circle_wires` with r = (0, 90, 0), around the X axis, which aims at the child; size from the skin slice (`method/ik-fk-controls.md`).
- **Shape on R mirrored by behavior** (Houdini 22.0.466; rule in `method/ik-fk-controls.md`): R has the rows (x, −y, −z) of L, so the shape `t` on R = `sx * t` of L. With the same `t`, the eyelid balls and the eye ring on R ended up behind the eye. Evidence: cases.md, DOG-B.
