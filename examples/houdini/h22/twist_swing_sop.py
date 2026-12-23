# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 (Assembly). What it does: root of the arm twist by swing-twist, in place of the Twist component's
#   LookAt (which flips with the arm forward).
# Where it goes: Python SOP after the control zero (rig_zero_order, which writes the shoulder_zero_angle parm read here).
# New character: joints <side>_scapula and _shoulder; TWIST_REF (twist reference, separate from the control zero).
# Check: sweep of the shoulder; pure twist leaves the root still.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_twist_swing): root of the arm twist = shoulder WITHOUT its twist part (swing-twist).
# The Houdini 22 Twist component holds the root with a transform::LookAt whose "up" is a CONSTANT matrix (the bind
# shoulder in the world, Y axis = forward). With the arm 90 degrees forward (on all fours) the aim becomes parallel to
# the "up" and the twist flips by 90-133 degrees (sweep). Fixed in the world, it would also change with the body
# leaning or turned.
# Here: D = rotation of the shoulder from the bind (in <half>_rotation, with the hemisphere of <half>_hemisphere);
# swing = SwingTwistDecompose(q, bone X axis); root = swing * bind restlocal * world of the scapula (shoulder's parent).
# Wires in place of the LookAt output (input b0 of <side>_shoulder_twist_localoffset) and deletes the LookAt.
# No backticks in this file (HScript expands them).
import apex
import hou

REVERSE = False   # SwingTwistDecompose convention, checked with the test bench (pure twist -> root still)
# Twist reference: arm hanging down (-70 degrees in Y from the T), separate from the control zero.
# If the control zero is moved to an A pose (-45) and the twist is measured from A, flexing the arm gives a false twist
# (Codman's paradox). Measured from the hanging arm, pure flexion has zero twist. The reference stays here even when
# the control zero changes, so the skin does not change (a technical choice: tell the user when you make it).
TWIST_REF = -70.0
node = hou.pwd()
geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}

def port(nid, name, output=False):
    for p in (graph.getOutputPorts(nid) if output else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))

done = []
for side in ("L", "R"):
    look = side + "_shoulder_lookat_correction"
    cons = side + "_shoulder_twist_localoffset"
    if look not in nodes or side + "_shoulder_swing" in nodes:
        continue
    # Reference = arm hanging down (TWIST_REF), not the bind (T pose) nor the control zero: decomposing from the T,
    # just flexing the hanging arm already gave 70 degrees of "twist" (Codman's paradox).
    shoulder_parms = graph.getNodeParms(nodes[side + "_shoulder"])
    ang_zero = shoulder_parms.get("shoulder_zero_angle", -70.0)
    # control restlocal = rot(Y, zero) * bind; reference = rot(Y, TWIST_REF) * bind = rot(Y, REF - zero) * restlocal
    rest_zero = hou.hmath.buildRotateAboutAxis(hou.Vector3(0, 1, 0), TWIST_REF - ang_zero) * shoulder_parms["restlocal"]
    inv = graph.addNode(side + "_shoulder_zero_inv", "Value<Matrix4>")
    d = apex.Dict(); d["parm"] = rest_zero.inverted(); graph.setNodeParms(inv, d)
    rotation = graph.addNode(side + "_shoulder_rotation_zero", "Multiply<Matrix4>")
    graph.addWire(port(nodes[side + "_shoulder"], "localxform", True), port(rotation, "a"))
    graph.addWire(port(inv, "value", True), graph.addSubPort(port(rotation, "b"), "b0"))
    quat = graph.addNode(side + "_shoulder_quat_zero", "quaternion::FromMatrix<Matrix4>")
    graph.addWire(port(rotation, "result", True), port(quat, "matrix"))
    w = graph.addNode(side + "_shoulder_w_zero", "DotProduct<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(w, "a"))
    d = apex.Dict(); d["b"] = hou.Vector4(0, 0, 0, 1); graph.setNodeParms(w, d)
    neg = graph.addNode(side + "_shoulder_neg_zero", "Negate<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(neg, "val"))
    smallest = graph.addNode(side + "_shoulder_wneg_zero", "LessThan<Float>")
    graph.addWire(port(w, "dot", True), port(smallest, "a"))
    d = apex.Dict(); d["b"] = 0.0; graph.setNodeParms(smallest, d)
    hemi = graph.addNode(side + "_shoulder_hemisphere_zero", "TwoWaySwitch<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(hemi, "a"))
    graph.addWire(port(neg, "result", True), port(hemi, "b"))
    graph.addWire(port(smallest, "result", True), port(hemi, "index"))
    rest_bind = rest_zero
    st = graph.addNode(side + "_shoulder_swingtwist", "quaternion::SwingTwistDecompose<Vector4>")
    graph.addWire(port(hemi, "out", True), port(st, "quaternion"))
    d = apex.Dict(); d["axis"] = hou.Vector3(1, 0, 0); d["reverse"] = REVERSE; graph.setNodeParms(st, d)
    sm = graph.addNode(side + "_shoulder_swing", "quaternion::ToMatrix<Matrix4>")
    graph.addWire(port(st, "swing", True), port(sm, "quaternion"))
    rb = graph.addNode(side + "_shoulder_swing_rest", "Value<Matrix4>")
    d = apex.Dict(); d["parm"] = rest_bind; graph.setNodeParms(rb, d)
    world = graph.addNode(side + "_shoulder_swing_world", "Multiply<Matrix4>")
    graph.addWire(port(sm, "matrix", True), port(world, "a"))
    pb = port(world, "b")
    graph.addWire(port(rb, "value", True), graph.addSubPort(pb, "b0"))
    graph.addWire(port(nodes[side + "_scapula"], "xform", True), graph.addSubPort(pb, "b1"))
    # swap the consumer's input: delete the LookAt (its wire goes with it) and wire the new root into b0
    graph.removeNode(graph.nodePath(nodes[look]))   # removeNode takes the path, not the id
    pb_cons = port(nodes[cons], "b")
    subs = list(graph.subPorts(pb_cons))
    inp = subs[0] if subs else graph.addSubPort(pb_cons, "b0")
    graph.addWire(port(world, "result", True), inp)
    done.append(side)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("twist root by swing-twist: " + " ".join(done))
