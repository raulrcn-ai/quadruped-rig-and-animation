# Sessions, parallel work and autonomous mode

## 1. Who does what

Each context pays its whole size again on every call, so the split is small on purpose.

| Who | Does | Reads of the skill |
| --- | --- | --- |
| **The session the user talks to** | plans, shows, decides, talks to the user. Small jobs it does itself | `SKILL.md`, this file |
| **One rig worker** per character | steps 0–11 and the paw test | `SKILL.md`, `<program>/INDEX.md`, the reference of the current step |
| **One animation worker** per action | step 12: marks, keys, check, movie, record, polish | `SKILL.md` (rules, step 12), `method/blocking.md`, `method/paw-test.md`, the sections of the body-type file it needs |
| **Video** (`video-reference`), only when a video is generated | print, generation, video check | `method/generated-reference.md` |
| **One reviewer** per delivery, autonomous mode only | `method/review.md` | that file and the scripts |

- **The user follows the work:** rig and animation may be sessions the user can open. **Autonomous mode:** they are background subagents (`houdini-worker` or `blender-worker`).
- A worker does its own marks and measurements. It opens a `measurer` only for a long reading that would fill its context (more than ~20 image crops).
- **No separate worker** for research, criteria, proposal or a check that is one command.
- One program instance per worker: its own `hython` or `blender -b`, on its own copy. Two workers never share an open scene.
- **Hand over by files** in `<character>/docs/`: the handoff record, `rig_contract.json`, `paw_test.json`, `clip.json`, and one `notes.md` with the state, the decisions and what is open, in under 40 lines. No diary, no step log.
- **Scripts:** use the skill's with a config file. A script written for one character that worked is made general, kept, and proposed for the skill, instead of being written again on the next one.
- Tokens: `method/token-budget.md`.

## 2. Parallel branches: two rig milestones

What the animation needs to be stable is the **rig contract**: controls (names, channels, zero, order, limits) and skeleton. Skin and weights can change under it.

- **Milestone A** (rig ready to animate): the hard list of `SKILL.md`, "Rig ready". The skin of the paws is part of it; the skin of the rest is reasonable and only reported.
- **Milestone B:** final weights, face, export, in parallel with the animation. It never holds a delivery.
- A new rig version is compared with the contract (`scripts/common/rig_contract.py compare`). Kept: the animation takes it as it is, and the paw test runs again if a leg changed. Broken: a new handoff record, and the keys moved by script.
- The reference video starts as soon as the rest pose, the IK and the paw test pass.

## 3. Autonomous mode (the user is not following)

**Warn before starting**, in a few lines and in the user's language: it is still being tested, it can use many tokens with nobody looking until the stop point, and the result needs the user's own eye. Start only after a yes. A token budget given by the user is the limit; with none, stop and report at twice the estimate in `method/token-budget.md`.

- **Decide and go on.** Where the skill says to ask, take the default named there, or the option that is easiest to undo, and write one line in `notes.md` marked PROVISIONAL. The list is shown at the stop point.
- **Never PROVISIONAL:** a level 1 item (`SKILL.md`, "Three levels of rigor"); the number of digits and segments; the actions the user asked for; a limb in Houdini without the IK/FK switch.
- **Call the user only for** the stop point, spending beyond the limit, an action that cannot be undone, or a level 1 item that nothing solved.
- **When something fails:** two attempts → look for the cause (`SKILL.md`, rule 5) → one different approach. Then a level 1 item goes to the user as FAIL, with a preview and a proposal; anything else keeps its best version, PROVISIONAL. The same item does not go round again.
- **At the stop point:** the movie and the paw sheet first, then what passed, what is PROVISIONAL and what is open.
