# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 8 (Assembly). Does: own IK/FK for the arm with TwoBoneIK, hand target in the wrist orientation, pole on the
#   chest, palm pivots (planted paw), finger roots in the IK and a gear control for the switch that matches the pose.
# Where it goes: Python SOP after the twist, the half-rotations and the elbow (rig_twist_swing, rig_halves_3d, rig_elbow_half).
# Change for a new character: joints <side>_scapula, _shoulder, _elbow, _wrist and the fingers in FINGER_ROOTS; POLE_PARENT,
#   POLE_DIST, PALM (pivots measured on the character's skin), FLIP, SW_SCALE.
# How to check: test_arm_ikfk.py, test_paw_ikfk.py, test_wrist_ik.py; switch by real click.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_arm_ikfk): IK and FK/IK switch on the arms.
# Why not the Limb component of 22.0.466: on this skeleton it did not create the elbow FK
# ("Failed to parent L_shoulder_fk to L_shoulder_fk"), with a list, with a tag and with a clean guide (see references/houdini/ik-fk-limbs.md).
# Same mechanism the Limb uses (read from its graph), done by hand:
#   * FK: new <joint>_fk (shoulder, elbow, wrist) with the restlocal, the order and the properties of the joint (the shoulder
#     zero in A pose comes along). The promoted parameter keeps the SAME name (L_shoulder_r...), only the node changes:
#     saved poses, scripts and keys still work in FK.
#   * IK: rig::TwoBoneIK with the rest chain (control zero) attached to the scapula; target <side>_hand_ik (child of
#     root, in the wrist orientation: rotating the target rotates the hand) and pole <side>_elbow_pole (child of the chest),
#     behind the elbow in the bend plane.
#   * the local of each deform joint comes from TwoWaySwitch(IK, FK) by the value <side>_arm_ikfk (0 = IK, 1 = FK);
#     hard switch, no blend in between (blending very different matrices flips the bone).
#   * gear control <side>_arm_ikfk_switch: native callback (apex.stateutils_2.spaceSwitchControlAction) that matches the pose
#     both ways; the controls of the mode that is off are hidden.
# The twist (rig_twist_swing), the half-rotations (rig_halves_3d) and the elbow (rig_elbow_half) read the deform joint,
# so they stay the same. No backticks in this file (HScript expands them).
import apex
import hou
import numpy as np

DEFAULT_FK = 1.0                     # the rig opens in FK; 0 = IK
POLE_DIST = 0.07                    # m, behind the elbow
POLE_PARENT = "chest"
SW_SCALE, SW_ROT = 0.077, (0, 90, 0)   # gear ~2 cm (scale it to the character), facing the side view
COLOR_IK, COLOR_FK = hou.Vector3(1.0, 0.55, 0.0), hou.Vector3(0.2, 0.9, 0.3)
# paw: support points of the palm in the frame of the L wrist (meters), measured on the skin.
# The palm is the +Y side (the fingers close toward +Y); X goes from the wrist to the middle finger; Z from the index (-) to the pinky (+).
#   heel = wrist pad; tip = tip of the middle finger; out = pinky edge; in = index edge
#   (edges on the knuckle line, like the foot edges on the ball line). The knuckle pivot sits on the line of the
#   roots of the 4 fingers (mean of the joints), as the foot ball_piv sits on the ball: so the finger roots do not slide.
PALM = {"heel": (0.003, 0.0088, 0.0), "tip": (0.065, 0.0137, 0.004),
         "out": (0.026, 0.010, 0.0178), "in": (0.028, 0.010, -0.0133)}
# pivots turned 180 degrees so that positive = useful motion on both sides (measured: test_paw_ikfk.py)
# (pad and pinky edge came reversed; 180 on Y as on the foot: X and Z flip direction, Y stays)
FLIP = {(l, k): "Y" for l in ("L", "R") for k in ("heel", "out")}
FINGER_ROOTS = ("index", "middle", "ring", "pinky")      # the thumb stays fixed to the palm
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

# rest pose evaluated (all controls at zero) on a copy of the graph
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


def control_props(shape, color=None, scale=None, rot=None, extra=None):
    c = apex.Dict()
    c["shapeoverride"] = shape
    if color is not None:
        c["color"] = hou.Vector3(color)
    if scale is not None:
        so = hou.hmath.buildScale(scale, scale, scale)
        if rot is not None:
            so = so * hou.hmath.buildRotate(*rot)
        c["shapeoffset"] = so
    d = apex.Dict(); d["control"] = c
    for k, v in (extra or {}).items():
        d[k] = v
    return d


