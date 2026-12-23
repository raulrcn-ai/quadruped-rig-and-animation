# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 2 (Check). Does: clearance to the skin with 6 rays from each joint.
# Where it goes: execute.
# Change for a new character: RIG_NET and the skin and skeleton nodes.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Clearance to the skin: for each joint, rays in 6 directions against the body.
# Inside = all 6 rays hit the skin. Clearance = smallest distance. Tips (*_end) and eyes stay out of the test.
import hou, numpy as np
RIG_NET = "/obj/char_rig"  # change to your rig network
rig = hou.node(RIG_NET)
body_node = rig.node("_meas_body")
body = hou.Geometry(); body.merge(body_node.geometry())
sk = rig.node("skel_orient").geometry()
names = sk.pointStringAttribValues("name")
P = np.array(sk.pointFloatAttribValues("P")).reshape(-1, 3)
dirs = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
rot = ["+x", "-x", "+y", "-y", "+z", "-z"]
lines = []
for n, p in zip(names, P):
    if n.endswith("_end") or "eye" in n or n in ("root",) or "Twist" in n: continue
    ds = []
    for d in dirs:
        pos = hou.Vector3(); nrm = hou.Vector3(); uvw = hou.Vector3()
        hit = body.intersect(hou.Vector3(*p), hou.Vector3(*d), pos, nrm, uvw, min_hit=0.0, max_hit=1.0)
        ds.append((pos - hou.Vector3(*p)).length() if hit >= 0 else None)
    inside = all(x is not None for x in ds)
    clearance = min([x for x in ds if x is not None] or [0])
    k = int(np.argmin([x if x is not None else 9 for x in ds]))
    lines.append((clearance, n, inside, rot[k], ds))
lines.sort()
outside = [l for l in lines if not l[2]]
print("joints tested:", len(lines), "| outside the skin:", [l[1] for l in outside])
print("smallest clearances:")
for clearance, n, inside, r, ds in lines[:18]:
    print("  %-14s %5.1f mm (%s)%s" % (n, clearance * 1000, r, "" if inside else "  OUTSIDE"))
