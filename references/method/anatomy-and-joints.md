# Model anatomy and joint placement from the mesh

Built on a humanoid test rig with fingers, an octopus, two dogs and a small rodent, in Houdini 21.0.729, Houdini 22.0.466 and Blender 5.2.2. Evidence: cases.md, HUM, OCT, DOG-B, ROD-H, ROD-B. Tools: `<program>/anatomy-and-joints.md`.

## 0. Check the model's anatomy against the real animal (before any joint)

**Default for every character, rig and animation project**, in any program. Before the first joint, before approving a generated model, and on every concept image as it comes out (`method/generated-model.md` §0), compare it with the real animal or creature. A structural divergence is a **critical warning, given right away**, in the same message: the user decides whether to regenerate (a rig on wrong anatomy is rework).

Check, in this order:
1. **Species** from what the model shows, then look up its data. Example: ear tufts point to a red squirrel (*Sciurus vulgaris*).
2. **Digits per hand and per foot:** count loose claws or nails (islands by connectivity in each piece) and check the sole, in close-up. A real squirrel has 4 fingers and a reduced thumb (a stub with a flat nail) on the hand, 5 toes on the foot; a generated model may come with 4 on the foot and no thumb. Evidence: cases.md, ROD-H.
3. **Segments and stance:** bones per limb, clavicle, stance (plantigrade, digitigrade, unguligrade), heel in place.
4. **Proportions**, separating stylization from error. Red squirrel: head-body 19–25 cm, tail 14–20.5 cm (vertebrae only), hind foot 57–61 mm, ear 30–35 mm.
5. **Parts the rig uses:** eyes, teeth, tongue, inner mouth, parts that need a gap.

Deliver the table "model × real animal × critical?", with sources. A wrong digit, segment or stance is critical; a proportion off by more than ~15% is flagged (the user says whether it is stylization); in a generated model, the head and body ratios already from ~10% (`method/generated-model.md`).

## Support check: is the model standing? (same pass as §0, when the mesh first enters the program)

For every model, generated or received. A tilted model, a short leg and a twisted paw look alike (a paw in the air), and each has another fix; found later, they become a paw that floats in every stance. One check answers the next, so keep the order:

1. **Scale and direction:** real size, facing forward, floor at 0 (`method/generated-model.md`, section 5).
2. **Anatomy (§0):** it says which regions touch the floor in the real animal, **front and hind apart** ("Foot type"). A dog's heel, the dewclaws and, in most animals, the claws do not touch: write that down and never ask it of the model.
3. **Measure on the mesh, at rest:** for each paw by itself, the lowest point of each region that should touch (heel, sole, ball and toe pads; hoof). Plus left/right pairs on the trunk and head (eyes, ear bases, shoulder blades, hips), which show a body that leans. `scripts/common/support_check.py` reads the numbers and names the cause.
4. **Fix the whole model first** (off the floor, leaning, pitched), then **measure again**: a tilted model also twists the reading of each paw.
5. **Then each leg, then each paw.**

| What shows | Cause | Fix |
| --- | --- | --- |
| All paws at the same height, not 0 | model off the floor | move the whole model |
| One side high and the trunk leaning the same way | model leaning sideways | turn the whole model |
| One side high and the trunk upright | legs of that side short, or bent more | fix those legs |
| Front or hind pair high | model pitched, **or** that pair has the wrong length | the proportions of §0 decide: they match the real animal, turn the model; they do not, the legs are wrong |
| One paw off the plane of the others | that leg | fix that leg, not the model |
| The paw touches, but one region stays up (sole on the floor, toes in the air) | paw twisted in the mesh | correct the paw before the rig |

- **Passes when** every region that should touch is within `stance_gap` of the floor (scale card; 0.0045·H, 2.5 mm on a 0.55 m dog, a starting value). Save the table, paw by paw, in `<character>/docs/support_check.json`: the animation compares each stance with it (`method/blocking.md`, E5.6).
- Show the user the cause and the fix before changing the mesh (autonomous mode: turning or moving the whole model is done and recorded; a change to a leg or paw is PROVISIONAL). Low and high resolution change together.
- A region the user accepts in the air is written in the table with its height, so that nobody takes it for an animation error later. Only a region the real animal does not put down in the stance of the actions may be accepted; in autonomous mode the coordinator never accepts a region the animal does put down. Evidence: cases.md, RAC, FOX.
- Evidence: cases.md, RAC (hind soles on the floor and toe pads above it, found only in the review of the animation).

## Foot type: plantigrade, digitigrade, unguligrade

Check the support of each foot on the real animal (§0, item 3); front and hind feet can be of different types. The type decides which joints the foot has, which ones touch the ground, which way each joint is already bent at rest, where the plane per trio becomes unstable, and where the reverse-foot pivots go.

