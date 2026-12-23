# Python SOP before the paw switch: in IK the toes follow only the toes control (BallRot_ctrl) and stay on the floor during the
# ball roll. Measured on the native Foot of 22.0.466: Ball_ctrl 20 deg turned the toe joint 3.7 deg through its lookat, and the
# toe pads sank 1.5-2.0 mm and slid 2.5-2.9 mm. With the pin: 0.01 mm. FK is unchanged. No backticks in this file.
import apex, hou
node = hou.pwd(); geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
ev = apex.Graph(); ev.loadFromGeometry(rig_prim.getEmbeddedGeometry()); ev.compileProgram(); ev.setParms(apex.Dict()); ev.executeProgram()
nodes = {G.nodeName(n): n for n in G.allNodes()}
def port(nid, name, out=False):
    for p in (G.getOutputPorts(nid) if out else G.getInputPorts(nid)):
        if G.portName(p) == name: return p
report = []
for S in "LR":
    for f, toe, meta, leg in (("frontfoot", "frontball", "carpus", "frontleg"), ("hindfoot", "hindball", "hock", "hindleg")):
        T, M, BR = S + "_" + toe, S + "_" + meta, S + "_" + f + "BallRot_ctrl"
        if T + "_pin" in nodes: continue
        tn, setup = nodes[T], nodes[T + "_reverse_foot_setup"]
        rl = G.getNodeParms(tn)["restlocal"]
        K = ev.getNodeOutputData(T, "xform") * ev.getNodeOutputData(BR, "xform").inverted()
        pin = G.addNode(T + "_pin", "TransformObject"); d = apex.Dict(); d["restlocal"] = K; G.setNodeParms(pin, d)
        G.addWire(port(nodes[BR], "xform", True), port(pin, "parent")); G.addWire(port(nodes[BR], "localxform", True), port(pin, "parentlocal"))
        frame = G.addNode(T + "_pin_parentrest", "TransformObject"); d = apex.Dict(); d["restlocal"] = rl; G.setNodeParms(frame, d)
        G.addWire(port(nodes[M], "xform", True), port(frame, "parent")); G.addWire(port(nodes[M], "localxform", True), port(frame, "parentlocal"))
        inv = G.addNode(T + "_pin_inv", "Invert<Matrix4>"); G.addWire(port(frame, "xform", True), port(inv, "a"))
        mul = G.addNode(T + "_pin_local", "Multiply<Matrix4>"); G.addWire(port(pin, "xform", True), port(mul, "a"))
        b0 = G.addSubPort(port(mul, "b"), "b0"); G.addWire(port(inv, "result", True), b0)
        bl = G.addNode(T + "_pin_blend", "transform::Blend")
        G.addWire(port(mul, "result", True), port(bl, "a")); G.addWire(port(setup, "result", True), port(bl, "b"))
        for s in G.connectedPorts(port(setup, "blend")): G.addWire(s, port(bl, "blend"))
        lp = port(tn, "local")
        for s in list(G.connectedPorts(lp)): G.removeWire(G.findWire(s, lp), False)
        G.addWire(port(bl, "result", True), lp)
        report.append("%s: local <- %s_pin_blend (IK: pinned to %s; FK: the Foot's result)" % (T, T, BR))
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(report))
