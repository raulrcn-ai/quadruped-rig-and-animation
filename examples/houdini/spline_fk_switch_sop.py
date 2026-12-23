"""Spline / FK switch per arm (APEX rig edit, Python SOP after rig_arms).

Built like the IK/FK of the Limb component on a humanoid rig:
  * an FK chain per arm: arm_XX_NN_fk (rotation promoted), parented FK to FK;
  * every bind joint takes   local = blend(spline local, FK local, arm_XX_ikfkblend)
    -- 0 = spline, 1 = FK; one at a time, they never add up;
  * proxies arm_XX_NN_proxy ride on the bind joints (targets for spline -> FK);
  * match targets ctl_arm_XX_NN_match: the 7 spline controls fitted (least
    squares on the rest arc length) to the FK joints (targets for FK -> spline);
  * a toggle arm_XX_ikfk_switch whose click runs the animate state's
    spaceSwitchControlAction (same callback as the Limb): it snaps the controls
    of the other mode onto the current pose and flips the blend; Shift+click
    also keys the switch frame and the frame before.
The spline controls and the FK controls only drive the joints in their own mode.
No Python backticks in this file (HScript would expand them).

Workflow step: 8 (IK/FK per limb). Houdini 21 model, for a creature with several
spline limbs (tentacles).
New character: ARMS (limb names), NCTL (spline controls per limb), the chain
naming (<arm>_01..12 and <arm>_end, ctl_<arm>_NN), the body joint name and the
toggle sizes.
Check: real click on the toggle in Animate, both ways, with bent poses; the joints
must not move on the switch.
How to load and run the examples: examples/houdini/h22/README.md.
"""
import math
import numpy as np
import apex
import hou

node = hou.pwd()
geo = node.geometry()
ARMS = [f"arm_{s}{i}" for s in "LR" for i in range(1, 5)]
NCTL = 7
SWITCH_CODE = """
import apex.stateutils_2 as su
setkeys = False
if device:
    setkeys = device.isShiftKey()
su.spaceSwitchControlAction(state, setkeys)
    """


def packed(name):
    for prim in geo.prims():
        if prim.attribValue("name") == name:
            return prim
    raise hou.NodeError(f"No {name} in the character.")


skel = packed("Base.skel").getEmbeddedGeometry()
REST = {p.attribValue("name"): np.array(p.position()) for p in skel.points()}

rig_prim = packed("Base.rig")
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]


def port(nid, name, out=False):
    """The input (or output) port of a node by name."""
    ids = graph.getOutputPorts(nid) if out else graph.getInputPorts(nid)
    for p in ids:
        if graph.portName(p) == name:
            return p
    raise hou.NodeError(f"No {'output' if out else 'input'} {name} on {graph.nodeName(nid)}.")


def add(name, cb):
    nid = graph.addNode(name, cb)
    nodes[name] = nid
    return nid


def value(name, cb, v):
    nid = add(name, cb)
    d = apex.Dict(); d["parm"] = v
    graph.setNodeParms(nid, d)
    return port(nid, "value", out=True)


def mult(name, cb, a, b, a_port="a"):
    nid = add(name, cb)
    graph.addWire(a, port(nid, a_port))
    graph.addWire(b, graph.addSubPort(port(nid, "b"), "b0"))
    return port(nid, "result", out=True)


