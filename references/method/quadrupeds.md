# Quadruped (dog)

Built from two medium-dog rigs: one from skeleton to walk polish and run, one with IK, paw pivots, animations, tail, paws and body sway (Evidence: cases.md, DOG-A, DOG-B). Untested research: `research/quadrupeds.md`.

→ How to: `<program>/quadrupeds.md`, in the section with the same title (controls of each rig, measured directions, scripts, case numbers).

## Roles and controls

On a new rig, measure the direction of each channel (rotate 1° and see where the hip, the shoulder or the tip goes); never assume it.

- **Root:** on the ground, carries everything. **Body (COG):** trunk and chest with the paws still. **Pelvis** and **chest:** rotate and raise each end of the trunk; the pelvis does not carry the chest. **Head**, **neck**.
- Per leg: **IK root** (on the front leg, the scapula slides along it), **pole**, **IK/FK**.
- Per paw: **paw in the air** (rotates the metacarpus or metatarsus around the carpus or hock without moving it; its translation is the IK target; on the ground, it lifts the paw); **ball roll** (the ball pivot of the reverse foot: rolls the paw over the ball with the toes pinned, lifting the carpus or hock; the control for the paw on the ground); **MCP** (base of the toes: palmar down, dorsal up); **PIP** (tip); **heel** (back pad), **toe tip** (of the toes), **bank** (side tilt onto the inner or outer edge).
- Tail: **FK per joint** and **curve** with a curve/FK switch (`method/creatures.md`).

## Locomotion for animating

- **Walk:** lateral sequence (L hind → L front → R hind → R front), diagonality < 50, duty factor > 0.5 (Hildebrand 1980; Cartmill et al. 2002). Blocking: on the dog's walk, 8 key poses; on another gait, one key per touch and lift-off event plus the extremes (a raccoon's pace needed 12); paws through the IK, planted on the pivot of each phase (`method/paw-test.md`). Evidence: cases.md, DOG-B.
- **Pelvis:** in the walk, axial rotation dominates, lowering the side of the hind leg in swing (Schaub et al. 2021, Frontiers in Veterinary Science); in the trot, the lateral one. **Head:** nods once per front-leg stance, almost loose from the trunk.
- Methods: Skrba et al. 2009, "Animating Quadrupeds: Methods and Applications" (Computer Graphics Forum). Visual: Muybridge (dog walking, NGA plate 706).

## Skeleton

