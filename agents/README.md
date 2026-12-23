# Ready subagents (Claude Code)

Custom subagents with short tool lists. A general-purpose subagent starts with the whole tool list on every call. These load only their own tools.

Measured on the same one-command job:

| Subagent | First call |
| --- | --- |
| General-purpose | ~82 thousand tokens |
| File and shell tools only | ~7 thousand tokens |
| File and shell tools plus five Houdini MCP tools | ~16 thousand tokens |

See `references/method/token-budget.md`, rule 1.

| File | Job | Model |
| --- | --- | --- |
| `houdini-worker.md` | a rig or animation job in Houdini (hython, its own process) | Opus (the judgment) |
| `blender-worker.md` | a rig or animation job in Blender (`blender -b` on a copy) | Opus (the judgment) |
| `measurer.md` | a long video reading or marking | Sonnet |
| `reviewer.md` | one independent look at a finished animation | Sonnet |
| `video-reference.md` | the reference video by the recipe | Sonnet |

Web research needs two things. **Search** (finding the pages): the session itself, or a subagent whose tools include the web search. **Reading:** the built-in `web-fetch` type, which starts at ~4 thousand tokens and needs no file here; it opens the addresses in its brief and cannot search.

## Installing

1. Copy the files into the `.claude/agents/` folder of the folder where the sessions run: the character's folder (`token-budget.md`, rule 7). The other option is `~/.claude/agents/`, which makes them available in every folder; that is the user's choice, because it sits outside the character's folder.
2. Install **before** the session that uses them starts. Files that were present when a session started worked. Files added during a session were not tested.
3. **`video-reference.md`:** add the generator's MCP tools to its `tools` line, by their full names as the coordinator sees them, for example the generate, estimate-cost, wait, upload and balance tools of the video server **the user chose** (`SKILL.md`, rule 9). In `houdini-worker.md`, the three `mcp__houdini__` names are of the server used in the tests: change them to yours, or take them out.
4. **Live Blender:** a job that must drive the live Blender (MCP) gets the Blender MCP tools added to its own copy. The live Blender belongs to one context at a time.
5. Call each one by name: `subagent_type: "houdini-worker"`, and so on.
6. **Model:** the rig and animation workers name the main model, not `inherit`, so a coordinator on a cheaper model does not pass its model on to the work that needs the judgment.
