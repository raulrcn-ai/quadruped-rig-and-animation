# Blender: measure the mesh and place bones

Rules: `method/anatomy-and-joints.md`. Only the tool here. Measured in Blender 5.2.2 on a small rodent (cases.md, ROD-B).

## Bring the mesh from another program

- **By FBX or glTF:** the exporters already get the vertex order right; check scale and up axis. A GLB comes cut at the UV seams (13,226 points for 10,468 on one model): weld with `rig_lib.clean_mesh`. The UVs do not change (they are per corner); the custom normals do, and the function writes them back. Verified (Blender 5.2).
- **By arrays (P and faces, no file), coming from Houdini:**
  - axis: Y up → Z up by `(x, y, z) → (x, −z, y)`, which is a rotation (it does not mirror);
  - **reverse the vertex order of each face** (`mesh.flip_normals()`): Houdini winds faces clockwise and Blender counterclockwise, so all the normals arrive pointing inward. In the viewport and in Workbench this does not show (both sides of the face are drawn), but the ray clearance marks every joint as "outside the skin", and Automatic Weights, backface culling and export also suffer.
  - Verified (Blender 5.2.2): every joint flagged "outside the skin" before, all inside after `flip_normals()`. Evidence: cases.md, ROD-B.

## Scatter points and cast rays

- Blender has no scatter verb. Equivalent that worked: about 400,000 samples by area on the body triangles, in numpy, and `mathutils.bvhtree.BVHTree` for the rays (clearance by 6 rays, cross-section by rays; fingers and toes also by the cross-section by rays). Verified (Blender 5.2.2). Evidence: cases.md, ROD-B.
- Read world positions with the evaluated modifier (`evaluated_get(depsgraph)`) when the mesh already has skin.

## Skeleton image

- `look` with the skeleton was unreadable (bones all the same color over the mesh). What worked: a sheet rendered in the background: Workbench, mesh in X-ray at 35%, spheres on the joints and a 1 cm ruler drawn on the pixels. Verified (Blender 5.2.2).
- Axes: Blender's arrows come out black and small; an own diagram in PIL (silhouette, bones, X red and Z blue at the middle of each bone, from `bone.matrix_local`) read better.
- Close-up: a temporary camera looking at the joint, deleted afterwards. A capture with a relative `filepath` writes to Blender's working directory: pass an absolute path.

## Mouth test

To be proven in Blender. Starting point: pose the `jaw` through `pose_bone.rotation_euler`, `view_layer.update()`, read the evaluated mesh and cast the rays through the `BVHTree` of the evaluated mesh, as in "Scatter points and cast rays".

## What the mesh does not show

Deciding an estimated joint by the deformation is cheap: moving the bone (`blender/deformation.md`, "Change a bone's position after skinning") and redoing the whole skin takes a couple of seconds. Evidence: cases.md, ROD-B.

## Joint table

To be proven in Blender. Starting point: create the bones by script in Edit Mode (`armature.edit_bones.new`, `head`, `tail`, `parent`, `use_connect`), reading the table from a text file. Changing a bone after the skin: `blender/deformation.md`, last heading.
