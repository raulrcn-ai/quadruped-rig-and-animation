# Houdini: export

Rules: `method/export.md`. Verified (Houdini 22.0.466) on a small rodent rig exported to glTF (GLB) and checked in a web viewer and back in Houdini. Evidence: cases.md, ROD-H.

## Validate on three levels

- **ROP GLTF Character Output** (`kinefx::rop_gltfcharacteroutput`): skin with `boneCapture`, capture pose and animated pose.
  - `f1`/`f2` come with `$FSTART`/`$FEND`: writing a value without `deleteAllKeyframes()` changes nothing.
  - It only exports materials from the scene (the skin may point to `/mat/...` of another scene): check `hou.node(path)`.
  - The `root` comes out with a `matrix`, which is valid if it is not animated.
  - The mesh comes out with no name: the **GLTF Character Import** looks for the skin on node 0 and fails ("Selected node 0 has no associated skin"). Set `nodeid` = index of the mesh node.
  - The reimported file brings a per-face `material_override`, which darkens the render.
- With the capture already at ≤ 4 influences, the ROP writes only `JOINTS_0`/`WEIGHTS_0`.
- A RunVex that scales a joint (eyelid) exports. A mesh deformer other than Bone Deform would be left out.
- The reference skin for the three levels is the one from `bonedeform`.
