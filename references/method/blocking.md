# Blocking (key poses) by script, from a video, a photo or a description

The reference gives the timing, the intent and the **angle of each bone**. Silhouette, pixels and proportions do not transfer: the source has another lens, size and body. Where a bone is marked with high certainty, its angle is the target. Where it cannot be read, the pose is built from anatomy.

Special cases (physics and retiming, oblique view, only part of the reference approved, hard pose, hands, corrections in the interface) are in `method/blocking-special-cases.md`: open only the section you need.

**Before the first key:** style recorded; range-of-motion table; the paw test passed on this rig version (`method/paw-test.md`); the handoff record. Anything missing is done first.

## Handoff record (once per rig)

`<character>/docs/rig_handoff.md`, one line per control: what it moves, its measured pivot, its direction on each side, and the phases it belongs to. Measure it on the bench by moving each channel of each control once (~20° or ~10 mm); the name of a control proves nothing. Mark the **essential list**: the controls this kind of action uses. In a step cycle that is always, on every paw: paw control, heel, ball, toe tip, toes; plus body, head and tail.

A control that moves several parts together: write how much each part gets. Evidence: cases.md, ROD-H.

## Time: checkpoints and alerts

- **First moving preview within 30 min of starting** (an MP4 of the key poses, even rough). The user steers better from a rough movement than from a finished table.
- Any step with nothing to show for 15 min: a two-line status, then go on.
- A key that takes more than 30 s to compute, or a number that did not move after two tries: the method is wrong, not the value. `SKILL.md`, rule 5.

## IK or FK: decide per part, in each animation

- Touches the ground or an object while the body moves → **IK**. In a step cycle the leg stays in IK in the air too.
- Swings from its root (arm in the air, tail, ears, fingers) → **FK**.
- Spine and neck → FK when the body bends as one arc; spline/IK when hips and chest move apart.

One line per part in the proposal. Doubtful cases: `method/blocking-special-cases.md`, "IK or FK".

## Shared functions

Do not write a new one before looking here.

| What | Houdini | Blender |
| --- | --- | --- |
| Test the paw on the rig | `scripts/houdini/paw_phase_test.py` | `scripts/blender/paw_test.py` (hoof only) |
| Build the keys of a step cycle from marks and phases | `scripts/houdini/step_keys.py` | `scripts/blender/step_keys.py` (hoof only), from `scripts/common/step_ref.py` |
| Check a clip, keys and in-betweens, in one command | `scripts/houdini/clip_check.py` | `scripts/blender/clip_check.py` (hoof only); a paw: `check_pose.py`, `marks_match.py`, `paw_chain.py`, `still_controls.py` |
| Record the keys and read them back | `scripts/houdini/clip_record.py` (on `scene_keys.py`) | `scripts/blender/rig_lib.py`, `write_keys` and `fcurves` |
| Review movie and paw sheet | `scripts/houdini/clip_review.py`, `clip_review_sheet.py` | `scripts/blender/render_action.py`, `scripts/common/clip_movie.py` |
| Camera, zoomed crops, retiming, solver, curve | `scripts/common/blocking_lib.py` | same |

The Houdini scripts read the same `paw_test.json` plus one `clip.json` per action (`examples/houdini/h22/clip_walk.json`; every field is explained at the top of `step_keys.py`). Order: `step_keys.py` → `clip_check.py` → `clip_review.py` and `clip_review_sheet.py` → `clip_record.py`; about 20–40 s each, and the check and the review run at the same time. An action that is not a step cycle (jump, gesture) keys its own poses, and still uses the check, the record and the review.

## Steps

### E0. Clip range

Only the cycle, or also entry and exit? Ask when the request does not say; no answer: only the cycle. Entry and exit poses are the character's, never the video's.

### E1. Reference

1. Frames, fps from the file, a numbered contact sheet, camera from frame 1 (`blocking_lib.fit_map`).
2. **Events of each paw:** touch, heel up, tip off, and lift-off, in frames. Heel up: the first frame where the marked metapodial turns while the toes stay flat. Tip off: the first frame where the toes turn too. No clear frame: from `video_reading.md`, 2–4 video frames before the lift-off.
3. **Speed:** the stride frequency against the real animal in the same gait. Off by more than ~20% → retime (`method/blocking-special-cases.md`, "Physics of the reference"). Real speed is the default.
4. **Keys:** the paw events plus the body's highest and lowest points. In a walk that is 8–12 per cycle. A key that only repeats the path between its neighbors is extra. **The cycle has an even number of frames**, so the far side falls on the same keys half a cycle later; `first` is a passing pose, and the touches fall on or just after a key.

### E2. Marks

- At each key frame, mark the whole skeleton with a certainty per point (`high`, `medium`, `low`) in `keypose_marks.json`. **All four legs from base to tip, wrist or hock, toe base and toe tip included.**
- **The paws are marked on a 3x or larger crop.** The rest may be marked on the full frame.
- A small, blurred or hidden point gets a `medium` mark from anatomy and its neighbors, never no mark. Swapped or crossed legs: follow them through the neighboring frames.
- Only a mark that looks wrong is checked against the next frame ("A mark looks wrong", special cases). Not every mark of every key.

### E3. Proposal

