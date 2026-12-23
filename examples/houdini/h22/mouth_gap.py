# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 2 / 7 (Face). Does: measures the gap between the lips at rest (middle of the gap seen from the side, per z,
#   and from the front, per x), for the mouth line.
# Where it goes: execute.
# Change for a new character: RIG_NET, DATA_DIR and the nodes of the low mesh.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Measures the gap between the lips of the half-open mouth of the low mesh (rest pose), to separate what is jaw from what is
head. Rays from the side (x = +-0.3, pointing inward) on a grid of z and y over the mouth, and from the front (z = 0.8, pointing back) on a
grid of x and y: in each column, the rays that pass between the lips hit the skin inside the mouth or a tooth.
The gap of each column goes from the top of the lower lip to the end of the upper lip; its middle is the mouth line.
Writes DATA_DIR/mouth_gap_line.json: side {z: [y_low, y_high]} and front {x: [y_low, y_high]}.
Runs in Houdini (MCP execute)."""
import json

import hou
import numpy as np

DATA_DIR = "$HIP/../rig_data/"  # change: folder for the rig data files (keep the trailing slash)
RIG_NET = "/obj/char_rig"  # change to your rig network
H = hou.text.expandString(DATA_DIR)
NET = RIG_NET + "/"
g = hou.Geometry()
g.merge(hou.node(NET + "mesh_low").geometry())
skel = {p.attribValue("name"): np.array(p.position()) for p in hou.node(NET + "skel_tags").geometry().points()}
CENTER = (skel["jaw_end"] + skel["head_end"]) / 2
BOX = ((-0.05, 0.05), (CENTER[1] - 0.07, CENTER[1] + 0.05), (skel["jaw"][2] - 0.02, skel["head_end"][2] + 0.02))
inside = set()
_p, _n, _u = hou.Vector3(), hou.Vector3(), hou.Vector3()
for pr in g.prims():
    name = pr.attribValue("name")
    if name != "body":
        inside.add(pr.number())          # tooth, gum, eye: everything that is not skin
        continue
    c = sum((v.point().position() for v in pr.vertices()), hou.Vector3()) / len(pr.vertices())
    if not all(lo <= c[i] <= hi for i, (lo, hi) in enumerate(BOX)):
        continue
    nm = pr.normal()
    if g.intersect(c + nm * 0.0005, nm, _p, _n, _u, min_hit=0.0002, max_hit=0.03) >= 0:
        inside.add(pr.number())

ys = np.arange(BOX[1][0], BOX[1][1], 0.001)


def gap(origin, direction):
    hits = []
    for y in ys:
        o = hou.Vector3(*origin(y))
        prim = g.intersect(o, hou.Vector3(*direction), _p, _n, _u)
        hits.append(prim >= 0 and prim in inside)
    hits = np.array(hits)
    if not hits.any():
        return None
    idx = np.nonzero(hits)[0]
    # the longest continuous run of "inside" is the gap
    groups = np.split(idx, np.nonzero(np.diff(idx) > 2)[0] + 1)
    largest = max(groups, key=len)
    return [float(ys[largest[0]]), float(ys[largest[-1]])]


side = {}
for z in np.arange(BOX[2][0], BOX[2][1], 0.003):
    f = gap(lambda y: (0.3, y, z), (-1, 0, 0))
    if f:
        side[round(float(z), 4)] = f
front = {}
for x in np.arange(-0.045, 0.046, 0.003):
    f = gap(lambda y: (x, y, 0.8), (0, 0, -1))
    if f:
        front[round(float(x), 4)] = f
json.dump({"side": side, "front": front}, open(H + "mouth_gap_line.json", "w"), indent=1)
print("side: %d columns, z %.3f..%.3f" % (len(side), min(side), max(side)))
for z in sorted(side)[::3]:
    print("  z %.3f  gap y %.3f..%.3f" % (z, *side[z]))
print("front: %d columns" % len(front))
for x in sorted(front)[::3]:
    print("  x %+.3f  gap y %.3f..%.3f" % (x, *front[x]))
