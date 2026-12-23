"""Spline/FK switch of the tail (Python SOP after the tail Spline component, Houdini 22).

Workflow step: 8 (IK/FK per limb). Houdini 22 model.
New character: CHAIN (tail joints), CTLS (spline controls; a custom Tail_tail_NN set is found by
itself), BODY (the joint the tail hangs from), FK_COLOR, the toggle position and size, and CALLBACK_FILE.
Check: real click on the toggle in Animate, both ways, with a curled tail; the tail joints must not move.
How to load and run the examples: examples/houdini/h22/README.md.

Adapted from the per-limb spline/FK switch (Houdini 21, examples/houdini/spline_fk_switch_sop.py):
  * FK chain tailN_fk (t and r promoted), tied to the pelvis;
  * each tail joint takes local = blend(spline local, FK local, tail_ikfkblend): 0 = spline, 1 = FK;
  * proxies tailN_proxy on the joints (targets for spline -> FK, exact because the FK has t);
  * targets for FK -> spline: root and tip tied to the FK of the first/last joint in the relation of the
    EVALUATED rest; the middle CVs by least squares from the FK positions (W from the rest curve, as in
    the per-limb switch);
  * toggle tail_ikfk_switch (gear, red in spline, green in FK) with the Limb callback
    (apex.stateutils_2.spaceSwitchControlAction), extended by examples/houdini/tail_switch_callback_h22.py;
    controls of the inactive mode hidden.
No backticks in this file (HScript expands them)."""
import numpy as np
import apex
import hou

CALLBACK_FILE = "<path-to-skill>/examples/houdini/tail_switch_callback_h22.py"  # change to where this file is

node = hou.pwd()
geo = node.geometry()
CHAIN = ["tail%d" % k for k in range(1, 8)] + ["tail_end"]
CTLS = ["tailRoot_ctrl", "tailRootCv_ctrl", "tailTipCv_ctrl", "tailTip_ctrl"]
BODY = "pelvis"
SWITCH_CODE = """
import apex.stateutils_2 as su
setkeys = False
if device:
    setkeys = device.isShiftKey()
su.spaceSwitchControlAction(state, setkeys)
    """
FK_COLOR = (1.0, 0.92, 0.45)

rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
graph = apex.Graph()
graph.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {graph.nodeName(n): n for n in graph.allNodes()}
# Spline with custom controls (Tail_tail_01..NN) or the default set of 4 (tailRoot/RootCv/TipCv/Tip)
custom = sorted(n for n in nodes if n.startswith("Tail_tail_") and n[10:].isdigit())
if custom:
    CTLS = custom
PARMS = [n for n in graph.allNodes() if graph.callbackName(n) == "__parms__"][0]

# evaluated rest (before any edit)
ev = apex.Graph()
ev.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev.compileProgram()
ev.setParms(apex.Dict())
ev.executeProgram()
REAL = {n: ev.getNodeOutputData(n, "xform") for n in CHAIN + CTLS + [BODY]}


def pos3(m):
    return np.array(m.extractTranslates())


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


def mult(name, cb, a, b):
    nid = add(name, cb)
    graph.addWire(a, port(nid, "a"))
    graph.addWire(b, graph.addSubPort(port(nid, "b"), "b0"))
    return port(nid, "result", out=True)


def unwire(p):
    w = list(graph.portWires(p))
    if w:
        graph.removeWires(w, False)


def props(shape, color=None, extra=None):
    c = apex.Dict()
    c["shapeoverride"] = shape
    if color is not None:
        c["color"] = hou.Vector3(color)
    d = apex.Dict()
    d["control"] = c
    for k, v in (extra or {}).items():
        d[k] = v
    return d


def target(name, parent_out, restlocal):
    """TransformObject with s promoted: it goes into control_data, where the callback reads the xform."""
    nid = add(name, "TransformObject")
    graph.addWire(parent_out, port(nid, "parent"))
    d = apex.Dict()
    d["restlocal"] = restlocal
    graph.setNodeParms(nid, d)
    graph.promoteInput(port(nid, "s"), PARMS, name + "_s")
    graph.setNodeProperties(nid, props("none"))
    return nid


