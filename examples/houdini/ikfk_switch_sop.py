"""Per-leg IK/FK switch that keeps the pose (Python SOP after rig_c06_ikfk).

Workflow step: 8 (IK/FK per limb). Houdini 21 model (on Houdini 22 use the native Limb + Foot switch
with examples/houdini/paw_switch_sop_h22.py instead).
New character: LEGS (side, joint chain, paw joint, body joint, gear position sw), PIVOTS_RESET,
SW_SCALE / SW_ROT and the colours.
Check: examples/houdini/ikfk_switch_check.py (graph evaluation), then a real click in Animate both ways.
How to load and run the examples: examples/houdini/h22/README.md.

The Houdini 21 IK/FK Blend only mixes; it does not match the pose. Per leg, this node adds:
  * {ball}_fk: FK control of the paw (child of the FK hock/carpus). The rig's paw (hindball/frontball)
    gets r = lerp(r of the reverse foot lookat, r of the FK, blend); before this, the paw followed the
    reverse foot even in FK.
  * IK -> FK: proxies {joint}_swproxy on the rig joints; the FK controls go to them.
  * FK -> IK: targets {control}_swmatch tied to the FK chain, in the relation of the IK's EVALUATED rest
    (not the product of the restlocals: this way the IK hook lands on the FK hock and the small error
    the IK has at rest goes away):
      Root_ik on the FK hip/shoulder, Polevec on the FK knee/elbow, Ankle_ik on the FK hock/carpus,
      BallRot_ctrl from the FK rotation of the paw. The aim (lookat) of the reverse foot turns the paw by
      paw_turn = C^T . BallRot_turn . C, with C fixed per paw (measured here by evaluating the rig);
      the BallRot target uses C . FK_turn . C^T.
    Heel, Toe, TiltA/B and Ball_ctrl go back to zero on the switch to IK.
  * {leg}_ikfk_switch: gear (cogwheel) next to the leg, orange in IK and green in FK.
    The click runs the same callback as the Limb (apex.stateutils_2.spaceSwitchControlAction).
    Shift+click keys the current frame and the one before.
  * controls of the inactive mode are hidden (rig::ControlShape with visibility).
0 = IK, 1 = FK (the c06 blend). No backticks in this file (HScript expands them).
"""
import apex
import hou
import numpy as np

node = hou.pwd()
geo = node.geometry()
LEGS = []
for S in "LR":
    LEGS.append(dict(S=S, leg=S + "_hindleg", foot=S + "_hindfoot", chain=[S + "_hip", S + "_knee", S + "_hock"],
                     ball=S + "_hindball", body="pelvis", sw=(0.20 if S == "L" else -0.20, 0.50, -0.30)))
    LEGS.append(dict(S=S, leg=S + "_frontleg", foot=S + "_frontfoot", chain=[S + "_shoulder", S + "_elbow", S + "_carpus"],
                     ball=S + "_frontball", body="chest", sw=(0.20 if S == "L" else -0.20, 0.47, 0.25)))
PIVOTS_RESET = ["Heel_ctrl", "Toe_ctrl", "TiltA_ctrl", "TiltB_ctrl", "Ball_ctrl"]
SW_SCALE, SW_ROT = 0.115, (0, 90, 0)   # cogwheel: ~0.26 m at scale 1 (0.115 = ~3 cm, sized against the paw); (0,90,0) = facing the side view
IK_COLOR, FK_COLOR = hou.Vector3(1.0, 0.55, 0.0), hou.Vector3(0.2, 0.9, 0.3)
SWITCH_CODE = """
import apex.stateutils_2 as su
setkeys = False
if device:
    setkeys = device.isShiftKey()
su.spaceSwitchControlAction(state, setkeys)
    """

rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]

# --- evaluated rest (IK mode) and the aim matrix C of each paw, on a copy of the graph ---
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


