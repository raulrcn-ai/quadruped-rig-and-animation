# Blender: index

Read after `SKILL.md`. From here on, only `blender/`, `scripts/blender/` and `examples/blender/`: nothing from `houdini/`. What differs from Houdini, and where to record a new difference: `method/program-differences.md`.

Partly verified on two rigs in Blender 5.2.2 (a medium dog and a small rodent). Anything without "Verified" is **to be proven**: when you prove it, write the program version and the measured number.

## Connection

- **Any MCP server that runs Python in the open Blender will do; without one, `blender -b` with scripts does the whole rig.** The names below are those of the server used in the tests (`mcp-for-blender`, add-on `blender_mcp.py`, socket on `localhost:9876`): with another one, use its equivalents.
- Tools: `get_scene_info`, `execute_blender_code` (Python in the open Blender), `look` (viewport, camera, several views, animation strip), `get_addon_status`. The generation and asset tools (`generate_3d`, `search_assets`) are not part of the rig workflow.
- **If it does not connect:**
  1. check that the add-on is enabled: `blender -b --python-expr "import addon_utils; print(addon_utils.check('blender_mcp'))"`. With `(False, False)` the tab does not show and the server auto-start (`blendermcp_auto_start_server`) does not even run: ask the user to enable it in Edit → Preferences → Add-ons and save the preferences. Verified (Blender 5.2.2): Blender opened with the add-on installed but disabled;
  2. with the add-on enabled: N in the viewport → **MCP for Blender** tab → **Start MCP Server**.
- `execute_blender_code` runs in the user's scene. Before a large change: `bpy.ops.wm.save_as_mainfile(filepath=<copy>, copy=True)`.
- `blender -b` needs no `temp_override`: Automatic Weights, Symmetrize and transform apply run as they are. Verified (Blender 5.2). The override is for calls through the MCP.
- Heavy test: `blender -b <copy>.blend --python <script>`, never in the user's open scene.
- Sources, in order: pitfalls in this folder; official manual and release notes (the API changes between versions: 4.0 bone collections, 4.4 layered actions, 5.0 visibility on the pose bone); Blender and Rigify source code; a minimal test in `blender -b`; devtalk and Blender Artists, with their date.

## Several sessions at once

Rule: `method/sessions-and-autonomy.md`, section 1. To be proven with parallel sessions; `blender -b` itself is the heavy-test route above.

- The MCP has one port in the user's configuration (`BLENDER_PORT`, 9876), the same for every session: all of them drive the one open Blender, in whatever scene is open there. Two sessions in it overwrite each other with no error.
- **The open Blender belongs to one session at a time:** the one the user follows (the rig up to milestone A; then the animation the user is watching). The coordinator writes the holder in `docs/notes.md`. To hand it over, the holder saves, writes the file path and its state in `docs/notes.md`, and stops using the MCP.
- **The other sessions** (animations not being followed, the reviewer, the reference-video render) run `blender -b <copy>.blend --python <script>.py -- <args>` from the shell, each on its own copy (`<file>_<session>.blend`), never on the file open in the interface. The script saves its copy at the end (`bpy.ops.wm.save_as_mainfile(filepath=<copy>)`) and writes its numbers to a file; the conversation gets a summary.
- **Images without `look`:** render to a file in the same process and read the PNG. Starting point: `bpy.ops.render.render(write_still=True)` with EEVEE or Workbench; `bpy.ops.render.opengl` (playblast) expects a viewport and may fail in `-b`. See "Review images" in `blender/animation.md`.
- **The rig in an animation copy:** the animation session copies the rig file of milestone A into its own copy. A new rig version arrives through the contract (`scripts/common/rig_contract.py`), never by opening the rig session's file.
- **Keys back to the main file:** by script, appending the animation's Action (`anim_<name>`) from the copy with `bpy.data.libraries.load(<copy>, link=False)`, after `rig_contract.py compare` says the rig is the same. To be proven.
- A second open Blender with the add-on on another port works for the user, but the session's MCP keeps pointing at 9876: not the default.

## Role → name in Blender

| Role (in the method) | Blender 5.2 |
| --- | --- |
| Bone | bone (armature) |
| Bone axis / bend / third | Y (fixed) / X / Z (`blender/orientation.md`) |
| Mirror | bend with the same value; twist and side with the sign flipped (Symmetrize) |
| Pose in which the skin is bound | rest pose (Edit Mode) |
| Skin | vertex groups + Armature modifier (`blender/deformation.md`) |
| Key structure | Action, with slot and channelbag in 4.4+ (`blender/animation.md`) |
| Animation mode | Pose Mode |
| Test bench (test without clicking) | `execute_blender_code` + `bpy.context.view_layer.update()` and read `pose_bone.matrix` (without the update the matrix is the one from the last redraw) |
| IK | IK constraint (`chain_count`, `pole_target`, `pole_angle`) |
| Rotation limit | Limit Rotation constraint (`blender/limits-and-twist.md`) |
| Reach limit (sphere) | Limit Distance, INSIDE mode |
| Show and hide by mode | driver on `pose_bone.hide` (5.0+) |
| Heavy test | `blender -b` on a copy |

