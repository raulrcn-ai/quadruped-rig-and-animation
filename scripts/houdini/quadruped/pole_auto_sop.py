# Python SOP: automatic pole plus manual offset on the 4 legs (method/ik-fk-controls.md, "Pole and reach"). A frame at the
# middle of the line IK root -> paw control aims at the paw, with its up on the side of the paw; the pole control is its
# child, on world axes at rest. Goes after the scapula SOP. Parm "data": rest position of each pole. No backticks in this file.
import apex, hou, json
node = hou.pwd(); geo = node.geometry()
REST = json.loads(node.parm("data").unexpandedString())
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {G.nodeName(n): n for n in G.allNodes()}
def port(nid, name, out=False):
    for p in (G.getOutputPorts(nid) if out else G.getInputPorts(nid)):
        if G.portName(p) == name: return p
    raise hou.NodeError("no port %s on %s" % (name, G.nodeName(nid)))
def value(name, cb, v):
    n = G.addNode(name, cb); d = apex.Dict(); d["parm"] = v; G.setNodeParms(n, d); return port(n, "value", True)
def mat_t(v):
    m = hou.Matrix4(1); m.setAt(3, 0, v[0]); m.setAt(3, 1, v[1]); m.setAt(3, 2, v[2]); return m
report = []
for S in "LR":
    for leg, foot in (("frontleg", "frontfoot"), ("hindleg", "hindfoot")):
        L = S + "_" + leg; pole = L + "Polevec_ik"; fr = L + "Pole_frame"
        if fr in nodes: continue
        root, ank = nodes[L + "Root_ik"], nodes[S + "_" + foot + "Ankle_ik"]
        mid = G.addNode(L + "Pole_mid", "Lerp<Matrix4>")
        G.addWire(port(root, "xform", True), port(mid, "a")); G.addWire(port(ank, "xform", True), port(mid, "b"))
        G.addWire(value(L + "Pole_half", "Value<Float>", 0.5), port(mid, "bias"))
        side = G.addNode(L + "Pole_side", "Multiply<Matrix4>")
        G.addWire(value(L + "Pole_sideoffset", "Value<Matrix4>", mat_t((0.1, 0.0, 0.0))), port(side, "a"))
        G.addWire(port(ank, "xform", True), G.addSubPort(port(side, "b"), "b0"))
        la = G.addNode(L + "Pole_lookat", "transform::LookAt")
        G.addWire(port(mid, "result", True), port(la, "inxform")); G.addWire(port(ank, "xform", True), port(la, "lookat"))
        G.addWire(port(side, "result", True), port(la, "lookup"))
        f = G.addNode(fr, "TransformObject"); nodes[fr] = f
        G.addWire(port(la, "xform", True), port(f, "parent"))
        # pole: child of the frame, pure translation rest (manual t on the frame axes)
        pid = nodes[pole]
        for pn in ("parent", "parentlocal"):
            for s in list(G.connectedPorts(port(pid, pn))):
                G.removeWire(G.findWire(s, port(pid, pn)), False)
        G.addWire(port(f, "xform", True), port(pid, "parent"))
        # rest: evaluate the frame at rest
        ev = apex.Graph(); tmp = hou.Geometry(); G.saveToGeometry(tmp); ev.loadFromGeometry(tmp); ev.compileProgram(); ev.setParms(apex.Dict()); ev.executeProgram()
        Fw = ev.getNodeOutputData(fr, "xform")
        p = hou.Vector3(REST[S + "_" + leg]["pole"]); pl = (mat_t(p) * Fw.inverted()).extractTranslates()
        # world axes at rest (A6: translate on world axes): restlocal = T(p) . Fw^-1 (rotation = inverse of the frame)
        prm = G.getNodeParms(pid); prm["restlocal"] = mat_t(p) * Fw.inverted(); G.setNodeParms(pid, prm)
        report.append("%s: frame at mid root-paw, pole rest %s (frame-local %s)" % (L, tuple(round(v, 4) for v in p), tuple(round(v, 4) for v in pl)))
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(report))
