# IK/FK, reverse foot, switch and controls

Measured in Houdini and in Blender 5.2.2. Evidence: cases.md, DOG-A, OCT, DOG-B, ROD-H, ROD-B. Rig decisions: `SKILL.md`, rule 8. Assembly: `<program>/INDEX.md`, "Controls and switch".

## Structure per limb

- Three layers with the same points and the same orientation: **deformation** (the only one weighted to the mesh), **FK** (what the animator rotates) and **IK** (the solver chain), with target and pole outside the chain. The deformation copies FK or IK through a blend 0 = IK, 1 = FK, stored on the gear control.
- **Two-bone** IK up to the carpus/hock or the wrist/ankle; the rest through the reverse foot.
- FK elbow and knee locked on the two axes that do not bend: the FK→IK snap is always exact.
- **Limb IK-only or FK-only, when the user asks for it in their own words (in autonomous mode the coordinator never decides it), and by default in Blender** (`blender/ik-fk-controls.md`, "Mode per part"): rule 8 yields to that choice (for example IK-only legs and an FK-only tail). The deformation copies directly from the mode that exists. Tests that apply: rest pose, pole, reach, and paws pinned while the body walks. Evidence: cases.md, ROD-B.
- **IK hand target with the rotation order of the FK wrist:** with different orders, single axes matched but a combined rotation gave another result; with the same order, IK = FK (0.0000°) in any combination. Check twist, flexion and deviation alone and combined (flexion in the frame of the already twisted hand). Evidence: cases.md, ROD-H.

## Reverse foot and planted paw

- **Every foot or paw in IK gets the full reverse foot from the first version of the rig:** heel (rolls back), toe tip (rolls over the tip of the middle toe), ball roll (lifts the heel or the wrist with the toes on the ground), bank in and bank out (pivots on the inner and outer edge of the sole; Houdini calls them tilt; each limited to one side only), toes together (lift and bend at the base), and foot swivel on the heel and on the tip. Sources: Rigify (`limbs/leg.py`), Houdini 22 Reverse Foot, Maya reverse foot.
- **Chain:** foot control (world axes; pivot on the ground, at the center of the contact: "Visible controls", pivot where the part is grabbed) > heel > toe tip > the two edges > ball > ankle target. Toes together are children of the last edge, siblings of the ball. Both edge orders passed the test (outer > inner in Houdini; inner > outer in Blender). Evidence: cases.md, ROD-H, ROD-B.
- **Pivots on the sole (the ball on the toe-base joint: `method/paw-test.md`), in the planted pose the animation uses,** from the skin weighted to the foot, and brought to the rig's rest pose by subtracting what the foot control moved. Evidence: cases.md, ROD-H.
- **Test of each pivot:** still on the bone and on the skin; on an edge, the other edge rises; the wrong side locked (nothing moves); mirror (roll with both feet selected, edges with the sign from the table). Verified (Blender 5.2.2): 0.000 mm on bone and skin at the edges and the tip, wrong side 0.000 mm. Evidence: cases.md, ROD-B.
- **Pivot on the bone vs. on the skin:** on the bone it is exact; on the skin it shows the weight. A slip on the skin with the pivot exact on the bone is a weight problem, not a pivot problem (for example a pad that mixes in forearm weight). Evidence: cases.md, ROD-B.
- **Asymmetric mesh: each pivot at the exact contact of its own foot, even if L and R do not mirror.** A mirrored pivot lies off the sole on one side, and the foot sinks or floats by that difference when it rolls or banks; the difference in a pose copied from one side to the other is not visible. Reverse-foot references put each pivot at the real point of the foot (heel at the end of the heel, tip at the tip). Tell the user how much the sides differ. Evidence: cases.md, ROD-B.
- **Completing a rig that is already animated:** a new pivot between the controls that already exist, with a neutral zero, preserves the animation, with no retarget. Verified (Blender 5.2.2): blocking against the reference stayed under 0.001 mm. Without a pivot at the tip, the claw slides along the chord between the keys, r·(1 − cos θ/2) (r = distance from the pivot to the claw, θ = rotation between keys); to stay ≤ 0.5 mm, one key every ≤ 2·acos(1 − 0.5 mm/r) of rotation. With the pivot, the slip is about 0.001 mm or less. Evidence: cases.md, ROD-B.
- **Pivot signs** (this is Maya's behavior mirror and Houdini's Reverse Foot, with the controls the same on both sides):
  - **Front and back (heel, toe tip, ball, toes together): the same value makes the same movement on both feet. Mandatory.** Test: select both feet and rotate on the roll axis; both rise onto the tip (or onto the heel) together, never one each way. Preferably positive = the useful movement; if the program gives the useful one on the negative side, that is fine, as long as it is the same on both sides and written in the rig's table.
  - **Lateral (the two edges): the sign may flip between L and R**, as the program's mirror allows (`<program>/orientation.md`, "Mirror"). The sign of each edge, on both sides, is written in the rig's table and in the handoff record.
  - With world axes, the roll already comes out with the same sign on both sides; where it comes out flipped, turn the pivot's frame 180°.
