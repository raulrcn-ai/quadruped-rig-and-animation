# Differences between programs

Each program has its own rules: what works in one does not hold in the other until it is proven there. This file collects the differences found, so that a session in one program does not copy a recipe from the other. The mechanics stay in `<program>/`; here only what differs, and what it changes in the method.

**How to use it:**
- At the start of a step, read the rows of that step.
- **When you find a difference** (a recipe from one program that fails or behaves differently in the other), propose a row here with the step, what each program does, what it changes and the evidence (case and measured number). A difference without a test is marked "to be proven".
- A rule written in `method/` that depends on the tool counts as proven only in the program that tested it.

| Step | Topic | Houdini | Blender | What it changes | Evidence |
| --- | --- | --- | --- | --- | --- |
| 1 | Face winding on import | clockwise | counterclockwise: a mesh from Houdini arrives with the normals inward | in Blender, flip the faces on import (`blender/anatomy-and-joints.md`, "Bring the mesh from another program"); otherwise the clearance by rays and Automatic Weights fail | ROD-B |
| 3 | Bone axis, bend, third | X / Z / Y | Y (fixed) / X / Z | the pose checker expects Houdini's convention: in Blender, pass the matrices through `scripts/blender/checker_matrices.py` | ROD-B |
| 3 | Behavior mirror | R = (x, −y, −z) of L: the same value on all three axes mirrors | Symmetrize: bend with the same value, twist and side with the sign flipped (`sign` −1 in the table) | the R rows of the range-of-motion table and the mirror test differ per program (`<program>/orientation.md`, "Mirror") | ROD-B, DOG-B |
| 1 | UV seams | UV may be on the points: welding loses it, promote to vertices first | UV is per corner: welding keeps it, the custom normals break | `rig_lib.clean_mesh` in Blender | self-test, a GLB of 20k faces |
| 5 | Joint of the hoof (coffin) | extra joint with its own control under the native Foot; the fetlock sinks by toes − and coffin + | built from the ground up: `IK-pastern` − sinks the fetlock and the hoof does not move | signs and controls do not transfer | `rig_lib.py` self-test |
| 5 | Pole that follows the limb | reads the hip joint | must read a helper outside the IK chain, or a dependency cycle | `MCH-hip` | Blender 5.2 test |
| 5 | Pole angle | none (rest twist) | −90 or +90 by the side of the bend | measured per leg | Blender 5.2 test |
| 4 | Mesh corrected after the weights | the change goes in after the weights, never at the input: the capture recomputes | vertex groups are stored: move the points, nothing recomputes | no new bind in Blender | a hoofed animal, Houdini 22 |
| 5 | Reverse-foot edge order | outer > inner passed | inner > outer passed | both work; do not copy the order as a requirement | ROD-H, ROD-B |
| 8 | IK/FK per limb | IK and FK with a switch on every limb (rule 8); the native Limb brings it | one mode per part by default, chosen from the actions, switch only where an action needs both | milestone A tests the switch only where the rig has one | RAC (Blender, test 4), ROD-B |
| 8 | Snap FK→IK with loose digits | the native Limb/Foot snap passed on a raccoon with five digits (0.25–0.97 mm, 1.9–3.1°) | the dog's snap (one metapodial, one toe) did not cover five loose digits: up to 9.8 mm and 14° | a paw with loose digits needs its own snap, proven on it, before the part gets a switch | RAC, DOG-A |
| 8 | Chest and pelvis translate on world axes | the native Spine has only `levelcog`: chest and pelvis come out on the joint's axes; fixed with a SOP that turns their rest frame to the world | to be proven | in Houdini, check the trunk controls with +10 mm per axis | RAC |
| 12 | Where the keys live | Scene Animate stash (ChannelPrims), slope per second (`scripts/houdini/scene_keys.py`) | Action with slots and channelbags (4.4+), F-curves | the key scripts are per program (`<program>/animation.md`, "Key API") | DOG-B, ROD-B |
| 12 | Slope and loop seam | slope per second | handles in frames and value; `AUTO_CLAMPED` stops at the seam | `rig_lib.write_keys` with slopes | Blender 5.2 test |
| 12 | Renders per process | one OpenGL render per hython process | many | one Blender process per review | Blender 5.2 test |
| 12 | Editing by the user in the interface | the Animate state rewrites the stash on every cook: write to a new node | re-read the scene and the Action before writing | each program's "Correction made by the user in the UI" | DOG-B, ROD-B |
| all | Several sessions at once | each session starts its own process | the MCP links every session to the one open Blender: one session uses it, the others `blender -b` on a copy | `method/sessions-and-autonomy.md`, section 1; `blender/INDEX.md`, "Several sessions at once" (to be proven) | — |
| 12 | Color of the capture suit in the reference render | the OpenGL ROP shows `Cd` without conversion | without converting, the palette came out washed out | convert the colors in Blender (`method/generated-reference.md`, section 9) | ROD-H, ROD-B |
