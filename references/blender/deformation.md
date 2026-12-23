# Deformation in Blender: weights, cleanup and review

Rule: `method/deformation.md`, same titles. What says "Verified" was tested in Blender 5.2.2; what says "untested" comes from earlier notes and is to be proven. Export: `blender/export.md`.

## Proxy to animate, full mesh for the result

To be proven in Blender. Starting point (untested): both meshes with the Armature modifier of the same rig; weight the proxy and pass the weights to the full mesh by Data Transfer.

## Deformation correction inside the rig

To be proven in Blender. Starting point (untested): a driven helper bone (Transformation constraint or driver) and a corrective shape key with a driver on the bone angle stay in the `.blend` and export; a modifier after the Armature (Smooth Corrective, Delta Mush) does not export to FBX/glTF.

## Where it is needed and how to measure

- **Review (verified):** Solid light gray, cavity on, no X-ray; view rotation (70°, 0, 45°) = front-left, (70°, 0, 135°) = back-left. Test poses by script, Euler by the axis table.
- **Metrics:** to be proven. Starting point: samples by area on the triangles in numpy and rays by `mathutils.bvhtree.BVHTree`, as in the mesh measurement (`blender/anatomy-and-joints.md`, "Scatter points and cast rays"); the posed mesh read from the evaluated one through the depsgraph.

## Automatic weights

- Mesh brought by arrays from Houdini: check the normals first (`blender/anatomy-and-joints.md`, "Bring the mesh from another program").
- Only `DEF-` bones with `use_deform=True`; controls and MCH without deform, or the weight leaks into them (untested).
- **Automatic Weights through the MCP (verified):** `parent_set(type='ARMATURE_AUTO')` inside `temp_override(window, area VIEW_3D, region WINDOW, active_object=rig, selected_objects=[mesh, rig], selected_editable_objects=[...])`. On a one-island mesh it runs in under a second with no vertex left without weight. Check islands and duplicate vertices first (an AI-generated mesh coming from Houdini may already be merged). Evidence: cases.md, DOG-A.
- It fails on a mesh with loose parts or non-manifold geometry ("Bone Heat Weighting failed"). **First:** bone heat on a copy of the body only (one closed island, 0 non-manifold edges), and the weights given back to the mesh by the original vertex index; the pieces by rule, in numpy ("Loose pieces rigid on one joint"). Verified (Blender 5.2.2). Then, if the skin comes cut at the UV seams (common in generated meshes): Merge by Distance on a copy, or weight a proxy and transfer with Data Transfer (untested). Evidence: cases.md, ROD-B.
- **Bone heat leaks (verified);** clean it by measuring per part of the AI-generated mesh (when it comes split into anatomical parts: each leg, ears, tail, jaw, tongue). Typical leaks: one side's leg bones pulling the belly of the other side; ears spread over the skull; tail pulling the thigh and the other way round; tongue with a large share of head. Evidence: cases.md, DOG-A.

## Clean and limit the weight per region

In numpy, outside Blender, written back to the vertex groups by script.
- side: `.R` bones times a ramp that reaches zero just past the midline (x > +1.5 cm on a medium dog; scale it to the character), and the opposite for `.L`;
- ear: influence from outside fades out within 1.5 cm of the ear mesh;
- upper muzzle without `jaw`: in front of the mouth corner, above the mouth line; tongue and inner jaw 100% `jaw`;
- Laplacian smoothing of 3 passes re-applying the masks, cut below 0.5%; vertices with zero sum (for example, ear fur far from the flap) get the weight of a weighted neighbor; normalize.

Symmetry: measure the distance between each vertex and its mirror; with the masks, 0 vertices should cross the midline. Evidence: cases.md, DOG-A.

## Hard mask creates a seam

Tail: ramp by distance on the first two tail bones (2 cm on a medium dog), and the perineum skin following the first tail bone up to 50% within 4 cm. Evidence: cases.md, DOG-A.

## Tips in the capture

To be proven in Blender. Starting point: the leaf goes in or out through the bone's `use_deform`, before Automatic Weights.

## Linear skin collapse and mesh resolution

`rig_lib.Skin` redoes the average in numpy: 0.0002 mm from the evaluated mesh. Verified (Blender 5.2). Volume left on a tube, linear / Preserve Volume / linear + Corrective Smooth (10 turns): bend 90° 96 / 99 / 91%; twist 90° 93 / 99 / 89%; twist 150° 87 / 98 / 79%.

## Ugly shoulder with the arm raised

To be proven in Blender. Starting point (untested): dual quaternion is the Armature modifier's Preserve Volume (`use_deform_preserve_volume`); test with and without. Automatic clavicle: no mechanics recorded.

## Face by region

To be proven in Blender. Starting point: weight by region in numpy, written to the vertex groups, as in "Clean and limit the weight per region". Eyelid scale from the control's rotation ("Bulging eye"): no mechanics.

## Helper joints at the hip and shoulder

To be proven in Blender. Starting point (untested): helper bone driven by a Transformation constraint or a driver; check the rotation for jumps (`method/limits-and-twist.md`, section 6).

## Loose pieces rigid on one joint

Body weighted on a copy ("Automatic weights"); in numpy, eye and whiskers 100% on the head bone, a nail rigid with the skin weight at its root, ear fur with the weight of the closest skin vertex. Verified (Blender 5.2.2). Evidence: cases.md, ROD-B.

## Only when the target is real time

To be proven in Blender. Starting point: Limit Total (4) and Normalize All on the vertex groups before export (not tested here). The 0.5% cut in "Clean and limit the weight per region" already removes the small weights.

## Change a bone's position after skinning

Edit head/tail of the existing armature in Edit Mode (deleting and recreating it detaches the modifier and the parent), then redo the roll. The vertex groups stay. Check that only the intended bone changed (mm) and that the modifier still points to the armature. Verified (Blender 5.2.2).