- **Planted front paw:** same order, in the wrist's frame and children of the IK hand: pad > fingertips > little-finger edge (outer) > index edge (inner) > knuckles > wrist target; the IK wrist comes from this target, not from the hand. Knuckle pivot on the line of the finger roots (average of the joints), not on the skin. At the finger roots, constrain only the rotation to the finger control and leave the position to FK: with the position too, the root came loose from the hand by 1.4 mm (the 4 roots do not lie on a line) and the switch was off by 8 mm. Evidence: cases.md, ROD-H.
- **Test pivot and banking with the paw planted, inside the reach:** at the rest pose (arm almost straight), raising the wrist already goes past the reach and the test measures the reach. A stored "on all fours" pose may support nothing (wrist in the air, hand hanging): measure palm and sole first. Evidence: cases.md, ROD-H.
- **Fingers separate from the hand** (finger base far from the tip of the metapodial): the finger chain follows the hand through the **position of the metapodial tip**, with the rotation of the paw control, not through the hierarchy. With the rotation only, the tips drift when the ball rolls; copying the whole transform, the fingers come loose from the hand when the reach limit acts. Evidence: cases.md, ROD-B.
- Quadruped: roll over the ball and paw in the air in `method/quadrupeds.md`.

## Pole and reach

- **Default: automatic + manual pole** on every leg in IK (rule 8):
  - Rest: a wire sphere in the leg's plane, on the bending side, at ~1 segment from the line IK root → target; slide it down along that line until it is ≥ 0.09·H outside the skin and above the floor (scale card; 5 cm on the 0.55 m dog, under the floor on a 0.30 m raccoon if copied; any point of that half-plane gives the same leg at rest). At 1.5 segments the four poles of a quadruped met in the middle of the belly; at 1 they stay apart.
  - Automatic: the pole is a child of a reference frame in the middle of the line root → target, with one axis aiming at the target and another pointing to the foot's side (an axis of the foot control that does not change with flexion). It moves with the body, the foot and the main, turns when the foot turns on the ground, and stays at the same distance from the leg.
  - Manual: the pole's translation adds on top, in the reference frame's axes (zero = purely automatic). No space switch, no mode switch.
  - When animating by script: leave the offset at zero and move it only within a limit (±0.18·H, scale card; ±10 cm on the dog). Searching the pole per pose is what sent it far away on an older rig.
  - "Rig ready" test: pole outside the mesh at rest; constant distance to the line in the test poses; plane following the foot's turn; manual offset adding up; switch without error.
  - **Inside the skin in an extreme pose: reported, never blocking.** The pole only sets the plane of the leg and deforms nothing; most of the animation is keyed by script, not by grabbing the pole in the viewport. Measure the clearance in the action's extreme poses and record it; move the pole (further down the line or out to the bending side) only if that costs nothing else. Evidence: cases.md, RAC.
  - Assembly: Houdini, `houdini/ik-fk-limbs.md`, "Pole and reach"; Blender, `blender/ik-fk-controls.md`, "IK". Evidence: cases.md, GOAT.
