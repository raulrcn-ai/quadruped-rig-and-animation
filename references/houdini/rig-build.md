# Quadruped rig in Houdini 22: the whole path

**This file replaces steps 1 to 10 of the workflow for a four-legged animal with a scapula, a tail and paws or feet.** Read it, `method/anatomy-and-joints.md` (§0, "Support check", "Foot type") and `method/paw-test.md`. Open another reference only when a check fails and the table in section 6 names it.

The scripts build, measure and write the records. What they cannot do is yours: the anatomy, where each joint goes, and looking at the pictures.

Verified (Houdini 22.0.466) on three meshes: a digitigrade, the same animal twice as big and 10% longer, and a plantigrade with another set of proportions. Evidence: cases.md, FOX, RAC. Hooves: one horse. Evidence: cases.md, HORSE. **Not proven:** an animal without a tail, a trunk or horns that move, a biped.

| Stage | Command | Time | Passes when |
| --- | --- | --- | --- |
| 1. Model | `prep_model.py model.json` | ~3 s | pictures looked at, anatomy table written |
| 2. Joints | `prep_model.py model.json --joints joints.txt` | ~1 s | no joint outside the skin |
| 3. Build | `quadruped/build_quadruped.py rig.json <name>_rig_v001.hip` | ~20 s | "pivot error" near 0, node errors none |
| 4. Check | `rig_check.py docs/paw_test.json` | ~30 s | 8 of 8 |
| 5. Paws | `paw_phase_test.py docs/paw_test.json docs/paw`, then `python -I paw_phase_sheet.py docs/paw` | ~35 s | 28 of 28, sheet looked at |

All in `scripts/houdini/`, run with `hython` in a process of your own. 4 and 5 only read the rig: run them at the same time. The times are of the scripts, on meshes of 9 to 19 thousand points; finding the joints and fixing the model come on top.

## 1. The model

Copy `examples/houdini/h22/model.json` to `<character>/houdini/`, fill in the file and H (withers, asked to the user). The script imports, welds, orients, scales, puts it on the floor and writes `docs/model_views.png`, `model_paws.png`, `model_report.json` and `model_slices.json`.

- **Look at both pictures.** It guesses the direction: if the animal faces backward, set `turn`. If the withers it reports are wrong (tall ears, a mane, a hump), set `scale`.
- Count the digits on `model_paws.png`, see which pads touch, and write the anatomy table (`method/anatomy-and-joints.md` §0).
- "Support check" failing: fix it there before any joint. Legs too straight: `method/generated-model.md`, section 6.

## 2. The joints: where the time should go

Copy `examples/houdini/h22/joints_quadruped.txt`: the last column says where each joint goes. Measure on the slices and the pictures, never copy the numbers of another animal.

**An animal with hooves** gets one more joint per leg, the coffin joint, and `"hoofed"` in `rig.json`. In the joint table: `L_frontcoffin | L_frontball | x y z` at the center of the coronet ring (the top edge of the hoof), the same for `L_hindcoffin`, and the toe becomes its child. In `"skin"`: `"coronet": {"front": [[z, y] at the heel, [z, y] at the front], "hind": [...]}`; below that line the hoof is rigid. Without this joint the hoof and the pastern are one piece and the fetlock cannot sink over a flat hoof. The control is the joint itself (`L_frontcoffin`, Z, + = tip down), in IK and in FK. Its limits are ESTIMATED.

**Weights corrected in one place** (a crease in one fold): `"skin": {"patch": "file.json"}` in `rig.json`, with `{"points": total, "rows": [[point, [x, y, z], {"joint": weight}], ...]}`. It goes in after every weight step and travels inside the .hip; the build stops if the mesh is another one.

- Run the check, look at `docs/joints_views.png`, correct, repeat: it takes a second. A joint outside the skin comes with a position to try.
- **Bend ratio** under 1.2: tell the user and propose lowering the body (`method/generated-model.md`, section 6). Under 1.10, which is what the script warns about, the leg is straight and the body will not rise.
- The knee points forward and the elbow backward, each off the line of the leg: a straight trio has no plane to bend in.
- Show the picture to the user (step-by-step mode) before building.

## 3. The build

Copy `examples/houdini/h22/rig_quadruped.json`. Optional keys:

| Key | When |
| --- | --- |
| `"plantigrade": ["hind"]` | the pair stands on the whole sole (raccoon, bear, rat): the paw test uses its poses |
| `"skin": {"mouth_line": [[z, y], ...]}` | the mouth opens: the gap between the lips, from the corner to the front, read on the side view |
| `"skin": {"rigid_pieces": {"2": "mouth"}}` | loose pieces by number (list in `model_report.json`): `head`, `jaw`, `mouth` (upper or lower by the mouth line) or a joint. Claws find their own toe |
| `"range_changes": {"L_frontball": {"flexion": [-98, null, "source"]}}` | the species, or a mark of the reference, goes further than the table |
| `"swing_curl": {"front": 60, "hind": 60}` | the curl of the toes in the air, seen in the reference |

