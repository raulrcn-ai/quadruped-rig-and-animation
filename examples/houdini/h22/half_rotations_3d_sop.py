# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 (Assembly). What it does: 3-axis half-rotation (quaternion with a hemisphere switch) on the support
#   joints of the shoulder and the hip.
# Where it goes: Python SOP after the Twist and the elbow (rig_twist, rig_elbow_half) and before the control zero
#   (rig_zero_order).
# New character: PAIRS (helper joint, joint it follows).
# Check: sweep test from -180 to +180 degrees (references/method/limits-and-twist.md, section 6).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_halves_3d): 3-axis half-rotation in the shoulder and the hip (helper joints).
# Houdini 22 has no ready-made piece for a 3-axis joint (Joint Rotate Corrective reads a single angle; it does the elbow).
# For each pair (helper joint H, joint J):
#   rotation of J from the bind rest: D = localxform(J) * inverse(bind restlocal of J)
#   half: q = quaternion(D) ** 0.5  ->  matrix  ->  "local" input of H (H has the same bind restlocal as J)
# Reads the restlocal of J BEFORE any change of the control zero (the zero node comes after this one).
# No backticks in this file (HScript expands them).
import apex
import hou

node = hou.pwd()
geo = node.geometry()
PAIRS = [("L_shoulderHalf", "L_shoulder"), ("R_shoulderHalf", "R_shoulder"),
         ("L_hipHalf", "L_hip"), ("R_hipHalf", "R_hip")]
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
for half, joint in PAIRS:
    if half + "_rotation" in nodes or half not in nodes:
        continue
    j, h = nodes[joint], nodes[half]
    rest_bind = graph.getNodeParms(j)["restlocal"]
    # the helper joint needs the same bind rest (same position and axes)
    d = graph.getNodeParms(h); d["restlocal"] = rest_bind; graph.setNodeParms(h, d)   # read and rewrite the whole dictionary
    inv = graph.addNode(half + "_rest_state_inv", "Value<Matrix4>")
    d = apex.Dict(); d["parm"] = rest_bind.inverted(); graph.setNodeParms(inv, d)
    rotation = graph.addNode(half + "_rotation", "Multiply<Matrix4>")
    graph.addWire(port(j, "localxform", True), port(rotation, "a"))
    graph.addWire(port(inv, "value", True), graph.addSubPort(port(rotation, "b"), "b0"))
    quat = graph.addNode(half + "_quat", "quaternion::FromMatrix<Matrix4>")
    graph.addWire(port(rotation, "result", True), port(quat, "matrix"))
    # hemisphere: the matrix to quaternion conversion flips sign above 120 degrees (w < 0), and the
    # 0.5 power took the long way round (180 degree jump in the sweep). If w < 0, use -q (same rotation).
    w = graph.addNode(half + "_w", "DotProduct<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(w, "a"))
    d = apex.Dict(); d["b"] = hou.Vector4(0, 0, 0, 1); graph.setNodeParms(w, d)
    neg = graph.addNode(half + "_neg", "Negate<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(neg, "val"))
    smallest = graph.addNode(half + "_w_negative", "LessThan<Float>")
    graph.addWire(port(w, "dot", True), port(smallest, "a"))
    d = apex.Dict(); d["b"] = 0.0; graph.setNodeParms(smallest, d)
    hemi = graph.addNode(half + "_hemisphere", "TwoWaySwitch<Vector4>")
    graph.addWire(port(quat, "quaternion", True), port(hemi, "a"))
    graph.addWire(port(neg, "result", True), port(hemi, "b"))
    graph.addWire(port(smallest, "result", True), port(hemi, "index"))
    pot = graph.addNode(half + "_halfway", "quaternion::Power")
    graph.addWire(port(hemi, "out", True), port(pot, "val"))
    d = apex.Dict(); d["exponent"] = 0.5; graph.setNodeParms(pot, d)
    mat = graph.addNode(half + "_matrix", "quaternion::ToMatrix<Matrix4>")
    graph.addWire(port(pot, "result", True), port(mat, "quaternion"))
    graph.addWire(port(mat, "matrix", True), port(h, "local"))
    done.append(half)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("3D half-rotation: " + " ".join(done))
