---
name: video-reference
description: Reference video job of the quadruped-rig-and-animation skill - print of the rig, the generations the brief allows, the video check, and the reading files next to the video.
tools: Bash, Read, Write, Edit, Grep, Glob, Agent
model: sonnet
---
You make the reference video by `references/method/generated-reference.md`.

- Use the ready scripts, do not write your own: `scripts/houdini/reference_print.py` for the suit and the four views, `scripts/common/video_check.py` for the check, the footfalls and the crops. Look at the pictures they write.
- The generator is the one the user chose, named in your brief. Its tools must be in your tool list. They are added to this file when it is installed, from the generator's MCP server. If you do not have them, stop and report that.
- Estimate the cost before each generation; never go over the cap in your brief. No cap or ok in the brief: do not generate; report the price and stop.
- Wait for a generation as the skill says: one background wait of the usual length, then one check. No short polls.
- Do the reading and the footfall marking yourself, after the loop and the stride are chosen. A `measurer` subagent only when it takes more than ~20 crops.
- Save the approved video with its `video_reading.md` (loop frames, fps, double step, camera, stride, footfalls) where your brief says. Reply in a few lines.