# --- rest curve and fit weights: 3 controls = NURBS order 3 (one quadratic); 4/7 = cubic Bezier ---
DEG = 2 if len(CTLS) == 3 else 3
NSEG = (len(CTLS) - 1) // DEG


def basis(u):
    seg = min(int(u), NSEG - 1)
    t = u - seg
    w = np.zeros(len(CTLS))
    if DEG == 2:
        w[2 * seg:2 * seg + 3] = [(1 - t) ** 2, 2 * (1 - t) * t, t * t]
    else:
        w[3 * seg:3 * seg + 4] = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
    return w


CV0 = np.array([pos3(REAL[c]) for c in CTLS])
P0 = np.array([pos3(REAL[j]) for j in CHAIN])
us = np.linspace(0, NSEG, 2001)
curve = np.array([basis(u) @ CV0 for u in us])
uj = np.array([us[np.argmin(np.linalg.norm(curve - p, axis=1))] for p in P0])
uj[0], uj[-1] = 0.0, float(NSEG)
A = np.array([basis(u) for u in uj])
n = len(CHAIN)
E0 = np.zeros(n); E0[0] = 1
En = np.zeros(n); En[-1] = 1
M = np.eye(n) - np.outer(A[:, 0], E0) - np.outer(A[:, -1], En)
W = np.vstack([E0, np.linalg.pinv(A[:, 1:-1]) @ M, En])

