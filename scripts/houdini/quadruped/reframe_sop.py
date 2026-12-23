# Python SOP after the last Foot: pivots where the part is grabbed, world axes on what translates.
# For each control C a new rest world W' (new pivot and/or world axes); a helper <C>_pivot (child of C, constant restlocal
# W . W'^-1) takes over every functional consumer of C, so the rest pose and the rig below stay as they were.
# Right side: the Foot applies the same offsets in a frame that is not the mirror of the left one (pivots 23-28 mm off on a
# 0.40 m animal), so the R pivots are set to the mirror of the L ones; the outer bank is TiltA on L and TiltB on R.
# Parm "data": JSON with the targets (build_quadruped.py). No backticks in this file.
import apex, hou, json
node = hou.pwd(); geo = node.geometry()
TGT = json.loads(node.parm("data").unexpandedString())
JOBS = {"C_main": (TGT["main"], True), "C_cog_ctrl": (TGT["cog_centre_of_volume"], True),
        "C_pelvis_ctrl": (None, True), "C_chest_ctrl": (None, True),
        # spline mid controls: the component gave them a near-horizontal X; the twist must turn about the bone
        "C_neckMid_ctrl": (None, "neck1"), "C_spineMid_ctrl": (None, "spine2")}
_sk = [p for p in geo.prims() if p.attribValue("name") == "Base.skel"][0].getEmbeddedGeometry()
JROT = {p.attribValue("name"): p.attribValue("transform") for p in _sk.points()}
for S in "LR":
    for f in ("frontfoot", "hindfoot"):
        JOBS[S + "_" + f + "Ankle_ik"] = (TGT[S + "_" + f + "Ankle_ik"], True)
# R paw pivots: the Foot applies the same offsets in an R frame that is not the mirror of the L frame (Lookat_up flips),
# so the R heel/tilts landed 23-28 mm off. Target = mirror of the L pivot (fitted to the footprint); A outer on L = B outer on R.
for f in ("frontfoot", "hindfoot"):
    for c, cl in (("Heel_ctrl", "Heel_ctrl"), ("ToeTip_ctrl", "ToeTip_ctrl"), ("TiltA_ctrl", "TiltB_ctrl"), ("TiltB_ctrl", "TiltA_ctrl")):
        JOBS["R_" + f + c] = ("mirror:L_" + f + cl, False)
KEEP_ON_CONTROL = ("Control_Shape", "controlshape", "_config")   # consumers that stay on the control (shape, gear)
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev = apex.Graph(); ev.loadFromGeometry(rig_prim.getEmbeddedGeometry()); ev.compileProgram(); ev.setParms(apex.Dict()); ev.executeProgram()
nodes = {G.nodeName(n): n for n in G.allNodes()}
def port(nid, name, out=False):
    for p in (G.getOutputPorts(nid) if out else G.getInputPorts(nid)):
        if G.portName(p) == name: return p
report = []
REST = {}
for c in JOBS:                      # rest world of each control and of its parent, before any rewiring
    if c not in nodes: continue
    src = list(G.connectedPorts(port(nodes[c], "parent")))
    REST[c] = (ev.getNodeOutputData(c, "xform"),
               ev.getNodeOutputData(G.nodeName(G.portNode(src[0])), G.portName(src[0])) if src else hou.Matrix4(1))
for c, (pos, world) in JOBS.items():
    if c + "_pivot" in nodes or c not in nodes: continue
    nid = nodes[c]
    W, Pw = REST[c]
    if isinstance(pos, str):
        q = ev.getNodeOutputData(pos.split(":")[1], "xform").extractTranslates(); pos = (-q[0], q[1], q[2])
    t = W.extractTranslates() if pos is None else hou.Vector3(pos)
    if isinstance(world, str):
        Wn = hou.Matrix4(hou.Matrix3(JROT[world]))
    else:
        Wn = hou.Matrix4(1) if world else hou.Matrix4(W.extractRotationMatrix3())
    Wn.setAt(3, 0, t[0]); Wn.setAt(3, 1, t[1]); Wn.setAt(3, 2, t[2])
    prm = G.getNodeParms(nid); prm["restlocal"] = Wn * Pw.inverted(); G.setNodeParms(nid, prm)
    # consumers of the control
    outx, outl = port(nid, "xform", True), port(nid, "localxform", True)
    cons_x = [d for d in G.connectedPorts(outx) if not any(k in G.nodeName(G.portNode(d)) for k in KEEP_ON_CONTROL)]
    cons_l = [d for d in G.connectedPorts(outl) if not any(k in G.nodeName(G.portNode(d)) for k in KEEP_ON_CONTROL)]
    h = G.addNode(c + "_pivot", "TransformObject"); nodes[c + "_pivot"] = h
    d = apex.Dict(); d["restlocal"] = W * Wn.inverted(); G.setNodeParms(h, d)
    for dst in cons_x:
        G.removeWire(G.findWire(outx, dst), False)
    for dst in cons_l:
        G.removeWire(G.findWire(outl, dst), False)
    G.addWire(outx, port(h, "parent")); G.addWire(outl, port(h, "parentlocal"))
    for dst in cons_x: G.addWire(port(h, "xform", True), dst)
    for dst in cons_l: G.addWire(port(h, "localxform", True), dst)
    report.append("%s: pivot %s, moved %.1f mm, world axes %s, %d consumers moved to %s_pivot" % (
        c, tuple(round(v, 4) for v in t), (t - W.extractTranslates()).length() * 1000, world, len(cons_x), c))
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(report))
