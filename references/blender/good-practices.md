# Rig good practices in Blender (research) and audit

Research from the official manual, release notes, Blender Studio/CloudRig, devtalk, Blender Artists and the project's issues. Audit every new rig by script against this table and compare (checklist in "Audit of a finished rig").

## What the sources recommend

| Practice | Source | Note |
| --- | --- | --- |
| Layers by prefix: `DEF-` deforms, `MCH-` mechanism, `ORG-` original, control without prefix | Rigify (developer docs, naming utils) | Convention, not a Blender rule. Only the DEF bones with Deform on |
| Clean deformation hierarchy: DEF child of DEF, root at the top | devtalk (DEF parented to ORG pulls extra bones into an "only deform" FBX) | Matters for export |
| DEF only copies the transform of the controls (Copy Transforms) | Rigify, rigging briefs | Same as the IK/FK Blend in Houdini |
| Roll with a consistent bend axis; L/R mirroring the rotation | Blender Artists, bf-animsys | X as bend is the Rigify default |
| Pole angle: start at 0, ±90, 180; −90 is common for an elbow with the default roll; animate the pole position, not the angle | Blender Artists, GameDev.tv | |
| Euler for 1–2 axis bones; quaternion for free rotation; decide before animating (changing later means redoing the keys) | Blender Artists | No consensus; Auto-Rig Pro uses Euler |
| Bone collections (4.0+) instead of layers and bone groups; color per bone (edit = the armature's, pose = per object) | Manual 4.x/5.x, 4.0 notes | |
| **5.0: visibility and selection live on the pose bone** (per instance); visibility drivers are converted, F-Curves are not | 5.0 notes | `bone.hide` no longer hides in Pose Mode |
| 5.0: custom shape with "Affect Gizmo" and "Use As Pivot" (pivot through the Override Transform) | 5.0 notes | Useful for a foot or paw pivot |
| Automatic Weights is a starting point (~70–80%); clean the mesh first (Merge by Distance, loose, non-manifold); refine by hand | weight paint guides | |
| Real time: Limit Total 4 + Normalize All; offline: no limit | skinning guides | Same as the Houdini checklist |
| Preserve Volume (dual quaternion) against volume loss and "candy wrapper", with a risk of bulging | guides | In Houdini the DQ made the armpit worse |
| Rigify limb: IK/FK slider in the panel, snap on the current frame + bake into the action + clean; IK Stretch; FK follow; IK parent switch; pole switch | Rigify manual (rig features) | |
| Rigify spine: torso with pivot between hip and chest; tail with B-Bones (bendy and stretchy) | Rigify manual (spines) | |
| FBX for an engine: Only Deform Bones, Add Leaf Bones off, scale applied, armature object name ≠ "Armature" in Unreal | FBX manual (no explanation), Unity/Unreal guides, issues | |
| Rig panel (rig_ui.py) is a registered Text: it only runs on opening with scripts allowed | Rigify (same mechanism) | Do not change the preference for the user |

## Audit of a finished rig

Check by script, on any new rig, and report each item with a number.

What should match the practices:
- Objects without transform (scale 1), mesh child of the armature, one Armature modifier.
- One root (`root` on the ground, aiming +Y); no deformation bone child of MCH/FK/IK; count the deform bones and check that all have weights; no orphan vertex group; weights normalized (1.000).
- Limbs: deformation only copies (Copy Transforms, World→World) from the FK and the MCH-IK, like the Rigify DEF.
- Roll with bend in X, behavior mirror, pole angle measured per leg, −90° or +90° (`rig_lib.leg_constraints`), pre-bend at elbow and knee.
- All controls visible with a shape; widgets in a hidden collection; bone collections by function; every L/R has its pair.
- Drivers: all simple expressions (they do not depend on allowing Python); 0 invalid constraints.

Points that may depart from the practices (decide case by case, and tell the user):
- **No `DEF-` prefix** on the deformation bones, and spine/neck/head/tail/scapula/ears being deform **and** control at the same time (keys live on the DEF bones themselves). It works and exports (clean hierarchy), but departs from the Rigify/CloudRig pattern of a separate control.
- Drivers on `bone.hide` in the armature: remove them; visibility by mode works through the pose bone (5.0+), and the control build script should not create them.
- **Euler XYZ on every bone**, including the free-rotation ones (IK paw, pelvis/COG, head).
- **No B-Bones** in the spine and tail (Rigify uses them): less smooth, but safer to export.
- **No separate torso/hip/chest control** (the pelvis acts as COG), no IK parent switch, no FK follow, no bake of the snap into the action.
- More than 4 influences per vertex: fine offline; for an engine, limit to 4.
- Preserve Volume off (linear): untested on a quadruped in Blender.
- Auto-run of scripts off in the preferences: the rig panel only shows on reopening if the user allows the file.

Evidence: cases.md, DOG-A.
