# Body limits, twist and rotation without jumps

Applies to whoever builds the rig and whoever animates. This is the single source of these rules: the other references only point here. Axes by role (bone axis, bend axis, third axis: `method/orientation.md`); the letters and the mechanics are in `<program>/limits-and-twist.md`, under the same titles.

Basis: a diagnosis of failed blockings on a small rodent that stands up and walks on all fours (cute pose, conversation, walk and run), the program's manual and the sources at the end. Verified (Houdini 22.0.466) on the first rig and the rebuild of that rodent, with `scripts/common/check_pose.py`. Evidence: cases.md, ROD-H.

## 1. What went wrong (so as not to repeat it)

Measured with the pose checker on the recorded keys. Evidence: cases.md, ROD-H.

- **Hands on the face:** the forearm ended in strong **pronation**, past the limit, while a palm on the face asked for supination; the palm pointed far from the face. Causes: the fit charged twist beyond 90° as a cost, and that cost was cheaper than a wrong palm; and the palm was a fixed wrist axis, well off the face normal (the side the fingers close toward was even further off, because the fingers bent downward in world space).
- **Inherited base pose:** the base pose the loop started from already had strong wrist flexion and side deviation, inherited by every loop that starts from it.
- **Conversation:** palm close to the target with the forearm twisted to almost **twice the limit**: the impossible path, through the forearm, instead of through the shoulder and the elbow.
- **First rig:** the forearm twist joint carried half the twist, with only part of the forearm's weight. At a normal wrist twist the skin near the wrist lagged behind the ideal ramp; at the conversation's extreme twist it lagged much more, and the missing twist fell on the wrist all at once. A rig defect that the animation sessions compensated in the pose instead of reporting.

## 2. Priority order (for rig and animation)

The list (0 style, 1 anatomy, 2 rig integrity, 3 contact, 4 intent, 5 reference, 6 precision in px) is in `SKILL.md`, "Order of priority". Details:
- **Style:** if your project notes or memory record it, use that; if not, ask before animating, preferably at the start of the project.
- **Integrity:** the skin follows the pose. **Intent:** silhouette, direction of the palm and of the gaze. **Precision:** error in px of the marks.
- A higher item is never traded for a lower one. In the realistic style, if the reference breaks 1, 2 or 3, anatomy wins, and the proposal says which key and why. Anatomy here is a table row from a measurement or a study: an ESTIMATED row does not win over a high-certainty mark (section 3, step 1). Evidence: cases.md, FOX. In the cartoon style, the pose may go past anatomy as an exaggeration stated in the proposal, never past rig integrity unless on purpose.

## 3. Range-of-motion table per character (required before animating)

`<character>/docs/range_of_motion.json`, read by `scripts/common/check_pose.py` (format at the top of the script). Once per character:
1. **Research the real animal** (sources at the end), the species itself first: cineradiography or XROMM of the limbs, goniometry, kinematics of walk and run (search terms "<species> forelimb kinematics", "<species> hindlimb cineradiography", "goniometry <species>"), in peer-reviewed papers and veterinary texts; about 10 searches before falling back. A table with more than half its rows ESTIMATED is said in the proposal. With no data for it, use the closest animal with the same foot type and similar size (dog goniometry for a carnivoran; human only for primates), mark it ESTIMATED and say so; never tighter than what the reference shows the animal doing (`method/scale-and-structure.md`, section 3). A human ankle ceiling (20° of dorsiflexion) would have blocked a raccoon's walk.
   - **Before the first key of each animation, every ESTIMATED row is compared with the high-certainty marks of the reference:** a row tighter than a mark widens to the mark plus 5°, with the mark's frame as its source, in a new version of the table. The rig's limits follow the new table. In a test, an estimated toe row of 60° cut a paw that the reference folded 74–130°, and the animation followed the guess instead of its own marks. Evidence: cases.md, FOX.
