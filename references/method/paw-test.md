# Paw test: the 7 phases of every foot or paw

The paw is where rigs and walks fail most, and a paw defect found in the animation costs a trip back to the rig. So the same 7 phases are used three times: on the rig before any animation, in the blocking, and in the polish.

`touch → settle → stance → heel_up → tip_off → mid_swing → landing`

| Phase | What the paw does | What touches | Pivot that holds it |
| --- | --- | --- | --- |
| touch | lands, usually toes or the ball first | any pad | Heel |
| settle | the rest of the pads come down under load | every pad | Heel |
| stance | flat, the leg passes over it | every pad | Heel |
| heel_up | the wrist or hock rises over planted toes | toes | Ball |
| tip_off | the last contact rolls over the toe tips | toe tips | ToeTip |
| mid_swing | wrist or hock folded, toes curled | nothing | none (paw control) |
| landing | toes open before the touch | nothing | none (paw control) |

**Which pivot, where:**
- **Heel:** at the back of the ball pad, on the floor, in a digitigrade, at the heel in a plantigrade.
- **Ball:** at the **toe-base joint (MCP/MTP)**, on the bone. A pivot below it, on the pad, drags the toes when it rolls (5.4–6.3 mm measured on a 0.40 m fox).
- **ToeTip:** at the claw tips of the middle toes.
- **Plant the pivot of the phase, not a joint.** On the treadmill the holding pivot follows the straight line of its flat paw; the contact is measured on that pivot and on the mesh vertices that touch. Planting the ball joint during the settle made the heel pivot slide 5.7 mm per frame.
- **A hoof under load:** flat and still, and the fetlock sinks because the pastern goes down (toes −, coffin joint + by the same amount). Compare the height of the fetlock with the video, not only the angles (HORSE: 35–40 mm below rest in the middle of the stance).
- **A handover between pivots happens on a key**, and each pivot turns one way through its phase. Two pivots undoing each other between keys make a pop (`method/polish.md`, "One pivot per phase, one turning at a time").

## On the rig (before the rig is called ready)

Run:

- Houdini: `hython scripts/houdini/paw_phase_test.py <paw_test.json> <out dir>`, then `python -I scripts/houdini/paw_phase_sheet.py <out dir>`. About 25 s for 28 poses, with the close-ups.
- Blender: the phases, the starting poses and the judge are the same file (`scripts/common/paw_phases.py`, no program needed); the leg and its channels come from `scripts/blender/rig_lib.py` (`blender/rig-build.md`, stage 5). A hoof: `scripts/blender/paw_test.py` (the poses are the frames of the seven phases in the marks). A paw with toes: the script that sets the poses is still to be written.

It passes or fails each pose in four groups, so the failure says who fixes it:

| Group | Fails when | Fix in |
| --- | --- | --- |
| joints | a joint is outside the skin at rest; a joint leaves a measured row of the range table; the toes do not reach the curl asked; a front paw makes a Z | skeleton, orientation, or the pose asked |
| rig | a lock cuts the value asked; the leg does not reach | limits, controls, or the stride asked |
| contact | a pad that should touch is more than `stance_gap` off the floor, or goes through it; the swing scrapes | pivots, or the pose asked |
| skin | flipped or crushed faces around the paw | weights of that paw |

- **All 28 pass, or the animation does not start.** The only things reported as notes: an ESTIMATED row passed by 5° or less, and faces folded in the crease of the sole under curled toes (up to 2%).
- `swing_curl` is the toe curl of this animal in mid-swing: a high-certainty mark of the reference when there is one, otherwise `method/quadrupeds.md`, "Toes in stance and swing" (ESTIMATED). Never the value the rig can already do.
- The starting poses are those of a digitigrade walk. A pair of feet that stands on the whole sole goes in `"plantigrade"` (`["hind"]`), and the test uses its settle and tip-off. A run or a jump gets its own numbers under `"poses"`: longest reach forward and back, highest lift.
- **Look at the sheet too.** The numbers do not see an ugly fold. The user sees `paw_test_front.jpg`, `paw_test_hind.jpg` and `paw_test.mp4`.
- Run it again whenever a joint, a lock, a pivot or a weight of a leg changes.

What it caught when tried on purpose (Houdini 22.0.466): toes locked at half the curl asked, a stride 32–67 mm too long, a paw with no toe control, weights moved to the wrong joint on one paw only. Evidence: cases.md, FOX.

## In the blocking and the polish

The same groups are judged on every key (blocking) and every 1/4 frame (polish) by the clip check (`method/blocking.md`, "Check"). Two things are added because there is now a reference and a neighbor: the paw's angles follow the high-certainty marks, and the holding pivot does not slide.
