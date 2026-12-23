# ---- Example from the quadruped-rig-and-animation skill (examples/houdini/h22) ----
# Written for Houdini 22.0.466.
# Workflow step: 8 (Assembly). Does: spine with FK / fixed-length spline switch (rig::SplineInterpolateTransforms::3.0), hip, middle and chest.
# Where it goes: Python SOP after the leg (rig_leg_ikfk).
# Change for a new character: J (vertebrae from spine1 to chest) and the joints pelvis, cog, chest, neck1.
# How to check: test_spine_ikfk.py; switch by real click.
# Index of the examples: examples/houdini/h22/README.md. The original comment follows.
# ----
# Python SOP (rig_spine_ikfk): spine with FK / spline switch (ask the user which spine modes the animation needs;
# this example uses an FK/spline switch). Same mold as the arms and legs (arm_ikfk_sop.py, leg_ikfk_sop.py).
#   * FK: pelvis_fk, spine1_fk, spine2_fk, spine3_fk, chest_fk with the restlocal, order and properties of the joint; the promoted
#     parameter keeps the SAME name (pelvis_r, spine1_r...). New: pelvis_t and spine1_t (translation in FK), so that the
#     spline -> FK switch is exact (in the spline the hip translates and rotates the base of the lumbar spine). At zero the FK stays the same.
#   * Spline: rig::SplineInterpolateTransforms::3.0 (Bezier of order 4, fixed length from the rest distances,
#     no stretch; overshoot on so it does not squash), CVs:
#       cv0 = spine1 and cv1 = tangent: attached to the hip control spine_hip_ik (on the pelvis joint, cog axes);
#       cv2 = tangent and cv3 = chest: attached to the chest control spine_chest_ik (on the chest joint, cog axes);
#       spine_mid_ik (middle, translation only) pushes both tangents; its space follows the mean of hip and chest.
#     The rest tangents make the curve pass through the 4 joints (measured: <= 0.02 mm). The deviation left becomes a
#     fixed offset per joint (exact rest pose). The pelvis follows the hip control; the chest rotates with the chest
#     control (pin) and stays at the curve position. From spine2 on, the local position is the rest one (exact straight length).
#   * local of each joint = TwoWaySwitch(spline, FK) x inverse(restlocal); value spine_ikfk (0 = spline, 1 = FK; opens in FK).
#   * gear control spine_ikfk_switch (native callback spaceSwitchControlAction): FK -> spline matches pelvis and chest rotation
#     exactly and the middle through a computed target (the curve passes through the middle of the FK spine; approximate); spline -> FK exact.
# No backticks in this file (HScript expands them).
import apex
import hou
import numpy as np

DEFAULT_FK = 1.0
J = ["spine1", "spine2", "spine3", "chest"]
SW_SCALE, SW_ROT = 0.077, (0, 90, 0)
COLOR_IK, COLOR_FK = hou.Vector3(1.0, 0.55, 0.0), hou.Vector3(0.2, 0.9, 0.3)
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


def out_parm(name):
    for p in graph.getOutputPorts(PARMS):
        if graph.portName(p) == name:
            return p
    raise hou.NodeError("No promoted parameter %s." % name)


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


def to(name, parent, restlocal, promote=(), shape=None, rord=None, parent_port=None):
    nid = new_node(name, "TransformObject")
    if parent_port is not None:
        graph.addWire(parent_port, port(nid, "parent"))
    elif parent is not None:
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
    return hou.hmath.buildTranslate(*[float(x) for x in p])


def xf(n):
    return port(nodes[n], "xform", output=True)


def switch_position(name, m_rotation, m_pos):
    # matrix with the rotation of m_rotation and the position of m_pos: m_rotation x T(t(m_pos) - t(m_rotation))
    e1 = new_node(name + "_explode_rotation", "transform::Explode"); graph.addWire(m_rotation, port(e1, "m"))
    e2 = new_node(name + "_explode_pos", "transform::Explode"); graph.addWire(m_pos, port(e2, "m"))
    sb = new_node(name + "_delta", "Subtract<Vector3>")
    graph.addWire(port(e2, "t", output=True), port(sb, "a"))
    graph.addWire(port(e1, "t", output=True), graph.addSubPort(port(sb, "b"), "b0"))
    bd = new_node(name + "_translate", "transform::Build"); graph.addWire(port(sb, "result", output=True), port(bd, "t"))
    return mult(name, m_rotation, port(bd, "m", output=True))


