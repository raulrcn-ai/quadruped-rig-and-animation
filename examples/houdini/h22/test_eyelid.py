# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 7 (Face). What it does: tests the eyelids: a grid of rays from the front over the eye, how many hit the
#   eyeball before the skin, per pose.
# Where it goes: execute, with args = [rig network, poses...].
# New character: the mesh and eye node names; EXAMPLES_DIR must point to this folder (the script loads rig_bench.py from it).
#   Piece names are those of the mesh: "body" = body skin, "eye_L" = left eyeball.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Eyelid test: for each pose (Z rotation of the eyelids of the L eye), measures on the low-res mesh:
  - eye showing: fraction of the rays coming from the front, on a grid over the eye opening, that hit the eyeball or
    the cornea before the skin (0 = closed);
  - skin inside the eyeball: skin points with eyelid weight that sit inside the eyeball radius (measured on the mesh)
    in front of the eye;
  - stretch of the skin edges that move.
args: [network] [pose in degrees: upper,lower ...]. Runs in Houdini (MCP execute). Does not change the scene."""
import runpy
import sys

import hou
import numpy as np

EXAMPLES_DIR = "<path-to-skill>/examples/houdini/h22"  # change to where this skill is installed
args = globals().get("args") or sys.argv[1:]
NET = hou.node(args[0])
POSES = [tuple(float(x) for x in a.split(",")) for a in args[1:]] or [(0, 0), (30, 10), (60, 25)]
B = runpy.run_path(EXAMPLES_DIR + "/rig_bench.py", run_name="lib")
G, J, REST = B["load"](NET.path() + "/rig_controls")
# adjusted rest shape (cap_low_shape: a hand sculpt plus an eye adjustment), or the capture directly without it
cap = (NET.node("cap_low_shape") or NET.node("cap_low_fix")).geometry()
remainder = NET.node("skel_tags").geometry()
VERB = hou.sopNodeTypeCategory().nodeVerb("bonedeform")
SK = {p.attribValue("name"): np.array(p.position()) for p in remainder.points()}
center = SK["L_eye"]
# eyeball radius measured on the mesh (the eye adjustment may have made the eye bigger)
_globe = np.array([v.point().position() for pr in cap.prims() if pr.attribValue("name") == "eye_L" for v in pr.vertices()])
GLOBE_RADIUS = float(np.median(np.linalg.norm(_globe - center, axis=1)))
gaze = SK["L_eye_end"] - center
gaze /= np.linalg.norm(gaze)
upper = np.array([0, 1.0, 0]) - gaze[1] * gaze
upper /= np.linalg.norm(upper)
side = np.cross(gaze, upper)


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
count = {}
for pr in cap.prims():
    ids = [v.point().number() for v in pr.vertices()]
    for i in ids:
        name[i] = pr.attribValue("name")
    if pr.attribValue("name") == "body":
        for i in range(len(ids)):
            e = tuple(sorted((ids[i], ids[(i + 1) % len(ids)])))
            count[e] = 1
E = np.array(list(count))
weight = np.array(cap.pointFloatAttribValues("eyelidWeight"))
P0 = np.array(deform({}).pointFloatAttribValues("P")).reshape(-1, 3)
L0 = np.maximum(np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1), 1e-9)
# grid of rays from the front over the opening (3 cm square around the centre, in the side x up plane)
grade = [(a, b) for a in np.linspace(-0.014, 0.014, 29) for b in np.linspace(-0.014, 0.014, 29)]
for upperDegrees, lowerDegrees in POSES:
    geo = deform({"L_lidUpper_r": (0, 0, upperDegrees), "L_lidLower_r": (0, 0, lowerDegrees)})
    P = np.array(geo.pointFloatAttribValues("P")).reshape(-1, 3)
    eye, total = 0, 0
    for a, b in grade:
        origin = center + gaze * 0.06 + side * a + upper * b
        hp, nn, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
        prim = geo.intersect(hou.Vector3(*origin), hou.Vector3(*(-gaze)), hp, nn, uvw, min_hit=0.0, max_hit=0.1)
        if prim < 0:
            continue
        # only count a ray that, without skin, would hit the eyeball (it is inside the eye outline)
        if np.linalg.norm(np.cross(np.array(hp) - center, gaze)) > 0.0105 and geo.prim(prim).attribValue("name") == "body":
            continue
        total += 1
        if geo.prim(prim).attribValue("name") != "body":
            eye += 1
    inside = (weight > 0.05) & (np.linalg.norm(P - center, axis=1) < GLOBE_RADIUS) & ((P - center) @ gaze > 0)
    r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / L0
    moving = np.linalg.norm(P - P0, axis=1)[E].max(1) > 0.0003
    print("upper %5.1f°, lower %5.1f°: eye showing %3.0f%% | skin inside the eyeball %d | edges that move %d, p99 %.2f worst %.2f/%.2f" % (
        upperDegrees, lowerDegrees, 100.0 * eye / max(total, 1), inside.sum(), moving.sum(),
        np.percentile(r[moving], 99) if moving.any() else 1, r[moving].min() if moving.any() else 1, r[moving].max() if moving.any() else 1))
