# Houdini: index

Read after `SKILL.md`. From here on, only `houdini/`, `examples/houdini/` and `scripts/houdini/`: nothing from `blender/`. What differs from Blender, and where to record a new difference: `method/program-differences.md`.

## Session and version

- These references were verified on Houdini 22.0.466, driven through a Houdini MCP server (called `houdini` here; with another one, use its equivalents, and without one, hython with scripts). With more than one Houdini open: `session list` and `attach` to the right port. Run heavy tests in a hython of your own, never in a Houdini that belongs to another session.
- Read `houdini/workflow.md`, which says what Houdini 22 replaced and what still holds. A reference marked "Houdini 21" counts as a case; in 22, verify it.
- Sources, in order: the pitfalls in this folder; the installed manual (`docs` of the `houdini` MCP; `search_help`/`get_help_page` if you have the `fxhoudini` MCP); Houdini's own code (`$HFS/packages/apex/python3.13libs/apex/`, `viewer_states/`); a minimal test in your own hython; the SideFX forum, with the date of the post (APEX changes with every version).

## Role → name in Houdini

| Role (in the method) | Houdini 22 |
| --- | --- |
| Bone | joint (KineFX) |
| Bone axis / bend / third | X / Z / Y (`houdini/orientation.md`) |
| Mirror | same value on all three axes |
| Pose in which the skin is bound | capture pose |
| Skin | capture (`jointcapturebiharmonic`) + Bone Deform in the rig |
| Key structure | stash of `apex::sceneanimate` |
| Animation mode | Animate state |
| Test bench (testing without a click) | `apex::invokegraph` / `sceneinvoke` (`examples/houdini/h22/apex_bench.py`) |
| IK | Limb component / `rig::MultiBoneIK` |
| Rotation limit | APEX Configure Controls (only on the Animate handles) |
| Reach limit (sphere) | Python SOP in the graph (`examples/houdini/reach_limit_sop.py`) |
| Switch and spaces | `component::AddSpaceSwitchControl`, callback `spaceSwitchControlAction` |
| Heavy test | your own hython |

## Pieces by body type (rule 3)

Native Houdini 22 feature first: Limb with Twist and Twist Rest, Twist, Ulna, Foot, Spline 2.0, Configure Controls with limits, `rig::MultiBoneIK` with limits.

| Body | First attempt in 22 | Read |
| --- | --- | --- |
| Humanoid, biped (out of scope: see `SKILL.md`; notes only) | Limb on the arm (clavicle, Twist, `leveltip=0`) and on the leg with Foot (`leveltip=1`), Spine, Neck. The Biped template of the Autorig Builder has not been tested yet | `houdini/assembly.md`, `houdini/ik-fk-limbs.md`, `houdini/limits-and-twist.md` |
| Quadruped | **`scripts/houdini/quadruped/build_quadruped.py`** (Limb + Foot on all 4 legs, scapula as clavicle, Spine, Neck, FK tail, with the corrections they need) | `houdini/rig-build.md`; the other references only when it points to them |
| Animal that stands up and walks on all fours | Own IK/FK per limb (the Limb failed), planted front paw, FK/spline spine, spaces | `houdini/ik-fk-limbs.md` (own IK/FK, reverse foot, paw, spine, spaces) |
| Tentacle, tail or long neck | Spline 2.0 per limb + spline/FK switch | `houdini/creatures.md` |
| Face | joints by region | `houdini/anatomy-and-joints.md` (mouth), `houdini/deformation.md` (face); "Face" group of `examples/houdini/h22/README.md` |

- **Quick Limb test:** after the component, does the graph have `<middle joint>_fk` (for example `L_elbow_fk`) and no `Failed to parent` warning? Does the rest pose stay in place? If not, use the own IK/FK (`houdini/ik-fk-limbs.md`) instead of patching. Evidence: cases.md, ROD-H (the Limb did not create the elbow FK).

## Workflow: the mechanics of each step

**Quadruped: `houdini/rig-build.md` is the whole path (steps 1 to 10).** The table is for other bodies, or for a part the script does not make.

| Step | Read |
| --- | --- |
| 1. Model | `houdini/model-fixes.md` (fix the pose before the rig) |
| 2. Skeleton | `houdini/anatomy-and-joints.md`; `houdini/quadrupeds.md` / `houdini/creatures.md` |
| 3. Orientation | `houdini/orientation.md` (Orient Joints 2.0) |
| 4 and 7. Skin | `houdini/deformation.md` |
| 5. FK rig | `houdini/workflow.md` "Chain that worked"; `houdini/assembly.md`; `houdini/limits-and-twist.md`; `houdini/controls-and-switch.md` (shapes) |
| 6. Range-of-motion table | per-channel template: `examples/houdini/h22/range_of_motion.py` (its values belong to one specific character; redo them for yours) |
| 8. IK/FK | `houdini/ik-fk-limbs.md`; `houdini/controls-and-switch.md` |
| 9. Spaces | `houdini/ik-fk-limbs.md`, "Control spaces (parent switching)" |
| 10. Limits | `houdini/limits-and-twist.md` |
| 11. Export | `houdini/export.md` |
| 12. Animation | `houdini/animation.md` |

## Controls and switch

`houdini/controls-and-switch.md` (recipe, shapes, color and visibility by mode) and `houdini/ik-fk-limbs.md` (Limb + Foot, own IK/FK, quadruped switch, pole, spaces). A control that translates along the world axes: `levelroot`. The native Spine has only `levelcog`, so chest and pelvis translate on the joint's axes: after the rig build, a SOP sets their rest frame to the world (the inverse of the parent's rotation) and everything that reads those controls multiplies by the old rest rotation as a constant; check +10 mm per axis on both (Rig ready 2). Evidence: cases.md, RAC.

