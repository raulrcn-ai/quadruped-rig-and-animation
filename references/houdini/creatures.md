# Creatures in Houdini (APEX): mechanics and measured cases

Rules: `method/creatures.md`, in the sections with the same title.

Verified: Houdini 21.0.792 on an octopus (cases.md, OCT); tail with Spline 2.0 and spline/FK switch on 22.0.466 (cases.md, DOG-A). The octopus was not rebuilt in 22: for a new limb, follow the tail model.

## Skeleton

Positions in a wrangle; one tag per limb.

## Curve per limb

Spline 2.0 in `apex::autorigcomponent::3.0`: `segments` = the tags, `driven` = `#bind`; `custom` with the number of controls (7) and `name` = "ctl" → `ctl_arm_L1_01`…`07` (a `{segment}` in Name becomes a literal `_segment_`). The shape comes from the **position** of the controls: rotating a middle one bends nothing. `apex::packcharacter`: input 1 mesh, 2 skeleton.

## FK together with the curve

_H21 (octopus). In 22: the tail, below, and `examples/houdini/tail_switch_sop_h22.py`._

The Spline writes the world transform of each joint straight into the `xform` input: the FK `r` of the joint does nothing. Both ways below are a Python SOP that edits the graph.

- **Additive:** `new_k = R(r_k) · (spline_k · inv(spline_parent)) · new_parent` (row convention).
- **Exclusive switch** (`examples/houdini/spline_fk_switch_sop.py`): a chain `<limb>_NN_fk` with t and r promoted; the final joint gets `local = blend(spline·inv(parent)·inv(restlocal), fk.localxform·inv(restlocal))` (the `local` input multiplies the `restlocal`, `houdini/assembly.md`); slider `<limb>_ikfkblend`; proxies `<limb>_NN_proxy` (spline → FK); targets `ctl_<limb>_NN_match` (FK → spline); toggle `<limb>_ikfk_switch` with the Limb callback (`su.spaceSwitchControlAction`, `mapping_a` / `mapping_b`), Shift+click writes keys; `rig::ControlShape` with `TwoWaySwitch<Vector3>` over the Bool `is_fk` (blend > 0.5) and `visibility`.

Through `invokegraph`: rest pose in both modes, exclusivity, and spline → FK all matched to a fraction of a millimetre; FK → spline from a rotation-only pose has an error of a few millimetres with 7 controls. Not tested: the click in Animate. Evidence: cases.md, OCT.

## Tail: curve with curve/FK switch

H22.0.466. Evidence: cases.md, DOG-A.

- `spline::2.0` (the default of `autorigcomponent::3.0` in 22): `segments="tail"`, `driven="#tail"` (tag on `tail1..tail_end`), `rootparent`/`tipparent = pelvis`; rest pose ≤ 0.04 mm.
- Without "Custom": 4 controls (`<seg>Root_ctrl`, `RootCv`, `TipCv`, `Tip`), one Bezier. With `custom=1`, `numcontrols=7`: `Tail_tail_01..07` (named from `name`), two Beziers.
- Take the tail out of the FK promotion of the Pack (the switch creates `tailN_fk`). Switch: `examples/houdini/tail_switch_sop_h22.py`; root and tip with `_match` targets.
- Non-linear fit: a callback on the toggle (`examples/houdini/tail_switch_callback_h22.py`) that calls the native switch and, for FK → spline, runs Levenberg-Marquardt over the graph of `graph_parms["Base.rig"]` without the geometries, starting from the `_match` targets, and applies the 7 CVs with `updateControls`. With Shift, it writes keys already refined.
- 3 controls: NURBS order 3, `stretch=0`; the middle CV is a child of a `_follow` (restlocal from the evaluated graph) with position `Lerp<Vector3>(Explode(base).t, Explode(tip).t, 0.5)` and the rotation and scale of the base (`transform::Build`). Do not use `transform::Blend(base, tip)`.
- **`pinroot=0`.** The default `pinroot=1` keeps the first joint at rest: it flattened and twisted the tail base in Animate.