- Front leg: scapula → shoulder → elbow → carpus → ball → tip. Hind leg: hip → knee → hock → ball → tip. Center: pelvis, 3 spine, chest, 2 neck, head, jaw, 7 tail; 3 per ear; `root` on the ground.
- **An animal with a clavicle that walks on all fours (rodent, squirrel): the front limb also starts at the scapula.** Verified (literature): in small mammals the scapula dominates the front limb ([Fischer et al. 2002, JEB 205:1315](https://cob.silverchair.com/jeb/article/205/9/1315/8896/Basic-limb-kinematics-of-small-therian-mammals), cineradiography of 8 species); the pivot (zero velocity) sits at the proximal end of the scapular spine, near the vertebral border, at hip height, also in rats, which have a clavicle ([Schmidt & Fischer 2010, JEB 213:3615](https://journals.biologists.com/jeb/article/213/21/3615/9967/Arboreal-locomotion-in-rats-the-challenge-of)). A pivot on the sternum rotates the shoulder around the front of the chest: wrong arc.
- Without a rig guide, check against canine conformation: scapula ≈ humerus, scapula at ~45°, shoulder 90–120°, tip of the scapula behind the elbow, femur ≈ tibia, metatarsus vertical when standing square, front pastern (metacarpus) slightly slanted; both vary by breed. Placed by eye, the shoulder and knee came out high. Evidence: cases.md, DOG-A.
- A `name | parent | x,y,z` table that the user can edit, R mirrored from L. To show it, use your own diagram (point silhouette, labeled joints, measurements) instead of the viewport.

## Orientation

Convention from `method/orientation.md`, plus:

- Center (spine, neck, head, jaw): bend = aim × ventral; positive flexes toward the belly (lowers the head, opens the jaw), third axis toward the belly. **Tail: the same bend axis as the spine, not its own `aim × ventral`** (which comes out opposite, because the tail aims backward); positive raises the tail, third axis toward the back. A nearly vertical chain (hanging tail) degenerates: use the world lateral axis projected onto the bone's plane (`method/orientation.md`, "Apply and audit"). Evidence: cases.md, DOG-A.
- Legs: bend = the line of `cross(b − a, c − b)` on the three IK joints, with the sign that points to the trunk's side (the character's left) on the four legs. Positive swings the leg backward: it closes the knee, **opens** the elbow and the hock, and takes the paw toward palmar or plantar. The flexion sign of each joint goes into the table "what positive bend does". Scapula and paw use the leg's axis (chain rule); what changes by foot type: `method/anatomy-and-joints.md`, "Foot type".
- Ear: bend toward the animal's front, positive lifts outward on both sides. Default: **follow the mesh flow, not the world** (`method/orientation.md`, "Cases that do not follow the general rule"), R by mirroring. Drooping ear: where the joints go is in `method/anatomy-and-joints.md`, "Ear that leaves the top of the head and droops".

## Capture

At around 10k quads, capture directly on the mesh, with no proxy. Tips: `method/deformation.md`, "Tips in the capture" (without them, the jaw pulled the muzzle). Evidence: cases.md, DOG-A.

## Assembly

- Full reverse foot on all 4 paws from the first version, pivots in the planted pose: `method/ik-fk-controls.md`, "Reverse foot and planted paw". To find where a pivot ended up: rotate 1° and solve for the fixed point. Each pair of paws has its own.
- A control at the same point as another, rotating the same stretch: hide it (for example, the spine end control on the chest, the main head control on the head). Evidence: cases.md, DOG-B.
- For the chest to pull the front, the spine stretches: stretch on by default (a native component may create it off). Evidence: cases.md, DOG-B.

## Test bench

Measure: rest pose with IK only and with the paw pivots (mm); paws still while moving the body (down, forward, back, sideways); how far the body rises before a paw slips; knee forward and elbow backward when crouching; L and R mirrored by the rig's rule; FK = IK at rest.

## Straight leg in the rest pose: pose and rebuild the rig

**Before exporting to the rig, measure the bend ratio and ask the user how much to lower the body.** AI-generated dogs tend to arrive with almost straight legs. A nearly straight leg (ratio about 1.08 to 1.11) does not let the body rise; aim for a ratio above 1.2. Show the pose before committing. Evidence: cases.md, DOG-A, DOG-B.

- Option A, simpler: lower the body **before the animation rig**, in the model-fix rig with the pose correction (two-bone IK, ARAP on the skin of the joints). Evidence: cases.md, DOG-B.
- Option B: on the built rig, lower the body until the ratio passes 1.2 (only knee and elbow change); export the low mesh, the hi mesh (its own capture, deformed by the posed skeleton) and the skeleton in that pose; rebuild the rig on another object. Check how far the body can now rise and how close low and hi stay. Evidence: cases.md, DOG-A.
- **If a leg joint moves, recompute** the ratio and the rise, and warn about the trade-off between skin clearance and reach. Evidence: cases.md, DOG-B.

## How straight a leg may get

Every animal has its own limit, so the numbers below are the **dog's**, not a rule for all. Small mammals move crouched and big ones more upright (Biewener 1989, read through reviews): a mouse or a raccoon stays well below these values, a horse may go above them.

**Find the limit of this animal once, with the range-of-motion research (step 1 of the workflow):**
1. **Kinematics of the species in that gait:** the largest extension of elbow, knee and hock while it moves. Example, dog: healthy young Beagles in trot reach 152° ± 10 at the elbow, 148° ± 4 at the knee, 166° ± 4 at the hock, mean of the largest values ([Lorke et al. 2017, Table 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC5746446/)).
2. **Only goniometry** (the joint stretched by hand, animal lying down): it goes much further than the animal uses. French bulldog: elbow 174°, knee 172° ([Formenton et al. 2019, Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6923198/)), some 22–24° above the trot of item 1. Take the passive value minus ~20°, marked ESTIMATED: two studies, two breeds.
3. **Neither:** anatomy. The closest animal with the same foot type, posture and size, checked on a side photo or video of the species at the end of the push-off: the angle of the three points shoulder–elbow–carpus and hip–knee–hock. ESTIMATED.
- The model's own rest pose is not a source: generated models come with legs too straight (`method/generated-model.md`).

**Write three values per joint** in `range_of_motion.json`, key `"leg_extension"`, with the source and the gait. No script reads this key: it records the numbers for whoever poses. `step_keys.py` (Houdini) slides the scapula above `"elbow_work"` of the clip's JSON (155° when it is missing), so write the **work** angle there too; `step_polish.py` treats 168° as locked. The rest is checked by eye on the frames:

| Value | What it means | Dog |
| --- | --- | --- |
| **work** | the pose stays at or below it in stance | elbow 155°; about 97% reach |
| **fix** | above it, correct: ball roll, scapula, body lower, stride shorter | 160°; 98.5% reach |
| **fail** | locked: never, in any gait | 168°; 99.5% reach |

- **Angle and reach are the same limit measured in two ways.** Reach = root → carpus or hock ÷ sum of the two bones. With two equal bones: 137° = 93%, 152° = 97%, 155° = 97.6%, 160° = 98.5%, 168° = 99.5%. With other bones, `blocking_lib.reach` and `bend_at` convert.
- **By phase:**

| Phase | Limit |
| --- | --- |
| Blocking, any gait: the planned pose | leave room for the polish: 93–94% reach |
| Stance, walk and trot | work |
| End of the push-off, the instant the leg is straightest | up to fix |
| Gallop, stance and reach in the air | up to work (97%) |
| Swing | no need to be straight: the paw passes with the joint folded |

- The sections below quote the dog's numbers where they were measured. On another animal, replace them by the values of this table.

## Walk from generative video

Method used on two rigs (the second redid the blocking over the same video). Evidence: cases.md, DOG-A.

1. **Camera:** first frame from the scene camera (profile, 85 mm, 16:9), grid floor and shadow; generate the walk **in place** with the camera following. With the bbox fixed, pixel → meter by the camera ray ∩ the leg's side plane (the ball's side at rest). A frame rendered in another program: recreate the camera and check it against the rest-pose outline. Check whether the video generator cropped pixels before downscaling, and correct for it.
2. Period from the frame-to-frame difference in the leg region; loop = the stretch where frame i+period looks most like i.
3. Paws by hand in crops with a pixel ruler (near = lighter paw). **Symmetry:** pose k = average of k with k+4 mirrored (L↔R): a symmetric cycle with half the noise.
4. The read base sits ~2 cm above the floor (fur, shadow): set the floor by the average of the planted paws on each side.
5. **Measure the rhythm of the paws and check it against the real animal before the trunk.** Do not assume the phase: in a normal walk the hind leg leads the front by about 1/4 cycle. A generated video may be close to a pace, and pace legs give a trunk that moves "as a block" (`method/blocking-special-cases.md`, "Physics of the reference").
6. Foot: translation of the paw-in-the-air control by Newton with the measured Jacobian (the control axes are not the world axes); in the air, the bend from the carpus→paw angle in the video (about 45°; a much larger angle raised the elbow). Point read = ball (stance, hind leg in the air) or carpus (front leg in the air).
7. **Front leg in the air with the carpus close to the shoulder: the IK turns the elbow forward.** Target = the elbow mirrored across the shoulder–carpus line; grid search for the pole.
8. **A leg locked straight = tension** (reject it). Turn the ball roll (carpus forward) until the elbow is ≤ 155° (dog; yours: "How straight a leg may get") and the carpus ≥ 150°, and return the ball with Newton; measure both in every stance. Reach = hip/shoulder → hock/carpus ÷ sum of the bones, with the rig's reach limit off; trigger at 98.5%, only on a paw behind the shoulder/hip: in stance, roll up to 45° if it shortens (a front leg stretched forward at contact is natural); in the air, rotate the scapula up to 20°.
9. **Body:** height and pitch together (2×2 Newton) from the top of the mask at the middle and at the croup; head by secant on the bend, from the muzzle. With body and pelvis separate, each top drives one.

