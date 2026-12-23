# Export from Blender

Rule: `method/export.md` (same titles). Only the Blender mechanics here.

Written from documentation for Blender 5.2.2, with no export recorded as a test: to be proven on the first export.

## Always applies

- **Bake** the animation onto the `DEF-` bones: `bpy.ops.nla.bake(visual_keying=True, clear_constraints=False, only_selected=True, bake_types={'POSE'})`, with only the DEF bones selected.
- Export only the deform bones: FBX `use_armature_deform_only=True`; glTF "Deformation Bones Only".
- **Apply scale** on the armature object first (Ctrl+A → Scale).
- The controls that are left out include the widgets (`WGT`).
- On reimport, also check the vertex count and one pose compared in mm.

## Only when the target is real time (game, web, avatar)

- 4 influences per vertex: `blender/deformation.md`, "Only when the target is real time".
- Bone budget and one clip per action: rule in `method/export.md`, mechanics to be proven in Blender.
