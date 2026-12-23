# Joint orientation

Convention measured on SideFX's Electra (Houdini 21.0.729 and 22.0.466), then applied to dog, rodent and rat rigs; in Blender, measured on a dog rig (5.2.2). Evidence: cases.md, DOG-A, ROD-H, RAT. Axes by **role**; letter and tool: `<program>/orientation.md`.

## Convention

| Role | What it is |
| --- | --- |
| **Bone axis** | points to the child joint |
| **Bend axis** | normal of the limb's plane, the same along the whole chain (thigh and shin, arm and forearm, phalanges); on the spine, lateral |
| **Third axis** | bend × bone (right hand) |

- Humanoid: positive bend flexes elbow, knee and fingers, the same on both sides.
- On the leg there is a single axis: positive bend takes the thigh backward (hip extension) **and** closes the knee; on the arm, it takes both forward. The sign of flexion changes from joint to joint: give the animator the table "what positive bend does on each joint".
- Electra is stylized (thigh/shin 0.71): its orientation applies, not its proportions.

## Chain in one direction (comes before everything)

In a chain in sequence (leg, spine, neck, tail, tentacle, snake), the bend axis and the third axis of every joint point to the same side of the world as the parent's: select the whole chain, rotate it together, and everything turns the same way. No exceptions inside a chain; the L/R mirror comes after. So the sign is **not** chosen by anatomy at each joint ("positive bend = flexion"): what positive bend does at each joint goes into the table "what positive bend does".

- The plane per trio puts the bend on each trio's normal, and the normal flips sign where the chain changes direction (scapula, shoulder, elbow, carpus; knee, hock). After orienting, rotate 180° around the bone axis every joint that ended up on the opposite side of the chain. Mechanics: `<program>/orientation.md`, "Apply".
- **Trunk and tail are one chain:** the tail's bend points to the same side of the world as the spine's, in every body. The bones run opposite ways from the pelvis (the spine forward, the tail backward), so the same positive bend lowers the nose and raises the tail: one turn, like a seesaw. Positive does **not** mean "toward the belly" on both. The third axis of the tail comes out opposite to the pelvis's because the bone axis turned back: not an error.
- **Quadruped legs:** all four take the trunk's side too (bend toward the character's left on front and hind, L and R). Positive swings the whole leg backward. Humanoid: each arm and each leg is a chain of its own, with the direction of "Convention".
- Rigs already built keep their axes: changing them breaks recorded keys. This holds from the next skeleton on.
- Audit: dot(bend, parent's bend) > 0 along each chain, with the tail's first joint against the pelvis and the scapula and hip against the trunk on a quadruped; dot(third, parent's third) > 0 where the bone keeps the same direction.
- Evidence: cases.md, GOAT (the plane per trio made the bend alternate along the leg; rotating the chain together sent one joint one way and the next the other way, which in a tail, snake or tentacle is a serious problem for hand animation).

## Behavior mirror

The same bend on both sides gives the mirrored pose; twist and third axis may need the same sign or the opposite one, depending on the program. **Measure it on the rig** (R with the signs from `<program>/orientation.md`, "Mirror"; positions mirrored to ~0.001 mm) and record the signs in the ROM table (`method/limits-and-twist.md`, section 3). This is Maya's `mirrorBehavior` ([mirrorJoint](https://help.autodesk.com/cloudhelp/2016/ENU/Maya-Tech-Docs/Commands/mirrorJoint.html)).

## Apply and audit

→ How to: `<program>/orientation.md`, "Apply". Always audit, per chain: the bone aims at the child; bend on the plane's normal (≥ 0.999); chain axes in one direction ("Chain in one direction"); L/R mirror; direction of positive bend (rotate 20°).

### Plane per trio

Trios `scapula shoulder elbow`, `shoulder elbow carpus`, `carpus ball toe`; `hip knee hock`, `hock ball toe`. With one plane for the whole leg, the knee bend came out a few degrees off (0.990): the IK cannot reproduce the FK pose with the knee rotated, and the switch's FK→IK came out 1–2 mm and 2–3° twisted at the hip/shoulder. Per trio, 1.000. A joint in two trios: the lower one wins. Evidence: cases.md, DOG-A.

### Joint with several children

Pelvis, chest, head, wrist: say which child it aims at; the default picks another one without warning (the pelvis aimed at the tail; a wrist aimed at the thumb, far off). A joint alone in an operation becomes a tip and copies its parent (the wrist came out identical to the elbow). Evidence: cases.md, ROD-H.

Constant lateral bend (hanging tail, almost parallel to "down"): the world lateral axis projected onto the bone's plane, not `aim × ventral`, which degenerates. Evidence: cases.md, DOG-A.

## Cases that do not follow the general rule

- **Coplanar digits:** plane through the base and the tip, middle joints projected onto it; otherwise the finger twists as it closes.
- **Thumb:** a bend on the palm normal opens outward. Bend = aim × flexion, pointing in front of the base of the little finger.
- **Toes:** coplanar, flexing toward the sole. **Spine:** bend = aim × front, lateral.
- **Clavicle:** a chosen sign, with no anatomical rule; tell the user. Electra: positive bend takes the shoulder backward. Scapula of an animal that also stands up, with the pivot on the back and aiming at the shoulder: on that rig positive bend = protraction, positive third axis opens outward. On a quadruped's leg the chain rule holds and positive bend = retraction. Evidence: cases.md, ROD-H.
- **Root and cog** on the world axes, as on Electra. A root with the bone pointing up makes rotation land on another channel and confuses the animator; switching it to world axes kept the poses identical. Rotate in world space on the outside, tilt on the inside. Evidence: cases.md, ROD-H.
- **Wrist and fingers:** the wrist's third axis on the palm normal (from the faces, `method/limits-and-twist.md`, section 3), fingers in the same plane, bending toward the palm. Common errors: a wrist that copies the elbow, and fingers that bend downward in world space; both come out many degrees off. Evidence: cases.md, ROD-H.
- **Foot (plantigrade, digitigrade, unguligrade):** the chain's axis ("Chain in one direction"); what changes by type (joints, rest already bent, unstable trio, what each sign does in the table, pivots) is in `method/anatomy-and-joints.md`, "Foot type".
- **Ear:** default, by the mesh flow. Bone along it; third axis = average of the normals of the flap's outer face within a 1.5 cm radius (only those facing away from the head), orthogonalized; positive bend lifts on both sides. Quadruped: `method/quadrupeds.md`.
- **Tentacle:** ventral third axis (suckers): positive bend curls downward; head and mantle, dorsal.
- Arm above ~100°: the shoulder bend takes the arm backward.

## Sources

SideFX: Orient Joints; Working with skeletons. Maya rigging wiki: Joint Placement. Cave Academy: shoulders/arms. `ill/CoplanarJointOrient`. Rigify (bend on X in Blender).