Check that the feet land close to the target in all 8 poses (a few mm). Review: a sheet "video + rig outline | rig" per key pose, and video side by side (normal and at half speed); sway in orthographic cameras from the top, front and back, with the line of the body axis.

## Walk polish without jerks

The more recent general rule is in `method/polish.md` (there, keys on every frame are replaced by tertiary keys only in stance). Additions (numbers: `<program>/quadrupeds.md`; Evidence: cases.md, DOG-A):

- **Curves at the exact times of the poses** (1 + k·T/8): rounding to whole frames gives uneven spacing (for example 4-4-3-4 on one side and 4-3-4-4 on the other), and the side with the longer gap locked the leg. Keys on whole frames carrying the curve's value and handle.
- Stance: one speed for all four paws (least squares), straight paw.
- **Lift-off with the toes pinned:** between the last stance pose and the first swing pose, the tip moves with the stance and the paw rotates around it, with the ball roll going to zero; finish with the bend still rising, or the carpus/hock stops. With a toe control, the MCP does the push ("Toes in stance and swing: MCP and PIP").
- Swing: the curve is pinned to the lift-off derivative and to the stance speed at touch-down; the front paw lands at 0.2× (leg at the limit).
- Body, tail, scapula, neck: periodic C2 through the 8 poses; scapula per frame where the front leg passes 98.5% (sliding maximum + 1-2-3-2-1 average).
- Measure every 1/4 frame, with a graph: toe and ball below rest, reach, bend, velocity and acceleration.

