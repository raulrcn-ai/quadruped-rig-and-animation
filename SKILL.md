---
name: quadruped-rig-and-animation
description: "Quadruped and creature rigging and scripted animation in Houdini (KineFX, APEX) or Blender (armature, bones): four-legged animals with paws or hooves, animals that also stand up, tentacles, tails, animal faces. Not for humanoids. Covers checking the model's anatomy, placing and orienting joints or bones from the mesh (roll), skin and weights (capture, skinning, weight paint), IK/FK with a pose-preserving switch, controls and limits, testing the rig by script, blocking key poses from a reference video (it does not invent motion), polish and export. Use it whenever the conversation involves a rig, skeleton, joints, bones, armature, skinning, bonedeform, KineFX, APEX, autorig, IK constraints, animation controls, blocking, key poses or animating an animal or creature in Houdini or Blender, even without the word 'rig' (for example 'get this horse ready to animate', 'the shoulder deforms badly', 'the hock bends the wrong way', 'make the walk from this video')."
---

# Quadruped and creature rig and animation (Houdini and Blender)

A guide to building a rig for a four-legged animal or a creature, from the model to a finished rig, and animating on top of it. **Humanoids are out of scope:** see "Body type: where to start". What matters most is that the joints are in the right place, the paws and feet fold and touch as the real animal's, and the motion reads. The rigs this skill was built on are recorded as evidence in `references/cases.md` (by body type, size and program version). They are not the mold for every rig.

**The animation needs a reference video of the action.** The rig does not. When the user asks for an animation and gives no video, say so in the first answer, before any work: the motion is read from a video, not invented. Then offer the two ways: a video they have (filmed: not tested yet, say so), or one generated from a print of the rig (`references/method/generated-reference.md`), which needs a generator of their choice and may cost money. Never key a step cycle from memory and present it as finished.

## How to talk about the rules

The rules here came from real rigs. Use them, but speak in terms of the character in front of you:

- Give the user the rule and the reason, applied to their character ("the heel pivot goes at the exact contact point of each foot, so the foot does not slide when it rolls").
- Never narrate where a rule came from ("as we did on the dog rig", "like in case DOG-A", "on a previous project this failed"). The user does not know those rigs and does not need the story.
- `references/cases.md` is for you: read it to calibrate a number, to see what failed and why, or to check if a rule was measured in the program the user is using. If a number from a case helps, give it as a reference value for the body type ("on a medium dog a ratio around 1.2 let the body rise"), without the story.
- If the user asks where a rule comes from, then show the evidence from `references/cases.md`.

## First: which program

The method (this file, `references/method/`, `scripts/common/`) holds for both programs. The mechanics of each program have their own folder:

| Program | Read | Never open |
| --- | --- | --- |
| Houdini | `references/houdini/INDEX.md`, then only `references/houdini/`, `examples/houdini/` and `scripts/houdini/` | nothing in `blender/` |
| Blender | `references/blender/INDEX.md`, then only `references/blender/`, `examples/blender/` and `scripts/blender/` | nothing in `houdini/` |

- Paths `method/...`, `houdini/...` and `blender/...` are relative to `references/`; `scripts/...` and `examples/...` start at the skill root.
- Decide from the user's request or from the MCP in use (`houdini` or `blender`). If you cannot tell, ask.
- In the references, `<program>` is `houdini` or `blender`. A line `→ How to: <program>/X.md, "Section"` points to the file with the same name in the program's folder. Read only the section cited. When the header of a method file says the program uses the same titles, the mechanics of each section are in the section with the same title in `<program>/X.md`.
- Each program's index has the table "role → name in the program" (axes, where keys live, animation mode, limits, skin): the terms in this file are the roles.

**How much to trust what is written.** An instruction with `Verified (<program + version>)` or an `Evidence:` is used as it is. One without either is tested on the rig once, when it decides structure (joints, orientation, pivots, the piece for a limb). If a test contradicts the skill, follow the test and tell the user. A method verified in one program may differ in the other: `method/program-differences.md`, the rows of your step.

## Before you start

