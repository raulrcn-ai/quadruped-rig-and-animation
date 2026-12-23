# Token budget: contexts, subagent types and reads

What a session costs, and how to keep the same work cheaper. It matters most in autonomous mode, where several sessions and subagents run at once (`method/sessions-and-autonomy.md`).

**Estimate to plan with (weighted tokens, one program):** a rig, ~5–8 million; one walk from a marked reference to an approved blocking, ~3–5 million; reading and marking a new video, ~2 million more. Estimates from three rounds on one character: replace them as rounds are measured.

## How the cost adds up

- **Each call rereads the whole context** (from the cache, but still paid). The cost of a job is about **number of calls × context size**. A call at 350 thousand tokens costs about three times one at 120 thousand.
- **Every context has a floor** before it does anything: the system prompt, the tool list, the MCP tools and their instructions, the memory and project instruction files, the list of skills. Measured: 100–128 thousand tokens for a session and for a general-purpose subagent, in an environment with several MCP servers and a large memory file. The floor is paid on every call of every context.
- **Contexts grow fast in this work.** Bench output, battery tables, images and video readings pile up: a rig or animation session went from the floor to 300–366 thousand in 25 minutes. Compaction came near the top of the window and brought it back only to ~150 thousand, and it reached 300 thousand again in about 13 minutes.
- **Parallel contexts spend a usage window fast.** 6 sessions and up to 6 subagents at once spent about a fifth of a 5-hour usage window in 16 minutes.
- **Where it goes.** In one full round (two programs, rig to blocking E6): rig ~40%, one animation with its reference video ~50%, coordination ~9%. The rig is paid once and serves every clip after it; the animation is paid again for each clip. A saving in the animation repeats in every clip.
- Evidence: cases.md, RAC.

## Rules (measured)