2. **Measure the rig's rest pose:** angle of elbow, knee and ankle; the palm (normal of the palm faces, not of the back of the hand, from the wrist to the knuckles, on the side of the tips, brought into the wrist's local space, without the part along the bone); the side of fingers 2 and 5; the sign of the twist (+30° on the bone axis of the hand control: where does the palm go).
3. **Convert to the rig's zero:** anatomical = rest + sign × measured. Positive = flexion and supination.
4. **R side:** repeat L with the signs of the measured mirror, axis by axis (`method/orientation.md`, "Behavior mirror"). → How to: `<program>/limits-and-twist.md`, "R side of the table".
5. **Show it to the user** and mark `"approved": true`. In the simplified way of working it is approved with the paw sheet, at the one stop. Without the ok, every review says "table not yet approved". In autonomous mode the coordinator never marks it approved: the table stays PROVISIONAL, and its ESTIMATED rows still widen to the marks (step 1).
6. **Take the table to a new rig or another program:** convert axis by axis by role (bend, twist, side) and readjust each range by the flexion from the straight limb, with the rest pose measured on the new rig (the rest of the elbow and knee changes from one rig to another). → How to: `<program>/limits-and-twist.md`, "Table from another rig or program".
   - **Fanned-out toe root:** either the twist axis goes in the table (`twist_on_bone`, "twist on the bone"), or twist is checked only on the toe's FK control, not on the pose relative to the foot: with the toes pinned, the foot's roll over the ball partly shows up as twist on them. The most spread toe gives the largest false twist. Evidence: cases.md, ROD-B.

Forearm and wrist: the human clinical values (AAOS) are the ceiling; a rodent stays within them and pronates in stance.

| Movement (from neutral) | Ceiling |
| --- | --- |
| Forearm pronation / supination | 80 / 85–90° |
| Wrist flexion / extension | 80 / 70° |
| Radial / ulnar deviation | 20 / 30° |
| Elbow | 0–145/150° (hinge: twist and deviation ≤ 15°) |

- **Forearm neutral:** palm toward the body with the arm hanging, or down with the arm in T. Hand on the face or the mouth: near neutral, or supination up to ~90°. Palm up in front: supination. Palm out with the arm bent: strong pronation, rarely what the action asks for.
- **Rat (XROMM):** the radius is what rotates, around the ulna, pulled by the rotation of the humerus; supination grows as the elbow closes. Missing supination comes first from the shoulder (humerus rotation, elbow close to the body), without forcing the forearm.

**Extremity (hand, paw, foot): self-assessment, not a fixed number.** Start in line with the limb, rotate only what the intent asks for, and a bend that fails the pose checker, or that looks wrong and is flagged by `scripts/common/suspicious_angles.py`, goes through `method/blocking-special-cases.md` ("Self-review of a suspicious angle"). This replaces a fixed cap: extreme, closed wrists and paws looked like a broken rig. Evidence: cases.md, DOG-B, ROD-H.

## 4. How to measure (the only way, the same in rig and animation)

Everything through `scripts/common/check_pose.py`, on evaluated world matrices. → How to (convention, bone axis, formula for D): `<program>/limits-and-twist.md`, "4. How to measure".

- **D:** the joint's local rotation (in the parent's frame) minus the rest one; it is what FK adds to the rest pose.
- **Twist:** from the quaternion of D around the bone axis, 2·atan2(bone-axis component, w). **Never from one component of an Euler.**
- **Bend:** flexion is how far the bone goes in the requested direction; on the hand, the palm normal in the wrist's local space (`"axes": {"flexion_toward": ...}`, "axes: flexion toward"), because the wrist's bend axis may not lie in the palm plane. Deviation is what leaves that plane.
- **Palm:** from the **normal of the palm faces**, recorded in the table, never from the side the fingers close toward (that only repeats the finger orientation). Joint and mesh disagreeing by more than 25°: wrong definition, redo it before posing. The target direction comes from the key's intent (face, chest, ground, the other hand).
- **Limb skin:** `twist_skin` measures the skin's rotation around the bone, band by band, against the ideal ramp (0 at the elbow, the full twist at the wrist). A band off by more than 25° is concentrated twist: rig. The radius (`limb_section`) only serves for swelling; on a low-resolution mesh it does not see twist.

## 5. Hard rules

1. **Every pose goes through the pose checker before it is delivered or recorded** (the clip check does it). If it fails, it only appears as "stuck here". A rough preview may come first, said as such.
2. **A limit is a cut, never a cost** (in cartoon style the cut becomes a warning; still never a cost). No numeric fit gets a penalty for anatomy (px/°): a value outside the range is cut, or the pose is rebuilt another way (shoulder, elbow, body). Numeric optimizer only for the camera and root/trunk, with few parameters, all with hard limits; arm, hand, fingers and feet by construction (`method/blocking.md`).
3. **Within the limit and the mesh breaks** (strangles, spirals, jumps, skin off the ramp): it is the rig. Protocol in section 8, without compensating in the pose.
4. **Outside the limit because the reference asks for it:** in realistic style anatomy wins (a row from a measurement or a study; an ESTIMATED row widens to the mark, section 3); in cartoon style it is exaggeration. In both, the key is stated in the proposal.
5. **Base pose** (rest pose for animation, a pose from another session) goes through the pose checker before it serves as a starting point. Evidence: cases.md, ROD-H.

