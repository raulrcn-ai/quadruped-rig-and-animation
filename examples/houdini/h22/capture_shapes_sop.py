# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 7 (Weights). Does: capture shapes (ellipsoids) on the trunk, attached with Attach Joint Geometry (official SideFX method).
# Where it goes: Python SOP before Attach Joint Geometry; input 0 = skin, 1 = skeleton.
# Change for a new character: JOINTS (spine and neck) and FACTOR, FACTOR_Y, MAX_X.
# How to check: leaks in the poses in use, with and without the shapes.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (shape_weights): capture shapes for the trunk (official SideFX method, "Modify capture weights with
# capture geometry shapes", 22.0.466 manual, character/kinefx/capture). Each shape is a polygon ellipsoid
# inside the volume, attached to a joint with Attach Joint Geometry (Capture Geo role); Joint Capture Biharmonic
# gives that joint the skin around the shape. Goal: the trunk claims belly, flank and chest, which the
# biharmonic capture from joint positions alone gave to the hip and the arm (leaks of tens of mm; evidence: cases.md, ROD-H).
# Input 0: body skin (_meas_body). Input 1: skeleton (skel_orient).
# Measured with rays from each joint: front and back (z) and side (x); ellipsoid in the middle, with FACTOR of the size.
import hou, numpy as np

FACTOR = 0.6                 # fraction of the half-width and half-depth of the trunk
FACTOR_Y = 0.45              # fraction of the space to the neighboring joint
MAX_X = 0.035               # maximum half-width: the side ray hit the arm in T pose (chest, neck) and the thigh
# the pelvis comes last and copies the measurement of spine1: at its height the back ray goes into the tail
JOINTS = ["spine1", "spine2", "spine3", "chest", "neck1", "neck2", "pelvis"]

node = hou.pwd()
geo = node.geometry()
skin = node.inputs()[0].geometry()
skel = node.inputs()[1].geometry()
pos = dict(zip(skel.pointStringAttribValues("name"), np.array(skel.pointFloatAttribValues("P")).reshape(-1, 3)))

def radius(p, d):
    a, b, c = hou.Vector3(), hou.Vector3(), hou.Vector3()
    if skin.intersect(hou.Vector3(*p), hou.Vector3(*d), a, b, c, min_hit=0.0, max_hit=1.0) < 0:
        return None
    return np.array(a)

geo.clear()
geo.addAttrib(hou.attribType.Prim, "name", "")
sphere = hou.sopNodeTypeCategory().nodeVerb("sphere")
info = []
for i, j in enumerate(JOINTS):
    y = pos[j][1]
    neighbors = [abs(pos[k][1] - y) for k in JOINTS + ["head"] if k != j and abs(pos[k][1] - y) > 1e-4]
    ry = FACTOR_Y * min(neighbors)
    if j == "pelvis":
        zc, rz, rx = ref_spine1[0], 0.8 * ref_spine1[1], 0.8 * ref_spine1[2]
    else:
        front = radius((0.0, y, -0.01), (0, 0, 1)); back = radius((0.0, y, -0.01), (0, 0, -1))
        zc = 0.5 * (front[2] + back[2]); rz = FACTOR * 0.5 * (front[2] - back[2])
        side = radius((0.0, y, zc), (1, 0, 0))
        rx = min(FACTOR * side[0], MAX_X)
        if j == "spine1": ref_spine1 = (zc, rz, rx)
    sphere.setParms({"type": 1, "rad": hou.Vector3(rx, ry, rz), "t": hou.Vector3(0.0, y, zc), "rows": 9, "cols": 12})
    g = hou.Geometry(); sphere.execute(g, [])
    n0 = len(geo.prims())
    geo.merge(g)
    for pr in geo.prims()[n0:]:
        pr.setAttribValue("name", "shape_" + j)
    info.append("%s c=(0,%.3f,%.3f) r=(%.3f,%.3f,%.3f)" % (j, y, zc, rx, ry, rz))
node.setComment("\n".join(info))