- **Pole exactly in front of the knee/elbow at rest** (also on the SideFX forum), in the limb's plane, at ~1 thigh length. Off the plane, the leg turns when the IK switches on; measure the knee against the rest pose (~0 mm).
- **Pole of a bent chain (leg):** on the side where the middle joint leaves the root–tip line; "perpendicular to the upper bone" (works for a straight arm) put the knee pole downward.
- **Arm pole pinned to the chest, not to the hand target:** pinned to the target, in a common arc in front of the body the pole fell on the shoulder–hand line and the arm flipped. Pinned to the chest, sweeps in front and to the side are smooth. Evidence: cases.md, ROD-H.
- **Constant pole across the cycle:** a different pole per key turns the IK plane during the swing and twists the mesh. Evidence: cases.md, DOG-A.
- **Reach limit = exact sphere** on the target: center at the limb root (a point pinned to the chain's parent, not to one of its bones, or it becomes a cycle), radius = sum of the bones × 0.999, applied before the IK reads the target.
- **IK without stretch drags the tip beyond the reach:** before demonstrating or animating, measure root→target / length. Evidence: cases.md, ROD-H.
- **Paws on the ground through IK:** measure the lowest skin point of each paw and correct the target height, two iterations. If it does not come down, the leg is straight: warn, do not insist.

## Switch that preserves the pose

- **IK → FK:** each FK bone gets the IK world matrix, from parent to child, evaluating the scene between them. Exact.
- **FK → IK:** target = matrix of the FK tip bone × rest offset between the two (measured on the evaluated rest pose, not computed); reverse-foot pivots zeroed; pole = FK knee + normal(knee − midpoint(hip, ankle)) × rest distance; measure the knee error and correct it.
- **Read all targets first, apply them at once,** and compute each target only from the pose of the other mode: a target that depends on another control of the same switch comes out stale (mid-spine: 20 mm). Evidence: cases.md, ROD-H.
- **Key on the switch:** when asked to record, key all the limb's channels, of both modes, on the current frame and the previous one.
- **Test with the real click** (or the control's own action), never by imitating the switch: the imitation failed even at the rest pose (163°). Goals: IK→FK 0.000 mm; FK→IK ≤ 0.01 mm and ≤ 0.04° (goals, not a gate: a residue up to the scale card's `stance_slip_walk` is reported and holds nothing); round trip at the rest pose; FK→IK with knee and foot rotated on all three axes. Measure angles only on bones without scale.

## Control spaces (parent switching)

- Parent of the control = blend between the default parent and the other one, with the weight on its own control; spherical rotation.
- The test "at 1, the control follows the other parent" catches a swapped matrix order; the rest-pose test does not (exact at 0, hand far off the chest at 1). Evidence: cases.md, ROD-H.
- Head isolation: blend only the rotation.
- Pole with a space switch without changing what exists: weight 0 = exactly what it was before; check the mesh in all animations. Evidence: cases.md, DOG-B.

## Visible controls

- **Pivot where the part is grabbed** (rule 8): FK on the joint; the IK of an extremity at the center of the ground contact; foot pivots at the contacts; COG at the center of mass (center of volume of the mesh); main on the ground, in the middle of the supports; the shape on the pivot, never offset elsewhere. Script audit before "Rig ready": shape ≤ 0.02·H from the pivot and pivot ≤ 0.02·H from the target (scale card; 15 mm on the 0.76 m goat; the pole is exempt). To move a pivot without changing the rest pose, compensate the rest local of the direct children. Evidence: cases.md, GOAT.
- **FK:** ring around the bone. Radius: skin on a slice perpendicular to the bone at 35% of the way to the child (at the joint the slice catches the torso or the head), × 1.3 on thin parts and × 1.12 on thick ones; the clavicle, fixed size. Evidence: cases.md, ROD-H.
- **IK:** closed shape, different from FK: box or large ring on the ground around the foot, wire sphere at the pole, box at the limb root, large ring on Main.
- **Size by the character's scale,** measured on the mesh (limb section, hock height above the ground), never the default.
- **A shape that depends on the mesh** (a small ball 3 mm inside the skin, at the eyelid border) is measured on the current shape by script: a fixed number buries the shape after a sculpt. **R side with axes mirrored by behavior:** shape offset = the L one negated; check that R is the mirror in x of L. Evidence: cases.md, DOG-B.
- **Switch gear control:** ~0.055·H (3 cm on a 0.55 m dog), facing the side view, ~0.36·H out from the hip or the shoulder (scale card), child of the pelvis or the chest; color by mode. Scale these to the character.
- Colors (rule 8): there is no industry standard; the suggested default follows the [AnimSchool blog](https://blog.animschool.edu/?p=1046).
- Inactive mode, deformation and mechanics hidden; promote only what the animator rotates and lock the rest.
