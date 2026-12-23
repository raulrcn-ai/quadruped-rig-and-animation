"""Paw fix for the native IK/FK switch of Houdini 22 (Python SOP after the last Foot).

Workflow step: 8 (IK/FK per limb). Houdini 22 model, rig built with the native Limb + Foot components.
New character: LEGS (leg and foot component names, the hock/carpus joint, the paw joint), PIVOTS_RESET,
and the chain table inside the loop (shoulder/elbow, hip/knee).
Check: examples/houdini/switch_real_h22.py (real click, both ways, with turned poses); the node comment
lists how far C is from the identity for each paw.
How to load and run the examples: examples/houdini/h22/README.md.

The 22 Limb + Foot already create the switch (<leg>_config_ikfk_switch) and match the leg, but the map takes
BallRot_ctrl to a rigid proxy of the FK paw. The IK paw comes from a lookat (Ball_ctrl -> child point of BallRot),
which does not turn as a rigid body with BallRot: paw_turn = C^T . BallRot_turn . C, with C fixed per paw.
Without this fix, FK->IK with the paw turned makes the toe tips jump by several millimetres.

Per paw, this node:
  * measures C and the rest P0 by evaluating a copy of the graph (three 2-degree turns of BallRot, SVD);
  * creates <BallRot>_swframe (tied to the FK carpus/hock in the rest relation of BallRot's parent) and
    <BallRot>_swmatch (its child, r = Explode(C . P0^T . FK_paw_turn . C^T)), with s promoted so the
    callback finds the xform in control_data;
  * replaces the BallRot target in the switch's mapping_b with <BallRot>_swmatch and adds the pivots
    (Heel, ToeTip, TiltA, TiltB, Ball) to reset_b, because the target assumes a paw with no roll.
No backticks in this file (HScript expands them)."""
import apex
import hou
import numpy as np

node = hou.pwd()
geo = node.geometry()
LEGS = []
for S in "LR":
    LEGS.append(dict(leg=S + "_frontleg", foot=S + "_frontfoot", joint=S + "_carpus", ball=S + "_frontball"))
    LEGS.append(dict(leg=S + "_hindleg", foot=S + "_hindfoot", joint=S + "_hock", ball=S + "_hindball"))
PIVOTS_RESET = ["Heel_ctrl", "ToeTip_ctrl", "TiltA_ctrl", "TiltB_ctrl", "Ball_ctrl"]

rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]

ev = apex.Graph()
ev.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev.compileProgram()


def evaluate(parms):
    d = apex.Dict()
    for k, v in parms.items():
        d[k] = hou.Vector3(v)
    ev.setParms(d)
    ev.executeProgram()


def real(name):
    return ev.getNodeOutputData(name, "xform")


def m3(m):
    return np.array(hou.Matrix3(m).asTupleOfTuples())


def to_m4(a):
    return hou.Matrix4(hou.Matrix3([[float(x) for x in row] for row in a]))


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


def parent_name(name):
    for p in graph.getInputPorts(nodes[name]):
        if graph.portName(p) == "parent":
            return [graph.nodeName(graph.portNode(s)) for s in graph.connectedPorts(p)][0]


def xform_node(name, parent, restlocal, promote_s=False):
    nid = add(name, "TransformObject")
    graph.addWire(port(nodes[parent], "xform", out=True), port(nid, "parent"))
    d = apex.Dict()
    d["restlocal"] = restlocal
    graph.setNodeParms(nid, d)
    if promote_s:
        graph.promoteInput(port(nid, "s"), PARMS, name + "_s")
        c = apex.Dict()
        c["shapeoverride"] = "none"
        pr = apex.Dict()
        pr["control"] = c
        graph.setNodeProperties(nid, pr)
    return nid


