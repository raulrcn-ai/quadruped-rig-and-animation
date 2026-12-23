# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 5 (Assembly). What it does: helper joints in the graph: half-rotation, and a muscle that pushes
#   outward with the joint angle.
# Where it goes: Python SOP after the components (one node for all limbs).
# New character: LIMBS (joint, half-rotation joint, reference on the trunk, muscles and signs) and the gains.
# Check: skin-to-bone volume posed / rest, front and back (references/houdini/deformation.md).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Helper joints of the limbs in the rig graph (Python SOP after the patterns, Houdini 22).
The same code builds the thigh and the shoulder (table LIMBS). Per limb and side (L, R):
  - <S>_<half>: half-rotation. World = transform::Blend(H0, joint, 0.5), where H0 = the joint held still relative to
    the trunk reference (local rest x world of the reference). It takes the skin of the trunk/limb transition (weight
    in cap_*_coxa and cap_*_shoulder, the support-capture wrangle).
    Thigh: reference = pelvis. Shoulder: reference = chest, because the skin that gets crushed (pectoral in front,
    armpit and triceps behind) sits between the humerus and the trunk, and the scapula also slides in the stride.
  - bend angle: rotation D = joint x inverse(H0), in the joint's frame; the Euler z (bend axis of the leg, the skill's
    convention) is the angle.
  - muscles (children of the half-rotation): translate outward, towards the skin, when the joint bends to their side:
    t = direction x min(maximum, max(0, sign x gain x angle)). They keep the volume that linear skinning crushed.
Node parms per limb (suffix "" on the thigh, "Shoulder" on the shoulder): gain (m per degree), maximum (m),
frontSign (+1 or -1, found by testing which sign pushes the front muscle out)."""
import apex
import hou
import numpy as np

node = hou.pwd()
geo = node.geometry()

# (joint, half-rotation, reference on the trunk, [(muscle, relative sign)], parm suffix)
LIMBS = (("hip", "hipHalf", "pelvis", (("thighFront", 1.0), ("thighBack", -1.0)), ""),
           ("shoulder", "shoulderHalf", "chest", (("armFront", 1.0), ("armBack", -1.0)), "Shoulder"))


def parm(item_name, default):
    p = node.parm(item_name)
    return p.eval() if p else default


rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}

ev = apex.Graph()
ev.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev.compileProgram()
ev.setParms(apex.Dict())
ev.executeProgram()
REST = {n: ev.getNodeOutputData(n, "xform") for n in nodes if graph.callbackName(nodes[n]) == "TransformObject"}


def port(nid, name, out=False):
    for p in (graph.getOutputPorts(nid) if out else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))


def add(name, cb):
    nid = graph.addNode(name, cb)
    nodes[name] = nid
    return nid


def value(name, cb, v):
    nid = add(name, cb)
    d = apex.Dict()
    d["parm"] = v
    graph.setNodeParms(nid, d)
    return port(nid, "value", out=True)


def mult(name, a, b):
    nid = add(name, "Multiply<Matrix4>")
    graph.addWire(a, port(nid, "a"))
    graph.addWire(b, graph.addSubPort(port(nid, "b"), "b0"))
    return port(nid, "result", out=True)


def unwire(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


for joint_base, half_base, reference, muscles, suffix in LIMBS:
    gain = parm("gain" + suffix, 0.0012)
    maximum = parm("maximum" + suffix, 0.03)
    front_sign = parm("frontSign" + suffix, 1.0)
    for s in "LR":
        joint, half = s + "_" + joint_base, s + "_" + half_base
        if half not in nodes or half + "_H0" in nodes:
            continue
        ref_out = port(nodes[reference], "xform", out=True)
        joint_out = port(nodes[joint], "xform", out=True)
        # H0: the joint held still relative to the trunk reference
        rest_local = REST[joint] * REST[reference].inverted()
        h0 = mult(half + "_H0", value(half + "_rest_state", "Value<Matrix4>", rest_local), ref_out)
        # half-rotation
        bl = add(half + "_blend", "transform::Blend")
        graph.addWire(h0, port(bl, "a"))
        graph.addWire(joint_out, port(bl, "b"))
        graph.setNodeParms(bl, apex.Dict({"blend": 0.5, "accurate": True}))
        xin = port(nodes[half], "xform")
        unwire(xin)
        graph.addWire(port(bl, "result", out=True), xin)
        # bend angle: Euler z of the joint rotation relative to H0
        inv = add(half + "_H0inv", "Invert<Matrix4>")
        graph.addWire(h0, port(inv, "a"))
        rotation = mult(half + "_rotation", joint_out, port(inv, "result", out=True))
        ex = add(half + "_euler", "transform::Explode")
        graph.addWire(rotation, port(ex, "m"))
        comp = add(half + "_angle", "Vector3ToFloat")
        graph.addWire(port(ex, "r", out=True), port(comp, "vector"))
        angle = port(comp, "z", out=True)
        # muscles: push outward when the joint bends to their side
        R_joint = np.array(hou.Matrix3(REST[joint]).asTupleOfTuples())
        R_joint = R_joint / np.linalg.norm(R_joint, axis=1)[:, None]
        for muscle, sign_ in muscles:
            item_name = s + "_" + muscle
            if item_name not in nodes:
                continue
            # outward direction (from the bone to the muscle) in the joint's frame
            outside = np.array(REST[item_name].extractTranslates()) - np.array(REST[half].extractTranslates())
            perpendicular = outside - (outside @ R_joint[0]) * R_joint[0]
            local_direction = R_joint @ (perpendicular / np.linalg.norm(perpendicular))
            # on Multiply/Max/Min "b" is a variadic port: the constant goes in through a subport (setNodeParms does not take it)
            g = add(item_name + "_gain", "Multiply<Float>")
            graph.addWire(angle, port(g, "a"))
            graph.addWire(value(item_name + "_gain_value", "Value<Float>", float(sign_ * front_sign * gain)), graph.addSubPort(port(g, "b"), "b0"))
            mx = add(item_name + "_positive", "Max<Float>")
            graph.addWire(port(g, "result", out=True), port(mx, "a"))
            graph.addWire(value(item_name + "_zero", "Value<Float>", 0.0), graph.addSubPort(port(mx, "b"), "b0"))
            mn = add(item_name + "_limit", "Min<Float>")
            graph.addWire(port(mx, "result", out=True), port(mn, "a"))
            graph.addWire(value(item_name + "_maximum", "Value<Float>", float(maximum)), graph.addSubPort(port(mn, "b"), "b0"))
            t = add(item_name + "_push", "Multiply<Vector3,Float>")
            graph.addWire(value(item_name + "_direction", "Value<Vector3>", hou.Vector3(*map(float, local_direction))), port(t, "a"))
            graph.addWire(port(mn, "result", out=True), graph.addSubPort(port(t, "b"), "b0"))
            tin = port(nodes[item_name], "t")
            unwire(tin)
            graph.addWire(port(t, "result", out=True), tin)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