def fix_position(name, m_local, t_rest):
    # local with the rotation of m_local and the rest translation (exact segment length, same as the FK)
    e = new_node(name + "_explode", "transform::Explode"); graph.addWire(m_local, port(e, "m"))
    sb = new_node(name + "_delta", "Subtract<Vector3>")
    graph.addWire(value(name + "_trest", "Value<Vector3>", hou.Vector3(t_rest)), port(sb, "a"))
    graph.addWire(port(e, "t", output=True), graph.addSubPort(port(sb, "b"), "b0"))
    bd = new_node(name + "_translate", "transform::Build"); graph.addWire(port(sb, "result", output=True), port(bd, "t"))
    return mult(name, m_local, port(bd, "m", output=True))


def average_space(name, m_a, m_b, c0):
    # matrix with the rotation of cog and position = mean of the positions of m_a and m_b + c0 (c0 in the cog frame)
    mean = weighted_sum(name + "_mean", [m_a, m_b], (0.5, 0.5))
    ec = new_node(name + "_cog_explode", "transform::Explode"); graph.addWire(xf("cog"), port(ec, "m"))
    sb = new_node(name + "_delta", "Subtract<Vector3>")
    graph.addWire(mean, port(sb, "a")); graph.addWire(port(ec, "t", output=True), graph.addSubPort(port(sb, "b"), "b0"))
    bd = new_node(name + "_translate", "transform::Build"); graph.addWire(port(sb, "result", output=True), port(bd, "t"))
    m = mult(name + "_c0_cog", value(name + "_c0", "Value<Matrix4>", hou.hmath.buildTranslate(*[float(x) for x in c0])), xf("cog"))
    return mult(name, m, port(bd, "m", output=True))


def weighted_sum(name, ports_m, weights):
    # sum of weights x position (t) of several matrices
    acc = None
    for i, (pm, w) in enumerate(zip(ports_m, weights)):
        e = new_node("%s_e%d" % (name, i), "transform::Explode"); graph.addWire(pm, port(e, "m"))
        mw = new_node("%s_w%d" % (name, i), "Multiply<Vector3,Float>")
        graph.addWire(port(e, "t", output=True), port(mw, "a"))
        graph.addWire(value("%s_weight%d" % (name, i), "Value<Float>", float(w)), graph.addSubPort(port(mw, "b"), "b0"))
        r = port(mw, "result", output=True)
        if acc is None:
            acc = r
        else:
            ad = new_node("%s_total%d" % (name, i), "Add<Vector3>")
            graph.addWire(acc, port(ad, "a"))
            graph.addWire(r, graph.addSubPort(port(ad, "b"), "b0") if graph.portAcceptsSubPorts(port(ad, "b")) else port(ad, "b"))
            acc = port(ad, "result", output=True)
    return acc


