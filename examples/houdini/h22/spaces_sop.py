# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 9 (Assembly). Does: two spaces per control (IK hand world/chest, IK foot world/cog) and isolation of the head rotation, with the native callback.
# Where it goes: Python SOP between the spine (rig_spine_ikfk) and the controls (rig_controls).
# Change for a new character: controls <side>_hand_ik and <side>_foot_ik and the parents chest, cog, head, root; STAR.
# How to check: test_spaces_click.py (real click).
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_spaces): spaces of the IK controls and head isolation (ask the user which spaces the animation needs;
# this example uses two spaces per control with the native callback). Between rig_spine_ikfk and rig_controls.
#   * IK hand <side>_hand_ik: world (root, default) <-> chest (joint chest: follows the spine in FK and in spline)
#   * IK foot <side>_foot_ik: world (root, default) <-> cog (jumps: the foot goes along with the body)
#   * head: the rotation follows the neck (default) <-> world (root; isolation); the position always follows the neck
# Each space: parent of the control = transform::Blend(default parent, other parent x rest offset) by the value
# <name>_x (0 = default, 1 = other), with spherical rotation (accurate). At rest the two parents coincide: the rig zero
# does not change. Values between 0 and 1 blend the two spaces (typed into the channel).
# Star <name>_switch with the native callback spaceSwitchControlAction: mapping {control: control} reads the world xform
# of the control before the switch and reapplies it after (switch without a jump). Shift + click sets a key, like the other
# gear controls. Gray = default space; magenta = other space. The hand star and the foot star only show in IK.
# No backticks in this file (HScript expands them).
import apex
import hou
import numpy as np

COLOR_DEFAULT, COLOR_OTHER = hou.Vector3(0.85, 0.85, 0.85), hou.Vector3(0.95, 0.35, 0.85)
STAR = 0.16                 # 0.05 became a tiny dot in Animate (the library star is smaller than the gear)
ALL_BITS, ROTATION_ONLY = 7, 2           # Blend bits: 1 = translation, 2 = rotation, 4 = scale
SWITCH_CODE = """
import apex.stateutils_2 as su
setkeys = False
if device:
    setkeys = device.isShiftKey()
su.spaceSwitchControlAction(state, setkeys)
"""

node = hou.pwd()
geo = node.geometry()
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


def port(nid, name, output=False):
    for p in (graph.getOutputPorts(nid) if output else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))


def new_node(name, cb):
    if name in nodes:
        raise hou.NodeError("A node %s already exists in the graph." % name)
    nid = graph.addNode(name, cb)
    nodes[name] = nid
    return nid


def value(name, cb, v):
    nid = new_node(name, cb)
    d = apex.Dict(); d["parm"] = v
    graph.setNodeParms(nid, d)
    return port(nid, "value", output=True)


def mult(name, a, b):
    nid = new_node(name, "Multiply<Matrix4>")
    graph.addWire(a, port(nid, "a"))
    graph.addWire(b, graph.addSubPort(port(nid, "b"), "b0"))
    return port(nid, "result", output=True)