REAL, CMAT, P0 = {}, {}, {}
for L in LEGS:
    foot, ball, hock = L["foot"], L["ball"], L["chain"][2]
    rl_ball = graph.getNodeParms(nodes[ball])["restlocal"]
    def paw_local(r):
        evaluate({foot + "BallRot_ctrl_r": r})
        return m3(real(ball) * real(hock).inverted() * rl_ball.inverted())
    p0 = paw_local((0, 0, 0))
    for nm in L["chain"] + [ball, L["leg"] + "Root_ik", L["leg"] + "Polevec_ik", foot + "Ankle_ik", foot + "BallRot_ctrl", L["body"]]:
        REAL[nm] = real(nm)
    brpar = [graph.nodeName(graph.portNode(s)) for p in graph.getInputPorts(nodes[foot + "BallRot_ctrl"])
             if graph.portName(p) == "parent" for s in graph.connectedPorts(p)][0]
    REAL[brpar] = real(brpar)
    L["brpar"] = brpar
    rows = []
    for k in range(3):
        r = [0.0, 0.0, 0.0]; r[k] = 2.0
        D = p0.T @ paw_local(r)
        ax = np.array([D[1, 2] - D[2, 1], D[2, 0] - D[0, 2], D[0, 1] - D[1, 0]])
        rows.append(ax / np.linalg.norm(ax))
    U, _, Vt = np.linalg.svd(np.array(rows))
    CMAT[foot] = U @ Vt
    P0[foot] = p0
evaluate({})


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
    d = apex.Dict(); d["parm"] = v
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


def xform_node(name, parent_name, restlocal, promote_s=False):
    nid = add(name, "TransformObject")
    graph.addWire(port(nodes[parent_name], "xform", out=True), port(nid, "parent"))
    d = apex.Dict(); d["restlocal"] = restlocal
    graph.setNodeParms(nid, d)
    if promote_s:
        # s promoted: the node goes into control_data, where the callback reads the target's xform
        graph.promoteInput(port(nid, "s"), PARMS, name + "_s")
        graph.setNodeProperties(nid, control_props("none"))
    return nid


def show_when(ctrl, flag):
    cs = add(ctrl + "_swvis", "rig::ControlShape")
    graph.addWire(port(nodes[ctrl], "xform", out=True), port(cs, "control"))
    graph.addWire(flag, port(cs, "visibility"))


