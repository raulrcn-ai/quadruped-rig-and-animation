# Quadruped in Blender: mechanics and measured cases

**A new quadruped: `blender/rig-build.md`.** This file keeps the mechanics of the older measured rigs.

Rules: `method/quadrupeds.md`, in the sections with the same title.

Case: a medium dog in Blender 5.2.2: own rig (`blender/ik-fk-controls.md`, "Verified quadruped build"), blocking and polish of the walk on the same AI-generated video used for the walk in Houdini. The full reverse foot was proven on a small rodent. Section without a case: "To be proven in Blender". Evidence: cases.md, DOG-A, ROD-B.

## Roles and controls

Directions from `blender/orientation.md`, "Quadruped", measured with +20°.

| Role | Verified rig (Blender 5.2.2) | Measured direction |
| --- | --- | --- |
| Root | `root` (parent of the `IK-paw` bones) | — |
| Body (COG) | `spine` (pelvis) with free location, provisional COG: the body moves with the IK paws planted | — |
| Pelvis, chest | no separate control (`blender/good-practices.md`, "Audit of a finished rig") | — |
| Spine, neck, head, tail, scapula, ears | the deformation bones themselves | +X lowers the nose, opens the mouth, raises the tail and takes the scapula back (`blender/orientation.md`, "Quadruped"; on the medium dog, an older rig, the tail and the scapula turn the other way) |
| Paw in the air (IK target) | `IK-paw_<limb>.<s>`, on the ground under the ball (parent: `root`) | turns around its own bone: to turn around the ball or the carpus, compensate the translation ("Walk from generative video") |
| Ball roll | `IK-ball_<limb>.<s>` (child of the paw) | X lifts the carpus/hock with the toes on the ground; the roll that shortened the locked leg was negative |
| MCP | in IK, no control (the toes follow the `IK-paw` through `MCH-toe_aim`); in FK, `f_toe`/`r_toe` | +X: on the front leg lifts the toes, on the hind leg bends them down |
| PIP, heel, toe tip, edges, toes together | simple reverse foot: none. Full reverse foot: `IK-heel`, `IK-tip`, `IK-bank_in`/`_out`, `IK-toes`; PIP on the FK of each toe (`blender/ik-fk-controls.md`, "Reverse foot and planted paw") | full reverse foot: heel −X rolls back; tip +X over the claw; bank_out L +Y / R −Y, bank_in L −Y / R +Y; toes −X lifts |
| Reach | Limit Distance on `MCH-foot_aim`, target `MCH-hip` | radius = (A + B) × 0.999 |
| Pole, IK/FK | IK pole, `pole_angle` −90° or +90°, measured per leg; `ik_fk` (0 = IK, 1 = FK) | — |

## Locomotion for animating

Blocking by script ("Walk from generative video").

## Skeleton

To be proven in Blender. Starting point: the table applied by script in Edit Mode (head and tail of each bone), R by Symmetrize (`blender/orientation.md`). Change a position after skinning: `blender/deformation.md`, "Change a bone's position after skinning". Image: `blender/anatomy-and-joints.md`, "Skeleton image".

## Orientation

Done on the medium dog: `blender/orientation.md`, "Quadruped". Bone axis always +Y; the roll chooses the bend (X). Ear by the mesh flow: to be proven; starting point: normals of the outer face around the bone and the roll as in `blender/orientation.md`.

## Capture

Done on the medium dog: `blender/deformation.md`, "Automatic weights" and "Clean and limit the weight per region" (bone heat leaks and needs cleanup per part).

## Assembly

Done on the medium dog: `blender/ik-fk-controls.md`, "Verified quadruped build" (2-bone IK down to the carpus/hock, simple reverse foot, reach, snap, visibility). Full reverse foot: `blender/ik-fk-controls.md`, "Reverse foot and planted paw". Pivot by the fixed point: to be proven; starting point: rotate the bone 1°, `view_layer.update()`, read the world positions before and after and solve for the point that did not move.

## Test bench

Done for the switch: `execute_blender_code` + `view_layer.update()` (a measured switch test, `blender/ik-fk-controls.md`). The rest of the list: to be proven by the same path. Mirror: bend with the same value, twist and side with the sign flipped (`blender/orientation.md`).

## Straight leg in the rest pose: pose and rebuild the rig

To be proven in Blender. Starting point: pose with the body lowered, write the deformed mesh and the posed skeleton, and rebuild the rig with it as the rest pose.

## Walk from generative video

Verified (Blender 5.2.2) on the medium dog, with scripts for: camera setup, walk blocking, frame rendering and blocking-versus-video comparison. Evidence: cases.md, DOG-A.