if "tail1_fk" not in nodes:
    body_out = port(nodes[BODY], "xform", out=True)
    inv_b = add("tail_body_inverse", "Invert<Matrix4>")
    graph.addWire(body_out, port(inv_b, "a"))
    inv_body = port(inv_b, "result", out=True)

    # config: blend slider and gear, above the base of the tail
    cfg_world = hou.hmath.buildTranslate(*(P0[0] + np.array([0.0, 0.08, -0.02])))
    cfg = add("tail_config", "TransformObject")
    graph.addWire(body_out, port(cfg, "parent"))
    d = apex.Dict()
    d["restlocal"] = cfg_world * REAL[BODY].inverted()
    graph.setNodeParms(cfg, d)
    cfg_out = port(cfg, "xform", out=True)
    blend = add("tail_ikfkblend", "rig::AbstractControl")
    graph.addWire(cfg_out, port(blend, "xform"))
    graph.promoteInput(port(blend, "x"), PARMS, "tail_ikfkblend_x")
    bc = apex.Dict()
    bc["type"] = "__abstract__"
    bc["shapeoverride"] = "slider_picker_0"
    bc["color"] = hou.Vector3(1, 1, 1)
    bc["shapeoffset"] = hou.hmath.buildScale(0.02, 0.02, 0.02)
    bc["parms"] = apex.Dict()
    bc["animatable"] = True
    bp = apex.Dict()
    bp["control"] = bc
    bp["max_lock:x"] = 1.0
    bp["min_lock:x"] = 0.0
    graph.setNodeProperties(blend, bp)
    blend_x = port(blend, "x", out=True)
    gt = add("tail_is_fk", "GreaterThan<Float>")
    graph.addWire(blend_x, port(gt, "a"))
    graph.setNodeParms(gt, apex.Dict({"b": 0.5}))
    is_fk = port(gt, "result", out=True)
    nt = add("tail_is_spline", "Not")
    graph.addWire(is_fk, port(nt, "input"))
    is_spline = port(nt, "result", out=True)

    def show_when(out, flag, name):
        cs = add(name + "_controlshape", "rig::ControlShape")
        graph.addWire(out, port(cs, "control"))
        graph.addWire(flag, port(cs, "visibility"))

    # --- FK, blend and proxies ---
    prev_spline, prev_fk = None, body_out
    mapping_a = apex.Dict()
    fk_out = {}
    for k, j in enumerate(CHAIN):
        jn = nodes[j]
        xin = port(jn, "xform")
        src = list(graph.connectedPorts(xin))
        if not src:
            raise hou.NodeError("%s.xform does not come from the spline." % j)
        spline = src[0]
        if k == 0:
            parent_inv = inv_body
        else:
            inv = add(j + "_splineinv", "Invert<Matrix4>")
            graph.addWire(prev_spline, port(inv, "a"))
            parent_inv = port(inv, "result", out=True)
        rl = graph.getNodeParms(jn)["restlocal"]
        rl_inv = value(j + "_restlocalinv", "Value<Matrix4>", rl.inverted())
        spline_local = mult(j + "_splinelocal_norest", "Multiply<Matrix4>",
                            mult(j + "_splinelocal", "Multiply<Matrix4>", spline, parent_inv), rl_inv)
        fk = add(j + "_fk", "TransformObject")
        graph.addWire(prev_fk, port(fk, "parent"))
        d = apex.Dict()
        d["restlocal"] = rl
        graph.setNodeParms(fk, d)
        graph.promoteInput(port(fk, "r"), PARMS, j + "_fk_r")
        graph.promoteInput(port(fk, "t"), PARMS, j + "_fk_t")
        # the tip is only a target/leaf: no shape
        graph.setNodeProperties(fk, props("none" if j == "tail_end" else "circle_wires", FK_COLOR, {"promote": "t r"}))
        if j != "tail_end":
            show_when(port(fk, "xform", out=True), is_fk, j + "_fk")
        bl = add(j + "_ikfk_blend", "transform::Blend")
        graph.addWire(spline_local, port(bl, "a"))
        graph.addWire(mult(j + "_fklocal_norest", "Multiply<Matrix4>", port(fk, "localxform", out=True), rl_inv), port(bl, "b"))
        graph.addWire(blend_x, port(bl, "blend"))
        unwire(xin)
        unwire(port(jn, "r"))
        graph.addWire(port(bl, "result", out=True), port(jn, "local"))
        target(j + "_proxy", port(jn, "xform", out=True), hou.Matrix4(1))
        mapping_a[j + "_fk"] = j + "_proxy"
        prev_spline = spline
        prev_fk = port(fk, "xform", out=True)
        fk_out[j] = prev_fk

    # --- targets for FK -> spline ---
    mapping_b = apex.Dict()
    for c, j in ((CTLS[0], CHAIN[0]), (CTLS[-1], CHAIN[-1])):
        target(c + "_match", fk_out[j], REAL[c] * REAL[j].inverted())
        mapping_b[c] = c + "_match"
    origin = value("tail_match_origin", "Value<Vector3>", hou.Vector3(0, 0, 0))
    pos = {j: mult(j + "_fkpos", "Multiply<Vector3,Matrix4>", origin, fk_out[j]) for j in CHAIN}
    for ci in range(1, len(CTLS) - 1):
        c = CTLS[ci]
        acc = None
        for jj, j in enumerate(CHAIN):
            w = float(W[ci, jj])
            if abs(w) < 1e-6:
                continue
            term = mult("%s_w%02d" % (c, jj), "Multiply<Vector3,Float>", pos[j], value("%s_wv%02d" % (c, jj), "Value<Float>", w))
            acc = term if acc is None else mult("%s_sum%02d" % (c, jj), "Add<Vector3>", acc, term)
        # target with the CV's rest rotation relative to the pelvis and the fitted position
        rl_c = REAL[c] * REAL[BODY].inverted()
        in_body = mult(c + "_inbody", "Multiply<Vector3,Matrix4>", acc, inv_body)
        t_c = mult(c + "_matcht", "Multiply<Vector3,Matrix4>", in_body, value(c + "_rlinv", "Value<Matrix4>", rl_c.inverted()))
        mt = target(c + "_match", body_out, rl_c)
        graph.addWire(t_c, port(mt, "t"))
        mapping_b[c] = c + "_match"
    for c in CTLS:
        show_when(port(nodes[c], "xform", out=True), is_spline, c)

    # --- switch gear ---
    sw = add("tail_ikfk_switch", "rig::AbstractControl")
    graph.addWire(cfg_out, port(sw, "xform"))
    tog = graph.addSubPort(port(sw, "__spare__"), "toggle")
    graph.promoteInput(tog, PARMS, "tail_ikfk_switch_toggle")
    sc = apex.Dict()
    sc["type"] = "__toggle__"
    sc["shapeoverride"] = "cogwheel"
    sc["color"] = hou.Vector3(0.9, 0.15, 0.1)
    sc["shapeoffset"] = hou.hmath.buildScale(0.115, 0.115, 0.115) * hou.hmath.buildRotate(0, 90, 0) * hou.hmath.buildTranslate(0, 0.03, 0)
    pe = apex.Dict()
    pe["entries"] = apex.StringArray(["Spline", "FK"])
    sc["parms"] = pe
    # own callback: native switch + refinement of the CVs on FK -> spline (tail_switch_callback_h22.py)
    code = open(CALLBACK_FILE, encoding="utf-8").read()
    code = (code.replace("__TAIL__", repr(CHAIN)).replace("__CTLS__", repr(CTLS)).replace("__BODY__", BODY)
            .replace("__BLEND__", "tail_ikfkblend_x"))
    sc["script_callback:selection"] = code
    sc["animatable"] = True
    st = apex.Dict()
    st["parm"] = "tail_ikfkblend:x"
    st["enable"] = ""
    st["setparmvalue"] = True
    st["mapping_a"] = mapping_a
    st["mapping_b"] = mapping_b
    st["reset_a"] = apex.StringArray([])
    st["reset_b"] = apex.StringArray([])
    sc["script_callback:settings"] = st
    sp = apex.Dict()
    sp["control"] = sc
    graph.setNodeProperties(sw, sp)
    red = value("tail_color_spline", "Value<Vector3>", hou.Vector3(0.9, 0.15, 0.1))
    green = value("tail_color_fk", "Value<Vector3>", hou.Vector3(0.15, 0.85, 0.2))
    pick = add("tail_switch_color", "TwoWaySwitch<Vector3>")
    graph.addWire(red, port(pick, "a"))
    graph.addWire(green, port(pick, "b"))
    graph.addWire(is_fk, port(pick, "index"))
    cs = add("tail_ikfk_switch_controlshape", "rig::ControlShape")
    graph.addWire(port(sw, "xform", out=True), port(cs, "control"))
    graph.addWire(port(pick, "out", out=True), port(cs, "color"))

    # --- middle CVs follow base and tip (50%): pulling the tip drags the whole tail, like an IK spline ---
    for i, c in enumerate(CTLS[1:-1], start=1):
        FOLLOW = i / float(len(CTLS) - 1)   # 3 controls: 0.5; 4 controls: 1/3 and 2/3
        fol = add(c + "_follow", "TransformObject")
        fb = add(c + "_follow_blend", "transform::Blend")
        graph.addWire(port(nodes[CTLS[0]], "xform", out=True), port(fb, "a"))
        graph.addWire(port(nodes[CTLS[-1]], "xform", out=True), port(fb, "b"))
        graph.addWire(value(c + "_follow_amount", "Value<Float>", FOLLOW), port(fb, "blend"))
        graph.addWire(port(fb, "result", out=True), port(fol, "xform"))
        cn = nodes[c]
        unwire(port(cn, "parent"))
        unwire(port(cn, "parentlocal"))
        graph.addWire(port(fol, "xform", out=True), port(cn, "parent"))

out = hou.Geometry()
graph.saveToGeometry(out)
# rest of the CVs that changed parent: restlocal = rest world / world of the new parent (evaluated)
mids = [c for c in CTLS[1:-1] if c + "_follow" in nodes]
if mids:
    ev2 = apex.Graph()
    ev2.loadFromGeometry(out)
    ev2.compileProgram()
    ev2.setParms(apex.Dict())
    ev2.executeProgram()
    for c in mids:
        d = graph.getNodeParms(nodes[c])
        d["restlocal"] = REAL[c] * ev2.getNodeOutputData(c + "_follow", "xform").inverted()
        graph.setNodeParms(nodes[c], d)
    out = hou.Geometry()
    graph.saveToGeometry(out)
rig_prim.setEmbeddedGeometry(out)
