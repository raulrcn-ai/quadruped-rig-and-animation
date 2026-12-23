"""Adapter: Blender matrices for the common pose checker (scripts/common/check_pose.py).

Verified (Blender 5.2.2): with the checker's default swing_twist (flexion_toward (0,1,0), deviation_toward (0,0,-1)) and no
other change, a 30° rotation on a single axis reads correctly:
  DEF-neck1     +X -> flexion 30.000, twist 0;  Y -> twist 30.000, bend 0
  FK-middle1.L  +X -> flexion 30.000
  (the other rotations stop at the rig's limits: references/blender/INDEX.md, "Pose checker").
  Evidence: references/cases.md, ROD-B.
Signs: +X = +flexion, +Y = +twist, +Z = +deviation.

The checker uses the Houdini convention:
  - row vector (v' = v · M): the ROWS of the matrix are the axes, the translation is row 3;
  - bone axis = X, bend = Z, third = Y.
Blender uses column vectors (the COLUMNS are the axes) and bone axis = Y, bend = X, third = Z.
Blender (Y, Z, X) = Houdini (X, Y, Z) is a cyclic permutation: the basis stays right-handed.
The world (Z up in Blender) does not need to change: the checker only compares relative rotations in the same world.

Use, inside Blender:
    A = runpy.run_path(".../scripts/blender/checker_matrices.py", run_name="lib")
    W = A["pose_world"](rig)                     # world of the pose; after bpy.context.view_layer.update()
    W_rest = A["rest_world"](rig)             # world of the rest pose
    C = runpy.run_path(".../scripts/common/check_pose.py", run_name="lib")
    lines = C["check"](W, W_rest, tab)
The names in the table are the bone names (L_wrist or wrist.L): use the rig's own.
"""
import numpy as np


def to_checker(m4):
    """4x4 mathutils.Matrix (armature or world space) -> 4x4 numpy in the checker's convention."""
    M = np.array([[m4[i][j] for j in range(4)] for i in range(4)], float)
    columns = M[:3, :3].T            # row k = Blender column k = axis k of the bone
    x_b, y_b, z_b = columns
    R = np.vstack([y_b, z_b, x_b])   # Houdini X, Y, Z = Blender Y, Z, X
    R /= np.linalg.norm(R, axis=1, keepdims=True)
    out = np.eye(4)
    out[:3, :3] = R
    out[3, :3] = M[:3, 3]
    return out


def pose_world(rig):
    """{bone name: matrix} of the evaluated pose, in the world. Call after view_layer.update()."""
    return {pb.name: to_checker(rig.matrix_world @ pb.matrix) for pb in rig.pose.bones}


def rest_world(rig):
    """{bone name: matrix} of the rest pose, in the world."""
    return {b.name: to_checker(rig.matrix_world @ b.matrix_local) for b in rig.data.bones}