## Run (gallop) from generative video

Method used once and not yet reviewed: to be proven. Evidence: cases.md, DOG-A.

- Period: find the minima of the frame difference; several strides give the period. On the rig, round to whole frames and place key poses evenly.
- Asymmetric gallop (rotary: LH, RH, RF, LF): do not mirror k with k+N/2. Near = lighter paw, large thigh.
- Back and muzzle from the mask (top at a fixed x), outside the tail column. Body: only the height of the chest and of the pelvis (with the body control too, the system is almost singular and the solver runs off to meters).
- Reach (dog; "How straight a leg may get"): extension (root → carpus/hock) limited to about 0.93–0.94 in the blocking; scapula with the leg (0.35 × angle, ±12°).
- Treadmill: a free fit may ask for a ground speed that puts the hind leg at 100% reach; use the one that fits, and lower the pelvis at the hind-leg landings.
- Breakdowns in the swing: every 1/4 frame, the worst frame per leg (extension > 0.945 or toe > 0.5 mm below rest) gets a breakdown on the paw; do not test at the keys (it locks there). Note that Python's `round(13.5)` = 14 at the half frame.
- High, curled tail: bend of tail1..tail7 from the video's center line, with a smoothness penalty. Motion: each joint bends by the difference in pelvis height between t−(k−1)d and t−kd (d = 1 frame), normalized to ±6°, and the delay accumulates down to the tip.
- **Front-leg pole constant over the cycle:** a pole per key turns the IK plane during the swing (the elbow jumps sideways in a fraction of a frame and the mesh twists like a candy wrapper). Use a single pole with the elbow behind in every frame, measuring the elbow's side every 1/4 frame.

## Tail animated in FK

- Default: **FK, not the curve**, because it gives more fluid motion. The choice still goes through `method/blocking.md` ("IK or FK") for each animation; a tail that touches, curls or holds something may need another mode, stated in the proposal. Evidence: cases.md, DOG-B.
- **From video to FK (jump):** 6–8 points on the center line in a close-up with a grid (3 lose the S and the hook); a Catmull-Rom scaled to the rig's tail from the base in the pose; one bend rotation per joint (twist and side at zero); a tip outside the frame by the length from the other poses. Check by the outline, croup against croup. Still = FK at zero. Fitting through the curve instead of FK can swing the base sideways and stretch the skin much more. Evidence: cases.md, DOG-B.
- **Tail in the jump:** overlap, not a rudder (it barely changes trajectory or pitch: Border Collies, Rottier et al., bioRxiv 2022, preprint not peer-reviewed). Sickle upright in the crouch and push; falls back on the way up; straight in the extended phase, tip up; vertical when the front paws touch, curling forward in the braking. A 3-control curve cannot make a wave or an S.
- **From curve to FK:** read each joint's local value and write it into the FK, on the tail only (error of about 2 mm or less). **Axes:** measure which rotation bends toward the belly, which goes sideways, which twists.
- **Side sway** (one wave per stride): side += A_k · sin(2π(f − f0 − k·delay)/period), A from 1.5° at the base to 3° from the middle to the tip, delay 0.6 frame per segment (tip about 4 frames later). In the transverse gallop, the tip goes right in the left hind stance and left in the front stances and in the gathered phase (counterweight). A side-view video does not show the side motion: it comes from physics.
- **The tip's circle is the one SEEN FROM ABOVE.** If asked for a more circular tail motion in the run, check it from the top view. Bend as a cosine plus side as a sine rotates around the tail and, seen from above, becomes a diagonal (upright ↔ lying already moves the tip far forward and back). Correct: tip relative to the base, from above, without sway; center and radius from the forward-back motion (forward at the upright key); angle proportional to time (360° over the period; keys every 2 or 3 frames: 33° or 49°); side = −R·sin θ, forward-back = c + R·cos θ; side and bend together in the FK, weight 1.5 → 3 toward the tip, 2D Newton. Distribute the points evenly on the circle. Evidence: cases.md, DOG-B.
- **Curve only for the shape:** the 6 video points on the curve with the base still (a free base stretches the skin a lot), then FK.