## Pieces by body type (rule 3)

- **Quadruped: `blender/rig-build.md`, one path from the mesh to the polish, on `scripts/blender/rig_lib.py`** (bones, IK leg with reverse foot, hoof with coffin joint, skin in numpy, keys with slopes; every piece proven by its self-test). For a hoofed animal every stage has its script, listed there, with filled input files in `examples/blender/horse_trot/`.
- **One mode per part by default** (no IK/FK switch unless an action needs both modes on the same part), chosen and recorded per character: `blender/ik-fk-controls.md`, "Mode per part".
- Native to Blender: IK constraint, Copy Transforms (deformation layer that copies the FK and the IK), Limit Distance, Limit Rotation, Spline IK (long chain), B-Bones. Rigify is also native (an add-on that ships with Blender), but it has **not been tested** in this skill yet: ask the user whether to use Rigify or an own build.
- Own build measured on a quadruped: `blender/ik-fk-controls.md`, "Verified quadruped build".
- Biped, creature and face: to be proven in Blender, with the same structure as the method.

## Workflow: the mechanics of each step

Quadruped: `blender/rig-build.md` replaces this table.

| Step | Read |
| --- | --- |
| 1. Model | `blender/anatomy-and-joints.md`, "Bring the mesh from another program" |
| 2. Skeleton | `blender/anatomy-and-joints.md` |
| 3. Orientation | `blender/orientation.md` (roll, mirror) |
| 4 and 7. Skin | `blender/deformation.md` |
| 5, 8 and 9. FK, IK, switch, spaces | `blender/ik-fk-controls.md` |
| 6 and 10. Ranges of motion and limits | `blender/limits-and-twist.md` |
| 11. Export | `blender/export.md` |
| 12. Animation | `blender/animation.md`; quadruped: `blender/quadrupeds.md` |
| Check a finished rig against Blender good practices | `blender/good-practices.md` (research + audit checklist) |

## Controls and switch

`blender/ik-fk-controls.md`: structure per leg, snap that preserves the pose (measured), color, visibility by mode, panel.

## Pose checker

`scripts/common/check_pose.py` expects the Houdini convention. In Blender, pass the matrices through `scripts/blender/checker_matrices.py` (functions `pose_world` and `rest_world`). With the rig axes X bend / Y twist / Z side, the pose checker's default `swing_twist` (`flexion_toward` (0,1,0), `deviation_toward` (0,0,−1)) gives +X = +flexion, +Y = +twist, +Z = +deviation, with no change. Verified (Blender 5.2.2): a 30° turn on a single axis reads as exactly 30.000° of flexion (+X on a neck bone and on a finger FK control) or of twist (Y on the neck), with 0 on the other components. The other turns stop at the rig limits. Evidence: cases.md, ROD-B.

Review images of an action and the pose bench (`evaluate`): `scripts/blender/render_action.py` (`method/blocking.md`, "Shared functions").

Table stored per control (the rig's format): convert it first with `scripts/blender/per_control_table.py` (`blender/limits-and-twist.md`, "Table from another rig or program").

## Rig ready: the tests in Blender

To be proven in Blender, following the measured switch test (`blender/ik-fk-controls.md`, "Verified quadruped build"): each channel by script, measured in mm and degrees after `view_layer.update()`; mirror with the signs from `blender/orientation.md`; switches by calling the switch operator through `execute_blender_code`; the paw test (`method/paw-test.md`): poses by hand on a copy, judged by `scripts/common/paw_phases.py`.

## Do not move what is the user's

- The user works directly in the interface in the middle of the session: re-read the scene (`get_scene_info`, bones, constraints, keys) before building on top of it.
- Read and save the Action before writing to it.
- Do not change the user's preferences (for example, allowing scripts in the file).

## Files in this folder

`blender/rig-build.md` (quadruped, whole path), `blender/anatomy-and-joints.md`, `blender/orientation.md`, `blender/deformation.md`, `blender/limits-and-twist.md`, `blender/ik-fk-controls.md`, `blender/animation.md`, `blender/quadrupeds.md`, `blender/creatures.md`, `blender/export.md`, `blender/good-practices.md`; each one with the same name as a method file holds only what is Blender's (the rule stays in `method/`). Scripts for Blender: `scripts/blender/rig_lib.py` (bones, legs, skin, keys), `scripts/blender/checker_matrices.py` (pose-checker adapter) and `scripts/blender/per_control_table.py` (converts a per-control limits table into the pose checker's format); shared: `scripts/common/check_pose.py` and `scripts/common/suspicious_angles.py`. The build and test scripts of each rig stay outside the skill, next to the character.
