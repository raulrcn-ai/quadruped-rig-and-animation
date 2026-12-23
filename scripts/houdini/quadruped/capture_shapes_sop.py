# Python SOP: capture shapes (ellipsoids) on the trunk, attached to the spine joints by Attach Joint Geometry (role Capture
# Geo); Joint Capture Biharmonic gives each joint the skin around its shape (houdini/deformation.md, "Automatic weights").
# The trunk runs along Z. Input 0: mesh. Input 1: skeleton. Output: one ellipsoid per joint, prim name = shape_<joint>.
import hou, numpy as np

FACTOR = 0.6
FACTOR_Z = 0.45
node = hou.pwd()
H = node.parm("H").eval()
MAX_X = 0.07 * H
JOINTS = "spine1 spine2 spine3 chest pelvis".split()   # neck shapes were measured and left out: they took the throat and the front of the chest
geo = node.geometry()
skin = node.inputs()[0].geometry()
skel = node.inputs()[1].geometry()
pos = {p.attribValue("name"): np.array(p.position()) for p in skel.points()}

def ray(p, d):
    a, b, c = hou.Vector3(), hou.Vector3(), hou.Vector3()
    if skin.intersect(hou.Vector3(*p), hou.Vector3(*d), a, b, c, min_hit=0.0, max_hit=2.5 * H) < 0:
        return None
    return np.array(a)

geo.clear()
geo.addAttrib(hou.attribType.Prim, "name", "")
sphere = hou.sopNodeTypeCategory().nodeVerb("sphere")
info = []; ref = None
zs = {j: pos[j][2] for j in JOINTS}
for j in JOINTS:
    x, y, z = pos[j]
    gaps = [abs(pos[k][2] - z) for k in JOINTS + ["head", "tail0"] if k != j and abs(pos[k][2] - z) > 2.5e-4 * H]
    rz = FACTOR_Z * min(gaps)
    if j == "pelvis":
        yc, ry, rx = ref[0], 0.8 * ref[1], 0.8 * ref[2]
    else:
        top = ray((0.0, y, z), (0, 1, 0)); bottom = ray((0.0, y, z), (0, -1, 0))
        yc = 0.5 * (top[1] + bottom[1]); ry = FACTOR * 0.5 * (top[1] - bottom[1])
        side = ray((0.0, yc, z), (1, 0, 0))
        rx = min(FACTOR * side[0], MAX_X)
        if j == "spine1": ref = (yc, ry, rx)
    sphere.setParms({"type": 1, "rad": hou.Vector3(rx, ry, rz), "t": hou.Vector3(0.0, yc, z), "rows": 9, "cols": 12})
    g = hou.Geometry(); sphere.execute(g, [])
    n0 = len(geo.prims()); geo.merge(g)
    for pr in geo.prims()[n0:]:
        pr.setAttribValue("name", "shape_" + j)
    info.append("%s centre (0, %.3f, %.3f) radii (%.3f, %.3f, %.3f)" % (j, yc, z, rx, ry, rz))
node.setComment("\n".join(info))
