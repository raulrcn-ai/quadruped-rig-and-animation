# Quadruped in Houdini (APEX): mechanics and measured cases

Rules: `method/quadrupeds.md`, in the sections with the same title.

Verified on two dog rigs. Houdini 21.0.792: AI-generated mesh, skeleton, orientation by wrangle, Multi IK + Reverse Foot, `invokegraph` bench, walk and run, without the Animate mode (cases.md, DOG-A). Houdini 22.0.466: Limb + Foot, animations in Animate, tail, paws, body sway; assembly in `houdini/ik-fk-limbs.md` (cases.md, DOG-B).

## Roles and controls

Names from the H22 rig built with the native Limb and Foot; in parentheses, the H21 rig (Multi IK + Reverse Foot) where it differs. Directions were measured on each rig. On a new rig, measure them.

- Root `C_main` (`Main`, driver of the `transformdriver`): forward on `t.z`. Body `C_cog_ctrl` (H21: `t.y` − goes up).
- Pelvis `C_pelvis_ctrl`, chest `C_chest_ctrl`: `r.x` rolls, `r.y` yaws (H21: joint axes, Y toward the belly, `t.y` − goes up).
- Spine `C_spineMid_ctrl`, `C_spineEnd_ctrl` hidden; stretch `C_spineStretch_swt`. Head `C_head_ctrl` (`r.y` turns it sideways; H21: `r.z` raises the muzzle), `C_headMain_ctrl` hidden; neck `C_neckMid_ctrl`.
- IK root `<side>_frontlegRoot_ik` (`t` slides the scapula; H21 `<seg>Root_ik`). Pole `<seg>Polevec_ik` (its axes ≠ world); IK/FK `<seg>_ikfk` (channel `x`, 1 = FK), `<joint>_fk`.
- Paw in the air `<paw>Ankle_ik` (t, r): `r.x` (H21: + bends it back; Jacobian of `t`: front ≈ world, hind rotated a few degrees in Y, so measure it).
- Ball roll `<paw>footBall_ctrl` (H21 `<foot>Ball_ctrl`): `r.x`. It keeps the toes still while the foot inverts. H21: + brings the carpus forward.
- MCP `BallRot_ctrl`: `r.x` + palmar, − dorsal. PIP `claw` (contact joint; tip `claw_end`): `r.z` − = tip down. Heel `Heel_ctrl`, toe tip `ToeTip_ctrl` (H21 `Toe_ctrl`, plus `TiltA/B_ctrl`).
- Tail `tail0_fk`…`tailN_fk`, mode `tail_ikfkblend_x` (1 = FK), base of the curve `Tail_tail_01_r`: `r.z` bends toward the belly on that rig (tail axis opposite to the spine's, the earlier convention; on a new rig + raises the tail: `method/orientation.md`, "Chain in one direction"); `r.y` sideways; `r.x` almost only twists.

Evidence: cases.md, DOG-A, DOG-B.

## Locomotion for animating

Planted paws by Newton on `Ankle_ik`: `houdini/animation.md`, "Blocking mechanics notes (quadruped, H22.0.466)" and "Full cycle from the blocking".

## Skeleton

Keep the joint table in a parameter of a Detail wrangle. A joint diagram drawn with PIL helps the review.

## Orientation

H21: a wrangle; in 22, Orient Joints 2.0 (`houdini/orientation.md`). X aims, Z bends. On the spine, neck and head, local Y points down; on the tail, up. Z toward world +X on the trunk, the tail and the four legs (`houdini/orientation.md`, "Chain in one direction"); the two dog rigs, older, have −X on the front legs. Ear: +Z of the world.

Ear by the flow (H22): X to the child, Y = average of the normals of the outer face, Z = X × Y, R by the mirror (x, −y, −z). Put a wrangle after Orient Joints, with the skin (Normal SOP per point) on input 2, and a Compute Transform "Local from World" after it.

## Capture

`kinefx::jointcapturebiharmonic` on an AI-generated mesh of about 10k quads: a few seconds, no point left without weight. Evidence: cases.md, DOG-A.

## Assembly

_H21. In 22, Limb + Foot: `houdini/ik-fk-limbs.md`._

**The full reverse foot is already the default here** (rule: `method/ik-fk-controls.md`, "Reverse foot and planted paw"). The Foot of 22 gives `Heel_ctrl`, `ToeTip_ctrl`, `footBall_ctrl`, `BallRot_ctrl`, `TiltA/B`. The H21 Reverse Foot gives heel, toe tip, `TiltA/B`, ball. Not covered here, to be verified on the rig: toes moving together on the H21 Reverse Foot, swivel at the heel and the toe tip, and a one-sided limit on the edges.

Tags in a point wrangle (`s[]@tags`), without `attribadjustarray`. `apex::packcharacter` (input 1 mesh, 2 skeleton, `addbaserig=1`, `rpromotegroup` = simple FK joints separated by spaces) and, in this order:

1. controls, `transformdriver`: `driventransforms1=root`, `driver1=Main`, `driverguide1=root`;
2. spine, `spine`: `driven=#spine` (pelvis + spine + chest), `rootparent=Main`;
3. neck, `neck`: `driven=#neck`, `rootparent=chest` (joint);
4. legs, `multiik`: `segments="*frontleg *hindleg"` (3 joints per tag), `tipparent=Main`;
5. feet front / hind, `reversefoot` ×2: `segments`, `toe=#toe`, `driver=Main`, own offsets;
6. ikfk, `ikfkblend`: `segments="*frontleg *hindleg"`.

- Paw tags: `<side>_frontfoot`/`_hindfoot` on carpus or hock + ball + toe tip; `ankle` on carpus and hock; `ball`; `toe`.
- One Reverse Foot per pair (the offsets apply to the whole component). Measured offsets: `heeloffset.z` = behind the ankle; `toeoffset.x` negative = ahead of the toe-tip joint (the scale per unit is not 1: measure it); `tiltoffseta/b.z` = sideways from the ball, with A and B swapping sides between front and hind. Find the offsets by fixed-point iteration (set, measure the pivot, correct, repeat). Evidence: cases.md, DOG-A.
- H22: `C_spineEnd_ctrl` and `C_headMain_ctrl` are hidden. The `C_spineStretch_swt` (gear control of the Spine) is born off; the `stretch` parm already comes at 1 and `Stretch` is only a folder. Set its default to 1 with `Graph.setDefaultParms` in a Python SOP after the components.

## Test bench

_H21. In 22: `examples/houdini/h22/apex_bench.py`._ Besides `houdini/assembly.md`: `apex::invokegraph` with `bindoutputgeo=1` so that `apexgeooutput` counts; parameters in a detail dict `parms` with `hou.Vector3` in t/r/s.

Tests to run on the bench: rest pose with IK only (up to the Multi IK) and with the Reverse Foot; paws while moving the COG; COG raised (does the planted paw slide?); crouch, knee forward and elbow back; L and R with the same value, mirrored; FK (`_ikfk_x=1`) = IK. On the H21 rig, the Reverse Foot added a small offset at the hock and knee that did not change with dampen, resist straight, twist or threshold. Evidence: cases.md, DOG-A.

## Straight leg in the rest pose: pose and rebuild the rig

Two ways that worked. (1) A KineFX correction rig, two-bone IK in Rig Pose, and ARAP (`houdini/model-fixes.md`). (2) Low mesh (`Base.shp`), high mesh (its own capture + `bonedeform` with the posed `Base.skel`) and the skeleton exported in the new pose; then the rig is rebuilt by script in seconds. Evidence: cases.md, DOG-A, DOG-B.

## Walk from generative video

H21. Foot: Newton on `<foot>Ankle_ik_t`, bend on `Ankle_ik_r.x`. Pole: search on `<seg>Polevec_ik_t`. Locked leg: `<foot>Ball_ctrl_r.x`. Body: `C_cog_ctrl_t.y` and `C_pelvis_ctrl_t.y`; muzzle: `C_head_ctrl_r.z`. Ground at y=0. The second blocking and the polish of this walk were done in Blender (`blender/quadrupeds.md`). Evidence: cases.md, DOG-A.

## Walk polish without jerks

The H22 walk followed `houdini/animation.md`, "Full cycle from the blocking" and "Blocking polish: breakdowns and spline".

## Run (gallop) from generative video

H21. Body: only `C_chest_ctrl_t.y` and `C_pelvis_ctrl_t.y`. Breakdown on `Ankle_ik_t`. Tail: `tail1..tail7` `r.z`. One pole value per side for the whole run; measure the x of the elbow against the shoulder. Evidence: cases.md, DOG-A.

## Tail animated in FK

H22.0.466.

- Video → FK: `r.z` per `tailN_fk` from the `tail0` of the pose, `r.x = r.y = 0`, plus a sheet to review it. On the key, `tail_ikfkblend_x = 1`.
- Spline → FK: read the joint locals and turn them into parms. The FK matches the joint when TRS = (joint · parent⁻¹) · restlocal⁻¹.
- Sway on `r.y`. A circle with the tip around `tail0` in (x, z): x = −R·sin θ, z = c + R·cos θ, with `r.y` and `r.z` together.
- If your evaluator returns a function that reads the graph live, read the positions right after each evaluation. Otherwise both poses come out equal.

Evidence: cases.md, DOG-B.

## Toes in stance and swing: MCP and PIP

Problem: `Ankle_ik_r` rotated around the `claw` and the `claw_end` sank. Angle: carpus or hock → knuckle → `claw_end`. Put the secant and the formula on `BallRot` r.x (then IK again, so the `claw` follows the target); the excess goes on `claw` r.z. `BallRot` takes the tertiaries of `Ankle_ik_t/r`. Evidence: cases.md, DOG-B.

## Segment above the toes: ball roll and angle from the 3/4 video

Mistake to avoid: `Ankle`, `Ball` and `BallRot` left at zero. Measure the angle in the 3/4 video. Evidence: cases.md, DOG-B.

## Paw without a Z

Carpus: `footBall_ctrl` r.x on the ground, `Ankle_ik` r.x in the air; toes: `BallRot` r.x. Check it frame by frame, measured on the written node. Evidence: cases.md, DOG-B.

## Body sway in the walk

Head `r.y` = −0.8 · chest yaw (the head counters the chest). A starting value; tune it to the reference. Evidence: cases.md, DOG-B.

## Run and walk: what makes it work

- Polish on a new node. Frame × second: `houdini/animation.md`, "Key API"; closing frame: "Cycle: closing frame".
- Run: pelvis `r.x` (roll) and `r.y` (yaw); clavicle `z` (forward) and `y` (height).
- **Save:** leave Animate (`sceneViewer.enterViewState()`) and keep the stash (`.bgeo.sc`) first. Make a new version at each step (picking viewer states crashed Houdini several times).
- Jump for a game: root `C_main`, children COG, targets and poles. In the air: (0, g·t·(T−t)/2, vz·t) in (x, y, z).
- Jump: forward on `C_main` t.z; stance held at the target z; final rest with `C_main` at its average. Lost weights: fix them in a node after the paint node. Skin weighted to `root`: move it to the pelvis in a Python SOP after the last capture, on low and hi. In a Python SOP, no backticks: Houdini evaluates `...` as an expression.
- Paint in a pose: the `Capture Layer Paint` gets the posed skeleton on input 3 (Animated Pose), read from disk frame by frame (a `File` SOP reading `pose_<animation>.$F4.bgeo.sc`). Live, it would make a cycle (the animation depends on the weights). Cache the posed skeleton of the `sceneanimate` for a frame range by script; change the file and the frame to paint. The hidden `Deform` parm stays at 1.
- 3/4 action: side view = (y, z) in the x plane of the mark. The front-leg pole is a child of `C_main` (older rig; the default now is the automatic + manual pole, `houdini/ik-fk-limbs.md`, "Pole and reach"); check the z axis of the shoulder. Scapula by the `legRoot`.
- Pole space switch (`examples/houdini/h22/pole_space_sop.py`): a reference frame attached to the chest or pelvis, with restlocal = rest of `C_main` · rest of the body⁻¹. Pole parent = `transform::Blend`(`C_main`, body, weight), with the weight on a `rig::AbstractControl` attached to a reference frame that is a child of `C_main` (attaching it to the pole makes a cycle). Check that every existing animation still gives the same pose (0.0 mm) and that the scenes read the new rig. Evidence: cases.md, DOG-B.

## Known open issues

- Abstract paw roll (`*_forward_roll`, `*Roll_abst_roll`): minimal effect, saturates at ±0.5; its scale is not understood.
- H21 rig: scapula by FK only, no slide (on the H22 rig, by `<side>_frontlegRoot_ik_t`).
- Tail in FK; the Spline is not applied.