One page and one image (marks over each key frame): the keys with one line of intent each, the phase of each paw at each key, IK or FK per part, the speed, and what the rig cannot reach. Step by step: wait for the user's ok. Simplified or autonomous: go on.

- **Never postponed:** the paw controls at their phases, on all four legs, and the far side. No reason or open item covers them.
- **May wait for the polish:** small secondary motion of the body, the lag along a chain already keyed, ears, skin. Nothing else.
- A pose the marks show and the rig cannot reach goes back to the rig now. It is not an exception.

### E4. Build the keys

Order: trunk → support legs → legs in the air → head, tail, ears.

**Tail: already in the blocking, and rarely from the marks.** Video generators give a tail that rides along like a stick; copied faithfully, it is a dead tail that passes every check of the marks. Look at the tail of the reference on its own first. If it is stiff, keep only its mean carriage and let the croup pull it: `"wave"` in the chain of `clip.json` (`step_keys.py`). The up-and-down follows the bounce of the croup (twice per stride in a walk or trot), the swing to the sides goes once per stride, and each segment comes later than the one before. The amplitude is ESTIMATED and a matter of style: start from `{"up_deg": [2.5, 10], "side_deg": [6, 22], "lag": 1.57}` for a tail that hangs free. To change only the tail: `step_keys.py <clip> <out> --tail-only <keys>`, then the polish; the legs stay as they are.

1. **Trunk:** height, pitch and sway from the marks; what the view does not show, from `method/quadrupeds.md`, "Body sway in the walk".
2. **Paw on the ground:** the pivot that holds the phase (table in `method/paw-test.md`) stays on the ground line; its angle comes from the marked metapodial and toes; the skin sets the height. Leg out of reach: lower the body or shorten the stride. `step_keys.py` does steps 1 to 4; a pose it gets wrong is corrected in `clip.json` (an event, a frame, a limit, the `lean` of a settling paw), not key by key. A `WARNING mark ... hops` is resolved before going on: the trunk and the tail follow those marks directly.
3. **Paw in the air:** wrist or hock on the marked path, metapodial and toes at the marked angles. It folds after lift-off and opens before the touch.
4. **Far side:** the near side half a cycle later, mirrored by the measured rule. The body is the same in both halves.
5. **Other extremities** (hands): in line with the forearm; turn only what the intent asks.

### E5. Check

`hython scripts/houdini/clip_check.py <clip.json> <keys.json> <out dir>`. One command, one table. **It holds the clip** on:

| Id | What | Passes when |
| --- | --- | --- |
| E5.1 | body limits | no measured row of the range table is passed (cartoon: a warning) |
| E5.4 | paw controls move | every paw control of the essential list changes over the clip |
| E5.6 | contact | each pad that should touch is within `stance_gap`; nothing goes through the floor; the holding pivot slides less than `stance_slip_walk` between keys |
| E5.8 | the paw changes shape in the air | toe base moves ≥ 15° front, 12.5° hind between lift-off, mid-swing and touch |
| E5.9 | the paw follows the marks | each high-certainty segment within 12° (the worst of an approved walk was 11.3°). Evidence: cases.md, FOX |
| E5.10 | no Z in a front paw | forearm, metacarpus and toes bend the same way |
| Skin | paw skin | no flipped or crushed faces beyond the paw test's limits |
| Tail | the tail moves, and not like a stick | base to tip it swings ≥ 12° to the sides or up and down (`tail_deg`), and its bend changes ≥ 8° (`tail_bend_deg`). A tail still on purpose: `"tail_still": "<reason>"`. Evidence: a horse trot at 9° and a fox walk at 8° were seen as a still or almost rigid tail |
| Jump | no jumps | no Euler flip between keys, and the closing key equals the first. In the polish (`--sub 4`): no joint turns more than `rot_speed_pop` per frame against its parent, unless the same joint was measured turning faster in the reference |

A fail is fixed in the pose (E4) or, when a lock or the skin causes it, in the rig. It is never explained away.

**It only reports** a body channel that zigzags between two keys, the amplitude of body and head, other channels that stay still, and the px error of the marks. Look at those numbers only if the movie looks stiff or wrong.

**Then look at the movie and the paw sheet**, row against reference row. The table uses only `high` marks: a hock too upright on a `medium` mark is seen only here. `scripts/common/suspicious_angles.py` and "Self-review of a suspicious angle" (special cases) are for a bend that looks wrong, not a round for every clip.

### E6. Show

- MP4 of the clip in side and 3/4 view, playing the loop several times.
- The paw sheet: each paw in its 7 phases, the reference crop beside the rig.
- Three lines: what passed, what is estimated, what is open.

### E7. Record

`clip_record.py`: a new scene version, a clip of its own (`anim_<name>`), constant keys, and the closing key on frame N+1 of an N-frame cycle (play 1 to N; export N+1). It reads the keys and the pose back: difference 0.

In step-by-step mode, record after the user's ok on E6; otherwise before showing.

### E8. When the user corrects

1. Measure the defect over the whole clip, not only the frame pointed at.
2. Fix the whole stretch at once and show that spot, before and after.
3. In later rounds, check every correction already asked. One asked twice and not solved is a stall: say so.

The user edited the keys: read them first and build on them ("Correction made by the user in the interface", special cases).