## 6. Rotation without jumps (Euler, quaternion, flip)

**On the rig:**
- **Rotation fraction:** never the "half" of the Euler: the component jumps 180° when the solution flips (seen as an elbow pop). Use the program's twist pieces, the swing-twist decomposition + `atan2`, or the quaternion power / Slerp with the previous hemisphere (positive dot product). → How to: `<program>/limits-and-twist.md`, "Rotation fraction". Evidence: cases.md, ROD-H.
- **3-axis half-rotation** (shoulder and hip): quaternion of the rotation since rest, sign flipped if w < 0, power 0.5, back to a matrix in the half joint's local rotation. Without the hemisphere flip, the half jumped 180° at a high shoulder angle. → How to: `<program>/limits-and-twist.md`, "3-axis half-rotation". Evidence: cases.md, ROD-H.
- **Blends:** never between two very different rotations (base and tip of a tail: 180° from a tiny pelvis roll). Blend the position and take the rotation from one side. → How to: `<program>/limits-and-twist.md`, "Blends". Evidence: cases.md, DOG-B.
- **IK that flips:** turn on the IK's rest twist, so the limb does not flip when the pole crosses to the other side. → How to: `<program>/limits-and-twist.md`, "IK that flips".
- **Rotation order:** the control's own, so the large rotation of the action does not land on the middle axis (gimbal at ±90°). → How to: `<program>/limits-and-twist.md`, "Rotation order".
  - **Wrist and hand (FK and IK): twist on the outside, flexion and deviation on the inside**, in the frame of the already rotated hand: each channel is one anatomical movement at any twist. With twist on the inside (the common default), once the forearm is rotated the flexion channel mixed flexion and deviation, with a large error. Check: request (twist, 0, flexion) and measure the same. Evidence: cases.md, ROD-H.
  - Verified (literature): the University of Washington puts the forearm twist on the outside on the hand and the wrist control (`zyx` in Maya, X on the bone) ([arm rig](https://courses.cs.washington.edu/courses/cse459/08wi/assignments/td_assignments/assignment3/tutorial_files/arm.htm)). On the shoulder, twist goes on the inside (it belongs to the humerus); on the wrist, on the outside (it belongs to the forearm, the parent).
- **Shoulder control zero, together with the order:**
  - order: twist on the inside, least used axis in the middle, flexion on the outside; only the middle one locks, at 90° from zero;
  - zero: a model in T used with the arm hanging (a standing animal, a quadruped): the control's zero with the arm hanging, with bind and weights in T, and the 90° of the middle axis fall on the arm opened beyond T, rarely used. → How to: `<program>/limits-and-twist.md`, "Shoulder control zero";
  - measure the degrees left before the lock for each planned pose (arm hanging, hand on the mouth, on all fours, stretched run, above the head, opening to T) with each candidate zero. A zero in T leaves the hanging arm and the arm above the head close to the lock; a zero with the arm hanging leaves only "opening to T" close to it. Evidence: cases.md, ROD-H;
  - **the zero has a default:** ask, with the table, only if the user animates by hand in the graph editor. For a biped's arm bound in T: zero in an A pose (45° below T, skin bound in T), which keeps every planned use far from the lock. Evidence: cases.md, ROD-H;
  - **when changing the zero of a finished rig:**
    - saved poses: R_new = R_old · rot(third axis, zero_old − zero_new), in the control's order, with the smallest-angle equivalent Euler; check by the position of every joint (sub-micron in the case on file);
    - **the swing-twist reference for twist does NOT follow the zero**: measured from A, flexing from the hanging arm turned into false twist. It stays at the hanging arm, as a separate constant;
    - the point where twist turns 180° (arm opposite the reference) moves: sweep again and redo the limit. Evidence: cases.md, ROD-H;
    - keys made on the old zero change pose: convert them only with the owner's ok;
  - counterpoint: a humanoid with motion capture usually has the zero in T (ARISE, tech-artists), because retargeting (HumanIK, MotionBuilder) starts from T; with the zero rotated, the bind stays in T and retargeting by the skeleton does not change;
  - Verified (literature and the measurement above): [rotation order, the middle axis locks](https://michaelharmonart.github.io/posts/rotate-order); [the hanging arm locks with the order above and the zero in T](https://polycount.com/discussion/comment/1363676); [weight pose and neutral animation pose kept separate, Softimage](https://download.autodesk.com/global/docs/softimage2014/en_us/files/skel_CreatingNeutralPosesforSkeletons.htm); [HumanIK: T does not serve as neutral for a quadruped](https://help.autodesk.com/cloudhelp/2016/ENU/HumanIK-SDK-Help/files/GUID-35B7996F-71E1-420E-A9DF-1DB4C3DFCFBC.htm); [bind in A with offsets for T](https://www.tech-artists.org/t/which-is-better-for-rigging-a-pose-or-t-pose/18456).
- **Twist around the right bone:** at the wrist, the forearm's (elbow → wrist, `"twist_on_bone"`), not the hand axis; the bend, after removing the twist (the pose checker already does this).
- **Sweep test** on every derived joint (twist, elbow volume, half-rotation, follow): the control that drives it from −180 to +180° in 1° steps, on each axis, with the elbow or knee at 30, 90 and 145°; the largest skin jump per step. It passes with no step above 3× the median and no inversion. → How to: `<program>/limits-and-twist.md`, "Sweep test".

**In the animation:** the key's Euler = the equivalent closest to the previous key (`unwrap_euler`). After recording: `euler_channels` on the rotation channels (more than 170° between neighboring keys is an equivalent triple) and `continuity` on the keys; after the polish, `continuity` every 1/4 frame, maximum step ~15°.

## 7. For whoever builds the rig: twist, limits and stress test

Native feature first; manual assembly only where there is no ready piece or it fails the test, telling the user why.

**Arm and leg twist:**
- How many (a choice): 1 per segment is enough in 3rd person, 2–3 in a 1st-person arm; 4 in the forearm give almost perfect weights with no correction ([polycount](https://polycount.com/discussion/comment/910322)). Each extra joint is more exported data.
- Children of the segment's root: 2–3 between elbow and wrist, 2 between shoulder and elbow. Anatomical forearm: separate radius and ulna, children of the elbow, aiming at the wrist.
- **Measure how the piece distributes the twist** (the documentation may not say) and put the joints at the positions it uses; it must distribute the same in IK and FK, with the elbow bent and on the R side. → How to (positions of the piece, measured case): `<program>/limits-and-twist.md`, "Twist joints".
- **Ramp weights up to the last twist joint:** the automatic capture runs without them; the weight of the root (shoulder, elbow) passes to them by position along the bone, and where it would exceed 4 influences it goes entirely to the nearest one. The bend stays identical (0.1 mm), because they follow the root's bend. Weight that stops in the middle of the forearm concentrates twist at the wrist. → How to: `<program>/limits-and-twist.md`, "Ramp weights". Evidence: cases.md, ROD-H.
- **Rotation per ring before blaming the wrist:** a ramp by position can leave a deep crease near the ELBOW at strong pronation: the ring next to the elbow, held by the half-rotation joint, barely rotates and the next one rotates a lot. Measure each point's rotation around the forearm axis, in the frame of the posed elbow, per band of t. Evidence: cases.md, ROD-H.
- **Ramp by thickness:** the face between two rings shears with rotation × radius ÷ length. Target rotation ∝ integral of dt ÷ radius(t), from elbow to wrist, radius per whole ring (the cut is not round). Redistribute only BETWEEN the twist joints (all children of the elbow), without touching the sum, the wrist or the half-rotation: the bends do not change. This cut the crease to a fraction at the limit and removed it in the planted paw. Evidence: cases.md, ROD-H.
- **Mesh limit:** with N points per ring, each face covers 360/N degrees; total rotation ÷ number of stretches > 360/N leaves a crease that only more rings fix.
- **Arm twist root in FK = only the shoulder swing.** A root that aims at the elbow with a constant world "up" flips when the arm is parallel to that "up": at 90° forward (on all fours), the sweep showed large twist. Swing-twist around the bone axis, with the hemisphere flip (section 6), in the frame of the shoulder's parent, **measured from the arm hanging down, kept as a constant of its own** (from the bind in T, flexing the hanging arm gave large false twist: Codman's paradox). It is not the control's zero: the zero is where the animator reads 0 (an A pose by default) and can change; this reference never moves with it (section 6, "Shoulder control zero"). The singularity at 180° of swing (the only jump, at 179–180°) calls for both swing axes (bend and third) limited to ±170°. → How to: `<program>/limits-and-twist.md`, "Arm twist root". Evidence: cases.md, ROD-H.
- **Pole going around with the hand still:** the elbow follows the pole, but the forearm accumulates twist and passes ±180° near 180° of turn: an impossible pose, which the pose checker rejects. Within ±90° the twist is continuous.
- **Test:** twist of ±45, ±90 and the table's limit at the wrist, elbow at 30, 90 and 145°; `twist_skin` passes in every band; close-up from the front and the side, JPEG.

**Rotation limits:**
- On the animator's FK controls, per axis, in degrees, from the table. → How to: `<program>/limits-and-twist.md`, "Rotation limits".
- **Know where the limit applies** (only on the handles, or also by script and on the test bench). The pose checker is still required: the limit does not see a pose built another way (IK, script, conversion) or the deviation measured by the palm.
- **Check that the lock acts**, rotating past the limit in the animation mode, from zero and in steps: a recorded limit may not lock (in one case, the shoulder and eyelid limits had no effect for days). Evidence: cases.md, ROD-H.
- At the lock of the middle axis (shoulder, third axis at 90°) the other two axes become the same rotation: set the limit a few degrees before.
- IK with per-joint limits in the solver itself only if the battery shows the IK going past the range.
- **IK-only limb, with no limit at the end of the chain** (the program may not limit the extremity that follows the paw control): the extremity's limit becomes a check on the pose, by the pose checker.

**Hand control in IK:** in the wrist's orientation, not leveled to the world: leveled, the gizmo does not match the hand and the bend axis does not bend toward the palm. Evidence: cases.md, ROD-H. A limb with a foot or a stance paw stays leveled. Check: 40° on each axis (bone, bend, third) give only supination, only flexion, only deviation. → How to: `<program>/limits-and-twist.md`, "Hand control in IK".

**Model rest pose:** the hand may come rotated (some pronation and side deviation). The rig stays in the model's pose and the table accounts for that rest (`"rest"`, "rest"), measured by the palm normal against the forearm's "palm down". Evidence: cases.md, ROD-H.

**Hand orientation:** the wrist's third axis on the palm normal, bend axis in its plane (positive bend toward the palm); the fingers bend toward the palm, not downward in world space. Measured as in section 3. Evidence: cases.md, ROD-H. Letters: `<program>/orientation.md`.

**Stress test (before releasing the rig):** the extreme poses of the planned animations (for example: hands on the face and the mouth, hands together on the chest, palm up in front, hand on the ground on all fours, crouched, stretched jump), each one through the pose checker, the limb skin and `scripts/common/suspicious_angles.py`, with a close-up. What does not pass goes into `<character>/docs/rig_limits.md` with the number, and the animation that depends on it waits for the rig. **A biped on all fours** is an action outside the rig's design: measure the reach first; if it does not reach, it is the rig, before any blocking.

## 8. Protocol: rig problem found at any step

1. **Stop that part.** Do not compensate in the pose, do not add a cost, do not keep trying.
2. **Record it** in `<character>/docs/rig_problems.md`: date, animation, key, control, the expected result, the pose checker's number and the close-up in JPEG.
3. **Warn the user in the same message**, in 3–5 lines: what it is, the number and what is proposed for the rig.
4. **Send it to whoever owns the rig:** the rig session (a message with the record), or in autonomous mode the coordinator, which gives it to the rig subagent; if there is neither, propose one.
5. **Continue only with what does not depend on the problem**, or stop.
6. **Fixed rig:** check that the key structure shows the new rig (→ How to: `<program>/limits-and-twist.md`, "Fixed rig") and run the affected keys through the pose checker again.

## Sources

- Mechanics of each program (manual, forum, cases): `<program>/limits-and-twist.md`, "Sources".
- CMT, Chad Vernon: swing-twist decomposition; forearm twist at weights 0.5 and 1.0; the warning about flips above 180° with partial weight.
- Daniel Holden: "Unrolling rotations" (quaternion hemisphere and Euler unrolling).
- polycount: 3–4 twist joints in the forearm; ramp 100/66/33/0.
- Bonnan et al. 2016, PLoS ONE, XROMM of the rat forearm (the radius rotates around the ulna; supination grows as the elbow closes). JoVE 56341 (rat supination to grab food).
- Human range of motion cited as AAOS (wrist 80/70, deviation 20/30, pronation-supination 80/85).
