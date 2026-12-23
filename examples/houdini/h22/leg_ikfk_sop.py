# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22), Houdini 22.0.466 ----
# Workflow step: 8 (Assembly). What it does: own IK/FK for the leg with TwoBoneIK, a reverse foot (heel > toe tip >
#   edges > ball) and a gear control for the switch.
# Where it goes: Python SOP after the arm (rig_arm_ikfk).
# New character: joints <side>_hip, _knee, _ankle, _ball; POLE_PARENT, POLE_DIST, PIVOTS_L (measured on the character's sole).
# Check: test_leg_ikfk.py; the switch through the real click.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_leg_ikfk): IK, reverse foot and FK/IK switch on the legs.
# Same path as the arms (arm_ikfk_sop.py; the native Limb/Foot components do not fit this skeleton):
#   * FK: new <joint>_fk (hip, knee, ankle, ball) with the restlocal, order and properties of the joint; the
#     promoted parameter keeps the SAME name (L_hip_r...). The toes stay FK, children of the ball.
#   * IK: rig::TwoBoneIK hip-knee-ankle with the rest chain held to the pelvis; knee pole in front.
#   * Reverse foot (order of the pivots: heel -> toe tip -> outer edge -> inner edge -> ball):
#       <side>_foot_ik (at the ankle, world axes, child of root)
#         heel_piv (heel on the ground) > toetip_piv (toe tip on the ground) > tiltout_piv > tiltin_piv (edges on the
#         ball line) > ball_piv (at the ball: lifts the heel with the toes on the ground) > ankle target (IK goal)
#                                           > toes_ik (at the ball, ball axes: rotation of the toes/ball)
#     Pivots with world axes: X = roll forward/back, Z = tilt sideways.
#   * local of each deform joint = TwoWaySwitch(IK, FK) x inverse(restlocal) (the local input of the
#     TransformObject is an offset on top of the restlocal); value <side>_leg_ikfk (0 IK, 1 FK; opens in FK).
#   * gear control <side>_leg_ikfk_switch with the native callback (matches the pose; zeroes the pivots when going to IK).
# No backticks in this file (HScript expands them).
import apex
import hou
import numpy as np

DEFAULT_FK = 1.0
POLE_DIST = 0.08                   # m, in front of the knee
POLE_PARENT = "pelvis"
SW_SCALE, SW_ROT = 0.077, (0, 90, 0)
COLOR_IK, COLOR_FK = hou.Vector3(1.0, 0.55, 0.0), hou.Vector3(0.2, 0.9, 0.3)
# pivots measured on the sole (L side, metres; R is the mirror in x)
PIVOTS_L = {"heel": (0.0775, 0.0, -0.0543), "toetip": (0.0924, 0.0, 0.0569),
           "tiltout": (0.1229, 0.0, 0.0131), "tiltin": (0.0607, 0.0, 0.0131)}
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


def evaluate(parms):
    d = apex.Dict()
    for k, v in parms.items():
        d[k] = float(v) if isinstance(v, (int, float)) else hou.Vector3(v)
    ev.setParms(d)
    ev.executeProgram()


def real(name):
    return ev.getNodeOutputData(name, "xform")


def port(nid, name, output=False):
    for p in (graph.getOutputPorts(nid) if output else graph.getInputPorts(nid)):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No port %s on %s." % (name, graph.nodeName(nid)))


def new_node(name, cb):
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


def invert(name, a):
    nid = new_node(name, "Invert<Matrix4>")
    graph.addWire(a, port(nid, "a"))
    return port(nid, "result", output=True)