| Type | On the ground | Foot joints (front / hind) | Rest | Plane per trio | Reverse-foot pivots |
| --- | --- | --- | --- | --- | --- |
| **Plantigrade** (rat, bear, primate, human) | whole palm and sole, heel | wrist / ankle → ball (metacarpo- or metatarsophalangeal) → digits | ankle near 90° in human and bear (shin upright, foot flat), but in small plantigrades (raccoon, rat) the shin slants forward with the sole flat: measure it on photos of the species standing (`method/scale-and-structure.md`, section 3); wrist, ankle and ball already bent toward the dorsum (dorsiflexion); digits flat | knee–ankle–ball well defined; nearly straight digits: coplanar | heel at the end of the calcaneus; ball pivot at the MCP/MTP joint, as in the digitigrade, with the pads as the contact that is measured; tip at the longest digit; edges at the sides of the sole |
| **Digitigrade** (dog, cat) | digits and pads; wrist and ankle in the air | carpus / hock → ball (dorsiflexed in stance) → phalanges → claw | carpus nearly straight on the front leg; metacarpus slightly slanted; metatarsus near vertical when the animal stands square (dog breed standards), slanted when the hock bends; ball bent toward the dorsum | elbow–carpus–ball nearly straight: use the leg's axis | "heel" = back of the ball pad (not the hock); ball pivot at the MCP/MTP joint, above the pad, so the paw rolls with the toes pinned (`method/quadrupeds.md`, "Roles and controls"); the pad is the contact, checked by the paw heights; tip at the claws of the middle digits |
| **Unguligrade** (goat, horse, cattle, deer) | tip of the hoof (distal phalanx) | carpus / hock → cannon (metacarpus or metatarsus; III+IV fused in ruminants, III alone in the horse) → fetlock → pastern → coronet → hoof | carpus 173–180°; fetlock bent toward the dorsum (~135° in a goat); pastern, coronet and hoof almost in line (178–179° in a goat) | carpus and digit unstable: digit coplanar in the plane carpus/hock–fetlock–tip, with the fetlock's axis | toe of the hoof, heels, edges = the two claws of a cloven hoof; dewclaws get no joint |

- **The anatomical axis is the chain's.** In every type, the foot joints are hinges with a side-to-side axis, parallel to the rest of the leg's. So the foot follows the chain rule (`method/orientation.md`, "Chain in one direction"): its bend axis points to the same side as the leg's. The type does not change the axis; it changes what each sign does.
- **The direction goes into the table, with its anatomical name:** dorsiflexion (the back of the foot goes toward the shin) and palmar or plantar flexion (the sole goes back and down). For each foot joint, the table "what positive bend does" says which of the two positive does, and the range-of-motion table gives the limits in that convention (`method/limits-and-twist.md`, section 3). The animator reads "+ = plantar" in the table, not in the axis.
- **Rest already bent:** in plantigrade and digitigrade feet, wrist, ankle and ball; in unguligrade feet, the fetlock. Ranges count from the rest measured on the mesh, and the "closed" side of each joint is checked on the real animal (cineradiography, goniometry), not from the mesh angle.
- **Nearly straight trio (above ~170°):** the plane is unstable; use the parent's axis in the chain, projected onto the leg's plane.
- **Pivots:** at the point that touches the ground in each type, except the ball, on the toe-base joint (`method/ik-fk-controls.md`, "Reverse foot and planted paw"); the extremity's IK at the center of that contact ("Visible controls", pivot where the part is grabbed).
- Evidence: cases.md, RAT (plantigrade; an earlier version flipped the paw axes, dropped with the chain rule), DOG-A and DOG-B (digitigrade), GOAT (unguligrade; the plantigrade flip applied to the hoof made the axis alternation worse; the hoof digit at 178–179° left the plane unstable).

## Rule: first what is anatomically correct

**The first option is always the physically and biologically correct one.** Without a reference, look it up first (veterinary anatomy, skeleton, how the joint works); then adjust to the mesh or the test, and say when a joint is estimated.

Typical error: a jaw pivot copied from another rig at the corner of the mouth, then moved forward to fit a test grid of the teeth; on closing, the lips behind the pivot dropped and the sides did not seal. The jaw is a rigid bone that rotates at the temporomandibular joint (TMJ). Evidence: cases.md, DOG-B.