done = []
for L in LEGS:
    leg, foot, chain, ball = L["leg"], L["foot"], L["chain"], L["ball"]
    if leg + "_ikfk_switch" in nodes:
        continue
    abst = nodes[leg + "_ikfk_abst"]
    blend_x = port(abst, "x", out=True)
    gt = add(leg + "_is_fk", "GreaterThan<Float>")
    graph.addWire(blend_x, port(gt, "a"))
    graph.setNodeParms(gt, apex.Dict({"b": 0.5}))
    is_fk = port(gt, "result", out=True)
    nt = add(leg + "_is_ik", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_ik = port(nt, "result", out=True)

    # --- paw FK and the blend of the paw rotation ---
    ball_n = nodes[ball]
    rl_ball = graph.getNodeParms(ball_n)["restlocal"]
    bfk = add(ball + "_fk", "TransformObject")
    graph.addWire(port(nodes[chain[2] + "_fk"], "xform", out=True), port(bfk, "parent"))
    d = apex.Dict(); d["restlocal"] = rl_ball
    graph.setNodeParms(bfk, d)
    graph.promoteInput(port(bfk, "r"), PARMS, ball + "_fk_r")
    graph.setNodeProperties(bfk, control_props("circle_wires", (0.45, 0.75, 1.0) if L["S"] == "L" else (1.0, 0.55, 0.5),
                                               0.3, (0, 90, 0), {"promote": "r"}))
    paw_fk = mult(ball + "_fk_norest", port(bfk, "localxform", out=True),
                  value(ball + "_fk_restinv", "Value<Matrix4>", rl_ball.inverted()))
    ex = add(ball + "_fk_explode", "transform::Explode")
    graph.addWire(paw_fk, port(ex, "m"))
    look_r = list(graph.connectedPorts(port(ball_n, "r")))[0]
    lp = add(ball + "_ikfk_r", "Lerp<Vector3>")
    graph.addWire(look_r, port(lp, "a"))
    graph.addWire(port(ex, "r", out=True), port(lp, "b"))
    graph.addWire(blend_x, port(lp, "bias"))
    unwire(port(ball_n, "r"))
    graph.addWire(port(lp, "result", out=True), port(ball_n, "r"))

    # --- IK -> FK: proxies on the rig joints ---
    mapping_a = apex.Dict()
    for j in chain + [ball]:
        xform_node(j + "_swproxy", j, hou.Matrix4(1), promote_s=True)
        mapping_a[j + "_fk"] = j + "_swproxy"

    # --- FK -> IK: targets in the relation of the IK's evaluated rest ---
    mapping_b = apex.Dict()
    for ctrl, j in ((leg + "Root_ik", chain[0]), (leg + "Polevec_ik", chain[1]), (foot + "Ankle_ik", chain[2])):
        xform_node(ctrl + "_swmatch", j + "_fk", REAL[ctrl] * REAL[j].inverted(), promote_s=True)
        mapping_b[ctrl] = ctrl + "_swmatch"
    # BallRot: rigid parent with the FK hock, rotation = C . (P0^T . FK turn of the paw) . C^T
    br = foot + "BallRot_ctrl"
    frame = xform_node(br + "_swframe", chain[2] + "_fk", REAL[L["brpar"]] * REAL[chain[2]].inverted())
    C = CMAT[foot]
    rb = mult(br + "_swrot_b", mult(br + "_swrot_a", value(br + "_swCP0t", "Value<Matrix4>", to_m4(C @ P0[foot].T)), paw_fk),
              value(br + "_swCt", "Value<Matrix4>", to_m4(C.T)))
    exb = add(br + "_swexplode", "transform::Explode")
    graph.addWire(rb, port(exb, "m"))
    tb = xform_node(br + "_swmatch", br + "_swframe", graph.getNodeParms(nodes[br])["restlocal"], promote_s=True)
    graph.addWire(port(exb, "r", out=True), port(tb, "r"))
    mapping_b[br] = br + "_swmatch"

    # --- visibility per mode ---
    for j in chain + [ball]:
        show_when(j + "_fk", is_fk)
    for ctrl in [leg + "Root_ik", leg + "Polevec_ik", foot + "Ankle_ik", foot + "BallRot_ctrl"] + [foot + p for p in PIVOTS_RESET]:
        if ctrl in nodes:
            show_when(ctrl, is_ik)

    # --- switch gear next to the leg ---
    body = L["body"]
    cfg = xform_node(leg + "_switch_pos", body, hou.hmath.buildTranslate(*L["sw"]) * REAL[body].inverted())
    sw = add(leg + "_ikfk_switch", "rig::AbstractControl")
    graph.addWire(port(cfg, "xform", out=True), port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, leg + "_ikfk_switch_toggle")
    sc = apex.Dict()
    sc["type"] = "__toggle__"; sc["shapeoverride"] = "cogwheel"; sc["color"] = IK_COLOR
    sc["shapeoffset"] = hou.hmath.buildScale(SW_SCALE, SW_SCALE, SW_SCALE) * hou.hmath.buildRotate(*SW_ROT)
    pe = apex.Dict(); pe["entries"] = apex.StringArray(["IK", "FK"])
    sc["parms"] = pe
    sc["script_callback:selection"] = SWITCH_CODE
    sc["animatable"] = True
    st = apex.Dict()
    st["parm"] = leg + "_ikfk_abst:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = mapping_a
    st["mapping_b"] = mapping_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray([foot + p for p in PIVOTS_RESET if foot + p in nodes])
    sc["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc
    graph.setNodeProperties(sw, sp)
    pick = add(leg + "_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(value(leg + "_color_ik", "Value<Vector3>", IK_COLOR), port(pick, "a"))
    graph.addWire(value(leg + "_color_fk", "Value<Vector3>", FK_COLOR), port(pick, "b"))
    graph.addWire(is_fk, port(pick, "index"))
    cs = add(leg + "_ikfk_switch_shape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", out=True), port(cs, "control"))
    graph.addWire(port(pick, "out", out=True), port(cs, "color"))
    done.append(leg)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
geo.addAttrib(hou.attribType.Global, "ikfk_switch_legs", "")
geo.setGlobalAttribValue("ikfk_switch_legs", " ".join(done))
