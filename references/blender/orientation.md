# Blender: bone orientation (roll) and mirror

Rules and cases: `method/orientation.md`. Translation verified in Blender 5.2.2 LTS on a quadruped skeleton (cases.md, DOG-A). Write an orientation script and an orientation test per character, following "Apply" and "Check".

## Axis letters

In Blender the bone axis is always **local +Y, from head to tail**: the aim at the child comes built in and is not chosen. What you choose is the **roll**, which decides where X and Z go.

| Role | Blender | (Houdini, for comparison) |
| --- | --- | --- |
| Bone axis | **Y** (fixed) | X |
| Bend axis | **X** | Z |
| Third axis | **Z = X × Y** | Y |

- Bend axis in X is the Rigify convention: rig and third-party tools talk to each other.
- Humanoid: +X flexes elbow, knee and fingers.
- The shared pose checker (`scripts/common/check_pose.py`) expects the Houdini letters: pass the matrices through the adapter `scripts/blender/checker_matrices.py` (verified: `blender/INDEX.md`, "Pose checker").

## Apply

`EditBone.align_roll(v)` turns the roll until the **local Z** points as close as possible to `v`. Per bone:

```python
import bpy
from mathutils import Vector
# in Edit Mode of the armature
def set_bend_axis(eb, bend):            # bend = normal of the limb plane, in armature space
    y = (eb.tail - eb.head).normalized()
    x = (bend - bend.dot(y) * y).normalized()
    eb.align_roll(x.cross(y))           # Z = X × Y
```

- Limb plane by trio (`method/orientation.md`, "Plane per trio"): shoulder–elbow–wrist, hip–knee–ankle.
- Check afterwards: `eb.x_axis` must match `bend` (dot product > 0.999) and the same X rotation value must bend both sides into flexion.
- Verified (Blender 5.2.2): `align_roll` left X aligned on every bone of the skeleton (worst dot product 1.000000).
- `Recalculate Roll` (Ctrl+N) only aligns to a global axis or to the cursor; it does not replace the script above.
- **Foot (any type):** do not turn the roll; "Chain in one direction" (below) and `method/anatomy-and-joints.md`, "Foot type" apply.

## Chain in one direction

Rule: `method/orientation.md`, "Chain in one direction". To be proven in Blender. Starting point: on a bone whose bend axis ended up opposite to its parent's, roll + 180°; audit dot(bend axis, parent's) > 0 along the chain. Turning the roll of a leg 180° also changes the IK's pole angle by 180°: measure it again (`blender/ik-fk-controls.md`, "Pole angle").

## Mirror

- Names with the suffix `.L` / `.R`. Build the L side and use **Armature → Symmetrize**, or generate R by script with `X_R = −M·X_L` (M mirrors x).
- **Blender's mirror is not Houdini's.** Verified (Blender 5.2.2): Symmetrize produces exactly `X_R = −M·X_L` (dot product 1.000000 on every R bone). With that, L with (rx, ry, rz) and R with **(rx, −ry, −rz)** give mirrored positions to 0.0001 mm (forearm, arm, scapula, paw, thigh, shin, metatarsus, ear). With the same values on all three axes, the error goes to tens or hundreds of mm, proof that the test discriminates. Evidence: cases.md, DOG-A.
- In practice: bend (X) with the same value on both sides; twist (Y) and Z with the sign flipped. That is what "Paste Flipped" assumes. In the range-of-motion table, the R entry carries `sign` −1 on twist and deviation.
- By script, Symmetrize needs `bpy.context.temp_override(window, area VIEW_3D, region WINDOW, active_object)` when called through the MCP.

## Quadruped

X points to world +X on the trunk, the tail and the four legs (character facing −Y). The trunk and hind-leg rows were measured with +20° in Blender 5.2.2 (cases.md, DOG-A). On that rig the tail and the front legs had X toward world −X; their rows here are that measurement with the sign turned, **to be measured on the next rig**.

| Chain | X axis | What +X does |
| --- | --- | --- |
| Spine, neck, head, jaw (aim forward) | world +X | flexes toward the belly: lowers the nose, opens the mouth (chin goes down) |
| Tail (aims back) | world +X, same as the spine | raises the tail (tip goes back and up); toward the belly is −X |
| Whole front leg (scapula to toes) | `−(u × w)` of the shoulder–elbow–carpus plane (`u × w` comes out as world −X) | scapula: whole leg back; humerus: elbow back (shoulder closes); **forearm: opens the elbow** (closing it is −X); hand: paw back and up (carpus flexion, the one of the step); toes: bend down |
| Whole hind leg (thigh to toes) | `u × w` of the hip–knee–hock plane: comes out as world +X | thigh: leg back (hip extension); **shin: closes the knee**; metatarsus: opens the hock (flexion is −X); toes: bend down |
| Ear | `Y × (outward)` | lifts the tip outward and up on both sides |

Knee, carpus and toes flex with +X; elbow and hock flex with −X: this is the table for the animator.

## Check

- Viewport: Armature → Viewport Display → **Axes** on and **In Front**, mesh in a dark color. The image for the user: `blender/anatomy-and-joints.md`, "Skeleton image".