def disconnect(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


def control_props(shape, extra=None):
    c = apex.Dict(); c["shapeoverride"] = shape
    d = apex.Dict(); d["control"] = c
    for k, v in (extra or {}).items():
        d[k] = v
    return d


def to(name, parent, restlocal, promote=(), shape=None, rord=None):
    nid = new_node(name, "TransformObject")
    if parent is not None:
        graph.addWire(port(nodes[parent], "xform", output=True), port(nid, "parent"))
        graph.addWire(port(nodes[parent], "localxform", output=True), port(nid, "parentlocal"))
    d = apex.Dict(); d["restlocal"] = restlocal
    if rord is not None:
        d["rord"] = rord
    graph.setNodeParms(nid, d)
    for channel in promote:
        graph.promoteInput(port(nid, channel), PARMS, name + "_" + channel)
    if shape is not None:
        graph.setNodeProperties(nid, control_props(shape, {"promote": " ".join(promote)} if promote else None))
    return nid


def target(name, parent, restlocal):
    nid = to(name, parent, restlocal)
    graph.promoteInput(port(nid, "s"), PARMS, name + "_s")
    graph.setNodeProperties(nid, control_props("none"))
    return nid


def show_when(ctrl, flag):
    cs = new_node(ctrl + "_vis", "rig::ControlShape")
    graph.addWire(port(nodes[ctrl], "xform", output=True), port(cs, "control"))
    graph.addWire(flag, port(cs, "visibility"))


def world(p):
    return hou.hmath.buildTranslate(*p)


done = []
for side in ("L", "R"):
    hp, kn, an, ba, pv = side + "_hip", side + "_knee", side + "_ankle", side + "_ball", "pelvis"
    if hp + "_fk" in nodes:
        continue
    sx = 1.0 if side == "L" else -1.0
    evaluate({})
    REAL = {n: real(n) for n in (hp, kn, an, ba, pv, "root", POLE_PARENT)}
    # pole: the ankle moves where the knee flexion (+Z) takes it; the knee points the other way
    evaluate({kn + "_r": (0, 0, 10)})
    dtorn = np.array(real(an).extractTranslates()) - np.array(REAL[an].extractTranslates())
    evaluate({})
    p_hp, p_kn = np.array(REAL[hp].extractTranslates()), np.array(REAL[kn].extractTranslates())
    p_an, p_ba = np.array(REAL[an].extractTranslates()), np.array(REAL[ba].extractTranslates())
    # bent leg: the pole goes to the side where the knee leaves the hip-ankle line (the front). The arm's formula
    # (perpendicular to the upper bone) only works for a straight chain: here it put the pole downward.
    u = (p_an - p_hp) / np.linalg.norm(p_an - p_hp)
    off = (p_kn - p_hp) - ((p_kn - p_hp) @ u) * u
    if np.linalg.norm(off) > 0.001:
        dirp = off / np.linalg.norm(off)
    else:
        coxa = (p_kn - p_hp) / np.linalg.norm(p_kn - p_hp)
        dirp = -(dtorn - (dtorn @ coxa) * coxa); dirp /= np.linalg.norm(dirp)
    pole_world = p_kn + POLE_DIST * dirp
    piv = {k: np.array([sx * v[0], v[1], v[2]]) for k, v in PIVOTS_L.items()}
    if side == "R":   # on R the outer and the inner edge swap sides in x
        piv["tiltout"], piv["tiltin"] = np.array([sx * PIVOTS_L["tiltout"][0], 0.0, PIVOTS_L["tiltout"][2]]), np.array([sx * PIVOTS_L["tiltin"][0], 0.0, PIVOTS_L["tiltin"][2]])

    # --- new FK (hip, knee, ankle, ball) ---
    parent = pv
    for j in (hp, kn, an, ba):
        fk = new_node(j + "_fk", "TransformObject")
        pj = graph.getNodeParms(nodes[j]); d = apex.Dict()
        for k in pj.keys():
            if k in ("restlocal", "rord", "xord", "scaleinheritance"):
                d[k] = pj[k]
        graph.setNodeParms(fk, d)
        pr = graph.getNodeProperties(nodes[j]); dp = apex.Dict()
        for k in pr.keys():
            if not k.startswith("mapping:"):
                dp[k] = pr[k]
        graph.setNodeProperties(fk, dp)
        graph.addWire(port(nodes[parent], "xform", output=True), port(fk, "parent"))
        graph.addWire(port(nodes[parent], "localxform", output=True), port(fk, "parentlocal"))
        source = list(graph.connectedPorts(port(nodes[j], "r")))
        disconnect(port(nodes[j], "r"))
        for f in source:
            graph.addWire(f, port(fk, "r"))
        parent = j + "_fk"

    # --- reverse foot ---
    foot = side + "_foot_ik"
    to(foot, "root", world(p_an) * REAL["root"].inverted(), promote=("t", "r"), shape="box_wires")
    chain = [(side + "_heel_piv", "heel"), (side + "_toetip_piv", "toetip"), (side + "_tiltout_piv", "tiltout"), (side + "_tiltin_piv", "tiltin")]
    # pivot axes: positive = the useful motion, the same on both sides (a design choice):
    #   heel +X lifts the toe tip; toe tip +X raises the heel; ball +X raises the heel with the toes on the ground;
    #   edge +Z rolls the foot up onto it. Without this (world axes) heel +X pushed the toe tip into the ground and the
    #   same edge lifted the foot on L and sank it on R. Turning = 180 degrees in Y (X and Z flip direction).
    flip = hou.hmath.buildRotate(0, 180, 0)
    flipped = {"heel"} | ({"tiltout"} if side == "L" else {"tiltin"})
    parent_m, parent_n = world(p_an), foot
    for name, k in chain:
        m_piv = (flip if k in flipped else hou.Matrix4(1)) * world(piv[k])
        to(name, parent_n, m_piv * parent_m.inverted(), promote=("r",), shape="ball_wires")
        parent_m, parent_n = m_piv, name
    bpiv = side + "_ball_piv"
    to(bpiv, parent_n, world(p_ba) * parent_m.inverted(), promote=("r",), shape="circle_wires")
    ankle_target = side + "_ankle_goal"
    to(ankle_target, bpiv, REAL[an] * world(p_ba).inverted())
    fingers = side + "_toes_ik"
    to(fingers, parent_n, REAL[ba] * parent_m.inverted(), promote=("r",), shape="circle_wires", rord=graph.getNodeParms(nodes[ba])["rord"])

    # --- IK hip-knee-ankle ---
    to(hp + "_ikrest", pv, REAL[hp] * REAL[pv].inverted())
    to(kn + "_ikrest", hp + "_ikrest", REAL[kn] * REAL[hp].inverted())
    to(an + "_ikrest", kn + "_ikrest", REAL[an] * REAL[kn].inverted())
    pole = side + "_knee_pole"
    to(pole, POLE_PARENT, world(pole_world) * REAL[POLE_PARENT].inverted(), promote=("t",), shape="ball_wires")
    ik = new_node(side + "_leg_twobone", "rig::TwoBoneIK")
    graph.addWire(port(nodes[hp + "_ikrest"], "xform", output=True), port(ik, "root"))
    graph.addWire(port(nodes[kn + "_ikrest"], "xform", output=True), port(ik, "mid"))
    graph.addWire(port(nodes[an + "_ikrest"], "xform", output=True), port(ik, "tip"))
    graph.addWire(port(nodes[hp + "_ikrest"], "xform", output=True), port(ik, "rootdriver"))
    graph.addWire(port(nodes[pole], "xform", output=True), port(ik, "twist"))
    graph.addWire(port(nodes[ankle_target], "xform", output=True), port(ik, "goal"))
    d = apex.Dict(); d["stretch"] = False; d["blend"] = 1.0
    graph.setNodeParms(ik, d)
    root_o, mid_o, tip_o = (port(ik, n, output=True) for n in ("rootout", "midout", "tipout"))
    exm = new_node(side + "_ankle_goal_explode", "transform::Explode")
    graph.addWire(port(nodes[ankle_target], "xform", output=True), port(exm, "m"))
    exp = new_node(side + "_leg_tip_explode", "transform::Explode")
    graph.addWire(tip_o, port(exp, "m"))
    sub = new_node(side + "_leg_tip_delta", "Subtract<Vector3>")
    graph.addWire(port(exp, "t", output=True), port(sub, "a"))
    graph.addWire(port(exm, "t", output=True), graph.addSubPort(port(sub, "b"), "b0"))
    tb = new_node(side + "_leg_tip_translate", "transform::Build")
    graph.addWire(port(sub, "result", output=True), port(tb, "t"))
    ankle_world = mult(side + "_leg_ankle_world", port(nodes[ankle_target], "xform", output=True), port(tb, "m", output=True))
    loc_hp = mult(hp + "_ik_local", root_o, invert(pv + "_inv_ik_" + side, port(nodes[pv], "xform", output=True)))
    loc_kn = mult(kn + "_ik_local", mid_o, invert(hp + "_ikout_inv", root_o))
    loc_an = mult(an + "_ik_local", ankle_world, invert(kn + "_ikout_inv", mid_o))
    loc_ba = mult(ba + "_ik_local", port(nodes[fingers], "xform", output=True), invert(an + "_ikworld_inv", ankle_world))

    # --- switch value and local of the joints ---
    ab = new_node(side + "_leg_ikfk", "rig::AbstractControl")
    d = apex.Dict(); d["x"] = DEFAULT_FK
    graph.setNodeParms(ab, d)
    graph.promoteInput(port(ab, "x"), PARMS, side + "_leg_ikfk_x")
    graph.addWire(port(nodes[pv], "xform", output=True), port(ab, "xform"))
    graph.setNodeProperties(ab, control_props("none"))
    gt = new_node(side + "_leg_is_fk", "GreaterThan<Float>")
    graph.addWire(port(ab, "x", output=True), port(gt, "a"))
    d = apex.Dict(); d["b"] = 0.5
    graph.setNodeParms(gt, d)
    is_fk = port(gt, "result", output=True)
    nt = new_node(side + "_leg_is_ik", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_ik = port(nt, "result", output=True)
    for j, loc_ik in ((hp, loc_hp), (kn, loc_kn), (an, loc_an), (ba, loc_ba)):
        tw = new_node(j + "_ikfk_local", "TwoWaySwitch<Matrix4>")
        graph.addWire(loc_ik, port(tw, "a"))
        graph.addWire(port(nodes[j + "_fk"], "localxform", output=True), port(tw, "b"))
        graph.addWire(is_fk, port(tw, "index"))
        rest_j = graph.getNodeParms(nodes[j])["restlocal"]
        semrest = mult(j + "_ikfk_semrest", port(tw, "out", output=True), value(j + "_rest_inv", "Value<Matrix4>", rest_j.inverted()))
        disconnect(port(nodes[j], "local"))
        graph.addWire(semrest, port(nodes[j], "local"))

    # --- matching ---
    map_a = apex.Dict()
    for j in (hp, kn, an, ba):
        target(j + "_swproxy", j, hou.Matrix4(1))
        map_a[j + "_fk"] = j + "_swproxy"
    map_b = apex.Dict()
    target(foot + "_swmatch", an, world(p_an) * REAL[an].inverted())
    map_b[foot] = foot + "_swmatch"
    target(pole + "_swmatch", kn, world(pole_world) * REAL[kn].inverted())
    map_b[pole] = pole + "_swmatch"
    target(fingers + "_swmatch", ba, hou.Matrix4(1))
    map_b[fingers] = fingers + "_swmatch"
    pivots = [n for n, _ in chain] + [bpiv]

    # --- visibility ---
    for j in (hp, kn, an, ba):
        show_when(j + "_fk", is_fk)
    for c in [foot, pole, fingers] + pivots:
        show_when(c, is_ik)

    # --- gear control next to the hip (child of the pelvis) ---
    p_eng = p_hp + np.array([sx * 0.06, 0.0, -0.06])
    pos = to(side + "_leg_switch_pos", pv, world(p_eng) * REAL[pv].inverted())
    sw = new_node(side + "_leg_ikfk_switch", "rig::AbstractControl")
    graph.addWire(port(pos, "xform", output=True), port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, side + "_leg_ikfk_switch_toggle")
    sc_ = apex.Dict()
    sc_["type"] = "__toggle__"; sc_["shapeoverride"] = "cogwheel"; sc_["color"] = COLOR_FK
    sc_["shapeoffset"] = hou.hmath.buildScale(SW_SCALE, SW_SCALE, SW_SCALE) * hou.hmath.buildRotate(*SW_ROT)
    pe_ = apex.Dict(); pe_["entries"] = apex.StringArray(["IK", "FK"])
    sc_["parms"] = pe_
    sc_["script_callback:selection"] = SWITCH_CODE
    sc_["animatable"] = True
    st = apex.Dict()
    st["parm"] = side + "_leg_ikfk:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = map_a
    st["mapping_b"] = map_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray(pivots)
    sc_["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc_
    graph.setNodeProperties(sw, sp)
    chosen = new_node(side + "_leg_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(value(side + "_leg_color_ik", "Value<Vector3>", COLOR_IK), port(chosen, "a"))
    graph.addWire(value(side + "_leg_color_fk", "Value<Vector3>", COLOR_FK), port(chosen, "b"))
    graph.addWire(is_fk, port(chosen, "index"))
    cs = new_node(side + "_leg_ikfk_switch_shape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", output=True), port(cs, "control"))
    graph.addWire(port(chosen, "out", output=True), port(cs, "color"))
    done.append("%s (pole %s)" % (side, np.round(dirp, 2)))

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("IK/FK and reverse foot on the legs: " + "; ".join(done))