- Video camera (frame rendered in Houdini): Houdini world matrix (rows = X, Y, Z axes and position) through (x, y, z) → (x, −z, y), `lens` = focal, `sensor_fit = 'HORIZONTAL'`, `sensor_width` = aperture. Ground at z = 0.
- Body: COG = location of the `spine`, tilt = its X rotation.
- IK paw at the point read: `blender/animation.md`, "Convert world pose to control value".
- Reach with the Limit Distance muted; roll on the `IK-ball`; then check the reach ratio again after the roll and the scapula correction.
- Keys and review: `blender/animation.md`, "Record the blocking" and "Review images" (an `ortho_scale` that fits the character in 16:9 from the front and the back).

## Walk polish without jerks

Verified (Blender 5.2.2) on the medium dog: a new action from the blocking, a reach pass on the scapula, and a check at every 1/4 frame with a speed and acceleration plot. Evidence: cases.md, DOG-A.

- Round the poses to whole frames, and give each side enough frames: a side with too few frames locked the leg at the reach and spiked the knee acceleration. Move the stance keys only a little to keep a constant stance speed. Without the lift-off, the toes sink into the ground and the bend jumps in a frame and a half; bring the elbow back to some bend on landing.
- Lift-off without a pivot at the tip: `loc = R0⁻¹·toe_world − Rx(bend)·toe_local` on the `IK-paw`, with the `IK-ball` going to zero; between keys the claw slides along the chord (`method/ik-fk-controls.md`, "Reverse foot and planted paw"). With the `IK-tip` (full reverse foot), the rotation goes on it.
- Paws and `IK-ball` with a key on every frame: old rule (`method/polish.md`). Subframe: `blender/animation.md`, "Key API".

## Run (gallop) from generative video

To be proven in Blender. Starting point: the walk path, with the single pole for the cycle.

## Tail animated in FK

To be proven in Blender. Starting point: on the medium dog the tail is deform and control (FK on the bone itself, no curve and no B-Bones); there +X curls it toward the belly (older convention; on a new rig +X raises it: `blender/orientation.md`, "Quadruped"); the side axis: measure it (rotate 1°).

## Toes in stance and swing: MCP and PIP

To be proven in Blender. In the simple-reverse-foot IK the toes follow the `IK-paw`, with no control of their own; the push-off was the paw turning around the tip ("Walk polish without jerks"). For the method's MCP, the full reverse foot has `IK-toes` (toes together); using it in the animation: to be proven.

## Segment above the toes: ball roll and angle from the 3/4 video

Ball roll = `IK-ball` (X); paw in the air = `IK-paw` turned around the carpus ("Walk from generative video"). Angle from the 3/4 video: to be proven.

## Paw without a Z

To be proven in Blender. Starting point: the controls above and the measurement at subframes.

## Body sway in the walk

Verified (Blender 5.2.2): rotate the `spine` and undo half of it on each lumbar vertebra. Starting amplitudes **approved on a medium dog in Blender** (walk at 24 fps, legs close to a pace, as in its reference video; scale them to the character and ask the user):

- **Pelvis:** tilt 4° (main motion: the side of the hind leg in the air drops), turn only 2°, shift 6 mm toward the planted hind leg.
- **Chest:** almost still, turn and tilt 1.5°, **1/8 of the cycle after the pelvis**. Never in the same phase: the trunk turns as a block, and the user rejected that version (turn 7° and 5°).
- **Scapula:** gives the reach of the front leg, 0.225 × (leg angle − mean), about ±4.5°.
- **Tail sideways:** once per cycle, 10° at the base to 4° at the tip, base opposite to the rump, each bone 0.06 of the cycle after the one before.
- **Tail up and down:** twice per cycle, 4° to 2°, opposite to the height of the rump, same delay.
- After the sway, redo the reach of the front legs: with the chest still, the one in the air came out almost straight.

For a normal lateral-sequence walk, start from the larger values in `method/quadrupeds.md`, "Body sway in the walk" (pelvis driven by the hind legs, chest by the front legs, which already sets them apart in time). Evidence: cases.md, DOG-A.

## Run and walk: what makes it work

- Write: keys in the slot's Action (`blender/animation.md`); the polish generated a new action without touching the blocking.
- Pole space switch: to be proven. Starting point: a parent constraint with animated influence on the pole, checked with weight 0 = the pose from before.
- Paint weight in a pose: to be proven; paint with the armature posed on the pose's frame.
- Skin stuck to the root, weight lost from a brush stroke: to be proven; adjust the vertex groups by script after the painting, without touching the painted group.
