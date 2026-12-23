# Blocking: special cases

Open this file only for the section a case needs; the normal path is `method/blocking.md`. Nothing here is a step of every animation.

## IK or FK: questions and cases

There is no fixed mode per part. For each limb and chain (arm, leg, spine, neck, tail, ear), answer the questions, write the choice and the reason in the proposal (E3) and check it in the result. Decide case by case, as with the arm, the spine and the tail.

**Questions, in this order:**
1. **Does the part stay fixed in the world or on an object while the body moves?** Foot on the ground, hand resting on something, hand holding a still object, tail wrapped around a branch → IK (or a constraint). In FK the contact slides.
   - **When the clip is in FK anyway** (the user chose FK at step 0, or the leg has no IK): the contact is solved by script on every stance frame, never left to the interpolation. On the bench: a two-bone solve in the leg's plane puts the contact joint on its world position (in a cycle on a treadmill: the touch position minus the treadmill speed × the time since touch), then a position pass on the joints after it puts the tip on the ground with the foot's rest angle; measure slip and sinking on the mesh against the scale card. Key the solved channels on every stance frame (contact locked frame by frame, one of the special cases of `method/polish.md`, "Keys"). Evidence: cases.md, RAC.
2. **Who pulls, the tip or the root?** The tip going somewhere (reach, push, point, grab) → IK. The root carrying the tip (swing, gesture that follows the body, whip, overlap) → FK.
3. **Is the path an arc around the joint?** FK makes the arc by itself; IK goes in a straight line between keys and needs breakdowns for the arc.
4. **Long chain (spine, neck, tail, tentacle):** hips and chest moving separately, or a shape that changes with few controls → spline/IK. Wave and lag from base to tip → FK per segment.
5. **What does the reference give with high certainty?** Tip position favors IK; the direction of each segment favors FK.
6. **Switching mid-action:** only where the action changes nature (grab and release, touch the ground), with a switch key checked by the switch. The usual pattern is FK until the contact frame and IK from there on ([AnimSchool](https://blog.animschool.edu/?p=947)).

**Starting points (cases already seen, not a rule):**

| Situation | Usually | Why |
| --- | --- | --- |
| Arm that gestures, hand in the air, hand on the face or chest, hugging oneself | FK | Natural arc; each value is an angle checked in the table before recording, with no solver to flip the elbow |
| Foot on the ground while the body moves, hand resting on the ground (on all fours), hand holding a still object | IK | The contact stays locked in the world between keys |
| Leg in the air between stances, in a step cycle | IK, the same mode as the stance | Switching mode mid-cycle makes a jump at the switch |
| Hand that grabs a moving object | IK with the object as parent, or a constraint (→ `<program>/animation.md`, "Prop constraint in the hand") | The contact follows the object |
| Spine and neck | FK when the body bends in an arc from the hips; spline/IK when hips and chest move separately | Many animators keep the spine in IK to work hips and chest separately ([polycount](https://polycount.com/discussion/comment/2713211)); an FK spine needs more keys ([Autodesk CAT](https://help.autodesk.com/cloudhelp/2015/ENU/3DSMax/files/GUID-C92A9587-8F1B-4A61-990A-9FE5C9B2FFD8.htm)) |
| Tail | FK by default (a 3-control spline did not make the wave or the lag). Evidence: cases.md, DOG-B | Another mode only if the tail touches, wraps or holds something, stated in the proposal |
| Fingers and ears | FK | Short chains that follow the root |

**By script:** the script knows the angle it wants at each joint. Writing the angle directly avoids solving backwards (target → solver → angle), which is where the elbow pointing up and the palm turned over came from. This weighs in favor of FK when questions 1 and 2 do not ask for IK (an animator in the viewport prefers IK because they drag the hand).

**How to get good at this:** the proposal has one line per part with the choice and the number of the question that decided it. When the user corrects a choice, note the case (part, action, right choice, reason) in `<character>/docs/`, and propose it for the table.

## Physics of the reference: how to measure and retime

Applies to every reference with flight, fall or stride, and even more to generated video: visual realism does not guarantee physics ([Physics-IQ, DeepMind/INSAIT, WACV 2026](https://arxiv.org/abs/2501.09038)). Generated video can come out in slow motion (`method/quadrupeds.md`, "Rhythm from physics"). The check is quick and comes before marking. Evidence: cases.md, DOG-B.

1. **Scale and time:** meters per pixel from a known measure in the frame (body length, withers); fps from the file (`ffprobe`), not from the name. The motion has to be close to the image plane; in 3/4, use the virtual side view (`method/quadrupeds.md`, "Action from 3/4 video").
2. **Flight or fall** (jump, fall, thrown object): one point on the trunk in the frames with no contact, and a parabola on the height, y = a·f² + b·f + c, with f in frames (the [Tracker](https://iwant2study.org/lookangejss/journalpaper/1206.6489ioptrackerprojectile.pdf) method from physics classes).
   - measured gravity g = 2·|a| · (m/px) · fps², against 9.81 m/s²;
   - **slow factor k = how many times slower than real the video plays** (k = 2: the action takes twice as long as in life). A video k times slower gives measured g = 9.81/k², so k = √(9.81/measured g);
   - check the flight time against t = 2·√(2h/g), with h the rise of the trunk.
3. **Stride** (walk, trot, run): frequency against the real animal's **in the same gait**. Quadruped: gallop, from body mass (Heglund 1974 is the trot–gallop change and does not judge a walk); walk and trot, stride time of the real animal or Froude number (`method/quadrupeds.md`, "Rhythm from physics"). Other bodies: the source for that body type. Here k = real frequency ÷ the frequency of the **paws** in the video (k < 1: the video is faster than real). In generated video the body may bob at another period than the paws: use the paws.
4. **Contact and body:** a stance paw that slides or sinks into the ground; a leg that swaps sides between frames; a body that changes length between frames (generator deformation; more than ~5% is suspect, starting point).

Only the tests this clip has: a walk needs items 1 and 3.

**Real speed is the default.** The animation looks for the stride and the timing of the real animal, as close to physics as the rig allows. Slow motion (or a faster, cartoon timing) is a choice of the user: ask at the scope (`SKILL.md`, step 0), and treat it as on purpose only when the user asked for it. A video that came out slow is not a request.

**If it does not match:** if the user already gave an instruction for this case (the request, project notes, character folder), follow it and say which one. If not, real speed is the default: go on with it and say so, with the numbers. In the step-by-step mode, or when the retiming would change what the user asked for, ask before marking, with the options:
- **retime by physics (recommended):** real speed, keeping the poses and their order (only move keys);
- mix: physics in the flight and the contacts, the reference in the poses and the rhythm outside the flight;
- keep the reference's timing: slow motion on purpose, with k written in the proposal.

**When the user is not following**, the request decides: slow motion asked for → keep it, with the k asked. Nothing said → real speed. Then weigh it, and write the numbers and the choice as PROVISIONAL in `docs/notes.md`:
- **The video is in another gait than the one asked for** (a walk where a trot was asked: Froude 0.10 against ~1.6): its timing belongs to the other gait, and retiming it does not make a trot. Footfalls, stride time and speed come from the research of the species in that gait; the video gives only what still reads (body attitude, head, tail). Evidence: cases.md, RAC.
- **The legs do not reach the real stride:** speed = stride × frequency. Keep the real frequency, take the longest stride inside the leg limits of this animal (`method/quadrupeds.md`, "How straight a leg may get"), and record the speed that came out against the real one. Never lock a leg to reach a speed.
- **The action itself is slow** (stalking, tired, old, heavy, injured): look for the real animal doing that, and take the slow end of its range. That is real speed too, not slow motion.

**Retiming, with no room for doubt: the time is DIVIDED by k.**
- new frame = first frame + (frame − first frame) ÷ k. Duration ÷ k = speed × k: the same thing said in two ways.
- Example: the video is 2 times slower than real (k = 2) and lasts 100 frames. The action gets **50** frames and plays twice as fast. A result longer than the video with k > 1 is the error of multiplying.
- By script: `blocking_lib.retime(frames, slow_factor)`. Keys go to the nearest whole frame, keeping their order.
- **Check after retiming:** measure g or the stride again on the new frames: k must come out ≈ 1.

Record the answer in the character folder, so the next animation of this character does not ask again.

## A mark looks wrong: check it against the next frame

- **Check that key against the neighboring frame:**
  1. take the key with the suspect mark;
  2. mark the frame before it, with the same criteria;
  3. for each point, compare how far the mark moved between the two frames with how far the image moved there (optical flow, median in a small window): the difference is the marking jitter. In one frame the leg moves little, and a big jump means a suspect mark;
  4. a high-certainty point with jitter above ~6 px (starting point): mark the **next frame** for that point only. Key that agrees with the next frame: the error was in the previous one; key that disagrees with both: fix it from their continuity;
  5. a previous frame almost equal to the key (generated video with a double step: mean difference of the pair well below that of a normal pair) checks nothing: use the next one.
  - Without step 4, checking against the previous frame "fixes" keys that were right. It is cheap, about a minute per clip. Evidence: cases.md, ROD-H.

## Oblique view

- **Oblique view: decompose into the animal's axes before turning it into rotation.**
  - With a camera that is neither side-on nor front-on, a displacement on screen mixes two body axes. From the camera angle relative to the body (E1), separate what goes sideways from what goes forward or back, and only then choose the axis; read along the axis it seems to follow on screen, the part turns on the wrong axis.
  - px to degrees through a gain measured on the rig itself, with the same camera (rotate the control and see how far the edge moves), once per chain and camera, not per key. Do not estimate.
  - Spread the rotation along the chain the way anatomy spreads it, concentrated where the joint turns; spread evenly, the chain lies down. The lag of the rest of the chain goes into the polish.
  - Evidence: cases.md, ROD-H.

## Secondary body motion

- **Secondary body motion: measure it in the reference, do not estimate.**
  - Secondary body motion is the trunk, the hip, the chest and the head's follow; **never the controls of a contact extremity** (heel, ball roll, tip, the paw in the air, toes), which are keyed at their events in the blocking (E4). Evidence: cases.md, FOX.
  - Small motions that go with the action (the trunk that compresses when the head turns, the hip that rises) do not show in the key marks. In E2, only note in the proposal that they exist and where; measure and apply them **in the polish** (`method/polish.md`).
  - Track textured patches of skin or fur at points on the trunk (frame-to-frame correlation), measure the variation and the sync with the main action, and apply it as a layer over the keys.
  - The layer goes to zero on the first and last frame when the clip joins another one (loop, entry, exit). Measure the seam after applying: lag or jitter changes the seam pose.
  - Evidence: cases.md, ROD-H.

## Reference generated from a print of the rig

- **Reference generated from a print of the rig, with a clip that starts and ends in the same pose** (loop, or an action that returns to the start pose): use the same image as the first and the last frame. It locks camera and framing, and the video returns to the start pose, which closes the loop.
  - Clip that ends in another pose (transition, leaving a state): last frame with the print of that pose, or no last frame; the same image at both ends would force the return.
  - With only the first frame, the image becomes a loose reference: the camera moves and the face drifts.
  - Timing reference: do not ask for slow motion in the prompt ("Physics of the reference" checks the timing anyway).
  - Evidence: cases.md, ROD-H.
- **Reference generated to become bone angles (method under test):** near-orthographic profile camera, print in the rest pose with the support checked, capture suit (one color per leg and marks), references of the other sides in a generator that accepts a loose reference (in one that only takes keyframes, the color of each leg in the prompt), and a check of the 1st frame, the camera, the cuts and the color in every video. → `method/generated-reference.md`. Follow it and record the result in the character's case.

## The user approved only part of the reference

- **Valid frames:** when the user approves only part of the reference (crossing out frames on a sheet, for example), the discarded ones do not become keys, breakdowns or mark targets. The proposal starts from the valid frames, and the path between them comes from the intent. Keep the user's marking next to the reference.
  - Contact or extreme (E1) in a discarded stretch: build it from the intent and say so in the proposal, without stopping the marking.
  - If the timing of the discarded stretches still holds (the discard may have been about the pose only), ask in the proposal (E3).
  - Evidence: cases.md, ROD-H.

## How many keys: the practice

- **Number of keys: by the action, not a fixed number** (this replaces an older "4–8"), following pose-to-pose practice ([SideFX manual, "Animation styles"](https://www.sidefx.com/docs/houdini/anim/anim_styles.html); [Wikipedia, Blocking](https://en.wikipedia.org/wiki/Blocking_(animation))):
  - the poses that tell the action: story keys (in classic drawn animation, 2 or 3 per shot), extremes (contact, highest, lowest, most stretched, most tucked, change of direction) and the breakdowns that the arc or the timing asks for;
  - slow action, spaced keys; fast action, more poses, or the stepped playback becomes confusing. Animators quote from ~10 frames between keys in a calm action to one pose every 2–5 frames in a fast one ([polycount](https://polycount.com/discussion/comment/2421988)): practice, not a rule;
  - a hold that must read also counts (2–6 still frames);
  - the test is to read it in stepped mode: if the action is not clear, poses are missing; a key that only repeats the path between its neighbors is extra;
  - sampling the curve on every frame is not blocking. Evidence: cases.md, DOG-B.

## Self-review of a suspicious angle

**Self-review of each finding** (judge the look, not a fixed number), with a 3–4x close-up video | rig of the region, from the front and the side:
1. **Does it look like a broken rig?** Dislocated joint, corner or crease in the skin, volume that vanishes, skin that pinches or passes through, a bend outside the flow of the surrounding mesh.
2. **Does the body bend there?** Does the real animal make this bend (in realistic style, within the table)? A strong curve at a single joint is usually a curve that should be spread over more joints.
3. **Does the action ask for it?** Support, push, grip, a relaxed hanging paw. In the polish, the wrist that lags a few frames when the arm changes direction (successive breaking of joints, from Art Babbitt: [UW course](https://courses.cs.washington.edu/courses/cse459/12au/assignments/assignment_5/successive_breaking_of_joints.html), [Brian Le May](https://www.brianlemay.com/Pages/animationschool/animation/1stsemesteranimation/successivebreaking.html)).
4. **Does the reference show it?** Is the bend in the video, or was it blur or crossed paws?

Yes to 1, or no to 2, 3 and 4: fix it; if the cause is the rig, follow the protocol in `method/limits-and-twist.md`, section 8. If you keep it, say in the proposal which key, which joint and which answer supports it. Evidence: cases.md, DOG-B, ROD-H.

## A planted paw in the air

- **a planted paw in the air: find out why before moving anything.**

| What the measure says | Cause | Fix |
| --- | --- | --- |
| the region was already that high at rest | the model | back to the support check; never compensated in the pose |
| it touched at rest, and the leg still has slack (root → target distance below the reach limit) | control too high, or the paw rolled | lower the control, undo the roll |
| it touched at rest, and the leg is stretched to the limit | the leg cannot get there | lower the body or shorten the stride (E4) |

## Correction made by the user in the interface

- **Correction made by the user in the UI:**
  1. take the program out of animation mode and keep a copy of the user's keys, before any recording by script;
  2. compare channel by channel and start from what the user did;
  3. record the result in a new key structure, without writing over theirs;
  4. run the pose checker and say what changed in the numbers.
  - → How to (and what the program does with the keys the user edited): `<program>/animation.md`, "Correction made by the user in the UI".

## Hard pose: zero, find the extreme and derive

When a part does not reach the pose after a correction:
1. Pick only the key of the extreme.
2. Zero all the controls of that part, without starting from the previous result.
3. Measure each axis from zero (rotate 30° and see where the tip goes).
4. Build the extreme with few numbers on a single axis, spread among the joints, and show 3–4 variations for the user to pick (in a media picker, if you have one).
5. Derive the neighboring keys as a fraction of the path between the still pose and the approved extreme.

Evidence: cases.md, DOG-B. Script for this case: `<program>/animation.md`, "Blocking pitfalls".

## Pitfalls that already cost rounds

- **Closed mouth:** on a model that came half open, `jaw = 0` is not a closed mouth. Measure the angle at which the lips touch and add to it.
- **Jump timing by physics** when generated video floats: flight t = 2·√(2h/g); how to check and what to do: "Physics of the reference".
- **Hands in chest space with a side sway:** offset the sway by 1/4 cycle from the breathing peak, otherwise one arm adds up and the other cancels.
- **Support by the skin, not by the joint:** the lowest point of the deformed mesh (without the tail) is what touches the ground.
- **Review sheet:** the 3/4 view hides the height of the paw; when reading again after a redo, read the poses (`pose_NNN.png`), because the sheet may come from a cache. → How to (light, how many renders per process): `<program>/animation.md`, "Review images".
- **Hands in front of the body: fixed pole, not the humerus-rotation search.** With the hands together on the chest, the automatic humerus-rotation search in the pose library flipped the humerus when the hand moved away from the chest: shoulder near 180° and crossed forearms. With the elbow placed by anatomy (down, a little out and back), the shoulder angle came out normal. Evidence: cases.md, ROD-H. Function for this case: `<program>/animation.md`, "Blocking pitfalls".
- **Hands that touch (palm to palm):** with the hand in line with the forearm, the fingers cross the body's midline, because the forearms converge. Fingers forward with the wrist extended is a bend the action asks for (contact), by "Self-review of a suspicious angle". Penetration that does not go away when you open the gap between the wrists comes from the hand's shape (claws), not from the distance: stop opening.
- Quadrupeds: gallop, push-off on the tip, paw with no Z, tail, body sway, crossing legs: `method/quadrupeds.md`.
