# Python SOP after the reframe: the native Foot leaves the IK goal of the carpus or hock a fraction of a mm off the joint at
# rest (a small rotation about the ball), and the IK pulls elbow and knee by the same amount. Undoes that rotation in the
# restlocal of <foot>Hook_ctrl. No backticks in this file.
import apex, hou, math
node = hou.pwd(); geo = node.geometry()
prim = {p.attribValue("name"): p for p in geo.prims()}
G = apex.Graph(); G.loadFromGeometry(prim["Base.rig"].getEmbeddedGeometry())
ev = apex.Graph(); ev.loadFromGeometry(prim["Base.rig"].getEmbeddedGeometry()); ev.compileProgram(); ev.setParms(apex.Dict()); ev.executeProgram()
sk = prim["Base.skel"].getEmbeddedGeometry()
POS = {p.attribValue("name"): p.position() for p in sk.points()}
nodes = {G.nodeName(n): n for n in G.allNodes()}
def port(nid, name):
    for p in G.getInputPorts(nid):
        if G.portName(p) == name: return p
rep = []
for S in "LR":
    for foot, joint in (("frontfoot", "carpus"), ("hindfoot", "hock")):
        c = "%s_%sHook_ctrl" % (S, foot); nid = nodes[c]
        if list(G.connectedPorts(port(nid, "restlocal"))):
            rep.append("%s: restlocal is wired, not changed" % c); continue
        src = list(G.connectedPorts(port(nid, "parent")))
        Pw = ev.getNodeOutputData(G.nodeName(G.portNode(src[0])), G.portName(src[0])) if src else hou.Matrix4(1)
        W = ev.getNodeOutputData(c, "xform"); t = POS["%s_%s" % (S, joint)]
        gap = (W.extractTranslates() - t).length() * 1000
        # the goal is off by a small rotation about the ball (the Lookat of the toe): undo that rotation about the ball
        b = POS["%s_%s" % (S, "frontball" if foot == "frontfoot" else "hindball")]
        va = (W.extractTranslates() - b).normalized(); vt = (t - b).normalized()
        ax = va.cross(vt); ang = math.degrees(math.atan2(ax.length(), va.dot(vt)))
        Rm = hou.hmath.buildRotateAboutAxis(ax.normalized(), ang) if ax.length() > 1e-12 else hou.Matrix4(1)
        Wn = W * hou.hmath.buildTranslate(-b) * Rm * hou.hmath.buildTranslate(b)
        chk = (Wn.extractTranslates() - t).length() * 1000
        prm = G.getNodeParms(nid); prm["restlocal"] = Wn * Pw.inverted(); G.setNodeParms(nid, prm)
        rep.append("%s: gap before %.3f mm (%.3f deg about the ball), after %.4f mm" % (c, gap, ang, chk))
out = hou.Geometry(); G.saveToGeometry(out); prim["Base.rig"].setEmbeddedGeometry(out)
node.setComment("\n".join(rep))
