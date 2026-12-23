# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 2 (Face). Does: searches a grid for the jaw pivot that closes the lips best, near the estimated TMJ.
# Where it goes: execute.
# Change for a new character: RIG_NET, the sign of the rotation that closes, and the grid around the TMJ.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Searches for the jaw pivot (joint jaw) that closes the lips best, near the estimated TMJ.
Since the jaw weight on the skin is exactly jawWeight (capture_pieces.vfl), the rig deformation at the mouth is
P' = (1 - w) P + w (rotate(P - pivot) + pivot): any pivot can be simulated without rebuilding the rig.
For each pivot (grid in y and z on the middle plane) and angle, counts outside rays that reach the skin inside the mouth
(front, sides, 3/4 from below; 3 mm grid). Prints the best angle of each pivot and the best pivots.
args: none. Runs in Houdini (MCP execute)."""
import hou
import numpy as np

RIG_NET = "/obj/char_rig"  # change to your rig network
NET = RIG_NET + "/"
base = hou.node(NET + "mesh_low_jaw").geometry()
skel = {p.attribValue("name"): np.array(p.position()) for p in hou.node(NET + "skel_tags").geometry().points()}
P0 = np.array(base.pointFloatAttribValues("P")).reshape(-1, 3)
w = np.array(base.pointFloatAttribValues("jawWeight"))
skin = np.zeros(len(P0), bool)
for pr in base.prims():
    if pr.attribValue("name") == "body":
        for v in pr.vertices():
            skin[v.point().number()] = True
w = np.where(skin, w, (w > 0.5).astype(float))           # pieces: rigid on the jaw or on the head
geo = hou.Geometry()
geo.merge(base)
geo.addAttrib(hou.attribType.Point, "originalPoint", 0)
geo.setPointIntAttribValues("originalPoint", list(range(len(P0))))
geo.deletePrims([pr for pr in geo.prims() if pr.attribValue("name") != "body"])
ORIG = np.array(geo.pointIntAttribValues("originalPoint"))   # deleting faces changes the order of the points that remain
# deletePrims keeps all points (and the order): the new position goes to all of them

CENTER = (skel["jaw_end"] + skel["head_end"]) / 2
BOX = ((-0.05, 0.05), (CENTER[1] - 0.07, CENTER[1] + 0.05), (skel["jaw"][2] - 0.02, skel["head_end"][2] + 0.02))
inside = set()
_p, _n, _u = hou.Vector3(), hou.Vector3(), hou.Vector3()
for pr in geo.prims():
    c = sum((v.point().position() for v in pr.vertices()), hou.Vector3()) / len(pr.vertices())
    if not all(lo <= c[i] <= hi for i, (lo, hi) in enumerate(BOX)):
        continue
    nm = pr.normal()
    # inner skin: the normal points into the head (toward the head -> nose axis) and hits another wall
    axis = skel["head"] + np.clip(np.dot(np.array(c) - skel["head"], skel["head_end"] - skel["head"]) /
                                  np.sum((skel["head_end"] - skel["head"]) ** 2), 0, 1) * (skel["head_end"] - skel["head"])
    if np.dot(np.array(nm), axis - np.array(c)) > 0 and geo.intersect(c + nm * 0.0005, nm, _p, _n, _u, min_hit=0.0002, max_hit=0.03) >= 0:
        inside.add(pr.number())

STEP = 0.003
xs = np.arange(-0.045, 0.0451, STEP)
ys = np.arange(BOX[1][0], BOX[1][1], STEP)
zs = np.arange(BOX[2][0], BOX[2][1], STEP)
VIEWS = {"front": (np.array([[x, y, 0.8] for x in xs for y in ys]), (0, 0, -1.0)),
          "sides": (np.array([[s * 0.3, y, z] for s in (1, -1) for z in zs for y in ys]), None)}
d34 = []
for sx in (1, -1):
    d = np.array([-sx, 0.5, -1.0])
    d /= np.linalg.norm(d)
    d34 += [(np.array([x, y, CENTER[2]]) - d * 0.4, d) for x in xs for y in ys]
Pp = P0[ORIG]
wp = w[ORIG]


def holes(piv, degrees):
    a = np.radians(degrees)
    c, s = np.cos(a), np.sin(a)
    # rotation around the local X axis of jaw = world x axis (head convention); r.z of jaw = rotation in world x
    q = Pp - piv
    rot = np.c_[q[:, 0], q[:, 1] * c - q[:, 2] * s, q[:, 1] * s + q[:, 2] * c] + piv
    new_node = (1 - wp[:, None]) * Pp + wp[:, None] * rot
    # new geometry on every evaluation: intersect keeps its ray tree and ignores a P changed on the same geometry
    g2 = hou.Geometry()
    g2.merge(geo)
    g2.setPointFloatAttribValues("P", new_node.ravel().tolist())
    n = 0
    pos, nml, uvw = hou.Vector3(), hou.Vector3(), hou.Vector3()
    for o in VIEWS["front"][0]:
        if g2.intersect(hou.Vector3(*o), hou.Vector3(0, 0, -1), pos, nml, uvw) in inside:
            n += 1
    for o in VIEWS["sides"][0]:
        if g2.intersect(hou.Vector3(*o), hou.Vector3(-np.sign(o[0]), 0, 0), pos, nml, uvw) in inside:
            n += 1
    for o, d in d34:
        if g2.intersect(hou.Vector3(*o), hou.Vector3(*d), pos, nml, uvw) in inside:
            n += 1
    return n


# sign of the rotation: on the rig, negative jaw r.z closes; here, check which sign of x closes by comparing with 0
current = skel["jaw"]
print("inner skin: %d faces | current pivot %s" % (len(inside), np.round(current, 3)))
print("sign: +10 -> %d holes, -10 -> %d holes, 0 -> %d" % (holes(current, 10), holes(current, -10), holes(current, 0)))

best = []
for y in np.arange(0.555, 0.6151, 0.01):
    for z in np.arange(0.25, 0.3051, 0.01):
        piv = np.array([0.0, y, z])
        res = [(holes(piv, g), g) for g in range(-8, -25, -2)]
        n, g = min(res)
        best.append((n, g, y, z))
        print("pivot y %.3f z %.3f: best %d holes at %d degrees" % (y, z, n, g))
best.sort()
print("BEST:", [(n, g, round(y, 3), round(z, 3)) for n, g, y, z in best[:6]])
print("current:", min((holes(current, g), g) for g in range(-6, -27, -2)))
