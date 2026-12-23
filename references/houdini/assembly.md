# Building the APEX rig by script

Verified (Houdini 21.0.729 and 21.0.792): on a humanoid test rig and an octopus rig; the Houdini 22.0.466 items point to their case. In 22, the node chain is the one in `houdini/workflow.md` and the bench through the graph is `examples/houdini/h22/apex_bench.py`. In 21.0.729 the Dynamic Motion HUD broke (`DynamicMotionParmManager` without the `tool` property); fixed in 21.0.792. Evidence: cases.md, HUM, OCT, ROD-H.

## Node chain

_Houdini 21. In 22: `houdini/workflow.md`, "Chain that worked"._

1. Oriented skeleton.
2. `attribadjustarray`: tags per limb on the 3 joints (`L_arm`, `R_arm`, `L_leg`, `R_leg`); `clavicle` on the clavicle **and** on the shoulder.
3. `apex::packcharacter`: input 1 = captured mesh, input 2 = skeleton (not input 0). `addbaserig=1`, `tpromotegroup` = root.
4. `apex::autorigcomponent::3.0` with `limb` (or Spline 2.0, see `method/creatures.md`).
5. `apex::sceneaddcharacter` (input 1).
6. `apex::sceneanimate`.

## Assembly pitfalls

- Version `::3.0`, `pressButton()` after `componentsource`, and the dialog that freezes Houdini: `houdini/workflow.md`, "Components: pitfalls". A Limb with an empty `clavicle` has also opened a dialog about guides.
- The Limb defaults parent the tip and the pole to `#root`. Without that tag on the skeleton, leave them empty; then the pole is tied to the tip and moves up with it.
- The automatic clavicle is the channel `L_armAutoClav_swt` (default 0.4); `L_arm_config_AutoClav` changes nothing in direct evaluation. Quadruped: `houdini/ik-fk-limbs.md`, "Native Limb and Foot" ("The Limb's automatic clavicle sinks the chest").
- On the Limb config gear, the format is `shapeoverride` = `cogwheel`.
- The scene package (`scene.graph`) inflates the bbox: the automatic framing of the capture is bad on that node.

## Testing without the Animate mode

_Houdini 21 (`invokegraph`). In 22: `examples/houdini/h22/apex_bench.py`, evaluating the graph directly._

`unpackfolder` with `/Base.rig` → `apex::invokegraph`. Input 2 takes the character plus a detail dictionary `parms`. On the `invokegraph`: `inputbindings=1`, `binddictattrib1`, `dictattrib1=parms`, `bindnamedprims1`, and `apexgeooutput` = `output:Base.shp` or `output:Base.skel`.

The control values (`L_armTarget_ik_t`) are in the control's local space, which inherits the wrist orientation. To test with a world position: `R_wrist @ (target - wrist)`.

Proofs: rest pose intact (all parms at zero → difference to the rest skeleton in mm); the control does what it says (one value at a time, measure the joint); sides mirrored (same value on L and R → symmetric positions); the limit holds the control, not only the hand (turn on IK Stretch and see the wrist stay on the sphere).

## Editing the rig graph in a Python SOP

A Python SOP after the autorig: opens `Base.rig`, edits it and writes it back. Templates: `examples/houdini/reach_limit_sop.py` and `examples/houdini/spline_fk_switch_sop.py`.

- API: `apex.Graph`, `loadFromGeometry` / `saveToGeometry`, `PackedGeometry.setEmbeddedGeometry`. Variadic `b` inputs need `addSubPort`.
- **Look up ports per node**, with `getInputPorts` / `getOutputPorts`: 0.1 s. Sweeping `allPorts()` took 75 s on an 8-limb rig.
- Input and output with the same name on a TransformObject (`t`, `xform`): `findPorts` does not tell them apart; in `allPorts` the input comes first.
- `getNodeParms()["restlocal"]` already returns a `hou.Matrix4`.
- **`setNodeParms(node, dict)` replaces the whole dictionary:** writing only `rord` erased `restlocal` (the wrist ended up far from its place). Read with `getNodeParms`, change the key, write everything back. Evidence: cases.md, ROD-H.
- `removeNode` asks for the path (`graph.nodePath(id)`), not the id. The node's wires go with it.
- **Control zero away from the model pose** (shoulder with the arm down on a T-pose model): rotate the control's `restlocal` (`buildRotateAboutAxis(Y, angle) · restlocal`, −45 in the template). Bind and capture stay in the model pose; Y −angle goes back to it exactly. Template: `examples/houdini/h22/zero_and_order_sop.py` (marks the node so it is not applied twice).
- **The `local` input of the TransformObject = offset ON TOP of `restlocal`** (22.0.466 manual: "local can also be understood as an additional offset for the restlocal"; verified on Houdini 22.0.466). `localxform = local × restlocal`. To drive a joint with a local matrix coming from outside (IK, blend), connect `desired_local × inverse(restlocal)`. Connected directly, the rest pose went in twice (shoulder far off in position and angle). Evidence: cases.md, ROD-H.
- **`graph.compileProgram()` fails silently:** after building, read `graph.errors()`. That is where it showed that `Multiply<Vector3,Float>` has a variadic `b` (needs `addSubPort`).
- In the code of a Python SOP, backticks are evaluated as HScript. Do not use them, not even in comments.
- **An accessory that adds rotation to a control** (closing the hand, tail curl, blink, curling the spine) **goes through `restlocal`, never through the control's `r` or `t`**:
  - `restlocal = transform::Build(r = sum of the terms) · original restlocal` (`Multiply<Matrix4>`), connected to the `restlocal` input of the TransformObject; `r` stays connected directly to `parms`;
  - an `r` coming from a computation (`Add<Vector3>`) takes the control out of Animate, the Configure Controls limit does not apply, and the sum is an Euler sum;
  - this method matched the direct sum exactly (0.0000 mm). Evidence: cases.md, ROD-H;
  - check at the end of the assembly: every control TransformObject with its `r` coming directly from `parms`.

## Spherical reach limit on the IK target

_Houdini 21, not tested in 22._ Rule: `method/ik-fk-controls.md`, "Pole and reach". The native limits (Configure Controls) are per axis, a box.

- **The control's `t` input stays connected directly to `parms`.** If it comes from a computation, Animate turns translation off ("move not enabled") and only rotation remains.
- Go in through the `parent` port: `pull = clamp(t×restlocal) − t×restlocal`, applied by an auxiliary TransformObject whose `xform` output goes to `target.parent`. Center carried by chest/hips. The automatic clavicle only adds reach: the sphere stays on the safe side.
- Not tested: interactive drag. Likely dead zone, because the saved value goes past the sphere and, when coming back, the control is slow to react.

## Visible controls and IK/FK switch

`houdini/controls-and-switch.md` (includes visibility and color by mode with `rig::ControlShape`).
