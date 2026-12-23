# Export the rig and the animation

The first two sections are common practice for real-time targets; not everything was tested (what was verified says with what). The target's own guide wins over them.

## Always applies

- Bake constraints and scale on the deforming skeleton (rig → glTF/FBX): a scaled armature gets measured twice.
- Key every channel in every clip: a channel with no key inherits the pose of the previous clip.
- Changing the frame rate changes the speed: resample.
- Motion libraries rename bones (`mixamorig…`): match by suffix.
- Export only what is needed: no floor, camera, light, controls or custom properties.
- Reimport into a clean scene and check counts, clip names, durations and scale; look from the front, 3/4, side, back and top, also in wireframe.

## Only when the target is real time (game, web, avatar)

Do not impose these on offline rendering.
- At most 4 influences per vertex, normalized (`method/deformation.md`, "Only when the target is real time").
- Short chains, 2 to 4 bones per limb, and a bone budget. Read the target platform's own limits before building the rig (bones, triangles, texture size, file size): they can differ by asset type.
- One clip per action, in place, closed loop (closing frame: `<program>/animation.md`, "Cycle: closing frame"), main action at the start.
- A skinned mesh that travels far can disappear: culling is computed once.
- Decimate with margin and copy the normals from the original back.

## Validate on three levels

Verified (Houdini 22.0.466): small rodent rig, everything within 0.001 mm. Evidence: cases.md, ROD-H. → How to: `<program>/export.md`.
- the glTF math redone in numpy (TRS per channel, hierarchy, `inverseBindMatrices`, 4 weights) against the program's skin, matching the GLB's split vertices to the points by rest position;
- the skin computed by the target (three.js: `SkinnedMesh.getVertexPosition` + `matrixWorld`, after `mixer.setTime`) against the same values;
- the file reimported into a clean scene.

Browser screenshot: after changing the mixer's time, wait ~400 ms, or you get the previous image.
