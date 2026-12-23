# Deformation in Houdini: capture, weights and test bench

Rule: `method/deformation.md`, same titles. Measured on 22.0.466 (cases.md, DOG-B, ROD-H) and on 21 (21.0.729 and 21.0.792: cases.md, OCT, HUM, and the attribute details). Models in `examples/houdini/h22/`.

## Proxy to animate, full mesh for the result

In 22 (`houdini/workflow.md`, steps 4–6): the light mesh as `Base.shp`, with its own capture; the full mesh as `Hi.shp` through the `packfolder`, with its own capture, deformed by the Bone Deform component. The `bonedeform` SOP stays for the test bench. On H21: `polyreduce` to a few percent for the proxy; the biharmonic capture runs much faster on the proxy; the full mesh came out of a `bonedeform` SOP. Evidence: cases.md, OCT.

## Deformation correction inside the rig

In Houdini, the kind of fix that the method rejects is a wrangle after the pose: it fixes the image, but the exported rig does not have it.

## Where it is needed and how to measure

- Bench: biharmonic embed, FK in a Python SOP, and `bonedeform`.
- Samples: scatter with `sourceprim`/`sourceprimuv` + Attribute Interpolate from the deformed mesh, on a copy **without `boneCapture`** (or in numpy; see "Weighted mesh: pitfalls").
- Armpit: the arm weight reaches the flank a few centimetres below the shoulder. A half-rotation joint at the shoulder changed little.
- Half-rotation joints: measure the volume at each joint and add them only where it drops. On a small rodent, the hip at strong extension needed one (solved), the elbow at a deep bend gained a little, and knee, ankle, spine, neck, tail, jaw and ear needed nothing.

Evidence: cases.md, ROD-H.

## Automatic weights

### Weight method checked

A battery of 30 poses, with the four measures of the method. Weights: `examples/houdini/h22/capture_weights_sop.py`; shapes: `examples/houdini/h22/capture_shapes_sop.py`. Evidence: cases.md, ROD-H.

| Step | Source | Measured | Use? |
| --- | --- | --- | --- |
| Biharmonic Embed, `maxiter` 5 | BBW, research standard; best on a dog mesh | baseline | yes |
| `useenlargeoffset` on | 22 docs (below) | shoulder stretch improved | **yes** |
| Exact | 22 docs: "best to avoid leaking between the fingers" | fingers the same; more folds | not here |
| **Capture shapes on the trunk** (ellipsoids, Attach Joint Geometry with the Capture Geo role) | 22 docs, `character/kinefx/capture`, "Modify capture weights with capture geometry shapes" | leaking down by more than half | **yes** |
| Ring at the shoulder (mesh neighbours, 60 passes, up to half the humerus) | production relax/smooth | shoulder folds almost halved | **yes** |
| Max. 4 influences, cut < 0.01, normalize | three.js r186; game-engine export guides | shoulder in the run slightly worse; the rest the same | **mandatory** |

### Biharmonic Embed with 5 iterations

Whole mesh (open mouth, open borders, eyes, teeth, gums), default settings, no correction, 7 poses; metric = number of edges with length ratio outside 0.6–1.6. Ranked best first. Evidence: cases.md, DOG-B.

| Method | Rank | Note |
| --- | --- | --- |
| `tetmethod` embed, `maxiter` 5 | 1 | The best; 10 iterations give the same, 3 are slightly worse. Lower teeth almost fully on the jaw |
| embed default (`maxiter` 1) | 2 | |
| exact | 3 | Slow |
| adaptive (node default) | 4 | Tears the head and the mouth many times over |
| Proximity | 5 | 2 joints per point, very sharp corners |

- On the dog mesh, `enlarge offset`, `maxtetscale` 0.05 and `mintriscale` 0.0025 changed nothing; on the rodent, Enlarge Offset improved the shoulder. Evidence: cases.md, DOG-B, ROD-H.
- Embed works for open skin and loose pieces. According to the docs (22.0.466), it only guarantees that the tet mesh encloses the surface **with Enlarge Offset ≥ 1 and `useenlargeoffset` on**, and that toggle is off by default. Verified (Houdini 22.0.466 documentation).

## Clean and limit the weight per region

`captureattribunpack` → point wrangle → `captureattribpack`, before the Pack Character, on low and hi. The ramps go there. Trunk shapes: one ellipsoid per spine and neck joint, halfway between the front skin and the back skin, at 60% of the half-depth. Cap the half-width so the side does not reach the arm in a T pose. The pelvis copies spine1 (a shape behind it reached into the tail). Evidence: cases.md, ROD-H.

## Tips in the capture

`root` stays out: `skelgroup = @name!=root`. A forgotten tip can be a stray `toe_end`. Evidence: cases.md, HUM.

## Linear skin collapse and mesh resolution

Evidence for this section: cases.md, ROD-H.
- **Corrective removed:** a child joint of the scapula, moved by the flexion, like the `upperarm_correctiveRoot` of Unreal 5 (Pose Driver/RBF), with its best position searched per pose. Without a constraint, the best position went inside the chest. With a constraint (a few mm, outside the skin), the folds did not change.
- **Subdivided:** Subdivide on a group (a radius around each shoulder, Houdini algorithm, holes "pull" + triangulate, bias 1) and Ray back onto the original (deviation well under a millimetre). Edges got much shorter around the shoulder, but with the constraint the folds stayed about the same. The crease: almost all of its points at the front, about half of their weight on `shoulderHalf`. It only reduced the black slits at the most extreme angle, and it made the top of the shoulder jagged in the run.
- Mechanism: recompute the weighted average yourself (it matches `bonedeform`) to see why a point creases.
- Subdivide with a group: the transition triangles drop out of **every primitive group** (what looked like hundreds of open edges was this). Rebuild the group from the attribute (`s@piece == "body"`, Group Expression) and count open edges over all faces.