def to(name, parent, restlocal, promote=(), shape=None):
    nid = new_node(name, "TransformObject")
    if parent is not None:
        graph.addWire(port(nodes[parent], "xform", output=True), port(nid, "parent"))
        graph.addWire(port(nodes[parent], "localxform", output=True), port(nid, "parentlocal"))
    d = apex.Dict(); d["restlocal"] = restlocal
    graph.setNodeParms(nid, d)
    for channel in promote:
        graph.promoteInput(port(nid, channel), PARMS, name + "_" + channel)
    if shape is not None:
        graph.setNodeProperties(nid, control_props(shape, extra={"promote": " ".join(promote)} if promote else None))
    return nid


def target(name, parent, restlocal):
    # match target: s promoted so it enters control_data (the callback reads its xform), no shape drawn
    nid = to(name, parent, restlocal)
    graph.promoteInput(port(nid, "s"), PARMS, name + "_s")
    graph.setNodeProperties(nid, control_props("none"))
    return nid


def show_when(ctrl, flag):
    cs = new_node(ctrl + "_vis", "rig::ControlShape")
    graph.addWire(port(nodes[ctrl], "xform", output=True), port(cs, "control"))
    graph.addWire(flag, port(cs, "visibility"))


def m3(m):
    return np.array(hou.Matrix3(m).asTupleOfTuples())


