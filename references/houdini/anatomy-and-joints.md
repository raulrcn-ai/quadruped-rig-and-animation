# Houdini: measuring the mesh and placing joints

Rules: `method/anatomy-and-joints.md`. Of the pitfalls, Skeleton with stash, Rig Doctor and `capture` in viewport mode come from 21; Rig Pose in `worldspace` was seen again in 22 (`houdini/model-fixes.md`). Templates in `examples/houdini/h22/`.

## Mouth test

Typical joints: `jaw` at the TMJ, `jaw_end` at the chin; ear `ear1`–`ear3`. Evidence: cases.md, DOG-B.
- Close through the rig (bench + Bone Deform): `test_mouth.py` with `pose_mesh.py`; viewport with `direction`. Rays from outside: `close_lips.py`.
- Gap: `mouth_gap.py`; weight by the mouth line: `jaw_mouth_weight.vfl` (attribute `jawWeight`). Through the skin weights: `capture_weights_sop.py`, step 2d. Pivot on a grid: `mouth_pivot_search.py`.

## Scatter points and cast rays

- Verb `scatter::2.0` on a mesh **without `boneCapture`** (with weights, Scatter crashes Houdini: `houdini/deformation.md`, "Weighted mesh: pitfalls").
- Clearance by 6 rays: `skin_clearance.py`. Centering in the cross-section: `center_joints.py`.

## Skeleton image

- Display node with the mesh **edges** (Convert Line), bones as polywire and spheres on the joints, `capture` sheet with `directions`; the solid mesh hides the bones in the OpenGL ROP. `Alpha` ~0.22.
- **The MCP `capture` in viewport mode** ignored `look_from` and `target`. For a close-up, a temporary camera with `hou.hmath.buildRotateLookAt` and "camera" mode, or `frame` on a helper box.

## Joint table

- `name|parent|x y z` in a Detail wrangle parameter: `rig_joint_table.py`.
- **VEX `split()` merges consecutive separators** (Houdini 22.0.466): `root||0 0 0` arrives with 2 fields and the wrangle dropped `root` with no error (one joint missing from the table). Fix: `if (len(fields) == 2) insert(fields, 1, "")`. Evidence: cases.md, DOG-A, DOG-B.

## Tool pitfalls

- **`kinefx::skeleton` with a stash ignores its input.** The hidden parameters `stash` and `refstash` keep the interactive edit and the node outputs the stash, with no error: editing upstream changes nothing, and a Skeleton Mirror downstream makes duplicate names. Compare the count and the cooked positions with those of the input. A stash with the user's edits is the source of truth: modify after it (`kinefx::deletejoints` with `@name=*_l`, then `kinefx::skeletonmirror`) and check the mirror by rebuilding parent→child from the vertex order of the polylines and crossing L/R.
- **`kinefx::rigpose` with `worldspace=1` does not move the joints**, only the orientation, and the mesh slides a few mm. Local mode, with the world axis converted: `R @ axis` → `hou.Quaternion(angle, local).extractEulerRotates("xyz")`.
- **Rig Doctor with "reorient to child"** only sets the aim (+Z); the roll is left arbitrary (`houdini/orientation.md`).