def disconnect(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


def xf(n):
    return port(nodes[n], "xform", output=True)


def control_props(shape):
    c = apex.Dict(); c["shapeoverride"] = shape
    d = apex.Dict(); d["control"] = c
    return d


def to(name, parent, restlocal):
    nid = new_node(name, "TransformObject")
    graph.addWire(xf(parent), port(nid, "parent"))
    graph.addWire(port(nodes[parent], "localxform", output=True), port(nid, "parentlocal"))
    d = apex.Dict(); d["restlocal"] = restlocal
    graph.setNodeParms(nid, d)
    return nid


def world(p):
    return hou.hmath.buildTranslate(*[float(x) for x in p])


def pos_real(n):
    return np.array(real(n).extractTranslates())


def space_switch(name, ctrl, a, b, comp, after, inputs, p_eng, vis):
    # a, b: ports of the two matrices (equal at rest); after: Matrix4 multiplied after the blend (or None)
    ab = new_node(name, "rig::AbstractControl")
    d = apex.Dict(); d["x"] = 0.0
    graph.setNodeParms(ab, d)
    graph.promoteInput(port(ab, "x"), PARMS, name + "_x")
    graph.addWire(xf("root"), port(ab, "xform"))        # invisible control; from root so it does not close a cycle
    graph.setNodeProperties(ab, control_props("none"))
    x = port(ab, "x", output=True)
    bl = new_node(name + "_mix", "transform::Blend")
    graph.addWire(a, port(bl, "a"))
    graph.addWire(b, port(bl, "b"))
    graph.addWire(x, port(bl, "blend"))
    d = apex.Dict(); d["components"] = comp; d["accurate"] = True
    graph.setNodeParms(bl, d)
    parent = port(bl, "result", output=True)
    if after is not None:
        # row vector (Houdini): local x parent; "after" goes on the local side
        parent = mult(name + "_parent", value(name + "_after", "Value<Matrix4>", after), parent)
    disconnect(port(nodes[ctrl], "parent"))
    disconnect(port(nodes[ctrl], "parentlocal"))
    graph.addWire(parent, port(nodes[ctrl], "parent"))
    # switch star, child of the control itself
    gt = new_node(name + "_is_other", "GreaterThan<Float>")
    graph.addWire(x, port(gt, "a"))
    d = apex.Dict(); d["b"] = 0.5
    graph.setNodeParms(gt, d)
    other = port(gt, "result", output=True)
    pos = to(name + "_switch_pos", ctrl, world(p_eng) * real(ctrl).inverted())
    sw = new_node(name + "_switch", "rig::AbstractControl")
    graph.addWire(port(pos, "xform", output=True), port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, name + "_switch_toggle")
    sc_ = apex.Dict()
    sc_["type"] = "__toggle__"; sc_["shapeoverride"] = "star"; sc_["color"] = COLOR_DEFAULT
    sc_["shapeoffset"] = hou.hmath.buildScale(STAR, STAR, STAR)
    pe_ = apex.Dict(); pe_["entries"] = apex.StringArray(inputs)
    sc_["parms"] = pe_
    sc_["script_callback:selection"] = SWITCH_CODE
    sc_["animatable"] = True
    m = apex.Dict(); m[ctrl] = ctrl
    st = apex.Dict()
    st["parm"] = name + ":x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = m
    st["mapping_b"] = m
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray([])
    sc_["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc_
    graph.setNodeProperties(sw, sp)
    chosen = new_node(name + "_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(value(name + "_color_default", "Value<Vector3>", COLOR_DEFAULT), port(chosen, "a"))
    graph.addWire(value(name + "_color_other", "Value<Vector3>", COLOR_OTHER), port(chosen, "b"))
    graph.addWire(other, port(chosen, "index"))
    cs = new_node(name + "_switch_shape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", output=True), port(cs, "control"))
    graph.addWire(port(chosen, "out", output=True), port(cs, "color"))
    if vis is not None:
        graph.addWire(vis, port(cs, "visibility"))


ROOT0 = real("root")
done = []
# row vector (Houdini): world = local x parent. A space attached to joint J = O x world(J), with O = (default parent at
# rest) x inverse(J at rest): at rest it gives the default parent.
for side in ("L", "R"):
    sx = 1.0 if side == "L" else -1.0
    # IK hand: world (root) <-> chest
    hand = side + "_hand_ik"
    O = ROOT0 * real("chest").inverted()
    space_switch(side + "_hand_space", hand, xf("root"), mult(side + "_hand_space_chest", value(side + "_hand_space_chest_rest", "Value<Matrix4>", O), xf("chest")),
          ALL_BITS, None, ["world", "chest"], pos_real(side + "_wrist") + np.array([0.0, 0.0, 0.03]),
          port(nodes[side + "_arm_is_ik"], "result", output=True))
    # IK foot: world (root) <-> cog
    pe = side + "_foot_ik"
    O = ROOT0 * real("cog").inverted()
    space_switch(side + "_foot_space", pe, xf("root"), mult(side + "_foot_space_cog", value(side + "_foot_space_cog_rest", "Value<Matrix4>", O), xf("cog")),
          ALL_BITS, None, ["world", "cog"], pos_real(side + "_ankle") + np.array([sx * 0.025, 0.005, -0.035]),
          port(nodes[side + "_leg_is_ik"], "result", output=True))
    done.append(side)

# head: the blend works in the world of the joint at zero (restlocal x parent) and only switches the rotation; then the parent of the joint
# = inverse(restlocal) x blend (so the joint at zero sits on the blend)
RL = graph.getNodeParms(nodes["head"])["restlocal"]
head_parent = [graph.nodeName(graph.portNode(c)) for p in graph.getInputPorts(nodes["head"]) if graph.portName(p) == "parent" for c in graph.connectedPorts(p)][0]
follow = mult("head_space_neck", value("head_space_rest", "Value<Matrix4>", RL), xf(head_parent))
O = RL * real(head_parent) * ROOT0.inverted()
fixed = mult("head_space_world", value("head_space_world_rest", "Value<Matrix4>", O), xf("root"))
space_switch("head_space", "head", follow, fixed, ROTATION_ONLY, RL.inverted(), ["neck", "world"],
      pos_real("head") + np.array([0.0, 0.035, -0.07]), None)

graph.compileProgram()
if graph.errors():
    raise hou.NodeError("Spaces graph does not compile: " + "; ".join(graph.errors()[:5]))
graph.setParms(apex.Dict())
graph.executeProgram()
skel = [p for p in geo.prims() if p.attribValue("name") == "Base.skel"][0].getEmbeddedGeometry()
joints = skel.pointStringAttribValues("name")
worst = max(float(np.linalg.norm(np.array((graph.getNodeOutputData(j, "xform") * real(j).inverted()).extractTranslates()))) for j in joints)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("spaces: hand world/chest and foot world/cog (%s), head neck/world; rest pose unchanged (%.6f mm)" % ("+".join(done), worst * 1000))