- **Program, version and connection:** `<program>/INDEX.md`.
- **File:** work on a copy of the scene; save a new version at every approved step.
- **Model anatomy first:** before the first joint, check the model against the real animal (digits per paw, segments, type of support, proportions) and flag at once, as critical, what does not match. In the same pass, check that it stands: model not tilted, and every region of each paw that should touch on the floor. → `method/anatomy-and-joints.md`, section 0 and "Support check" (step 1 of the workflow).
- **Character folder:** `<character>` is the character's project folder, with `<character>/docs/` for tables, the rig record and problems. Create it if the project does not have one, and ask the user where it should live (autonomous mode: next to the scene file).
- **Sessions and subagents:** the rig and each animation have contexts of their own, one worker each, no more. → `method/sessions-and-autonomy.md`.
- **Subagents:** the ready types in `agents/` start small. Give the worker the skill files of its step only.

## Method: find the source of each decision

Every rigging decision falls into one of these types. Search in the order of the row and stop at the first source that answers.

| Type | Examples | Where to look, in order |
| --- | --- | --- |
| **Anatomy** | where the joint is, digits and segments, type of support, proportion, range of motion | 1. this skill and `<character>/docs` (already verified?); 2. the real animal: veterinary or comparative anatomy, bone measurements, cineradiography or XROMM of the movement, goniometry (WebSearch); 3. a close species of the same family; 4. the closest animal with the same foot type and similar size (dog goniometry for a carnivoran), human only for primates; mark it ESTIMATED and tell the user (`method/scale-and-structure.md`, section 3) |
| **Program** | which node, constraint or component, parameter, API behavior | 1. this skill (`<program>/`, pitfalls of the version); 2. the program's manual; 3. the program's own code; 4. a minimal test in a separate process; 5. the official forum, with the date of the post. Sources for each program: `<program>/INDEX.md` |
| **Rigging practice** | how many twist joints, rotation order, pole parent, spaces, control style | 1. this skill; 2. documentation of other tools (Maya, Rigify, Unreal/MetaHuman) and courses; 3. forums (polycount, tech-artists, SideFX, Blender Artists). Write "practice, not a rule" |
| **Target** | influences per vertex, number of bones, file format | the target's code or guide (game engine, web viewer such as three.js); `method/export.md` |
| **User's choice** | style and color, how many controls, accepting a defect | rule 8 below and whatever the user has already recorded; if nothing, show the options with the numbers and ask (autonomous mode: the coordinator decides, `method/sessions-and-autonomy.md`, section 3) |

**Search only what is not known.** A decision already in this skill, in `<character>/docs` or in the program's manual on this machine is applied and tested, not researched again. One research per topic and character. Structure needs a source and a test; a value you can change later (size, color, gain) needs neither.

## Body type: where to start

First attempt by body type, and the measured evidence behind it. The piece of each program for each row is in `<program>/INDEX.md`, "Pieces by body type". Native feature first (rule 3), but always with a quick test of the piece before building on it.