report = []
for L in LEGS:
    leg, foot, joint, ball = L["leg"], L["foot"], L["joint"], L["ball"]
    br = foot + "BallRot_ctrl"
    if br + "_swmatch" in nodes or br not in nodes:
        continue
    rl_ball = graph.getNodeParms(nodes[ball])["restlocal"]

    def paw_local(r):
        evaluate({br + "_r": r})
        return m3(real(ball) * real(joint).inverted() * rl_ball.inverted())

    p0 = paw_local((0, 0, 0))
    rows = []
    for k in range(3):
        r = [0.0, 0.0, 0.0]
        r[k] = 2.0
        D = p0.T @ paw_local(r)
        ax = np.array([D[1, 2] - D[2, 1], D[2, 0] - D[0, 2], D[0, 1] - D[1, 0]])
        rows.append(ax / np.linalg.norm(ax))
    U, _, Vt = np.linalg.svd(np.array(rows))
    C = U @ Vt
    evaluate({})
    brpar = parent_name(br)
    REAL_par, REAL_joint = real(brpar), real(joint)

    # FK turn of the paw (local, without the rest)
    bfk = nodes[ball + "_fk"]
    rl_bfk = graph.getNodeParms(bfk)["restlocal"]
    paw_fk = mult(ball + "_sw_fknorest", port(bfk, "localxform", out=True),
                  value(ball + "_sw_fkrestinv", "Value<Matrix4>", rl_bfk.inverted()))
    rb = mult(br + "_swrot_b", mult(br + "_swrot_a", value(br + "_swCP0t", "Value<Matrix4>", to_m4(C @ p0.T)), paw_fk),
              value(br + "_swCt", "Value<Matrix4>", to_m4(C.T)))
    exb = add(br + "_swexplode", "transform::Explode")
    graph.addWire(rb, port(exb, "m"))
    xform_node(br + "_swframe", joint + "_fk", REAL_par * REAL_joint.inverted())
    tb = xform_node(br + "_swmatch", br + "_swframe", graph.getNodeParms(nodes[br])["restlocal"], promote_s=True)
    graph.addWire(port(exb, "r", out=True), port(tb, "r"))

    # Leg FK -> IK in the relation of the IK's EVALUATED rest: the native ikproxy uses the bind rest, and the
    # IK's rest error (about a millimetre at the hock) added up on every round-trip switch.
    chain = {"_frontleg": ("_shoulder", "_elbow"), "_hindleg": ("_hip", "_knee")}[leg[1:]]
    S = leg[0]
    pairs = ((leg + "Root_ik", S + chain[0]), (leg + "Polevec_ik", S + chain[1]), (foot + "Ankle_ik", joint))
    leg_targets = {}
    for c, j in pairs:
        xform_node(c + "_swmatch", j + "_fk", real(c) * real(j).inverted(), promote_s=True)
        leg_targets[c] = c + "_swmatch"
    # Paw IK -> FK: the native map uses a proxy of BallRot, which ignores the roll of Ball_ctrl; use the real paw
    xform_node(ball + "_swproxy", ball, hou.Matrix4(1), promote_s=True)

    # native switch: new targets and pivots zeroed on the way back to IK
    sw = nodes[leg + "_config_ikfk_switch"]
    props = graph.getNodeProperties(sw)
    ctrl = props["control"]
    st = ctrl["script_callback:settings"]
    mb = st["mapping_b"]
    mb[br] = br + "_swmatch"
    for c, t in leg_targets.items():
        mb[c] = t
    st["mapping_b"] = mb
    ma = st["mapping_a"]
    ma[ball + "_fk"] = ball + "_swproxy"
    st["mapping_a"] = ma
    reset = [x for x in st["reset_b"]]
    for pv in PIVOTS_RESET:
        if foot + pv in nodes and foot + pv not in reset:
            reset.append(foot + pv)
    st["reset_b"] = apex.StringArray(reset)
    ctrl["script_callback:settings"] = st
    props["control"] = ctrl
    graph.setNodeProperties(sw, props)
    report.append("%s: C deviation from the identity %.1f degrees" % (foot, np.degrees(np.arccos(np.clip((np.trace(C) - 1) / 2, -1, 1)))))

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(report))