done = ""
if "spine1_fk" not in nodes:
    REAL = {n: real(n) for n in J + ["cog", "pelvis", "neck1"]}
    PW = {n: np.array(REAL[n].extractTranslates()) for n in REAL}
    rord_cog = graph.getNodeParms(nodes["cog"])["rord"]

    # --- new FK: pelvis and spine, same parameter name; new t on the pelvis and on spine1 ---
    for j, parent in (("pelvis", "cog"), ("spine1", "cog"), ("spine2", "spine1_fk"), ("spine3", "spine2_fk"), ("chest", "spine3_fk")):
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
        graph.addWire(xf(parent), port(fk, "parent"))
        graph.addWire(port(nodes[parent], "localxform", output=True), port(fk, "parentlocal"))
        source = list(graph.connectedPorts(port(nodes[j], "r")))
        disconnect(port(nodes[j], "r"))
        for f in source:
            graph.addWire(f, port(fk, "r"))
        if j in ("pelvis", "spine1"):
            graph.promoteInput(port(fk, "t"), PARMS, j + "_t")

    # --- spline controls: hip (on the pelvis joint) and chest, cog axes; the middle only translates ---
    quad, chest, mid, mid_space = "spine_hip_ik", "spine_chest_ik", "spine_mid_ik", "spine_mid_space"
    Rq = world(PW["pelvis"]); Rp = world(PW["chest"])
    p_mid = 0.5 * (PW["spine2"] + PW["spine3"])
    to(quad, "cog", Rq * REAL["cog"].inverted(), promote=("t", "r"), shape="box_wires", rord=rord_cog)
    to(chest, "cog", Rp * REAL["cog"].inverted(), promote=("t", "r"), shape="box_wires", rord=rord_cog)
    # space of the middle = cog axes, position = mean of the positions of the hip and chest controls + c0 (rest).
    # Done with the xform of the controls (parenting), not with the t parameters: the inversion of the native callback
    # (setControlXforms / rig::ControlRigExtract) uses the old parameters on links through parameters and the middle came out
    # with the old space (18 mm of error when switching by real click).
    pc_ = lambda M: np.array((M * REAL["cog"].inverted()).extractTranslates())
    c0 = pc_(world(p_mid)) - 0.5 * (pc_(Rq) + pc_(Rp))
    space_mid = average_space(mid_space + "_m", xf(quad), xf(chest), c0)
    to(mid_space, None, hou.Matrix4(1), parent_port=space_mid)
    to(mid, mid_space, hou.Matrix4(1), promote=("t",), shape="ball_wires")
    em1 = new_node(mid + "_explode", "transform::Explode"); graph.addWire(xf(mid), port(em1, "m"))
    em2 = new_node(mid_space + "_explode", "transform::Explode"); graph.addWire(xf(mid_space), port(em2, "m"))
    sbm = new_node(mid + "_delta", "Subtract<Vector3>")
    graph.addWire(port(em1, "t", output=True), port(sbm, "a"))
    graph.addWire(port(em2, "t", output=True), graph.addSubPort(port(sbm, "b"), "b0"))
    bdm = new_node(mid + "_translate", "transform::Build"); graph.addWire(port(sbm, "result", output=True), port(bdm, "t"))
    d_mid = port(bdm, "m", output=True)

    # --- CVs: Bezier through the 4 joints at rest (chord-length parameter) ---
    pts = [PW[j] for j in J]
    chords = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(3)]
    u = np.concatenate([[0.0], np.cumsum(chords) / sum(chords)])
    b = lambda t: np.array([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3])
    A = np.array([[b(u[1])[1], b(u[1])[2]], [b(u[2])[1], b(u[2])[2]]])
    rhs = np.array([pts[1] - b(u[1])[0] * pts[0] - b(u[1])[3] * pts[3], pts[2] - b(u[2])[0] * pts[0] - b(u[2])[3] * pts[3]])
    P1, P2 = np.linalg.solve(A, rhs)

    def frame(rot_of, pos):
        M = hou.Matrix4(REAL[rot_of].extractRotationMatrix3())
        M.setAt(3, 0, float(pos[0])); M.setAt(3, 1, float(pos[1])); M.setAt(3, 2, float(pos[2]))
        return M
    spl = new_node("spine_spline", "rig::SplineInterpolateTransforms::3.0")
    cvs = ((quad, frame("spine1", pts[0]), Rq, False), (quad, frame("spine1", P1), Rq, True),
           (chest, frame("chest", P2), Rp, True), (chest, frame("chest", pts[3]), Rp, False))
    for i, (ctrl, F, Rc, push) in enumerate(cvs):
        m = mult("spine_cv%d" % i, value("spine_cv%d_rest" % i, "Value<Matrix4>", F * Rc.inverted()), xf(ctrl))
        if push:
            m = mult("spine_cv%d_mid" % i, m, d_mid)
        graph.addWire(m, graph.addSubPort(port(spl, "cvs"), "cv%d" % i))
    for i, L in enumerate(chords + [float(np.linalg.norm(PW["neck1"] - PW["chest"]))]):
        graph.addWire(value("spine_rest%d" % i, "Value<Float>", L), graph.addSubPort(port(spl, "restlengths"), "rl%d" % i))
    d = apex.Dict(); d["splinetype"] = 0; d["order"] = 4; d["stretch"] = 0.0; d["overshoot"] = True
    graph.setNodeParms(spl, d)
    # sample -> TO with the fixed offset (restlocal set after evaluating the rest pose)
    for j in J:
        to(j + "_splsample", None, hou.Matrix4(1), parent_port=graph.addSubPort(port(spl, "xforms", output=True), j))
        to(j + "_spl", j + "_splsample", hou.Matrix4(1))
    # pelvis on the hip control; chest: rotation of the chest control, position of the curve
    to("pelvis_spl", quad, REAL["pelvis"] * Rq.inverted())
    to("chest_splrot", chest, REAL["chest"] * Rp.inverted())
    chest_world = switch_position("chest_spl_world", xf("chest_splrot"), xf("chest_spl"))
    cog_inv = invert("cog_inv_spl", xf("cog"))
    loc = {"pelvis": mult("pelvis_spl_local", xf("pelvis_spl"), cog_inv),
           "spine1": mult("spine1_spl_local", xf("spine1_spl"), cog_inv),
           "spine2": mult("spine2_spl_local", xf("spine2_spl"), invert("spine1_spl_inv", xf("spine1_spl"))),
           "spine3": mult("spine3_spl_local", xf("spine3_spl"), invert("spine2_spl_inv", xf("spine2_spl"))),
           "chest": mult("chest_spl_local", chest_world, invert("spine3_spl_inv", xf("spine3_spl")))}
    # the fixed-length spline measures along the curve: on a strong curve the straight distance between joints shrank by up to 1 mm and the
    # FK (rigid segments) could not copy it. From spine2 on, spline rotation with the rest local position.
    for j in ("spine2", "spine3", "chest"):
        loc[j] = fix_position(j + "_spl_local_fixed", loc[j], graph.getNodeParms(nodes[j])["restlocal"].extractTranslates())

    # --- switch value and local of the joints ---
    ab = new_node("spine_ikfk", "rig::AbstractControl")
    d = apex.Dict(); d["x"] = DEFAULT_FK
    graph.setNodeParms(ab, d)
    graph.promoteInput(port(ab, "x"), PARMS, "spine_ikfk_x")
    graph.addWire(xf("cog"), port(ab, "xform"))
    graph.setNodeProperties(ab, control_props("none"))
    gt = new_node("spine_is_fk", "GreaterThan<Float>")
    graph.addWire(port(ab, "x", output=True), port(gt, "a"))
    d = apex.Dict(); d["b"] = 0.5
    graph.setNodeParms(gt, d)
    is_fk = port(gt, "result", output=True)
    nt = new_node("spine_is_ik", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_ik = port(nt, "result", output=True)
    for j in ["pelvis"] + J:
        tw = new_node(j + "_ikfk_local", "TwoWaySwitch<Matrix4>")
        graph.addWire(loc[j], port(tw, "a"))
        graph.addWire(port(nodes[j + "_fk"], "localxform", output=True), port(tw, "b"))
        graph.addWire(is_fk, port(tw, "index"))
        rest_j = graph.getNodeParms(nodes[j])["restlocal"]
        semrest = mult(j + "_ikfk_semrest", port(tw, "out", output=True), value(j + "_rest_inv", "Value<Matrix4>", rest_j.inverted()))
        disconnect(port(nodes[j], "local"))
        graph.addWire(semrest, port(nodes[j], "local"))

    # --- matching ---
    map_a = apex.Dict()
    for j in ["pelvis"] + J:
        target(j + "_swproxy", j, hou.Matrix4(1))
        map_a[j + "_fk"] = j + "_swproxy"
    map_b = apex.Dict()
    target(quad + "_swmatch", "pelvis", Rq * REAL["pelvis"].inverted())
    map_b[quad] = quad + "_swmatch"
    target(chest + "_swmatch", "chest", Rp * REAL["chest"].inverted())
    map_b[chest] = chest + "_swmatch"
    # middle: reference = mean of the curve points (without the push) at the parameters of spine2 and spine3, which is a weighted
    # sum of the CVs; the push d moves the reference by kappa x d. Target = space of the middle + (middle of the FK spine - ref) / kappa.
    # The native callback reads ALL targets before moving any control (apex.stateutils_2.spaceSwitchControlAction:
    # getGraphOutputData of each target, then setControlXforms at once). That is why the middle target cannot read the
    # current hip and chest: it uses the CVs and the middle space PREDICTED from the match targets of the hip and the
    # chest (which only depend on the FK pose). At rest ref = middle of the spine: target = exact zero.
    w_ref = 0.5 * (b(u[1]) + b(u[2]))
    kappa = float(w_ref[1] + w_ref[2])
    cv_prev = []
    for i, (ctrl, F, Rc, push) in enumerate(cvs):
        cv_prev.append(mult("spine_cv%d_prev" % i, value("spine_cv%d_prev_rest" % i, "Value<Matrix4>", F * Rc.inverted()), xf(ctrl + "_swmatch")))
    b_mid = weighted_sum("spine_mid_curve", cv_prev, tuple(float(x) for x in w_ref))
    fk_mid = weighted_sum("spine_mid_fk", [xf("spine2"), xf("spine3")], (0.5, 0.5))
    # predicted middle space: the same space, with the match targets of hip and chest in place of the controls
    space_prev = average_space("spine_midspace_prev", xf(quad + "_swmatch"), xf(chest + "_swmatch"), c0)
    sb1 = new_node("spine_mid_target_delta", "Subtract<Vector3>")
    graph.addWire(fk_mid, port(sb1, "a")); graph.addWire(b_mid, graph.addSubPort(port(sb1, "b"), "b0"))
    mw = new_node("spine_mid_target_scale", "Multiply<Vector3,Float>")
    graph.addWire(port(sb1, "result", output=True), port(mw, "a"))
    graph.addWire(value("spine_mid_target_inv_kappa", "Value<Float>", 1.0 / kappa), graph.addSubPort(port(mw, "b"), "b0"))
    em3 = new_node(mid_space + "_explode_target", "transform::Explode"); graph.addWire(space_prev, port(em3, "m"))
    ad1 = new_node("spine_mid_target_pos", "Add<Vector3>")
    graph.addWire(port(em3, "t", output=True), port(ad1, "a"))
    graph.addWire(port(mw, "result", output=True), graph.addSubPort(port(ad1, "b"), "b0") if graph.portAcceptsSubPorts(port(ad1, "b")) else port(ad1, "b"))
    bd1 = new_node("spine_mid_target_build", "transform::Build"); graph.addWire(port(ad1, "result", output=True), port(bd1, "t"))
    to(mid + "_swmatch", None, hou.Matrix4(1), parent_port=port(bd1, "m", output=True))
    graph.promoteInput(port(nodes[mid + "_swmatch"], "s"), PARMS, mid + "_swmatch_s")
    graph.setNodeProperties(nodes[mid + "_swmatch"], control_props("none"))
    map_b[mid] = mid + "_swmatch"

    # --- visibility ---
    for j in ["pelvis"] + J:
        show_when(j + "_fk", is_fk)
    for c in (quad, chest, mid):
        show_when(c, is_ik)

    # --- gear control behind the back, at the height of spine2 (child of cog) ---
    p_eng = PW["spine2"] + np.array([0.0, 0.0, -0.075])
    pos = to("spine_switch_pos", "cog", world(p_eng) * REAL["cog"].inverted())
    sw = new_node("spine_ikfk_switch", "rig::AbstractControl")
    graph.addWire(port(pos, "xform", output=True), port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, "spine_ikfk_switch_toggle")
    sc_ = apex.Dict()
    sc_["type"] = "__toggle__"; sc_["shapeoverride"] = "cogwheel"; sc_["color"] = COLOR_FK
    sc_["shapeoffset"] = hou.hmath.buildScale(SW_SCALE, SW_SCALE, SW_SCALE) * hou.hmath.buildRotate(*SW_ROT)
    pe_ = apex.Dict(); pe_["entries"] = apex.StringArray(["spline", "FK"])
    sc_["parms"] = pe_
    sc_["script_callback:selection"] = SWITCH_CODE
    sc_["animatable"] = True
    st = apex.Dict()
    st["parm"] = "spine_ikfk:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = map_a
    st["mapping_b"] = map_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray([])
    sc_["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc_
    graph.setNodeProperties(sw, sp)
    chosen = new_node("spine_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(value("spine_color_ik", "Value<Vector3>", COLOR_IK), port(chosen, "a"))
    graph.addWire(value("spine_color_fk", "Value<Vector3>", COLOR_FK), port(chosen, "b"))
    graph.addWire(is_fk, port(chosen, "index"))
    cs = new_node("spine_ikfk_switch_shape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", output=True), port(cs, "control"))
    graph.addWire(port(chosen, "out", output=True), port(cs, "color"))

    # --- exact rest pose: evaluate the spline at zero and store the fixed offset of each sample ---
    graph.compileProgram()
    if graph.errors():
        raise hou.NodeError("Spine graph does not compile: " + "; ".join(graph.errors()[:5]))
    graph.setParms(apex.Dict())
    graph.executeProgram()
    deviations = []
    for j in J:
        S = graph.getNodeOutputData(j + "_splsample", "xform")
        off = REAL[j] * S.inverted()
        d = apex.Dict(); d["restlocal"] = off
        graph.setNodeParms(nodes[j + "_spl"], d)
        deviations.append("%s %.3f mm" % (j, np.linalg.norm(np.array(S.extractTranslates()) - PW[j]) * 1000))
    done = "sample x joint at rest: " + ", ".join(deviations)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
node.setComment("spine FK / spline: " + done)