| Body | First attempt | Evidence (`references/cases.md`) | Read |
| --- | --- | --- | --- |
| Humanoid | **Out of scope: tell the user before starting.** Only pieces of a rig were tried (joints, shoulder, arm and leg components), never a whole rig with an animation. If they still want it, it is a first application: arm with clavicle and twist, leg with reverse foot, spine and neck | HUM (Houdini 21, pieces only) | `method/limits-and-twist.md` §7; `<program>/INDEX.md` |
| Quadruped | **One path per program: `houdini/rig-build.md` (scripts build and check the whole rig), `blender/rig-build.md` (scripts for the whole path of a hoofed animal; a paw with toes has the proven pieces in `rig_lib.py`, and its paw test and step cycle still have no script).** Both: two-bone IK + full reverse foot on all 4 legs from the first version, scapula as the root of the front leg; spine, neck; tail in FK (switch to spline only if the action needs it) | FOX, RAC (the scripts); DOG-A (Houdini 22 and Blender 5.2), DOG-B (Houdini 22), ROD-B (Blender 5.2, full reverse foot) | Houdini: `houdini/rig-build.md` only. Blender: `blender/rig-build.md` only |
| Animal that stands up and also walks on all fours | Own IK/FK per limb, planted front paw, FK/spline spine, spaces | ROD-H (Houdini 22) | `method/quadrupeds.md`; `<program>/INDEX.md` |
| Tentacle, long neck, or a tail that acts like one (a quadruped's tail is FK: rule 8) | Spline per limb + spline/FK switch | OCT (Houdini 21), DOG-A tail (Houdini 22) | `method/creatures.md` |
| Wing, snake, insect, anything else without a case | No measured case: hypothesis in `research/non-humanoids.md`; tell the user it is the first application | — | `research/`, "Method" |
| Face (any body) | Jaw, lips, eyelids, nose and tongue with joints, weights by region | DOG-B, ROD-H (Houdini 22) | `method/anatomy-and-joints.md` (mouth), `method/deformation.md` (face) |

- **Mixed body** (centaur, animal with wings and legs): build each limb by the row of its type.

## Order of priority (rig and animation)

0. **Style, chosen by the user:** realistic or cartoon (stylized). It holds for the whole project and is recorded once (in the project's notes, or wherever the user keeps project decisions). If it is not recorded, ask before the first animation; ideally at the start of the project (autonomous mode: realistic, PROVISIONAL, shown at the stop point).
1. **Anatomy, as far as the style allows:** in realistic style, the movement exists in the real body, inside the character's range-of-motion table: a hard limit for a row from a measurement or a study; an ESTIMATED row never cuts a high-certainty mark of the reference, it widens to it (`method/limits-and-twist.md`, section 3). In cartoon style, the table becomes a warning: stretch, squash and exaggeration may go past the real body, said in the proposal.
2. **Rig integrity:** no jump, flip or mesh break that is not on purpose.
3. **Contact and collision.**
4. **Intent of the pose.**
5. **Reference:** timing, direction, and the angle of each bone where it is marked with high certainty, which is the target of the pose (`method/blocking.md`, E5.9).
6. **Precision against the reference** (px).

An item higher up is never traded for a lower one; in cartoon style, item 1 warns but does not lock. Contact (3) is solved inside the reference's pose, never instead of it: the paw stays pinned and takes the shape and the order the marks show (the toes before the ball, the settle under load). Evidence: cases.md, FOX. Details and reason: `method/limits-and-twist.md`, section 2.

## Three levels of rigor

The effort goes where rigs and animations really fail. Everything below belongs to one level, and a level is never raised "to be safe".

| Level | What | How |
| --- | --- | --- |
| **1. Always hard** | joints in the right place; the paw's fold and contact (skeleton, controls and skin); the skin around the paw; measured body limits; jumps | a script fails it, and work does not go on. No written reason replaces the pass |
| **2. Once per rig** | axes and mirror, IK/FK switch, range table, list of controls, control pivots, limits | measured when the rig is built, written in the handoff record, not measured again unless that part changes |
| **3. Only when something looks wrong** | px error of the marks, jitter of the marks, class of every channel, extra close-ups, the self-review of a bend, collision, the reason for each still channel | not a step. Open it when the movie, the paw sheet or the user points at it |

- **Simple things are done and shown, not justified.** A value that can be changed in a minute needs no source, no option list and no document.
- **Movement early:** a rough MP4 before a complete table.
- **One check, one command.** The same thing is not measured by three people. The user's eye on the movie comes before a second round of numbers.

## Rules that always hold

Each rule is detailed in one place only, pointed to next to it.

1. **Body limit:** hard in realistic style for a row that comes from a measurement or a study; a warning in cartoon style. An ESTIMATED row never cuts a high-certainty mark. → `method/limits-and-twist.md`, sections 3–5.
2. **Rotation without jumps.** No fraction of a rotation taken from Euler in the rig; each key's Euler is unwrapped by the previous one. → `method/limits-and-twist.md`, section 6.
3. **The program's native feature first** (`<program>/INDEX.md`, "Pieces by body type"), after a quick test of the piece. A structural problem is rebuilt in the rig, never patched in the pose. → `method/limits-and-twist.md`, section 7.
4. **A rig problem found at any step** is written in `<character>/docs/rig_problems.md`, told to the user and fixed in the rig. Never compensated in the pose. → `method/limits-and-twist.md`, section 8.
5. **Stuck: say so at once.** Two failed attempts on the same thing, a number that does not move after two rounds, or a correction of the user that came back wrong: stop, look for the cause (`references/cases.md` by search, the pitfalls in `<program>/`, then the official manual), and tell the user in a few lines what was measured, whether it is the rig, the mesh or the reference, and what you propose, with a preview. In autonomous mode: one different approach, then the best version goes on marked PROVISIONAL; a level 1 item is never delivered that way.
6. **Way of working, asked once:** step by step, simplified (the rig in one go, one stop at the end), or autonomous. No answer: simplified. An approved step goes straight on to the next. Stop only when there is a new image or movie to judge, or a decision that belongs to the user. A stop has a JPEG, and an MP4 when there is movement or a paw to look at; a table or a file name alone is not a stop. Before autonomous mode, warn the user that it costs more tokens and that the result still needs their eye. → `method/sessions-and-autonomy.md`.
7. **Paws first.** The paw test passes on the rig before any animation, and runs again when a joint, lock, pivot or weight of a leg changes (`method/paw-test.md`). In the animation, the paw controls of all four legs are keyed at their phases in the blocking, never later (`method/blocking.md`).
8. **Rig decisions** (defaults; ask if the user wants otherwise):
   - Deformation is corrected in the rig, not in a step after the pose that does not export.
   - Keys by script go into the program's own key structure, editable by the animator (`<program>/animation.md`).
   - IK and FK are never active at the same time. The switch keeps the pose both ways and has its own visible control; the inactive mode is hidden. In Blender the default is one mode per part (`blender/ik-fk-controls.md`).
   - **Pivot where the part is grabbed:** FK on its joint; an extremity's IK at the center of its ground contact; each reverse-foot pivot at its contact, except the ball, on the toe-base joint (`method/paw-test.md`); body at the center of volume; main on the ground.
   - **Automatic + manual pole** on every IK leg, outside the skin at rest, moving with the body and the foot. → `method/ik-fk-controls.md`, "Pole and reach".
   - **One part, one control.** A second control on the same point that moves the same part is hidden. `*_end` joints get none.
   - Controls that translate use world axes (a hand in IK takes the wrist's: `method/limits-and-twist.md`, section 7). The reach limit is the exact sphere.
   - Tail in FK. Colors: left blue, right red, center yellow; FK lighter than IK.
   - The zero and the rotation order of each control: the defaults of `method/limits-and-twist.md`, section 6. Ask only if the user animates by hand in the graph editor.
9. **Generators and services are the user's choice.** The model can come from anywhere. The animation needs a reference video, and the way that was tested is a generated one; filmed video is still to be tested. When a step would use an AI generator (concept image, 3D model, reference video):
   - ask which one the user has or prefers. Never present one as the default. A connected MCP server is not a choice: say it is there and ask;
   - if they have none and want one, search the web for the options of today and show two to four, with at least one that runs on their own machine if it exists: what the step needs (`method/generated-model.md`, section 4; `method/generated-reference.md`, section 8), price, license of the result, what happens to uploaded files. The user decides and opens the account;
   - every paid generation is shown with its price and waits for the ok, unless the user set a cap. Autonomous mode with no generator chosen: go on without one. With no video either, finish the rig and stop before the animation.

## Workflow

**Quadruped: steps 1 to 10 are `<program>/rig-build.md`; do not read the references of the table below unless it sends you to one.** For any other body or program, the table holds. Each step ends in an image or a number in the character's docs. A joint changed: redo the skin from step 4 and the paw test. **Milestone A** (rig ready to animate) needs steps 0–6 and 8–10 with a reasonable skin and correct paws; the animation starts there, and the final weights go on in parallel. The mechanics of each step are in `<program>/INDEX.md`, "Workflow".

| Step | What it decides and does | Done when | Read |
| --- | --- | --- | --- |
| 0. Scope | Body type; uses (standing, on all fours, flight, crawling, face); list of planned actions (it becomes the stress test); target (real-time game or render); style (realistic or cartoon: ask if it is not recorded; cartoon may need stretchy limbs in the rig); speed: real, or slow motion on purpose (ask; nothing said = real speed, the closest to physics: `method/blocking-special-cases.md`, "Physics of the reference"); how the animator works and judges the animation (rule 8) | Sheet with uses, actions, target, style, speed and way of animating, approved | "Body type"; `method/export.md` (target) |
| 1. Model and anatomy | Check the model against the real animal; support check (tilt, legs, each paw on the floor); mesh ready for the rig (real scale, loose pieces, mouth, eyes, resolution at the joints, normals facing out); fix the model's pose if needed; research the animal's ranges of motion | Table "model × real × critical?"; the user decided what is critical (autonomous: the coordinator, PROVISIONAL); scale and structure card (`scale_card.json`); every region that should touch within `stance_gap` of the floor, or accepted (`support_check.json`) | `method/anatomy-and-joints.md` §0 and "Support check"; `method/limits-and-twist.md` §3 (research); `method/generated-model.md` if the model is AI-generated (reference sheet, generator, import checks, straight legs); `method/scale-and-structure.md` (every threshold with a unit is converted to this character) |
| 2. Skeleton | Position of each joint (measured on the mesh or estimated from anatomy, with the source); twist, support and face joints; end joints | Joint table; clearance to the skin; image with the skeleton marked | `method/anatomy-and-joints.md`; `method/quadrupeds.md` / `method/creatures.md`; `method/limits-and-twist.md` §7 (twist) |
| 3. Orientation | Convention (bone axis aims at the child, bend axis on the normal of the plane, mirror measured) | Numeric audit: aim, mirror and bend direction per chain | `method/orientation.md` |
| 4. Temporary skin and deformation test | Quick automatic skin; battery in the poses of use; separate what needs a helper joint from what is weight | List "joint or weight" per region, with numbers | `method/deformation.md`, "Where it is needed and how to measure" |
| 5. FK rig | FK, twist, half-rotations, zero and rotation order of each control, FK controls | Each channel makes one movement; mirror; rest pose in mm | `method/limits-and-twist.md` §6 |
| 6. Range-of-motion table | Bring the research from step 1 to the rig's zero | `range_of_motion.json` with `"approved": true` (autonomous: PROVISIONAL) | `method/limits-and-twist.md` §3 |
| 7. Weights | Skin method, face and loose pieces, symmetry, 4 influences if real-time | Measurements in the poses of use and close-ups | `method/deformation.md` |
| 8. IK/FK per limb | Piece for each limb ("Body type"), switch that matches the pose (in Blender, one mode per part by default: `blender/ik-fk-controls.md`, "Mode per part"), full reverse foot on every foot or paw in IK, spine | Switch keeps the pose both ways ("Rig ready", item 4); foot pivots tested | `method/ik-fk-controls.md`, "Reverse foot and planted paw"; `method/quadrupeds.md`; `method/creatures.md` |
| 9. Spaces | Parent switching of IK controls; head isolation | Space switch keeps the pose both ways | `<program>/INDEX.md`, "Workflow" |
| 10. Limits, paw test and poses of use | Limits on the controls; the 7 phases of every paw; the poses of the planned actions | Paw test 28 of 28, with its sheet and MP4 | `method/paw-test.md`; `method/limits-and-twist.md` §7 |
| A. Rig ready to animate | "Rig ready", the hard list | Contract and handoff record written; the user sees the paw sheet | "Rig ready" below |
| 11. Rig export (if there is a target) | Export and validate against the program | Re-imported and checked | `method/export.md` |
| Milestone B | Final skin and the reported list; `rig_contract.py compare` against A | User's ok | "Rig ready" below |
| 12. Animation (one context per action) | Marks, keys, check, movie, record, polish | MP4 and paw sheet the user approves | `method/blocking.md`; `method/polish.md` |

Read the reference for the step the work is in and, for any pose (rig or animation), `method/limits-and-twist.md`.

## Rig ready (before handing it to animation)

**Hard, by script or bench, once per rig version** (quadruped in Houdini: `rig_check.py` covers 1, 2, 3, 4, 6 and 7, and `paw_phase_test.py` covers 5; nothing else is measured by hand):

1. **Rest pose:** all controls at zero give the rest skeleton, within a few hundredths of a mm; an IK leg with reverse foot, up to `rest_residue_ik` of the scale card.
2. **Channels and mirror:** each channel makes one movement; the mirrored request gives the mirrored pose.
3. **No jumps:** sweep test on every derived joint (`method/limits-and-twist.md`, section 6).
4. **Switches**, where the rig has them: the pose stays, both ways, from a rotated pose.
5. **The paw test:** 28 of 28 poses (`method/paw-test.md`). It covers the reverse foot, the reach, the contact, the locks of the legs and the skin of the paws.
6. **Limits** in the table and on the controls.
7. **Handoff record** and `rig_contract.json` written.

Switches and limits are tested by the callback and the evaluated graph. **A real click in the window is needed only once, when a window is open**; a session without a window writes "not clicked" and goes on, and the animation does not wait for it.

**Look, once:** one image with the skeleton and the controls (sizes, pivots, duplicates), and the poses of the planned actions.

**Reported, never holding the animation:** the rest of the skin (volume, stretch, small leaks, folds), influences per vertex, face, export. They belong to milestone B.

The test of each item in the program: `<program>/INDEX.md`, "Rig ready". A defect goes to `<character>/docs/rig_problems.md`.

## Principles

- **Anatomically right first** in the rig's structure (joints, pivots, shapes); in animation, the style decides how much anatomy locks (priority 0). The first alternative is the physically and biologically correct one (real joint, rigid bone). With no reference at hand, look first, preferably at the real animal. Metrics and tests only refine.
- **Measure, do not trust the status.** Programs fail silently. Prove every step with a number or an image. A new metric is checked against the mesh once before it becomes a criterion: a metric built on the wrong axis can look right for a long time, and a fix based on another indirect measure can be wrong too. Only the mesh confirms.
- **Say what was measured and what was estimated.**
- **Show before moving on.** The user corrects with marks on the image and adjusts parameters in the interface.
- **Do not move what is the user's.** The user edits directly in the interface in the middle of the session: re-read the scene state before building on it, and treat the user's edit as the source of truth. Read and keep the keys before writing over them. What this means in each program: `<program>/INDEX.md`.

## Common files

| File | Use |
| --- | --- |
| `scripts/common/check_pose.py` | Mandatory pose checker: range of motion per joint (swing-twist), palm, twist of the limb's skin, continuity, Euler channels, Euler unwrapping. Expects matrices in Houdini's convention (row vector, bone axis = X); in Blender, go through the adapter (`blender/INDEX.md`) |
| `scripts/common/suspicious_angles.py` | V, Z/W bends and broken extremities in chains (world positions), for the second review; with `rest=` it reads each bend against the rest pose and flags a joint folded to the wrong side. Positions only: runs the same in both programs |
| `scripts/common/video_check.py` | Reads a reference video once: first frame against the print, camera, cuts, double step, period, best stride, footfalls, crops with a ruler (`method/generated-reference.md`, section 5). No program needed |
| `scripts/common/paw_phases.py` | The 7 phases of a paw, their starting poses and the pass or fail of each (`method/paw-test.md`). No program needed |
| `scripts/common/range_table.py` | Range-of-motion table of a quadruped from its joint table, with the species or the reference replacing the dog's rows (`method/limits-and-twist.md`, section 3). No program needed |
| `scripts/common/rig_contract.py` | Compares a rig version with the contract of milestone A (controls, channels, zero, rotation order, limits, skeleton): kept or broken |
| `scripts/common/support_check.py` | From heights measured on the still mesh, says whether the model is off the floor, leaning or pitched, or one leg or paw is wrong (`method/anatomy-and-joints.md`, "Support check"). No program needed |
| `scripts/common/scale_card.py` | Converts every distance and speed threshold of the skill to the character's height and fps (`method/scale-and-structure.md`). No program needed |
| `scripts/common/blocking_lib.py` | The arithmetic of blocking and polish: camera, marks, slow factor and retiming, stride and Froude, pose solver, leg reach, curve. No program needed (`method/blocking.md`, "Shared functions") |
| `references/cases.md` | Evidence: what was measured on each rig, what worked and what failed, by body type and program version. For you to consult, not to narrate (see "How to talk about the rules") |

The scripts and templates of each program are listed in `<program>/INDEX.md`. They have the fixed paths and names of the rig they were born in, gathered as constants at the top: copy and adapt.

## Research not yet validated

`research/` holds outside surveys that have not been through a real rig yet: read them as hypotheses, tell the user it is the first application and measure everything. `research/quadrupeds.md` (anatomy, three-bone leg, scapula) and `research/non-humanoids.md` (wings, snakes, insects). What passes the test can move to `references/` (see below) with the program version, and its evidence to `references/cases.md`; what fails leaves the research.

## Maintaining the skill

The skill's own files change only when the user asks for it. Otherwise keep the finding in `<character>/docs/` and propose the change at the end. Nothing of the user's character or project goes into the skill without their ok.

- Each rule lives in one file only; the others point to it. Before adding, look for it and update it there.
- **Method or program:** a rule that holds in any program goes to `method/`, written by role (bone axis, paw control in the air), without node names, API or a specific rig's controls. Mechanics go to `<program>/`, in the file with the same name as the method's, with the section title the method points to. A program without the mechanics yet: "To be proven in <program>", with the starting point.
- A general rule is written for any body. The case that created it goes to `references/cases.md` under a case ID (body type and size, program and version, the numbers, what went right or wrong), and the rule ends with `Evidence: cases.md, <ID>.` Never project names, dates or file versions in the rules.
- A rule that contradicts another: resolve it at once, deleting the old one, never keeping both.
- The state of a specific rig or animation (node names, pending items, numbers) stays in `<character>/docs/`, not here.