done = []
evaluate({})
HAND_L = real("L_wrist")
for side in ("L", "R"):
    sh, el, wr, sc = side + "_shoulder", side + "_elbow", side + "_wrist", side + "_scapula"
    if sh + "_fk" in nodes:
        continue
    evaluate({})
    REAL = {n: real(n) for n in (sh, el, wr, sc, "root", "chest", POLE_PARENT)}
    # pole direction: the wrist moves where the elbow flexion (+Z) takes it; the elbow points the other way
    evaluate({el + "_r": (0, 0, 10)})
    dwrist = np.array(real(wr).extractTranslates()) - np.array(REAL[wr].extractTranslates())
    evaluate({})
    p_sh, p_el = np.array(REAL[sh].extractTranslates()), np.array(REAL[el].extractTranslates())
    arm = (p_el - p_sh) / np.linalg.norm(p_el - p_sh)
    dirp = -(dwrist - (dwrist @ arm) * arm); dirp /= np.linalg.norm(dirp)
    pole_world = p_el + POLE_DIST * dirp

    # --- new FK ---
    parent = sc
    for j in (sh, el, wr):
        fk = new_node(j + "_fk", "TransformObject")
        pj = graph.getNodeParms(nodes[j]); d = apex.Dict()
        for k in pj.keys():
            if k in ("restlocal", "rord", "xord", "scaleinheritance", "shoulder_zero_applied", "shoulder_zero_angle"):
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

    # --- IK: rest chain attached to the scapula, target, pole, solver ---
    to(sh + "_ikrest", sc, REAL[sh] * REAL[sc].inverted())
    to(el + "_ikrest", sh + "_ikrest", REAL[el] * REAL[sh].inverted())
    to(wr + "_ikrest", el + "_ikrest", REAL[wr] * REAL[el].inverted())
    hand = side + "_hand_ik"
    to(hand, "root", REAL[wr] * REAL["root"].inverted(), promote=("t", "r"), shape="box_wires")
    # same rotation order as the FK wrist (ZYX: twist on the outside); otherwise asking for (twist, deviation, flexion) on the
    # IK hand gave a different rotation than in FK (measured in test_wrist_ik.py)
    d = apex.Dict(); d["restlocal"] = REAL[wr] * REAL["root"].inverted(); d["rord"] = graph.getNodeParms(nodes[wr])["rord"]
    graph.setNodeParms(nodes[hand], d)
    pole = side + "_elbow_pole"
    # pole attached to the CHEST (the elbow points backward relative to the body). Attached to the hand target, like the
    # Limb default, the pole fell on the shoulder-hand line in a common arc in front of the body and the arm flipped 176 degrees (sweep test).
    to(pole, POLE_PARENT, hou.hmath.buildTranslate(*pole_world) * REAL[POLE_PARENT].inverted(), promote=("t",), shape="ball_wires")

    # --- paw: pivots on the palm, in the hand frame, children of the hand target ---
    #   hand > pad > finger tips > pinky edge > index edge > knuckles > wrist target (goal)
    #                                                                > finger control (root of the 4 fingers)
    #   L pivots measured on the skin (wrist frame); R is the mirror in world x
    Rw4 = hou.Matrix4(REAL[wr].extractRotationMatrix3())
    def in_world(p_loc):
        pw_l = np.array(HAND_L.extractTranslates()); Rl = np.array(HAND_L.extractRotationMatrix3().asTupleOfTuples())
        p = pw_l + np.array(p_loc) @ Rl
        return p if side == "L" else p * np.array([-1.0, 1.0, 1.0])
    def m_piv(name_k, p_loc):
        f = FLIP.get((side, name_k))
        v = hou.hmath.buildRotate(*{"X": (180, 0, 0), "Y": (0, 180, 0), "Z": (0, 0, 180)}[f]) if f else hou.Matrix4(1)
        return v * Rw4 * hou.hmath.buildTranslate(*in_world(p_loc))
    hand_pivots = []
    parent_m, parent_n = REAL[wr], hand
    for name_k in ("heel", "tip", "out", "in"):
        name = side + "_palm" + name_k + "_piv"
        M = m_piv(name_k, PALM[name_k])
        to(name, parent_n, M * parent_m.inverted(), promote=("r",), shape="ball_wires")
        hand_pivots.append(name); parent_m, parent_n = M, name
    # knuckles: mean of the roots of the 4 fingers in the wrist frame (z on the hand axis)
    Rw = np.array(REAL[wr].extractRotationMatrix3().asTupleOfTuples()); tw_ = np.array(REAL[wr].extractTranslates())
    q = np.mean([(np.array(real(side + "_" + f + "1").extractTranslates()) - tw_) @ Rw.T for f in FINGER_ROOTS], axis=0)
    p_kn = tw_ + np.array([q[0], q[1], 0.0]) @ Rw
    f = FLIP.get((side, "knuckle"))
    M_kn = (hou.hmath.buildRotate(*{"X": (180, 0, 0), "Y": (0, 180, 0), "Z": (0, 0, 180)}[f]) if f else hou.Matrix4(1)) * Rw4 * hou.hmath.buildTranslate(*p_kn)
    kn_piv = side + "_palmknuckle_piv"
    to(kn_piv, parent_n, M_kn * parent_m.inverted(), promote=("r",), shape="circle_wires")
    hand_pivots.append(kn_piv)
    wrist_target = side + "_wrist_goal"
    to(wrist_target, kn_piv, REAL[wr] * M_kn.inverted())
    fingers = side + "_fingers_ik"
    M_f = Rw4 * hou.hmath.buildTranslate(*p_kn)
    to(fingers, parent_n, M_f * parent_m.inverted(), promote=("r",), shape="circle_wires")

    ik = new_node(side + "_arm_twobone", "rig::TwoBoneIK")
    graph.addWire(port(nodes[sh + "_ikrest"], "xform", output=True), port(ik, "root"))
    graph.addWire(port(nodes[el + "_ikrest"], "xform", output=True), port(ik, "mid"))
    graph.addWire(port(nodes[wr + "_ikrest"], "xform", output=True), port(ik, "tip"))
    graph.addWire(port(nodes[sh + "_ikrest"], "xform", output=True), port(ik, "rootdriver"))
    graph.addWire(port(nodes[pole], "xform", output=True), port(ik, "twist"))
    graph.addWire(port(nodes[wrist_target], "xform", output=True), port(ik, "goal"))
    d = apex.Dict(); d["stretch"] = False; d["blend"] = 1.0
    graph.setNodeParms(ik, d)
    root_o, mid_o, tip_o = (port(ik, n, output=True) for n in ("rootout", "midout", "tipout"))
    # IK wrist: orientation of the target, position where the solver got to (equal to the target when it reaches)
    exm = new_node(side + "_hand_ik_explode", "transform::Explode")
    graph.addWire(port(nodes[wrist_target], "xform", output=True), port(exm, "m"))
    exp = new_node(side + "_arm_tip_explode", "transform::Explode")
    graph.addWire(tip_o, port(exp, "m"))
    sub = new_node(side + "_arm_tip_delta", "Subtract<Vector3>")
    graph.addWire(port(exp, "t", output=True), port(sub, "a"))
    graph.addWire(port(exm, "t", output=True), graph.addSubPort(port(sub, "b"), "b0"))
    tb = new_node(side + "_arm_tip_translate", "transform::Build")
    graph.addWire(port(sub, "result", output=True), port(tb, "t"))
    wrist_world = mult(side + "_arm_wrist_world", port(nodes[wrist_target], "xform", output=True), port(tb, "m", output=True))
    loc_sh = mult(sh + "_ik_local", root_o, invert(sc + "_inv_ik", port(nodes[sc], "xform", output=True)))
    loc_el = mult(el + "_ik_local", mid_o, invert(sh + "_ikout_inv", root_o))
    loc_wr = mult(wr + "_ik_local", wrist_world, invert(el + "_ikout_inv", mid_o))

    # --- switch value (0 = IK, 1 = FK) and local of each deform joint ---
    ab = new_node(side + "_arm_ikfk", "rig::AbstractControl")
    d = apex.Dict(); d["x"] = DEFAULT_FK
    graph.setNodeParms(ab, d)
    graph.promoteInput(port(ab, "x"), PARMS, side + "_arm_ikfk_x")
    graph.addWire(port(nodes[sc], "xform", output=True), port(ab, "xform"))
    graph.setNodeProperties(ab, control_props("none"))
    x = port(ab, "x", output=True)
    gt = new_node(side + "_arm_is_fk", "GreaterThan<Float>")
    graph.addWire(x, port(gt, "a"))
    d = apex.Dict(); d["b"] = 0.5
    graph.setNodeParms(gt, d)
    is_fk = port(gt, "result", output=True)
    nt = new_node(side + "_arm_is_ik", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_ik = port(nt, "result", output=True)
    for j, loc_ik in ((sh, loc_sh), (el, loc_el), (wr, loc_wr)):
        tw = new_node(j + "_ikfk_local", "TwoWaySwitch<Matrix4>")
        graph.addWire(loc_ik, port(tw, "a"))
        graph.addWire(port(nodes[j + "_fk"], "localxform", output=True), port(tw, "b"))
        graph.addWire(is_fk, port(tw, "index"))
        # the "local" input of TransformObject is an offset ON TOP of restlocal (22.0.466 manual):
        # localxform = local * restlocal. That is why local_wanted * inverse(restlocal) goes in.
        rest_j = graph.getNodeParms(nodes[j])["restlocal"]
        semrest = mult(j + "_ikfk_semrest", port(tw, "out", output=True), value(j + "_rest_inv", "Value<Matrix4>", rest_j.inverted()))
        disconnect(port(nodes[j], "local"))
        graph.addWire(semrest, port(nodes[j], "local"))

    # --- root of the 4 fingers: own FK (same parameter name); in IK the ROTATION of the root follows the finger control,
    #     so the fingers lie flat on the ground when the palm rises. "Virtual" wrist = K x finger control;
    #     correction C = virtual x inverse(IK wrist); IK local = FK local x C with the POSITION of the FK local (the root stays
    #     attached to the hand: the 4 roots are not on the same line, and pinning the position to the ground let the hand drift up to 1.4 mm, and
    #     FK has no way to copy that). The FK rotation of the finger still applies on top. The thumb stays on the palm.
    K = REAL[wr] * M_f.inverted()
    virt = mult(side + "_fingers_virtual_wrist", value(side + "_fingers_K", "Value<Matrix4>", K), port(nodes[fingers], "xform", output=True))
    C = mult(side + "_fingers_correction", virt, invert(side + "_wrist_ikworld_inv", wrist_world))
    roots = []
    for fdo in FINGER_ROOTS:
        j = side + "_" + fdo + "1"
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
        graph.addWire(port(nodes[wr], "xform", output=True), port(fk, "parent"))
        graph.addWire(port(nodes[wr], "localxform", output=True), port(fk, "parentlocal"))
        source = list(graph.connectedPorts(port(nodes[j], "r")))
        disconnect(port(nodes[j], "r"))
        for f_ in source:
            graph.addWire(f_, port(fk, "r"))
        fkl = port(fk, "localxform", output=True)
        tw = new_node(j + "_ikfk_local", "TwoWaySwitch<Matrix4>")
        mc = mult(j + "_ik_local_rotation", fkl, C)
        e1 = new_node(j + "_fk_local_explode", "transform::Explode"); graph.addWire(fkl, port(e1, "m"))
        e2 = new_node(j + "_ik_local_explode", "transform::Explode"); graph.addWire(mc, port(e2, "m"))
        sb = new_node(j + "_ik_local_delta", "Subtract<Vector3>")
        graph.addWire(port(e1, "t", output=True), port(sb, "a"))
        graph.addWire(port(e2, "t", output=True), graph.addSubPort(port(sb, "b"), "b0"))
        bd = new_node(j + "_ik_local_translate", "transform::Build"); graph.addWire(port(sb, "result", output=True), port(bd, "t"))
        graph.addWire(mult(j + "_ik_local", mc, port(bd, "m", output=True)), port(tw, "a"))
        graph.addWire(fkl, port(tw, "b"))
        graph.addWire(is_fk, port(tw, "index"))
        rest_j = graph.getNodeParms(nodes[j])["restlocal"]
        semrest = mult(j + "_ikfk_semrest", port(tw, "out", output=True), value(j + "_rest_inv", "Value<Matrix4>", rest_j.inverted()))
        disconnect(port(nodes[j], "local"))
        graph.addWire(semrest, port(nodes[j], "local"))
        roots.append(j)

    # --- matching: IK -> FK (proxies on the joints) and FK -> IK (targets attached to the joints) ---
    map_a = apex.Dict()
    for j in (sh, el, wr):
        target(j + "_swproxy", j, hou.Matrix4(1))
        map_a[j + "_fk"] = j + "_swproxy"
    map_b = apex.Dict()
    target(hand + "_swmatch", wr, hou.Matrix4(1))
    map_b[hand] = hand + "_swmatch"
    target(pole + "_swmatch", el, hou.hmath.buildTranslate(*pole_world) * REAL[el].inverted())
    map_b[pole] = pole + "_swmatch"
    for j in roots:
        target(j + "_swproxy", j, hou.Matrix4(1))
        map_a[j + "_fk"] = j + "_swproxy"
    target(fingers + "_swmatch", wr, M_f * REAL[wr].inverted())
    map_b[fingers] = fingers + "_swmatch"

    # --- visibility per mode (the FK finger roots show in both modes: the FK rotation applies on top of the IK) ---
    for j in (sh, el, wr):
        show_when(j + "_fk", is_fk)
    for c in [hand, pole, fingers] + hand_pivots:
        show_when(c, is_ik)

    # --- gear control next to the shoulder (child of the chest) ---
    sx = 1.0 if side == "L" else -1.0
    # behind and outside the shoulder: in front (0.045; 0.03; -0.02) the gear fell over the snout in the 3/4 view
    p_eng = p_sh + np.array([sx * 0.06, 0.0, -0.06])
    pos = to(side + "_arm_switch_pos", "chest", hou.hmath.buildTranslate(*p_eng) * REAL["chest"].inverted())
    sw = new_node(side + "_arm_ikfk_switch", "rig::AbstractControl")
    graph.addWire(port(pos, "xform", output=True), port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, side + "_arm_ikfk_switch_toggle")
    sc_ = apex.Dict()
    sc_["type"] = "__toggle__"; sc_["shapeoverride"] = "cogwheel"; sc_["color"] = COLOR_FK
    sc_["shapeoffset"] = hou.hmath.buildScale(SW_SCALE, SW_SCALE, SW_SCALE) * hou.hmath.buildRotate(*SW_ROT)
    pe = apex.Dict(); pe["entries"] = apex.StringArray(["IK", "FK"])
    sc_["parms"] = pe
    sc_["script_callback:selection"] = SWITCH_CODE
    sc_["animatable"] = True
    st = apex.Dict()
    st["parm"] = side + "_arm_ikfk:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = map_a
    st["mapping_b"] = map_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray(hand_pivots)      # going to IK zeroes the palm pivots (as on the foot)
    sc_["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc_
    graph.setNodeProperties(sw, sp)
    chosen = new_node(side + "_arm_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(value(side + "_arm_color_ik", "Value<Vector3>", COLOR_IK), port(chosen, "a"))
    graph.addWire(value(side + "_arm_color_fk", "Value<Vector3>", COLOR_FK), port(chosen, "b"))
    graph.addWire(is_fk, port(chosen, "index"))
    cs = new_node(side + "_arm_ikfk_switch_shape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", output=True), port(cs, "control"))
    graph.addWire(port(chosen, "out", output=True), port(cs, "color"))
    done.append("%s (pole %s)" % (side, np.round(dirp, 2)))

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("IK/FK on the arms: " + "; ".join(done))
