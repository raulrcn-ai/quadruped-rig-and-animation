# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 9 (Assembly). What it does: space switch for the leg IK pole (C_main / body); weight 0 = the rig as it was.
# Where it goes: Python SOP after the leg components (rig with the native Limb + Foot components).
# New character: POLES (pole, body control).
# Check: the mesh of every animation is the same before and after, with the weight at 0.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
"""Space switch for the leg IK poles (Python SOP rig_c14_pole_space, after rig_c13_support and before rig_controls;
Houdini 22). Why: a pole fixed in the world flipped the front leg in a low pose (a bow), and adding the space must not
change animations already recorded.

Before: <leg>Polevec_ik is a child of C_main (it stays still in the world).
Now, per leg:
  * <pole>_body_space: a frame held to the body (C_chest_ctrl on the front legs, C_pelvis_ctrl on the hind legs),
    with restlocal = rest of C_main . rest of the body^-1, so at rest it matches C_main;
  * <pole>_space_blend (transform::Blend): parent of the pole = blend(C_main, body frame, weight);
  * weight on the slider <pole>_space (rig::AbstractControl, parameter <pole>_space_x, 0 to 1, default 0), on its
    own frame held to C_main next to the pole (held to the pole it would make a cycle).
With the weight at 0 the parent is C_main, exactly as before: recorded animations do not change (check by comparing
the deformed mesh of every animation before and after). With 1, the pole follows the chest/pelvis, with no jump at rest.
No backticks in this file (HScript expands them)."""
import apex
import hou

node = hou.pwd()
geo = node.geometry()
POLES = [("L_frontlegPolevec_ik", "C_chest_ctrl"), ("R_frontlegPolevec_ik", "C_chest_ctrl"),
         ("L_hindlegPolevec_ik", "C_pelvis_ctrl"), ("R_hindlegPolevec_ik", "C_pelvis_ctrl")]

rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]

ev = apex.Graph()
ev.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev.compileProgram()
ev.setParms(apex.Dict())
ev.executeProgram()


def real(name):
    return ev.getNodeOutputData(name, "xform")


def port(nid, name, out=False):
    for p in (graph.getOutputPorts(nid) if out else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))


def add(name, cb):
    nid = graph.addNode(name, cb)
    nodes[name] = nid
    return nid


def parent_name(name):
    for p in graph.getInputPorts(nodes[name]):
        if graph.portName(p) == "parent":
            return [graph.nodeName(graph.portNode(s)) for s in graph.connectedPorts(p)][0]


def unwire(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


for pole, body in POLES:
    if pole + "_space" in nodes or pole not in nodes:
        continue
    parent = parent_name(pole)
    parent_out = port(nodes[parent], "xform", out=True)

    ref = add(pole + "_body_space", "TransformObject")
    graph.addWire(port(nodes[body], "xform", out=True), port(ref, "parent"))
    d = apex.Dict()
    d["restlocal"] = real(parent) * real(body).inverted()
    graph.setNodeParms(ref, d)

    cfg = add(pole + "_space_cfg", "TransformObject")
    graph.addWire(parent_out, port(cfg, "parent"))
    d = apex.Dict()
    p0 = real(pole).extractTranslates()
    d["restlocal"] = hou.hmath.buildTranslate(p0[0], p0[1] + 0.06, p0[2]) * real(parent).inverted()
    graph.setNodeParms(cfg, d)

    ctl = add(pole + "_space", "rig::AbstractControl")
    graph.addWire(port(cfg, "xform", out=True), port(ctl, "xform"))
    graph.promoteInput(port(ctl, "x"), PARMS, pole + "_space_x")
    c = apex.Dict()
    c["type"] = "__abstract__"
    c["shapeoverride"] = "slider_picker_0"
    c["color"] = hou.Vector3(0.4, 0.8, 1.0)
    c["shapeoffset"] = hou.hmath.buildScale(0.015, 0.015, 0.015)
    c["parms"] = apex.Dict()
    c["animatable"] = True
    pr = apex.Dict()
    pr["control"] = c
    pr["max_lock:x"] = 1.0
    pr["min_lock:x"] = 0.0
    graph.setNodeProperties(ctl, pr)

    bl = add(pole + "_space_blend", "transform::Blend")
    graph.addWire(parent_out, port(bl, "a"))
    graph.addWire(port(ref, "xform", out=True), port(bl, "b"))
    graph.addWire(port(ctl, "x", out=True), port(bl, "blend"))
    unwire(port(nodes[pole], "parent"))
    graph.addWire(port(bl, "result", out=True), port(nodes[pole], "parent"))

graph.sort(True)
out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
