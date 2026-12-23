# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 (Assembly). What it does: shoulder control zero away from the bind pose (through the restlocal) and
#   the rotation order of each control.
# Where it goes: Python SOP after the half-rotations (rig_halves_3d).
# New character: SHOULDER_ANGLE (-45, an A pose, is the default; ask the user only if they animate by hand) and ORDERS per joint.
# Check: test_channels.py (each channel makes one motion; rest).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_zero_order): zero of the shoulder controls and rotation order of each FK control.
# Shoulder zero: the bind is the model's T pose. The control zero is the user's choice (ask); here it is an A pose,
#   45 degrees below the T (another common choice: -70, arm hanging down). The skin stays bound in T.
#   restlocal = rot(local Y, ANGLE) * bind restlocal. Arm hanging down = Y -25 on the control.
#   This way the shoulder channels are anatomical in use: Z = flexion (front/back), Y = abduction, X = twist.
#   The helper joints (half_rotations_3d_sop.py) read the bind restlocal before this node: they stay correct.
# Order (rord of the TransformObject; 0 = X->Y->Z, X applied first, Z outermost):
#   0 (default): limbs, spine, tail, fingers: the main bend (Z) is outermost, with no lock even on all fours;
#   5 (Z->Y->X) on the wrist: the forearm twist (X) outermost, flexion and deviation in the hand's frame;
#   5 on the pelvis: X is the vertical axis (turning), outermost; leaning (Z) inside.
#   1 (X->Z->Y) on root and cog, with the world axes: turning (Y) outermost, leaning forward (X) inside,
#     rolling (Z) in the middle; it is the same order that rord 5 gave with older axes (X up).
import apex
import hou

SHOULDER_ANGLE = -45.0
ORDERS = {"root": 1, "cog": 1, "pelvis": 5, "L_wrist": 5, "R_wrist": 5}
node = hou.pwd()
geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
done = []
for side in ("L", "R"):
    n = nodes[side + "_shoulder"]
    parms = graph.getNodeParms(n)
    if parms.get("shoulder_zero_applied"):
        continue
    # setNodeParms replaces the whole dictionary: read, change and write back (setting only "rord" erased the restlocal)
    rest = parms["restlocal"]
    rotation = hou.hmath.buildRotateAboutAxis(hou.Vector3(0, 1, 0), SHOULDER_ANGLE)
    parms["restlocal"] = rotation * rest
    parms["shoulder_zero_applied"] = 1
    parms["shoulder_zero_angle"] = SHOULDER_ANGLE   # read by rig_twist_swing (twist reference)
    graph.setNodeParms(n, parms)
    done.append(side + "_shoulder zero %+.0f" % SHOULDER_ANGLE)
for name, order in ORDERS.items():
    parms = graph.getNodeParms(nodes[name])
    parms["rord"] = order
    graph.setNodeParms(nodes[name], parms)
out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("; ".join(done) + "; rord: " + " ".join("%s=%d" % kv for kv in ORDERS.items()))