## Toes in stance and swing: MCP and PIP

Without keys on the toes, during the push the paw rotates around the contact and the claw sinks into the ground. Evidence: cases.md, DOG-B. With no marks in the video, use anatomy:

- **Directions:** from the dorsal angle of the metacarpus (carpus/hock → toe joint) to the toes (joint → tip).
- **Stance:** toes flat; a secant on the MCP brings the tip to rest height, with the IK solved at each step so the contact stays on the target; it only acts in the push. Expect MCP dorsiflexion of up to about −34° front, −42° hind.
- **Swing:** MCP = (value at lift-off) · smoothstep(1 − s/0.45) + FLEXION · sin(π·min(1, s/0.85))^1.5, s = fraction of the swing, FLEXION 30° front and 25° hind (positive = palmar); above 20°, 30% of the excess goes to the PIP; neutral at 85%; tip below the floor: the same secant. Releasing the dorsiflexion within 30% with a plain sine gave a snap (about 21°/frame at 30 fps); 45% and sine^1.5 gave about 12–15°/frame (a natural recoil).
- Check every 1/4 frame: tip below rest (≤ 0.004·H, scale card; 2.2 mm on the dog) and MCP velocity. The MCP carries the paw's stance tertiary keys (`method/polish.md`).

## Segment above the toes: ball roll and angle from the 3/4 video

Paws that look "half-curled" usually mean the inverted-foot control of the metacarpus exists but was not used. Evidence: cases.md, DOG-B.

- **The error:** paw in the air, ball roll and MCP at zero on every key. When planted, the metacarpus stays at rest and the carpus bends with the leg leaning; in the air, flexion during a kick closes the toes like a fist (in the video, the paw hangs in line with the forearm).
- **3/4:** spread legs cannot be rectified by the horizontal (÷ sin ψ): project the rig's segment into a similar 3/4 camera and match the screen angle. Marks: carpus/hock, toe joint (where the fur meets the toes), tip. The tail, in the middle plane, accepts the ÷ sin ψ.
- **Reach:** rotating the metacarpus on the ground raises the carpus/hock; with knee/elbow above the animal's **fix** value (dog: 160°) or the paw leaving the ground, take the largest rotation that fits (binary search).

## Paw without a Z

A closed angle is suspect, and this one is checked by script (`method/blocking.md`, E5.10): a front paw never makes a Z; a real dog's or fox's paw has no such bend (the fox reference shows none in 124 frames with high-certainty marks). Forearm → metacarpus → toes (from the side: 0 = lying forward, 90 = down) always bends in the same direction, each segment equal to or flatter than the one above. Evidence: cases.md, DOG-B.

- Metacarpus ≥ 10° flatter than the forearm (ground: ball roll; air: paw in the air), elbow up to the **fix** value (dog: 160°). Toes in the air 5° flatter than the metacarpus, through the MCP; on the ground, flat.
- Checked by script at every key in the blocking and every 1/4 frame from the polish on (`scripts/common/paw_chain.py`, `method/blocking.md`, E5.10): a Z fails, and it never goes to later. Interpolation creates a Z between clean keys: fix it with keys on the paw's three controls. Evidence: cases.md, FOX.

## Body sway in the walk

