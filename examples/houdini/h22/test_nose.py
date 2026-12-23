# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 7 (Face). What it does: tests the nose control: how far the tip moves and what else moves.
# Where it goes: execute.
# New character: RIG_NET and the names; EXAMPLES_DIR must point to this folder (the script loads rig_bench.py from it).
#   Piece names are those of the mesh: "body" = body skin, "eye_*" = eyeballs, "cornea_*" = corneas.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Test of the nose control: poses of nose (rotation and translation) measured on the low-res mesh: how far the tip of
the nose moves, what else moves (lower lip, pieces, eyes, skin more than 4 cm from the tip) and the stretch of the
skin edges.
args: [network]. Runs in Houdini (MCP execute). Does not change the scene."""
import runpy
import sys

import hou
import numpy as np

EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
RIG_NET = "/obj/char_rig"  # change to your rig network
args = globals().get("args") or sys.argv[1:]
NET = hou.node(args[0] if args else RIG_NET)
B = runpy.run_path(EXAMPLES_DIR + "/rig_bench.py", run_name="lib")
G, J, REST = B["load"](NET.path() + "/rig_controls")
cap = NET.node("cap_low_fix").geometry()
remainder = NET.node("skel_tags").geometry()
VERB = hou.sopNodeTypeCategory().nodeVerb("bonedeform")
SK = {p.attribValue("name"): np.array(p.position()) for p in remainder.points()}
line = np.array([float(x) for x in NET.node("cap_low_nose").parm("sideLine").eval().split()]).reshape(-1, 2)


def mesh(parms):
    sk = hou.Geometry()
    sk.merge(remainder)
    Wm = B["pose"](G, J, parms)
    for p in sk.points():
        m = Wm.get(p.attribValue("name"))
        if m is not None:
            p.setPosition(m.extractTranslates())
            p.setAttribValue("transform", hou.Matrix3(m).asTuple())
    out = hou.Geometry()
    VERB.execute(out, [cap, remainder, sk])
    return np.array(out.pointFloatAttribValues("P")).reshape(-1, 3)


name = np.empty(len(cap.points()), object)
edges = {}
for pr in cap.prims():
    ids = [v.point().number() for v in pr.vertices()]
    for i in ids:
        name[i] = pr.attribValue("name")
    if pr.attribValue("name") == "body":
        for i in range(len(ids)):
            edges[tuple(sorted((ids[i], ids[(i + 1) % len(ids)])))] = 1
E = np.array(list(edges))
P0 = mesh({})
skin = name == "body"
lower = skin & (P0[:, 1] < np.interp(P0[:, 2], line[:, 0], line[:, 1]) - 0.004) & (P0[:, 2] > 0.3)
tip = np.argmax(np.where(skin & (np.abs(P0[:, 0]) < 0.003), P0[:, 2], -1))
far = skin & (np.linalg.norm(P0 - P0[tip], axis=1) > 0.04)
eyes = np.isin(name, ["eye_L", "eye_R", "cornea_L", "cornea_R"])
L0 = np.maximum(np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1), 1e-9)
for label, parms in (("down 15°", {"nose_r": (0, 0, 15)}), ("up 15°", {"nose_r": (0, 0, -15)}),
                      ("side 15°", {"nose_r": (0, 15, 0)}), ("push 5 mm (t.x)", {"nose_t": (0.005, 0, 0)}),
                      ("raise 5 mm (t.y -)", {"nose_t": (0, -0.005, 0)})):
    P = mesh(parms)
    d = np.linalg.norm(P - P0, axis=1) * 1000
    r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
    moving = np.linalg.norm(P - P0, axis=1)[E].max(1) > 0.0003
    mv = P[tip] - P0[tip]
    print("%-20s tip moves %.1f mm (x %+.1f y %+.1f z %+.1f) | lower lip %.2f | pieces %.2f (eyes %.2f) | skin >4 cm from the tip %.2f | edges p99 %.2f worst %.2f/%.2f" % (
        label, d[tip], mv[0] * 1000, mv[1] * 1000, mv[2] * 1000, d[lower].max(), d[~skin].max(), d[eyes].max(), d[far].max(),
        np.percentile(r[moving], 99), r[moving].min(), r[moving].max()))