def unwire(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


def m4(arr):
    return hou.Matrix4([[float(x) for x in row] for row in arr])


def bezier_basis(u):
    seg = 0 if u < 1 else 1
    t = u - seg
    w = np.zeros(NCTL)
    w[3 * seg:3 * seg + 4] = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
    return w


def bezier_point(CV, u):
    return bezier_basis(u) @ CV


def fit_weights(chain, rest_cvs):
    """W (NCTL x joints): spline control positions from joint positions, with the
    root and tip controls on the first and last joints. Each joint is tied to
    the curve parameter where it sits on the rest spline (its projection), which
    is how the spline solver spreads the joints."""
    P = np.array([REST[j] for j in chain])
    us = np.linspace(0, 2, 2001)
    curve = np.array([bezier_point(rest_cvs, u) for u in us])
    uj = np.array([us[np.argmin(np.linalg.norm(curve - p, axis=1))] for p in P])
    uj[0], uj[-1] = 0.0, 2.0
    A = np.array([bezier_basis(min(u, 2.0)) for u in uj])
    n = len(chain)
    E0 = np.zeros(n); E0[0] = 1
    En = np.zeros(n); En[-1] = 1
    M = np.eye(n) - np.outer(A[:, 0], E0) - np.outer(A[:, -1], En)
    Wmid = np.linalg.pinv(A[:, 1:-1]) @ M
    return np.vstack([E0, Wmid, En])


def control_props(shape, color=None, extra=None):
    c = apex.Dict()
    c["shapeoverride"] = shape
    if color is not None:
        c["color"] = hou.Vector3(color)
    d = apex.Dict()
    d["control"] = c
    for k, v in (extra or {}).items():
        d[k] = v
    return d


body = nodes["body"]
body_xform = port(body, "xform", out=True)
BODY_RL = graph.getNodeParms(body)["restlocal"]          # body has no parent: rest world
inv_body = None
done = []
for arm in ARMS:
    chain = [f"{arm}_{k:02d}" for k in range(1, 13)] + [f"{arm}_end"]
    if f"{chain[0]}_fk" in nodes:
        continue
    if inv_body is None:
        inv_body_nid = add("body_inverse_for_match", "Invert<Matrix4>")
        graph.addWire(body_xform, port(inv_body_nid, "a"))
        inv_body = port(inv_body_nid, "result", out=True)

    # --- config controls: blend slider and switch toggle above the arm base ---
    base = REST[chain[0]] + np.array([0.0, 0.10, 0.0])
    rl = hou.Matrix4(1)
    loc = hou.Vector3(tuple(base)) * BODY_RL.inverted()
    for i in range(3):
        rl.setAt(3, i, loc[i])
    cfg = add(f"{arm}_config", "TransformObject")
    graph.addWire(body_xform, port(cfg, "parent"))
    d = apex.Dict(); d["restlocal"] = rl
    graph.setNodeParms(cfg, d)
    cfg_xform = port(cfg, "xform", out=True)

    blend = add(f"{arm}_ikfkblend", "rig::AbstractControl")
    graph.addWire(cfg_xform, port(blend, "xform"))
    graph.promoteInput(port(blend, "x"), PARMS, f"{arm}_ikfkblend_x")
    so = hou.hmath.buildScale(0.03, 0.03, 0.03)
    bc = apex.Dict()
    bc["type"] = "__abstract__"; bc["shapeoverride"] = "slider_picker_0"; bc["color"] = hou.Vector3(1, 1, 1)
    bc["shapeoffset"] = so; bc["parms"] = apex.Dict(); bc["animatable"] = True
    bp = apex.Dict(); bp["control"] = bc; bp["max_lock:x"] = 1.0; bp["min_lock:x"] = 0.0
    graph.setNodeProperties(blend, bp)
    blend_x = port(blend, "x", out=True)
    # mode flags: FK when the blend is past 0.5; they drive colour and visibility
    gt = add(f"{arm}_is_fk", "GreaterThan<Float>")
    graph.addWire(blend_x, port(gt, "a"))
    graph.setNodeParms(gt, apex.Dict({"b": 0.5}))
    is_fk = port(gt, "result", out=True)
    nt = add(f"{arm}_is_spline", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_spline = port(nt, "result", out=True)

    def show_when(ctrl_xform, flag, name):
        """rig::ControlShape on a control: visible only while flag is on (as the Limb does)."""
        cs = add(f"{name}_controlshape", "rig::ControlShape")
        graph.addWire(ctrl_xform, port(cs, "control"))
        graph.addWire(flag, port(cs, "visibility"))

    # --- FK chain, proxies, blends ---
    prev_spline = None
    prev_fk = body_xform
    mapping_a = apex.Dict()
    fk_out = {}
    for k, j in enumerate(chain):
        jn = nodes[j]
        xin = port(jn, "xform")
        src = graph.connectedPorts(xin)
        if not src:
            raise hou.NodeError(f"{j}.xform is not driven by the spline.")
        spline = src[0]
        # spline local frame of the joint
        if k == 0:
            parent_inv = inv_body
        else:
            inv = add(f"{j}_splineinv", "Invert<Matrix4>")
            graph.addWire(prev_spline, port(inv, "a"))
            parent_inv = port(inv, "result", out=True)
        spline_full = mult(f"{j}_splinelocal", "Multiply<Matrix4>", spline, parent_inv)
        # the joint's local input is what comes on top of its restlocal: remove it
        rl_inv = value(f"{j}_restlocalinv", "Value<Matrix4>", graph.getNodeParms(jn)["restlocal"].inverted())
        spline_local = mult(f"{j}_splinelocal_norest", "Multiply<Matrix4>", spline_full, rl_inv)
        # FK control
        fk = add(f"{j}_fk", "TransformObject")
        graph.addWire(prev_fk, port(fk, "parent"))
        d = apex.Dict(); d["restlocal"] = graph.getNodeParms(jn)["restlocal"]
        graph.setNodeParms(fk, d)
        graph.promoteInput(port(fk, "r"), PARMS, f"{j}_fk_r")
        graph.promoteInput(port(fk, "t"), PARMS, f"{j}_fk_t")   # lets the switch match the spline's segment lengths exactly
        graph.setNodeProperties(fk, control_props("circle_wires", (0.0, 0.5, 1.0), {"promote": "t r"}))
        show_when(port(fk, "xform", out=True), is_fk, f"{j}_fk")
        # blend of the local frames into the bind joint
        bl = add(f"{j}_ikfk_blend", "transform::Blend")
        graph.addWire(spline_local, port(bl, "a"))
        fk_local = mult(f"{j}_fklocal_norest", "Multiply<Matrix4>", port(fk, "localxform", out=True), rl_inv)
        graph.addWire(fk_local, port(bl, "b"))
        graph.addWire(blend_x, port(bl, "blend"))
        unwire(xin)
        unwire(port(jn, "r"))                      # the bind joint is no longer a control
        graph.addWire(port(bl, "result", out=True), port(jn, "local"))
        # proxy on the bind joint (target of spline -> FK)
        px = add(f"{j}_proxy", "TransformObject")
        graph.addWire(port(jn, "xform", out=True), port(px, "parent"))
        graph.promoteInput(port(px, "s"), PARMS, f"{j}_proxy_s")
        graph.setNodeProperties(px, control_props("none"))
        mapping_a[f"{j}_fk"] = f"{j}_proxy"
        prev_spline = spline
        prev_fk = port(fk, "xform", out=True)
        fk_out[j] = prev_fk

    # --- match targets for FK -> spline ---
    ctl_names = [f"ctl_{arm}_{c:02d}" for c in range(1, NCTL + 1)]
    rest_cvs = []
    for c in ctl_names:
        m = graph.getNodeParms(nodes[c])["restlocal"] * BODY_RL
        rest_cvs.append([m.at(3, 0), m.at(3, 1), m.at(3, 2)])
    W = fit_weights(chain, np.array(rest_cvs))
    origin = value(f"{arm}_match_origin", "Value<Vector3>", hou.Vector3(0, 0, 0))
    pos = {j: mult(f"{j}_fkpos", "Multiply<Vector3,Matrix4>", origin, fk_out[j]) for j in chain}
    mapping_b = apex.Dict()
    ctls = [f"ctl_{arm}_{c:02d}" for c in range(1, NCTL + 1)]
    mapping_b[ctls[0]] = f"{chain[0]}_fk"
    mapping_b[ctls[-1]] = f"{chain[-1]}_fk"
    for c in range(1, NCTL - 1):
        acc = None
        for jj, j in enumerate(chain):
            w = float(W[c, jj])
            if abs(w) < 1e-6:
                continue
            term = mult(f"{ctls[c]}_w{jj:02d}", "Multiply<Vector3,Float>", pos[j], value(f"{ctls[c]}_wv{jj:02d}", "Value<Float>", w))
            acc = term if acc is None else mult(f"{ctls[c]}_sum{jj:02d}", "Add<Vector3>", acc, term)
        rl_c = graph.getNodeParms(nodes[ctls[c]])["restlocal"]
        in_body = mult(f"{ctls[c]}_inbody", "Multiply<Vector3,Matrix4>", acc, inv_body)
        t_c = mult(f"{ctls[c]}_matcht", "Multiply<Vector3,Matrix4>", in_body, value(f"{ctls[c]}_rlinv", "Value<Matrix4>", rl_c.inverted()))
        mt = add(f"{ctls[c]}_match", "TransformObject")
        graph.addWire(body_xform, port(mt, "parent"))
        d = apex.Dict(); d["restlocal"] = rl_c
        graph.setNodeParms(mt, d)
        graph.addWire(t_c, port(mt, "t"))
        graph.promoteInput(port(mt, "s"), PARMS, f"{ctls[c]}_match_s")
        graph.setNodeProperties(mt, control_props("none"))
        mapping_b[ctls[c]] = f"{ctls[c]}_match"

    for c in ctls:
        show_when(port(nodes[c], "xform", out=True), is_spline, c)
    if f"ctl_{arm}_stretch" in nodes:
        show_when(port(nodes[f"ctl_{arm}_stretch"], "xform", out=True), is_spline, f"ctl_{arm}_stretch")

    # --- switch toggle: a gear, red in spline mode, green in FK ---
    sw = add(f"{arm}_ikfk_switch", "rig::AbstractControl")
    graph.addWire(cfg_xform, port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, f"{arm}_ikfk_switch_toggle")
    sc = apex.Dict()
    sc["type"] = "__toggle__"; sc["shapeoverride"] = "cogwheel"; sc["color"] = hou.Vector3(0.9, 0.15, 0.1)
    sc["shapeoffset"] = hou.hmath.buildScale(0.035, 0.035, 0.035) * hou.hmath.buildTranslate(0, 0.045, 0)
    pe = apex.Dict(); pe["entries"] = apex.StringArray(["Spline", "FK"])
    sc["parms"] = pe
    sc["script_callback:selection"] = SWITCH_CODE
    sc["animatable"] = True
    st = apex.Dict()
    st["parm"] = f"{arm}_ikfkblend:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = mapping_a
    st["mapping_b"] = mapping_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray([])
    sc["script_callback:settings"] = st
    sp = apex.Dict(); sp["control"] = sc
    graph.setNodeProperties(sw, sp)
    red = value(f"{arm}_color_spline", "Value<Vector3>", hou.Vector3(0.9, 0.15, 0.1))
    green = value(f"{arm}_color_fk", "Value<Vector3>", hou.Vector3(0.15, 0.85, 0.2))
    pick = add(f"{arm}_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(red, port(pick, "a")); graph.addWire(green, port(pick, "b")); graph.addWire(is_fk, port(pick, "index"))
    cs = add(f"{arm}_ikfk_switch_controlshape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", out=True), port(cs, "control"))
    graph.addWire(port(pick, "out", out=True), port(cs, "color"))
    done.append(arm)

out = hou.Geometry()
graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
geo.addAttrib(hou.attribType.Global, "spline_fk_arms", "")
geo.setGlobalAttribValue("spline_fk_arms", " ".join(done))