- **Jaw (dog and carnivores):** pivot at the TMJ, between the end of the zygomatic arch and the ear opening; the condyle is low (the line of the tooth tips, extended backward, almost crosses the joint). Tip at the chin, one straight bone, rigid in the skin. Sources: [vin.com](https://vin.com/doc/?id=7259190), [PMC11083096](https://pmc.ncbi.nlm.nih.gov/articles/PMC11083096), [Utah, comparative anatomy](https://collections.lib.utah.edu/details?id=275527).

### Mouth test (required in every rig with a jaw)

Correct only if the mouth **closes with the lips sealing**. A tooth passing through another tooth does not matter; **a tooth showing on the outside does**.
1. Close it with the rig itself, sweeping the angle; look from the **side and the front** (a crop of the muzzle). Rays from outside (front, sides, 3/4 from below): whatever reaches the inner skin is a hole. With the lower lip beyond the upper one the metric misleads: check by the image.
2. Inner skin: normal toward the head→nose axis **and** another wall within 3 cm (the wall alone would also mark the outer skin of the upper lip, which faces the lower one).
3. An upper lip tearing or rising is **weights**, not the pivot (for example, the jaw weight from separating the pieces caught the front of the lip). Rebuild from the **mouth line**: middle of the gap between the lips (side rays by height, front rays by width), jaw below, head above, a 5 mm transition, only on the muzzle; w on the jaw and (1 − w) on the rest (this also stops the neck from pulling the chin). Evidence: cases.md, DOG-B.
   - **Upper lip overlapping the lower one:** splitting by height made the upper edge drop like a curtain. What worked was going **by the skin**: geodesic distance (Dijkstra) to the roof and the floor of the mouth pocket, without crossing it; target d_roof/(d_roof+d_floor), sharpened around 0.5. Roof and floor **by the normal**, never by a plane (with a tilted pocket the plane got many walls wrong). Skin more than 1.5 cm above the gap belongs to the head (otherwise the lower eyelid dropped). Only on the muzzle in front of the joint. Check that eye and nose stay still. Evidence: cases.md, ROD-H.
4. With weight w, the mouth is `P' = (1 − w)P + w(rot(P − pivot) + pivot)`: search for the pivot on a grid without rebuilding the rig. In the case on file a flat search showed few gaps over the whole grid and the TMJ worked. Evidence: cases.md, DOG-B.
5. Record the closed-mouth angle for the animations.

- **Ear that leaves the top of the head and droops:** horizontal slices of scattered points; in each one, the component (5 mm cells) of the outermost point is the flap. Go down until the center jumps by more than 2.5 cm (past the tip, the outermost part is the cheek). The stretch fused into the skull does not show: 1st joint at the root, 1.5 cm under the top skin on a dog; 2nd at the fold; 3rd in the middle of the hanging stretch; the end joint at the tip. "Closest to the previous one" fails where the flap is horizontal. Evidence: cases.md, DOG-B.

## Prepare the mesh for measuring

→ How to: `<program>/anatomy-and-joints.md`, "Scatter points and cast rays".
- Long quads: slicing the vertices leaves holes. Scatter ~400 thousand points by area and slice the points.
- A slice has only skin: the center is the midpoint between the skin on one side and the skin on the other, not the average.
- **Fingers and toes: section by rays**, from an inner point to both sides, center iterated 3 times. Thin slices oscillate wildly; by rays the width is stable and jumps clearly where the digit enters the palm (MCP/MTP). Verified (Blender 5.2.2): small rodent, by script. Evidence: cases.md, ROD-B.

## Landmarks the geometry gives

| Joint | How to find it |
| --- | --- |
| Groin, armpit, neck | Horizontal slices grouped in the ground plane: where the number of islands changes |
| Base of the fingers | Silhouette in the palm plane, row by row; thin finger, section by rays |
| Base of the toes | The widest slice of the forefoot |
| Center line of each toe | Closed edge rings of each tube, without the nail loops (axis up, small radius) |
| Knee | A ring of poles (valence ≠ 4) and dense loops mark the patella: its center, minus ~1 cm |

An automatic remesh (Quad Remesh) barely marks joints: in the case on file, only one valence-3 pole under the thigh helped at the knee. Then deformation decides. Evidence: cases.md, ROD-B.

## What the mesh does not show

Use proportion and say the joint is estimated:
- **Elbow in an A pose with a straight arm:** the largest bend of the center line is the wrist. Look up the animal's indices (brachial = radius/humerus; crural = tibia/femur).
  - Human: humerus ≈ 55% of shoulder→wrist.
  - Gray squirrel: humerus 43.8 mm, radius 43.8, femur 57.9, tibia 62.5 ([Fossilworks](http://fossilworks.org/bridge.pl?a=taxonInfo&taxon_no=51481); origin of the specimens not given): brachial ≈ 1.00 (humerus ≈ 50%), crural ≈ 1.08. [Nemouria](https://repository.si.edu/server/api/core/bitstreams/543cb260-dec2-4197-831d-bb5de2af3641/content) (N = 61) confirms radius ≈ humerus.
  - The 55% applies only to humans; do not use it as a general rule.
  - **Stylized model: the real index is a starting point**, to be tested by deformation. In the case on file, hip or knee from the real crural index made the extended hip worse and was undone; the elbow from the brachial index stayed the same and was kept. Evidence: cases.md, ROD-H.
- **Decide by deformation:** when the skin is cheap to rebuild, try a grid of positions for the estimated joint, rebuild the skin for each, and choose by the measure (`method/deformation.md`, "Where it is needed and how to measure"). Verified (Blender 5.2.2): small rodent, grids of hip and knee positions; the crushed faces dropped sharply in the tucked thigh and the paw in the air. Evidence: cases.md, ROD-B.
- **Middle and distal phalanges:** they thin without a mark. Ratio 1 : 0.63 : 0.45.
- **Shoulder:** the crossing of the fan loops is the armpit, not the joint. Decide by deformation with the arm raised, in the front orthographic view.

Knee and elbow with a slight pre-bend (straight, the IK does not know which way to bend), **in the plane of the anatomical flexion**, with the middle joint on the line between the ends on the other axis. Even a few mm off that line can tilt the arm plane a lot. Evidence: cases.md, ROD-H.

## Check

- **Clearance to the skin, always:** distance from each joint to the skin in 6 directions (a ray in a narrow cone). Below 0.018·H in a limb is suspicious (scale card; ~1 cm on the 0.55 m dog); "no skin" in a direction = open or inner surface. It catches what the perpendicular cut left behind: an elbow very close to the back skin, a pelvis over the perineum, a hip on the back skin of the thigh. Evidence: cases.md, DOG-B.
- **An escaping ray** = joint outside the skin (for example, a finger base above the hand, because the finger line, built from the points closest to each claw, picked up thumb points). Where the skin crosses itself (thumb base of a generated mesh), rays and the nearest normal fail: look at the face the ray hits (normal pointing outward = joint on the outside). Evidence: cases.md, ROD-H.
  - **First, normals pointing outward.** If they point inward, every joint comes out "outside the skin". Test: a ray from inside the body hits a face whose normal points along the ray. Verified (Blender 5.2.2): mesh brought from Houdini by arrays (`blender/anatomy-and-joints.md`, "Bring the mesh from another program"). Evidence: cases.md, ROD-B.
- **Center in the section, with a limit:** finger and toe bases (MCP, MTP) only within the thickness of the plate (palm normal; vertical on the foot): in the palm plane, the bases merged in the middle of the hand. Phalanges in the tube, up to 3 mm. Concave part (ear with a shell): the center of the points falls in the hollow, 1 mm from the skin; use the point of greatest clearance in the slice, only on that piece (without this, the ear root sank into the skull). Evidence: cases.md, ROD-H.
- **Quadruped elbow:** the olecranon (back point) is not the joint. Put it on the forearm axis (centers of the horizontal slices, extended), about 0.05·H in front of the olecranon (2.5–3 cm on a 0.55 m dog; scale card).
- **Pelvis:** rigid, hips symmetric even with asymmetric thighs; in the cut of the middle plane, the pelvis about 0.07·H inward from the end of the trunk (perineum; ~4 cm on the 0.55 m dog).
- **A perpendicular cut near the trunk picks up the trunk:** at the elbow and hip, a ray long enough to reach the trunk measures a width far too large and pulls the center inward. There, take the width from the horizontal slice just below. Evidence: cases.md, DOG-B.
- **Drooping ear fused into the cheek:** the perpendicular cut does not find the flap; horizontal slices with components by proximity in the ground plane separate it (center of the component = middle of the thickness). Evidence: cases.md, DOG-B.

**To show** (→ How to: `<program>/anatomy-and-joints.md`, "Skeleton image"): close-up in orthographic, front **and** side, joints as spheres, a ruler; mesh dark and translucent (light wireframe on white is unreadable; opaque hides the joints). Read the topology before shape metrics (poles and dense loops mark joints). Stretch measures how much the skin stretches, not where it bends: the pose image decides.

Mistakes already made: knee from the bend of the center line, far too low; shoulder from a sphere fitted to the deltoid, too low and too far out. The user's hand marks were right. Evidence: cases.md, HUM.

## Overlapping parts

A limb under another part (for example, an octopus's back arms under the mantle): the "top" of the slice belongs to the other part, and the joints come out high. Check from the side. Evidence: cases.md, OCT.

## Leaf joints

Before the skin, list the leaves and delete those from old versions. Whether they go in: `method/deformation.md`, "Tips in the capture".

## Joint table

Positions in an editable table (`name | parent | position`), R mirrored from L, for the user to correct by hand. At each read, check the count: a lost line raises no error. → How to: `<program>/anatomy-and-joints.md`, "Joint table".