- A parametric walk that only rolls the pelvis and the chest has no yaw, and the spine stays straight seen from above. Check from the front and from above. Evidence: cases.md, DOG-B.
- **Reference:** Schaub et al. 2021 (Front. Vet. Sci. 8:709966, German Shepherd, cineradiography, walk). Pelvis: roll 12.1° total, switching at 29% and 87% of the left hind cycle; yaw 10.9°, switching at 43% and 96%; pitch 7.8°, maximum anteversion at the touch-down of each hind leg.
- **Starting values (dog, lateral-sequence walk):** they transfer to another animal with the same gait at the same Froude number; with another gait (a pace) or no literature, measure them from a top or front reference, or use them marked ESTIMATED and tell the user (`method/scale-and-structure.md`, section 3). Roll about ±6° on the pelvis, ±4° on the chest; yaw = GAIN · (L advance − R advance)/2 (as in the run), **gain calibrated by the measured amplitude** (the gain does not map 1:1 to degrees); pitch ±3.2° · cos(2·2π·(phase − R hind touch-down)); head sideways = −0.8 · chest yaw. Spine about ±4° from above, paws pinned; check the trunk skin stretch. Evidence: cases.md, DOG-B.
- **Yaw from the control's matrix**, not from the line of the shoulders (the scapula slides: the line rotates even when the chest does not).
- **Earlier findings** (the values above win where they differ): pelvis and chest in the same phase looked wrong. The research-based version: axial pitch of the pelvis larger than the rotation, chest almost still and delayed (a lateral wave along the spine, once per step), front-leg reach through the scapula, spine twice per step vertically, tail base in counter-phase with the spine, tail vertical on the 2nd harmonic of the croup height (PubMed 17669652; LMU edoc 15120; tail EMG, PubMed 8411184). Without a separate pelvis: rotate the body and undo half of it in each lumbar joint. After the sway, redo the reach. Evidence: cases.md, DOG-A.

## Run and walk: what makes it work

A checklist of the points that made the run and then the walk work. Evidence: cases.md, DOG-B.

**Before animating:** one step at a time, shown (blocking in constant, `method/blocking.md`, E1; then the curve in a new animation; dense keys only in the cases from `method/polish.md`; close: E7). Set the fps first: the cycle in whole frames.
- **Rhythm from physics, not from the generative video.** A generator may put the run in slow motion. **Only for the change from trot to gallop**, the point the study describes: Heglund, Taylor & McMahon 1974, about 269·M^−0.14 strides/min, about 2.9 Hz for 20–25 kg (coefficient not checked in the original paper). A gallop stays near it; a walk is far slower (the approved dog walk has 0.69 Hz) and a slow trot is slower too: never judge them by this number. Walk and trot: the stride time measured on a video of the real animal, or the Froude number, v²/(g·hip height), with v = stride length × frequency: a walk stays below ~0.5, a trot or pace above it, up to ~2–3, where the gallop starts (Alexander & Jayes 1983; limits are approximate and a slow trot can go below). Real speed is the default; slow motion only when the user asks for it (`method/blocking-special-cases.md`, "Physics of the reference", which also says how to retime).

**From video to rig (different proportions)**
- By **segment angle and relative distance**, never by pixel: back as the difference from the still frame; legs from the shoulder/hip with the leg's scale; height from the stance paws and the withers/croup (a body set too low was the complaint about an earlier run).
- No reach: the scapula slides along the IK root up to 0.09·H (scale card; 5 cm on the dog); stance leg and leg in the air up to the **work** value (dog: 97%; in the air, above the floor); a push at the tip that does not fit: lift off half a frame earlier.
- **Crossed legs: L/R by continuity with the neighbors** (otherwise the hind legs can come out swapped on a key).
- Each pose: goniometry (Jaegger et al. 2002), locked leg (above **fail**; dog: 168°), paw in the air below the floor, stretch by region. Hock in gallop stance ≥ about 85° (Williams et al. 2009); below that, ask the user; suggested default: a compromise.

**Paws:** stance with the carpus/hock from the video, toes flat, contact pinned (paw in translation and rotation + MCP); in the air, the run from the video, the walk from anatomy. A straight treadmill at the ground speed; slip ≤ 0.0045·H in the walk (scale card; 2.5 mm on the dog), measured every 1/4 frame.

**Body, head, ear**
- Run: pelvis roll = 9 · (L hind load − R hind load), load = sine during stance; yaw = 10 · (L hind advance − R hind advance)/2; chest × 7/8; clavicle: forward += 3.5 cm · advance, height += 2 cm · load.
- Short neck: rotate neck and head (translating the head only lowers the eye).
- Ears in the run: grid search on ear1, 60% on ear2/ear3, up to 70°, without turning inside out or becoming a wing; from drooped at the first key to the maximum, finishing the fall (100%) only at the last key (a per-key compromise was rejected).

**Save:** keep the previous version; the mesh must match the test bench (0.0 mm); a new scene version at each step.