## Rig ready: the tests in Houdini

- **Quadruped: `scripts/houdini/rig_check.py` and `paw_phase_test.py` are all of it** (`houdini/rig-build.md`, sections 4 to 6). The rest of this list is for other bodies.
- Channels, mirror and rest pose: `examples/houdini/h22/test_channels.py`.
- Switches through the real click: `examples/houdini/switch_real_h22.py`.
- **The paw test** (Rig ready 5): `scripts/houdini/paw_phase_test.py` (`method/paw-test.md`).
- Lock in the Animate state: `r_use_min_lock` (`houdini/limits-and-twist.md`).
- Export: `houdini/export.md`.

## Do not move what is the user's

- `layout` only with `paths`.
- A `kinefx::skeleton` stash with manual edits is the source of truth (`houdini/anatomy-and-joints.md`, "Tool pitfalls").
- Read and save the animation stash before writing to it.

## Files

| File | Use |
| --- | --- |
| `scripts/houdini/prep_model.py` | Generated or received model → clean mesh, checks and pictures; with `--joints`, the joint table over the mesh. Configs: `examples/houdini/h22/model.json`, `joints_quadruped.txt` |
| `scripts/houdini/quadruped/build_quadruped.py` | The whole rig of a quadruped from the mesh and the joint table. Config: `examples/houdini/h22/rig_quadruped.json` |
| `scripts/houdini/rig_check.py` | The one check of a rig: rest, skeleton, channels, mirror, sweep, switches, limits, skin; `--only` repeats a part. Writes the contract and the handoff record |
| `scripts/houdini/paw_phase_test.py`, `paw_phase_sheet.py` | The 7 phases of each paw on the rig, then the sheet and the step movie. Config: `examples/houdini/h22/paw_test.json` |
| `scripts/houdini/reference_print.py` | The rig in its capture suit, four views in one render, with every joint in pixels: the input of the video generator (`method/generated-reference.md`, sections 1 to 3) |
| `scripts/houdini/step_keys.py` | Keys of a step cycle from the marks and the phases. Config: `examples/houdini/h22/clip_walk.json` |
| `scripts/houdini/clip_check.py` | The one check of a clip: keys, and every 1/4 frame with `--sub 4` |
| `scripts/houdini/clip_review.py`, `clip_review_sheet.py` | Movie (side + 3/4) and paw sheets beside the reference |
| `scripts/houdini/clip_record.py` | Records the keys in a new scene and reads them back; `--read` takes the keys out of a scene |
| `scripts/houdini/rig_eval.py`, `review_shots.py` | Modules of the scripts above: the rig as a function (2.5 ms per pose), and many cameras in one render |
| `scripts/houdini/orient_audit.py` | Audits the orientation convention of a KineFX skeleton |
| `scripts/houdini/orient_convention.vfl` | Wrangle of the convention on a humanoid (in 22, prefer Orient Joints 2.0) |
| `scripts/houdini/scene_keys.py` | `Clip` class: reads and writes keys in the stash of `apex::sceneanimate` (`set_channel`, `set_curve`); `ensure_animation` gives a new node its folder |
| `scripts/houdini/render_action.py` | Review images of a recorded action, over a floor that slides with the treadmill. Opens the scene in memory, never saves |
| `scripts/houdini/refresh_scene_char.py` | Houdini 21 only: updates the character stored in the `sceneanimate` nodes. In 22 the stash does not store the character |
| `scripts/houdini/printwin.ps1` | Captures the Houdini window with the Animate controls |
| `examples/houdini/reach_limit_sop.py` | Spherical limit on the IK target (Python SOP in the graph) |
| `examples/houdini/spline_fk_switch_sop.py` | FK chain, blend and spline/FK toggle per limb |
| `examples/houdini/grab_constraint.py` | Offset constraint of a prop in the hand, with an animated blend |
| `examples/houdini/configure_controls_sop.py` | `apex::configurecontrols` built from a table |
| `examples/houdini/ikfk_switch_sop.py`, `ikfk_switch_check.py` | IK/FK switch of H21 and its test |
| `examples/houdini/paw_switch_sop_h22.py`, `switch_real_h22.py` | H22: fixes to the Limb+Foot switch and the test through the real click |
| `examples/houdini/tail_switch_sop_h22.py` + `tail_switch_callback_h22.py` | H22: Spline 2.0 tail with FK and a switch that matches the pose |
| `examples/houdini/h22/` (index in `examples/houdini/h22/README.md`) | H22: own IK/FK for arm, leg and spine, planted paw, spaces, half-rotations, twist by swing-twist, zero and rotation order, eyelids, scapula, pole, helper joints; weights; Configure Controls with limits and the range-of-motion table; bench and tests through the graph and through the real click; axis audit, clearance to the skin; layered images and PrintWindow; face rig. Evidence: cases.md, ROD-H, DOG-B |

The header of each file in `examples/houdini/h22/` says where it goes in the network and what to change for a new character.

## Files in this folder

`houdini/rig-build.md` (quadruped, the whole path), `houdini/workflow.md` (Houdini 22: chain, components and pitfalls), `houdini/assembly.md` (building the APEX rig by script), `houdini/controls-and-switch.md`, `houdini/ik-fk-limbs.md`, `houdini/model-fixes.md`, `houdini/animation.md` (keys in APEX, props, constraints), and the ones with the same name as the method files, which hold only what is Houdini's: `houdini/anatomy-and-joints.md`, `houdini/orientation.md`, `houdini/deformation.md`, `houdini/limits-and-twist.md`, `houdini/quadrupeds.md`, `houdini/creatures.md`, `houdini/export.md`.