It makes the skeleton, the axes, the weights, the native components (Root, Spine, Neck, Limb, Foot) with the corrections they need, the controls, the range table, the locks and the configuration of the tests. Ranges not found for the species are the dog's, marked ESTIMATED.

**Never repair the .hip by hand or with a one-off script.** What is wrong is in the joint table, in `rig.json` or in a script: change it there and build again, in 20 seconds. If a script is wrong, correct a copy of it in the character's folder in a way that holds for every animal, and propose the change to the skill.

## 4. The check

| Item | What it proves |
| --- | --- |
| rest | every control at zero gives the rest skeleton, IK and FK |
| skeleton | bones aim at the child, chains bend one way, L and R mirror, joints inside the skin |
| channels | each visible channel moves something, and its own thing |
| mirror | the mirrored request gives the mirrored pose |
| sweep | no jump while a control turns |
| switches | IK↔FK keeps the pose, both ways, from a rotated pose, by the native callback |
| limits | the locks are those of the range table |
| skin | fails on points without weight, and on a tail, an ear or a lower leg whose skin follows another part. Flipped faces and stretch are a report: they belong to milestone B |

It writes `docs/rig_contract.json` and `docs/rig_handoff.md`: with them and the paw test, the rig is ready to animate.

## 5. The paws

`method/paw-test.md`. Look at the two sheets even with 28 of 28: the numbers do not see an ugly fold.

## 6. After a failure: what to change, and what to run again

| Fails | Look first at | Change | Run again |
| --- | --- | --- | --- |
| skeleton: joint outside | `joints_views.png` | joint table | stages 2, 3, `--only rest,skeleton`, paw test if it is a leg |
| rest, or a pole on the wrong side | the trio of that leg: is it straight, or bent the wrong way? | joint table | stage 3, `--only rest,switches`, paw test |
| switches | the same trio; then the pole | joint table | stage 3, `--only rest,switches` |
| channels, mirror, sweep | a script was changed | the script | stage 3, everything |
| limits, or "a lock cuts the value" in the paw test | is the row ESTIMATED, and does the animal go further? | `range_changes` with the source | stage 3, `--only limits`, paw test |
| paw: contact | `model_paws.png`: does the pad touch in the mesh? | the model (support check) or the ball joint (on the bone, not on the pad) | stages 1 to 3, paw test |
| paw: the leg does not reach | bend ratio | the stride asked (`"poses"`), or the model | paw test |
| skin: "follows its own part only" | the thickness of that part against `limbFull`, `limbZero`, `tailFull`, `tailZero` in `weights_sop.py` | the script | stage 3, `--only skin`, paw test |
| paw: skin | the sheet; the ball joint | joint table; then weights (`houdini/deformation.md`) | stage 3, `--only skin`, paw test |

- One cause at a time, but all the failures of one round corrected in one build.
- **Three builds for the same failure is the limit:** stop, tell the user what was measured (`SKILL.md`, rule 5).
- Before handing over, run stages 4 and 5 whole, once, on the last version.

## 7. When the animal does not fit the script

More joints (wings, a trunk, fingers) or another body: keep the script for what is a quadruped and add the rest after it, with the references by step in `houdini/INDEX.md`. The parts are in `scripts/houdini/quadruped/`, one file per stage; each header says what goes in and out.

What the native components get wrong and the script already corrects, in case you build without it (all verified in 22.0.466):
- **Foot:** its offsets fall in another place on the R side; `anklepivot` does not move `Ankle_ik`; the IK rests off the FK pose. The script measures each pivot and corrects the rest.
- **Foot, toes:** a toe tip off the line ball → claw makes the toes turn at rest; a ball pivot on the pad instead of on the joint drags the toes (`method/paw-test.md`).
- **Paw that opens outward:** carpus and hock are measured in the plane of the leg, not in the world side plane.
- **Paw in line with the metapodial** (within 25°, a flat foot): three points have no stable plane; the bend axis of the toes is horizontal, square to the foot.
- **World axes on a control the switch reads or writes** need a new target for the switch, or the leg jumps.
- **Loose claws** of the front paws lie near the head in height and depth: they follow the toe, not the head.
- `attachjointgeo` needs `@name=<joint>`; one OpenGL render per process; the gear of the Limb is `<leg>_config_ikfk_switch`.
