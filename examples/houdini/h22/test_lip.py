# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 7 (Face). What it does: tests the upper-lip controls, each one alone and all together, measured on the low-res mesh.
# Where it goes: execute.
# New character: RIG_NET and the control names; EXAMPLES_DIR must point to this folder (the script loads rig_bench.py from it).
#   The z limits in the code (0.29, 0.31, 0.385) are positions on the original mesh: measure them on yours.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Test of the upper-lip controls: L_upperLip1..4 at y +1 cm, each one alone, and all of them moving down 8 mm.
Measures on the low-res mesh: skin that moves, the region, how far the upper-lip edge moves (open edge of the mouth
above the mouth line), the lower lip (skin below the line), the loose pieces, the R side and the edge stretch.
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
line = np.array([float(x) for x in NET.node("cap_low_lip").parm("sideLine").eval().split()]).reshape(-1, 2)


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


P0 = mesh({})
piece = np.empty(len(P0), object)
count = {}
for pr in cap.prims():
    ids = [v.point().number() for v in pr.vertices()]
    for i in ids:
        piece[i] = pr.attribValue("name")
    if pr.attribValue("name") == "body":
        for i in range(len(ids)):
            e = tuple(sorted((ids[i], ids[(i + 1) % len(ids)])))
            count[e] = count.get(e, 0) + 1
E = np.array(list(count))
is_open = np.array(sorted({i for e, c in count.items() if c == 1 for i in e}))
skin = piece == "body"
mouthHeight = np.interp(P0[:, 2], line[:, 0], line[:, 1])
upper = P0[:, 1] >= mouthHeight - 0.001
edge = is_open[upper[is_open] & (P0[is_open, 0] > 0.01)]
lower = skin & ~upper & (P0[:, 2] > 0.29)
L0 = np.maximum(np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1), 1e-9)
for k in (1, 2, 3, 4):
    d = np.linalg.norm(mesh({"L_upperLip%d_t" % k: (0, 0.01, 0)}) - P0, axis=1) * 1000
    m = (d > 1) & skin
    print("L_upperLip%d y +1 cm: skin >1 mm %d | z %.3f-%.3f y %.3f-%.3f | edge moves up to %.1f mm (z %.3f) | lower lip %.2f | pieces %.2f | R side %.2f" % (
        k, m.sum(), P0[m, 2].min(), P0[m, 2].max(), P0[m, 1].min(), P0[m, 1].max(), d[edge].max(), P0[edge[d[edge].argmax()], 2],
        d[lower].max(), d[~skin].max(), d[skin & (P0[:, 0] < -0.01)].max()))
P = mesh({"L_upperLip%d_t" % k: (0, -0.008, 0) for k in (1, 2, 3, 4)})
r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
d = np.linalg.norm(P - P0, axis=1) * 1000
inside = edge[(P0[edge, 2] > 0.31) & (P0[edge, 2] < 0.385)]
print("all 4 down 8 mm: edge between z 0.31 and 0.385 moves %.1f-%.1f mm | lower lip %.2f | edges p1 %.2f p99 %.2f worst %.2f/%.2f, outside 0.6-1.6: %d" % (
    d[inside].min(), d[inside].max(), d[lower].max(), np.percentile(r, 1), np.percentile(r, 99), r.min(), r.max(), ((r < 0.6) | (r > 1.6)).sum()))
