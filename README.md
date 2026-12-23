# Quadruped rig and animation

An AI agent skill for rigging and scripted animation of **four-legged animals and creatures** in **Houdini** (KineFX, APEX) and **Blender** (armature, bones). It covers paws and hooves, animals that also stand up on two legs, tentacles, tails and animal faces.

> **The animation comes from a reference video. The skill does not invent motion.** The rig needs no video; the animation does: you bring a video of the animal doing the action, and Claude reads the angles, the timing and the footfalls from it.
>
> **If the video is AI-generated, any clip will not do.** The way that was tested:
> 1. build the rig first;
> 2. take a picture of your own rigged model: side view, still camera, one color per leg (Houdini has a script for it; in Blender, Claude writes it);
> 3. use that picture as the first and last frame of the generation;
> 4. check the video before animating: some come out unusable, so plan for more than one try.
>
> The video generator is yours to choose and is not included. It may cost money.
>
> **Filmed video** may work, but no test with one is on record. A clear side view with all four paws visible is the closest to what was tested.

**Not for humanoids:** only pieces of a humanoid rig were tried, never a whole one with an animation. Wings, snakes and insects have research notes and no tested rig.

**Only tested in Claude** (Claude Code), with Opus 5.5 and Opus 5.6. The skill is Markdown and scripts, so another agent or model may be able to use it, but nobody has tried: the text below says Claude because that is where it was tested.

It walks Claude through the whole path. By default the rig is built in one go and you see it at the end, with images and numbers; ask for it step by step and Claude stops at each one:

1. scope (body type, actions, target, realistic or cartoon style);
2. checking the model's anatomy against the real animal;
3. skeleton, joint orientation, skin and weights;
4. FK, IK/FK switches that keep the pose, full reverse foot, spaces, controls and limits;
5. testing the rig by script (every control, every phase of the step on each paw);
6. blocking key poses from the reference video, polish and export.

## Install

In Claude Code, copy the `quadruped-rig-and-animation` folder into your skills folder, or clone it there:

- all projects: `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`);
- one project only: `<project>/.claude/skills/`.

```
git clone https://github.com/raulrcn-ai/quadruped-rig-and-animation.git ~/.claude/skills/quadruped-rig-and-animation
```

Optional: copy the files of `agents/` to `~/.claude/agents/`, for the roles Claude can hand out (a worker for each program, a measurer, a reviewer, a video reference).

Then start a new Claude Code session. The skill loads by itself when you talk about rigging or animating an animal or creature; you can also ask for it by name.

## What you need

- An AI agent that reads skills and runs scripts. Only Claude Code was tested, with Opus 5.5 and 5.6.
- To let Claude drive the program live: an MCP server for Houdini or for Blender. Without one, Claude can still write the scripts for you to run.
- To animate: a reference video of the action (see the box at the top).
- **No AI generator is included or recommended.** If you want a generated model or reference video, Claude asks which service you use, or researches the current options with you, and shows the price before each generation. The model can come from any source.
- Python 3 with `pip install numpy pillow opencv-python matplotlib`, and `ffmpeg` on the PATH for the movies.
- `hython` (Houdini) or `blender` on the PATH, or give Claude the full path.

Measured on Houdini 21 and 22 (22.0.466) and Blender 5.2 (5.2.2). Other versions may need the checks again.

## Layout

| Folder | What is in it |
| --- | --- |
| `SKILL.md` | The entry point: method, priorities, rules, workflow, rig-ready checklist |
| `references/method/` | Rules that hold in any program, written by role (bone axis, paw control) |
| `references/houdini/`, `references/blender/` | The mechanics of each program, with files named like the method's |
| `references/cases.md` | Evidence: what was measured on the rigs this skill was built on, by body type and program version |
| `examples/houdini/` | Houdini Python SOPs, VEX and test scripts that worked on real rigs |
| `examples/blender/horse_trot/` | The input files of a horse trot made in Blender, with the order of the commands |
| `scripts/` | The rig builder, the tests, the pose checker and helpers (common, Houdini, Blender) |
| `agents/` | Optional subagent roles |
| `research/` | Outside research not yet proven on a rig: hypotheses |

## What has been tried

| | Houdini | Blender |
| --- | --- | --- |
| Paws with toes (dog, fox, raccoon) | rig and walk; paw test on the fox and the raccoon | rig and walk by hand-written scripts; **no ready script for the paw test and the step cycle** |
| Hoof (horse) | rig, paw test, trot with polish | rig, skin, paw test, trot with polish (scripts included) |

Known gaps:

- After the hoof was added to the Houdini scripts, the fox was rebuilt from zero and passed (rig, paw test, blocking). The raccoon was not run again.
- The Blender clip check reports the speed of the joints and does not judge it. Look at the movie at the touch.
- No check judges a bulge on the trunk or the chest. `region_skin.py` measures a region, but the version with the best numbers was not the best looking one: look at the frames.
- The Blender horse rig has IK legs only, and no jaw. Its controls have shapes (`control_shapes.py`), checked in rendered pictures, not by hand in the viewport.
- Marking the joints on the reference video has a method (`references/method/generated-reference.md`, section 7) and no ready script: Claude writes the color reader for each video. Look at the marks before animating.
- `prep_model.py` can misread the direction and the withers of an animal with a raised neck: check `model.json`. `video_check.py` can pick a stretch where the animal stands still: check the frames it proposes.

## Good to know

- The examples are templates, not plug-in tools. Joint names, network paths and some measured values belong to the rig each was written for; paths are gathered as constants at the top of each file. Copy, adapt and measure again.
- The scripts in `scripts/` have been run on real characters; of the files in `examples/houdini/`, `h22/README.md` says which ones were run again after the translation, and how.
- Autonomous mode opens several sessions and subagents at once, and each call rereads its whole context. On a usage plan this spends a 5-hour window fast. Run the sessions in the character's folder, and see `references/method/token-budget.md` (rules 7 and 8: what a folder's settings can and cannot remove from each call).
- Instructions that were measured say so and name the program version. Claude is told to test the others, or confirm them with a source, before relying on them.
- The scripts write next to the character's config and never save over the scene they open. `build_quadruped.py` rewrites its tables; the old ones stay as `_previous.json`.

## License

MIT, see `LICENSE`.
