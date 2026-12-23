# Creatures in Blender: mechanics and measured cases

Rules: `method/creatures.md`, in the sections with the same title. There is no tentacle case or curve-driven tail case in Blender yet.

## Skeleton

To be proven in Blender. Starting point: the position table applied by script in Edit Mode (head and tail of each bone), the roll by the convention in `blender/orientation.md` and one bone collection per limb instead of the group.

## Curve per limb

To be proven in Blender. Starting point: the Spline IK constraint over a curve with one hook per control. The measured quadruped did not use a curve or B-Bones on the tail (`blender/good-practices.md`, "Audit of a finished rig"); Rigify builds the tail with B-Bones (`blender/good-practices.md`).

## FK together with the curve

To be proven in Blender. Starting point: the structure of three chains per limb and the switch with snap from `blender/ik-fk-controls.md`, with the curve in place of the IK. Check exclusivity and both directions of the switch by the method.

## Tail: curve with curve/FK switch

To be proven in Blender. Starting point: on both measured Blender rigs the tail is plain FK (on the medium dog, directly on the deformation bones; on the small rodent, FK only). Evidence: cases.md, DOG-A, ROD-B.
