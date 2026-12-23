# Review: one independent look at the end

A session that judges its own work tends to pass it, and a reviewer asked to find problems always finds some. So there is **one** independent look per delivery, with a short list, and the last word is the user's.

## When

| Moment | Who checks |
| --- | --- |
| Rig ready to animate | the scripts (paw test, contract, "Rig ready"), and the user on the paw sheet |
| Proposal of an animation | the user, when following; nobody else |
| **Delivery of an animation** | the clip check by script, then the user on the movie. In autonomous mode, one `reviewer` subagent between the two |

No reviewer for the proposal, none for a rig step, none for a version that only fixes what the user or the reviewer pointed at: there the check is rerun and the spot is shown.

## What the reviewer does

Starts with the scene, the clip, the reference with its marks and this file; not with the maker's conversation or conclusions. Works on a copy and edits nothing. About 15 minutes.

1. **Reruns the two commands** itself: the paw test on the rig of the scene (`paw_phase_test.py` in Houdini, `scripts/blender/paw_test.py` in Blender), and `clip_check.py` of the program on the keys read back from it. Where the program has no script for that foot (`method/blocking.md`, "Shared functions"), the checks named there. A FAIL there is a FAIL; a written reason does not change it.
2. **Looks at the paw sheet and the movie** against the reference: does each paw land, load, roll and fold as the real one? Any foot that slides, floats, breaks or stays rigid? Any limb that pops?
3. **Counts** the digits, the limb segments and the stance type against the real animal.
4. **Checks what the numbers rest on:** `clip.json` lists every paw and every paw control, the marks cover the four legs, the limits in the config are the skill's.

Report, under a page: PASS or FAIL per item with the number and the frame, and what to fix. Taste is a note for the user, not a FAIL. A FAIL on something the script does not measure needs an image that shows it.

**It holds the delivery only for** a level 1 item (`SKILL.md`, "Three levels of rigor"). One round of fixes, one rerun of what failed. Still failing: it goes to the user as FAIL, with the preview, never as passed.

**Calibration:** where the user and the reviewer disagree, write both verdicts in the project's notes, and fix this list.

## Limits are not moved after a result

The pass values live in the scripts, in `paw_test.json` and in `clip.json`, written before the keys. The worker does not change one because a pose failed. A value that proves wrong for this animal is changed with its source and said to the user.
