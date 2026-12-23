# Python SOP, last of the rig: channels that would confuse the animator go away, and the final locks go on the controls.
#  1. The CVs of the neck spline keep only t: on world axes their rotation is one twist split over two channels (the neck twist
#     stays on C_neckRoot_ctrl and C_neckMid_ctrl, X).
#  2. Head, chest and the CVs of neck and spine: Z of t locked at 0. The chain keeps its length, so Y and Z would make the same movement.
#  3. <S>_frontlegRoot_ik: r moves nothing (the scapula aim sets it), so it is no longer a channel.
#  4. The Foot's hidden roll channels (<foot>_forward_roll, <foot>Roll_abst_roll) move the paw and duplicate Ball_ctrl: unwired.
#  5. Locks from the parm "locks": {control: [[min x3], [max x3]]}.
# No backticks in this file.
import apex, hou, json
node = hou.pwd(); geo = node.geometry()
rig_prim = [p for p in geo.prims() if p.attribValue("name") == "Base.rig"][0]
G = apex.Graph(); G.loadFromGeometry(rig_prim.getEmbeddedGeometry())
nodes = {G.nodeName(n): n for n in G.allNodes()}
log = []
def drop_r(c, promote):
    nid = nodes[c]; rp = [p for p in G.getInputPorts(nid) if G.portName(p) == "r"][0]
    for s in list(G.connectedPorts(rp)):
        G.removeWire(G.findWire(s, rp), False); log.append(c + ".r removed")
    pr = G.getNodeProperties(nid); pr["promote"] = promote; G.setNodeProperties(nid, pr)
for c in ("C_headCv_ctrl", "C_neckRootcv_ctrl"): drop_r(c, "t")
for c in ("L_frontlegRoot_ik", "R_frontlegRoot_ik"): drop_r(c, "t s")
for c in ("C_head_ctrl", "C_headCv_ctrl", "C_neckRootcv_ctrl", "C_chest_ctrl", "C_chestCv_ctrl", "C_pelvisCv_ctrl"):
    pr = G.getNodeProperties(nodes[c]); big = 1000.0      # a lock needs the three components; X and Y stay free
    pr["min_lock:t"] = hou.Vector3(-big, -big, 0.0); pr["max_lock:t"] = hou.Vector3(big, big, 0.0); G.setNodeProperties(nodes[c], pr)
hidden = [S + f + suf for S in ("L_", "R_") for f in ("frontfoot", "hindfoot") for suf in ("_forward_roll", "Roll_abst_roll")]
pn = [n for n in G.allNodes() if G.callbackName(n) == "__parms__"][0]
for p in G.getOutputPorts(pn):
    if G.portName(p) in hidden:
        for q in list(G.connectedPorts(p)): G.removeWire(G.findWire(p, q), False); log.append(G.portName(p) + " removed")
for c, (mn, mx) in json.loads(node.parm("locks").unexpandedString() or "{}").items():
    pr = G.getNodeProperties(nodes[c]); pr["min_lock:r"] = hou.Vector3(mn); pr["max_lock:r"] = hou.Vector3(mx)
    G.setNodeProperties(nodes[c], pr); log.append("%s r %s..%s" % (c, mn, mx))
out = hou.Geometry(); G.saveToGeometry(out); rig_prim.setEmbeddedGeometry(out)
node.setComment("\n".join(log))
