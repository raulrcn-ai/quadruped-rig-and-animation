# Non-humanoid creatures (tentacles, tails)

Built from an octopus rig (8 arms: skeleton, curve per limb, FK with the curve, contact) and a dog tail with a curve/FK switch, refined after review. Evidence: cases.md, OCT, DOG-A. For a new limb, start from the tail.

→ How to: `<program>/creatures.md`, in the section with the same title.

A humanoid auto-rig on a creature only gets you as far as a walk cycle: build your own skeleton and animate by script.

## Skeleton

- A long chain per limb, each segment a little shorter than the previous one (for example 7% shorter): the tip thins and needs resolution to curl. Evidence: cases.md, OCT.
- Positions in a table, from the mesh analysis (`method/anatomy-and-joints.md`: center between the two skins, overlapping parts). Bone axis toward the child, third axis ventral, positive bend curls downward (`method/orientation.md`).
- One group per limb (`arm_L1`…`arm_R4`).

## Curve per limb

One curve per limb, controls along it. With 7 controls it cannot curl the tips of an octopus arm: use FK for that. Evidence: cases.md, OCT.

## FK together with the curve

- **Additive FK** (simpler): each joint's FK rotation adds to the curve, reconnecting the chain from parent to child; FK at zero = identical rig.
- **Exclusive curve/FK switch** (like the IK/FK switch), per limb: an FK chain with translation and rotation; final joint = blend of the curve's local and the FK's; a mode slider (0 = curve, 1 = FK); targets on the final joints (curve → FK) and for the curve controls, by least squares to the FK joints (FK → curve); a toggle that switches while matching the pose and records the key; color by mode, controls of the inactive mode hidden.

Curve → FK comes out exact if the FK has translation; FK → curve is approximate and depends on the number of controls.

## Contact of a limb with a surface

Arms on a sphere of radius R: curvature `w/ρ`, ρ = R + ventral thickness. The thickness measured at rest overestimates: calibrate in a closed loop, with a smooth correction along the limb (joint by joint it oscillates). Evidence: cases.md, OCT.

## Tail: curve with curve/FK switch

Evidence for this section: cases.md, DOG-A.

- The curve stores each joint's offset: the rest pose is exact. The tail leaves the general FK promotion (the switch creates its own FK); the root and tip of the curve also get targets, in the relation of the evaluated rest pose.
- **4 controls cannot follow the S of a dog's tail** (with a linear FK → curve, 4 controls leave about twice the error of 7).
- **A linear fit is not enough:** with 7 controls the optimum is sub-millimeter, but far from the linear estimate; a fixed Jacobian from the rest pose diverges on a strong curve. For the FK → curve switch, use Levenberg-Marquardt on the evaluated rig without the meshes (they would deform), starting from the targets; when recording, the key already comes out refined. Test with a real click: curve → FK should be exact, FK → curve within a couple of mm across sway, raise, strong S, 3-axis curl, between the legs; each mode must ignore the other (0 mm).
- **7 controls are too many for the animator**, and the tail stretched when pulling the tip. Default: a curve of order 3 with 3 controls (base, middle, tip), no stretch; the middle follows the average **position** between base and tip, with the base's rotation and scale, and the rest pose rebuilt from the evaluated rig. **Do not follow the blend of the rotations:** it can flip 180° with a tiny pelvis roll and make the middle jump; test the roll in both directions. Fixed length (loses ≤ 0.5%), pulling the tip drags the tail (the middle joints move a good fraction of the tip's motion); beyond reach the tip comes loose from the end, as in an IK spline. In the polish: base fixed, middle and tip free.
- FK → curve error by number of controls (real click): 3 controls are worst, 4 better, 7 best (≤ 1.5 mm). A quadratic curve cannot make an S or curl strongly. Curve → FK stays exact.
- **Loose curve root** (tail and every limb that leaves the body): with the first joint at rest and the second on the curve, a raised tail leaves the first tail joint still, the first segment bent to another side and the base flattened and twisted. Fix: the root aims at the curve. Result: a round base, rest pose and switch identical.