## Ugly shoulder with the arm raised

Automatic clavicle of the Limb on the humanoid (`houdini/assembly.md`); on the quadruped, `clavicleamount=0` (`houdini/ik-fk-limbs.md`).

## Face by region

Wrangle after the `captureattribunpack`; the "Face" group of `examples/houdini/h22/README.md`. Evidence for this section: cases.md, DOG-B, ROD-H.
- **Lip:** translation through the `tpromotegroup` of the Pack Character; X locked in `configurecontrols` (`use_parmlimits`, `parmname` = `t`, with **Lock** min = max = 0 on x and the real range on y and z: `houdini/limits-and-twist.md`, "Rotation limits"); Y up, Z forward. The biharmonic capture gave the lip joint the upper teeth, gum and lower lip in a wide band, without the lip edge, and gave the jaw more than 50% at the front of the upper edge. `capture_lip.vfl`, test `test_lip.py`.
- **Eyelid:** X along the gaze; Y down on the upper lid and up on the lower lid; Z = X × Y (+Z closes). Rotation only in Z (0..0 in X and Y). `capture_eyelid.vfl`; opening test: `test_eyelid.py`.
- **Bulging eye:** scale in the graph (`RunVex`): `eyelids_sop.py`; weights in `capture_weights_sop.py`, step 2e. Check the closing angle with front rays: the upper lid must cover the whole eyeball before its limit. Lower the corner weights until no front ray hits the eyeball at the inner corner; this did not cost stretch. The dark band where the lids meet is **shading of the fold**, not backfaces (rays from the front, the side and 3/4 only hit front-facing skin). A flap at the orbit edge changed nothing and was removed. A bench that poses the skeleton must write the full 3×3 (with scale), or the scale is lost.
- **Nose:** `nose` (pivot) and `nose_tip` (skin), orientation from the centre (Z lateral). `capture_nose.vfl`, test `test_nose.py`.
- **Tongue:** on an AI-generated mesh, the tongue may come as a piece with the wrong name (for example a "lower gum"): check the pieces. `capture_tongue.vfl` (the rest of the weight goes to the jaw), test `test_tongue.py` (tip, teeth by ray, stretch).

## Helper joints at the hip and shoulder

`limb_support_sop.py` (graph, one node for all limbs) and a weight wrangle (one node per limb, names from a text parm).
- Half = `transform::Blend(H0, joint, 0.5, accurate)`, with H0 = local rest of the joint × world of the reference. Angle = z of the Euler of `joint × inverse(H0)`.
- `Multiply/Max/Min<Float>`: `b` is variadic. The constant only enters as a `Value<Float>` on the subport `b0`, and `setNodeParms` does not take it. Without this, the muscle joint flew off by tens of metres.
- Another child at the shoulder: the Orient Joints trio then needs multichild, or the shoulder stops aiming at the elbow.
- Muscle joints improved the volume at the front and back of the thigh and at the triceps and lower front of the shoulder. The shoulder rotates much less against the chest in a step than the hip does, so it needs about twice the gain (metres per degree). Moving the scapula with the trunk made it worse. A muscle joint that is a child of the half joint inflated the shoulder. Evidence: cases.md, DOG-B.
- Axes by Orient Joints 2.0 (`rootonly`, `rootsourcefwd`/`rootsourceup` = `groupindex` with the joint's group, axes (1,0,0) and (0,0,1)): 0.000° error. Half joint by Slerp 0.5, on the bench and in the rig. Evidence: cases.md, ROD-H.

## Loose pieces rigid on one joint

The `jointcapturebiharmonic` can give gums and teeth weight on an eye joint, the eyeball weight on the head, and the eye full weight on eyelid skin. Fix it in the weight wrangle, by piece name and by `jawWeight`: `capture_pieces.vfl`. VEX `find()` inside `array(...)` is ambiguous (compile error): store it in an `int` first. Evidence: cases.md, DOG-B.

## `bonedeform`: input order

Seen on 21, the same on 22.

| Input | What goes in |
| --- | --- |
| 0 | Captured mesh |
| 1 | **Rest** skeleton |
| 2 | **Animated** skeleton |

With 1 and 2 swapped there is no error: the mesh bends the wrong way. A `bonedeform` fed with the evaluated `Base.skel` gave 0.0 mm difference to the rig's `Base.shp`.

## Attribute details

_Houdini 21; on 22, to be verified._ The index in `boneCapture` points to the `pCaptPath` table (`indexPairPropertyTables`), not to the point order of the skeleton.

## Weighted mesh: pitfalls

- **Never Scatter or Attribute Interpolate on a mesh with `boneCapture`.** Scatter interpolates the index-weight pairs (`GA_ATIIndexPair`) on several threads and sometimes crashes (`signal 11` in `GEOgetInterpolationWeights`), each time a weight node switches version. Delete them first (Attribute Delete `ptdel boneCapture`, `dtldel pCapt* boneCapture*`): after that, no more crashes. If you keep notes on Houdini crashes, add this one there. Evidence: cases.md, ROD-H.
- **Deformation test without building the scene:** a Python SOP that rotates `jaw`/`jaw_end` (3×3 and P) from the tagged skeleton, plus a `bonedeform` (0 = captured mesh, 1 = rest, 2 = posed); compute the metric directly on the output.

## Only when the target is real time

Limit to 4 influences and normalize in the capture (row "Max. 4 influences" of the table). Export: `houdini/export.md`.