1. **The lightest subagent type that does the job.**
   - Web research: search first (the session, or a light subagent with the web search in its tools), then send the addresses to a type that only reads pages (in Claude Code, `web-fetch`; it **cannot search**: asked to, it comes back with nothing and the research is done again in an expensive context). It started at ~4 thousand tokens, against ~102 thousand for a general-purpose subagent. A research of 10–20 searches cost 10–20 times less.
   - **A custom subagent with a short tool list** for any job that runs scripts or the program. In Claude Code, it is a file in the working folder's `.claude/agents/` with:
     - `name` and `description`;
     - `tools` (only the job's tools: Bash, Read, Write, Edit, Grep, Glob, and the program's MCP tools by name);
     - `model`.

     It loads only those tools. Measured on the same one-command job: a general-purpose subagent started at ~82 thousand tokens, a custom one with file and shell tools at ~7 thousand, one that also had five Houdini MCP tools at ~16 thousand. In one animation test the floor was ~57% of the whole cost.
   - Ready files: `agents/` of this skill (`agents/README.md`: `houdini-worker`, `blender-worker`, `measurer`, `reviewer`, `video-reference`). They go in the folder where the coordinator runs (the character's folder, rule 7) before it starts. Add `Agent` to `tools` only for a subagent that must open its own subagents, and the generator's tools only for the video job.
   - General-purpose only when no custom agent fits the job.
   - Evidence: cases.md, RAC.
2. **Reviewer and measurement subagents on a cheaper model.** The review is running scripts and comparing numbers with frozen criteria. In one test a reviewer on a cheaper model reran every check in its own process and gave a full verdict. The rig and the animation, where the judgment is, keep the main model. Evidence: cases.md, RAC.
3. **One research per topic per character.** Before searching, read `<character>/docs/research/`. The coordinator orders the species research (gait, range of motion, body sway) once, at the start, and every session reads the file. In one test the same gait was searched in four contexts (two animations, a rig, the reference video). Evidence: cases.md, RAC.
4. **Wait for a long job in one call.**
   - A generation, a render or a long cook: one wait with the longest timeout the tool allows, or a background command that wakes the session when it ends.
   - Never short polls: each poll rereads the whole context. In one test, 10 polls of 15 s, at ~200 thousand tokens each, waited for two videos.
   - Evidence: cases.md, RAC.
5. **Search long reference files, do not read them whole.** `references/cases.md` has ~140 thousand characters (several tens of thousands of tokens): look up the case ID or the section a rule names (grep, or a read with offset and limit). A full read stays in the context for the rest of the session; in an earlier round a rig session spent about 144 thousand tokens rereading skill files after its compactions. Evidence: cases.md, RAC ("Sessions, self-approval and parallel work").
6. **Long output goes to a file**, and only a few lines come back into the conversation: bench results, batteries, contract dumps, video measurements (`method/sessions-and-autonomy.md`, section 1).
7. **Sessions open in the character's folder**, not in a folder that carries another project's instruction and memory files. Those files ride on every call. Measured: the first call was ~104 thousand tokens in a clean folder and ~127 thousand in a folder with a large memory index and project instructions. Evidence: cases.md, RAC.
8. **Per-folder settings: what reaches a session.** In the Claude desktop app, a session that a coordinator opens in a folder receives the `env` of that folder's `.claude/settings.json`. Measured: `CLAUDE_CODE_AUTO_COMPACT_WINDOW` arrived in the session's shell; the folder next to it, without the file, had none.
   - The claude.ai connectors (the account's web connectors) are **not** removed per folder. Neither `disableClaudeAiConnectors: true` nor `env.ENABLE_CLAUDEAI_MCP_SERVERS = "false"` changed them: ~21 thousand tokens per call in both cases, the same as the folder without settings. The app loads them itself.
   - Their only switch is the account's, which applies to every session and chat. Turning a connector off is the user's decision: list the unused ones and their cost per call, and ask. Do not plan on removing them per session.
9. **Read the reference video once per clip, and mark only after the reading.**
   - The reading (loop and stride chosen, footfalls, physics) comes first; the skeleton marking starts when the stride is chosen, on that stride only. In one test two marking subagents started in parallel with the reading and had their range changed halfway; the two cost about 12% of the whole round.
   - The reading and the marks go to files next to the video (`video_reading.md`, `keypose_marks.json`). Any later job on the same clip reads them. In one test a second program animating the same clip read and marked the video again, on another stride: ~7 million weighted tokens that the first program's files would have saved. Rare outside tests, but check `docs/` before reading a video. Evidence: cases.md, RAC.
10. **Open a session or subagent only when its inputs exist.**
    - An animation needs the rig of milestone A and the reference video. Sessions opened at the start sat idle for two hours; what they did meanwhile repeated the species research (rule 3).
    - A context that waits survives a pause badly: after a stop longer than the cache life (5 minutes or 1 hour, as the cache is set; one hour in the test measured here), every context rewrites itself whole on its next call. In one test six contexts paid 115–253 thousand tokens each at once on resume (cases.md, RAC).
    - In autonomous mode, rig and animation run as background subagents of the coordinator: the app may not let the coordinator open a session later (`method/sessions-and-autonomy.md`, section 1).
11. **Heavy steps in subagents keep every context small.** Who gets a context of its own: `method/sessions-and-autonomy.md`, section 1. Each one returns a few lines:
    - the video and its reading;
    - a long marking or measuring job, only above ~20 crops;
    - the animation;
    - the review.

    Measured on one animation (reference video to blocking E6, Houdini), against the same job done in big sessions: median context 113–147 thousand instead of ~250 thousand, weight per call −28%, total −50%, the same one review round. Evidence: cases.md, RAC.
12. **Cap long contexts: with a small floor, compaction pays.**
    - **How compaction works:** a context compacts near ~80% of its window and comes back to its floor plus a summary. Then it rewrites that whole context in the cache. Writing costs 1.25 times the input price with the 5-minute cache and 2 times with the 1-hour cache; reading costs 0.1. So a rewrite costs **12.5 times a read (5-minute cache) or 20 times (1-hour cache)**: check which one the sessions use.
    - **When it pays back:** after (rewrite × 12.5, or × 20 with the 1-hour cache) ÷ (tokens dropped) calls. The floor decides this:
      - **Floor near 100 thousand** (general-purpose subagent): 120 thousand rewritten for 40 thousand dropped takes ~37 calls (~60 with the 1-hour cache). A 200 thousand window made an animation subagent compact every ~13 calls, and the cache writes were 44% of its cost.
      - **Floor of 24–35 thousand** (a ready subagent type, rule 1): about 45 thousand rewritten for 100 thousand or more dropped takes ~5 calls (~9 with the 1-hour cache).
    - **Measured on the same polish job,** one character, 94 and 93 calls:
      - **200 thousand window:** 6 compactions, median context 136 thousand, 3.13 million weighted, ~33 thousand per call.
      - **App's default window:** no compaction, median 251 thousand, peak 347 thousand, 3.71 million weighted (+19%), ~40 thousand per call. This although its floor was 55 thousand smaller.
      - On the blocking (58–77 calls), the two settings cost the same per call (~34 thousand).
    - **The rule:**
      - For a long job, propose to the user to set the window to ~200 thousand for the session and its subagents (the folder's `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, rule 8; in one test it reached the subagents too: cases.md, RAC). A short job never reaches the window, so the setting costs it nothing.
      - Or end the context near ~150 thousand and hand the state to a fresh subagent (method under test, item 1).
      - Splitting roles (rule 11) stays the first measure.
    - Evidence: cases.md, RAC.

## METHOD UNDER TEST

**Status: not measured as a change.** Each item below comes from the numbers above, but none was tried and measured on its own yet. Apply them, record the calls and the context per call, and move what holds up to "Rules".

1. **Context ceiling per session: ~150 thousand tokens, for the rig.** The animation is measured (rule 11). For the rig, still to measure:
   - A session that passes the ceiling writes its state (`docs/notes.md` and the step's files) and sends the next heavy step to a fresh subagent, which reads only that step's reference and files and returns a few lines.
   - From the start, the test bench and pose batteries and the skin measurements go to subagents.
   - To measure: median context and weight per call of a rig, against the rig sessions of cases.md, RAC (median 238–272 thousand, peak 364–366 thousand).
2. **A smaller floor: the user's MCP servers per folder.**
   - The folder part is a rule now (rule 7) and the claude.ai connectors cannot be removed per folder (rule 8).
   - Still untested: `disabledMcpServers` in the folder's entry of the user's `~/.claude.json`, to leave out the locally configured servers the job does not use (the other program, image servers): ~4–5 thousand tokens per call here. That file is outside the character folder, so the user enables it.
   - To measure: the first call of a session with and without the entry.
3. **Ready scripts for the recurring jobs.**
   - In every test the video subagent wrote its scripts again: the capture suit, the print measurement, the video check (`method/generated-reference.md`, section 5), the paw crop sheets, the loop finder and the footfall table. In one test it took 70 calls.
   - They are in the skill now: `scripts/houdini/reference_print.py` and `scripts/common/video_check.py`, one call each, with a few lines back. To measure: the calls of the next video job.
   - The marking reads crops of the paws and joints, not whole frames. One marking subagent read 74 whole frames and reached 365 thousand tokens.
4. **One program at a time** when a usage window limits the work: the second program starts when the first reaches its stop point. Same total, but no stop halfway through a turn when the window runs out.
5. **The one who delivers runs the reviewer's check first.**
   - The reviewer's scripts live with the criteria, and the delivering session runs them before it marks the work "ready for review": the range sweep of the rig against the limits table at milestone A; at E5 of the blocking, the contact of the claw or toe tip with the ground on every frame, from the deformed mesh (`method/polish.md`, "Skin against the ground").
   - The reviewer then confirms instead of finding. In one test two reviews sent the work back for items such a check finds (44 poses out of the limits table; a claw under the ground that the E5 passed). Each round trip cost ~4–5 million weighted tokens.
   - To measure: review rounds per delivery, against the last test.
6. **A lean coordinator.** It routes messages, decides on the short reports and keeps near the floor; reading long files and measuring go to a subagent. In one test a coordinator ran at a median of ~270 thousand tokens. To measure: its median context and its share of the round.
