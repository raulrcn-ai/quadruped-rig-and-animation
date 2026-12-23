# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 7 (Face). What it does: tests the tongue: where the tip goes, crossing with the teeth (by rays), stretch.
# Where it goes: execute.
# New character: RIG_NET and the tongue1..4 chain; EXAMPLES_DIR must point to this folder (the script loads rig_bench.py from it).
#   Piece names are those of the mesh: "tooth_lower" = lower teeth.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Tongue test: poses of the tongue1..4 chain measured on the low-res mesh: where the tip goes, whether the tongue
crosses the lower teeth (tongue points inside the volume of the teeth, by rays), whether the skin around it moves, and
the stretch of the tongue edges.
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
PIECE = NET.node("cap_low_tongue").parm("tonguePiece").eval()   # name of the tongue piece (a generator may give it a wrong name)
POSES = {
    "rest": {},
    "tucked in (root -1 cm)": {"tongue1_t": (-0.01, 0, 0)},
    "sticks out (root +4 cm)": {"tongue1_t": (0.04, 0, 0)},
    "out and curled (+4 cm, 20° on each)": {"tongue1_t": (0.04, 0, 0), "tongue2_r": (0, 0, 20), "tongue3_r": (0, 0, 20), "tongue4_r": (0, 0, 20)},
    "out, hanging (+5 cm, 25° at the root)": {"tongue1_t": (0.05, 0, 0), "tongue1_r": (0, 0, 25), "tongue3_r": (0, 0, 20), "tongue4_r": (0, 0, 25)},
}


def deform(parms):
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
    return out


name = np.empty(len(cap.points()), object)
edges = {}
for pr in cap.prims():
    ids = [v.point().number() for v in pr.vertices()]
    for i in ids:
        name[i] = pr.attribValue("name")
    if pr.attribValue("name") == PIECE:
        for i in range(len(ids)):
            edges[tuple(sorted((ids[i], ids[(i + 1) % len(ids)])))] = 1
E = np.array(list(edges))
tongue = name == PIECE
others = ~tongue
geo0 = deform({})
P0 = np.array(geo0.pointFloatAttribValues("P")).reshape(-1, 3)
L0 = np.maximum(np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1), 1e-9)
tip = np.where(tongue)[0][np.argmax(P0[tongue, 2])]
for label, parms in POSES.items():
    geo = deform(parms)
    P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
    # lower teeth of the pose: tongue points inside their volume (a ray towards +y crosses an odd number of faces)
    teeth = hou.Geometry()
    teeth.merge(geo)
    teeth.deletePrims([pr for pr in teeth.prims() if pr.attribValue("name") != "tooth_lower"])
    inside = 0
    for i in np.where(tongue)[0][::3]:
        crossed, origin = 0, hou.Vector3(*P[i])
        for _ in range(8):
            hp, nn, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
            if teeth.intersect(origin, hou.Vector3(0, 1, 0), hp, nn, uvw, min_hit=0.0002, max_hit=0.2) < 0:
                break
            crossed += 1
            origin = hp + hou.Vector3(0, 0.0003, 0)
        inside += crossed % 2
    r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
    d = np.linalg.norm(P - P0, axis=1) * 1000
    print("%-38s tip at z %.3f y %.3f | tongue in the lower teeth: %d pts (1/3 sampled) | the rest moves %.2f mm | tongue edges %.2f-%.2f" % (
        label, P[tip, 2], P[tip, 1], inside, d[others].max(), r.min(), r.max()))
