# Deformation: skin, weights and correction

Mechanics and numbers: `<program>/deformation.md`, same titles. Each section states the case.

## Proxy to animate, full mesh for the result

A heavy mesh makes the rig slow: animate with a light one and take the result from the full one, both deformed by the rig, each with its own weights. Deform outside the rig only as a test bench. A mesh of a few hundred thousand points needs it; one of ~10 thousand does not. Evidence: cases.md, OCT, DOG-A, ROD-H.

## Deformation correction inside the rig

Rig decision (`SKILL.md`, rule 8): the correction goes into the rig, never after the pose. A fix applied after the pose can solve the shoulder in the image, but it is rejected: rig and geometry stop matching on export. What exports: a helper joint driven by the rig (for games, baked) and a corrective shape driven by the angle (morph target, which glTF and three.js play); a smoother after the skeleton does not.

## Where it is needed and how to measure

Measure before adding a joint or touching weights (workflow step 4: a "joint or weight" list per region).
- **Battery:** skin from the automatic weights, with no correction; use poses (for a body that stands and also walks on all fours: standing and on all fours) and extreme poses (arm raised, knee at 120°, neck turned, paw pulled 0.36·H, 20 cm on the 0.55 m dog; scale card). Pose by script, deform outside the rig.
- **Volume:** skin→bone distance, posed/rest, front and back. **Each point against its own bone:** by the nearest bone, an arm coming down beside the flank counted as loss, and the chest skin became the arm's.
- **Stretch:** edge outside 0.6–1.6. Compression in a fold (groin) is natural: decide by volume.
- **Leak:** skin outside the rotated chain and its children, more than 0.11·H away, that moved more than 0.0055·H. Nothing outside the chain and more than 0.36·H from the joint moves. (Scale card; 6 cm, 3 mm and 20 cm on the 0.55 m dog. Counting the chain's own children as leak flagged the paw of the leg being bent on a small animal.)
- **Creases:** an edge between nearly flat faces that turns into a hard crease.
- **Density:** ~80 thousand scattered points, carried by the deformation (a low-resolution mesh gives only a handful of samples at the hip). Evidence: cases.md, ROD-H.
- "Flipped faces" by the owner bone gave a false positive at the chin. Look at the close-up: neutral shading, no transparency, orthographic from the side and from 3/4.
- **T pose and armpit:** the arm in T lies over the flank skin and takes weight from it; when the arm comes down, the flank sinks. It is weight, not a joint: check on which side the bad points are. Evidence: cases.md, ROD-H.

## Automatic weights

Start with the automatic weights and measure before fixing by hand: corrections made before measuring (rigid per piece, painted jaw, smoothed band) made the head, mouth and ear worse. Choose method and options by the measurement. Loose pieces or open skin: a method that handles them, or weight only the body ("Loose pieces rigid on one joint"). Evidence: cases.md, DOG-B.

## Clean and limit the weight per region

The automatic weights leak between sides and parts; clean, measuring before and after.
- **Helped:** volumes inside the torso (hip and arm weights pulled out of the belly and flank); smoothing in a ring around the joint up to the middle of the next bone (going past the middle of the humerus ruined the elbow); a ramp that zeroes the bones of one side as they cross the midline; the ear only on its own bones and the head; tongue and the inside of the jaw only on the jaw; upper muzzle without the jaw. At the end, cut tiny weights and normalize. Evidence: cases.md, ROD-H, DOG-A.
- **Zero sum:** after the masks, find the vertices with no weight at all and fill them from the neighbors, before normalizing. Verified (Blender 5.2.2): a region cleanup that fixed side leaks and the ear still left hundreds of vertices with zero sum. Evidence: cases.md, DOG-A, ROD-B.
- **Did not help:** dry pruning by the nearest bone (next section). A generated mesh is not symmetric: mirroring weights by neighbor needs care (the ramps avoided the crossing). Evidence: cases.md, DOG-A.

## Hard mask creates a seam

A dry border leaves one side still and the other moving: ramp by distance. If you need a cut, fill by interpolation (inpainting, [Epic, SIGGRAPH Asia 2023](https://www.dgp.toronto.edu/~rinat/projects/RobustSkinWeightsTransfer)). The crease that remains may come from the pivot (next section). Evidence (tail membrane at the buttock, lip corner, pruning): cases.md, DOG-A, DOG-B, ROD-H.

## Tail root at the center of the thickness

Not on the top skin (the march along the center line starts at the surface if the seed is the average of the tip points). Between the buttocks there is no skin below on the mid plane: measure the thickness where the tail separates and move the root down half of it from the top skin, perpendicular to the bone. With the root moved this way, the membrane disappeared with the same weights. Measure: `<program>/anatomy-and-joints.md`, "Scatter points and cast rays". Evidence: cases.md, DOG-A.

## Tips in the capture

Leaf joints (tips, fingers, muzzle, tail, ear). Single rule; the other references point here.
- Before the capture, list the leaves and delete old or misplaced ones (a forgotten tip at the big toe tore the mesh on flexion).
- Whether they go in: by measurement, with and without. Without them, head and jaw can become one-point handles, and the jaw pulls the muzzle; on another body nothing changed and they stayed out.
- The skeleton root always stays out.
- Verified: the three recorded cases (cases.md, HUM, DOG-A, ROD-H); the older rule ("remove" in one file, "keep" in another) was dropped.

## Linear skin collapse and mesh resolution

- **Mechanism:** each point goes to the average of the places each bone would give it, on an arc around the joint; the average falls inside (half and half, cos(rotation/2) of the distance to the center remains): that is the crease at the front of the armpit. **The rotation counts from the bind pose**: a bind in T puts a run or a raised arm far past 120°. Measure by redoing the average with the weights and matrices. Evidence: cases.md, ROD-H.
- Above ~120° the shoulder creases on a coarse mesh with linear skin (three.js). Forums (polycount): a deltoid/armpit joint or a corrective, and enough polygons. **First, measure the resolution at the joint.** Evidence: cases.md, ROD-H.
- **A corrective by translation does not solve the front of the armpit above ~120°**, coarse or subdivided: the best fit went into the chest and, with a lock, nothing changed. Next options: a corrective shape driven by the angle, or limit the flexion and pass the rest to the scapula. Evidence: cases.md, ROD-H.

## Ugly shoulder with the arm raised

Find the cause, which changes with the body:
- **Humanoid:** the still clavicle, not the weight; in the scapulohumeral rhythm it takes ~1/3 of the elevation. An automatic clavicle, in the rig, solved it. Evidence: cases.md, HUM.
- **Quadruped:** an automatic clavicle aiming at the IK target sinks the chest: turn it off.
- **Small rodent standing and on all fours:** the scapula taking part of the angle made it the same or worse (it drags the back); it is linear skin collapse. Evidence: cases.md, ROD-H.
- Dual quaternion changed little and worsened the back fold of the armpit (Houdini); linear stayed.
- Verified: the three bodies above, measured (cases.md, HUM, ROD-H); before, the automatic clavicle was written down as the fix for every shoulder.

## Face by region

The automatic weights put a face joint on another one's point (eyelid on the eye) or spread the weight (lip): weight by region, with smooth transitions. Mouth: `method/anatomy-and-joints.md`.

### Lip by the mouth line

Goal: fix the upper lip without modeling. 4 joints per side, children of the head, in the middle of the lip thickness, world axes, translation only, up and forward. Weight: ramps between them (summing to 1), full up to the border; upper lip = above the mouth line measured in the gap, with scattered points (the mesh points are sparse). The automatic jaw does not separate the lips: transition a few millimeters below the line. Evidence: cases.md, DOG-B.

### Eyelid with pivot at the center of the eyeball

- One joint per eyelid, child of the head, pivot at the center of the eyeball (it rolls over the eye). The same positive bend closes both, and the mirrored side with the same value; the control only rotates on that axis.
- Weight: above the gaze plane the upper one, below it the lower one; it fades at the corners (sine of the angle around the gaze up to 0.5; 0.15 for the "Bulging eye"), falls off with distance (full close to the eyeball, zero a little further; too wide a falloff pulls the forehead) and fades behind the eye. Eyeball and cornea out. Evidence: cases.md, DOG-B.
- Measure by the opening: rays from the front on a grid, counting those that hit the eyeball before the skin. The skin above the eye stretches a lot when it closes, and that is unavoidable. Evidence: cases.md, DOG-B.
- Verified: pivot at the center of the eyeball is common practice (SideFX forum, polycount, Rigify `skin_eye`); blinking is also done by morph.

### Bulging eye

Orbit rim **inside** the eyeball radius: rotating alone, the eyelid would close inside the eye. **Rotate and scale** from the eyeball center, the scale driven by the control rotation: `t = clamp(rotation / (0.3·closing angle))`, smoothed; `s = 1 + (smax − 1)·t`; upper 1.45, lower 1.30. The rim leaves the eyeball at the start and the rotation slides the skin over it. Evidence: cases.md, ROD-H.

### Nose

Pivot and control at the end of the nasal bone, at mid height of the muzzle; the skin joint, a child, at the center of the leather. It rotates and translates; the shape sits on the bridge, to be clicked. All weight on the skin joint: zero at the pivot, full a little ahead, radial at the tip, only above the mouth line, out of the lips; lip, teeth and eyes stay still. Nostrils by blendshape (sniffing): researched, not done. Evidence: cases.md, DOG-B.

### Tongue

- **Find the tongue among the pieces, not only in the skin.** It may be a loose piece with a wrong name; separating from the skin a patch that looked like a tongue can be wasted work. Draw each piece from above and from the side. Evidence: cases.md, DOG-B.
- 4 joints plus the tip, children of the jaw, in the middle of the thickness; the root slides (retract, stick out) and rotates, the others are FK rings; positive bend curls down. The piece follows only the chain, in ramps; nothing from the skin.

## Helper joints at the hip and shoulder

When a thigh or shoulder gets crushed. Evidence: cases.md, DOG-B.
- **In use:** half-rotation joint ("joint fan") between torso and limb, a muscle that translates with the angle, a corrective per pose (RBF/pose driver, MetaHuman).
- **Half-rotation joint:** halfway, along the shortest hemisphere, between the joint held rigid with the reference and the posed one. Reference: pelvis at the hip, chest at the shoulder (the scapula slides). Axes copied from the joint it follows.
- **Angle** by the bend axis, only with the bend far from ±90° on the other axes; otherwise swing-twist (`method/limits-and-twist.md`, section 6) and the sweep test.
- **Muscle:** t = direction × min(max, max(0, sign × gain × angle)), direction perpendicular to the bone, in the joint's frame; sign by test with the paw forward and back. **Child of the bone, not of the half-rotation joint:** as a child of the half-rotation joint, the skin rotates half and lags behind (it pulls too much); as a child of the humerus, zero push = natural. Evidence: cases.md, DOG-B.
- **Weight, after the automatic:**
  1. the automatic weight of the helper joints goes back to the joint;
  2. midline: blend with the mirrored point up to 1.5 cm from the mid plane (the automatic weights can swap sides between neighbors, for example under the tail, and tear the skin);
  3. half-rotation joint on both sides, at every point: min(limb, torso) leaves both and 2× goes to the half-rotation joint (side by the sign of x tears the middle);
  4. muscle in a **cylinder along the push direction**, not a sphere (the sphere left the front still and the back moving, edge at 0.25), with limited forward reach (without a limit, the thigh one reached the muzzle).
- **Start subtle:** the natural shoulder may already be almost good; on the shoulder keep the push to a few millimeters. Evidence: cases.md, DOG-B.

## Loose pieces rigid on one joint

The automatic weights spread the weight of loose pieces (eyes, corneas, teeth, gums, tongue, nails), and the eye joint grabs the eyelid. Evidence: cases.md, DOG-B.
- **First, before merging vertices or using a proxy:** automatic weights on a copy of the body only, weights returned by the original index, and the pieces by rule. Verified (Blender 5.2.2): 0 vertices without weight. Evidence: cases.md, ROD-B.
- Rule: weight 1 on one joint by name (eye and whiskers on the head; in the mouth, by the jaw weight); fur with the nearest skin; a rigid nail with the skin weight at its root. Dewclaw (center more than ~12 mm above the ball) on the carpus or hock, toe nails on the ball; the nearest bone got it wrong (hock→ball grabbed the outer toe's nail). Evidence: cases.md, DOG-B, ROD-H.
- On the skin, the eye weight goes to the head (the parent): it does not create a step; renormalizing without the eye left points without weight.
- Jaw: compare by image with the mouth open ~20°. A jaw painted beforehand pulled the upper lip; the automatic weights with the pivot at the mouth corner were better. Evidence: cases.md, DOG-B.

## Only when the target is real time

At most 4 influences, normalized, no tiny weights (`method/export.md`, "Only when the target is real time"). Verified (three.js r186 source): `GLTFLoader` reads only `JOINTS_0`/`WEIGHTS_0`; a 2nd set is ignored without warning and the rest does not sum to 1. Unity also uses 4 (`SkinQuality`).