**Jump for a game vs. cinematic**
- Ask where it goes. Game: short anticipation, in place, size not fixed (controllable, depending on the game speed); clips with the root at the origin: take-off (about 7 frames, ~0.2 s), air, landing, soft landing; the code does the physics.
- **Removing the displacement is exact:** root without rotation, local = world − root on the children (body, targets, poles; 0 mm). Root: take-off = origin; air = (side 0, height g·t·(T−t)/2, advance vz·t); landing = touch-down. The linear part is what remains, and it works for any height and distance: the code plays frame 1 + (N−1)·s, s = fraction of the flight.
- Bake every frame for the engine: with few keys the curve drifted far from the pose. Evidence: cases.md, DOG-B.
- A preview that simulates the code (other heights and speeds): paws below the floor and slipping, in world space. Rearing on a compressed take-off scraped the front toes: leave about 0.027·H of clearance (scale card; 1.5 cm on the dog).

**Jump**
- Marks: back from the top of the silhouette on a plain-background mask, muzzle = leftmost point; the rest in close-up with a grid, checked by overlay (on a large image the head was off by tens of pixels); withers by the length of the back along the outline from the croup (with the neck stretched, "by eye" lands on the neck).
- Shoulder at landing: going by the withers is far off (the scapula rotates); mark the point of the shoulder and move the chest until the stance front leg has the video's shoulder → carpus fraction.
- Hind leg in the air by thigh and shin angle (knee marked): going by the hock, a short femur closes the knee and the leg looks less stretched than in the reference.
- Advance on the root translation; stance pinned until lift-off; the front paw lands where the ballistics take it. Flight about 0.45 s (Miró et al. 2020), take-off at 45°, air key poses at the video's fraction of the flight.
- Neck limited (±40° per control): without a limit the head went to extreme angles.
- **Landing: the body only goes down from touch-down to the bottom of the absorption** (a stretched front leg from the video can raise the trunk while it should be falling). Middle key at about 64% between touch-down and bottom (2 of 5 frames), front legs bending. The flow of the fall matters more than the shape of the leg.
- **Paws pinned until the final still pose**, in world space on every stance key (the pivot of the phase: `method/paw-test.md`); final still = rest with each paw where it landed, or they slide several cm.
- **Weight lost from a brush stroke:** look for weight on joints far from the point (more than about 0.45·H, scale card; 25 cm on a medium dog) and fix it in a step after the painting (remove the joint from the region, renormalize). Clue: only one side stretches, and zeroing the paw does not fix it. Evidence: cases.md, DOG-B.
- **Skin bound to `root`** (for example genitals/perineum) becomes a spike to the floor when the body rises: check it before the jump. Fix: after the last capture and the painting, without touching them, move the `root` weight to the `pelvis`, on low and hi. Evidence: cases.md, DOG-B.

**Paint weights in an animation pose:** in the pose where the skin fails, not only at rest.

**Action from 3/4 video**
- Orthographic camera (azimuth, elevation, px/m, center) fitted on the still frame by the rig at rest (paws, muzzle, eye, withers, croup); the lines of the paws on the ground give azimuth and elevation.
- **Virtual side view:** each mark goes back to the profile in its own side plane (middle = 0; leg and eye on the joint's side); with low elevation, depth comes out of u and height is off by a few cm. Then the jump/run method. Sideways motion: `method/blocking-special-cases.md`, "Oblique view".
- **Height from the croup**, not from the withers/croup average (with a longer trunk, the reach correction pulled the pelvis far down): croup = rest + the video's displacement, the front adjusts. The hock is not a target (the pinned paw fixes it).
- Head and tail on the raw frame (ruler every 50 px): on a zoomed grid the muzzle was off by over 100 px.
- Deep bow: high armpit stretch with the forearm on the ground; it is a weights issue, warn before.
- **A pole parented to the root flips the leg in a low pose** (the pole ends up above the chest and the leg plane turns 180°: twist, breakage): a pole per key, behind and below the midpoint of shoulder → carpus, in the leg plane, with the rest-pose opening; check the shoulder bend and the elbow height. Pole space switching: `method/ik-fk-controls.md`. Evidence: cases.md, DOG-B. Today the default is the automatic + manual pole, which moves with the body and is not tied to the root (`method/ik-fk-controls.md`, "Pole and reach"); this case holds for older rigs.
- Elbow on the ground with a leg shorter than the video's: raise the scapula (up to 5 cm) before removing pitch, which only gives what is missing; bringing the paws back makes it worse.
