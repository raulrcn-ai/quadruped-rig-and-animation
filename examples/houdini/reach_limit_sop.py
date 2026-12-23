"""Reach limit for the IK target controls (APEX rig edit, Python SOP).

Each IK target is a TransformObject with no parent: world position =
t * restlocal. The animator's t stays wired straight to the control (the
animate state only allows a move when t comes from a promoted parm). The
limit goes in through the control's parent input instead:
    p  = t * restlocal                       (target in world)
    c  = root_in_parent * parent.xform       (limb root carried by its parent)
    p' = c + normalize(p - c) * min(|p - c|, L)
    parent = translate(p' - p)               (a helper TransformObject)
so the control is drawn, and drives the limb, at p'. The centre is the rest
position of the shoulder/hip carried by chest/hips: the auto clavicle can only
add reach, so the sphere is on the safe side.

Workflow step: 8 (IK limbs) and 10 (limits). Houdini 21 model, humanoid naming.
New character: LIMBS (target control, root, mid and tip joints, parent of the
sphere centre).
Check: pull each IK target far past the limb; the limb stops straight, without a
pop, and the reach_limit_report attribute lists the reach of each limb.
How to load and run the examples: examples/houdini/h22/README.md.
"""
import apex
import hou

node = hou.pwd()
geo = node.geometry()

LIMBS = [  # target control, root joint, mid joint, tip joint, parent of the sphere centre
    ("L_armTarget_ik", "L_shoulder", "L_elbow", "L_wrist", "chest"),
    ("R_armTarget_ik", "R_shoulder", "R_elbow", "R_wrist", "chest"),
    ("L_legTarget_ik", "L_hip", "L_knee", "L_ankle", "hips"),
    ("R_legTarget_ik", "R_hip", "R_knee", "R_ankle", "hips"),
]


def packed(name):
    for prim in geo.prims():
        if prim.attribValue("name") == name:
            return prim
    raise hou.NodeError(f"No {name} in the character.")


# Rest skeleton: world matrix of each joint (rows = axes, last row = position).
skel = packed("Base.skel").getEmbeddedGeometry()
rest = {}
for pt in skel.points():
    m3 = hou.Matrix3(pt.attribValue("transform"))
    m = hou.Matrix4(m3)
    m.setAt(3, 0, pt.position()[0]); m.setAt(3, 1, pt.position()[1]); m.setAt(3, 2, pt.position()[2])
    rest[pt.attribValue("name")] = m

rig_prim = packed("Base.rig")
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())


def find(name):
    nodes = [n for n in graph.allNodes() if graph.nodeName(n) == name]
    if not nodes:
        raise hou.NodeError(f"No node {name} in the rig graph.")
    return nodes[0]


def port(nid, name, out=False):
    """A TransformObject has an input and an output with the same name
    (t, xform): inputs come first in the port list, outputs last."""
    found = [p for p in graph.allPorts() if graph.portNode(p) == nid and graph.portName(p) == name]
    if not found:
        raise hou.NodeError(f"No port {name} on {graph.nodeName(nid)}.")
    return found[-1] if out else found[0]


def value(name, callback, v):
    nid = graph.addNode(name, callback)
    d = apex.Dict(); d["parm"] = v
    graph.setNodeParms(nid, d)
    return port(nid, "value")


def op(name, callback, a, *bs, a_port="a", out="result"):
    nid = graph.addNode(name, callback)
    graph.addWire(a, port(nid, a_port))
    for i, b in enumerate(bs):
        graph.addWire(b, graph.addSubPort(port(nid, "b"), f"b{i}"))
    return port(nid, out)


report = []
for target, root, mid, tip, parent in LIMBS:
    t_node = find(target)
    t_in = port(t_node, "t")
    sources = graph.connectedPorts(t_in)
    if not sources:
        raise hou.NodeError(f"{target}.t has no input wire.")
    src = sources[0]
    t_parent = port(t_node, "parent")
    if graph.connectedPorts(t_parent):
        report.append(f"{target}: already has a parent, left alone")
        continue
    restlocal = graph.getNodeParms(t_node)["restlocal"]      # already a hou.Matrix4
    root_local = rest[root].at(3, 0), rest[root].at(3, 1), rest[root].at(3, 2)
    root_in_parent = hou.Vector3(root_local) * rest[parent].inverted()
    length = ((hou.Vector3(rest[mid].at(3, 0), rest[mid].at(3, 1), rest[mid].at(3, 2)) - hou.Vector3(root_local)).length()
              + (hou.Vector3(rest[tip].at(3, 0), rest[tip].at(3, 1), rest[tip].at(3, 2))
                 - hou.Vector3(rest[mid].at(3, 0), rest[mid].at(3, 1), rest[mid].at(3, 2))).length())
    pfx = target + "_reach"
    # World target from the animator's value.
    world = op(pfx + "_world", "Multiply<Vector3,Matrix4>", src, value(pfx + "_rest", "Value<Matrix4>", restlocal))
    # Sphere centre carried by the parent joint.
    centre = op(pfx + "_centre", "Multiply<Vector3,Matrix4>",
                value(pfx + "_rootlocal", "Value<Vector3>", root_in_parent), port(find(parent), "xform", out=True))
    delta = op(pfx + "_delta", "Subtract<Vector3>", world, centre)
    dist = op(pfx + "_dist", "Length<Vector3>", delta, a_port="vec", out="length")
    reach = op(pfx + "_reach", "Min<Float>", dist, value(pfx + "_len", "Value<Float>", length))
    norm = op(pfx + "_dir", "Normalize<Vector3>", delta, a_port="vec", out="normalized")
    offset = op(pfx + "_offset", "Multiply<Vector3,Float>", norm, reach)
    clamped = op(pfx + "_clamped", "Add<Vector3>", centre, offset)
    pull = op(pfx + "_pull", "Subtract<Vector3>", clamped, world)
    # A helper TransformObject turns the pull into a translation matrix.
    helper = graph.addNode(pfx + "_parent", "TransformObject")
    graph.addWire(pull, port(helper, "t"))
    graph.addWire(port(helper, "xform", out=True), t_parent)
    report.append(f"{target}: centre {root} in {parent}, reach {length:.3f}")

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
geo.addAttrib(hou.attribType.Global, "reach_limit_report", "")
geo.setGlobalAttribValue("reach_limit_report", " | ".join(report))
